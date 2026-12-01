# Seleção local: uma troca recuperável

Serializar geração/aprovação/seleção/recuperação pelo lock OS `.locks/gold-export.guard`, não um marcador que fica preso após crash. Usar msvcrt no Windows/fcntl em POSIX segundo padrão local, com implementação própria em `pipelines/export/transaction.py`, pois helper 013 fixa outro nome/erro. Não criar framework de transações genérico.

## Algoritmo

1. Validar root, run_id e versão estritos; recusar reparse/hardlink/traversal antes de escrita. Lock não bloqueante → busy. Exigir resolver journal pendente antes de nova seleção.
2. Se current existe, ler estritamente e conferir hash/compatibilidade do pacote referenciado. Ilegível ou alterado → current_invalid; não adivinhar. Primeira activate aceita ausência; rollback sem histórico → previous_missing.
3. Revalidar integralmente alvo. Para rollback, exigir versão explicitamente identificada anteriormente ativada com journal committed. Preservar todos os pacotes. Alvo igual vigente íntegro → unchanged e current byte a byte intacto.
4. Escrever journal prepared durável com before/after e hashes (after contém id da operação). Criar current temporário exclusivo no diretório published; flush/fsync. before_replace event sob lock.
5. Conferir novamente alvo/inventário e current == before; os.replace temporário → current no mesmo volume. Esse replace é o ponto de commit. after_replace event ainda sob lock. Flush do diretório onde suportado; documentar limite Windows.
6. Marcar journal committed. Se erro antes de commit, marcar aborted mantendo before; se efeito incerto, recovery_required. Não retornar falha com afirmação de preservação se commit ocorreu; registrar/reconciliar o resultado efetivo.

Não copiar todos os arquivos para diretório vigente mutável. Leitor fixa uma data_version a partir de current lido uma única vez e usa arquivos dessa versão; não relê current entre downloads.

## Recuperação pública

recover_selection(root,run_id) adquire mesmo lock e lê journal:
- current exato == after e alvo íntegro → committed; finalizar journal.
- current exato == before (ou ausência se before=null) e pacote anterior íntegro → aborted; candidato aprovado continua preservado.
- qualquer outro estado, ponteiro ilegível ou pacote necessário inválido → recovery_required; somente diagnóstico, sem seleção automática.
- journal terminal coerente → devolver mesmo resultado; terminal incoerente → recovery_required.

Não exigir rede, não reconstruir pacote, não escolher versão mais recente e não remover lockfile por tempo. Rollback histórico é nova seleção explícita; não é o mecanismo automático de recuperação.

Refinamento C-001/T022: gravações atômicas usam temporário exclusivo por tentativa no mesmo diretório.
Após interrupção, resíduos completos ou parciais anteriores permanecem privados; não são fonte de
verdade nem precisam ser sobrescritos/removidos para recuperar. Conferir journal definitivo/current,
repetir sua finalização com novo temporário e manter a reentrada idempotente.

## Verificações complementares obrigatórias

T016 testa subprocessos distintos (não só callback): disputa pelo lock, morte forçada antes/depois do commit, leitura simultânea fixando versão, falhas Windows de replace por arquivo aberto, current inválido, alvo adulterado, rollback desconhecido e reentrada na mesma operação. Fault-injection apenas em raízes temporárias; nunca no published real. POSIX rename documentado não é prova de durabilidade a queda física de energia/volume de rede; alvo suportado é filesystem local Windows/Linux. Nenhum hardware especial é gate.

