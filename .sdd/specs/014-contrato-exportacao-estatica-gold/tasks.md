# Tasks: Contrato e exportação estática da Gold

**Input**: documentos de `.sdd/specs/014-contrato-exportacao-estatica-gold/`.
**Prerequisites**: spec.md, plan.md, research.md, data-model.md, contracts/pacote-e-cli.md, logic/*.md, quickstart.md e contract-tests.lock.
**Organization**: Setup → US1 P1 → US2 P1 → US3 P2 → Polish. Execução em modo contínuo autorizada pelo autor em 2026-12-01; checkpoints abaixo. Testes travados já existem; não editá-los nem regravar lock.

## Path Conventions

- Código Python em pipelines/export; CLI em pipelines/cli; regras Gold existentes em pipelines/gold são somente leitura.
- JSON Schema/exemplos planejados em packages/contracts (novo diretório, conforme ADR-002).
- Contratos tests/contracts/test_gold_static_export_contract.py e helper tests/fixtures/gold/export_static.py travados; testes adicionais em tests/unit e tests/integration.
- Dados reais .data ignorados; .exports/published relativos à root recebida. Nada de pacote real no Git.
- Documentação .docs, README.md e memória .planning/memory. Nenhuma operação Git de entrega implícita.

## Phase 1: Setup

**Objetivo**: tornar explícita a dependência já disponível, sem mexer no produtor ou no lake.

### Implementation

- [X] T001 Declarar jsonschema>=4.26,<5 em pyproject.toml e atualizar apenas vínculo necessário em uv.lock, conservando versões resolvidas; verificar Python3.12, ferramentas e leitura das ADRs/constitution; registrar gate do plano sem alterar constitution.

### Testes da Fase

Validação de ambiente somente: uv sync --locked e import das interfaces. Os contratos novos permanecem vermelhos nesta fase; não criar testes que espelhem stubs.

**Critério de Conclusão**: `uv sync --locked` e `uv run --locked ruff check pipelines/export` passam; versões preservadas, nenhuma alteração em dados. Dependência direta justificada em research.md.

**Registro da Fase**:

- Status: Concluída em 2026-12-01; modo pausado, aguardando avanço para US1.
- Feito: jsonschema>=4.26,<5 declarado diretamente; uv.lock alterado somente nos dois vínculos do projeto. Comparação estruturada confirmou as mesmas versões dos 164 pacotes; Python 3.12.12 e import de todas as interfaces públicas conferidos. ADRs001–004 e constitution1.0.1 relidas, gates aplicáveis preservados.
- Contrato: sem contrato nesta fase; `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold -Json` → trava íntegra. Arquivos travados não foram editados.
- Testes executados: `uv lock --offline` → 164 pacotes resolvidos; `uv sync --locked --inexact --offline` → 92 pacotes conferidos, sem download nem remoção de extras; `uv run --locked ruff check pipelines/export` → passou; `uv run --locked python -` com comparação TOML antes/depois e import das interfaces → passou. Flags inexact/offline preservam extras do ambiente e evitam rede, sem afrouxar o lock. Uma passagem, sem falha.
- Pendências: nenhuma no Setup. US1–US3 e Polish ainda não implementados; contratos permanecem nos stubs, conforme planejamento. Nenhuma geração/ativação ou mudança do lake realizada nesta fase.

## Phase 2: US1 — Interpretar um pacote pelo contrato (P1)

**Objetivo**: permitir interpretar e validar exemplos sem exporter, lake ou ranker.

### Contrato da Fase

- `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents` — US1/AC1–3; FR-001,002,004,006,008,013.
- Comando: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us1 --basetemp .pytest_tmp/014-us1`.
- Integridade: `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold`.

### Implementation

- [X] T002 [US1] Criar packages/contracts/gold-v1.schema.json com entidades/envelopes/manifest/current e constraints de data-model.md; compatibilidade exata 1.0.0, nulls/zeros, códigos texto, arrays do catálogo e clima com unidades. FR-001,002,004–007,009,011,013 → contrato: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`.
- [X] T003 [US1] Implementar validate_document e PackageError em pipelines/export/package.py, usando validador offline em pipelines/export/validation.py; códigos/caminhos seguros, números finitos/inteiros seguros/bool distintos. Seguir contracts/pacote-e-cli.md. FR-001,002,006,008,013 → contrato: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`.
- [X] T004 [US1] Criar packages/contracts/README.md e examples/gold-v1 com pacote sintético mínimo **completo** em valid-package, exemplos próprios, zero, ausência, pendente e referência herdada; exemplos inválidos de incompatibilidade/campo/código. Criar packages/contracts/examples/gold-v1/read_example.py: consumidor independente que lê somente contrato/pacote, identifica município/freguesia e interpreta catálogo/normalização/indicador/aluguel/clima/qualidade sem importar o produtor Gold nem calcular ranking. Explicar limites abertos, pesos provisórios, estados e versões. FR-004,005,025; SC-001,004 → contrato: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`.
- [X] T005 [US1] Implementar read_municipal/read_parishes em pipelines/export/package.py e leitura estrita/allowlists em pipelines/export/validation.py: conferir manifest e apenas arquivos solicitados, sem abrir todas as freguesias, paths seguros e sem campos privados. FR-006,014,024; SC-004,007 → contratos: `test_us1_contract_distinguishes_states_and_rejects_incompatible_documents`, `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand` (segundo fica verde em US2).

### Testes da Fase

- [X] T006 [US1] Escrever tests/unit/test_gold_static_schema.py e tests/unit/test_gold_static_readers.py: todos os tipos/envelopes, opções abertas, enums, zero/null, códigos com acentos/zeros, chaves JSON duplicadas, bool/int, compatibilidade desconhecida, validação de exemplos e leitura só municipal em pequeno pacote sintético completo; referências órfãs integrais ficam em T012. FR-001,002,004–006,013,014,025; SC-001,004.

- [X] T021 [US1] Descoberta durante T004: corrigir em packages/contracts/gold-v1.schema.json, pipelines/export/model.py e data-model.md a suposição de arrays de proveniência: somente levels/modes/options/reference_periods são JSON; campos `_joined` permanecem texto exato. Registrar R-009 e verificar exemplos/roundtrip sem editar contratos travados.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us1 --basetemp .pytest_tmp/014-us1` → 1/1 verde e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro. Exemplos/consumidor de leitura testáveis sem lake; erros explícitos, sem adaptação silenciosa. Outros quatro contratos ainda podem falhar por funções não implementadas.

**Registro da Fase**:

- Status: Concluída em 2026-12-01, modo contínuo.
- Feito: Schema offline, exemplos completos e leitor independente; leituras municipais/particionadas; proveniência _joined preservada (R-009/T021)
- Contrato: pytest US1+unitários: 8 pass; contrato US1 1/1 verde; trava íntegra; Ruff e consumidor independente passaram (ajuste de lint em segunda passagem)
- Testes executados: pytest US1+unitários: 8 pass; contrato US1 1/1 verde; trava íntegra; Ruff e consumidor independente passaram (ajuste de lint em segunda passagem)
- Pendências: nenhuma nesta fase; próximo: US2/T007–T013.

## Phase 3: US2 — Gerar um pacote fiel à Gold (P1)

**Objetivo**: produzir e reconciliar pacote imutável dos doze insumos selecionados.

### Contrato da Fase

- `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand` — US2/AC1,3; FR-003–009,011–015,023,024.
- `test_us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance` — FR-008,010,012; SC-003.
- `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs` — FR-003,015–017; SC-005.
- Comando: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us2 --basetemp .pytest_tmp/014-us2`.
- Integridade: `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold`.

### Implementation

- [X] T007 [US2] Implementar captura em pipelines/export/inputs.py e capture_inputs em package.py: copiar/hachar 10 Gold+2 dimensões, confinar paths, conferir carimbos/relações, criar DuckDB e executar dbt test tag:gold **sobre views copiadas**, logs/targets privados; manifest/run_results não vazio e todos pass. Implementar guard cooperativo com Idealista sem editar helper/locks anteriores. Seguir logic/exportacao.md. FR-003,015,018,023 → contratos: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`, `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs`.
- [X] T008 [US2] Implementar pipelines/export/serialization.py: Arrow validity bitmap, mapeamento de todas as colunas/arrays, ordenação declarada, JSON finito/reversível, descriptor/rules_digest/versão SHA256; excluir somente metadados de tentativa. Seguir logic/exportacao.md. FR-004–007,009,011,013,016 → contratos: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`, `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs`.
- [X] T009 [US2] Implementar referências derivadas e checagens em pipelines/export/validation.py: origem por território/tipologia/medida, n na origem, referências separadas mensal/m², Censos distinto, qualidade própria/herdada/missing e outliers reconciliados, sem reescrever regras Gold. FR-008,010,012; SC-003 → contrato: `test_us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance`.
- [X] T010 [US2] Implementar export_gold/validate_package em pipelines/export/package.py, ligando inputs/serialization/validation: inventário exaustivo, todos os schemas/chaves/relacionamentos, equivalência roundtrip de todas as tabelas, rehash antes/depois, aprovação imutável por move, unchanged/collision e relatório privado. Gerar não altera current. Seguir logic/exportacao.md. FR-003,007,009,011–017,019,023,024; SC-002,005,008 → contratos: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`, `test_us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance`, `test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs`.
- [X] T011 [US2] Criar pipelines/cli/export_gold.py com capture/generate/validate/demo, argumentos/saída/códigos de contracts/pacote-e-cli.md; demo lê catálogo/normalização/qualidade e município/freguesia pelo pacote. FR-014,018,019,025; SC-004,008 → contrato: `test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand`.

### Testes da Fase

- [X] T012 [US2] Escrever tests/unit/test_gold_static_serialization.py e tests/integration/test_gold_static_export.py: roundtrip **100% das dez tabelas+dimensões**, metadados/normalização/precisão, variável €/m² com origem distinta, origem n<10 inválida, duplicatas/órfãos com inventário recalculado, qualidade adulterada, null Arrow vs NaN/Inf, arrays inválidos, CAOP incompatível, campos extras, input alterado durante captura/geração, path traversal/reparse/hardlink, strings privadas em metadados, arquivos ausentes/extra, colisão/imutabilidade. Rodar dbt test real em snapshot e provar sem escrita no lake/sem rede. FR-003–017,023,024; SC-001–005,007,008.
- [X] T013 [US2] Escrever tests/integration/test_gold_static_cli.py para capture/generate/validate/demo em subprocesso, CLI independente de cwd, JSON stdout/códigos/diagnóstico, run_id repetido, nenhuma ativação implícita e relatório de tamanho por partição. FR-014,018,019,025; SC-001,004,008.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us2 --basetemp .pytest_tmp/014-us2` → 3/3 verdes e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro; US1 segue verde. Reconciliação integral adicional passa, testes dbt executados em cópia, fonte intacta, generate repetido unchanged e current não trocado. Prova real permanece para Polish.

**Registro da Fase**:

- Status: Concluída em 2026-12-01, modo contínuo.
- Feito: Captura por hash e dbt em cópia, exportação imutável, roundtrip integral, referências/qualidade e CLI offline
- Contrato: Contratos US2: 3/3 verdes; complementares: 16 pass + caso mensal/m² corrigido e aprovado isoladamente; Ruff passou e trava íntegra. Primeira tentativa do gate detectou seleção indireta dbt (corrigida); fixture m² ampliada para ter amostra própria válida
- Testes executados: Contratos US2: 3/3 verdes; complementares: 16 pass + caso mensal/m² corrigido e aprovado isoladamente; Ruff passou e trava íntegra. Primeira tentativa do gate detectou seleção indireta dbt (corrigida); fixture m² ampliada para ter amostra própria válida
- Pendências: nenhuma nesta fase; próximo: US3/T014–T017.

## Phase 4: US3 — Ativar e restaurar versão local (P2)

**Objetivo**: escolher e recuperar uma versão completa preservando o histórico.

### Contrato da Fase

- `test_us3_selection_recovers_interruption_and_preserves_versions_on_reentry` — US3/AC1–5; FR-018–022; Constitution V.
- Comando: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us3 --basetemp .pytest_tmp/014-us3`.
- Integridade: `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold`.

### Implementation

- [X] T014 [US3] Criar pipelines/export/transaction.py e implementar select_version/recover_selection em pipelines/export/selection.py: lock OS, paths confiáveis, revalidação integral, current e journal duráveis, único replace, observador público before_replace/after_replace, recuperação por comparação de bytes/hashes, rollback por alvo anteriormente ativado, noop íntegro e sem delete. Seguir logic/selecao-local.md. FR-017,019–022; SC-006 → contrato: `test_us3_selection_recovers_interruption_and_preserves_versions_on_reentry`.
- [X] T015 [US3] Completar pipelines/cli/export_gold.py com activate/rollback/recover/inspect, solicitação explícita, primeira ativação, diagnóstico de current inválido/sem anterior/run já usado, estado final real em erro após commit. FR-018–022,025; SC-006,008 → contrato: `test_us3_selection_recovers_interruption_and_preserves_versions_on_reentry`.

### Testes da Fase

- [X] T016 [US3] Escrever tests/integration/test_gold_static_selection.py: dois processos concorrentes, kill antes/depois do replace e recuperação, journals terminais inconsistentes, current inválido, alvo adulterado, symlink/junction/hardlink, no-current/no-history, rollback de versão nunca ativada, idempotência byte a byte e leitores simultâneos fixando versão. Windows+Linux, falha de replace por compartilhamento no Windows quando aplicável; não alegar queda física de energia. FR-017,020–022; SC-006,007.
- [X] T017 [US3] Ampliar tests/integration/test_gold_static_cli.py com fluxo activate A/B, rollback A, inspect/recover por id, saída/exit e preservação de versões, sem invocar provedores. FR-018–022,025; SC-006,008.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py -k us3 --basetemp .pytest_tmp/014-us3` → 1/1 verde e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro; 5/5 na execução conjunta. Interrupção distingue commit de aborto, falhas mantêm anterior ou recovery_required explícito; histórico preservado, sem escolher alvo por ordem de diretório.

**Registro da Fase**:

- Status: Concluída em 2026-12-01, modo contínuo.
- Feito: Seleção/retorno explícitos, lock OS, journal e recuperação; concorrência e morte real de processo, junction/hardlink e replace Windows exercitados
- Contrato: Contrato US3 1/1 verde; 8 complementares passaram; Ruff e trava íntegros. Vermelho inicial ocorreu em select_version (capture já implementada), sem alterar contrato
- Testes executados: Contrato US3 1/1 verde; 8 complementares passaram; Ruff e trava íntegros. Vermelho inicial ocorreu em select_version (capture já implementada), sem alterar contrato
- Pendências: nenhuma nesta fase; próximo: Polish/T018–T020 e regressão completa.

## Phase 5: Polish & Cross-Cutting Concerns

**Objetivo**: apresentar evidência real local, documentação e regressão completa.

### Contrato da Fase

Todos os cinco: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-final-contract`, com `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro.

### Implementation

- [X] T018 Implementar tests/fixtures/gold/export_proof.py (harness de aceitação, **não travado**) e executar quickstart.md sobre a Gold real: hashes de dados protegidos, exportação A/repetição/roundtrip integral, isolamento de A e B identificado (fixture se histórico completo indisponível), sequência real de seleção/retorno no sandbox, bytes/tamanho/tempo, relatório privado e sumário sanitizado em .docs/evidencias/014-exportacao-gold-local.md. Não reconstruir/adulterar lake vigente; não ativar B sintético na raiz real. FR-023,024,026; SC-002,003,005–009.
- [X] T019 Atualizar README.md, .docs/runbooks/exportacao_gold.md, packages/contracts/README.md e .docs/modelo_de_dados.md se mapa afetado; registrar resultado em .planning/memory/exportacao-estatica-gold-014-plano.md. Adicionar passo offline em .github/workflows/python.yml, após Gold fixture, com capture/generate/validate e relatórios **synthetic-ci**, sem confundir com real-local. FR-018,025,026; SC-004,008,009.

### Testes da Fase

- [X] T020 Executar Ruff/pytest completo/model_docs --check, todas as travas antigas e nova, quickstart e prova real; conferir spec/plan/tasks/constitution e registrar evidências em plan.md/registro. Builds dbt existentes via fixtures preservados; não executar modelos no lake real. Verificar CI+scan de segredos no SHA entregue **se houver entrega Git autorizada**; sem autorização, registrar esse gate como pendente para entrega. FR-001–026; SC-001–009.

**Critério de Conclusão**: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-final-contract` → 5/5 verdes e `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold` íntegro; regressões/gates aplicáveis e evidência real SC-009 presentes. Mock/fixture/CI não encerram prova real. Não marcar CI remoto sem execução no SHA.

**Registro da Fase**:

- Status: Concluída em 2026-12-01, modo contínuo.
- Feito: Prova real 003, reconciliação integral, preservação por hash, repetição/retorno e consumidor independente aprovados; runbook, exemplos, CI sintético e memória atualizados
- Contrato: `uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-execute`: 949 pass, 12 avisos de depreciação pandas no reprocessamento existente, 1223.25s. Verificação final da 014 com contrato+três unitários+três integrações em `.pytest_tmp/014-final-code`: 41 pass/204.52s, incluindo 5/5 contratos e regressões R-013/R-014. Duas regressões tardias foram adicionadas após a coleta da suíte completa e estão nesses 41 casos; não somar as contagens como testes distintos. Ruff e model_docs --check passaram; 14 travas íntegras. Prova real 003: pass, 129 dbt pass no snapshot; synthetic-ci local separado: pass
- Testes executados: `uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-execute`: 949 pass, 12 avisos de depreciação pandas no reprocessamento existente, 1223.25s. Verificação final da 014 com contrato+três unitários+três integrações em `.pytest_tmp/014-final-code`: 41 pass/204.52s, incluindo 5/5 contratos e regressões R-013/R-014. Duas regressões tardias foram adicionadas após a coleta da suíte completa e estão nesses 41 casos; não somar as contagens como testes distintos. Ruff e model_docs --check passaram; 14 travas íntegras. Prova real 003: pass, 129 dbt pass no snapshot; synthetic-ci local separado: pass
- Pendências: nenhuma nesta fase; próximo: `/sdd-converge 014-contrato-exportacao-estatica-gold`; entrega Git/CI remoto dependem de autorização.

### Checklist de Release

- [X] Fase 1 Setup concluída.
- [X] Fase 2 US1 concluída.
- [X] Fase 3 US2 concluída.
- [X] Fase 4 US3 concluída.
- [X] Fase 5 evidência/documentação/regressões concluídas.
- [X] Todos os contratos verdes e todas as travas íntegras.
- [X] Ruff, pytest completo e model_docs --check passam.
- [X] Gold dbt test em snapshot real aprovado; build de pacote capture/generate/validate passa.
- [X] Prova real-local, demo sintética e CI identificados separadamente; SC-009 satisfeito.
- [X] Preservação por hash, zero rede/custo de serviço novo e privacidade demonstrados.
- [X] Quickstart e docs atualizados; bytes/contagens/checks disponíveis.
- [X] Gate condicional de entrega registrado: CI remoto/Linux e scan de segredos no SHA pendentes de entrega Git autorizada; nenhum commit/push/PR nesta execução.
- [X] Nenhum gate de navegador/hardware/IaC/ranker inventado para este escopo.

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

## Phase 6: Convergence

Auditoria sdd-converge em 2026-12-01: cinco contratos passaram em 82.29s e a trava permaneceu íntegra. Os registros anteriores continuam preservados; os achados abaixo foram reproduzidos em raiz temporária com dois pacotes sintéticos, sem tocar o lake/published reais. Nenhuma correção de código foi realizada nesta auditoria.

- [X] T022 [HIGH] [C-001] Corrigir a recuperação quando uma interrupção deixa `journal.json.tmp` durante a finalização do journal. `write_json` usa nome temporário fixo e open("xb") (pipelines/export/transaction.py:26–34); recover_selection reutiliza essa gravação (selection.py:164). Repro: interromper antes do replace do journal committed, após trocar current; journal final permanece prepared, temporário committed sobrevive e duas recuperações consecutivas lançam FileExistsError. Tornar a finalização recuperável/idempotente, preservando a conferência do current/pacote e tratando resíduos sem apagar versões ou adivinhar seleção. Acrescentar regressões não travadas para interrupção durante escrita/replace do journal e durante recovery, além dos eventos before/after_replace já cobertos. Origem: FR-021/022; SC-006; US3/AC5; plan D6; logic/selecao-local.md recuperação pública.
- [X] T023 [MEDIUM] [C-002] Validar a estrutura raiz de manifest.json antes de chamar .get em read_manifest (pipelines/export/validation.py:152–155). Repro: []/null/3 são JSON válidos, mas validate_package lança AttributeError; a CLI não converte AttributeError em diagnóstico público. Rejeitar também strings/booleanos com PackageError/código estável, sem traceback ou reprodução do conteúdo arbitrário. Cobrir os leitores públicos, validate e activate em testes adicionais não travados; preservar a distinção de contract_version quando aplicável. Origem: FR-018/025; SC-001/008; US1/AC3; contracts/pacote-e-cli.md erro público sanitizado.
- [X] T024 [C-001/C-002] Após as correções, executar contratos/14 travas, regressões afetadas e gates finais aplicáveis; registrar os comandos/resultados. Como engine/rules_digest mudará, recapturar e repetir a prova real de equivalência/preservação/repetição/retorno com IDs/raiz novos, mantendo 001/002/003 e o current real intactos; atualizar o sumário sanitizado por nova evidência. Manter CI remoto/scan no SHA condicionados à entrega Git autorizada. Origem: FR-003/016/023/026; SC-005/006/007/009; plan D2/D3/D8 e R-014; T018/T020.

**Registro da auditoria**: C-001 HIGH e C-002 MEDIUM; nenhum atalho condicionado a fixtures/ambiente de teste identificado. Os cinco contratos existentes não cobrem os dois casos acima. Prova real 003 anterior continua válida para seu fingerprint; não comprova futuras correções. Próximo: sdd-execute desta feature e nova sdd-converge.

**Registro da Fase**:

- Status: Concluída em 2026-12-01, modo contínuo.
- Feito: C-001/C-002 corrigidos; temporários exclusivos recuperáveis, manifesto exige objeto, fontes/versões/CSV preservados. Prova real 004 e CI sintético local novos, evidência/runbook/logic/memória atualizados.
- Contrato: baseline 5/5 verdes em 82.75s e cinco contratos verdes na suíte completa; 14 travas íntegras, sem emenda. 969 testes completos passaram em 1110.12s (12 avisos); 18 regressões adicionais já incluídas na suíte, 5/5 contratos verdes, 14 travas íntegras, Ruff e model_docs aprovados.
- Testes executados: regressões novas vermelho 17 failed/1 passed (27.48s) → 18 passed (45.46s); `uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-corrections-full --tb=short` → 969 passed/1110.12s. Ruff completo e model_docs --check passaram. Prova real 004 pass/614.39s, 129 dbt pass; synthetic-ci local pass/30.655s. Casos novos estão incluídos na suíte completa.
- Pendências: nenhuma na implementação local. Próximo sdd-converge; CI remoto/Linux e scan no SHA dependem de entrega Git autorizada, ainda não realizados.

### Checklist de Release da Convergência

- [X] Fase 6 concluída: C-001/C-002 corrigidos, regressões/contratos/travas/gates locais aprovados e nova prova real registrada; entrega remota explicitamente separada.

