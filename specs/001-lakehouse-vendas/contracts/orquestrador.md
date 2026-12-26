# Contrato: Orquestrador.xlsx

Lido do container `config` pela atividade `Orquestrador` de cada pipeline. A primeira linha tem os nomes das colunas. Só linhas com `Flag = 1` são processadas.

| Aba | Pipeline | Colunas usadas pelo pipeline |
|---|---|---|
| `Landing` | `pl_landing` | `SourceStorage`, `SourceFolder`, `TargetStorage`, `TargetFolder` |
| `Bronze` | `pl_bronze` | `Notebook`, `SourceFormat`, `TargetTable` |
| `Silver` | `pl_silver` | `Notebook` |
| `Gold` | `pl_gold` | `Notebook` |

As demais colunas documentam a carga e não mudam o comportamento. Nas abas `Silver` e `Gold`, cada linha é uma tabela com seu notebook, e **a execução no Data Factory segue a ordem das linhas**: mantenha-as
ordenadas pela coluna `Ordem`.

Na aba `Bronze`, as três linhas usam o mesmo notebook.

Parâmetros recebidos pelos notebooks: `id_execucao`, `modo` (`incremental` ou `completa`) e, com valor padrão, `base_path`. O da bronze recebe também
`entidade` (`TargetTable`) e `formato` (`SourceFormat`).
