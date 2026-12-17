-- Q4. Metadata, permissions, revisions and every answer given.
CREATE TABLE tenants  (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE documents (
  id TEXT PRIMARY KEY, model TEXT NOT NULL,
  owner TEXT REFERENCES tenants(id)     -- NULL: public manual
);
CREATE TABLE revisions (
  doc TEXT NOT NULL REFERENCES documents(id),
  rev TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN
        ('staging','active','retired')),
  pages INTEGER NOT NULL, loaded_at TEXT NOT NULL,
  PRIMARY KEY (doc, rev)
);
-- at most one active revision per document
CREATE UNIQUE INDEX one_active ON revisions(doc)
  WHERE state = 'active';
CREATE TABLE chunks (
  id TEXT PRIMARY KEY, doc TEXT NOT NULL, rev TEXT NOT NULL,
  elem TEXT NOT NULL,                  -- p14-e0-r1, same in every rev
  page INTEGER NOT NULL, modality TEXT NOT NULL,
  source TEXT NOT NULL, text TEXT NOT NULL,
  FOREIGN KEY (doc, rev) REFERENCES revisions(doc, rev)
);
CREATE INDEX chunks_doc ON chunks(doc, rev);
CREATE TABLE doc_access (            -- private documents only
  doc TEXT REFERENCES documents(id),
  tenant TEXT REFERENCES tenants(id), PRIMARY KEY (doc, tenant)
);
CREATE TABLE questions (
  id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, unit TEXT,
  channel TEXT NOT NULL, text TEXT NOT NULL, asked_at TEXT NOT NULL
);
CREATE TABLE retrievals (            -- what the model was shown
  question INTEGER REFERENCES questions(id),
  rank INTEGER NOT NULL,
  chunk TEXT NOT NULL REFERENCES chunks(id),
  PRIMARY KEY (question, rank)
);
CREATE TABLE answers (
  question INTEGER PRIMARY KEY REFERENCES questions(id),
  status TEXT NOT NULL CHECK (status IN
         ('answered','refused','ask','failed')),
  answer TEXT, cite TEXT, reason TEXT,
  model TEXT NOT NULL, prompt_version TEXT NOT NULL,
  latency_ms REAL NOT NULL
);
