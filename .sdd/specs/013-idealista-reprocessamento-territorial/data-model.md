# Data model — 013

## Snapshot registrado

Manifest v1 permanece compatível. O novo v2 mantém `files` somente para anúncios e acrescenta `collection`:

| Campo | Regra |
| --- | --- |
| `schema_version` | 2 para importação com registro |
| `snapshot_month`, `run_id`, `source_run_id` | mesmas semânticas existentes; importação unchanged referencia o run original |
| `files` | caminho relativo, raw key, SHA256, bytes e ocorrências de cada arquivo selecionado |
| `collection.raw_key`, `sha256`, `bytes` | cópia imutável do registro, separada dos arquivos de anúncios |
| `collection.session_id`, `generated_at_utc` | identidade e instante do registro, sem fingir instante de coleta individual |
| `collection.states` | contagem por completo, limitado, sem_anuncios; estados pendentes/falhos bloqueiam aceite |
| `collection.excluded_files` | exclusões reconhecidas, como backup, em ordem determinística |
| `snapshot_sha256` | hash canônico de fingerprint dos arquivos mais SHA256 do registro; algoritmo identificado por schema |

Registro bruto em `raw/source=idealista/snapshot=YYYY-MM/run_id=.../_collection_record.json`; esse objeto não entra em `files` nem em `records`. Mesmo conteúdo composto gera unchanged, sem duplicar raw. V1 conserva seu algoritmo de fingerprint. `validate_snapshot_manifest`, `latest_snapshot` e preparação aceitam ambos. Run de origem explícito permite reproduzir um lote sem depender de “último”.

## Resolução territorial

Nova Silver `idealista_territory_resolution`: uma linha por ocorrência × campo territorial avaliado. Chave: snapshot/run de origem, caminho, linha e campo. Uma resolução canônica de anúncio deve conciliar todas as suas ocorrências.

| Grupo | Atributos |
| --- | --- |
| Proveniência | source_run_id, snapshot_sha256, relative_path, source_row, listing_id, resolution_version, CAOP version |
| Decisão | field, declared_value, candidate_code, accepted_code, status, method, reason, evidence_ref |
| Enriquecimento | enrichment_run_id e query_id opcionais; accepted_at, reviewed_by quando houver revisão |

`status`: `declared_valid`, `recovered_validated`, `missing`, `candidate_unvalidated`, `ambiguous`, `conflicting`. Os dois primeiros podem produzir valores efetivos. Os demais nunca criam DICO/DICOFRE. Nome único por similaridade continua `candidate_unvalidated` até validação por evidência explícita. A tabela e candidatos individuais são privados.

Anúncios e ocorrências mantêm colunas atuais para compatibilidade e acrescentam `resolved_region`, `region_match_method`, `resolution_version` e referência ao enriquecimento. `source_region`, `source_subregion`, `source_municipality`, `source_parish` conservam o declarado. `dico`/`dicofre` continuam os códigos efetivos aceitos. A Gold usa `resolved_region` quando validada, senão o valor declarado válido; precisa conservar a distinção na proveniência. Dados legados sem essas colunas usam a regra anterior. Novas colunas não mudam automaticamente os resultados de agosto.

Seed nova `analytics/dbt/seeds/idealista_municipality_aliases.csv`: nome de município da fonte + sub-região/contexto normalizado → DICO e, excepcionalmente, DICOFRE, com motivo e evidência. Escopo exclusivo de metadados novos. Códigos e relações são validados nas dimensões usadas. Região recuperada usa relação da fonte comprovada, nunca NUTS por conveniência.

## Piloto

Política em `config/idealista_enrichment.yml`, sem segredo: provider, enabled, key_env, purpose, budget_status, max_cost/currency, max_queries, max_requests, requests_per_second, max_retries, approval_ref e selo da amostra. Uso/armazenamento Google confirmados pelo autor; account_mode, account_eligible, license_review e terms_checked_at são gates apenas do adaptador alternativo OpenCage. Padrão: disabled/no_budget, teto financeiro vazio. Chave somente em variável de ambiente `GOOGLE_CV20_API_KEY` ou mecanismo de segredo do operador; usar o mesmo resolvedor de chave do fluxo Google existente; não ler segredos do legado.

Arquivos privados em `.data/enrichment/idealista/YYYY-MM/<pilot_id>/`: seleção de amostra, consultas normalizadas, respostas sanitizadas, avaliações, decisões e resumo. Respostas privadas Google ficam em `raw/source=google_geocoding/run_id=.../`, com manifest e hashes. Nenhuma URL contendo chave ou título integral é registrada; query/resultados individuais nunca vão ao Git.

Chave lógica de cache: provedor, consulta normalizada, filtros territoriais, idioma, versão de normalização e versão da política de execução. Consulta idêntica não deve ser cobrada duas vezes por reexecução. Reservar tentativa em journal antes de enviar; timeout sem resposta conta como tentativa consumida e não autoriza replay ilimitado. Falha, sem retorno e sem evidência independente são estados distintos.

## Journal da reconstrução

`.data/reprocess/idealista/<run_id>/journal.json`: snapshot e hashes de insumos/regras, caminhos candidatos e backups, baseline protegido, catálogo/versionamento, fases e decisões de recuperação. Estados: `staging`, `validated`, `promoting`, `completed`, `rolled_back`, `recovery_required`. Registro de falha não é publicação.

Somente os diretórios Idealista, a nova resolução, as dez tabelas Gold vigentes e `catalog.duckdb` são promovidos. Relatórios agregados versionáveis são exportados depois de `completed`, sem dados individuais. Brutos/manifests imutáveis podem ser acrescentados antes; falha não apaga evidência nem os torna resultados derivados vigentes.

## Conciliações

- Soma de ocorrências = soma de `obtained` dos arquivos selecionados; ocorrências = únicos + repetições.
- Cada campo avaliado pertence a uma única situação; recuperado não altera o declarado.
- Herança não aumenta amostra própria; n mínimo e IQR seguem 011/012.
- Comparação das outras fontes exclui apenas metadados de processamento e versão global de catálogo quando mudarem por causa do aluguel; valores, cobertura e parâmetros dos critérios não dependentes devem ser iguais.
