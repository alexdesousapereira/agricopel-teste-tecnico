# Implantação e validação na Azure

Os itens marcados com ⚠ são os que mais precisam de validação no ambiente real. Nenhuma carga foi executada na Azure ainda.

## 1. Recursos

1. Conta ADLS Gen2, com namespace hierárquico e quatro containers: `landing`, `bronze`, `silver` e `gold`.
2. Workspace do Databricks (Premium) com Unity Catalog, e um cluster interativo: um nó, acesso **Standard**, 16.4 LTS e desligamento em 15 minutos.
3. Data Factory com identidade gerenciada, conectado ao repositório Git (pasta `datafactory`).
4. ⚠ Política de rede do Databricks que aceite chamadas de API. Contas criadas a partir de 17/12/2026 bloqueiam a API por padrão, e o Data Factory recebe o erro
   `ingress network policy`. O ajuste é feito em `accounts.azuredatabricks.net`, em Security, Networking.
5. Só para a cópia da rede local, que vem desativada: Key Vault `kv-vendas-lake-dev` e o programa `ir_local`. O roteiro está no
   [README](../README.md#copiar-os-arquivos-da-rede-local). No lugar do `terraform.tfvars`, preencha a pasta e o usuário em `ls_rede_local.json`.
6. Um SQL Warehouse serverless, para o agente.

| Pasta | Conteúdo |
|---|---|
| `landing/vendas/<entidade>/` | Os arquivos, no formato original. Um arquivo novo entra ao lado dos anteriores, com outro nome |
| `landing/metadata/` | `Orquestrador.xlsx` |

## 2. Permissões

| Identidade | Onde | Papel |
|---|---|---|
| Data Factory | `landing` | Storage Blob Data Contributor |
| Data Factory | Workspace do Databricks | Contributor |
| Data Factory | Key Vault, se a cópia da rede local for ativada | Key Vault Secrets User |
| Access Connector do Databricks | `landing` | Storage Blob Data Reader |
| Access Connector do Databricks | `bronze`, `silver` e `gold` | Storage Blob Data Contributor |

Em um ambiente de teste, dar **Storage Blob Data Contributor** às duas identidades na conta inteira é mais simples.

Nenhuma dessas ligações usa chave ou senha. A única senha possível é a da rede local, e ela fica no Key Vault.

## 3. Publicação

1. Preencha em `ls_adls.json` a conta, e em `ls_databricks.json` o workspace e o ID do cluster. Esses valores não são segredos.
2. Envie `Orquestrador.xlsx` para `landing/metadata`.
3. Importe o repositório em `/Shared/vendas-lakehouse`, com a pasta `databricks/notebooks`.
4. Se a conta não for `stvendaslakehousedev`, troque o nome nos notebooks (parâmetro `base_path`), no `ls_adls.json` e nos scripts SQL.
5. Execute o notebook `000 Setup` e os `GRANT` da identidade do pipeline, no fim de `02_permissoes.sql`. Sem eles, a primeira carga falha.

## 4. Validação

1. Envie os três arquivos para `landing/vendas/clientes`, `landing/vendas/produtos` e `landing/vendas/vendas`.
2. Execute `pl_master`.
3. Confira se `pl_landing` terminou em segundos, sem copiar nada: ele vem desativado, com `Flag = 0` na planilha.
4. ⚠ Confira `_linha_origem` na bronze: a linha 2 de `vendas.csv` precisa ser Produto 1, Canadá, R$ 32.370,00.
5. ⚠ Confira se as colunas da bronze chegaram como texto, por exemplo `quantidade` igual a `888.0`, e se `_arquivo_origem` é `vendas.csv`.
6. Confira o total da fato: 700 vendas e R$ 127.931.598,50.
7. Envie `vendas.csv` de novo, com o nome `vendas_copia.csv`, e execute `pl_master` de novo: a fato deve continuar com 700 vendas e o mesmo total.
8. ⚠ Execute o notebook `012 Agente Vendas`, com o ID do aplicativo do Data Factory em `identidade_pipeline`. Depois, execute `pl_master` de novo: a gravação na gold precisa
   continuar funcionando com as tabelas registradas.
9. ⚠ Faça ao agente as duas perguntas do case e rode os testes da aba **Benchmark**.
10. Execute `01_catalogo_tabelas.sql` e `02_permissoes.sql`, e teste o acesso com um usuário de cada grupo.
11. Ative o gatilho `tr_vendas_diario`, que é publicado parado.
12. Agende `011 Manutencao Delta` em um job semanal do Databricks.

## 5. Alertas no Azure Monitor

| Alerta | Condição |
|---|---|
| Falha | `PipelineFailedRuns` de `pl_master` maior que 0 |
| Atraso | Nenhuma execução com sucesso de `pl_master` até as 7h |
| Rejeição | Consulta em `silver.vendas_rejeitadas` com motivo diferente de R08 |
