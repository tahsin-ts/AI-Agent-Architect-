-- name: override_by_carrier
-- Share of acted-on notes where the team changed the label.
SELECT n.carrier_id                        AS carrier,
       strftime('%Y-W%W', n.received)      AS week,
       COUNT(*)                            AS acted,
       SUM(a.final <> l.label)             AS changed,
       ROUND(100.0 * SUM(a.final <> l.label)
             / COUNT(*), 1)                AS pct
FROM notes n
JOIN labels  l ON l.note_id = n.id
JOIN actions a ON a.note_id = n.id
GROUP BY carrier, week
HAVING acted >= 20
ORDER BY pct DESC
LIMIT 5;

-- name: llm_spend_by_carrier
-- LLM share and spend per carrier, most expensive first.
SELECT n.carrier_id                        AS carrier,
       COUNT(*)                            AS notes,
       ROUND(100.0 * AVG(l.route = 'llm'), 1)
                                           AS llm_pct,
       ROUND(SUM(l.cost_usd), 4)           AS usd
FROM notes n
JOIN labels l ON l.note_id = n.id
GROUP BY carrier
ORDER BY usd DESC
LIMIT 3;

-- name: training_set
-- What tonight's retrain may learn from: a person's label,
-- or a label the LLM itself gave. Never a fallback label.
SELECT n.id, n.text,
       COALESCE(a.final, l.label)          AS label,
       CASE WHEN a.note_id IS NOT NULL
            THEN 'team' ELSE l.source END  AS taught_by
FROM notes n
JOIN labels l ON l.note_id = n.id
LEFT JOIN actions a ON a.note_id = n.id
WHERE a.note_id IS NOT NULL
   OR l.source = 'llm';
