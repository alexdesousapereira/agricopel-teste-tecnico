-- De um número do relatório 01 até o arquivo e a linha: Produto 3 no Canadá
SELECT f.valor_total, f.quantidade, f.arquivo_origem, f.linha_origem, f.alertas
FROM vendas_dev.gold.fato_vendas AS f
JOIN vendas_dev.gold.dim_cliente AS c ON c.sk_cliente = f.sk_cliente
JOIN vendas_dev.gold.dim_produto AS p ON p.sk_produto = f.sk_produto
WHERE c.pais = 'Canadá' AND p.produto = 'Produto 3'
ORDER BY f.valor_total DESC;

-- O arquivo original está em landing/vendas/<arquivo_origem>
