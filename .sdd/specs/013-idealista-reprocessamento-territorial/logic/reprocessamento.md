# Lógica de seleção, resolução e reconstrução — 013

## 1. Seleção registrada

Interface fixada pelo stub `capture.import_capture`. Validar tudo em cópias privadas antes de gravar raw:

1. Validar mês, schema do registro, sessão, identidades de itens e caminhos confinados à origem; rejeitar symlinks/junctions, traversal, arquivos repetidos e colisão de basename.
2. `completo`/`limitado` requerem arquivo e contagem coerente; limitado conserva declarado/obtido. `sem_anuncios` requer zero/zero, página confirmada e nenhum arquivo. Item interrompido/falho não vira vazio.

   Contagem coerente significa arquivo = `obtained`. O total declarado da oferta é preservado, não presumido estável: divergências declarado/obtido são reportadas também em itens que o coletor marcou completos, sem certificar cobertura integral. Evidência real de 2026-11-28: sete completos discrepantes mais o limitado.
3. Selecionar os arquivos exatos de `items.file`. Arquivos em backup são exclusões explícitas; JSON extra desconhecido na raiz é erro a esclarecer, não descarte silencioso. Não presumir item = município: há listagens por freguesia.
4. Copiar anúncios e registro para staging, validar schema, contagens e hashes e detectar mudança da origem entre seleção e cópia. Fingerprint composto v2 inclui o registro. Gravar manifest changed só após os objetos raw; falha não deixa manifest changed parcial.
5. Unchanged não impede reconstrução. CLI sem registro conserva v1 para o legado; se detectar backup junto de metadados novos, recusar a importação cega e pedir seleção por registro.

## 2. Resolução por evidência

Não “corrigir” os cinco nomes detectados por regex genérica. Validar cada alias e contexto contra as dimensões e registro. O caso Luz exige verificar se o metadado rotulou freguesia como concelho; evidência insuficiente mantém o bloqueio municipal. Não buscar provedor para contornar município explícito inválido.

Ordem: declarado exato/contextual → alias explícito validado → freguesia explícita no concelho → título exato/alias no concelho → candidatos locais aproximados → avaliação externa delimitada. O legado conserva sua ordem anterior; a tabela nova anota, mas não reinterpreta silenciosamente o histórico.

Normalizar Unicode, espaços e caixa com o helper CAOP existente. Propor similaridade com `difflib` da biblioteca padrão, restrita ao concelho conhecido e nomes CAOP/aliases; escore e alternativas são evidência de candidatura, não aceitação. Recuperar região só por relação única comprovada na hierarquia da fonte. Conflitos de código entre ocorrências bloqueiam o campo canônico e geram diagnóstico.

## 3. Reconstrução e recuperação

Interface: `reprocess_snapshot(root, snapshot_month, run_id, steps, criteria_path, source_run_id, enrichment_path)` conforme stub. `ReprocessSteps` permite colaboradores públicos nos testes; produção usa wrappers dos builders reais. `steps=None` nunca significa “simular”.

```text
adquirir lock da raiz; recusar outra reconstrução e journal não reconciliado
identificar snapshot, regras, dimensões, insumos não Idealista e baseline protegido
criar candidato confinado em root/.build/idealista-reprocess/<run_id>
copiar insumos necessários e manifests para candidato (sem hardlinks)
build Idealista(candidato, snapshot/run fixados, enriquecimento aceito)
build Gold(candidato, criteria_path fixo, dbt target/log exclusivos)
comparar integridade de outras fontes e semântica dos critérios não dependentes
construir catálogo com metadados do candidato e views para root definitivo
validar catálogo com views de validação sobre candidato, sem confundir caminhos finais
journal validated; promover somente allowlist, journal antes/depois de cada rename
em erro: desfazer em ordem inversa; manter journal/backups se rollback falhar
reabrir catálogo definitivo e conferir contagens; em erro, restaurar conjunto anterior
journal completed; só agora limpar backups e disponibilizar export agregado
```

Copiar o padrão de lock de SO de `wikipedia/local.py` (guard persistente, liberado pelo SO ao morrer), sem importar helpers privados de outro domínio. Não apagar guard enquanto houver processo. Bloqueio entre CLIs legadas independentes não existe hoje: fechar clientes e não rodar builds/coletas em paralelo; verificar hashes novamente antes da promoção. Falha nessa precondição aborta.

Não substituir `lake/bronze`, `lake/silver` ou `lake/gold` inteiros. A allowlist é a união de `build_idealista.PROMOTED`, resolução Silver e `build_gold.PROMOTED`, mais catálogo. Validar que todos os outputs requeridos pelos builders reais existem; nos contratos, colaboradores injetados definem o subconjunto de outputs produzido, sempre limitado pela allowlist.

`os.replace` é atômico por caminho, não para o conjunto. O journal e backups garantem recuperação de interrupção; leitores devem ficar fechados na janela de promoção. Recuperação explícita antes de outra execução: inspecionar hashes e estado do último rename, completar rollback, nunca apagar automaticamente uma evidência incerta. Arquivos e diretórios precisam de limpeza própria; `_promote.promote_paths` atual não cobre catálogo.

Catálogo: acrescentar parâmetro opcional `view_lake_root` ao builder; metadados/contagens leem candidato, SQL persistido aponta para definitivo. Sem parâmetro, preservar a API 010. Testar consulta após remover candidato. Não interpretar falha por arquivo aberto no Windows como corrupção nem limpar dados para tentar de novo.

## 4. Histórico e independência

Congelar referência semântica de agosto e baseline vigente antes de alterar regras. Executar a compatibilidade em raiz isolada; não promover agosto sobre novembro. Na Gold, comparar critérios não dependentes por chave e colunas de valor/cobertura/proveniência/parâmetros; versão global do catálogo e instante podem mudar legitimamente. Preservação física de tabelas não tocadas continua por hash.
