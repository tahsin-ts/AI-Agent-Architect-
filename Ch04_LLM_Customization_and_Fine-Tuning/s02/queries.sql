-- name: label_source_mix
-- Who gave the labels a dataset trained on, as a share of rows.
SELECT d.name, l.label_src, COUNT(*) AS n,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER
        (PARTITION BY d.name), 1) AS pct
FROM datasets d JOIN dataset_rows r USING (dataset_id)
JOIN labels l ON l.example_id = r.example_id
             AND l.version = r.label_ver
GROUP BY d.name, l.label_src ORDER BY d.name, n DESC;

-- name: contamination
-- Training rows whose text matches an item of ANY eval set.
SELECT d.name, e.eval_set, COUNT(DISTINCT x.example_id) AS rows
FROM datasets d JOIN dataset_rows r USING (dataset_id)
JOIN examples x USING (example_id)
JOIN eval_items e ON e.text_hash = x.text_hash
WHERE d.split = 'train'
GROUP BY d.name, e.eval_set;

-- name: customers_in_both
-- Customers with rows in both the train and dev set of a version.
SELECT COUNT(DISTINCT t.customer) AS customers FROM
 (SELECT x.customer FROM dataset_rows r JOIN examples x
  USING (example_id) WHERE r.dataset_id = :train) t
JOIN
 (SELECT x.customer FROM dataset_rows r JOIN examples x
  USING (example_id) WHERE r.dataset_id = :dev) v
ON t.customer = v.customer;

-- name: version_diff
-- What changed between two training sets: rows and labels.
SELECT
 (SELECT COUNT(*) FROM dataset_rows WHERE dataset_id = :new
   AND example_id NOT IN (SELECT example_id FROM dataset_rows
                          WHERE dataset_id = :old)) AS added,
 (SELECT COUNT(*) FROM dataset_rows WHERE dataset_id = :old
   AND example_id NOT IN (SELECT example_id FROM dataset_rows
                          WHERE dataset_id = :new)) AS removed,
 (SELECT COUNT(*) FROM dataset_rows n JOIN dataset_rows o
   USING (example_id) WHERE n.dataset_id = :new
   AND o.dataset_id = :old AND n.label_ver <> o.label_ver)
   AS relabelled;

-- name: training_export
-- The rows to write as JSONL: current label, no eval matches.
SELECT x.example_id, x.text, c.tool
FROM dataset_rows r JOIN examples x USING (example_id)
JOIN current_label c USING (example_id)
WHERE r.dataset_id = :train
  AND x.text_hash NOT IN (SELECT text_hash FROM eval_items)
ORDER BY x.example_id;
