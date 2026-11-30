# Idealista 013 — decisões e evidências do planejamento (2026-11-28)

Artefatos: [.sdd/specs/013-idealista-reprocessamento-territorial/plan.md](../../.sdd/specs/013-idealista-reprocessamento-territorial/plan.md), tasks, research, data-model, lógica de reconstrução/piloto, contrato CLI, quickstart e handoff.

## Achados verificáveis

- Resolução atual, somente leitura sobre os 307 JSON novos e dimensões locais: 23.035/23.062 ocorrências com concelho reconhecido, 18.310 com freguesia; 23.062 IDs únicos. O resto não equivale apenas a campos vazios na captura.
- Cinco nomes municipais falham: Calheta (Madeira), 19; Calheta (São Jorge), 2; Freixo Espada à Cinta, 1; Lagoa (São Miguel), 4; Luz, 1. Neste último, a Sub-região é Santa Cruz da Graciosa; conferir a CAOP/contexto antes de registrar alias de freguesia rotulada como concelho.
- Builders atuais promovem Idealista e Gold separadamente. `_promote.promote_paths` remove backup com rmtree, portanto não é helper genérico para catálogo que é arquivo.
- O catálogo persiste paths absolutos em views: validar metadados no candidato e persistir paths definitivos; do contrário limpar candidato quebra a consulta.
- Padrão de lock do SO existe em `pipelines/collectors/wikipedia/local.py`; usar o padrão sem acoplar imports privados entre domínios.

## Design e gates

- Manifest v2 inclui o registro e fingerprint composto; v1 continua compatível. Seleção por recibos sem alterar a origem/backup.
- Reconstrução coordenada por candidato privado, allowlist, journal/rollback e lock; fechar leitores na janela de promoção. Não há transação instantânea entre vários paths.
- OpenCage escolhido só para piloto de avaliação, com até 100 consultas/120 tentativas a 1/s. Documentação consultada via Context7 e páginas oficiais; trial só testes e armazenamento permitido, sujeito a licenças/atribuição. Não adotar assinatura recorrente nem fallback automático.
- Política inicial disabled/no_budget/teto vazio; custo zero do trial é proposta condicionada à conta/aceite, não autorização de chamada. Não procurar/reutilizar credenciais de outros serviços. Gate real da US4 permanece para execução, separado do resultado P1.

## Prova do planejamento

- Três stubs inativos: `capture.import_capture`, `reprocess.reprocess_snapshot`/`ReprocessSteps`, `enrichment.run_pilot`.
- Contrato novo `tests/contracts/test_idealista_reprocess_contract.py` e helper `tests/fixtures/idealista/reprocess.py`, ambos travados. Pytest coletou cinco casos; execução confirmou cinco falhas por NotImplementedError, sem erro de import/sintaxe/tipo.
- Regressão selecionada Idealista + áreas Gold: 57 passed em 32,48 s. Ruff dos arquivos novos aprovado; travas 001–013 íntegras.
- Script de trava não conta Python: hash funciona, contagem é unknown. Confirmar cinco por collect-only; não editar contrato/helper no execute.
- Nenhuma importação real, reconstrução do lake do usuário, geocodificação, gasto, commit, push, PR ou publicação foi executada neste planejamento.

## Evidência da execução local — 2026-11-28

- A afirmação anterior refere-se ao planejamento. A execução importou a captura selecionada pelo registro: `source_run_id=20261128T172756962282Z-6cffd806`, snapshot SHA `d29f9ff8d90645cb910495de8280f453590c15934f1809a73617ff9b1d0f3d70`. Repetição `20261128T173024609901Z-4bb8e637` retornou unchanged, sem outro raw.
- Reconstrução coordenada `013-real-20261128T1731` completed. Evidências privadas em `.data/reprocess/idealista/013-origin.json`, `013-final-proof.json` e journal do run; relatório somente agregado em `.docs/reports/idealista-2026-11-013.md` e JSON/CSV associados.
- Resultado: 23.062 anúncios únicos, todos com região/distrito/concelho validados; 20.560 com freguesia (89,15%). Restantes: 13 ambíguos, 346 candidatos sem validação e 2.143 sem correspondência, fora dos agregados de freguesia. Na mesma captura, o resolvedor anterior reconhecia 18.310 freguesias; não confundir essa comparação de método com mudança de mercado ou com a cobertura do lake anterior.
- Foram conferidos os hashes dos 307 raw novos, do registro, dos 381 JSON de origem (incluindo os 74 backups) e dos 3.040 arquivos protegidos da baseline. Critérios não dependentes de aluguel semanticamente iguais. Candidato removido; todas as contagens de 36 tabelas do catálogo definitivo conferidas e views sem dependência do candidato.
- Agosto preparado em `.data/reprocess/idealista/baseline-013/legacy-final/`: 17.472 ocorrências, 16.117 únicos, 8.891 com freguesia; todas as colunas originais de ocorrências e anúncios iguais à baseline. Nunca promover o build de agosto sobre novembro para testar compatibilidade.
- O registro real tem sete itens completos com declarado diferente de obtido (diferença total 14) e um limitado com diferença 38: são 52 no total. Validar arquivo contra obtido e preservar o estado declarado; não rejeitar automaticamente como falha técnica nem certificar esses itens como cobertura integral. R-010 documenta a distinção.
- A CAOP vigente ainda contém as uniões de freguesias examinadas. Não inferir desmembramento apenas por alias divergente; as equivalências foram verificadas dentro do concelho.
- Piloto preparado offline em `.data/enrichment/idealista/2026-11/013-pilot/review.md`, com 100 consultas (50 residuais, 44 controles ainda sem revisão independente, seis ambíguas), selo `e1750d11affb324207e1b2f8dd2fa5caca7e8201e573fa76a0a8009a61a7ba2e`. Retorno no_budget, zero tentativas. Não existe evidência real do provedor nem autorização de gasto; T038/T039 continuam pendentes e a feature Em Execução.

- Gate final local: `uv run --locked python -m pytest -q --tb=short --basetemp .data/tmp/013-full-proof` → 892 passed em 962,11 s; cinco contratos incluídos. Treze travas íntegras, Ruff e model_docs aprovados; dbt Gold real 139/139. Doze avisos de depreciação do pandas na comparação semântica, sem falha; dependências continuam travadas. CI remoto/scan do PR não executados e sem commit/push/publicação.

## Decisão vigente do autor — Google (2026-11-28)

O autor confirmou que o processo Google já era usado e autorizou seu uso e armazenamento. Solicitou remover restrições internas que voltassem a bloquear o provedor. Esta decisão substitui a preferência anterior por OpenCage e qualquer nota antiga que exigisse nova análise de contrato/cache/persistência para Google. Não reabrir essa discussão.

Fluxo anterior localizado sem executar código nem copiar segredos: `J:/MPAlugueisLisboa/src/Geocoding/geocoding.py`, com geocodificação por nome e armazenamento em CSV. No fluxo atual, Google Geocoding é `google_geocoding`, chave `GOOGLE_CV20_API_KEY`, com respostas privadas e manifest próprios. Proteção de chaves, limites financeiros/chamadas e validação territorial permanecem gerais. Google não depende dos gates de trial/licença do adaptador alternativo OpenCage. Não houve chamada real nesta adaptação.

- Remoção funcional de bloqueios legados: catálogo de mobilidade não exige risk_accepted/substitution/usage_restriction; teste dbt Gold continua exigindo fonte/atribuição Google, sem exigir campo de restrição. Teste com builder Gold real e fixtures provou indicadores Google válidos sem essa restrição, mantendo atribuição. Metadados históricos em testes travados continuam sendo dados de entrada, não política do provedor.

## Piloto real e teto aprovado — 2026-11-28

O autor selecionou explicitamente "Autorizar até US$ 1 neste piloto". O aceite substitui a proposta inicial de custo zero; não autoriza recorrência nem novo lote externo irrestrito. Configuração versionável continua disabled; a política aprovada, habilitada e presa à amostra está no pacote privado `013-google-pilot/execution-policy.yml`. Reserva conservadora de US$ 0,008 por tentativa, até 120 tentativas/US$ 0,96. O ledger reserva antes de HTTP/retry, conserva consumo na reentrada e recusa alteração de política. Custo faturado permanece desconhecido até evidência; estimativa não é fatura.

Execução real pela CLI e um diagnóstico controlado pelo mesmo ledger totalizaram duas tentativas de uma consulta: HTTP 200/REQUEST_DENIED, motivo sanitizado `api_not_enabled_or_key_not_authorized`, zero respostas territoriais e zero aceitos. Não apresentar como ausência geográfica válida nem sucesso do piloto. Relatório agregado em `.docs/reports/idealista-piloto-013.md`; pacote privado inclui financial-approval.json, provider-diagnostic.json, ledger.json e evaluation.json. A API administrativa de identificação da chave retornou SERVICE_DISABLED; isso não é evidência de qual projeto possui a chave. O projeto gcloud configurado é cv2000-0 e não tinha Geocoding habilitado; confirmar projeto/autorizar mudança antes de habilitar o serviço nele. Não ampliar restrições da chave por inferência.

Preservação reconferida: 15 caminhos promovidos do run completed, 3.040 arquivos protegidos e 381 arquivos externos de origem inalterados por SHA256; prova privada `013-google-paid-preservation.json`. T038 concluída, T039 pendente por falha técnica. Sete regressões de orçamento adicionadas, 32 testes focados passaram, Ruff/model_docs/13 travas íntegros; nova suíte completa em andamento no log privado `013-google-paid-full.log`. Reabrir a decisão de uso/armazenamento Google ou o teto financeiro já aprovado seria incorreto.

## Estado final vigente — piloto e incorporação concluídos em 2026-11-28

Esta seção supera as pendências técnicas registradas acima. O autor confirmou cv2000-0 e autorizou explicitamente habilitar somente Geocoding. Serviço geocoding-backend.googleapis.com habilitado e conferido ENABLED; após alguns minutos de propagação, a amostra inteira respondeu. A chave GOOGLE_CV20_API_KEY do .env foi usada sem alteração; nenhuma restrição da chave ou API administrativa foi ampliada.

Preservados os dois episódios failed com duas tentativas cada. Recuperações identificadas descontaram consumo do teto único: 118/US$ 0,984 e depois 116/US$ 0,968. `013-google-pilot-propagated` concluiu 100 consultas válidas, totalizando 104 tentativas/120 e reserva conservadora US$ 0,832/US$ 1. Custo de tabela antes de tributos/franquia: no máximo US$ 0,52; faturamento efetivo desconhecido, nunca afirmar custo zero. Não há autorização recorrente.

Revisão: 84 consultas ambíguas, 15 candidatas sem aceite e uma associação validada para quatro anúncios. O nome explícito São Pedro - Lapas - Ribeira Branca/Torres Novas corresponde à união oficial 141921/1419 nos metadados INE 2025, fonte independente já coletada em source=censos/meta_2025. SHA reconferido e código/nome/município coincidindo com CAOP; ambas as alternativas Google têm bounds dentro dessa única freguesia, sem partial_match. Não se usou ponto representativo como prova de endereço. Os 44 controles tiveram identidade oficial conferida no INE; concordância estrita de nomes Google foi 30/44, sem inferir precisão de imóvel ou acurácia populacional. Pacote aceito contém quatro decisões, com revisor/evidência/SHA e vínculo ao snapshot/CAOP/política.

**Run vigente**: `013-google-20261128T2155`, completed, consumindo `.data/enrichment/idealista/2026-11/013-google-pilot-propagated/accepted.json` offline. Resultado 23.062 com concelho, 20.564 com freguesia (89,17%), 2.498 sem aceite. A freguesia recuperada tem quatro elegíveis e continua sem mediana própria. Para reconstruir sem perder as quatro atribuições, passar esse pacote com --enrichment; usar run_id novo, nunca promover agosto. Mesma origem fixada 20261128T172756962282Z-6cffd806.

Prova privada `013-google-final-proof.json`: 15 caminhos promovidos conferidos, 3.040 arquivos protegidos e 381 externos inalterados, igualdade de critérios não dependentes validada pelo coordenador, 36 tabelas do catálogo com contagens corretas e views finais após remoção do candidato. Relatórios principal/JSON/CSV e do piloto atualizados apenas com agregados.

T048 corrigiu gargalo real da exportação: não usar LocalStorage.list_keys por resposta, porque ele varre todo .data, inclusive os temporários grandes do pytest. LocalStorage.local_path(key).exists mantém confinamento e comparação imutável. A exportação lenta foi interrompida de forma controlada e retomada no mesmo ledger/cache; contador permaneceu 100, todos os 100 hashes/manifests foram conferidos, sem rede adicional.

Validação final: 909 testes passaram em 1020,70 s, 12 avisos conhecidos do pandas; após a otimização de I/O, 32 focados em 8,40 s; Ruff/model_docs e 13 travas íntegros. T038/T039 e US4 concluídos. Entrega Git/PR/CI remoto/scan continuam sujeitos à autorização própria; não declarar Implementada enquanto esse checklist estiver aberto. Configuração versionável disabled; políticas executadas privadas permanecem seladas para conservar hashes e cache.

## Decisão posterior do autor — não adoção

Após avaliar o baixo ganho, o autor encerrou novas consultas externas e aceitou as 2.498 ausências explícitas de freguesia (10,83%). Preservar as quatro atribuições já validadas e todo o lake vigente. Política ativa disabled/no_budget/teto vazio, sem aprovação para novas chamadas; políticas e orçamento anteriores são históricos. A decisão não altera a permissão geral de uso/armazenamento Google, Routes, chaves ou configuração da nuvem. Detalhes e prova de zero chamadas/lake inalterado em [decisão vigente](idealista-enriquecimento-externo-nao-adotado-2026-11-28.md) e `.data/reprocess/idealista/013-enrichment-closure-proof.json`.
