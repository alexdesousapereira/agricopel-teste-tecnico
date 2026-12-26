# ADR 0006: Orquestrador em planilha

**Status:** aceita

## Contexto

O projeto segue o modelo do `Orquestrador.xlsx`, com uma aba por camada lida pelo Data Factory.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Pipelines fixos | Sem dependência externa | Cada entidade nova exige alterar o pipeline |
| Planilha no lake | Fácil de ler e editar | Sem validação de tipos nem histórico próprio |
| Tabela em banco ou Delta | Validação e histórico | Mais um componente |

## Decisão

Usar a planilha, gerada por código e versionada no Git, com uma coluna `Flag` para ligar e desligar cada linha. Há um pipeline por camada e, nas abas Silver e Gold, uma linha e um notebook por tabela.

## Consequências

- Um pipeline por camada, sem pipelines filhos, segue o modelo de referência do projeto Fabric.
- Todos os notebooks usam o mesmo cluster interativo. Um job único do Databricks teria custo menor por hora.
- As células têm valores, e não fórmulas, para a leitura não depender de cálculo do Excel.
- Um teste confere se as colunas e os notebooks citados existem.
