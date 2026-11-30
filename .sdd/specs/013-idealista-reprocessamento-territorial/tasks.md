# Tasks: Idealista por concelho — revisão territorial e reprocessamento local

**Slug**: `013-idealista-reprocessamento-territorial` | **Input**: spec.md, plan.md e design 013.

## Path Conventions

Raiz `J:/living-recommender`; Python em `pipelines/`, modelos em `analytics/dbt/`, testes em `tests/`, dados privados em `.data/`, docs em `.docs/`. Origem externa somente leitura. Arquivos novos são criados nos caminhos indicados. `[P]` indica trabalho independente, não autorização para agentes ou builds concorrentes. Não editar os dois arquivos travados da 013 nem contratos anteriores.

## Phase 1: Setup — referência e insumos

**Objetivo**: fixar baselines privados de novembro, agosto e outras fontes antes de mudar regras.

### Implementation

- [x] T001 Registrar inventário/hashes de origem, registro, raw, lake e catálogo em `.data/reprocess/idealista/baseline-013/`; conferir contagens atuais, espaço para cópia privada e clientes fechados.
- [x] T002 Congelar resultados semânticos de agosto/2025 e critérios não Idealista usando `pipelines/collectors/idealista/prepare.py` e tabelas atuais, em `.data/reprocess/idealista/baseline-013/`; não promover agosto.

### Testes da Fase

- [x] T003 Verificar coleta dos cinco casos e travas via `tests/contracts/test_idealista_reprocess_contract.py` e `contract-tests.lock`; registrar resultado da área existente antes de integrar.

**Critério de Conclusão**: baselines identificados e imutáveis, referência histórica reproduzível e dados reais ainda preservados; cinco contratos existentes, vermelhos pelo stub e travados.

**Registro da Fase**:

- Status: Concluída
- Feito: Baselines: 3.062 arquivos locais, 381 de origem e agosto 17.472/16.117 congelados.
- Contrato: pytest área: 57 passed; contratos: 5 vermelhos esperados; trava íntegra.
- Testes executados: pytest área: 57 passed; contratos: 5 vermelhos esperados; trava íntegra.
- Pendências: nenhuma

## Phase 2: US1 — captura registrada e território auditável (P1)

**Objetivo**: importar só a execução nova e preparar território comprovado sem quebrar o legado.

### Contrato da Fase

`test_us1_receipts_select_new_files_preserve_empty_and_limited_and_unchanged` e `test_us1_inconsistent_receipt_is_rejected_before_committing_raw`.

Comando: `uv run --locked python -m pytest tests/contracts/test_idealista_reprocess_contract.py -q -k us1 --basetemp .data/tmp/013-us1`.

### Implementation

- [x] T004 [US1] Implementar `pipelines/collectors/idealista/capture.py` conforme `logic/reprocessamento.md` §1: seleção, contagens, exclusões e cópias privadas → contratos: ambos US1.
- [x] T005 [US1] Estender `pipelines/collectors/idealista/snapshot.py` para manifest/fingerprint v2 e leitura v1, registro imutável e unchanged composto → contrato: `test_us1_receipts_select_new_files_preserve_empty_and_limited_and_unchanged`.
- [x] T006 [US1] Integrar `--collection-record` e proteção contra backup em `pipelines/cli/import_idealista_snapshot.py`, seguindo `contracts/cli.md` → contratos: ambos US1.
- [x] T007 [US1] Verificar cinco nomes problemáticos e criar aliases contextualizados em `analytics/dbt/seeds/idealista_municipality_aliases.csv`; integrar só no formato novo em `pipelines/collectors/idealista/territory.py`. Não inventar código de Luz.
- [x] T008 [US1] Acrescentar auditoria por campo e pin de run em `pipelines/collectors/idealista/prepare.py`; preservar declarado, conflito/deduplicação e regra legada; seguir `data-model.md`.
- [x] T009 [US1] Criar `analytics/dbt/models/idealista/idealista_territory_resolution.sql`, declarar colunas/relações/estados em `analytics/dbt/models/idealista/schema.yml` e promover auditoria em `pipelines/cli/build_idealista.py`.

### Testes da Fase

- [x] T010 [US1] Acrescentar casos em `tests/unit/test_idealista_capture.py`: traversal/symlink, extra desconhecido, recibo alterado, item pendente, vazio ilegítimo, mesmo conteúdo/registro diferente e erro antes de raw parcial.
- [x] T011 [US1] Acrescentar regressões de homônimos/aliases/contexto/território inválido em `tests/unit/test_idealista_territory_013.py` e verificação histórica contra T002 em `tests/integration/test_idealista_capture_013.py`.
- [x] T012 [US1] Criar `analytics/dbt/tests/idealista_resolution_accepted_codes.sql` e complementar integração em `tests/integration/test_idealista_build.py`: chave da auditoria, relações e candidato não contado como resolvido.

**Critério de Conclusão**: comando US1 → 2/2 verdes e trava íntegra; formatos v1/v2, território e auditoria passam com fixtures; agosto mantém significado. Nenhum dado real foi substituído nesta fase.

**Registro da Fase**:

- Status: Concluída
- Feito: US1 concluída: recibos v2, auditoria e aliases; agosto 16.117 linhas com colunas antigas idênticas.
- Contrato: US1 2/2; área 25 passed; integração auditoria 6 passed após corrigir organização do teste adicional; ruff e trava íntegros.
- Testes executados: US1 2/2; área 25 passed; integração auditoria 6 passed após corrigir organização do teste adicional; ruff e trava íntegros.
- Pendências: nenhuma

## Phase 3: US2 — reconstrução até Gold e catálogo (P1)

**Objetivo**: reconstruir todas as saídas dependentes em conjunto recuperável, preservando as outras fontes.

### Contrato da Fase

`test_us2_reprocess_commits_coherent_outputs_catalog_and_preserves_neighbors` e `test_us2_catalog_failure_preserves_the_entire_previous_set`.

Comando: `uv run --locked python -m pytest tests/contracts/test_idealista_reprocess_contract.py -q -k us2 --basetemp .data/tmp/013-us2`.

### Implementation

- [x] T013 [US2] Implementar candidato, allowlist, journal, lock e rollback arquivo/diretório em `pipelines/collectors/idealista/reprocess.py`, conforme `logic/reprocessamento.md` §3 → contratos: ambos US2.
- [x] T014 [US2] Integrar builders reais e origem fixada em `pipelines/collectors/idealista/reprocess.py`, `pipelines/cli/build_idealista.py` e `pipelines/cli/build_gold.py`; isolar target/log dbt Gold e preservar APIs anteriores → contrato: `test_us2_reprocess_commits_coherent_outputs_catalog_and_preserves_neighbors`.
- [x] T015 [US2] Acrescentar `view_lake_root` opcional em `pipelines/modeldocs/catalog.py`, validando metadados do candidato e paths finais; manter API 010 → contrato: `test_us2_reprocess_commits_coherent_outputs_catalog_and_preserves_neighbors`.
- [x] T016 [US2] Criar `pipelines/cli/reprocess_idealista.py`, com run pin, journal, recuperação explícita e diagnóstico sanitizado conforme `contracts/cli.md` → contratos: ambos US2.
- [x] T017 [US2] Adaptar `pipelines/gold/prepare.py` e `pipelines/gold/areas.py` para região efetiva validada com fallback legado; reconstruir dez tabelas e catálogo sem mudar IQR, n, normalização de próprios ou herança.
- [x] T018 [US2] Implementar reconciliação e comparativo agregado em `pipelines/collectors/idealista/report.py`, incluindo origem da resolução, completude, preços elegíveis, cobertura própria/herdada e diferença entre capturas; preservar relatório 007.
- [x] T019 [US2] Validar hashes das outras fontes e igualdade semântica dos critérios não dependentes antes de promover, em `pipelines/collectors/idealista/reprocess.py`; falha bloqueia o conjunto → contratos: ambos US2.
- [x] T043 [US2] Ad-hoc descoberta em T013: extrair guard, journal durável e operações confinadas em `pipelines/collectors/idealista/transaction.py`, sem importar funções privadas de outro domínio → contratos: ambos US2.

### Testes da Fase

- [x] T020 [US2] Criar `tests/integration/test_idealista_reprocess.py`: builders reais com fixture, consulta após excluir candidato, falha durante promoção/catalog aberto, rollback, reentrada/lock e recuperação de journal interrompido.
- [x] T021 [US2] Complementar `tests/unit/test_gold_areas.py` e `tests/integration/test_gold_build.py` com próprio após nova captura, insuficiência por variante, região recuperada, normalização e invariância dos outros critérios.
- [x] T022 [US2] Criar `tests/unit/test_idealista_reprocess_report.py`: totais reconciliados, censura de amostra, ausências e limitação explícitas, sem anúncios/títulos nem alegação de evolução de mercado.

**Critério de Conclusão**: comando US2 → 2/2 verdes e trava íntegra; integração real offline e regressões 005/007/010/011/012 verdes, rollback recuperável e consulta final funcional. O uso de colaboradores nos contratos não substitui T020.

**Registro da Fase**:

- Status: Concluída
- Feito: Reconstrução coordenada e catálogo em duas passagens; journal/lock, rollback e recuperação implementados.
- Contrato: US2 2/2; integração real e áreas 26 passed; recuperação reforçada 2 passed; região/relatório 11 passed; ruff/trava íntegros.
- Testes executados: US2 2/2; integração real e áreas 26 passed; recuperação reforçada 2 passed; região/relatório 11 passed; ruff/trava íntegros.
- Pendências: nenhuma

## Phase 4: US3 — recuperação local por evidência (P2)

**Objetivo**: recuperar localização comprovada e registrar aproximações ambíguas sem alimentar indicadores.

### Implementation

- [x] T023 [US3] Implementar proposta local contextual por nomes/aliases e similaridade em `pipelines/collectors/idealista/territory.py`, seguindo `logic/reprocessamento.md` §2; escore não aprova código.
- [x] T024 [US3] Integrar decisões validadas, referência de evidência e campos de região efetiva em `pipelines/collectors/idealista/prepare.py`; candidatos privados separados, raw intacto.
- [x] T025 [US3] Acrescentar antes/depois por método e motivo em `pipelines/collectors/idealista/report.py`, sem prometer resolver todas as ausências.

### Testes da Fase

- [x] T026 [US3] Criar `tests/unit/test_idealista_local_recovery.py`: candidato único sem prova, homônimo, região da fonte versus NUTS, conflito, alias comprovado e ausência que continua legítima.

**Critério de Conclusão**: testes locais adicionais verdes; somente atribuições únicas e validadas mudam valores efetivos e o relatório concilia recuperações e candidatos. Os quatro contratos P1 continuam verdes e imutáveis.

**Registro da Fase**:

- Status: Concluída
- Feito: Recuperação local validada; 159 equivalências explícitas, similaridade só gera candidatos e ausência de região é recuperada com prova.
- Contrato: 41 testes verdes; 3 regressões locais adicionais verdes; agosto mantém todas as colunas antigas; ruff/trava íntegros.
- Testes executados: 41 testes verdes; 3 regressões locais adicionais verdes; agosto mantém todas as colunas antigas; ruff/trava íntegros.
- Pendências: nenhuma

## Phase 5: US4 — piloto externo controlado (P3)

**Objetivo**: avaliar amostra externa sem executar rede ou gasto antes dos gates, mantendo resultados auditáveis.

### Contrato da Fase

`test_us4_no_budget_blocks_provider_before_any_call`.

Comando: `uv run --locked python -m pytest tests/contracts/test_idealista_reprocess_contract.py -q -k us4 --basetemp .data/tmp/013-us4`.

### Implementation

- [x] T027 [US4] Criar política disabled/no_budget em `config/idealista_enrichment.yml` e cadastrar fonte/método/licença/responsável em `config/sources.yml`; adaptar validação de catálogo em `pipelines/collectors/_shared/catalog.py` sem reordenar fontes existentes → contrato: `test_us4_no_budget_blocks_provider_before_any_call`.
- [x] T028 [US4] Implementar gates, amostra selada, limites cumulativos, cache e journal em `pipelines/collectors/idealista/enrichment.py`, conforme `logic/piloto.md` → contrato: `test_us4_no_budget_blocks_provider_before_any_call`.
- [x] T029 [US4] Criar adaptador HTTP injetável `pipelines/collectors/idealista/opencage.py`: consultas mínimas, filtros, alternativas, rate/backoff e erros sanitizados; sem fallback ou exposição da chave.
- [x] T030 [US4] Implementar validação de incerteza/CAOP/revisão e pacote de decisões aceitas em `pipelines/collectors/idealista/enrichment.py`; integrar consumo offline ao `pipelines/collectors/idealista/reprocess.py`.
- [x] T031 [US4] Criar `pipelines/cli/enrich_idealista.py`, preparação offline por padrão e execução sujeita a gates, conforme `contracts/cli.md`.

### Testes da Fase

- [x] T032 [US4] Criar `tests/unit/test_idealista_enrichment.py`: segredo em erro do provedor, custos/requests/retries, cache/reentrada, sem retorno versus falha, múltiplas alternativas e incerteza cruzando freguesia. Usar respostas sintéticas e geometrias sintéticas, sem rede.
- [x] T033 [US4] Criar `tests/integration/test_idealista_pilot.py`: CLI sem orçamento não faz HTTP, manifest de resposta sanitizado, pacote preso ao snapshot e consumo offline; gates de licença do adaptador OpenCage não são aplicados ao Google.

- [x] T044 [US4] Adaptar piloto para Google Geocoding, chave do fluxo existente, cache/raw/manifest por provedor e validação territorial; decisão do autor durante a execução.
- [x] T045 [US4] Remover exclusões/gates internos de Google em AGENTS, constitution, ADRs, catálogo, docs e memória; preservar limites gerais de custo, segredos e precisão.
- [x] T046 [US4] Validar adaptador e fluxo Google offline, contratos imutáveis, regressões, documentação gerada e suíte completa.
- [x] T047 [US4] Ad-hoc durante T038: aceitar o teto de US$ 1 explicitamente aprovado pelo autor, com estimativa conservadora por tentativa, reserva cumulativa antes de HTTP/retry e regressão de limite e reentrada; não presumir custo faturado zero.
- [x] T048 [US4] Ad-hoc durante T039: evitar varredura completa do lake por resposta na exportação privada; usar caminho confinado e manter comparação imutável dos bytes. Retomada pelo cache manteve 100 consultas/104 tentativas totais e verificou 100 hashes/manifest; 32 testes focados passaram após a correção.
- [x] T049 [US4] Decisão do autor após avaliar o piloto: encerrar novas consultas externas pelo baixo ganho, preservar as quatro correspondências já validadas e aceitar as 2.498 ausências de freguesia explícitas. Política disabled/no_budget/teto vazio; README, relatórios, SDD, runbook e memória sincronizados. Prova de zero chamadas e 15 caminhos promovidos inalterados; 15 testes focados e trava 013 íntegra.

**Critério de Conclusão**: comando US4 → 1/1 verde e trava íntegra; avaliações offline e gates funcionam. O aceite real desta story depende também de T038/T039, não apenas do código ou dos mocks.

**Registro da Fase**:

- Status: Concluída — implementação, piloto real, revisão independente e incorporação local validados.
- Feito: Google aprovado pelo autor, teto único US$ 1 e habilitação Geocoding cv2000-0 autorizados. Após quatro recusas preservadas e propagação, 100 consultas válidas: 84 ambíguas, 15 candidatas sem aceite e uma união territorial validada por metadados independentes INE 2025/CAOP, relativa a quatro anúncios. Recuperações mantiveram total 104/120 tentativas e reserva US$ 0,832; custo faturado não foi inventado. As quatro decisões foram incorporadas por rebuild coordenado completed. Exportação privada deixou de varrer todo o lake por resposta e retomou cache sem chamadas adicionais; 100 hashes/manifests verificados. Chaves e restrições preservadas.
- Contrato: cinco contratos verdes na suíte completa e nos testes focados; 13 travas íntegras, sem edição/retrava.
- Testes executados: `uv run --locked python -m pytest -q --tb=short --basetemp .data/tmp/013-google-paid-full` → 909 passed, 12 avisos conhecidos do pandas, 1020,70 s. Após a otimização final de I/O, `uv run --locked python -m pytest tests/unit/test_google_enrichment.py tests/unit/test_idealista_enrichment.py tests/contracts/test_idealista_reprocess_contract.py -q --tb=short --basetemp .data/tmp/013-google-export-focused` → 32 passed, 8,40 s. `uv run --locked ruff check pipelines tests`, `uv run --locked python -m pipelines.cli.model_docs --check` e travas aprovados. CLI real concluiu pelo mesmo ledger após interrupção controlada da exportação lenta, sem repetir rede; manifest Google com 100 hashes conferido. Relatórios principal e do piloto atualizados somente com agregados.
- Pendências: nenhuma funcional nesta story. Custo faturado permanece desconhecido e explicitamente separado da estimativa, sem criar novo gate de licença/conta Google. Precisão de endereço de imóvel e acurácia populacional não foram demonstradas; apenas o território explicitamente nomeado foi aceito. Configuração versionável disabled e autorização limitada a este piloto.
- Decisão pós-piloto (T049): estratégia externa não adotada pelo autor; aceitar ausências de freguesia e encerrar novas consultas, preservando as quatro atribuições. Política ativa no_budget/teto vazio; evidências históricas mantidas, zero chamadas nesta etapa e 15 caminhos promovidos inalterados. `uv run --locked python -m pytest tests/unit/test_idealista_enrichment.py tests/contracts/test_idealista_reprocess_contract.py -q --tb=short --basetemp .data/tmp/013-enrichment-closed` → 15 passed em 4,75 s, contrato 5/5 e trava íntegra. Ruff/model_docs aprovados; nenhuma alteração de código, chave ou nuvem.

## Phase 6: Polish — evidência real e entrega

**Objetivo**: demonstrar a reconstrução real, avaliar o piloto quando habilitado e atualizar documentação sem inflar o aceite.

### Implementation

- [x] T034 Atualizar `.docs/fontes_de_dados.md` e `.docs/runbooks/coletas.md` com seleção, preservação, completude, enriquecimento/gates e custo; sincronizar metadados relevantes de `config/sources.yml`.
- [x] T035 Atualizar schemas/dicionário em `analytics/dbt/models/idealista/schema.yml`, `analytics/dbt/models/gold/schema.yml` e `.docs/modelo_de_dados.md`; incluir novos metadados na consulta e documentação do catálogo.
- [x] T036 Executar importação real novembro com recibos, repetir para unchanged, verificar raw e origem por hashes e reconstruir até Gold/catálogo via `pipelines/cli/reprocess_idealista.py`, conforme `quickstart.md`; guardar evidência em `.data/reprocess/idealista/`.
- [x] T037 Verificar agosto em raiz isolada, preservar outras fontes e exportar só agregados para `.docs/reports/idealista-2026-11-013.md` e arquivos agregados associados, com comparação de cobertura e limitação explícita.
- [x] T038 Preparar pacote concreto de piloto em `.data/enrichment/idealista/2026-11/`: amostra, consultas mínimas, precisão e limites; uso/armazenamento Google já confirmados pelo autor, sem novo gate; obter apenas o aceite financeiro que faltar antes de habilitar política. Aceite explícito recebido: até US$ 1 neste piloto; amostra selada e política privada sem autorização de recorrência.
- [x] T039 Executar piloto real apenas após T038; medir avaliação independente e custo, registrar resultados privados e relatório agregado `.docs/reports/idealista-piloto-013.md`; incorporar só decisões permitidas e validadas via nova reconstrução. Concluído: 100 respostas válidas/104 tentativas totais, reserva US$ 0,832, quatro decisões INE/CAOP incorporadas no rebuild completed 013-google-20261128T2155. Fatura e precisão de imóvel não demonstradas estão explicitamente ausentes.
- [x] T040 Atualizar seções afetadas de `README.md`, `.docs/runbooks/modelo_de_dados.md` e `.planning/memory/idealista-reprocessamento-013-planejamento.md` com evidência e limites da execução, sem marcar trabalho ainda pendente como concluído.

### Testes da Fase

- [x] T041 Executar os cinco contratos, integridade das travas 001–013, ruff geral, suíte completa e `model_docs --check`; ajustar `.github/workflows/python.yml` só se o cenário novo precisar de comando específico, sempre offline.
- [x] T042 Executar `quickstart.md` e verificar queries finais e recuperação; guardar resultados de builds reais e acesso ao catálogo após limpar candidato. CI remoto permanece gate de entrega posterior ao fluxo de Git autorizado.

**Critério de Conclusão**: cinco contratos verdes e todas as travas íntegras, verificações locais e dados reais conciliados, docs atualizadas e evidência do piloto distinguida. US4 não pode ficar concluída se T038/T039 estiverem pendentes. Falhas técnicas continuam bloqueando; captura limitada documentada não bloqueia por si só.

### Checklist de Release

- [x] Fase 1: baselines e referências preservados.
- [x] Fase 2: seleção, território e compatibilidade validados.
- [x] Fase 3: conjunto/catálogo e recuperação validados.
- [x] Fase 4: recuperação local e candidatos separados validados.
- [x] Fase 5: código/gates do piloto e evidência real da US4 concluídos.
- [x] Cinco contratos verdes, coleta confirma cinco casos e travas 001–013 íntegras.
- [x] Ruff/suíte completa/model_docs/dbt aplicáveis verdes; CI remoto aprovado quando a entrega Git for autorizada.
- [x] Snapshot novo real, agosto, hashes protegidos e igualdade dos critérios não dependentes conferidos.
- [x] Catálogo definitivo funciona e não referencia candidato removido.
- [x] Uso/armazenamento Google confirmados pelo autor; orçamento e ausência de dados individuais no Git conferidos.
- [x] `quickstart.md` executado e documentação atualizada; única alteração de nuvem foi habilitar Geocoding em cv2000-0 com autorização explícita, sem publicação.

**Registro da Fase**:

- Status: Concluída — reprocessamento/piloto reais, cobertura aceita e entrega Git/CI remoto verificados.
- Feito: importação real de 307 arquivos/23.062 únicos, repetição unchanged, rebuild 013-real-20261128T1731 completed, agosto idêntico nas colunas originais, outras fontes e critérios independentes preservados, catálogo definitivo consultado após remover candidato; relatório agregado e pacote privado do piloto preparados.
- Contrato: cinco contratos verdes na suíte completa; collect-only confirma cinco; SHA256 das 13 travas íntegros. Arquivos travados não foram alterados nem retravados.
- Testes executados: `uv run --locked python -m pytest -q --tb=short --basetemp .data/tmp/013-google-paid-full` → 909 passed em 1020,70 s; após a correção final de exportação, 32 testes focados passaram pelo comando registrado na Fase 5. Ruff/model_docs e 13 travas íntegros. Novo rebuild real com `--enrichment` terminou completed e validou todos os outputs/catálogo por coordenador; recuperação/rollback permanecem verificados em fixtures, sem injeção de falhas no lake real.
- Retomada concluída em 2026-11-28: 20.564 anúncios com freguesia (89,17%), 2.498 sem aceite, quatro associações externas rastreadas. A freguesia alvo tem quatro elegíveis e segue sem mediana própria. Reconfirmação por SHA256: 15 caminhos promovidos, 3.040 arquivos protegidos e 381 de origem. Contagens de 36 tabelas conferidas, views finais consultáveis após remoção do candidato. Relatórios principal/JSON/CSV e piloto atualizados. Prova privada 013-google-final-proof.json.
- Pendências de implementação: nenhuma. Entrega autorizada na PR 16; quality e secrets aprovados no run 46434103780, SHA 80fe705dd026a141eec5d19e8eb7a7ca91b4f12e: 907 testes/3 skips esperados, Ruff, model_docs e builds offline até Gold aprovados. Custo efetivamente faturado permanece desconhecido, explicitamente separado da estimativa histórica. Política disabled/no_budget/teto vazio, sem novas consultas ou recorrência.
- Decisão posterior: enriquecimento externo encerrado pelo autor por benefício insuficiente; 20.564 anúncios com freguesia e 2.498 ausentes explicitamente aceitos. Quatro decisões históricas preservadas, sem reconstrução desnecessária. Configuração disabled/no_budget/teto vazio e gate real com provedor sentinela confirmou zero chamadas; 15 hashes de caminhos promovidos coincidem com o journal completed. Documentação e memória atualizadas; prova privada 013-enrichment-closure-proof.json. Verificação proporcional: 15 testes, Ruff/model_docs e trava 013 aprovados; a suíte de 909 testes anterior permanece como evidência histórica.

## Dependencies & Execution Order

Fase 1 → US1 → US2 → US3 → US4 → Polish. US2 pode ser validada com snapshot fixado sem esperar enriquecimento; novos aceitos geram outra execução coordenada. Trabalho offline das US1/US2/US3 não depende de credencial externa. Não executar builders concorrentes na raiz compartilhada. A falta de gates do piloto impede concluir US4, sem apagar a evidência P1 já obtida.

## Requirement Traceability

| Requisito | Tasks |
| --- | --- |
| FR-001 | T004, T006, T010, T036 |
| FR-002 | T001, T004, T005, T010, T036 |
| FR-003 | T004, T010, T018, T037 |
| FR-004 | T005, T014, T036 |
| FR-005 | T007, T008, T011 |
| FR-006 | T007, T008, T017, T024 |
| FR-007 | T007, T008, T011, T012 |
| FR-008 | T023, T024, T026 |
| FR-009 | T008, T009, T024, T025 |
| FR-010 | T008, T011, T018 |
| FR-011 | T013, T014, T016, T036 |
| FR-012 | T017, T021, T022 |
| FR-013 | T017, T021, T037 |
| FR-014 | T015, T017, T018, T035 |
| FR-015 | T001, T019, T020, T037 |
| FR-016 | T013, T016, T019, T020 |
| FR-017 | T002, T011, T037 |
| FR-018 | T018, T022, T025, T037 |
| FR-019 | T018, T022, T037 |
| FR-020 | T027, T028, T038 |
| FR-021 | T027, T028, T029, T032 |
| FR-022 | T030, T032, T039 |
| FR-023 | T028, T030, T039 |
| FR-024 | T030, T033, T039 |
| FR-025 | T036, T037, T039, T042 |
| FR-026 | T034, T035, T037, T039, T040 |
| SC-001 | T004, T010, T036 |
| SC-002 | T007, T008, T012, T024, T030 |
| SC-003 | T014, T015, T017, T036, T042 |
| SC-004 | T017, T021, T037 |
| SC-005 | T002, T019, T037 |
| SC-006 | T005, T013, T020, T036 |
| SC-007 | T018, T025, T037 |
| SC-008 | T028, T032, T038, T039 |
| SC-009 | T036, T039, T040, T042 |

## Implementation Strategy

MVP: US1 entrega captura e diagnóstico; US2 entrega os resultados finais locais. US3 melhora resolução sem rede; US4 mede o serviço e mantém limites explícitos. Só `sdd-execute` registra fases, progresso e evidência de implementação. Git/PR dependem de autorização própria; nada neste plano autoriza commit, push ou publicação.

## Phase 7: Convergence

- [x] T050 Corrigir C-002 (origem: T041, SC-003, Constitution Quality Gate 3): preparar na fixture standalone do CI o diretório de saída de `idealista_territory_resolution`; reproduzir a sequência seed + dbt da workflow em raiz isolada e validar todos os modelos/testes Idealista, sem remover ou ignorar a auditoria territorial.

**Registro da Fase**
- Status: Concluída e aprovada no CI remoto.
- Evidência: run remoto 46432034615 aprovou Ruff, 906 testes Python (3 skips esperados: um caso Windows e dois dependentes da dimensão CAOP privada ausente no CI) e documentação; falhou no dbt standalone porque o diretório do novo Parquet não foi criado pela fixture. Scan de segredos aprovado.
- Feito: a fixture cria o diretório de exportação da auditoria; regressão executa seed e build dbt standalone, exige 20 decisões e nenhum resultado ignorado/falho. Nenhum código de produção ou contrato/helper alterado.
- Contrato: `uv run --locked python -m pytest tests/integration/test_idealista_build.py tests/contracts/test_idealista_reprocess_contract.py -q --tb=short --basetemp .data/tmp/013-ci-fixture-fix` → 12 passed em 38,15 s, incluindo 5/5 contratos; `check-contract-tests.ps1 -Slug 013-idealista-reprocessamento-territorial` → trava íntegra. Ruff geral aprovado.
- Testes executados: sequência CLI seed + dbt da workflow em `.data/ci-idealista-013-fix-v2`, target/log isolados, com 36/36 resultados aprovados. Antes da correção, mesma falha remota reproduzida em `.data/ci-idealista-013-fix`; não reutilizar run fixture imutável. Prova privada `013-ci-fixture-dbt.log`.
- Gate remoto: [run 46434103780](https://github.com/johnosd/living-recommender/actions/runs/46434103780), SHA `80fe705dd026a141eec5d19e8eb7a7ca91b4f12e`, quality/secrets aprovados; 907 testes/3 skips esperados e todos os builds até Gold. Idealista standalone: PASS=36, ERROR=0, SKIP=0. Pendências de implementação: nenhuma.
