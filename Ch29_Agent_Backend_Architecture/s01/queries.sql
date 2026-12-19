-- q_claim: take the key, or do nothing if it is taken
INSERT INTO idem_keys (tenant, key, body_hash, run_id, created)
VALUES (:tenant, :key, :hash, :run_id, :now)
ON CONFLICT (tenant, key) DO NOTHING;
-- q_key: who holds this key?
SELECT body_hash, run_id FROM idem_keys
WHERE tenant = :tenant AND key = :key;
-- q_run: one run, only for its own tenant
SELECT id, status, version, wait_for, input FROM runs
WHERE id = :run_id AND tenant = :tenant;
-- q_resume: move a waiting run on, if nobody else did first
UPDATE runs SET status = 'queued', version = version + 1,
       wait_for = NULL, due = NULL, updated = :now
WHERE id = :run_id AND tenant = :tenant
  AND status = 'waiting' AND version = :version;
-- q_stuck: runs a crashed worker left half-way
SELECT id FROM runs WHERE status = 'running'
ORDER BY updated;
-- q_audit: every payment call, with its run and step
SELECT r.tenant, t.run_id, t.step_n, t.tool_key, t.status
FROM tool_calls t JOIN runs r ON r.id = t.run_id
WHERE t.tool = 'pay' ORDER BY t.run_id, t.step_n;
