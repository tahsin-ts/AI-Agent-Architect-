-- Monitoring queries on the audit record (Step 10).
-- Run: python3 run_queries.py queries.sql out/audit_day.db
-- 1. Each hour: how many questions, and how they ended.
SELECT substr(asked_at, 12, 2) AS hour, COUNT(*) AS asked,
  SUM(status = 'answered') AS answered, SUM(status = 'withheld') AS withheld,
  SUM(status = 'error') AS error, SUM(status = 'refused') AS refused,
  ROUND(AVG(cache_hit), 2) AS hit_rate
FROM questions GROUP BY hour ORDER BY hour;

-- 2. Answered questions by badge: how much of what people see was reconciled.
SELECT badge, COUNT(*) AS answers,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM questions WHERE status = 'answered'
GROUP BY badge ORDER BY answers DESC;

-- 3. Which questions cost the most tries (cache misses only).
SELECT substr(question, 1, 38) AS question, COUNT(*) AS misses,
  ROUND(AVG(attempts), 2) AS avg_tries,
  SUM(status = 'withheld') AS withheld
FROM questions WHERE cache_hit = 0 AND status IN ('answered', 'withheld')
GROUP BY question ORDER BY avg_tries DESC, misses DESC;

-- 4. The first problem the validator found, by kind.
SELECT CASE
    WHEN problems LIKE '%rows per order%' THEN 'fan-out (grain)'
    WHEN problems LIKE 'blocked:%' THEN 'blocked by guard'
    WHEN problems LIKE '%rows missing%' THEN 'missing rows'
    WHEN problems LIKE '%counts status%' THEN 'wrong status filter'
    ELSE 'other' END AS kind, COUNT(*) AS attempts
FROM attempts WHERE n = 1 AND problems <> ''
GROUP BY kind ORDER BY attempts DESC;

-- 5. Errors by minute: the brownout window.
SELECT substr(asked_at, 12, 5) AS minute, COUNT(*) AS errors
FROM questions WHERE status = 'error' GROUP BY minute ORDER BY minute;
