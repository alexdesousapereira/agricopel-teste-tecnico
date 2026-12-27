# Contrato: Orquestrador.xlsx

Lido de `landing/metadata` pela atividade `Orquestrador` de cada pipeline. A primeira linha tem os nomes das colunas. Só linhas com `Flag = 1` são processadas.

| Aba | Pipeline | Uso das colunas |
|---|---|---|
| `Landing` | `pl_landing` | Origem na rede local e destino na landing, para a cópia. Vem com `Flag = 0`, ou seja, desativada |
| `Bronze`, `Silver`, `Gold` | `pl_bronze`, `pl_silver`, `pl_gold` | `Notebook` é o caminho executado. As demais, exceto `Ordem` e `Flag`, são enviadas como parâmetros de mesmo nome |

**A execução segue a ordem das linhas**: mantenha-as ordenadas pela coluna `Ordem`. Na aba `Bronze`, as três linhas usam o mesmo notebook.

| Parâmetro | Significado |
|---|---|
| `SourceLoad` | `incremental` lê só as vendas recentes; `full` lê tudo. Com `p_modo = completa`, o pipeline envia `full` para todas |
| `SourceFilter` | Coluna de data usada na carga incremental |
| `FilterDays` | Dias que a carga incremental volta, a partir da maior data já gravada no destino |
| `SourceTables`, `TargetKey`, `PartitionBy` | Listas separadas por `\|` |
| `TargetMode` | `overwrite` troca a tabela, e `merge` atualiza as linhas existentes e insere as novas |
| `RejectLimit` | Fração máxima de vendas rejeitadas |

Nenhuma célula fica vazia: `-` significa que a coluna não se aplica. Além das colunas da planilha, todo notebook tem `base_path`, com valor padrão.
