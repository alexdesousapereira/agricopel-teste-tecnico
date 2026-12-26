-- Acesso por grupo do Entra ID. Cada grupo recebe o mínimo necessário.
-- Leitura da gold: analistas e Power BI
GRANT USE CATALOG ON CATALOG vendas TO `grp-vendas-consumo`;
GRANT USE SCHEMA, SELECT ON SCHEMA vendas.gold TO `grp-vendas-consumo`;

-- Engenharia de dados: leitura de tudo, inclusive bronze e controle, para suporte
GRANT USE CATALOG ON CATALOG vendas TO `grp-vendas-engenharia`;
GRANT USE SCHEMA, SELECT ON SCHEMA vendas.silver TO `grp-vendas-engenharia`;
GRANT USE SCHEMA, SELECT ON SCHEMA vendas.gold TO `grp-vendas-engenharia`;
GRANT USE SCHEMA, SELECT ON SCHEMA vendas.controle TO `grp-vendas-engenharia`;
GRANT READ FILES ON EXTERNAL LOCATION loc_vendas_bronze TO `grp-vendas-engenharia`;
GRANT READ FILES ON EXTERNAL LOCATION loc_vendas_silver TO `grp-vendas-engenharia`;

-- Identidade do pipeline: a única que escreve. A landing é somente leitura para o Databricks
GRANT READ FILES ON EXTERNAL LOCATION loc_vendas_landing TO `sp-vendas-pipeline`;
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION loc_vendas_bronze TO `sp-vendas-pipeline`;
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION loc_vendas_silver TO `sp-vendas-pipeline`;
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION loc_vendas_gold TO `sp-vendas-pipeline`;
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION loc_vendas_controle TO `sp-vendas-pipeline`;
