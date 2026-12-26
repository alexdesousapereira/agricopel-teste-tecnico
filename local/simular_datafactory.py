"""Reproduz localmente o que o Data Factory faz na landing, lendo o mesmo Orquestrador.xlsx.

Não substitui o teste no Data Factory: serve para gerar as mesmas pastas que o notebook da bronze lê.
"""
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

log = logging.getLogger("datafactory_local")
FORMATO_LOTE = "%Y%m%d%H%M%S"


def ler_orquestrador(arquivo: Path, aba: str) -> list[dict]:
    """Equivale ao Lookup seguido do Filter por Flag = 1."""
    linhas = openpyxl.load_workbook(arquivo, data_only=True)[aba].iter_rows(values_only=True)
    colunas = next(linhas)
    return [r for r in (dict(zip(colunas, linha)) for linha in linhas) if r["Flag"] == 1]


def novo_lote() -> str:
    """Data e hora da carga, em UTC, como o TriggerTime do Data Factory."""
    return datetime.now(timezone.utc).strftime(FORMATO_LOTE)


def carregar_landing(origem: Path, lake: Path, orquestrador: Path, lote: str) -> list[str]:
    """pl_landing: copia cada arquivo, sem alterar nenhum byte, para <entidade>/<lote>/.

    No Data Factory, o arquivo sai da entrada depois de copiado. Aqui, a pasta de origem é preservada,
    então cada execução local equivale a um reenvio dos mesmos arquivos.
    """
    copiados = []
    for item in ler_orquestrador(orquestrador, "Landing"):
        destino = lake / item["TargetStorage"] / item["TargetFolder"] / lote
        for arquivo in sorted(origem.glob(f"{item['SourceFolder']}*")):
            destino.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(arquivo, destino / arquivo.name)
            copiados.append(arquivo.name)
    return copiados
