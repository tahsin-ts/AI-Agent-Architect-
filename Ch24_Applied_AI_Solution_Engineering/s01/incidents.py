# The four pilot incidents, replayed through the Q5 router and the
# Q6 production router. Each email is the shape the pilot logged.
from data import load_db
from poc import run, route
from prod import route_prod

CASES = [
 ("I1 misspelt safety word",
  dict(body="Theres a gass smell by the boiler, when is TW-100000 "
            "arriving", account="AC2036", thread="t1", headers={})),
 ("I2 out-of-office loop",
  dict(body="I am away. When is TW-100002 arriving? Back Monday.",
       account="AC3035", thread="t2",
       headers={"Auto-Submitted": "auto-replied"})),
 ("I3 order on another account",
  dict(body="Where is TW-100005, when will it arrive", account="AC9999",
       thread="t3", headers={})),
 ("I4 ERP slow (2.4 s)",
  dict(body="Where is TW-100008, when will it arrive", account="AC3109",
       thread="t4", headers={}, erp_ms=2400)),
]


def loop_count(router, email, rounds=6):
    """An auto-reply answers every message: count our sends."""
    return sum(router(email) == "send" for _ in range(rounds))


if __name__ == "__main__":
    pol = run(load_db())[0]
    print(f"{'incident':<28} {'Q5 route':<10} {'Q6 route'}")
    for name, e in CASES:
        q5 = route(e, pol)[1]
        q6 = route_prod(e, pol, {})
        print(f"{name:<28} {q5:<10} {q6}")
    e = CASES[1][1]
    today = {}
    q5 = loop_count(lambda m: route(m, pol)[1], e)
    q6 = loop_count(lambda m: route_prod(m, pol, today), e)
    print(f"six auto-replies in a row: Q5 sends {q5}, Q6 sends {q6}")
    bare = dict(e, headers={})          # a robot with no header
    today = {}
    q6 = loop_count(lambda m: route_prod(m, pol, today), bare)
    print(f"same robot, no header: Q6 sends {q6} (one a day)")
    e = dict(CASES[2][1], headers={})
    same = dict(e, thread="t5", account="AC1518")
    print("I3 with the right account:", route_prod(same, pol, {}))
