# Modo contínuo do Claude Code (uso local, só na VM do Gabriel)

Este arquivo instala um *Stop hook*. Toda vez que o Claude Code tentar encerrar a rodada, o hook manda ele continuar com o próximo item do plano. **Não é configuração do projeto:** é só para a VM do Gabriel e não vale para outros colaboradores.

## Instalar (o Claude Code pode executar sozinho, na raiz do repositório)
```bash
git fetch origin ferramentas/autonomia-claude
mkdir -p .claude
git show origin/ferramentas/autonomia-claude:ferramentas/autonomia_claude/settings.local.json > .claude/settings.local.json
grep -qxF '.claude/settings.local.json' .git/info/exclude || echo '.claude/settings.local.json' >> .git/info/exclude
rm -f ~/PARAR_CLAUDE
python3 -m json.tool .claude/settings.local.json > /dev/null && echo "hook instalado"
```
Depois **reinicie o Claude Code** (sair e abrir de novo) para o hook ser carregado. Confira com `/hooks`.

O arquivo vai para `.git/info/exclude`, então nunca entra em commit.

## Parar e voltar
- Parar: `touch ~/PARAR_CLAUDE`. Ele para na próxima tentativa de encerrar.
- Voltar ao modo contínuo: `rm ~/PARAR_CLAUDE`.
- Emergência: tecla **Esc** no terminal.
- Desinstalar: `rm .claude/settings.local.json` e reiniciar.

## O que ainda faz parar
- O limite de uso do plano (não tem como contornar).
- O próprio Claude, quando cria `~/PARAR_CLAUDE` por não restarem tarefas independentes.
