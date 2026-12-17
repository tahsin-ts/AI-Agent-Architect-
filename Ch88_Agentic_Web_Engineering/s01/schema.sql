-- Q3 · Storefront tables the restock feature touches (SQLite 3)
CREATE TABLE products (
  id     INTEGER PRIMARY KEY,
  sku    TEXT NOT NULL UNIQUE,
  store  TEXT NOT NULL,
  name   TEXT NOT NULL,
  stock  INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE restock_alerts (
  id          INTEGER PRIMARY KEY,
  sku         TEXT NOT NULL REFERENCES products(sku),
  email       TEXT NOT NULL,
  created_at  TEXT NOT NULL,
  notified_at TEXT,                      -- set once the email is sent
  UNIQUE (sku, email)                    -- one alert per person
);
CREATE INDEX alerts_pending ON restock_alerts (sku)
  WHERE notified_at IS NULL;
-- Request bodies kept 30 days: the only record of what was lost
CREATE TABLE request_log (
  id    INTEGER PRIMARY KEY,
  at    TEXT NOT NULL,
  path  TEXT NOT NULL,
  body  TEXT NOT NULL
);
