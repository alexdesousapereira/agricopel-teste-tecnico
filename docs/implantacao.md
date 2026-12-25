# Implantação e validação na Azure

Este roteiro ainda não foi executado. Os itens marcados com ⚠ são os que mais precisam de validação no ambiente real.

## 1. Recursos

1. Conta ADLS Gen2, com namespace hierárquico e os containers `entrada`, `config`, `landing`, `bronze`, `silver`, `gold` e `controle`.
2. Workspace do Databricks com Unity Catalog, um pool de instâncias e uma política de cluster com acesso de usuário único.
3. Data Factory com identidade gerenciada, conectado ao repositório Git (pasta `datafactory`).

## 2. Permissões

| Identidade | Onde | Papel |
|---|---|---|
| Data Factory | `config` | Storage Blob Data Reader |
| Data Factory | `entrada`, `landing` e `bronze` | Storage Blob Data Contributor |
| Data Factory | Workspace do Databricks | Contributor |
| Access Connector do Databricks | `bronze` | Storage Blob Data Reader |
| Access Connector do Databricks | `silver`, `gold` e `controle` | Storage Blob Data Contributor |

Nenhuma dessas ligações usa chave ou senha. Se uma fonte futura exigir senha, ela fica no Key Vault.

## 3. Publicação

1. Preencha em `ls_adls.json` e `ls_databricks.json` a conta, o workspace, o pool e a política. Esses valores não são segredos.
2. Envie `Orquestrador.xlsx` para o container `config`.
3. Importe o repositório em `/Shared/vendas-lakehouse`, com as pastas `databricks/notebooks` e `databricks/src`.
4. Troque `stvendaslakehouse` pelo nome da conta nos notebooks (parâmetro `base_path`) e nos scripts SQL.
5. Execute o notebook `000 Setup`.

## 4. Validação

1. Envie os três arquivos para as pastas `clientes`, `produtos` e `vendas` do container `entrada`.
2. Execute `pl_master`.
3. ⚠ Confira se os arquivos saíram de `entrada` e estão em `landing/<entidade>/<data e hora>/`.
4. ⚠ Confira `_linha_origem` na bronze: a linha 2 de `vendas.csv` precisa ser Produto 1, Canadá, R$ 32.370,00. A numeração depende da leitura em partição única.
5. ⚠ Confira se as colunas da bronze chegaram como texto, por exemplo `quantidade` igual a `888.0`, e se `_arquivo_origem` tem a forma `20270104080000/vendas.csv`.
6. Compare com [evidencias/contagens.md](../evidencias/contagens.md): 700 vendas e R$ 127.931.598,50.
7. Envie os mesmos arquivos e execute `pl_master` de novo: a fato deve ter 0 linhas gravadas.
8. Execute `01_catalogo_tabelas.sql` e `02_permissoes.sql`, e teste o acesso com um usuário de cada grupo.
9. Ative o gatilho `tr_vendas_diario`, que é publicado parado.
10. Agende `011 Manutencao Delta` em um job semanal do Databricks.

## 5. Alertas no Azure Monitor

| Alerta | Condição |
|---|---|
| Falha | `PipelineFailedRuns` de `pl_master` maior que 0 |
| Atraso | Nenhuma execução com sucesso de `pl_master` até as 7h |
| Rejeição | Consulta em `controle.execucoes` com `linhas_rejeitadas` maior que 0 |
