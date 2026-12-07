# ALERT.LOG — runbook de leitura e diagnóstico

Registro **operacional** do aplicativo (`alert.log`) e do ambiente de desenvolvimento (`vm-alert.log`), inspirado no *alert log* de bancos de dados. Responde "o que aconteceu, quando e com que gravidade", sem guardar dados de cliente.

## 1. O que é — e o que não é
| Registro | Onde | Serve para | Não serve para |
|---|---|---|---|
| **`alert.log`** | pasta de logs | eventos do aplicativo: sessões, importações, backups, migrações, integridade, erros | provar a origem ou a integridade de uma medição |
| **`vm-alert.log`** | pasta de logs | sinais da VM de desenvolvimento lidos do journal (**observado** × **hipótese**) | produto distribuído: não faz parte do instalador |
| **Trilha de auditoria SQLite** (`import_audit`, `scalar_audit`) | dentro do banco | prova transacional: SHA-256, bytes, origem de cada importação | diagnóstico operacional |

O log operacional **nunca** substitui a trilha de auditoria: um evento `MHM-2001` diz "uma importação terminou", a trilha diz "estes bytes entraram". Eles não são cruzados automaticamente.

## 2. Onde ficam
- Linux: `~/.local/state/mhm-independent/logs/` · Windows: `%LOCALAPPDATA%\MHM-Independent\logs\` (**Windows não testado**).
- **Fora do repositório**, de propósito: nunca são versionados. Pasta `0700`, arquivos `0600` (POSIX).
- `python alert_log.py where` mostra o caminho em uso.

| Variável | Padrão | Efeito |
|---|---|---|
| `MHM_LOG_DIR` | pasta acima | muda a pasta (os testes usam uma temporária) |
| `MHM_LOG_MAX_BYTES` | 5 MiB | tamanho que dispara a rotação |
| `MHM_LOG_BACKUPS` | 5 | quantos arquivos rotacionados guardar (`alert.log.1` … `.N`); o mais antigo é descartado |
| `MHM_LOG_LEVEL` | `INFO` | nível mínimo gravado |

Retenção é **limitada** por configuração. Para guardar mais tempo, aumente `MHM_LOG_BACKUPS`; nada é apagado de outra forma.

## 3. Formato
Uma linha = um objeto JSON (UTC, ASCII). Campos: `ts`, `level` (`INFO|WARNING|ERROR|CRITICAL`), `code`, `event`, `component`, `msg`, `run` (id da execução do processo), `cid` (id de correlação da operação), `ver` (versão do produto), `pid`, `f` (campos extras, só escalares) e `suppressed` (quando eventos repetidos foram agregados).

## 4. Como ler
```bash
tail -F ~/.local/state/mhm-independent/logs/alert.log                       # acompanhar ao vivo
tail -F ~/.local/state/mhm-independent/logs/alert.log | jq -c '[.ts,.level,.code,.msg]'
python alert_log.py tail -n 30 --level WARNING                              # formatado, filtrável
python alert_log.py tail --code MHM-4002
python alert_log.py summary                                                 # contagens por nível e código (sem mensagens)
python alert_log.py check                                                   # linhas malformadas (exit 1 se houver)
grep '"level":"CRITICAL"' ~/.local/state/mhm-independent/logs/alert.log*
```
Para seguir uma operação inteira, filtre pelo `cid`: `jq -c 'select(.cid=="abc123def456")'`.

## 5. Códigos de evento (estáveis: nunca renumerar)
### Produto (`alert.log`)

| Código | Nível padrão | Evento |
|---|---|---|
| `MHM-1001` | INFO | `APP_START` |
| `MHM-1002` | INFO | `APP_END` |
| `MHM-1003` | INFO | `LOG_SUPPRESSED` |
| `MHM-1004` | WARNING | `PREVIOUS_SESSION_ABNORMAL_END` |
| `MHM-1005` | WARNING | `ALERT_LOG_EVENTS_LOST` |
| `MHM-2001` | INFO | `IMPORT_OK` |
| `MHM-2002` | WARNING | `INPUT_REJECTED` |
| `MHM-2003` | INFO | `BATCH_IMPORT_DONE` |
| `MHM-2004` | ERROR | `WEB_REQUEST_FAILED` |
| `MHM-3001` | CRITICAL | `DB_INTEGRITY_FAILED` |
| `MHM-3002` | ERROR | `AUDIT_MISMATCH` |
| `MHM-3003` | INFO | `AUDIT_OK` |
| `MHM-4001` | INFO | `BACKUP_OK` |
| `MHM-4002` | ERROR | `BACKUP_FAILED` |
| `MHM-4003` | WARNING | `BACKUP_REJECTED` |
| `MHM-4004` | INFO | `RESTORE_OK` |
| `MHM-4005` | ERROR | `RESTORE_FAILED` |
| `MHM-5001` | INFO | `MIGRATION_OK` |
| `MHM-5002` | WARNING | `MIGRATION_BLOCKED` |
| `MHM-5003` | ERROR | `MIGRATION_FAILED` |
| `MHM-5004` | WARNING | `MIGRATION_REJECTED` |
| `MHM-6001` | WARNING | `CALC_REJECTED` |
| `MHM-7001` | ERROR | `CSI_FAILURE` |
| `MHM-8001` | INFO | `RESOURCE_SNAPSHOT` |
| `MHM-8002` | WARNING | `LOW_DISK_SPACE` |
| `MHM-8003` | WARNING | `LOW_MEMORY` |
| `MHM-9001` | CRITICAL | `UNHANDLED_EXCEPTION` |
| `MHM-9999` | ERROR | `UNKNOWN_EVENT_CODE` |

### VM (`vm-alert.log`)

| Código | Nível padrão | Evento |
|---|---|---|
| `VM-1001` | WARNING | `UNCLEAN_SHUTDOWN_EVIDENCE_AT_MOUNT` |
| `VM-1002` | WARNING | `PREVIOUS_BOOT_NO_SHUTDOWN_MARKER` |
| `VM-2001` | CRITICAL | `OOM_OBSERVED` |
| `VM-2002` | ERROR | `HUNG_TASK_OBSERVED` |
| `VM-2003` | ERROR | `LOCKUP_OBSERVED` |
| `VM-2004` | ERROR | `DISK_IO_ERROR_OBSERVED` |
| `VM-2005` | INFO | `VIRTUAL_FLOPPY_IO_NOISE` |
| `VM-2006` | CRITICAL | `KERNEL_PANIC_OBSERVED` |
| `VM-3002` | WARNING | `CLOCK_OR_TIMER_DELAY_OBSERVED` |
| `VM-4001` | WARNING | `SSH_DROP_OBSERVED` |
| `VM-5001` | WARNING | `HYPOTHESIS_ABRUPT_END_HOST_LEVEL` |
| `VM-5002` | INFO | `HYPOTHESIS_HOST_SCHEDULING_DELAY` |
| `VM-6001` | INFO | `RESOURCE_SNAPSHOT` |
| `VM-6002` | WARNING | `RESOURCE_LOW` |

`MHM-7001` (falha CSI) está **reservado**: não há caminho de execução CSI ainda, então nada o emite. Nenhum código afirma compatibilidade física.

## 6. Diagnóstico de banco (fluxo DBA)
1. **`MHM-3001` CRITICAL — integridade falhou.** Pare de escrever no banco. Não restaure por cima: copie o arquivo original para um lugar seguro, depois restaure um backup **em destino novo** (`snapshot(backup, novo, purpose='restore')`) e confira `MHM-4004`. Rode `python audit.py banco.sqlite`.
2. **`MHM-3002` ERROR — auditoria encontrou divergência** (`mismatch`: bytes diferentes do registro de importação; `orphan`: registro sem medição). Os contadores estão em `f`. A causa **não** está no log: investigue a trilha SQLite.
3. **`MHM-4002/4005` — backup ou restauração falhou.** `f.exc` traz a classe do erro; `MHM-8002` perto do evento indica disco cheio. O destino **não** foi criado (publicação atômica).
4. **`MHM-4003` — operação recusada** (destino existe, banco não é do MHM): é aviso, não falha de dados.
5. **`MHM-5002` — migração bloqueada** por colisões: nada foi publicado; veja `python migration_v2.py banco.sqlite --plan`.
6. **`MHM-1004` — sessão anterior terminou sem fim registrado.** Observação: o processo não existe mais e não deixou registro de saída. **A causa não é determinada pelo log** (queda de energia, kill, travamento da VM). Cruze com `vm-alert.log`.
7. **`MHM-9001` CRITICAL — exceção não tratada.** `f.exc` e `f.frames` (arquivo:linha e função, sem código-fonte nem variáveis) localizam o ponto.

## 7. VM de desenvolvimento
```bash
python vm_alert.py scan --dry-run     # mostra o que a análise concluiria, sem gravar
python vm_alert.py scan               # grava (idempotente: o mesmo boot não duplica)
python vm_alert.py snapshot           # memória/disco agora
```
- `basis=observed`: mensagem literalmente presente no journal (contagem e primeiro/último horário; **nunca a linha bruta**).
- `basis=hypothesis`: explicação compatível, **não comprovada**, com `confirm` dizendo onde verificar (por exemplo `VBox.log` no host).
- `VM-2005` (disquete virtual) é ruído conhecido e não indica problema no disco de dados.
- Só o que o guest viu é observável. Pausa, suspensão ou reset aplicado pelo **host** não deixam rastro no guest: por isso aparecem como hipótese.
- Para evidência melhor numa próxima ocorrência, reduza o intervalo do `sysstat` (hoje 10 min) e mantenha o journal persistente (já está).

## 8. Regras de privacidade
- Mensagens e campos passam por sanitização: segredos (`password=`, `token`, `Bearer …`), e-mails, hex longo, caminhos (reduzidos ao nome do arquivo), caracteres de controle (impede forjar linhas) e valores entre aspas em exceções.
- Nomes de ativo/ponto, valores de onda e caminhos pessoais **não** são registrados; campos com nomes como `waveform`, `values`, `password`, `path` viram `[REDACTED]`.
- **Nunca** versione, anexe a issues ou cole logs brutos. Para publicar, use `python alert_log.py summary` (só contagens) e revise antes.

## 9. Comportamento sob falha
- O log **nunca** levanta exceção nem bloqueia a operação: espera o lock por até 2 s, depois cai para uma linha em `stderr` (`ALERT.LOG INDISPONIVEL …`), no máximo uma por minuto.
- Quando volta a funcionar, grava `MHM-1005` com quantos eventos foram perdidos.
- Evento só é gravado **depois** do resultado real; uma operação que falha nunca deixa um "OK" no log.
- Repetições do mesmo código/componente são agregadas (5 por minuto; 20 para `ERROR`); o próximo evento traz `suppressed=N` e o fim da sessão grava `MHM-1003`. **`CRITICAL` nunca é suprimido.**
- `ERROR/CRITICAL/WARNING` fazem `fsync`; `INFO` não (um corte brusco pode perder os últimos `INFO`).

## 10. Limites conhecidos
- Windows: o travamento usa `msvcrt` e a verificação de processo usa `ctypes`; **não testados**. Permissões `0600/0700` só valem em POSIX.
- A agregação é por processo (cada processo tem seu limite).
- Integrado até agora: backup/restauração, migrações (v2, revisão 1 e escalar), recusa de pacotes, falha de integridade no diagnóstico, importação (`mhm.ingest`), lote, auditoria, cálculo numérico e ciclo de vida da CLI, da GUI e da interface web. **Interface web:** só recusas (400/403), falhas de banco (503) e exceções (500) são registradas, apenas com o caminho da rota (nunca a query); requisições bem-sucedidas não geram evento.
- `python -m unittest` não carrega o `conftest.py`: defina `MHM_LOG_DIR` para não escrever no log real durante testes.
