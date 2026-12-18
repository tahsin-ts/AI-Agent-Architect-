-- q pack: the monthly finance pack. Finance signs these numbers
-- off each month; every answer must match them.
SELECT month, region, product, written, earned, n_claims, incurred
FROM fact_month
WHERE month <= (SELECT last_closed FROM pack_close)
ORDER BY month, region, product;

-- q large: the large-loss report, newest pack, no personal data.
SELECT id AS claim, month, region, product, incurred
FROM claims WHERE month BETWEEN :from AND :to
  AND month <= (SELECT last_closed FROM pack_close)
ORDER BY incurred DESC, id;

-- q staff: the region on the user's staff record (none = all).
SELECT r.region FROM users u
JOIN (SELECT DISTINCT region FROM premiums) r
  ON u.region IS NULL OR u.region = r.region
WHERE u.user = :user ORDER BY r.region;

-- q regions: the staff region plus any region the user covers
-- for someone, until the cover's last day.
SELECT r.region FROM users u
JOIN (SELECT DISTINCT region FROM premiums) r
  ON u.region IS NULL OR u.region = r.region
WHERE u.user = :user
UNION
SELECT region FROM delegations
WHERE user = :user AND until >= :today
ORDER BY 1;
