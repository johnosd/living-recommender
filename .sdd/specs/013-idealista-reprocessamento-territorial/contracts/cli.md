# Contrato de operação local — 013

## Importação

CLI existente `python -m pipelines.cli.import_idealista_snapshot` ganha `--collection-record <json>`. Com esse argumento chama `capture.import_capture`; sem ele conserva v1 e os flags existentes, com a proteção contra importação cega de backup descrita na lógica. `--local`, `--root`, `--directory` e `--snapshot-month` mantêm significado.

Saída zero: changed/unchanged, período, run de origem, contagens de arquivos/ocorrências e estados da coleta. Erro um: validação, inventário, integridade ou filesystem; nunca imprimir anúncio, chave, título ou consulta. Erro de argumentos: dois. O retorno de `import_capture` mantém campos públicos do manifest atual e acrescenta `collection`, como testado no contrato.

## Reconstrução

Nova CLI `python -m pipelines.cli.reprocess_idealista --local --root .data --snapshot-month 2026-11 --source-run-id <origem> --run-id <reprocessamento>`.

Opcionais: `--criteria <yaml>`, `--enrichment <pacote-aceito>`. Recuperação explícita: `--recover <run_id>` inspeciona journal e desfaz promoção interrompida; não inicia build novo. Não expor flag para ignorar validação, preservação ou lock.

Retorno público `reprocess_snapshot`: status `completed` só após validação final, `snapshot_month`, run de reprocessamento, origem, referência ao journal, caminhos promovidos e versão do catálogo. Exceções de colaboradores continuam identificáveis; CLI traduz em erro um e aponta o journal. `ReprocessSteps` é ponto público de injeção para testes offline, não opção de usuário para declarar sucesso simulado.

## Piloto

Nova CLI `python -m pipelines.cli.enrich_idealista --root .data --snapshot-month 2026-11 --policy config/idealista_enrichment.yml --pilot-id <id>`.

Padrão somente preparar/avaliar offline. `--execute` pede execução real, mas ainda depende de todos os gates. Saída `no_budget` identifica zero tentativas; não equivaler a piloto concluído. CLI retorna três para gate pendente; um para falha técnica; zero para avaliação executada com resultados, mesmo que nenhum território seja aceito; dois para uso inválido.

`run_pilot` retorna status, requests cumulativos, contagens por resultado e caminhos privados. Fonte externa e licença devem estar declaradas antes de HTTP. Não imprimir payload individual nem procurar chaves de outro serviço.

## Compatibilidade

Não remover flags, alterar retorno das CLIs 005/007/010/011 ou exigir registro inexistente no legado. Novos comandos devem aceitar diretório de destino local e nunca criar recursos AWS ou publicar arquivos do produto. O catálogo atualizado deve continuar consultável depois de limpar a área candidata.
