# Implementation Plan: Contrato e exportação estática da Gold

**Slug**: `014-contrato-exportacao-estatica-gold` | **Date**: 2026-12-01 | **Spec**: `spec.md`

## Summary

Exportar a Gold aceita em pacotes JSON estáticos íntegros e imutáveis, com JSON Schema offline, acesso municipal nacional e partições de freguesias por município. Capturar fontes em cópia privada, testar Gold sem reconstruí-la, reconciliar conteúdo completo, identificar pacote por SHA256 e oferecer seleção local explícita/recuperável. Sem ranker, mapas, Wikipedia, nuvem, coleta ou novas chamadas externas.

## Technical Context

**Language/Version**: Python >=3.12,<3.13; ambiente uv locked. Nenhum runtime JavaScript criado.

**Primary Dependencies**: instaladas/locked: pyarrow24.0.0 para leitura preservando null bitmap, DuckDB2.0.0 para views temporárias, dbt-core1.12.6 + dbt-duckdb1.11.1 para testes existentes sobre snapshot, jsonschema4.26.0 (já transitiva; tornar direta T001). stdlib json/hashlib/os/pathlib para serialização e arquivos; sem dependência nova de serviço. Pandas permanece no produtor/test fixtures, sem fillna na serialização.

**Storage**: entradas Parquet em root/lake; recibos/snapshot/journals privados em root/.exports; pacotes root/published/v<sha256>; current.json local; nenhum banco/arquivo de consulta vigente alterado.

**Testing**: pytest9.2.0, Ruff0.17.3, contratos dedicados e integração com snapshot/dbt; testes sem rede. Contratos antigos 011/012/013 intactos.

**Target Platform**: CLI local Windows (checkout J:) e Linux CI; filesystem local, mesmo volume para commit. Sem alegar garantias POSIX como prova Windows ou suporte a filesystem remoto.

**Performance Goals**: leitura municipal sem partições de freguesia; processar tabela/partição por vez. Medir bytes/tempo/pico quando disponível, sem SLA novo. ADR-002 menciona ~5MB por carga como gatilho de revisão futura; relatar caso exceda, sem introduzir API nessa feature. Não impor limite arbitrário que impeça exportação honesta.

**Constraints**: somente agregados/território público, nenhuma credencial/anúncio/coord de imóvel/path privado; sem reconstrução da Gold atual; pesos/faixas e normalização copiados; preservar herança e ausências; enriquecimento encerrado; Google permitido sem reabertura. Gasto adicional de serviços US$0/mês; disco local é o recurso utilizado, medido no inventário, sem nova cobrança contratada.

**Scale/Scope**: inspeção real 2026-12-01, main 018d8a5: dez Gold, catálogo0abf4af0ca55, carimbo2026-11-29T00:55:06Z; 308 municípios/3259 freguesias; 20328/215094 indicadores, 7392 meses, 1848/19554/168/42 aluguéis, 62/77/78 catálogo/normalização/qualidade. Números de referência, não constantes de validação. Current ausente.

**Síntese da exploração**: módulos produtores pipelines/gold já definem regras e metadados; build_gold usa candidato/dbt e remove artefatos ao promover. Não existe exporter/published implementado. Reutilizar seed Gold e semântica dos contratos anteriores, não alterar produtor. transaction.py de Idealista inspira locking/replace mas contém paths/erros específicos e não deve virar framework. ADRs001–004 lidas: seguir DuckDB/dbt, estático/JSON Schema, proteção de chaves e atribuições; não consumir provedores.

## Decisões Invariantes

- D1: JSON Schema Draft2020-12 offline; contrato1.0.0 aceito exato; contrato/catálogo/dados são identidades distintas. Mapeamentos e envelopes em data-model.md.
- D2: captura de dez Gold + duas dimensões, com cópias reais/hash e testes dbt **test**, nunca run/build no lake real; fontes/regras alteradas exigem nova captura. Recibo privado não é atestado histórico sem vínculo.
- D3: validação/reconciliação completa precede aprovação; hash completo cobre arquivos, insumos e regras; tentativas operacionais não entram no pacote. Histórico aprovado preservado, equivalência unchanged, colisão fail.
- D4: manter todas as colunas/estados Gold e arrays semânticos; Arrow null distinto de NaN/Inf; sem arredondar/recalcular. Leitores e pacote usam allowlists declaradas.
- D5: herança vigente é conferida, não recalculada. N mínimo aplica à origem/medida; quartis/contagens próprias não viram herdados. Qualidade missing inclui destinatários herdados; Censos territorial_inheritance é outra semântica.
- D6: ativar/retornar exige intenção explícita e revalidação; journal + lock OS + único replace de current; recuperação por comparação before/after, sem escolher versão automaticamente. Sem delete/GC.
- D7: conteúdo municipal independente de freguesias nacionais; partições por DICO com mesma versão via manifest. Leitor fixa current uma única vez.
- D8: não alterar dados existentes, políticas/chaves/fontes ou acionar serviços; pacote real fora do Git. Prova real A e demonstração com B identificado em sandbox, distinguindo B sintético de produção.

## Constitution Check

Gate pré-design realizado após leitura da constitution1.0.1; pós-design contra esquemas/interfaces, algoritmos, cinco contratos e tasks. Sem emenda/violação necessária.

| Princípio real | Pré-Design | Pós-Design | Evidência no design |
| --- | --- | --- | --- |
| I. Nenhum segredo fora do cofre | PASS | PASS | allowlist, schema offline, sanitização; T005/T012/T018; sem ler env |
| II. Núcleo estático e sem chave | PASS | PASS | JSON+manifest; leitor sem lake; T002–T006 |
| III. Dados honestos e rastreáveis | PASS | PASS | sem imputação/revisão; n na origem por medida, referências/qualidade; T007–T012 |
| IV. Coleta responsável e licenciada | PASS | PASS | sem coleta/enriquecimento; atribuições/metadados preservados, Google permitido |
| V. Bruto imutável e publicação atômica | PASS | PASS | dbt test snapshot+qualidade antes da seleção; unchanged; journal/lock/replace; T007/T014–T018 |
| VI. Privacidade por padrão | PASS | PASS | só agregados, sem preferências/servidor/dados individuais; T005/T012/T018 |
| VII. Custo como requisito | PASS | PASS | nenhum recurso pago criado, serviços US$0/mês; bytes locais medidos T018 |
| Quality gates aplicáveis | PASS | PASS | Ruff/pytest/docs, dbt existente em isolamento, CI+segredos se entrega autorizada; T019/T020 |
| Restrições/fora do MVP | PASS | PASS | sem ranker/API/UI/IaC; região AWS pendente não bloqueia artefato local |

## Project Structure

### Documentation (this feature)

```text
.sdd/specs/014-contrato-exportacao-estatica-gold/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/pacote-e-cli.md
  logic/exportacao.md
  logic/selecao-local.md
  quickstart.md
  tasks.md
  contract-tests.lock
  handoff.md
```

### Source Code (repository root)

```text
pipelines/
  gold/                         # existente: leitura das regras, sem alteração
  cli/build_gold.py             # existente: produtor, não invocar na Gold real
  collectors/idealista/transaction.py # existente: referência, guard na captura
  export/                       # novo: stubs já criados nesta etapa
    __init__.py
    package.py
    selection.py
tests/
  contracts/test_gold_static_export_contract.py # novo, travado
  fixtures/gold/
    ci_seed.py                  # existente, reutilizado sem editar
    export_static.py            # novo, travado
analytics/dbt/models/gold/       # existente: regra/tipos/testes, sem alteração
config/criteria.yml             # existente: pesos provisórios, sem alteração
pyproject.toml
uv.lock
.github/workflows/python.yml
```

**Structure Decision**: manter Python pipeline/CLI e convenções tests/{unit,integration,contracts,fixtures}; packages/contracts será criado em T002 conforme ADR, não existia na exploração. Novos arquivos **planejados, ainda não criados**: export/{inputs,serialization,validation,transaction}.py, cli/export_gold.py; packages/contracts/{gold-v1.schema.json,README.md,examples/gold-v1/}; testes complementares em tasks.md; docs runbook. Não criar apps/web, ranker, infraestrutura ou framework genérico.

## Complexity Tracking

Sem violações a justificar.

| Violação | Por que é necessária | Alternativa mais simples rejeitada porque |
| --- | --- | --- |

## Estratégia de Testes

Prioridade: unitário → contrato/integração → CLI ponta a ponta → manual real local. Não há UI/hardware. Mesmos gates da constitution aplicáveis; modelos dbt não são alterados. Para o pacote, build é capture/generate/validate. Não rodar dbt build geral nem rebuild no .data real.

```powershell
uv run --locked ruff check pipelines tests
uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-execute
uv run --locked python -m pipelines.cli.model_docs --check
uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-contract
.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold
uv run --locked python -m tests.fixtures.gold.export_proof --root .data --proof-root .data/014-proof-local-001 --run-id 014-real-proof-001 --evidence-kind real-local
```

### Testes de Contrato

Arquivos travados: tests/contracts/test_gold_static_export_contract.py (5 casos), tests/fixtures/gold/export_static.py (helper, zero casos). Helpers existentes seed/prepare_gold reutilizados. Stubs não travados: pipelines/export/{__init__,package,selection}.py. Nenhuma implementação funcional além de interfaces/erro entregue pelo plano.

| Teste (prefixo test_) | Origem | Fase | Vermelho confirmado |
| --- | --- | --- | --- |
| us1_contract_distinguishes_states_and_rejects_incompatible_documents | US1/AC1-3; FR-001,002,004,006,008,013 | US1 | NotImplementedError: 014: validate_document |
| us2_export_roundtrips_all_tables_and_reads_parishes_on_demand | US2/AC1,3; FR-003–009,011–015,023,024 | US2 | NotImplementedError: 014: capture_inputs |
| us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance | FR-008,010,012; SC-003 | US2 | NotImplementedError: 014: capture_inputs |
| us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs | FR-003,015–017; SC-005 | US2 | NotImplementedError: 014: capture_inputs |
| us3_selection_recovers_interruption_and_preserves_versions_on_reentry | US3/AC1–5; FR-018–022; Constitution V | US3 | NotImplementedError: 014: capture_inputs |

Comando vermelho executado: `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-plan-contract --tb=short` → **5 failed**, todos por NotImplementedError esperado; sem erro de import/sintaxe/fixture. Coleta `uv run --locked python -m pytest --collect-only -q tests/contracts/test_gold_static_export_contract.py` → **5 tests collected**. Script de trava só conta JS/TS: Python aparece unknown, hashes funcionam; contagem independente confirmada por pytest, sem parametrização/skip/only.

Suíte da área executada:
```powershell
uv run --locked python -m pytest -q tests/unit/test_gold_areas.py tests/unit/test_gold_catalog.py tests/unit/test_gold_climate.py tests/unit/test_gold_criteria.py tests/unit/test_gold_observations.py tests/unit/test_gold_parish.py tests/unit/test_gold_quality.py tests/contracts/test_gold_indicators_contract.py tests/contracts/test_gold_area_rent_contract.py tests/integration/test_gold_build.py --basetemp .pytest_tmp/014-plan-area
```
Resultado: **76 passed**, 109.64s. Ruff completo e model_docs --check passaram. Experimento adicional isolado (research R2): **129 testes dbt pass**, zero warn/error/skip, contra views de fixture existente, sem construir modelos nem tocar o lake vigente; telemetria desativada. O comando compatível não usa --no-store-failures (opção ausente nesta instalação); configuração false por ambiente/default. Suíte completa estará vermelha pelos novos contratos até execute; CI funcional não é alegado aqui. Testes complementares T006/T012/T013/T016/T017/T020 cobrem schema completo, roundtrip de todas as tabelas, falhas adversariais/subprocessos e CLI, sem expandir travas anteriores.

## Estado Atual

| Área | Estado |
| --- | --- |
| Execução | Fase 6 concluída em modo contínuo; T022–T024 e gate final aprovados, 38/38 checkboxes |
| Entrega | C-001/C-002 corrigidos; versão real nova aprovada após captura/reconciliação integral |
| Verificação | 969 testes completos passaram em 1110.12s (12 avisos); 18 regressões adicionais já incluídas na suíte, 5/5 contratos verdes, 14 travas íntegras, Ruff e model_docs aprovados; prova real 004 e CI sintético local passaram |
| Próximo | `/sdd-converge 014-contrato-exportacao-estatica-gold` |
| Entrega Git | Sem commit/push/PR; CI remoto/Linux e scan no SHA pendentes de entrega autorizada |

## Riscos e Decisões

<!-- IDs estáveis; resolvidos ficam na tabela com prefixo Resolvido na mitigação. -->

| ID | Risco/Decisão | Impacto | Mitigação/Encaminhamento |
| --- | --- | --- | --- |
| R-001 | Mesmo catálogo não identifica todo o conteúdo | pacote errado/unchanged falso | Resolvido: D2/D3; hashes completos + mutação de clima no contrato |
| R-002 | Arrow null confundido com NaN/Inf ou arredondamento | dados fabricados/perda de precisão | Resolvido: D4; Arrow validity bitmap; testes adversariais T012 |
| R-003 | n próprio aplicado à herança ou €/m² com origem errada | exclusão/falsa precisão | Resolvido: D5; fonte por medida/território, T009/T012 |
| R-004 | dbt test sobre views externas/adaptação local | falso gate ou escrita no lake | Resolvido: DB isolado e seleção não vazia, T007/T010/T012; nunca substituir por build |
| R-005 | Interrupção/corrida/replace Windows | seleção incerta | lock+journal+recovery; T014–T017, subprocessos em ambas plataformas |
| R-006 | Reparse/hardlink/path ou metadado privado | sobrescrita/vazamento | Resolvido: confinamento/allowlist/recusa pré-escrita; T005/T012/T016 |
| R-007 | Segunda Gold histórica completa não encontrada | prova enganosa de produção | Resolvido: A real + B fixture identificado, ambas seleções em sandbox; T018; sem nova coleta/rebuild real |
| R-008 | Crescimento de arquivos/versões locais | espaço e leitura municipal | partições e medidas, preflight de disco; nunca GC automático |
| R-009 | Exploração inicial classificou campos `_joined` como JSON em texto | perda ou falha ao exportar proveniência válida | Resolvido: T021 corrige schema/modelo; só levels/modes/options/reference_periods são parseados. Campos de proveniência consolidados permanecem strings exatas; evidência em pipelines/gold/criteria.py `_joined`. Sem mudança da spec/contratos. |
| R-010 | Validador novo exigia attribution não nulo, além do schema/aceite | bloqueava exportar metadado nulo já presente na Gold | Resolvido: inline em T018: fonte/período/licença continuam obrigatórios para valor; attribution nullable é preservado e explicitado na evidência, conforme FR-007/024. Pré-checagem real: 924 municípios-observações e 9777 freguesias-observações CAOP de linha reta com attribution null, sem ausência de fonte/período/licença. Não alterar/imputar Gold. |
| R-011 | Schema repetido em 268 mil linhas a cada leitura da prova real | várias passagens caras sem ganho de cobertura | Resolvido: inline em T018: cache limitado a 350 mil pares entidade/SHA256 de conteúdo atual para sucessos de schema. Sempre rehash/reler bytes e revalidar relações/amostras/qualidade; nunca cache de integridade/aprovação. Mutação de objeto/campo recebe outro hash e é testada. Medição inicial: 1000 linhas/0,524s. |
| R-012 | Plano assumiu DICOFRE de seis dígitos em vez do domínio CAOP já aprovado | primeira captura real recusou 18 códigos oficiais com sufixos alfanuméricos | Resolvido: inline em T018: schema/modelo seguem exatamente [0-9]{4}[0-9A-Z]{2} de pipelines/collectors/caop/schema.py e spec001 FR-013/US2. Preservar texto/zeros/sufixos, sem alterar Gold nem contratos. Tentativa 001 preservada como falha antes de gerar/ativar; repetir em run/raiz novos. |
| R-013 | JSON de demonstração com ensure_ascii=False falhava em pipe Windows cp1252 ao encontrar U+2212 | consumidor independente falhava sobre a Gold real | Resolvido: inline em T018: saídas operacionais CLI/exemplo usam escapes JSON Unicode reversíveis; arquivos do pacote continuam UTF-8 canônico. Teste força cp1252 com minus/chinês/acentos e verifica ambos consumidores; demo confere integridade de catálogo/normalização/qualidade consumidos. Engine/schema e rules_digest do pacote não mudaram. |
| R-014 | Regex de caminho Windows também capturava o final s:/ de uma URL https | rejeição de proveniência pública válida | Resolvido: inline em T020: exigir limite antes da letra de drive; teste aceita https público e rejeita drive privado. Fonte/período/licença vazios também são rejeitados no gate. Como o engine mudou, repetir prova real com run/raiz novos e preservar os pacotes anteriores; apenas o rules_digest/identidade muda nos dados atuais. |
| R-015 | Temporário fixo do journal sobrevivia a interrupção e bloqueava recovery | FileExistsError mesmo com current íntegro e estado inequívoco | Resolvido: T022 usa nome exclusivo por tentativa e preserva resíduos privados; journal definitivo/current continuam a fonte de verdade. Regressões com kill real durante escrita/replace de select/recover e reentrada passaram; sem apagar pacotes ou promover resíduos. |
| R-016 | Manifesto JSON não objeto causava AttributeError antes do schema | API/CLI sem diagnóstico público para lista/null/número/texto/bool | Resolvido: T023 verifica objeto antes de .get; schema_invalid sanitizado. Versão incompatível continua contract_version; manifesto do current inválido recebe current_invalid. API/leitores/validate/demo/activate e preservação do ponteiro testados. |

## Execution Notes

<!--
  Tabela append-only, mantida pelo sdd-execute. Quando passar de ~40 linhas,
  arquivar as mais antigas (exceto as ~10 mais recentes) em history.md,
  substituindo por uma linha de resumo consolidado aqui.
-->

| Data | Fase/Story | Resumo | Pendência Principal |
| --- | --- | --- | --- |
| 2026-12-01 | Fase 6/T022–T023 | C-001/C-002 corrigidos; baseline 5/5 contratos; 18 regressões novas verdes após reproduzir 17 falhas; Ruff passou. Temporário exclusivo por gravação e manifesto exige objeto; contratos intactos. | T024: suíte completa/prova real 004/CI sintético local em andamento |
| 2026-12-01 | Fase 5 | Prova real 003, reconciliação integral, preservação por hash, repetição/retorno e consumidor independente aprovados; runbook, exemplos, CI sintético e memória atualizados; `uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-execute`: 949 pass, 12 avisos de depreciação pandas no reprocessamento existente, 1223.25s. Verificação final da 014 com contrato+três unitários+três integrações em `.pytest_tmp/014-final-code`: 41 pass/204.52s, incluindo 5/5 contratos e regressões R-013/R-014. Duas regressões tardias foram adicionadas após a coleta da suíte completa e estão nesses 41 casos; não somar as contagens como testes distintos. Ruff e model_docs --check passaram; 14 travas íntegras. Prova real 003: pass, 129 dbt pass no snapshot; synthetic-ci local separado: pass | `/sdd-converge 014-contrato-exportacao-estatica-gold`; entrega Git/CI remoto dependem de autorização |
| 2026-12-01 | Fase 4 | Seleção/retorno explícitos, lock OS, journal e recuperação; concorrência e morte real de processo, junction/hardlink e replace Windows exercitados; Contrato US3 1/1 verde; 8 complementares passaram; Ruff e trava íntegros. Vermelho inicial ocorreu em select_version (capture já implementada), sem alterar contrato | Polish/T018–T020 e regressão completa |
| 2026-12-01 | Fase 3 | Captura por hash e dbt em cópia, exportação imutável, roundtrip integral, referências/qualidade e CLI offline; Contratos US2: 3/3 verdes; complementares: 16 pass + caso mensal/m² corrigido e aprovado isoladamente; Ruff passou e trava íntegra. Primeira tentativa do gate detectou seleção indireta dbt (corrigida); fixture m² ampliada para ter amostra própria válida | US3/T014–T017 |
| 2026-12-01 | Fase 2 | Schema offline, exemplos completos e leitor independente; leituras municipais/particionadas; proveniência _joined preservada (R-009/T021); pytest US1+unitários: 8 pass; contrato US1 1/1 verde; trava íntegra; Ruff e consumidor independente passaram (ajuste de lint em segunda passagem) | US2/T007–T013 |
| 2026-12-01 | Setup/T001 | Dependência jsonschema direta; só vínculos do projeto no lock alterados, mesmas 164 versões. Sync offline/inexact, imports e Ruff passaram; trava íntegra. Constitution/ADRs confirmadas. | Avançar para US1/T002 no modo pausado; nenhuma implementação funcional iniciada |
| 2026-12-01 | Fase 6/T024 | 969 testes completos passaram em 1110.12s (12 avisos); 18 regressões adicionais já incluídas na suíte, 5/5 contratos verdes, 14 travas íntegras, Ruff e model_docs aprovados; prova real 004 pass, 39183 arquivos intactos, CSV preservado; regras 96b3fd110503; CI sintético local pass. | sdd-converge; entrega remota condicionada à autorização |

**PRÓXIMO**: `/sdd-converge 014-contrato-exportacao-estatica-gold`; entrega remota ainda depende de autorização.

## Arquivos Principais

- `pipelines/export/transaction.py`
- `pipelines/export/validation.py`
- `tests/integration/test_gold_static_recovery_regressions.py`
- `tests/integration/test_gold_static_manifest_regressions.py`
- `.docs/evidencias/014-exportacao-gold-local.md`
- `.docs/runbooks/exportacao_gold.md`

## Cuidados para Retomada

<!-- Armadilhas operacionais específicas desta feature, anexadas conforme descobertas. -->

- O handoff descreve o checkout do planejamento (018d8a5); ao iniciar execute, main já estava limpo em 233d655 (commit `gold`). Revalidar estado vivo; não desfazer esse commit.
- VIRTUAL_ENV ainda aponta para checkout antigo C:; uv seleciona corretamente `.venv` deste projeto. Não usar --active nem alterar configuração global para silenciar o aviso.
- Setup usou `uv sync --locked --inexact --offline`: preserva pacotes extras do ambiente e evita downloads. Lock comparado antes/depois, sem alteração de versão; baseline privado em `.pytest_tmp/014-setup-versions.json`.


- Provas reais 001/002/003 e versões anteriores foram preservadas. A prova 003 usa rules_digest `e0d05166b917e4166f7a2132c1c1c0a8a09b9219f520b713cdb727ec5b02a1e7`; qualquer mudança no engine/schema/regras requer nova captura e nova evidência, não reaproveitar recibo antigo.

- Fechamento local: 949 testes completos verdes, mais 41 casos da 014 no código consolidado; não extrapolar esses resultados para execução Linux/CI remoto, queda física de energia, frontend/ranker ou nuvem. Current real permaneceu ausente; seleção/retorno foram provados somente no sandbox. Carga municipal/comum de 21029873 bytes supera a referência de ~5MB da ADR-002; medir/comprimir/otimizar o consumo futuro, sem inventar SLA neste escopo.

- Retomada da convergência: usar novos runs/raiz da prova 004 para o engine corrigido. Não reutilizar os recibos/provas 003 nem seus rules_digest. O temporário exclusivo é detalhe operacional e não entra no conteúdo/identidade do pacote; resíduos privados ficam preservados.

- Fechamento da retomada: usar prova 004/versão `v9f22145a5c893b8ca6b98bcbb821b0e076b905383c903c3a0bafc8c830136758` e rules `96b3fd110503e60087356336236df3443d4be86e25cb37ba193c54a4ed3e447e` como evidência do engine corrigido. Provas 002/003 são históricas íntegras, não substituem a nova. T022/T023 passaram na suíte completa; CSV T2 protegido no inventário da prova 004.


## Resultado Final

Convergida em 2026-12-01, após a execução corretiva da Phase 6 e nova auditoria sdd-converge. Escopo local concluído: **38/38 checkboxes**, sem novas tasks. Este resultado final prevalece sobre os próximos passos históricos das Execution Notes; os registros anteriores permanecem preservados.

### Implementação confirmada

- Contrato JSON Schema offline 1.0.0, exemplos sintéticos completos e consumidor independente; versões de contrato, catálogo e conteúdo são distintas.
- Captura identificada das dez Gold e duas dimensões, cópias privadas e testes dbt sobre as cópias. Geração determinística, reconciliação integral, inventário/hash, pacotes imutáveis e repetição unchanged.
- Leitura municipal nacional e de freguesias por DICO, sem exigir todas as freguesias na consulta municipal. Estados, unidades, precisão, normalização, qualidade, heranças e proveniência preservados.
- CLI local capture/generate/validate/demo/activate/rollback/recover/inspect; seleção explícita com lock de sistema operacional, journal, revalidação e um único replace do current. Sem coleta, enriquecimento, rebuild real ou publicação em nuvem.

### Rastreabilidade auditada

| Origem | Implementação e evidência confirmadas |
| --- | --- |
| FR-001/002/004/005/006/013; SC-001; D1/D4 | packages/contracts/gold-v1.schema.json, exemplos, validation.py e serialization.py; contrato US1, testes de schema/serialização e consumidor independente. Códigos oficiais textuais e estados mantidos. |
| FR-003/015/016/017; SC-002/005/008; D2/D3 | inputs.py/package.py: cópias, recibo vinculado a insumos/regras, dbt test não vazio, rehash, inventário integral, identidade por conteúdo, equivalência e colisão; contratos US2 e prova real 004. |
| FR-007/008/009/010/011/012; SC-002/003; D4/D5 | serialization.py/validation.py: todas as colunas Gold, origem e amostra por medida, qualidade reconciliada, clima e normalização sem recálculo; testes de origens distintas e reconciliação independente dos 12 insumos. |
| FR-014; SC-004; D7 | read_municipal/read_parishes, partições por DICO, teste removendo todas as partições durante leitura municipal e demos CLI/consumidor independente sobre A real 004. |
| FR-018/019/020/021/022/025; SC-001/006/008; D6 | CLI, selection.py e transaction.py; contrato US3, concorrência, interrupção real de processo, retorno A→B→A, reentrada e diagnósticos sanitizados. C-001/T022 e C-002/T023 confirmados pelas 18 regressões adicionais. |
| FR-023/024/026; SC-007/009; D8; Constitution I–VII | Harness export_proof.py, prova real 004 e sumário .docs/evidencias/014-exportacao-gold-local.md; 39.183 arquivos preexistentes preservados, CSV T2 incluído. Allowlist/paths seguros; sem chamada externa ou alteração de políticas/fontes. |

Leitura direcionada do código não encontrou lógica condicionada a ambiente de teste ou valores fixos das fixtures para satisfazer contratos. As contagens reais são evidência, não constantes do validador.

### Gates e prova real

- Nesta auditoria: comando `uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py tests/integration/test_gold_static_recovery_regressions.py tests/integration/test_gold_static_manifest_regressions.py --basetemp .pytest_tmp/014-converge-final --tb=short` → **23 passed em 123.69s**: cinco contratos congelados e 18 regressões C-001/C-002.
- Todas as **14 travas** foram verificadas novamente e estão íntegras; nenhum contrato/helper foi editado ou retravado.
- Gate completo da execução corretiva, confirmado no log privado: **969 passed em 1110.12s**, 12 avisos de depreciação pandas existentes. Inclui os cinco contratos e as 18 regressões; não somar as contagens. Ruff e model_docs --check já aprovados no mesmo código, sem alteração de fonte nesta auditoria.
- Prova real 004: pass, 129 testes dbt sobre snapshot, reconciliação de 100% das chaves/valores/nulls/metadados incluídos; 308 municípios e 3.259 freguesias. Geração repetida unchanged, A→B→A e rejeição de alvo inválido no sandbox. B é synthetic-demo, não segunda captura de produção.
- A: `v9f22145a5c893b8ca6b98bcbb821b0e076b905383c903c3a0bafc8c830136758`. Rules SHA256 `96b3fd110503e60087356336236df3443d4be86e25cb37ba193c54a4ed3e447e`, conferido novamente contra o engine atual. Os 12 insumos atuais conferem com o recibo da prova.
- Inventários before/after da prova: **zero arquivo preexistente alterado ou ausente dentre 39.183**; novos artefatos operacionais não são confundidos com os arquivos protegidos. CSV T2 atual confere com o inventário. Current real continua ausente.
- CI synthetic-ci reproduzido localmente no Windows com o mesmo engine: pass. Não substitui CI remoto/Linux.

### Desvios e decisões consolidados

R-009: somente levels/modes/options/reference_periods do catálogo são arrays JSON; campos _joined permanecem strings exatas. R-010: attribution nullable existente é preservada e explicitada, sem imputação; fonte/período/licença continuam exigidos para valores. R-011: cache limitado de sucesso de schema por conteúdo atual, sem cache de integridade ou aprovação. R-012: domínio oficial DICOFRE alfanumérico preservado. R-013: saídas operacionais ASCII com escapes Unicode para pipes Windows, mantendo arquivos UTF-8. R-014: URLs públicas não são confundidas com paths Windows. R-015/C-001: temporários exclusivos por tentativa, com resíduos privados preservados; a recuperação usa journal definitivo/current. R-016/C-002: raiz do manifesto deve ser objeto antes de acessar campos; erro público sanitizado e códigos específicos mantidos.

As provas 001/002/003 permanecem históricas; 004 é a evidência do engine corrigido. A mudança das regras altera a identidade do pacote, embora os 933 arquivos de dados tenham os mesmos bytes da prova 003.

### Limites e entrega

- **R-005 permanece aberto quanto à execução remota Linux**: os cenários locais Windows foram demonstrados; CI remoto/Linux e scan de segredos devem passar no SHA entregue quando houver entrega Git autorizada. Não executados nem declarados aprovados nesta convergência. Não há prova de queda física de energia ou filesystem remoto.
- **R-008 permanece como limite operacional de capacidade/consumo**: 933 arquivos de dados + manifest, 202.503.817 bytes; carga municipal/comum 21.029.873 bytes (20,06 MiB), acima da referência ~5 MB da ADR-002. Maior partição de freguesia: 3.624.167 bytes. Não há SLA novo nem remoção automática de histórico; dimensionamento/preflight e otimização do consumo ficam explícitos para a operação futura.
- Attribution nula preexistente e ausências territoriais aceitas continuam explícitas. Enriquecimento Idealista permanece disabled/no_budget; quatro associações anteriores preservadas.
- README conferido: já apresenta exportação estática local e links para runbook/contrato; **nenhuma nova alteração necessária nesta auditoria**.
- tasks.md preservado byte a byte: SHA256 `fbac4b9583c7d1c253947b283a756e9f75e439c6828e68661f5cad226f318cbd`. Spec alterada somente na linha Status; nenhuma fonte editada.
- Nenhum commit, push, PR, ativação do current real ou publicação realizado. Próximo passo de entrega: autorização para preparar a entrega Git e executar os gates remotos no SHA correspondente.
