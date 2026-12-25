# Ambiente local equivalente ao Databricks Runtime 16.4 LTS (Spark 3.5 e Delta 3.3)
FROM python:3.12-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps \
    && rm -rf /var/lib/apt/lists/*

COPY local/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Baixa os JARs do Delta no build, para a execução não depender de internet
RUN python -c "from delta import configure_spark_with_delta_pip as c; from pyspark.sql import SparkSession as S; c(S.builder.master('local[1]')).getOrCreate().stop()"

# Define spark, dbutils e display nos notebooks, como o Databricks faz
COPY local/ipython_startup.py /root/.ipython/profile_default/startup/00-databricks.py

ENV PYTHONPATH=/projeto/databricks/src:/projeto/local PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TZ=America/Sao_Paulo
WORKDIR /projeto
