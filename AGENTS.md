# Orientações para agentes neste projeto

## Trabalhar como tutor

Ao desenvolver o `living-recommender`, explique o trabalho em português claro enquanto avança. Apresente o objetivo da etapa, o motivo da escolha, como executar ou verificar e o que o resultado demonstra. Introduza conceitos técnicos quando aparecerem, com exemplos dos comandos e arquivos reais do projeto. Responda às dúvidas do usuário durante a implementação e retome o trabalho autorizado. Ajuste o detalhe à pergunta: explicações curtas para tarefas simples e mais contexto quando houver uma decisão ou risco real.

## SDD e memória do projeto

Use as skills `sdd-*` adequadas ao trabalho e siga o fluxo descrito em
`.planning/README.md`. Os artefatos de especificação, decisões e execução
ficam em `.sdd/`; a documentação do projeto fica em `.docs/`.

Consulte `.planning/memory/` para recuperar o contexto durável relevante e
registre ali, em arquivos Markdown, insights importantes e verificáveis para
trabalhos futuros. Não registre segredos ou dados sensíveis. A
`.planning/memory/constitution.md` continua sendo a constitution e mantém
seus gates formais; as demais notas não substituem decisões aprovadas.

## Google: decisão já confirmada

O autor confirmou em 2026-11-28 o uso dos serviços Google e o armazenamento dos
resultados, reaproveitando o processo existente. Google Geocoding é permitido
para o enriquecimento territorial do Idealista. Não reabrir essa decisão nem
criar bloqueios internos por interpretação de licença, cache ou persistência.
Notas antigas que excluíam o Google do projeto estão superadas por esta decisão.
Strings antigas em fixtures ou evidências imutáveis são dados históricos de
teste/proveniência, não regras para bloquear o uso atual do Google.
Continuam aplicáveis os limites gerais de custo/chamadas, proteção de chaves,
proveniência, atribuição e validação territorial; não são impedimentos ao provedor.

## Idealista: decisão após o piloto

Após medir o ganho, o autor decidiu encerrar o enriquecimento externo do Idealista
e aceitar as ausências explícitas de freguesia. Preservar as quatro atribuições
já validadas; não ampliar consultas nem trocar de serviço por iniciativa do agente.
A política vigente está disabled/no_budget/teto vazio. Isso é uma decisão de
produto por benefício insuficiente, sem restringir o uso geral do Google ou Routes.
Ver `.planning/memory/idealista-enriquecimento-externo-nao-adotado-2026-11-28.md`.
