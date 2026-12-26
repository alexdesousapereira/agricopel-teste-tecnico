# ADR 0008: Incremental pela data de ingestão, com parâmetros na planilha

**Status:** substituída pela [ADR 0009](0009-incremental-pela-data-da-venda.md). Substituiu a [ADR 0004](0004-incremental-por-arquivo.md)

## Contexto

O controle comparava listas de arquivos por meio de uma biblioteca Python, difícil de ler e de explicar. O projeto passou a usar notebooks em código
direto, com os parâmetros vindos do orquestrador.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Filtrar pela maior data da venda | Muito simples | Perde vendas atrasadas e novas vendas da mesma data |
| Lista de arquivos concluídos | Preciso | Mais uma tabela e mais código |
| Filtrar pela data de ingestão | Tão simples quanto a primeira, e pega vendas atrasadas | Depende de cada lote ser mais novo que o anterior |

## Decisão

Cada notebook lê em `controle.execucoes` até onde a última carga foi (`processado_ate`) e filtra o que veio depois. A coluna do filtro vem da planilha
(`SourceFilter`): `_dt_ingestao` na bronze e na silver, e `_dt_processamento` na gold. `SourceLoad` define se a carga é `incremental` ou `full`.

## Consequências

- O registro da carga é o último passo. Uma falha antes dele faz a próxima execução repetir os mesmos dados, e a gravação por partição ou `MERGE` não duplica.
- A gold filtra por `_dt_processamento`, a data em que a silver gravou a linha. Assim, também recebe vendas antigas cujo alerta mudou.
- Se o cadastro ganha uma linha, a silver refaz todos os meses, porque os alertas podem mudar.
- `pl_master` precisa continuar com concorrência 1, para os lotes chegarem em ordem.
- Os cadastros e os relatórios são sempre `full`: são pequenos, e controlar mudanças custaria mais.
- Nas tabelas incrementais, apagar o registro de `controle.execucoes` equivale a pedir uma nova carga de tudo.
