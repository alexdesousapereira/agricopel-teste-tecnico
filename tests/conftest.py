"""Recursos comuns dos testes. Os testes executam os próprios notebooks, com os parâmetros da planilha."""
import csv
import json
import shutil
from pathlib import Path

import pytest

from sessao_local import criar_spark
from simular_datafactory import carregar_landing, ler_orquestrador, parametros_do_notebook

RAIZ = Path(__file__).resolve().parents[1]
ORQUESTRADOR = RAIZ / "orquestrador" / "Orquestrador.xlsx"


@pytest.fixture(scope="session")
def spark():
    sessao = criar_spark("testes")
    # Com tabelas tão pequenas, compilar cada consulta demora mais que executá-la
    sessao.conf.set("spark.sql.codegen.wholeStage", "false")
    sessao.conf.set("spark.sql.codegen.factoryMode", "NO_CODEGEN")
    yield sessao
    sessao.stop()


class _Widgets:
    def __init__(self, parametros: dict[str, str]) -> None:
        self._valores = parametros

    def text(self, nome: str, padrao: str = "") -> None:
        self._valores = {nome: padrao, **self._valores}

    def get(self, nome: str) -> str:
        return self._valores[nome]


class _DbUtils:
    def __init__(self, parametros: dict[str, str]) -> None:
        self.widgets = _Widgets(parametros)


class Ambiente:
    """Um lake temporário com pasta de entrada própria."""

    def __init__(self, spark, pasta: Path) -> None:
        self.spark, self.origem, self.raiz = spark, pasta / "entrada", pasta / "lake"
        self.origem.mkdir()
        self.numero = 0
        with open(RAIZ / "dados" / "vendas.csv", encoding="utf-8", newline="") as arquivo:
            self.cabecalho, *self.linhas = list(csv.reader(arquivo))
        for nome in ("clientes.json", "produtos.csv"):
            shutil.copy(RAIZ / "dados" / nome, self.origem)

    def entregar(self, nome: str, linhas: list[list[str]], cabecalho: list[str] | None = None) -> None:
        with open(self.origem / nome, "w", encoding="utf-8", newline="") as arquivo:
            csv.writer(arquivo).writerows([cabecalho or self.cabecalho, *linhas])

    def rodar_notebook(self, nome: str, parametros: dict[str, str]) -> dict:
        """Executa as células de código em ordem e devolve as variáveis do notebook."""
        texto = (RAIZ / "databricks" / "notebooks" / f"{nome}.ipynb").read_text(encoding="utf-8")
        parametros = {"base_path": f"{self.raiz}/{{camada}}", **parametros}
        variaveis = {"spark": self.spark, "dbutils": _DbUtils(parametros), "display": lambda df: None}
        for celula in json.loads(texto)["cells"]:
            if celula["cell_type"] == "code":
                exec(compile("".join(celula["source"]), f"{nome} [{celula['id']}]", "exec"), variaveis)
        return variaveis

    def executar(self, modo: str = "incremental", abas=("Bronze", "Silver", "Gold"), **trocas: str) -> dict[str, dict]:
        """Roda o pipeline na ordem da planilha. Devolve as variáveis de cada notebook, por tabela de destino."""
        self.numero += 1
        carregar_landing(self.origem, self.raiz, ORQUESTRADOR, f"2026010100000{self.numero}")
        for arquivo in self.origem.iterdir():  # o Data Factory esvazia a entrada depois da cópia
            arquivo.unlink()
        resultado = {}
        for aba in abas:
            for item in ler_orquestrador(ORQUESTRADOR, aba):
                parametros = parametros_do_notebook(aba, {**item, **trocas}, f"exec-{self.numero}", modo)
                notebook = item["Notebook"].rsplit("/", 1)[1]
                resultado[f"{item['TargetStorage']}.{item['TargetTable']}"] = self.rodar_notebook(notebook, parametros)
        return resultado

    def ler(self, tabela: str):
        formato = "delta" if tabela.startswith(("gold", "controle")) else "parquet"
        return self.spark.read.format(formato).load(f"{self.raiz}/{tabela}")


@pytest.fixture
def ambiente(spark, tmp_path) -> Ambiente:
    return Ambiente(spark, tmp_path)
