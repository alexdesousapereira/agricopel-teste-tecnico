"""Controle de carga e auditoria, em tabelas Delta na camada ``controle``."""
import logging
from datetime import datetime, timezone

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from .config import Lake

log = logging.getLogger("vendas_lakehouse")

ESQUEMA_ARQUIVOS = "etapa string, entidade string, arquivo string, id_execucao string, processado_em timestamp"
ESQUEMA_EXECUCOES = (
    "id_execucao string, modo string, camada string, tabela string, linhas_lidas bigint, "
    "linhas_gravadas bigint, linhas_rejeitadas bigint, linhas_repetidas bigint, registrado_em timestamp"
)


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _anexar(spark: SparkSession, caminho: str, linhas: list[tuple], esquema: str) -> None:
    spark.createDataFrame(linhas, esquema).coalesce(1).write.format("delta").mode("append").save(caminho)


def arquivos_pendentes(spark: SparkSession, lake: Lake, etapa: str, entidade: str) -> list[str]:
    """Arquivos da bronze que a etapa ainda não concluiu.

    Comparar com o que foi concluído, e não com a maior data, garante que vendas atrasadas e
    execuções interrompidas entrem na próxima carga.
    """
    recebidos = (
        spark.read.parquet(lake.caminho("bronze", entidade)).select(F.col("_arquivo_origem").alias("arquivo")).distinct())
    caminho = lake.caminho("controle", "arquivos_processados")
    if DeltaTable.isDeltaTable(spark, caminho):
        concluidos = spark.read.format("delta").load(caminho).where(
            (F.col("etapa") == etapa) & (F.col("entidade") == entidade))
        recebidos = recebidos.join(concluidos, "arquivo", "left_anti")
    return sorted(linha.arquivo for linha in recebidos.collect())


def concluir_arquivos(
    spark: SparkSession, lake: Lake, etapa: str, entidade: str, arquivos: list[str], id_execucao: str
) -> None:
    """Marca os arquivos como concluídos. Deve ser a última ação da etapa."""
    if arquivos:
        _anexar(spark, lake.caminho("controle", "arquivos_processados"),
                [(etapa, entidade, a, id_execucao, _agora()) for a in arquivos], ESQUEMA_ARQUIVOS)


def registrar_execucao(
    spark: SparkSession, lake: Lake, id_execucao: str, modo: str, camada: str, tabela: str,
    lidas: int, gravadas: int, rejeitadas: int = 0, repetidas: int = 0,
) -> None:
    """Grava as contagens da etapa para monitoramento e evidência."""
    log.info("%s.%s: lidas=%s gravadas=%s rejeitadas=%s repetidas=%s",
             camada, tabela, lidas, gravadas, rejeitadas, repetidas)
    _anexar(spark, lake.caminho("controle", "execucoes"),
            [(id_execucao, modo, camada, tabela, lidas, gravadas, rejeitadas, repetidas, _agora())],
            ESQUEMA_EXECUCOES)


def execucoes(spark: SparkSession, lake: Lake, id_execucao: str) -> DataFrame:
    """Contagens registradas por uma execução."""
    return (spark.read.format("delta").load(lake.caminho("controle", "execucoes"))
            .where(F.col("id_execucao") == id_execucao).orderBy("registrado_em"))
