# Ciclo 63 — envelope e impactos independentes

Laboratório `impact_envelope_lab.py`, NumPy apenas. Não modifica o motor de produção, banco, UI ou portal. Não é implementação homologada de PeakVue.

- `analytic_signal` usa FFT complexa e máscara Hilbert (DC e Nyquist par com peso 1; frequências positivas internas com peso 2; negativas zeradas). `envelope` é magnitude, nas unidades de entrada.
- `envelope_analysis` usa FIR passa-banda centrado do C61, envelope e espectro AC com janelas do C51. Banda e extensão de borda explícitas; `trim` remove amostras de ambos os extremos após demodulação. A FFT assume periodicidade; transientes, vazamento e artefatos de borda exigem inspeção. Não garante isolamento de falhas.
- `impact_blocks` obtém pico absoluto por bloco não sobreposto, guarda valor com sinal, índice e instante originais, e instante de início do bloco. Empates: primeiro índice. Cauda incompleta rejeitada por padrão ou descartada explicitamente. `impact_spectrum` calcula FFT da série regular de picos, não da forma de onda original. Limite Nyquist = fs/(2*bloco). Operação não linear, não é decimador antialias; pode gerar harmônicos/aliases. Não se infere unidade ou calibração.

## Evidência original
No IL textual de `002_BusObjects.dll` (MHM_analise_IL(1).zip) foram observados `get_UseEnvelopeDemodulation` (0x060008f1, 0x0600109b, 0x0600117b, 0x06001266), `get_UsePeakVue` (0x06000845, 0x060008f4, 0x0600109e, 0x0600117d, 0x06001267) e `CalculateEnvelopeAlarm` (0x060010ca). Esses nomes indicam caminhos distintos no original; não demonstram a implementação de Hilbert, a seleção de banda, a técnica de captura de impactos, equivalência de alarme ou hardware. Não foram executadas DLLs originais. Implementação matemática independente.

## Validação
29 testes sintéticos: pares/ímpares, DC, Nyquist, modulação, rejeição de entradas, cauda, polaridade, empate, instante, trem de pulsos, resolução e isolamento. Sinal AM de portadora 600 Hz com modulação 35 Hz, amplitude 0,4 e interferência de 70 Hz, fs 4096 Hz: pico do envelope em 35 Hz e amplitude dentro de 0,01. Oráculo SciPy 1.17.0 (somente desenvolvimento) em oito vetores aleatórios: erro máximo analítico 2,674e-15; envelope 2,665e-15. Não constitui equivalência com o MHM original.

## Uso local
```python
from impact_envelope_lab import envelope_analysis, impact_spectrum
# samples: forma de onda real e calibrada; fs: taxa de aquisição conhecida
r = envelope_analysis(samples, fs, [400, 800], taps=101, trim=50)
p = impact_spectrum(r['filtered'], fs, 8, tail='drop')
```
Exemplo de banda, trim e bloco meramente ilustrativos; ajustar ao sensor, taxa, máquina, objetivo e duração da coleta. Os resultados não devem comandar manutenção ou parada automaticamente. Sem homologação Windows, física CSI, equivalência matemática com o original ou nova leitura de clientes. Próxima etapa: expor laboratórios na interface com indicação experimental e validação do importador WFV/RBM.
