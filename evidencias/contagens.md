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

`8ed249cf-979b-4491-bad8-c2d8ac356294`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|
| bronze | clientes | 25 | 25 | 0 | 0 |
| bronze | produtos | 42 | 42 | 0 | 0 |
| bronze | vendas | 700 | 700 | 0 | 0 |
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

`28a47cc4-fed4-4c00-b628-d0b06a8e0c4a`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|
| bronze | clientes | 50 | 50 | 0 | 0 |
| bronze | produtos | 84 | 84 | 0 | 0 |
| bronze | vendas | 1400 | 1400 | 0 | 0 |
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

`fa88865c-ce70-4b7e-a797-e29a1ceafb9d`

Na gold, `linhas_gravadas` conta só as inseridas ou alteradas.

| camada | tabela | linhas_lidas | linhas_gravadas | linhas_rejeitadas | linhas_repetidas |
|---|---|---|---|---|---|
| bronze | clientes | 75 | 75 | 0 | 0 |
| bronze | produtos | 126 | 126 | 0 | 0 |
| bronze | vendas | 2100 | 2100 | 0 | 0 |
| silver | clientes | 75 | 25 | 0 | 0 |
| silver | produtos | 126 | 42 | 0 | 0 |
| silver | vendas | 2100 | 700 | 0 | 1400 |
| gold | dim_cliente | 25 | 0 | 0 | 0 |
| gold | dim_produto | 6 | 0 | 0 | 0 |
| gold | dim_calendario | 730 | 0 | 0 | 0 |
| gold | fato_vendas | 700 | 0 | 0 | 0 |
| gold | rel_vendas_pais_produto | 700 | 30 | 0 | 0 |
| gold | rel_desempenho_tipo_cliente | 700 | 5 | 0 | 0 |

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
