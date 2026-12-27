variable "subscription_id" {
  description = "ID da assinatura do Azure"
  type        = string
}

variable "ambiente" {
  description = "Nome curto do ambiente. Entra no nome de todos os recursos"
  type        = string
  default     = "test"

  # O dev é o ambiente original do projeto, criado pelo portal. A trava evita usar os nomes dele
  validation {
    condition     = can(regex("^[a-z0-9]{2,6}$", var.ambiente)) && var.ambiente != "dev"
    error_message = "Use de 2 a 6 letras minúsculas ou números. O nome dev é reservado ao ambiente original."
  }
}

variable "regiao" {
  description = "Região da Azure, como eastus ou brazilsouth"
  type        = string
  default     = "eastus"
}

variable "enviar_dados" {
  description = "Envia os três arquivos do case para landing/vendas"
  type        = bool
  default     = true
}

variable "pasta_rede" {
  description = "Pasta da rede local com os arquivos. Só é lida quando a aba Landing da planilha está ativa"
  type        = string
  default     = "\\\\SERVIDOR\\vendas"
}

variable "usuario_rede" {
  description = "Usuário do Windows que lê a pasta da rede local. A senha fica no Key Vault"
  type        = string
  default     = "SERVIDOR\\adf_leitura"
}

variable "tipo_maquina" {
  description = "Máquina do cluster. O padrão tem 4 núcleos"
  type        = string
  default     = "Standard_D4ds_v4"
}

variable "databricks_account_id" {
  description = "ID da conta do Databricks, usado para liberar a API. Sem ele, a liberação é manual"
  type        = string
  default     = null

  validation {
    condition     = var.databricks_account_id == null || can(regex("^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$", var.databricks_account_id))
    error_message = "Use o account_id, no formato 00000000-0000-0000-0000-000000000000. O ID do metastore, que começa com azure:, não serve."
  }
}
