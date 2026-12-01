# Modelo do pacote estático — 014

## Layout e identidades

`root` é raiz de dados local (padrão `.data`), não raiz do repositório. Dados existentes são somente leitura.

```text
root/
  .exports/runs/<run_id>/       # privado: snapshot, recibo, dbt, resultados, prova
  .exports/selection/<run_id>/  # privado: journal e resultado de seleção
  .locks/gold-export.guard     # lock entre exportação/seleção/recuperação
  published/
    current.json               # único ponteiro substituível, apenas por intenção explícita
    v<sha256>/                 # pacote aprovado imutável
      manifest.json
      criteria.json
      normalization.json
      quality.json
      territories/municipalities.json
      municipalities/indicators.json
      municipalities/rent.json
      municipalities/climate-monthly.json
      rent/district.json
      rent/region.json
      parishes/<dico>/territories.json
      parishes/<dico>/indicators.json
      parishes/<dico>/rent.json
```

`contract_version="1.0.0"`: formato aceito exato nesta versão do leitor; sem negociação por major apenas.
`catalog_version`: preservada, independente.
`data_version="v"+sha256(descritor)`: conteúdo completo e regras; não é contador de operações.

Cada JSON de dados é envelope `{contract_version,catalog_version,rows}`. Tipos de linhas por `$defs` no esquema. Não repetir data_version nos envelopes: evita circularidade; sua vinculação vem do manifest e do diretório. Arquivos obrigatórios globais sempre existem; para cada município, três partições de freguesias, inclusive arrays vazios quando nenhuma freguesia selecionada. Validador não aceita partição omitida, arquivo extra ou caminho alternativo.

## Mapeamento sem perda

| Gold de origem | Arquivo / chave única / ordenação de linhas |
| --- | --- |
| gold_criteria_catalog | criteria.json / criterion_id; preservar ordem original do catálogo como ordem de exibição |
| gold_criteria_normalization | normalization.json / criterion_id,level,variant |
| gold_data_quality | quality.json / criterion_id,level,variant |
| gold_municipality_indicator | municipalities/indicators.json / dico,criterion_id,variant |
| gold_parish_indicator | parishes/<dico>/indicators.json / dicofre,criterion_id,variant |
| gold_municipality_climate_monthly | municipalities/climate-monthly.json / dico,year_month |
| gold_rent_by_municipality_typology | municipalities/rent.json / dico,typology |
| gold_rent_by_parish_typology | parishes/<dico>/rent.json / dicofre,typology |
| gold_rent_by_district_typology | rent/district.json / district_or_island,typology |
| gold_rent_by_region_typology | rent/region.json / source_region,typology |

Todas as colunas Gold inspecionadas são obrigatórias no esquema de sua linha; valores originalmente nulos continuam nullable onde aplicável. Inventário de colunas é fixado em T002 com base nos modelos SQL atuais em `analytics/dbt/models/gold/`. Campo novo inesperado exige evolução explícita do mapeamento/contrato; nunca ignorar silenciosamente. Não introduzir compute do YAML no pacote.

Exceção de representação declarada: catálogo possui arrays JSON em texto somente em `levels,modes,options,reference_periods`; converter para arrays/objetos JSON, preservando ordem, null e conteúdo. `source_ids,dataset_ids,license_ids,attributions,usage_restrictions` são textos consolidados pelo produtor `_joined` e devem permanecer textos exatos, sem separar por delimitador. Reconciliação inverte somente a representação dos quatro campos JSON para comparar semanticamente. Não converter uma lista nula em vazia. Correção da exploração registrada em R-009 durante T004; nenhum contrato travado alterado.

Dimensões: somente allowlist `dico,dicofre,official_name,normalized_name,district_or_island,autonomous_region,parish_type,area_km2,caop_version,source_run_id,reference_period,license_id,collected_at_utc,processed_at_utc`, com campos específicos de cada nível; opcionais de proveniência ausentes na fixture são omitidos. Campos extra na dimensão são inventariados no recibo privado e excluídos por allowlist explícita. Sem geometrias/latitudes/longitudes. DICO string regex ^[0-9]{4}$; DICOFRE ^[0-9]{4}[0-9A-Z]{2}$, prefixo e relação com pai obrigatórios. Não preencher zeros automaticamente. Nomes de distrito/ilha e região da fonte permanecem textos separados, sem alegar código oficial para região da fonte.

## Indicadores e referências

Preservar todos os campos de indicador, inclusive `origin,origin_level,value_status,missing_reason,territorial_inheritance` (este último só freguesia), `processed_at_utc` e proveniência. Acrescentar:

```json
{"origin_reference":{"level":"distrito","territory":"Aveiro","criterion_id":"custo_aluguel_mediana","variant":"T2"}}
```

Referência é null para próprio/ausente. Herdado exige objeto e correspondência exata. Para origem município/freguesia, territory é DICO/DICOFRE; para distrito/região, identidade textual da tabela de aluguel correspondente. Para aluguel, criterion_id define a medida: custo_aluguel_mediana → rent_median/n_eligible; custo_aluguel_m2 → eur_m2_median/n_eur_m2. Origem por município/freguesia também deve conferir estatística própria adequada. Herança não aluguel aponta ao indicador municipal. Censos territorial_inheritance é preservado separadamente, sem inventar qual freguesia histórica originou a observação.

Pendentes permanecem no catálogo/qualidade sem observações artificiais. Zero por convenção, zero observado, null com motivo, insuficiência e herança permanecem distintos. Unidades permanecem do indicador; não padronizar escala nem arredondar.

## Clima e unidades

Preservar colunas e nulls do mart. Manifest registra mapa estável de unidades: temp_mean/temp_max_mean/temp_min_mean °C; precip_total mm/mês; sun_hours_mean h/dia; wind_mean km/h; humidity_mean e extreme_days_pct %; valid_days e *_days dias; cid/cia/p_index/s_index/w_index pontos; tci índice 0–100. year_month AAAA-MM; window_start/end ISO date. Fontes/períodos variáveis são permitidos. Dados mensais somente município; não criar clima mensal por freguesia.

## Manifest e recibo privado

Manifest fechado: `contract_version,catalog_version,data_version,export_rules_version,rules_digest,inputs,files,quality,climate_units`.
Inputs: 12 itens com `id,sha256,bytes,rows`, ids lógicos das tabelas, nunca caminhos absolutos. Files: `path,sha256,bytes,rows,table`; contagem de linhas sem envelope. Manifest não inventaria a si próprio. Quality: status pass, ids dos testes dbt executados e ids de verificações 014, sem tempos/run_id. Rules_digest cobre esquemas, mapeamentos, módulos exportadores e regras dbt selecionadas; registro privado detalha arquivos/hashes. Ver algoritmo de identidade em logic/exportacao.md.

Recibo privado da captura: formato versionado, run_id, hashes/relações dos insumos, caminhos relativos confinados, snapshot copiado, identidade de processamento, versões CAOP/catálogo, resultados dbt e checagens, fingerprints de regras. Nenhum recibo fornecido pelo usuário é confiável sem revalidar hashes, schema e qualidade. Comandos não aceitam caminho arbitrário fora de `root/.exports/runs`.

Current: `contract_version,data_version,manifest_sha256,operation_id,previous_version`. Journal privado: estado prepared/committed/aborted/recovery_required, ponteiros before/after e hashes, operação, versão alvo e eventos. Operação repetida conserva current byte a byte; histórico não é apagado. Aprovação é validação técnica local, não autenticação/assinatura de terceiro.

