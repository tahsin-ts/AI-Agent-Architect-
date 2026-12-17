# Step 5.7: SSE against short polling for one 324-token itinerary, on the simulated clock of the
# mock model (first token 0.45 s, 18 ms a token). Header size per HTTP exchange 420 bytes [A].
import json
from model import TOKENS, MockModel
from polling import run_polling
from sse import event

TIMED = [(MockModel.FIRST_TOKEN_S + i * MockModel.PER_TOKEN_S, t) for i, t in enumerate(TOKENS)]

def sse_row():
    body = sum(len(event(i + 1, "token", t)) for i, t in enumerate(TOKENS)) + len(event(325, "done", {}))
    return {"first_text_s": TIMED[0][0], "done_s": TIMED[-1][0], "polls": 1, "bytes": 420 + body,
            "late_by_s": 0.0}

if __name__ == "__main__":
    print(f"{'design':22} {'first text':>10} {'whole answer':>12} {'requests':>9} {'bytes':>8}")
    rows = [("SSE (Q1/Q3)", sse_row())] + [(f"poll every {e:g} s", run_polling(TIMED, e)) for e in (0.25, 1.0, 2.0)]
    for name, r in rows:
        print(f"{name:22} {r['first_text_s']:9.2f}s {r['done_s']:11.2f}s {r['polls']:9} {r['bytes']:8,}")
    peak = 14                                     # planner answers in flight at peak (Scenario 01) [S]
    print("\nserver reads per second at the planner's peak of 14 answers in flight [S]:")
    for name, r in rows:
        per_s = peak * r["polls"] / r["done_s"] if "poll" in name else peak * 324 / r["done_s"]
        what = "store reads" if "poll" in name else "events pushed"
        print(f"  {name:22} {per_s:7.0f} {what}")
