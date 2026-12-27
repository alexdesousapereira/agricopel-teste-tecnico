# Case técnico: lakehouse de vendas

- Requisitos com IDs: `docs/requisitos-case.md`. Fatos medidos: `docs/fonte-dados.md`. Princípios: `.specify/memory/constitution.md`.
- Cinco pipelines no Data Factory. Um notebook por tabela na silver e na gold, e um só para toda a bronze. Não crie pipelines filhos.
- Notebooks em PySpark, em pastas por camada, no estilo dos exemplos do usuário: sem funções, classes nem biblioteca própria. Ordem fixa: título, bibliotecas (todos os `import`), parâmetros e etapas.
- Os arquivos ficam em `landing/vendas/<entidade>` e a planilha em `landing/metadata`. O `pl_landing` copia da rede local com Copy, e vem desativado (`Flag = 0` na aba Landing).
- Os parâmetros dos notebooks têm o nome das colunas do orquestrador. Mudou a planilha, mude também o `pl_*.json` e o padrão do notebook.
- O consumo é só pelo agente Genie, criado pelo notebook `012 Agente Vendas`. Não há Power BI. Mudou instrução, join ou exemplo, mude no notebook.
- A apresentação é gerada por `local/gerar_apresentacao.py`, dentro do modelo do case.
- `docs/Documentacao_Lakehouse_Vendas` (Word e PDF) é gerada por `local/gerar_documentacao.py`, e o texto fica em `local/conteudo_documentacao.py`. Os desenhos dos pipelines vêm de `local/gerar_imagens.py`: mudou um `pl_*.json`, gere de novo.
- O projeto roda na Azure. `local/`, `tests/` e o Docker servem só para testar neste computador: estão no `.gitignore` e não vão para o GitHub.
- Só vendas é incremental: maior `data_venda` do destino menos `FilterDays`, com `MERGE` na silver e na fato. Bronze em Parquet; silver e gold em Delta.
- Teste em Docker (ver `local/README.md`). Rode os arquivos de teste em contêineres paralelos: `test_cargas.py` leva alguns minutos.
- `Orquestrador.xlsx` e `arquitetura.excalidraw` são gerados por código. Altere o script, e não o arquivo.
- Escreva em português do Brasil. Separe FATO, PREMISSA e RECOMENDAÇÃO.
- Atualize `docs/historico.md` ao fim de cada etapa.
