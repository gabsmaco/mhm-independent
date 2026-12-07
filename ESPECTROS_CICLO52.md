# Ciclo 52 — análise de bandas e primeira área visual integrada

Baseline: MHM_Projeto_Ciclo51.zip, 178 entradas, SHA256 e1e896b6ad0b0a52006c84aaffb93c160f131138292334b80f8f1b48e898ddda. Integridade OK; 185 testes passaram antes das alterações.

## Evidências e decisões
Fonte: MHM_analise_IL(1).zip, 005_CalcLib.dll/code.il.txt; excerto anonimizado 02_FFT_ESPECTRO_JANELAS também consultado.
- SpectrumRMS (0x06000025, RVA 0x3a7c, IL_0066–0083): soma quadrados de valores float32 promovidos a double, faixa inclusiva, raiz e conversão float32.
- SpecIntegrate (0x0600001a, RVA 0x3558, IL_0066–0074): seletor 1 multiplica resultado por 0.8164966702461243. A rotina tem caminhos de conversão de unidades opcionais, não implementados aqui.
- GetSpectrumLines (0x06000027, RVA 0x3bb0, IL_000c–00a9): limites de linhas, truncamento e caso especial para frequências iguais. Assinaturas/semântica de todos os parâmetros não verificadas; não reproduzimos a seleção de faixa original.
- band_analysis.observed_band_rss: candidato isolado que recebe índices explícitos e magnitudes já convertidas; não equivale ao método completo. Não atribuímos nome ao seletor sem evidência adicional.
- band_analysis.band_energy: alternativa de engenharia independente, integração de PSD unilateral por centros de bins inclusivos, sem interpolação fracionária. Separada do candidato IL e do motor estável.

## Interface
workspace.py: primeira área opcional inspirada no layout aprovado. Abre banco SQLite existente somente para leitura, separa dados sintéticos de origem declarada, seleciona equipamento/ponto/unidade/medição, exibe métricas históricas e gráficos FFT, forma de onda e tendência. Janela FFT selecionável. Sem zoom, diagnóstico industrial, gerenciamento completo de módulos ou integração com importador na mesma janela neste ciclo. Não cria banco ao abrir caminho inexistente. A interface app.py anterior, banco, portal e instalador permanecem intactos. O atalho adicional Windows ainda não foi executado em Windows.

Executar: `python workspace.py --demo` (gera banco temporário explicitamente sintético), ou `python workspace.py --db caminho.sqlite` (sintéticos por padrão; `--declared-real` para origem declarada). Windows: `iniciar_area_analise_windows.cmd --demo` se Python/NumPy já instalados.

## Limitações
Testes em Linux/Xvfb, dados sintéticos; nenhuma homologação Windows, binária ou física CSI. Não houve alteração de esquema, recálculo de históricos ou envio de comandos. Não há validação de limites de alarme industrial. Próximo: conversões de unidades e integração; adicionar funções à interface incrementalmente, validar em Windows. Rollback: ZIP ciclo 51 intacto.
