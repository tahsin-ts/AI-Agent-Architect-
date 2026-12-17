-- The audit record: one row per question, one per attempt.
CREATE TABLE IF NOT EXISTS questions(
  id           INTEGER PRIMARY KEY,
  asked_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  user_id      TEXT NOT NULL,
  scope        TEXT NOT NULL,                  -- region, or ALL
  question     TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN
                 ('answered', 'withheld', 'refused', 'error')),
  badge        TEXT CHECK (badge IN
                 ('reconciled', 'checked', 'unverified')),
  attempts     INTEGER NOT NULL CHECK (attempts BETWEEN 0 AND 3),
  model_calls  INTEGER NOT NULL,
  cache_hit    INTEGER NOT NULL CHECK (cache_hit IN (0, 1)),
  data_version TEXT,
  final_sql    TEXT,
  CHECK (status = 'answered' OR badge IS NULL));
CREATE TABLE IF NOT EXISTS attempts(
  question_id INTEGER NOT NULL REFERENCES questions(id),
  n           INTEGER NOT NULL CHECK (n BETWEEN 1 AND 3),
  sql         TEXT NOT NULL,
  problems    TEXT NOT NULL,                   -- '' when it passed
  PRIMARY KEY (question_id, n));
CREATE INDEX IF NOT EXISTS q_user ON questions(user_id, asked_at);
