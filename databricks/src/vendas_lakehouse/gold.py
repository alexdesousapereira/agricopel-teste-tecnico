"""Carga da camada gold, em Delta: dimensões, fato e relatórios."""
import logging

from delta.tables import DeltaTable
from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F

from . import controle
from .config import Lake
from .regras import MESES
from .silver import filtro_meses, validar_modo

log = logging.getLogger("vendas_lakehouse")

COLUNAS_FATO = [
    "id_venda", "sk_data", "sk_cliente", "sk_produto", "quantidade", "quantidade_calculada",
    "preco_unitario", "valor_total", "possivel_duplicidade", "alertas",
    "arquivo_origem", "linha_origem", "ano", "mes",
]


def chave_substituta(*colunas: str) -> Column:
    """Chave derivada do conteúdo: não muda entre cargas, ao contrário de monotonically_increasing_id."""
    return F.xxhash64(*[F.col(c) for c in colunas])


def mesclar(
    spark: SparkSession, origem: DataFrame, destino: str, chave: str,
    apagar_ausentes: bool = False, escopo: str | None = None,
) -> dict[str, int]:
    """Faz MERGE pela chave e só regrava linhas cujo conteúdo mudou.

    ``apagar_ausentes`` remove do destino o que não está na origem, limitado a ``escopo``.
    """
    conteudo = [c for c in origem.columns if c != chave]
    origem = origem.withColumn("hash_conteudo", F.xxhash64(*[F.to_json(F.struct(*conteudo))])) \
                   .withColumn("atualizado_em", F.current_timestamp())
    if not DeltaTable.isDeltaTable(spark, destino):
        origem.coalesce(1).write.format("delta").save(destino)
        return {"inseridas": spark.read.format("delta").load(destino).count(), "atualizadas": 0, "apagadas": 0}

    tabela = DeltaTable.forPath(spark, destino)
    operacao = (
        tabela.alias("t").merge(origem.alias("s"), f"t.{chave} = s.{chave}")
        .whenMatchedUpdateAll(condition="t.hash_conteudo <> s.hash_conteudo")
        .whenNotMatchedInsertAll()
    )
    if apagar_ausentes:
        operacao = operacao.whenNotMatchedBySourceDelete(condition=escopo)
    operacao.execute()
    metricas = tabela.history(1).collect()[0].operationMetrics
    return {
        "inseridas": int(metricas.get("numTargetRowsInserted", 0)),
        "atualizadas": int(metricas.get("numTargetRowsUpdated", 0)),
        "apagadas": int(metricas.get("numTargetRowsDeleted", 0)),
    }


def montar_calendario(spark: SparkSession, ano_inicio: int, ano_fim: int) -> DataFrame:
    """Um registro por dia, com anos completos."""
    dias = spark.sql(
        f"SELECT explode(sequence(DATE'{ano_inicio}-01-01', DATE'{ano_fim}-12-31', INTERVAL 1 DAY)) AS data")
    return dias.select(
        F.date_format("data", "yyyyMMdd").cast("int").alias("sk_data"), "data",
        F.year("data").alias("ano"), F.quarter("data").alias("trimestre"), F.month("data").alias("mes"),
        F.element_at(F.array(*[F.lit(m) for m in MESES]), F.month("data")).alias("nome_mes"),
    )


def _publicar_dimensao(
    spark: SparkSession, lake: Lake, df: DataFrame, tabela: str, chave: str, id_execucao: str, modo: str
) -> dict[str, int]:
    metricas = mesclar(spark, df, lake.caminho("gold", tabela), chave)
    controle.registrar_execucao(spark, lake, id_execucao, modo, "gold", tabela, df.count(),
                                metricas["inseridas"] + metricas["atualizadas"])
    return metricas


def _membros(spark: SparkSession, lake: Lake, cadastro: str, colunas: list[str]) -> DataFrame:
    """Une o cadastro aos membros que só aparecem nas vendas, que entram com ``cadastrado`` falso."""
    do_cadastro = spark.read.parquet(lake.caminho("silver", cadastro)).select(*colunas).distinct()
    das_vendas = spark.read.parquet(lake.caminho("silver", "vendas")).select(*colunas).distinct()
    return (
        do_cadastro.withColumn("cadastrado", F.lit(True))
        .unionByName(das_vendas.withColumn("cadastrado", F.lit(False)))
        .groupBy(*colunas).agg(F.max("cadastrado").alias("cadastrado"))
    )


def carregar_dim_cliente(spark: SparkSession, lake: Lake, id_execucao: str, modo: str) -> dict[str, int]:
    """Uma linha por tipo de cliente e país."""
    df = _membros(spark, lake, "clientes", ["tipo_cliente", "pais"]) \
        .withColumn("sk_cliente", chave_substituta("tipo_cliente", "pais"))
    return _publicar_dimensao(spark, lake, df, "dim_cliente", "sk_cliente", id_execucao, modo)


def carregar_dim_produto(spark: SparkSession, lake: Lake, id_execucao: str, modo: str) -> dict[str, int]:
    """Uma linha por produto. O preço varia com o tipo de cliente e fica na fato."""
    df = _membros(spark, lake, "produtos", ["produto"]).withColumn("sk_produto", chave_substituta("produto"))
    return _publicar_dimensao(spark, lake, df, "dim_produto", "sk_produto", id_execucao, modo)


def carregar_dim_calendario(spark: SparkSession, lake: Lake, id_execucao: str, modo: str) -> dict[str, int]:
    """Uma linha por dia, cobrindo os anos com vendas."""
    anos = spark.read.parquet(lake.caminho("silver", "vendas")).agg(
        F.min("ano").alias("inicio"), F.max("ano").alias("fim")).first()
    df = montar_calendario(spark, anos.inicio, anos.fim)
    return _publicar_dimensao(spark, lake, df, "dim_calendario", "sk_data", id_execucao, modo)


def carregar_fato(spark: SparkSession, lake: Lake, id_execucao: str, modo: str = "incremental") -> dict[str, int]:
    """Leva à fato os meses tocados por arquivos novos, ou todos no modo ``completa``."""
    validar_modo(modo)
    destino = lake.caminho("gold", "fato_vendas")
    entidades = ("vendas", "clientes", "produtos")
    pendentes = {e: controle.arquivos_pendentes(spark, lake, "gold", e) for e in entidades}
    vendas = spark.read.parquet(lake.caminho("silver", "vendas"))

    escopo = None
    if modo == "incremental" and not (pendentes["clientes"] or pendentes["produtos"]):
        novos = vendas.where(F.col("_arquivo_origem").isin(pendentes["vendas"]))
        meses = sorted((r.ano, r.mes) for r in novos.select("ano", "mes").distinct().collect())
        vendas = vendas.where(filtro_meses(meses))
        escopo = " OR ".join(f"(t.ano = {a} AND t.mes = {m})" for a, m in meses) or "false"

    fato = vendas.select(
        "id_venda", F.date_format("data_venda", "yyyyMMdd").cast("int").alias("sk_data"),
        chave_substituta("tipo_cliente", "pais").alias("sk_cliente"),
        chave_substituta("produto").alias("sk_produto"),
        "quantidade", "quantidade_calculada", "preco_unitario", "valor_total", "possivel_duplicidade", "alertas",
        F.col("_arquivo_origem").alias("arquivo_origem"), F.col("_linha_origem").alias("linha_origem"), "ano", "mes",
    ).select(*COLUNAS_FATO)

    if escopo == "false":
        metricas = {"inseridas": 0, "atualizadas": 0, "apagadas": 0}
    else:
        metricas = mesclar(spark, fato, destino, "id_venda", apagar_ausentes=True, escopo=escopo)
    controle.registrar_execucao(spark, lake, id_execucao, modo, "gold", "fato_vendas", fato.count(),
                                metricas["inseridas"] + metricas["atualizadas"])
    for entidade, arquivos in pendentes.items():
        controle.concluir_arquivos(spark, lake, "gold", entidade, arquivos, id_execucao)
    return metricas


def _vendas_com_dimensoes(spark: SparkSession, lake: Lake) -> DataFrame:
    fato = spark.read.format("delta").load(lake.caminho("gold", "fato_vendas")).select(
        "sk_cliente", "sk_produto", "quantidade", "valor_total", "possivel_duplicidade")
    cliente = spark.read.format("delta").load(lake.caminho("gold", "dim_cliente")).select(
        "sk_cliente", "tipo_cliente", "pais")
    produto = spark.read.format("delta").load(lake.caminho("gold", "dim_produto")).select("sk_produto", "produto")
    return fato.join(F.broadcast(cliente), "sk_cliente").join(F.broadcast(produto), "sk_produto")


def _valor_em_analise() -> Column:
    """Parcela do total formada por vendas que aparecem em mais de um produto (alerta A05)."""
    return F.sum(F.when(F.col("possivel_duplicidade"), F.col("valor_total")).otherwise(0)).cast("decimal(18,2)")


def _publicar_relatorio(
    spark: SparkSession, lake: Lake, df: DataFrame, tabela: str, id_execucao: str, modo: str
) -> None:
    """Sobrescreve o relatório. Em Delta, a troca é atômica: quem consulta nunca vê a tabela vazia."""
    destino = lake.caminho("gold", tabela)
    df.coalesce(1).write.format("delta").mode("overwrite").save(destino)
    linhas = spark.read.format("delta").load(destino)
    controle.registrar_execucao(spark, lake, id_execucao, modo, "gold", tabela,
                                linhas.agg(F.sum("qtd_vendas")).first()[0], linhas.count())


def carregar_rel_pais_produto(spark: SparkSession, lake: Lake, id_execucao: str, modo: str) -> None:
    """Questão 01: total de vendas por país e produto."""
    df = _vendas_com_dimensoes(spark, lake).groupBy("pais", "produto").agg(
        F.sum("valor_total").cast("decimal(18,2)").alias("valor_total"),
        F.count("*").alias("qtd_vendas"),
        _valor_em_analise().alias("valor_em_analise"),
    ).orderBy("pais", "produto")
    _publicar_relatorio(spark, lake, df, "rel_vendas_pais_produto", id_execucao, modo)


def carregar_rel_tipo_cliente(spark: SparkSession, lake: Lake, id_execucao: str, modo: str) -> None:
    """Questão 02: total e quantidade de vendas por tipo de cliente."""
    df = _vendas_com_dimensoes(spark, lake).groupBy("tipo_cliente").agg(
        F.sum("valor_total").cast("decimal(18,2)").alias("valor_total"),
        F.count("*").alias("qtd_vendas"),
        F.sum("quantidade").alias("qtd_unidades"),
        (F.sum("valor_total") / F.count("*")).cast("decimal(18,2)").alias("ticket_medio"),
        _valor_em_analise().alias("valor_em_analise"),
    ).orderBy(F.desc("valor_total"))
    _publicar_relatorio(spark, lake, df, "rel_desempenho_tipo_cliente", id_execucao, modo)
