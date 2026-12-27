# Requisitos do case

Extraídos de `requisitos/Case_Eng_Dados_Senior_Candidato.pptx` e de `requisitos/Requisitos.txt`. Em caso de dúvida, valem os originais.

| ID | Requisito | Onde é atendido |
|---|---|---|
| C01 | Ingerir os três arquivos sem transformação | `pl_landing`, `pl_bronze` |
| C02 | Registrar data de ingestão e arquivo de origem | Colunas `_dt_ingestao` e `_arquivo_origem` da bronze |
| C03 | Dados limpos, tipados e com regras explícitas | Notebook 004 |
| C04 | Vendas enriquecidas com clientes e produtos | Notebook 004, etapa de enriquecimento |
| C05 | Tabelas prontas para os relatórios, otimizadas | Notebooks 005 a 010 |
| O01 | Recorrência e reenvio de arquivos | Vários arquivos por entidade na landing, `id_venda`, `tr_vendas_diario` |
| O02 | Reprocessar não duplica nem perde, e inválidos não somem | `id_venda`, `vendas_rejeitadas`, conciliação |
| O03 | Rastrear até o arquivo e a linha | `arquivo_origem` e `linha_origem` na fato |
| O04 | Acesso por camada, sem credenciais no código | `02_permissoes.sql`, identidades gerenciadas |
| Q01 | Vendas por país e produto | `rel_vendas_pais_produto` e agente Analista de Vendas |
| Q02 | Total e quantidade por tipo de cliente | `rel_desempenho_tipo_cliente` e agente Analista de Vendas |
| Q03 | O que revisar se o volume crescer | [Documentação técnica](documentacao-tecnica.md) |
| Q04 | Data Factory ou Databricks na orquestração | [Documentação técnica](documentacao-tecnica.md) |
| E01 | Pipeline do ADF em JSON | `datafactory/` |
| E02 | Código das camadas | `databricks/` |
| E03 | Documentação técnica | `docs/` |
| E04 | Evidências de execução | Seção 7 da [documentação da solução](Documentacao_Lakehouse_Vendas.pdf) |
| E05 | Apresentação executiva de 15 a 20 minutos | `apresentacao/` |
| P01 | Quatro camadas: landing original, bronze em Parquet, silver e gold em Delta (a silver mudou a pedido em 26/12/2026, para usar `MERGE`) | Arquitetura |
| P02 | Landing copiada da rede local pelo Data Factory, desativada por padrão; bronze, silver e gold no Databricks (a bronze mudou a pedido em 26/12/2026) | `datafactory/`, `databricks/` |
| P03 | Orquestrador em Excel lido pelo Data Factory | `orquestrador/Orquestrador.xlsx` |
| P04 | Diagrama no estilo do modelo fornecido | `docs/arquitetura/` |
| P06 | Respostas às questões 01 e 02 por um agente do Databricks, no lugar do Power BI (pedido em 27/12/2026) | Notebook 012 |
| P07 | Ambiente criado por Terraform | `terraform/` |
| P05 | Especificação com o Spec Kit | `specs/`, `.specify/` |
