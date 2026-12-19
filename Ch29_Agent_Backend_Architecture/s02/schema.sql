-- The run queue: one row per agent job, the tenants it belongs to,
-- and the callbacks still owed to customers.
CREATE TABLE jobs (
  id          INTEGER PRIMARY KEY,
  tenant      TEXT    NOT NULL,
  lane        INTEGER NOT NULL,            -- 0 interactive, 1 batch
  status      TEXT    NOT NULL DEFAULT 'ready',
                                 -- ready | leased | done | dead
  provider    TEXT    NOT NULL,            -- model for the next step
  step        INTEGER NOT NULL DEFAULT 0,  -- steps already saved
  owner       TEXT,                        -- worker holding it
  lease_until INTEGER,                     -- ms; then it is free
  fence       INTEGER NOT NULL DEFAULT 0,  -- +1 on every claim
  attempts    INTEGER NOT NULL DEFAULT 0,
  run_at      INTEGER NOT NULL,            -- not before this time
  reason      TEXT,                        -- why it is dead
  created     INTEGER NOT NULL
);
CREATE INDEX jobs_next  ON jobs (tenant, lane, status, run_at, id);
CREATE INDEX jobs_lease ON jobs (status, lease_until);
CREATE TABLE tenants (
  id         TEXT PRIMARY KEY,
  inflight   INTEGER NOT NULL DEFAULT 0,   -- jobs leased right now
  last_claim INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE outbox (
  id        INTEGER PRIMARY KEY,
  job       INTEGER NOT NULL,
  tenant    TEXT    NOT NULL,
  tries     INTEGER NOT NULL DEFAULT 0,
  next_at   INTEGER NOT NULL,
  delivered INTEGER                         -- ms, or NULL if owed
);
CREATE INDEX outbox_due ON outbox (delivered, next_at);
