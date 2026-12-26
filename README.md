# Lakehouse de vendas: Azure Data Factory e Databricks

Resolução do case técnico de Engenharia de Dados Sênior. O pipeline recebe clientes, produtos e vendas, trata os dados em quatro camadas e
publica dois relatórios: vendas por país e produto, e desempenho por tipo de cliente.

![Arquitetura](docs/arquitetura/arquitetura.png)

| Camada | Formato | Quem processa | Código |
|---|---|---|---|
| Landing | Original (CSV e JSON) | Data Factory, Copy | [pl_landing](datafactory/pipeline/pl_landing.json) |
| Bronze | Parquet | Databricks | [notebook 001](databricks/notebooks) |
| Silver | Parquet | Databricks | [notebooks 002 a 004](databricks/notebooks) |
| Gold | Delta | Databricks | [notebooks 005 a 011](databricks/notebooks) |

O que rodar, e em que ordem, está em [Orquestrador.xlsx](orquestrador/Orquestrador.xlsx). O Data Factory lê uma aba por camada, e cada
linha das abas Bronze, Silver e Gold aponta para um notebook. Na bronze ele é o mesmo para as três tabelas; na silver e na gold, um por tabela.

As colunas da planilha são os parâmetros dos notebooks: origem, destino, formato, chave, partição e tipo de carga. Com `SourceLoad = incremental`, o
notebook lê só o que chegou depois da última carga; com `full`, lê tudo.

São cinco pipelines: `pl_master` chama `pl_landing`, `pl_bronze`, `pl_silver` e `pl_gold`. Os quatro têm a mesma forma: ler a planilha, percorrer as
linhas ativas e executar uma atividade para cada uma.

## Resultado

| Medida | Valor |
|---|---|
| Vendas recebidas, tratadas e publicadas | 700 de 700 |
| Valor total | R$ 127.931.598,50 |
| Vendas em análise (alerta A05) | 280, em 140 pares |
| Valor possivelmente contado em dobro | R$ 22.959.676,00 (17,9% do total) |

**Atenção ao último número.** Em out/2018, jun/2019, out/2019 e dez/2019, toda venda aparece igual em dois produtos. Pode ser um erro da origem ou um
padrão real. As vendas foram mantidas e marcadas, até o solicitante responder.

Contagens e testes de cada execução: [evidencias/contagens.md](evidencias/contagens.md). Notebooks com as saídas: [evidencias/notebooks](evidencias/notebooks).

## O que foi executado e o que não foi

| Parte | Situação |
|---|---|
| Notebooks da bronze, da silver e da gold | Executados localmente, com Spark 3.5 e Delta 3.3 em Docker |
| Landing | Executada por um [simulador local](local/simular_datafactory.py), que lê a mesma planilha e gera as mesmas pastas |
| Definições do Data Factory | Escritas em JSON. Referências e parâmetros conferidos por teste, mas **não publicadas nem executadas na Azure** |
| `000 Setup` e scripts SQL | Escritos, não executados: dependem do Unity Catalog |

O roteiro para publicar e validar na Azure está em [docs/implantacao.md](docs/implantacao.md).

## Como executar localmente

É preciso ter o Docker com o Compose. O lake fica em um volume Docker.

```bash
docker compose build
docker compose run --rm pipeline                                                      # carga incremental
docker compose run --rm pipeline                                                      # reenvia os mesmos arquivos: a fato não muda
docker compose run --rm pipeline python local/executar_pipeline.py --modo completa    # reprocessa tudo
docker compose run --rm pipeline python local/gerar_evidencias.py                     # atualiza evidencias/
```

No Git Bash do Windows, defina antes `MSYS_NO_PATHCONV=1`.

| Opção de `executar_pipeline.py` | Efeito |
|---|---|
| `--modo` | `incremental` (padrão) refaz só os meses com arquivos novos. `completa` refaz todos |
| `--origem` | Pasta com os arquivos de entrada. Padrão: `dados` |
| `--evidencias` | Pasta para salvar os notebooks com as saídas |
| `--extras 012 013` | Roda também a manutenção e as consultas |
| `--limpar` | Apaga o lake local antes de começar |

## Como testar

```bash
docker compose run --rm testes pytest -q -p no:cacheprovider tests/test_regras.py tests/test_datafactory.py tests/test_bronze.py
docker compose run --rm testes pytest -q -p no:cacheprovider tests/test_cargas.py    # ponta a ponta, alguns minutos
```

## Onde está cada coisa

| Caminho | Conteúdo |
|---|---|
| [docs/documentacao-tecnica.md](docs/documentacao-tecnica.md) | Os 12 tópicos do case e as questões 01 a 04 |
| [docs/arquitetura/adr](docs/arquitetura/adr) | Decisões, com alternativas e consequências |
| [docs/fonte-dados.md](docs/fonte-dados.md) | O que foi medido nos arquivos |
| [specs/001-lakehouse-vendas](specs/001-lakehouse-vendas/spec.md) | Especificação, plano e tarefas (Spec Kit) |
| [apresentacao](apresentacao) | Apresentação executiva |
| `databricks/notebooks` | Regras e cargas em PySpark, um passo por célula |
| `databricks/sql` | Catálogo, permissões e consultas |
| `datafactory` | Pipelines, datasets, conexões e gatilho |
| `local` | Ambiente local e simulador do Data Factory |
