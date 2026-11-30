# Implementation Plan: Idealista por concelho — revisão territorial e reprocessamento local

**Slug**: `013-idealista-reprocessamento-territorial` | **Date**: 2026-11-28 | **Spec**: `.sdd/specs/013-idealista-reprocessamento-territorial/spec.md`

## Summary

Importar a captura nova por recibos, corrigir correspondências comprovadas sem reinterpretar o legado e reconstruir Idealista → Gold → catálogo em candidato privado, com validação e recuperação do conjunto. Recuperação aproximada continua separada até validação. Um piloto externo Google Geocoding mede utilidade e precisão, desabilitado por padrão e sem gasto autorizado.

O planejamento entrega cinco contratos executáveis vermelhos e três stubs públicos; não entrega a implementação nem executa a importação/reconstrução reais. Nenhum serviço de geocodificação foi chamado.

## Technical Context

**Language/Version**: Python >=3.12,<3.13, execução por `uv run --locked`; PowerShell no Windows e Ubuntu no CI.

**Primary Dependencies**: lock atual: dbt-core 1.12.6, dbt-duckdb 1.11.1, DuckDB 2.0.0, GeoPandas 1.2.0, Shapely 2.2.0, httpx 0.28.1; pandas/PyArrow existentes. Nenhuma dependência nova planejada; similaridade usa `difflib`.

**Storage**: `.data/raw` e manifests imutáveis; lake Parquet Bronze/Silver/Gold; `.data/catalog.duckdb`; novos journals privados. Fonte externa `J:/IdealistaScraper/.data/municipios`, somente leitura. Nenhum S3 nesta feature.

**Testing**: pytest 9.2.0, fixtures offline existentes, ruff; builds dbt reais em diretórios temporários. CI em `.github/workflows/python.yml`. Não há frontend ou hardware a validar.

**Target Platform**: CLI local Windows, compatível com Linux/CI. Segredos do operador por ambiente/.env ignorado; adaptador sem logging de URL autenticada.

**Performance Goals**: sem SLA novo; lote inteiro deve caber no processamento local já usado. Piloto: um worker, 1 req/s, até 100 consultas distintas e 120 tentativas totais, incluindo retry; timeout 15 s e no máximo um retry por consulta.

**Constraints**: manter APIs e contratos 005/007/010/011/012; não mexer em outras fontes, metodologia de aluguel, scraper, publicação ou nuvem. Nenhuma chamada externa antes de gates explícitos. Cópias privadas, não hardlinks. Promoção com leitores fechados e journal recuperável, sem alegar atomicidade simultânea entre vários arquivos.

**Scale/Scope**: referência atual 307 arquivos/23.062 IDs únicos; backup separado com 74 arquivos; 332 itens no registro (306 completos/1 limitado/25 vazios). Histórico 324 arquivos. Resolvedor atual falha em 27 ocorrências/5 nomes; reconhece freguesia em 18.310. Números da inspeção, a revalidar na execução.

## Decisões Invariantes

- **D1 — Recibos definem o lote**: seleção por arquivos do registro e fingerprint composto v2; raw do registro separado. V1 continua compatível. Estado vazio/limitado é conservado; falha técnica bloqueia.
- **D2 — Evidência antes de território**: aliases atuais exclusivos e contextualizados. Similaridade só cria candidatos. Região da fonte não é NUTS. Códigos só entram nos agregados quando únicos e validados; raw e declarado não mudam.
- **D3 — Fonte fixada**: reconstrução usa source_run_id explícito e hashes de regras/CAOP/enriquecimento; unchanged não impede rebuild. Agosto é verificado em raiz separada e não promovido sobre novembro.
- **D4 — Conjunto coordenado**: usar builders reais em candidato confinado, validar preservação, promover só allowlist e catálogo; journal/backups e lock do SO permitem recuperação. Não chamar builds independentes na raiz vigente para declarar sucesso da 013.
- **D5 — Catálogo estável**: metadados calculados no candidato, views persistidas referem a raiz definitiva; preservar assinatura anterior com parâmetro opcional. Após promover, abrir o catálogo e testar consultas antes de limpar backups.
- **D6 — Metodologia preservada**: IQR, n mínimo e herança seguem 011/012. Atualizar dados e parâmetros naturalmente; não incluir herdados na normalização municipal. Critérios não dependentes têm igualdade semântica, tabelas não tocadas têm igualdade por hash.
- **D7 — Piloto Google**: Google Geocoding via httpx, reaproveitando a variável e a resolução de chave do processo Google existente. Uso e armazenamento confirmados pelo autor em 2026-11-28. OpenCage continua como adaptador alternativo; sem fallback automático.
- **D8 — Gates externos**: política inicial disabled/no_budget/max_cost vazio. Uso e armazenamento Google já confirmados pelo autor; não reabrir gate de licença/cache/persistência nem exigir trial OpenCage para Google. Amostra selada, precisão, limites de chamadas e aceite financeiro permanecem necessários. Usar GOOGLE_CV20_API_KEY do próprio projeto por ambiente/.env; não criar conta, comprar plano ou ler segredos do legado.
- **D9 — Precisão por campo**: avaliar bounds/alternativas/componentes contra a CAOP no CRS correto e revisão independente do piloto; tocar limite ou intersectar várias unidades impede a atribuição nesse nível. Confidence sozinho não comprova correção.
- **D10 — Entrega honesta**: P1 offline e piloto têm evidências e estados separados. Piloto pendente não vira concluído por teste simulado. Só agregados saem da área privada.
- **D11 — Decisão após o piloto**: autor encerrou o enriquecimento externo do Idealista por ganho insuficiente. Preservar quatro atribuições validadas; aceitar 2.498 ausências explícitas de freguesia (10,83%), com concelho validado. Política disabled/no_budget/teto vazio; nenhuma nova consulta ou fallback, sem mudar a permissão geral de usar Google. Rebuild vigente continua offline pelo pacote histórico aceito.

## Constitution Check

Pré-design: desenho avaliado antes dos artefatos. Pós-design: mesmas regras reavaliadas contra contratos, lógica e tarefas. Compatibilidade do desenho não atesta retroativamente o método usado na captura externa.

| Princípio | Pré-Design | Pós-Design | Notas |
| --- | --- | --- | --- |
| I. Nenhum segredo fora do cofre | PASS | PASS | Sem chave no plano/fixtures; T028/T032 sanitizam consultas/erros e segredo só do operador. |
| II. Núcleo estático e sem chave | PASS | PASS | Rede só no piloto CLI; consumo do enriquecimento no rebuild é offline; não há API do produto. |
| III. Dados honestos e rastreáveis | PASS | PASS | D1/D2/D6/D9; códigos validados, ausências motivadas, herança marcada, n mínimo preservado. |
| IV. Coleta responsável e licenciada | PASS no desenho | PASS com gates de execução | Sem coletar no Idealista; fonte Google Geocoding declarada e uso/armazenamento confirmados pelo autor; sem novo gate de persistência. Registro não comprova cumprimento histórico de termos; R-006 conserva essa distinção. |
| V. Bruto imutável e publicação atômica | PASS | PASS | Imutabilidade/unchanged; candidato, journal/rollback e exclusão de publicação. Não prometer troca simultânea entre arquivos. |
| VI. Privacidade por padrão | PASS | PASS | Dados mínimos enviados, enriquecimento privado, só agregados versionados; T032 verifica vazamentos. |
| VII. Custo como requisito | PASS | PASS com gate no_budget | Proposta de trial a custo adicional zero, sem recorrência ou AWS; nenhum teto preenchido/autoridade presumida. |

ADRs lidas: 001 (motor), 002 (arquitetura/coleta/território) e 003 (segredo do pipeline). ADR-004, mobilidade, não é alterada. Não há mudança arquitetural fundamental ou emenda de constitution neste plano. Uma incompatibilidade comprovada com termos não será dispensada como detalhe de execução.

## Project Structure

### Documentation (this feature)

```text
.sdd/specs/013-idealista-reprocessamento-territorial/
  spec.md  plan.md  tasks.md  research.md  data-model.md
  quickstart.md  handoff.md  contract-tests.lock
  contracts/cli.md
  logic/reprocessamento.md  logic/piloto.md
```

### Source Code (repository root)

```text
pipelines/collectors/idealista/
  snapshot.py  prepare.py  territory.py  normalize.py  report.py   # existentes
  capture.py  reprocess.py  enrichment.py                       # stubs entregues
  opencage.py                                                   # novo no execute
pipelines/cli/
  import_idealista_snapshot.py  build_idealista.py  build_gold.py  lake_catalog.py
  reprocess_idealista.py  enrich_idealista.py                     # novos no execute
pipelines/modeldocs/catalog.py
pipelines/gold/prepare.py  areas.py
analytics/dbt/models/idealista/                                  # modelos/schema atuais + resolução nova
analytics/dbt/models/gold/schema.yml
analytics/dbt/seeds/idealista_municipality_aliases.csv            # novo no execute
analytics/dbt/tests/                                             # testes de dados adicionais
config/sources.yml  idealista_enrichment.yml                     # política nova no execute
tests/contracts/test_idealista_reprocess_contract.py             # entregue/travado
tests/fixtures/idealista/reprocess.py                            # entregue/travado
tests/unit/test_idealista.py  test_idealista_report.py  test_gold_areas.py
tests/integration/test_idealista_import.py  test_idealista_build.py  test_gold_build.py
.docs/fontes_de_dados.md  modelo_de_dados.md  runbooks/coletas.md  reports/
.github/workflows/python.yml
```

**Structure Decision**: estender os módulos existentes e criar só três interfaces centrais e adaptador do piloto. Não generalizar um framework de orquestração. Stubs ficam ociosos até integração; contratos existentes não mudam. Arquivos indicados como novos serão criados nas tarefas, não se presume que já existam.

## Complexity Tracking

Sem violação a justificar. O journal adiciona recuperação local necessária ao conjunto, sem mudar layout global ou introduzir serviço. Limitações e gates de execução estão explicitados, não usados como exceção tácita.

## Estratégia de Testes

Prioridade: unitário → contrato/integração → execução local real → piloto real condicionado. Sem E2E de navegador ou hardware: a superfície é CLI/lake. Fixtures sintéticas e colaboradores públicos evitam rede nos testes. Os dois contratos de rebuild provam coordenação; não substituem testes dos builders reais e regressões estatísticas 011/012.

Comandos-base (raiz do repositório):

```powershell
uv run --locked ruff check pipelines tests
uv run --locked python -m pytest tests/contracts/test_idealista_reprocess_contract.py -q --tb=short --basetemp .data/tmp/013-contract
.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 013-idealista-reprocessamento-territorial -Json
uv run --locked python -m pytest tests/unit/test_idealista.py tests/unit/test_idealista_report.py tests/contracts/test_idealista_import_contract.py tests/contracts/test_idealista_current_contract.py tests/integration/test_idealista_import.py tests/integration/test_idealista_build.py tests/unit/test_gold_areas.py tests/contracts/test_gold_area_rent_contract.py -q --basetemp .data/tmp/013-area
uv run --locked python -m pytest -q --basetemp .data/tmp/013-full
uv run --locked python -m pipelines.cli.model_docs --check
```

Em reexecução no Windows, usar outro basetemp se houver bloqueio. A suíte completa pode exceder dez minutos: acompanhar em sessão/background sem mudar seus critérios. Não rodar outro build dbt simultaneamente até isolar target/log também na Gold.

### Testes de Contrato

Arquivo `tests/contracts/test_idealista_reprocess_contract.py` e helper `tests/fixtures/idealista/reprocess.py` travados juntos. `pytest --collect-only -q` confirmou cinco testes; o script de lock só tem adaptador JS/TS e informa contagem Python `unknown`, mas verifica SHA256. Não alterar esse script para ampliar escopo nem interpretar unknown como teste ausente.

| Teste (nome exato após `test_`) | Origem | Fase | Vermelho confirmado |
| --- | --- | --- | --- |
| us1_receipts_select_new_files_preserve_empty_and_limited_and_unchanged | US1/AC1-2, FR-001..004 | 2 | NotImplementedError: 013: import_capture not implemented |
| us1_inconsistent_receipt_is_rejected_before_committing_raw | US1/AC2, FR-002/003 | 2 | NotImplementedError: 013: import_capture not implemented |
| us2_reprocess_commits_coherent_outputs_catalog_and_preserves_neighbors | US2/AC1-2, FR-011/014/015/016 | 3 | NotImplementedError: 013: reprocess_snapshot not implemented |
| us2_catalog_failure_preserves_the_entire_previous_set | US2/AC3, FR-016 | 3 | NotImplementedError: 013: reprocess_snapshot not implemented |
| us4_no_budget_blocks_provider_before_any_call | US4/AC1, FR-020/021, I/VII | 5 | NotImplementedError: 013: run_pilot not implemented |

Comando vermelho confirmado: `uv run --locked python -m pytest tests/contracts/test_idealista_reprocess_contract.py -q --tb=short --basetemp .data/tmp/plan013-contract-red` → **5 failed**, todos por stub, sem erro de import/sintaxe/tipo. Os três stubs são `capture.import_capture`, `reprocess.reprocess_snapshot`/`ReprocessSteps` e `enrichment.run_pilot`; somente testes/helper são imutáveis.

Regressão da área com o comando acima, basetemp `.data/tmp/plan013-area`: **57 passed em 32,48 s**. Ruff dos cinco arquivos novos aprovado; travas 001–013 íntegras. Não houve build do lake real ou CI remoto neste planejamento. A suíte completa com os cinco contratos novos continuará vermelha até `sdd-execute`, por desenho.

Custos e gates do piloto: ver `research.md` R4/R5 e `logic/piloto.md`; nenhuma credencial examinada nem chamada de geocoder. Estimativa adicional escolhida para avaliação: zero, condicionada a trial elegível e aceite explícito, sem recurso recorrente novo.

## Estado Atual

| Área | Estado |
| --- | --- |
| US1/US2/US3 | Concluídas e verificadas com dados reais: novembro até Gold/catálogo/relatórios; agosto e outras fontes preservados. |
| Polish local | 909 testes completos e 32 focados após a otimização final de I/O verdes; Ruff, model_docs, 13 travas, novo rebuild real e catálogo conferidos. |
| US4 | Piloto concluído e estratégia não adotada pelo autor por ganho insuficiente. Quatro atribuições históricas preservadas; 2.498 ausências de freguesia aceitas explicitamente. Novas consultas encerradas, política disabled/no_budget/teto vazio. Histórico: 100 consultas/104 tentativas, reserva US$ 0,832, faturamento desconhecido. |
| Resultado vigente | 013-google-20261128T2155 completed: 23.062 anúncios com concelho e 20.564 com freguesia validada, 2.498 sem aceite de freguesia. 15 caminhos, 3.040 arquivos protegidos, 381 de origem e 36 tabelas do catálogo conferidos; candidato removido. |
| Entrega | 61/61 itens concluídos; PR 16 sobre a feature 012. C-002/T050 resolvida. Quality/secrets aprovados no run 46434103780, SHA 80fe705dd026a141eec5d19e8eb7a7ca91b4f12e: 907 testes/3 skips esperados, Ruff/model_docs e builds offline até Gold. Conferir também os checks do commit final de documentação; sem merge/publicação de dados nesta execução. |

## Riscos e Decisões

<!--
  IDs estáveis (R-001, R-002...), nunca deletados. Item resolvido ganha
  prefixo "Resolvido:" na célula de Mitigação em vez de sumir da tabela.
-->

| ID | Risco/Decisão | Impacto | Mitigação/Encaminhamento |
| --- | --- | --- | --- |
| R-001 | Recursão inclui backup; recibos ou origem podem mudar | Mistura de versões | Resolvido: D1; inventário, cópias e hashes antes de commit; T004/T010. |
| R-002 | Cinco nomes falham; Luz pode ser freguesia rotulada como concelho | Build bloqueado ou atribuição errada | Resolvido: Alias só com prova contextual/CAOP; T007/T011; não aprovar por similaridade. |
| R-003 | Promoção parcial, Windows com catálogo aberto ou morte do processo | Conjunto incoerente | Resolvido: D4/D5, journal e rollback testados em T020; clientes fechados. |
| R-004 | Trial/conta/licença não habilitados; teto vazio | Piloto real pendente | Resolvido: Google/armazenamento confirmados e T038 concluída com teto explícito de US$ 1. A falha técnica REQUEST_DENIED da execução real permanece separada; não reabrir licença ou exigir trial OpenCage.  Recusas iniciais corrigidas conforme R-013; piloto concluído e encerrado. |
| R-005 | Incerteza espacial ou avaliação circular | Falsa precisão | Resolvido: D9, revisão independente e ambiguidades preservadas; T030/T032/T039. |
| R-006 | Método da captura externa não é atestado pelos recibos | Conformidade histórica não demonstrada | Resolvido: limite de proveniência explicitado, sem atestar conformidade histórica. Não operar scraper nem ampliar autorização; declarar proveniência e limitações. Incompatibilidade comprovada exige gate formal, não carimbo de conformidade. |
| R-007 | Parâmetros de aluguel mudam com cobertura própria nova | Diferença esperada no catálogo | Resolvido: D6; explicar antes/depois, sem tratar diferença amostral como evolução do mercado. |
| R-008 | Contratos Python têm contagem unknown no script | Orçamento de casos não inferido pelo lock | Resolvido: SHA verificado pelo script e cinco casos confirmados pelo collect-only; não alterar contrato/helper. |
| R-009 | DuckDB vincula schema dos Parquets ao criar views; outputs novos ainda não existem na raiz final | Catálogo não pode ser validado contra schema futuro | Resolvido: duas passagens; validar catálogo no candidato e reconstruí-lo com paths finais durante a promoção reversível, conservando cópias/backup até consulta final. Helpers de transação isolados em T043. |
| R-011 | Restrição interna ao Google reabria decisão já confirmada | Impedir reuso do fluxo existente | Resolvido: Resolvido por instrução explícita do autor em 2026-11-28: remover barreiras de licença/cache/persistência ao Google; adaptar piloto, AGENTS, constitution, ADRs, catálogo e docs; manter custo e precisão. |
| R-010 | Sete itens completos do coletor têm total declarado diferente do obtido | Confundir conclusão da fila com cobertura integral | Resolvido: contagem do arquivo deve ser igual a obtained; declarado é preservado e divergências são reportadas, incluindo o item limitado. Não relabelar nem imputar os 52 anúncios de diferença. |
| R-012 | Franquia gratuita não demonstrada; gate original aceitava apenas custo zero | Impedir execução paga autorizada ou omitir custo | Resolvido: Autor aprovou teto único de US$ 1 para este piloto. Reserva de US$ 0,008 por tentativa (tabela US$ 0,005 + margem), até US$ 0,96/120; ledger cumulativo antes de HTTP, inclusive retries, sem inventar custo faturado. Não autoriza recorrência. |
| R-013 | REQUEST_DENIED por habilitação técnica; tentativas antigas não podem desaparecer na correção | Bloqueio real da API e reinício indevido do orçamento | Resolvido: autor confirmou cv2000-0/autorizou habilitação; após propagação 013-google-pilot-propagated concluiu 100 respostas. Preservados dois episódios de duas recusas; tetos residuais 118/US$ 0,984 e 116/US$ 0,968. Total 104/120 e reserva US$ 0,832/US$ 1, sem trocar chave/restrições. |
| R-014 | Exportação listava todo o lake para cada resposta, ampliada pelos temporários dos testes | Exportação muito lenta após terminar as consultas | Resolvido: Resolvido em T048: verificar existência por caminho confinado, preservar comparação imutável de bytes. Interrupção controlada da exportação e reentrada pelo mesmo cache/ledger concluíram sem novas chamadas; 100 hashes/manifest conferidos e regressão específica verde. |
| R-015 | Investimento externo traz ganho pequeno no nível de freguesia | Custo e complexidade sem benefício proporcional | Resolvido: Decisão do autor após o piloto: não adotar estratégia nem ampliar consultas; aceitar 2.498 ausências (10,83%), manter quatro correspondências já validadas e 100% dos anúncios com concelho. T049 fecha orçamento ativo e registra limites, sem remover dados/evidências ou criar bloqueio ao Google. |
| R-016 | Fixture standalone do CI não preparava o diretório do novo Parquet territorial | dbt do CI falha apesar de builder real e suíte Python aprovados | Resolvido: Resolvido em T050: criar o diretório na fixture e testar a sequência independente seed + dbt, com auditoria e todos os 36 resultados aprovados; sem enfraquecer modelos, testes ou contratos. |

## Execution Notes

<!--
  Tabela append-only, mantida pelo sdd-execute. Quando passar de ~40 linhas,
  arquivar as mais antigas (exceto as ~10 mais recentes) em history.md,
  substituindo por uma linha de resumo consolidado aqui.
-->

| Data | Fase/Story | Resumo | Pendência Principal |
| --- | --- | --- | --- |
| 2026-11-28 | Fase 6 | Captura real e repetição unchanged; rebuild completed; 23062 concelhos e 20560 freguesias; agosto e outras fontes preservados; catálogo definitivo e relatórios conferidos. | Acompanhar suíte completa; manter piloto desabilitado até resposta ao pacote concreto e gates atendidos. |
| 2026-11-28 | Fase 5 | Código do piloto implementado: limites cumulativos, cache, privacidade, envelopes CAOP, revisão independente e pacote offline. | Polish local e pacote concreto do piloto, sem chamadas externas |
| 2026-11-28 | Fase 4 | Recuperação local validada; 159 equivalências explícitas, similaridade só gera candidatos e ausência de região é recuperada com prova. | T027: piloto com gates |
| 2026-11-28 | Fase 3 | Reconstrução coordenada e catálogo em duas passagens; journal/lock, rollback e recuperação implementados. | T023: recuperação local |
| 2026-11-28 | Fase 2 | US1 concluída: recibos v2, auditoria e aliases; agosto 16.117 linhas com colunas antigas idênticas. | T020: integração coordenada |
| 2026-11-28 | Fase 2 | Recibos v2 e aliases contextuais implementados; auditoria 4 campos; agosto preserva as 16.117 linhas antigas. | T013: reconstrução coordenada |
| 2026-11-28 | Fase 1 | Baselines: 3.062 arquivos locais, 381 de origem e agosto 17.472/16.117 congelados. | T004: seleção pelos recibos |
| 2026-11-28 | Fase 6 — validação final local | 892 passed; cinco contratos e 13 travas íntegros; Ruff/model_docs/dbt verdes; captura, agosto, proteção e catálogo final conferidos. | T038/T039 e CI remoto condicionados aos aceites/fluxo próprio; feature Em Execução. |
| 2026-11-28 | US4 — decisão Google e remoção de barreiras | Adaptador Google, armazenamento confirmado, gates legados removidos no catálogo/Gold, 170 documentos auditados, dados preservados. 902 testes e 28 focados verdes; Ruff/docs/13 travas aprovados. | Piloto real sem chamadas/no_budget; uso Google não exige novo aceite de licença/persistência. |
| 2026-11-28 | US4 — orçamento e piloto real | T038 concluída com aceite explícito de US$ 1; T047 reserva custo antes de HTTP/retry, 32 testes focados verdes e Ruff/docs/trava 013 íntegros. Duas tentativas reais de uma consulta retornaram REQUEST_DENIED; reserva US$ 0,016, custo faturado pendente, zero aceitos. | Confirmar projeto da chave e autorização para habilitar Geocoding; não repetir chamadas nem alterar ledger. Suíte completa de regressão em andamento. |
| 2026-11-28 | US4 — correção técnica autorizada | Autor confirmou cv2000-0 e autorizou habilitar Geocoding. Serviço habilitado/conferido sem alterar chave/restrições. Retomada identificada 013-google-pilot-enabled, mesma amostra, 118 tentativas/US$ 0,984 residuais após duas falhas anteriores preservadas. | Acompanhar execução, avaliação territorial e regressão completa; não converter estimativa em custo faturado. |
| 2026-11-28 | US4/Polish — conclusão local | Após propagação, 100 consultas válidas em 013-google-pilot-propagated; quatro atribuições validadas por INE/CAOP incorporadas em 013-google-20261128T2155 completed. 20.564 freguesias, 2.498 ausentes; 104 tentativas totais e reserva US$ 0,832. 909 testes e 32 focados finais verdes; preservação/catálogo/relatórios verificados. | Somente entrega Git/CI remoto/scan depende de autorização própria. Faturamento efetivo permanece desconhecido, sem inventar gratuidade ou precisão de imóvel. |
| 2026-11-28 | US4 — decisão de não adoção | Autor encerrou consultas externas pelo baixo ganho e aceitou ausências de freguesia. Política disabled/no_budget/teto vazio; quatro decisões validadas preservadas, 15 caminhos promovidos sem alteração e zero chamadas nesta etapa. Documentação e memória registram a decisão de produto. | Somente entrega Git/CI remoto/scan depende de autorização própria; não reabrir piloto por inferência. |
| 2026-11-30 | Entrega/Convergence — T050 | Branch/commit/push/PR 16 autorizados. Gitleaks local e remoto aprovados; CI passou 906 testes/3 skips e expôs diretório ausente na fixture standalone dbt. Correção mínima na fixture e regressão: 12 testes focados e 36/36 resultados dbt aprovados, contratos intactos. | Repetir gate remoto antes de encerrar entrega/convergência; lake e política externa preservados. |
| 2026-11-30 | Release — CI aprovado | Run 46434103780/SHA 80fe705 aprovou quality/secrets, 907 testes/3 skips esperados, Ruff/model_docs e builds até Gold. Idealista standalone 36/36. Checklist fechado, 61/61; rechecagem real preservou 15 caminhos, 3.455 arquivos protegidos do run final, 381 de origem e 36 tabelas. | Sincronizar convergência e conferir o SHA final de documentação na PR 16. Nenhuma chamada externa ou mutação dos dados reais. |

**PRÓXIMO**: Conferir os checks do commit final de documentação e revisar a PR 16, empilhada sobre as PRs 15 e 14; integração respeita essa dependência e requer decisão própria. Enriquecimento externo encerrado. Reproduzir dados offline com 013-google-pilot-propagated/accepted.json para preservar as quatro decisões históricas.

## Arquivos Principais

- `tasks.md` e `quickstart.md`: comandos executados e gates pendentes.
- `tests/fixtures/idealista/ci_seed.py` e `tests/integration/test_idealista_build.py`: caminho standalone do CI coberto em T050.
- `.docs/reports/idealista-2026-11-013.md` e JSON/CSV associados: resultado agregado real.
- `pipelines/collectors/idealista/reprocess.py`: coordenação, preservação e recuperação.
- `pipelines/collectors/idealista/enrichment.py` e `config/idealista_enrichment.yml`: reserva financeira cumulativa e teto único aprovado; configuração versionável disabled.
- `.data/reprocess/idealista/013-google-final-proof.json` e `.data/enrichment/idealista/2026-11/013-google-pilot-propagated/{review-summary,accepted}.json`: prova final e pacote privados.

## Cuidados para Retomada

<!-- Armadilhas operacionais específicas desta feature, anexadas conforme descobertas. -->

- O registro usa paths `202611/arquivo.json` relativos à pasta-base; validar o prefixo antes de removê-lo. A comparação de conteúdo é contra obtained, sem converter diferença de declaredTotal em falha técnica.
- Não repetir importação/build por saída perdida: reconciliar manifesto/journal. Run vigente `013-google-20261128T2155`, posterior ao inicial `013-real-20261128T1731`, mesma origem fixada `20261128T172756962282Z-6cffd806`.
- O candidato desse run já foi removido e o catálogo definitivo foi consultado. Não recuperar um run completed nem promover agosto na raiz vigente. Novas decisões externas exigem outro run coordenado, sem refazer a captura.
- A suíte passou com 12 avisos de depreciação sobre `DataFrame.drop(inplace=True)` no pandas travado; não são falhas técnicas de ingestão. Rever essa chamada ao migrar para pandas 4; não houve relaxamento de teste.
- A amostra selada tinha controles inicialmente unverified; a revisão final conferiu seus códigos nos metadados independentes INE 2025. Concordância estrita de nomes foi 30/44; isso não mede localização de imóvel ou acurácia populacional. Nenhuma associação ambígua foi aceita.
- Os episódios iniciais REQUEST_DENIED foram corrigidos por habilitação explicitamente autorizada e propagação; 100 consultas finais funcionaram. Não zerar os ledgers antigos nem reabrir licença/conta Google. A API administrativa apikeys permanece sem habilitação adicional.
- O rebuild vigente requer o pacote privado 013-google-pilot-propagated/accepted.json para preservar as quatro decisões externas. Omiti-lo gera apenas a resolução local. Nenhuma consulta de geocodificação faz parte do rebuild.
- A decisão posterior do autor é não adotar enriquecimento externo no Idealista. O orçamento ativo foi encerrado (disabled/no_budget/teto vazio); a aprovação histórica no pacote privado não autoriza nova chamada. Ausência explícita de freguesia é cobertura aceita, nunca falha técnica disfarçada.

## Resultado Final

Convergência concluída em 2026-11-30 após resolver C-001 (CI de entrega) e C-002/T050 (fixture standalone dbt). Os 26 requisitos funcionais e nove critérios de sucesso foram confrontados com código, contratos, testes e evidência real, sem pendência funcional. Checklist: 61/61; `tasks.md` conservado byte-idêntico durante esta sincronização de convergência.

Foi entregue seleção por recibos com manifest v2 e compatibilidade v1, preservação de originais/backup, auditoria territorial por campo, recuperação por aliases comprovados e candidatos de similaridade separados dos agregados. A reconstrução usa os builders reais Idealista/Gold em candidato, confere critérios independentes e dados protegidos, promove somente saídas permitidas com journal/lock/rollback e valida o catálogo em duas passagens. Mediana exige dez preços elegíveis e a herança/normalização seguem 011/012.

Novembro/2026: 307 arquivos, 23.062 anúncios com concelho e 20.564 com freguesia validada (89,17%); 2.498 ausências nesse nível (10,83%) explicitamente aceitas pelo autor. Itens vazios, listagem limitada e diferenças entre declarado e obtido continuam nos relatórios, sem equivaler a falhas de ingestão ou completude nacional. Agosto/2025 preservou as 16.117 linhas únicas e valores originais na comparação isolada; outras fontes e critérios independentes foram preservados.

Decisões e desvios acumulados: Google Geocoding reutilizou o fluxo/chave existente por decisão expressa do autor, com remoção das barreiras internas de uso/armazenamento, mantendo atribuição, precisão e controle de custo. O teto único de US$ 1 e a habilitação técnica foram autorizados separadamente. O piloto teve 100 consultas válidas/104 tentativas totais, reserva estimada US$ 0,832 e quatro anúncios aceitos por revisão independente INE/CAOP; faturamento efetivo e precisão de imóvel permanecem não demonstrados. Recusas iniciais, ledgers e respostas foram preservados. O autor encerrou a estratégia pelo ganho insuficiente: política disabled/no_budget/teto vazio, quatro atribuições históricas mantidas e nenhuma nova consulta/fallback. A exportação passou a evitar varredura do lake por resposta. T050 acrescentou o diretório ausente na fixture e uma regressão standalone, sem alterar produção ou contratos.

Evidência: suíte local completa anterior com 909 testes, 32 focados após a otimização de exportação e 12 focados após T050; cinco contratos e 13 travas íntegros. [CI da PR 16, run 46434103780](https://github.com/johnosd/living-recommender/actions/runs/46434103780), SHA `80fe705dd026a141eec5d19e8eb7a7ca91b4f12e`: quality/secrets aprovados, 907 testes/3 skips esperados, Ruff/model_docs e todos os builds offline até Gold verdes; Idealista standalone 36/36, sem skips. Os skips cobrem um caso Windows e dois que exigem a dimensão CAOP privada. Logs/metadata privados: `.data/reprocess/idealista/013-ci-approved-code.{json,log}`. Os checks do commit posterior de documentação são conferidos no SHA final da PR e registrados em `013-ci-final-head.json` privado.

Reverificação local em 2026-11-30 confirmou 15 caminhos promovidos, 3.455 arquivos protegidos pelo run final, 381 arquivos de origem e contagens das 36 tabelas do catálogo, sem reconstruir ou alterar dados. Os 3.040 arquivos da prova original correspondem à comparação com a baseline anterior ao piloto. README atualizado com capacidades, cobertura aceita, decisão de não adoção e entrega/CI. Relatórios versionados contêm somente agregados; credenciais e dados individuais permanecem privados. A PR 16 depende das PRs 15 e 14; merge e publicação de dados não foram executados nesta etapa.
