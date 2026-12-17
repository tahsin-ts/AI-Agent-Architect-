# Values for the dry-run tables in the book (Steps 5.1-5.8): real runs on the real seeded data.
import json
from data import logs, golden, TOOLS
import clean, split, audit
from clean import shingles, jaccard, skeleton
import prod_pipeline as pp

L = logs(); G = golden(L)
for i, r in enumerate(L): r["id"] = i
print("Q1 · dedup on four rows")
a = next(r for r in L if r["customer"] == "C000")
four = [a, dict(a, text=a["text"].replace(a["tracking"], "KF999999")),
        dict(a, text=a["text"] + " thx"), L[40]]
for r in four: print("   text:", repr(r["text"][:70]), "| skeleton:", repr(skeleton(r["text"])[:50]))
s0, s2 = shingles(four[0]["text"]), shingles(four[2]["text"])
print(f"   shingles row0 {len(s0)}, row2 {len(s2)}, shared {len(s0 & s2)}, union {len(s0 | s2)}, J={jaccard(s0, s2):.3f}")
print("   kept:", len(clean.dedup(four)))
print("Q2 · split")
for c in ("C000", "C001", "C017", "API01"):
    print(f"   {c}: customer_key {split.customer_key(c)} -> {'dev' if split.customer_key(c) < 15 and not c.startswith('API') else 'train'}")
g = G[-1]; hit = max(clean.dedup(L), key=lambda r: jaccard(r["_sh"], shingles(g["text"])))
print("   golden item:", repr(g["text"][:60]), "| best train match J =", f"{jaccard(hit['_sh'], shingles(g['text'])):.3f}")
print("Q3 · audit")
rows = clean.dedup(L); rows, _ = split.decontaminate(rows, G)
ag = audit.sample_agreement(rows, lambda r: r["true"])
print("   agreement:", {t: round(v, 3) for t, v in ag.items()})
fl = audit.cv_flags(rows); print("   cv flags", len(fl))
for r in fl[:3]: print("     ", repr(r["text"][:50]), "stored", r["tool"], "true", r["true"])
print("Q5 · scrub and gates")
for t in ["call me on +44 7700 905512", "or (020) 7946 3310", "mail jo.k+2231@post.co.uk", "KF123456 on 2024-01-12"]:
    print(f"   {t!r} -> {pp.scrub(t)!r}")
print("   manifest of logs:", pp.manifest(L), "; reversed:", pp.manifest(L[::-1]))
for t in ["Refund Status ", "refund_status ", "refund", "refnd_status"]:
    n = t.strip().lower().replace(" ", "_"); print(f"   review name {t!r} -> {n!r} {'ok' if n in TOOLS else 'REJECT'}")
print("5.7 · four rows through design D (llm_then_review)")
from llm_label import MockLLM
llm = MockLLM()
picks = [next(r for r in rows if not r["vague"] and r["tool"] == r["true"]),
         next(r for r in rows if not r["vague"] and r["tool"] != r["true"]),
         next(r for r in rows if r["vague"] and r["tool"] == r["true"]),
         next(r for r in rows if r["vague"] and r["tool"] != r["true"])]
for r in picks:
    ans = llm.label(r)
    print(f"   {r['text'][:44]!r} vague={r['vague']} stored={r['tool']} llm={ans} true={r['true']} "
          f"-> {'review' if ans != r['tool'] else 'accept'}")
