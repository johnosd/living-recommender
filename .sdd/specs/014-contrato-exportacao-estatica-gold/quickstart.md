# Quickstart e aceitação local — 014

Estes comandos são o roteiro de aceitação. A execução concluída está documentada em
[evidência real-local](../../../.docs/evidencias/014-exportacao-gold-local.md); use novos IDs e raiz de prova ao repetir. Sem rede, chave, publicação em nuvem ou alteração de modelos Gold. Pré-requisitos: Python3.12, uv, dependências locked; .data contém dez Gold e duas dimensões coerentes. Filesystem local; espaço para duas cópias dos insumos selecionados, candidato e versões preservadas. Medir bytes livres/insumos antes; nenhuma limpeza automática de histórico.

## Verificações automatizadas

```powershell
uv sync --locked
uv run --locked ruff check pipelines tests
uv run --locked python -m pytest -q --basetemp .pytest_tmp/014-execute
uv run --locked python -m pipelines.cli.model_docs --check
.\.planning\scripts\powershell\check-contract-tests.ps1 -Slug 014-contrato-exportacao-estatica-gold
Get-ChildItem .sdd/specs -Filter contract-tests.lock -Recurse | ForEach-Object { & ./.planning/scripts/powershell/check-contract-tests.ps1 -Slug $_.Directory.Name }
```

Não executar `build_gold --root .data` para esta feature. O build de pacote é capture+generate+validate. Os testes dbt são disparados internamente sobre snapshot privado (ver logic/exportacao.md), sem construir modelos; se falharem, corrigir problema de exportação ou registrar inconsistência da entrada, preservando o lake.

US1 pode ser verificada antes de implementar a geração: `uv run --locked python packages/contracts/examples/gold-v1/read_example.py --package packages/contracts/examples/gold-v1/valid-package --dico 0101`. Esse consumidor sintético só lê o pacote/contrato e não importa o produtor Gold nem depende do lake.

## Gerar sem ativar

Usar identificadores inéditos; exemplo abaixo produz package/version pelo JSON de saída. Comandos implementados em T011.

```powershell
$export014Capture = uv run --locked python -m pipelines.cli.export_gold capture --root .data --run-id 014-manual-inputs | ConvertFrom-Json
$export014Package = uv run --locked python -m pipelines.cli.export_gold generate --root .data --selection $export014Capture.selection --run-id 014-manual-export | ConvertFrom-Json
uv run --locked python -m pipelines.cli.export_gold validate --package $export014Package.package
uv run --locked python -m pipelines.cli.export_gold demo --package $export014Package.package --dico 0101
uv run --locked python -m pipelines.cli.export_gold inspect --root .data
```

CLI devolve selection/package relativos ao cwd para reutilização, confinados à root sem paths privados absolutos nos arquivos publicados. Inspect pode mostrar no_current: ausência inicial esperada, não falha da geração. Confirmar que generate/validate não criaram/trocaram current. Demo identifica município/freguesia e mostra valor, unidade, período, fonte e origem; lê catálogo, normalização, aluguel, clima e qualidade, sem ranking. Medir tamanhos por arquivo e total, separando leitura municipal e maior partição de freguesias; sem SLA numérico inventado.

## Prova real de preservação e retorno

T018 entrega harness executável `tests/fixtures/gold/export_proof.py`:

```powershell
uv run --locked python -m tests.fixtures.gold.export_proof --root .data --proof-root .data/014-acceptance-local-001 --run-id 014-acceptance-001 --evidence-kind real-local
```

Harness recusa proof-root não vazio, links ou sobreposição com entradas; não modifica .data/published/current.json. Fluxo:
1. Inventariar/hachar todos os arquivos preexistentes protegidos (raw/manifests/lake/catalog.duckdb/enrichment e demais arquivos fora das áreas de saída declaradas), antes/depois. Relatório completo privado, sumário sanitizado versionável. Não ler/exibir valores de .env.
2. Capturar/exportar Gold real A; validar e reconciliar **todas** as linhas/campos das dez Gold/dimensões, arrays do catálogo semanticamente, valores/nulls exatos. Registrar versões/contagens/hashes/bytes/resultado dbt; repetir geração → unchanged.
3. Copiar pacote A integral para proof-root/published, validar cópia; a partir daqui toda ativação/fault-injection é isolada. Criar B a partir do seed sintético existente e do produtor em raiz **nova e isolada**, identificado como synthetic-demo. É permitido construir fixture; é proibido reconstruir/adulterar o lake real para fabricar B. Não alegar que B é outra captura de produção.
4. Aprovar B tecnicamente, preservar sua identificação sintética no relatório privado, copiar ao mesmo published isolado. Ativar A → B → rollback explícito A; conferir manifest SHA e todos os bytes de A recuperado, B preservado. Reativar A → unchanged.
5. Em cópias isoladas, tentar incompatibilidade, remoção/adulteração, duplicidade/orfandade com inventário recalculado, números não finitos, entradas mutantes, current ilegível, corrida/interrupções. Falhas conservam anterior ou exigem recuperação explícita conforme ponto de commit; nunca injetar erro no lake/published real.
6. Evidência separa: real-local (exportação/equivalência/preservação de A), synthetic-demo (origem de B), operações locais reais sobre A/B no sandbox e testes/CI. Sem evidência, SC-009 fica pendente. Se houver segunda Gold histórica íntegra já identificada, pode ser usada em lugar de B sintético, sem reconstrução nem nova coleta.

O relatório deve registrar condições/limites, comandos, commit, recibos, hashes de regras, cobertura, 4 associações preservadas pela igualdade dos dados, ausências e observações de espaço/tempo. Não copiar dados individuais ou logs privados ao Git.

## Ativação operacional explícita (quando necessária)

Com pacote já validado e versão escolhida:

```powershell
uv run --locked python -m pipelines.cli.export_gold activate --root .data --version $export014Package.version --run-id 014-manual-activate
uv run --locked python -m pipelines.cli.export_gold inspect --root .data
```

Retorno exige outra versão **já ativada anteriormente**, identificada. Não há retorno automático à pasta mais recente. Use `rollback --root .data --version <versão-anterior> --run-id <novo-id>`. Ausência de histórico é previous_missing; current inválido é current_invalid. Interrupção: `recover --root .data --run-id <id-da-operação-interrompida>`; verificar committed/aborted. Recovery_required pede diagnóstico, sem troca por adivinhação.

## Gates transversais

- Fonte vigente intacta, sem chamadas externas; custos novos de serviço US$0. Disco local medido; sem armazenamento em nuvem.
- Sem anúncios/chaves/coords de imóveis/paths privados no pacote. Preservar atribuições, inclusive Google permitido; enriquecimento continua encerrado.
- README, .docs/modelo_de_dados.md (quando mapa mudar), .docs/runbooks/exportacao_gold.md e packages/contracts/README.md acompanham o fluxo.
- CI sobre SHA entregue, se houver entrega Git autorizada, prova fixture e regressões; não substitui este relatório real-local.
- Sem frontend, E2E de navegador ou hardware físico: não aplicáveis. Interrupção é processo/IO, sem alegar prova contra queda física de energia.

