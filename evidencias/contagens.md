# Evidências de execução

Gerado por `local/gerar_evidencias.py` a partir do lake local (Spark 3.5 e Delta 3.3 em Docker). A landing e a bronze foram feitas pelo simulador do Data Factory, e não pelo serviço na Azure.

## Linhas na bronze

A execução 2 reenviou os mesmos três arquivos. Por isso, a bronze tem duas cópias de cada linha.

| Entidade | Linhas |
|---|---|
| clientes | 50 |
| produtos | 84 |
| vendas | 1400 |

## Execução 1 (incremental)

`7dd2976e-500c-436b-b582-00581b0f268d`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|
| silver | clientes | 25 | 25 | 0 | 0 |
| silver | produtos | 42 | 42 | 0 | 0 |
| silver | vendas | 700 | 700 | 0 | 0 |
| gold | dim_cliente | 25 | 25 | 0 | 0 |
| gold | dim_produto | 6 | 6 | 0 | 0 |
| gold | dim_calendario | 730 | 730 | 0 | 0 |
| gold | fato_vendas | 700 | 700 | 0 | 0 |
| gold | rel_vendas_pais_produto | 700 | 30 | 0 | 0 |
| gold | rel_desempenho_tipo_cliente | 700 | 5 | 0 | 0 |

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

`c73074db-e3a0-4710-b8da-916a66d71571`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|
| silver | clientes | 50 | 25 | 0 | 0 |
| silver | produtos | 84 | 42 | 0 | 0 |
| silver | vendas | 1400 | 700 | 0 | 700 |
| gold | dim_cliente | 25 | 0 | 0 | 0 |
| gold | dim_produto | 6 | 0 | 0 | 0 |
| gold | dim_calendario | 730 | 0 | 0 | 0 |
| gold | fato_vendas | 700 | 0 | 0 | 0 |
| gold | rel_vendas_pais_produto | 700 | 30 | 0 | 0 |
| gold | rel_desempenho_tipo_cliente | 700 | 5 | 0 | 0 |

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

`0c713bd7-536d-41dd-ba0f-2c0945eb1962`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|
| silver | clientes | 50 | 25 | 0 | 0 |
| silver | produtos | 84 | 42 | 0 | 0 |
| silver | vendas | 1400 | 700 | 0 | 700 |
| gold | dim_cliente | 25 | 0 | 0 | 0 |
| gold | dim_produto | 6 | 0 | 0 | 0 |
| gold | dim_calendario | 730 | 0 | 0 | 0 |
| gold | fato_vendas | 700 | 0 | 0 | 0 |
| gold | rel_vendas_pais_produto | 700 | 30 | 0 | 0 |
| gold | rel_desempenho_tipo_cliente | 700 | 5 | 0 | 0 |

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
