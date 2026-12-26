# Evidências de execução

Gerado por `local/gerar_evidencias.py` a partir do lake local (Spark 3.5 e Delta 3.3 em Docker). A landing foi feita pelo simulador do Data Factory, e não pelo serviço na Azure.

## Linhas na bronze

As execuções 2 e 3 reenviaram os mesmos três arquivos. Por isso, a bronze tem três cópias de cada linha.

| Entidade | Linhas |
|---|---|
| clientes | 75 |
| produtos | 126 |
| vendas | 2100 |

## Execução 1 (incremental)

`b1cf17a0-7871-4521-a1e2-45f7a583cfb8`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| carga | camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|---|
| incremental | bronze | clientes | 25 | 25 | 0 | 0 |
| incremental | bronze | produtos | 42 | 42 | 0 | 0 |
| incremental | bronze | vendas | 700 | 700 | 0 | 0 |
| full | silver | clientes | 25 | 25 | 0 | 0 |
| full | silver | produtos | 42 | 42 | 0 | 0 |
| incremental | silver | vendas | 700 | 700 | 0 | 0 |
| incremental | gold | dim_cliente | 25 | 25 | 0 | 0 |
| incremental | gold | dim_produto | 6 | 6 | 0 | 0 |
| incremental | gold | dim_calendario | 730 | 730 | 0 | 0 |
| incremental | gold | fato_vendas | 700 | 700 | 0 | 0 |
| full | gold | rel_vendas_pais_produto | 700 | 30 | 0 | 0 |
| full | gold | rel_desempenho_tipo_cliente | 700 | 5 | 0 | 0 |

**Validação da gold**

| teste | esperado | obtido | aprovado |
|---|---|---|---|
| bronze = silver + rejeitadas | 700 | 700 | True |
| linhas: silver = fato | 700 | 700 | True |
| valor_total: silver = fato | 127931598.50 | 127931598.50 | True |
| id_venda único na fato | 700 | 700 | True |
| fato sem cliente órfão | 0 | 0 | True |
| fato sem produto órfão | 0 | 0 | True |
| fato sem data órfã | 0 | 0 | True |
| toda venda aponta para arquivo e linha da bronze | 0 | 0 | True |
| relatório 01 soma o total da fato | 127931598.50 | 127931598.50 | True |
| relatório 02 soma o total da fato | 127931598.50 | 127931598.50 | True |
| relatório 02 conta as vendas da fato | 700 | 700 | True |

## Execução 2 (incremental)

`a301b1e7-95eb-41d4-903c-1003650d0a05`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| carga | camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|---|
| incremental | bronze | clientes | 25 | 25 | 0 | 0 |
| incremental | bronze | produtos | 42 | 42 | 0 | 0 |
| incremental | bronze | vendas | 700 | 700 | 0 | 0 |
| full | silver | clientes | 50 | 25 | 0 | 0 |
| full | silver | produtos | 84 | 42 | 0 | 0 |
| incremental | silver | vendas | 1400 | 700 | 0 | 700 |
| incremental | gold | dim_cliente | 25 | 0 | 0 | 0 |
| incremental | gold | dim_produto | 6 | 0 | 0 | 0 |
| incremental | gold | dim_calendario | 730 | 0 | 0 | 0 |
| incremental | gold | fato_vendas | 700 | 0 | 0 | 0 |
| full | gold | rel_vendas_pais_produto | 700 | 30 | 0 | 0 |
| full | gold | rel_desempenho_tipo_cliente | 700 | 5 | 0 | 0 |

**Validação da gold**

| teste | esperado | obtido | aprovado |
|---|---|---|---|
| bronze = silver + rejeitadas | 1400 | 1400 | True |
| linhas: silver = fato | 700 | 700 | True |
| valor_total: silver = fato | 127931598.50 | 127931598.50 | True |
| id_venda único na fato | 700 | 700 | True |
| fato sem cliente órfão | 0 | 0 | True |
| fato sem produto órfão | 0 | 0 | True |
| fato sem data órfã | 0 | 0 | True |
| toda venda aponta para arquivo e linha da bronze | 0 | 0 | True |
| relatório 01 soma o total da fato | 127931598.50 | 127931598.50 | True |
| relatório 02 soma o total da fato | 127931598.50 | 127931598.50 | True |
| relatório 02 conta as vendas da fato | 700 | 700 | True |

## Execução 3 (completa)

`f9f898c1-e9e6-4cf3-93d8-4a1fb659e08a`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| carga | camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|---|
| full | bronze | clientes | 75 | 75 | 0 | 0 |
| full | bronze | produtos | 126 | 126 | 0 | 0 |
| full | bronze | vendas | 2100 | 2100 | 0 | 0 |
| full | silver | clientes | 75 | 25 | 0 | 0 |
| full | silver | produtos | 126 | 42 | 0 | 0 |
| full | silver | vendas | 2100 | 700 | 0 | 1400 |
| full | gold | dim_cliente | 25 | 0 | 0 | 0 |
| full | gold | dim_produto | 6 | 0 | 0 | 0 |
| full | gold | dim_calendario | 730 | 0 | 0 | 0 |
| full | gold | fato_vendas | 700 | 0 | 0 | 0 |
| full | gold | rel_vendas_pais_produto | 700 | 30 | 0 | 0 |
| full | gold | rel_desempenho_tipo_cliente | 700 | 5 | 0 | 0 |

**Validação da gold**

| teste | esperado | obtido | aprovado |
|---|---|---|---|
| bronze = silver + rejeitadas | 2100 | 2100 | True |
| linhas: silver = fato | 700 | 700 | True |
| valor_total: silver = fato | 127931598.50 | 127931598.50 | True |
| id_venda único na fato | 700 | 700 | True |
| fato sem cliente órfão | 0 | 0 | True |
| fato sem produto órfão | 0 | 0 | True |
| fato sem data órfã | 0 | 0 | True |
| toda venda aponta para arquivo e linha da bronze | 0 | 0 | True |
| relatório 01 soma o total da fato | 127931598.50 | 127931598.50 | True |
| relatório 02 soma o total da fato | 127931598.50 | 127931598.50 | True |
| relatório 02 conta as vendas da fato | 700 | 700 | True |
