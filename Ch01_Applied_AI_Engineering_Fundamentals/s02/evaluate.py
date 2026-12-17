# Step 5.1-5.2 and Step 7 runner: every option on the same 800 held-out notes, the threshold sweep,
# the hard slices, the new carrier and the month mix. The LLM is the mock in mock_llm.py.
import sys, time
from notes import TRAIN, TEST, NEWCARRIER
from classic import rules, NaiveBayes
from cascade import run, monthly, sweep
import mock_llm

nb = NaiveBayes().fit(TRAIN)

def show(name, acc, share, per_note):
    print(f"{name:<22} acc {acc:6.1%}  LLM share {share:6.1%}  ${monthly(per_note):>8,.0f}/month")

def acc(rows, f):
    return sum(f(n) == n["label"] for n in rows) / len(rows)

def all_llm(rows):
    return acc(rows, mock_llm.classify), 1.0, sum(map(mock_llm.cost, rows)) / len(rows)

def baselines():
    show("all notes to LLM", *all_llm(TEST))
    fired = [n for n in TEST if rules(n["text"])]
    one = [n for n in fired if not n["ambiguous"]]
    rule = lambda n: rules(n["text"])
    print(f"{'keyword rules':<22} fire on {len(fired) / len(TEST):.1%}; precision {acc(fired, rule):.1%}"
          f" ({acc(one, rule):.1%} on one-cause notes)")
    t0 = time.perf_counter(); a = acc(TEST, lambda n: nb.predict(n["text"])[0])
    ms = (time.perf_counter() - t0) * 1000 / len(TEST)
    show("naive Bayes alone", a, 0.0, 0.0)
    print(f"  {ms:.3f} ms a note on one CPU core; the LLM is assumed at {mock_llm.LATENCY_MS} ms")

def cascade_report():
    print("cascade on the 800 held-out notes, by confidence threshold:")
    for th, *r in sweep(TEST, nb):
        show(f"  threshold {th:.2f}", *r)
    seen = {n["text"] for n in TRAIN}; new = [n for n in TEST if n["text"] not in seen]
    print(f"{len(TEST) - len(new)} of 800 test notes repeat a training note word for word;"
          f" on the other {len(new)}:")
    show("  cascade 0.95", *run(new, nb))
    show("  all notes to LLM", *all_llm(new))
    amb = [n for n in TEST if n["ambiguous"]]
    print(f"two-cause notes (n={len(amb)}): NB {acc(amb, lambda n: nb.predict(n['text'])[0]):.1%},"
          f" LLM {acc(amb, mock_llm.classify):.1%}")
    print("new carrier C41, 300 notes in status codes:")
    show("  naive Bayes alone", acc(NEWCARRIER, lambda n: nb.predict(n["text"])[0]), 0.0, 0.0)
    show("  cascade 0.95", *run(NEWCARRIER, nb))
    mix = TEST + NEWCARRIER[:80]           # assume the new carrier sends 10% of notes
    show("month mix, cascade", *run(mix, nb))
    show("month mix, all LLM", *all_llm(mix))

if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part in ("baselines", "all"): baselines()
    if part in ("cascade", "all"): cascade_report()
