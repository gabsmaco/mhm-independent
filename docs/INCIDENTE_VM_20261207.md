# Incidente da VM de desenvolvimento — 07/12/2026 (resumo sanitizado)

**Estado: causa raiz NÃO comprovada.** Este documento separa o que foi **observado** do que é **hipótese**. Gerado a partir de `vm_alert.py scan` (journal e `sysstat`); nenhuma linha bruta, IP ou nome de usuário está aqui.

## Sintoma
A sessão SSH deixou de responder; o `last` registra a sessão como `crash` e a VM reiniciou às 16:52 UTC. O último trabalho em curso era a verificação do P2-5 (criação de venvs e `pip install`).

## Observado
| Fato | Evidência | Código |
|---|---|---|
| O journal do boot anterior **termina às 16:17:01** (entrada do cron) **sem marcador de desligamento do systemd** | último registro do boot -1; nenhuma mensagem `systemd-shutdown`/`Reached target`/`Journal stopped` | `VM-1002` |
| O boot seguinte **exigiu recuperação do ext4** (6 inodes órfãos removidos) | mensagens de montagem do `sda1` (4 linhas) | `VM-1001` |
| **Não há** OOM, *hung task*, lockup, kernel panic nem erro de I/O em disco real no boot anterior | nenhuma ocorrência das mensagens correspondentes | — |
| Aparecem avisos de relógio/timer: *Long readout interval* (15:52:34) e *hrtimer: interrupt took 17,8 ms* (16:15:40) | 3 mensagens no boot anterior, 2 no atual | `VM-3002` |
| Erros de leitura `fd0` (disquete virtual) em todo boot | 7 por boot; ruído conhecido | `VM-2005` |
| O guest estava **saudável até a última amostra (16:10)**: memória usada < 10 %, swap 0, sem varredura de páginas, `%iowait` ≤ 0,4 %, `%steal` 0, carga ≤ 0,3 | `sar` com resolução de 10 min | — |
| O hipervisor é **VirtualBox** (`systemd-detect-virt` = `oracle`) | | — |

## Hipótese (não comprovada)
- **`VM-5001`:** a interrupção foi **abrupta e externa ao guest**: pausa, suspensão ou reset aplicado pelo host/VirtualBox, ou perda do convidado sem tempo de gravar log. É a única explicação compatível com *journal sem desligamento + recuperação do ext4 + ausência de causa no guest*.
- **`VM-5002`:** os avisos de relógio são compatíveis com a vCPU ter ficado sem executar por um tempo no host.
- **Limite:** o guest não enxerga o que o host fez. O `sar` tem resolução de 10 min e a última amostra é de 16:10, **7 minutos antes** do fim do journal. Um pico curto entre 16:10 e 16:17 **não pode ser descartado**.

## Como confirmar (precisa do host, fora do alcance desta VM)
1. `VBox.log` da VM no host, procurando pausa, suspensão, reset ou erro por volta de 16:17 UTC.
2. Se o host entrou em suspensão ou hibernação no mesmo horário.
3. Na VM, reduzir o intervalo do `sysstat` para 1 minuto e manter o journal persistente (já está), para a próxima ocorrência.

## Não confundir com outro travamento
Durante o trabalho posterior houve **um segundo travamento, sem relação com a VM**: a suíte de testes ficou parada por mais de 5 min. A causa foi um **defeito meu** (`AttributeError` em `app.main` quando recebe um `Toplevel`, escondido pelo `except` genérico do `suite.py` atrás de um `messagebox` modal que ninguém clica). Foi corrigido, tem teste de regressão, e o `conftest.py` agora faz diálogos modais **falharem** em vez de bloquear.

## Registro
`vm-alert.log` local (fora do repositório): 8 achados gravados, idempotente. Resumo: `python alert_log.py summary` e `python vm_alert.py scan --dry-run`.
