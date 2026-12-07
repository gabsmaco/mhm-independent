# Esquema v2 — proposta e implementação opt-in (P1-1 e P1-2)

**Status:** implementado como ferramenta opt-in, **não aplicado a nenhum banco existente**. Aguarda CHATGPT-REVIEW e decisão do titular antes de virar o caminho recomendado.

## O que muda
| Item | v1 (hoje) | v2 |
|---|---|---|
| `measurements.timestamp` | texto como digitado (`12:00-03:00`, `15:00Z` contam como instantes diferentes) | **UTC ISO** (`...+00:00`) |
| `measurements.timestamp_original` | não existe | texto como digitado (auditoria) |
| `PRAGMA user_version` | 1 com dois significados (forma de onda **e** escalar) | **2 = banco inteiro** |
| Índices | `mhm_measurements_history_v1` / `mhm_scalar_history_v1` (separados, nunca juntos) | `mhm_measurements_history_v2` e `mhm_scalar_history_v2`, criados conforme as tabelas presentes |

Não muda: `id`, forma de onda (bytes), `metrics`, `sha256`, `import_audit`, `scalar_audit`. Escalares já são UTC.

## Como usar
```
python migration_v2.py banco.sqlite --plan                  # relatório somente leitura; exit 2 se houver bloqueio
python migration_v2.py banco.sqlite banco_v2.sqlite         # cria cópia migrada; nunca altera a origem
```
- A origem é copiada com `backup.snapshot` (consistente, recusa SQLite que não seja do MHM) e a migração roda na cópia.
- **Colisões:** se dois registros viram o mesmo instante UTC (mesmo ativo, ponto, taxa, unidade, origem e `sha256`), o relatório lista os `id`s e os textos originais e **nada é publicado**. Nenhuma linha é removida. O titular decide caso a caso.
- **Timestamp inválido** também bloqueia e é listado.
- **Órfãos** de `import_audit` são apenas contados no relatório; não bloqueiam nem são apagados.
- Antes de publicar: `integrity_check`, resumo SHA-256 do conteúdo (ids, bytes da forma de onda, métricas, auditoria de importação) idêntico antes e depois, e status da auditoria escalar idêntico.
- Publicação sem sobrescrita (`os.link`, como o backup). Banco já em v2 ou com versão desconhecida é recusado.

## Reversão
A origem não é tocada: **voltar é continuar usando o arquivo original**. Para guardar a cópia v2: `backup.snapshot` + restauração em destino novo (testado).

## Novas importações
Em banco **v2** (coluna `timestamp_original` presente), `mhm.ingest` grava UTC e o original, e instantes iguais deduplicam. Em banco v1 o comportamento é o antigo, para não alterar bancos existentes sem migração.

## Limites e decisões em aberto
- `migration.py` e `scalar_migration.py` (v1) continuam disponíveis e inalterados; migrar um banco v1 para v2 é um passo separado.
- A GUI ainda cria bancos v1. Decisão pendente: criar bancos novos já em v2 (revisão necessária, afeta o `technical_report`).
- Evidência: **sintética** (`test_migration_v2.py`, 11 casos). Nenhum banco real foi migrado.
