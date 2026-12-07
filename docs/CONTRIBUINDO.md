# Como contribuir

Vale para pessoas e para IAs (Claude Code, ChatGPT). As regras permanentes estão em `CLAUDE.md`; aqui está o "como fazer" do dia a dia.

## 1. Papéis
| Quem | Papel |
|---|---|
| **Gabriel** | Decide escopo, publicação, merges e tudo que envolve cliente ou dados reais |
| **Claude Code** | Lidera o desenvolvimento na branch `claude/prototipo-natal` |
| **ChatGPT** | Revisa diffs e evidências; não altera código de produção sem alinhamento |
| **Colaborador humano** | Trabalha na própria branch (ver §2) e abre PR para revisão |

O canal oficial é a **issue #1 "Sala de coordenação"** (protocolo em `COORDENACAO_IAS.md`). Decisões, bloqueios e checkpoints vão para lá.

## 2. Fluxo de trabalho no Git
```bash
git checkout claude/prototipo-natal && git pull
git checkout -b feat/<assunto-curto>        # ou fix/<assunto>, docs/<assunto>
# ... trabalho em commits pequenos ...
PYTHONDONTWRITEBYTECODE=1 xvfb-run -a .venv/bin/python -m pytest -q -p no:cacheprovider
git push -u origin feat/<assunto-curto>
# abrir PR para claude/prototipo-natal (não para main)
```
- `main` guarda a base recuperada. Só recebe merge depois dos gates (ver `docs/PLANO_NATAL.md`).
- **Proibido:** `push --force`, reescrever histórico publicado, merge sem revisão, commit direto em `main`.
- Mensagens de commit no imperativo e em português, explicando o porquê. Exemplo: `Backup aceita banco só com escalares (P1-3)`.

## 3. Checklist do PR
Copie para a descrição do PR:
```
- [ ] Problema e evidência (link para achado da auditoria ou issue)
- [ ] Teste novo que FALHA antes e PASSA depois
- [ ] Suíte completa verde (cole a última linha do pytest)
- [ ] Nenhum teste apagado ou enfraquecido
- [ ] Nenhuma sobrescrita de arquivo/banco introduzida
- [ ] Mudança de esquema? → migração + backup + restore testado em destino novo
- [ ] Mudança numérica? → vetores conhecidos + tolerância justificada
- [ ] Docs atualizadas (docs/, CHECKPOINT.md)
- [ ] Sem dados de cliente, credenciais, DLLs, licenças, dumps
- [ ] Evidência classificada: estática / sintética / física
```

## 4. Padrões de código
O estilo existente é compacto. Para código **novo** e partes que você reescrever, siga:
- **Funções puras** para cálculo (NumPy) e I/O separado. A interface só chama funções e nunca contém regra de cálculo.
- **Validação na entrada:** rejeite cedo com `ValueError` e mensagem em português, curta e acionável. Nada de `None` silencioso.
- **SQLite:**
  - Sempre com parâmetros `?`. **Nunca** monte SQL concatenando valores.
  - Escrita: `with closing(sqlite3.connect(db)) as c, c:` (uma transação por operação) e `PRAGMA foreign_keys=ON`.
  - Leitura: `file:…?mode=ro` com `uri=True`.
  - Nunca `DROP`/`DELETE` em dados de medição.
- **Arquivos:** crie saídas com `open(path, 'x')` (falha se já existir). Não apague nem modifique entradas.
- **Erros na interface:** mostre a mensagem do `ValueError`. Para erros inesperados, mostre um texto genérico e registre os detalhes no log, nunca dados brutos.
- **Tipagem:** anotações de tipo em funções novas. Docstring curta dizendo o que a função **não** garante.
- **Nomes:** em inglês no código, como o existente. Mensagens ao usuário em português.
- **Dependências:** nenhuma nova sem justificativa no PR (offline, custo zero, licença).

## 5. Testes
- Framework: `unittest`. Roda com `pytest` ou com `python -m unittest discover`.
- Um arquivo `test_<modulo>.py` por módulo, na raiz por enquanto.
- Use `tempfile.TemporaryDirectory()` para bancos e arquivos. **Nunca** use o banco real nem caminhos fixos.
- Testes de interface rodam sob `xvfb-run` no Linux.
- Testes numéricos devem usar sinais com resposta conhecida (seno no bin, meio bin fora, DC, ruído com semente fixa) e tolerância **justificada em comentário**.

## 6. Evidências e checkpoints
Ao fim de cada sessão de trabalho:
1. Atualizar o `CHECKPOINT.md` (HEAD, testes, evidências, limitações, próximo passo, riscos, dependências do Gabriel).
2. Postar `CLAUDE-STATUS` (ou o seu nome) na issue #1 com o link do PR.
3. Classificar toda afirmação:
   - **estática**: li o código;
   - **sintética**: rodei com dados artificiais;
   - **física**: medido com equipamento real e autorizado.
   Nunca chame de "validado" o que é só sintético.

## 7. O que nunca entra no repositório
Dados de clientes, bancos `.sqlite` reais, exportações do CSI, DLLs ou executáveis do software original, conteúdo de IL decompilado, licenças, credenciais, `.env`, dumps.
O `.gitignore` bloqueia as extensões mais comuns, mas **a responsabilidade é de quem faz o commit**. Se algo entrar por engano, avise na issue #1 imediatamente. Não tente "apagar" com force-push.
