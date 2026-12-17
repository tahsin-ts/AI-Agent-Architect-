# Q2: the purchase-order workflow, plain and as a graph.
# mock_llm_extract is a MOCK: a regex stands in for the model.
import re
from minigraph import Graph, END
from effects import no_key

CATALOG = {"laptop": ("Northwind", 1450), "monitor": ("Northwind", 310),
           "server": ("Fabrikam", 7900), "license": ("Contoso", 95)}
LIMIT = 5000                       # above this a manager approves
MODEL_CALLS = [0]

def mock_llm_extract(text):
    MODEL_CALLS[0] += 1
    m = re.search(r"(\d+)\s+([a-z]+?)s?\b", text.lower())
    if m is None: raise ValueError("no quantity in the request")
    return {"qty": int(m.group(1)), "item": m.group(2)}

def build(erp, mail, key=no_key):
    def extract(s, ctx): return mock_llm_extract(s["request"])
    def price(s, ctx):
        vendor, unit = CATALOG[s["item"]]
        return {"vendor": vendor, "amount": unit * s["qty"]}
    def approve(s, ctx):
        if s["amount"] <= LIMIT:
            return {"approved": True, "by": "auto"}
        mail.send("manager", f"approve {ctx.thread} ${s['amount']:,}",
                  key(ctx.thread, "ask"))
        answer = ctx.interrupt({"amount": s["amount"]})  # pause
        return {"approved": answer["ok"], "by": answer["by"]}
    def issue_po(s, ctx):
        po = erp.create_po(s["vendor"], s["item"], s["qty"],
                           s["amount"], key(ctx.thread, "po"))
        return {"po": po}
    def notify(s, ctx):
        mail.send(s["vendor"], f"{s['po']}: {s['qty']} {s['item']}",
                  key(ctx.thread, "notify"))
        return {}
    g = Graph("purchase_order", "1").start("extract")
    for name, fn in [("extract", extract), ("price", price),
                     ("approve", approve), ("issue_po", issue_po),
                     ("notify", notify)]:
        g.node(name, fn)
    g.edge("extract", "price").edge("price", "approve")
    g.route("approve", lambda s: "issue_po" if s["approved"] else END)
    g.edge("issue_po", "notify")
    return g

def run_plain(request, thread, erp, mail, manager, fault):
    # today: one function, local variables, the worker waits
    s = mock_llm_extract(request); fault("extract")
    vendor, unit = CATALOG[s["item"]]; fault("price")
    amount = unit * s["qty"]
    if amount > LIMIT:
        mail.send("manager", f"approve {thread} ${amount:,}")
        if not manager(thread)["ok"]: return None
    fault("approve")
    po = erp.create_po(vendor, s["item"], s["qty"], amount)
    fault("issue_po")
    mail.send(vendor, f"{po}: {s['qty']} {s['item']}"); fault("notify")
    return po
