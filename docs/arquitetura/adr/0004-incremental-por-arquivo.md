# ADR 0004: Incremental por arquivo, e não por data

**Status:** substituída pela [ADR 0008](0008-incremental-pela-data-de-ingestao.md)

## Contexto

Os arquivos chegam periodicamente e podem ser reenviados. Reprocessar não pode duplicar nem perder vendas.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Filtrar pela maior data da fato | Simples | Perde vendas atrasadas e novas vendas da mesma data |
| Processar tudo sempre | Sem controle | O custo cresce com o histórico |
| Comparar arquivos recebidos e concluídos | Cobre atrasos, reenvios e falhas | Exige uma tabela de controle |

## Decisão

Registrar em `controle.arquivos_processados` cada arquivo concluído por etapa. O registro é a última ação, então uma falha deixa o arquivo pendente.

## Consequências

- O arquivo é identificado pela carga e pelo nome, como `20270104080000/vendas.csv`. Um reenvio é um arquivo novo, e a repetição é tratada venda a venda ([ADR 0005](0005-identidade-da-venda.md)).
- Um cadastro novo refaz todos os meses, pois pode mudar os alertas.
