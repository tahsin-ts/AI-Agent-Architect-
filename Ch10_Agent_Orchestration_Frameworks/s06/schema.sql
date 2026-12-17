-- Q4: what a release needs to know about runs already in flight.
CREATE TABLE checkpoint (          -- same table as Scenario 04
  thread     TEXT    NOT NULL,
  step       INTEGER NOT NULL,
  graph      TEXT    NOT NULL,     -- name@version that wrote it
  next_node  TEXT    NOT NULL,
  status     TEXT    NOT NULL CHECK (status IN
             ('running', 'interrupted', 'done', 'failed', 'held')),
  state      TEXT    NOT NULL CHECK (json_valid(state)),
  written_at REAL    NOT NULL,
  PRIMARY KEY (thread, step)
);
CREATE TABLE graph_version (       -- one row per deployed version
  graph      TEXT PRIMARY KEY,     -- purchase_order@2
  nodes      TEXT NOT NULL CHECK (json_valid(nodes)),
  deployed_at REAL
);
CREATE TABLE resume_error (
  thread     TEXT NOT NULL,
  graph      TEXT NOT NULL,        -- version the worker ran
  node       TEXT NOT NULL,
  error      TEXT NOT NULL,
  at         REAL NOT NULL
);
CREATE TABLE migration_audit (     -- one row per migrated thread
  thread     TEXT NOT NULL,
  batch      INTEGER NOT NULL,
  src        TEXT NOT NULL,
  dst        TEXT NOT NULL,
  from_node  TEXT NOT NULL,
  to_node    TEXT NOT NULL,
  before     TEXT NOT NULL CHECK (json_valid(before)),
  after      TEXT NOT NULL CHECK (json_valid(after)),
  at         REAL NOT NULL
);
