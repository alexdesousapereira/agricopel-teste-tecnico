# Contas do Databricks criadas a partir de 17/12/2026 bloqueiam a API até existir uma política de rede que a libere.
# A API da conta tem outra trava, a account-policy, que só se libera pela tela (README, passo 6)
# Só é criada quando databricks_account_id é informado. Exige administrador da conta do Databricks
locals {
  liberar_api = var.databricks_account_id == null ? 0 : 1
}

# Aceita chamadas de qualquer endereço, sempre com login e permissão. Em produção, restrinja a entrada
resource "databricks_account_network_policy" "api" {
  provider = databricks.conta
  count    = local.liberar_api

  account_id        = var.databricks_account_id
  network_policy_id = "np-vendas-${var.ambiente}"

  ingress = {
    public_access = {
      restriction_mode = "FULL_ACCESS"
    }
  }

  # Padrão do Databricks. Sem declarar, o Terraform acusa diferença depois de criar
  cross_workspace_policy = {
    restriction_mode = "COMPATIBILITY_MODE"
  }

  egress = {
    network_access = {
      restriction_mode = "FULL_ACCESS"

      policy_enforcement = {
        enforcement_mode = "ENFORCED"
      }
    }
  }
}

resource "databricks_workspace_network_option" "api" {
  provider = databricks.conta
  count    = local.liberar_api

  workspace_id      = tonumber(azurerm_databricks_workspace.principal.workspace_id)
  network_policy_id = databricks_account_network_policy.api[0].network_policy_id
}

# A liberação costuma valer em até 1 hora. Se esta espera não bastar, repita o "apply"
resource "time_sleep" "api" {
  count           = local.liberar_api
  create_duration = "15m"

  depends_on = [databricks_workspace_network_option.api]
}
