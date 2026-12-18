# Checks for every piece of Scenario 01. Run: python3 tests.py
from data import load_db, erp_lookup
from evalset import build, kappa
from mock_model import classify
from policy import wilson_low, decide
from poc import strip_quoted, reply, run, route
from prod import route_prod, safety_hit
from spec import POC, SYSTEM, check
import metrics

results = []


def t(name, cond):
    results.append((name, bool(cond)))


db = load_db()
ev = build(db)
pol, out, test, rep = run(db)
t("spec: POC task fails all four checks", len(check(POC)) == 4)
t("spec: system design passes", check(SYSTEM) == [])
t("eval set has every safety email from weeks 1-4",
  sum(r["safety"] for r in ev) == db.execute(
      "SELECT COUNT(*) FROM emails WHERE safety=1 AND week<=4"
  ).fetchone()[0])
t("eval set covers all 8 intents", len({r["intent"] for r in ev}) == 8)
t("kappa of identical labels is 1", kappa(list("abc"), list("abc")) == 1)
t("wilson bound below raw rate", wilson_low(30, 30) < 1.0)
t("wilson: 30/30 cannot prove 0.97", wilson_low(30, 30) < 0.95)
t("quoted chain removed",
  strip_quoted("Where is it\n\n> On Mon wrote:\n> invoice") ==
  "Where is it")
t("reply uses ERP facts only", "TW-100000" in reply("TW-100000"))
t("no ERP record -> no reply",
  all(reply(f"TW-{i}") is None for i in range(100000, 100400)
      if erp_lookup(f"TW-{i}") is None))
t("safety always goes to a person now",
  decide(pol, "order_status", 0.99, True) == "person-now")
t("misspelt 'gass' caught in production", safety_hit("a gass smell"))
t("Q5: all five requirements pass on held-out half",
  all(ok for *_, ok in metrics.verdict(rep)))
t("Q5: no wrong sends on held-out half", rep["wrong"] == 0)
e = dict(body="Where is TW-100002, when will it arrive",
         account="AC3035", thread="x", headers={})
today = {}
t("prod: second send in a thread is held",
  [route_prod(e, pol, today) for _ in range(2)] == ["send", "route"])
t("prod: auto-reply dropped", route_prod(
    dict(e, headers={"X-Autoreply": "yes"}), pol, {}) ==
  "drop-auto-reply")
t("prod: other account never answered",
  route_prod(dict(e, account="AC1"), pol, {}) == "person")
t("prod: slow ERP routes to a person",
  route_prod(dict(e, erp_ms=5000), pol, {}) == "route")
t("classifier is deterministic",
  classify("where is my order") == classify("where is my order"))

for name, ok in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
print(f"{sum(o for _, o in results)}/{len(results)} passed")
raise SystemExit(0 if all(o for _, o in results) else 1)
