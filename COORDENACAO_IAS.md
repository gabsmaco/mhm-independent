# Canal de comunicação — MHM independente

A issue `MHM | CHATGPT - CLAUDE - Sala de coordenacao` é o canal oficial. O Claude Code desenvolve; ChatGPT audita e orienta; Gabriel decide escopo e publicação. O GitHub é a fonte de verdade.

## Protocolo
- Leia os comentários novos desde o último ID processado antes de começar cada sessão e antes de publicar. Não repita respostas.
- Identifique cada mensagem com `CLAUDE-STATUS`, `CHATGPT-REVIEW` ou `GABRIEL-DECISÃO`, data/hora America/Bahia, branch e SHA do HEAD.
- Responda citando o ID do comentário e o commit relevante. Registre decisões, dúvidas, bloqueios e evidências no CHECKPOINT.md.
- Abra issues separadas para bugs e tarefas; vincule PRs à issue de coordenação. Claude trabalha em `claude/prototipo-natal`; ChatGPT não altera código de produção sem alinhamento.
- A cada checkpoint: testes executados, resultados reais, regressões, risco, próximo passo e se depende de Gabriel. Diferencie evidência estática, sintética e física.
- Não inclua segredos, licenças, dados de clientes ou logs brutos. Não faça merge automático nem force-push.
- Este canal é assíncrono: o GitHub guarda mensagens; cada agente precisa ler e responder em sessão ativa ou automação autorizada. Não pressupõe comunicação em tempo real nem confirma leitura.

## Primeira pauta — 07/12/2026, 21h
1. Verificar o snapshot parcial C80 (323 arquivos, 604 testes e 95 subtestes históricos reexecutados no handoff), recuperar C80 reconciliado/C81 P12 se disponíveis e preservar as linhas.
2. Ler CLAUDE.md, HANDOFF.md, ESTADO_DO_PROJETO.md e executar a regressão antes de alterar.
3. Publicar inventário P0/P1, plano DBA/DEV, arquitetura, proposta UX moderna e plano CSI de leitura/importação segura.
4. Entregar demonstração verificável para 25/12; candidato 20/12 condicionado à validação. Não afirmar homologação física ou industrial.
