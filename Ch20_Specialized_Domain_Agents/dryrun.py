# Prints the values behind each dry run in Scenario 01 (not a listing).
import json, random, os
from decimal import Decimal as D
from ledger import load_filing, calc, METRICS
from claims import extract
from verify import verify, Cite, sentences, phrase_period
from guard import check, apply
from resilience import Breaker, RetryBudget, call, Transient
from mock_llm import MockLLM, SimClock
from nightlib import guards
from sim import make_filing
import structured, desk

print("== Q2 ledger")
rows = [("revenue", "Q3_26", 412_600), ("revenue", "Q3_25", 380_000), ("revenue", "YTD_26", 1_190_000),
        ("cogs", "Q3_26", 250_000), ("operating_income", "Q3_26", 41_000), ("net_income", "Q3_26", 30_000)]
F = load_filing(rows, "thousands")
for f in F.values(): print(" ", f.fid, f.metric, f.period, f"{f.value:,}")
for m in ("gross_margin", "revenue_growth_yoy"):
    v, used = calc(METRICS[m][0], F); print(" ", m, METRICS[m][0], "->", round(v, 4), used)
try: calc("revenue.Q4_26 / 2", F)
except ValueError as e: print("  revenue.Q4_26 ->", e)

print("== Q3a claims")
for c in extract("Revenue was $412.6 billion [F1], up 8.6% [M1] and 30 bps; 2026 had 14 stores."):
    print(" ", c)

print("== Q3b verify")
cites = {"F1": Cite(D(412_600_000), "usd", "Q3_26", "revenue"), "F3": Cite(D(1_190_000_000), "usd", "YTD_26", "revenue")}
text = ("Third-quarter revenue was $412.6 billion [F1]. Third-quarter revenue was $1.19 billion [F3]. "
        "Revenue was about $41 million.")
for n, s in enumerate(sentences(text), 1): print(" ", n, phrase_period(s), "|", s)
for p in verify(text, cites): print("  problem", p)

print("== Q4 guard")
t = ("Revenue rose 8.6%. The company expects margins to improve. Margins will improve next year. "
     "We rate the stock a Buy with a price target of $90.")
for n, s in enumerate(sentences(t), 1): print(" ", n, s)
print("  check:", check(t)); print("  kept:", apply(t)[0])

print("== Q5a call(): timeout, 429, ok")
c = SimClock(); llm = MockLLM(seed=3, script=["timeout", "429", None], clock=c)
g = guards(c, random.Random(1)); notes = []
out = call(lambda timeout: llm.pick(1, timeout), **g, note=notes.append)
print("  notes:", notes); print("  t =", round(c(), 2), "s, budget firsts/retries:", g["budget"].firsts, g["budget"].retries,
      "breaker fails:", g["breaker"].fails); print("  reply:", out)

print("== Q5c write_sentence for sentence 2 (bad JSON, then wrong metric, then ok)")
c = SimClock(); llm = MockLLM(seed=3, clock=c); facts = make_filing(random.Random(7))
replies = [json.dumps({"text": "Revenue growth from the third quarter a year ago was {v}.", "tool": "compute_metric", "name": "revenue_growth_yoy"}),
           json.dumps({"text": "Revenue growth from the third quarter a year ago was {v}.", "tool": "compute_metric", "name": "gross_margin"}),
           '{"text": "Revenue growth from the third quarter a year ago was {v}.", "tool": "comp']
llm.pick = lambda n, timeout: replies.pop()
text, why = desk.write_sentence(llm, 2, facts, guards(c, random.Random(1)))
for w in why: print("  ", w)
print("  ->", text)
print("  facts:", {k: f"{v.value:,}" for k, v in facts.items()})

print("== structured: one slot fails, re-asked")
c = SimClock(); llm = MockLLM(seed=3, clock=c)
first = True
def fill(todo, timeout=10.0):
    global first
    llm.calls += 1
    s = {str(n): structured_slot(n) for n in todo}
    if first: s["4"] = {"tool": "get_fact", "metric": "operating_income", "period": "YTD_26"}; first = False
    return json.dumps({"slots": s})
from sim import PLAN
def structured_slot(n):
    k = PLAN[n - 1][1]
    return {"tool": "get_fact", "metric": k[1], "period": k[2]} if k[0] == "F" else {"tool": "compute_metric", "name": k[1]}
llm.fill = fill
body, log = structured.draft(llm, facts, guards(c, random.Random(1)))
print("  log:", log, "calls:", llm.calls); print("  ", body[:120], "...")
