# ADR 0005: Identificador da venda pelo conteúdo

**Status:** aceita

## Contexto

A origem não tem número de pedido. Sem um identificador, não há `MERGE` nem como reconhecer uma venda repetida.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Arquivo e linha | Simples e único | A mesma venda em outro arquivo seria contada de novo |
| Hash do conteúdo | Reconhece o reenvio | Duas vendas reais idênticas virariam uma |
| Hash do conteúdo e ordem da ocorrência no arquivo | Reconhece o reenvio e preserva vendas idênticas | Não reconhece correções |

## Decisão

Usar o hash dos campos já tratados mais a ordem da ocorrência no arquivo.

## Consequências

- Mudanças de formatação no texto não criam vendas novas.
- Uma venda corrigida entra como nova. A solução é a origem enviar um identificador.
- As chaves das dimensões também vêm de hash, para não mudar entre cargas.
