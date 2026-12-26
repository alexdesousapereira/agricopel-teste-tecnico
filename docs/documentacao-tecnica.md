# Documentação técnica

Cada afirmação é marcada como **FATO** (comprovado pelos dados), **PREMISSA** (decisão tomada na falta de informação) ou **RECOMENDAÇÃO**.

## 1. Perguntas ao solicitante

| # | Pergunta | Por que importa | O que assumimos até a resposta |
|---|---|---|---|
| 1 | Em quatro meses, toda venda aparece igual em dois produtos. É um erro da origem? | R$ 22,96 milhões, 17,9% do total | Mantidas e marcadas |
| 2 | "Quantidade de vendas" é o número de vendas ou de unidades? | Muda o relatório 02 | As duas colunas são publicadas |
| 3 | A origem tem um número de pedido ou nota? | Sem ele, uma correção parece uma venda nova | Identificador criado pelo conteúdo |
| 4 | Como chegam cancelamentos, devoluções e correções? | Valores negativos hoje são rejeitados | Não existem no fluxo |
| 5 | Os valores dos cinco países já estão em reais? | Somar moedas diferentes invalidaria o total | Sim, pois o texto traz `R$` |
| 6 | Cada arquivo de vendas traz só o período novo ou o histórico todo? | Define a carga incremental | Os dois casos funcionam |
| 7 | Com que frequência os arquivos chegam e até que horas o número é necessário? | Define o agendamento e o custo | Diária, às 5h |
| 8 | Quem pode ver cada camada? | Define os grupos de acesso | Consumo só vê a gold |
| 9 | Por quanto tempo guardar os arquivos originais? | Custo e auditoria | Sem exclusão automática |

## 2. Premissas adotadas

- **PREMISSA:** `valor_total` é a referência do faturamento. Em 36 linhas, `quantidade x preço` diverge porque a quantidade foi arredondada (**FATO**).
- **PREMISSA:** a mesma linha em arquivos diferentes é um reenvio. Duas linhas idênticas no mesmo arquivo são duas vendas.
- **PREMISSA:** uma venda fora do cadastro é real. Ela segue para a gold com alerta, porque descartá-la reduziria o faturamento.
- **PREMISSA:** valor zero ou negativo é rejeitado, pois não há regra para devoluções.
- **PREMISSA:** se mais de 5% de um lote for rejeitado, o problema é o arquivo, e a gold não deve ser atualizada.

As medições estão em [fonte-dados.md](fonte-dados.md).

## 3. Arquitetura da solução

![Arquitetura](arquitetura/arquitetura.png)

O Data Factory orquestra tudo e processa a landing. O Databricks processa a bronze, a silver e a gold. A planilha `Orquestrador.xlsx` define
quais arquivos, tabelas e notebooks rodam: incluir uma entidade na landing e na bronze é acrescentar uma linha, sem alterar pipeline. As colunas da
planilha chegam aos notebooks como parâmetros de mesmo nome, e definem se cada carga é `incremental` ou `full`.

O case pede três camadas. **A landing foi acrescentada** para guardar o arquivo exatamente como chegou, pois a bronze já muda o formato para Parquet
([ADR 0001](arquitetura/adr/0001-quatro-camadas.md)).

| Camada | Formato | Escrita | Quem lê |
|---|---|---|---|
| Landing | Original | Só acrescenta: uma pasta por carga, com data e hora | Pipeline |
| Bronze | Parquet | Acrescenta os lotes novos, um por partição | Engenharia |
| Silver | Parquet | Refaz os meses com arquivos novos | Engenharia |
| Gold | Delta | `MERGE` na fato e nas dimensões | Analistas e Power BI |

## 4. Camada bronze

- Todas as colunas ficam como texto. Se o Spark interpretasse `2.47` como número, a informação para corrigir a quantidade se perderia.
- Colunas acrescentadas: `_arquivo_origem` (carga e nome do arquivo), `_linha_origem` e `_dt_ingestao`.
- Só os lotes novos são lidos. Cada lote é uma partição (`_lote`), então repetir a carga regrava a mesma partição, sem duplicar.
- Um único notebook, `001 Bronze`, atende as três tabelas: não há regra de negócio, só a conversão. A atividade Copy não numera as linhas, e o case exige
  rastrear até a linha ([ADR 0007](arquitetura/adr/0007-notebook-na-bronze.md)).
- Um CSV com cabeçalho diferente dos demais interrompe a carga, em vez de trocar valores de coluna.

## 5. Camada prata (silver)

Cada tabela tem o seu notebook: `002` para clientes, `003` para produtos e `004` para vendas.

- `vendas`: tipada, limpa, enriquecida e com `id_venda`.
- `vendas_rejeitadas`: linhas fora do resultado, com o texto original e o motivo.
- `clientes` e `produtos`: cadastros limpos.

O cruzamento usa a chave completa dos cadastros, `tipo_cliente + pais` e `produto + preco_unitario`. **FATO:** os cadastros não têm nenhum atributo além
da própria chave. Por isso, o enriquecimento acrescenta a confirmação de cadastro, o trimestre, o nome do mês e a quantidade calculada.

## 6. Camada ouro (gold)

```mermaid
erDiagram
    dim_cliente ||--o{ fato_vendas : sk_cliente
    dim_produto ||--o{ fato_vendas : sk_produto
    dim_calendario ||--o{ fato_vendas : sk_data
    fato_vendas {
        string id_venda PK
        int sk_data FK
        bigint sk_cliente FK
        bigint sk_produto FK
        bigint quantidade
        decimal valor_total
        boolean possivel_duplicidade
        string arquivo_origem
        bigint linha_origem
    }
```

Cada dimensão, a fato e cada relatório têm um notebook próprio, de `005` a `010`. O `011` valida o resultado.

`rel_vendas_pais_produto` e `rel_desempenho_tipo_cliente` são tabelas prontas, calculadas a partir da fato. A coluna `valor_em_analise` mostra a parte
do total que depende da pergunta 1.

### Questão 01: vendas por país e produto

| Produto | Alemanha | Canadá | Chile | EUA | França | Total |
|---|---|---|---|---|---|---|
| Produto 1 | 3.306.376,00 | 2.825.853,50 | 3.112.011,00 | 2.005.450,50 | 3.687.829,50 | 14.937.520,50 |
| Produto 2 | 3.798.355,00 | 2.982.114,50 | 2.052.575,00 | 3.873.574,00 | 3.843.216,00 | 16.549.834,50 |
| Produto 3 | 5.555.838,00 | 8.172.612,00 | 8.432.206,00 | 7.466.239,00 | 5.984.767,00 | 35.611.662,00 |
| Produto 4 | 4.637.903,00 | 3.660.387,00 | 2.510.373,00 | 4.773.671,00 | 4.244.434,50 | 19.826.768,50 |
| Produto 5 | 3.499.791,00 | 5.126.513,00 | 3.316.574,00 | 6.022.892,00 | 4.002.763,50 | 21.968.533,50 |
| Produto 6 | 4.123.204,50 | 4.164.683,50 | 3.303.196,00 | 3.127.531,50 | 4.318.664,00 | 19.037.279,50 |
| **Total** | 24.921.467,50 | 26.932.163,50 | 22.726.935,00 | 27.269.358,00 | 26.081.674,50 | 127.931.598,50 |

O detalhe com quantidades está em [rel_vendas_pais_produto.csv](../evidencias/rel_vendas_pais_produto.csv).

### Questão 02: desempenho por tipo de cliente

| Tipo de cliente | Valor total (R$) | Vendas | Unidades | Valor médio por venda (R$) |
|---|---|---|---|---|
| Governo | 56.403.066,50 | 300 | 470.682 | 188.010,22 |
| Pequenas Empresas | 45.941.700,00 | 100 | 153.141 | 459.417,00 |
| Grandes Empresas | 21.069.000,00 | 100 | 168.555 | 210.690,00 |
| Médias Empresas | 2.582.670,00 | 100 | 172.180 | 25.826,70 |
| Vendas Online | 1.935.162,00 | 100 | 161.266 | 19.351,62 |

**FATO:** Governo lidera em valor porque tem três vezes mais vendas que os demais. Por venda, Pequenas Empresas rende mais que o dobro de qualquer outro.

## 7. Regras de qualidade de dados

| Código | Regra | Ação | Linhas no arquivo atual |
|---|---|---|---|
| R01 a R03 | Produto, país ou tipo de cliente ausente | Rejeita | 0 |
| R04 | Data inválida | Rejeita | 0 |
| R05 e R06 | Preço ou valor inválido, zero ou negativo | Rejeita | 0 |
| R07 | Quantidade não concilia com valor e preço | Rejeita | 0 |
| R08 | Venda já recebida em outro arquivo | Rejeita | 0 |
| A01 | Quantidade arredondada na origem | Alerta | 36 |
| A02 e A03 | Fora do cadastro de clientes ou de produtos | Alerta | 0 |
| A04 | Mês ou ano diverge da data | Alerta | 35 |
| A05 | Mesma venda em outro produto | Alerta | 280 |
| A06 | Linha idêntica no mesmo arquivo | Alerta | 0 |

Há duas travas. A silver para se `bronze ≠ aceitas + rejeitadas` ou se a rejeição passar de 5%. Depois da carga, 11 testes comparam a gold com a silver e com
a bronze. O resultado fica em `controle.validacoes`.

## 8. Incremental e reprocessamento

| Situação | O que acontece |
|---|---|
| O mesmo arquivo é reenviado, com qualquer nome | As vendas são reconhecidas e vão para `vendas_rejeitadas` com R08. A fato não muda |
| Um arquivo novo repete parte das vendas | Só as repetidas vão para `vendas_rejeitadas` com R08 |
| Chega uma venda atrasada | O mês dela é refeito |
| A execução falha no meio | O arquivo continua pendente e entra na próxima |
| Uma regra muda | `p_modo = completa` refaz tudo a partir da landing |
| O cadastro ganha um cliente ou preço | Todos os meses são refeitos, para atualizar os alertas |

Cada notebook filtra o que chegou depois da sua última carga, registrada em `controle.execucoes`. O filtro usa a data de ingestão. Usar a maior data da
venda, como é comum, perderia vendas atrasadas ([ADR 0008](arquitetura/adr/0008-incremental-pela-data-de-ingestao.md)).

| Tabela | Carga | Como grava |
|---|---|---|
| Bronze | Incremental | Partição do lote |
| `silver.clientes` e `silver.produtos` | Completa | Sobrescreve: são dezenas de linhas |
| `silver.vendas` | Incremental | Partições dos meses com vendas novas |
| Dimensões e fato | Incremental | `MERGE` pela chave |
| Relatórios | Completa | Recalcula a partir da fato |

**Limitação conhecida:** sem número de pedido na origem, uma venda corrigida entra como nova e a antiga permanece. A solução depende da pergunta 3.

## 9. Governança e segurança

- Nenhuma credencial no código: o Data Factory e o Databricks usam identidades gerenciadas.
- O Unity Catalog dá acesso por grupo. `grp-vendas-consumo` só lê a gold, e só a identidade do pipeline escreve.
- Os dados não são montados em `/mnt`, porque um `mount` fica visível a todo o workspace.
- Não há dado pessoal nos arquivos (**FATO**): o cliente é um segmento.
- Todo número da gold aponta para arquivo e linha. Um teste confere isso a cada carga.

## 10. Orquestração e monitoramento

```mermaid
flowchart LR
    T["tr_vendas_diario"] --> M["pl_master"]
    M --> L["pl_landing"] --> B["pl_bronze"] --> S["pl_silver"] --> G["pl_gold"]
    X[("Orquestrador.xlsx")] -.-> L & B & S & G
```

- Os quatro pipelines de camada têm a mesma forma: `Orquestrador` (Lookup), `Somente ativos` (Filter) e `Iterador` (ForEach).
- Uma falha impede a camada seguinte, e a gold continua com os últimos dados válidos.
- `pl_master` tem concorrência 1, para duas execuções não alterarem as mesmas tabelas.
- `controle.execucoes` guarda as contagens de cada etapa. Os alertas estão em [implantacao.md](implantacao.md#5-alertas-no-azure-monitor).

## 11. Performance e custo

| Decisão | Motivo |
|---|---|
| Fato sem partição | São 700 linhas. Particionar por mês criaria 16 arquivos minúsculos; a referência é cerca de 1 GB por partição |
| Silver particionada por ano e mês | Parquet não tem `MERGE`: a partição é a unidade que pode ser refeita com segurança |
| Broadcast nas dimensões | Evita embaralhar a fato |
| Seleção das colunas usadas | Menos leitura em arquivos colunares |
| Cache só no DataFrame lido três vezes | Cache sem reuso só ocupa memória |
| Cluster de um nó por notebook, a partir de um pool | O volume não justifica mais nós, e o pool reduz a espera ao iniciar cada um |
| `OPTIMIZE` e `VACUUM` semanais, em um job à parte, com 30 dias de histórico | Junta arquivos pequenos e mantém a auditoria |

**FATO:** com 700 linhas, o Databricks é maior que o necessário. A escolha se justifica pela tecnologia de referência do case e pela recorrência esperada.
O custo não foi medido, pois não houve execução na Azure.

## 12. Recomendações de evolução

1. **RECOMENDAÇÃO:** resolver as perguntas 1 e 3 antes de usar os números em decisões.
2. Passar a silver para Delta. O Parquet atende hoje, mas a sobrescrita não é atômica: uma leitura durante a carga pode ver dados incompletos.
3. Juntar os notebooks em um único job do Databricks, acionado pelo Data Factory (questão 04).
4. Mover o orquestrador da planilha para uma tabela. Um erro de digitação no Excel hoje só aparece na execução.
5. Publicar por CI/CD, com ambientes separados de desenvolvimento e produção.
6. Criar o painel no Power BI sobre a gold.

## Questão 03: se o volume crescer e os arquivos chegarem todos os dias

Nesta ordem:

1. **Silver em Parquet.** É o primeiro limite: cada arquivo novo refaz meses inteiros. Com Delta, um `MERGE` alteraria só as linhas novas.
2. **Leitura da bronze pela silver.** Para refazer um mês, a silver lê toda a bronze, que está organizada por lote. Com a silver em Delta, bastaria ler os lotes novos.
3. **Arquivos muito grandes.** A numeração das linhas ordena cada arquivo em uma única tarefa. Dividir o arquivo na origem resolveria.
4. **Fato.** Com muitos GB, usar *liquid clustering* por data, em vez de partições fixas.
5. **Relatórios.** Atualizar só os grupos alterados, em vez de recalcular tudo.
6. **Cluster.** Mais nós com autoescala, depois de medir. Aumentar o cluster antes de corrigir os itens acima só esconderia o problema.

O modelo da gold, as regras de qualidade e o identificador da venda não mudariam.

## Questão 04: Data Factory ou orquestração nativa do Databricks

**RECOMENDAÇÃO:** manter o Data Factory como orquestrador principal e passar a sequência de notebooks para um único job do Databricks, acionado por ele.

| Critério | Data Factory | Jobs do Databricks | Modelo recomendado |
|---|---|---|---|
| Custo | Cobra por atividade. Cada notebook pode iniciar um cluster | Tarefas do mesmo job dividem o cluster | Um cluster por execução |
| Operação | Bom para mover arquivos entre sistemas. Pouco detalhe do que falhou no notebook | Repete só a tarefa que falhou | Ingestão no Data Factory e tratamento no Databricks |
| Governança | Identidade gerenciada e monitoramento da Azure | Linhagem no Unity Catalog | Uma entrada única, com linhagem na silver e na gold |

Se o Databricks for o único destino e as fontes continuarem sendo só arquivos no lake, a orquestração nativa sozinha é mais simples, e o Data Factory pode sair. Com fontes
variadas, como bancos locais e SaaS, ele se paga pelos conectores.

A versão entregue aciona um notebook por tabela, na ordem da planilha. É fácil de ler e de reprocessar, mas são 10 notebooks, e cada um pode iniciar um cluster. O job único é o próximo passo.

## Riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| Vendas em análise serem duplicidade | Total 17,9% maior que o real | `valor_em_analise` nos relatórios e pergunta 1 |
| Correção de venda sem identificador | Valor contado duas vezes | Pergunta 3 |
| Definições do Data Factory não executadas na Azure | Ajustes na implantação | Roteiro com validações em [implantacao.md](implantacao.md) |
| Planilha editada com erro | Etapa não roda ou falha | Teste automático e versionamento no Git |
