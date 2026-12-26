# Modelo de dados

## Bronze (Parquet, uma partição por lote)

Colunas do arquivo, todas em texto, mais:

| Coluna | Tipo | Conteúdo |
|---|---|---|
| `_arquivo_origem` | string | Carga e nome do arquivo: `20270104080000/vendas.csv` |
| `_linha_origem` | bigint | Linha no arquivo. No CSV, o cabeçalho é a linha 1 |
| `_dt_ingestao` | timestamp | Data e hora da carga, em UTC |
| `_lote` | bigint | Partição: a pasta da carga na landing |

## Silver (Parquet)

| Tabela | Chave | Partição |
|---|---|---|
| `clientes` | `tipo_cliente` + `pais` | Nenhuma |
| `produtos` | `produto` + `preco_unitario` | Nenhuma |
| `vendas` | `id_venda` | `ano`, `mes` |
| `vendas_rejeitadas` | `_arquivo_origem` + `_linha_origem` | `ano`, `mes` (0 se a data for inválida) |

Todas têm `_dt_ingestao`. Exceto nas rejeitadas, `_dt_processamento` guarda quando a silver gravou a linha, e é o filtro incremental da gold.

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
| `execucoes` | Por carga: linhas lidas, gravadas, rejeitadas e repetidas, e até que data os dados foram processados |
| `validacoes` | Resultado dos testes da gold |
