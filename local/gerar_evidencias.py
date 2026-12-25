"""Exporta para evidencias/ o que está gravado no lake local: contagens, validações e relatórios."""
from pathlib import Path

from pyspark.sql import DataFrame

from sessao_local import criar_spark
from vendas_lakehouse.config import Lake

DESTINO = Path(__file__).resolve().parents[1] / "evidencias"


def _tabela(df: DataFrame) -> str:
    linhas = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    linhas += ["| " + " | ".join("" if v is None else str(v) for v in linha) + " |" for linha in df.collect()]
    return "\n".join(linhas) + "\n"


def main() -> None:
    spark = criar_spark("evidencias")
    lake = Lake("/lake/{camada}")

    def delta(camada: str, tabela: str) -> DataFrame:
        return spark.read.format("delta").load(lake.caminho(camada, tabela))

    execucoes = delta("controle", "execucoes").orderBy("registrado_em")
    validacoes = delta("controle", "validacoes")
    bronze = {e: spark.read.parquet(lake.caminho("bronze", e)).count() for e in ("clientes", "produtos", "vendas")}
    ordem = execucoes.groupBy("id_execucao").agg({"registrado_em": "min"}).orderBy("min(registrado_em)").collect()

    texto = ["# Evidências de execução\n",
             "Gerado por `local/gerar_evidencias.py` a partir do lake local (Spark 3.5 e Delta 3.3 em Docker). "
             "A landing e a bronze foram feitas pelo simulador do Data Factory, e não pelo serviço na Azure.\n",
             "## Linhas na bronze\n", "A execução 2 reenviou os mesmos três arquivos. Por isso, a bronze tem duas cópias de cada linha.\n", "| Entidade | Linhas |\n|---|---|",
             *[f"| {e} | {n} |" for e, n in bronze.items()], ""]
    for numero, linha in enumerate(ordem, 1):
        do_id = execucoes.where(execucoes.id_execucao == linha.id_execucao)
        modo = do_id.first().modo
        texto += [f"## Execução {numero} ({modo})\n", f"`{linha.id_execucao}`\n",
                  "Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.\n",
                  _tabela(do_id.drop("id_execucao", "modo", "registrado_em"))]
        testes = validacoes.where(validacoes.id_execucao == linha.id_execucao)
        texto += ["**Validação da gold**\n", _tabela(testes.select("teste", "esperado", "obtido", "aprovado"))]
    (DESTINO / "contagens.md").write_text("\n".join(texto), encoding="utf-8")

    for tabela, ordem_por in (("rel_vendas_pais_produto", ["pais", "produto"]),
                              ("rel_desempenho_tipo_cliente", ["tipo_cliente"])):
        df = delta("gold", tabela).orderBy(*ordem_por)
        linhas = [",".join(df.columns)] + [",".join(str(v) for v in linha) for linha in df.collect()]
        (DESTINO / f"{tabela}.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    spark.stop()


if __name__ == "__main__":
    main()
