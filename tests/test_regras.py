"""Testes das regras de limpeza e qualidade, executadas pelos notebooks da bronze e da silver.

Cada caso é uma linha do mesmo arquivo. O preço de cada um é diferente, para um caso não interferir no outro.
"""
from decimal import Decimal

import pytest

BASE = {
    "produto": " Produto 1 ", "pais": "Canadá", "tipo_cliente": "Governo", "quantidade": "888.0",
    "preco_unitario": " R$ 20,00 ", "valor_total": " R$ 17.760,00 ", "data_venda": "01/01/2019",
    "mes": " Janeiro ", "ano": "2019",
}
QUANTIDADES = [("2.47", "2.470,00", 2470), ("1.513", "1.513,00", 1513), ("3.2", "3.200,00", 3200),
               ("888.0", "888,00", 888), ("2.0", "2,00", 2), ("2.0", "2.000,00", 2000)]
REJEITADAS = [
    ({"produto": "  "}, "R01"), ({"pais": ""}, "R02"), ({"tipo_cliente": " "}, "R03"),
    ({"data_venda": "31/02/2019"}, "R04"), ({"data_venda": "2019-01-01"}, "R04"),
    ({"preco_unitario": "grátis"}, "R05"), ({"preco_unitario": "R$ 20.00"}, "R05"), ({"valor_total": "R$ -5,00"}, "R06"),
    ({"quantidade": "500.0"}, "R07"), ({"quantidade": "abc"}, "R07"),
]


@pytest.fixture(scope="module")
def silver(spark, tmp_path_factory):
    """Roda os notebooks uma vez, com todos os casos. Devolve as linhas aceitas e as rejeitadas, por linha do arquivo."""
    from conftest import Ambiente

    ambiente = Ambiente(spark, tmp_path_factory.mktemp("regras"))
    casos = [
        {},                                                                                  # linha 2: válida
        {"quantidade": "1.619", "valor_total": " R$ 32.370,00 "},                            # 3: arredondada
        {"pais": "Peru", "produto": "Produto 9"},                                            # 4: fora do cadastro
        {"mes": " Abil ", "data_venda": "02/01/2019"},                                       # 5: mês errado
        {"data_venda": "03/01/2019"}, {"data_venda": "03/01/2019", "produto": "Produto 2"},  # 6 e 7: dois produtos
        {"data_venda": "04/01/2019"}, {"data_venda": "04/01/2019"},                          # 8 e 9: linhas idênticas
        *[{"quantidade": q, "preco_unitario": "R$ 1,00", "valor_total": f"R$ {v}"} for q, v, _ in QUANTIDADES],
        *[troca for troca, _ in REJEITADAS],
    ]
    ambiente.entregar("vendas.csv", [[{**BASE, **caso}[c] for c in ambiente.cabecalho] for caso in casos])
    ambiente.executar(abas=("Bronze", "Silver"), RejectLimit="1")
    return tuple({r._linha_origem: r for r in ambiente.ler(f"silver/{t}").collect()} for t in ("vendas", "vendas_rejeitadas"))


def test_linha_valida_sai_limpa(silver):
    linha = silver[0][2]
    assert (linha.produto, linha.quantidade, linha.valor_total) == ("Produto 1", 888, Decimal("17760.00"))
    assert (linha.trimestre, linha.nome_mes, linha.cliente_cadastrado, linha.alertas) == (1, "Janeiro", True, [])


def test_quantidade_arredondada_vira_alerta(silver):
    linha = silver[0][3]
    assert (linha.quantidade, linha.quantidade_calculada, linha.alertas) == (1619, Decimal("1618.5000"), ["A01"])


def test_alertas_de_cadastro_e_calendario(silver):
    assert silver[0][4].alertas == ["A02", "A03"] and silver[0][5].alertas == ["A04"]


def test_mesma_venda_em_dois_produtos_e_mantida_com_alerta(silver):
    assert silver[0][6].alertas == silver[0][7].alertas == ["A05"]


def test_linhas_identicas_no_mesmo_arquivo_sao_vendas_distintas(silver):
    primeira, segunda = silver[0][8], silver[0][9]
    assert primeira.id_venda != segunda.id_venda and segunda.alertas == ["A06"]


@pytest.mark.parametrize("posicao", range(len(QUANTIDADES)), ids=lambda n: "=".join(map(str, QUANTIDADES[n])))
def test_quantidade_recupera_o_separador_de_milhar(silver, posicao):
    assert silver[0][10 + posicao].quantidade == QUANTIDADES[posicao][2]


@pytest.mark.parametrize("posicao", range(len(REJEITADAS)), ids=lambda n: f"{REJEITADAS[n][1]}-{n}")
def test_linha_invalida_e_rejeitada_com_motivo(silver, posicao):
    numero = 10 + len(QUANTIDADES) + posicao
    assert numero not in silver[0]
    assert silver[1][numero].motivos_rejeicao == [REJEITADAS[posicao][1]] and silver[1][numero].id_venda is None
