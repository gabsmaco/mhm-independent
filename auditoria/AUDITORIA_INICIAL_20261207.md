# Auditoria técnica inicial — 07/12/2026

Autor: Claude (sessão claude.ai, ambiente Linux em nuvem). Branch `claude/prototipo-natal`, base `b573ef2` (tag local `snapshot-c80-parcial-20261207`).
Escopo: primeiro passo obrigatório do `CLAUDE.md`, que inclui baseline, inventário, riscos P0/P1, arquitetura, dependências e testes.
**Nenhum arquivo da base recuperada foi alterado.** Esta entrega só acrescenta a pasta `auditoria/` e o arquivo `CHECKPOINT.md`.
**Este documento não é a revisão C81.** Ele não reabre as fontes originais (volumes RBMsuite, CHM, IL), que não estão disponíveis neste ambiente.

Tipos de evidência: **E** = estática (leitura de código); **S** = sintética (execução com dados artificiais); **F** = física (nenhuma nesta auditoria).

---

## 1. Baseline

| Item | Resultado | Tipo |
|---|---|---|
| Hashes `BASELINE_SHA256.json` | 323/323 iguais, 0 divergentes, 0 ausentes | S |
| Arquivos versionados | 330 = 323 da baseline + 7 de handoff (`.gitignore`, `BASELINE_SHA256.json`, `CLAUDE.md`, `COORDENACAO_IAS.md`, `HANDOFF.md`, `TESTE_HANDOFF.log`, `publicar-github.ps1`) | S |
| `pytest` sob Xvfb, Python 3.12.3, NumPy 2.5.5, Tk 8.6 | **604 passed, 95 subtests passed** (2 execuções, 11–12 s) | S |
| `python -m unittest discover` (o mesmo que `instalar_windows.cmd` executa) | **Ran 604 tests, OK** | S |
| Mesmos testes em Python 3.13 **sem Tkinter** | 20 módulos falham na coleta (ver P2-6) | S |
| Windows 10/11 | **Não executado.** Nenhum build PyInstaller foi gerado até hoje (C73) | — |
| CSI físico | **Não disponível.** Nenhuma amostra autorizada no repositório | — |

Resultado: a baseline do HANDOFF foi reproduzida. A contagem bate com `TESTE_HANDOFF.log`.
Pendência do `CLAUDE.md`: localizar no PC do Gabriel os ZIPs **C80 reconciliado** (326 arquivos, SHA-256 `6b2dacfd…`) e **C81 P12**, e comparar com esta base antes de promover qualquer linha principal.

## 2. Inventário

- **Código de produção:** 63 módulos `.py` com 4.520 linhas: 60 na raiz e 3 em `portal/` (`store.py`, `web.py`, `admin.py`, além de `schema.sql`). Os maiores são `workspace.py` (292), `app.py` (274) e `suite.py` (149).
- **Testes:** 85 arquivos `test_*.py` com 2.765 linhas.
- **Documentação e evidências de ciclos:** 133 arquivos `*_CICLOnn`/`*_Cnn` (md/txt/json) na raiz.
- **Dependências:**
  - Execução: NumPy (`requirements.txt`: `numpy>=1.24,<3`; `requirements-offline.txt`: `numpy==1.26.4`).
  - GUI: Tkinter.
  - Build: `pyinstaller==6.11.1`.
  - O restante é biblioteca padrão.
- **Grupos funcionais** (pela leitura de código e do `ESTADO_DO_PROJETO.md`):
  - Núcleo de forma de onda: `mhm.py` (FFT retangular, métricas, SQLite), `history.py`, `audit.py`, `backup.py`, `migration.py`.
  - Escalares: `scalar_history.py`, `scalar_audit.py`, `scalar_migration.py`.
  - Captura e recebimento neutro: `capture_bundle.py`, `receive_bundle.py`, `bundle_import.py`, `transfer_paths.py`, `inspect_export.py`.
  - Rotas neutras: `routes.py`, `route_store.py`, `route_review.py`.
  - Análise (laboratórios): `spectrum_lab`, `spectral_metrics_lab`, `iir_filter_lab`, `waveform_filter_lab`, `impact_envelope_lab`, `statistics_lab`, `unit_conversion_lab`, `mechanical_fault_lab`, `band_analysis`, `plot_navigation`.
  - Interface Tk: `app.py` (importador), `workspace.py` (área de análise), `suite.py` (central), `report_workspace.py`, `oil_workspace.py`, `wfv_preview.py`.
  - Relatórios: `technical_report.py`, `dashboard.py`.
  - Óleo: `oil_trend.py`, `oil_workspace.py`.
  - Investigação de formatos do software original: `jet_*_lab.py`, `native_symbols_lab.py`, `legacy_waveform_lab.py`, `wfv_*`, `rbm_*`, `chm_catalog_lab.py`, `help_reference_lab.py`, `csi_*_lab.py`, `il_index.py`.
  - Distribuição: `*.cmd`, `offline_wheels.py`, `release_manifest.py`, `release_acceptance.py`, `acceptance.py`.
  - Portal de suporte local: `portal/`.

## 3. Achados priorizados

### P0 — governança e publicação (decisão do Gabriel)

**P0-1. O repositório está público, mas o `CLAUDE.md`, o `HANDOFF.md` e o `publicar-github.ps1` exigem repositório privado.** (E)
- Os arquivos versionados não contêm código nem binários proprietários, e a varredura não encontrou credenciais, e-mails nem caminhos pessoais (só `/mnt/data` em logs antigos).
- Mas o repositório expõe metadados derivados da análise do software original:
  - `REFERENCIA_IL.json`: inventário de 52 DLLs `RBMsuite/sys/*.dll` com contagem de métodos.
  - `REVISAO_FONTES_C75/C78.json`: nomes e hashes de volumes, RPT e XML de ajuda.
  - Tokens IL citados nos módulos `*_lab.py`.
  - Referências explícitas a MHM/Emerson.
- **Impacto:** exposição pública do propósito e do método de investigação; possível risco comercial ou jurídico, cuja avaliação cabe a um profissional e não a esta auditoria.
- **Correção proposta:** voltar o repositório para **privado**. O app do Claude no GitHub já está instalado, então o acesso continua. Depois, separar os artefatos de investigação (labs e evidências IL/RPT) do produto distribuível (ver P2-8).

### P1 — perda ou duplicação de dados e cálculos exibidos

**P1-1. Timestamp gravado como digitado, sem normalização: a deduplicação falha.** (E+S)
- `mhm.ingest` valida o fuso horário com `utc_timestamp()`, mas grava a string original. A restrição `UNIQUE(asset,point,timestamp,…)` compara texto.
- Sonda PA: o mesmo arquivo e o mesmo instante informados como `12:00-03:00`, `15:00+00:00` e `15:00Z` geraram **3 medições** (ids 1, 2, 3).
- **Impacto:** tendências e alarmes com pontos duplicados. A ordenação do índice SQL também fica por texto, não por instante (o `history.py` corrige a ordem só em memória).
- **Correção:** normalizar para UTC ISO (`utc_timestamp`) antes de gravar e manter a string original numa coluna de auditoria.
  - Isso exige migração versionada. Bancos existentes já podem ter duplicatas, então é preciso de um relatório de deduplicação antes de qualquer remoção.
  - Os escalares (`scalar_history`) já gravam em UTC, então só a forma de onda diverge.

**P1-2. O versionamento de esquema é ambíguo e o banco misto não migra.** (E+S)
- `migration.py` (forma de onda) e `scalar_migration.py` (escalar) gravam ambos `PRAGMA user_version=1`, com significados diferentes.
- O importador (`app.py`) grava forma de onda e escalares **no mesmo banco**. `scalar_migration` recusa esse banco ("Banco misto"). Já `migration.py` marca a versão 1 sem criar o índice escalar.
- Sonda PB: depois da migração de forma de onda, `user_version=1` e o índice `mhm_scalar_history_v1` está ausente.
- **Impacto:** não há caminho de migração para o banco que o próprio aplicativo cria, e a versão do esquema não identifica o estado real do banco.
- **Correção:** uma única linha de versão de esquema para o banco inteiro (por exemplo, `user_version=2` = forma de onda v1 + escalar v1), com migração que trate as duas tabelas, backup antes e restauração testada em destino novo.

**P1-3. O backup pela interface falha para banco só com escalares.** (E+S)
- `app.py` chama `snapshot(db, saída)`, cujo padrão é `required_table='measurements'`.
- Sonda PC: um banco só com `scalar_history` gera `ValueError: Banco sem tabela requerida`.
- **Impacto:** o usuário que só importa históricos escalares (ou óleo, no futuro) **não consegue fazer backup** pelo aplicativo.
- **Correção:** aceitar qualquer uma das tabelas reconhecidas do MHM, com teste de restauração.

**P1-4. Os valores de amplitude exibidos usam FFT retangular sem correção, e outra tela mostra outro número.** (E+S)
- `mhm.analyze` (que grava `dominant_peak` no banco, no painel HTML e no relatório técnico) usa janela retangular.
- Sonda numérica: um seno de 2,0 de pico **meio bin fora** da grade aparece como **1,279** (−36 %). A área de análise (`workspace.py`) usa Hann por padrão e mostra 1,698, enquanto flattop mostra 1,998.
- O RMS total e a integral da PSD estão corretos em todas as janelas (1,4142 = valor teórico). Pico, PSD, ganho coerente e ENBW do `spectrum_lab` conferem com a teoria.
- A limitação está documentada no README desde o C01, mas na demonstração o mesmo ponto aparece com dois picos diferentes, sem indicar qual janela foi usada.
- **Correção:**
  - Exibir sempre a janela e a convenção (pico/RMS) ao lado do valor.
  - Adotar Hann ou flattop no painel e no relatório, ou rotular o valor como "pico em bin, sem correção".
  - Não reescrever `analyze` sem migração, porque as métricas gravadas são revalidadas pelo `technical_report` com tolerância 1e-9.

### P2 — robustez, DBA e distribuição

- **P2-1. Chaves estrangeiras desligadas nas conexões de importação.** (S, sonda PD)
  - `mhm.py`, `scalar_history.py` e `route_store.py` não executam `PRAGMA foreign_keys=ON`, o que o `CLAUDE.md` exige.
  - Uma linha `import_audit` órfã foi aceita. A auditoria a detecta depois como `orphan`, mas o banco não a impede.
- **P2-2. Metadados sem normalização.** (S, sondas PE e PG)
  - `"A"` e `"A "` viram equipamentos distintos.
  - A unidade é texto livre em `mhm.ingest` e não é validada contra `unit_conversion_lab.UNITS`.
  - O timestamp `9999-12-31` é aceito, sem checagem de plausibilidade.
- **P2-3. A CLI `mhm.py` sobrescreve `spectrum.csv` com o modo `'w'`.**
  - O padrão grava sobre o `spectrum.csv` versionado na raiz.
  - Isso contraria a política "não sobrescrever" que o resto do projeto segue.
- **P2-4. Sem limite de tamanho na importação direta.**
  - `mhm.ingest` faz `read_bytes()` do arquivo inteiro.
  - O caminho por pacote tem limite de 16 MiB, mas a CLI, o lote e a GUI não têm.
- **P2-5. Dependências não fixadas no instalador online.**
  - `instalar_windows.cmd` instala `numpy>=1.24,<3`. Neste ambiente veio a 2.5.5, enquanto o offline fixa a 1.26.4.
  - Duas instalações podem ter majors diferentes do NumPy. A 1.26.4 também não tem wheels para Python ≥ 3.13.
  - **Correção:** um único arquivo de lock com hashes, usado pelos dois instaladores.
- **P2-6. Os testes do núcleo dependem do Tkinter.**
  - Sem Tk, 20 módulos de teste falham na coleta, entre eles os de domínio (`test_scalar_audit`, `test_suite` etc.), porque importam a GUI.
  - Isso impede uma CI headless do núcleo e indica acoplamento entre domínio e UI.
- **P2-7. O painel HTML não escala.** (S)
  - Com 400 medições de 2.048 pontos, `dashboard.render` levou 3,3–3,7 s e gerou **16 MB** de HTML.
  - `trend()` é recalculado para cada medição (O(N²)), e todas as formas de onda são embutidas no arquivo.
  - Uma rota real com milhares de medições fica inviável.
- **P2-8. Arquitetura plana.**
  - 145 arquivos `.py` (60 módulos e 85 testes) e mais de 150 documentos e evidências na raiz, sem pacote.
  - Produto, laboratórios de investigação, interface e distribuição estão misturados, e o PyInstaller empacota tudo que for importado.
  - O `CLAUDE.md` pede a separação domínio/persistência/aquisição/UI/portal.
- **P2-9. Windows nunca foi executado.**
  - O backup e as migrações dependem de `os.link` (hard link), que falha em pendrives FAT/exFAT, um cenário provável na demonstração portátil. Isso está documentado, mas não há alternativa implementada.

### P3 — menores

- **Portal (`portal/web.py`):**
  - Usa `HTTPServer` com uma thread só, e um cliente lento bloqueia o servidor. Isso está documentado e é aceitável só em loopback.
  - Os controles estão adequados ao protótipo: validação de Host, CSRF, CSP, `no-store`, limite de corpo e token guardado só como SHA-256.
- **Painel temporário:** `app.py` grava o painel em `%TEMP%` e o arquivo permanece no disco com dados possivelmente industriais (documentado).
- **Tratamento de erros:** `app.py` captura `Exception` genérica em 16 pontos e mostra `str(e)` ao usuário, o que dá mensagens técnicas e esconde a causa nos logs. Não há log estruturado.
- **Diagnóstico:** `diagnostics.TABLES` procura `routes` e `route_points`, mas a tabela real é `neutral_routes`, então as rotas nunca aparecem em `recognized_tables`. Achado durante a documentação.
- **Índices:** a consulta por equipamento usa o índice automático do `UNIQUE` (`SEARCH … COVERING INDEX`). Consultas sem `asset` fazem varredura completa. Ainda não há EXPLAIN com volume representativo.

### Verificado sem problema (E/S)

- SQL sempre parametrizado: nenhuma concatenação de valor encontrada.
- Leituras em `mode=ro` e `query_only`.
- Backup pela API do SQLite com `integrity_check` e publicação sem sobrescrita.
- Recebimento de ZIP robusto:
  - Sem extração.
  - Limites de tamanho e de quantidade.
  - Rejeição de caminhos `..`, nomes reservados do Windows, colisões Unicode e tipos especiais.
  - Rechecagem do SHA-256 na leitura.
- Relatório técnico em snapshot transacional, com recálculo e comparação das métricas.
- Matemática do `spectrum_lab` e do `spectral_metrics_lab` conferida contra a teoria: pico com ganho coerente, PSD com correção de potência, Parseval e ENBW.

## 4. Riscos para o Natal (25/12)

1. Nenhuma amostra CSI autorizada. A demonstração de 25/12 será **sintética e rotulada como tal**, salvo se uma exportação autorizada chegar até 14/12.
2. Windows nunca testado. É preciso uma máquina ou VM Windows 10/11 até 15/12 para o build PyInstaller e os aceites (`preparar_central_portatil_windows.cmd`).
3. As linhas C80 reconciliado e C81 P12 não foram recuperadas. Se existirem com mudanças, é preciso reconciliar antes de criar código novo em cima desta base.
4. P1-1 a P1-3 afetam o fluxo "importar → salvar → tendência → backup" que será mostrado. Devem ser corrigidos com migração e restauração testadas antes da integração da UX.

## 5. Plano proposto (próxima sessão — Claude Code no Linux)

Ordem pensada em mudanças pequenas e reversíveis, cada uma com teste novo que falha antes da correção e passa depois, sem apagar testes existentes:

1. **P1-3:** backup aceita bancos só com escalares. Mudança local, sem alteração de esquema.
2. **P2-3 e P2-4:** a CLI não sobrescreve arquivos e a importação direta ganha limite de tamanho.
3. **P2-1:** `foreign_keys=ON` nas conexões de escrita, com teste de órfão rejeitado.
4. **P1-1 e P1-2:** desenho de **esquema v2 unificado**, com timestamp UTC normalizado, coluna do timestamp original e índice único por instante. A migração inclui:
   - Backup.
   - Relatório de duplicatas, sem remoção automática.
   - Restauração testada em destino novo.
   - Exige revisão do ChatGPT e do Gabriel antes do merge.
5. **P1-4:** rotular a janela e a convenção no painel, no relatório e no workspace. Decidir com o Gabriel qual janela será o padrão exibido.
6. **P2-5 e P2-6:** arquivo de lock único, e separar os imports de Tk para rodar a suíte do núcleo sem GUI.
7. Só depois: spike de stack para a UX (P2-7 e P2-8) e build Windows.

## 6. Reprodução

```
python3.12 -m venv --system-site-packages .venv && .venv/bin/pip install "numpy>=1.24,<3" pytest   # requer python3-tk
PYTHONDONTWRITEBYTECODE=1 xvfb-run -a .venv/bin/python -m pytest -q -p no:cacheprovider
.venv/bin/python -I auditoria/sondas_20261207.py 400
```

Saída das sondas desta sessão: `auditoria/SONDAS_20261207.txt`. O script usa só dados sintéticos em diretório temporário.
