locals {
  azure = data.terraform_remote_state.azure.outputs
  raiz  = "${path.module}/../.."

  # Os notebooks do Git apontam para o dev. Aqui o nome da conta é trocado antes do envio
  storage_dev = "stvendaslakehousedev"
  notebooks = {
    for arquivo in fileset("${local.raiz}/databricks/notebooks", "**/*.ipynb") : trimsuffix(arquivo, ".ipynb") => arquivo
    if !startswith(arquivo, "000") # o 000 Setup é substituído por este arquivo
  }
}

# ---------- Cluster ----------

resource "databricks_cluster" "principal" {
  cluster_name            = "cl-vendas-${local.azure.ambiente}"
  spark_version           = "16.4.x-scala2.12"
  node_type_id            = var.tipo_maquina
  kind                    = "CLASSIC_PREVIEW"
  is_single_node          = true
  data_security_mode      = "DATA_SECURITY_MODE_STANDARD"
  runtime_engine          = "STANDARD" # sem Photon
  autotermination_minutes = 15
}

# ---------- Notebooks ----------

resource "databricks_directory" "notebooks" {
  path = "/Shared/vendas-lakehouse/databricks/notebooks"
}

resource "databricks_directory" "camada" {
  for_each = toset(["bronze", "silver", "gold"])

  path = "${databricks_directory.notebooks.path}/${each.key}"
}

resource "databricks_notebook" "todos" {
  for_each = local.notebooks

  path     = "${databricks_directory.notebooks.path}/${each.key}"
  language = "PYTHON"
  format   = "JUPYTER"
  content_base64 = base64encode(replace(
    file("${local.raiz}/databricks/notebooks/${each.value}"), local.storage_dev, local.azure.storage
  ))

  depends_on = [databricks_directory.camada]
}

# ---------- Acesso do Databricks ao armazenamento ----------

# O Unity Catalog é o mesmo do dev, por ser a mesma conta e região. Por isso, os nomes levam o ambiente
resource "databricks_storage_credential" "lake" {
  name = "cred_vendas_lakehouse_${local.azure.ambiente}"

  azure_managed_identity {
    access_connector_id = local.azure.access_connector_id
  }
}

resource "databricks_external_location" "camada" {
  for_each = toset(["landing", "bronze", "silver", "gold"])

  name            = "loc_vendas_${local.azure.ambiente}_${each.key}"
  url             = "abfss://${each.key}@${local.azure.storage}.dfs.core.windows.net/"
  credential_name = databricks_storage_credential.lake.name
}

# ---------- Permissões do Data Factory nas camadas ----------

data "azuread_service_principal" "adf" {
  object_id = local.azure.data_factory_principal_id
}

resource "databricks_service_principal" "adf" {
  application_id = data.azuread_service_principal.adf.client_id
  display_name   = data.azuread_service_principal.adf.display_name
  force          = true # se o Databricks já o registrou, usa o existente
}

# A landing é somente leitura para os notebooks
resource "databricks_grant" "adf" {
  for_each = databricks_external_location.camada

  external_location = each.value.id
  principal         = databricks_service_principal.adf.application_id
  privileges        = each.key == "landing" ? ["READ_FILES"] : ["READ_FILES", "WRITE_FILES"]
}
