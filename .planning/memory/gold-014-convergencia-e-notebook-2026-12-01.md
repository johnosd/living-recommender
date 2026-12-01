# Gold 014 — auditoria de convergência e notebook de validação

2026-12-01. Contexto: J:/living-recommender, execução local da 014 já realizada;
autor pediu sdd-converge e, durante a auditoria, um notebook de consultas para validar a Gold.
Os dois trabalhos foram mantidos separados. Nenhuma entrega Git, nova coleta ou chamada de provedor.

## Convergência pendente

Pré-requisitos passaram, trava 014 íntegra, cinco contratos passaram em 82.29s:
`uv run --locked python -m pytest -q tests/contracts/test_gold_static_export_contract.py --basetemp .pytest_tmp/014-converge-contract --tb=short`.
Nenhum atalho de produção condicionado a valores de fixture/ambiente de teste identificado.

Dois casos novos reproduzidos em diretório temporário com cópias sintéticas:

- C-001 HIGH, FR-021/022 e SC-006: interrupção durante o replace do journal committed,
  depois da troca de current, deixa journal prepared e journal.json.tmp committed.
  Duas chamadas recover_selection falham com FileExistsError: write_json abre temporário fixo com xb.
  Evidência em pipelines/export/transaction.py:26–34 e selection.py:164.
- C-002 MEDIUM, FR-018/025 e SC-001/008: manifest.json contendo []/null/3 gera AttributeError
  em validation.py:155, antes de validar estrutura; CLI não o converte em diagnóstico PackageError.

Achados apresentados no chat antes da escrita. Anexada somente Phase6 ao final de tasks.md,
T022/T023 para correções e T024 para regressão/prova real nova, pois engine/rules_digest mudará.
Prefixo original de tasks preservado, conferido contra SHA256
367e4b0542e621bb021cc9924a2ca1b1fae33da8cc9ae0fd59cf461807232018.
Status oficial: Convergência Pendente, 34/37. Código da 014 e contratos não corrigidos/editados
durante converge; plan não recebeu Resultado Final nem declaração de convergência limpa.
Próximo: sdd-execute 014-contrato-exportacao-estatica-gold e depois sdd-converge novamente.
Prova real 003 é evidência do engine anterior; preservá-la e recapturar após as correções.
CI remoto/Linux e scan de segredos no SHA continuam condicionados à entrega Git autorizada.

## Notebook solicitado

Criado analytics/notebooks/validar_gold.ipynb, preservando explorar_gold.ipynb.
29 células, 16 de código; consultas parametrizadas com DICO/CRITERIO/TIPOLOGIA/LIMITE.
DuckDB em memória com autoinstall/autoload de extensões desativados, somente 12 Parquet explícitos.
Não lê anúncios, respostas de geocoding, .env ou catalog.duckdb; não reconstrói Gold nem ativa pacote.
Prévia limitada; verificações percorrem todas as linhas. Arquivo entregue sem outputs.

Execução integral por nbclient/kernel Python da .venv a partir da pasta do notebook:
16 células passaram; 32 verificações, zero alertas; hashes dos 12 Parquet intactos.
Resultado executado privado em .pytest_tmp/validar_gold_executado.ipynb; sem saídas reais no Git.
Ruff e nbformat.validate passaram. README recebeu link pontual para o novo material.

Armadilha descoberta na própria consulta, corrigida antes da entrega: a qualidade publicada tem
escopo dos níveis declarados em catalog.levels. O perfil de freguesia também inclui heranças de
critérios declarados apenas para município; esses perfis extras não obrigam linhas adicionais na
gold_data_quality. FULL JOIN sobre todos os perfis gerava 55 falsos alertas; filtrar os pares
criterion_id/level declarados permite reconciliar corretamente. Ausências e attribution nula
continuam explícitas; n mínimo de aluguel pertence à origem e à medida (mensal ou €/m²).
