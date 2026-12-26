# Research

- Medições dos arquivos: [fonte-dados.md](../../docs/fonte-dados.md).
- Decisões e alternativas: [ADRs](../../docs/arquitetura/adr).
- A atividade Get Metadata informa `childItems` e `exists` no ADLS Gen2: [documentação da Microsoft](https://learn.microsoft.com/en-us/azure/data-factory/control-flow-get-metadata-activity).
- O serviço vinculado do Databricks aceita identidade gerenciada e cluster interativo: [documentação da Microsoft](https://learn.microsoft.com/en-us/azure/data-factory/compute-linked-services).

## Diferenças em relação aos notebooks de referência

| Referência | Neste projeto | Motivo |
|---|---|---|
| `monotonically_increasing_id` nas chaves | `xxhash64` do conteúdo | A chave não muda entre cargas |
| Incremental pela maior data | Maior data menos 3 dias | Recupera atrasos curtos |
| `append` na fato | `MERGE` | Não duplica ao repetir |
| `format_number` em valores | `decimal(18,2)` | `format_number` devolve texto, e a soma falha acima de mil |
| `/mnt` | External locations | Permissão por camada |
| `vacuum(7)` | `vacuum(720)` | O parâmetro é em horas |
