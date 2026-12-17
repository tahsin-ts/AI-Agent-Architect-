# Runs the production path (Q5a-Q5d) through the four launch-week incidents. Mock model API,
# fake clock for the waits, real SQLite warehouse. Prints what each user sees.
import random, sqlite3
from mock_api import ModelAPI, FlakyRun, FakeClock
from prod_agent import Desk
from scope import run_scoped
from deliver import deliver
from chat_service import ChatService
from questions import EVAL

Q1, Q5 = EVAL["Q1"][0], EVAL["Q5"][0]
FIN = {"id": "u-fin", "region": None}
NADIA = {"id": "u-nadia", "region": "North"}
SAM = {"id": "u-sam", "region": "South"}
logs = []

def show(tag, res):
    rows = res["rows"]
    body = (f"{len(rows)} rows, first {rows[0]}" if rows else res["detail"])
    hit = " (cache)" if res["cache_hit"] else ""
    print(f"  {tag:<34} {res['status']:<9} {str(res['badge']):<11} {body}{hit}")

print("1. Regional managers get access: the same question in three scopes")
clock = FakeClock(); desk = Desk(ModelAPI(), clock=clock, rng=random.Random(7), log=logs.append)
for u in (FIN, NADIA, SAM):
    show(f"{u['id']} ({u['region'] or 'ALL'}) Q1", desk.ask(u, Q1))
show("u-nadia Q5 (emails)", desk.ask(NADIA, Q5))
show("u-nadia Q1 again", desk.ask(NADIA, Q1))
print("  revenue per scope sums to:", round(sum(r[1] for r in desk.cache[desk.key(NADIA, Q1, '2026-10-05 06:00')]["rows"]), 2),
      "(North only)")

print("\n2. Model API returns 429, then times out, then answers")
waits = []
import guards
api = ModelAPI(faults=["HTTP 429", "timeout after 20 s"])
clock = FakeClock(); desk = Desk(api, clock=clock, rng=random.Random(7), log=logs.append)
show("u-fin Q1", desk.ask(FIN, Q1))
print(f"  model calls {api.calls} (2 failed), waited {clock.t:.3f} s in all")

print("\n3. Warehouse brownout: every query fails for a while")
clock = FakeClock(); flaky = FlakyRun(run_scoped, fail_first=99)
desk = Desk(ModelAPI(), clock=clock, rng=random.Random(7), run=flaky, log=logs.append)
for i in range(3):
    show(f"u-fin question {i + 1} at t={clock.t:.2f} s", desk.ask(FIN, Q1))
    print(f"  {'':<34} breaker={desk.wh_breaker.state}, warehouse calls so far {flaky.calls}")
clock.t += 31; flaky.left = 0
show(f"u-fin after recovery, t={clock.t:.2f} s", desk.ask(FIN, Q1))
print(f"  {'':<34} breaker={desk.wh_breaker.state}, warehouse calls so far {flaky.calls}")

print("\n4. A script sends 12 questions in one second")
clock = FakeClock(); desk = Desk(ModelAPI(), clock=clock, log=logs.append)
got = [desk.ask(NADIA, Q1)["status"] for _ in range(12)]
print(f"  answered {got.count('answered')}, refused {got.count('refused')}: {got[-1]!r}")
clock.t += 2
print(f"  2 s later: {desk.ask(NADIA, Q1)['status']}")

print("\n5. Monday report: the worker dies after posting, the job is retried")
for honour in (False, True):
    print("  chat service honours the key:", honour)
    chat, outbox = ChatService(honour_keys=honour), sqlite3.connect(":memory:")
    res = Desk(ModelAPI(), clock=FakeClock(), log=logs.append).ask(FIN, Q1)
    try:
        deliver("rev", "2026-W41", res, chat, outbox, crash="after_post")
    except SystemExit as e:
        print("  try 1:", e)
    print("  try 2:", deliver("rev", "2026-W41", res, chat, outbox))
    print("  try 3:", deliver("rev", "2026-W41", res, chat, outbox))
    print(f"  posts in #leadership: {len(chat.posts)} -> {chat.posts[-1][2]}")
withheld = {"status": "withheld", "rows": None, "badge": None}
print("  a withheld week renders as:", __import__('deliver').render(withheld, "2026-W42"))
