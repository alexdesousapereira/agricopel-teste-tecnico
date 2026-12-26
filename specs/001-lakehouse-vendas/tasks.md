# Tasks: Lakehouse de vendas

**Input**: [spec.md](spec.md), [plan.md](plan.md) e [data-model.md](data-model.md)

## Phase 1: Setup

- [X] T001 Medir os arquivos e registrar em `docs/fonte-dados.md`
- [X] T002 Criar o ambiente Docker com Spark e Delta em `local/`

## Phase 2: Foundational

- [X] T003 Gerar `orquestrador/Orquestrador.xlsx`
- [X] T004 Criar o simulador da landing em `local/simular_datafactory.py`
- [X] T005 Criar as definições em `datafactory/` e o teste de consistência

## Phase 3: User Story 1

- [X] T006 [US1] Implementar as regras no notebook 004, com testes
- [X] T007 [US1] Implementar a carga da silver nos notebooks 002 a 004
- [X] T008 [US1] Implementar dimensões, fato e relatórios nos notebooks 005 a 010

## Phase 4: User Story 2

- [X] T009 [US2] Implementar a carga incremental pela data de ingestão
- [X] T010 [US2] Testar reenvio, sobreposição, atraso e reprocesso em `tests/test_cargas.py`

## Phase 5: User Story 3

- [X] T011 [US3] Mostrar os totais da silver e da fato no notebook 008
- [X] T012 [US3] Exportar as evidências

## Phase 6: User Story 4

- [X] T013 [US4] Escrever `02_permissoes.sql`
- [ ] T014 [US4] Testar o acesso de cada grupo na Azure

## Phase 7: Entrega

- [X] T015 Documentação técnica, ADRs e diagrama
- [X] T016 Apresentação executiva
- [X] T018 Simplificar: cinco pipelines e um notebook por tabela
- [X] T019 Trocar os data flows da bronze por um notebook, com testes em `tests/test_bronze.py`
- [X] T020 Reescrever os notebooks em código direto, com os parâmetros do orquestrador
- [X] T021 Incremental de vendas pela data da venda, com `MERGE` na silver e na fato
- [ ] T017 Publicar e executar o Data Factory na Azure, seguindo `docs/implantacao.md`
