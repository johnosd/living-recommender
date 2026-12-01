# Evidência local — exportação Gold 014 após correções

Data: 2026-12-01. Evidência **real-local**, distinta de fixture/CI. Resultado: **PASS**.
Checkout-base `233d655e77a3f4b8dc58577f589882f435a310a6` com alterações locais; nenhum commit/push/PR nesta execução.
Correções C-001/C-002 em T022/T023: temporário exclusivo por gravação do journal e validação
de objeto na raiz de manifest.json. O conteúdo Gold não mudou; as regras/identidade do pacote mudaram.

## Prova real 004

```powershell
uv run --locked python -m tests.fixtures.gold.export_proof --root .data --proof-root .data/014-proof-local-004 --run-id 014-real-proof-004 --evidence-kind real-local
```

- A real: `v9f22145a5c893b8ca6b98bcbb821b0e076b905383c903c3a0bafc8c830136758`.
- Manifest SHA256: `03dc7fb7ce289829eedd33bc106ed49790a3c8b328ed30a16e436364d2d93e1a`.
- Rules SHA256: `96b3fd110503e60087356336236df3443d4be86e25cb37ba193c54a4ed3e447e`, conferido contra o engine atual.
- Contrato `1.0.0`; catálogo `0abf4af0ca55`.
- 933 arquivos de dados + manifest, 202,503,817 bytes (193.12 MiB).
- 12 insumos, 1,337,118 bytes Parquet; 129 testes dbt pass em cópias, sem rebuild real.
- Reconciliação independente: 100% das chaves/valores/nulls/metadados incluídos, nas dez Gold e duas dimensões.
- Repetição unchanged; identidade e bytes conservados, versões anteriores preservadas.
- 39,183 arquivos preexistentes intactos por hash, incluindo o CSV T2 exportado ao usuário.
- Current real ausente antes/depois; seleção e retorno somente no sandbox.
- Tempo observado 614.39s, sem promessa de SLA.

| Tabela | Linhas reconciliadas |
| --- | ---: |
| dim_municipality | 308 |
| dim_parish | 3,259 |
| gold_criteria_catalog | 62 |
| gold_criteria_normalization | 77 |
| gold_data_quality | 78 |
| gold_municipality_climate_monthly | 7,392 |
| gold_municipality_indicator | 20,328 |
| gold_parish_indicator | 215,094 |
| gold_rent_by_district_typology | 168 |
| gold_rent_by_municipality_typology | 1,848 |
| gold_rent_by_parish_typology | 19,554 |
| gold_rent_by_region_typology | 42 |

## Seleção, retorno e interrupções

A→B→A em `014-proof-local-004/selection-sandbox`; B `v9aa5a239a1da543940f3a57ffec67b327d889ee3b76293e56b1da99153bc82e8` é **synthetic-demo**,
não outra captura de produção. Reativação de A unchanged; B adulterado rejeitado, A preservado.
Os pacotes originais de A/B foram mantidos; cópias de fault-injection são isoladas.

Regressões C-001: dois casos de resíduos legados/aborto/commit e quatro kills reais de processo
durante write/replace do journal, tanto em select quanto em recover. A retomada usa o journal
definitivo/current validado; resíduos privados são preservados, sem serem promovidos ou sobrescritos.
Regressões C-002: JSON lista/null/número/texto/bool recebe schema_invalid em API/leitores/CLI;
contract_version mantém seu código específico e manifesto vigente inválido gera current_invalid.
Não é teste de queda física de energia nem de filesystem remoto.

## Verificações e reprodução

```powershell
uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-corrections-full --tb=short
uv run --locked python -m pytest -q tests/integration/test_gold_static_recovery_regressions.py tests/integration/test_gold_static_manifest_regressions.py --basetemp .pytest_tmp/014-corrections-green --tb=short
uv run --locked ruff check pipelines tests packages/contracts/examples/gold-v1/read_example.py analytics/notebooks/validar_gold.ipynb
uv run --locked python -m pipelines.cli.model_docs --check
Get-ChildItem .sdd/specs -Filter contract-tests.lock -Recurse | ForEach-Object { & ./.planning/scripts/powershell/check-contract-tests.ps1 -Slug $_.Directory.Name -Json }
```

969 testes completos passaram em 1110.12s (12 avisos); 18 regressões adicionais já incluídas na suíte, 5/5 contratos verdes, 14 travas íntegras, Ruff e model_docs aprovados. As 18 regressões tiveram antes 17 failed/1 passed em 27.48s,
depois 18 passed/45.46s; estão incluídas nos 969, não somar contagens.
Baseline anterior às correções: cinco contratos verdes/82.75s, sem emenda ou regravação de lock.
Os avisos são de depreciação pandas no reprocessamento existente.

## Cobertura e limites

- 18 DICOFRE alfanuméricos oficiais preservados; domínio `[0-9]{4}[0-9A-Z]{2}`.
- Attribution nula existente em 924 indicadores municipais/9777 de freguesia mantida; fonte/período/licença presentes.
- Somente representative_lat/representative_lon das dimensões foram excluídos; todas as colunas Gold reconciliadas.
- Os quatro campos JSON do catálogo são interpretados semanticamente; `_joined` permanece texto exato.
- Sem nova consulta externa, atribuição territorial, revisão de pesos/faixas ou reconstrução real.
  Enriquecimento aceito e fontes anteriores preservados por hash, incluindo as quatro associações validadas.
- Carga municipal/comum 21,029,873 bytes (20.06 MiB);
  maior partição 3,624,167 bytes (3.46 MiB).
  Carga municipal supera a referência ~5MB da ADR-002; medir/comprimir/otimizar no futuro frontend.
- Não comprova site, ranker, nuvem, automação mensal ou CI remoto/Linux.

## CI sintético e histórico preservado

Fluxo synthetic-ci reproduzido no Windows local: pass, 129 dbt pass,
4 municípios/5 freguesias, repetição e A→B→A; 30.655s, mesmo rules_digest da prova real.
Relatório privado `.pytest_tmp/014-ci-proof-corrections/result.json`.
CI remoto/Linux e scan de segredos no SHA aguardam entrega Git autorizada; não foram executados nesta etapa.

Prova 001 falhou antes de aprovação por domínio DICOFRE incorreto. Provas 002 e 003 passaram
com os engines anteriores e foram preservadas. A versão 003 `v5ac89b9f941195cef170c791354e50e8b22c17b9cd5836c17ba102f2fc84b2a1` continua
íntegra; seus recibos não devem ser reutilizados para o engine corrigido. A nova prova 004 repete
integralmente os gates após C-001/C-002, com as mesmas linhas/bytes de dados.

Relatórios completos privados: `.data/014-proof-local-004/result.json`, inventários before/after
e `.data/.exports/runs/014-real-proof-004-*`. Este documento contém só sumário sanitizado.
