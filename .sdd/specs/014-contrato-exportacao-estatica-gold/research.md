# Pesquisa técnica — 014

Data: 2026-12-01. Exploração somente leitura do lake; nenhuma exportação real nesta etapa.

## R1 — Contrato executável sem runtime novo

**Decisão:** JSON Schema Draft 2020-12 em `packages/contracts/gold-v1.schema.json`, com `$defs` por entidade/envelope. Usar `jsonschema.Draft202012Validator`, sem resolução remota; referências internas apenas. Tornar `jsonschema>=4.26,<5` dependência direta em T001: 4.26.0 já está no lock como transitiva. Não atualizar outras dependências.

**Justificativa:** honra ADR-002 D6 e permite consumidor independente. Esquema valida tipos/estados; validação de pacote complementa com integridade, unicidade e relações. `iter_errors` fornece caminhos para diagnósticos. Schema desconhecido não é baixado nem adaptado.

**Alternativas consideradas:** TypeScript/Ajv agora introduziria runtime sem consumidor implementado; Pydantic somente não entregaria contrato independente; validador JSON Schema artesanal repetiria biblioteca já disponível.

Documentação primária consultada via Context7: [python-jsonschema/referencing](https://github.com/python-jsonschema/jsonschema/blob/main/docs/referencing.rst). Versão instalada conferida: 4.26.0.

## R2 — Provar qualidade sem reconstruir a Gold

**Decisão:** copiar apenas as dez tabelas Gold e duas dimensões selecionadas para área privada; conferir hashes antes/depois e identidade comum de processamento. Criar DuckDB temporário com dez views `main.gold_*` apontando para as cópias. Rodar os testes existentes via `dbt test --select tag:gold`, com `OBS_SILVER_DIR` apontando para as dimensões copiadas e todos os artefatos na área privada. Exigir seleção não vazia e todos os resultados pass, sem warn/error/skipped. Registrar também as verificações próprias da 014, sem alterar modelos antigos.

**Justificativa:** `build_gold` remove seu candidato e os resultados dbt ao terminar; não pressupor run_results histórico persistente. Testar relações já existentes não executa modelos nem recalcula indicadores. O novo recibo liga testes, regras e hashes ao conjunto copiado. Carimbo comum é necessário, mas não suficiente: relações, contagens e valores herdados também são conferidos. Não afirmar identidade histórica da execução apenas pelo timestamp.

**Alternativas consideradas:** reconstruir Gold viola escopo/preservação das quatro atribuições; confiar só em `catalog_version` ou relatório antigo não identifica os arquivos atuais; executar dbt contra `catalog.duckdb` vigente arrisca escrita em dado protegido.

Documentação: [dbt test](https://docs.getdbt.com/reference/commands/test), [store_failures](https://docs.getdbt.com/reference/resource-configs/store_failures). Context7 serviu documentação atual porque não indexa 1.12. Experimento sintético no Core 1.12.6: --no-store-failures foi rejeitado como opção inexistente; remover a flag e manter DBT_STORE_FAILURES=false. Com DBT_SEND_ANONYMOUS_USAGE_STATS=false, banco isolado e fontes CAOP por Parquet externo, `dbt test --select tag:gold` passou **129/129**, zero warn/error/skip. Artefatos locais em `.data/014-plan-dbt-binding-455d8b56/target/run_results.json`. Não foi build de modelos nem exportação real. T012 transforma a ligação validada em teste de integração permanente. Configuração atual sem hooks/store_failures_as de escrita; revalidar antes de executar.

## R3 — Identidade completa e publicação local

**Decisão:** serialização determinística Python 3.12, JSON UTF-8, chaves ordenadas e separadores compactos; hash SHA256 completo; versões `v<64 hex>`. Hash abrange inventário de conteúdo, hashes dos 12 insumos e regras. Resultados/timestamps da tentativa ficam fora do pacote em `.exports/runs/`. Carimbos de processamento já presentes nas fontes são dados de proveniência preservados.

**Justificativa:** uma mudança de valor mensal pode não alterar normalização/catalog_version. Separar metadados operacionais evita gerar versão só por repetir comando. Não afirmar conformidade RFC8785: este é o algoritmo versionado do produtor Python, não uma obrigação de reserialização por consumidores.

**Alternativas consideradas:** versão sequencial dificultaria idempotência; hash só do catálogo perderia mudanças; hash do diretório com logs/timestamps de tentativa daria falsos novos conteúdos.

Documentação: [Python 3.12 json](https://docs.python.org/3.12/library/json.html), [os.replace](https://docs.python.org/3.12/library/os.html#os.replace). Consultada via Context7 (CPython v3.12.16). `allow_nan=False` e leitura estrita são obrigatórios. `os.replace` exige mesmo filesystem para este fluxo; garantias POSIX não substituem testes Windows de interrupção, concorrência e erro de compartilhamento.

## R4 — Herança e ausência no formato real

**Decisão:** preservar as linhas Gold e acrescentar `origin_reference` somente aos indicadores. Resolver identidade da origem por vínculos já presentes, sem calcular fallback novo. Manter estatísticas de aluguel exclusivamente próprias. `n_eligible` vale para renda mensal; `n_eur_m2` para €/m². Validar referências separadamente.

**Justificativa:** `areas.reference_levels` não troca a mediana própria pela herdada. Freguesias não têm colunas reference_level na tabela de estatísticas; sua cadeia está no indicador e no perfil municipal. `quality.missing = expected - own`, portanto inclui destinatários herdados; não somar missing+inherited como partição disjunta. Censos com `territorial_inheritance=inherited` pode continuar `origin=proprio`.

**Alternativas consideradas:** exigir n>=10 no destinatário elimina heranças válidas; preencher estatísticas próprias com referência muda significado; converter NaN indiscriminadamente em null oculta erro técnico. Arrow null é ausência; float não finito válido no Arrow é reprovação.

Evidência: `pipelines/gold/{areas,parish,quality,rent}.py` e contratos 011/012. Em 2026-12-01: dez Gold com catálogo 0abf4af0ca55, carimbo 2026-11-29T00:55:06Z; 308 municípios/3259 freguesias; current local ausente.

