# Publica os mesmos JSON da pasta datafactory/, trocando só os endereços do ambiente
locals {
  adf = "${local.raiz}/datafactory"

  conexoes = {
    ls_adls = {
      type        = "AzureBlobFS"
      description = "ADLS Gen2 com a identidade gerenciada do Data Factory. Sem chave."
      typeProperties = {
        url = "https://${azurerm_storage_account.lake.name}.dfs.core.windows.net"
      }
    }
    ls_databricks = {
      type        = "AzureDatabricks"
      description = "Cluster interativo cl-vendas-${var.ambiente}. Autenticação por identidade gerenciada."
      typeProperties = {
        domain              = "https://${azurerm_databricks_workspace.principal.workspace_url}"
        authentication      = "MSI"
        workspaceResourceId = azurerm_databricks_workspace.principal.id
        existingClusterId   = databricks_cluster.principal.id
      }
    }
  }
}

resource "azapi_resource" "conexao" {
  for_each = local.conexoes

  type      = "Microsoft.DataFactory/factories/linkedservices@2018-06-01"
  name      = each.key
  parent_id = azurerm_data_factory.principal.id
  body      = { properties = each.value }

  schema_validation_enabled = false
}

resource "azapi_resource" "dataset" {
  for_each = toset(["ds_binario", "ds_orquestrador"])

  type      = "Microsoft.DataFactory/factories/datasets@2018-06-01"
  name      = each.key
  parent_id = azurerm_data_factory.principal.id
  body      = { properties = jsondecode(file("${local.adf}/dataset/${each.key}.json")).properties }

  schema_validation_enabled = false
  depends_on                = [azapi_resource.conexao]
}

resource "azapi_resource" "pipeline" {
  for_each = toset(["pl_landing", "pl_bronze", "pl_silver", "pl_gold"])

  type      = "Microsoft.DataFactory/factories/pipelines@2018-06-01"
  name      = each.key
  parent_id = azurerm_data_factory.principal.id
  body      = { properties = jsondecode(file("${local.adf}/pipeline/${each.key}.json")).properties }

  schema_validation_enabled = false
  depends_on                = [azapi_resource.dataset]
}

# O pl_master chama os outros quatro, então vem depois deles
resource "azapi_resource" "pl_master" {
  type      = "Microsoft.DataFactory/factories/pipelines@2018-06-01"
  name      = "pl_master"
  parent_id = azurerm_data_factory.principal.id
  body      = { properties = jsondecode(file("${local.adf}/pipeline/pl_master.json")).properties }

  schema_validation_enabled = false
  depends_on                = [azapi_resource.pipeline]
}

# O gatilho é criado parado
resource "azapi_resource" "gatilho" {
  type      = "Microsoft.DataFactory/factories/triggers@2018-06-01"
  name      = "tr_vendas_diario"
  parent_id = azurerm_data_factory.principal.id
  body = {
    properties = {
      for chave, valor in jsondecode(file("${local.adf}/trigger/tr_vendas_diario.json")).properties : chave => valor
      if chave != "runtimeState"
    }
  }

  schema_validation_enabled = false
  depends_on                = [azapi_resource.pl_master]
}
