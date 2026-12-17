-- Q4: stream state that any pod can read. One row per stream, one
-- row per event. Text is the model's answer, kept 1 hour for resume.
CREATE TABLE streams (
  stream_id      TEXT PRIMARY KEY,
  user_id        TEXT NOT NULL,
  pod            TEXT NOT NULL,          -- pod running the model
  status         TEXT NOT NULL DEFAULT 'running'
                 CHECK (status IN ('running','done','failed',
                                   'cancelled')),
  started_at     REAL NOT NULL,          -- epoch seconds
  first_token_at REAL,
  last_read_at   REAL,                   -- any reader, any pod
  finished_at    REAL,
  tokens         INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE stream_events (
  stream_id TEXT    NOT NULL REFERENCES streams (stream_id),
  seq       INTEGER NOT NULL,            -- token offset = SSE id
  kind      TEXT    NOT NULL,            -- token, done, error
  data      TEXT    NOT NULL,
  PRIMARY KEY (stream_id, seq)
);
CREATE INDEX streams_by_status ON streams (status, last_read_at);
