"""Executa o pipeline completo localmente, na ordem do Orquestrador.xlsx.

Exemplos:
    python local/executar_pipeline.py
    python local/executar_pipeline.py --modo completa --evidencias evidencias/notebooks
"""
import argparse
import logging
import os
import shutil
import uuid
from pathlib import Path

import nbformat
from jupyter_client.manager import KernelManager
from nbclient import NotebookClient

from simular_datafactory import carregar_bronze, carregar_landing, ler_orquestrador, novo_lote

RAIZ = Path(__file__).resolve().parents[1]
ORQUESTRADOR = RAIZ / "orquestrador" / "Orquestrador.xlsx"
log = logging.getLogger("pipeline_local")


def executar_notebooks(etapas: list[Path], destino: Path | None) -> None:
    """Roda os notebooks no mesmo kernel, para iniciar o Spark uma vez só."""
    kernel = KernelManager(kernel_name="python3")
    pasta = RAIZ / "databricks" / "notebooks"
    kernel.start_kernel(cwd=str(pasta))
    try:
        for caminho in etapas:
            log.info("notebook: %s", caminho.stem)
            notebook = nbformat.read(caminho, as_version=4)
            try:
                NotebookClient(notebook, km=kernel, timeout=600).execute()
            finally:
                if destino:
                    destino.mkdir(parents=True, exist_ok=True)
                    nbformat.write(notebook, destino / caminho.name)
    finally:
        kernel.shutdown_kernel(now=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--modo", choices=["incremental", "completa"], default="incremental")
    parser.add_argument("--origem", type=Path, default=RAIZ / "dados")
    parser.add_argument("--evidencias", type=Path, help="pasta para salvar os notebooks com as saídas")
    parser.add_argument("--extras", nargs="*", default=[], help="notebooks fora do orquestrador, pelo número")
    parser.add_argument("--limpar", action="store_true", help="apaga o lake LOCAL antes de começar")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")

    lake = Path("/lake")
    if args.limpar:
        for item in lake.iterdir():
            shutil.rmtree(item)
    id_execucao = str(uuid.uuid4())
    os.environ.update(PARAM_id_execucao=id_execucao, PARAM_modo=args.modo)

    log.info("execução %s, modo %s", id_execucao, args.modo)
    log.info("arquivos novos: %s", carregar_landing(args.origem, lake, ORQUESTRADOR, novo_lote()) or "nenhum")
    log.info("linhas na bronze: %s", carregar_bronze(lake, ORQUESTRADOR))

    pasta = RAIZ / "databricks" / "notebooks"
    etapas = [pasta / f"{item['Notebook'].rsplit('/', 1)[1]}.ipynb"
              for aba in ("Silver", "Gold") for item in ler_orquestrador(ORQUESTRADOR, aba)]
    etapas += [arquivo for n in args.extras for arquivo in sorted(pasta.glob(f"{n} *.ipynb"))]
    executar_notebooks(etapas, args.evidencias)
    log.info("concluído")


if __name__ == "__main__":
    main()
