# Search (Step 5.2) against whole-manual-in-prompt (Step 5.7):
# answers, prompt size and cost on the gold set, then on a long
# manual where the prompt budget cuts pages off.
import copy
from corpus import DOCS, AH200, manual, text
from ingest import Store
from questions import QUESTIONS
import longctx, rag

PRICE = 3.00                  # [A] dollars per million input tokens
PER_DAY = 25_000              # [D] questions a day (Scenario 1)

def run(store, qs):
    rows = []
    for q in qs:
        r = rag.answer(store, q)
        l = longctx.answer(store, q)
        rt = sum(longctx.TOKENS(c.text) for c in r.get("hits", []))
        rows.append((q["id"], r.get("answer") or "REFUSE", rt,
                     l.get("answer") or "REFUSE", l.get("tokens", 0),
                     l.get("cut", 0)))
    return rows

def fat_manual(pages=900):
    """A long AH-200 manual: 900 filler pages, data at the end."""
    doc = copy.deepcopy(AH200)
    body = ("Inspect the coil, the drain pan and the cabinet seals. "
            "Record readings on the service sheet. ") * 30
    filler = [{"model": "AH-200", "page": 100 + i, "scanned": False,
               "elements": [text(f"Maintenance task {i}", body)]}
              for i in range(pages)]
    for p in doc["pages"]:
        p["page"] += 1000             # data pages move to the back
    doc["pages"] = filler + doc["pages"]
    return doc

if __name__ == "__main__":
    s = Store()
    for d in DOCS:
        s.ingest(d)
    rows = run(s, QUESTIONS)
    print(f"{'id':<4}{'search':<18}{'tok':>5}  {'whole manual':<18}"
          f"{'tok':>6}")
    for i, a, t, b, u, _ in rows:
        print(f"{i:<4}{a[:17]:<18}{t:>5}  {b[:17]:<18}{u:>6}")
    for name, k, col in (("search", 1, 2), ("whole manual", 3, 4)):
        ok = sum(r[k] == q["gold"] for r, q in zip(rows, QUESTIONS))
        avg = sum(r[col] for r in rows) / len(rows)
        cost = avg * PRICE / 1e6 * PER_DAY
        print(f"{name:<13} correct {ok}/11  avg prompt {avg:,.0f} "
              f"tokens  ${cost:,.2f} a day [D]")
    big = Store()
    big.ingest(DOCS[0])
    big.ingest(fat_manual())
    qs = [q for q in QUESTIONS if q["id"] in ("Q1", "Q8", "Q10")]
    qs[2] = dict(qs[2], text="fan motor capacitor for the AH-200",
                 voice=None, gold="5 uF")
    print("-- AH-200 manual grown to 905 pages, budget 128k tokens")
    for i, a, t, b, u, cut in run(big, qs):
        print(f"{i:<4} search {a:<7} ({t} tok)   whole manual "
              f"{b:<7} ({u:,} tok, {cut} chunks cut)")
    pages, per_page = 150, 500        # [A] a real manual
    whole = pages * per_page
    search_tok = 4 * 150 + 1_000      # [S] 4 chunks + instructions
    for name, tok in (("whole manual", whole), ("search", search_tok)):
        c = tok * PRICE / 1e6
        print(f"-- real size, {name}: {tok:,} tokens a question, "
              f"${c:.4f} each, ${c * PER_DAY:,.0f} a day [D]")
