"""Simula, no Jupyter local, os objetos que o Databricks injeta nos notebooks."""
import os

from sessao_local import criar_spark


class _Widgets:
    """Lê os parâmetros do notebook de variáveis de ambiente (PARAM_<nome>)."""

    def __init__(self) -> None:
        self._padroes: dict[str, str] = {}

    def text(self, nome: str, padrao: str = "", rotulo: str = "") -> None:
        self._padroes[nome] = padrao

    def get(self, nome: str) -> str:
        return os.environ.get(f"PARAM_{nome}", self._padroes[nome])


class _Notebook:
    @staticmethod
    def exit(valor: str) -> None:
        print(f"[notebook.exit] {valor}")


class _DbUtils:
    widgets = _Widgets()
    notebook = _Notebook()


def display(df, linhas: int = 50) -> None:
    """Mostra um DataFrame do Spark como tabela."""
    import pandas as pd
    from IPython.display import display as mostrar

    # collect() em vez de toPandas(): no PySpark 3.5, toPandas() depende do distutils, fora do Python 3.12
    pd.set_option("display.max_colwidth", 80)
    mostrar(pd.DataFrame([linha.asDict() for linha in df.limit(linhas).collect()], columns=df.columns))


dbutils = _DbUtils()
spark = criar_spark("notebook")
