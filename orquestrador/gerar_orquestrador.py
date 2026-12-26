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
VAZIO = "-"  # nenhuma célula fica em branco: o Lookup do Data Factory omite as vazias, e a expressão falharia


def _tabela(colunas: str, linhas: list[tuple]) -> tuple[list[str], list[tuple]]:
    """Acrescenta a ordem, o caminho do notebook e a Flag, comuns às abas Bronze, Silver e Gold."""
    return ["Ordem", *colunas.split(), "Notebook", "Flag"], [
        (ordem, *valores, PASTA_NOTEBOOKS + notebook, 1) for ordem, (*valores, notebook) in enumerate(linhas, 1)]


ABAS = {
    "Landing": (
        ["SourceStorage", "SourceFolder", "TargetStorage", "TargetFolder", "TargetFormat", "Flag"],
        [("landing", f"entrada/{e}", "landing", e, f, 1) for e, f in ENTIDADES],
    ),
    "Bronze": _tabela(
        "SourceStorage SourceFolder SourceFormat TargetStorage TargetTable TargetFormat TargetMode",
        [("landing", e, f, "bronze", e, "parquet", "overwrite", "001 Bronze")
         for e, f in ENTIDADES]),
    "Silver": _tabela(
        "SourceStorage SourceTables SourceLoad SourceFilter FilterDays "
        "TargetStorage TargetTable TargetFormat TargetMode TargetKey PartitionBy RejectLimit",
        [("bronze", "clientes", "full", VAZIO, VAZIO, "silver", "clientes", "delta", "overwrite", "tipo_cliente|pais",
          VAZIO, VAZIO, "002 Silver Clientes"),
         ("bronze", "produtos", "full", VAZIO, VAZIO, "silver", "produtos", "delta", "overwrite", "produto|preco_unitario",
          VAZIO, VAZIO, "003 Silver Produtos"),
         ("bronze", "vendas|clientes|produtos", "incremental", "data_venda", 3, "silver", "vendas", "delta",
          "merge", "id_venda", "ano|mes", "0.05", "004 Silver Vendas")]),
    "Gold": _tabela(
        "SourceStorage SourceTables SourceLoad SourceFilter FilterDays "
        "TargetStorage TargetTable TargetFormat TargetMode TargetKey",
        [("silver", "clientes|vendas", "full", VAZIO, VAZIO, "gold", "dim_cliente", "delta", "overwrite",
          "sk_cliente", "005 Gold Dim Cliente"),
         ("silver", "produtos|vendas", "full", VAZIO, VAZIO, "gold", "dim_produto", "delta", "overwrite",
          "sk_produto", "006 Gold Dim Produto"),
         ("silver", "vendas", "full", VAZIO, VAZIO, "gold", "dim_calendario", "delta", "overwrite",
          "sk_data", "007 Gold Dim Calendario"),
         ("silver", "vendas", "incremental", "data_venda", 3, "gold", "fato_vendas", "delta", "merge",
          "id_venda", "008 Gold Fato Vendas"),
         ("gold", "fato_vendas|dim_cliente|dim_produto", "full", VAZIO, VAZIO, "gold", "rel_vendas_pais_produto", "delta",
          "overwrite", "pais|produto", "009 Gold Rel Pais Produto"),
         ("gold", "fato_vendas|dim_cliente", "full", VAZIO, VAZIO, "gold", "rel_desempenho_tipo_cliente", "delta",
          "overwrite", "tipo_cliente", "010 Gold Rel Tipo Cliente"),
         ("gold", "todas", "full", VAZIO, VAZIO, "controle", "validacoes", "delta", "append", "id_execucao|teste",
          "011 Validacao Gold")]),
}

DICIONARIO = [
    ("Aba", "Coluna", "Significado"),
    ("Todas", "Flag", "1 processa a linha e 0 a ignora, sem alterar o pipeline"),
    ("Todas", "SourceStorage / TargetStorage", "Container do ADLS Gen2"),
    ("Landing e Bronze", "SourceFolder", "Pasta da entidade no container de origem. Os arquivos novos chegam em landing/entrada"),
    ("Bronze", "SourceFormat", "csv ou json"),
    ("Bronze, Silver e Gold", "Ordem", "Sequência de execução. Mantenha as linhas nesta ordem"),
    ("Silver e Gold", "SourceLoad",
     "incremental lê só as vendas recentes; full lê tudo. Com p_modo = completa, todas viram full"),
    ("Silver e Gold", "SourceFilter", "Coluna de data usada na carga incremental"),
    ("Silver e Gold", "FilterDays", "Dias que a carga incremental volta, a partir da maior data já gravada no destino"),
    ("Silver e Gold", "SourceTables", "Tabelas lidas, separadas por |"),
    ("Bronze, Silver e Gold", "TargetTable e TargetFormat", "Nome e formato da tabela gravada"),
    ("Bronze, Silver e Gold", "TargetMode",
     "overwrite troca a tabela, append acrescenta linhas e merge atualiza as existentes e insere as novas"),
    ("Silver e Gold", "TargetKey", "Chave da tabela, com as colunas separadas por |"),
    ("Silver", "PartitionBy", "Colunas de partição, separadas por |"),
    ("Silver", "RejectLimit", "Fração máxima de vendas rejeitadas. Acima dela, a gold não é atualizada"),
    ("Bronze, Silver e Gold", "Notebook", "Caminho no Databricks. Único na bronze e um por tabela na silver e na gold"),
    ("Todas", "-", "Não se aplica a esta linha"),
]


def _escrever(aba, linhas: list[tuple]) -> None:
    for linha in linhas:
        aba.append(linha)
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="1F4E78")
        celula.alignment = Alignment(vertical="center")
    for indice, coluna in enumerate(aba.columns, 1):
        aba.column_dimensions[get_column_letter(indice)].width = min(max(len(str(c.value)) for c in coluna) + 3, 110)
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
