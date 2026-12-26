"""Testes do notebook da bronze: conversão sem perda, origem de cada linha e carga incremental."""
from datetime import datetime, timezone

import pytest

BRONZE = ("Bronze",)


def test_arquivo_do_case_chega_igual_e_em_ordem(ambiente):
    ambiente.entregar("vendas 1.csv", ambiente.linhas)
    # Partições pequenas obrigam o Spark a dividir o arquivo: a numeração não pode depender disso
    ambiente.spark.conf.set("spark.sql.files.maxPartitionBytes", 20000)
    try:
        ambiente.executar(abas=BRONZE)
    finally:
        ambiente.spark.conf.unset("spark.sql.files.maxPartitionBytes")
    linhas = ambiente.ler("bronze/vendas").orderBy("_linha_origem").collect()
    assert [[r[c] for c in ambiente.cabecalho] for r in linhas] == [[v or None for v in li] for li in ambiente.linhas]
    assert [r._linha_origem for r in linhas] == list(range(2, 702))
    assert {r._arquivo_origem for r in linhas} == {"20260101000001/vendas 1.csv"}
    assert linhas[0]._dt_ingestao.timestamp() == datetime(2026, 1, 1, 0, 0, 1, tzinfo=timezone.utc).timestamp()
    clientes = ambiente.ler("bronze/clientes").orderBy("_linha_origem").first()
    assert (clientes.tipo_cliente, clientes.pais, clientes._linha_origem) == ("Governo", "Canadá", 1)


def test_incremental_le_so_o_lote_novo_e_repetir_nao_duplica(ambiente):
    ambiente.entregar("vendas_a.csv", ambiente.linhas[:5])
    assert ambiente.executar(abas=BRONZE)["bronze.vendas"]["lidas"] == 5
    ambiente.entregar("vendas_b.csv", ambiente.linhas[5:8])
    assert ambiente.executar(abas=BRONZE)["bronze.vendas"]["lidas"] == 3
    assert ambiente.executar(abas=BRONZE)["bronze.vendas"]["lidas"] == 0

    # Sem o registro de controle, como em uma falha antes do último passo, os mesmos lotes são refeitos
    ambiente.spark.sql(f"DELETE FROM delta.`{ambiente.raiz}/controle/execucoes`")
    assert ambiente.executar(abas=BRONZE)["bronze.vendas"]["lidas"] == 8
    assert ambiente.ler("bronze/vendas").count() == 8


def test_cabecalho_diferente_interrompe_a_carga(ambiente):
    ambiente.entregar("vendas_a.csv", ambiente.linhas[:1])
    ambiente.entregar("vendas_b.csv", [ambiente.linhas[0][::-1]], ambiente.cabecalho[::-1])
    with pytest.raises(Exception, match="(?i)header"):
        ambiente.executar(abas=BRONZE)
