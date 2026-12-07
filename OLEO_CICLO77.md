# Integração de óleo — C77
- Base C76, 553 testes e 95 subtestes reexecutados em Linux/Xvfb.
- Ferramenta `OilWorkspace` acessível no catálogo/menu da central; smoke de distribuição inclui a ferramenta.
- CSV neutro, origem declarada pelo arquivo, histórico e limites manuais por série (incluindo unidade e origem), gráfico cronológico e tabela limitada às últimas 1000 amostras. Limites descartados ao abrir arquivo; não são persistidos. Erro ao carregar limpa a visualização.
- Sem validação de critérios industriais, importação nativa OilView, comparação com o original, homologação Windows ou CSI físico. Não foram reabertos dados de clientes neste ciclo.
- Última revisão de fontes C75; próxima C78. Contagem: revisão, implementação C76, integração C77.
