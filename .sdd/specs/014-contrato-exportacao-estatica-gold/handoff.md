## Contexto

Repositório `J:\living-recommender`, branch `main` (`018d8a5`). Stack: Python3.12, uv, Arrow/DuckDB/dbt e JSON Schema. Feature **Planejada**: 20 tarefas em cinco fases. Próximo comando: `/sdd-execute 014-contrato-exportacao-estatica-gold`. Spec/backlog já tinham alterações locais; foram preservadas. Nenhuma alteração externa detectada ou entrega Git realizada.

## O que a feature entrega

- **US1/P1:** contrato offline e consumidor de exemplo, sem lake/ranker.
- **US2/P1:** pacote fiel, completo, reproduzível e imutável, com freguesias por município.
- **US3/P2:** ativação/retorno local explícitos, com recuperação e preservação do vigente.

## Leitura obrigatória, em ordem

Base: `.sdd/specs/014-contrato-exportacao-estatica-gold/`.

1. `spec.md`: escopo e aceite.
2. `plan.md`: decisões D1–D8, riscos e gates.
3. `tasks.md`: T001–T020 e rastreabilidade completa.
4. `research.md`: escolhas e experimento dbt.
5. `data-model.md`: arquivos, campos, versões e referências.
6. `contracts/pacote-e-cli.md`: API Python, esquema e CLI.
7. `logic/exportacao.md`: captura, fidelidade e identidade.
8. `logic/selecao-local.md`: commit, concorrência e recuperação.
9. `quickstart.md`: prova sintética/real separadas.
10. `.planning/memory/constitution.md` na raiz: princípios; checks pré/pós **PASS**.

## Testes de contrato

Travados: `tests/contracts/test_gold_static_export_contract.py` (**5**: US1 estados/compatibilidade; US2 fidelidade, herança e identidade; US3 recuperação) e `tests/fixtures/gold/export_static.py` (helper, zero casos).

```powershell
uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-contract
.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold
```

Confirmados cinco vermelhos por **NotImplementedError**, sem falha de import/fixture. Trava Python informa unknown; pytest confirmou cinco casos. Todas as 14 travas íntegras; preservar especialmente 011/012/013. Regressão Gold: **76 passaram**; experimento dbt isolado: **129 passaram**; Ruff/docs passaram. Isso ainda não comprova exportação real.

## Stubs criados

- `pipelines/export/__init__.py`: namespace.
- `pipelines/export/package.py`: PackageError, validate_document, capture_inputs, export_gold, validate_package, read_municipal/read_parishes.
- `pipelines/export/selection.py`: select_version/recover_selection.

Corpos provisórios, não travados; implementar sem editar contratos/helper travados.

## Armadilhas já mapeadas

- Catálogo não identifica todos os dados; hash completo é obrigatório.
- Amostra mínima pertence à origem/medida; missing inclui herdados; herança territorial dos Censos é distinta.
- Arrow null não é NaN/Inf; preservar precisão/proveniência.
- Não reconstruir Gold real nem consultar provedores; enriquecimento encerrado, quatro atribuições preservadas. Google continua permitido.
- Current ainda ausente; primeira ativação precisa funcionar. Lock/recovery devem ser provados no Windows e Linux.
- dbt instalado rejeita --no-store-failures; usar configuração false e desativar telemetria conforme research.
- Prova A real/B identificado ocorre em sandbox; B sintético nunca vira captura de produção ou vigente da raiz real.

## Pendências do Analyze

Nenhuma. Recomendação: seguir para execução.

## Gate de pronto

Cinco contratos verdes, todas as travas íntegras e:

```powershell
uv run --locked ruff check pipelines tests
uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-execute
uv run --locked python -m pipelines.cli.model_docs --check
```

Executar capture/generate/validate e quickstart real (T018); registrar equivalência/preservação/retorno, atualizar README, runbook e docs do contrato. Confirmar CI/segredos no SHA quando houver entrega Git autorizada. Sem prova real, SC-009 permanece pendente. Navegador e hardware físico não se aplicam.

