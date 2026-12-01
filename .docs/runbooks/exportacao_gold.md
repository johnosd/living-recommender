# Exportação estática local da Gold

A feature 014 entrega contrato JSON Schema e pacotes locais versionados, sem reconstruir Gold,
chamar provedores ou publicar em nuvem. `root` é a raiz de dados, normalmente `.data`.
Prepare Python3.12/uv e dependências locked. Use filesystem local e espaço para snapshots,
JSONs e versões preservadas; nenhum comando remove histórico automaticamente.

## Capturar, gerar e validar

Use run-id novo a cada operação. Capture copia dez Gold e duas dimensões, confere os hashes e
roda `dbt test --select tag:gold` em DuckDB isolado. O comando não executa modelos dbt.
Logs/recibos ficam em `root/.exports/runs/<id>/`; alterações de entradas ou regras exigem recaptura.

```powershell
$gold014Capture = uv run --locked python -m pipelines.cli.export_gold capture --root .data --run-id 014-inputs-001 | ConvertFrom-Json
$gold014Package = uv run --locked python -m pipelines.cli.export_gold generate --root .data --selection $gold014Capture.selection --run-id 014-export-001 | ConvertFrom-Json
uv run --locked python -m pipelines.cli.export_gold validate --package $gold014Package.package
uv run --locked python -m pipelines.cli.export_gold demo --package $gold014Package.package --dico 0101
```

Executar o módulo no ambiente do repositório; `--root`/`--package` aceitam caminhos absolutos seguros.
O JSON de saída usa caminhos relativos ao diretório de execução. Comandos validate/demo precisam
somente do pacote, sem acesso ao lake. Validar/generar não ativa; repetição equivalente retorna unchanged.
Exit0 significa sucesso; exit1 reprovação/erro operacional; exit2 argumentos inválidos. Erros indicam
código e campo lógico, sem reproduzir valor privado. Não reutilize run-id já registrado.

## O que o consumidor lê

- `manifest.json`: contrato/catálogo/dados distintos, inventário, SHA256, bytes, linhas, insumos e regras.
- `criteria.json`, `normalization.json`, `quality.json`: preservar pesos/faixas/normalização e estados vigentes.
- `territories/municipalities.json` e `municipalities/`: território, indicadores, aluguel e clima mensal nacionais.
- `rent/district.json`, `rent/region.json`: agregados de distrito/ilha e região da fonte, distinta de NUTS.
- `parishes/<DICO>/`: território, indicadores e aluguel das freguesias daquele município, sem carga nacional obrigatória.

O esquema e exemplos estão em [packages/contracts](../../packages/contracts/README.md).
O manifesto liga todos os arquivos à mesma versão; o leitor fixa a versão uma única vez.
Somente agregados e metadados públicos entram no pacote; geometrias, anúncios e coordenadas de imóveis ficam fora.
DICOFRE conserva também sufixos alfanuméricos oficiais CAOP, como `0302FA`;
o domínio é `[0-9]{4}[0-9A-Z]{2}`, sem conversão numérica ou substituição de código.

Null e zero continuam distintos. Valor herdado identifica nível/território de origem; o n mínimo é
da origem e da medida (renda mensal ou €/m²). Estatísticas próprias não recebem os valores herdados.
`with_value` é próprio, `missing=expected-own` inclui herdados. A herança territorial dos Censos é outra informação.
Somente levels/modes/options/reference_periods do catálogo são JSON codificado em texto; os campos
consolidados de proveniência são strings exatas. Ausências existentes de attribution permanecem null;
a prova informa sua contagem. Fonte/período/licença são exigidos para indicadores com valor.

## Seleção e retorno explícitos

```powershell
uv run --locked python -m pipelines.cli.export_gold inspect --root .data
uv run --locked python -m pipelines.cli.export_gold activate --root .data --version $gold014Package.version --run-id 014-activate-001
```

Retorno: `rollback --root .data --version <versão-anterior-identificada> --run-id <novo-id>`.
A versão alvo deve ter sido ativada antes e permanecer íntegra. Sem histórico, previous_missing;
ponteiro inválido, current_invalid; concorrência, busy. Nenhuma versão é escolhida por ordem de diretório.
Mesmo alvo vigente retorna unchanged, preservando os bytes de current.

O lock é do sistema operacional. Journal privado em `.exports/selection/<id>/journal.json` registra
before/after e prepared/committed/aborted/recovery_required. A única troca de current é um replace
no mesmo volume, depois da validação. Após interrupção:

```powershell
uv run --locked python -m pipelines.cli.export_gold recover --root .data --run-id 014-activate-001
uv run --locked python -m pipelines.cli.export_gold inspect --root .data
```

Recuperação compara ponteiros/hashes: committed se a troca ocorreu, aborted se manteve anterior.
Estado divergente exige diagnóstico; não editar current nem apontar outra versão por adivinhação.
Cada gravação do journal usa um temporário exclusivo: resíduos parciais de interrupções anteriores
permanecem privados e não bloqueiam uma nova tentativa. Somente o journal definitivo e o current
validado participam da decisão; não promover um temporário manualmente.
O fluxo foi projetado para interrupção de processo/erro de IO local, sem promessa de durabilidade
em queda física de energia ou filesystem remoto. Não apagar lockfile para contornar busy.

## Prova real e CI

```powershell
uv run --locked python -m tests.fixtures.gold.export_proof --root .data --proof-root .data/014-acceptance-local-001 --run-id 014-acceptance-001 --evidence-kind real-local
```

Recusa raiz de prova existente ou sobreposta às entradas. Compara hashes de arquivos preexistentes,
reconcilia todas as colunas incluídas, repete geração e realiza A→B→A em sandbox. A é o pacote real;
B é fixture explicitamente identificada. O current real não muda, nem a Gold é reconstruída.
Dados e relatórios detalhados ficam privados; somente sumário sanitizado vai a `.docs/evidencias/`.
O CI usa evidence-kind synthetic-ci; não equivale à evidência real. Não confundir ativação local
com publicação pública, site/ranker pronto ou infraestrutura disponível.

Um manifest.json que contenha lista, null, número, texto ou booleano é rejeitado como schema_invalid;
uma versão de contrato incompatível mantém o diagnóstico contract_version. A CLI retorna exit1
com JSON de erro sanitizado, sem reproduzir o conteúdo inválido.
