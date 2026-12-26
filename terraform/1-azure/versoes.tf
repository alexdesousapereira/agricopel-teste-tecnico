terraform {
  required_version = ">= 1.9"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

# O login vem do "az login". Nenhuma senha fica no código
provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}
