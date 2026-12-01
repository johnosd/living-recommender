# Gold 014 — convergência final

Auditoria sdd-converge de 2026-12-01, após T022–T024. Nenhuma lacuna acionável
encontrada no escopo FR-001–026, SC-001–009 e D1–D8. C-001/C-002 resolvidos.
Status oficial Convergida, 38/38 checkboxes. Resultado Final anexado em
.sdd/specs/014-contrato-exportacao-estatica-gold/plan.md; histórico preservado.

- Execução nesta auditoria: cinco contratos congelados e 18 regressões de
  recuperação/manifesto, 23 passed em 123.69s; base .pytest_tmp/014-converge-final.
- Todas as 14 travas íntegras. Suíte completa corretiva confirmada no log:
  969 passed/1110.12s, 12 avisos pandas existentes; inclui os 23 casos, não somar.
- Fingerprint do engine e 12 insumos atuais conferem com a prova real 004,
  pass/129 dbt/100% de reconciliação. Rules SHA256
  96b3fd110503e60087356336236df3443d4be86e25cb37ba193c54a4ed3e447e.
- Versão A real v9f22145a5c893b8ca6b98bcbb821b0e076b905383c903c3a0bafc8c830136758.
  Seleção A→B→A somente no sandbox; B synthetic-demo. Current real ausente.
- Inventários da prova têm zero alteração/ausência nos 39.183 arquivos
  preexistentes. Os novos artefatos operacionais fazem before/after completos
  diferirem; a garantia correta compara cada entrada preexistente. CSV T2 atual
  confere com o hash registrado no inventário.
- tasks.md byte-idêntico à entrada da auditoria, SHA256
  fbac4b9583c7d1c253947b283a756e9f75e439c6828e68661f5cad226f318cbd.
  Spec muda somente Status; fontes e README preservados nesta auditoria.
- Riscos mitigados confirmados recebem Resolvido:. R-005 mantém a execução
  remota/Linux pendente para entrega; R-008 mantém os limites operacionais de
  crescimento/carga explícitos: carga municipal/comum 20,06 MiB, acima da
  referência ~5 MB da ADR-002, sem SLA novo ou GC automático.
- CI remoto/Linux e scan de segredos no SHA continuam pendentes para entrega
  Git autorizada. Nenhum commit/push/PR, rebuild real, serviço externo ou nova
  ativação foi executado. README já descreve a capacidade e não exigiu edição.

Consultar .docs/evidencias/014-exportacao-gold-local.md e o Resultado Final do
plano. Provas 001/002/003 são históricas e não substituem o engine da 004.
