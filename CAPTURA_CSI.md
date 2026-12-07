# Captura autorizada para interoperabilidade
No computador com Standalone Data Transfer, use somente a função normal de exportação disponível e autorizada. Não altere o equipamento nem a licença. Guarde os arquivos originais em uma pasta exclusiva. Registre modelo do CSI, versão do software, operação de exportação, identificação anonimizada do ponto, unidade, taxa de amostragem, número de amostras, horário/fuso e valores de referência exibidos (RMS, pico, espectro, quando disponíveis). Indique quais parâmetros são desconhecidos. Não envie credenciais ou dados de terceiros sem autorização.

Opcional: execute `python inspect_export.py PASTA --output inventario.json` (saída fora da pasta de origem). Envie a amostra original autorizada, inventário e metadados. O inventário não identifica conclusivamente formatos CSI. Não envie rotas neutras ao instrumento.

## Pacote de captura (ciclo 20)
Copie METADADOS_CSI_MODELO.json para metadados.json fora da pasta de exportação e preencha os campos conhecidos. Use uma pasta exclusiva com apenas exportações autorizadas, sem arquivos pessoais. Com Python 3.12, execute:

`python capture_bundle.py "C:\CSI\exportacoes" "C:\CSI\metadados.json" "C:\CSI\captura.zip"`

O ZIP contém os bytes originais e manifesto SHA-256; revise antes de compartilhar. Não sobrescreve arquivo existente. Não é decodificador, assinatura digital nem prova de origem física. Feche o software de exportação antes de capturar; não há garantia de snapshot atômico da pasta.

## Recebimento (ciclo 21)
Execute `python receive_bundle.py CAPTURA.zip INVENTARIO.json` com um nome de saída novo. O verificador lê o ZIP sem extrair, confere manifesto, tamanho e SHA-256 de cada arquivo, rejeita entradas extras e caminhos inválidos. Limites padrão: 2 GiB descompactados, 10 mil arquivos e manifesto de 4 MiB. Assinaturas SQLite/ZIP/7z são apenas indícios; unknown não significa formato inválido. A origem é declarada, não autenticada. Não envie dados confidenciais sem autorização.

## Portabilidade Windows (ciclo 41)
Captura e recebimento rejeitam nomes reservados Windows, caracteres incompatíveis, colisões por caixa/normalização Unicode e conflitos arquivo/diretório. Não renomeie automaticamente exportações originais: preserve os bytes e registre a origem. A política é conservadora, não garante todos os limites de caminho do Windows e não autentica o equipamento.

### Limites de captura (0.42.0)
Padrão: 10.000 arquivos de exportação, 2 GiB descompactados incluindo manifesto, manifesto de até 4 MiB. Limites menores podem ser fornecidos pela API `capture(..., max_bytes=..., max_files=...)`. Uma falha remove o pacote recém-criado, sem sobrescrever saída anterior. Não é decodificação CSI.

### Recepção estrita (0.43.0)
O receptor rejeita schema booleano, constantes JSON NaN/Infinity e entradas ZIP com tipos especiais Unix (FIFO, dispositivo, socket, link). Arquivos regulares e entradas sem tipo declarado continuam aceitos. A consulta de nomes usa conjunto. Nenhuma extração ou interpretação CSI é realizada.

Ciclo 44: a importação usa o mesmo descritor aberto para verificação e leitura, com rechecagem SHA-256 do membro. Não altere arquivos durante a operação. A origem continua declarada, não autenticada.
