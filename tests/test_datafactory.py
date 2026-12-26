"""Confere as definições do Data Factory sem a Azure: referências, parâmetros e planilha."""
import json
import re
from pathlib import Path

import pytest

from simular_datafactory import ler_orquestrador, parametros_do_notebook

RAIZ = Path(__file__).resolve().parents[1]
ADF = RAIZ / "datafactory"
PASTAS = {"PipelineReference": "pipeline", "DatasetReference": "dataset", "LinkedServiceReference": "linkedService"}
RECURSOS = sorted(ADF.glob("*/*.json"))  # sem o publish_config.json, criado pelo Data Factory


def _objetos(no):
    if isinstance(no, dict):
        yield no
        for valor in no.values():
            yield from _objetos(valor)
    elif isinstance(no, list):
        for valor in no:
            yield from _objetos(valor)


def _ler(caminho: Path) -> dict:
    return json.loads(caminho.read_text(encoding="utf-8"))


@pytest.mark.parametrize("arquivo", RECURSOS, ids=lambda p: p.stem)
def test_recurso_e_consistente(arquivo):
    recurso = _ler(arquivo)
    propriedades = recurso["properties"]
    assert recurso["name"] == arquivo.stem

    for objeto in _objetos(recurso):
        if "referenceName" not in objeto:
            continue
        alvo = ADF / PASTAS[objeto["type"]] / f"{objeto['referenceName']}.json"
        assert alvo.exists(), f"referência inexistente: {alvo.name}"
        if objeto["type"] == "DatasetReference" and arquivo.parent.name == "pipeline":
            assert set(objeto.get("parameters", {})) == set(_ler(alvo)["properties"].get("parameters", {}))

    for objeto in _objetos(propriedades):
        if objeto.get("type") == "ExecutePipeline":
            tipo = objeto["typeProperties"]
            destino = _ler(ADF / "pipeline" / f"{tipo['pipeline']['referenceName']}.json")["properties"]
            parametros = destino.get("parameters", {})
            obrigatorios = {n for n, p in parametros.items() if "defaultValue" not in p}
            assert obrigatorios <= set(tipo["parameters"]) <= set(parametros)

    if arquivo.parent.name == "pipeline":
        texto = json.dumps(propriedades, ensure_ascii=False)
        assert set(re.findall(r"pipeline\(\)\.parameters\.(\w+)", texto)) <= set(propriedades.get("parameters", {}))
        nomes = {o["name"] for o in _objetos(propriedades["activities"]) if "typeProperties" in o}
        assert set(re.findall(r"activity\('([^']+)'\)", texto)) <= nomes


def test_nenhum_segredo_nas_definicoes():
    texto = "".join(p.read_text(encoding="utf-8") for p in RECURSOS).lower()
    for termo in ("accountkey", "accesstoken", "password", "sharedaccesssignature", "encryptedcredential"):
        assert termo not in texto


def test_planilha_aponta_para_notebooks_e_colunas_existentes():
    planilha = RAIZ / "orquestrador" / "Orquestrador.xlsx"
    usadas = {"Landing": "pl_landing", "Bronze": "pl_bronze", "Silver": "pl_silver", "Gold": "pl_gold"}
    for aba, pipeline in usadas.items():
        linhas = ler_orquestrador(planilha, aba)
        colunas = set(re.findall(r"item\(\)\.(\w+)", (ADF / "pipeline" / f"{pipeline}.json").read_text("utf-8")))
        assert linhas and colunas <= set(linhas[0])
        for linha in linhas:
            if "Notebook" in linha:
                nome = linha["Notebook"].rsplit("/", 1)[1]
                assert (RAIZ / "databricks" / "notebooks" / f"{nome}.ipynb").exists()


def test_notebooks_recebem_todos_os_parametros_que_declaram():
    for aba in ("Bronze", "Silver", "Gold"):
        for linha in ler_orquestrador(RAIZ / "orquestrador" / "Orquestrador.xlsx", aba):
            nome = linha["Notebook"].rsplit("/", 1)[1]
            enviados = parametros_do_notebook(aba, linha, "id", "incremental")
            texto = (RAIZ / "databricks" / "notebooks" / f"{nome}.ipynb").read_text(encoding="utf-8")
            padroes = dict(re.findall(r'widgets\.text\(\\"(\w+)\\", \\"([^"\\]*)', texto))
            assert set(padroes) - {"base_path"} <= set(enviados), nome
            if aba != "Bronze":  # o padrão, usado na execução manual, precisa ser igual ao da planilha
                ignorar = {"base_path", "id_execucao"}
                assert {n: v for n, v in padroes.items() if n not in ignorar}.items() <= enviados.items(), nome


def test_planilha_nao_tem_celula_vazia():
    for aba in ("Landing", "Bronze", "Silver", "Gold"):
        for linha in ler_orquestrador(RAIZ / "orquestrador" / "Orquestrador.xlsx", aba):
            assert all(valor not in (None, "") for valor in linha.values()), linha


def test_notebooks_nao_tem_funcoes():
    for arquivo in (RAIZ / "databricks" / "notebooks").glob("*.ipynb"):
        for celula in _ler(arquivo)["cells"]:
            assert not re.search(r"^\s*(def|class) |lambda", "".join(celula["source"]), re.M), arquivo.name


def test_cada_notebook_grava_uma_tabela():
    linhas = [r for aba in ("Silver", "Gold") for r in ler_orquestrador(RAIZ / "orquestrador" / "Orquestrador.xlsx", aba)]
    assert all("|" not in r["TargetTable"] for r in linhas)
    assert len({r["Notebook"] for r in linhas}) == len(linhas)
