-- Q4: one row per gateway call. No prompt or answer text is stored.
CREATE TABLE gateway_calls (
  id         INTEGER PRIMARY KEY,
  ts         REAL    NOT NULL,      -- seconds from start of the hour
  feature    TEXT    NOT NULL,
  tenant     TEXT    NOT NULL,
  outcome    TEXT    NOT NULL
             CHECK (outcome IN ('ok','error','quota','queued')),
  provider   TEXT,                  -- NULL when no provider answered
  model      TEXT,
  tries      INTEGER NOT NULL,
  tokens_in  INTEGER NOT NULL DEFAULT 0,
  tokens_out INTEGER NOT NULL DEFAULT 0,
  cost_usd   REAL    NOT NULL DEFAULT 0,
  latency_s  REAL    NOT NULL
);
CREATE INDEX calls_by_time    ON gateway_calls (ts);
CREATE INDEX calls_by_feature ON gateway_calls (feature, outcome);
CREATE INDEX calls_by_tenant  ON gateway_calls (tenant, ts);
