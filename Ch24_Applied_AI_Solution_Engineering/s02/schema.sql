-- The CRM's own tables that the quote panel reads. Prices live here,
-- never in the email and never in the model's answer.
CREATE TABLE products (
  sku TEXT PRIMARY KEY, name TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('active', 'discontinued')),
  successor TEXT REFERENCES products(sku), list REAL NOT NULL);
CREATE TABLE account_prices (
  account TEXT, sku TEXT REFERENCES products(sku), price REAL,
  PRIMARY KEY (account, sku));
CREATE TABLE drafts (                 -- one draft per email, ever
  email_id INTEGER PRIMARY KEY, draft_id TEXT NOT NULL,
  payload TEXT NOT NULL);           -- the DraftResponse as JSON
CREATE TABLE line_events (            -- what the rep did to each line
  draft_id TEXT, line_no INTEGER, action TEXT NOT NULL CHECK (action IN
    ('kept', 'qty_edited', 'sku_changed', 'deleted', 'added')),
  PRIMARY KEY (draft_id, line_no, action));
