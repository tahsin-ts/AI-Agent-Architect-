-- name: resume
-- Everything after the client's Last-Event-ID, in order.
SELECT seq, kind, data
FROM stream_events
WHERE stream_id = :sid AND seq > :last
ORDER BY seq;

-- name: abandoned
-- Running streams nobody has read for 30 s: the reaper cancels them.
SELECT stream_id, pod, tokens,
       ROUND(:now - last_read_at, 1) AS idle_s
FROM streams
WHERE status = 'running' AND last_read_at < :now - 30
ORDER BY idle_s DESC;

-- name: ttft_by_status
-- Time to first token, median and 95th percentile, per outcome.
WITH t AS (
  SELECT status, first_token_at - started_at AS ttft,
         ROW_NUMBER() OVER (PARTITION BY status
                            ORDER BY first_token_at - started_at)
                                             AS rn,
         COUNT(*) OVER (PARTITION BY status) AS n
  FROM streams
  WHERE first_token_at IS NOT NULL
)
SELECT status, n AS streams,
       ROUND(MIN(CASE WHEN rn >= 0.50 * n THEN ttft END), 2) AS p50_s,
       ROUND(MIN(CASE WHEN rn >= 0.95 * n THEN ttft END), 2) AS p95_s
FROM t
GROUP BY status, n
ORDER BY streams DESC;

-- name: expire
-- Drop events of streams that ended more than an hour ago.
DELETE FROM stream_events
WHERE stream_id IN (SELECT stream_id FROM streams
                    WHERE status <> 'running'
                      AND finished_at < :now - 3600);
