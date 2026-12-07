# CHECKPOINT

## Sessão 1 — 07/12/2026, cerca de 12:20–13:00 (America/Bahia) — Claude (claude.ai, Linux em nuvem)

- **Base:** `main` @ `b573ef2` ("MHM Independent - baseline ChatGPT C80"). Tag local `snapshot-c80-parcial-20261207`, que **não foi enviada** ao remoto.
- **Branch:** `claude/prototipo-natal`.
- **Testes:** baseline reproduzida, com 604 testes e 95 subtestes aprovados (pytest/Xvfb, Python 3.12.3, NumPy 2.5.5). `unittest discover` também passou com 604 testes. Ver `auditoria/TESTES_BASELINE_20261207.txt`.
- **Hashes:** 323/323 conferidos contra `BASELINE_SHA256.json`.
- **Alterações:** nenhuma em arquivos da base. Foram acrescentados apenas:
  - `CHECKPOINT.md`;
  - `auditoria/AUDITORIA_INICIAL_20261207.md`;
  - `auditoria/sondas_20261207.py`;
  - `auditoria/SONDAS_20261207.txt`;
  - `auditoria/TESTES_BASELINE_20261207.txt`.
- **Evidências:** estática (leitura de código) e sintética (sondas). **Nenhuma evidência física.**
- **Achados:**
  - P0-1: repositório público, contrariando o `CLAUDE.md`.
  - P1-1: timestamp sem normalização duplica medições.
  - P1-2: `user_version` ambíguo e banco misto sem migração.
  - P1-3: backup falha para banco só com escalares.
  - P1-4: pico da FFT retangular sem correção, divergente entre telas.
  - P2 e P3 estão listados na auditoria.
- **Limitações:**
  - Windows e CSI físico não testados.
  - Fontes originais (RBMsuite, CHM, IL) não reabertas.
  - C80 reconciliado e C81 P12 não localizados.
  - **Esta sessão não é a revisão C81.**
- **Próximo objetivo:** corrigir P1-3, P2-3, P2-4 e P2-1, em mudanças pequenas com testes. Depois, propor o esquema v2 unificado (P1-1 e P1-2) para revisão. Ver o plano na seção 5 da auditoria.
- **Dependências do Gabriel:**
  1. Decidir se o repositório volta a ser privado (P0-1).
  2. Localizar os ZIPs C80 reconciliado e C81 P12.
  3. Conseguir uma amostra CSI autorizada ou confirmar a demonstração sintética.
  4. Conseguir uma máquina ou VM Windows 10/11 para o build.
- **Documentação (sessão 1b, 07/12, cerca de 13:30):** criada a pasta `docs/`:
  - `COMECE_AQUI.md`: guia de entrada.
  - `ARQUITETURA.md`.
  - `BANCO_DE_DADOS.md`: dicionário de dados e consultas de DBA.
  - `SUPORTE_RUNBOOK.md`: atendimento, procedimentos e tabela de erros.
  - `FORMATOS_DE_ARQUIVO.md`.
  - `CONTRIBUINDO.md`.
  - `PLANO_NATAL.md`.

  Todos os comandos e consultas SQL dos documentos foram executados numa cópia temporária com dados sintéticos, e as mensagens de erro citadas foram reproduzidas. Novo achado P3 (rotas fora do diagnóstico) acrescentado à auditoria.
- **Apresentação (sessão 1c):** criada a pasta `apresentacao/`, separada do programa, com `README`, `ROTEIRO`, `PERGUNTAS_E_RESPOSTAS` e `CHECKLIST_DO_DIA`.
- **Material recebido e NÃO incorporado:** em 07/12 o Gabriel enviou 7 ZIPs (4 conteúdos distintos):
  - binários `RBMsuite/sys/*.dll`;
  - código descompilado (`_native.c`);
  - IL completo e excertos de IL de cálculo (`CalcLib`).
  
  Os metadados indicam *CompanyName = Emerson Process Management, Copyright (C) 2005-2012*. Nada disso foi copiado para o repositório nem usado como base de código. Ver `CONTRIBUINDO.md` §7 e a decisão pendente registrada na issue #1.
- **Risco:** sem amostra autorizada até 14/12 e sem Windows até 15/12, a demonstração de 25/12 será sintética e rodará em Linux ou em Windows não homologado.

## Sessão 2 — 07/12/2026 (Claude Code local, VM Linux) — implementação

- **Sincronização:** `origin/claude/prototipo-natal` = `46cef91`, sem alterações concorrentes. O Claude online encerrou sem alterar nada.
- **Baseline na VM antes de qualquer mudança:** 604 testes e 95 subtestes aprovados (Python 3.12.3, NumPy 2.5.5, pytest/Xvfb).
- **P1-3 corrigido (`backup.py`):** `snapshot()` aceita qualquer banco com ao menos uma tabela MHM (`measurements`, `scalar_history`, `neutral_routes`). Antes exigia `measurements`.
  - `required_table` continua aceito (texto ou lista) e, se informado, é imposto.
  - SQLite arbitrário ou vazio continua recusado, sem deixar arquivo nem temporário.
  - Sem mudança de esquema nem de dados.
- **Testes novos:** `test_backup_scalar.py` (6 casos: só escalar, misto, restore em destino novo, SQLite arbitrário, SQLite vazio, tabela explícita). Antes da correção, 2 falhavam (só escalar e restore).
- **Depois:** 610 testes e 95 subtestes aprovados.
- **Evidência:** sintética. Nenhuma evidência física.
- **Próximo:** P2-3 e P2-4, depois P2-1, depois proposta de esquema v2 para revisão.

### Entrega 2 — P2-3 e P2-4 (commit `P2-3/P2-4`)
- **P2-3:** a CLI `mhm.py` não sobrescreve mais o espectro. Recusa nome existente **antes** de gravar no banco, cria o arquivo em modo exclusivo (`'x'`) e termina com mensagem limpa, sem traceback.
- **P2-4:** novo módulo `safe_read.py` (`read_limited`, 16 MiB, o mesmo limite do pacote). `mhm.ingest` e `scalar_history.ingest_scalars` verificam o tamanho antes de ler e durante a leitura. Como o lote e a GUI usam essas funções, herdam o limite.
- **Testes novos:** `test_cli_limits.py` (5 casos). 4 falhavam antes. Depois: **615 testes e 95 subtestes aprovados**.
- **Docs:** README e `docs/` atualizados. `BASELINE_SHA256.json` não foi alterado (registra a base recuperada).
- **Limite conhecido:** o 16 MiB cobre o arquivo, não a contagem de linhas. Nenhum limite de memória derivado foi medido.

### Entrega 3 — P2-1 (chaves estrangeiras)
- `mhm.connect()` abre a conexão de escrita com `PRAGMA foreign_keys=ON`; `mhm.ingest` passa a usá-la. É o único escritor com FK declarada (`import_audit` → `measurements`). `scalar_history` e `route_store` não declaram FK, então não mudam.
- Linhas órfãs já existentes **não são apagadas nem bloqueiam** novas importações; continuam visíveis em `PRAGMA foreign_key_check` e no diagnóstico. Limpeza fica para decisão explícita do titular.
- Testes novos: `test_foreign_keys.py` (3 casos; 2 falhavam antes). Suíte: **618 testes e 95 subtestes aprovados**.
- Próximo: proposta de esquema v2 (P1-1/P1-2) como documento para revisão, sem aplicar a bancos existentes; depois matriz de paridade funcional.

### Entrega 4 — esquema v2 (P1-1 e P1-2), opt-in
- Novo `migration_v2.py`: `plan()` (somente leitura) e `migrate_v2()` (cópia migrada, origem intocada). Timestamp em UTC mais `timestamp_original`, `user_version=2` para o banco inteiro, índices v2 por tabela presente.
- Colisões e timestamps inválidos são **relatados e bloqueiam a publicação**; nada é removido. Verificação de conteúdo idêntico (SHA-256) e auditoria escalar idêntica antes de publicar.
- `mhm.ingest` normaliza para UTC e guarda o original **somente** em bancos v2; bancos v1 mantêm o comportamento antigo.
- Doc: `docs/ESQUEMA_V2.md`. Testes: `test_migration_v2.py` (11 casos). Suíte: **629 testes e 95 subtestes aprovados**.
- **Não aplicado a nenhum banco existente.** Decisão pendente de revisão: criar bancos novos já em v2.

### Entrega 5 — P1-4 (rótulo de janela e convenção)
- `spectrum_lab.amplitude_label(kind, unit)` e `SCALLOPING_NOTE`. O cálculo **não mudou** e as métricas gravadas continuam as mesmas (revalidação do relatório intacta).
- Painel HTML e relatório técnico passam a trazer a nota de scalloping. A área de análise mostra janela, convenção (pico, máximo do bin) e unidade no cabeçalho, e indica que RMS, pico a pico e dominante são valores gravados (FFT retangular).
- Números da nota medidos com seno sintético de 2,0 a meio bin (N=1024): retangular 1,276 (−36 %), hann 1,698 (−15 %), hamming 1,636, flattop 1,998 (−0,1 %). O texto inicial dizia "menos de 0,1 %" para flattop; corrigido antes do commit.
- Testes: `test_amplitude_labels.py` (3 casos). Suíte: **632 testes e 95 subtestes aprovados**.
- **Pendente:** vetores sintéticos de DC e Nyquist; decidir qual janela exibir por padrão no painel (hoje retangular, rotulada).

### Entrega 6 — vetores de DC e Nyquist (`test_spectrum_edges.py`, 5 testes)
- DC mantido: bin 0 exato (3,0) em todas as janelas. DC removido: espectro nulo; tom sobre DC mantém a amplitude (2,0 ± 0,002) e esvazia o bin 0. Parseval: a potência total confere em todas as janelas para tom na grade.
- Nyquist, janela retangular: exato (1,5 no último bin).
- **Novo achado P3 (limitação, não erro de FFT):** com hann e flattop, um tom **exatamente** no Nyquist lê certo no último bin, mas o bin vizinho (N/2−1) recebe o peso unilateral ×2 e lê **mais alto** (hann 1,535; flattop 2,905 para um tom de 1,5), então o dominante sai um bin abaixo. Hamming não é afetado (1,305). Só atinge tons a ~1 bin do Nyquist, região normalmente atenuada pelo anti-aliasing. Cálculo **não alterado**; o teste documenta o comportamento.
- Correção de rota: minha primeira leitura da sonda dizia que o último bin zerava; estava errada (eu li `a[0]` no lugar de `a[-1]`). Os testes foram escritos de novo sobre os valores medidos.

### Entrega 7 — matriz de paridade funcional inicial
- `docs/MATRIZ_PARIDADE.md`: 17 linhas (referência, implementação atual, lacuna, evidência, teste de aceitação, prioridade). **Nenhuma linha foi observada no MHM 5.50**: a referência é hipótese genérica até haver fonte autorizada. Linhas 16 e 17 marcadas como bloqueadas por procedência e fora de escopo. Nenhum material de terceiros foi aberto ou usado.

### Entrega 8 — `calibration.py` (matriz de paridade, linha 2)
- Registro de calibração imutável e auditável: sensibilidade, unidade do sensor (`V`, `mV`, `counts` com `volts_per_count` explícito), offset, ganho, unidade de engenharia (validada contra `unit_conversion_lab.UNITS`) e origem (`declarada`, `folha_de_dados`, `certificado_de_calibracao`). Fórmula pública e linear: `eng = (bruto − offset) / ganho / sensibilidade`. Impressão digital SHA-256 do registro canônico (referência de auditoria, não assinatura).
- Todo resultado carrega `validated_physically=False` e o rótulo "NAO VALIDADO FISICAMENTE". Nenhum modelo de sensor ou instrumento é presumido.
- **Ainda não persistido no banco** (exigiria mudança de esquema): fica para depois da revisão do esquema v2.
- Testes: `test_calibration.py` (9 casos, 14 subtestes). Suíte: **646 testes**.

### Entrega 9 — banco de demonstração sintético (`demo_data.py`)
- Gera, de forma **determinística** (semente fixa), 3 ativos, 6 pontos e 20 dias de medições diárias de 4096 amostras a 5120 Hz, mais o histórico escalar RMS. Tudo entra pelos caminhos públicos (`mhm.ingest`, `ingest_scalars`) com `synthetic=True`, então tem a auditoria normal. Um ponto de rolamento (`BOMBA-02/MOT-LOA`) degrada (1×/2× e impactos repetitivos) e cruza ATENÇÃO e depois CRÍTICO com limites de 3 e 5 mm/s (RMS); os demais ficam NORMAL. As razões de frequência são ilustrativas, **não** de um rolamento real.
- Não sobrescreve, publica por `os.link` e limpa o temporário. Tamanhos limitados (1–120 dias; 256–65536 amostras, potência de 2).
- Medido: 120 medições em 2,2 s e 9,9 MB; auditoria `ok`; relatório gerado. **Dado para P2-7:** o painel HTML dessa base levou 2,8 s e gerou 6,4 MB (cresce com a quantidade de medições).
- Correção de rota: a primeira calibração da degradação deixava o ponto com falha em RMS ≈ 2,9, abaixo do limite de 3; o teste inicial só passava por acaso. Aumentei a degradação, endureci o teste (exige NORMAL → ATENÇÃO → CRÍTICO, sem melhora) e confirmei antes de commitar.
- Testes: `test_demo_data.py` (8 casos). Suíte: **654 testes**.

### Entrega 10 — spike da nova UX: UI web local (`webui/`), `docs/UX_SPIKE.md`
- `webui/api.py` (puro, sem Tk, sem escrita), `webui/server.py` (loopback, só GET, `Host` checado, CSP estrito, estáticos em lista fixa, erros JSON sem traceback) e `webui/static/` (HTML, CSS claro/escuro, JS sem dependências): árvore de ativos, tendência com limites e estados em forma e cor, forma de onda, espectro com janela selecionável, zoom, arraste, cursor, teclado, estados de carga e erro. Origem, unidade e janela sempre visíveis.
- **Medido** (120 medições): 9–17 ms por requisição de dados, 45–50 KiB por gráfico; o painel HTML estático da mesma base levou 2,8 s e 6,4 MB.
- Testes: `test_webui_api.py` (8), `test_webui_server.py` (9), `test_webui_static.py` (7).
- **Limite principal: a interface JS nunca foi executada em navegador.** Não há navegador nem Node na VM. Duas instalações de ferramentas de verificação (Chromium via Playwright e o verificador de sintaxe `esprima`) foram **negadas pelo ambiente**; não contornei. Verificado: API, servidor, balanceamento do JS, ausência de sinks perigosos, ids e acessibilidade básica. **Não verificado:** renderização e interação. Defeito achado por revisão de código e corrigido: série vazia deixava `view` nulo e travava o primeiro movimento do mouse.
- Alternativas (Qt, Electron/Tauri) **não foram prototipadas**; a comparação delas é qualitativa e está rotulada assim.

### Entrega 11 — P2-6 (núcleo sem Tkinter)
- A auditoria dizia que 20 módulos de teste falhavam sem Tk. Medido: **só `app.py` misturava** funções puras (importar, exportar painel, auditoria, revisão de rota) com a GUI; os demais módulos de domínio já importavam sem Tk.
- Novo `app_core.py` com essas funções; `app.py` as reexporta (mesmos objetos, verificado por teste), então GUI e importadores não mudam. `test_scalar_audit` e `test_scalar_dashboard` passaram a importar de `app_core` (só o caminho do import; nenhum teste foi removido ou enfraquecido).
- `test_core_headless.py`: importa 25 módulos do núcleo e roda um fluxo completo (importar → painel → auditoria) em subprocesso com Tkinter bloqueado. 3 falhavam antes (sem `app_core`).
- Simulando ausência de Tk e excluindo os testes de GUI: **575 testes do núcleo passam**; os restantes são de GUI e exigem Tk e display.
- Suíte completa: **681 testes e 175 subtestes aprovados**.

### Entrega 12 — P2-5 (dependências reproduzíveis)
- A auditoria apontava `numpy>=1.24,<3` online contra `==1.26.4` offline. **Medido:** a suíte passa igual com NumPy 1.26.4 e 2.5.5 (681 testes cada), então as duas pontas do intervalo estão verificadas; versões intermediárias não foram testadas.
- `requirements-lock.txt` (novo): `numpy==1.26.4` com SHA-256 dos 6 wheels oficiais (cp310–cp312, Windows x64 e Linux x86_64), obtidos dos metadados do PyPI. `requirements.txt` passa a fixar `1.26.4`, igual ao offline. `instalar_windows.cmd` usa `--require-hashes -r requirements-lock.txt`.
- **Verificado:** instalação real a partir do lock em venv novo (1.26.4); um hash adulterado é recusado pelo pip ("THESE PACKAGES DO NOT MATCH THE HASHES").
- **Não verificado:** a execução do `.cmd` no Windows (sem máquina Windows). Python ≥ 3.13 não tem wheel do 1.26.4: falha explícita, de propósito.
- Testes: `test_requirements_lock.py` (4). Suíte: **685 testes e 175 subtestes aprovados**, reexecutada após o reinício forçado da VM.

### Entrega 13 — ALERT.LOG permanente + investigação da VM (Issue #1, comentário 7489571087 lido e atendido)
- `alert_log.py` (novo): `alert.log` em JSON Lines, UTC, níveis INFO/WARNING/ERROR/CRITICAL, códigos estáveis `MHM-NNNN`, `run`, `cid`, versão; rotação por tamanho com retenção configurável, permissões 0600/0700, escrita `O_APPEND` com lock, fallback para stderr, sem recursão, agregação de repetidos (CRITICAL nunca suprimido), marcador de sessão para detectar fim anormal, `excepthook` que registra frames sem código-fonte, sanitização de segredos/e-mails/caminhos/controle. Fica **fora do repositório** e é separado da trilha de auditoria SQLite.
- Integrado: backup/restauração (`MHM-4001..4005`, integridade `MHM-3001`), migração v2, importação, lote, auditoria, cálculo, CLI, GUI (inclui exceções de callbacks Tk) e web UI. Evento só após o resultado real. **Pendente:** nada de log conhecido.
- `vm_alert.py` (novo): lê o journal sem shell, separa `observed` de `hypothesis`, não grava linhas brutas/IP/usuário, idempotente por boot. Detectou e corrigi um falso positivo meu (ModemManager "shutting down..." contado como desligamento do sistema), com teste de regressão.
- **VM (07/12):** causa raiz **não comprovada**. Observado: journal do boot anterior termina às 16:17:01 sem marcador de desligamento; ext4 exigiu recuperação (6 inodes órfãos); sem OOM/hung task/lockup/panic/erro de disco real; guest saudável até a última amostra do sar (16:10, resolução de 10 min). Hipótese: interrupção externa ao guest (host/VirtualBox). Confirmação exige `VBox.log` do host. Ver `docs/INCIDENTE_VM_20261207.md`.
- **Segundo travamento (meu defeito, não da VM):** a suíte parou >5 min porque `app.main(root=Toplevel)` levantava `AttributeError` ao instalar o hook de callbacks, escondido pelo `except` do `suite.py` atrás de `messagebox.showerror` modal. Corrigido (`hook_tk_callbacks`), com testes; `conftest.py` agora faz diálogos modais falharem em vez de bloquear.
- Docs: `docs/ALERT_LOG_RUNBOOK.md` (tabela de códigos gerada do código, `tail -F`, fluxo DBA, privacidade, limites). `.gitignore` bloqueia logs e estado.
- Testes: `test_alert_log.py`, `test_alert_integration.py`, `test_vm_alert.py`. Suíte: **761 testes e 185 subtestes aprovados** (sintético/estático; nenhuma evidência física).
- **Não verificado:** Windows (`msvcrt`, `ctypes`, permissões). Próximo: logs nos módulos pendentes, depois CSI demo sintética identificada. Risco: logs não são autoridade de dados.

### Entrega 14 — roteiro executável da demonstração (`demo_natal.py`)
- Um comando, pasta nova: banco sintético (120 medições) → auditoria SHA-256 → relatório da tendência do ponto com degradação (HTML+JSON) → painel → backup verificado → restauração em destino novo com `integrity_check`. Imprime o status CSI real: **sem integração, sem evidência física**. Recusa pasta não vazia.
- Executado de verdade (7 passos ok). Cobre o fluxo do gate de 25/12 **com dados sintéticos explicitamente identificados**; "importar amostra CSI" continua bloqueado por falta de amostra autorizada.
- Testes: `test_demo_natal.py` (2).
- Atualização: log também em recusa de pacotes (`MHM-2002`), integridade no diagnóstico (`MHM-3001`) e na web UI (400/403 `MHM-2002`, 503 `MHM-2004` novo, 500 `MHM-9001`; só o caminho, nunca a query). Suíte: **768 testes**, 185 subtestes.

### Entrega 15 — persistência da calibração (`calibration_store.py`)
- Tabelas aditivas `calibration_records` (endereçada pelo SHA-256 do registro) e `measurement_calibration` (uma calibração declarada por medição, FK para `measurements`). Gravação idempotente; leitura reconfere o fingerprint e **recusa registro adulterado**; religar uma medição a outra calibração é recusado (decisão explícita futura).
- Verificado: auditoria existente continua sem divergência e o backup carrega as tabelas. **Limite:** registra o que o operador declarou, não é validação física (`CAL_LABEL`); ainda **não** há UI/CLI que aplique a calibração na importação nem migração v2 consciente dessas tabelas (a cópia por backup as preserva).
- Testes: `test_calibration_store.py` (6).

### Entrega 16 — relatório por rota (`route_report.py`)
- Um resumo por ponto da rota salva (última medição candidata, RMS, estado de limite manual, candidatas/incompatíveis), reaproveitando `route_review` e `technical_report` (integridade SHA-256 conferida por ponto). **Ponto sem medição candidata aparece como `SEM_CANDIDATA`, nunca como OK**; origem sintética/declarada não se mistura. HTML escapado e JSON; saída nova (`x`); CLI `python route_report.py --db … --route N --origin … --format …`.
- Limite: candidatas históricas não provam execução da rota, calibração ou coleta física (consta no relatório). Sem integração na GUI ainda.
- Testes: `test_route_report.py` (5). 
