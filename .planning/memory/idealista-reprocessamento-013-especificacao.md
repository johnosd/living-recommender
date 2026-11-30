# Idealista 013 — seleção da captura e decisões de escopo (2026-11-28)

Spec: [.sdd/specs/013-idealista-reprocessamento-territorial/spec.md](../../.sdd/specs/013-idealista-reprocessamento-territorial/spec.md).

## Evidência somente de leitura

- `J:/IdealistaScraper/.data/municipios/202611/` tem 307 JSON diretamente na pasta: 23.062 ocorrências, todas com `Município`, 14 sem `Região` e 1.091 sem `Freguesia`. Campos preenchidos ainda precisam de validação CAOP e deduplicação.
- A subpasta `backup/` contém os 74 JSON da captura anterior. `pipelines/collectors/idealista/snapshot.py::import_snapshot` usa `directory.rglob("*")`; selecionar a pasta mensal sem separar a execução incluiria também o backup (381 JSON ao todo).
- Registro: `J:/IdealistaScraper/.data/municipios/registros/202611/0e7b5573-3f42-4808-96b4-e983e55b3a16.json`, gerado em `2026-11-28T12:50:00.965Z`; SHA-256 `21b359c0bafa68cc6d77bc6fab62fe99cc84184ea7e32a0bd040716e1ef1326e`.
- Seus 332 itens são 306 `completo`, um `limitado` e 25 `sem_anuncios`. Os 307 nomes em `file` correspondem exatamente aos arquivos correntes; a soma de `obtained` é 23.062. Os vazios não geram arquivo de anúncios.
- Listagem limitada: Cedofeita - Santo Ildefonso - Sé - Miragaia - São Nicolau - Vitória, Porto, com 1.190/1.228 anúncios. Fila concluída não comprova captura integral.
- Agosto/2025 permanece em `202508`, com 324 arquivos de formato legado. Nenhum dado foi importado ou reconstruído nesta especificação.

Contagens descrevem a inspeção, não são inventário permanente. Revalidar os arquivos e o registro selecionados antes de executar.

## Decisões dadas pelo autor

- Reprocessar novembro/2026 até Gold, catálogo e relatórios locais; preservar outras fontes e verificar compatibilidade com agosto/2025.
- Usar recuperação e aproximação pelos dados existentes e incluir enriquecimento externo em piloto limitado.
- Só correspondência única e validada pode entrar nos agregados; candidatos ambíguos ficam separados.
- Aceitar cobertura honesta com limitações e ausências explícitas. Falhas técnicas de ingestão continuam bloqueando.
- Definir amostra e teto do piloto no plano antes de qualquer chamada; nenhum gasto autorizado nesta etapa. Provedor, licença, precisão e avaliação também precisam ser definidos no plano.

## Cuidados para retomada

- Não importar recursivamente o backup junto do lote novo; não apagar/mover dados externos para solucionar a seleção.
- Não reutilizar números de candidatos de 2026-11-17: foram medidos nos 74 arquivos antigos.
- O reprocessamento não autoriza recoleta, alteração do scraper, publicação, nuvem ou gasto com geocodificação.
- A spec 013 foi produzida nesta etapa; implementação, reconstrução real e piloto ficam para planejamento/execução. A constitution continua vigente.
