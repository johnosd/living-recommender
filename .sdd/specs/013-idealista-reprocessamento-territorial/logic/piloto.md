# Lógica do piloto e aceite territorial — 013

## Gates antes de rede

`run_pilot` recebe consultas, política, diretório privado, provedor injetado e instante. A política inválida nunca deve chamar o colaborador.

1. `budget_status=no_budget` ou teto vazio: retornar `status=no_budget`, `requests=0`. Zero numérico não é vazio, mas requer aceite explícito de custo zero.
2. Disabled: retorno `disabled`. Provedor não implementado, amostra não selada, precisão/validação sem política ou aprovação financeira sem referência: retorno de gate pendente, sem HTTP. Google é o provedor selecionado; seu uso e armazenamento já foram confirmados pelo autor. Gates de trial/licença do adaptador alternativo OpenCage não se aplicam ao Google.
3. Registrar a fonte, usar a chave do processo Google existente e preservar dados mínimos antes de habilitar. Não comprar plano, criar conta ou reutilizar credencial alheia nesta feature.
4. Até 100 consultas distintas/120 tentativas totais, incluindo erros e retry, 1/s, um worker; timeout 15 s, no máximo um retry para erro transitório. 401/402/403 param o piloto; 429 respeita Retry-After sem exceder o teto. Não trocar de provedor automaticamente.

**Emenda financeira aprovada em 2026-11-28**: autor autorizou até US$ 1 neste piloto Google. `budget_status=approved`, `max_cost=1`, `approved_zero_cost=false`, referência de aprovação e selo continuam obrigatórios. Reserva conservadora por tentativa: US$ 0,008, incluindo margem sobre a tabela US$ 0,005; antes de cada HTTP/retry, persistir a reserva cumulativa e impedir que a próxima tentativa ultrapasse o teto. Cache não consome nova tentativa. Mudança de política não reinicia ledger. `cost=null` permanece até evidência de faturamento, separado de `estimated_cost_upper_bound`. O caminho de custo zero continua exigindo aceite explícito e não autoriza um orçamento pago por inferência. Configuração versionável disabled; execução/revisão usam cópia privada imutável da política aprovada.

Parâmetros Google: `address` geográfico mínimo, `components=country:PT`, `language=pt`; conservar todas as alternativas devolvidas. OpenCage usa `countrycode=pt` e até cinco alternativas; não usar `limit=1` nem `min_confidence` para esconder ambiguidade. Filtro espacial só quando comprovado pelo contexto. Timeout e mensagens nunca incluem URL com `key`; traduzir erro externo para código local fixo. Cliente HTTP é injetável e não registra requests completos.

## Amostra e referência

Aplicar os estratos e limites de research.md, seleção determinística por hash com seed registrada. Separar referência usada na consulta de evidência usada para avaliar: não considerar concordância com o próprio contexto uma validação independente. Referência inexistente implica `not_evaluable`, sem acurácia inventada.

Enviar só logradouro/localidade extraível e contexto territorial necessário. Remover tipo do imóvel, preço, nome de pessoa/agência, contato e identificador do anúncio; se a extração não conseguir fazer isso com segurança, não enviar o caso. Não abrir anúncio, não navegar no Idealista e não geocodificar todos os títulos.

## Aceite por campo

- País diferente de PT, código CAOP incompatível, resultado sem contexto suficiente ou alternativas administrativas divergentes: não aceitar.
- Sem bounds/precisão utilizável: candidato não validado. `confidence` isolado não decide.
- Construir envelope de incerteza da resposta e cruzar com geometrias CAOP no mesmo CRS. Nunca atribuir CRS com `set_crs` para fingir reprojeção; usar transformação real. O continente e as ilhas têm CRS distintos na origem; converter cada grupo corretamente.
- Se envelope toca limite ou intersecta mais de uma unidade no nível pretendido: ambíguo nesse nível, mesmo que o ponto central caia em uma única unidade. Município pode ser aceito e freguesia continuar ambígua.
- Resultado único no espaço ainda exige consistência textual/contextual e revisão independente no piloto. Centróide de município ou nome de freguesia homônimo não é endereço de imóvel.
- Revisão do piloto registra território aceito por campo, evidência, revisor e motivo. Discordância conhecida impede promoção; manter alternativas. Nenhum limiar de similaridade substitui essa decisão.

## Incorporação

Gerar pacote de decisões aceitas preso ao snapshot SHA, à CAOP e à política de validação. Reprocessamento offline consome apenas esse pacote, sem chamar API. Uso e armazenamento Google estão confirmados. Atualizar agregados locais somente com decisões territoriais independentes e validadas; candidatos continuam privados. Limites de trial pertencem apenas ao adaptador alternativo OpenCage. O núcleo P1 pode ser validado sem API; a story de piloto não fica concluída por esse fato.

Cache privado e journal impedem repetição acidental de chamadas. Reexecução respeita os mesmos limites cumulativos do piloto, inclusive após interrupção. Nunca registrar o segredo na consulta serializada, URL, exceção, manifest ou relatório agregado.
