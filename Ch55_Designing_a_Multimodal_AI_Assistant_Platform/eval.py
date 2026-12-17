# The 11-question gold set: first assistant against the v2 one.
import time
from corpus import DOCS
from ingest import Store
from questions import QUESTIONS
import baseline, rag

def run():
    store = Store()
    for d in DOCS:
        store.ingest(d)
    wins = baseline.windows()
    rows, score = [], {"base": [0, 0, 0], "v2": [0, 0, 0]}
    times = []
    for q in QUESTIONS:
        b = baseline.ask(q, wins)
        t = time.perf_counter()
        r = rag.answer(store, q)
        times.append(time.perf_counter() - t)
        v = r.get("answer") or "REFUSE"
        row = [q["id"], q["kind"]]
        for name, ans, hits in (("base", b["answer"], b["hits"]),
                                ("v2", v, r.get("hits", []))):
            ok = ans == q["gold"]
            wrong = not ok and ans not in ("REFUSE", "not found")
            hit = any(c.page == q["page"] for c in hits)
            s = score[name]
            s[0] += ok; s[1] += wrong; s[2] += hit
            row.append(("ok    " if ok else "WRONG " if wrong
                        else "refuse") + " " + ans)
        rows.append(row)
    return rows, score, times, store

if __name__ == "__main__":
    rows, score, times, store = run()
    print(f"{'id':<4}{'needs':<16}{'first assistant':<40}v2 assistant")
    for r in rows:
        print(f"{r[0]:<4}{r[1]:<16}{r[2]:<40}{r[3]}")
    n = len(QUESTIONS)
    for k, (c, w, h) in score.items():
        print(f"{k:<5} correct {c}/{n}  confident wrong {w}  "
              f"right page in top k: {h}/{n - 1}")
    print(f"v2 ask: {sum(times) / len(times) * 1000:.2f} ms average "
          f"over {n} questions, {len(store.live())} live chunks")
    for q in QUESTIONS:
        r = rag.answer(store, q)
        if r["status"] != "answered":
            print(f"{q['id']} refused: {r['why']}")
