-- A small copy of Ashgrove Mutual's finance warehouse.
CREATE TABLE customers (
  id        INTEGER PRIMARY KEY,
  name      TEXT NOT NULL,          -- personal data
  postcode  TEXT NOT NULL,          -- personal data
  region    TEXT NOT NULL
);
CREATE TABLE claims (
  id          INTEGER PRIMARY KEY,
  month       TEXT NOT NULL,        -- '2026-04'
  region      TEXT NOT NULL,
  product     TEXT NOT NULL,        -- home, motor, landlord
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  incurred    REAL NOT NULL,        -- paid + reserve, GBP
  paid        REAL NOT NULL
);
CREATE INDEX claims_rmp ON claims(region, month, product);
-- Built each night from claims, so questions never scan claims.
CREATE TABLE claims_month (
  month TEXT, region TEXT, product TEXT,
  n_claims INTEGER, incurred REAL, paid REAL,
  PRIMARY KEY (month, region, product)
);
CREATE TABLE premiums (
  month    TEXT NOT NULL,
  region   TEXT NOT NULL,
  product  TEXT NOT NULL,
  written  REAL NOT NULL,           -- sold this month
  earned   REAL NOT NULL,           -- cover given this month
  PRIMARY KEY (month, region, product)
);
-- The semantic layer's base: one row per month, region and
-- product, with Finance's fiscal year (April to March).
CREATE VIEW fact_month AS
SELECT p.month, p.region, p.product,
  (CAST(substr(p.month, 1, 4) AS INT)
   - (CAST(substr(p.month, 6, 2) AS INT) < 4)) AS fy_start,
  'Q' || ((CAST(substr(p.month, 6, 2) AS INT) + 8) % 12 / 3 + 1)
    AS fiscal_quarter,
  p.written, p.earned,
  COALESCE(c.n_claims, 0) AS n_claims,
  COALESCE(c.incurred, 0) AS incurred,
  COALESCE(c.paid, 0) AS paid
FROM premiums p
LEFT JOIN claims_month c USING (month, region, product);
CREATE TABLE pack_close (          -- the finance pack's last
  last_closed TEXT NOT NULL         -- closed month, e.g. '2026-10'
);
CREATE TABLE users (
  user    TEXT PRIMARY KEY,
  role    TEXT NOT NULL,            -- analyst, director, manager
  region  TEXT                      -- NULL = every region
);
CREATE TABLE delegations (          -- cover while someone is away
  user    TEXT NOT NULL,
  region  TEXT NOT NULL,
  until   TEXT NOT NULL             -- last day, ISO date
);
