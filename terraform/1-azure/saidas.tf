# Lidas pela etapa 2
output "ambiente" {
  value = var.ambiente
}

output "subscription_id" {
  value = var.subscription_id
}

output "storage" {
  value = azurerm_storage_account.lake.name
}

output "data_factory_id" {
  value = azurerm_data_factory.principal.id
}

output "data_factory_principal_id" {
  value = azurerm_data_factory.principal.identity[0].principal_id
}

output "databricks_id" {
  value = azurerm_databricks_workspace.principal.id
}

output "databricks_url" {
  value = "https://${azurerm_databricks_workspace.principal.workspace_url}"
}

output "access_connector_id" {
  value = azurerm_databricks_access_connector.principal.id
}
