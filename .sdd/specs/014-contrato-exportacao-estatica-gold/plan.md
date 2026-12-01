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

<!-- Sobrescrita a cada checkpoint pelo sdd-execute. Vazia na criação. -->

| Área | Estado |
| --- | --- |

## Riscos e Decisões

<!-- IDs estáveis; resolvidos ficam na tabela com prefixo Resolvido na mitigação. -->

| ID | Risco/Decisão | Impacto | Mitigação/Encaminhamento |
| --- | --- | --- | --- |
| R-001 | Mesmo catálogo não identifica todo o conteúdo | pacote errado/unchanged falso | D2/D3; hashes completos + mutação de clima no contrato |
| R-002 | Arrow null confundido com NaN/Inf ou arredondamento | dados fabricados/perda de precisão | D4; Arrow validity bitmap; testes adversariais T012 |
| R-003 | n próprio aplicado à herança ou €/m² com origem errada | exclusão/falsa precisão | D5; fonte por medida/território, T009/T012 |
| R-004 | dbt test sobre views externas/adaptação local | falso gate ou escrita no lake | DB isolado e seleção não vazia, T007/T010/T012; nunca substituir por build |
| R-005 | Interrupção/corrida/replace Windows | seleção incerta | lock+journal+recovery; T014–T017, subprocessos em ambas plataformas |
| R-006 | Reparse/hardlink/path ou metadado privado | sobrescrita/vazamento | confinamento/allowlist/recusa pré-escrita; T005/T012/T016 |
| R-007 | Segunda Gold histórica completa não encontrada | prova enganosa de produção | A real + B fixture identificado, ambas seleções em sandbox; T018; sem nova coleta/rebuild real |
| R-008 | Crescimento de arquivos/versões locais | espaço e leitura municipal | partições e medidas, preflight de disco; nunca GC automático |

## Execution Notes

<!--
  Tabela append-only, mantida pelo sdd-execute. Quando passar de ~40 linhas,
  arquivar as mais antigas (exceto as ~10 mais recentes) em history.md,
  substituindo por uma linha de resumo consolidado aqui.
-->

| Data | Fase/Story | Resumo | Pendência Principal |
| --- | --- | --- | --- |

**PRÓXIMO**: —

## Arquivos Principais

<!-- Sobrescrita a cada checkpoint — foco da etapa atual, não a árvore inteira. -->

- (nenhum ainda)

## Cuidados para Retomada

<!-- Armadilhas operacionais específicas desta feature, anexadas conforme descobertas. -->

- (nenhum ainda)

