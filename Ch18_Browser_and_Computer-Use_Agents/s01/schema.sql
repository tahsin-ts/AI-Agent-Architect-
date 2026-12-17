-- Q3: one row per job and design in the simulated week.
CREATE TABLE runs (
  job      INTEGER NOT NULL,
  portal   INTEGER NOT NULL,            -- 1..40
  shape    TEXT    NOT NULL,            -- page version or shape
  design   TEXT    NOT NULL,            -- today, healing, ...
  status   TEXT    NOT NULL,            -- what the agent said
  outcome  TEXT    NOT NULL,            -- what the portal shows
  reason   TEXT,                        -- why it stopped
  seconds  REAL    NOT NULL,
  PRIMARY KEY (job, design)
);
CREATE INDEX runs_outcome ON runs (design, outcome);
