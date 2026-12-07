PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS tickets (
 protocol TEXT PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 100),
 version TEXT NOT NULL CHECK(length(version) BETWEEN 1 AND 40),
 category TEXT NOT NULL CHECK(category IN ('instalacao','importacao','equipamento','outro')),
 description TEXT NOT NULL CHECK(length(description) BETWEEN 1 AND 4000),
 priority TEXT NOT NULL CHECK(priority IN ('normal','urgente')),
 status TEXT NOT NULL DEFAULT 'aberto' CHECK(status IN ('aberto','atendimento','resolvido')),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
