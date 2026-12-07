# Ciclo 50 — laboratório de estatísticas

Base preservada: Ciclo 49. A transcrição `Markdown colado(2).md` informa 44/52 métodos implementados pelo Claude, 17 testes e 7 mutações detectadas. O ZIP externo e seu código não foram recebidos; esses números não fazem parte dos nossos testes. Rechecamos os métodos selecionados no excerto IL disponível e criamos código independente baseado nas fórmulas e comportamentos observados.

`statistics_lab.py` oferece definições convencionais (`standard_stats`) e funções `observed_*` isoladas para comparação offline. Não é conectado ao banco nem à interface e não substitui `mhm.analyze`. Consulte `ESTATISTICAS_EVIDENCIAS_C50.json` para tokens e RVA.

- RMS com início diferente de zero pode usar prefixo, assim como desvio padrão float32/int32. O desvio float64 respeita início.
- O método chamado WaveformCrest retorna RMS no wrapper analisado. Não confundir com fator de crista convencional (pico/RMS).
- GetRMSOverRange retorna RSS, não RMS normalizado.
- SkewKurt usa desvio amostral no denominador e momentos com divisor n; curtose de excesso.
- RemoveDCInPlace usa conversão float32; nosso laboratório retorna cópia para segurança.

Limites: entradas finitas moderadas, não reproduz todos os casos extremos, exceções, assinaturas, flags, precisão intermediária do JIT ou todas as sobrecargas. Não executamos o binário original. Casos de teste usam resultados analíticos independentes e IL observado, não saídas físicas. O laboratório não é apropriado para decisões de manutenção sem validação adicional. O código de produção, base e formato de dados permanecem intactos. Windows e equipamentos reais não testados. Próximo: obter vetores autorizados do binário, comparar estatísticas e avançar para FFT/janelas e conversões. Sem alterações de licenciamento.
