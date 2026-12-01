# Superfície pública — pacote, Python e CLI 014

## Esquema e compatibilidade

Implementar `packages/contracts/gold-v1.schema.json` (Draft2020-12, refs internos), README e exemplos sintéticos em `packages/contracts/examples/gold-v1/`. Cada entidade/envelope tem `$defs` fechado, required explícito, enums e limites. Incluir manifest/current e os dez tipos de linha, mais dimensões; `additionalProperties:false` em objetos de dados; opções de catálogo com id/rótulos/range conforme 011. Inteiros devem ser inteiros seguros JSON (abs<=9007199254740991), bool não é número; doubles finitos com roundtrip exato. Datas/períodos e nulls explícitos.

`validate_document(kind,document,contract_version="1.0.0")` valida uma **linha**, com kind igual ao nome Gold sem prefixo gold_ (mais municipality/parish para dimensão). Não verifica existência de referências externas à linha; valida sua estrutura/obrigatoriedade. Sucesso None. Erro PackageError; contrato incompatível inclui código/campo contract_version. Schema não é baixado. Validação integral de relações ocorre em validate_package.

## API pública fixada nos stubs

```python
# pipelines/export/package.py
capture_inputs(root: Path, *, run_id: str) -> Path  # recibo privado aprovado
export_gold(root: Path, *, run_id: str, selection: Path) -> dict
validate_package(package: Path) -> dict
read_municipal(package: Path) -> dict
read_parishes(package: Path, dico: str) -> dict
# pipelines/export/selection.py
select_version(root, version, *, run_id, operation="activate", event=None) -> dict
recover_selection(root, *, run_id) -> dict
```

Export retorna version (string), package (Path para pacote aprovado), status approved/unchanged. Generate não ativa. Validate retorna version, counts por nome Gold completo (reunião das partições), files e checks. Leitores retornam `territories,indicators,rent`; municipal também climate_monthly. Exemplo consumidor lê criteria/normalization/quality e essas funções, sem ranker/lake. Leitura municipal checa manifest e apenas arquivos lidos; não exige abrir parishes. Isso não substitui validate_package integral antes de ativar.

Select retorna version, status committed/unchanged, operation_id. Rollback deve indicar alvo que já constou do histórico aprovado de ativação, não índice nem última pasta. Activate permite pacote completo importado por cópia e tecnicamente revalidado. Recover retorna committed/aborted ou lança recovery_required; não tenta gerar nem reconstruir. event(stage) é observador/fault-injection opcional público, chamadas before_replace/after_replace sob lock, não altera regras. OSError/Exception do observador antes de commit vira PackageError com aborto; BaseException simula interrupção e deixa journal recuperável. Não capturar silenciosamente KeyboardInterrupt.

## CLI planejada

Único módulo `pipelines.cli.export_gold`, subcomandos; default root .data; --root explícito suportado. Todos offline:

```powershell
uv run --locked python -m pipelines.cli.export_gold capture --root .data --run-id 014-inputs
uv run --locked python -m pipelines.cli.export_gold generate --root .data --selection .data/.exports/runs/014-inputs/selection.json --run-id 014-export
uv run --locked python -m pipelines.cli.export_gold validate --package .data/published/v<sha256>
uv run --locked python -m pipelines.cli.export_gold activate --root .data --version v<sha256> --run-id 014-activate
uv run --locked python -m pipelines.cli.export_gold rollback --root .data --version v<sha256-anterior> --run-id 014-return
uv run --locked python -m pipelines.cli.export_gold recover --root .data --run-id 014-activate
uv run --locked python -m pipelines.cli.export_gold inspect --root .data
uv run --locked python -m pipelines.cli.export_gold demo --package .data/published/v<sha256> --dico 0101
```

Capture/generate exigem run_id novo seguro [A-Za-z0-9_-]+. Repetição de conteúdo com outro run_id retorna unchanged; repetir identidade operacional já usada deve diagnosticar run_exists e indicar resultado existente (não executar de novo). Inspect só lê current/histórico e diagnostica ausência/ilegibilidade. Demo interpreta dados; sem ranking. Não há --activate implícito ou operação de delete. Cada sucesso imprime JSON único em stdout, com operation/run_id quando aplicável, version,status,counts/files/checks ou resumo. Path interno em resultado privado Python é Path; CLI imprime somente referências relativas seguras. stderr de erro sanitizado com code, entidade/campo/chave lógica; exit0 sucesso inclusive unchanged; exit1 reprovação/IO/busy/recovery_required; exit2 sintaxe de argumentos. Nunca reproduzir conteúdo arbitrário de arquivo ou segredo em erro.

Códigos mínimos: contract_version, schema_invalid, input_missing, input_changed, input_incoherent, quality_failed, duplicate_key, invalid_reference, nonfinite_number, unsafe_path, integrity_failed, identity_collision, run_exists, busy, version_missing, current_invalid, previous_missing, recovery_required. Implementação pode detalhar sem modificar códigos existentes. Comandos validam paths antes de criar logs/pastas.

