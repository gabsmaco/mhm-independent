# Ciclo 54 — inspeção estrutural de bancos

Base: ZIP acumulado 53, 204 testes confirmados antes de alterações. A análise ocorreu localmente em Linux. Os bancos da pasta CustData foram lidos a partir do arquivo original em arquivos temporários descartáveis, sem exportação de registros, nomes, hashes de clientes ou conteúdo bruto. Os bancos de referência foram lidos separadamente. O JSON distribuído contém somente contagens e comparações estruturais agregadas.

## Evidências observadas
- Os 9 MDB e 2 DBZ de CustData, assim como os 4 MDB e 2 DBZ de exemplo, apresentam assinatura Standard Jet DB e campo de versão 0 nos bytes 20–23. Todos estão alinhados a páginas de 2048 bytes. Foram contadas 14.431 páginas em CustData e 3.525 nos exemplos. A inspeção registra os valores do primeiro byte em cada página, não interpreta tabelas ou linhas. Alinhamento não prova integridade ou ausência de corrupção.
- Dos dois RBM de CustData, o de mesmo tamanho do exemplo possui 184.714 blocos de 512 bytes iguais na mesma posição e somente um diferente. Não constitui evidência independente de uma medição real. O outro apresenta 47 blocos iguais, 996 diferentes e 183.672 blocos existentes somente no exemplo. A classificação é comparação posicional de bytes, não uma decodificação de registros, nem prova de que 512 seja o tamanho lógico dos registros. A origem das medições permanece desconhecida.
- Os WFV e TTT continuam classificados como referências de demonstração, conforme o ciclo 53; não foram usadas como resultados homologados.

## Uso local (somente leitura)
`python database_structure_lab.py jet arquivo.dbz`

`python database_structure_lab.py compare exemplo.rbm candidato.rbm`

A ferramenta não exibe nomes de tabelas, dados de registro, conteúdo de blocos ou caminhos na saída normal. Suporta candidatos Jet versão 0 (2048 bytes) e 1 (4096 bytes); somente versão 0 foi observada nestes arquivos. A versão 1 foi testada com fixture sintética. Não é um leitor MDB completo. Para abrir tabelas e extrair medições, é necessário validar um leitor Jet compatível ou usar uma exportação autorizada pelo programa original. O arquivo RBM menor ainda precisa de identificação de campos e estrutura. Nenhum banco original foi alterado; banco SQLite, motor, interface, portal e scripts anteriores foram preservados.

## Próximos passos
Leitor Jet em ambiente autorizado; exportar apenas metadados de esquema e, após revisão de confidencialidade, pares entrada/resultado de referência. Investigar chamadas e estruturas RBM das DLLs sem presumir layout de registros. Continuar comparação matemática, mantendo formatos experimentais fora da importação de produção. Windows e comunicação física CSI pendentes.
