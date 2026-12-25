# Modelo de dados

## Bronze (Parquet, refeita a cada carga)

Colunas do arquivo, todas em texto, mais:

| Coluna | Tipo | Conteúdo |
|---|---|---|
| `_arquivo_origem` | string | Carga e nome do arquivo: `20270104080000/vendas.csv` |
| `_linha_origem` | bigint | Linha no arquivo. No CSV, o cabeçalho é a linha 1 |
| `_dt_ingestao` | timestamp | Data e hora da carga, em UTC |

## Silver (Parquet)

| Tabela | Chave | Partição |
|---|---|---|
| `clientes` | `tipo_cliente` + `pais` | Nenhuma |
| `produtos` | `produto` + `preco_unitario` | Nenhuma |
| `vendas` | `id_venda` | `ano`, `mes` |
| `vendas_rejeitadas` | `_arquivo_origem` + `_linha_origem` | `ano`, `mes` (0 se a data for inválida) |

`quantidade` é a quantidade do arquivo, com o milhar recuperado. `quantidade_calculada` é `valor_total / preco_unitario`.

## Gold (Delta)

| Tabela | Granularidade | Chave |
|---|---|---|
| `dim_cliente` | Tipo de cliente e país | `sk_cliente` |
| `dim_produto` | Produto | `sk_produto` |
| `dim_calendario` | Dia | `sk_data` (aaaammdd) |
| `fato_vendas` | Venda recebida | `id_venda` |
| `rel_vendas_pais_produto` | País e produto | `pais` + `produto` |
| `rel_desempenho_tipo_cliente` | Tipo de cliente | `tipo_cliente` |

## Controle (Delta)

| Tabela | Conteúdo |
|---|---|
| `arquivos_processados` | Arquivos concluídos por etapa |
| `execucoes` | Linhas lidas, gravadas, rejeitadas e repetidas |
| `validacoes` | Resultado dos testes da gold |
