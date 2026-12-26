# ADR 0009: Incremental pela data da venda, com MERGE, e silver em Delta

**Status:** aceita, a pedido do responsável pelo projeto. Substitui a [ADR 0008](0008-incremental-pela-data-de-ingestao.md) e a [ADR 0002](0002-formatos-por-camada.md)

## Contexto

O incremental dependia da tabela `controle.execucoes` e estava em quase todas as tabelas, inclusive nas que têm dezenas de linhas. Era mais código do que o volume pede.

## Alternativas

| Alternativa | Vantagem | Desvantagem |
|---|---|---|
| Data de ingestão, com tabela de controle | Pega qualquer atraso | Um registro em todos os notebooks |
| Maior data da venda, sem folga | Muito simples | Perde novas vendas da mesma data |
| Maior data da venda menos 3 dias, com `MERGE` | Simples, e recupera atrasos curtos | Atrasos maiores ficam de fora |

## Decisão

- Só vendas é incremental, na silver e na fato. Bronze, cadastros, dimensões e relatórios têm carga completa.
- O ponto de partida é a maior `data_venda` do próprio destino, menos `FilterDays` (3), informado na planilha.
- A gravação usa `MERGE` pelo `id_venda`. Para isso, a silver passou de Parquet para Delta. A bronze continua em Parquet.
- A tabela `controle.execucoes` saiu.

## Consequências

- Reler a janela não duplica vendas, porque o `MERGE` atualiza as que já existem.
- Uma venda com mais de 3 dias de atraso não entra. O notebook `004` a mostra em um aviso (ver [ADR 0010](0010-landing-simples-e-aviso-na-silver.md)). A carga completa a recupera.
- Uma data futura digitada errado adianta a janela. O mesmo aviso mostra o problema.
- Linhas com data inválida não têm como ser comparadas. Elas são sempre lidas, e a rejeição é guardada uma vez só.
- Um cadastro novo só atualiza os alertas das vendas antigas na carga completa.
