# Case técnico: lakehouse de vendas

- Requisitos com IDs: `docs/requisitos-case.md`. Fatos medidos: `docs/fonte-dados.md`. Princípios: `.specify/memory/constitution.md`.
- Cinco pipelines no Data Factory. Um notebook por tabela na silver e na gold, e um só para toda a bronze. Não crie pipelines filhos.
- Notebooks em PySpark, em pastas por camada, no estilo dos exemplos do usuário: sem funções, classes nem biblioteca própria. Ordem fixa: título, bibliotecas (todos os `import`), parâmetros e etapas.
- Os arquivos ficam em `landing/vendas/<entidade>` e a planilha em `landing/metadata`. Nada é movido: o `pl_landing` só confere se há arquivo.
- Os parâmetros dos notebooks têm o nome das colunas do orquestrador. Mudou a planilha, mude também o `pl_*.json` e o padrão do notebook.
- O projeto roda na Azure. `local/`, `tests/` e o Docker servem só para testar neste computador: estão no `.gitignore` e não vão para o GitHub.
- Só vendas é incremental: maior `data_venda` do destino menos `FilterDays`, com `MERGE` na silver e na fato. Bronze em Parquet; silver e gold em Delta.
- Teste em Docker (ver `local/README.md`). Rode os arquivos de teste em contêineres paralelos: `test_cargas.py` leva alguns minutos.
- `Orquestrador.xlsx` e `arquitetura.excalidraw` são gerados por código. Altere o script, e não o arquivo.
- Escreva em português do Brasil. Separe FATO, PREMISSA e RECOMENDAÇÃO.
- Atualize `docs/historico.md` ao fim de cada etapa.
