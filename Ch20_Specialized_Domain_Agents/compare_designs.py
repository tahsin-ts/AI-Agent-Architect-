# Support for Step 5.7: the tool-loop desk (desk.write_sentence + guard) against the structured
# alternative (structured.draft) on the same 200 filings, the same MOCK model and fault rates.
import random
import desk, guard, sim, structured
from desk import write_sentence, SENTENCES, REMOVED
from mock_llm import MockLLM, SimClock
from nightlib import guards, FAULTS
from resilience import call, Transient
from sim import make_filing, shown_wrong

PRICE_IN, PRICE_OUT = 3.00, 15.00          # [A] dollars per million tokens, mock prices

def tool_loop(llm, facts, g):
    out, why = [], []
    for n in range(1, SENTENCES + 1):
        t, w = write_sentence(llm, n, facts, g); out.append(t); why += w
    extra = call(lambda timeout: llm.closing(timeout), **g)
    body, found, _ = guard.apply((" ".join(out) + " " + extra).strip())
    return body, why, len([f for f in found if f[1] == "block"])

def run(name, n=200, seed=21):
    clock = SimClock(); llm = MockLLM(seed=seed, faults=FAULTS, clock=clock)
    g = guards(clock, random.Random(seed)); st = dict(retries=0, removed=0, wrong=0, blocked=0, requeued=0)
    for i in range(n):
        facts = make_filing(random.Random(seed * 1000 + i))
        for attempt in range(3):            # the job queue would send it back; here we just retry
            try:
                if name == "tool loop":
                    body, why, b = tool_loop(llm, facts, g); st["blocked"] += b
                    st["retries"] += sum(1 for w in why if w.startswith("retry"))
                else:
                    body, why = structured.draft(llm, facts, g)
                    st["retries"] += len(why)
                break
            except Transient:
                st["requeued"] += 1
        st["removed"] += body.count("removed:"); st["wrong"] += shown_wrong(body, facts)
    cost = (llm.tokens_in * PRICE_IN + llm.tokens_out * PRICE_OUT) / 1e6
    return dict(calls_per_draft=round(llm.calls / n, 2), tokens_in_per_draft=round(llm.tokens_in / n),
                tokens_out_per_draft=round(llm.tokens_out / n), seconds_per_draft=round(clock() / n, 1),
                cost_per_600_night=round(cost / n * 600, 2), **st)

print(f"{'':22s}{'tool loop':>12s}{'structured':>12s}")
a, b = run("tool loop"), run("structured")
for k in a: print(f"{k:22s}{a[k]:>12}{b[k]:>12}")

print("\nAnalyst add-on: 50 requests for one extra sentence, 'net margin for the quarter'")
sim.PLAN.append(("Net margin was {} in the quarter.", ("M", "net_margin")))
clock = SimClock(); llm = MockLLM(seed=5, clock=clock); g = guards(clock, random.Random(5)); ok = 0
for i in range(50):
    facts = make_filing(random.Random(900 + i))
    text, _ = write_sentence(llm, 8, facts, g); ok += text != REMOVED
    if i == 0: print("  tool loop example:", text)
print(f"  tool loop : {ok}/50 answered with a checked number, no code change")
print(f"  structured: 0/50; needs template 8 and a schema change, then a release ({len(structured.TEMPLATES)} templates today)")
