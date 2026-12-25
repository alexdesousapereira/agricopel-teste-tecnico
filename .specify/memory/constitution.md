# Lakehouse de Vendas Constitution

## Core Principles

### I. O case é a fonte dos requisitos

Todo componente MUST atender a um requisito de `docs/requisitos-case.md`. Componente sem requisito MUST ter justificativa escrita.

### II. Fato, premissa e recomendação não se misturam

Afirmações sobre os dados MUST vir de medição registrada em `docs/fonte-dados.md`. Decisões sem base nos dados MUST ser marcadas como premissa.

### III. Nenhuma venda some sem rastro

Toda linha da bronze MUST terminar na silver ou em `vendas_rejeitadas`, com o motivo. Todo número da gold MUST apontar para o arquivo e a linha.

### IV. Cargas são idempotentes

Repetir uma carga MUST produzir o mesmo estado final. Vendas atrasadas e execuções interrompidas MUST ser recuperadas sem intervenção manual.

### V. Toda decisão é defensável

Decisões de arquitetura MUST ter um ADR com alternativas e consequências. Entre duas soluções que atendem, MUST ser escolhida a mais simples de explicar.

### VI. Só é dito como executado o que foi executado

A documentação MUST separar o que rodou localmente do que depende da Azure.

## Padrões de engenharia

- Regras de negócio MUST ficar em funções puras, em `databricks/src`, com testes. Notebooks só organizam os passos e mostram evidências.
- Nomes MUST usar `snake_case`, em português.
- Conversões MUST NOT ocultar valores desconhecidos: o que não é reconhecido vira rejeição.
- Segredos MUST NOT entrar no Git.
- Partição, cache e reparticionamento só entram com motivo escrito.

## Governance

Esta constituição prevalece sobre outras práticas do projeto. Alterações MUST ser registradas em `docs/historico.md`.

**Version**: 1.0.0 | **Ratified**: 2026-12-25 | **Last Amended**: 2026-12-25
