# ADR 0010: Landing sem movimentação e aviso no lugar da validação

**Status:** aceita, a pedido do responsável pelo projeto

## Contexto

O `pl_landing` movia cada arquivo da entrada para uma pasta por carga. Havia também um notebook só para validar a gold (`011`) e outro com exemplos de consulta (`013`).

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Entrada e histórico por carga | Um arquivo com o mesmo nome não apaga o anterior | Mais pastas e uma cópia a cada carga |
| Arquivos direto na pasta da entidade | Simples: o arquivo fica onde foi colocado | O nome do arquivo precisa ser novo a cada envio |

## Decisão

- Os arquivos ficam em `landing/vendas/<entidade>`, e a planilha em `landing/metadata`. O Terraform envia os arquivos do case.
- O `pl_landing` confere se cada entidade tem arquivo e para a carga se faltar algum. Ele não copia nem move nada.
- A data de ingestão passa a ser a data de gravação do arquivo na landing.
- Os notebooks ficam em pastas por camada. Os de validação e de consultas saíram, e a manutenção passou a ser o `011`.

## Consequências

- Um arquivo novo com o mesmo nome substitui o anterior. A silver e a gold mantêm as vendas antigas, mas uma carga completa as perderia.
- Um erro na gold não para mais o pipeline. O notebook `008` mostra os totais da silver e da fato lado a lado, para conferência.
- Vendas com atraso maior que a janela aparecem em um aviso no notebook `004`, sem falhar. Alguém precisa olhar o aviso.
