# Contrato estático Gold 1.0.0

`gold-v1.schema.json` define as linhas, envelopes, manifesto e seleção local em JSON Schema Draft 2020-12.
Use `$ref: #/$defs/<entidade>` com os `$defs` locais; não é necessário buscar schemas na rede.
O leitor atual aceita exatamente `contract_version=1.0.0`; catálogo e pacote têm versões independentes.

Cada arquivo de dados contém `contract_version`, `catalog_version` e `rows`. O manifesto liga arquivos ao
conteúdo por SHA256, tamanho e contagem. Municípios ficam em arquivos nacionais; freguesias em
`parishes/<DICO>/`. Fixe uma versão ao iniciar a leitura; não releia current entre arquivos.
Códigos são texto: DICO tem quatro dígitos; DICOFRE tem quatro dígitos e dois caracteres
alfanuméricos maiúsculos (`[0-9]{4}[0-9A-Z]{2}`), conforme CAOP. `0302FA` é válido e deve
ser preservado, assim como os zeros à esquerda. Não converter códigos para números.
As regras completas de chave, relação, amostra, qualidade e identidade estão na feature 014 em `.sdd/specs/`.
JSON Schema sozinho não comprova integridade, relações entre arquivos nem equivalência ao lake.

## Estados e referências

- Zero observado e zero por convenção da fonte conservam `value_status` distintos.
- Ausência é `value=null`, com motivo; critério pendente permanece no catálogo e na qualidade.
- Herança é `origin=herdado` e `origin_reference` com nível/território/critério/variante verificáveis.
  A amostra mínima é da origem e da medida, nunca do destinatário. Contagens e quartis próprios não são herdados.
- `territorial_inheritance` dos Censos descreve outra correspondência territorial e pode coexistir com valor próprio.
- `quality.missing = territories_expected - with_value`, onde with_value conta somente próprios; missing inclui herdados.
- Limites null são abertos; faixas de opções são [mínimo,máximo). Pesos/faixas atuais são provisórios, sem ratificação para o ranker.
- Não recalcular normalização, clipping, aluguel, clima ou score ao ler o pacote.

## Exemplo independente

`examples/gold-v1/valid-package/` é **inteiramente sintético**, derivado do seed Gold de testes, e serve
para documentação/consumo offline. O manifesto identifica a fixture, cujo gate dbt foi exercitado no
planejamento. Não é uma captura real, uma versão operacional vigente nem evidência de produção.
`invalid/` contém linhas intencionalmente inválidas. Pacotes reais não devem ser adicionados ao Git.

```powershell
uv run --locked python packages/contracts/examples/gold-v1/read_example.py --package packages/contracts/examples/gold-v1/valid-package --dico 0101
```

O exemplo não importa pipelines/Gold, não acessa lake/rede e não calcula ranking. Mostra critério,
município/freguesia, normalização, aluguel, mês climático e qualidade, com origem/fonte/unidade/período.
