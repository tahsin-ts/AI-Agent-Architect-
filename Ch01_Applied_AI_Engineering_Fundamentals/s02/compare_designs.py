# Step 5.7 runner: the cascade (with tonight's retrain) against the cheap all-LLM design on the same notes.
# Both LLMs are mocks (mock_llm.py, cheap_llm.py). Synthetic notes repeat more than real free text does,
# so cost is also shown at an assumed real repeat rate. A wrong label costs a person's re-route [A].
from notes import TRAIN, TEST, NEWCARRIER
from classic import NaiveBayes
from cascade import run, route, VOLUME
from retrain import distil
from cheap_llm import CachedLLM, short_classify, SHORT
import mock_llm

REAL_REPEAT = 0.35        # [A] share of a week of real notes that repeat after removing ref numbers
REROUTE = 0.40            # [A] $ of staff time to notice and re-route one wrong label

def acc(rows, f):
    return sum(f(n) == n["label"] for n in rows) / len(rows)

if __name__ == "__main__":
    nb, *_ = distil(TRAIN, NEWCARRIER[:150], TEST)
    later = NEWCARRIER[150:]
    mix = TEST + later[:80]
    a_acc, a_share, a_note = run(mix, nb)
    c = CachedLLM()
    b_acc = acc(mix, c.label)
    hit = 1 - c.calls / len(mix)
    per_call = sum(mock_llm.cost(n, SHORT) for n in mix) / len(mix)
    print("same 880 notes (800 held-out + 80 C41), both after week 1")
    print(f"A cascade        acc {a_acc:.1%}  LLM share {a_share:.1%}  ${a_note * VOLUME:,.0f}/month"
          f"  ({a_note * VOLUME * (1 - REAL_REPEAT):,.0f} with a 35% cache)")
    print(f"B cheap all-LLM  acc {b_acc:.1%}  cache hits here {hit:.1%}  ${c.spend / len(mix) * VOLUME:,.0f}/month"
          f" at that hit rate; ${per_call * VOLUME * (1 - REAL_REPEAT):,.0f}/month at {REAL_REPEAT:.0%} [A]")
    amb = [n for n in TEST if n["ambiguous"]]
    print(f"two-cause notes (n={len(amb)}): A {acc(amb, lambda n: route(n, nb)[0]):.1%},"
          f" B {acc(amb, short_classify):.1%}")
    print(f"C41 notes (n={len(later)}): A {run(later, nb)[0]:.1%}, B {acc(later, short_classify):.1%}")
    gap = (a_acc - b_acc) * VOLUME
    print(f"extra wrong labels with B: {gap:,.0f}/month x ${REROUTE} = ${gap * REROUTE:,.0f}/month [A]")
    print(f"notes that wait for the provider: A {a_share:.1%}, B {1 - REAL_REPEAT:.0%} [A]"
          f" ({mock_llm.LATENCY_MS} ms each, assumed)")
    print(f"notes hit by a provider outage: A {a_share:.1%} (NB fallback), B {1 - REAL_REPEAT:.0%} (no model to fall back on)")
    print("dry run, B on four notes:")
    d = CachedLLM()
    for n in [TEST[0], TEST[0], NEWCARRIER[150], NEWCARRIER[151]]:
        got = d.label(n)
        print(f"  {n['text']!r:<34} key {__import__('prod_labeler').norm(n['text'])!r:<24} -> {got:<8}"
              f" gold {n['label']:<8} calls {d.calls} spend ${d.spend:.5f}")
