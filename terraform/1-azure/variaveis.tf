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
