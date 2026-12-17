-- name: needs_retrain
-- Tenants whose live adapter was trained on an older base.
SELECT a.tenant, d.adapter_id, b.name AS trained_on
FROM aliases a JOIN adapters d USING (adapter_id)
JOIN bases b ON b.base_hash = d.base_hash
WHERE a.alias = 'prod' AND b.current = 0
ORDER BY a.tenant;

-- name: previous_prod
-- The last earlier prod adapter on the current base.
SELECT l.adapter_id FROM alias_log l
JOIN adapters d USING (adapter_id)
JOIN bases b ON b.base_hash = d.base_hash
WHERE l.tenant = :tenant AND l.alias = 'prod' AND b.current = 1
  AND l.adapter_id <> (SELECT adapter_id FROM aliases
                       WHERE tenant = :tenant AND alias = 'prod')
ORDER BY l.at DESC LIMIT 1;

-- name: canary_vs_prod
-- Canaries with their score next to the prod score they replace.
SELECT c.tenant, dc.eval_score AS canary, dp.eval_score AS prod,
       dc.base_hash = dp.base_hash AS same_base
FROM aliases c JOIN adapters dc ON dc.adapter_id = c.adapter_id
JOIN aliases p ON p.tenant = c.tenant AND p.alias = 'prod'
JOIN adapters dp ON dp.adapter_id = p.adapter_id
WHERE c.alias = 'canary' ORDER BY c.tenant;

-- name: storage_by_base
SELECT b.name, COUNT(*) AS adapters, ROUND(SUM(size_mb)) AS mb,
  SUM(adapter_id IN (SELECT adapter_id FROM aliases)) AS live
FROM adapters d JOIN bases b USING (base_hash)
GROUP BY b.name ORDER BY b.name;

-- name: unused
-- Adapters no alias points at, safe to archive.
SELECT COUNT(*), ROUND(SUM(size_mb)) FROM adapters
WHERE adapter_id NOT IN (SELECT adapter_id FROM aliases);
