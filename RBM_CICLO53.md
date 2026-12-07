# Investigação offline de formatos — ciclo 53

Fonte: arquivo de instalação recuperado, diretório CustData comparado com exemplos em sysdata. Foram lidos 41 arquivos de extensões técnicas selecionadas (contagem por extensão no JSON). Hash SHA-256 usado apenas internamente para detectar igualdade byte a byte, sem publicação dos hashes ou nomes dos clientes. Não se analisaram registros pessoais, credenciais, imagens ou arquivos de usuário. Não há conteúdo bruto de clientes neste pacote.

Observado: 9 MDB e 2 DBZ em CustData têm assinatura Standard Jet DB. Três MDB e um DBZ coincidem com exemplos. Dois RBM não coincidem com o RBM de demonstração, mas a procedência real dos registros não foi comprovada. Todos os 13 WFV e 6 TTT coincidem com arquivos de exemplo. A assinatura Jet não confirma esquema nem integridade. RBM não foi decodificado.

Em 13 WFV de exemplo, a comparação de diferenças absolutas entre valores consecutivos de int16 no prefixo de até 8192 bytes indica 4 candidatos big-endian e 9 little-endian. Trata-se de heurística, não de confirmação do tipo, offsets, canais, escala, taxa de amostragem ou unidade. Não importar automaticamente como medições. A leitura dos bancos e comparação com resultados originais continuam pendentes.

Ferramenta local, somente leitura: `python rbm_reference_lab.py PASTA --reference PASTA_EXEMPLOS`. Gera contagens por extensão, correspondência com referências, assinatura e hipótese de endianness. Não grava dados de entrada, nem nomes, caminhos, hashes ou amostras no relatório. Use somente materiais autorizados. Testes com arquivos sintéticos. Motor principal e banco SQLite inalterados; comunicação física e Windows não homologados.
