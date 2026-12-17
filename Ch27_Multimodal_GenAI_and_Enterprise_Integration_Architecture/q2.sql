-- Q2. Who hits the 30 s mobile-app timeout? Split by video length.
WITH totals AS (
   SELECT r.request_id,
          CASE WHEN r.video_s = 0  THEN '0 no video'
               WHEN r.video_s < 30 THEN '1 under 30 s'
               WHEN r.video_s < 45 THEN '2 30-45 s'
               ELSE '3 45-60 s' END            AS video_len,
          SUM(s.seconds)                       AS total_s
   FROM requests r JOIN stage_log s USING (request_id)
   GROUP BY r.request_id
)
SELECT video_len,
       COUNT(*)                                 AS listings,
       ROUND(AVG(total_s), 1)                   AS avg_s,
       ROUND(100.0 * AVG(total_s > 30), 1)      AS app_timeout_pct
FROM totals GROUP BY video_len
UNION ALL
SELECT 'all', COUNT(*), ROUND(AVG(total_s), 1),
       ROUND(100.0 * AVG(total_s > 30), 1) FROM totals
ORDER BY video_len;
