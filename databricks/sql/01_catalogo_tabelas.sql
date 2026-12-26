-- Registra no Unity Catalog as tabelas que os notebooks gravam no ADLS. Execute depois da primeira carga.
-- Se a conta não for stvendaslakehousedev, troque o nome abaixo.
CREATE CATALOG IF NOT EXISTS vendas;
CREATE SCHEMA IF NOT EXISTS vendas.silver;
CREATE SCHEMA IF NOT EXISTS vendas.gold;
CREATE SCHEMA IF NOT EXISTS vendas.controle;

CREATE TABLE IF NOT EXISTS vendas.silver.clientes USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/clientes';
CREATE TABLE IF NOT EXISTS vendas.silver.produtos USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/produtos';
CREATE TABLE IF NOT EXISTS vendas.silver.vendas USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/vendas';
CREATE TABLE IF NOT EXISTS vendas.silver.vendas_rejeitadas USING DELTA LOCATION 'abfss://silver@stvendaslakehousedev.dfs.core.windows.net/vendas_rejeitadas';

CREATE TABLE IF NOT EXISTS vendas.gold.dim_cliente USING DELTA LOCATION 'abfss://gold@stvendaslakehousedev.dfs.core.windows.net/dim_cliente';
CREATE TABLE IF NOT EXISTS vendas.gold.dim_produto USING DELTA LOCATION 'abfss://gold@stvendaslakehousedev.dfs.core.windows.net/dim_produto';
CREATE TABLE IF NOT EXISTS vendas.gold.dim_calendario USING DELTA LOCATION 'abfss://gold@stvendaslakehousedev.dfs.core.windows.net/dim_calendario';
CREATE TABLE IF NOT EXISTS vendas.gold.fato_vendas USING DELTA LOCATION 'abfss://gold@stvendaslakehousedev.dfs.core.windows.net/fato_vendas';
CREATE TABLE IF NOT EXISTS vendas.gold.rel_vendas_pais_produto USING DELTA LOCATION 'abfss://gold@stvendaslakehousedev.dfs.core.windows.net/rel_vendas_pais_produto';
CREATE TABLE IF NOT EXISTS vendas.gold.rel_desempenho_tipo_cliente USING DELTA LOCATION 'abfss://gold@stvendaslakehousedev.dfs.core.windows.net/rel_desempenho_tipo_cliente';

CREATE TABLE IF NOT EXISTS vendas.controle.validacoes USING DELTA LOCATION 'abfss://controle@stvendaslakehousedev.dfs.core.windows.net/validacoes';

COMMENT ON TABLE vendas.gold.fato_vendas IS 'Uma linha por venda recebida. arquivo_origem e linha_origem apontam para a linha do arquivo.';
COMMENT ON TABLE vendas.gold.rel_vendas_pais_produto IS 'Questão 01. valor_em_analise: parte do total com vendas iguais em mais de um produto.';
COMMENT ON TABLE vendas.gold.rel_desempenho_tipo_cliente IS 'Questão 02. qtd_vendas conta registros e qtd_unidades soma a quantidade.';
