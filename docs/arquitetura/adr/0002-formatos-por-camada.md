# ADR 0002: Parquet na silver e Delta na gold

**Status:** substituída pela [ADR 0009](0009-incremental-pela-data-da-venda.md)

## Contexto

A definição do projeto é bronze e silver em Parquet e gold em Delta. O Parquet não tem transação nem `MERGE`.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Silver em Delta | Escrita atômica e `MERGE` | Foge do padrão definido para o projeto |
| Silver em Parquet, refeita por inteiro | Simples | O custo cresce com o histórico |
| Silver em Parquet, refeita por mês | Limita o que é reescrito | Exige recalcular o mês inteiro |

## Decisão

Manter a silver em Parquet, particionada por ano e mês, e refazer só os meses com arquivos novos. A gold usa Delta, pois é lida por usuários durante a carga.

## Consequências

- Repetir a carga dá o mesmo resultado, porque o mês é recalculado a partir da bronze.
- Uma falha durante a escrita pode deixar um mês incompleto na silver. A gold não é afetada, pois só roda depois da conciliação, e a próxima execução refaz o mês.
- É o primeiro ponto a revisar se o volume crescer.
