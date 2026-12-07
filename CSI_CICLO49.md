# Ciclo 49 — investigação offline CSI 2130

Base: Ciclo 48, análise original IL, DLL Core original e transcrição do Claude (hashes em CSI_EVIDENCIAS_C49.json). O indexador local foi reimplementado a partir da ideia do relatório, usando apenas a biblioteca padrão. `python il_index.py caminho.zip il.db` cria índice consultável; não inclui a base de 1,23 milhão de instruções no ZIP e não executa DLLs. Não sobrescreve um índice existente. A indexação do material original reproduziu exatamente as quatro contagens relatadas pelo Claude.

## Resultados estáticos
A classe m em Device2130, tokens 0x060001d7–0x060001eb, demonstra um cabeçalho de 16 bytes. A classe ay (0x060000e8) aloca o corpo pelo comprimento do offset 2. A classe db (0x06000112) utiliza o comando e o erro, e ay (0x060000eb) constrói comando negativo. O significado do primeiro uint16 segue desconhecido; o int32 do offset 10 é dependente do contexto. Layout, tokens e hashes no JSON.

O método m.l (0x060001eb) calcula FCS sobre os bytes [0,14) para os comandos positivos 8193–8197. Core.FcsAnalyzer usa atualização refletida por duas tabelas de 256 entradas e semente padrão zero. A busca binária em Core.dll encontrou uma tabela de bytes baixos totalmente compatível com CRC-16 polinômio refletido A001 no offset 616; a tabela de bytes altos no offset 872 coincide em 255/256 entradas. Entrada 124: FF observado em vez de E1. Os pares RVA/índice de campo correspondentes foram localizados nos offsets de metadados 33358 e 33364, mas ainda não houve parsing completo da tabela FieldRVA. O laboratório oferece cálculo matemático padrão e variante experimental explícita; não trata nenhum deles como protocolo homologado. CRC de BusStructs (polinômio 1021) e transmissores FCS de Core são distintos; não os confundir.

MySerial .ctor (0x0600013a) demonstra 8 bits, buffers 8192, timeout configurado multiplicado por 1000 antes de set_ReadTimeout (portanto o valor padrão 1 corresponde a 1 segundo nesse caminho). O ciclo 48 permanece intacto; nenhuma alteração de transporte ativo.

## Limitações
Sem captura real, sem comandos executados, sem transmissão, sem enum completo, sem validação de dispositivo ou Windows. Parser offline limitado a cabeçalho e comparação experimental de FCS; não integrado à interface principal. Não inclui DLLs originais ou cópias dos corpos IL. Próximo passo: decodificar enum e FieldRVA formalmente, capturas autorizadas e comparar FCS antes de implementar transporte físico. Rollback: ZIP 48, sem mudança de schema.
