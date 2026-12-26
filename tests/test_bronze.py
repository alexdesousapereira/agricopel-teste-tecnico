"""Testes da bronze: conversão sem perda e origem de cada linha."""
from datetime import datetime, timezone

import pytest

from vendas_lakehouse import bronze
from vendas_lakehouse.config import Lake

LOTE = "20260101080000"


@pytest.fixture
def landing(tmp_path):
    def _gravar(entidade: str, nome: str, texto: str, lote: str = LOTE) -> Lake:
        pasta = tmp_path / "landing" / entidade / lote
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / nome).write_text(texto, encoding="utf-8", newline="")
        return Lake(f"{tmp_path}/{{camada}}")

    return _gravar


def test_csv_mantem_o_texto_e_numera_por_arquivo(spark, landing):
    landing("vendas", "vendas 1.csv", 'produto,valor\n A ,"R$ 1.000,00"\nB,2.0\n')
    lake = landing("vendas", "vendas_2.csv", "produto,valor\nC,3.10\n", "20260102080000")
    linhas = bronze.ler_landing(spark, lake, "vendas", "csv").orderBy("_arquivo_origem", "_linha_origem").collect()
    assert [(r.produto, r.valor, r._arquivo_origem, r._linha_origem) for r in linhas] == [
        (" A ", "R$ 1.000,00", f"{LOTE}/vendas 1.csv", 2), ("B", "2.0", f"{LOTE}/vendas 1.csv", 3),
        ("C", "3.10", "20260102080000/vendas_2.csv", 2)]
    assert linhas[0]._dt_ingestao.timestamp() == datetime(2026, 1, 1, 8, tzinfo=timezone.utc).timestamp()


def test_json_vira_texto_e_comeca_na_linha_1(spark, landing):
    lake = landing("clientes", "clientes.json", '{"pais":"Canadá","n":2.470}\n{"pais":"Chile","n":3}\n')
    linhas = bronze.ler_landing(spark, lake, "clientes", "json").orderBy("_linha_origem").collect()
    assert [(r.pais, r._linha_origem) for r in linhas] == [("Canadá", 1), ("Chile", 2)]
    assert all(isinstance(r.n, str) for r in linhas)


def test_ordem_se_mantem_quando_o_spark_divide_o_arquivo(spark, landing):
    lake = landing("vendas", "vendas.csv", "n\n" + "".join(f"{n}\n" for n in range(2, 3002)))
    spark.conf.set("spark.sql.files.maxPartitionBytes", 1000)
    try:
        dados = bronze.ler_landing(spark, lake, "vendas", "csv")
        assert spark.read.csv(lake.caminho("landing", "vendas/*/*.csv")).rdd.getNumPartitions() > 1
        assert dados.count() == 3000
        assert dados.where("cast(n as bigint) <> _linha_origem").count() == 0
    finally:
        spark.conf.unset("spark.sql.files.maxPartitionBytes")


def test_cabecalho_diferente_interrompe_a_carga(spark, landing):
    landing("vendas", "a.csv", "produto,valor\nA,1\n")
    lake = landing("vendas", "b.csv", "valor,produto\n1,A\n")
    with pytest.raises(Exception, match="(?i)header"):
        bronze.ler_landing(spark, lake, "vendas", "csv").collect()


def test_arquivo_do_case_chega_igual(ambiente):
    ambiente.entregar("vendas.csv", ambiente.linhas)
    ambiente.ingerir()
    tabela = ambiente.spark.read.parquet(ambiente.lake.caminho("bronze", "vendas"))
    assert tabela.columns[:len(ambiente.cabecalho)] == ambiente.cabecalho
    gravadas = [list(r)[:len(ambiente.cabecalho)] for r in tabela.orderBy("_linha_origem").collect()]
    assert gravadas == [[valor or None for valor in linha] for linha in ambiente.linhas]


def test_formato_desconhecido_e_recusado(spark, tmp_path):
    with pytest.raises(ValueError, match="Formato"):
        bronze.ler_landing(spark, Lake(f"{tmp_path}/{{camada}}"), "vendas", "xml")
