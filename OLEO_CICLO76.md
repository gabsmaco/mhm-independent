# Ciclo 76 — análise independente de tendências de óleo

A revisão C75 identificou exportações distintas de óleo na DAF42. Isso apenas direciona a prioridade; não demonstra que o formato ou cálculos originais foram decodificados. C76 acrescenta um fluxo neutro independente, somente leitura, sem alteração no SQLite, sem dados de clientes e sem dependências adicionais. O CSV tem cabeçalho `asset,point,timestamp,analyte,unit,value,synthetic`. O leitor valida datas com fuso, números finitos não negativos, origem explícita, duplicatas no mesmo grupo e tamanho máximo. Separa séries por ativo, ponto, analito, unidade e origem; calcula contagem, extremos, diferença entre primeira e última amostras e taxa média por dia; limites opcionais são fornecidos pelo operador por par analito/unidade, não são limites de fabricante ou diagnóstico. Nenhuma conversão implícita de unidades.

Exemplo inteiramente sintético:

```
python oil_trend.py oleo_sintetico.csv --origin synthetic --limit Fe ppm 0 30
```

O ferro muda de 10 a 35 ppm em 20 dias (+1,25 ppm/dia), ultrapassando o limite ilustrativo fornecido de 30 ppm; viscosidade não possui limite. O comando emite JSON local e não modifica a fonte. Para CSV autorizado de origem declarada real, usar `--origin declared-real`; o marcador é declaração do operador, não comprovação de origem. Limites não devem ser aplicados indistintamente a ativos com requisitos diferentes: selecione dados apropriados antes da análise. Não há importação nativa OilView, correlação automática de falhas, interface gráfica ou homologação. Próximo ciclo C77: integrar à central com visualização e controle de contexto, sem alterar o motor. Próxima revisão de fontes C78. Não houve reabertura de arquivos originais neste ciclo entre revisões. Windows, CSI físico e equivalência com original pendentes.
