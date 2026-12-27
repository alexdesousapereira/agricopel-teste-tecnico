-- Acesso por grupo do Entra ID. Cada grupo recebe o mínimo necessário.
-- Leitura da gold: quem pergunta ao agente Analista de Vendas. Compartilhe também o agente, em Share, com a permissão Can view
GRANT USE CATALOG ON CATALOG vendas_dev TO `grp-vendas-consumo`;
GRANT USE SCHEMA, SELECT ON SCHEMA vendas_dev.gold TO `grp-vendas-consumo`;

-- Engenharia de dados: leitura de tudo, inclusive bronze, para suporte
GRANT USE CATALOG ON CATALOG vendas_dev TO `grp-vendas-engenharia`;
GRANT USE SCHEMA, SELECT ON SCHEMA vendas_dev.silver TO `grp-vendas-engenharia`;
GRANT USE SCHEMA, SELECT ON SCHEMA vendas_dev.gold TO `grp-vendas-engenharia`;
GRANT READ FILES ON EXTERNAL LOCATION loc_vendas_bronze TO `grp-vendas-engenharia`;
GRANT READ FILES ON EXTERNAL LOCATION loc_vendas_silver TO `grp-vendas-engenharia`;

-- Identidade do pipeline: a única que escreve. A landing é somente leitura para o Databricks
GRANT READ FILES ON EXTERNAL LOCATION loc_vendas_landing TO `sp-vendas-pipeline`;
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION loc_vendas_bronze TO `sp-vendas-pipeline`;
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION loc_vendas_silver TO `sp-vendas-pipeline`;
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION loc_vendas_gold TO `sp-vendas-pipeline`;
