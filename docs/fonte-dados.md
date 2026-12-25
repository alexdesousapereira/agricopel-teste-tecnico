# O que foi medido nos arquivos

Tudo aqui é **fato**: saiu da leitura dos três arquivos recebidos. O case não traz dicionário de dados.

## Estrutura

| Arquivo | Linhas | Granularidade | Repetidas |
|---|---|---|---|
| `clientes.json` | 25 | `tipo_cliente` + `pais` (5 x 5) | 0 |
| `produtos.csv` | 42 | `produto` + `preco_unitario` (6 x 7) | 0 |
| `vendas.csv` | 700 | Não há identificador da venda | 0 |

- `clientes.json` tem um documento JSON por linha, e não uma lista.
- Não existe cliente individual: o cadastro é a combinação de segmento e país.
- Cada produto tem os mesmos 7 preços. **Um join só por `produto` transformaria 700 vendas em 4.900.**
- Todas as vendas têm par nos dois cadastros.
- O período vai de 09/2018 a 12/2019, sempre no dia 1º do mês.

## Problemas encontrados

| Problema | Linhas | Exemplo | Tratamento |
|---|---|---|---|
| `quantidade` perdeu o separador de milhar | 499 | `2.47` é 2.470 e `1.619` é 1.619 | Recuperada pela conciliação com o valor |
| `quantidade` com `.0` | 201 | `888.0` é 888 | Leitura literal |
| Quantidade arredondada na origem | 36 | 1.619 x R$ 20 = R$ 32.380, mas o valor é R$ 32.370 | Alerta A01 |
| Valores em texto | 700 | `" R$ 32.370,00 "` | Convertidos em decimal |
| Espaços nas pontas | 700 | `" Produto 1 "` | Removidos |
| Mês escrito errado | 35 | `Abil` | Mês calculado pela data. Alerta A04 |
| Venda igual em dois produtos | 280 | Ver abaixo | Alerta A05 |

Somar `quantidade` como veio daria 123.688. O valor correto é 1.125.824 unidades: **um erro de 9 vezes que não gera falha técnica alguma**.

As 36 quantidades arredondadas têm exatamente meia unidade de diferença: a origem calculou o valor com 1.618,5 e exportou 1.619. O efeito
somado é de 18 unidades e R$ 2.340,50. Por isso, `valor_total` é a referência, e não `quantidade x preço`.

## Vendas iguais em dois produtos

| Mês | Vendas | Em pares |
|---|---|---|
| 10/2018 | 70 | 70 |
| 06/2019 | 70 | 70 |
| 10/2019 | 70 | 70 |
| 12/2019 | 70 | 70 |
| Outros 12 meses | 35 por mês | 0 |

Nesses quatro meses, cada venda tem outra com a mesma data, país, tipo de cliente, quantidade, preço e valor, mudando só o produto. São 140 pares.
Se uma de cada par for indevida, o total cai R$ 22.959.676,00, de R$ 127,9 milhões para R$ 105,0 milhões.

Os dados não dizem qual das duas seria a correta, nem se há erro. Por isso, nenhuma foi removida.

## Preço e tipo de cliente

| Tipo de cliente | Preços praticados |
|---|---|
| Governo | R$ 7, R$ 20 e R$ 350 |
| Grandes Empresas | R$ 125 |
| Médias Empresas | R$ 15 |
| Pequenas Empresas | R$ 300 |
| Vendas Online | R$ 12 |

O preço acompanha o tipo de cliente, e não o produto. É por isso que ele fica na fato, e não na dimensão de produto.
