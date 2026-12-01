# Consulta municipal larga inspirada na BaseFinal.csv

2026-12-01. Autor pediu consulta no notebook semelhante à tabela/ranking legado e corrigiu
a referência de BaseFinalv2.csv para J:/MPAlugueisLisboa/Bases/Imoveis/BaseFinal.csv.
Inspeção somente de cabeçalho/contagem: BaseFinal tem 7278 linhas por imóvel, com atributos
individuais e indicadores municipais/Ranking_Geral/Ranking_Regional. Não importar anúncios,
contatos, coordenadas ou valores antigos para a Gold/notebook.

Entregue a parte independente dessa comparação: analytics/queries/municipios_painel_gold.sql
e seção 5.1 de analytics/notebooks/validar_gold.ipynb. Uma linha por município, 62 colunas
de criterion_id do catálogo mais território/amostras/origens/contagens: 308 linhas/87 colunas.
LEFT JOIN preserva toda a dimensão. Critério pendente aparece nulo; não há imputação.

Parâmetro SQL ? = TIPOLOGIA; aluguel mensal usa essa tipologia, €/m² usa ALL conforme a Gold.
posicao_aluguel_nacional/regiao_fonte ordenam apenas a mediana mensal de forma crescente,
com dense_rank/empates, NULLS LAST e posição nula para ausência. Não são o ranking composto
do legado. Regiões são da fonte Idealista, não NUTS; unidades e fontes atuais ficam no dicionário
do catálogo e nas consultas detalhadas. Não renomear taxas por 10 mil como contagens absolutas.

Pergunta estruturada enviada: só tabela municipal/ordenação por critério ou também recriar
Ranking_Geral/Ranking_Regional. A correção do nome do CSV não respondeu essa decisão;
o cálculo composto permanece aberto. Não implementado ranker, nova normalização ou pesos.
Código legado de ranking foi inspecionado sem executá-lo; soma valores em escalas diferentes
e tem expressão string * -1 nos critérios negativos. Não transportar essa fórmula como ranking aprovado.

Validação: notebook integral por nbclient, 18 células de código, 32 verificações sem alerta,
Parquet intactos por SHA256; saída detalhada privada .pytest_tmp/validar_gold_painel_executado.ipynb.
Consulta testada com T0/T2/T3/ALL: 308 DICO únicos, ordem crescente correta, referência com n>=10,
critério pendente nulo e mediana própria nula quando origem herdada. T0 conserva 19 ausências.
Arquivo entregue sem outputs; Ruff/nbformat aprovados. Sem alteração da Gold, do engine014,
do CSV legado ou dos contratos; auditoria 014 continua Convergência Pendente (34/37).
