-- Q4: the adapter registry. Which adapter each tenant serves, the
-- base it was trained on, and a history so rollback is one query.
CREATE TABLE bases (
  base_hash  TEXT PRIMARY KEY,
  name       TEXT NOT NULL,
  current    INTEGER NOT NULL DEFAULT 0  -- 1 = main fleet runs it
);
CREATE TABLE adapters (
  adapter_id INTEGER PRIMARY KEY,
  tenant     TEXT NOT NULL,
  base_hash  TEXT NOT NULL REFERENCES bases,
  rank       INTEGER NOT NULL CHECK (rank IN (4, 8, 16, 32, 64)),
  sha256     TEXT NOT NULL UNIQUE,         -- the file's checksum
  size_mb    REAL NOT NULL,
  eval_score REAL,                         -- tenant's style eval
  created    TEXT NOT NULL
);
CREATE TABLE aliases (                     -- what is live now
  tenant     TEXT NOT NULL,
  alias      TEXT NOT NULL CHECK (alias IN ('prod', 'canary')),
  adapter_id INTEGER NOT NULL REFERENCES adapters,
  PRIMARY KEY (tenant, alias)
);
CREATE TABLE alias_log (                   -- every change, kept
  tenant     TEXT NOT NULL,
  alias      TEXT NOT NULL,
  adapter_id INTEGER NOT NULL,
  at         TEXT NOT NULL,
  actor      TEXT NOT NULL
);
CREATE TRIGGER same_tenant BEFORE INSERT ON aliases
WHEN (SELECT tenant FROM adapters
      WHERE adapter_id = NEW.adapter_id) IS NOT NEW.tenant
BEGIN SELECT RAISE(ABORT, 'adapter belongs to another tenant');
END;
CREATE TRIGGER same_tenant_upd BEFORE UPDATE ON aliases
WHEN (SELECT tenant FROM adapters
      WHERE adapter_id = NEW.adapter_id) IS NOT NEW.tenant
BEGIN SELECT RAISE(ABORT, 'adapter belongs to another tenant');
END;
