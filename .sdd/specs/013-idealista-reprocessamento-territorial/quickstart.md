# Quickstart — 013

**Decisão vigente após o piloto:** enriquecimento externo encerrado pelo autor por baixo ganho. Aceitar as 2.498 ausências de freguesia (10,83%), preservando as quatro decisões já validadas e os 23.062 concelhos resolvidos. Configuração disabled/no_budget/teto vazio; os comandos de execução externa documentam a avaliação histórica, sem autorização ativa para nova chamada ou fallback. A reconstrução vigente pode ser repetida offline com o pacote aceito registrado abaixo.

Os comandos abaixo estão implementados e os cinco contratos passaram na execução. O piloto real continua sujeito aos gates; testes offline não o habilitam. Rodar a sequência real só depois das fases de código e testes, sem outra coleta/build concorrente e com clientes SQL/notebooks fechados na promoção.

## 1. Pré-requisitos e verificações

Na raiz `J:/living-recommender`, usar o ambiente do projeto por `uv run --locked`. O aviso de `VIRTUAL_ENV` apontando ao checkout antigo não exige editar configuração global nem limpar o ambiente: o uv já seleciona `.venv` deste checkout.

- Origem e registro somente leitura; confirmar hashes/contagens e espaço para candidato e backup de saídas. Não importar `.data` inteira nem mover/apagar `202611/backup`.
- Dimensões CAOP, tabelas das outras fontes e catálogo atuais preservados na baseline T001. Não executar coleta para resolver um insumo ausente sem escopo próprio.
- Baseline de agosto T002 em raiz isolada; comparações semânticas excluem novos campos de auditoria e timestamps, não diferenças de valor inexplicadas.
- Inspecionar journals pendentes antes de começar. Não apagar lock, candidato ou backup para contornar uma execução incerta.

```powershell
uv run --locked ruff check pipelines tests
uv run --locked python -m pytest tests/contracts/test_idealista_reprocess_contract.py -q --basetemp .data/tmp/013-contract
.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 013-idealista-reprocessamento-territorial -Json
uv run --locked python -m pytest -q --basetemp .data/tmp/013-full
uv run --locked python -m pipelines.cli.model_docs --check
```

No planejamento: cinco contratos vermelhos por NotImplementedError são esperados. No aceite de execução: todos devem estar verdes, inclusive as travas 005/007/010/011/012.

## 2. Importar somente a captura nova

```powershell
$sourceDir = 'J:\IdealistaScraper\.data\municipios\202611'
$collectionRecord = 'J:\IdealistaScraper\.data\municipios\registros\202611\0e7b5573-3f42-4808-96b4-e983e55b3a16.json'
Get-FileHash -LiteralPath $collectionRecord -Algorithm SHA256
uv run --locked python -m pipelines.cli.import_idealista_snapshot --local --root .data --directory $sourceDir --snapshot-month 2026-11 --collection-record $collectionRecord
```

Referência inspecionada: SHA do registro `21b359c0bafa68cc6d77bc6fab62fe99cc84184ea7e32a0bd040716e1ef1326e`, 307 arquivos, 23.062 ocorrências; os 74 arquivos do backup ficam excluídos. Mudança de origem requer nova conciliação, não forçar esses números.

Conferir cópias raw por hash, 306 completos/1 limitado/25 vazios, exclusões e manifest changed v2. Repetir o comando: unchanged, sem duplicar raw. Conservar o `source_run_id` retornado. `generatedAt` do registro não é instante individual dos anúncios.

## 3. Reconstruir Idealista, Gold e catálogo

```powershell
$sourceRun = Read-Host 'Informe o source_run_id conferido no retorno da importação'
$reprocessRun = '013-' + (Get-Date -Format 'yyyyMMddTHHmmss')
uv run --locked python -m pipelines.cli.reprocess_idealista --local --root .data --snapshot-month 2026-11 --source-run-id $sourceRun --run-id $reprocessRun
```

Conferir `completed`, hashes de outras fontes e origem, igualdade dos critérios não Idealista, outputs esperados, versão do catálogo e journal final. Abrir o catálogo e consultar Silver, Gold e metadados; deve continuar funcionando após a limpeza do candidato. Se existir cliente mantendo o catálogo aberto, fechar esse cliente e recuperar pelo journal, sem limpar dados.

Recuperação explícita, só para run interrompido identificado:

```powershell
uv run --locked python -m pipelines.cli.reprocess_idealista --local --root .data --snapshot-month 2026-11 --recover $reprocessRun
```

Testar em fixture falha na Gold, catálogo e entre renames, reentrada e encerramento inesperado; resultados antigos devem permanecer/ser restaurados. Essas injeções nunca são feitas sobre o lake real do usuário.

## 4. Compatibilidade e relatório

Preparar agosto/2025 em destino isolado com os insumos da baseline; usar o caminho legado sem registro e comparar contra T002. Não chamar o build histórico na raiz vigente. Exportar relatório agregado de novembro para `.docs/reports/idealista-2026-11-013.md` e associados, com reconciliação, cobertura por método, amostra própria/herdada e efeito sobre a normalização.

A listagem do Porto 1.190/1.228 continua limitada e os vazios referem-se somente à consulta. Preço pedido não é contrato; diferença de seleção não demonstra evolução do mercado. Nenhum anúncio/título/endereço/coordenada exata pode entrar nesses arquivos.

## 5. Piloto externo

```powershell
uv run --locked python -m pipelines.cli.enrich_idealista --root .data --snapshot-month 2026-11 --policy config/idealista_enrichment.yml --pilot-id 013-google-pilot
```

Preparação offline entrega a amostra privada e o pacote de revisão. Com disabled/no_budget, não há chamada e US4 permanece pendente. Antes de `--execute`, conferir finalidade de avaliação, atribuição, dados mínimos enviados, até 100 consultas/120 tentativas a 1/s, revisão territorial e teto financeiro aprovado. `max_cost=null` bloqueia; propor custo zero não autoriza preenchê-lo nem habilitar a política. Nenhum upgrade, compra ou fallback automático.

Usar `GOOGLE_CV20_API_KEY` do ambiente ou do `.env` deste projeto; o resolvedor existente só a acessa após os gates financeiros. Não imprimir conteúdo de `.env` nem ler a chave hardcoded do legado. O pacote T038 deve estar pronto e revisável antes de pedir o aceite que faltar. Depois, executar o mesmo comando com `--execute`, guardar prova real sanitizada e avaliar cada caso. Consultas sem resposta, falha técnica, ausência de correspondência e falta de evidência são estados diferentes.

Uso e armazenamento Google já foram confirmados pelo autor. Após revisão territorial independente, passar o pacote aceito à reconstrução com `--enrichment`. Nunca depender de rede dentro do rebuild. Um piloto que não recupera localização pode concluir a avaliação com diagnóstico; um piloto não executado ou com erro técnico não pode ser declarado sucesso.

**Execução real concluída em 2026-11-28**: autor aprovou US$ 1 e habilitar Geocoding em cv2000-0. As quatro recusas iniciais foram preservadas; após propagação, `013-google-pilot-propagated` concluiu 100 consultas válidas. Recuperações descontaram tentativas/reserva anteriores: total 104/120, reserva estimada US$ 0,832 e faturamento pendente. Não reiniciar ledger nem alterar política para contornar limites. Referência independente dos metadados INE 2025 confirmou uma união de freguesias, permitindo quatro atribuições; 84 consultas ambíguas e 15 candidatas sem validação ficaram sem aceite. A comparação de nomes administrativos não comprova endereço ou acurácia populacional. Ver `.docs/reports/idealista-piloto-013.md`.

Revisões e pacote aceito estão no diretório privado `013-google-pilot-propagated/`; o rebuild final `013-google-20261128T2155` terminou completed, com 20.564 freguesias validadas e 2.498 ausentes. Conferidos 15 caminhos promovidos, 3.040 arquivos protegidos, 381 de origem e 36 tabelas do catálogo após a limpeza do candidato. Para repetir **sem rede**, usar run_id novo e acrescentar ao comando da seção 3:

```powershell
--enrichment .data/enrichment/idealista/2026-11/013-google-pilot-propagated/accepted.json
```

Omitir o pacote produz apenas a resolução local anterior ao piloto. A configuração versionável continua disabled; a autorização financeira valeu apenas para este piloto. Exportação retomada pelo cache manteve 100 consultas na execução final e verificou 100 hashes/manifests. Validação: 909 testes, mais 32 focados após a otimização de I/O, Ruff/model_docs e 13 travas aprovados.

## 6. Gate de entrega

Contratos/regressões/lint/builds reais/documentação e travas verdes; evidências privadas dos dados e preservação; relatórios somente agregados; catálogo final consultável. CI remoto só pelo fluxo Git autorizado. Nenhum gate de hardware se aplica. Sem publicação; a única alteração de nuvem executada foi a habilitação de Geocoding em cv2000-0, expressamente autorizada pelo autor.
