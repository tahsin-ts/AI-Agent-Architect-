# Dry runs for the Scenario 04 listings: one sample input each, traced on the mock model's clock.
import json
from model import TOKENS, MockModel
from sse import event, SSE_HEAD
from coalesce import coalesce, coalesce_buggy
from polling import poll_answer
import stream_store

T = [(MockModel.FIRST_TOKEN_S + i * MockModel.PER_TOKEN_S, t) for i, t in enumerate(TOKENS)]

def q1():
    print("== Q1 plan_stream: first three events ==")
    print(f" t=0.000 s  headers sent ({len(SSE_HEAD)} bytes)")
    for i in range(3):
        print(f" t={T[i][0]:.3f} s  {event(i + 1, 'token', T[i][1])!r}")
    print(f" t={T[-1][0]:.3f} s  last token; then {event(325, 'done', {'tokens': 324})!r}")

def q2():
    print("== Q2 buffering proxy, 16,384-byte block ==")
    total = len(SSE_HEAD)
    for i, (t, tok) in enumerate(T):
        total += len(event(i + 1, "token", tok))
        if i + 1 in (1, 100, 200, 324):
            print(f" token {i + 1:3} at {t:.3f} s: {total:6,} bytes in the proxy buffer, forwarded: 0")
    total += len(event(325, "done", {"tokens": 324}))
    print(f" upstream closes at ~{T[-1][0]:.2f} s: {total:,} bytes < 16,384, so the whole stream is sent then")

def q3():
    print("== Q3 drop after token 60, reconnect with Last-Event-ID: 60 ==")
    print(f" token 60 sent at {T[59][0]:.3f} s ({T[59][1]!r}); client gone, readers 1 -> 0, reaper sleeps 0.5 s")
    print(f" reconnect at {T[59][0] + 0.2:.3f} s: readers 0 -> 1; generation kept going, "
          f"toks now {sum(1 for t, _ in T if t <= T[59][0] + 0.2)}")
    print(f" loop sends ids 61..{sum(1 for t, _ in T if t <= T[59][0] + 0.2)} at once, first {TOKENS[60]!r}")
    print(f" reaper wakes at {T[59][0] + 0.5:.3f} s: readers 1 -> keeps the model running")

def q4():
    print("== Q4 queries ==")
    con, q = stream_store.load(), stream_store.queries()
    rows = con.execute(q["resume"], {"sid": "s0002", "last": 60}).fetchall()
    print(f" resume(s0002, last=60): {len(rows)} rows, first {rows[0]}, second {rows[1]}")
    ab = con.execute(q["abandoned"], {"now": stream_store.NOW}).fetchall()
    print(f" abandoned(now=86,400): {len(ab)} rows, first {ab[0]}")

def q5():
    print("== Q5 heartbeat during a 12 s tool call before token 41, heartbeat every 5 s ==")
    t40 = T[39][0]
    print(f" token 40 at {t40:.2f} s; quiet timer reset")
    for k in (1, 2):
        print(f" {t40 + 5 * k:.2f} s  no rows, quiet {5 * k - 5 * (k - 1):.0f} s >= 5 -> write ': ping'")
    print(f" {t40 + 12 + 0.018:.2f} s  token 41 {TOKENS[40]!r}; longest silence the LB sees 5.0 s < 10 s idle limit")

def debug():
    print("== 5.6 first four coalesced events ==")
    for name, fn in (("buggy", coalesce_buggy), ("fixed", coalesce)):
        print(f" {name}: {fn(T)[:4]}")

def alt():
    print("== 5.7 polling every 1 s ==")
    after = 0
    for k in range(1, 8):
        ready = [tok for at, tok in T if at <= k]
        r = poll_answer(ready, after)
        print(f" poll {k} at {k}.0 s: after={after:3} -> {len(r['tokens']):3} tokens, next={r['next']}")
        after = r["next"]

if __name__ == "__main__":
    for f in (q1, q2, q3, q4, q5, debug, alt):
        f(); print()
