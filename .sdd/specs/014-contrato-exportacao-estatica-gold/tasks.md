# Tasks: Contrato e exportação estática da Gold

**Input**: documentos de `.sdd/specs/014-contrato-exportacao-estatica-gold/`.
**Prerequisites**: spec.md, plan.md, research.md, data-model.md, contracts/pacote-e-cli.md, logic/*.md, quickstart.md e contract-tests.lock.
**Organization**: Setup → US1 P1 → US2 P1 → US3 P2 → Polish. Sem execução iniciada. Testes travados já existem; não editá-los nem regravar lock.

## Path Conventions

- Código Python em pipelines/export; CLI em pipelines/cli; regras Gold existentes em pipelines/gold são somente leitura.
- JSON Schema/exemplos planejados em packages/contracts (novo diretório, conforme ADR-002).
- Contratos tests/contracts/test_gold_static_export_contract.py e helper tests/fixtures/gold/export_static.py travados; testes adicionais em tests/unit e tests/integration.
- Dados reais .data ignorados; .exports/published relativos à root recebida. Nada de pacote real no Git.
- Documentação .docs, README.md e memória .planning/memory. Nenhuma operação Git de entrega implícita.

## Phase 1: Setup

**Objetivo**: tornar explícita a dependência já disponível, sem mexer no produtor ou no lake.

### Implementation

- [ ] T001 Declarar jsonschema>=4.26,<5 em pyproject.toml e atualizar apenas vínculo necessário em uv.lock, conservando versões resolvidas; verificar Python3.12, ferramentas e leitura das ADRs/constitution; registrar gate do plano sem alterar constitution.

### Testes da Fase

Validação de ambiente somente: uv sync --locked e import das interfaces. Os contratos novos permanecem vermelhos nesta fase; não criar testes que espelhem stubs.

**Critério de Conclusão**: `uv sync --locked` e `uv run --locked ruff check pipelines/export` passam; versões preservadas, nenhuma alteração em dados. Dependência direta justificada em research.md.

**Registro da Fase**:

- Status:
- Feito:
- Contrato:
- Testes executados:
- Pendências:

## Phase 2: US1 — Interpretar um pacote pelo contrato (P1)

**Objetivo**: permitir interpretar e validar exemplos sem exporter, lake ou ranker.

### Contrato da Fase

- `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents` — US1/AC1–3; FR-001,002,004,006,008,013.
- Comando: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us1 --basetemp .pytest_tmp/014-us1`.
- Integridade: `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold`.

### Implementation

- [ ] T002 [US1] Criar packages/contracts/gold-v1.schema.json com entidades/envelopes/manifest/current e constraints de data-model.md; compatibilidade exata 1.0.0, nulls/zeros, códigos texto, arrays do catálogo e clima com unidades. FR-001,002,004–007,009,011,013 → contrato: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`.
- [ ] T003 [US1] Implementar validate_document e PackageError em pipelines/export/package.py, usando validador offline em pipelines/export/validation.py; códigos/caminhos seguros, números finitos/inteiros seguros/bool distintos. Seguir contracts/pacote-e-cli.md. FR-001,002,006,008,013 → contrato: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`.
- [ ] T004 [US1] Criar packages/contracts/README.md e examples/gold-v1 com pacote sintético mínimo **completo** em valid-package, exemplos próprios, zero, ausência, pendente e referência herdada; exemplos inválidos de incompatibilidade/campo/código. Criar packages/contracts/examples/gold-v1/read_example.py: consumidor independente que lê somente contrato/pacote, identifica município/freguesia e interpreta catálogo/normalização/indicador/aluguel/clima/qualidade sem importar o produtor Gold nem calcular ranking. Explicar limites abertos, pesos provisórios, estados e versões. FR-004,005,025; SC-001,004 → contrato: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`.
- [ ] T005 [US1] Implementar read_municipal/read_parishes em pipelines/export/package.py e leitura estrita/allowlists em pipelines/export/validation.py: conferir manifest e apenas arquivos solicitados, sem abrir todas as freguesias, paths seguros e sem campos privados. FR-006,014,024; SC-004,007 → contratos: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`, `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand` (segundo fica verde em US2).

### Testes da Fase

- [ ] T006 [US1] Escrever tests/unit/test_gold_static_schema.py e tests/unit/test_gold_static_readers.py: todos os tipos/envelopes, opções abertas, enums, zero/null, códigos com acentos/zeros, chaves JSON duplicadas, bool/int, compatibilidade desconhecida, validação de exemplos e leitura só municipal em pequeno pacote sintético completo; referências órfãs integrais ficam em T012. FR-001,002,004–006,013,014,025; SC-001,004.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us1 --basetemp .pytest_tmp/014-us1` → 1/1 verde e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro. Exemplos/consumidor de leitura testáveis sem lake; erros explícitos, sem adaptação silenciosa. Outros quatro contratos ainda podem falhar por funções não implementadas.

**Registro da Fase**:

- Status:
- Feito:
- Contrato:
- Testes executados:
- Pendências:

## Phase 3: US2 — Gerar um pacote fiel à Gold (P1)

**Objetivo**: produzir e reconciliar pacote imutável dos doze insumos selecionados.

### Contrato da Fase

- `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand` — US2/AC1,3; FR-003–009,011–015,023,024.
- `test_us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance` — FR-008,010,012; SC-003.
- `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs` — FR-003,015–017; SC-005.
- Comando: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us2 --basetemp .pytest_tmp/014-us2`.
- Integridade: `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold`.

### Implementation

- [ ] T007 [US2] Implementar captura em pipelines/export/inputs.py e capture_inputs em package.py: copiar/hachar 10 Gold+2 dimensões, confinar paths, conferir carimbos/relações, criar DuckDB e executar dbt test tag:gold **sobre views copiadas**, logs/targets privados; manifest/run_results não vazio e todos pass. Implementar guard cooperativo com Idealista sem editar helper/locks anteriores. Seguir logic/exportacao.md. FR-003,015,018,023 → contratos: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`, `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs`.
- [ ] T008 [US2] Implementar pipelines/export/serialization.py: Arrow validity bitmap, mapeamento de todas as colunas/arrays, ordenação declarada, JSON finito/reversível, descriptor/rules_digest/versão SHA256; excluir somente metadados de tentativa. Seguir logic/exportacao.md. FR-004–007,009,011,013,016 → contratos: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`, `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs`.
- [ ] T009 [US2] Implementar referências derivadas e checagens em pipelines/export/validation.py: origem por território/tipologia/medida, n na origem, referências separadas mensal/m², Censos distinto, qualidade própria/herdada/missing e outliers reconciliados, sem reescrever regras Gold. FR-008,010,012; SC-003 → contrato: `test_us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance`.
- [ ] T010 [US2] Implementar export_gold/validate_package em pipelines/export/package.py, ligando inputs/serialization/validation: inventário exaustivo, todos os schemas/chaves/relacionamentos, equivalência roundtrip de todas as tabelas, rehash antes/depois, aprovação imutável por move, unchanged/collision e relatório privado. Gerar não altera current. Seguir logic/exportacao.md. FR-003,007,009,011–017,019,023,024; SC-002,005,008 → contratos: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`, `test_us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance`, `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs`.
- [ ] T011 [US2] Criar pipelines/cli/export_gold.py com capture/generate/validate/demo, argumentos/saída/códigos de contracts/pacote-e-cli.md; demo lê catálogo/normalização/qualidade e município/freguesia pelo pacote. FR-014,018,019,025; SC-004,008 → contrato: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`.

### Testes da Fase

- [ ] T012 [US2] Escrever tests/unit/test_gold_static_serialization.py e tests/integration/test_gold_static_export.py: roundtrip **100% das dez tabelas+dimensões**, metadados/normalização/precisão, variável €/m² com origem distinta, origem n<10 inválida, duplicatas/órfãos com inventário recalculado, qualidade adulterada, null Arrow vs NaN/Inf, arrays inválidos, CAOP incompatível, campos extras, input alterado durante captura/geração, path traversal/reparse/hardlink, strings privadas em metadados, arquivos ausentes/extra, colisão/imutabilidade. Rodar dbt test real em snapshot e provar sem escrita no lake/sem rede. FR-003–017,023,024; SC-001–005,007,008.
- [ ] T013 [US2] Escrever tests/integration/test_gold_static_cli.py para capture/generate/validate/demo em subprocesso, CLI independente de cwd, JSON stdout/códigos/diagnóstico, run_id repetido, nenhuma ativação implícita e relatório de tamanho por partição. FR-014,018,019,025; SC-001,004,008.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us2 --basetemp .pytest_tmp/014-us2` → 3/3 verdes e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro; US1 segue verde. Reconciliação integral adicional passa, testes dbt executados em cópia, fonte intacta, generate repetido unchanged e current não trocado. Prova real permanece para Polish.

**Registro da Fase**:

- Status:
- Feito:
- Contrato:
- Testes executados:
- Pendências:

## Phase 4: US3 — Ativar e restaurar versão local (P2)

**Objetivo**: escolher e recuperar uma versão completa preservando o histórico.

### Contrato da Fase

- `test_us3_selection_recovers_interruption_and_preserves_versions_on_reentry` — US3/AC1–5; FR-018–022; Constitution V.
- Comando: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us3 --basetemp .pytest_tmp/014-us3`.
- Integridade: `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold`.

### Implementation

- [ ] T014 [US3] Criar pipelines/export/transaction.py e implementar select_version/recover_selection em pipelines/export/selection.py: lock OS, paths confiáveis, revalidação integral, current e journal duráveis, único replace, observador público before_replace/after_replace, recuperação por comparação de bytes/hashes, rollback por alvo anteriormente ativado, noop íntegro e sem delete. Seguir logic/selecao-local.md. FR-017,019–022; SC-006 → contrato: `test_us3_selection_recovers_interruption_and_preserves_versions_on_reentry`.
- [ ] T015 [US3] Completar pipelines/cli/export_gold.py com activate/rollback/recover/inspect, solicitação explícita, primeira ativação, diagnóstico de current inválido/sem anterior/run já usado, estado final real em erro após commit. FR-018–022,025; SC-006,008 → contrato: `test_us3_selection_recovers_interruption_and_preserves_versions_on_reentry`.

### Testes da Fase

- [ ] T016 [US3] Escrever tests/integration/test_gold_static_selection.py: dois processos concorrentes, kill antes/depois do replace e recuperação, journals terminais inconsistentes, current inválido, alvo adulterado, symlink/junction/hardlink, no-current/no-history, rollback de versão nunca ativada, idempotência byte a byte e leitores simultâneos fixando versão. Windows+Linux, falha de replace por compartilhamento no Windows quando aplicável; não alegar queda física de energia. FR-017,020–022; SC-006,007.
- [ ] T017 [US3] Ampliar tests/integration/test_gold_static_cli.py com fluxo activate A/B, rollback A, inspect/recover por id, saída/exit e preservação de versões, sem invocar provedores. FR-018–022,025; SC-006,008.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us3 --basetemp .pytest_tmp/014-us3` → 1/1 verde e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro; 5/5 na execução conjunta. Interrupção distingue commit de aborto, falhas mantêm anterior ou recovery_required explícito; histórico preservado, sem escolher alvo por ordem de diretório.

**Registro da Fase**:

- Status:
- Feito:
- Contrato:
- Testes executados:
- Pendências:

## Phase 5: Polish & Cross-Cutting Concerns

**Objetivo**: apresentar evidência real local, documentação e regressão completa.

### Contrato da Fase

Todos os cinco: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-final-contract`, com `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro.

### Implementation

- [ ] T018 Implementar tests/fixtures/gold/export_proof.py (harness de aceitação, **não travado**) e executar quickstart.md sobre a Gold real: hashes de dados protegidos, exportação A/repetição/roundtrip integral, isolamento de A e B identificado (fixture se histórico completo indisponível), sequência real de seleção/retorno no sandbox, bytes/tamanho/tempo, relatório privado e sumário sanitizado em .docs/evidencias/014-exportacao-gold-local.md. Não reconstruir/adulterar lake vigente; não ativar B sintético na raiz real. FR-023,024,026; SC-002,003,005–009.
- [ ] T019 Atualizar README.md, .docs/runbooks/exportacao_gold.md, packages/contracts/README.md e .docs/modelo_de_dados.md se mapa afetado; registrar resultado em .planning/memory/exportacao-estatica-gold-014-plano.md. Adicionar passo offline em .github/workflows/python.yml, após Gold fixture, com capture/generate/validate e relatórios **synthetic-ci**, sem confundir com real-local. FR-018,025,026; SC-004,008,009.

### Testes da Fase

- [ ] T020 Executar Ruff/pytest completo/model_docs --check, todas as travas antigas e nova, quickstart e prova real; conferir spec/plan/tasks/constitution e registrar evidências em plan.md/registro. Builds dbt existentes via fixtures preservados; não executar modelos no lake real. Verificar CI+scan de segredos no SHA entregue **se houver entrega Git autorizada**; sem autorização, registrar esse gate como pendente para entrega. FR-001–026; SC-001–009.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-final-contract` → 5/5 verdes e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro; regressões/gates aplicáveis e evidência real SC-009 presentes. Mock/fixture/CI não encerram prova real. Não marcar CI remoto sem execução no SHA.

**Registro da Fase**:

- Status:
- Feito:
- Contrato:
- Testes executados:
- Pendências:

### Checklist de Release

- [ ] Fase 1 Setup concluída.
- [ ] Fase 2 US1 concluída.
- [ ] Fase 3 US2 concluída.
- [ ] Fase 4 US3 concluída.
- [ ] Fase 5 evidência/documentação/regressões concluídas.
- [ ] Todos os contratos verdes e todas as travas íntegras.
- [ ] Ruff, pytest completo e model_docs --check passam.
- [ ] Gold dbt test em snapshot real aprovado; build de pacote capture/generate/validate passa.
- [ ] Prova real-local, demo sintética e CI identificados separadamente; SC-009 satisfeito.
- [ ] Preservação por hash, zero rede/custo de serviço novo e privacidade demonstrados.
- [ ] Quickstart e docs atualizados; bytes/contagens/checks disponíveis.
- [ ] CI de qualidade/segredos confirmado no SHA entregue, quando entrega Git autorizada; registrar pendente caso não executado.
- [ ] Nenhum gate de navegador/hardware/IaC/ranker inventado para este escopo.

## Dependencies & Execution Order

Setup precede US1; US1 define schema/semântica antes de US2; US2 precede US3; Polish após todas. Sem fases paralelas por compartilharem schema/validação/package.py. Tasks de testes podem ser desenvolvidas com isolamento após interfaces estáveis; nenhuma delegação implícita.

## Rastreabilidade

| Origem | Tasks responsáveis |
| --- | --- |
| FR-001, FR-002 | T002,T003,T004,T006 |
| FR-003 | T007,T010,T012 |
| FR-004, FR-005 | T002,T004,T008,T012 |
| FR-006 | T002,T003,T005,T006,T008,T012 |
| FR-007 | T002,T008,T010,T012 |
| FR-008 | T003,T009,T012 |
| FR-009 | T002,T008,T010,T012 |
| FR-010 | T009,T012 |
| FR-011 | T002,T008,T010,T012 |
| FR-012 | T009,T010,T012 |
| FR-013 | T002,T003,T006,T008,T012 |
| FR-014 | T005,T011,T013 |
| FR-015 | T007,T010,T012 |
| FR-016 | T008,T010,T012 |
| FR-017 | T010,T012,T014,T016 |
| FR-018 | T007,T011,T013,T015,T017,T019 |
| FR-019 | T010,T011,T013,T014,T015 |
| FR-020, FR-021, FR-022 | T014,T015,T016,T017 |
| FR-023, FR-024 | T005,T007,T010,T012,T018 |
| FR-025 | T004,T006,T011,T013,T015,T017,T019 |
| FR-026 | T018,T019,T020 |
| SC-001 | T004,T006,T012,T013 |
| SC-002 | T010,T012,T018 |
| SC-003 | T009,T012,T018 |
| SC-004 | T005,T006,T011,T013,T019 |
| SC-005 | T010,T012,T018 |
| SC-006 | T014,T016,T017,T018 |
| SC-007 | T005,T012,T016,T018 |
| SC-008 | T010,T011,T013,T015,T018,T019 |
| SC-009 | T018,T019,T020 |

## Implementation Strategy

Entregar US1 independente por exemplos/schema; depois exportação fiel US2, seleção recuperável US3 e prova real. A conclusão de cada fase é checkpoint técnico, sem publicação/commit/push/PR implícitos. Executar contratos, nunca editá-los para fazê-los passar. Se bloqueio de entrada real surgir, manter ausências legítimas explícitas e falha técnica pendente, sem reconstruir dados por iniciativa própria.

<!-- sdd-converge anexa novas fases de convergência abaixo. -->

