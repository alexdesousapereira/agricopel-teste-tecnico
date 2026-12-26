output "databricks" {
  value = local.azure.databricks_url
}

output "data_factory" {
  value = "https://adf.azure.com/home?factory=${urlencode(local.azure.data_factory_id)}"
}
