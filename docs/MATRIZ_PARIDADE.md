# Matriz de paridade funcional (versão inicial — 07/12/2026)

**Objetivo (CHATGPT-REVIEW 7487481389):** maximizar a paridade **funcional** com o MHM 5.50 Build 906, sem exigir identidade de código, preservando a engine Python/NumPy, o SQLite, o portal e os diferenciais modernos.

## Como ler esta matriz
- **Fonte da referência:** nesta versão **nenhuma linha foi observada no MHM 5.50.** A coluna "Referência" descreve funções **típicas de software de monitoramento de condição por vibração**, sem citar código, binários ou conteúdo do software original. Toda linha é **hipótese** até haver documentação pública, manual autorizado, exportação autorizada ou teste de caixa-preta permitido.
- **Evidência:** `E` = estática (leitura do código), `S` = sintética (testes com vetores conhecidos), `F` = física. Nenhuma linha tem `F`.
- **Bloqueada por procedência:** a linha depende de material de terceiros (binários, IL, código descompilado) sem autorização verificável de uso. Não é estudada nem usada; o trabalho segue pela via independente.
- **Prioridade:** P0 = fluxo da demonstração de 25/12; P1 = próximo ciclo; P2 = depois do Natal.
- **Estado atual:** o que o repositório faz **hoje**, com o módulo. Não afirma equivalência industrial nem homologação.

## Matriz
| # | Módulo | Referência (hipótese) | Implementação própria atual | Lacuna | Evidência | Teste de aceitação | Prio |
|---|---|---|---|---|---|---|---|
| 1 | **Importação CSI/coletor** | Receber dados de rota coletados pelo analisador portátil e carregá-los no banco | `inspect_export`, `capture_bundle`, `receive_bundle`, `bundle_import`: pacote ZIP com manifesto SHA-256, importação de CSV neutro | Nenhum parser de formato nativo; modelo e protocolo CSI desconhecidos; nenhuma amostra autorizada | E+S | Importar o pacote sintético, auditoria `ok`, hash idêntico no banco; quarentena de arquivo não reconhecido | P0 |
| 2 | **Metadados e calibração** | Sensibilidade (mV/g…), unidade de engenharia, fator de conversão, unidade e taxa por ponto | Unidade e taxa como texto/número livres em `measurements`; `unit_conversion_lab` | Sem sensibilidade/calibração por ponto; unidade não validada contra a tabela (P2-2); sem rastro de qual calibração gerou o valor | E+S | Converter contagens para unidade de engenharia com sensibilidade informada; rejeitar unidade fora da tabela | P0 |
| 3 | **Hierarquia de ativos/rotas/pontos** | Árvore planta > área > equipamento > ponto; rotas ordenadas | `workspace` (árvore ativo/ponto/unidade), `routes`, `route_store`, `route_review` | Sem entidade "ponto" com atributos (orientação, tipo de sensor); rota não aparece no diagnóstico (P3) | E+S | Criar rota de 3 pontos, persistir, comparar com histórico, reabrir sem perda | P0 |
| 4 | **Forma de onda** | Visualizar com zoom, cursores, unidade, filtros | `workspace` + `plot_navigation`, `waveform_filter_lab`, `iir_filter_lab` | Sem integração/derivação no tempo exposta na tela; filtros sem validação física | E+S | Zoom e cursor com valor/unidade de um seno conhecido; filtro passa-faixa contra resposta teórica | P0 |
| 5 | **Espectro FFT** | FFT com janela, unidade, amplitude pico/RMS, cursores, harmônicos | `spectrum_lab` (hann, hamming, flattop, retangular; PSD, ENBW), `workspace` | Janela agora rotulada (P1-4); limitação a ~1 bin do Nyquist documentada; sem seleção de pico/RMS na tela; sem média de espectros | E+S | Vetores: seno na grade e a meio bin, DC, Nyquist; Parseval; ENBW | P0 |
| 6 | **Tendência e alarmes** | Gráfico de tendência por métrica; limites de alerta/perigo; faixas | `history.trend` (NORMAL/ATENCAO/CRITICO por limite manual), `dashboard`, `scalar_history` | Sem limites por faixa espectral nem por ponto salvos no banco; sem alarme por variação | E+S | Série sintética que cruza o limite; estado esperado em cada ponto; relatório mostra o limite e sua origem | P0 |
| 7 | **Relatórios** | Relatório por ativo/rota com gráficos e estado | `technical_report` (HTML/JSON, recálculo e integridade), `report_workspace` | Sem PDF; sem logotipo/cliente; sem relatório de rota inteira | E+S | Gerar relatório de um ativo, recalcular e conferir métricas (tolerância 1e-9) | P0 |
| 8 | **Backup, restauração e manutenção do banco** | Backup/restore, compactação, verificação | `backup`, `migration*`, `migration_v2`, `audit`, `scalar_audit`, `diagnostics` | Esquema v2 ainda opt-in; sem rotina agendada; Windows não testado | E+S | Backup → restauração em destino novo → `integrity_check` e contagens iguais | P0 |
| 9 | **Bandas, harmônicos e bandas laterais** | Energia por banda; marcadores de harmônicos e bandas laterais | `band_analysis`, `spectral_metrics_lab`, `workspace` (marcadores, bandas laterais) | Frequências de falha dependem de dados de rolamento informados pelo usuário | E+S | Banda sobre tom sintético: energia = RMS² esperado; harmônicos de 1× marcados na posição | P1 |
| 10 | **Envelope / detecção de impactos** | Análise de envelope para falha de rolamento | `impact_envelope_lab`, `workspace` (envelope e espectro de impactos) | **Sem equivalência PeakVue** (declarado); sem banco de rolamentos | E+S | Trem de impulsos sintético: frequência de repetição recuperada no espectro de envelope | P1 |
| 11 | **Balanceamento** | Balanceamento em 1 e 2 planos por coeficientes de influência | `mechanical_fault_lab` (diagnóstico, **não** balanceamento) | **Inexistente.** Exige referência de fase/RPM sincronizada, que não temos | — | Caso sintético de 1 plano com coeficiente conhecido; **sem recomendação física de massa/ângulo** antes da validação | P1 |
| 12 | **Fase, RPM e referência angular** | Fase 1× com tacômetro; análise de ordens | Nenhuma | **Inexistente.** Sem referência sincronizada, não afirmar fase absoluta | — | Sinal sintético com pulso de referência: fase recuperada com tolerância declarada | P1 |
| 13 | **Análise de óleo** | Tendência de amostras de óleo | `oil_trend`, `oil_workspace` | Sem banco de limites por equipamento; sem integração com o histórico de vibração | E+S | CSV sintético de óleo → tendência e limites | P2 |
| 14 | **Estatística de sinal** | Valores globais, crista, curtose | `statistics_lab` | Não exibidos na área de análise | E+S | Curtose de gaussiana ≈ 3; fator de crista de seno = √2 | P1 |
| 15 | **Portal de suporte** | Canal de chamados | `portal/` (local, token com SHA-256, CSRF, CSP) | Só `127.0.0.1`; não expor à internet | E+S | Abrir chamado, consultar por protocolo+token, token errado recusado | P2 |
| 16 | **Leitura de formatos nativos (WFV, RBM, CHM, Jet)** | Interoperar com dados do software original | Laboratórios de investigação agregada (contagens e hashes) | **Bloqueada por procedência** para qualquer uso de binários, IL ou código descompilado; só documentação pública ou exportações autorizadas | E | Só com exportação autorizada: inventário e hash, sem valores | — |
| 17 | **Comandos ao equipamento CSI** | Configurar/recuperar rotas no coletor | Nenhuma (proibido sem autorização e documentação) | **Fora de escopo.** Nenhum comando, envio de rota, escrita ou firmware | — | — | — |

## Lacunas de maior impacto para o Natal
1. Linhas 2 e 6 — **calibração/unidade de engenharia** e **limites persistidos** (hoje manuais, fora do banco). Próximo trabalho: módulo `calibration.py` com fórmula pública (V·sensibilidade⁻¹), rotulado "não validado fisicamente".
2. Linha 1 — **importação neutra** já funciona; falta uma **demo sintética de CSI identificada** com o fluxo completo (import → quarentena → análise → relatório).
3. Linhas 11 e 12 — balanceamento e fase **não entram** no Natal; entram como cálculo de 1 plano sintético só depois da definição de referência angular.

## O que esta matriz NÃO afirma
- Que o MHM 5.50 faça exatamente o que a coluna "Referência" diz (é hipótese genérica).
- Equivalência numérica, de formato ou de comportamento com qualquer produto de terceiros.
- Qualquer validação física: toda evidência é estática ou sintética.

Atualizar esta matriz a cada checkpoint; cada linha que passar a ter fonte autorizada ganha o identificador da fonte, sem reproduzir conteúdo dela.
