# Step 5.6: debugging from logs. After the migration every team 6
# run is held. The budgets came from finance's CSV export, where
# team 6's line was written without quotes: 6,300,000.
import sys; sys.path.append("../s04")
import deploy_sim

EXPORT = """team,budget_usd
1,"260,000"
2,"185,000"
3,"400,000"
4,"230,000"
5,"270,000"
6,300,000
7,"165,000"
8,"255,000"
"""

def load_v2(text):                      # what shipped
    import csv, io
    rows = list(csv.reader(io.StringIO(text)))[1:]
    return {int(r[0]): int(r[1].replace(",", "")) for r in rows}

def load_fixed(text, last_quarter):
    import csv, io
    out = {}
    for r in list(csv.reader(io.StringIO(text)))[1:]:
        if len(r) != 2:
            raise ValueError(f"team {r[0]}: {len(r)} fields,"
                             " expected 2")
        team, usd = int(r[0]), int(r[1].replace(",", ""))
        old = last_quarter[team]
        if not 0.5 * old <= usd <= 2 * old:
            raise ValueError(f"team {team}: ${usd:,} vs ${old:,} "
                             "last quarter")
        out[team] = usd
    return out

if __name__ == "__main__":
    budgets = load_v2(EXPORT)
    print(f"loaded budgets: {budgets}")
    log = []
    o = deploy_sim.deploy("migrate", budgets)
    print(f"migrate with the loaded budgets: issued {o['issued']}, "
          f"held {o['held']}")
    from minigraph import SqliteSaver
    from effects import ERP, Mail
    from po_v2 import Ledger
    s = SqliteSaver(); th = deploy_sim.paused_runs(s, ERP(), Mail())
    led = Ledger(budgets)
    t6 = [t for t in th if s.latest(t)["state"]["team"] == 6]
    for t in t6[:3]:
        cents = s.latest(t)["state"]["amount"] * 100
        print(f"budget_check thread={t} team=6 amount_cents={cents}"
              f" left_cents={led.left[6]} -> held")
    print(f"team 6 runs waiting: {len(t6)}")
    last_q = {t: v * 3 // 4 for t, v in deploy_sim.TEAMS.items()}
    try: load_fixed(EXPORT, last_q)
    except ValueError as e: print(f"fixed loader refuses: {e}")
    good = EXPORT.replace("6,300,000", '6,"300,000"')
    fixed = load_fixed(good, last_q)
    o = deploy_sim.deploy("migrate", fixed)
    print(f"after the export is corrected: issued {o['issued']}, "
          f"held {o['held']}")
