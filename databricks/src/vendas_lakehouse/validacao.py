"""Testes sobre os dados publicados na gold."""
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from .config import Lake
from .regras import ESQUEMA_REJEITADAS


class ValidacaoReprovada(RuntimeError):
    """Ao menos um teste da gold falhou."""


def validar_gold(spark: SparkSession, lake: Lake) -> DataFrame:
    """Compara gold, silver e bronze. Cada linha é um teste, com o esperado e o obtido."""
    def delta(tabela: str) -> DataFrame:
        return spark.read.format("delta").load(lake.caminho("gold", tabela))

    def soma(df: DataFrame, coluna: str = "valor_total"):
        return df.agg(F.sum(coluna)).collect()[0][0]

    fato = delta("fato_vendas").cache()
    silver = spark.read.parquet(lake.caminho("silver", "vendas"))
    # O esquema é explícito porque, sem rejeições, a pasta não tem arquivos para o Spark inferi-lo
    rejeitadas = spark.read.schema(ESQUEMA_REJEITADAS).parquet(lake.caminho("silver", "vendas_rejeitadas"))
    bronze = spark.read.parquet(lake.caminho("bronze", "vendas"))
    linhas, total = fato.count(), soma(fato)

    testes = [
        ("bronze = silver + rejeitadas", bronze.count(), silver.count() + rejeitadas.count()),
        ("linhas: silver = fato", silver.count(), linhas),
        ("valor_total: silver = fato", soma(silver), total),
        ("id_venda único na fato", linhas, fato.select("id_venda").distinct().count()),
        ("fato sem cliente órfão", 0, fato.join(delta("dim_cliente"), "sk_cliente", "left_anti").count()),
        ("fato sem produto órfão", 0, fato.join(delta("dim_produto"), "sk_produto", "left_anti").count()),
        ("fato sem data órfã", 0, fato.join(delta("dim_calendario"), "sk_data", "left_anti").count()),
        ("toda venda aponta para arquivo e linha da bronze", 0, fato.join(
            bronze.select(F.col("_arquivo_origem").alias("arquivo_origem"), F.col("_linha_origem").alias("linha_origem")),
            ["arquivo_origem", "linha_origem"], "left_anti").count()),
        ("relatório 01 soma o total da fato", total, soma(delta("rel_vendas_pais_produto"))),
        ("relatório 02 soma o total da fato", total, soma(delta("rel_desempenho_tipo_cliente"))),
        ("relatório 02 conta as vendas da fato", linhas, soma(delta("rel_desempenho_tipo_cliente"), "qtd_vendas")),
    ]
    fato.unpersist()
    return spark.createDataFrame(
        [(nome, str(esperado), str(obtido), esperado == obtido) for nome, esperado, obtido in testes],
        "teste string, esperado string, obtido string, aprovado boolean")


def exigir_aprovacao(resultado: DataFrame) -> None:
    """Interrompe a execução se algum teste reprovou, para a falha aparecer no Data Factory."""
    reprovados = [linha.teste for linha in resultado.where(~F.col("aprovado")).collect()]
    if reprovados:
        raise ValidacaoReprovada(f"Testes reprovados: {reprovados}")
