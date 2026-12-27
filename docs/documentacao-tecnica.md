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
| 6 | Cada arquivo de vendas traz só o período novo ou o histórico todo? | Define a carga incremental | Os dois casos funcionam, com até 3 dias de atraso |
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

O Terraform cria o ambiente. O Data Factory orquestra tudo, e pode copiar os arquivos da rede local para a landing: essa etapa vem desativada, porque os arquivos do case
já são enviados pelo Terraform ([ADR 0011](arquitetura/adr/0011-copia-da-rede-local-desativada.md)). O Databricks processa a bronze, a silver e a gold, e o agente **Analista de
Vendas** responde às perguntas ([ADR 0012](arquitetura/adr/0012-agente-no-consumo.md)). A planilha `Orquestrador.xlsx` define
quais arquivos, tabelas e notebooks rodam: incluir uma entidade na landing e na bronze é acrescentar uma linha, sem alterar pipeline. As colunas da
planilha chegam aos notebooks como parâmetros de mesmo nome, e definem se cada carga é `incremental` ou `full`.

O case pede três camadas. **A landing foi acrescentada** para guardar o arquivo exatamente como chegou, pois a bronze já muda o formato para Parquet
([ADR 0001](arquitetura/adr/0001-quatro-camadas.md)).

| Camada | Formato | Escrita | Quem lê |
|---|---|---|---|
| Landing | Original | Arquivos gravados em `vendas/<entidade>/`. Não são movidos nem alterados | Pipeline |
| Bronze | Parquet | Regravada a partir da landing | Engenharia |
| Silver | Delta | `MERGE` em vendas; cadastros regravados | Engenharia |
| Gold | Delta | `MERGE` na fato; dimensões e relatórios regravados | Diretoria e analistas, pelo agente |

## 4. Camada bronze

- Todas as colunas ficam como texto. Se o Spark interpretasse `2.47` como número, a informação para corrigir a quantidade se perderia.
- Colunas acrescentadas: `_arquivo_origem` (nome do arquivo), `_linha_origem` e `_dt_ingestao`.
- A carga é completa: a bronze é a cópia da landing em Parquet, então repetir não duplica.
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
        date data_venda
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

Cada dimensão, a fato e cada relatório têm um notebook próprio, de `005` a `010`.

`rel_vendas_pais_produto` e `rel_desempenho_tipo_cliente` são tabelas prontas, calculadas a partir da fato. A coluna `valor_em_analise` mostra a parte
do total que depende da pergunta 1.

### Agente Analista de Vendas

É o único ponto de consumo. O notebook `012 Agente Vendas` registra a gold no Unity Catalog e cria um agente Genie com estes elementos:

| Elemento | Conteúdo | Motivo |
|---|---|---|
| Tabelas | Fato, cliente e produto | Com os relatórios prontos juntos, haveria dois caminhos para o mesmo número |
| Instruções | Definição de total, quantidade, unidades e venda em análise | "Quantidade" é ambíguo (pergunta 2) |
| Joins | `fato_vendas` com `dim_cliente` e com `dim_produto`, muitos para um | O agente não precisa adivinhar as chaves |
| Exemplos | Questões 01 e 02, vendas em análise e origem de um número | Respostas estáveis nas perguntas mais prováveis |
| Testes | Questões 01 e 02, com a consulta certa | Medir o agente a cada mudança |

**FATO:** em teste fora da Azure, as consultas das questões 01 e 02 deram os mesmos valores das tabelas de relatório, e nenhum dos dois joins multiplicou vendas.

**Limitação:** o agente gera a consulta a cada pergunta, então pode errar em perguntas diferentes dos exemplos. A resposta mostra o SQL usado, e as tabelas de relatório continuam
prontas para conferência.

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

O detalhe com quantidades está na tabela `gold.rel_vendas_pais_produto`.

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

Há uma trava: a silver para, sem gravar nada, se alguma linha lida se perder ou se a rejeição passar de 5%. No fim do notebook `008`, uma consulta mostra os totais da
silver e da fato lado a lado, para conferência.

## 8. Incremental e reprocessamento

| Situação | O que acontece |
|---|---|
| O mesmo conteúdo é reenviado, com outro nome | As vendas são reconhecidas e vão para `vendas_rejeitadas` com R08. A fato não muda |
| Um arquivo chega com o mesmo nome de outro | Substitui o anterior na landing e na bronze. As vendas já gravadas continuam na silver e na gold, mas a carga completa as perderia. Use sempre um nome novo |
| Um arquivo novo repete parte das vendas | Só as repetidas vão para `vendas_rejeitadas` com R08 |
| Chega uma venda com até 3 dias de atraso | Entra normalmente |
| Chega uma venda com atraso maior | Não entra. O notebook 004 a mostra em um aviso, sem parar a carga. `p_modo = completa` a recupera |
| A execução falha no meio | A próxima lê a mesma janela de novo, e o `MERGE` não duplica |
| Uma regra muda, ou o cadastro ganha uma linha | `p_modo = completa` refaz tudo, inclusive os alertas das vendas antigas |

A silver e a fato leem a maior `data_venda` já gravada no destino e voltam 3 dias (`FilterDays`). O que vem depois dessa data é gravado com `MERGE` pelo
`id_venda`: a venda que já existe é atualizada, e a nova é inserida ([ADR 0009](arquitetura/adr/0009-incremental-pela-data-da-venda.md)).

| Tabela | Carga | Como grava |
|---|---|---|
| Bronze | Completa | Regrava a partir da landing |
| `silver.clientes` e `silver.produtos` | Completa | Regrava: são dezenas de linhas |
| `silver.vendas` | Incremental | `MERGE` pelo `id_venda` |
| Dimensões | Completa | Regrava. A chave é um hash e não muda |
| `gold.fato_vendas` | Incremental | `MERGE` pelo `id_venda` |
| Relatórios | Completa | Recalcula a partir da fato |

**FATO:** nos arquivos do case, toda venda é do dia 1º do mês. Na prática, a janela de 3 dias relê só o último mês carregado.

**Limitação conhecida:** sem número de pedido na origem, uma venda corrigida entra como nova e a antiga permanece. A solução depende da pergunta 3.

## 9. Governança e segurança

- Nenhuma credencial no código: o Data Factory e o Databricks usam identidades gerenciadas. A senha da rede local, se usada, fica no Key Vault.
- O Unity Catalog dá acesso por grupo. `grp-vendas-consumo` só lê a gold, e só a identidade do pipeline escreve.
- Os dados não são montados em `/mnt`, porque um `mount` fica visível a todo o workspace.
- Não há dado pessoal nos arquivos (**FATO**): o cliente é um segmento.
- Todo número da gold aponta para arquivo e linha. As colunas `arquivo_origem` e `linha_origem` da fato fazem essa ligação.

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
- Cada notebook mostra as contagens na própria saída. Os alertas estão em [implantacao.md](implantacao.md#5-alertas-no-azure-monitor).

## 11. Performance e custo

| Decisão | Motivo |
|---|---|
| Fato sem partição | São 700 linhas. Particionar por mês criaria 16 arquivos minúsculos; a referência é cerca de 1 GB por partição |
| Incremental só em vendas | É a única tabela que cresce. Nas demais, regravar dezenas de linhas é mais simples |
| Broadcast nas dimensões | Evita embaralhar a fato |
| Seleção das colunas usadas | Menos leitura em arquivos colunares |
| Cache só no DataFrame de vendas, lido várias vezes | Cache sem reuso só ocupa memória |
| Um cluster de um nó, compartilhado e com desligamento em 15 minutos | O volume não justifica mais nós, e os notebooks não esperam um cluster novo a cada etapa |
| `OPTIMIZE` e `VACUUM` semanais, em um job à parte, com 30 dias de histórico | Junta arquivos pequenos e mantém a auditoria |

**FATO:** com 700 linhas, o Databricks é maior que o necessário. A escolha se justifica pela tecnologia de referência do case e pela recorrência esperada.
O custo não foi medido, pois não houve execução na Azure.

## 12. Recomendações de evolução

1. **RECOMENDAÇÃO:** resolver as perguntas 1 e 3 antes de usar os números em decisões.
2. Confirmar com o solicitante o maior atraso possível de uma venda e ajustar `FilterDays` na planilha.
3. Juntar os notebooks em um único job do Databricks, acionado pelo Data Factory (questão 04).
4. Mover o orquestrador da planilha para uma tabela. Um erro de digitação no Excel hoje só aparece na execução.
5. Publicar por CI/CD, com ambientes separados de desenvolvimento e produção.
6. Acompanhar as perguntas feitas ao agente, na aba **Monitor**, e transformar as mais comuns em exemplos.

## Questão 03: se o volume crescer e os arquivos chegarem todos os dias

Nesta ordem:

1. **Bronze completa.** É o primeiro limite: toda carga lê a landing inteira. Passaria a ler só os arquivos novos, com o *Auto Loader* do Databricks.
2. **Leitura da bronze pela silver.** A data da venda é texto na bronze, então o filtro lê a tabela toda. Com a bronze incremental, bastaria ler as linhas novas.
3. **Arquivos muito grandes.** A numeração das linhas ordena cada arquivo em uma única tarefa. Dividir o arquivo na origem resolveria.
4. **Fato.** Com muitos GB, usar *liquid clustering* por data, em vez de partições fixas.
5. **Relatórios.** Atualizar só os grupos alterados, em vez de recalcular tudo.
6. **Cluster.** Mais nós com autoescala, depois de medir. Aumentar o cluster antes de corrigir os itens acima só esconderia o problema.

O modelo da gold, as regras de qualidade e o identificador da venda não mudariam.

## Questão 04: Data Factory ou orquestração nativa do Databricks

**RECOMENDAÇÃO:** manter o Data Factory como orquestrador principal e passar a sequência de notebooks para um único job do Databricks, acionado por ele.

| Critério | Data Factory | Jobs do Databricks | Modelo recomendado |
|---|---|---|---|
| Custo | Cobra por atividade. O cluster interativo tem preço maior por hora que o de job | Tarefas do mesmo job dividem o cluster | Um cluster por execução |
| Operação | Bom para mover arquivos entre sistemas. Pouco detalhe do que falhou no notebook | Repete só a tarefa que falhou | Ingestão no Data Factory e tratamento no Databricks |
| Governança | Identidade gerenciada e monitoramento da Azure | Linhagem no Unity Catalog | Uma entrada única, com linhagem na silver e na gold |

Se o Databricks for o único destino e as fontes continuarem sendo só arquivos no lake, a orquestração nativa sozinha é mais simples, e o Data Factory pode sair. Com fontes
variadas, como bancos locais e SaaS, ele se paga pelos conectores.

A versão entregue aciona um notebook por tabela, na ordem da planilha. É fácil de ler e de reprocessar, mas são 12 execuções de notebook, uma por linha da planilha. O job único é o próximo passo.

## Riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| Vendas em análise serem duplicidade | Total 17,9% maior que o real | `valor_em_analise` nos relatórios e pergunta 1 |
| Correção de venda sem identificador | Valor contado duas vezes | Pergunta 3 |
| Definições do Data Factory não executadas na Azure | Ajustes na implantação | Roteiro com validações em [implantacao.md](implantacao.md) |
| Planilha editada com erro | Etapa não roda ou falha | Planilha gerada por script e versionada no Git |
| Venda com mais de 3 dias de atraso | Fica fora da carga incremental | O notebook 004 mostra a venda em um aviso, que precisa ser olhado. `p_modo = completa` a recupera |
| Venda com data futura errada | A janela avança e as vendas seguintes ficam de fora | O mesmo aviso do 004 |
