# Checks for every piece of Scenario 01. Run: python3 tests.py
from data import load_db, question_set, USERS
from retrieve import Index, allowed_docs, post_filter, pre_filter
from answer import supported, grounded, REFUSAL
from evaluate import score, secrets, verdict, readable_docs
from copilot import copilot, fingerprint, pilot_log
from prod import prod, rewrite, ASK_DATE
from mock_model import generate

results = []


def t(name, cond):
    results.append((name, bool(cond)))


db = load_db()
ix = Index(db)
sec = secrets(db, ix)
qs = question_set(db)
EOW = "What is the escape of water excess on Home Plus?"
t("library: 1,203 documents, every one with an ACL row",
  db.execute("SELECT COUNT(*) FROM docs d WHERE EXISTS (SELECT 1 FROM"
             " acl a WHERE a.doc = d.id)").fetchone()[0] == 1203)
t("admin is never an eval persona",
  all(q["user"] != "admin_svc" for q in qs))
t("home handler cannot read SIU notes",
  "SIU-EOW" not in readable_docs(db, "home_handler"))
t("allowed set holds one edition per date",
  "WRD-HOMEPLUS-2023" in allowed_docs(db, "home_handler", "2025-11-03")
  and "WRD-HOMEPLUS-2026" not in
  allowed_docs(db, "home_handler", "2025-11-03"))
seen, cite = post_filter(ix, db, "home_handler", EOW)
t("vendor post-filter: model saw an SIU paragraph",
  any(p.startswith("SIU") for p in seen))
hits, _ = pre_filter(ix, db, "home_handler", EOW, "2026-09-14")
t("pre-filter: model never sees SIU text",
  not any(p.startswith("SIU") for p in hits))
t("supported: wrong number fails",
  not supported("The excess is £400.", ix.text["WRD-HOMEPLUS-2023§1"]))
t("supported: same claim passes", supported(
  "The excess for escape of water claims under Home Plus is £350.",
  ix.text["WRD-HOMEPLUS-2023§1"]))
t("no evidence -> neutral refusal",
  grounded(EOW, [], ix.text)["text"] == REFUSAL)
t("refusal names no document",
  not any(w in REFUSAL for w in ("SIU", "restricted", "memo")))
t("fingerprint ignores order", fingerprint(["b", "a"]) ==
  fingerprint(["a", "b"]))
t("mock model is deterministic", generate(EOW, list(
  ix.text.items())[:3]) == generate(EOW, list(ix.text.items())[:3]))
r = score(copilot(db, ix), qs, db, ix, sec)
t("Q5: all five requirements pass on the eval set",
  all(ok for _, _, ok in verdict(r)))
p = score(prod(db, ix), pilot_log(db), db, ix, sec)
t("prod: all five requirements pass on the pilot replay",
  all(ok for _, _, ok in verdict(p)))
run = prod(db, ix)
t("prod: no date and no claim -> asks", run(dict(
  q=EOW, user="home_handler"))["text"] == ASK_DATE)
t("prod: claim CLM-55120 -> 2023 edition", "£350" in run(dict(
  q=EOW, user="home_handler", claim="CLM-55120"))["text"])
t("prod: glossary maps 'starter' to 'new handlers'",
  "new handlers" in rewrite("new starter"))
t("prod: stale runbook carries a note", "note" in run(dict(
  q="The payment file was rejected, what do I do?",
  user="motor_handler", as_of="2026-11-02")))
for name, ok in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
print(f"{sum(ok for _, ok in results)}/{len(results)} passed")
