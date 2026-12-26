"""Recursos comuns dos testes. As linhas usam o formato e os valores dos arquivos do case."""
import csv
import shutil
from pathlib import Path

import pytest

from sessao_local import criar_spark
from simular_datafactory import carregar_landing, ler_orquestrador
from vendas_lakehouse import bronze, gold, silver
from vendas_lakehouse.config import Lake

RAIZ = Path(__file__).resolve().parents[1]
ORQUESTRADOR = RAIZ / "orquestrador" / "Orquestrador.xlsx"


@pytest.fixture(scope="session")
def spark():
    sessao = criar_spark("testes")
    yield sessao
    sessao.stop()


class Ambiente:
    """Um lake temporário com pasta de entrada própria."""

    def __init__(self, spark, pasta: Path) -> None:
        self.spark, self.origem, self.raiz = spark, pasta / "entrada", pasta / "lake"
        self.origem.mkdir()
        self.lake = Lake(f"{self.raiz}/{{camada}}")
        self.numero = 0
        with open(RAIZ / "dados" / "vendas.csv", encoding="utf-8", newline="") as arquivo:
            self.cabecalho, *self.linhas = list(csv.reader(arquivo))
        for nome in ("clientes.json", "produtos.csv"):
            shutil.copy(RAIZ / "dados" / nome, self.origem)

    def entregar(self, nome: str, linhas: list[list[str]]) -> None:
        with open(self.origem / nome, "w", encoding="utf-8", newline="") as arquivo:
            csv.writer(arquivo).writerows([self.cabecalho, *linhas])

    def ingerir(self) -> str:
        self.numero += 1
        carregar_landing(self.origem, self.raiz, ORQUESTRADOR, f"2026010100000{self.numero}")
        for item in ler_orquestrador(ORQUESTRADOR, "Bronze"):
            bronze.carregar(self.spark, self.lake, item["TargetTable"], item["SourceFormat"], f"exec-{self.numero}", "incremental")
        for arquivo in self.origem.iterdir():  # o Data Factory esvazia a entrada depois da cópia
            arquivo.unlink()
        return f"exec-{self.numero}"

    def executar(self, modo: str = "incremental", limite: float = 1.0) -> tuple[dict, dict]:
        execucao = self.ingerir()
        for entidade in ("clientes", "produtos"):
            silver.carregar_cadastro(self.spark, self.lake, entidade, execucao, modo)
        resumo = silver.carregar_vendas(self.spark, self.lake, execucao, modo, limite)
        for carregar in (gold.carregar_dim_cliente, gold.carregar_dim_produto, gold.carregar_dim_calendario):
            carregar(self.spark, self.lake, execucao, modo)
        metricas = gold.carregar_fato(self.spark, self.lake, execucao, modo)
        gold.carregar_rel_pais_produto(self.spark, self.lake, execucao, modo)
        gold.carregar_rel_tipo_cliente(self.spark, self.lake, execucao, modo)
        return resumo, metricas

    def fato(self):
        return self.spark.read.format("delta").load(self.lake.caminho("gold", "fato_vendas"))


@pytest.fixture
def ambiente(spark, tmp_path) -> Ambiente:
    return Ambiente(spark, tmp_path)
