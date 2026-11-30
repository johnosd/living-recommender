# Piloto territorial Idealista — Google Geocoding

**Decisão do autor após avaliar o ganho:** encerrar o enriquecimento externo do Idealista e aceitar as ausências explícitas no nível de freguesia. Preservar as quatro correspondências já validadas e a cobertura final de 20.564/23.062 anúncios (89,17%); os 2.498 restantes (10,83%) ficam sem freguesia aceita. Não ampliar a amostra, trocar de serviço ou realizar novas chamadas. A política ativa está disabled/no_budget/teto vazio; a autorização de US$ 1 e as respostas abaixo são evidências históricas do piloto concluído. Esta decisão não restringe o uso geral dos serviços Google.

Avaliação executada em 2026-11-28: **100 consultas válidas, uma associação territorial validada para quatro anúncios**. As demais consultas continuam fora dos agregados de freguesia: 84 ambíguas e 15 candidatas sem validação suficiente. Não houve consulta externa do conjunto completo de anúncios.

O autor aprovou uso/armazenamento Google, **até US$ 1 para este piloto** e a habilitação de Geocoding em `cv2000-0`. Não há autorização de recorrência. A configuração versionável permanece desabilitada; as políticas privadas conservam a mesma amostra e o consumo anterior.

| Medida | Resultado |
| --- | ---: |
| Consultas distintas na amostra dirigida | 100 |
| Respostas válidas na execução final | 100 |
| Consultas ambíguas | 84 |
| Candidatas sem validação suficiente após revisão | 15 |
| Associação territorial validada | 1 |
| Anúncios recuperados por essa associação | 4 |
| Tentativas totais, incluindo recusas e diagnóstico | 104 de 120 |
| Falhas técnicas históricas, corrigidas | 4 |
| Falhas técnicas na execução final | 0 |
| Teto financeiro autorizado | US$ 1,00 |
| Reserva conservadora estimada, incluindo margem | US$ 0,832 |
| Limite pela tabela, antes de tributos e franquia | US$ 0,52 |
| Custo efetivamente faturado | Pendente de evidência |

A amostra contém 50 consultas residuais, 44 controles administrativos e seis casos ambíguos. Nos 44 controles, a identidade oficial foi conferida nos metadados do INE: 30 tiveram concordância estrita dos nomes administrativos de todas as alternativas Google; em 14, essa concordância estrita não foi demonstrada. Diferença de nome pode envolver alias ou outro nível territorial: esses 14 não são automaticamente erros. Essa medida compara nomes/códigos e **não mede a precisão do endereço de um imóvel**. Amostra dirigida, sem referência independente de endereços, não permite calcular acurácia populacional.

## Validação e incorporação

O caso aceito declara a união **São Pedro – Lapas – Ribeira Branca, em Torres Novas**. A classificação territorial 2025 dos [metadados oficiais do INE](https://www.ine.pt/ine/json_indicador/pindicaMeta.jsp?varcd=0014632&lang=PT), já coletados separadamente no projeto em 2026-11-13 e reconferidos por SHA256, confirma o código `141921`, a designação oficial e o município `1419`. A resposta Google não foi usada como sua própria referência.

Ambas as alternativas Google têm nome administrativo compatível, sem partial_match, e seus envelopes ficam dentro da mesma freguesia CAOP 2025. A aceitação refere-se à **freguesia explicitamente nomeada nos metadados**, sem tratar ponto representativo como coordenada do imóvel. Quatro anúncios antes sem freguesia foram associados; decisão, fonte, revisor e evidências permanecem no pacote privado vinculado ao snapshot, CAOP, avaliação e política.

A incorporação foi reconstruída até Gold e catálogo em `013-google-20261128T2155`. O relatório principal de novembro traz a cobertura resultante. A freguesia passa a ter quatro anúncios, ainda abaixo dos dez elegíveis necessários para mediana própria; as regras estatísticas e a herança existentes permanecem.

## Custo, correção técnica e proveniência

As quatro recusas iniciais retornaram HTTP 200/REQUEST_DENIED; foram preservadas como falhas técnicas, sem convertê-las em ausência geográfica. Após autorização explícita, Geocoding foi habilitado no projeto confirmado pelo autor; depois do intervalo de propagação, a amostra inteira respondeu. A [documentação Google](https://developers.google.com/maps/documentation/geocoding/guides-v3/get-api-key) prevê alguns minutos entre a habilitação e o uso. Não houve mudança de chave, ampliação das restrições da chave ou habilitação de outra API administrativa.

As recuperações descontaram tentativas e reservas anteriores: 120/US$ 1 iniciais, depois 118/US$ 0,984, depois 116/US$ 0,968. A execução final consumiu 100 tentativas, totalizando 104. A retomada da exportação usou as 100 respostas em cache, sem chamada adicional; os hashes das 100 respostas e do manifest Google foram conferidos.

A reserva de US$ 0,008 por tentativa inclui margem sobre os US$ 0,005 da primeira faixa paga na [tabela oficial Google](https://developers.google.com/maps/billing-and-pricing/pricing). Não se pressupõe franquia gratuita, nem se afirma que chamadas recusadas foram cobradas. Custo estimado não é fatura. O piloto não contrata plano ou recurso recorrente.

Foram enviados somente nomes de localidades e contexto municipal/país. Consultas, respostas, coordenadas representativas, decisões individuais e credenciais ficam fora do Git. Este relatório contém apenas agregados e referências territoriais oficiais.
