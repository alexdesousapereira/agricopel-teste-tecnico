# ADR 0007: Notebook do Databricks na bronze

**Status:** aceita. Substitui a [ADR 0003](0003-data-flow-na-bronze.md)

## Contexto

A bronze só converte CSV e JSON em Parquet e registra o arquivo, a linha e a data da carga. O Mapping Data Flow fazia isso com dois fluxos, um por
formato, que só podiam ser testados na Azure.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Atividade Copy | Mais simples e sem cluster | Não numera as linhas, e o case exige rastrear até a linha |
| Mapping Data Flow | Conversão sem código | Um segundo ambiente Spark, além do Databricks, e sem teste local |
| Notebook do Databricks | Numera as linhas, usa o mesmo cluster das outras camadas e é testado localmente | Usa um cluster para uma conversão simples |

## Decisão

Um único notebook, `001 Bronze`, chamado pelo `pl_bronze` uma vez para cada linha da aba Bronze. O Data Factory informa os parâmetros da planilha. O Copy
continua na landing.

## Consequências

- O Data Factory passa a só mover arquivos e orquestrar. Toda transformação fica no Databricks.
- A linha é calculada pela posição no arquivo, e funciona mesmo quando o Spark divide um arquivo grande.
- Um CSV com cabeçalho diferente dos demais interrompe a carga, em vez de trocar valores de coluna.
- O Databricks passa a ler a landing e a escrever na bronze. O Data Factory perde o acesso à bronze.
- A bronze passa a ser incremental: cada lote da landing é uma partição, e só os lotes novos são gravados.
