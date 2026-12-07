# Plano até o Natal (25/12/2026)

Meta: chegar a 25/12 com uma **demonstração pronta, ensaiada e com plano B**. As datas vêm dos gates do `CLAUDE.md`, ajustadas pela auditoria de 07/12.

## 1. O que será mostrado (escopo congelado em 15/12)
Fluxo executável, com **dados sintéticos rotulados**:
1. **Importar** uma medição e um lote (pela central).
2. **Analisar:** espectro com janela e convenção visíveis, forma de onda, zoom, cursores e marcadores.
3. **Salvar:** o banco local, com auditoria `ok`.
4. **Consultar tendência:** alarmes por limites manuais.
5. **Gerar relatório** técnico em HTML.
6. **Fazer backup** e mostrar a auditoria.
7. **Explicar o status do CSI:** "importação neutra pronta; leitura nativa em estudo; plano de prova física". **Não simular integração real.**

Fora do escopo do Natal: leitura nativa do CSI, PeakVue, balanceamento, portal na internet, Windows 7.

## 2. Cronograma
| Datas | Entrega | Responsável | Critério de pronto |
|---|---|---|---|
| **07/12** | Auditoria, documentação, baseline | Claude | Feito (PR #2) |
| 07–08/12 | Repositório privado; procurar os ZIPs C80 reconciliado e C81 P12 | **Gabriel** | Decisão registrada na issue #1 |
| 08–09/12 | Correções P1-3 (backup), P2-3 (sobrescrita), P2-4 (limite de tamanho), P2-1 (foreign keys) | Claude Code | Cada uma com teste; suíte verde |
| 09–11/12 | Esquema v2 unificado (P1-1, P1-2): proposta, migração e restauração testadas | Claude Code → revisão ChatGPT/Gabriel | Migração de banco misto, de banco legado e de banco com duplicatas, sem perda |
| **até 10/12** | **Máquina ou VM Windows 10/11 x64 disponível** | **Gabriel** | Acesso confirmado |
| 10–12/12 | Primeiro build Windows (`preparar_central_portatil_windows.cmd`) e aceites | Claude Code + Gabriel | `ACEITE_*_WINDOWS.json` gerados |
| 10–14/12 | Rotulagem de janela e convenção (P1-4); banco de demonstração realista (vários ativos, tendências, alarmes) | Claude Code | Revisão visual pelo Gabriel |
| **até 14/12** | Amostra CSI autorizada, **se houver** | Gabriel | Sem amostra, segue a demo sintética, sem perda de escopo |
| **15/12** | **Congelamento do escopo** | Todos | Só correções de bug a partir daqui |
| 15–19/12 | UX: tema, navegação, estados de erro; teste no Windows; desempenho; backup e restauração no Windows | Claude Code | Checklist da §4 sem falhas |
| **20/12** | **Candidato interno** (tag `rc-natal-1`) | Gabriel aprova | Gates da §3 verdes |
| 20/12 | **Ensaio 1** completo, na máquina do Natal | Gabriel | Roteiro cumprido sem intervenção técnica |
| 21–22/12 | Correções do ensaio, pacote portátil final, vídeo de backup | Claude Code + Gabriel | `release_manifest verify` ok |
| **23/12** | **Ensaio 2** e congelamento final | Gabriel | Nada muda depois disso |
| **25/12** | Demonstração | Gabriel | — |

## 3. Gates do candidato (20/12)
- [ ] Suíte completa verde no Linux **e** no Windows.
- [ ] P1-1, P1-2, P1-3 e P1-4 corrigidos, com testes.
- [ ] Build portátil gerado, com `release_manifest verify` ok e aceites do núcleo e da interface ok no Windows.
- [ ] Backup e restauração testados no Windows (disco NTFS) e o contorno para pendrive documentado.
- [ ] Banco de demonstração auditado (`audit.py` só com `ok`).
- [ ] Roteiro da demonstração escrito e ensaiado uma vez.
- [ ] Textos da interface sem promessas de equivalência ou homologação.

## 4. Checklist de teste no Windows
- [ ] Instalação limpa a partir do pacote portátil, sem administrador.
- [ ] A central abre todas as ferramentas.
- [ ] Importar medição, lote, escalar, rota e ZIP sintético.
- [ ] A área de análise funciona: zoom com a roda, cursor, marcadores, envelope.
- [ ] Relatório HTML abre no navegador padrão.
- [ ] Backup para disco local; backup para pendrive (esperado: recusa com mensagem clara).
- [ ] Caminhos com acento e espaço (ex.: `C:\Usuários\João\Área de Trabalho`).
- [ ] Monitor em 125 % e 150 % de escala (DPI).
- [ ] Antivírus (Defender) não bloqueia o executável.

## 5. Planos B
| Risco | Plano B |
|---|---|
| Windows não disponível a tempo | Demonstrar no **notebook Linux** do Gabriel, com o mesmo fluxo |
| Build PyInstaller falha | Instalação `.venv` via `instalar_offline_windows.cmd` (wheelhouse preparada antes) |
| Máquina do cliente com problema | Notebook próprio, preparado e testado |
| Falha ao vivo | **Vídeo gravado** da demonstração (22/12) |
| Importação ao vivo falha | **Banco de demonstração pronto**, já carregado |
| Pergunta sobre o CSI | Resposta preparada: status real, o que falta (amostra autorizada) e plano de prova física com datas |

## 6. Roteiro da demonstração (rascunho, até 15 minutos)
Versão detalhada, perguntas preparadas e checklist do dia: pasta **`apresentacao/`** (separada do programa).

1. **(1 min)** O que é: sistema próprio, offline, sem custo de licença, em protótipo.
2. **(3 min)** Importar: arquivo, metadados, origem sintética e auditoria.
3. **(4 min)** Analisar: espectro, janela, cursores, marcadores de rolamento e tendência com alarmes.
4. **(2 min)** Relatório: gerar e abrir o HTML.
5. **(2 min)** Segurança dos dados: backup, auditoria e "nada é sobrescrito".
6. **(2 min)** Próximos passos: CSI com amostra autorizada, Windows homologado, módulos pendentes (central com estado honesto).
7. **(1 min)** Perguntas.
