"""Testes de ponta a ponta: recorrência, idempotência e rastreabilidade."""
from decimal import Decimal

import pytest

from vendas_lakehouse import silver, validacao

TOTAL_CASE = Decimal("127931598.50")


def _total(ambiente) -> Decimal:
    return ambiente.fato().groupBy().sum("valor_total").collect()[0][0]


def test_reenvio_reprocesso_e_arquivo_sobreposto(ambiente):
    # Primeira carga: tudo entra
    ambiente.entregar("vendas.csv", ambiente.linhas)
    resumo, metricas = ambiente.executar()
    assert resumo == {"lidas": 700, "aceitas": 700, "rejeitadas": 0, "repetidas": 0}
    assert metricas["inseridas"] == 700 and _total(ambiente) == TOTAL_CASE

    # Sem arquivo novo, nada é processado
    resumo, metricas = ambiente.executar()
    assert resumo["lidas"] == 0 and metricas == {"inseridas": 0, "atualizadas": 0, "apagadas": 0}

    # Um arquivo com parte das linhas repetida não duplica vendas, e a repetição fica registrada
    ambiente.entregar("vendas_parcial.csv", ambiente.linhas[:10])
    resumo, metricas = ambiente.executar()
    assert resumo["repetidas"] == 10 and metricas["inseridas"] == 0
    assert _total(ambiente) == TOTAL_CASE

    # O arquivo inteiro reenviado, com outro nome, também não muda a fato
    ambiente.entregar("vendas_copia.csv", ambiente.linhas)
    resumo, metricas = ambiente.executar()
    assert resumo == {"lidas": 1410, "aceitas": 700, "rejeitadas": 0, "repetidas": 710}
    assert metricas == {"inseridas": 0, "atualizadas": 0, "apagadas": 0}

    # O reprocesso completo chega ao mesmo estado, sem regravar linhas
    _, metricas = ambiente.executar("completa")
    assert metricas == {"inseridas": 0, "atualizadas": 0, "apagadas": 0}
    assert ambiente.fato().count() == 700
    validacao.exigir_aprovacao(validacao.validar_gold(ambiente.spark, ambiente.lake))


def test_venda_atrasada_entra_no_mes_certo(ambiente):
    recentes = [linha for linha in ambiente.linhas if linha[8] == "2019"]
    atrasadas = [linha for linha in ambiente.linhas if linha[8] == "2018"]
    ambiente.entregar("vendas_1.csv", recentes)
    ambiente.executar()
    ambiente.entregar("vendas_2.csv", atrasadas)
    resumo, metricas = ambiente.executar()
    assert resumo["lidas"] == metricas["inseridas"] == len(atrasadas) == 175
    assert _total(ambiente) == TOTAL_CASE


def test_lote_ruim_nao_chega_a_gold_e_nao_some(ambiente):
    ambiente.entregar("vendas_1.csv", ambiente.linhas[:100])
    ambiente.executar()
    ruins = [[*linha[:5], "sem valor", *linha[6:]] for linha in ambiente.linhas[100:110]]
    ambiente.entregar("vendas_2.csv", ruins)
    with pytest.raises(silver.QualidadeInsuficiente, match="limite"):
        ambiente.executar(limite=0.01)
    assert ambiente.fato().count() == 100

    # O arquivo continua pendente. Aceito o limite, as linhas ruins ficam na tabela de rejeitadas
    resumo, _ = ambiente.executar(limite=1.0)
    assert resumo["rejeitadas"] == 10 and ambiente.fato().count() == 100
    validacao.exigir_aprovacao(validacao.validar_gold(ambiente.spark, ambiente.lake))


def test_validacao_reprova_gold_adulterada(ambiente):
    ambiente.entregar("vendas.csv", ambiente.linhas[:50])
    ambiente.executar()
    ambiente.spark.sql(
        f"DELETE FROM delta.`{ambiente.lake.caminho('gold', 'fato_vendas')}` WHERE linha_origem = 2")
    with pytest.raises(validacao.ValidacaoReprovada, match="silver = fato"):
        validacao.exigir_aprovacao(validacao.validar_gold(ambiente.spark, ambiente.lake))
