"""Step 5.7: the same seven requests through three designs. Every
candidate, template-made or model-made, goes through the same gate."""
from site47 import RUNNING, IPAM, INTENTS, MORE
from mock_model import MockConfigModel
from pipeline import run_intent
from templates import MockSlotModel, render
from validate import check

def by_template(it, slots):
    choice = slots.pick(it)
    if choice is None:
        return "no template", 1
    cand = render(RUNNING, choice)
    errs = [f for f in check(RUNNING, cand, it, IPAM)[1]
            if f[1] == "ERROR"]
    return ("ready" if not errs else "blocked"), 1

def by_llm(it, model):
    before = len(model.calls)
    r = run_intent(it, model, RUNNING, IPAM, log=lambda m: None)
    return r["verdict"], len(model.calls) - before

def by_router(it, slots, model):
    verdict, n = by_template(it, slots)
    if verdict != "no template":
        return verdict, n
    v, m = by_llm(it, model)
    return v, n + m            # the miss cost one call too

rows, tot = [], {}
slots_t, slots_r = MockSlotModel(), MockSlotModel()
llm_l, llm_r = MockConfigModel(), MockConfigModel()
for it in INTENTS + MORE:
    res = [by_template(it, slots_t), by_llm(it, llm_l),
           by_router(it, slots_r, llm_r)]
    rows.append((it["id"], res))
    for i, (v, n) in enumerate(res):
        ok, calls = tot.get(i, (0, 0))
        tot[i] = (ok + (v == "ready"), calls + n)

print(f"{'req':4}{'templates':>18}{'LLM + gate':>18}{'router':>18}")
for rid, res in rows:
    print(f"{rid:4}" + "".join(f"{v:>14} {n:>2}c" for v, n in res))
print(f"{'all':4}" + "".join(f"{f'{ok}/7 ready':>14} {c:>2}c"
                              for ok, c in tot.values()))
