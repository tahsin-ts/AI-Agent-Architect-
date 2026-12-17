# Synthetic sales warehouse for the Text-to-SQL scenario (seeded, reproducible).
import random, sqlite3, os
random.seed(48)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shop.db")
if os.path.exists(DB): os.remove(DB)
db = sqlite3.connect(DB)
db.executescript("""
CREATE TABLE customers(id INT PRIMARY KEY, region TEXT, email TEXT, signup_date TEXT);
CREATE TABLE orders(id INT PRIMARY KEY, customer_id INT, order_date TEXT, status TEXT, amount REAL);
CREATE TABLE order_items(order_id INT, sku TEXT, qty INT, price REAL);
CREATE TABLE order_promos(order_id INT, code TEXT);   -- 0, 1 or 2 promo codes per order
""")
regions = ["North", "South", "East", "West"]
for c in range(1, 2001):
    db.execute("INSERT INTO customers VALUES (?,?,?,?)",
               (c, random.choice(regions), f"user{c}@example.com", f"2025-{random.randint(1,12):02d}-15"))
oid = 0
for c in range(1, 2001):
    for _ in range(random.randint(1, 8)):
        oid += 1
        m = random.randint(1, 12); d = random.randint(1, 28)
        status = random.choices(["completed", "refunded", "cancelled"], [0.88, 0.07, 0.05])[0]
        items = [(random.choice("ABCDEFGH") + str(random.randint(100, 120)), random.randint(1, 3),
                  round(random.uniform(4, 60), 2)) for _ in range(random.randint(1, 4))]
        amount = round(sum(q * p for _, q, p in items), 2)
        db.execute("INSERT INTO orders VALUES (?,?,?,?,?)",
                   (oid, c, f"2026-{m:02d}-{d:02d}", status, amount))
        db.executemany("INSERT INTO order_items VALUES (?,?,?,?)", [(oid, s, q, p) for s, q, p in items])
        n_codes = random.choices([0, 1, 2], [0.6, 0.3, 0.1])[0]
        for code in random.sample(["SPRING10", "FREESHIP", "VIP5"], n_codes):
            db.execute("INSERT INTO order_promos VALUES (?,?)", (oid, code))
db.commit()
for t in ["customers", "orders", "order_items", "order_promos"]:
    print(f"{t:<13}", db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0], "rows")
two = db.execute("SELECT COUNT(*) FROM (SELECT order_id FROM order_promos "
                 "GROUP BY order_id HAVING COUNT(*) = 2)").fetchone()[0]
print("orders with 2 promo codes:", two)
# v2: the load job stamps each load, so caches can key on the data version.
db.executescript("""
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
INSERT INTO meta VALUES ('data_version', '2026-10-05 06:00');
""")
db.commit()
print("data_version:", db.execute("SELECT value FROM meta").fetchone()[0])
