"""Scenario 01, 4.5 debugging exercise: after the help desk moved to a
prebuilt tool-calling agent, some questions stop with a recursion-limit
error after 25 steps. Seeded replay of 2,000 questions. The model is a
mock with a fixed policy: on an empty search it rephrases and searches
again with probability 0.95. Run: python3 debug_recursion.py
"""
import random

LIMIT, PRICE = 25, 0.012
NO_DOC = 0.08               # questions the docs do not answer [A]


def ask(rnd, fixed, stop=2):
    has_doc = rnd.random() > NO_DOC
    steps, empty, log = 1, 0, []                 # first model call
    while True:
        steps += 1                               # tool call + model
        found = has_doc and rnd.random() < 0.7
        if found:
            log.append("search -> 3 passages")
            return steps, "answer", log, has_doc
        empty += 1
        log.append('search -> ""' if not fixed else
                   'search -> {"found": false}')
        if fixed and empty >= stop:
            return steps + 1, "not in docs", log, has_doc
        if not fixed and rnd.random() > 0.95:
            return steps + 1, "answer, no source", log, has_doc
        if steps >= LIMIT:
            return steps, "GraphRecursionError", log, has_doc


def replay(fixed, n=2000, seed=12, stop=2):
    rnd, out = random.Random(seed), {}
    calls, sample = 0, None
    for i in range(n):
        steps, end, log, has_doc = ask(rnd, fixed, stop)
        out[end] = out.get(end, 0) + 1
        if end == "not in docs" and has_doc:
            out["  of which the docs had it"] = \
                out.get("  of which the docs had it", 0) + 1
        calls += steps
        if end == "GraphRecursionError" and sample is None:
            sample = (i, log)
    return out, calls, sample


if __name__ == "__main__":
    for fixed, stop in ((False, 0), (True, 2), (True, 3)):
        out, calls, sample = replay(fixed, stop=stop)
        name = f"fixed: found flag + stop after {stop} empty searches" \
            if fixed else "release 1.3: empty string, no stop rule"
        print(name)
        for k, v in sorted(out.items(), key=lambda kv: -kv[1]):
            print(f"   {k:<22}{v:>6}")
        print(f"   model calls {calls:,} (${calls * PRICE:,.2f}); "
              f"per question {calls / 2000:.2f}")
        if sample:
            i, log = sample
            print(f"   q-{i:04d}: " + " | ".join(log[:3]) + f" ... x{len(log)}"
                  f" -> GraphRecursionError: limit of {LIMIT} reached")
        print()
