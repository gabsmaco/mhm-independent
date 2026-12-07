# Banco de dados — dicionário e guia do DBA

- **Motor:** SQLite 3, um arquivo por instalação. O padrão da interface é `~/mhm.sqlite`; o usuário pode escolher outro.
- **Criação:** as tabelas são criadas sob demanda (`CREATE TABLE IF NOT EXISTS`) na primeira importação de cada tipo. Não existe script de criação único (ver P1-2 na auditoria).
- **Codificação:** textos em UTF-8. Formas de onda guardadas como os **bytes originais do CSV** (BLOB).
- **Portal:** usa um banco **separado** (`tickets.sqlite`), descrito no fim deste documento.

## 1. Tabelas do banco principal

### `measurements`: forma de onda (uma linha por medição)
Criada por `mhm.ingest`.
| Coluna | Tipo | Conteúdo |
|---|---|---|
| `id` | INTEGER PK | Identificador |
| `asset` | TEXT | Equipamento, texto livre (sem normalização: `"A"` e `"A "` são diferentes) |
| `point` | TEXT | Ponto de medição (ex.: H, V, A) |
| `timestamp` | TEXT | Data e hora ISO-8601 **com fuso, como digitada**. Não é convertida para UTC (P1-1) |
| `fs` | REAL | Taxa de amostragem em Hz (> 0) |
| `unit` | TEXT | Unidade declarada (ex.: `mm/s`), texto livre |
| `synthetic` | INTEGER | 1 = sintético; 0 = origem declarada real (não verificada) |
| `sha256` | TEXT | SHA-256 dos bytes do CSV original |
| `waveform` | BLOB | Bytes do CSV original (`value` + uma amostra por linha) |
| `metrics` | TEXT (JSON) | `rms`, `rms_ac`, `peak_to_peak`, `dominant_hz`, `dominant_peak`, `resolution_hz` |

- **Restrição:** `UNIQUE(asset,point,timestamp,fs,unit,synthetic,sha256)`. Reimportar o mesmo arquivo com os mesmos metadados **não duplica**.
- **Índice extra:** `mhm_measurements_history_v1(asset,point,timestamp)`, só depois de rodar `migration.py`.

### `import_audit`: um evento por tentativa de importação de forma de onda
| Coluna | Tipo | Conteúdo |
|---|---|---|
| `event_id` | INTEGER PK | |
| `measurement_id` | INTEGER NOT NULL | → `measurements.id`. **A chave estrangeira não é aplicada** (P2-1) |
| `imported_at` | TEXT | UTC, gerado pelo SQLite |
| `source_name` | TEXT | Nome do arquivo de origem, sem caminho |
| `sha256` | TEXT | Hash na importação |
| `byte_count` | INTEGER | Tamanho em bytes |
| `synthetic` | INTEGER | Origem na importação |

Bancos antigos podem não ter esta tabela: as medições aparecem como `legacy_untracked`.

### `scalar_history`: valores globais importados (sem forma de onda)
Criada por `scalar_history.ingest_scalars`.
| Coluna | Tipo | Conteúdo |
|---|---|---|
| `asset`, `point`, `unit` | TEXT | Como em `measurements` |
| `timestamp` | TEXT | **Já em UTC** (normalizado na importação) |
| `metric` | TEXT | `rms`, `peak`, `peak_to_peak` ou `overall_unspecified` |
| `value` | REAL | ≥ 0 e finito |
| `synthetic` | INTEGER | 0 ou 1 |
| `sha256` | TEXT | Hash do arquivo CSV de origem |
| `source_line` | INTEGER | Linha no arquivo de origem (o cabeçalho é a linha 1) |
| `source_name` | TEXT | Nome do arquivo |

- Restrição: `UNIQUE(sha256,source_line)`. Reimportar o mesmo arquivo não duplica.
- Não tem PK explícita (usa o `rowid`).
- Índice extra: `mhm_scalar_history_v1(synthetic,asset,point,unit,metric,timestamp)`, só depois de `scalar_migration.py`.

### `scalar_audit`
| Coluna | Tipo | Conteúdo |
|---|---|---|
| `sha256`, `source_line` | PK composta | Mesma chave de `scalar_history` |
| `fingerprint` | TEXT | SHA-256 do JSON da linha (`scalar_audit.fingerprint`) |

### `neutral_routes`: rotas de coleta planejadas
| Coluna | Tipo | Conteúdo |
|---|---|---|
| `id` | INTEGER PK | |
| `name` | TEXT | Nome dado pelo operador |
| `sha256` | TEXT | Hash do CSV da rota |
| `payload` | TEXT (JSON) | Rota validada (sequência, ponto, unidade, taxa, amostras) |

Restrição: `UNIQUE(name,sha256)`.

### Versão do esquema: `PRAGMA user_version`
| Valor | Significado hoje |
|---|---|
| 0 | Banco criado pelo aplicativo, sem migração |
| 1 | **Ambíguo:** migrado por `migration.py` (índice de forma de onda) **ou** por `scalar_migration.py` (índice escalar). Ver P1-2 |
| outro | Desconhecido. As migrações recusam |

## 2. Como o aplicativo usa o banco
- **Escrita:** `with closing(sqlite3.connect(db)) as c, c:`. Cada importação é **uma transação**: se qualquer linha falhar, nada é gravado.
- **Leitura:** URI `mode=ro`, e nos relatórios `query_only=ON` + `BEGIN` (snapshot consistente).
- **Não usa** WAL, `foreign_keys`, `busy_timeout` explícito (o padrão do Python é 5 s) nem `VACUUM` automático.
- **Concorrência:** pensado para **um usuário por arquivo**. Se outro processo segura a escrita, a leitura espera até 5 s e depois falha com `database is locked`.

## 3. Consultas de suporte (somente leitura)

Abra **sempre uma cópia** do banco (ver `docs/SUPORTE_RUNBOOK.md` §3.1) com `sqlite3 copia.sqlite`. Se a ferramenta `sqlite3` não estiver disponível, use `python -c "import sqlite3; …"`.

```sql
-- Versão do esquema e tabelas presentes
PRAGMA user_version;
SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;

-- Integridade física (pode demorar em bancos grandes)
PRAGMA quick_check;            -- rápido
PRAGMA integrity_check;        -- completo

-- Volume por equipamento, ponto e origem
SELECT asset, point, unit, synthetic, COUNT(*) AS medicoes,
       MIN(timestamp) AS primeira, MAX(timestamp) AS ultima
FROM measurements GROUP BY asset, point, unit, synthetic ORDER BY asset, point;

-- Tamanho ocupado pelas formas de onda (MB)
SELECT ROUND(SUM(length(waveform))/1048576.0, 2) AS mb_formas_onda FROM measurements;

-- Possíveis duplicatas do mesmo arquivo em instantes iguais escritos de forma diferente (P1-1)
SELECT asset, point, sha256, COUNT(*) AS n, GROUP_CONCAT(timestamp, ' | ') AS horarios
FROM measurements GROUP BY asset, point, sha256 HAVING COUNT(*) > 1;

-- Nomes de equipamento com espaços sobrando (P2-2)
SELECT DISTINCT asset FROM measurements WHERE asset <> TRIM(asset);

-- Medições sem evento de auditoria (legado)
SELECT m.id, m.asset, m.point, m.timestamp FROM measurements m
LEFT JOIN import_audit a ON a.measurement_id = m.id WHERE a.event_id IS NULL;

-- Eventos de auditoria órfãos (não deveria existir)
SELECT a.* FROM import_audit a LEFT JOIN measurements m ON m.id = a.measurement_id WHERE m.id IS NULL;

-- Métricas de uma medição
SELECT id, asset, point, timestamp, json_extract(metrics,'$.rms') AS rms,
       json_extract(metrics,'$.dominant_hz') AS hz_dominante
FROM measurements WHERE id = 1;

-- Escalares por série
SELECT asset, point, unit, metric, synthetic, COUNT(*) FROM scalar_history
GROUP BY asset, point, unit, metric, synthetic;

-- Plano de consulta (índices)
EXPLAIN QUERY PLAN SELECT id FROM measurements WHERE synthetic=1 AND asset='DEMO';
```

**Nunca** rode `UPDATE`, `DELETE`, `VACUUM` ou `ALTER` no banco do cliente. Toda correção passa por:
1. backup;
2. script revisado em PR;
3. execução numa **cópia**;
4. auditoria da cópia;
5. troca manual pelo cliente, com o original preservado.

## 4. Manutenção
| Tarefa | Ferramenta | Observação |
|---|---|---|
| Backup | `python backup.py banco.sqlite copia.sqlite` ou o botão **Criar backup** | O destino precisa ser novo e num volume com hard link (NTFS/ext4). **Não funciona em FAT/exFAT.** Falha em banco só com escalares (P1-3) |
| Verificar integridade de conteúdo | `python audit.py banco.sqlite` ou o botão **Verificar auditoria** | Código de saída 1 = algum registro diferente de `ok` |
| Diagnóstico para o suporte | `python diagnostics.py banco.sqlite diag.zip` | Sem dados nem caminhos |
| Migrar forma de onda | `python migration.py antigo.sqlite novo.sqlite` | Gera cópia; o original fica intacto |
| Migrar escalares | `python -m scalar_migration antigo.sqlite novo.sqlite` | Só para banco **sem** `measurements` |
| Compactar | — | Não implementado. Se precisar, `VACUUM INTO 'novo.sqlite'` numa cópia |

### Interpretação da auditoria
| Estado | Significado | Ação |
|---|---|---|
| `ok` | Bytes e eventos conferem | Nenhuma |
| `legacy_untracked` | Medição anterior à auditoria (sem evento) | Normal em banco antigo. Não "corrigir" criando evento |
| `mismatch` | O hash dos bytes difere do registrado | **Incidente.** Preservar o banco, não reimportar por cima e escalar (Runbook §5) |
| `orphan` | Evento de auditoria sem medição | Indica remoção manual ou corrupção. Escalar |

## 5. Banco do portal (`tickets.sqlite`)
- `tickets`:
  - Colunas: `protocol` PK, `token_hash` UNIQUE, `name`, `version`, `category`, `description`, `priority`, `status`, `created_at`.
  - `CHECK` de tamanho e de valores. Categorias: instalacao, importacao, equipamento, outro. Status: aberto, atendimento, resolvido.
- `ticket_replies`:
  - Colunas: `id`, `protocol`, `previous_status`, `status`, `message`, `created_at`.
  - Criada na primeira resposta.
- **O token nunca é recuperável** (só o hash fica guardado).
- O banco contém nome e texto pessoal sem criptografia. Proteja as permissões do arquivo e os backups (LGPD).
