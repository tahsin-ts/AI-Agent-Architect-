-- Q4: where a run's position, history and outside effects live.
CREATE TABLE checkpoint (
  thread     TEXT    NOT NULL,
  step       INTEGER NOT NULL,
  graph      TEXT    NOT NULL,     -- name@version that wrote it
  next_node  TEXT    NOT NULL,
  status     TEXT    NOT NULL CHECK (status IN
             ('running', 'interrupted', 'done', 'failed')),
  state      TEXT    NOT NULL CHECK (json_valid(state)),
  written_at REAL    NOT NULL,     -- seconds, simulated clock
  PRIMARY KEY (thread, step)
);
CREATE TABLE node_run (            -- one row per node execution
  thread     TEXT NOT NULL,
  node       TEXT NOT NULL,
  started_at REAL NOT NULL,
  outcome    TEXT NOT NULL CHECK (outcome IN
             ('ok', 'paused', 'crashed'))
);
CREATE INDEX node_run_by_thread ON node_run (thread, node);
CREATE TABLE erp_po (              -- nightly export from the ERP
  po         TEXT PRIMARY KEY,
  request    TEXT NOT NULL,        -- run id, written in the memo
  vendor     TEXT NOT NULL,
  item       TEXT NOT NULL,
  qty        INTEGER NOT NULL CHECK (qty > 0),
  amount     INTEGER NOT NULL,     -- dollars
  created_at REAL NOT NULL
);
