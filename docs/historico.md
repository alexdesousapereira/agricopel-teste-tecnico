# Histórico

## 25/12/2026

- Leitura do case, dos requisitos, dos notebooks de referência, do orquestrador e das boas práticas.
- Medição dos três arquivos. Achados principais: quantidade sem separador de milhar e vendas iguais em dois produtos em quatro meses.
- Spec Kit iniciado; constituição, especificação, plano e tarefas escritos.
- Implementação das regras, notebooks, orquestrador, definições do Data Factory e simulador local.
- Três execuções locais: inicial, repetida e completa. A fato ficou com 700 vendas nas três.
- Documentação, diagrama e apresentação.

### Simplificação

- Data Factory reduzido de 9 para 5 pipelines, no modelo do projeto Fabric: Lookup, ForEach e uma atividade.
- Um notebook por tabela na silver e na gold, com uma linha para cada no orquestrador.
- Saiu o controle de arquivos por hash. A landing guarda uma pasta por carga, a bronze é refeita e o reenvio é tratado venda a venda.
- Testes e evidências refeitos.

## 26/12/2026

- Bronze: os dois data flows foram trocados pelo notebook `001 Bronze`, chamado uma vez por tabela ([ADR 0007](arquitetura/adr/0007-notebook-na-bronze.md)). Os demais notebooks avançaram um número.
- O Data Factory agora só move arquivos e orquestra. Saíram também os datasets de CSV, JSON e Parquet.
- Testes novos da bronze, e testes e evidências refeitos. Falta executar na Azure.

### Notebooks em código direto

- Os notebooks foram reescritos no estilo dos exemplos fornecidos, sem funções. A biblioteca `databricks/src` saiu.
- As colunas do orquestrador viraram parâmetros dos notebooks, com o tipo de carga (`SourceLoad`) e o filtro (`SourceFilter`) por tabela.
- Bronze, `silver.vendas`, dimensões e fato são incrementais pela data de ingestão ([ADR 0008](arquitetura/adr/0008-incremental-pela-data-de-ingestao.md)). A tabela `controle.arquivos_processados` saiu.
- Constituição alterada para a versão 2.0.0: as regras ficam nos notebooks, e os testes executam os próprios notebooks.

### Incremental pela data da venda e limpeza do repositório

- Só vendas é incremental, na silver e na fato: maior data já gravada menos 3 dias, com `MERGE` ([ADR 0009](arquitetura/adr/0009-incremental-pela-data-da-venda.md)). A tabela `controle.execucoes` saiu.
- A silver passou de Parquet para Delta. A bronze continua em Parquet.
- Cinco containers no lugar de sete: `entrada` virou uma pasta da landing, e a planilha foi para `controle/config`.
- O ambiente Docker, os testes e as evidências locais saíram do GitHub e ficaram só na máquina de desenvolvimento.
- Constituição 3.0.0: vendas com atraso maior que a janela são detectadas e pedem carga completa.
- `ls_databricks` aponta para o cluster interativo, com identidade gerenciada.
- A conta de armazenamento `stvendaslakehousedev` substituiu o nome provisório nos notebooks, no `ls_adls` e nos scripts SQL.

### Terraform

- Scripts em `terraform/` para criar um ambiente `test`, separado do `dev`. Validados sem acesso à Azure; ainda não aplicados.
- README reescrito como guia do zero para qualquer conta da Azure: o que instalar, login, configuração, criação, execução, conferência e remoção.

### Landing simples e notebooks por camada

- O container `controle` saiu. A landing tem duas pastas: `metadata`, com a planilha, e `vendas`, com uma pasta por entidade ([ADR 0010](arquitetura/adr/0010-landing-simples-e-aviso-na-silver.md)).
- O Terraform envia os arquivos do case, e o `pl_landing` só confere se eles estão lá. Não há mais pasta de entrada nem de histórico.
- Notebooks em pastas `bronze`, `silver` e `gold`, com as bibliotecas no início e os parâmetros em seguida.
- Os notebooks `011 Validacao Gold` e `013 Consultas` saíram, e a manutenção passou a ser o `011`.
- Avaliados e descartados no mesmo dia: notebooks em Spark SQL e leitura dos arquivos direto do computador.
- Constituição 4.0.0: vendas com atraso maior que a janela aparecem em um aviso, sem parar a carga.

### Terraform em uma etapa

- As pastas `1-azure` e `2-databricks` viraram uma só. Um `terraform apply` cria o ambiente inteiro. Com o ID da conta do Databricks, ele também cria a política de rede que libera a API.
- Ambiente `test` criado na Azure em 26/12/2026. A primeira execução parou no bloqueio da API do Databricks. A política de rede resolveu, e o restante foi criado em seguida.
- O `pl_master` ainda não foi executado na Azure.

### Cópia da rede local, agente e apresentação (27/12/2026)

- O `pl_landing` passou a copiar os arquivos da rede local, com Copy, e vem desativado na planilha ([ADR 0011](arquitetura/adr/0011-copia-da-rede-local-desativada.md)).
- O agente Genie **Analista de Vendas** substitui o Power BI como consumo ([ADR 0012](arquitetura/adr/0012-agente-no-consumo.md)). Ainda não criado no Databricks.
- O Terraform passou a criar o Key Vault e a ligação `ir-local`. Diagrama refeito, com Terraform e agente.
- Apresentação refeita no modelo do case, com 14 slides e roteiro de 19,5 minutos.
- Testes fora da Azure: 55 aprovados, mais 7 simulações do Terraform.
- Repositório renomeado para `agricopel-teste-tecnico`.
- O `terraform destroy` do ambiente `test` parou antes do fim: restaram o workspace, o grupo de recursos e a política de rede.

### Questões 03 e 04 revistas

- Questão 03 com estratégia de particionamento por faixa de volume.
- Questão 04: a recomendação passou do modelo misto para a orquestração nativa do Databricks, a pedido do responsável. A entrega continua com o Data Factory.
- Apresentação reorganizada em pedido, solução, respostas, evolução e conclusão: 18 slides e 19,5 minutos.

### Bloqueio da API da conta do Databricks (27/12/2026)

- O `terraform plan` do `test` parou em `account's ingress network policy`. A trava é a `account-policy`, diferente da política do workspace, e só se libera pela tela. README corrigido.
- Com a regra criada na tela, a API abriu em menos de 1 hora, e o `terraform plan` passou: 62 itens a criar.
- O workspace antigo deixou na Azure o grupo `rg-vendas-lakehouse-test-databricks`, que precisa ser resolvido antes do próximo `apply`.

### Documentação da solução em Word e PDF (27/12/2026)

- Criada no modelo do responsável, com as cores e a fonte da apresentação: 18 páginas, com os cinco pipelines desenhados a partir dos JSON, e prints do Data Factory e da liberação da API.

### Correção no `terraform apply` do `test` (27/12/2026)

- O `apply` criou o workspace, o cluster e as conexões, e parou no integration runtime: o Data Factory não aceita sublinhado nesse nome. `ir_local` passou a `ir-local`.
- O `terraform plan` seguinte passou: 11 itens a criar, nenhum a alterar ou apagar.
- O grupo `rg-vendas-lakehouse-test-databricks` foi reaproveitado pelo workspace novo e está em uso. Não deve ser apagado.

### Agente ampliado e apresentação voltada às respostas (27/12/2026)

- Agente: 9 medidas, com ticket médio e preço médio, 4 perspectivas calculadas, 2 filtros, 10 consultas de exemplo, com top 3 e top 2 por país, e 5 testes. Consultas conferidas em Spark com valores calculados do `vendas.csv`.
- Apresentação: as quatro perguntas do case no começo, cada resposta em um slide e um resumo no fim. Saíram os avisos sobre execução na Azure, que continuam no README e na documentação. São 19 slides e 19,5 minutos.

### Gráficos nas respostas do agente (27/12/2026)

- Instruções sobre quando gerar um gráfico e qual tipo usar, e três exemplos que pedem gráfico. O Genie não tem campo de "skill" nem de tipo de gráfico na definição do agente. O resultado visual ainda precisa ser conferido no Databricks.

### Execução na Azure e evidências (27/12/2026)

- `pl_master` executado com sucesso no `test`: 25 clientes, 42 produtos e 700 vendas na bronze; 700 na silver, sem rejeitadas; 700 na gold, com R$ 127.931.598,50.
- Duas cargas na fato: a primeira incluiu 700 vendas, e a segunda atualizou 70 e não incluiu nenhuma.
- Agente atualizado no Databricks: três perguntas respondidas com os valores certos e com gráfico.
- Seção 7, **Evidências de execução**, criada na documentação em Word e PDF, com um exemplo de resposta e o link do agente.

### Apresentação mais curta e focada em resultados (27/12/2026)

- Saíram três slides: recarga, rastreabilidade e perguntas ao solicitante. Os temas continuam na documentação e nas notas.
- O slide 6 mostra os seis problemas dos dados e o tratamento de cada um. O 7 separa problema, impacto e tratamento. São 16 slides e 17 minutos.

**Pendências**

- Rodar os testes da aba **Benchmark** do agente e validar as permissões com usuários reais.
- Respostas do solicitante, principalmente sobre as vendas em análise.
