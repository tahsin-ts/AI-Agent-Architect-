-- Q4. Notes, the label each got, and what the teams did.
CREATE TABLE carriers (
  id     TEXT PRIMARY KEY,          -- C01 .. C41
  name   TEXT NOT NULL,
  since  TEXT NOT NULL              -- date the carrier joined
);
CREATE TABLE notes (
  id          TEXT PRIMARY KEY,     -- the carrier's note id
  carrier_id  TEXT NOT NULL REFERENCES carriers(id),
  received    TEXT NOT NULL,        -- ISO date and time
  text        TEXT NOT NULL
);
CREATE TABLE labels (               -- one row per note and model
  note_id    TEXT NOT NULL REFERENCES notes(id),
  model_ver  TEXT NOT NULL,         -- nb build + prompt version
  label      TEXT NOT NULL CHECK (label IN ('DAMAGED',
               'ADDRESS','CUSTOMS','WEATHER','REFUSED','OTHER')),
  route      TEXT NOT NULL          -- who was asked to decide
               CHECK (route IN ('nb', 'llm', 'review')),
  source     TEXT NOT NULL          -- who actually decided
               CHECK (source IN ('nb', 'llm', 'nb_fallback')),
  confidence REAL,
  cost_usd   REAL NOT NULL DEFAULT 0,
  PRIMARY KEY (note_id, model_ver)
);
CREATE TABLE actions (              -- the team's final label
  note_id  TEXT PRIMARY KEY REFERENCES notes(id),
  team     TEXT NOT NULL,
  final    TEXT NOT NULL,
  at       TEXT NOT NULL
);
CREATE INDEX notes_by_carrier ON notes(carrier_id, received);
CREATE INDEX labels_by_note ON labels(note_id);
