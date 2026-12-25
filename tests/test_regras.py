"""Testes das regras de limpeza e qualidade."""
from datetime import datetime
from decimal import Decimal

import pytest

from vendas_lakehouse import regras

BASE = {
    "produto": " Produto 1 ", "pais": "Canadá", "tipo_cliente": "Governo", "quantidade": "888.0",
    "preco_unitario": " R$ 20,00 ", "valor_total": " R$ 17.760,00 ", "data_venda": "01/01/2019",
    "mes": " Janeiro ", "ano": "2019",
}
ESQUEMA = ", ".join(f"{c} string" for c in regras.COLUNAS_ORIGEM) + (
    ", _arquivo_origem string, _linha_origem bigint, _dt_ingestao timestamp")


@pytest.fixture(scope="module")
def tratar(spark):
    clientes = spark.createDataFrame([("Governo", "Canadá")], "tipo_cliente string, pais string")
    produtos = spark.createDataFrame(
        [("Produto 1", Decimal("20.00")), ("Produto 2", Decimal("20.00"))],
        "produto string, preco_unitario decimal(18,2)")

    def _tratar(*alteracoes: dict) -> list:
        linhas = []
        for n, alteracao in enumerate(alteracoes, 2):
            dados = {**BASE, **alteracao}
            arquivo = dados.pop("_arquivo", "1/vendas.csv")
            linhas.append((*[dados[c] for c in regras.COLUNAS_ORIGEM], arquivo, n,
                           datetime(2026, 1, int(arquivo[0]))))
        df = regras.tipar_vendas(spark.createDataFrame(linhas, ESQUEMA))
        return regras.tratar_vendas(df, clientes, produtos).orderBy("_linha_origem").collect()

    return _tratar


def test_linha_valida_sai_limpa_e_sem_marcas(tratar):
    linha = tratar({})[0]
    assert (linha.produto, linha.quantidade, linha.valor_total) == ("Produto 1", 888, Decimal("17760.00"))
    assert linha.motivos_rejeicao == [] and linha.alertas == []


def test_quantidade_recupera_o_separador_de_milhar(tratar):
    casos = [("2.47", "49.400,00", 2470), ("1.513", "30.260,00", 1513), ("3.2", "64.000,00", 3200),
             ("888.0", "17.760,00", 888), ("2.0", "40,00", 2), ("2.0", "40.000,00", 2000)]
    linhas = tratar(*[{"quantidade": q, "valor_total": f" R$ {v} "} for q, v, _ in casos])
    assert [linha.quantidade for linha in linhas] == [esperado for *_, esperado in casos]


def test_quantidade_arredondada_vira_alerta(tratar):
    linha = tratar({"quantidade": "1.619", "valor_total": " R$ 32.370,00 "})[0]
    assert (linha.quantidade, linha.quantidade_calculada) == (1619, Decimal("1618.5000"))
    assert linha.motivos_rejeicao == [] and linha.alertas == ["A01"]


@pytest.mark.parametrize("alteracao, motivo", [
    ({"produto": "  "}, "R01"), ({"pais": None}, "R02"), ({"tipo_cliente": ""}, "R03"),
    ({"data_venda": "31/02/2019"}, "R04"), ({"data_venda": "2019-01-01"}, "R04"),
    ({"preco_unitario": "grátis"}, "R05"), ({"valor_total": "R$ -5,00"}, "R06"),
    ({"quantidade": "500.0"}, "R07"), ({"quantidade": "abc"}, "R07"),
])
def test_linha_invalida_e_rejeitada_com_motivo(tratar, alteracao, motivo):
    linha = tratar(alteracao)[0]
    assert motivo in linha.motivos_rejeicao and linha.id_venda is None


def test_alertas_de_cadastro_e_calendario(tratar):
    fora, mes_errado = tratar({"pais": "Peru", "produto": "Produto 9"}, {"mes": " Abil "})
    assert fora.motivos_rejeicao == [] and fora.alertas == ["A02", "A03"]
    assert mes_errado.alertas == ["A04"]


def test_mesma_venda_em_dois_produtos_e_mantida_com_alerta(tratar):
    linhas = tratar({}, {"produto": "Produto 2"})
    assert all(linha.motivos_rejeicao == [] and linha.alertas == ["A05"] for linha in linhas)


def test_linhas_identicas_no_mesmo_arquivo_sao_vendas_distintas(tratar):
    primeira, segunda = tratar({}, {})
    assert primeira.id_venda != segunda.id_venda
    assert segunda.motivos_rejeicao == [] and segunda.alertas == ["A06"]


def test_mesma_linha_em_outro_arquivo_e_reenvio(tratar):
    original, reenvio = tratar({}, {"_arquivo": "2/vendas.csv", "valor_total": "R$ 17.760,00"})
    assert original.motivos_rejeicao == [] and reenvio.motivos_rejeicao == ["R08"]
    assert original.id_venda == reenvio.id_venda
