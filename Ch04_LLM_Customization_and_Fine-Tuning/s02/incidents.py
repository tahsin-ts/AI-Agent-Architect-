# Step 5.5: five incidents from the first month of weekly builds,
# replayed on the first pipeline (clean + split + audit, as built in
# 5.1-5.3) and on prod_pipeline.build(). Same seeded data each run.
import json, random
import clean, split
from data import logs, golden, TOOLS
import prod_pipeline as pp

def base():
    L = logs()
    for i, r in enumerate(L): r["id"] = i
    return L, golden(L)

def first_build(batch, evals, reviews):
    """The pipeline before the incidents: narrow PII patterns, the
    eval set found by its name, review labels taken as typed."""
    rows = clean.dedup(batch)
    rows, _ = split.decontaminate(rows, evals.get("golden", []))
    by_id = {r["id"]: r for r in rows}
    for rid, tool in reviews:
        if rid in by_id: by_id[rid]["tool"] = tool
    train, dev = split.group_split(rows)
    return train, dev, [pp.to_chat(r) for r in train]

def new_market(L, rng):
    out = []
    for r in L:
        r = dict(r)
        if not r["customer"].startswith("API") and rng.random() < .04:
            k = rng.randint(1000, 9999)
            r["text"] += rng.choice([f" call me on +44 7700 90{k}",
                                     f" or (020) 7946 {k}",
                                     f" mail jo.k+{k}@post.co.uk"])
        out.append(r)
    return out

def edited_copies(L, rng, n=40):
    picks = rng.sample([r for r in L if len(r["text"]) > 70], n)
    return [dict(r, text=r["text"] + " please") for r in picks]

def pii_lines(lines):
    return sum(pp.scrub(json.loads(l)["messages"][1]["content"])
               != json.loads(l)["messages"][1]["content"] for l in lines)

def run(name, batch, evals, reviews, state):
    tr, dev, lines = first_build(batch, evals, reviews)
    bad = sum(json.loads(json.loads(l)["messages"][2]["content"])
              ["tool"] not in TOOLS for l in lines)
    longest = max(len(l) for l in lines)
    print(f"== {name}")
    print(f"   first pipeline: train {len(tr)}, PII lines "
          f"{pii_lines(lines)}, bad tool names {bad}, longest line "
          f"{longest:,} chars, eval copies kept "
          f"{eval_kept(tr, evals)}")
    try:
        res = pp.build(batch, evals, reviews, state, log=lambda m: print("   prod:", m))
        if res:
            print(f"   prod: PII lines {pii_lines(res[2])}, eval copies kept {eval_kept(res[0], evals)}")
    except pp.BuildStopped as e:
        print(f"   prod: STOPPED ({e})")

def eval_kept(train, evals):
    gold = [clean.shingles(g["text"]) for v in evals.values() for g in v]
    return sum(any(clean.jaccard(clean.shingles(r["text"]), g) >= .9 for g in gold) for r in train)

if __name__ == "__main__":
    rng = random.Random(41)
    L, G = base()
    run("1 new market: +44 phones, dotted emails", new_market(L, rng), {"golden": G}, [], {})
    st = {}
    pp.build(L, {"golden": G}, [], st, log=lambda m: None)
    run("2a scheduler retry: the same export built again", L, {"golden": G}, [], st)
    run("2b export job died: a third of the rows arrived", L[:900], {"golden": G}, [], dict(st, built=set()))
    reviews = [(r["id"], r["true"]) for r in L if r["tool"] != r["true"]][:275]
    messy = [(i, t.replace("_", " ").title() if k % 7 == 0 else t + " " if k % 11 == 0 else t)
             for k, (i, t) in enumerate(reviews)]
    messy[5] = (messy[5][0], "refund"); messy[9] = (messy[9][0], "refnd_status")
    run("3 reviewer CSV: case, spaces and two unknown names", L, {"golden": G}, messy, {})
    G2 = edited_copies(L, rng)
    run("4 eval set re-uploaded as golden_v2 with edited copies", L, {"golden": G, "golden_v2": G2}, [], {})
    huge = dict(L[3], id=99999, customer="C990", text="my parcel log: " + "ERR 504 at hub; " * 2600)
    run("5 a 41,600-char pasted log in one message", L + [huge], {"golden": G}, [], {})
