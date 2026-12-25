# Histórico

## 25/12/2026

- Leitura do case, dos requisitos, dos notebooks de referência, do orquestrador e das boas práticas.
- Medição dos três arquivos. Achados principais: quantidade sem separador de milhar e vendas iguais em dois produtos em quatro meses.
- Spec Kit iniciado; constituição, especificação, plano e tarefas escritos.
- Implementação das regras, notebooks, orquestrador, definições do Data Factory e simulador local.
- Três execuções locais: inicial, repetida e completa. A fato ficou com 700 vendas nas três.
- Documentação, diagrama e apresentação.

### Simplificação

- Data Factory reduzido de 9 para 5 pipelines, no modelo do projeto Fabric: Lookup, ForEach e uma atividade.
- Um notebook por tabela na silver e na gold, com uma linha para cada no orquestrador.
- Saiu o controle de arquivos por hash. A landing guarda uma pasta por carga, a bronze é refeita e o reenvio é tratado venda a venda.
- Testes e evidências refeitos.

**Pendências**

- Publicar e validar o Data Factory e o Unity Catalog na Azure.
- Respostas do solicitante, principalmente sobre as vendas em análise.
