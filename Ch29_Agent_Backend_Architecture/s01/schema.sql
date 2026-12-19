-- Halyard Ledger: the run store behind the agent API (Q1)
-- One row per run; its steps, messages and tool calls hang off it.
CREATE TABLE runs (
  id        TEXT PRIMARY KEY,          -- run_000123
  tenant    TEXT NOT NULL,             -- the customer account
  kind      TEXT NOT NULL,             -- 'invoice'
  status    TEXT NOT NULL,             -- queued|running|waiting|
                                       -- done|failed
  input     TEXT NOT NULL,             -- canonical JSON of the body
  version   INTEGER NOT NULL DEFAULT 1,-- +1 on every state change
  wait_for  TEXT,                      -- what a waiting run needs
  due       TEXT,                      -- when a waiting run expires
  created   REAL NOT NULL,
  updated   REAL NOT NULL
);
CREATE INDEX runs_status ON runs (status, updated);
CREATE TABLE steps (
  run_id    TEXT NOT NULL REFERENCES runs (id),
  n         INTEGER NOT NULL,          -- 1, 2, 3 ... in order
  action    TEXT NOT NULL,             -- extract|match_po|approve|
                                       -- pay|finish
  output    TEXT,                      -- JSON the next step reads
  finished  REAL NOT NULL,
  PRIMARY KEY (run_id, n)
);
CREATE TABLE messages (
  run_id    TEXT NOT NULL REFERENCES runs (id),
  seq       INTEGER NOT NULL,
  role      TEXT NOT NULL,             -- user|agent|tool|person
  content   TEXT NOT NULL,
  PRIMARY KEY (run_id, seq)
);
CREATE TABLE tool_calls (
  tool_key  TEXT PRIMARY KEY,          -- sent to the tool as its
                                       -- idempotency key
  run_id    TEXT NOT NULL REFERENCES runs (id),
  step_n    INTEGER NOT NULL,
  tool      TEXT NOT NULL,
  args      TEXT NOT NULL,
  status    TEXT NOT NULL,             -- started|ok|error
  result    TEXT
);
CREATE TABLE idem_keys (
  tenant    TEXT NOT NULL,
  key       TEXT NOT NULL,             -- Idempotency-Key header
  body_hash TEXT NOT NULL,
  run_id    TEXT NOT NULL,
  created   REAL NOT NULL,
  PRIMARY KEY (tenant, key)
);
