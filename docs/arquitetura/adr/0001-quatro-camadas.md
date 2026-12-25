# ADR 0001: Landing antes da bronze

**Status:** aceita

## Contexto

O case pede Bronze, Prata e Ouro, com a ingestão sem transformação. O projeto usa a bronze em Parquet, e converter o formato já é uma mudança.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Três camadas, com a bronze no formato original | Menos etapas | Ler CSV e JSON a cada carga, sem colunas de linhagem |
| Três camadas, com a bronze em Parquet | Consultável | Perde o arquivo original |
| Landing original e bronze em Parquet | Preserva o original e facilita a consulta | Uma camada a mais |

## Decisão

Usar quatro camadas. A landing guarda o arquivo byte a byte, e a bronze guarda o mesmo conteúdo em Parquet, como texto.

## Consequências

- A bronze pode ser refeita a partir da landing.
- O dado fica armazenado duas vezes. No volume atual, isso é irrelevante.
