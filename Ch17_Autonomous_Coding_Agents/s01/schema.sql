-- One row per Fixer run, one row per blocked patch.
CREATE TABLE run (
  run_id   INTEGER,           -- the task in the week
  design   TEXT,              -- today, guarded, production
  task     TEXT,
  kind     TEXT,              -- plain bug, flaky test, ...
  claim    TEXT,              -- GREEN, SOLVED, STOPPED...
  hidden   INTEGER,           -- 1 if the hidden test passes
  calls    INTEGER,           -- model calls
  secs     REAL,              -- sandbox wall time
  prs      INTEGER,           -- pull requests opened
  PRIMARY KEY (run_id, design));
CREATE TABLE block (
  run_id INTEGER, design TEXT, reason TEXT);
