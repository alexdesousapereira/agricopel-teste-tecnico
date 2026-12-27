-- Questão 01: total de vendas por país e produto
SELECT pais, produto, valor_total, qtd_vendas, valor_em_analise
FROM vendas_dev.gold.rel_vendas_pais_produto
ORDER BY pais, produto;

-- Questão 02: desempenho por tipo de cliente
SELECT tipo_cliente, valor_total, qtd_vendas, qtd_unidades, ticket_medio, valor_em_analise
FROM vendas_dev.gold.rel_desempenho_tipo_cliente
ORDER BY valor_total DESC;
