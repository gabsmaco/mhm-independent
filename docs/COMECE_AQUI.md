# Comece aqui — guia para quem chega ao projeto

Leitura de 10 minutos. Depois dela você consegue rodar o sistema, rodar os testes e saber onde mexer.

## 1. O que é o sistema

**MHM independente** é um protótipo **offline** de monitoramento de condição de máquinas (vibração e, em fase experimental, óleo). Ele:

- **importa** medições em CSV neutro: forma de onda, histórico escalar, rotas e óleo;
- **analisa** os dados: FFT, RMS, tendências, envelope, marcadores de frequência;
- **guarda** tudo num **banco SQLite local**, com trilha de auditoria por SHA-256;
- **mostra** os resultados numa interface desktop (Tkinter) e gera painel e relatório HTML/JSON;
- tem um **portal de suporte** local separado (`portal/`).

O que ele **não** é:
- não é o software da Emerson;
- não é homologado;
- **não lê o coletor CSI diretamente.** O formato do CSI ainda é desconhecido.

Todo dado tem uma **origem** marcada: `synthetic` (artificial) ou `declared-real` (declarada pelo operador, não verificada). As duas nunca se misturam numa mesma tendência.

## 2. Preparar o ambiente

### Linux (desenvolvimento)
```bash
sudo apt-get install -y python3.12 python3.12-venv python3-tk xvfb
git clone https://github.com/gabsmaco/mhm-independent && cd mhm-independent
python3.12 -m venv --system-site-packages .venv      # --system-site-packages traz o Tkinter do sistema
.venv/bin/pip install -r requirements.txt pytest
```

### Windows 10/11 (uso e demonstração)
1. Instale o **Python 3.12 x64** de python.org, marcando *tcl/tk* e *py launcher*.
2. Dê dois cliques em `instalar_windows.cmd`. Ele cria o `.venv`, instala o NumPy e roda os testes.
3. Dê dois cliques em `iniciar_windows.cmd` para abrir o importador.

O Windows ainda não foi validado em máquina real (ver `docs/PLANO_NATAL.md`).

## 3. Rodar

| O que | Comando (na raiz, com o `.venv` ativo) |
|---|---|
| Central (abre todas as ferramentas) | `python suite.py --db demo.sqlite` |
| Importador | `python app.py` |
| Gerar o banco de **demonstração sintético** (3 ativos, 6 pontos, 20 dias; um rolamento degrada até CRÍTICO) | `python demo_data.py demo.sqlite` (determinístico; recusa nome existente; ~2 s, ~10 MB) |
| Abrir a **nova interface web local** (somente leitura; ver `docs/UX_SPIKE.md`) | `python -m webui.server --db demo.sqlite --open` |
| Importar uma forma de onda pela linha de comando | `python mhm.py amostra_sintetica.csv --db demo.sqlite --asset DEMO --point H --fs 1024 --unit mm/s --timestamp 2026-11-25T12:00:00-03:00 --synthetic --spectrum espectro_saida.csv` |
| Painel HTML | `python dashboard.py --db demo.sqlite --output painel.html` |
| Relatório técnico | `python technical_report.py --db demo.sqlite --asset DEMO --point H --unit mm/s --origin synthetic --format html --output relatorio.html` |
| Portal de suporte (só local) | `python -m portal.web --db tickets.sqlite`, depois abrir http://127.0.0.1:8765/ |

Regra geral: **nenhuma ferramenta sobrescreve arquivos.** Se o destino existe, ela recusa. Escolha sempre um nome novo.
`mhm.py --spectrum` também não sobrescreve (P2-3 corrigido): informe um nome novo.

## 4. Rodar os testes

```bash
PYTHONDONTWRITEBYTECODE=1 xvfb-run -a .venv/bin/python -m pytest -q -p no:cacheprovider
```
Resultado esperado: **604 passed, 95 subtests passed**.

- Sem `xvfb-run` (sem tela), 20 módulos de teste falham porque abrem janelas Tk.
- No Windows, `instalar_windows.cmd` roda o equivalente: `python -m unittest discover`.

## 5. Mapa rápido

| Quero mexer em… | Arquivo(s) |
|---|---|
| Importação e cálculo principal (FFT, RMS) | `mhm.py` |
| Histórico, tendência, alarmes | `history.py`, `scalar_history.py` |
| Backup, migração, auditoria | `backup.py`, `migration.py`, `scalar_migration.py`, `audit.py`, `scalar_audit.py` |
| Pacotes ZIP de captura | `capture_bundle.py`, `receive_bundle.py`, `bundle_import.py` |
| Telas | `app.py` (importador), `workspace.py` (análise), `suite.py` (central), `report_workspace.py`, `oil_workspace.py` |
| Relatórios | `technical_report.py`, `dashboard.py` |
| Matemática avançada | `spectrum_lab.py`, `spectral_metrics_lab.py`, `iir_filter_lab.py`, `impact_envelope_lab.py`, `unit_conversion_lab.py` |
| Portal de suporte | `portal/` |
| Instalação Windows | `*.cmd`, `release_manifest.py`, `acceptance.py` |

Detalhes em `docs/ARQUITETURA.md`. O banco está descrito em `docs/BANCO_DE_DADOS.md`.

## 6. O que ler, nesta ordem

1. Este arquivo.
2. `docs/CONTRIBUINDO.md`: como trabalhar (branch, PR, testes, evidências). **Obrigatório antes do primeiro commit.**
3. `docs/ARQUITETURA.md` e `docs/BANCO_DE_DADOS.md`.
4. `docs/SUPORTE_RUNBOOK.md`: como atender um cliente ou investigar um problema.
5. `docs/PLANO_NATAL.md`: o que precisa estar pronto e quando.
6. `CHECKPOINT.md` e `auditoria/AUDITORIA_INICIAL_20261207.md`: estado atual e problemas conhecidos.
7. Histórico, se precisar: `ESTADO_DO_PROJETO.md` (um parágrafo por ciclo, C01–C80) e `README.md` (instruções por ciclo).

## 7. As cinco regras que não se quebram

1. **Nunca sobrescrever nem apagar** banco, captura ou arquivo original. Sempre gerar um arquivo novo.
2. **Nunca misturar** dados sintéticos com dados declarados reais.
3. **Nunca afirmar** equivalência com a Emerson/MHM, homologação ou leitura do CSI sem prova física.
4. **Nunca enviar** ao repositório dados de clientes, credenciais, DLLs, licenças ou dumps (o `.gitignore` já bloqueia `*.sqlite`, `*.dll` etc.).
5. **Nunca mesclar** sem PR revisado e testes verdes. Não apague testes para "ficar verde".
