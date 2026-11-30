# Entrega e convergência da feature 013

## Escopo e autorização

O autor autorizou a sequência de convergência, branch, commit, push e PR pelo pedido de continuação. Entrega em `feature/013-idealista-reprocessamento-territorial`, empilhada sobre `feature/012-aluguel-distrito-regiao`: a PR 15 depende da PR 14 e ambas estavam abertas. A [PR 16](https://github.com/johnosd/living-recommender/pull/16) contém a 013 e a remoção das restrições internas Google explicitamente solicitada. Merge não foi realizado nesta etapa.

## Evidência da revisão

| Requisitos | Implementação e prova |
| --- | --- |
| FR-001–004, SC-001/006 | `capture.py` seleciona por recibos, verifica estado/contagem/hash antes de gravar e mantém `unchanged`; `snapshot.py` suporta manifests v1/v2. Contratos e captura real confirmam seleção dos 307 arquivos e exclusão dos 74 backups. |
| FR-005–010, SC-002 | `territory.py` e `prepare.py` usam contexto, CAOP e aliases explícitos; similaridade propõe candidatos separados. Auditoria por campo conserva declarado, método, evidência e conflitos. Testes cobrem homônimos, candidato único sem aceite e ambiguidades. |
| FR-011–017, SC-003–006 | `reprocess.py` usa builders reais em candidato, compara critérios independentes e dados protegidos, promove allowlist com journal/lock/rollback e valida catálogo em duas passagens. Agosto/2025 foi comparado em raiz isolada; testes exercitam falhas na promoção e recuperação. |
| FR-018/019/026, SC-007 | Relatório principal, JSON/CSVs agregados, schemas e runbooks distinguem cobertura, amostra e herança, sem inferir evolução de preços entre capturas distintas. Dados individuais permanecem privados. |
| FR-020–024, SC-008/009 | Piloto real com orçamento único aprovado de US$ 1, 104 tentativas totais, reserva estimada US$ 0,832 e quatro anúncios aceitos por evidência independente INE/CAOP. Faturamento e precisão de imóvel não demonstrados. Ledgers, alternativas e recusas iniciais preservados. |
| FR-025 | Reprocessamento real `013-google-20261128T2155` completed, independente das fixtures e do CI offline. |

Revisão sem nova lacuna funcional; o único item de entrega aberto era CI remoto/scan, já previsto no checklist. Cinco contratos passaram novamente; 13 travas conferidas sem alteração/regravação; Ruff e `model_docs --check` aprovados. A suíte completa local anterior teve 909 testes aprovados e a verificação focada após a otimização final de exportação teve 32 aprovados.

Reverificação em 2026-11-30: 15 caminhos promovidos iguais ao journal, 3.455 arquivos do conjunto protegido desse run íntegros, 381 arquivos de origem íntegros e contagens das 36 tabelas do catálogo final confirmadas. A contagem de 3.040 refere-se à comparação de preservação com a baseline original, anterior aos artefatos adicionais do piloto; não é o inventário protegido completo do run final. Prova privada: `.data/reprocess/idealista/013-convergence-current-proof.json`.

Resultado preservado: 23.062 anúncios com concelho, 20.564 com freguesia e 2.498 ausentes nesse nível. As quatro atribuições externas já validadas continuam presentes. Política `disabled/no_budget/max_cost: null`; nenhuma chamada externa, gasto novo, reconstrução de dados ou alteração de nuvem/chaves nesta entrega. Rebuild offline futuro deve usar o pacote histórico `013-google-pilot-propagated/accepted.json` para conservar essas quatro atribuições.

## Git e CI

Commit inicial: `d233050624337b90015d4dc9ed4732eba11b5fd3`. Gitleaks 8.30.1, binário oficial com checksum verificado, aprovou o pacote staged e os 50 commits do histórico antes do push. `.env` e `.data` continuam ignorados. O [run 46432034615](https://github.com/johnosd/living-recommender/actions/runs/46432034615) aprovou scan, Ruff, 906 testes Python/3 skips e documentação; o dbt standalone Idealista falhou porque `tests/fixtures/idealista/ci_seed.py` não criava o diretório de exportação do modelo territorial novo. O builder real já preparava esse diretório; por isso os testes de build anteriores não expunham esse caminho independente.

C-002/T050 registrada na fase de convergência e corrigida pelo execute: fixture prepara o diretório, regressão executa seed + dbt standalone e exige 20 decisões territoriais e nenhum resultado ignorado/falho. Verificação focada de integração/contratos: 12 passed, Ruff e trava 013 íntegros. Reprodução CLI isolada: 36/36 resultados dbt aprovados, sem skips. Nenhum código de produção, dado real ou arquivo travado alterado.

CI aprovado no [run 46434103780](https://github.com/johnosd/living-recommender/actions/runs/46434103780), SHA `80fe705dd026a141eec5d19e8eb7a7ca91b4f12e`: quality e secrets verdes; 907 testes/3 skips esperados (um caso Windows, dois com CAOP privada ausente), Ruff/model_docs e todos os builds offline até Gold aprovados. Idealista standalone: 36/36, sem skips. Logs/metadata privados em `013-ci-approved-code.{json,log}`. Checklist 61/61; revisão funcional sem pendências após T050. Commit posterior de documentação deve ter seus próprios checks conferidos na PR; registrar essa prova em `.data/reprocess/idealista/013-ci-final-head.json`, evitando alterar documentos para tentar incluir o próprio SHA.

Convergência registrada: spec/backlog Convergida, Resultado Final anexado ao plano e README sincronizado. Durante essa sincronização, `tasks.md` permaneceu byte-idêntico ao checkpoint execute, SHA256 `c9a20b52c884396abaa1985ae273bc178cc3c4d8155f7e7b05b4180c94d521a6`; o corpo da spec conserva somente a alteração da linha Status. As mitigações de riscos foram confirmadas sem converter conformidade histórica ou faturamento desconhecido em prova.
