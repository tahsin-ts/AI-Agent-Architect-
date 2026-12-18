-- The document library a copilot may read, and who may read it.
CREATE TABLE docs (
  id        TEXT PRIMARY KEY,     -- e.g. WRD-HOMEPLUS-2026
  title     TEXT NOT NULL,
  kind      TEXT NOT NULL,        -- wording, procedure, runbook,
                                  -- siu_note, hr, treaty, filler
  family    TEXT,                 -- versions of one wording
  eff_from  TEXT NOT NULL,        -- in force from (ISO date)
  eff_to    TEXT,                 -- NULL = still in force
  owner     TEXT NOT NULL,
  reviewed  TEXT NOT NULL         -- last review date
);
CREATE TABLE paras (
  id     TEXT PRIMARY KEY,        -- doc id + "§" + number
  doc    TEXT NOT NULL REFERENCES docs(id),
  text   TEXT NOT NULL
);
CREATE TABLE acl (                -- a doc is readable by groups
  doc    TEXT NOT NULL REFERENCES docs(id),
  grp    TEXT NOT NULL,
  PRIMARY KEY (doc, grp)
);
CREATE TABLE members (            -- the directory: user to groups
  user   TEXT NOT NULL,
  grp    TEXT NOT NULL,
  PRIMARY KEY (user, grp)
);
