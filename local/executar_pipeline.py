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

from simular_datafactory import carregar_landing, ler_orquestrador, novo_lote

RAIZ = Path(__file__).resolve().parents[1]
ORQUESTRADOR = RAIZ / "orquestrador" / "Orquestrador.xlsx"
log = logging.getLogger("pipeline_local")


def executar_notebooks(etapas: list[tuple[Path, dict[str, str]]], destino: Path | None) -> None:
    """Roda os notebooks no mesmo kernel, para iniciar o Spark uma vez só. Cada etapa traz os seus parâmetros."""
    kernel = KernelManager(kernel_name="python3")
    pasta = RAIZ / "databricks" / "notebooks"
    kernel.start_kernel(cwd=str(pasta))
    cliente = kernel.blocking_client()
    cliente.start_channels()
    try:
        cliente.wait_for_ready(timeout=300)
        for caminho, parametros in etapas:
            nome = " ".join([caminho.stem, *([parametros["entidade"]] if parametros else [])])
            log.info("notebook: %s", nome)
            variaveis = {f"PARAM_{chave}": valor for chave, valor in parametros.items()}
            cliente.execute_interactive(f"import os; os.environ.update({variaveis!r})", timeout=60)
            notebook = nbformat.read(caminho, as_version=4)
            try:
                NotebookClient(notebook, km=kernel, timeout=600).execute()
            finally:
                if destino:
                    destino.mkdir(parents=True, exist_ok=True)
                    nbformat.write(notebook, destino / f"{nome}.ipynb")
    finally:
        cliente.stop_channels()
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

    pasta = RAIZ / "databricks" / "notebooks"
    etapas = []
    for aba in ("Bronze", "Silver", "Gold"):
        for item in ler_orquestrador(ORQUESTRADOR, aba):
            parametros = {"entidade": item["TargetTable"], "formato": item["SourceFormat"]} if aba == "Bronze" else {}
            etapas.append((pasta / f"{item['Notebook'].rsplit('/', 1)[1]}.ipynb", parametros))
    etapas += [(arquivo, {}) for n in args.extras for arquivo in sorted(pasta.glob(f"{n} *.ipynb"))]
    executar_notebooks(etapas, args.evidencias)
    log.info("concluído")


if __name__ == "__main__":
    main()
