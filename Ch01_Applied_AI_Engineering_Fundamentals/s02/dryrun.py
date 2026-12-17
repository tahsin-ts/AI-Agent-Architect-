# Values for the dry-run tables in the book (Steps 5.1, 5.2, 5.5): real runs on real notes.
import math, random
from notes import TRAIN, TEST, NEWCARRIER
from classic import NaiveBayes, rules, tokens
from cascade import route, multi_clause
from incidents import fresh, stamp, unsure, NB
import mock_llm

nb = NaiveBayes().fit(TRAIN)
print("Q1 · naive Bayes, step by step")
print("   train:", nb.n, "notes; prior", dict(nb.prior), "; vocab", len(nb.vocab))
n = next(x for x in TEST if x["text"].startswith("carton torn open"))
print("   note:", repr(n["text"]), "gold", n["label"])
print("   rules ->", rules(n["text"]))
tk = tokens(n["text"]); print("   tokens:", tk, "; known:", [t for t in tk if t in nb.vocab])
sc = nb.scores(n["text"]); top = max(sc.values())
for lab in sorted(sc, key=sc.get, reverse=True):
    print(f"   {lab:<8} log score {sc[lab]:8.2f}  exp(s - top) {math.exp(sc[lab] - top):.6f}")
print("   predict ->", nb.predict(n["text"]))
print("   rules on 'snow delay, customs hold':", rules("snow delay, customs hold"), "; on 'customs hold':", rules("customs hold"))
print("Q2 · route() on three notes")
amb = next(x for x in TEST if x["ambiguous"])
for x in [n, amb, NEWCARRIER[0]]:
    lab, conf = nb.predict(x["text"])
    print(f"   {x['text']!r}: nb {lab} {conf:.4f}; multi {multi_clause(x['text'])}; route -> {route(x, nb)[:2]}; gold {x['label']}; LLM $ {mock_llm.cost(x):.6f}")
print("Q5b · label() on one unsure C41 note, then the same code with a new ref number")
lb, prov, clock = fresh()
x = stamp(unsure(NEWCARRIER))[0]
print("   note", x["id"], repr(x["text"]), "nb", NB.predict(x["text"]), "gold", x["label"])
print("   raw answer attempt 1:", repr(mock_llm.complete(x, 1)))
print("   ->", lb.label(x), lb.db.execute("SELECT label, route, source, confidence, cost_usd FROM labels").fetchall(), "calls", prov.calls, f"t={clock.now():.2f}")
y = dict(x, id="N299999", text=x["text"].split(" ref ")[0] + " ref 1111")
print("   ", repr(y["text"]), "->", lb.label(y), "calls", prov.calls, "cache", dict(lb.stats))
print("   again", x["id"], "->", lb.label(x), "calls", prov.calls)
print("   bucket tokens left:", round(lb.bucket.tokens, 2))
