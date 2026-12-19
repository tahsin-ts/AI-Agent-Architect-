-- q_fifo_pick: the plan, step 1: the oldest ready job
SELECT id FROM jobs WHERE status = 'ready' ORDER BY id LIMIT 1;
-- q_fifo_take: the plan, step 2: mark it taken, no questions
UPDATE jobs SET status = 'leased', owner = :owner,
       lease_until = :now
WHERE id = :id;
-- q_pick: interactive lane first, then the tenant with fewest
-- jobs running; within a tenant, oldest first
SELECT j.id, j.tenant FROM tenants t
JOIN jobs j ON j.id = (
  SELECT id FROM jobs
  WHERE tenant = t.id AND lane = :lane AND status = 'ready'
    AND run_at <= :now AND instr(:free, provider) > 0
  ORDER BY id LIMIT 1)
ORDER BY t.inflight, t.last_claim LIMIT 1;
-- q_take: claim it only if still ready; a new fence every time
UPDATE jobs SET status = 'leased', owner = :owner,
       lease_until = :now + :lease, fence = fence + 1,
       attempts = attempts + 1
WHERE id = :id AND status = 'ready'
RETURNING id, tenant, fence, attempts, step;
-- q_busy: one more job running for this tenant
UPDATE tenants SET inflight = inflight + 1, last_claim = :now
WHERE id = :tenant;
-- q_idle: one fewer
UPDATE tenants SET inflight = inflight - 1
WHERE id = :tenant AND inflight > 0;
-- q_beat: extend the lease, only for the current holder
UPDATE jobs SET lease_until = :now + :lease
WHERE id = :id AND fence = :fence AND status = 'leased';
-- q_save: record a finished step, only for the current holder
UPDATE jobs SET step = :step, provider = :provider
WHERE id = :id AND fence = :fence AND status = 'leased';
-- q_done: finish, only for the current holder
UPDATE jobs SET status = 'done', owner = NULL
WHERE id = :id AND fence = :fence AND status = 'leased';
-- q_retry: back to the queue, not before :at
UPDATE jobs SET status = 'ready', owner = NULL, run_at = :at
WHERE id = :id AND fence = :fence AND status = 'leased';
-- q_park: no permit free: back, and the claim does not count
UPDATE jobs SET status = 'ready', owner = NULL, run_at = :at,
       attempts = attempts - 1
WHERE id = :id AND fence = :fence AND status = 'leased';
-- q_dead: give up, and say why
UPDATE jobs SET status = 'dead', owner = NULL, reason = :reason
WHERE id = :id AND fence = :fence;
-- q_expired: leases nobody renewed go back to the queue
UPDATE jobs SET status = 'ready', owner = NULL
WHERE status = 'leased' AND lease_until < :now
RETURNING id, tenant;
-- q_stale: the plan's cron: running for over 30 minutes
UPDATE jobs SET status = 'ready', owner = NULL
WHERE status = 'leased' AND lease_until < :now - 1800000
RETURNING id, tenant;
