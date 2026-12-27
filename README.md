# Lakehouse de vendas: Azure Data Factory e Databricks

Resolução do case técnico de Engenharia de Dados Sênior. O pipeline recebe clientes, produtos e vendas e trata os dados em quatro camadas. No fim, um
agente do Databricks responde em português às duas perguntas: vendas por país e produto, e desempenho por tipo de cliente.

![Arquitetura](docs/arquitetura/arquitetura.png)

**Documentação da solução, com os pipelines explicados e o passo a passo:** [PDF](docs/Documentacao_Lakehouse_Vendas.pdf) ou [Word](docs/Documentacao_Lakehouse_Vendas.docx).

| Camada | Formato | Quem processa | Código |
|---|---|---|---|
| Landing | Original (CSV e JSON) | Arquivos enviados pelo Terraform ou, se ativado, copiados da rede local pelo Data Factory | [pl_landing](datafactory/pipeline/pl_landing.json) |
| Bronze | Parquet | Databricks | [notebook 001](databricks/notebooks/bronze) |
| Silver | Delta | Databricks | [notebooks 002 a 004](databricks/notebooks/silver) |
| Gold | Delta | Databricks | [notebooks 005 a 010](databricks/notebooks/gold) |
| Respostas | Agente Genie | Databricks | [notebook 012](databricks/notebooks/012%20Agente%20Vendas.ipynb) |

O que rodar, e em que ordem, está em [Orquestrador.xlsx](orquestrador/Orquestrador.xlsx). O Data Factory lê uma aba por camada, e cada
linha das abas Bronze, Silver e Gold aponta para um notebook. Na bronze ele é o mesmo para as três tabelas; na silver e na gold, um por tabela.

As colunas da planilha são os parâmetros dos notebooks: origem, destino, formato, chave e tipo de carga. Só as vendas são incrementais: a silver e a
fato leem a partir da maior data de venda já gravada, menos 3 dias, e gravam com `MERGE`. As demais tabelas são pequenas e têm carga completa.

São cinco pipelines: `pl_master` chama `pl_landing`, `pl_bronze`, `pl_silver` e `pl_gold`. Os quatro têm a mesma forma: ler a planilha, percorrer as
linhas ativas e executar uma atividade para cada uma. O `pl_landing` vem **desativado**: as linhas dele têm `Flag = 0`.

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
| [5](#5-criar-o-ambiente) | Criar tudo, com um comando | Alguns minutos |
| [6](#6-se-a-api-do-databricks-estiver-bloqueada) | Só se aparecer o erro de rede: informar o ID da conta do Databricks e repetir o comando | Até 1 hora, em alguns casos 24 |
| [7 a 9](#7-executar-o-pipeline) | Executar o pipeline, conferir o resultado e criar o agente | |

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
git clone https://github.com/alexdesousapereira/agricopel-teste-tecnico.git
cd agricopel-teste-tecnico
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

Entre em `terraform` e copie o arquivo de exemplo:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

No Prompt de Comando do Windows, use `copy` no lugar de `cp`. Abra o `terraform.tfvars` e preencha:

| Campo | O que colocar |
|---|---|
| `subscription_id` | O ID da assinatura, que aparece como `id` em `az account show` |
| `ambiente` | De 2 a 6 letras minúsculas ou números, como `test`. Entra no nome de todos os recursos |
| `regiao` | Região da Azure, como `eastus` ou `brazilsouth` |
| `enviar_dados` | `true` para já enviar os três arquivos do case |
| `databricks_account_id` | Opcional. O ID da sua conta do Databricks, para o Terraform liberar a API sozinho. Se ainda não tem conta, deixe para o passo 6 |

**O nome do ambiente precisa ser só seu.** O armazenamento e o Data Factory têm nomes únicos em toda a Azure. Se `test` já estiver em uso, escolha outro, como `ana01`.
O nome `dev` é recusado, porque é o do ambiente original do projeto. Nos próximos passos, troque `test` pelo nome que você escolheu.

### 5. Criar o ambiente

Ainda em `terraform`:

```bash
terraform init
terraform plan
terraform apply
```

- `init` baixa os componentes do Terraform.
- `plan` mostra o que será criado, sem criar nada. Em um ambiente novo, o resumo tem só itens em `add`, com `0 to change` e `0 to destroy`.
- `apply` cria tudo, depois que você responde `yes`. Há uma pausa de 3 minutos no meio, para as permissões da Azure começarem a valer.

São criados, na Azure: grupo de recursos, armazenamento com quatro containers, Data Factory, Databricks, Key Vault, a identidade que liga o Databricks ao armazenamento, as permissões, a planilha
e os arquivos do case. Dentro do Databricks e do Data Factory: cluster, notebooks, acesso às camadas, conexões e pipelines.

No fim, o terminal mostra os endereços do Databricks e do Data Factory.

### 6. Se a API do Databricks estiver bloqueada

**Se o passo 5 terminou sem erro, pule para o 7.** Se parou com o erro `ingress network policy`, a parte da Azure já foi criada, e falta liberar a API.

Contas do Databricks criadas a partir de 17/12/2026 bloqueiam as chamadas de API até um administrador liberar. O Terraform faz isso, mas precisa do ID da conta:

1. Entre uma vez em [accounts.azuredatabricks.net](https://accounts.azuredatabricks.net) com o mesmo usuário, para ele ser reconhecido como administrador da conta.
2. No portal da Azure, abra `dbw-vendas-lakehouse-test` e copie a **URL** do workspace. Abra no navegador essa URL seguida de `/.well-known/databricks-config` e copie o
   valor de `account_id`. Não use o ID do metastore, que começa com `azure:`.
3. No `terraform.tfvars`, preencha `databricks_account_id` com esse valor.
4. Libere a API. O comando cria a política `np-vendas-test`, liga ao workspace e espera 15 minutos:

   ```bash
   terraform apply "-target=time_sleep.api"
   ```

5. Crie o que faltou:

   ```bash
   terraform apply
   ```

O passo 4 é separado porque, sem a liberação, o Terraform não consegue nem ler o que já criou no Databricks. Para o próximo ambiente na mesma conta, preencha o ID antes do passo 5
do roteiro, e um só `apply` faz tudo.

A liberação costuma valer em até 1 hora, mas pode levar 24. Se o mesmo erro voltar, espere e repita o item 5.

**Se o erro citar `account's ingress network policy`**, o bloqueio é na API da conta, e não na do workspace. O Terraform não consegue liberar, porque usa essa mesma API. Libere pela tela, uma vez por conta:

1. Em [accounts.azuredatabricks.net](https://accounts.azuredatabricks.net), abra **Security**, **Networking**, **Context-based ingress & egress control**.
2. Em **Account level policy**, clique em `account-policy`. Não apague as regras que já existem.
3. Em **Allow rules**, clique em **Add rule** e preencha: acesso **Account API**, permissão **Read + write**, identidade **Selected identities** com o usuário que roda o Terraform, e
   origem **All public IPs**.
4. Clique em **Confirm** e depois em **Save**, no fim da página. Espere a liberação valer e repita o comando que falhou.

<img src="docs/imagens/print_regra_api.png" alt="Regra que libera a API da conta" width="340">

A política deve ficar com duas regras (o usuário da imagem é um exemplo):

![Política da conta com duas regras](docs/imagens/print_account_policy.png)

A política aceita conexões de qualquer endereço, sempre com login e permissão. É adequada para teste. Em produção, restrinja a entrada à tela do Databricks e à identidade do Data Factory.

### 7. Executar o pipeline

1. Abra o endereço `data_factory` mostrado no terminal.
2. Vá em **Author**, **Pipelines**, `pl_master`.
3. Clique em **Add trigger**, **Trigger now**. Mantenha `p_modo` como `incremental` e confirme.
4. Acompanhe em **Monitor**, **Pipeline runs**. A primeira execução demora mais, porque o cluster precisa ligar.

A execução passa por `pl_landing`, `pl_bronze`, `pl_silver` e `pl_gold`. Se uma etapa falhar, as seguintes não rodam. O `pl_landing` termina em segundos,
porque vem desativado e os arquivos do case já estão na landing.

### 8. Conferir o resultado

No Databricks, crie um notebook SQL, conecte ao cluster `cl-vendas-test` e execute:

```sql
SELECT count(*) AS vendas, sum(valor_total) AS total
FROM delta.`abfss://gold@stvendaslakehousetest.dfs.core.windows.net/fato_vendas`;
```

O resultado esperado é de **700 vendas** e **127931598.50**. Os dois relatórios estão ao lado, em `rel_vendas_pais_produto` e `rel_desempenho_tipo_cliente`.
No fim do notebook `008`, uma consulta mostra os totais da silver e da fato lado a lado. Eles precisam ser iguais.

### 9. Criar o agente

Depois da primeira carga com sucesso:

1. No Databricks, abra `Shared/vendas-lakehouse/databricks/notebooks/012 Agente Vendas`, conecte ao cluster e clique em **Run all**.
2. A última etapa antes das evidências mostra o endereço do agente. Ele também aparece no menu **Genie Agents**, com o nome **Analista de Vendas**.
3. Faça as duas perguntas do case e compare com as tabelas do fim do notebook:
   - Qual é o total de vendas por país e produto?
   - Qual é o total e a quantidade de vendas por tipo de cliente?
4. Na aba **Benchmark**, rode os cinco testes: eles comparam a resposta do agente com a consulta certa.
5. Em **Share**, dê acesso a quem vai perguntar. A pessoa também precisa ler a gold, com os comandos de `databricks/sql/02_permissoes.sql`.

| O que o notebook configura | Conteúdo |
|---|---|
| Tabelas | `fato_vendas`, `dim_cliente` e `dim_produto`, com descrição e sinônimos das colunas |
| Instruções | O que é total, quantidade e venda em análise, e o que não existe na base |
| Joins | Fato com cliente e fato com produto, muitos para um |
| Medidas | Total de vendas, quantidade, unidades, ticket médio, preço médio, unidades por venda, maior venda, valor e % em análise |
| Perspectivas | Produto, país, tipo de cliente, tempo (mês, trimestre e ano), situação da venda e origem (arquivo e linha) |
| Filtros | Só as vendas em análise, ou sem elas |
| Gráficos | Quando gerar e qual tipo usar: barras para comparar, linha para o tempo e barras empilhadas para duas perspectivas |
| Exemplos | Treze perguntas com a consulta pronta: as duas do case, top 3 produtos, top 2 por país, ticket médio, participação, evolução mensal, resumo geral, vendas em análise, origem de um número e três com gráfico |
| Testes | Cinco perguntas com a resposta certa, entre elas as duas do case |

Outras perguntas para experimentar: "Qual é o ticket médio de Pequenas Empresas por trimestre?", "Mostre em um gráfico de linha a evolução mensal das vendas", "Top 5 países em unidades" e "O que você sabe responder?".

Para mudar uma instrução, altere o notebook e execute de novo: o agente é atualizado. Uma mudança feita só na tela seria perdida na próxima execução.

O agente usa um **SQL Warehouse** serverless, cobrado enquanto está ligado. Se o notebook não encontrar nenhum, crie um em **SQL Warehouses**, tamanho 2X-Small, com
desligamento em 5 ou 10 minutos.

## Copiar os arquivos da rede local

É opcional e **vem desativado**. Quando ativo, o `pl_landing` copia os arquivos de uma pasta da sua rede para a landing, com uma atividade **Copy**. Um programa instalado em um
computador da rede, o **Self-hosted Integration Runtime**, faz a ligação. Esse computador precisa ter Windows de 64 bits e estar ligado durante a carga.

1. **Pasta.** Compartilhe uma pasta, como `\\SERVIDOR\vendas`, com três subpastas: `clientes`, `produtos` e `vendas`. Crie um usuário só com leitura, como `adf_leitura`.
2. **Endereço.** No `terraform.tfvars`, preencha `pasta_rede` e `usuario_rede`, e rode `terraform apply`.
3. **Programa.** No Data Factory, em **Manage**, **Integration runtimes**, `ir-local`, copie a **Key 1**. Instale o
   [Integration Runtime](https://www.microsoft.com/download/details.aspx?id=39717) no computador e cole a chave. Ela é uma senha: não a coloque no Git.
4. **Senha.** No portal, abra o Key Vault `kv-vendas-lake-test`, **Segredos**, **Gerar/Importar**. Nome: `senha-rede-local`. Valor: a senha do usuário do item 1.
5. **Teste.** Em **Linked services**, `ls_rede_local`, clique em **Test connection**.
6. **Ative.** Na aba `Landing` da planilha, troque `Flag` de `0` para `1` e rode `terraform apply`, que envia a planilha.

Se a pasta estiver no mesmo computador do programa, ele bloqueia a leitura por padrão. Para liberar, abra o PowerShell como administrador na pasta `Shared` da instalação e
execute `.\dmgcmd.exe -DisableLocalFolderPathValidation`.

A cópia não apaga nada na rede. Um arquivo com o mesmo nome substitui o da landing.

## Credenciais

Nenhum valor secreto fica no código, na documentação ou no Git. O projeto não lê arquivo `.env`.

| Credencial | Para que serve | Onde fica |
|---|---|---|
| Seu login da Azure | Criar os recursos com o Terraform | Sessão do `az login`, no seu computador |
| Identidades gerenciadas do Data Factory e do Databricks | Acessar o armazenamento e o cluster | Na Azure. Não têm senha para guardar |
| Senha do usuário da rede local, se a cópia for ativada | Ler a pasta da rede | Key Vault, no segredo `senha-rede-local` |

Se um valor secreto for parar no Git, apagar o arquivo não basta, porque ele continua no histórico: troque a senha ou gere outra chave.

## Uso no dia a dia

| Situação | O que fazer |
|---|---|
| Chegou um arquivo novo | Envie para `landing/vendas/vendas`, `clientes` ou `produtos`, ao lado do anterior, e execute `pl_master`. Com a cópia da rede local ativa, coloque na pasta da rede |
| O arquivo foi enviado de novo, com outro nome | Nada. As vendas repetidas são reconhecidas |
| Uma regra mudou, ou chegou venda com mais de 3 dias de atraso | Execute `pl_master` com `p_modo = completa` |
| Rodar todo dia, às 5h | Ative o gatilho `tr_vendas_diario`, que é criado parado. |
| Deixar de carregar uma tabela | Coloque `Flag = 0` na linha dela, na planilha |
| Mudou um notebook, um pipeline ou a planilha | Rode `terraform apply` em `terraform` |
| Mudou uma instrução ou um exemplo do agente | Rode `terraform apply` e execute o notebook `012 Agente Vendas` |

O arquivo novo precisa ter **outro nome**, como `vendas_2027_01.csv`. Com o mesmo nome, ele substitui o anterior, e as vendas antigas saem da bronze.

## Apagar o ambiente

Apaga os recursos **e os dados**. Se o agente foi criado, antes execute no Databricks `DROP CATALOG vendas_test CASCADE`: o catálogo é da conta, e continuaria existindo sem o ambiente.

A partir da raiz do projeto:

```bash
cd terraform
terraform destroy
```

Não apague o arquivo `terraform.tfstate` antes disso: sem ele, o Terraform não sabe o que criou. Ele guarda a chave do armazenamento, por isso fica só no seu
computador e não vai para o Git.

## Problemas comuns

| Mensagem | Causa | Solução |
|---|---|---|
| `StorageAccountAlreadyTaken` ou nome em uso | Outra pessoa já usa esse nome | Escolha outro `ambiente` no `terraform.tfvars` |
| `AuthorizationFailed` | O usuário não é Proprietário, ou o login é de outra conta | Confira com `az account show` |
| `workspace's ingress network policy` | A API do workspace está bloqueada | Faça o passo 6, espere e repita o `apply` |
| `account's ingress network policy` | A API da conta está bloqueada | Libere a `account-policy` pela tela, no fim do passo 6 |
| `QuotaExceeded` | A região não tem 4 núcleos livres | Desligue outros clusters, ou peça aumento em **Cotas**, no portal |
| `SkuNotAvailable` | A região não oferece a máquina | Rode com `terraform apply -var tipo_maquina=OUTRA_MAQUINA` |
| Erro de permissão no armazenamento | A permissão ainda não chegou | Espere 5 minutos e repita o `apply` |
| `PATH_NOT_FOUND`, na bronze | A pasta da entidade está vazia na landing | Envie o arquivo e execute de novo |
| O `terraform destroy` parou no meio | A Azure ou o Databricks ainda não liberou um recurso | Repita o comando. Se for a política de rede, espere alguns minutos |
| `Preencha identidade_pipeline`, no notebook 012 | O ambiente não foi criado pelo Terraform | Preencha o parâmetro com o ID do aplicativo do Data Factory, no Entra ID |
| Falha no `pl_landing` | A cópia da rede local está ativa, mas o computador está desligado ou a senha está errada | Teste a conexão `ls_rede_local`, ou volte `Flag` para `0` |
| Não aparece **Security** no site da conta | O usuário não é administrador da conta do Databricks | Entre com um Administrador Global, em janela anônima |
| `Vendas fora da janela` maior que 0, no notebook 004 | Chegou venda com mais de 3 dias de atraso | Execute com `p_modo = completa` |

O `terraform apply` pode ser repetido sem risco de duplicar: ele continua de onde parou.

## Situação

Os prints e as contagens estão na seção 7 da [documentação da solução](docs/Documentacao_Lakehouse_Vendas.pdf).

Agente em execução: [Analista de Vendas](https://adb-7405614712369363.3.azuredatabricks.net/genie/rooms/01f2020d72cf10fe991f5deb7e6afbe4?o=7405614712369363). O link pede login e só abre para quem tem acesso ao workspace.

![Resposta do agente com gráfico](docs/imagens/evidencia_agente.png)

| Parte | Situação |
|---|---|
| Notebooks da bronze, da silver e da gold | Executados na Azure em 27/12/2026, duas vezes: 700 vendas e R$ 127.931.598,50, sem duplicar |
| Definições do Data Factory | `pl_master` executado com sucesso em 27/12/2026, em modo de depuração. O gatilho diário não foi ativado |
| Cópia da rede local | Definições conferidas. **Não testada com um computador real** |
| Agente | Criado no Databricks, com três perguntas conferidas com a gold, todas com gráfico. Falta rodar os testes da aba **Benchmark** |
| Terraform | Criou o ambiente `test` completo em 27/12/2026. Em 26/12, o primeiro `terraform destroy` parou antes do fim |
| Scripts em `databricks/sql` e `000 Setup` | Não executados. Servem à criação manual e apontam para a conta `stvendaslakehousedev` |

## Onde está cada coisa

| Caminho | Conteúdo |
|---|---|
| [docs/Documentacao_Lakehouse_Vendas.pdf](docs/Documentacao_Lakehouse_Vendas.pdf) | Documentação de negócio e técnica, em PDF e Word |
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
