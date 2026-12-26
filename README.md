# Lakehouse de vendas: Azure Data Factory e Databricks

Resolução do case técnico de Engenharia de Dados Sênior. O pipeline recebe clientes, produtos e vendas, trata os dados em quatro camadas e
publica dois relatórios: vendas por país e produto, e desempenho por tipo de cliente.

![Arquitetura](docs/arquitetura/arquitetura.png)

| Camada | Formato | Quem processa | Código |
|---|---|---|---|
| Landing | Original (CSV e JSON) | Arquivos enviados pelo Terraform e conferidos pelo Data Factory | [pl_landing](datafactory/pipeline/pl_landing.json) |
| Bronze | Parquet | Databricks | [notebook 001](databricks/notebooks/bronze) |
| Silver | Delta | Databricks | [notebooks 002 a 004](databricks/notebooks/silver) |
| Gold | Delta | Databricks | [notebooks 005 a 010](databricks/notebooks/gold) |

O que rodar, e em que ordem, está em [Orquestrador.xlsx](orquestrador/Orquestrador.xlsx). O Data Factory lê uma aba por camada, e cada
linha das abas Bronze, Silver e Gold aponta para um notebook. Na bronze ele é o mesmo para as três tabelas; na silver e na gold, um por tabela.

As colunas da planilha são os parâmetros dos notebooks: origem, destino, formato, chave e tipo de carga. Só as vendas são incrementais: a silver e a
fato leem a partir da maior data de venda já gravada, menos 3 dias, e gravam com `MERGE`. As demais tabelas são pequenas e têm carga completa.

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

## Como executar do zero

O Terraform cria tudo em uma conta sua da Azure: armazenamento, Data Factory, Databricks, permissões, notebooks e pipelines. Quem prefere criar pelo portal
encontra o roteiro em [docs/implantacao.md](docs/implantacao.md).

| Passo | O que é feito | Tempo de espera |
|---|---|---|
| [1 a 4](#1-o-que-você-precisa-ter) | Instalar os programas, baixar o projeto, entrar na conta e configurar | |
| [5](#5-criar-os-recursos-na-azure) | Criar os recursos na Azure | Alguns minutos |
| [6](#6-liberar-a-api-do-databricks) | Liberar a API do Databricks, pelo navegador | Até 1 hora, em alguns casos 24 |
| [7](#7-configurar-o-databricks-e-o-data-factory) | Configurar o Databricks e o Data Factory | Alguns minutos |
| [8 e 9](#8-executar-o-pipeline) | Executar o pipeline e conferir o resultado | |

### 1. O que você precisa ter

**Na Azure**

| Item | Observação |
|---|---|
| Assinatura ativa | A conta gratuita serve, com o limite de núcleos citado abaixo |
| Função **Proprietário** na assinatura | Para criar os recursos e dar as permissões entre eles |
| Função **Administrador Global** no Microsoft Entra ID | Só para o primeiro acesso ao site da conta do Databricks, no passo 6 |
| 4 núcleos de máquina virtual livres na região | O cluster usa uma máquina de 4 núcleos. Desligue outros clusters, se o limite for baixo |

Use um usuário do próprio diretório, como `nome@suaempresa.onmicrosoft.com`. Contas pessoais (Outlook, Gmail) podem não conseguir entrar no site da conta do Databricks.

**Custo:** o ambiente é cobrado enquanto existir, mesmo parado, porque o Databricks cria um NAT Gateway. O cluster é cobrado enquanto está ligado, e desliga
sozinho após 15 minutos sem uso. Ao terminar, [apague tudo](#apagar-o-ambiente).

**No computador**

| Programa | Windows | macOS |
|---|---|---|
| Git | `winget install Git.Git` | `brew install git` |
| Azure CLI | `winget install Microsoft.AzureCLI` | `brew install azure-cli` |
| Terraform 1.9 ou mais novo | `winget install Hashicorp.Terraform` | `brew install hashicorp/tap/terraform` |

No Linux, siga as páginas oficiais: [Git](https://git-scm.com/downloads), [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) e
[Terraform](https://developer.hashicorp.com/terraform/install). Não é preciso ter Python, Spark nem Docker.

Abra um **terminal novo** e confira a instalação:

```bash
git --version
az version
terraform version
```

### 2. Baixar o projeto

```bash
git clone https://github.com/alexdesousapereira/agrotech-teste-tecnico.git
cd agrotech-teste-tecnico
```

### 3. Entrar na sua conta

O login é feito pelo **Microsoft Entra ID**, com o seu próprio usuário. O Terraform usa essa sessão e cria os recursos em seu nome: não é preciso registro de
aplicativo, senha nem chave.

```bash
az login --tenant SEU_DOMINIO.onmicrosoft.com
az account list --output table
az account set --subscription "ID_DA_ASSINATURA"
az account show
```

O último comando precisa mostrar o seu usuário e a assinatura em que o ambiente será criado.

### 4. Configurar

Entre em `terraform/1-azure` e copie o arquivo de exemplo:

```bash
cd terraform/1-azure
cp terraform.tfvars.example terraform.tfvars
```

No Prompt de Comando do Windows, use `copy` no lugar de `cp`. Abra o `terraform.tfvars` e preencha:

| Campo | O que colocar |
|---|---|
| `subscription_id` | O ID da assinatura, que aparece como `id` em `az account show` |
| `ambiente` | De 2 a 6 letras minúsculas ou números, como `test`. Entra no nome de todos os recursos |
| `regiao` | Região da Azure, como `eastus` ou `brazilsouth` |
| `enviar_dados` | `true` para já enviar os três arquivos do case |

**O nome do ambiente precisa ser só seu.** O armazenamento e o Data Factory têm nomes únicos em toda a Azure. Se `test` já estiver em uso, escolha outro, como `ana01`.
O nome `dev` é recusado, porque é o do ambiente original do projeto. Nos próximos passos, troque `test` pelo nome que você escolheu.

### 5. Criar os recursos na Azure

Ainda em `terraform/1-azure`:

```bash
terraform init
terraform plan
terraform apply
```

- `init` baixa os componentes do Terraform.
- `plan` mostra o que será criado, sem criar nada. Em um ambiente novo, o resumo tem só itens em `add`, com `0 to change` e `0 to destroy`.
- `apply` cria os recursos, depois que você responde `yes`.

São criados: grupo de recursos, armazenamento com quatro containers, Data Factory, Databricks, a identidade que liga o Databricks ao armazenamento, as permissões, a planilha
e os arquivos do case.

### 6. Liberar a API do Databricks

Contas do Databricks criadas a partir de 17/12/2026 bloqueiam as chamadas de API até um administrador liberar. O Terraform e o Data Factory dependem dessas chamadas. Em
contas mais antigas, tente o passo 7 direto e volte aqui se aparecer o erro `ingress network policy`.

1. Entre em [accounts.azuredatabricks.net](https://accounts.azuredatabricks.net) com o mesmo usuário. É outro site, diferente do workspace.
2. Abra **Security**, aba **Networking**, e clique em **Context-based ingress & egress control**.
3. Em **Workspace level policies**, clique em **Create new network policy** e dê o nome `np-vendas`.
4. Em **Attached to**, clique em **Manage workspaces** e marque `dbw-vendas-lakehouse-test`.
5. Na aba **Ingress**, deixe marcado **Allow access from all public IPs**.
6. Na aba **Egress**, marque **Allow access to all destinations**.
7. Clique em **Save** e espere. Costuma valer em até 1 hora, mas pode levar 24.

Isso aceita conexões de qualquer endereço, sempre com login e permissão. É adequado para teste. Em produção, restrinja a entrada à tela do Databricks e à identidade do Data Factory.

### 7. Configurar o Databricks e o Data Factory

```bash
cd ../2-databricks
terraform init
terraform plan
terraform apply
```

São criados: cluster, notebooks, acesso às camadas, conexões e pipelines. No fim, o terminal mostra os endereços do Databricks e do Data Factory.

### 8. Executar o pipeline

1. Abra o endereço `data_factory` mostrado no terminal.
2. Vá em **Author**, **Pipelines**, `pl_master`.
3. Clique em **Add trigger**, **Trigger now**. Mantenha `p_modo` como `incremental` e confirme.
4. Acompanhe em **Monitor**, **Pipeline runs**. A primeira execução demora mais, porque o cluster precisa ligar.

A execução passa por `pl_landing`, `pl_bronze`, `pl_silver` e `pl_gold`. Se uma etapa falhar, as seguintes não rodam.

### 9. Conferir o resultado

No Databricks, crie um notebook SQL, conecte ao cluster `cl-vendas-test` e execute:

```sql
SELECT count(*) AS vendas, sum(valor_total) AS total
FROM delta.`abfss://gold@stvendaslakehousetest.dfs.core.windows.net/fato_vendas`;
```

O resultado esperado é de **700 vendas** e **127931598.50**. Os dois relatórios estão ao lado, em `rel_vendas_pais_produto` e `rel_desempenho_tipo_cliente`.
No fim do notebook `008`, uma consulta mostra os totais da silver e da fato lado a lado. Eles precisam ser iguais.

## Credenciais

Nenhum valor secreto fica no código, na documentação ou no Git. O projeto não lê arquivo `.env`.

| Credencial | Para que serve | Onde fica |
|---|---|---|
| Seu login da Azure | Criar os recursos com o Terraform | Sessão do `az login`, no seu computador |
| Identidades gerenciadas do Data Factory e do Databricks | Acessar o armazenamento e o cluster | Na Azure. Não têm senha para guardar |

Se um valor secreto for parar no Git, apagar o arquivo não basta, porque ele continua no histórico: troque a senha ou gere outra chave.

## Uso no dia a dia

| Situação | O que fazer |
|---|---|
| Chegou um arquivo novo | Envie para `landing/vendas/vendas`, `clientes` ou `produtos`, ao lado do anterior, e execute `pl_master` |
| O arquivo foi enviado de novo, com outro nome | Nada. As vendas repetidas são reconhecidas |
| Uma regra mudou, ou chegou venda com mais de 3 dias de atraso | Execute `pl_master` com `p_modo = completa` |
| Rodar todo dia, às 5h | Ative o gatilho `tr_vendas_diario`, que é criado parado. |
| Deixar de carregar uma tabela | Coloque `Flag = 0` na linha dela, na planilha |
| Mudou um notebook ou pipeline | Rode `terraform apply` em `terraform/2-databricks` |
| Mudou a planilha | Rode `terraform apply` em `terraform/1-azure` |

O arquivo novo precisa ter **outro nome**, como `vendas_2027_01.csv`. Com o mesmo nome, ele substitui o anterior, e as vendas antigas saem da bronze.

## Apagar o ambiente

Apaga os recursos **e os dados**. A ordem é a inversa da criação. A partir da raiz do projeto:

```bash
cd terraform/2-databricks
terraform destroy
cd ../1-azure
terraform destroy
```

Não apague os arquivos `terraform.tfstate` antes disso: sem eles, o Terraform não sabe o que criou. Eles guardam a chave do armazenamento, por isso ficam só no seu
computador e não vão para o Git.

## Problemas comuns

| Mensagem | Causa | Solução |
|---|---|---|
| `StorageAccountAlreadyTaken` ou nome em uso | Outra pessoa já usa esse nome | Escolha outro `ambiente` no `terraform.tfvars` |
| `AuthorizationFailed` | O usuário não é Proprietário, ou o login é de outra conta | Confira com `az account show` |
| `ingress network policy` | A API do Databricks está bloqueada | Faça o passo 6, espere e repita o `apply` |
| `QuotaExceeded` | A região não tem 4 núcleos livres | Desligue outros clusters, ou peça aumento em **Cotas**, no portal |
| `SkuNotAvailable` | A região não oferece a máquina | Rode com `terraform apply -var tipo_maquina=OUTRA_MAQUINA` na etapa 2 |
| Erro de permissão no armazenamento, na etapa 2 | A permissão ainda não chegou | Espere 5 minutos e repita o `apply` |
| `Nenhum arquivo em landing/...` | A pasta da entidade está vazia | Envie o arquivo e execute de novo |
| Não aparece **Security** no site da conta | O usuário não é administrador da conta do Databricks | Entre com um Administrador Global, em janela anônima |
| `Vendas fora da janela` maior que 0, no notebook 004 | Chegou venda com mais de 3 dias de atraso | Execute com `p_modo = completa` |

O `terraform apply` pode ser repetido sem risco de duplicar: ele continua de onde parou.

## Situação

| Parte | Situação |
|---|---|
| Notebooks da bronze, da silver e da gold | Testados fora da Azure, com Spark 3.5, Delta 3.3 e os três arquivos do case |
| Definições do Data Factory | Referências e parâmetros conferidos. **Ainda não executadas na Azure** |
| Terraform | Validado e simulado sem acesso à Azure. **Ainda não aplicado** |
| Scripts em `databricks/sql` e `000 Setup` | Não executados. Servem à criação manual e apontam para a conta `stvendaslakehousedev` |

## Onde está cada coisa

| Caminho | Conteúdo |
|---|---|
| [docs/documentacao-tecnica.md](docs/documentacao-tecnica.md) | Os 12 tópicos do case e as questões 01 a 04 |
| [docs/arquitetura/adr](docs/arquitetura/adr) | Decisões, com alternativas e consequências |
| [docs/fonte-dados.md](docs/fonte-dados.md) | O que foi medido nos arquivos |
| [specs/001-lakehouse-vendas](specs/001-lakehouse-vendas/spec.md) | Especificação, plano e tarefas (Spec Kit) |
| [apresentacao](apresentacao) | Apresentação executiva |
| `databricks/notebooks` | Regras e cargas em PySpark, um passo por célula, em pastas por camada |
| `databricks/sql` | Catálogo, permissões e consultas |
| `datafactory` | Pipelines, datasets, conexões e gatilho |
| `terraform` | Criação automática do ambiente na Azure |
| `dados` | Os três arquivos do case |
| `orquestrador` | Planilha que define o que roda |
