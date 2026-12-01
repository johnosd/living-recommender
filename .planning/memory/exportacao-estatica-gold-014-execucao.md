# Feature 014 — implementação local concluída (2026-12-01)

## Atualização em modo contínuo

Autor autorizou continuar até concluir. US1, US2 e US3 implementadas, cinco contratos verdes
na suíte conjunta (25 testes de área passaram). Complementares cobrem processos concorrentes,
morte antes/depois de commit, erro de compartilhamento Windows, junction/hardlink e fidelidade integral.
Todas as fases concluídas: 949 testes completos e 41 da 014 no código consolidado passaram, 5/5 contratos verdes, 14 travas íntegras, Ruff e model_docs aprovados. Duas regressões tardias estão nos 41, após coleta dos 949; contagens sobrepostas. 34/34 checkboxes, pronta para sdd-converge. Nenhuma entrega Git autorizada/executada.

- R-009: somente levels/modes/options/reference_periods são JSON em texto; os metadados `_joined`
  (source_ids/dataset_ids/license_ids/attributions/usage_restrictions) permanecem strings exatas.
- R-010: attribution nullable existente não deve bloquear exportação nem ser preenchido. Fonte,
  período e licença são obrigatórios para valores. Gold real tem 924 linhas municipais e 9777 de
  freguesia com attribution null em três critérios CAOP de linha reta; preservar/relatar.
- R-012: DICOFRE oficial não é restrito a dígitos. O domínio aprovado desde a 001 é
  `[0-9]{4}[0-9A-Z]{2}` (18 códigos 0302FA...0308FE). Ajustado schema da 014 para esse domínio,
  mantendo spec/contratos e Gold. Primeira prova 001 falhou antes de gerar pacote; preservar
  evidências da tentativa e usar raiz/run novos. Prova 002 passou; repetida integralmente na 003 após R-014, também aprovada.
- Validação JSON Schema usa cache limitado de sucessos por entidade/hash do conteúdo atual;
  integridade, relações, amostras e qualidade sempre são rechecadas. Objetos mutados não reutilizam sucesso.

## Prova real consolidada

- Relatório `.data/014-proof-local-003/result.json`: pass; A `v5ac89b9f941195cef170c791354e50e8b22c17b9cd5836c17ba102f2fc84b2a1`;
  rules `e0d05166b917e4166f7a2132c1c1c0a8a09b9219f520b713cdb727ec5b02a1e7`.
- 129 testes dbt em snapshot, 308 municípios/3259 freguesias, 933 arquivos/202503817 bytes;
  equivalência de todas as colunas incluídas. 35732 arquivos preexistentes intactos por hash.
- Repetição unchanged, A→B→A e alvo adulterado recusado em sandbox; current real segue ausente.
  B synthetic-demo, sem reconstrução real, consulta externa ou nova atribuição.
- CI synthetic-ci reproduzido no Windows com mesmo engine; não é prova Linux/CI remoto.
  Qualidade/segredos no SHA remoto aguardam entrega Git autorizada. Nenhuma operação Git de entrega feita.
- R-013: JSON operacional usa escapes Unicode para cp1252, preservando UTF-8 do pacote.
  R-014: URLs públicas não são paths privados; fonte/período/licença vazios são falhas técnicas.
  Alteração do engine exigiu prova 003 nova, sem apagar a 002.
- Evidência sanitizada `.docs/evidencias/014-exportacao-gold-local.md`; operação em `.docs/runbooks/exportacao_gold.md`.
  Carga municipal/comum ~20MiB; medir/otimizar no futuro frontend, sem novo SLA.

## Registro inicial do Setup (histórico)

Execução iniciada em modo pausado. Fonte da verdade: `.sdd/specs/014-contrato-exportacao-estatica-gold/tasks.md`; Setup/T001 concluído, US1/T002 é a próxima fase. A feature permanece Em Execução, sem implementação funcional de exportação ou seleção.

- Checkout encontrado limpo em main `233d655e77a3f4b8dc58577f589882f435a310a6` (commit `gold`), posterior ao handoff de planejamento. Não desfazer esse commit. Nenhuma operação Git de entrega nesta execução.
- `jsonschema>=4.26,<5` passou de transitiva a dependência direta. `uv lock --offline` mudou somente dois vínculos do projeto em uv.lock; comparação TOML confirmou os mesmos 164 nomes/versões. Python3.12.12; jsonschema4.26.0, Arrow24.0.0, DuckDB2.0.0, dbt-core1.12.6/dbt-duckdb1.11.1.
- `uv sync --locked --inexact --offline` passou (92 pacotes conferidos), preservando extras e sem downloads. Imports de todas as interfaces públicas e `uv run --locked ruff check pipelines/export` passaram. Trava 014 íntegra; nenhum arquivo travado editado.
- Não houve rebuild da Gold, geração/ativação de pacote, acesso a chaves ou chamada de enriquecimento. Constitution/ADRs001–004 relidas, nenhuma emenda.

O aviso VIRTUAL_ENV menciona checkout antigo C:, mas uv usa `.venv` deste J: corretamente; não usar --active nem alterar variáveis globais por isso. Não confundir prova de ambiente/import com contratos funcionais verdes: as funções seguem stubs até as próximas fases.

## Fechamento da retomada em 2026-12-01

C-001/C-002 e T022–T024 concluídas, 38/38 checkboxes. 969 testes completos passaram em 1110.12s (12 avisos); 18 regressões adicionais já incluídas na suíte, 5/5 contratos verdes, 14 travas íntegras, Ruff e model_docs aprovados. Prova real 004 pass, pacote `v9f22145a5c893b8ca6b98bcbb821b0e076b905383c903c3a0bafc8c830136758`, rules `96b3fd110503e60087356336236df3443d4be86e25cb37ba193c54a4ed3e447e`; 39183 arquivos preexistentes intactos, CSV T2 incluído, 933 arquivos/202503817 bytes e reconciliação 100% dos 12 insumos. Repetição unchanged e A→B→A/rejeição de inválido no sandbox, current real ausente. CI synthetic-ci local passou com mesmo engine. Nenhuma emenda de contrato, rebuild real, chamada externa ou entrega Git. Próximo sdd-converge; CI remoto/Linux/scan no SHA ainda dependem de entrega autorizada. Evidência sanitizada atualizada em .docs/evidencias/014-exportacao-gold-local.md.
