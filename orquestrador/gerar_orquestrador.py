"""Gera o Orquestrador.xlsx, lido pelas atividades Lookup do Data Factory.

As células guardam valores, e não fórmulas: o Lookup lê o último valor calculado, que não existe
em um arquivo gerado por código. Uso: python orquestrador/gerar_orquestrador.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ENTIDADES = [("clientes", "json"), ("produtos", "csv"), ("vendas", "csv")]
PASTA_NOTEBOOKS = "/Shared/vendas-lakehouse/databricks/notebooks/"
COLUNAS_NOTEBOOK = ["Ordem", "SourceStorage", "SourceTables", "TargetStorage", "TargetTable", "TargetFormat",
                    "TargetMode", "TargetKey", "Notebook", "Flag"]


def _notebooks(camada: str, formato: str, linhas: list[tuple]) -> tuple[list[str], list[tuple]]:
    """Uma linha por tabela, na ordem de execução."""
    return COLUNAS_NOTEBOOK, [
        (ordem, origem, tabelas, camada, destino, formato, modo, chave, PASTA_NOTEBOOKS + notebook, 1)
        for ordem, (origem, tabelas, destino, modo, chave, notebook) in enumerate(linhas, 1)]


ABAS = {
    "Landing": (
        ["SourceStorage", "SourceFolder", "TargetStorage", "TargetFolder", "TargetFormat", "Flag"],
        [("entrada", e, "landing", e, f, 1) for e, f in ENTIDADES],
    ),
    "Bronze": (
        ["SourceStorage", "SourceFolder", "SourceFormat", "TargetStorage", "TargetTable", "TargetFormat",
         "TargetMode", "Flag"],
        [("landing", e, f, "bronze", e, "parquet", "overwrite", 1) for e, f in ENTIDADES],
    ),
    "Silver": _notebooks("silver", "parquet", [
        ("bronze", "clientes", "clientes", "overwrite", "tipo_cliente+pais", "001 Silver Clientes"),
        ("bronze", "produtos", "produtos", "overwrite", "produto+preco_unitario", "002 Silver Produtos"),
        ("bronze", "vendas|clientes|produtos", "vendas", "overwrite_particao", "id_venda", "003 Silver Vendas"),
    ]),
    "Gold": _notebooks("gold", "delta", [
        ("silver", "clientes|vendas", "dim_cliente", "merge", "sk_cliente", "004 Gold Dim Cliente"),
        ("silver", "produtos|vendas", "dim_produto", "merge", "sk_produto", "005 Gold Dim Produto"),
        ("silver", "vendas", "dim_calendario", "merge", "sk_data", "006 Gold Dim Calendario"),
        ("silver", "vendas", "fato_vendas", "merge", "id_venda", "007 Gold Fato Vendas"),
        ("gold", "fato_vendas|dim_cliente|dim_produto", "rel_vendas_pais_produto", "overwrite", "pais+produto",
         "008 Gold Rel Pais Produto"),
        ("gold", "fato_vendas|dim_cliente|dim_produto", "rel_desempenho_tipo_cliente", "overwrite", "tipo_cliente",
         "009 Gold Rel Tipo Cliente"),
        ("gold", "todas", "validacoes", "append", "id_execucao+teste", "010 Validacao Gold"),
    ]),
}

DICIONARIO = [
    ("Aba", "Coluna", "Significado"),
    ("Todas", "Flag", "1 processa a linha e 0 a ignora, sem alterar o pipeline"),
    ("Todas", "SourceStorage / TargetStorage", "Container do ADLS Gen2"),
    ("Landing", "SourceFolder", "Pasta da entidade no container de entrada. Todos os arquivos dela são movidos"),
    ("Bronze", "SourceFormat", "csv ou json. Define o data flow usado"),
    ("Silver e Gold", "Ordem", "Sequência de execução. Mantenha as linhas nesta ordem"),
    ("Silver e Gold", "SourceTables", "Tabelas lidas, separadas por |"),
    ("Silver e Gold", "Notebook", "Um notebook por tabela, com o caminho no workspace do Databricks"),
    ("Todas", "TargetFormat, TargetMode e TargetKey", "Informativas: a regra está no notebook ou no data flow"),
]


def _escrever(aba, linhas: list[tuple]) -> None:
    for linha in linhas:
        aba.append(linha)
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="1F4E78")
        celula.alignment = Alignment(vertical="center")
    for indice, coluna in enumerate(aba.columns, 1):
        aba.column_dimensions[get_column_letter(indice)].width = max(len(str(c.value)) for c in coluna) + 3
    aba.freeze_panes = "A2"
    aba.auto_filter.ref = aba.dimensions


def gerar(destino: Path) -> None:
    pasta = Workbook()
    pasta.remove(pasta.active)
    for nome, (colunas, linhas) in ABAS.items():
        _escrever(pasta.create_sheet(nome), [tuple(colunas), *linhas])
    _escrever(pasta.create_sheet("Dicionario"), DICIONARIO)
    pasta.save(destino)


if __name__ == "__main__":
    gerar(Path(__file__).with_name("Orquestrador.xlsx"))
