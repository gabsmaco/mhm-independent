# Ciclo 51 — Missão 02 (parcial): FFT, espectros e janelas

Módulo `spectrum_lab.py` separado, offline, sem alteração de mhm.analyze, GUI, banco ou portal. Janela retangular, Hann simétrica, Hamming e flat top; amplitude de pico unilateral com correção de ganho coerente, PSD com correção de potência e tratamento DC/Nyquist. Hamming e flat top são escolhas matemáticas independentes, não funções identificadas no binário. A rotina experimental `observed_spectrum_candidate` separa a hipótese de compatibilidade do cálculo de engenharia.

Evidências: excerto 02_FFT_ESPECTRO_JANELAS/005_CalcLib.dll.il.txt de ANALISE_MATEMATICA_IL.zip.
- Spectrum, token 0x06000629 RVA 0x24444, IL_002e–003b: requisito potência de dois; IL_004a–0074: número de linhas truncado N*0.390625, outro limite 0.390625/arg3, espaçamento limite/linhas. Interpretamos arg3 como intervalo em segundos (inferência). IL_00b3–00d5: escala sqrt(2)/N, dobrada se seletor 1. IL_00da–010c: módulo de pares real/imaginário.
- WindowWaveform, 0x0600063f RVA 0x254e8, IL_004a–00aa: seletor 1 aplica Hann simétrica com denominador N−1, coeficiente convertido a float32; outros seletores desse caminho não aplicam janela adicional. Não generalizamos para outras rotinas.
- _FFT, 0x06000636 RVA 0x24f10 e FFTfromNR 0x06000637 RVA 0x24f58: transformação complexa sem normalização final explícita, operações float32. Candidato usa NumPy, portanto não reproduz arredondamentos intermediários nem garante igualdade bit a bit.
- SpectrumRMS 0x06000025 RVA 0x3a7c: raiz da soma dos quadrados em faixa selecionada; SpecIntegrate 0x0600001a RVA 0x3558: fator 0.8164966702461243 se seletor 1. Faixa e enumerações ainda pendentes, não implementadas.
- CalibratedSpectrum e MagnitudeScaleFactor: coeficientes de calibração externos ainda não identificados; não implementados.

Sem validação binária, Windows ou equipamento real. Não foi feita reprodução do código proprietário. Testes sintéticos com DFT direta, amplitude conhecida e Parseval. Nenhum requisito novo além de NumPy já existente. Rollback: ZIP ciclo 50 original.
