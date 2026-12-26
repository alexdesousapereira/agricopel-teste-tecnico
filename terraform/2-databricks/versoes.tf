terraform {
  required_version = ">= 1.9"

  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = "~> 2.0"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.0"
    }
    databricks = {
      source  = "databricks/databricks"
      version = "~> 1.0"
    }
  }
}

# Tudo que a etapa 1 criou
data "terraform_remote_state" "azure" {
  backend = "local"

  config = {
    path = "${path.module}/../1-azure/terraform.tfstate"
  }
}

provider "azapi" {
  subscription_id = local.azure.subscription_id
}

provider "azuread" {}

provider "databricks" {
  host                        = local.azure.databricks_url
  azure_workspace_resource_id = local.azure.databricks_id
  auth_type                   = "azure-cli"
}
