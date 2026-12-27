terraform {
  required_version = ">= 1.9"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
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
    time = {
      source  = "hashicorp/time"
      version = "~> 0.12"
    }
  }
}

# O login vem do "az login". Nenhuma senha fica no código
provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}

provider "azapi" {
  subscription_id = var.subscription_id
}

provider "azuread" {}

# O workspace é criado neste mesmo "apply", e o endereço dele só é conhecido durante a execução
provider "databricks" {
  host                        = "https://${azurerm_databricks_workspace.principal.workspace_url}"
  azure_workspace_resource_id = azurerm_databricks_workspace.principal.id
  auth_type                   = "azure-cli"
}

# Nível da conta, usado só para liberar a API (rede.tf)
provider "databricks" {
  alias      = "conta"
  host       = "https://accounts.azuredatabricks.net"
  account_id = var.databricks_account_id
  auth_type  = "azure-cli"
}
