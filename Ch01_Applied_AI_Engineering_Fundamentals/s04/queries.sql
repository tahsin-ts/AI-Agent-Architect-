-- name: slice_accuracy
-- Per invoice type: share of invoices with every field right.
WITH doc_ok AS (
  SELECT r.run_id, r.doc_id,
         MIN(r.predicted IS g.value) AS ok   -- 1 only if all
  FROM results r
  JOIN gold g ON g.doc_id = r.doc_id AND g.field = r.field
  GROUP BY r.run_id, r.doc_id
)
SELECT d.slice, COUNT(*) AS n,
       ROUND(100.0 * AVG(o.ok), 1) AS pct
FROM doc_ok o JOIN docs d ON d.doc_id = o.doc_id
WHERE o.run_id = :run
GROUP BY d.slice
ORDER BY d.slice;

-- name: release_gate
-- Types where the new run is worse than the old by > 2 points.
WITH doc_ok AS (
  SELECT r.run_id, r.doc_id,
         MIN(r.predicted IS g.value) AS ok
  FROM results r
  JOIN gold g ON g.doc_id = r.doc_id AND g.field = r.field
  GROUP BY r.run_id, r.doc_id
), by_slice AS (
  SELECT o.run_id, d.slice, AVG(o.ok) AS acc
  FROM doc_ok o JOIN docs d ON d.doc_id = o.doc_id
  GROUP BY o.run_id, d.slice
)
SELECT o.slice,
       ROUND(100 * o.acc, 1) AS old_pct,
       ROUND(100 * n.acc, 1) AS new_pct
FROM by_slice o
JOIN by_slice n ON n.slice = o.slice
WHERE o.run_id = :old AND n.run_id = :new
  AND o.acc - n.acc > 0.02
ORDER BY o.acc - n.acc DESC;

-- name: suspect_gold
-- Every model agrees with every other, and all disagree with
-- the gold value: check the gold before blaming the models.
SELECT r.doc_id, r.field, g.value AS gold,
       MIN(r.predicted) AS models_say
FROM results r
JOIN gold g ON g.doc_id = r.doc_id AND g.field = r.field
WHERE r.run_id IN (SELECT run_id FROM runs
                   WHERE prompt_ver = :prompt)
GROUP BY r.doc_id, r.field
HAVING COUNT(DISTINCT r.predicted) = 1
   AND COUNT(*) = (SELECT COUNT(*) FROM runs
                   WHERE prompt_ver = :prompt)
   AND MIN(r.predicted) <> g.value
ORDER BY r.doc_id;
