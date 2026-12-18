-- q1 groups: every group the user belongs to, from the directory
SELECT grp FROM members WHERE user = :user ORDER BY grp;

-- q2 allowed: documents this user may read that are in force on
-- the policy date. Run BEFORE ranking, so a restricted document
-- can never reach the model's context.
SELECT DISTINCT d.id
FROM docs d
JOIN acl a      ON a.doc = d.id
JOIN members m  ON m.grp = a.grp AND m.user = :user
WHERE d.eff_from <= :as_of
  AND (d.eff_to IS NULL OR d.eff_to > :as_of);

-- q3 readable: the vendor's filter. ACL only, every edition, and
-- applied AFTER ranking, to the citations alone.
SELECT DISTINCT a.doc
FROM acl a JOIN members m ON m.grp = a.grp AND m.user = :user;

-- q4 audit: for one paragraph, who could read it today
SELECT p.id, a.grp, COUNT(m.user) AS readers
FROM paras p
JOIN acl a          ON a.doc = p.doc
LEFT JOIN members m ON m.grp = a.grp
WHERE p.id = :para
GROUP BY p.id, a.grp ORDER BY a.grp;
