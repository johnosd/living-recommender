# Algoritmo de captura, fidelidade e identidade

## Captura somente leitura

1. Validar root/paths e run_id; recusar symlink, junction/reparse, arquivos com hardlinks e saída dentro de insumo protegido. Lock gold-export e guard Idealista existente na captura/exportação para não disputar com o coordenador 013. Não alterar o helper 013 nem suas travas.
2. Selecionar exatamente `lake/gold/<10 GOLD_TABLES>/data.parquet` e `lake/silver/dim_{municipality,parish}/data.parquet`. Não ler anúncios/brutos nem clonar o lake inteiro. Criar cópias reais (sem hardlink) na área privada do run, preservando originais.
3. Comparar inventário, SHA256 e tamanho antes/depois da cópia; conferir metadados/stat e hashing estável, conjunto de arquivos e regras. Verificar nas tabelas não vazias única catalog_version e único processed_at_utc comum não vazio; tabela vazia só é válida quando schema/qualidade/catálogo não exigirem observações nela, sem fabricar linha para carimbar versão. Dimensão CAOP compatível por versão/relações. Mudança durante leitura reprova input_changed; nunca aceitar mistura só por catálogo igual.
4. Verificar unicidade/cobertura, filhos/pais, proveniência, qualidade, referências e amostras usando cópias. Criar DB DuckDB isolado com views das dez cópias; executar `dbt test --project-dir analytics/dbt --profiles-dir analytics/dbt --target local --select tag:gold`. Variáveis CAOP_DUCKDB_PATH, OBS_SILVER_DIR, DBT_TARGET_PATH e DBT_LOG_PATH apontam só para o run; DBT_STORE_FAILURES=false e DBT_SEND_ANONYMOUS_USAGE_STATS=false. O Core instalado não aceita --no-store-failures; manter configuração false e conferir que não existe override store_failures_as/hook de escrita. Não executar run/build. Conferir manifest/run_results e exigir todos os testes selecionados executados/pass. Testes singular/generic devem resolver views na base isolada; não acessar catalog.duckdb. Nenhuns hooks/downloads/instalação de extensão em runtime. A ligação de views já passou 129/129 testes no experimento sintético do plano; manter essa prova como integração em T012, nunca substituir por rebuild do lake.
5. Escrever selection.json privado com hashes e evidência; retorno Path. Recaptura exige outro run_id. Artefatos falhos permanecem diagnosticáveis em área privada, não aprovados.

## Geração

```text
validar recibo, regras e snapshot; rehash das 12 fontes vivas == recibo
criar candidato privado; ler Arrow com null bitmap (não pandas fillna)
validar campos/tipos/relações e serializar cada conteúdo por allowlist
acrescentar origin_reference e conferir origem, não escolher novo fallback
reler candidato; reconciliar todos os registros/campos com snapshot
validar pacote completo; rehash fontes vivas/regras == recibo
calcular descritor, data_version e manifest determinísticos
se published/data_version existe: exigir bytes/inventário integral equivalentes
  equivalente -> unchanged; diferente -> identity_collision, não sobrescrever
senão: mover candidato aprovado no mesmo volume para published/data_version
registrar resultado privado; não alterar current.json
```

Mudança viva depois do recibo é erro, mesmo que snapshot ainda esteja íntegro: exige recaptura explícita. Hashes finais detectam mudança nos intervalos verificados; não alegar detecção de alteração transitória que volte aos mesmos bytes nem transação global de escritores externos não cooperantes. O pacote lê somente snapshot comprovado; nunca combina fontes vivas ao longo da geração.

## Fidelidade e semântica

Arrow null → JSON null; float NaN/Inf não nulo → nonfinite_number. Conversão de escala/decimal/integer fora do domínio seguro é erro; não usar default=str nem preenchimento genérico. Ordem de colunas irrelevante, ordem de opções/categorias preservada. Não normalizar Unicode, nomes, códigos ou unidades. Todas as linhas/colunas Gold reconciliadas; metadados extras derivados explicitamente excluídos da comparação inversa.

Origem herdada não aluguel: indicador municipal correspondente, mesmo valor/proveniência. Origem aluguel: usar origin_level vigente, obter território em dimensão/hierarquia de gold_rent_by_municipality_typology; resolver linha exata por tipologia e medida; verificar valor, snapshot_month, source_id/license/attribution. Para município/freguesia origem própria, conferir estatística correspondente. Não percorrer cadeia para substituir inconsistência. Além do aluguel mediano, €/m² tem n_eur_m2>=10 na origem; as origens podem diferir. Quartis são próprios e só existem com n_eligible>=10. n_listings=n_eligible+n_outliers; contagens não negativas.

Qualidade disponível: expected = territórios daquele nível; own = origin proprio com valor; inherited = origin herdado por nível; missing = expected-own (inclui herdados). zero/older/stale contam somente próprios, outliers vêm das tabelas próprias por variante. Pendentes mantêm zeros e razão segundo Gold, não ganham linhas sintéticas. Reconciliação valida contadores, sem reescrever dados aprovados. Normalização é copiada, não recalculada nem aplicada.

## Identidade não circular

JSON canônico do produtor: UTF-8 sem BOM; ensure_ascii=False, sort_keys=True, separators=(',',':'), allow_nan=False, newline final única. Arrays ordenados pela chave da tabela, salvo ordem de exibição do catálogo e arrays internos. Leitor rejeita chaves JSON duplicadas e constantes NaN/Infinity.

Descritor = manifest sem data_version. Inclui contract_version, catalog_version, export_rules_version, rules_digest, inputs, files, quality, climate_units. Inputs/files ordenados por id/path. Todos os hashes completos SHA256 lowercase. data_version='v'+SHA256(bytes canônicos do descritor). Manifest final inclui data_version; ponteiro guarda SHA256 do manifest completo. Sem autochecksum do manifest nele próprio.

Operação/run_id/horários de tentativa, paths privados e tempos dos testes dbt só nos resultados privados. Mesmos insumos/regras → todos os bytes do pacote idênticos. Carimbos de processamento das fontes pertencem ao conteúdo, não ao horário da tentativa de exportação.

## Validação independente

validate_package não precisa de lake/recibo privado: verifica schema compatível, identidade, inventário exaustivo, hashes/tamanhos/linhas, unicidade/referências, contadores e amostras. Não confundir isso com nova prova de equivalência ao lake: a geração registra reconciliação e hashes dos inputs. Revalidação não roda dbt nem serviços externos. Pacote inválido nunca recebe aprovação local por mera presença da pasta.

