-- name: chunks_for
-- Live chunks a tenant may see: active revision, public or shared.
SELECT c.id, c.text FROM chunks c
JOIN revisions r ON r.doc = c.doc AND r.rev = c.rev
JOIN documents d ON d.id = c.doc
WHERE r.state = 'active' AND d.model = :unit
  AND (d.owner IS NULL OR EXISTS (
       SELECT 1 FROM doc_access a
       WHERE a.doc = d.id AND a.tenant = :tenant));

-- name: refusals_by_unit
-- Where the assistant says no, and why: the gap list for writers.
SELECT q.unit, a.reason, COUNT(*) AS n
FROM answers a JOIN questions q ON q.id = a.question
WHERE a.status = 'refused'
GROUP BY q.unit, a.reason ORDER BY n DESC, q.unit;

-- name: answers_now_wrong
-- Answers read from a retired revision whose value is no longer
-- in the same table row or paragraph of the active revision.
SELECT q.id, q.unit, a.answer AS said, old.rev AS from_rev,
       new.rev AS now_rev, new.text AS now_says
FROM answers a
JOIN questions q ON q.id = a.question
JOIN chunks old ON a.cite LIKE old.id || ' %'
JOIN revisions ro ON ro.doc = old.doc AND ro.rev = old.rev
JOIN revisions rn ON rn.doc = old.doc AND rn.state = 'active'
JOIN chunks new ON new.doc = old.doc AND new.rev = rn.rev
                AND new.elem = old.elem
WHERE a.status = 'answered' AND ro.state = 'retired'
  AND instr(new.text, a.answer) = 0;

-- name: channel_health
-- Per channel: questions, share answered, p50-ish latency.
SELECT q.channel, COUNT(*) AS n,
  ROUND(100.0 * SUM(a.status = 'answered') / COUNT(*), 1)
    AS pct_answered,
  ROUND(AVG(a.latency_ms), 2) AS avg_ms
FROM questions q JOIN answers a ON a.question = q.id
GROUP BY q.channel ORDER BY n DESC;
