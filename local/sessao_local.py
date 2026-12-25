"""Sessão Spark com Delta para execução local e testes."""
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession


def criar_spark(nome: str) -> SparkSession:
    """Cria a sessão com poucas partições de shuffle, adequadas ao volume local."""
    construtor = (
        SparkSession.builder.appName(nome)
        .master("local[2]")
        .config("spark.driver.memory", "1g")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.databricks.delta.snapshotPartitions", "2")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.sql.session.timeZone", "America/Sao_Paulo")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    )
    spark = configure_spark_with_delta_pip(construtor).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark
