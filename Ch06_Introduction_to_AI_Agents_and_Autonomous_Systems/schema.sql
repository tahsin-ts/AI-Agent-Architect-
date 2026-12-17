-- Q4. Persistence for Juno: users, sessions, messages, agent runs,
-- tool calls, and the model and prompt behind every run.
PRAGMA foreign_keys = ON;

CREATE TABLE users (
  user_id     INTEGER PRIMARY KEY,
  email       TEXT NOT NULL UNIQUE,
  timezone    TEXT NOT NULL DEFAULT 'UTC',
  created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE sessions (
  session_id  INTEGER PRIMARY KEY,
  user_id     INTEGER NOT NULL REFERENCES users(user_id),
  channel     TEXT NOT NULL CHECK (channel IN ('app','web','api')),
  started_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE models (
  model_id    INTEGER PRIMARY KEY,
  provider    TEXT NOT NULL,
  name        TEXT NOT NULL,
  usd_in_mtok REAL NOT NULL,           -- price per 1M input tokens
  usd_out_mtok REAL NOT NULL,
  UNIQUE (provider, name)
);
CREATE TABLE prompts (
  prompt_id   INTEGER PRIMARY KEY,
  name        TEXT NOT NULL,
  version     TEXT NOT NULL,
  sha1        TEXT NOT NULL,           -- hash of the template text
  UNIQUE (name, version)
);
CREATE TABLE messages (
  message_id  INTEGER PRIMARY KEY,
  session_id  INTEGER NOT NULL REFERENCES sessions(session_id),
  seq         INTEGER NOT NULL,
  role        TEXT NOT NULL CHECK (role IN ('user','assistant')),
  content     TEXT NOT NULL,
  tokens      INTEGER NOT NULL CHECK (tokens > 0),
  UNIQUE (session_id, seq)
);
CREATE TABLE agent_runs (
  run_id      INTEGER PRIMARY KEY,
  session_id  INTEGER NOT NULL REFERENCES sessions(session_id),
  request_id  INTEGER NOT NULL REFERENCES messages(message_id),
  reply_id    INTEGER REFERENCES messages(message_id),
  model_id    INTEGER NOT NULL REFERENCES models(model_id),
  prompt_id   INTEGER NOT NULL REFERENCES prompts(prompt_id),
  status      TEXT NOT NULL
              CHECK (status IN ('done','budget','llm_error')),
  steps       INTEGER NOT NULL,
  api_calls   INTEGER NOT NULL,        -- includes retries
  tokens_in   INTEGER NOT NULL,
  tokens_out  INTEGER NOT NULL,
  latency_s   REAL NOT NULL
);
CREATE TABLE tool_calls (
  call_id     INTEGER PRIMARY KEY,
  run_id      INTEGER NOT NULL REFERENCES agent_runs(run_id),
  step        INTEGER NOT NULL,
  tool        TEXT NOT NULL,
  args_json   TEXT,
  ok          INTEGER NOT NULL CHECK (ok IN (0,1)),
  error       TEXT,
  result_json TEXT,
  UNIQUE (run_id, step)
);
CREATE INDEX ix_runs_session ON agent_runs(session_id);
CREATE INDEX ix_runs_status  ON agent_runs(status, prompt_id);
CREATE INDEX ix_calls_tool   ON tool_calls(tool, ok);
