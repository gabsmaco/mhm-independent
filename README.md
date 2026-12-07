# Protótipo independente
Python 3.10+ e NumPy (gratuitos). Em terminal na pasta extraída: `python -m pip install numpy`, `python -m unittest -v`, `python mhm.py amostra_sintetica.csv --asset DEMO --point H --fs 1024 --unit mm/s --timestamp 2026-11-25T12:00:00-03:00 --synthetic --spectrum espectro_demo.csv`. Gera SQLite e o espectro em CSV (use `--spectrum` com nome novo: a CLI não sobrescreve arquivos existentes). A amostra é artificial, não vem do CSI. A FFT usa janela retangular e não corrige leakage; amplitude é pico, não RMS. Não converte unidades. A taxa deve ser conhecida e a amostragem uniforme. O timestamp é informado pelo operador e ainda não é validado. Não é instalador nem substituto homologado. Testado em Linux, não Windows. Consulte ESTADO_DO_PROJETO.md para continuidade.

## Ciclo 02 — histórico
Após importar a amostra conforme acima, execute `python history.py --db mhm.sqlite --synthetic` para listar equipamentos, pontos e unidades. Para exportar histórico: `python history.py --db mhm.sqlite --synthetic --asset DEMO --point H --unit mm/s --warning 1 --danger 2 --output historico.csv`. Limites são exemplos arbitrários de RMS total, não normas industriais. Sem limites, o estado é NAO_CONFIGURADO. O arquivo de saída deve ser novo. Sem --synthetic, apenas registros marcados como não sintéticos são retornados; essa marca é declarada pelo operador, não prova origem. Horários devem conter fuso; registros legados sem fuso exigem correção explícita. Histórico não modifica o banco. Ainda não há cadastro independente de ativos, apenas árvore derivada das medições.

## Ciclo 04 — painel offline
Abra DEMO.html diretamente no navegador. É uma demonstração sintética. Para gerar painel de seu banco: `python dashboard.py --db mhm.sqlite --output painel.html`. O seletor permite navegar entre medições; o painel inclui onda, FFT e tendência por ponto/unidade. Use `--declared-real` para registros de origem declarada, ainda não verificada. O arquivo de saída deve ser novo. Não há importação pelo navegador nem teste de interação em navegador neste ciclo. O painel é destinado a bancos pequenos, pois incorpora todas as medições selecionadas.

## Ciclo 05 — importador desktop
Execute `python app.py` (Python com Tkinter e NumPy). Escolha o banco SQLite e CSV neutro, preencha equipamento, ponto, taxa, unidade e timestamp ISO com fuso, por exemplo 2026-11-25T12:00:00-03:00. Mantenha dados sintéticos marcados para a amostra fornecida. Clique Importar medição e Abrir painel. O painel é gravado em diretório temporário local e permanece no disco; não compartilhe dados sensíveis. Não é importador nativo CSI. Windows e cliques reais ainda não testados.

## Inventário de exportação (ciclo 06)
Copie uma exportação autorizada do Standalone Data Transfer para uma pasta isolada, sem credenciais nem dados desnecessários. Preserve os arquivos originais. Execute com Python 3.10+ (sem dependências adicionais):

    python inspect_export.py "C:\CSI_EXPORT" --output "C:\CSI_INVENTARIO.json"

O destino deve ser gravável, inexistente e fora da pasta de origem. O JSON inclui nomes, caminhos relativos, hashes e possíveis cabeçalhos; revise antes de compartilhar. Envie também uma amostra autorizada, modelo do CSI, versão do utilitário, unidade, taxa de amostragem (se disponível) e referência de medição. O inventário não identifica definitivamente o formato nem substitui a amostra. Não execute transferência para o equipamento por este script.

### Importação em lote (ciclo 07)
`python batch_import.py manifesto_demo.csv --db mhm.sqlite`
O manifesto UTF-8 exige as colunas file,asset,point,fs,unit,timestamp,synthetic. Cada arquivo relativo deve ser CSV neutro de uma coluna value. synthetic deve ser true ou false (origem declarada, não certificada). Cada linha é independente; erros não desfazem importações anteriores e geram código de saída 1. Repetir registros idênticos reutiliza o ID. Não é formato nativo CSI.

### Ciclo 08 — lote pela interface
Execute `python app.py`, escolha o banco, clique em Importar lote CSV, selecione o manifesto neutro e um novo caminho JSON. Confirme a origem por linha. O resumo conta linhas aceitas (inclusive duplicatas deduplicadas), não novos registros. Erros individuais constam no JSON. Não é importador CSI nativo. Interface não testada por cliques neste ciclo.

### Backup consistente (ciclo 09)
`python backup.py mhm.sqlite copia.sqlite` cria uma cópia SQLite verificada, sem sobrescrever arquivos. Use destino novo em volume com suporte a hard links (por exemplo NTFS); FAT/exFAT não são suportados por este método. Para recuperação, feche o aplicativo e selecione a cópia como banco, preservando o original. Testado em Linux, não em Windows.

### Auditoria de importação (ciclo 10)
Após importar normalmente, execute `python audit.py caminho.sqlite`. O relatório JSON informa `ok`, `legacy_untracked`, `mismatch` ou `orphan`; código de saída 1 indica algum registro não verificado. Registros anteriores não recebem histórico retroativo. Importações repetidas registram novos eventos sem duplicar a medição. A auditoria é transacional com a importação; não constitui assinatura digital nem valida origem física. `AUDITORIA_DEMO.json` foi gerado com dados sintéticos.

### Manutenção pela interface (ciclo 11)
Em `python app.py`, selecione o banco existente e use **Criar backup** ou **Verificar auditoria**. Escolha um arquivo novo; nenhum destino existente será sobrescrito. O relatório JSON distingue `ok`, `mismatch`, `legacy_untracked` e `orphan`. A auditoria verifica bytes e registros de importação, não autentica a medição física nem valida todos os metadados. O backup requer suporte a hard links no destino. Operações síncronas podem ocupar a janela durante bancos grandes.

### Ciclo 12 — preparação Windows
Em Windows 10/11 x64, instale Python 3.12 com Tkinter e launcher (https://www.python.org/downloads/). Extraia o ZIP em pasta gravável, execute instalar_windows.cmd (internet para NumPy), depois iniciar_windows.cmd. Não requer administrador nem licença MHM. Não é instalador autônomo EXE; scripts ainda não executados em Windows. Para Windows 7, esta configuração não é suportada. Não use dados industriais sem validação. Fontes técnicas: https://docs.python.org/3/library/venv.html e https://docs.python.org/3/library/sqlite3.html (referências de API, não consultadas online neste ciclo).

### Ciclo 13 — históricos escalares neutros
`python scalar_history.py --db mhm.sqlite import escalares_demo.csv` e `python scalar_history.py --db mhm.sqlite list --synthetic`. CSV UTF-8 com cabeçalho asset,point,timestamp,unit,metric,value,synthetic. Métricas aceitas: rms, peak, peak_to_peak, overall_unspecified; valores não negativos finitos; fuso obrigatório. Arquivo inteiro validado antes da gravação; repetição dos mesmos bytes não duplica linhas. Arquivos diferentes podem conter medições repetidas. Origem declarada, não certificada. Tabela separada das ondas; não inventa FFT nem mistura métricas. Ainda sem interface gráfica, gráfico ou alarmes escalares. Exemplo sintético. API padrão Python csv, sqlite3, hashlib e datetime; sem consulta externa.

### Ciclo 14
Na interface, use Importar histórico escalar para selecionar CSV no formato de escalares_demo.csv; Abra o painel com a categoria de origem correspondente. Séries escalares são separadas das formas de onda e agrupadas por unidade e métrica. DEMO_ESCALARES.html contém apenas dados sintéticos. A auditoria anterior de formas de onda não cobre a integridade dos valores escalares.

### Rotas neutras (ciclo 15)
`python routes.py rota_sintetica.csv nova_rota.json` valida o CSV e exporta JSON local sem sobrescrever arquivos. Campos: sequence,asset,point,unit,sample_rate_hz,samples. A sequência começa em 1 e não admite lacunas ou duplicações. Taxa positiva finita e pelo menos duas amostras. O SHA-256 identifica o CSV de origem. Os parâmetros são solicitações de coleta, não medições nem configurações homologadas. A rota de exemplo é sintética; não enviar o JSON ao CSI: não é formato do fabricante. Não há persistência de rotas no banco nem transferência física nesta versão.

### Rotas locais persistentes (ciclo 16)
Na interface, selecione o banco SQLite, clique em Importar rota CSV, selecione o arquivo neutro (exemplo rota_sintetica.csv) e informe um nome. Consulte a árvore em Consultar rotas; selecione uma rota ou ponto para exportar o JSON neutro. O mesmo nome e arquivo não geram duplicata; arquivos alterados são armazenados como novas entradas. Não envie o JSON diretamente ao CSI. A interface ainda requer validação manual no Windows.

### Revisão de candidatos históricos de uma rota (ciclo 17)
`python route_review.py banco.sqlite 1 --origin synthetic` (ou `--origin declared-real` para origem declarada não sintética). Consulta somente leitura por equipamento, ponto, unidade, origem, taxa e quantidade de amostras; históricos escalares são contados separadamente. Não comprova execução da rota nem validade física. Consulte CAPTURA_CSI.md para preparar amostras autorizadas.

### Revisão de rotas (ciclo 18)
Selecione a origem no painel principal, abra Consultar rotas, selecione uma rota ou ponto e clique em Revisar candidatos históricos da rota. A tabela mostra contagens por ponto; exporte a revisão exibida em um novo JSON. Candidatos não comprovam execução de rota. A origem declarada real não é certificação de autenticidade.

### Auditoria escalar (ciclo 19)
O botão Verificar auditoria inclui registros escalares. Estados: ok, mismatch, orphan, legacy_untracked. Registros antigos não recebem retroativamente uma impressão digital. O SHA-256 da linha normalizada é independente do hash do CSV de origem; não constitui assinatura nem prova de autenticidade. A remoção conjunta da linha e sua auditoria não é detectada. O relatório combinado não é uma fotografia transacional única; evite importações concorrentes durante a verificação.

### Recebimento de históricos neutros (ciclo 22)
`python bundle_import.py captura.zip` inventaria arquivos sem importar. `python bundle_import.py captura.zip --member exports/history.csv --db dados.sqlite` importa explicitamente um CSV escalar neutro verificado. Não é importador nativo CSI; origem declarada não equivale a autenticação. Limite textual de 16 MiB.

### Receber pacote ZIP (ciclo 23)
Na interface, escolha o banco e clique em Receber pacote ZIP. Selecione um membro CSV escalar neutro e confirme a importação. O nome completo do membro original é registrado na auditoria dos novos registros; duplicatas preservam a primeira origem registrada. A origem declarada não é autenticada. Formatos desconhecidos não são importados. Não é um decodificador CSI.

### Ciclo 24 — formas de onda em pacotes
O inventário reconhece CSV neutro com cabeçalho `value`. Na interface, selecione o membro e informe equipamento, ponto, taxa em Hz, unidade e data ISO com fuso conforme a referência original. A origem é declarada pelo manifesto; não é autenticada. O motor calcula FFT e armazena a forma de onda com nome original do membro na auditoria. Consulte o painel de históricos com a origem correspondente. Não é decodificação nativa CSI.

### Ciclo 25 — teste gráfico ponta a ponta
Em Linux com Xvfb: `xvfb-run -a python -m unittest test_gui_bundle_e2e -v`. Em Windows com Python/Tkinter e dependências instaladas: `python -m unittest test_gui_bundle_e2e -v`. O teste usa dados sintéticos, widgets reais e diálogos simulados; verifica geração HTML e auditoria, não renderização no navegador nem comunicação física.

## Ciclo 26 — cancelamento e preparação de distribuição Windows

Três testes gráficos exercitam recusa da confirmação e cancelamento no primeiro e último campo de metadados. Verificam que o importador não é chamado e que não é criado banco de dados. Execute `xvfb-run -a python -m unittest discover -v` em Linux com Xvfb.

Em Windows 10/11 com Python 3.12, execute `instalar_windows.cmd` e depois `preparar_instalador_windows.cmd`. Este último é uma receita de build portátil PyInstaller (pasta inteira), não um instalador MSI nem um EXE já compilado. Requer internet para baixar dependências gratuitas. Não foi executado em Windows neste ciclo. Valide abertura, importação, painel e backup em uma máquina de teste. Windows 7 não é alvo validado desta receita.

## Suporte técnico
Consulte SUPORTE.md para diagnóstico e limites de compatibilidade.

## Ciclo 28
Diagnóstico local exportável: veja SUPORTE.md. Versão de desenvolvimento 0.36.0.

Portal experimental separado: portal/README.md. Ainda sem servidor HTTP.

Migração opcional de bancos escalares separados: `python -m scalar_migration origem.sqlite destino.sqlite`. Consulte SUPORTE.md para limitações e rollback.

### Instalação offline experimental (0.36.0)
Em Windows x64 com Python 3.12 e Tkinter, execute `preparar_offline_windows.cmd` em máquina conectada. Transfira o projeto e a pasta wheelhouse; obtenha o manifesto por canal confiável separado e confira sua origem antes de instalar. Na máquina desconectada, execute `instalar_offline_windows.cmd`, depois `iniciar_windows.cmd`. A receita fixa NumPy 1.26.4 para Python 3.12; ainda não foi validada nessa plataforma. Python deve ser instalado previamente por instalador oficial offline. Não há wheels reais neste ZIP. Em falha, preserve bancos e logs, renomeie a .venv incompleta antes de repetir. Não substitua ambiente existente. O manifesto detecta divergências, não autentica origem nem valida o conteúdo de wheels. Não é instalador final; Windows 7 não suportado por esta receita.

### Benchmark sintético local (0.37.0)
Execute `python benchmark.py --samples 4096 --records 20` no ambiente instalado. O teste usa diretório temporário, importa sinais sintéticos, calcula FFT, verifica auditoria e compara backup. Não utiliza dados do cliente. Registre o JSON em arquivo externo se desejar comparar máquinas. Os tempos variam conforme hardware e armazenamento; não constituem requisitos mínimos nem homologação. Execute também a suíte `python -m unittest discover -v` no Windows 10/11 e abra `app.py` para validação visual. Windows 7 SP1 não é suportado pela receita Python 3.12 atual.

### Aceite sintético do executável (0.38.0)
O script de build Windows agora aguarda o executável portátil rodar `--self-test` e produzir `ACEITE_WINDOWS.json` fora da pasta distribuída. O teste usa somente dados sintéticos temporários, importação, FFT, auditoria e backup. Não sobrescreve relatório existente. Arquive o relatório antes de repetir. Para testar a partir do fonte: `python app.py --self-test ACEITE_LOCAL.json`. Código de saída 0 indica sucesso, 1 falha, 2 argumentos inválidos. O teste não valida interface gráfica congelada, drivers, CSI ou instalação offline. Execute também a abertura manual do aplicativo e a importação de demonstração em Windows. Não use banco industrial para o aceite.

### Aceite gráfico (0.39.0)
Execute `python app.py --gui-test ACEITE_GUI_LOCAL.json` em sessão gráfica. A janela principal real é criada, mapeada e fechada sem importar dados. O build Windows exige também ACEITE_GUI_WINDOWS.json; arquive ambos os relatórios antes de repetir. Não substitui teste manual de layout, importação ou interação com hardware. Para rollback de código, extraia o ZIP anterior em pasta separada; não substitua bancos de clientes.

### Aceite da distribuição (0.40.0)
No Windows 10/11 x64, extraia em pasta nova, instale Python 3.12 x64 com Tkinter, execute `instalar_windows.cmd` e `preparar_instalador_windows.cmd`. Arquive relatórios anteriores antes de repetir. O build verifica os dois relatórios e o manifesto após os autotestes. Envie ACEITE_WINDOWS.json e ACEITE_GUI_WINDOWS.json para análise; não inclua bancos de clientes. O gate verifica consistência, não autenticidade criptográfica nem homologação. Para rollback de código, extraia o ZIP anterior em outra pasta; não substitua bancos de produção. A receita não foi executada em Windows neste ciclo.

Ciclo 41: política de caminhos portáveis para captura/recebimento; consulte CAPTURA_CSI.md.

### 0.42.0
Captura com limites alinhados ao receptor e testes de rollback; consulte TESTES_CICLO42.txt.

### 0.43.0
Recepção estrita de pacotes: validação de tipos JSON e de entradas ZIP; quatro testes adicionais. Execute `python -m unittest discover` (Linux gráfico: `xvfb-run -a python -m unittest discover`).

### 0.44.0
Inventário e importação de pacotes neutros mantêm o mesmo arquivo aberto durante verificação e leitura; teste de substituição concorrente do caminho. Sem alteração de schema. Não equivale a autenticação de origem ou suporte CSI nativo.

### 0.45.0
Importação de formas de onda rejeita colunas extras e resultados FFT/RMS não finitos antes de abrir o banco. Valores extremos fora da faixa numérica suportada são rejeitados conservadoramente; não há calibração industrial. Três testes novos. Sem alteração de esquema.

### 0.46.0 — referência matemática
FFT unilateral de amplitude de pico com remoção DC, janela retangular e tratamento de Nyquist. Sinais exatamente constantes não produzem frequência dominante. `python -m unittest test_fft_reference -v` compara DFT direta, Parseval e tons sintéticos. Não equivale a comparação com MHM original nem calibração de sensor. Históricos existentes não são recalculados automaticamente.

### Área de análise opcional (ciclo 52)
`python workspace.py --demo` abre a nova interface com dados sintéticos temporários. Para dados existentes, `python workspace.py --db caminho.sqlite` (somente leitura); `--declared-real` seleciona origem declarada. O importador `app.py` continua sendo a entrada estável. Consulte `ESPECTROS_CICLO52.md` para escopo e limites. `band_analysis.py` oferece cálculo de energia/RMS por banda e candidato experimental separado, sem alterar o histórico.

### Laboratório de referência RBM (experimental)

Consulte RBM_CICLO53.md; `python rbm_reference_lab.py PASTA --reference PASTA_EXEMPLOS` gera inventário agregado de formatos, sem importação automática.

### Inspeção estrutural de bancos (ciclo 54)
`python database_structure_lab.py jet arquivo.mdb` ou `python database_structure_lab.py compare referencia.rbm candidato.rbm` gera estatísticas locais de páginas ou blocos, sem decodificar registros. Consulte RBM_CICLO54.md. Não use como validação de integridade nem como importador de medições.

### Laboratório de esquema Jet 3 (ciclo 56)
`python jet_schema_lab.py arquivo.mdb` retorna contagens estruturais anonimizadas; não é um leitor de medições. Consulte RBM_CICLO56.md.

### Ciclo 57

Laboratório de nomes de campos Jet 3 e censo numérico fixo, somente leitura: `python jet_measurement_lab.py arquivo.mdb`. Ver `RBM_CICLO57.md` e `RBM_EVIDENCIAS_C57.json`. Não importa registros nem valida equivalência matemática.

### Ciclo 58 — laboratório Jet 3 de registros mistos
`python jet_variable_lab.py arquivo.mdb` valida experimentalmente limites de campos variáveis e conta células numéricas fixas sem expor valores. Consulte `RBM_CICLO58.md` e `RBM_EVIDENCIAS_C58.json`. Não é importador de produção.

### Ciclo 59 — censo de conteúdo variável Jet 3
`python jet_payload_lab.py arquivo.mdb` associa slots a descritores, distingue nulos, textos, referências opacas e candidatos numéricos e testa rótulos de unidade permitidos. Somente contagens agregadas, sem exportação de registros. Consulte RBM_CICLO59.md. Experimental, não é importador nem homologação de medições.

## Ciclo 60 — laboratório de conversões
Consulte CONVERSOES_CICLO60.md. Novos laboratórios unit_conversion_lab.py e jet_unit_profile_lab.py, ainda separados do motor operacional.

## Ciclo 61 — filtros e formas de onda
Laboratório independente `waveform_filter_lab.py`, FIR passa-baixa/alta/banda e conversão FFT complexa. Ver FILTROS_CICLO61.md. Sem alteração do motor operacional.

## Ciclo 62 — IIR e frequências mecânicas
Laboratórios independentes `iir_filter_lab.py` e `mechanical_fault_lab.py`. Filtros causais SOS, estado por bloco, frequências de rolamentos e engrenagens, harmônicos e comparação de bins. Ver `FALHAS_FILTROS_CICLO62.md`. Não altera o motor operacional nem determina diagnóstico automaticamente.

## Ciclo 63 — envelope e impactos
Laboratório independente `impact_envelope_lab.py`: envelope Hilbert, análise de banda, picos absolutos por bloco com instante/polaridade e espectro dos picos. Consulte `ENVELOPE_IMPACTOS_CICLO63.md`. Não equivale a PeakVue e não altera o motor operacional.

## Ciclo 64 — análise visual experimental
Abra `iniciar_area_analise_windows.cmd --demo` ou `python workspace.py --demo` (Windows não homologado). Para banco existente, use Abrir banco e selecione a origem e uma medição. Na aba Envelope / impactos, informe explicitamente os limites em Hz (dentro de Nyquist), quantidade ímpar de coeficientes FIR e amostras por bloco; clique Calcular. O envelope é calculado sobre sinal filtrado, e os impactos sobre o mesmo sinal filtrado, sem conversão de unidades. O espectro de impactos usa a taxa Fs/bloco e descarta a cauda incompleta, informada no painel. Mudar parâmetros, medição, janela FFT ou origem invalida os resultados. Clique na região útil de um gráfico para ler a amostra/bin mais próximo (não interpolado). Limites: 262144 amostras, 1023 coeficientes, pelo menos quatro blocos completos; processamento síncrono. Não é PeakVue; artefatos de borda e aliasing são possíveis. Não grava resultados nem modifica o banco. Não usar como diagnóstico homologado.

## Ciclo 65 — zoom e marcadores
Na área de análise (`python workspace.py --demo` ou `iniciar_area_analise_windows.cmd --demo`), use a roda do mouse sobre o gráfico para zoom horizontal, clique para ler a amostra/bin, botão direito para restaurar ou o botão Restaurar zoom para todos. Em Marcadores mecânicos, informe RPM e quantidade de harmônicos; opcionalmente informe geometria completa do rolamento. Aplicar desenha frequências teóricas nos espectros. Não constitui diagnóstico. Consulte INTERFACE_CICLO65.md.

## Ciclo 66 — bandas laterais e harmônicos da portadora
Na área de análise, abra Bandas laterais, informe portadora positiva (ou use o cursor de um espectro), espaçamento em Hz, número de bandas por lado e harmônicos. Aplicar desenha linhas teóricas nos três espectros; zoom limita as linhas visíveis. Não é detecção automática de picos nem diagnóstico. Ver INTERFACE_CICLO66.md.

## Ciclo 67 — Central de operações
Após instalar as dependências, execute `iniciar_central_windows.cmd` (Windows, ainda não homologado) ou `python suite.py`. O catálogo oferece atalhos para o importador e a área de análise, com estados explícitos de implementação; o portal permanece separado. Consulte INTERFACE_CICLO67.md. Os lançadores anteriores e o fluxo de build do importador continuam disponíveis.

## Ciclo 68 — Investigação WFV/TTT

Leitor experimental somente leitura: `python legacy_waveform_lab.py arquivo.WFV --ttt arquivo.TTT`. Consulte WFV_CICLO68.md. Não converte para medições calibradas.

Ciclo 69: laboratório de referências RBM/WFV — RBM_LINKS_C69.md.

## Ciclo 70 — exportação WFV experimental
Use `python wfv_candidate_import.py arquivo.WFV candidato.zip --endian little` para exportar palavras candidatas; `--ttt arquivo.TTT` é opcional. A ordem de bytes deve ser escolhida explicitamente. Resultado não calibrado, sem taxa de amostragem ou unidade física, não importável diretamente como medição. Ver WFV_CICLO70.md. Não compartilhe exportações de clientes.

## Ciclo 71 — visualização de WFV não calibrado
Na central, menu Análise > Inspecionar WFV (não calibrado), ou `python wfv_preview.py`. Selecione a hipótese de endian explicitamente. Gráfico por índice de palavra, intervalo e cursor, com TTT opcional. Não grava medições nem converte em unidades físicas. Ver WFV_CICLO71.md.

## Ciclo 72 — conferência estrutural WFV/RBM
No visualizador WFV, selecione opcionalmente o RBM e clique Conferir vínculo. A ferramenta diferencia referência ausente, ambígua, layout diferente e candidata; não estabelece a calibração. Também disponível via `python wfv_metadata_lab.py arquivo.WFV banco.rbm --ttt arquivo.TTT`. Consulte WFV_CICLO72.md.

## Ciclo 73 — central portátil Windows
Procedimento e limitações em [WINDOWS_CICLO73.md](WINDOWS_CICLO73.md).

## Ciclo 74 — catálogo de referências
`chm_catalog_lab.py` lista entradas CHM v3 sem descomprimir ou abrir HTML. Ver `REFERENCIA_CICLO74.md` e `REFERENCIA_C74.json`. A central portátil do ciclo 73 permanece disponível.

### Análise de óleo (ciclo 77)
Abra a central (`python suite.py` ou `iniciar_central_windows.cmd`), escolha OilView (experimental) e abra `oleo_sintetico.csv` ou CSV neutro autorizado no mesmo formato. Selecione a origem e série; limites manuais são opcionais, ficam em memória e não são critérios industriais homologados. O gráfico mantém os extremos por pixel, e a tabela mostra as últimas 1000 amostras. O arquivo e o SQLite não são alterados. Sem compatibilidade com banco OilView nativo.

### Revisão de fontes (ciclo 78)
`python help_reference_lab.py caminho/MHMHelp.xml caminho/manuais` audita localmente a presença de páginas CHM mencionadas no mapa de ajuda; retorna contagens, sem nomes de usuários, formulários ou controles. Não descomprime páginas nem valida fragmentos. Consulte REVISAO_CICLO78.md e REVISAO_FONTES_C78.json para evidências e limitações. Próxima revisão C81.

## Ciclo 79 — relatório técnico independente
Após importar a amostra sintética indicada no início, execute `python technical_report.py --db mhm.sqlite --asset DEMO --point H --unit mm/s --origin synthetic --format html --output relatorio.html`. Opcional: `--warning 1 --danger 2` (limites meramente ilustrativos de RMS total). Para JSON, escolha `--format json` e outro nome de saída. O relatório lê uma única série em snapshot somente leitura, verifica SHA-256 e eventos, recalcula as métricas e rejeita divergências. Legados sem eventos são rotulados, não autenticados. O relatório local contém identificadores e valores: revise antes de compartilhar. Não é leitor RPT nem prova de calibração. Integração gráfica prevista C80; próxima revisão C81. Limite de 1000 medições e 32 MiB por forma de onda.

## Ciclo 80 — relatórios na central
Abra `python suite.py` ou `iniciar_central_windows.cmd`, selecione o banco e abra Reporting no catálogo ou Relatórios > Relatório técnico. Escolha origem, equipamento/ponto/unidade e, opcionalmente, ambos os limites RMS. Gere a prévia e exporte HTML ou JSON para um arquivo novo. A exportação recalcula a série e verifica integridade novamente, não reutiliza prévia. Dados declarados reais exigem confirmação na interface; não há envio externo. Não é leitor RPT nem diagnóstico homologado. Limites em memória, processamento síncrono, até 1000 séries listadas e 1000 medições por relatório. Próxima revisão C81.
