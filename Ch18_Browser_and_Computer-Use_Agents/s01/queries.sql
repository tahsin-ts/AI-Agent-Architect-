-- Q1: what the agent said against what the portal shows
SELECT design,
       ROUND(100.0 * SUM(outcome = 'booked_ok') / COUNT(*), 1)
         AS booked_ok_pct,
       SUM(outcome = 'wrong_action')       AS wrong_actions,
       SUM(outcome = 'double_booked')      AS double_booked,
       SUM(outcome = 'booked_unconfirmed') AS booked_not_told,
       SUM(outcome = 'stopped')            AS stopped
FROM runs GROUP BY design ORDER BY booked_ok_pct;

-- Q2: today's harm by page shape
SELECT shape, COUNT(*) AS jobs,
       SUM(outcome = 'wrong_action')  AS cancelled,
       SUM(outcome = 'booked_ok')     AS ok
FROM runs WHERE design = 'today'
GROUP BY shape HAVING cancelled > 0 OR ok < jobs
ORDER BY cancelled DESC, jobs DESC;

-- Q3: why production stopped
SELECT reason, COUNT(*) AS runs, COUNT(DISTINCT portal) AS portals
FROM runs WHERE design = 'production' AND outcome = 'stopped'
GROUP BY reason ORDER BY runs DESC;

-- Q4: portals that need a person this week
SELECT portal, shape, COUNT(*) AS jobs,
       SUM(outcome <> 'booked_ok') AS not_done
FROM runs WHERE design = 'production'
GROUP BY portal HAVING 1.0 * not_done / jobs >= 0.5
ORDER BY not_done DESC;
