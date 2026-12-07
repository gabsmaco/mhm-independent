# Spike de stack para a nova UX (07/12/2026)

O `CLAUDE.md` exige escolher a stack **somente após um spike** comparando desempenho, distribuição offline e compatibilidade com a engine Python/NumPy, sem reescrever a matemática e sem framework obrigatório.

## O que foi construído (opção medida)
**UI web local, somente leitura**, servida pela biblioteca padrão do Python em `127.0.0.1`: `python -m webui.server --db banco.sqlite --open`.
- `webui/api.py`: consultas puras sobre a engine existente (`history`, `spectrum_lab`), sem Tk e sem escrita. Toda resposta traz **origem**, **unidade** e, no espectro, **janela e convenção**.
- `webui/server.py`: só GET, só loopback, checagem de `Host`, CSP sem `unsafe-*`, lista fixa de arquivos estáticos (sem caminho vindo do cliente), erros 400 em JSON sem traceback. O caminho do banco é argumento de linha de comando, nunca parâmetro de requisição.
- `webui/static/`: HTML semântico, CSS com tema claro/escuro e JS sem dependências (nenhum CDN, nenhum build). Árvore de ativos/pontos, tendência com limites e estados em **forma e cor**, forma de onda (envelope mín/máx), espectro com seleção de janela, zoom (roda e teclado), arraste, cursor com valor e unidade, estados de carga e erro.

## Medidas (base sintética `demo_data.py`: 120 medições, 6 pontos, 4096 amostras)
| Requisição | Tempo | Tamanho |
|---|---|---|
| Página inicial | 9 ms | 2,8 KiB |
| `app.js` | 1 ms | 16,4 KiB |
| Árvore de ativos | 43 ms (1ª) | 1,1 KiB |
| Tendência (20 medições) | 9 ms | 3,8 KiB |
| Forma de onda, 1000 pontos | 14 ms | 50 KiB |
| Espectro (1500 pontos, qualquer janela) | 14–17 ms | 45 KiB |
| **Painel HTML estático atual (mesma base)** | **2.800 ms** | **6,4 MB** |

O espectro usa *max-pooling* e o envelope usa mín/máx por bloco, então o **pico exibido nunca é menor que o real** (teste `test_spectrum_has_window_label_and_keeps_the_peak`). Medido no Linux, na máquina de desenvolvimento, localhost, sem rede.

## Comparação
| Critério | UI web local (Python + navegador) | Tkinter atual | Qt (PySide6) | Electron / Tauri |
|---|---|---|---|---|
| Reutiliza a engine Python/NumPy | Sim, direto | Sim | Sim | Exige ponte (processo Python separado) |
| Dependência nova | Nenhuma (stdlib + navegador do Windows) | Nenhuma | Biblioteca grande (centenas de MB) | Node/Rust, cadeia de build |
| Custo adicional de serviços | Zero | Zero | Zero (verificar licença LGPL) | Zero |
| Distribuição offline | Mesmo pacote PyInstaller de hoje | Atual | Pacote muito maior | Pacote maior, outro toolchain |
| Tema, responsivo, acessibilidade | Nativo da plataforma web | Limitado | Bom | Bom |
| Windows 10/11 | **Não testado** | Não testado | Não testado | Não testado |
| Evidência neste spike | **Medida (acima)** | Só leitura de código | **Não avaliada** | **Não avaliada** |

**Só a primeira coluna foi construída e medida.** As demais são comparação qualitativa, sem protótipo: não são resultado de spike.

## Recomendação
Seguir com a **UI web local** como interface principal, mantendo o Tkinter como contingência até a nova interface passar nos mesmos aceites. É a única opção avaliada que não adiciona dependência nem exige reescrever a engine, e já supera o painel estático por três ordens de grandeza em tempo.

## Limites e riscos (honestos)
- **A interface em JavaScript não foi executada em navegador.** Não há navegador nem Node na VM, e a instalação de um foi bloqueada pelo ambiente. O que foi verificado: API e servidor (17 testes, incluindo cabeçalhos, `Host`, métodos, traversal e erros), balanceamento do JS, ausência de `innerHTML`/`eval`/scripts inline/URLs externas, ids do JS presentes no HTML, requisitos básicos de acessibilidade (`test_webui_static.py`). **Não foi verificado:** renderização, desenho no canvas, zoom, arraste, teclado e tema. É preciso abrir uma vez em navegador (Windows 10/11 e Linux) antes de qualquer demonstração.
- **Somente leitura.** Importação, backup e relatório continuam nas ferramentas atuais; a nova UI ainda não os cobre.
- **Windows e empacotamento não testados.** O servidor usa só a biblioteca padrão; falta incluir `webui/static` no PyInstaller e testar.
- Cursor e zoom são por posição de dado, não por interpolação; marcadores de falha, harmônicos e bandas laterais do Tkinter ainda não foram portados.
- O servidor é para uso local: não expor à rede.
