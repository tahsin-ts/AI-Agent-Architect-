# Runs five queries through the Q2 guard and prints what happens.
import time
from guard import run_guarded, Blocked
TESTS = ["SELECT region, COUNT(*) FROM customers GROUP BY region",
         "SELECT email FROM customers WHERE region = 'North' LIMIT 3",
         "DELETE FROM orders",
         "SELECT * FROM orders",
         "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) SELECT MAX(x) FROM n",
         "SELECT 1; DROP TABLE orders"]
for sql in TESTS:
    t = time.perf_counter()
    try:
        cols, rows = run_guarded(sql)
        res = f"OK       {len(rows)} rows, first {rows[0]}"
    except Blocked as e:
        res = f"BLOCKED  {e}"
    print(f"{sql[:40]:<42}{res}  ({time.perf_counter() - t:.2f} s)")
