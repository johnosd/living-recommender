# Exportação estática da Gold — especificação 014 (2026-11-30)

Spec: `.sdd/specs/014-contrato-exportacao-estatica-gold/spec.md`.

## Escopo confirmado pelo autor

- Catálogo e dados Gold de municípios e freguesias, incluindo aluguel, clima mensal, qualidade e proveniência. Mapas/geometrias e textos da Wikipedia ficam para outra feature.
- Geração, validação, ativação local e retorno a uma versão anterior aprovada. Uma falha mantém a versão vigente. Ativar é uma intenção explícita do operador, não efeito implícito de gerar/validar.
- Ranker, revisão dos pesos/faixas provisórios, UI, novas fontes, nuvem e redistribuição externa ficam fora. O pacote prepara a futura aplicação, sem comprovar publicação pública.

## Evidência recuperada do lake

Inspeção somente leitura durante a especificação, checkout `018d8a50fb32b35a371e72d03d003c787294761a`: 10 tabelas Gold, todas com `catalog_version=0abf4af0ca55`; dimensões com 308 municípios e 3.259 freguesias. Catálogo: 62 linhas; normalização: 77; qualidade: 78; indicadores municipais: 20.328; indicadores de freguesia: 215.094; clima mensal: 7.392; aluguel municipal: 1.848; freguesia: 19.554; distrito/ilha: 168; região da fonte: 42. São referências do conjunto inspecionado, não constantes de exportações futuras.

Não existia `.data/published/current.json`; a primeira ativação precisa ser coberta. A inspeção leu os Parquets existentes e suas colunas/versões, sem reconstruir a Gold, exportar dados ou ativar um pacote.

## Pontos importantes para o plano

- O contrato vigente do catálogo está em `011-marts-indicadores-catalogo/contracts/criteria-catalog.md`. A arquitetura de contrato estático está na ADR-002 D1/D3/D5/D6. JSON/JSON Schema e seleção versionada são decisões existentes; esquemas, organização física e comandos concretos ficam no `sdd-plan`.
- `catalog_version` depende da configuração e da normalização, conforme o contrato 011; não identifica todos os valores nem prova sozinho a coerência das dez tabelas. Distinguir versão do contrato, catálogo e pacote completo; exigir integridade e proveniência do conjunto selecionado.
- `n_eligible`/amostra própria e referência de aluguel herdada são informações distintas. Um município com menos de dez preços próprios pode ter mediana herdada válida, desde que a origem tenha amostra suficiente. Não aplicar o mínimo ao destinatário para rejeitar herança já aprovada. Para €/m², conferir a medida e a amostra correspondentes; as origens de aluguel mensal e €/m² podem diferir.
- Preservar `origin`/`origin_level`, `reference_level`/`reference_level_eur_m2`, `rent_coverage`, `territorial_inheritance` dos Censos e a semântica dos contadores de qualidade, sem confundi-los. Identidades DICO/DICOFRE são texto com zeros à esquerda.
- Região da fonte não é NUTS. A exportação não calcula score, clipping, nova herança, imputação ou normalização; conserva os pesos/faixas provisórios existentes sem ratificá-los para o ranker.
- A decisão após o piloto 013 continua: enriquecimento encerrado, quatro atribuições validadas preservadas e 2.498 ausências de freguesia aceitas. Exportar a Gold vigente, sem novas consultas ou alteração de políticas/chaves. Não reabrir uso/armazenamento Google já permitido.
- O acesso municipal deve independer do carregamento de todas as freguesias. O plano mede os tamanhos e define a organização concreta compatível com o acesso por município; não foi acordado novo SLA numérico.
- Prova de execução deve separar fixtures/CI de exportação real e ativação/retorno local. Uma segunda versão de demonstração exige dados identificados em raiz isolada quando necessário; não adulterar nem reconstruir o lake vigente para criar esse cenário.

## Estado e próximo passo

Spec com 3 user stories, 26 requisitos e 9 critérios de sucesso; as oito categorias de clarificação foram revisadas. As duas decisões de escopo foram respondidas pelo autor; o restante foi resolvido pelos artefatos e pela inspeção, sem marcador de clarificação pendente. Próximo: `sdd-plan` nesta spec, incluindo decisões técnicas, análise de fidelidade e tarefas; esta etapa não entrega código de exportação nem execução real do pacote.
