# Feature Specification: Idealista por concelho — revisão territorial e reprocessamento local

**Slug**: `013-idealista-reprocessamento-territorial`

**Created**: 2026-11-28

**Status**: Em Execução

**Input**: Atualizamos a captura do Idealista porque muitos itens estavam sem região, concelho e freguesia. Revisar a ingestão e reprocessar novembro/2026 completamente até Gold, catálogo e relatórios locais, preservando outras fontes e verificando compatibilidade com agosto/2025. Recuperar localização pelos dados existentes e incluir piloto de enriquecimento externo.

## Context

A captura anterior de novembro/2026 continha anúncios apenas regionais. A feature 012 introduziu referências de aluguel herdadas de distrito/ilha e região, sempre sinalizadas. A captura nova passou a trabalhar por concelho e, quando necessário, freguesia. A ingestão e os resultados derivados precisam acompanhar essa mudança sem fabricar localização ou misturar execuções.

A inspeção somente de leitura em 2026-11-28 encontrou:

- `J:/IdealistaScraper/.data/municipios/202611/`: 307 arquivos de anúncios diretamente na pasta, com 23.062 ocorrências; todas têm `Município` preenchido, 14 não têm `Região` e 1.091 não têm `Freguesia`. Preenchimento não comprova correspondência com a CAOP nem ausência de duplicatas.
- `202611/backup/`: 74 arquivos da captura anterior. O importador atual percorre subpastas; importar a pasta sem seleção incorporaria também esses arquivos antigos.
- Registro em `J:/IdealistaScraper/.data/municipios/registros/202611/0e7b5573-3f42-4808-96b4-e983e55b3a16.json`: 332 itens, sendo 306 `completo`, um `limitado` e 25 `sem_anuncios`. Os 307 nomes de arquivo registrados correspondem aos arquivos correntes, e a soma de `obtained` é 23.062.
- A listagem limitada de Cedofeita - Santo Ildefonso - Sé - Miragaia - São Nicolau - Vitória, no Porto, registra 1.190 obtidos de 1.228 declarados. Conclusão da fila não equivale a captura integral.
- A pasta histórica `202508` tem 324 arquivos no formato legado, sem o conjunto explícito de metadados territoriais.

Essas contagens são referência da inspeção, não números a impor a futuras capturas. O lote usado na execução deverá ter inventário e integridade próprios. A exploração geográfica de 2026-11-17 avaliou outra captura; suas contagens de candidatos não comprovam ganho neste lote novo.

## Scope

### Included

- Revisão da ingestão da captura nova, com seleção inequívoca de arquivos e conciliação com o registro da execução.
- Preservação dos originais, snapshots anteriores, metadados de coleta e evidências de integridade.
- Resolução de região da fonte, distrito/ilha, concelho e freguesia; validação de nomes e códigos oficiais; diagnóstico das ausências e conflitos.
- Recuperação territorial pelos dados existentes, incluindo aproximações como candidatos auditáveis. Só correspondências únicas e validadas poderão alimentar agregados.
- Reprocessamento integral de novembro/2026 nas etapas do Idealista e suas dependências até Gold: aluguel por município, freguesia, distrito/ilha e região, heranças, normalização, qualidade, catálogo e relatórios locais.
- Verificação de compatibilidade do formato e das regras históricas de agosto/2025, sem substituir o snapshot vigente por esse período.
- Piloto limitado de enriquecimento externo. Provedor, licença, amostra, precisão, avaliação e teto serão definidos no plano antes das chamadas; esta especificação não autoriza gasto.
- Documentação operacional e de dados necessária para reproduzir a execução e interpretar a cobertura.

### Out of Scope

- Alterar ou operar o scraper; recoletar anúncios ou completar a listagem limitada como condição desta feature.
- Recoletar, reconstruir ou modificar os dados de origem das demais fontes.
- Execução em nuvem, infraestrutura, publicação em `published/vN` ou mudança de `current.json`.
- Ranker, pesos, score, novas regras de outliers ou alteração da cadeia de herança aprovada na 012.
- Trocar a região da fonte por NUTS oficiais ou redesenhar a divisão territorial do projeto.
- Usar aproximações ambíguas nos indicadores; inventar endereço ou coordenada de imóvel; publicar ou versionar dados individuais.
- Enriquecimento externo irrestrito de todos os anúncios ou uso recorrente além do piloto aprovado.

## User Scenarios & Testing

### User Story 1 - Ingerir a captura nova com território e cobertura auditáveis (Priority: P1)

Como operador, quero importar exclusivamente a execução nova e entender a localização comprovada e as limitações do lote, para não carregar erros de seleção ou interpretação para as etapas seguintes.

**Why this priority**: uma base rastreável e um diagnóstico territorial entregam valor antes de recalcular indicadores ou consultar um serviço externo.

**Independent Test**: importar um lote identificado junto de seu registro, conferir inventário, integridade, ocorrências e resolução territorial, e repetir a importação para verificar que o mesmo conteúdo não duplica o bruto.

**Acceptance Scenarios**:

1. **Given** arquivos correntes e backup antigo na mesma pasta, **When** o operador seleciona a execução nova, **Then** só os arquivos pertencentes a ela entram, com os demais preservados e a exclusão registrada.
2. **Given** o lote inspecionado, **When** a conciliação roda, **Then** os 307 arquivos e as 23.062 ocorrências correspondem aos recibos; os 25 itens vazios não exigem JSON inexistente e a listagem limitada permanece identificada.
3. **Given** concelho homônimo de distrito ou município homônimo de outro em ilha diferente, **When** o território é resolvido, **Then** o contexto é validado e nenhuma escolha arbitrária de nome ou código ocorre.
4. **Given** município explícito sem correspondência válida, **When** a preparação roda, **Then** a falha bloqueia a substituição da base vigente; freguesia sem correspondência fica ausente com motivo.

### User Story 2 - Atualizar os resultados locais dependentes do Idealista (Priority: P1)

Como analista, quero indicadores finais, catálogo e relatórios recalculados sobre a captura nova, para consultar cobertura e preços com proveniência correta e distinguir amostra própria de referência herdada.

**Why this priority**: corrige o efeito da captura anterior nos dados consultados, mesmo antes de qualquer enriquecimento adicional.

**Independent Test**: a partir de um snapshot territorialmente validado, reconstruir suas saídas dependentes e conferir agregados, heranças, normalização, qualidade e consultas do catálogo; comparar com uma referência anterior e verificar preservação das outras fontes.

**Acceptance Scenarios**:

1. **Given** município que antes recebia aluguel herdado e agora tem amostra própria suficiente, **When** os resultados são reconstruídos, **Then** usa o próprio valor com proveniência do lote novo; variantes insuficientes seguem a herança existente.
2. **Given** a nova distribuição de amostras próprias, **When** normalização e catálogo são recalculados, **Then** refletem os novos dados e a versão correspondente, mantendo a regra de usar valores próprios no município.
3. **Given** erro de ingestão ou validação de dados, **When** a execução falha, **Then** o conjunto anterior continua disponível e a execução não é apresentada como reprocessamento concluído.
4. **Given** formato de agosto/2025 e referência histórica identificada, **When** a compatibilidade é verificada, **Then** seleção e interpretação legadas continuam válidas e não substituem novembro/2026 como vigente.

### User Story 3 - Recuperar localização pelos dados já disponíveis (Priority: P2)

Como analista, quero aproveitar nomes, contexto e referências territoriais existentes, separando evidência suficiente de aproximação, para melhorar a cobertura sem atribuir anúncios ao território errado.

**Why this priority**: pode reduzir ausências sem consumo externo e ser avaliada isoladamente em casos conhecidos e ambíguos.

**Independent Test**: avaliar casos com nomes exatos, variações de escrita, hierarquia comprovada, homônimos e conflitos; conferir cada decisão, sua evidência e a separação entre atribuições aceitas e candidatos.

**Acceptance Scenarios**:

1. **Given** região ausente e relação territorial comprovada e compatível com a região da fonte, **When** a recuperação local é avaliada, **Then** o valor recuperado mantém referência à evidência e não altera o original.
2. **Given** grafia aproximada que produz duas freguesias possíveis, **When** o caso é avaliado, **Then** ambas permanecem candidatas e nenhuma entra nos agregados como resolvida.
3. **Given** candidato único por similaridade, **When** falta evidência para validar a associação, **Then** a unicidade do candidato sozinha não aprova a atribuição.
4. **Given** enriquecimento que contradiz o território declarado, **When** é avaliado, **Then** o conflito é registrado sem sobrescrita silenciosa nem promoção automática.

### User Story 4 - Avaliar um serviço externo em piloto limitado (Priority: P3)

Como autor, quero medir ganho, precisão e custo de um piloto externo, para decidir com evidência se ele recupera localização útil e pode ser usado no pipeline.

**Why this priority**: pode ser entregue como avaliação de uma amostra sem depender de ganho mínimo de cobertura ou autorizar um lote externo completo.

**Independent Test**: com plano de piloto e autorização aplicável definidos, executar a amostra, registrar chamadas e resultados, avaliar associações contra evidência independente e relatar aceitos, rejeitados, ambíguos, não avaliáveis e custo.

**Acceptance Scenarios**:

1. **Given** provedor, licença, precisão ou teto ainda não definidos, **When** o piloto é solicitado, **Then** nenhuma chamada ocorre e a pendência é explícita; ausência de orçamento não equivale a autorização de gasto.
2. **Given** resposta que localiza apenas rua ou bairro cuja incerteza abrange várias freguesias, **When** a associação é avaliada, **Then** não se atribui automaticamente a freguesia que contém o ponto retornado.
3. **Given** localização única validada e permitida pela licença, **When** é aceita, **Then** origem externa, precisão e validação ficam registradas e os resultados locais afetados são recalculados.
4. **Given** cota esgotada, indisponibilidade ou resposta inválida, **When** o piloto roda, **Then** mantém resultados anteriores e informa a falha sem convertê-la em ausência oficial ou sucesso do piloto.

### Edge Cases

- Arquivos antigos em subpastas, catálogo de localidades confundido com anúncios, arquivo extra ou recibo sem arquivo; origem alterada durante a seleção.
- Item vazio comprovado sem arquivo, item limitado e erro técnico: os estados não são equivalentes.
- Anúncio repetido entre arquivos de concelho e freguesia; duplicatas com preços ou territórios conflitantes.
- Grafias novas, homônimos, ilhas, uniões ou designações históricas de freguesia.
- Região da fonte diferente de NUTS; região ausente com concelho conhecido; distrito associado a mais de uma região da fonte.
- Freguesia declarada inválida, título divergente e candidato sem validação; contexto da captura sem comprovação de endereço exato.
- Preço ausente ou inválido, amostra abaixo do mínimo e cobertura diferente entre variantes.
- Mesmo conteúdo reimportado; mesmos brutos reprocessados com regras corrigidas; falha entre etapas e retomada sem mistura de versões.
- Múltiplas respostas externas, ponto aproximado, território desatualizado, baixa precisão, erro ou restrição de armazenamento; consulta repetida ou orçamento esgotado.

## Requirements

### Functional Requirements

- **FR-001**: O sistema DEVE identificar o lote novo de novembro/2026 por inventário verificável e conciliar arquivos e ocorrências com o registro da coleta, sem incorporar backups, outras execuções ou catálogos de localidades.
- **FR-002**: O sistema DEVE preservar bytes de origem, brutos históricos e registro da coleta, com integridade, período, execução e proveniência rastreáveis. Exclusões da seleção DEVEM ser explicadas; arquivo esperado ausente ou divergência de inventário DEVE bloquear o aceite.
- **FR-003**: O sistema DEVE distinguir item completo, limitado, vazio comprovado e falha técnica, registrando os totais declarados e obtidos quando disponíveis. Vazio comprovado NÃO DEVE exigir arquivo artificial nem significar ausência de mercado além da consulta realizada.
- **FR-004**: A importação idêntica DEVE manter a semântica `unchanged`, sem duplicar o bruto. Isso NÃO DEVE impedir reprocessar o mesmo snapshot com regras corrigidas ou reconstruir derivados.
- **FR-005**: O sistema DEVE resolver concelho e freguesia por códigos oficiais vigentes, com evidência e contexto verificáveis, sem converter distrito/ilha em município homônimo nem resolver nomes ambíguos por primeira ocorrência.
- **FR-006**: O sistema DEVE distinguir região da fonte, distrito/ilha, concelho e freguesia, preservando valores declarados e recuperados separadamente. Região da fonte NÃO DEVE ser substituída automaticamente por NUTS oficial.
- **FR-007**: Município declarado sem correspondência válida DEVE reprovar a preparação. Freguesia não resolvida DEVE ficar ausente com motivo e entrar na cobertura. Inconsistências ou conflitos que invalidem uma associação DEVEM bloquear sua promoção.
- **FR-008**: O sistema DEVE propor recuperações e aproximações usando os dados existentes. Uma atribuição recuperada só DEVE alimentar indicadores quando for territorialmente única e validada; similaridade, primeiro resultado ou confiança isolada NÃO DEVEM bastar para validá-la.
- **FR-009**: Cada campo territorial avaliado DEVE ter situação identificável: declarado válido, recuperado validado, ausente, candidato não validado, ambíguo ou conflitante, com motivo, método e evidência. Candidatos e conflitos NÃO DEVEM contar como cobertura resolvida.
- **FR-010**: A deduplicação DEVE continuar determinística e auditável, preservando conflitos de preço e localização e evitando contagem repetida entre arquivos. Nenhuma ocorrência DEVE desaparecer sem conciliação.
- **FR-011**: O reprocessamento DEVE reconstruir todas as saídas do Idealista e dependências necessárias até Gold, catálogo e relatórios locais, mantendo referência ao lote, às regras e ao enriquecimento aceito de cada execução.
- **FR-012**: O reprocessamento DEVE manter a metodologia vigente de preço pedido, elegibilidade, outliers e amostra mínima. Mediana e quartis NÃO DEVEM existir com menos de dez preços elegíveis; ausências NÃO DEVEM virar zero.
- **FR-013**: A Gold DEVE recalcular aluguel por concelho, freguesia, distrito/ilha e região e a cadeia de herança da 012, por variante. Cobertura própria e origem herdada DEVEM continuar distintas, e todo herdado DEVE reproduzir o valor da origem declarada.
- **FR-014**: Normalização e catálogo de critérios DEVEM refletir os dados novos, mantendo as regras existentes. Mudança de parâmetros DEVE gerar a versão correspondente do catálogo; o catálogo de consulta local NÃO DEVE apresentar inventário ou contagens anteriores como atuais.
- **FR-015**: O sistema DEVE preservar brutos e tabelas de outras fontes. Valores, cobertura, proveniência e parâmetros de critérios sem dependência do Idealista DEVEM permanecer equivalentes, mesmo em tabelas compartilhadas reconstruídas.
- **FR-016**: Uma execução reprovada NÃO DEVE deixar um conjunto misto de saídas vigentes como resultado concluído. O conjunto anterior DEVE continuar disponível e a retomada DEVE ser identificável, sem duplicação nem perda de evidência.
- **FR-017**: O sistema DEVE verificar compatibilidade com agosto/2025 usando uma referência histórica identificada: formato legado, seleção, resolução territorial, deduplicação e interpretação. Divergência inesperada DEVE ser investigada e NÃO DEVE ser aceita silenciosamente como atualização de novembro.
- **FR-018**: O relatório agregado DEVE reconciliar ocorrências, anúncios únicos, duplicatas, exclusões e conflitos; mostrar cobertura por nível e método, antes e depois, itens vazios e limitados, amostras elegíveis e efeitos sobre valores próprios, herdados e normalização.
- **FR-019**: Comparações entre capturas DEVEM separar ganho de cobertura e mudança de seleção de eventual variação de preço; NÃO DEVEM apresentar diferenças entre amostras distintas como evolução do mercado.
- **FR-020**: O plano do piloto externo DEVE definir, antes das chamadas, provedor, finalidade, dados mínimos enviados, licença e condições de persistência/reutilização, amostra máxima, limite de chamadas, teto financeiro e critério de precisão e validação. Limites ausentes DEVEM manter chamadas desabilitadas; nenhum gasto está autorizado por esta spec.
- **FR-021**: O piloto DEVE tratar o serviço externo como fonte declarada e registrar consulta, resposta utilizável conforme licença, instante, precisão, alternativas, decisão e custo, sem editar o bruto. Credenciais DEVEM permanecer fora dos artefatos versionados; dados enviados DEVEM se limitar ao necessário para a localização.
- **FR-022**: A validação externa DEVE considerar incerteza e consistência com a CAOP e com o contexto comprovado. Ponto representativo de rua, bairro ou município NÃO DEVE ser apresentado como coordenada exata nem comprovar, sozinho, a freguesia do imóvel.
- **FR-023**: O piloto DEVE medir aceitos, rejeitados, ambíguos, sem retorno, não avaliáveis e falhas técnicas, distinguindo verificação independente de mera concordância com o contexto. Sem evidência suficiente, o resultado DEVE continuar não validado.
- **FR-024**: Resultados externos aceitos DEVEM respeitar os limites do piloto e ser refletidos nas saídas locais afetadas. Falha técnica do piloto DEVE permanecer pendente ou reprovada; não obter correspondência após consulta válida pode ser resultado legítimo, com motivo.
- **FR-025**: O reprocessamento real DEVE ser demonstrado no ambiente local com verificações de dados e comparação de preservação; simulação NÃO DEVE substituir evidência de importação, reconstrução ou piloto externo real.
- **FR-026**: A documentação DEVE explicar seleção, execução e retomada, regras territoriais, enriquecimento, limites e leitura dos resultados. Relatórios versionados DEVEM conter somente agregados, sem anúncios individuais, títulos, endereços ou coordenadas exatas.

### Key Entities

- **Snapshot selecionado**: mês, inventário, execução da captura, integridade e ocorrências; distingue o lote novo dos anteriores.
- **Item da coleta**: território consultado, estado, totais declarados e obtidos, páginas e arquivo quando existir.
- **Anúncio normalizado**: identidade, valores e contexto declarados, proveniência, duplicatas e conflitos, mantido em área privada.
- **Resolução territorial**: campo original, território candidato ou aceito, código oficial, método, evidência, situação e motivo.
- **Plano e resultado do piloto**: amostra, limites, condições do provedor, chamadas, precisão, validação e custo; não autoriza enriquecimento irrestrito.
- **Execução de reprocessamento**: insumos e regras, saídas coerentes, estado, verificações e conjunto anterior preservado em caso de falha.
- **Indicador e relatório de cobertura**: amostra, valor ou ausência, origem própria/herdada, período, metodologia e limitações.

## Success Criteria

### Measurable Outcomes

- **SC-001**: 100% dos arquivos e ocorrências esperados reconciliam com o registro, zero arquivos de backup entram e todos os itens vazios/limitados permanecem identificados. Referência inspecionada: 307 arquivos, 23.062 ocorrências e 332 itens nos estados informados.
- **SC-002**: 100% das atribuições aceitas possuem código válido, método e evidência; zero candidatos ambíguos ou não validados entram nos agregados. Todos os campos não resolvidos têm motivo, sem exigir preenchimento artificial de 100% das freguesias.
- **SC-003**: Todas as saídas locais dependentes do Idealista até Gold, catálogo e relatórios correspondem ao mesmo conjunto de insumos e regras aceitos; contagens conciliam e nenhuma medida viola a amostra mínima.
- **SC-004**: 100% dos valores herdados conferem com a origem; cobertura própria e herdada são separadas, incluindo o efeito sobre a normalização.
- **SC-005**: Brutos históricos e tabelas de outras fontes permanecem íntegros; indicadores sem dependência do Idealista conservam valores e significado. Agosto/2025 passa na compatibilidade sem divergência inesperada não resolvida.
- **SC-006**: Reimportar o mesmo conteúdo não duplica brutos; reconstruir com os mesmos insumos e regras produz resultados semanticamente equivalentes. Falha controlada preserva o conjunto anterior e é reportada como falha.
- **SC-007**: O relatório quantifica ausências, recuperações locais, candidatos, conflitos e efeitos nos indicadores, informa a listagem limitada e não afirma completude nacional ou de captura sem evidência.
- **SC-008**: O piloto real, quando habilitado pelos gates definidos no plano, respeita 100% dos limites de amostra, chamadas e gasto; cada caso possui situação e avaliação de precisão. Zero chamada ocorre antes dos gates. Não há promessa de ganho mínimo antes da avaliação.
- **SC-009**: A entrega separa a evidência real do reprocessamento local da evidência do piloto externo. Se um gate ou execução necessária do piloto permanecer pendente, essa parte não é declarada concluída nem substituída por simulação.

## Assumptions

- O usuário-alvo é o operador/analista, por execução e consulta locais; nenhuma nova interface de produto é necessária.
- Concelho e município são equivalentes neste escopo; `Município` é o campo exportado. Freguesia é unidade distinta e não pode ser deduzida apenas do concelho.
- A captura nova já foi realizada fora deste repositório. Esta feature consome seus arquivos e registro, sem ampliar o método de coleta nem alterar a constitution ou o scraper.
- Dados das outras fontes já disponíveis são insumos da reconstrução de tabelas compartilhadas; isso não autoriza sua recoleta ou transformação independente.
- A região continua sendo a da fonte, conforme 012. Completar um valor exige relação comprovada nessa hierarquia, inclusive nas ilhas.
- Captura limitada e ausência legítima são aceitas como cobertura honesta; erro de ingestão, divergência de inventário e validação reprovada continuam bloqueando.
- O piloto pode concluir que provedor ou dados são inadequados, com resultado explícito e localizações não aprovadas ainda ausentes/candidatas. A escolha técnica e os gates quantitativos pertencem ao plano.
- Alterações esperadas nos indicadores decorrem dos dados e recuperações validadas, mantendo a metodologia vigente. Specs anteriores permanecem como registro dos respectivos lotes.

## Clarifications

### Sessão 2026-11-28

- Q: Qual alcance de “todo o pipeline”? → A: Idealista até Gold, catálogo e relatórios locais; preservar os dados das outras fontes.
- Q: Quais períodos reprocessar? → A: Reprocessar novembro/2026 completamente com a captura nova e verificar compatibilidade com agosto/2025.
- Q: Como tratar campos territoriais ausentes? → A: Incluir enriquecimento por serviço externo, com precisão, licença e custo a definir, usando também algum tipo de aproximação pelos dados existentes.
- Q: Qual critério de aceite para a listagem limitada? → A: Aceitar o reprocessamento com cobertura honesta: limitação e ausências explícitas; falhas técnicas de ingestão continuam bloqueando.
- Q: Quando uma localização aproximada pode entrar nos agregados? → A: Somente com correspondência territorial única e validada; manter aproximações ambíguas como candidatos separados.
- Q: Como delimitar o enriquecimento externo? → A: Começar com piloto limitado; definir amostra e teto no plano antes de qualquer chamada, sem gasto autorizado nesta etapa.

## Clarification Review

- Escopo funcional, domínio/dados, integração, edge cases e sinais de conclusão foram cobertos pela inspeção e pelas respostas acima.
- Interação foi resolvida pelo fluxo local de operação, diagnóstico e relatórios; não foi necessária pergunta sobre nova interface.
- Requisitos não funcionais pertinentes são preservação, integridade, privacidade, reprodutibilidade e limites do piloto. Não há meta de tempo de execução acordada nem necessidade de presumir uma.
- Terminologia segue concelho = município, códigos CAOP, região da fonte e amostra própria/herdada. Provedor, configuração técnica e valores dos gates serão definidos no `sdd-plan`; não são autorizações implícitas.

## References

- [Formato e relatório anteriores](../007-idealista-formato-atual-relatorio/spec.md).
- [Marts e catálogo](../011-marts-indicadores-catalogo/spec.md) e [herança de aluguel](../012-aluguel-distrito-regiao/spec.md).
- [Exploração geográfica anterior](../../assessments/enriquecimento-geogrfico-posterior-dos-anncios-idealista/explora.md): contexto histórico; contagens e condições de provedor precisam de verificação atual.
- [Memória da coleta por concelho](../../../.planning/memory/coleta-idealista-por-concelho-2026-11-26.md) e [evidências desta especificação](../../../.planning/memory/idealista-reprocessamento-013-especificacao.md).

## Decisão de execução — Google (2026-11-28)

O autor confirmou o uso de Google Geocoding e o armazenamento, já empregados no processo anterior, e solicitou remover restrições internas que reabrissem esse assunto. Essa decisão satisfaz a definição de provedor/licença/persistência de FR-020 para Google. Permanecem os limites financeiros/de chamadas, privacidade, proveniência e validação territorial. Não é autorização de novo gasto.

## Decisão após avaliar o piloto — cobertura aceita (2026-11-28)

O autor considerou insuficiente o ganho de quatro anúncios recuperados e decidiu encerrar o enriquecimento externo do Idealista, assumindo as ausências explícitas no nível de freguesia. Preservar as quatro correspondências já validadas e o resultado vigente: 20.564 anúncios com freguesia (89,17%) e 2.498 sem freguesia aceita (10,83%), entre 23.062 anúncios com concelho validado.

Não ampliar piloto, trocar de serviço ou realizar novas consultas. Política operacional disabled/no_budget/teto vazio; orçamento e respostas do piloto concluído permanecem como evidência histórica. O rebuild vigente continua reproduzível offline pelo pacote aceito. Anúncios sem freguesia permanecem elegíveis nos agregados municipais conforme as regras existentes; não entram nos agregados de freguesia por imputação. Falhas técnicas de ingestão continuam bloqueando. A decisão é de benefício observado e não cria restrição ao Google ou aos demais fluxos.
