-- Price watch store. One row per (product, site); fetched_at drives
-- freshness. Prices are kept in the currency the page showed.
CREATE TABLE products (
  gtin       TEXT PRIMARY KEY,
  name       TEXT NOT NULL,
  brand      TEXT NOT NULL,
  our_price  REAL NOT NULL            -- USD
);
CREATE TABLE offers (
  gtin       TEXT NOT NULL REFERENCES products(gtin),
  site       TEXT NOT NULL,
  url        TEXT NOT NULL,
  price      REAL NOT NULL CHECK (price > 0),
  currency   TEXT NOT NULL CHECK (length(currency) = 3),
  method     TEXT NOT NULL,           -- jsonld | micro | visible | api
  confidence REAL NOT NULL,
  in_stock   INTEGER NOT NULL,
  fetched_at REAL NOT NULL,
  PRIMARY KEY (gtin, site)
);
CREATE TABLE fx (currency TEXT PRIMARY KEY, usd_per_unit REAL NOT NULL);
CREATE TABLE skipped (url TEXT, reason TEXT, at REAL);
