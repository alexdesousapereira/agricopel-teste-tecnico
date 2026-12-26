"""Carga da camada bronze: converte os arquivos da landing em Parquet, sem tratar os dados."""
import logging

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from . import controle
from .config import Lake

log = logging.getLogger("vendas_lakehouse")
PRIMEIRA_LINHA = {"csv": 2, "json": 1}  # no CSV, a linha 1 é o cabeçalho


def ler_landing(spark: SparkSession, lake: Lake, entidade: str, formato: str) -> DataFrame:
    """Lê todos os arquivos da entidade, com as colunas em texto e a origem de cada linha."""
    if formato not in PRIMEIRA_LINHA:
        raise ValueError(f"Formato inválido: {formato}. Use um de {tuple(PRIMEIRA_LINHA)}")
    arquivos = lake.caminho("landing", f"{entidade}/*/*.{formato}")
    if formato == "json":
        dados = spark.read.option("primitivesAsString", True).json(arquivos)
    else:
        # enforceSchema=False: a leitura falha se um arquivo tiver outro cabeçalho, em vez de trocar as colunas
        dados = spark.read.options(header=True, escape='"', enforceSchema=False).csv(arquivos)

    # Bloco e posição devolvem a ordem do arquivo, mesmo que o Spark o divida entre tarefas
    ordem = Window.partitionBy("_caminho").orderBy("_bloco", "_posicao")
    lote = F.regexp_extract("_caminho", r"/(\d{14})/[^/]+$", 1)
    nome = F.url_decode(F.regexp_replace("_arquivo", r"\+", "%2B"))  # o Spark devolve "a b.csv" como "a%20b.csv"
    return (
        dados.select("*", F.col("_metadata.file_path").alias("_caminho"), F.col("_metadata.file_name").alias("_arquivo"),
                     F.col("_metadata.file_block_start").alias("_bloco"),
                     F.monotonically_increasing_id().alias("_posicao"))
        .withColumn("_linha_origem", (F.row_number().over(ordem) + PRIMEIRA_LINHA[formato] - 1).cast("bigint"))
        .withColumn("_arquivo_origem", F.concat_ws("/", lote, nome))
        .withColumn("_dt_ingestao", F.to_timestamp(F.concat(lote, F.lit("+0000")), "yyyyMMddHHmmssxx"))  # lote em UTC
        .select(*dados.columns, "_arquivo_origem", "_linha_origem", "_dt_ingestao")
    )


def carregar(spark: SparkSession, lake: Lake, entidade: str, formato: str, id_execucao: str, modo: str) -> int:
    """Refaz a bronze da entidade com todos os arquivos da landing. Vale para os dois modos."""
    dados = ler_landing(spark, lake, entidade, formato)
    destino = lake.caminho("bronze", entidade)
    (dados.coalesce(1).sortWithinPartitions("_arquivo_origem", "_linha_origem")
     .write.mode("overwrite").parquet(destino))
    gravadas = spark.read.parquet(destino).count()
    controle.registrar_execucao(spark, lake, id_execucao, modo, "bronze", entidade, dados.count(), gravadas)
    return gravadas
