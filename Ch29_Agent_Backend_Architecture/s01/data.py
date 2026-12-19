# Seeds Halyard Ledger's pilot: 30 customer accounts, their
# invoices and the run store. Same data on every run.
import json
import random
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
LIMIT = 5000.0                     # above this a person approves
TENANTS = [f"t{i:02d}" for i in range(1, 31)]
SUPPLIERS = ["Arden Paper", "Bexley Freight", "Corran Foods",
             "Dunmore IT", "Elm Street Print", "Fenwick Fuel",
             "Garth Cleaning", "Hollin Steel"]
Q = {b.split()[1].rstrip(":"): b.split("\n", 1)[1].strip()
     for b in ("-- " + s for s in HERE.joinpath("queries.sql")
               .read_text().split("-- ")[1:])}


def open_db():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript(HERE.joinpath("schema.sql").read_text())
    return db


def invoice(rng, tenant, n):
    """One supplier invoice as a customer's system would send it."""
    big = rng.random() < 0.22               # 22% need approval
    amount = round(rng.uniform(5200, 18000) if big
                   else rng.uniform(120, 4900), 2)
    return dict(invoice=f"{tenant.upper()}-INV-{n:05d}",
                supplier=rng.choice(SUPPLIERS), amount=amount,
                po=f"PO-{rng.randint(10000, 99999)}")


def raw(body):
    """The JSON text a customer's client sends."""
    return json.dumps(body)


if __name__ == "__main__":
    rng = random.Random(29)
    inv = [invoice(rng, t, i) for t in TENANTS for i in range(20)]
    big = sum(i["amount"] > LIMIT for i in inv)
    print(f"accounts {len(TENANTS)}, sample invoices {len(inv)}, "
          f"need approval {big} ({big / len(inv):.0%})")
    print("example body:", raw(inv[0]))
    db = open_db()
    names = [r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")]
    print("tables:", ", ".join(names))
    print("queries:", ", ".join(Q))
