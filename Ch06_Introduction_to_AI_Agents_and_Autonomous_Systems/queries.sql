-- Q4 queries on juno.db, written by eval.py.
-- 1. How reliable is each tool?
--    model_err: a bad call. service_err: the tool itself failed.
SELECT tool, COUNT(*) AS calls, SUM(1 - ok) AS failed,
       SUM(ok = 0 AND (error LIKE 'wrong argument%'
                       OR error LIKE 'unknown%')) AS model_err,
       SUM(ok = 0 AND error NOT LIKE 'wrong argument%'
                  AND error NOT LIKE 'unknown%') AS service_err,
       ROUND(100.0 * SUM(1 - ok) / COUNT(*), 1) AS fail_pct
FROM tool_calls GROUP BY tool ORDER BY calls DESC;

-- 2. Runs, steps, retries and cost per model and prompt version.
SELECT m.name AS model, p.version AS prompt, r.status,
       COUNT(*) AS runs, ROUND(AVG(r.steps), 2) AS avg_steps,
       SUM(r.api_calls - r.steps) AS extra_api_calls,
       ROUND(SUM(r.tokens_in * m.usd_in_mtok
               + r.tokens_out * m.usd_out_mtok) / 1e6, 4) AS usd
FROM agent_runs r JOIN models m USING (model_id)
JOIN prompts p USING (prompt_id)
GROUP BY m.name, p.version, r.status;

-- 3. One session's conversation with the tools each turn used.
SELECT q.seq, q.content AS request, a.content AS reply,
       (SELECT GROUP_CONCAT(tool, ' > ') FROM tool_calls t
         WHERE t.run_id = r.run_id) AS tools
FROM agent_runs r JOIN messages q ON q.message_id = r.request_id
JOIN messages a ON a.message_id = r.reply_id
WHERE r.session_id = (SELECT MIN(session_id) FROM agent_runs
                      JOIN tool_calls USING (run_id)
                      WHERE tool = 'move_event')
ORDER BY q.seq;

-- 4. Heaviest users by tokens, with their sessions and runs.
SELECT u.email, COUNT(DISTINCT s.session_id) AS sessions,
       COUNT(r.run_id) AS runs,
       SUM(r.tokens_in + r.tokens_out) AS tokens
FROM users u JOIN sessions s USING (user_id)
JOIN agent_runs r USING (session_id)
GROUP BY u.user_id ORDER BY tokens DESC LIMIT 3;
