# Implementation Plan: Lakehouse de vendas

**Branch**: `001-lakehouse-vendas` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

## Summary

O Data Factory lê uma planilha e leva os arquivos até a landing. O Databricks os converte na bronze, trata na silver e publica a gold em Delta. Um simulador local
reproduz a parte do Data Factory, para o fluxo ser testado sem a Azure.

## Technical Context

**Language/Version**: Python 3.12, PySpark 3.5 (Databricks Runtime 16.4 LTS)

**Primary Dependencies**: Delta Lake 3.3; versões locais em `local/requirements.txt`

**Storage**: ADLS Gen2 (produção) e volume Docker (local)

**Testing**: pytest

**Target Platform**: Azure Data Factory e Azure Databricks

**Constraints**: landing no Data Factory; silver em Parquet; só os arquivos fornecidos

**Scale/Scope**: 700 vendas, 3 fontes e 2 relatórios

## Constitution Check

| Princípio | Como é atendido |
|---|---|
| I. Requisitos | Tabela em `docs/requisitos-case.md` |
| II. Fato e premissa | `docs/fonte-dados.md` e documentação técnica |
| III. Rastro | `vendas_rejeitadas`, conciliação e teste de origem |
| IV. Idempotência | `id_venda`, `MERGE` e controle por arquivo |
| V. Defensável | Sete ADRs |
| VI. Executado | Seção própria no README |

## Project Structure

```text
databricks/notebooks/            passos e evidências
databricks/src/vendas_lakehouse/ regras, bronze, silver, gold, controle e validação
databricks/sql/                  catálogo, permissões e consultas
datafactory/                     definições em JSON
orquestrador/                    planilha e gerador
local/                           Docker, simulador e execução
tests/                           regras, cargas e definições do Data Factory
```

As decisões e alternativas estão nos [ADRs](../../docs/arquitetura/adr), o modelo em [data-model.md](data-model.md) e a planilha em
[contracts/orquestrador.md](contracts/orquestrador.md).
