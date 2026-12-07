# Arquitetura

Estado em 07/12/2026, versão `0.80.0` (`diagnostics.VERSION`). Este documento descreve **como o sistema é hoje**, não como deveria ser. As melhorias planejadas estão no fim.

## 1. Visão geral

```
                ┌─────────────────────────── Interface (Tkinter) ───────────────────────────┐
                │ suite.py (central) → app.py (importador) · workspace.py (análise)          │
                │                      report_workspace.py · oil_workspace.py · wfv_preview  │
                └──────────────┬───────────────────────────────┬─────────────────────────────┘
                               │ chama funções                 │ lê (somente leitura)
  Arquivos de entrada          ▼                               ▼
  CSV neutro ──────────► mhm.ingest ──────────────┐     history.py / scalar_history.read_scalars
  Lote (manifesto) ────► batch_import.run ────────┤     technical_report.build_report
  Escalares CSV ───────► scalar_history.ingest ───┤     dashboard.render
  Rota CSV ────────────► routes / route_store ────┤     route_review
  ZIP de captura ──────► receive_bundle.verify ───┤
                         bundle_import.import_* ──┘
                                                  ▼
                                    ┌──────────────────────────┐
                                    │  SQLite local (1 arquivo)│ ◄── backup.py · migration.py
                                    │  measurements, import_audit│    scalar_migration.py
                                    │  scalar_history, scalar_audit  audit.py · scalar_audit.py
                                    │  neutral_routes          │    diagnostics.py
                                    └──────────────────────────┘
  Óleo CSV ──► oil_trend.py (só leitura, não grava no banco)
  Portal ────► portal/ (banco SEPARADO tickets.sqlite, servidor HTTP só em 127.0.0.1)
```

**Princípios de projeto** que o código segue de forma consistente e que devem ser mantidos:
- **Offline-first.** Nenhuma chamada de rede, exceto o portal, que escuta só em loopback.
- **Sem sobrescrita.** As saídas são abertas com `open(..., 'x')` ou publicadas com `os.link`. Se o destino existe, a operação falha.
- **Somente leitura por padrão.** Consultas usam `sqlite3.connect('file:…?mode=ro', uri=True)` e, nos relatórios, `PRAGMA query_only=ON`.
- **Origem explícita.** A coluna `synthetic` (0 ou 1) aparece em todas as tabelas de medição, e todas as telas filtram por ela.
- **Auditoria por hash.** O SHA-256 do arquivo original fica guardado. A auditoria recalcula e compara.
- **Falhar fechado.** Entrada inválida gera `ValueError` e nada é gravado: cada importação é uma transação.

## 2. Camadas e módulos

### 2.1 Núcleo (produto)
| Módulo | Responsabilidade | Escreve no banco? |
|---|---|---|
| `mhm.py` | `analyze()` (FFT retangular, RMS, pico a pico, frequência dominante); `ingest()` (CSV `value`, tabela `measurements` e `import_audit`) | Sim |
| `history.py` | `utc_timestamp()`, `history()`, `tree()`, `trend()` com alarmes NORMAL/ATENCAO/CRITICO | Não |
| `scalar_history.py` | Importa e lê escalares (rms, peak, peak_to_peak, overall_unspecified) | Sim |
| `batch_import.py` | Lote a partir de um manifesto CSV. Cada linha é independente | Sim (via `mhm.ingest`) |
| `routes.py`, `route_store.py`, `route_review.py` | Rotas neutras: validação, persistência e comparação com o histórico | `route_store`: sim |
| `technical_report.py` | Relatório HTML/JSON com recálculo e verificação de integridade | Não |
| `dashboard.py` | Painel HTML estático com SVG | Não |
| `oil_trend.py` | Tendência de óleo a partir de CSV | Não (não usa banco) |

### 2.2 Dados e manutenção (DBA)
| Módulo | Função |
|---|---|
| `backup.py` | `snapshot()`: backup online pela API do SQLite, com `integrity_check` e publicação por hard link (não sobrescreve) |
| `migration.py` | Cria uma cópia migrada (índice de histórico + `user_version=1`) para bancos de forma de onda |
| `scalar_migration.py` | O mesmo para bancos **só** com escalares (recusa banco misto) |
| `audit.py` / `scalar_audit.py` | Verificação somente leitura: `ok`, `mismatch`, `orphan`, `legacy_untracked` |
| `diagnostics.py` | ZIP de diagnóstico sem dados nem caminhos (versões, `quick_check`, tabelas) |

### 2.3 Captura e transferência
| Módulo | Função |
|---|---|
| `inspect_export.py` | Inventário (hash e cabeçalho) de uma pasta exportada pelo software do coletor |
| `capture_bundle.py` | Empacota uma pasta autorizada em ZIP com `manifest.json` (SHA-256 por arquivo) |
| `receive_bundle.py` | Verifica o ZIP **sem extrair**: limites, caminhos, hashes e entradas extras |
| `bundle_import.py` | Importa do ZIP verificado um CSV neutro de forma de onda ou de escalar |
| `transfer_paths.py` | Regras de nomes portáveis para Windows (reservados, colisões, Unicode) |

### 2.4 Análise avançada ("labs" usados pela interface)
`spectrum_lab` (janelas e PSD), `spectral_metrics_lab` (ENBW, RMS por banda), `iir_filter_lab`, `waveform_filter_lab`, `impact_envelope_lab`, `statistics_lab`, `unit_conversion_lab`, `mechanical_fault_lab`, `band_analysis`, `plot_navigation`.
São funções puras com NumPy, testadas com vetores conhecidos.

### 2.5 Investigação de formatos (não faz parte do produto)
`jet_*_lab`, `native_symbols_lab`, `legacy_waveform_lab`, `wfv_*`, `rbm_*`, `chm_catalog_lab`, `help_reference_lab`, `csi_*_lab`, `database_structure_lab`, `il_index`.
Servem para estudar os formatos do software original (Jet/Access, WFV, RBM, CHM) **sem distribuir** nenhum conteúdo dele. A saída é sempre agregada: contagens e hashes, nunca valores.
Não devem entrar no instalador do cliente (ver melhoria A3).

### 2.6 Interface
- `suite.py`: **central**. Catálogo de módulos com estado honesto (Parcial, Experimental, Pendente) e abertura das ferramentas em janelas filhas.
- `app.py`: **importador**. Tem os botões de medição, lote, escalar, rota, ZIP, backup, auditoria, painel e diagnóstico. Também tem `--self-test` e `--gui-test` para os aceites do build.
- `workspace.py`: **área de análise**. Hierarquia de ativos, FFT com janela selecionável, forma de onda, tendência, zoom, cursores, marcadores mecânicos, bandas laterais e envelope.
- `report_workspace.py`, `oil_workspace.py`, `wfv_preview.py`: telas especializadas.

### 2.7 Distribuição
- Online: `instalar_windows.cmd`. Offline: `preparar_offline_windows.cmd` e `instalar_offline_windows.cmd` (wheelhouse com manifesto).
- `preparar_instalador_windows.cmd` (importador) e `preparar_central_portatil_windows.cmd` (central): PyInstaller 6.11.1, manifesto `SHA256SUMS.json` (`release_manifest.py`) e aceites (`acceptance.py`, `release_acceptance.py`).

### 2.8 Portal de suporte (`portal/`)
- Banco próprio `tickets.sqlite`.
- `store.py`: abre e consulta chamados por protocolo + token. O token é guardado só como SHA-256.
- `web.py`: HTTP em `127.0.0.1`, com CSRF, verificação de Host, CSP e limite de corpo.
- `admin.py`: linha de comando do operador.
- É um protótipo: **não expor à internet.**

## 3. Fluxo principal (o da demonstração)

1. **Importar.** `app.py` chama `mhm.ingest(db, csv, asset, point, fs, unit, timestamp, synthetic)`. O fluxo:
   - valida os metadados e o fuso horário;
   - lê o CSV `value` e roda `analyze()`;
   - na mesma transação, faz `INSERT OR IGNORE` em `measurements` (deduplicação) e `INSERT` em `import_audit` (um evento por tentativa).
2. **Analisar.** `workspace.py` lê a forma de onda (`read_measurement`) e recalcula o espectro com a janela escolhida (`spectrum_lab.spectrum`).
3. **Tendência.** `history.history()` normaliza para UTC, ordena e aplica `trend()` com os limites que o operador informar.
4. **Relatório.** `technical_report.build_report()` abre um snapshot de leitura, confere hash e eventos, recalcula as métricas e compara com as gravadas (tolerância 1e-9). Depois exporta o HTML/JSON.
5. **Backup.** `backup.snapshot()` gera uma cópia íntegra num arquivo novo.

## 4. Dependências
| Pacote | Versão | Onde |
|---|---|---|
| Python | 3.10+ (alvo 3.12 no Windows) | todos |
| NumPy | `>=1.24,<3` (online) / `==1.26.4` (offline) | cálculo |
| Tkinter | da instalação do Python | interface |
| PyInstaller | 6.11.1 | só para o build |
| pytest | qualquer versão recente | só para desenvolvimento (os testes usam `unittest`) |

Nenhuma outra dependência. Adicionar uma exige justificativa no PR: custo zero, funciona offline, licença compatível.

## 5. Convenções numéricas (não mude sem migração)
- `analyze()`:
  - Janela **retangular**.
  - **Amplitude de pico** de um lado só (`|X|/N·2`; DC e Nyquist sem o fator 2).
  - Remove a média antes da FFT.
  - `rms` **inclui** DC; `rms_ac` exclui.
- `spectrum_lab.spectrum()`:
  - Pico corrigido pelo **ganho coerente** (`/Σw`).
  - PSD corrigida pela potência (`/(fs·Σw²)`).
  - Janelas: retangular, Hann, Hamming e flattop (simétricas).
- As métricas gravadas em `measurements.metrics` são revalidadas pelo relatório. Mudar `analyze()` invalida relatórios de bancos antigos, por isso exige migração.

## 6. Problemas estruturais conhecidos e melhorias planejadas
(detalhes em `auditoria/AUDITORIA_INICIAL_20261207.md`)

- **A1.** Esquema sem versão única e timestamps sem normalização (P1-1, P1-2). Será resolvido pelo esquema v2 unificado.
- **A2.** Domínio acoplado ao Tk nos testes (P2-6). Separar imports para rodar o núcleo sem interface.
- **A3.** Tudo na raiz (P2-8). Proposta de pacotes:
  ```
  mhm/core/       (mhm, history, scalar_history, routes, technical_report…)
  mhm/storage/    (backup, migration, audit, schema)
  mhm/capture/    (capture_bundle, receive_bundle, bundle_import, transfer_paths)
  mhm/analysis/   (spectrum_lab, filtros, envelope…)
  mhm/ui/         (app, workspace, suite…)
  pesquisa/       (jet_*, wfv_*, rbm_*, il_index… — fora do instalador)
  portal/
  docs/ · auditoria/ · historico/ (documentos por ciclo)
  ```
  A mudança deve ser feita **em etapas**, com aliases de import para não quebrar testes e scripts `.cmd`.
- **A4.** Painel HTML não escala (P2-7). Paginar e não embutir todas as formas de onda.
- **A5.** Sem log estruturado. Adicionar logging local, sem dados brutos nem caminhos.
