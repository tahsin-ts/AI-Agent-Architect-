-- name: stranded_by_release
-- runs whose next node does not exist in the version about to ship
WITH latest AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY thread
                               ORDER BY step DESC) AS rn
  FROM checkpoint)
SELECT l.graph, l.next_node, COUNT(*) AS threads
FROM latest l
WHERE l.rn = 1 AND l.status IN ('running', 'interrupted')
  AND l.next_node NOT IN (
    SELECT value FROM graph_version, json_each(graph_version.nodes)
    WHERE graph_version.graph = :new)
GROUP BY l.graph, l.next_node ORDER BY threads DESC;

-- name: threads_per_version
WITH latest AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY thread
                               ORDER BY step DESC) AS rn
  FROM checkpoint)
SELECT graph, status, COUNT(*) AS threads
FROM latest WHERE rn = 1
GROUP BY graph, status ORDER BY graph, threads DESC;

-- name: resume_errors
SELECT graph, node, error, COUNT(*) AS errors,
       ROUND(MIN(at) / 60) AS first_min, ROUND(MAX(at) / 60) AS last_min
FROM resume_error GROUP BY graph, node, error ORDER BY errors DESC;

-- name: migration_check
-- after.amount_cents must be before.amount x 100 for every thread
SELECT batch, COUNT(*) AS threads,
       SUM(json_extract(after, '$.amount_cents')
           != json_extract(before, '$.amount') * 100) AS cents_wrong,
       SUM(to_node = 'budget_check') AS to_budget_check
FROM migration_audit GROUP BY batch ORDER BY batch;
