**Contexto**: repositório `J:/living-recommender`, branch `feature/012-aluguel-distrito-regiao`; Python 3.12, dbt/DuckDB e Parquet. Feature 013 **Planejada**, ainda sem implementação. Próximo comando: `/sdd-execute 013-idealista-reprocessamento-territorial`. Os documentos, stubs e contratos estão sem commit. Revalidar os arquivos e o registro externos antes de executar; a origem é mutável.

**O que a feature entrega**:

- P1/US1: captura nova selecionada pelos recibos, com território e completude auditáveis.
- P1/US2: reconstrução local até Gold, catálogo e relatórios, preservando outras fontes e verificando agosto/2025.
- P2/US3: recuperação local; aproximações ambíguas ficam fora dos agregados.
- P3/US4: piloto Google Geocoding limitado, desabilitado/no_budget até gates definidos e aceitos. Captura limitada é aceitável com explicação; falha técnica bloqueia.

**Leitura obrigatória, em ordem**: `spec.md` (aceite); `plan.md` (D1–D10 e riscos); `tasks.md` (T001–T042); `research.md` (evidência e provedor); `logic/reprocessamento.md` (seleção e rollback); `logic/piloto.md` (gates e precisão); `data-model.md` (manifest v2/auditoria); `contracts/cli.md` (interfaces); `quickstart.md` (verificação real); `.planning/memory/constitution.md` (gates formais).

**Testes de contrato**: `tests/contracts/test_idealista_reprocess_contract.py` tem cinco casos: dois na fase 2, dois na fase 3 e um na fase 5. Helper travado: `tests/fixtures/idealista/reprocess.py`. Rodar `uv run --locked python -m pytest tests/contracts/test_idealista_reprocess_contract.py -q`; integridade: `.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 013-idealista-reprocessamento-territorial -Json`. Cinco falhas por NotImplementedError confirmadas; 57 regressões existentes passaram. Lock informa contagem Python unknown: confirmar cinco com `--collect-only`. Preservar também travas 005/007/010/011/012, especialmente afetadas. Nenhum contrato/helper pode ser editado pelo executor.

**Stubs criados**: em `pipelines/collectors/idealista/`, `capture.py` expõe `import_capture`; `reprocess.py` expõe `ReprocessSteps/reprocess_snapshot`; `enrichment.py` expõe `run_pilot`. Todos os corpos de função ainda lançam NotImplementedError; são os pontos a implementar.

**Armadilhas já mapeadas**:

- A pasta nova tem 307 JSON/23.062 ocorrências; backup tem 74 JSON. A busca recursiva atual mistura ambos. Não mover/apagar origem.
- Cinco nomes municipais falham em 27 ocorrências; Luz exige prova contextual, não palpite. Região da fonte não é NUTS.
- Catálogo deve persistir caminhos finais, mesmo validado em candidato; senão quebra após limpeza.
- Promoção é por caminho: journal/rollback e leitores fechados são necessários. O helper atual de promoção trata diretórios, não o catálogo como arquivo.
- Manter agosto isolado e comparar critérios não Idealista semanticamente; versão global de catálogo pode mudar.
- Piloto: até 100 consultas/120 tentativas a 1/s; teto financeiro vazio permanece no_budget. T038 prepara o pacote revisável antes de qualquer aceite pendente; T039 requer prova real. Uso e armazenamento Google confirmados pelo autor em 2026-11-28; não reabrir essa decisão. Nenhuma chave foi procurada.
- Não operar scraper, publicar, criar nuvem, fazer commit/push/PR ou gastar por inferência de autorização.

**Pendências do Analyze**: nenhuma. Gates de execução do piloto estão previstos em T038/T039; não são evidência de piloto concluído.

**Gate de pronto**: contratos verdes, travas 001–013 íntegras, `uv run --locked ruff check pipelines tests`, `uv run --locked python -m pytest -q`, `uv run --locked python -m pipelines.cli.model_docs --check`, builds reais das tags Idealista/Gold pelo coordenador, quickstart e evidências de preservação/compatibilidade. Atualizar fontes, schemas/dicionário, runbooks, relatórios agregados e README no Polish. CI remoto exige fluxo Git autorizado. Hardware e navegador não se aplicam; execução local real e piloto real são provas distintas.
