"""Scenario 01, Step 4.5: release 2.3 counted new PAGES as progress,
so the saturation rule never fired. Seeded simulation [S] of the
same 120 questions as calc_planning.py."""
import random
from calc_planning import question, SEARCH_USD, USD_IN, USD_OUT, OUT_TOK

def job(parts, rng, count, log=None, budget=5, per_round=4):
    have = [0] * len(parts)
    empty = [0] * len(parts)
    open_ = set(range(len(parts)))
    searches = rounds = 0
    stops = {}
    while open_ and searches < 60:
        rounds += 1
        for i in sorted(open_):
            pages = claims = 0
            for _ in range(per_round):
                searches += 1
                pages += rng.random() < 0.9      # a URL not seen yet
                claims += rng.random() < parts[i]["q"]
            have[i] += claims
            new = pages if count == "pages" else claims
            empty[i] = 0 if new else empty[i] + 1
            if log is not None and i == 0:
                log.append(f"round={rounds} sub=Q1 new_pages={pages} "
                           f"new_claims={claims} have={have[i]}/"
                           f"{parts[i]['need']} empty_rounds={empty[i]}")
            why = ("criteria" if have[i] >= parts[i]["need"] else
                   "saturated" if empty[i] >= 2 else
                   "budget" if rounds >= budget else None)
            if why:
                open_.discard(i)
                stops[why] = stops.get(why, 0) + 1
    if open_:
        stops["job_limit"] = stops.get("job_limit", 0) + len(open_)
    return searches, stops

def run(count):
    qrng, rng = random.Random(191), random.Random(7)
    tot, stops = 0, {}
    for q in [question(qrng) for _ in range(120)]:
        s, st = job(q, rng, count)
        tot += s
        for k, v in st.items():
            stops[k] = stops.get(k, 0) + v
    return tot / 120, stops

if __name__ == "__main__":
    hard = [{"q": 0.0, "need": 2}, {"q": 0.5, "need": 2}]
    for count in ("pages", "claims"):
        log = []
        job(hard, random.Random(5), count, log)
        tag = "v2.3 counts pages" if count == "pages" \
            else "v2.4 counts claims"
        print(f"== {tag}: one trace, Q1 has no answer on the web")
        for line in log:
            print("  " + line)
        s, st = run(count)
        usd = s * (SEARCH_USD + 4_000 * USD_IN + OUT_TOK * USD_OUT)
        print(f"  120 questions: {s:.1f} searches/job, "
              f"${usd:.2f}/job in searches + extract calls")
        print(f"  stop reasons: {dict(sorted(st.items()))}")
