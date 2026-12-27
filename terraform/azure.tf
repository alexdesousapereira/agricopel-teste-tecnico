locals {
  projeto = "vendas-lakehouse"
  raiz    = "${path.module}/.."

  tags = {
    projeto  = local.projeto
    ambiente = var.ambiente
    origem   = "terraform"
  }

  arquivos = {
    "clientes/clientes.json" = "clientes.json"
    "produtos/produtos.csv"  = "produtos.csv"
    "vendas/vendas.csv"      = "vendas.csv"
  }
}

resource "azurerm_resource_group" "principal" {
  name     = "rg-${local.projeto}-${var.ambiente}"
  location = var.regiao
  tags     = local.tags
}

# ---------- Armazenamento ----------

resource "azurerm_storage_account" "lake" {
  name                            = "stvendaslakehouse${var.ambiente}"
  resource_group_name             = azurerm_resource_group.principal.name
  location                        = azurerm_resource_group.principal.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  is_hns_enabled                  = true # ADLS Gen2
  allow_nested_items_to_be_public = false
  tags                            = local.tags
}

resource "azurerm_storage_container" "camada" {
  for_each = toset(["landing", "bronze", "silver", "gold"])

  name                  = each.key
  storage_account_id    = azurerm_storage_account.lake.id
  container_access_type = "private"
}

resource "azurerm_storage_blob" "orquestrador" {
  name                 = "metadata/Orquestrador.xlsx"
  storage_container_id = azurerm_storage_container.camada["landing"].id
  type                 = "Block"
  source               = "${local.raiz}/orquestrador/Orquestrador.xlsx"
  content_md5          = filemd5("${local.raiz}/orquestrador/Orquestrador.xlsx")
}

# Os três arquivos do case
resource "azurerm_storage_blob" "dados" {
  for_each = var.enviar_dados ? local.arquivos : {}

  name                 = "vendas/${each.key}"
  storage_container_id = azurerm_storage_container.camada["landing"].id
  type                 = "Block"
  source               = "${local.raiz}/dados/${each.value}"
  content_md5          = filemd5("${local.raiz}/dados/${each.value}")
}

# ---------- Data Factory e Databricks ----------

# Sem Git: só o dev é ligado ao GitHub. Aqui os pipelines são publicados pelo Terraform
resource "azurerm_data_factory" "principal" {
  name                = "adf-${local.projeto}-${var.ambiente}"
  resource_group_name = azurerm_resource_group.principal.name
  location            = azurerm_resource_group.principal.location
  tags                = local.tags

  identity {
    type = "SystemAssigned"
  }
}

resource "azurerm_databricks_workspace" "principal" {
  name                        = "dbw-${local.projeto}-${var.ambiente}"
  resource_group_name         = azurerm_resource_group.principal.name
  location                    = azurerm_resource_group.principal.location
  sku                         = "premium"
  managed_resource_group_name = "rg-${local.projeto}-${var.ambiente}-databricks"
  tags                        = local.tags

  # Na remoção, a política só pode ser apagada depois do workspace
  depends_on = [databricks_account_network_policy.api]
}

resource "azurerm_databricks_access_connector" "principal" {
  name                = "dbac-${local.projeto}-${var.ambiente}"
  resource_group_name = azurerm_resource_group.principal.name
  location            = azurerm_resource_group.principal.location
  tags                = local.tags

  identity {
    type = "SystemAssigned"
  }
}

# ---------- Key Vault: senha do usuário que lê a pasta da rede local ----------

data "azurerm_client_config" "atual" {}

resource "azurerm_key_vault" "principal" {
  name                       = "kv-vendas-lake-${var.ambiente}"
  resource_group_name        = azurerm_resource_group.principal.name
  location                   = azurerm_resource_group.principal.location
  tenant_id                  = data.azurerm_client_config.atual.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  tags                       = local.tags
}

# ---------- Permissões ----------

resource "azurerm_role_assignment" "adf_no_key_vault" {
  scope                = azurerm_key_vault.principal.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_data_factory.principal.identity[0].principal_id
}

# Quem executa o Terraform pode gravar a senha pelo portal
resource "azurerm_role_assignment" "usuario_no_key_vault" {
  scope                = azurerm_key_vault.principal.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.atual.object_id
}

resource "azurerm_role_assignment" "adf_no_lake" {
  scope                = azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_data_factory.principal.identity[0].principal_id
}

resource "azurerm_role_assignment" "databricks_no_lake" {
  scope                = azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_databricks_access_connector.principal.identity[0].principal_id
}

resource "azurerm_role_assignment" "adf_no_databricks" {
  scope                = azurerm_databricks_workspace.principal.id
  role_definition_name = "Contributor"
  principal_id         = azurerm_data_factory.principal.identity[0].principal_id
}

# As permissões da Azure levam alguns minutos para valer. O Databricks testa o acesso ao criar as external locations
resource "time_sleep" "permissoes" {
  create_duration = "180s"

  depends_on = [
    azurerm_role_assignment.adf_no_lake,
    azurerm_role_assignment.databricks_no_lake,
    azurerm_role_assignment.adf_no_databricks,
  ]
}
