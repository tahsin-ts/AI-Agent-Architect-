-- name: run_status
WITH latest AS (
  SELECT *, ROW_NUMBER() OVER (
           PARTITION BY thread ORDER BY step DESC) AS rn
  FROM checkpoint)
SELECT status, next_node, COUNT(*) AS threads
FROM latest WHERE rn = 1
GROUP BY status, next_node ORDER BY threads DESC;

-- name: waiting_too_long
WITH latest AS (
  SELECT *, ROW_NUMBER() OVER (
           PARTITION BY thread ORDER BY step DESC) AS rn
  FROM checkpoint)
SELECT thread, json_extract(state, '$.amount') AS amount,
       ROUND((:now - written_at) / 86400.0, 1) AS days
FROM latest
WHERE rn = 1 AND status = 'interrupted'
  AND :now - written_at > 3 * 86400
ORDER BY days DESC;

-- name: ran_again
SELECT node, COUNT(*) AS threads, SUM(runs - 1) AS extra_runs
FROM (SELECT thread, node, COUNT(*) AS runs
      FROM node_run GROUP BY thread, node HAVING COUNT(*) > 1)
GROUP BY node ORDER BY extra_runs DESC;

-- name: duplicate_pos
SELECT request, COUNT(*) AS pos, GROUP_CONCAT(po, ' ') AS numbers,
       vendor, MAX(amount) AS amount,
       ROUND((MAX(created_at) - MIN(created_at)) / 60, 1) AS minutes
FROM erp_po
GROUP BY request HAVING COUNT(*) > 1
ORDER BY amount DESC;
