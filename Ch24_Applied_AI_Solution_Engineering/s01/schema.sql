-- Twelve weeks of customer email, as the help desk keeps it.
CREATE TABLE emails (
  id          INTEGER PRIMARY KEY,
  week        INTEGER NOT NULL,
  body        TEXT NOT NULL,
  intent      TEXT NOT NULL,   -- adjudicated label (two people agreed)
  code        TEXT NOT NULL,   -- disposition code the agent picked
  handle_min  INTEGER NOT NULL,
  multi       INTEGER NOT NULL, -- two requests in one email
  fwd         INTEGER NOT NULL, -- reply chain with an older ask quoted
  attach      INTEGER NOT NULL, -- attachment only, no text
  lang        TEXT NOT NULL,
  safety      INTEGER NOT NULL  -- gas, scald, burning: a person, now
);
