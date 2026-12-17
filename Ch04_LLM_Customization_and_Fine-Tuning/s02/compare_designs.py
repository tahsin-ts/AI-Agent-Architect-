# 5.7: the audit (5.3) against an LLM relabelling every row, and an LLM plus review of its disagreements.
# Same clean rows, same split, same tiny router. Costs are assumed [A]: reviewer 20 s a row at $30/hour,
# LLM $0.0006 a row (mocked). Label error is measured against the generator's true label.
from data import logs, golden, production
from clean import dedup
from split import decontaminate, group_split
from audit import relabel
from llm_label import MockLLM, llm_relabel, llm_then_review
from tinymodel import Router

L = logs(); G = golden(L); P = production()
base = dedup(L); base, _ = decontaminate(base, G)
review = lambda r: r["true"]
SEC, RATE = 20, 30

def run(name, fn):
    rows = [dict(r) for r in base]
    st = fn(rows)
    llm_usd = st.get("llm_calls", 0) * 0.0006
    hours = st["reviewed"] * SEC / 3600
    tr, dev = group_split(rows)
    m = Router().fit(tr)
    err = sum(r["tool"] != r["true"] for r in rows) / len(rows)
    v = [r for r in rows if r["vague"]]
    verr = sum(r["tool"] != r["true"] for r in v) / len(v)
    print(f"{name:<34}{err:>8.1%}{verr:>8.1%}{st['reviewed']:>7}{hours:>7.1f}"
          f"{llm_usd + hours * RATE:>9.2f}{m.accuracy(G):>8.1%}{m.accuracy(P):>8.1%}")

print(f"{'labels from':<34}{'err':>8}{'vague':>8}{'rows':>7}{'hours':>7}{'$':>9}{'golden':>8}{'prod':>8}")
run("A old router, no fix", lambda rows: {"reviewed": 0})
run("B audit: sample + slices + CV", lambda rows: relabel(rows, review))
run("C LLM relabels every row", lambda rows: llm_relabel(rows, MockLLM()))
run("D LLM, people check disagreements", lambda rows: llm_then_review(rows, MockLLM(), review))
print(f"rows {len(base)}, of which vague {sum(r['vague'] for r in base)}")
rows = [dict(r) for r in base]; llm = MockLLM()
both = sum(1 for r in rows if r["tool"] != r["true"] and llm.label(r) == r["tool"])
print(f"D misses rows where the LLM repeats the old wrong label: {both}")
for n in (1453, 14530, 145300):
    b = 948 / 1453 * n * SEC / 3600 * RATE
    d = n * 0.0006 + 418 / 1453 * n * SEC / 3600 * RATE
    print(f"at {n:>7,} rows: audit ~${b:>9,.0f}   LLM+review ~${d:>9,.0f}")
