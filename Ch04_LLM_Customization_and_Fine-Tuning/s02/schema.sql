-- Q4: lineage for training data. Every example, every label it
-- ever had and who gave it, and which rows went into which set.
CREATE TABLE examples (
  example_id  INTEGER PRIMARY KEY,
  customer    TEXT NOT NULL,
  source      TEXT NOT NULL CHECK (source IN ('chat', 'api')),
  text        TEXT NOT NULL,
  text_hash   TEXT NOT NULL            -- hash of the skeleton
);
CREATE TABLE labels (                  -- append-only history
  example_id  INTEGER NOT NULL REFERENCES examples,
  tool        TEXT NOT NULL CHECK (tool IN ('track_shipment',
     'reschedule_delivery', 'change_address', 'file_damage_claim',
     'refund_status', 'talk_to_human')),
  label_src   TEXT NOT NULL CHECK (label_src IN
                ('old_router', 'review', 'llm')),
  version     INTEGER NOT NULL,
  PRIMARY KEY (example_id, version)
);
CREATE TABLE eval_items (              -- any eval set, any name
  item_id     INTEGER PRIMARY KEY,
  eval_set    TEXT NOT NULL,
  text_hash   TEXT NOT NULL
);
CREATE TABLE datasets (
  dataset_id  INTEGER PRIMARY KEY,
  name        TEXT NOT NULL,
  split       TEXT NOT NULL CHECK (split IN ('train', 'dev')),
  manifest    TEXT NOT NULL UNIQUE     -- hash of its row list
);
CREATE TABLE dataset_rows (
  dataset_id  INTEGER NOT NULL REFERENCES datasets,
  example_id  INTEGER NOT NULL REFERENCES examples,
  label_ver   INTEGER NOT NULL,        -- the label it trained on
  PRIMARY KEY (dataset_id, example_id),
  FOREIGN KEY (example_id, label_ver) REFERENCES labels
);
CREATE VIEW current_label AS
  SELECT l.example_id, l.tool, l.label_src FROM labels l
  WHERE l.version = (SELECT MAX(version) FROM labels
                     WHERE example_id = l.example_id);
CREATE INDEX ix_hash ON examples (text_hash);
CREATE INDEX ix_eval ON eval_items (text_hash);
