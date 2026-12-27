output "databricks" {
  value = "https://${azurerm_databricks_workspace.principal.workspace_url}"
}

output "data_factory" {
  value = "https://adf.azure.com/home?factory=${urlencode(azurerm_data_factory.principal.id)}"
}
