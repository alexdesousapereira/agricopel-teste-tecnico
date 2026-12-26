# ADR 0003: Mapping Data Flow na bronze

**Status:** substituída pela [ADR 0007](0007-notebook-na-bronze.md)

## Contexto

Qualquer número da gold precisa ser rastreável até a linha do arquivo, e a bronze é processada pelo Data Factory.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Atividade Copy | Mais barata e rápida | Acrescenta o nome do arquivo, mas não o número da linha |
| Mapping Data Flow | Numera as linhas com a transformação de chave substituta | Inicia um cluster Spark, com alguns minutos de espera e custo maior |
| Notebook do Databricks | Flexível | A bronze deixaria de ser do Data Factory |

## Decisão

Usar Copy na landing e Mapping Data Flow na bronze, com uma única partição, para manter a ordem das linhas. A bronze é refeita com todos os arquivos da landing.

## Consequências

- Custo e tempo maiores que os da Copy.
- Refazer tudo dispensa controle de arquivos na bronze e recupera falhas sozinho, mas o custo cresce com o histórico.
- A ordem depende da leitura em partição única e precisa ser validada no primeiro uso na Azure.
- Arquivos muito grandes exigirão outra solução.
