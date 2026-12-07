# Ciclo 61 — filtros e integração de formas de onda
Base: MHM_Projeto_Ciclo60.zip, 305 testes. Motor estável, banco SQLite, interface e portal sem alteração.

## Evidência observada no IL
Leitura direta do arquivo MHM_analise_IL(1).zip, 005_CalcLib.dll/code.il.txt, sem executar binários. ConvertWaveformFFT (0x0600018d) contém chamadas IsPowerOfTwo, MakePowerOfTwo, fFFT, ConvertFFT, iFFT e Array.Copy; FilterWaveform (0x060005ec) chama RemoveDC, fFFT e funções de offsets; FilterFIRCircular (0x060002ee) chama FilterFIRCircularInPlace; IIRFilter contém FilterIIR e Dig_IIR_Filter; Differentiate (0x06000190) chama PolyFit e Predict. HPFilterSpectrum (0x060005f4) usa constantes R/C do integrador e operações complexas. Isso não estabelece resposta em frequência, parâmetros, convenções de fase, tratamento das bordas ou equivalência numérica. Não foi reproduzido código original nem interpretados IDs proprietários.

## Implementação independente
`waveform_filter_lab.py`, somente NumPy (sem dependência nova): `design_fir` implementa FIR de fase linear com janela Hamming, passa-baixa, passa-alta e passa-banda, ganho normalizado na frequência de referência. `apply_fir` aplica convolução centrada com extensão explícita reflect, wrap ou constant (zeros); as bordas dependem da extensão. Não é filtro causal em tempo real nem IIR. Faixas estreitas requerem mais coeficientes; cutoff nominal não implica atenuação garantida. Não confundir essa implementação com o filtro original.

`convert_waveform` aplica multiplicador complexo (j*2*pi*f) elevado à diferença de ordem de derivada e escala SI. Pressupõe sinal periódico, sem padding, janela ou integração analógica; resultados integrados têm média zero, não posição absoluta. DC não nulo e Nyquist de ordem ímpar exigem rejeição ou remoção explícita. A tolerância numérica de rejeição é relativa ao espectro. O corte mínimo é uma máscara de bins, não um filtro físico suave. Não utilizar diretamente em diagnóstico industrial sem avaliar erros de borda, leakage, drift e ruído amplificado.

Exemplo sintético: `h = design_fir(1024, 'bandpass', [100,260], 101)`; `y = apply_fir(x,h,boundary='wrap')` para forma de onda periódica. `v = convert_waveform(a,1024,'m/s^2','mm/s',dc='zero',nyquist='zero')` integra aceleração para velocidade, descartando as componentes ambíguas declaradas.

## Validação
32 novos testes sintéticos independentes com sinais analíticos, impulso, simetria, rejeição de bandas, fase, integração/diferenciação simples e dupla, conversão de escala, comprimento ímpar, DC, Nyquist, não mutação e entradas inválidas. Nenhum banco ou dado bruto de cliente foi adicionado ao pacote. Não foram decodificadas unidades proprietárias nem medições originais neste ciclo. Windows e CSI físico não homologados. Próximos passos: resposta IIR verificável, investigação WFV/RBM, falhas e integração UI somente após validação; comparar com exportações originais autorizadas.
