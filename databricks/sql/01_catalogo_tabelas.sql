-- Registra a silver no Unity Catalog, para a engenharia. O catálogo e a gold são registrados pelo notebook 012 Agente Vendas:
-- execute-o antes. Depois do registro, valem as permissões da tabela: a identidade do pipeline precisa delas para gravar.
-- Se a conta não for stvendaslakehousedev, troque o nome abaixo.
CREATE SCHEMA IF NOT EXISTS vendas_dev.silver;

CREATE TABLE IF NOT EXISTS vendas_dev.silver.clientes USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/clientes';
CREATE TABLE IF NOT EXISTS vendas_dev.silver.produtos USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/produtos';
CREATE TABLE IF NOT EXISTS vendas_dev.silver.vendas USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/vendas';
CREATE TABLE IF NOT EXISTS vendas_dev.silver.vendas_rejeitadas USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/vendas_rejeitadas';

GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA vendas_dev.silver TO `sp-vendas-pipeline`;
