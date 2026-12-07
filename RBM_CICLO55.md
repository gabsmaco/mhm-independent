# Ciclo 55 — diretórios de registros Jet (0.55.0)

Base: Ciclo 54, 212 testes confirmados. O laboratório independente `jet_directory_lab.py` examina os diretórios de páginas de dados, não valores ou nomes de tabelas. A implementação se baseia na especificação pública do MDB Tools, https://github.com/mdbtools/mdbtools/blob/dev/HACKING.md (seção Data Pages, consultada nesta sessão). Jet 3 usa páginas de 2048 bytes e contador de slots no offset 8; Jet 4 usa páginas de 4096 bytes e contador no offset 12. Bits altos do offset sinalizam exclusão e indireção; flags podem coexistir. Jet 4 somente testado sinteticamente. Páginas candidatas LVAL são contadas separadamente, sem leitura de seus valores. O ponteiro de tabela é confrontado apenas com a etiqueta da página de destino. Não tenta descriptografar ou acessar bancos protegidos.

## Evidência local
- 6 MDB/DBZ de demonstração e 11 de CustData lidos em modo somente leitura. CustData extraído em arquivos temporários descartáveis; nenhuma linha, nome de tabela, caminho de cliente, conteúdo bruto ou hash de cliente foi publicado.
- 17.956 páginas completas; 12.661 candidatas a páginas de dados, das quais 7.331 identificadas pelo marcador LVAL e 5.330 com diretórios interpretados. 146.795 slots candidatos (36.465 exemplos, 110.330 CustData). Não são contagens de medições, nem de registros ativos. 170 offsets fora dos limites adotados e 1.108 não descendentes; não são prova de corrupção (slots vazios, exclusões, layouts especiais ou interpretação incompleta são possíveis). 4.349 páginas apontam para uma página com etiqueta TDEF; 981 para outras etiquetas. Não presumir que todos sejam tabelas de medição.
- Nenhum diretório excedeu o limite de sua página, e nenhum ponteiro interpretado excedeu a contagem de páginas. Não equivale a validação de integridade do banco.
- O utilitário mdbtools não está instalado neste ambiente. Não houve leitura por um motor Jet completo nem extração de esquema relacional ou valores. O formato RBM continua não decodificado.

## Uso
`python jet_directory_lab.py arquivo.mdb` (ou `.dbz`)

A saída padrão contém exclusivamente contagens. Os bancos originais não são alterados. Nenhum dado real foi incluído nos testes, que usam fixtures sintéticas. Próximos passos: validar leitor Jet autorizado e interpretar definições de tabelas; mapear campos de medições, comparar valores com referência original, investigar estruturas RBM. Manter Windows e comunicação CSI física como pendências. Motor estável, esquema SQLite, interface e portal não foram alterados.
