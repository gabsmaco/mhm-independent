# Ciclo 73 — distribuição portátil da central

Base: ciclo 72 (ciclo 50 também íntegro). Missão FFT já possui laboratório e evidências nos ciclos 51–52; nesta rodada a prioridade é reduzir o bloqueio do marco Windows de 04/12. Os ZIPs IL e relatórios Markdown estão montados, mas não foram reanalisados nesta rodada.

Em Windows 10/11 x64, instale Python 3.12 com Tkinter e execute `instalar_windows.cmd`, depois `preparar_central_portatil_windows.cmd`. O script usa PyInstaller 6.11.1, gera `dist/MHM_Central`, verifica manifesto e executa os aceites sintéticos do núcleo e da central. Distribua a pasta inteira somente após validação. O empacotador anterior do importador permanece intacto. O portal continua separado e não inicia servidor automaticamente. Não há instalador MSI nesta rodada.

O novo aceite gráfico abre central, importador, análise, inspetor WFV e instruções do portal, com banco temporário sintético. Não comprova equivalência matemática, operação industrial, CSI físico ou compatibilidade Windows. PyInstaller não está instalado no ambiente Linux; nenhum executável Windows foi gerado. Windows 7 não é suportado pela configuração Python 3.12; uma variante legada exigiria ambiente separado e testes próprios. Custo adicional de ferramentas: zero.

Rollback: mantenha o ZIP 72 e a distribuição anterior; nenhum esquema ou dado foi alterado. Próximo: executar build e aceite em Windows, investigar DLLs nativas e calibração com referências autorizadas, sem contornar licenciamento.
