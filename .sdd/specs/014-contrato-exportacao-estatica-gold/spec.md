# Feature Specification: Contrato e exportação estática da Gold

**Slug**: `014-contrato-exportacao-estatica-gold`

**Created**: 2026-11-30

**Status**: Convergida

**Input**: Preparar os dados Gold para o futuro recomendador por um contrato de consumo e exportação estática local versionada. Incluir catálogo e dados municipais e de freguesia, aluguel, clima mensal, qualidade e proveniência; deixar mapas e textos da Wikipedia para outra feature. Incluir geração, ativação local e retorno à versão anterior, mantendo a versão vigente se a validação falhar.

## Context

As features 011, 012 e 013 estão integradas à `main`, com indicadores Gold, catálogo de critérios, normalização, qualidade e aluguel próprio ou herdado. Ainda falta a superfície de dados estáticos que permitirá ao futuro consumidor trabalhar sem acessar o lake ou recalcular essas regras.

A inspeção local em 2026-11-30, sobre o checkout `018d8a50fb32b35a371e72d03d003c787294761a`, encontrou dez tabelas Gold com a mesma `catalog_version`, `0abf4af0ca55`, e dimensões com 308 municípios e 3.259 freguesias:

| Conteúdo disponível | Registros observados |
| --- | ---: |
| Catálogo de critérios | 62 |
| Parâmetros de normalização | 77 |
| Qualidade por critério, nível e variante | 78 |
| Indicadores municipais | 20.328 |
| Indicadores de freguesia | 215.094 |
| Clima mensal municipal | 7.392 |
| Aluguel municipal por tipologia | 1.848 |
| Aluguel de freguesia por tipologia | 19.554 |
| Aluguel de distrito/ilha por tipologia | 168 |
| Aluguel de região da fonte por tipologia | 42 |

Não foi encontrado `published/current.json` na raiz de dados local `.data`. Essas versões e contagens são referências da inspeção, não valores a fixar no contrato para todas as exportações. Ter a mesma versão de catálogo não comprova, sozinho, que todos os arquivos pertencem ao mesmo conjunto de dados.

A decisão da 013 permanece: aceitar ausências explícitas de freguesia e preservar as quatro associações já validadas. Esta feature exporta os resultados aceitos existentes. A revisão dos pesos e faixas provisórios pertence à preparação do ranker; a exportação não a antecipa.

## Scope

### Included

- Contrato verificável dos dados estáticos para o futuro recomendador e site, com exemplos representativos e regras de compatibilidade.
- Catálogo, categorias, rótulos PT-BR/EN, modos, opções, pesos existentes, critérios pendentes e parâmetros de normalização.
- Identidades territoriais necessárias à leitura e às relações dos dados: municípios, freguesias, vínculo entre eles e contexto de distrito/ilha e região da fonte onde aplicável.
- Indicadores municipais e de freguesia, aluguel agregado nos quatro níveis já produzidos, clima mensal municipal, qualidade e proveniência.
- Geração local de pacotes versionados, inventário e validação de integridade, consistência e equivalência com os insumos selecionados.
- Ativação explícita de uma versão local aprovada e retorno a uma versão anterior aprovada, preservando o conjunto vigente em caso de falha.
- Consulta dos dados municipais sem exigir todos os dados de freguesia; acesso às freguesias do município selecionado, conforme a arquitetura existente.
- Diagnóstico operacional, documentação de uso e demonstração sobre a Gold real local, além dos casos sintéticos.

### Out of Scope

- Motor de recomendação, score, filtros de preferências, revisão de pesos/faixas, ranking ou interface do site.
- Geometrias, mapas, simplificação territorial, textos/imagens da Wikipedia e outras peças de conteúdo para o frontend.
- Coleta, enriquecimento, troca de provedor, reconstrução da Gold ou alteração da metodologia, herança e normalização das features anteriores.
- Infraestrutura, envio a serviços externos, publicação pública, S3, CDN, agendamento e operação em nuvem.
- Anúncios individuais, títulos, endereços, contatos, coordenadas de imóveis ou respostas individuais do piloto externo.
- Novas fontes, nova divisão territorial, migração de dados históricos ou remoção automática de versões preservadas.
- Commit, push ou PR de pacotes reais de dados. Exemplos sintéticos e documentação do contrato podem ser versionados conforme o fluxo de entrega próprio.

## User Scenarios & Testing

### User Story 1 - Interpretar um pacote pelo contrato (Priority: P1)

Como responsável pelo futuro recomendador, quero um contrato que descreva os dados estáticos e sua compatibilidade, para ler critérios, territórios e valores sem consultar a estrutura interna do lake.

**Why this priority**: o contrato e exemplos verificáveis já permitem iniciar e testar um consumidor independente, antes da exportação real ou da ativação de versões.

**Independent Test**: validar exemplos completos e inválidos contra o contrato e, com um consumidor de demonstração, identificar um município e uma freguesia, interpretar uma variante de aluguel e apresentar valor, unidade, período, fonte e origem, sem acessar o lake ou calcular ranking.

**Acceptance Scenarios**:

1. **Given** pacote de versão compatível, **When** um consumidor lê o catálogo e um indicador, **Then** entende critério, nível, variante, unidade, valor ou ausência, fonte e período sem inferir esses significados do nome de um arquivo.
2. **Given** valor zero, valor ausente, critério pendente e referência herdada, **When** os exemplos são lidos, **Then** os quatro estados permanecem distinguíveis e o herdado identifica seu nível e território de origem.
3. **Given** versão incompatível, campo obrigatório ausente, referência inexistente ou código territorial com zeros à esquerda perdido, **When** o contrato é validado, **Then** há reprovação explícita com indicação do problema, sem conversão silenciosa para um pacote válido.
4. **Given** consulta municipal, **When** o consumidor obtém os dados necessários, **Then** não precisa ler todas as freguesias do país; as freguesias de um município podem ser obtidas separadamente.

### User Story 2 - Gerar um pacote fiel à Gold selecionada (Priority: P1)

Como operador, quero gerar e verificar um pacote local a partir da Gold aceita, para disponibilizar uma versão reproduzível dos dados processados ao futuro consumidor.

**Why this priority**: entrega a ponte efetiva entre os resultados atuais e o consumo estático, preservando o significado já validado dos dados.

**Independent Test**: exportar uma Gold identificada, ler o pacote sem acesso ao lake e reconciliar territórios, chaves, valores, ausências, metadados e totais; repetir com os mesmos insumos e introduzir falhas em cópias isoladas para conferir a rejeição e a preservação dos originais.

**Acceptance Scenarios**:

1. **Given** conjunto coerente de Gold e referências territoriais, **When** a geração termina aprovada, **Then** todos os conteúdos incluídos têm inventário, integridade, versões e proveniência identificáveis, e seus dados conferem com os insumos.
2. **Given** município com amostra própria insuficiente e mediana herdada de uma origem com amostra suficiente, **When** o aluguel é exportado, **Then** preserva a referência herdada e a amostra própria insuficiente como informações distintas; a mediana não é apresentada como própria.
3. **Given** ausência legítima ou critério com fonte pendente, **When** o pacote é gerado, **Then** informa a ausência e o motivo sem transformá-los em zero, eliminar o território ou inventar observações.
4. **Given** arquivos de insumo divergentes, referência territorial inválida, mudança de insumos durante a execução ou falha técnica, **When** a exportação é avaliada, **Then** é reprovada e não altera o pacote vigente nem os dados de origem.
5. **Given** os mesmos insumos e regras de exportação, **When** a geração é repetida, **Then** mantém a mesma identidade de conteúdo e resultados equivalentes, sem sobrescrever uma versão aprovada com conteúdo diferente.

### User Story 3 - Ativar e restaurar uma versão local (Priority: P2)

Como operador, quero escolher a versão local vigente e retornar a uma versão anterior aprovada, para disponibilizar apenas pacotes íntegros e recuperar a referência anterior sem reconstruir os dados.

**Why this priority**: permite operar e recuperar o consumo local mantendo as versões aprovadas disponíveis, sem depender de publicação em nuvem.

**Independent Test**: usar dois pacotes válidos identificados, ativar o primeiro, ativar o segundo e retornar ao primeiro; repetir com pacote inválido, incompleto ou alterado e com falha controlada, conferindo que a seleção anterior permanece válida.

**Acceptance Scenarios**:

1. **Given** primeira versão aprovada e nenhuma versão vigente, **When** o operador solicita sua ativação, **Then** a referência local passa a identificá-la sem modificar seus dados.
2. **Given** versão vigente íntegra e novo pacote reprovado, **When** sua ativação é tentada, **Then** a operação falha com diagnóstico e a versão vigente permanece selecionada e consultável.
3. **Given** duas versões preservadas e aprovadas, **When** o operador solicita retorno à anterior identificada, **Then** o consumo volta ao pacote anterior completo, sem mistura com arquivos da versão posterior.
4. **Given** versão inexistente ou alterada desde sua validação, **When** é solicitada ativação ou retorno, **Then** a operação é reprovada sem selecionar automaticamente outra versão.
5. **Given** reentrada, interrupção ou operações concorrentes sobre a seleção vigente, **When** as operações são concluídas ou recuperadas, **Then** há uma única seleção completa e identificável, sem ponteiro para candidato incompleto nem perda de versões aprovadas.

### Edge Cases

- Critério pendente sem observações; critério disponível com dados ausentes em parte dos territórios; território sem anúncios.
- Zero legítimo ou por convenção da fonte; nulo com motivo; período anterior ao nacional; dado sinalizado como desatualizado.
- Amostra própria insuficiente com mediana herdada válida; origens diferentes para aluguel mensal e por metro quadrado; variante sem referência.
- Percentis de normalização iguais, valores além de P5/P95 e opções com limites abertos, sem calcular score na exportação.
- Códigos DICO/DICOFRE com zeros à esquerda, nomes com acentos, freguesias homônimas e região da fonte diferente de NUTS.
- Chave duplicada, referência órfã, ausência de um conteúdo obrigatório, arquivo vazio indevido ou valor numérico não representável no contrato.
- Mesma `catalog_version` com dados diferentes; versões de catálogo misturadas; insumos substituídos durante a geração.
- Primeira ativação, reativação da versão vigente, geração idêntica, colisão de identidade com conteúdo diferente e versão de contrato incompatível.
- Arquivo alterado ou removido após validação; interrupção antes da ativação; disputa entre ativações/retornos; referência vigente ilegível.
- Pacotes históricos preservados e ausência de versão anterior disponível para retorno; nenhum desses estados autoriza excluir versões ou escolher outra silenciosamente.

## Requirements

### Functional Requirements

- **FR-001**: O sistema DEVE definir um contrato verificável e versionado para o pacote estático, com conteúdos obrigatórios, tipos, identidades, relações, significados de estados e regras de compatibilidade explícitos. Um consumidor DEVE poder interpretá-lo sem acesso ao lake.
- **FR-002**: O pacote DEVE identificar separadamente a versão do contrato, a versão do catálogo de critérios e a versão do conjunto de dados exportado. Versões de contrato desconhecidas ou incompatíveis DEVEM ser rejeitadas explicitamente pelo validador, sem adaptação silenciosa.
- **FR-003**: A exportação DEVE partir de um conjunto de insumos identificado e coerente, com evidências de integridade e de qualidade da Gold. Igualdade de `catalog_version` NÃO DEVE ser considerada prova suficiente da identidade do conjunto. Insumos inconsistentes ou alterados durante a geração DEVEM reprovar a execução, em vez de produzir mistura de versões.
- **FR-004**: O catálogo exportado DEVE preservar categorias, identificadores, rótulos PT-BR/EN, unidades, direção, metodologia, níveis, modos, opções, limites abertos, pesos atuais, disponibilidade e motivos de pendência. A exportação NÃO DEVE revisar pesos/faixas nem promover critério pendente a disponível.
- **FR-005**: O pacote DEVE preservar os parâmetros de normalização por critério, nível e variante, incluindo tamanho da população de referência, limites, percentis e situação degenerada. NÃO DEVE recalculá-los, aplicar score ou mudar a população considerada na Gold.
- **FR-006**: O pacote DEVE identificar todos os municípios e freguesias das dimensões selecionadas, com códigos oficiais textuais, nomes, vínculo freguesia–município e contexto territorial necessário. Zeros à esquerda e caracteres dos nomes DEVEM ser preservados. A região da fonte DEVE permanecer distinguível das divisões oficiais.
- **FR-007**: Os indicadores municipais e de freguesia DEVEM preservar chaves, variantes, valores, unidades, períodos, fonte, dataset, licença, atribuição, metadados de uso aplicáveis e sinais de qualidade existentes, sem eliminar territórios por ausência de valor.
- **FR-008**: Dados próprios, herdados e ausentes DEVEM ser distinguíveis por observação. Para valores herdados, o pacote DEVE permitir identificar nível e território de origem e conferir o valor referenciado; a herança territorial dos Censos DEVE conservar seu significado específico.
- **FR-009**: A exportação DEVE preservar o aluguel agregado por município, freguesia, distrito/ilha e região da fonte, com tipologia, período, contagens, elegibilidade, outliers, amostra e estatísticas existentes, além das referências herdadas onde existirem.
- **FR-010**: A amostra própria do território e a referência herdada DEVEM permanecer distintas. Mediana e quartis próprios NÃO DEVEM ser apresentados abaixo do mínimo de dez observações elegíveis para a medida correspondente; uma referência herdada só DEVE ser aceita quando corresponder à origem válida e à regra de amostra dessa origem, sem exigir que a amostra própria do destinatário tenha dez anúncios. A procedência das referências de aluguel mensal e por metro quadrado DEVE poder ser verificada separadamente.
- **FR-011**: O clima mensal municipal DEVE preservar meses, janela de referência, métricas, dias válidos, índices, unidades definidas no contrato e proveniência, sem inventar medições mensais próprias de freguesia.
- **FR-012**: A qualidade exportada DEVE conservar cobertura esperada, valores próprios, heranças por nível, ausências, zeros por convenção, períodos anteriores, desatualização e pendências. As contagens DEVEM reconciliar com as observações exportadas conforme o significado de cada campo da Gold.
- **FR-013**: Ausência, zero, amostra insuficiente, critério pendente e dado herdado NÃO DEVEM ser colapsados no mesmo estado. Valores existentes NÃO DEVEM mudar silenciosamente de unidade, precisão ou significado durante a serialização; números não finitos ou não representáveis no contrato DEVEM causar reprovação, sem serem convertidos artificialmente em zero ou nulo.
- **FR-014**: O conteúdo exportado DEVE permitir obter os dados nacionais municipais sem exigir o carregamento de todas as freguesias e obter o conjunto de freguesias de um município identificado. Ambos os acessos DEVEM pertencer à mesma versão de dados.
- **FR-015**: O pacote DEVE ter inventário que permita verificar conteúdos esperados, integridade, tamanho e totais, associando a versão exportada à Gold, às referências territoriais e às evidências de origem utilizadas. Arquivos ausentes, alterados ou relações inválidas DEVEM ser detectáveis antes da ativação.
- **FR-016**: A versão do pacote DEVE identificar seu conteúdo completo, sem depender apenas da versão do catálogo. Os mesmos insumos e regras DEVEM produzir a mesma identidade de conteúdo e resultados equivalentes; anotações operacionais de uma nova tentativa NÃO DEVEM, sozinhas, simular uma nova versão de dados.
- **FR-017**: Versões aprovadas DEVEM permanecer imutáveis e preservadas. Repetir uma exportação equivalente DEVE ser identificável sem sobrescrever os dados aprovados; colisão de identidade com conteúdo diferente DEVE reprovar a operação. Esta feature NÃO DEVE remover versões históricas automaticamente.
- **FR-018**: O operador DEVE poder gerar, validar, ativar e solicitar retorno de versão por um fluxo local documentado, recebendo identificação da execução/versão, resultado e diagnóstico em caso de reprovação. A validação DEVE poder ser executada sobre um pacote existente sem reconstruir a Gold ou ativá-lo.
- **FR-019**: A ativação DEVE decorrer de uma solicitação explícita do operador, que pode acompanhar a geração ou selecionar um pacote existente identificado. Gerar ou validar, por si só, NÃO DEVE substituir a versão vigente. Na primeira ativação, o sistema DEVE suportar a ausência de uma seleção anterior.
- **FR-020**: A referência local vigente DEVE identificar um pacote completo, aprovado e íntegro. Antes de ativar ou retornar a uma versão, sua integridade e compatibilidade DEVEM ser conferidas novamente; versão inexistente, incompatível ou alterada DEVE ser rejeitada.
- **FR-021**: Falha de geração, validação, ativação ou retorno NÃO DEVE deixar um conjunto misto como vigente, perder uma versão aprovada ou trocar a seleção anterior por um candidato reprovado. Interrupções, concorrência e retomadas DEVEM ser identificáveis e resolvíveis sem adivinhar qual versão ficou ativa.
- **FR-022**: O retorno DEVE selecionar uma versão anterior aprovada e identificada, preservando a versão da qual se está retornando. Reativar a versão já vigente DEVE ter resultado consistente, sem modificar o conteúdo do pacote. Falta de versão anterior ou referência vigente ilegível DEVE ser diagnosticada, sem seleção automática de outra versão.
- **FR-023**: A geração e as operações locais DEVEM preservar brutos, Bronze, Silver, Gold, catálogo de consulta, evidências do piloto e demais dados existentes. NÃO DEVEM coletar, enriquecer, reconstruir a Gold ou consumir serviços externos para completar um campo ausente.
- **FR-024**: O contrato e os pacotes DEVEM conter somente agregados, identidades territoriais públicas e metadados seguros necessários ao consumo. NÃO DEVEM expor credenciais, anúncios individuais, dados pessoais, coordenadas de imóveis, respostas individuais de enriquecimento ou caminhos privados do ambiente. Atribuições e metadados de uso existentes DEVEM ser preservados, sem reabrir a decisão de uso/armazenamento Google já confirmada.
- **FR-025**: A documentação DEVE explicar contrato, estados dos dados, versões, geração, validação, ativação, retorno e recuperação de falha; incluir exemplos sintéticos representativos, inclusive de ausência, herança e rejeição, sem depender da existência de um ranker ou site implementado.
- **FR-026**: A conclusão DEVE incluir demonstração real local de exportação da Gold selecionada, reconciliação do pacote, preservação dos insumos e ativação/retorno entre versões aprovadas, distinguindo essa evidência dos testes sintéticos e do CI. A demonstração de outra versão aprovada DEVE usar dados identificados em ambiente isolado quando necessário, sem adulterar o lake vigente.

### Key Entities

- **Contrato de consumo**: versão do formato, conteúdos, tipos, identidades, relações, semântica dos estados e compatibilidade esperada.
- **Conjunto de insumos**: Gold e referências territoriais selecionadas, versões, integridade e proveniência da execução de origem.
- **Pacote estático versionado**: representação completa e identificável dos conteúdos incluídos, com inventário, integridade e resultado de validação.
- **Catálogo e normalização**: critérios, categorias, rótulos, opções, parâmetros e versão já aceitos pela Gold.
- **Território e observação**: identidade municipal ou de freguesia, vínculos e valor por critério/variante, com ausência, qualidade e origem própria ou herdada.
- **Estatística de aluguel e clima mensal**: agregados e referências existentes, com amostra, período e procedência preservados.
- **Seleção local vigente**: identificação do pacote ativo, com estado verificável e possibilidade de retorno a uma versão preservada.
- **Resultado operacional**: operação e versão solicitadas, verificações, resultado, diagnóstico e evidência de preservação/recuperação.

## Success Criteria

### Measurable Outcomes

- **SC-001**: Todos os exemplos válidos são aceitos e todos os casos definidos de incompatibilidade, corrupção, falta de conteúdo obrigatório, duplicidade e referência inválida são rejeitados com diagnóstico identificável.
- **SC-002**: A leitura de volta do pacote real reconcilia 100% das identidades, chaves e observações incluídas com os insumos selecionados, preservando valores, unidades, períodos, ausências, qualidade e proveniência, sem diferenças inexplicadas.
- **SC-003**: 100% dos valores herdados exportados identificam sua origem e conferem com ela; zero referência herdada é apresentada como dado próprio e zero estatística própria viola a amostra mínima aplicável.
- **SC-004**: Um consumidor de demonstração, usando apenas o pacote e o contrato, identifica um município e uma freguesia e interpreta catálogo, normalização, indicador, aluguel, clima mensal e qualidade. A consulta municipal não exige os dados de todas as freguesias.
- **SC-005**: Repetir a geração com os mesmos insumos e regras conserva a identidade de conteúdo e os resultados; os cenários de mudança de dados são identificáveis mesmo quando a versão do catálogo não muda.
- **SC-006**: Todas as tentativas definidas de geração/ativação/retorno com dados inválidos ou falha controlada preservam a seleção anterior válida e os pacotes aprovados. A sequência de duas ativações válidas e retorno recupera exatamente o primeiro pacote, sem mistura de conteúdos.
- **SC-007**: Nenhum arquivo de origem protegido é alterado, nenhuma credencial ou registro individual é exportado e nenhuma chamada a serviço externo é necessária na geração ou na operação local.
- **SC-008**: O resultado informa todos os arquivos, tamanhos, contagens, versões e verificações necessários para conferir um pacote e diagnosticar uma falha, sem exigir inspeção dos dados privados de origem.
- **SC-009**: A entrega apresenta evidência real local do pacote gerado, da equivalência, da preservação e da seleção/retorno, separada da evidência sintética e do CI; execução necessária não demonstrada permanece explicitamente pendente.

## Assumptions

- O operador usa o fluxo local de linha de comando; o consumidor é o futuro recomendador/site ou uma demonstração mínima de leitura. Não há interface de produto a desenhar nesta feature.
- A Gold aceita e as dimensões necessárias já estão disponíveis. Ausência ou inconsistência de insumo é diagnosticada, sem autorizar sua recoleta/reconstrução como parte da exportação.
- JSON estático, contrato em JSON Schema e organização versionada seguem a arquitetura já aprovada. Esquemas concretos, organização física, algoritmos, bibliotecas, comandos e estratégia de testes pertencem ao `sdd-plan`.
- `catalog_version` representa configuração do catálogo e parâmetros de normalização; não substitui a identidade do pacote completo. Períodos de diferentes fontes podem coexistir quando explicitamente preservados, sem fabricar um único período nacional para tudo.
- Os pesos/faixas atuais podem ser exportados como dados existentes, sem ratificá-los para o ranking. Sua revisão, score, clipping e política de cobertura para recomendação ficam para a feature do ranker.
- Aluguel pedido continua distinto de contrato efetivo; cobertura e herança não demonstram localização exata de imóvel nem ausência de mercado onde não houve amostra.
- A região do Idealista continua sendo a região da fonte, conforme 012/013. A exportação não redesenha esse domínio.
- A ativação desta feature é somente a seleção local de pacote. Não comprova publicação pública, funcionamento de site, disponibilidade de infraestrutura ou autorização de gasto.
- Limites físicos de arquivos e eventuais metas de desempenho serão avaliados no plano com o volume real e o carregamento por município; não há SLA novo acordado. Inventário de tamanhos é obrigatório.
- Decisões vigentes sobre fontes e provedores permanecem: sem novas fontes ou enriquecimento Idealista; Google permitido, atribuição preservada e nenhuma nova chamada nesta feature.

## Clarifications

### Sessão 2026-11-30

- Q: Qual conteúdo a primeira exportação da feature 014 deve entregar ao futuro recomendador? → A: Catálogo e dados Gold de municípios e freguesias, incluindo aluguel, clima mensal, qualidade e proveniência; mapas e textos da Wikipedia ficam para outra feature.
- Q: Além de gerar versões locais validadas, esta feature deve permitir escolher a versão vigente e voltar à anterior? → A: Sim: geração, ativação local e retorno à versão anterior, mantendo a versão vigente se a validação falhar. Publicação na nuvem continua fora do escopo.

## Clarification Review

| Categoria | Como foi resolvida |
| --- | --- |
| Escopo funcional | Entrevista confirmou ambos os níveis e operações locais; mapas/Wikipedia, ranker e nuvem ficam fora. |
| Domínio e dados | Inspeção das dez tabelas Gold e dimensões; contrato 011 e herança 012/013 definem identidades, variantes, ausências e proveniência. A spec distingue as três identidades de versão. |
| Interação e UX | Fluxo local para operador, diagnóstico e escolha explícita de versão; não há interface de produto ou confirmação adicional a definir nesta etapa. |
| Não funcionais | Integridade, privacidade, reprodutibilidade e carregamento municipal separado das freguesias. Tamanhos serão medidos; nenhum SLA numérico foi presumido. |
| Integração | Gold existente como produtora e futuro consumidor estático; ativação somente local, preservando a arquitetura e os dados vigentes. |
| Edge cases | Ausências legítimas separadas de falhas técnicas; variantes, heranças, incompatibilidade, entradas mutáveis, corrupção, primeira ativação, colisão, interrupção e concorrência cobertos. |
| Restrições e terminologia | Concelho = município; freguesia é nível distinto; região da fonte não é NUTS; versão de contrato/catálogo/dados e ativação local têm sentidos explícitos. |
| Sinais de conclusão | SC-001–009 exigem validação, equivalência, preservação e demonstração real local, distinguindo fixtures e CI. |

Não restam marcadores de clarificação. Pontos resolvidos pelo contexto aprovado e pela inspeção não geraram perguntas adicionais. Escolhas técnicas e detalhamento quantitativo ficam para o plano.

## References

- [Arquitetura estática, publicação e contrato — ADR-002](../../adr/ADR-002-arquitetura-base-mvp.md), D1/D3/D5/D6.
- [Constitution do projeto](../../../.planning/memory/constitution.md), dados honestos, privacidade, preservação e seleção após validação.
- [Marts e catálogo — feature 011](../011-marts-indicadores-catalogo/spec.md) e [contrato existente do catálogo](../011-marts-indicadores-catalogo/contracts/criteria-catalog.md).
- [Aluguel por distrito/região — feature 012](../012-aluguel-distrito-regiao/spec.md).
- [Reprocessamento e cobertura aceita — feature 013](../013-idealista-reprocessamento-territorial/spec.md).
- [Roteiro do projeto](../../../.docs/plano_plataforma_recomendacao_portugal.md), seções 4.1/4.2, 5 e 8.
