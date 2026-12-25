"""Reproduz localmente o que o Data Factory faz na landing e na bronze, lendo o mesmo Orquestrador.xlsx.

Não substitui o teste no Data Factory: serve para gerar as mesmas pastas e colunas que os notebooks leem.
"""
import csv
import io
import json
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path

import openpyxl
import pyarrow as pa
import pyarrow.parquet as pq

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


def _ler_linhas(arquivo: Path, formato: str) -> list[dict]:
    texto = arquivo.read_text(encoding="utf-8")
    if formato == "json":
        linhas = [(n, json.loads(t)) for n, t in enumerate(texto.splitlines(), 1) if t.strip()]
    else:
        linhas = list(enumerate(csv.DictReader(io.StringIO(texto)), 2))  # a linha 1 é o cabeçalho
    lote = arquivo.parent.name
    return [{**{c: None if v is None else str(v) for c, v in dados.items()},
             "_arquivo_origem": f"{lote}/{arquivo.name}", "_linha_origem": n,
             "_dt_ingestao": datetime.strptime(lote, FORMATO_LOTE).replace(tzinfo=timezone.utc)}
            for n, dados in linhas]


def carregar_bronze(lake: Path, orquestrador: Path) -> dict[str, int]:
    """pl_bronze: refaz a bronze com todos os arquivos da landing, em texto e com a linhagem."""
    contagens = {}
    for item in ler_orquestrador(orquestrador, "Bronze"):
        pasta = lake / item["SourceStorage"] / item["SourceFolder"]
        linhas = [linha for arquivo in sorted(pasta.glob(f"*/*.{item['SourceFormat']}"))
                  for linha in _ler_linhas(arquivo, item["SourceFormat"])]
        tipos = {"_linha_origem": pa.int64(), "_dt_ingestao": pa.timestamp("us", tz="UTC")}
        esquema = pa.schema([(coluna, tipos.get(coluna, pa.string())) for coluna in linhas[0]])
        destino = lake / item["TargetStorage"] / item["TargetTable"]
        shutil.rmtree(destino, ignore_errors=True)
        destino.mkdir(parents=True)
        pq.write_table(pa.Table.from_pylist(linhas, esquema), destino / "part-00000.snappy.parquet",
                       compression="snappy")
        contagens[item["TargetTable"]] = len(linhas)
    return contagens
