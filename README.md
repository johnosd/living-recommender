# living-recommender

Plataforma web que recomenda **onde morar em Portugal**, município a município e, dentro de cada município, freguesia a freguesia. A recomendação se baseia no orçamento de aluguel e nas preferências de cada pessoa.

> **Status:** implementação em andamento. A coleta da CAOP (em disco local ou em um bucket S3), as dimensões territoriais Bronze/Silver e a coleta do Pordata e do INE, com o staging de observações municipais e o relatório de cobertura, já estão disponíveis; veja como executar e visualizar a base no [guia de coletas](.docs/runbooks/coletas.md). A arquitetura e o roteiro estão em [.docs/plano_plataforma_recomendacao_portugal.md](.docs/plano_plataforma_recomendacao_portugal.md).

*English summary: a public, anonymous, bilingual (PT-BR/EN) web app that ranks Portuguese municipalities (and their parishes) according to each user's rent budget and weighted preferences. Data is processed monthly on AWS, and recommendations are computed in the browser and rendered as an infographic. Status: implementation in progress; CAOP, Pordata and INE collection (local or S3) and municipal staging are available.*

---

## Como funciona

O pipeline já dispõe de **exportação estática local da Gold**: contrato JSON Schema offline,
pacotes imutáveis por conteúdo, dados municipais e freguesias por município, com validação e
ativação/retorno explícitos. Veja o [runbook de exportação](.docs/runbooks/exportacao_gold.md) e
o [contrato com exemplos sintéticos](packages/contracts/README.md). Essa entrega prepara os dados
para o futuro recomendador; publicação em nuvem e site/ranker permanecem etapas posteriores.

1. A pessoa informa **quanto pode pagar de aluguel** e a tipologia desejada (T0–T4+).
2. Escolhe a **preferência de clima** (ameno, quente ou fresco) e, para cada categoria (cultura, economia, emprego, educação, população, comunidade estrangeira, saúde, segurança, distância a capitais…), define:
   - **não importa**;
   - um **peso** de 0 a 5;
   - uma **faixa de valores** aceitável, usada como filtro eliminatório.
3. O sistema aplica essas preferências sobre uma **base vigente já processada** e mostra o resultado como **infográfico**: mapa, os melhores municípios, por que cada um foi recomendado, comparação com a média de Portugal, aluguel em relação ao orçamento, clima mês a mês e distâncias.
4. Ao abrir um município, a pessoa vê as **freguesias** ordenadas pelos mesmos critérios. Cada indicador informa se é próprio da freguesia ou herdado, e de que nível veio (no aluguel, do município, do distrito ou da região).

Não é preciso criar conta. As preferências ficam só no navegador e podem ser compartilhadas por URL.

## Princípios

- **Sem dados inventados.** Indicador ausente aparece como ausente; amostras pequenas são sinalizadas; cada número traz fonte e período de referência.
- **Explicável.** O score é uma média ponderada transparente, e a metodologia é pública.
- **Privacidade por padrão.** Sem cadastro, sem rastreamento; as preferências não saem do dispositivo.
- **Custo mínimo.** A meta é operar com menos de US$ 10/mês na AWS. O site é estático, e o processamento roda só uma vez por mês.

## Arquitetura (resumo)

```mermaid
flowchart LR
  F[Fontes públicas e anúncios] --> C[Coletores: Lambda / upload manual]
  C --> R[(S3 raw)]
  O[MWAA Serverless] -. orquestra .-> C
  O -. orquestra .-> T
  R --> T[dbt Core + DuckDB em ECS]
  T --> P[(S3 published/vN)]
  P --> CDN[CloudFront]
  CDN --> W[Site estático: ranking no navegador]
```

| Camada | Tecnologia |
|---|---|
| Orquestração | Amazon MWAA Serverless (Apache Airflow) |
| Coleta | AWS Lambda (Python); CLI de upload para coletas manuais |
| Armazenamento | Amazon S3 (raw imutável → bronze/silver/gold em Parquet → JSON publicado) |
| Transformação | dbt Core + DuckDB em ECS Fargate |
| Frontend | React (exportação estática), MapLibre GL, i18n PT-BR/EN |
| Recomendador | Biblioteca TypeScript pura, guiada por um catálogo de critérios |
| Infraestrutura | Terraform; GitHub Actions com OIDC |
| Laboratório | Databricks Free Edition (exploração, Spark e ML, fora da produção — ver [ADR-001](.sdd/adr/ADR-001-duckdb-producao-databricks-laboratorio.md)) |

Detalhes, alternativas e riscos estão nas seções 4 a 13 do [plano](.docs/plano_plataforma_recomendacao_portugal.md).

## Fontes de dados

| Fonte | Uso | Nível |
|---|---|---|
| CAOP (DGT) | Limites e códigos oficiais de municípios e freguesias | Município / freguesia |
| Pordata / INE | Cultura, economia, emprego, salários, educação, população, saúde, segurança, migração, rendas medianas de novos contratos (INE) | Município / freguesia (rendas, onde houver) |
| AIMA (condicional) | Estrangeiros residentes por nacionalidade (comunidade brasileira e lusófona) | Município, se disponível |
| SNS Transparência (condicional) | Utentes sem médico de família | ACES, herdado pelos municípios |
| Censos 2021 (INE) | População e faixas etárias | Freguesia |
| Open-Meteo Histórico (`era5`); WWO como fallback futuro | Coleta diária municipal de 24 meses; score e extremos em etapa futura | Ponto representativo da CAOP |
| Anúncios de arrendamento (Idealista) | Aluguel pedido, **só agregado** (mediana, P25–P75, n) | Município / freguesia; distrito e região como referência herdada |
| Wikipedia | Texto descritivo dos municípios (CC BY-SA, com atribuição) | Município |
| Google Routes API (carro) | Tempo e distância de carro até polos fixos, calculados uma vez; a distância em linha reta não usa API | Município |

Os anúncios são coletados manualmente, uma vez por mês e em baixa frequência, até a integração com a API oficial do Idealista, já solicitada. Nenhum anúncio individual é publicado. Licenças e regras de uso de cada fonte estão nas seções 3.4 e 5 do plano.

**Atribuições:** CAOP: Fonte: Direção-Geral do Território (DGT), CAOP2025, licença CC-BY-4.0. INE: Instituto Nacional de Estatística, IP – Portugal, licença CC BY 4.0 (cite o indicador e o período). Pordata: os Termos Legais não concedem licença de reutilização; a coleta é um risco aceito pelo autor e nenhum dado dessa fonte é redistribuído (detalhes em [guia de coletas](.docs/runbooks/coletas.md)). O catálogo de fontes, com URLs, versão e licença, é o [config/sources.yml](config/sources.yml).

Para executar as coletas disponíveis (CAOP, Pordata e INE) e o staging de observações, consulte o [guia de coletas](.docs/runbooks/coletas.md).

A spec 008 acrescenta os comandos locais `collect_wikipedia` e `build_wikipedia`:
artigos em português para os 308 municípios, com correspondência curada por DICO,
revisão e originais imutáveis, introdução, seções, tabelas e referências. A ligação
inglesa e o QID são metadados. O preparo é offline e exige cobertura sem falhas;
uma tentativa recente incompleta continua visível mesmo havendo base anterior.
Os textos têm licença CC-BY-SA-4.0 e atribuição aos contribuidores; fornecem contexto
enciclopédico e não substituem indicadores oficiais. Comandos, retomada e níveis de
prova estão no [guia de coletas](.docs/runbooks/coletas.md#wikipedia-textos-municipais-spec-008).

A ingestão climática da spec 003 oferece `collect_open_meteo` (308 municípios, retomada por cota, sem chave) e `build_climate` (staging diário, cobertura de lacunas e divergência dos pontos). São 13 variáveis de 2024-11-01 a 2026-10-31, preservando nulos e o dia local. O plano gratuito é restrito a uso não comercial, risco aceito pelo autor; atribuição Open-Meteo/ERA5 acompanha os registros. A verificação local, a coleta real e o CI remoto são registrados separadamente no [guia de coletas](.docs/runbooks/coletas.md).

Para coletar sem intervenção nas renovações de cota: `uv run --locked python -m pipelines.cli.collect_open_meteo --local --continuous`. Esse modo salva checkpoints a cada 10 municípios, aguarda o prazo do servidor e repete falhas temporárias com espera exponencial. Ctrl+C encerra com progresso salvo; erros permanentes exigem correção. Ao concluir, rode `uv run --locked python -m pipelines.cli.build_climate --local`.

O comando mantém a configuração do catálogo lida no início. Alterações de modelo, janela ou variáveis passam a valer na próxima execução, que recoleta os municípios incompatíveis.

A coleta real e o build locais foram concluídos: **308/308 municípios, 2.922.920 observações e nenhuma lacuna nas 13 variáveis**. Alertas dos pontos e evidências de validação estão no guia de coletas; os dados reais permanecem fora do Git.

A spec 004 entrega a **correspondência de freguesias 2013→2025**, necessária para qualquer indicador por freguesia do Censos 2021. `collect_parish_crosswalk` baixa as duas planilhas oficiais do INE (antes de 2013 → 2013, e antes de 2013 → as 302 freguesias repostas em 2025) e `build_parish_crosswalk` as encadeia numa tabela de pares com a natureza da relação (um-para-um, um-para-muitos, muitos-para-um, muitos-para-muitos) e os sinais de herança, origem parcial, nome e município alterados. **Não há repartição de valores**: a herança é só um sinal. Um gate reprova a promoção se a `dim_parish` não for coberta por inteiro. Os comandos e o que fazer numa reprovação estão no [guia de coletas](.docs/runbooks/coletas.md); a licença das planilhas ainda precisa de confirmação.

A spec 005 entrega a **importação de snapshots manuais do Idealista**. A coleta
permanece no `IdealistaScraper`; `import_idealista_snapshot` copia a pasta indicada
para raw com manifest, período e hashes, e `build_idealista` produz ocorrências Bronze,
anúncios únicos Silver e relatórios de cobertura/duplicatas após testes dbt.
O snapshot **2025-08** foi importado e construído localmente: 324 JSON, 17.472
ocorrências, 16.117 IDs únicos, amostra em 255 municípios e 189 anúncios regionais
das ilhas, preservados sem município inventado. Não são preços atuais. Os dados
individuais ficam em `.data/`, fora do Git e sem publicação. Comandos, regras e
limites de evidência estão no [guia de coletas](.docs/runbooks/coletas.md#idealista-importar-extração-manual-spec-005).

Na auditoria de 2026-11-17, os dados externos estão em
`J:/IdealistaScraper/.data/municipios/{YYYYMM}`. `Bases/202508` permanece como
origem histórica no manifest antigo; o bruto importado foi preservado.

A spec 007 adiciona suporte à hierarquia explícita do exportador atualizado e
um relatório descritivo local. No formato novo, município vazio mantém o anúncio
regional, evitando confundir distrito e cidade homônimos. Freguesias usam a CAOP
e sinônimos explícitos; o formato antigo continua aceito. O lote **2026-11** tem
**74 JSON e 18.059 anúncios únicos**, com amostra atribuída a **54/308 municípios**
(42 com n ≥ 10) e **6.371 anúncios regionais**. Consulte o
[relatório do lote](.docs/reports/idealista-2026-11.md) para cobertura, qualidade,
tipologias e preços pedidos. A mediana do lote não representa uma mediana nacional.
Nenhum anúncio individual foi publicado.


A spec 009 acrescenta a **mobilidade**: a distância dos 308 municípios até 7 polos (Lisboa, Porto e os aeroportos LIS, OPO, FAO, FNC e PDL), em **linha reta** (sem API) e de **carro** (Routes API do Google, cálculo único). `collect_mobility` só estima por padrão; gastar exige `--execute`, a confirmação do número de elementos, um teto e a chave, que fica em `.env` e nunca no Git. `build_mobility` monta o staging (`ok`, `sem_rota`, `falha`, `pendente`) e os relatórios de cobertura. O transporte público ficou fora (ADR-004). Os tempos de carro levam a atribuição "Tempos de viagem: Google" e têm uso e armazenamento confirmados pelo autor. A coleta real ainda não foi feita: faltam conferir as coordenadas dos aeroportos e o preço. Passo a passo no [guia de coletas](.docs/runbooks/coletas.md#mobilidade-distancia-e-tempo-de-carro-até-os-polos-spec-009).

A spec 010 dá **visibilidade ao modelo de dados**: o [modelo de dados](.docs/modelo_de_dados.md) (diagrama de relacionamentos e dicionário, gerado dos `schema.yml` do dbt e conferido no CI), um catálogo DuckDB local para consultar o lake e o site do `dbt docs` com o lineage. Os comandos estão no [guia do modelo de dados](.docs/runbooks/modelo_de_dados.md).

| Comando | Gera |
| --- | --- |
| `uv run --locked python -m pipelines.cli.model_docs` | `.docs/modelo_de_dados.md` (`--check` no CI) |
| `uv run --locked python -m pipelines.cli.lake_catalog --root .data` | `.data/catalog.duckdb`, para DuckDB UI ou DBeaver |
| `uv run --locked python -m pipelines.cli.dbt_docs_site --root .data [--serve]` | site local do `dbt docs` com lineage |

A spec 011 cria a **camada Gold**. São 8 tabelas em `lake/gold/`:

- o perfil municipal e o de freguesia, com cada valor trazendo fonte, período e licença, e cada ausência trazendo
  o motivo;
- o aluguel descritivo do Idealista, com outliers por IQR e mediana só com n ≥ 10;
- o clima mensal, com o TCI do legado;
- o mart de qualidade;
- o **catálogo versionado de critérios** (`config/criteria.yml`), que alimenta o recomendador.

Um critério disponível sem dado falha o build. Comando: `uv run --locked python -m pipelines.cli.build_gold --local --root .data`. Detalhes no [guia de coletas](.docs/runbooks/coletas.md#build-gold-indicadores-e-catálogo-de-critérios-spec-011).

A spec 012 leva o **aluguel por distrito e por região** à Gold (mais 2 tabelas). O município sem 10 anúncios próprios usa a referência do distrito (ou ilha) e, se faltar, da região do Idealista, sempre **marcada como herdada** (`origin_level`); a freguesia segue a mesma cadeia. Com o snapshot de 2026-11, os 308 municípios têm a mediana de aluguel de todas as tipologias juntas (42 próprios, 266 herdados); em T0 e T4+, 19 continuam sem valor, porque nenhum nível tem 10 anúncios.

Para olhar os dados, há o notebook [`analytics/notebooks/explorar_gold.ipynb`](analytics/notebooks/explorar_gold.ipynb): `uv run --group notebook jupyter lab`.

Para conferir as dez bases Gold e as dimensões, use [`validar_gold.ipynb`](analytics/notebooks/validar_gold.ipynb): consultas parametrizadas, 32 verificações de consistência, cobertura, aluguel próprio/herdado, clima e proveniência. O notebook lê os Parquet existentes, compara seus hashes antes/depois e é entregue sem resultados reais embutidos.

## Roteiro

| Fase | Entrega | Estado |
|---|---|---|
| 0 | Higiene do legado e fundação do repositório | A fazer |
| 1 | Fundação AWS (Terraform, orçamento, OIDC) e PoC do MWAA Serverless | A fazer |
| 2 | Dimensão territorial e coletores das fontes públicas | A fazer |
| 3 | Modelagem dbt (municípios e freguesias) com testes de qualidade | A fazer |
| 4 | Recomendador e site com resultado infográfico | A fazer |
| 5 | Operação mensal, rollback e medição de custo | A fazer |

Marco intermediário: uma **v0 só com municípios** publicada por volta da semana 12–14. O drill-down por freguesia entra como v1.1. Itens posteriores ao MVP: API oficial do Idealista, modelo de ML de aluguel em escala nacional, API dinâmica.

## Estrutura do repositório

Estado atual:

```text
.docs/                   plano de arquitetura e implementação
.planning/               fluxo de desenvolvimento SDD (templates, scripts, backlog, constitution)
.agents/                 skills do agente de desenvolvimento
.sdd/                     ADRs (adr/) e specs das features (specs/)
config/sources.yml       catálogo de fontes (CAOP, Pordata, INE, Open-Meteo, correspondência de freguesias, Idealista manual, Wikipedia, Google Routes)
pipelines/               coletores (CAOP, Pordata, INE, Open-Meteo, correspondência de freguesias, Idealista manual), storage local/S3 e CLIs (collect, load, build, view)
analytics/dbt/           modelos Bronze/Silver/Gold, seed de sinônimos de município e testes de qualidade
config/criteria.yml      catálogo de critérios do recomendador (spec 011)
tests/                   unitários, integração, contrato e fixtures sintéticas
.docs/runbooks/           guias de operação (coletas)
```

Dados gerados ficam em `.data/`, ignorada pelo Git. O lake segue `raw/` imutável → `lake/bronze/` → `lake/silver/` → `lake/gold/` (spec 011); ainda não há `published/`.

Estrutura prevista completa (seção 11 do plano), com o que ainda não existe:

```text
apps/web/                 site
packages/ranker/          biblioteca do recomendador
pipelines/                coletores, CLI de upload, workflows, imagens ECS
extension/idealista/      extensão de coleta manual
analytics/dbt/            modelos, seeds e testes
databricks/               laboratório Spark/ML, fora da produção (ADR-001)
infrastructure/terraform/ infraestrutura
config/sources.yml        catálogo de fontes
.docs/runbooks/            operação (ADRs ficam em .sdd/adr/)
```

## Como contribuir

O desenvolvimento segue um fluxo de *Spec-Driven Development* descrito em [.planning/README.md](.planning/README.md):

1. Decisões de arquitetura → ADR em `.sdd/adr/`.
2. Cada funcionalidade → `spec.md` → `plan.md` + `tasks.md` → implementação → convergência, em `.sdd/specs/`.
3. Ideias e bugs → [.planning/backlog.md](.planning/backlog.md).

**Ambiente local (Python).** Requer [uv](https://docs.astral.sh/uv/); o projeto usa Python 3.12 (`.python-version`). Na raiz do repositório:

```powershell
uv sync --locked
uv run --locked ruff check pipelines tests
uv run --locked python -m pytest -q --basetemp .pytest_tmp
```

Os testes não usam rede nem conta AWS; o S3 é simulado com moto. A coleta, o build e a visualização estão no [guia de coletas](.docs/runbooks/coletas.md). As instruções de Node e Terraform serão adicionadas quando esses componentes existirem.

**Regras básicas:**

- Nenhum segredo no Git. Credenciais ficam no AWS SSM Parameter Store ou em `.env` local, que o Git ignora.
- Mensagens de commit curtas, em inglês.
- Todo PR passa por lint, testes, testes dbt e `terraform plan` antes do merge.

## Origem

Este projeto evolui dois trabalhos anteriores do autor:

- **MPAlugueisLisboa** — TCC (2023) de previsão de aluguéis na Região de Lisboa. Dele vêm os processadores do Pordata, a pontuação climática e a análise exploratória.
- **IdealistaScraper** — extensão de navegador para coleta de anúncios de arrendamento.

O que é reaproveitado e o que é reescrito está na seção 3 do plano.

## Licença

A definir.


### Preparação dos Censos 2021 por freguesia

A spec 006 acrescenta coleta auditável de população total e faixas etárias, com prioridade para dados oficiais compatíveis com a CAOP2025. Bronze preserva contagens/metadados nativos e Silver distingue dado próprio, herdado ou ausente por observação. A cobertura inclui todas as freguesias da dimensão vigente; falhas técnicas impedem promoção. O [guia de coletas](.docs/runbooks/coletas.md) descreve os comandos e a recuperação. Percentuais, densidade e site ficam para as etapas seguintes; o resultado de aceite real está registrado no plano da feature.

Prova local real da spec006:3.259 freguesias,308 municípios e61.921 observações próprias (total+18 faixas),sem ausências;repetição201/201 unchanged,sem novos originais. Spec006 Convergida:35/35 itens,CI de qualidade e scan de segredos aprovados no [PR7](https://github.com/johnosd/living-recommender/pull/7) ([run43533480543](https://github.com/johnosd/living-recommender/actions/runs/43533480543),commit b82b8c8). Evidências e relatórios estão no [plano006](.sdd/specs/006-censos-2021-freguesia/plan.md) e no [guia de coletas](.docs/runbooks/coletas.md).

A prova local da Wikipedia (spec 008) cobriu **308/308 municípios**, com 7.028
seções e 248.931 blocos. A repetição verificou a fonte e retornou 308 unchanged,
sem novo bruto nem alteração do lake; os dados anteriores e o legado foram
preservados. Após a auditoria, a cobertura também inclui o nome oficial CAOP;
lock concorrente e exceções públicas foram corrigidos. Validação: 554 testes,
Ruff, cinco contratos, oito travas e dbt aprovados. A spec 008 está Convergida,
com 46/46 itens; quality e scan de segredos
aprovados no [PR #9](https://github.com/johnosd/living-recommender/pull/9),
[run 44834787238](https://github.com/johnosd/living-recommender/actions/runs/44834787238),
SHA auditado `1966665` (553 testes verdes/1 skip no Linux e sete builds isolados). Evidências
no [plano 008](.sdd/specs/008-ingestao-wikipedia/plan.md) e no guia de coletas.


### Idealista: revisão territorial e reprocessamento local

A [feature 013](.sdd/specs/013-idealista-reprocessamento-territorial/spec.md) acrescenta seleção da captura pelos recibos, auditoria territorial e reconstrução coordenada até Gold e catálogo, preservando as outras fontes. Novembro/2026 tem 23.062 anúncios com concelho e 20.564 com freguesia validada (89,17%). O piloto Google executou 100 consultas e incorporou quatro atribuições validadas por INE/CAOP; 84 consultas ambíguas e 15 candidatas ficaram sem aceite. A habilitação de Geocoding em cv2000-0 e o teto único de US$ 1 foram aprovados pelo autor: 104 tentativas totais, reserva estimada de US$ 0,832, faturamento efetivo pendente. A configuração padrão continua desabilitada. Consulte o [relatório do piloto](.docs/reports/idealista-piloto-013.md), o [runbook](.docs/runbooks/coletas.md) e o [quickstart](.sdd/specs/013-idealista-reprocessamento-territorial/quickstart.md).

**Decisão após o piloto:** o enriquecimento externo do Idealista foi encerrado pelo baixo ganho observado. As quatro correspondências já validadas são preservadas; os 2.498 anúncios sem freguesia (10,83%) permanecem explicitamente ausentes nesse nível, sem imputação, com concelho validado. Não ampliar o piloto nem realizar novas chamadas. A política está disabled/no_budget/teto vazio; evidências e autorização histórica ficam no pacote privado.

O [reprocessamento local de novembro/2026](.docs/reports/idealista-2026-11-013.md) está concluído com essa cobertura. Agosto/2025 conservou os valores originais, outras fontes foram preservadas e as 36 tabelas do catálogo definitivo foram consultadas após limpar o candidato. Falhas técnicas de ingestão continuam bloqueando. A feature 013 está **Convergida, 61/61 itens**, na [PR #16](https://github.com/johnosd/living-recommender/pull/16), empilhada sobre a feature 012: quality e scan de segredos aprovados no [run 46434103780](https://github.com/johnosd/living-recommender/actions/runs/46434103780), SHA `80fe705`, com 907 testes/3 skips esperados e builds offline até Gold. Evidências e limites no [plano da feature](.sdd/specs/013-idealista-reprocessamento-territorial/plan.md).
