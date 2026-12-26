variable "subscription_id" {
  description = "ID da assinatura do Azure"
  type        = string
}

variable "ambiente" {
  description = "Nome curto do ambiente. Entra no nome de todos os recursos"
  type        = string
  default     = "test"

  # O dev foi criado pelo portal. Esta trava impede o Terraform de usar os nomes dele
  validation {
    condition     = can(regex("^[a-z0-9]{2,6}$", var.ambiente)) && var.ambiente != "dev"
    error_message = "Use de 2 a 6 letras minúsculas ou números. O nome dev não é permitido, porque esse ambiente já existe."
  }
}

variable "regiao" {
  description = "Região do Azure. A mesma do ambiente dev"
  type        = string
  default     = "eastus"
}

variable "enviar_dados" {
  description = "Envia os três arquivos do case para landing/entrada"
  type        = bool
  default     = true
}
