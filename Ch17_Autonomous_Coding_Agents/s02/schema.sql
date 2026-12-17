-- The symbol index in tables: one row per definition,
-- one per resolved use, one per run-time lookup.
CREATE TABLE symbol (
  fq    TEXT PRIMARY KEY,     -- shop.billing.tax.calc_total
  name  TEXT NOT NULL,        -- calc_total
  file  TEXT NOT NULL,
  line  INTEGER NOT NULL);
CREATE TABLE ref (
  fq    TEXT REFERENCES symbol(fq),
  file  TEXT, line INTEGER, col INTEGER,
  kind  TEXT CHECK (kind IN ('def','import','call','ref')),
  unit  TEXT);                -- function or method it is in
CREATE TABLE lookup (
  module TEXT,                -- getattr(module, <variable>)
  file   TEXT, line INTEGER, unit TEXT);
CREATE INDEX ref_fq ON ref(fq);
