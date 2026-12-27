# ADR 0011: Cópia da rede local, desativada por padrão

**Status:** aceita, a pedido do responsável pelo projeto. Substitui a conferência de arquivos do [ADR 0010](0010-landing-simples-e-aviso-na-silver.md)

## Contexto

Em uso real, os arquivos nascem em uma pasta da rede local, que o Data Factory não alcança pela internet. Para avaliar o case, porém, o projeto precisa rodar sem depender de um computador ligado.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Só enviar os arquivos à landing | Nada para instalar | Depende de alguém enviar |
| Copiar sempre da rede local | O pipeline busca os arquivos sozinho | A carga falha se o computador estiver desligado |
| Copiar da rede local, com chave para ligar | Atende aos dois casos, sem mudar o pipeline | Há um programa e uma senha para manter, quando ativada |

## Decisão

- O `pl_landing` tem uma atividade Copy, da pasta da rede para `landing/vendas/<entidade>`, pelo Self-hosted Integration Runtime `ir_local`.
- As três linhas da aba `Landing` vêm com `Flag = 0`. Com `1`, a cópia passa a rodar, sem alterar o pipeline.
- A senha do usuário da rede fica no Key Vault.

## Consequências

- Desativado, o `pl_landing` termina sem fazer nada, e a carga usa o que está na landing. O Terraform envia os arquivos do case.
- A falta de um arquivo passa a ser percebida na bronze, que falha ao não encontrar a pasta.
- A cópia não apaga nada na rede, e um arquivo com o mesmo nome substitui o da landing.
- A ligação com um computador real ainda não foi testada.
