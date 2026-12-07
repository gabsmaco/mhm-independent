# C79 — relatório de vibração
Base C78 íntegra. Próxima revisão periódica C81; C79 é implementação.
- `technical_report.py`: CLI e API local HTML/JSON, uma série por equipamento/ponto/unidade/origem.
- Transação SQLite somente leitura; compara hash da onda, auditoria de importação e métricas recalculadas pelo motor estável. Legado sem auditoria recebe `legacy_untracked`. Sem assinatura digital, prova de origem ou calibração. Metadados físicos declarados não são autenticados.
- Limites manuais de RMS total; sem limites, não classifica. HTML escapa entradas e não usa JS/rede. Arquivo de saída exclusivo, sem sobrescrita. Teto de 1000 medições e 32 MiB por onda; processamento síncrono.
- Demonstração sintética, sem banco ou dados de cliente distribuídos. Não lê RPT, não reproduz fórmulas Crystal Reports. Sem PDF nativo (HTML pode ser impresso localmente). C80: integrar seleção e exportação na central. Windows, CSI físico e equivalência com original pendentes.
