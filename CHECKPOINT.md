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
- **Risco:** sem amostra autorizada até 14/12 e sem Windows até 15/12, a demonstração de 25/12 será sintética e rodará em Linux ou em Windows não homologado.
