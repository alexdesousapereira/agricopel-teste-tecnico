# Feature Specification: Lakehouse de vendas

**Feature Branch**: `001-lakehouse-vendas`

**Created**: 2026-12-25

**Status**: Implementada e testada fora da Azure; publicação na Azure pendente

**Input**: `requisitos/Requisitos.txt` e `requisitos/Case_Eng_Dados_Senior_Candidato.pptx`

Os códigos entre parênteses são os IDs de [requisitos-case.md](../../docs/requisitos-case.md).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Consultar os dois relatórios (Priority: P1)

Como diretor estratégico, quero ver as vendas por país e produto e o desempenho por tipo de cliente, para decidir com números confiáveis (Q01, Q02).

**Why this priority**: é o resultado pedido.

**Independent Test**: carregar os três arquivos e comparar os relatórios com a soma direta do arquivo de vendas.

**Acceptance Scenarios**:

1. **Dado** os três arquivos do case, **Quando** a carga termina, **Então** os dois relatórios somam R$ 127.931.598,50.
2. **Dado** vendas iguais em dois produtos, **Quando** o relatório é aberto, **Então** a parte do total em análise aparece em coluna própria.

---

### User Story 2 - Receber arquivos de forma recorrente (Priority: P1)

Como operador, quero que arquivos novos, reenviados ou atrasados sejam tratados sem intervenção, para o total não duplicar nem perder vendas sem aviso (O01, O02).

**Why this priority**: a solução vai rodar em produção.

**Independent Test**: carregar o mesmo arquivo duas vezes, um arquivo com parte das vendas repetida e um arquivo de meses anteriores.

**Acceptance Scenarios**:

1. **Dado** um arquivo já carregado, **Quando** ele chega com outro nome, **Então** nada muda na gold.
2. **Dado** um arquivo que repete 10 vendas, **Quando** ele é carregado, **Então** o total não muda e as 10 ficam registradas como repetidas.
3. **Dado** uma venda com até 3 dias de atraso, **Quando** é carregada, **Então** entra na data dela. Com atraso maior, a carga falha com aviso, e a carga completa a recupera.
4. **Dado** uma falha no meio da carga, **Quando** a próxima execução começa, **Então** a mesma janela é lida de novo, sem duplicar.

---

### User Story 3 - Confiar e auditar (Priority: P2)

Como analista, quero saber de onde veio cada número e o que ficou de fora, para explicar o resultado (O02, O03).

**Why this priority**: sem isso, os relatórios não se sustentam em uma discussão.

**Independent Test**: escolher uma venda na gold e localizar a linha no arquivo original.

**Acceptance Scenarios**:

1. **Dado** uma venda na gold, **Quando** consulto sua origem, **Então** encontro o arquivo e o número da linha.
2. **Dado** uma linha inválida, **Quando** a carga termina, **Então** ela está na tabela de rejeitadas, com o motivo e o texto original.
3. **Dado** um lote com rejeição acima do limite, **Quando** a silver valida, **Então** a gold não é alterada.

---

### User Story 4 - Controlar o acesso (Priority: P2)

Como responsável pelos dados, quero que cada grupo veja só as camadas de que precisa (O04).

**Why this priority**: é requisito de produção, mas depende do ambiente Azure.

**Independent Test**: consultar a silver com um usuário do grupo de consumo e receber acesso negado.

**Acceptance Scenarios**:

1. **Dado** um usuário de consumo, **Quando** consulta a silver, **Então** o acesso é negado.

### Edge Cases

- Quantidade com separador de milhar perdido (`2.47` é 2.470).
- Duas linhas idênticas no mesmo arquivo: são vendas distintas, com alerta.
- Produto, país ou preço fora do cadastro: a venda é mantida, com alerta.
- Execução sem arquivo novo: termina com sucesso, sem alterar a fato.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O sistema MUST guardar cada arquivo recebido sem alteração (C01).
- **FR-002**: O sistema MUST registrar arquivo, linha, data de ingestão e execução de cada linha (C02, O03).
- **FR-003**: O sistema MUST recuperar a quantidade pela conciliação com o valor e o preço (C03).
- **FR-004**: O sistema MUST separar rejeições, que saem do resultado, de alertas, que permanecem (C03, O02).
- **FR-005**: O sistema MUST cruzar as vendas pela chave completa dos cadastros, sem multiplicar linhas (C04).
- **FR-006**: O sistema MUST reconhecer vendas já recebidas, mesmo em arquivo com outro nome, e registrar a repetição (O01).
- **FR-007**: O sistema MUST permitir reprocessar todo o histórico a partir da bronze (O02).
- **FR-008**: O sistema MUST interromper a carga antes da gold se linhas se perderem ou a rejeição passar do limite (O02).
- **FR-009**: O sistema MUST publicar os dois relatórios em tabelas próprias (C05, Q01, Q02).
- **FR-010**: Arquivos, tabelas e notebooks processados MUST ser definidos na planilha (P03).

### Key Entities

- **Venda**: data, produto, país, tipo de cliente, quantidade, preço e valor, com origem.
- **Cliente**: combinação de tipo e país.
- **Produto**: nome do produto. O preço pertence à venda.
- **Arquivo recebido**: identificado pela carga e pelo nome.

## Success Criteria *(mandatory)*

- **SC-001**: 100% das vendas da bronze estão na silver ou nas rejeitadas, ou a carga falha com aviso.
- **SC-002**: a segunda carga do mesmo arquivo não muda a quantidade nem o total da fato.
- **SC-003**: 100% das vendas da gold têm arquivo e linha existentes na bronze.
- **SC-004**: os relatórios somam o mesmo valor da fato, com diferença zero.

## Assumptions

As premissas estão na [documentação técnica](../../docs/documentacao-tecnica.md#2-premissas-adotadas).
