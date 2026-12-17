"""Simulated log of 3,000 copilot changes over 90 days (invented
rates, fixed seed). Same seed and draws as the first edition."""
import random, sqlite3, sys

random.seed(25)
TYPES = {"acl_edit": (0.30, 0.055), "vlan_add": (0.20, 0.025),
         "route_add": (0.10, 0.040), "qos_edit": (0.15, 0.030),
         "port_edit": (0.25, 0.010)}       # share, base failure rate
path = sys.argv[1] if len(sys.argv) > 1 else "changes.db"
db = sqlite3.connect(path)
db.executescript(
    "DROP TABLE IF EXISTS change;"
    "CREATE TABLE change(id INTEGER PRIMARY KEY, change_type TEXT,"
    " lines INT, out_of_scope INT, outcome TEXT);")
names = list(TYPES)
weights = [v[0] for v in TYPES.values()]
for i in range(3000):
    t = random.choices(names, weights)[0]
    oos = int(random.random() < 0.08)    # model edited more than asked
    p = TYPES[t][1] + (0.20 if oos else 0)
    r = random.random()
    outcome = ("outage" if r < p * 0.25 else
               "rollback" if r < p else "ok")
    db.execute("INSERT INTO change VALUES (?,?,?,?,?)",
               (i, t, random.randint(1, 6) + 8 * oos, oos, outcome))
db.commit()
n, bad = db.execute("SELECT COUNT(*), SUM(outcome != 'ok') "
                    "FROM change").fetchone()
print(f"{n} changes, {bad} failed")
