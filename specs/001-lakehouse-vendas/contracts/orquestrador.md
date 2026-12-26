# Contrato: Orquestrador.xlsx

Lido do container `config` pela atividade `Orquestrador` de cada pipeline. A primeira linha tem os nomes das colunas. Só linhas com `Flag = 1` são processadas.

| Aba | Pipeline | Uso das colunas |
|---|---|---|
| `Landing` | `pl_landing` | Origem e destino da cópia |
| `Bronze`, `Silver`, `Gold` | `pl_bronze`, `pl_silver`, `pl_gold` | `Notebook` é o caminho executado. As demais, exceto `Ordem` e `Flag`, são enviadas como parâmetros de mesmo nome |

**A execução segue a ordem das linhas**: mantenha-as ordenadas pela coluna `Ordem`. Na aba `Bronze`, as três linhas usam o mesmo notebook.

| Parâmetro | Significado |
|---|---|
| `SourceLoad` | `incremental` lê só o que chegou depois da última carga; `full` lê tudo. Com `p_modo = completa`, o pipeline envia `full` para todas |
| `SourceFilter` | Coluna de data comparada com a última carga |
| `SourceTables`, `TargetKey`, `PartitionBy` | Listas separadas por `\|` |
| `TargetMode` | `overwrite` ou `append`. Com partição e carga incremental, troca só as partições lidas. `merge` é informativo |
| `RejectLimit` | Fração máxima de vendas rejeitadas |

Nenhuma célula fica vazia: `-` significa que a coluna não se aplica. Além da planilha, os notebooks recebem `id_execucao` e têm `base_path` com valor padrão.
Um teste confere se todo parâmetro declarado é enviado e se os padrões dos notebooks são iguais aos da planilha.
