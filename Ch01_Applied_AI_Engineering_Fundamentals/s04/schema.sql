-- Q4. Every eval run is kept, field by field, so a gate can
-- compare two runs and a person can see what changed.
CREATE TABLE docs (
  doc_id  TEXT PRIMARY KEY,
  slice   TEXT NOT NULL CHECK (slice IN ('clean','scanned',
          'eu_format','multi_page','credit_note'))
);
CREATE TABLE gold (
  doc_id  TEXT NOT NULL REFERENCES docs(doc_id),
  field   TEXT NOT NULL,
  value   TEXT NOT NULL,            -- normalised, as scored
  PRIMARY KEY (doc_id, field)
);
CREATE TABLE runs (
  run_id     INTEGER PRIMARY KEY,
  model      TEXT NOT NULL,
  prompt_ver TEXT NOT NULL,
  at         TEXT NOT NULL
);
CREATE TABLE results (
  run_id    INTEGER NOT NULL REFERENCES runs(run_id),
  doc_id    TEXT NOT NULL REFERENCES docs(doc_id),
  field     TEXT NOT NULL,
  predicted TEXT,                   -- normalised; NULL = unreadable
  PRIMARY KEY (run_id, doc_id, field)
);
