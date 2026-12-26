"""Testes de ponta a ponta: recorrência, idempotência e rastreabilidade."""
from decimal import Decimal

import pytest

TOTAL_CASE = Decimal("127931598.50")


def _resumo(resultado: dict) -> tuple[int, int, int, int]:
    silver = resultado["silver.vendas"]
    return silver["lidas"], silver["gravadas"], silver["rejeitadas"], silver["repetidas"]


def _total(ambiente) -> Decimal:
    return ambiente.ler("gold/fato_vendas").groupBy().sum("valor_total").collect()[0][0]


def test_reenvio_reprocesso_e_arquivo_sobreposto(ambiente):
    # Primeira carga: tudo entra. O próprio notebook 011 falha se a gold não conferir
    ambiente.entregar("vendas.csv", ambiente.linhas)
    resultado = ambiente.executar()
    assert _resumo(resultado) == (700, 700, 0, 0)
    assert resultado["gold.fato_vendas"]["gravadas"] == 700 and _total(ambiente) == TOTAL_CASE

    # Sem arquivo novo, nada é processado
    resultado = ambiente.executar()
    assert _resumo(resultado) == (0, 0, 0, 0) and resultado["gold.fato_vendas"]["lidas"] == 0

    # O arquivo inteiro reenviado, com outro nome, não duplica vendas, e a repetição fica registrada
    ambiente.entregar("vendas_copia.csv", ambiente.linhas)
    resultado = ambiente.executar()
    assert _resumo(resultado) == (1400, 700, 0, 700)
    assert resultado["gold.fato_vendas"]["gravadas"] == 0 and _total(ambiente) == TOTAL_CASE
    dimensoes = ("dim_cliente", "dim_produto", "dim_calendario")
    assert [resultado[f"gold.{d}"]["gravadas"] for d in dimensoes] == [0, 0, 0]

    # O reprocesso completo chega ao mesmo estado, sem regravar linhas
    resultado = ambiente.executar("completa")
    assert _resumo(resultado) == (1400, 700, 0, 700)
    assert resultado["gold.fato_vendas"]["gravadas"] == 0 and ambiente.ler("gold/fato_vendas").count() == 700


def test_venda_atrasada_refaz_so_o_mes_dela(ambiente):
    # Setembro de 2018 não tem vendas iguais em dois produtos, então nenhuma outra venda muda
    atrasada = next(linha for linha in ambiente.linhas if linha[6].endswith("/09/2018"))
    no_prazo = [linha for linha in ambiente.linhas if linha is not atrasada]
    mes = atrasada[6][3:]
    ambiente.entregar("vendas_1.csv", no_prazo)
    ambiente.executar()
    ambiente.entregar("vendas_2.csv", [atrasada])
    resultado = ambiente.executar()
    assert _resumo(resultado)[0] == sum(linha[6][3:] == mes for linha in ambiente.linhas) < 700
    assert resultado["gold.fato_vendas"]["gravadas"] == 1 and _total(ambiente) == TOTAL_CASE


def test_par_em_outro_arquivo_atualiza_o_alerta_da_venda_antiga(ambiente):
    primeira = ambiente.linhas[0]
    ambiente.entregar("vendas_1.csv", [primeira])
    ambiente.executar()
    ambiente.entregar("vendas_2.csv", [[" Produto 2 ", *primeira[1:]]])
    ambiente.executar()
    assert [r.possivel_duplicidade for r in ambiente.ler("gold/fato_vendas").collect()] == [True, True]


def test_cadastro_novo_atualiza_alertas_e_dimensao(ambiente):
    # O cliente ainda não está no cadastro quando a venda chega
    cadastro = (ambiente.origem / "clientes.json").read_text(encoding="utf-8")
    linha = ambiente.linhas[0]
    posicao = {c: n for n, c in enumerate(ambiente.cabecalho)}
    chave = f'"tipo_cliente":"{linha[posicao["tipo_cliente"]].strip()}","pais":"{linha[posicao["pais"]].strip()}"'
    assert chave in cadastro
    parcial = "".join(li for li in cadastro.splitlines(True) if chave not in li)
    (ambiente.origem / "clientes.json").write_text(parcial, encoding="utf-8")
    ambiente.entregar("vendas.csv", [linha])
    ambiente.executar()
    assert "A02" in ambiente.ler("gold/fato_vendas").first().alertas
    assert ambiente.ler("gold/dim_cliente").where("NOT cadastrado").count() == 1

    (ambiente.origem / "clientes.json").write_text(cadastro, encoding="utf-8")
    ambiente.executar()
    assert "A02" not in ambiente.ler("gold/fato_vendas").first().alertas
    assert ambiente.ler("gold/dim_cliente").where("cadastrado").count() == 25


def test_lote_ruim_nao_chega_a_gold_e_nao_some(ambiente):
    ambiente.entregar("vendas_1.csv", ambiente.linhas[:100])
    ambiente.executar()
    ruins = [[*linha[:5], "sem valor", *linha[6:]] for linha in ambiente.linhas[100:110]]
    ambiente.entregar("vendas_2.csv", ruins)
    with pytest.raises(Exception, match="limite"):
        ambiente.executar(RejectLimit="0.01")
    assert ambiente.ler("gold/fato_vendas").count() == 100

    # O arquivo continua pendente. Aceito o limite, as linhas ruins ficam na tabela de rejeitadas
    resultado = ambiente.executar(RejectLimit="1")
    assert _resumo(resultado)[2] == 10 and ambiente.ler("gold/fato_vendas").count() == 100
    assert ambiente.ler("silver/vendas_rejeitadas").count() == 10


def test_validacao_reprova_gold_adulterada(ambiente):
    ambiente.entregar("vendas.csv", ambiente.linhas[:50])
    ambiente.executar()
    ambiente.spark.sql(f"DELETE FROM delta.`{ambiente.raiz}/gold/fato_vendas` WHERE linha_origem = 2")
    with pytest.raises(Exception, match="silver = fato"):
        ambiente.rodar_notebook("011 Validacao Gold", {"id_execucao": "teste"})
