# Gold 014 — retomada das correções de convergência

2026-12-01. Autor invocou sdd-execute 014 em modo contínuo, depois da auditoria com
C-001/C-002. Pré-requisitos e trava passaram; main-base permanece 233d655, com trabalho local
anterior de implementação, notebook/SQL e CSV preservado. Nenhuma entrega Git ou uso de provedor.

## Correções implementadas

- T022/C-001: pipelines/export/transaction.py write_json usa nome temporário exclusivo por
  tentativa (uuid4), xb/fsync/replace no mesmo diretório. Resíduos de tentativas antigas,
  inclusive journal.json.tmp legado, são preservados e ignorados. O UUID não entra no conteúdo
  do pacote. Journal definitivo/current/hashes seguem sendo a fonte para decidir committed/aborted.
- T023/C-002: pipelines/export/validation.py read_manifest exige objeto antes de .get.
  Lista/null/número/texto/bool recebem PackageError schema_invalid; versão incompatível mantém
  contract_version. Se o manifesto vigente está inválido, o diagnóstico é current_invalid.
- Não capturar AttributeError genericamente na CLI: corrigir a causa e manter diagnóstico específico.

## Evidência já concluída

- Baseline: 5/5 contratos verdes em 82.75s, mesma trava. Nenhuma emenda de contrato.
- Regressões adicionais novas em tests/integration/test_gold_static_{recovery,manifest}_regressions.py:
  primeiro 17 failed/1 passed, depois 18 passed/45.46s. Seis testes de recuperação incluem quatro
  kills reais durante write/replace do journal em select/recover, resíduos legado e reentrada.
  Doze testes de manifesto cobrem API, leitores, CLI validate/demo/activate, current e versão incompatível.
- Ruff passou e 14 travas íntegras. Documentação operacional e logic atualizadas; riscos R-015/R-016.
- T022/T023 marcadas; T024 e gate final da Fase6 pendentes. Total agora inclui o gate adicional: 36/38.

## Em andamento

Suíte completa em .pytest_tmp/014-corrections-full, log .pytest_tmp/014-corrections-full.log.
Prova real com raiz/IDs novos: .data/014-proof-local-004 / 014-real-proof-004.
CI sintético local: .pytest_tmp/014-ci-proof-corrections / 014-ci-corrections.
Não trocar current real nem reconstruir Gold. Preservar provas 001/002/003 e CSV do usuário;
o inventário da prova nova inclui os arquivos preexistentes de dados.
Só fechar T024 após resultados efetivos; CI remoto/Linux e scan no SHA dependem de entrega autorizada.

## Prova real concluída; suíte completa ainda em andamento

Prova004 passou em 614.39s: 39183 arquivos protegidos intactos (inclui CSV T2), 129 dbt pass, 308 municípios/3259 freguesias, 933 arquivos/202503817 bytes, repetição unchanged e A→B→A/rejeição de inválido no sandbox. Current real ausente. Versão v9f22145a5c893b8ca6b98bcbb821b0e076b905383c903c3a0bafc8c830136758; rules96b3fd110503e60087356336236df3443d4be86e25cb37ba193c54a4ed3e447e. Inventário de todos os 933 dados publicado é idêntico ao da003; somente identidade do engine mudou. Demo CLI e consumidor independente passaram sobre A004 usando o caminho do recibo. CI sintético local também passou (129 dbt/30.655s). Ainda não fechar T024: aguardar suíte completa atual.

## Fechamento da retomada em 2026-12-01

C-001/C-002 e T022–T024 concluídas, 38/38 checkboxes. 969 testes completos passaram em 1110.12s (12 avisos); 18 regressões adicionais já incluídas na suíte, 5/5 contratos verdes, 14 travas íntegras, Ruff e model_docs aprovados. Prova real 004 pass, pacote `v9f22145a5c893b8ca6b98bcbb821b0e076b905383c903c3a0bafc8c830136758`, rules `96b3fd110503e60087356336236df3443d4be86e25cb37ba193c54a4ed3e447e`; 39183 arquivos preexistentes intactos, CSV T2 incluído, 933 arquivos/202503817 bytes e reconciliação 100% dos 12 insumos. Repetição unchanged e A→B→A/rejeição de inválido no sandbox, current real ausente. CI synthetic-ci local passou com mesmo engine. Nenhuma emenda de contrato, rebuild real, chamada externa ou entrega Git. Próximo sdd-converge; CI remoto/Linux/scan no SHA ainda dependem de entrega autorizada. Evidência sanitizada atualizada em .docs/evidencias/014-exportacao-gold-local.md.
