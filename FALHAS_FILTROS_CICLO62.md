# Ciclo 62 — laboratório IIR e frequências mecânicas
Base verificável: MHM_Projeto_Ciclo61.zip, 231 arquivos, 337 testes aprovados. Implementação independente, sem executar DLLs originais, sem copiar código ou contornar licenças.

## Referência original e limites
No arquivo MHM_analise_IL(1).zip, 005_CalcLib.dll/code.il.txt, foram localizados os cabeçalhos com corpo/RVA não zero: FilterIIR (0x060002e4/e5), Dig_IIR_Filter (0x060002e6), GetBearingFFs (0x06000036), GetBearingFaultFreqs (0x060003a1), GetBearingFaultFreqsForGearbox (0x060003a2), CalcBearingFaultFreqs (0x060003a8/a9). A presença desses métodos não confirma coeficientes, convenções, fórmulas, limiares ou equivalência. Nenhuma tabela proprietária de rolamentos foi reproduzida.

## IIR independente
`design_iir(fs, 'lowpass'|'highpass', cutoff, order=4)` usa seções de segunda ordem Butterworth, ordens pares 2,4,6,8. `bandpass` encadeia HP e LP; a ordem indicada é por borda, não um projeto Butterworth passa-banda clássico. A resposta em cada corte isolado é -3 dB. `apply_iir(x,sos,state=None)` retorna (y,estado); estado inicial zero, transiente e fase causal presentes. O estado final pode continuar o próximo bloco com os mesmos coeficientes. `response_iir` retorna resposta complexa. Não há filtro fase zero, ajuste de transiente, processamento tempo real homologado ou resposta proprietária. Cortes degenerados/instáveis são rejeitados. NumPy é a única dependência de execução.

## Frequências mecânicas
`bearing_frequencies(rpm, rolling_elements, ball_diameter, pitch_diameter, contact_angle_deg=0)` usa cinemática ideal com pista externa estacionária, interna girante e sem escorregamento. As duas dimensões devem usar a mesma unidade. Resultados em Hz: shaft, FTF, BPFO, BPFI, BSF. `gear_frequencies` calcula rotação conduzida e frequência de engrenamento, assumindo engrenagens simples sem escorregamento. `harmonics` e `sidebands` geram frequências positivas esperadas. `match_peak` seleciona o maior bin positivo na tolerância explícita, não interpola nem estima ruído. Correspondência de bin não é diagnóstico ou severidade. Escorregamento, variação de RPM, resolução, ruído, orientação e carga exigem análise especializada.

Exemplo sintético: rolamento de 8 elementos, 10/50 mm, 1800 rpm, ângulo 0: shaft 30 Hz, FTF 12 Hz, BPFO 96 Hz, BPFI 144 Hz, BSF 72 Hz. Não são dados de cliente.

## Validação e próximos passos
30 novos testes independentes com teoria Butterworth, resposta complexa, impulso, degrau, continuidade de blocos, rejeição de entradas inválidas, relações cinemáticas e espectro sintético. Ver TESTES_CICLO62.txt para resultados efetivos. SciPy utilizado somente como oráculo de teste local, não como dependência de execução. Nenhuma nova leitura de dados de clientes. Próximos passos: envelope e impactos com referência independente, integração UI somente após validação, decodificação WFV/RBM e CSI. Validação física, Windows e equivalência original permanecem pendentes.
