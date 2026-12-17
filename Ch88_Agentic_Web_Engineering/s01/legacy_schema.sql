-- What the backend agent shipped: no constraints at all
CREATE TABLE products (
  id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, store TEXT NOT NULL,
  name TEXT NOT NULL, stock INTEGER NOT NULL DEFAULT 0);
CREATE TABLE restock_alerts (
  id INTEGER PRIMARY KEY, sku TEXT, email TEXT, created_at TEXT,
  notified_at TEXT);
CREATE TABLE request_log (
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, path TEXT NOT NULL,
  body TEXT NOT NULL);
