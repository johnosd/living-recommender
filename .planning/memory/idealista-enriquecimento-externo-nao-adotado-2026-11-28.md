# Idealista — enriquecimento externo encerrado após o piloto

Decisão direta do autor após conhecer o ganho de quatro anúncios recuperados: "então acho que não é valido. melhor assumirmos essa perta pequena no nivel de freguesia". Encerrar novas consultas externas e aceitar ausências explícitas; não ampliar a amostra ou trocar automaticamente de serviço para perseguir cobertura.

Preservar as quatro correspondências já validadas INE/CAOP e o lake vigente `013-google-20261128T2155`, completed. Cobertura: 20.564/23.062 anúncios com freguesia (89,17%); 2.498 sem aceite de freguesia (10,83%). Todos têm concelho validado. Os ausentes continuam nos agregados municipais elegíveis e ficam fora dos agregados de freguesia; não imputar. Falhas técnicas de ingestão permanecem bloqueantes.

Configuração ativa `config/idealista_enrichment.yml`: enabled=false, budget_status=no_budget, max_cost=null, approval_ref=null. Orçamento de US$ 1 e respostas do piloto são evidências históricas nos pacotes privados selados, sem nova autorização de gasto. Não alterar esses pacotes, chaves, restrições da chave, Google Routes ou a API habilitada na nuvem como efeito desta decisão de produto. Google e armazenamento continuam permitidos; a não adoção é pelo baixo benefício observado, sem restrição legal/licença nova.

O rebuild pode ser repetido offline com `.data/enrichment/idealista/2026-11/013-google-pilot-propagated/accepted.json` para manter as quatro decisões históricas. Não precisa de novo geocoder, captura ou reconstrução para encerrar a estratégia.

Prova privada `013-enrichment-closure-proof.json`: gate no_budget, zero chamadas, 15 caminhos promovidos inalterados, quatro atribuições preservadas, nenhuma mutação de nuvem/chave. Relatórios principal e do piloto, JSON, README, runbook e artefatos 013 sincronizados. As notas anteriores sobre provedor escolhido e orçamento aprovado descrevem o piloto histórico; esta decisão prevalece sobre continuidade ou adoção operacional do enriquecimento Idealista.
