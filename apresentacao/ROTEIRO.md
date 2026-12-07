# Roteiro da demonstração (15 minutos)

Versão de rascunho (07/12). Revisar depois do ensaio 1 (20/12). O banco usado é o de demonstração **já carregado**. A importação ao vivo é feita com **um arquivo só**, para mostrar o fluxo.

| Tempo | Bloco | O que fazer na tela | O que falar |
|---|---|---|---|
| 0:00–1:00 | Abertura | Central aberta, com o catálogo de módulos | "Sistema próprio de monitoramento de condição, offline, sem custo de licença por máquina. É um protótipo: vou mostrar o que já funciona e o que vem depois." |
| 1:00–4:00 | Importar | Importador → escolher `amostra_sintetica.csv` → preencher equipamento, ponto, taxa, unidade e data → **Importar medição** | "Cada arquivo importado recebe uma impressão digital (SHA-256) e um registro de auditoria. Se eu importar de novo, ele não duplica." *(Importar de novo para mostrar.)* |
| 4:00–8:00 | Analisar | Área de análise → árvore de ativos → espectro (mostrar a **janela** usada) → zoom com a roda → cursor → marcadores de rolamento por RPM → aba de tendência | "Espectro com janela selecionável, cursores, frequências teóricas de defeito de rolamento e tendência com alarmes que o analista configura." |
| 8:00–10:00 | Relatório | Relatórios → escolher a série → limites de atenção e crítico → **Gerar prévia** → **Exportar HTML** → abrir no navegador | "O relatório recalcula tudo a partir dos dados originais antes de exportar. Se algo foi alterado, ele se recusa a gerar." |
| 10:00–12:00 | Segurança dos dados | **Criar backup** → **Verificar auditoria** (tudo `ok`) | "Nada é sobrescrito. O backup é verificado. A auditoria mostra se alguma medição foi mexida." |
| 12:00–14:00 | Próximos passos | Catálogo da central (Parcial, Experimental, Pendente) | "Coletor CSI: precisamos de uma exportação autorizada para validar a leitura. Depois vêm o Windows homologado e os módulos pendentes. Proposta de cronograma: [datas acordadas]." |
| 14:00–15:00 | Perguntas | — | Usar `PERGUNTAS_E_RESPOSTAS.md` |

## Pontos de atenção na hora
- O painel HTML mostra **"DADOS SINTÉTICOS"** e o relatório mostra a origem `synthetic`. **Diga em voz alta**, no início, que os dados são sintéticos.
- Se a importação ao vivo falhar, siga com o banco já carregado sem se justificar demais ("o fluxo é este; os dados já estão aqui").
- **Não** abra laboratórios experimentais (WFV, RBM, Jet) na frente do cliente.
