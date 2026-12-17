# Step 8: what the runtime itself costs per node and per run, on
# this machine, with the model mocked. Model and ERP time dominate.
import json, time
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
from prod_runner import ProdRunner
import po_agent

APP = {"lab": ["j.okafor"], "backup": ["finance.ops"]}
REQ = {"request": "Order 3 laptops", "team": "lab",
       "requester": "a.silva"}

def first(n):
    saver = SqliteSaver()
    run = Runner(po_agent.build(ERP(), Mail(), key_for), saver).run
    t = time.perf_counter()
    for i in range(n): run(f"t{i}", REQ)
    dt = time.perf_counter() - t
    rows, size = saver.db.execute(
        "SELECT COUNT(*), SUM(LENGTH(state)) FROM ckpt").fetchone()
    return dt, rows, size

def prod(n):
    mail = Mail()
    p = ProdRunner(po_agent.build(ERP(), mail, key_for), mail, APP,
                   lambda: 0.0)
    t = time.perf_counter()
    for i in range(n): p.run(f"t{i}", REQ)
    dt = time.perf_counter() - t
    rows, size = p.db.execute(
        "SELECT COUNT(*), SUM(LENGTH(state)) FROM ckpt").fetchone()
    return dt, rows, size

if __name__ == "__main__":
    print(f"{'runner':<14}{'runs':>7}{'ms per run':>12}"
          f"{'us per node':>13}{'rows per run':>14}{'bytes per row':>15}")
    for name, fn in [("first (Q1)", first), ("production", prod)]:
        for n in (1000, 5000):
            best = min((fn(n) for _ in range(3)), key=lambda r: r[0])
            dt, rows, size = best
            print(f"{name:<14}{n:>7,}{dt / n * 1e3:>12.3f}"
                  f"{dt / n / 5 * 1e6:>13.0f}{rows / n:>14.1f}"
                  f"{size / rows:>15.0f}")
    print("5 nodes per run (small order, no pause); sqlite in memory; "
          "model and ERP are mocks")
