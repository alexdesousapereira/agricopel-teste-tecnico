# Lakehouse de vendas: Azure Data Factory e Databricks

Resolução do case técnico de Engenharia de Dados Sênior. O pipeline recebe clientes, produtos e vendas, trata os dados em quatro camadas e
publica dois relatórios: vendas por país e produto, e desempenho por tipo de cliente.

![Arquitetura](docs/arquitetura/arquitetura.png)

| Camada | Formato | Quem processa | Código |
|---|---|---|---|
| Landing | Original (CSV e JSON) | Data Factory, Copy | [pl_landing](datafactory/pipeline/pl_landing.json) |
| Bronze | Parquet | Databricks | [notebook 001](databricks/notebooks) |
| Silver | Delta | Databricks | [notebooks 002 a 004](databricks/notebooks) |
| Gold | Delta | Databricks | [notebooks 005 a 011](databricks/notebooks) |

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

## Situação

| Parte | Situação |
|---|---|
| Notebooks da bronze, da silver e da gold | Testados fora da Azure, com Spark 3.5, Delta 3.3 e os três arquivos do case |
| Definições do Data Factory | Referências e parâmetros conferidos. **Ainda não executadas na Azure** |
| `000 Setup` e scripts SQL | Escritos, não executados: dependem do Unity Catalog |

O roteiro para publicar e validar na Azure está em [docs/implantacao.md](docs/implantacao.md).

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
| [terraform](#criar-o-ambiente-com-terraform) | Criação automática de um ambiente `test` na Azure |

## Criar o ambiente com Terraform

Cria um ambiente novo, chamado `test`, separado do `dev`, que foi criado pelo portal. Os nomes terminam em `test`, e o código recusa o nome `dev`.

| Etapa | O que cria |
|---|---|
| `1-azure` | Grupo de recursos, storage com 5 containers, Data Factory, Databricks, Access Connector, permissões, planilha e arquivos do case |
| `2-databricks` | Cluster, notebooks, credencial, external locations, permissões do Data Factory nas camadas, conexões, pipelines e gatilho (parado) |

São duas etapas porque, entre elas, há um passo manual: contas do Databricks criadas a partir de 17/12/2026 bloqueiam a API até alguém liberar.

### Como o Terraform entra na sua conta

O login é feito pelo **Microsoft Entra ID**, com o seu próprio usuário. Não é preciso criar registro de aplicativo, senha nem chave.

1. `az login` abre o navegador, e você entra com o usuário do Entra ID. O Azure CLI guarda essa sessão no seu computador.
2. O Terraform usa a sessão para criar os recursos em seu nome. O que você não pode fazer no portal, ele também não pode.
3. O `subscription_id` diz em qual assinatura criar. É o único valor que você precisa preencher.

| Permissão do seu usuário | Para quê |
|---|---|
| **Proprietário** da assinatura | Criar os recursos e dar as permissões entre eles |
| **Administrador da conta** do Databricks | Liberar a API e criar a credencial do storage |

Os recursos entre si usam identidades gerenciadas, também do Entra ID. O Terraform cria essas identidades e dá as permissões a elas.

### Antes de começar

1. Instale o Terraform e abra um terminal novo:

   ```powershell
   winget install Hashicorp.Terraform
   ```

2. Entre na conta e escolha a assinatura:

   ```powershell
   az login --tenant SEU_DOMINIO.onmicrosoft.com
   az account set --subscription "ID_DA_ASSINATURA"
   az account show          # confira o usuário e a assinatura
   ```

3. **Desligue o cluster `cl-vendas-dev`.** A conta gratuita costuma ter limite de 4 núcleos, e a etapa 2 liga um cluster de 4.
4. **Custo:** o Databricks cria um NAT Gateway, que é cobrado, junto com o workspace. Apague o ambiente quando terminar.

### Etapa 1

```powershell
cd terraform/1-azure
copy terraform.tfvars.example terraform.tfvars     # só na primeira vez: preencha o subscription_id
terraform init
terraform plan        # confira: só "add", nada em "change" ou "destroy"
terraform apply
```

### Passo manual: liberar a API do Databricks

1. Em `accounts.azuredatabricks.net`, abra **Security, Networking, Context-based ingress & egress control**.
2. Abra a política `np-vendas-dev`, clique em **Manage workspaces** e **acrescente** `dbw-vendas-lakehouse-test`, sem desmarcar o `dev`.
3. Espere. Costuma levar até 1 hora, e pode chegar a 24.

### Etapa 2

```powershell
cd ../2-databricks
terraform init
terraform plan
terraform apply
```

Se aparecer `ingress network policy`, a liberação ainda não chegou: espere e repita. Se aparecer erro de permissão no storage, espere 5 minutos e repita.
O `apply` pode ser repetido: ele continua de onde parou.

### Executar

No Data Factory `adf-vendas-lakehouse-test`, abra `pl_master`, clique em **Add trigger, Trigger now** e use `p_modo = incremental`. O resultado esperado é de 700
vendas e R$ 127.931.598,50.

### Apagar o ambiente

Na ordem inversa. Apaga também os dados do `test`.

```powershell
cd terraform/2-databricks
terraform destroy
cd ../1-azure
terraform destroy
```

### Cuidados

- `terraform.tfstate` guarda a chave do storage. Ele fica só na sua máquina e está no `.gitignore`. Não o apague: sem ele, o Terraform não sabe o que criou.
- O `test` não é ligado ao GitHub. Para levar uma mudança a ele, atualize os arquivos e rode `terraform apply` na etapa 2, ou na etapa 1 se mudou a planilha.
- O `pl_landing` retira os arquivos de `landing/entrada`. Um novo `apply` da etapa 1 os envia de novo, e a carga reconhece a repetição. Para evitar, use `enviar_dados = false`.
- As tabelas do catálogo (`databricks/sql`) não são criadas aqui. Os scripts apontam para o `dev`.
