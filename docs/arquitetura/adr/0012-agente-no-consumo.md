# ADR 0012: Agente do Databricks no lugar do Power BI

**Status:** aceita, a pedido do responsável pelo projeto

## Contexto

O case pede duas respostas, por país e produto e por tipo de cliente. A diretoria costuma fazer variações dessas perguntas.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Painel no Power BI | Visual fixo e conhecido | Mais uma ferramenta, com licença e modelo próprios. Cada pergunta nova pede um visual |
| Agente Genie | Pergunta em português, na mesma plataforma e com as mesmas permissões | A consulta é gerada a cada pergunta e pode errar |

## Decisão

- O consumo é feito só pelo agente **Analista de Vendas**.
- O notebook `012` cria e atualiza o agente. Não foi usado o recurso do Terraform, porque as tabelas só existem depois da primeira carga, e o `dev` não é criado por Terraform.
- O agente lê a fato e duas dimensões, com dois joins definidos. Os relatórios prontos ficam de fora, para haver um só caminho até cada número, e servem de conferência.
- As duas perguntas do case são também testes, na aba **Benchmark**.

## Consequências

- A gold passa a ser registrada no Unity Catalog. A partir daí, valem as permissões da tabela, e o notebook dá leitura e escrita à identidade do Data Factory.
- O catálogo pertence à conta do Databricks, e não ao ambiente: precisa ser apagado à parte.
- Há o custo de um SQL Warehouse, cobrado enquanto está ligado.
- O agente ainda não foi criado no Databricks. As consultas foram conferidas com os relatórios fora da Azure.
