# Research — 013

## R1. Seleção do lote e compatibilidade

**Decisão**: acrescentar `capture.import_capture` e `--collection-record` à CLI existente, mantendo a interface legada. Manifest v2 identifica anúncios e registro; v1 continua legível e conserva sua interpretação. Nenhuma filtragem pelo mês ou remoção da pasta externa.

**Justificativa**: `snapshot.import_snapshot` usa busca recursiva. A raiz nova contém 307 JSON e o backup contém 74; os recibos selecionam exatamente os 307 e conciliam 23.062 ocorrências. O registro precisa participar da identidade do snapshot porque mudar completude muda sua evidência mesmo sem mudar anúncios.

**Alternativas consideradas**: apagar/mover backup rejeitado por preservação; ignorar todas as subpastas rejeitado por quebrar agosto/2025; escolher arquivos pelo horário rejeitado por não provar pertencimento à execução.

## R2. Diagnóstico territorial atual

**Decisão**: correspondências explícitas, com contexto, em seed exclusiva dos metadados novos; similaridade apenas propõe candidatos. Não mudar a resolução legada por nome de arquivo/título.

**Evidência**: leitura com `TerritoryResolver` atual e dimensões locais: 23.035/23.062 ocorrências com concelho resolvido; 18.310 com freguesia resolvida; zero IDs repetidos no lote novo. Falhas: Calheta (Madeira), 19; Calheta (São Jorge), 2; Freixo Espada à Cinta, 1; Lagoa (São Miguel), 4; Luz, 1. São resultados do resolvedor atual, não validação independente de endereços.

**Justificativa**: Calheta e Lagoa são homônimos. `Luz` vem com `Sub-região=Santa Cruz da Graciosa` e concelho declarado como Luz; não aceitar o nome como município nem corrigir pelo nome isolado. O executor deve verificar o registro e a CAOP e registrar a correspondência, ou manter a preparação reprovada. Além dos campos vazios, há freguesias declaradas não reconhecidas.

**Alternativas consideradas**: limpar texto entre parênteses ou buscar freguesia globalmente rejeitados por homônimos; usar somente fuzzy matching rejeitado por falsa certeza.

## R3. Reconstrução coordenada e catálogo

**Decisão**: candidato privado por execução, cópia dos insumos necessários, builds atuais reutilizados, validação conjunta e promoção de lista explícita com journal e rollback. Leitores locais devem ficar fechados na promoção; não se promete transação instantânea entre vários arquivos.

**Justificativa**: `build_idealista` promove três diretórios; `build_gold` promove dez outros. Chamá-los diretamente na raiz vigente expõe Silver nova com Gold antiga. `_promote.promote_paths` trata diretórios e remove backups com `rmtree`, portanto não serve diretamente ao arquivo `catalog.duckdb`. O catálogo usa views sobre caminhos absolutos; eles devem apontar à raiz definitiva, não ao candidato descartável.

**Alternativas consideradas**: substituir `lake/` inteiro rejeitado por risco às outras fontes; hardlinks rejeitados por permitir escrita compartilhada; trocar o layout para ponteiro global rejeitado por migrar todos os consumidores fora do escopo.

## R4. Serviço do piloto

**Decisão vigente do autor (2026-11-28)**: usar Google Geocoding e armazenar os resultados, reaproveitando o processo anterior. A escolha substitui a preferência inicial por OpenCage. Não reabrir verificação de contrato/cache/persistência para o Google.

O script legado `J:/MPAlugueisLisboa/src/Geocoding/geocoding.py` foi localizado sem execução nem cópia de segredo: usava geocodificação por nome e gravação em CSV. O adaptador atual usa HTTPX, preserva alternativas/componentes/bounds/partial_match e descarta mensagens externas que possam expor segredo. A chave é resolvida pelo mecanismo existente do projeto, GOOGLE_CV20_API_KEY em ambiente/.env.

OpenCage permanece implementado como alternativa compatível, sem fallback automático. Nenhuma evidência comparativa de precisão foi obtida e nenhuma chamada real foi feita nesta adaptação.

## R5. Precisão e custo

**Decisão**: até 100 consultas distintas, até 120 tentativas HTTP incluindo retries, uma requisição por segundo, concorrência um, no máximo um retry por consulta dentro do teto global. Casos sem consulta útil são contados e não enviados. Não preencher amostra com dados inventados se existirem menos candidatos.

Amostra determinística: até 50 casos residuais com localidade/logradouro extraível, 25 casos com território conhecido e confirmação independente, 25 casos ambíguos ou conflitantes. Redistribuir vagas entre estratos disponíveis, registrar composição e seed. Medir aceitação, concordância independente, rejeição, ambiguidade, não avaliáveis, custo e ganho por nível. Não inferir acurácia populacional de uma amostra dirigida. Zero erro conhecido é requisito para promover uma associação, não promessa de taxa de erro populacional zero.

`confidence` do OpenCage mede extensão espacial, não correção. Avaliar alternativas, componentes, contexto e região de incerteza contra a CAOP; ponto sozinho não valida freguesia. GeoPandas exige CRS compatível no cruzamento. Consultas Context7: `/llmstxt/opencagedata_llms_txt` e `/geopandas/geopandas`; a versão pedida não estava indexada e foram servidos os documentos atuais. [Precisão](https://opencagedata.com/api#confidence), [cruzamento espacial](https://geopandas.org/en/stable/docs/user_guide/mergingdata.html).

**Teto autorizado em 2026-11-28**: autor selecionou explicitamente "Autorizar até US$ 1 neste piloto" após receber o pacote e a estimativa. Substitui a proposta inicial de custo zero. Não houve confirmação do saldo gratuito: consulta administrativa de identificação da chave retornou SERVICE_DISABLED para apikeys.googleapis.com, o que não comprova falha do Geocoding. Não habilitar APIs administrativas para contornar isso.

A [tabela oficial Google](https://developers.google.com/maps/billing-and-pricing/pricing), consultada em 2026-11-28, informa Geocoding a US$ 5/1.000 na primeira faixa paga e 10.000 eventos mensais gratuitos agregados por conta de faturamento. Sem presumir franquia, 120 tentativas dão até US$ 0,60 de tabela antes de tributos. Política reserva US$ 0,008 por tentativa (US$ 0,005 mais margem): até US$ 0,96 no limite do lote, dentro do teto US$ 1; interrompe antes de exceder o teto, inclusive em retries/reentrada. Estimativa não é fatura: custo efetivo permanece pendente de evidência. Impacto único máximo US$ 1 sobre as metas US$ 16,67/US$ 10, sem recurso recorrente, AWS, compra de plano ou fallback. Configuração versionável permanece disabled; execução usa cópia privada da política aprovada e presa à amostra.

## Fontes e verificação

Inspeção de código, schemas, fixtures, dimensões e origem feita em 2026-11-28, sem importar o lote real ou chamar geocoder. Fontes externas consultadas nessa data por Context7 e navegação oficial. Uso e armazenamento Google foram confirmados pelo autor; permanecem somente os limites gerais de execução, custo e precisão. A nota histórica de 2026-11-17 não foi usada como comprovação atual de licença, custo ou cobertura.
