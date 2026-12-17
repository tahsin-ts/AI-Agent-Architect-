-- Q1: names defined more than once (rename traps)
SELECT name, COUNT(*) AS defs, GROUP_CONCAT(file, ', ')
  AS files
FROM symbol GROUP BY name HAVING COUNT(*) > 1;

-- Q2: files and lines to edit for one symbol
SELECT file, COUNT(*) AS spots,
       GROUP_CONCAT(line || ':' || kind, ' ') AS where_
FROM ref WHERE fq = 'shop.billing.tax.calc_total'
GROUP BY file ORDER BY file;

-- Q3: everything that reaches it, with the path length
WITH RECURSIVE up(unit, depth) AS (
  SELECT unit, 1 FROM ref
  WHERE fq = 'shop.billing.tax.calc_total'
    AND kind = 'call'
  UNION
  SELECT unit, 1 FROM lookup
  WHERE module = 'shop.billing.tax'
  UNION
  SELECT r.unit, up.depth + 1
  FROM ref r JOIN up ON r.fq = up.unit
  WHERE r.kind = 'call' AND up.depth < 10)
SELECT unit, MIN(depth) AS depth FROM up
GROUP BY unit ORDER BY depth, unit;

-- Q4: the tests to run after the rename
WITH RECURSIVE up(unit) AS (
  SELECT unit FROM ref
  WHERE fq = 'shop.billing.tax.calc_total' AND kind = 'call'
  UNION SELECT unit FROM lookup
  WHERE module = 'shop.billing.tax'
  UNION SELECT r.unit FROM ref r JOIN up ON r.fq = up.unit
  WHERE r.kind = 'call')
SELECT COUNT(*) AS tests, GROUP_CONCAT(SUBSTR(unit,
  LENGTH(RTRIM(unit, REPLACE(unit, '.', ''))) + 1), ', ')
  AS names               -- the part after the last dot
FROM up WHERE unit LIKE 'tests.%';
