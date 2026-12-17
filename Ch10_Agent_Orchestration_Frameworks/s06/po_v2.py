# Q1: release 2 of the purchase-order graph. New budget_check node,
# money in cents, approve renamed manager_approval. Model is mocked.
import sys; sys.path.append("../s04")
from minigraph import Graph, END
from effects import no_key
import po_agent
from po_agent import CATALOG, mock_llm_extract

LIMIT_CENTS = po_agent.LIMIT * 100

class Ledger:                      # spend this quarter, per team
    def __init__(self, budgets):   # budgets: team -> dollars
        self.left = {t: d * 100 for t, d in budgets.items()}
    def fits(self, team, cents): return cents <= self.left[team]
    def spend(self, team, cents): self.left[team] -= cents

def build_v2(erp, mail, ledger, key=no_key):
    def extract(s, ctx): return mock_llm_extract(s["request"])
    def price(s, ctx):
        vendor, unit = CATALOG[s["item"]]
        return {"vendor": vendor, "amount_cents": unit * s["qty"] * 100}
    def budget_check(s, ctx):
        ok = ledger.fits(s["team"], s["amount_cents"])
        if not ok:
            mail.send("finance", f"held {ctx.thread} team {s['team']}",
                      key(ctx.thread, "held"))
        return {"in_budget": ok}
    def manager_approval(s, ctx):
        if s["amount_cents"] <= LIMIT_CENTS:
            return {"approved": True, "by": "auto"}
        mail.send("manager", f"approve {ctx.thread} "
                  f"${s['amount_cents'] / 100:,.0f}",
                  key(ctx.thread, "ask"))
        a = ctx.interrupt({"amount_cents": s["amount_cents"]})
        return {"approved": a["ok"], "by": a["by"]}
    def issue_po(s, ctx):
        ledger.spend(s["team"], s["amount_cents"])
        po = erp.create_po(s["vendor"], s["item"], s["qty"],
                           s["amount_cents"] / 100,
                           key(ctx.thread, "po"))
        return {"po": po}
    def notify(s, ctx):
        mail.send(s["vendor"], f"{s['po']}: {s['qty']} {s['item']}",
                  key(ctx.thread, "notify"))
        return {}
    g = Graph("purchase_order", "2").start("extract")
    for n, f in [("extract", extract), ("price", price),
                 ("budget_check", budget_check),
                 ("manager_approval", manager_approval),
                 ("issue_po", issue_po), ("notify", notify)]:
        g.node(n, f)
    g.edge("extract", "price").edge("price", "budget_check")
    g.route("budget_check",
            lambda s: "manager_approval" if s["in_budget"] else END)
    g.route("manager_approval",
            lambda s: "issue_po" if s["approved"] else END)
    g.edge("issue_po", "notify")
    return g
