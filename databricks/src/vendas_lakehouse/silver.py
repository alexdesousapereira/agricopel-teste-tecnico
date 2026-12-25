"""Carga da camada silver, em Parquet."""
import logging

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from . import controle, regras
from .config import Lake

log = logging.getLogger("vendas_lakehouse")
MODOS = ("incremental", "completa")


class QualidadeInsuficiente(RuntimeError):
    """O lote passou do limite de rejeição e não deve chegar à gold."""


def validar_modo(modo: str) -> str:
    if modo not in MODOS:
        raise ValueError(f"Modo inválido: {modo}. Use um de {MODOS}")
    return modo


def carregar_cadastro(spark: SparkSession, lake: Lake, entidade: str, id_execucao: str, modo: str) -> int:
    """Refaz o cadastro com todos os arquivos já recebidos. O volume é pequeno e não justifica incremental."""
    tratar = {"clientes": regras.tratar_clientes, "produtos": regras.tratar_produtos}[entidade]
    bronze = spark.read.parquet(lake.caminho("bronze", entidade))
    destino = lake.caminho("silver", entidade)
    tratar(bronze).coalesce(1).write.mode("overwrite").parquet(destino)
    gravadas = spark.read.parquet(destino).count()
    controle.registrar_execucao(spark, lake, id_execucao, modo, "silver", entidade, bronze.count(), gravadas)
    return gravadas


def _meses(df: DataFrame) -> list[tuple[int, int]]:
    return sorted((linha.ano, linha.mes) for linha in df.select("ano", "mes").distinct().collect())


def filtro_meses(meses: list[tuple[int, int]]):
    """Condição sobre as colunas de partição, para o Spark ler só os meses pedidos."""
    condicao = F.lit(False)
    for ano, mes in meses:
        condicao = condicao | ((F.col("ano") == ano) & (F.col("mes") == mes))
    return condicao


def _gravar(df: DataFrame, destino: str, modo_particao: str) -> None:
    (df.repartition("ano", "mes").sortWithinPartitions("_arquivo_origem", "_linha_origem")
     .write.mode("overwrite").option("partitionOverwriteMode", modo_particao)
     .partitionBy("ano", "mes").parquet(destino))


def carregar_vendas(
    spark: SparkSession, lake: Lake, id_execucao: str, modo: str = "incremental", limite_rejeicao: float = 0.05
) -> dict[str, int]:
    """Refaz na silver os meses tocados por arquivos novos, ou todos no modo ``completa``.

    Cada mês é recalculado a partir da bronze inteira daquele mês. Por isso, repetir a carga
    chega ao mesmo resultado e a deduplicação enxerga os arquivos anteriores.
    """
    validar_modo(modo)
    pendentes = {e: controle.arquivos_pendentes(spark, lake, "silver", e) for e in ("vendas", "clientes", "produtos")}
    tipado = regras.tipar_vendas(spark.read.parquet(lake.caminho("bronze", "vendas")))

    # Um cadastro novo pode mudar os alertas de qualquer mês
    tudo = modo == "completa" or bool(pendentes["clientes"] or pendentes["produtos"])
    escopo = tipado if tudo else tipado.where(F.col("_arquivo_origem").isin(pendentes["vendas"]))
    meses = _meses(escopo)
    if not meses:
        log.info("Nenhum arquivo novo: silver.vendas não muda")
        controle.registrar_execucao(spark, lake, id_execucao, modo, "silver", "vendas", 0, 0)
        return {"lidas": 0, "aceitas": 0, "rejeitadas": 0, "repetidas": 0}

    entrada = tipado if tudo else tipado.where(filtro_meses(meses))
    tratado = regras.tratar_vendas(
        entrada,
        spark.read.parquet(lake.caminho("silver", "clientes")),
        spark.read.parquet(lake.caminho("silver", "produtos")),
    ).cache()  # lido três vezes: contagem, aceitas e rejeitadas
    aceitas, rejeitadas = regras.separar_vendas(tratado)

    particao = "static" if tudo else "dynamic"
    destino_ok, destino_rej = (lake.caminho("silver", t) for t in ("vendas", "vendas_rejeitadas"))
    _gravar(aceitas, destino_ok, particao)
    _gravar(rejeitadas, destino_rej, particao)

    # Conciliação contra o que foi realmente gravado, e não contra o DataFrame em memória
    gravadas = spark.read.schema(aceitas.schema).parquet(destino_ok).where(filtro_meses(meses)).count()
    rejeitado = spark.read.schema(rejeitadas.schema).parquet(destino_rej).where(filtro_meses(meses))
    total_rej = rejeitado.count()
    repetidas = rejeitado.where(F.array_contains("motivos_rejeicao", "R08")).count()
    lidas = entrada.count()
    tratado.unpersist()
    resumo = {"lidas": lidas, "aceitas": gravadas, "rejeitadas": total_rej - repetidas, "repetidas": repetidas}
    controle.registrar_execucao(
        spark, lake, id_execucao, modo, "silver", "vendas", lidas, gravadas, resumo["rejeitadas"], repetidas)

    if lidas != gravadas + total_rej:
        raise QualidadeInsuficiente(f"Vendas perdidas entre bronze e silver: {resumo}")
    if resumo["rejeitadas"] > limite_rejeicao * lidas:
        raise QualidadeInsuficiente(f"Rejeição acima do limite de {limite_rejeicao:.0%}: {resumo}")

    for entidade, arquivos in pendentes.items():
        controle.concluir_arquivos(spark, lake, "silver", entidade, arquivos, id_execucao)
    return resumo
