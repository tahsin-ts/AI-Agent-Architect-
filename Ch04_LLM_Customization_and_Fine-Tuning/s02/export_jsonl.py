# Writes the files the TypeScript validator (5.8) checks: the real training file from prod_pipeline.build()
# and a small batch with one defect per line, the kind seen when a hand-edited file is submitted.
import json
from data import logs, golden
import prod_pipeline as pp
from clean import dedup
from split import decontaminate
from audit import relabel

L = logs(); G = golden(L)
for i, r in enumerate(L): r["id"] = i
rows = dedup(L); rows, _ = decontaminate(rows, G); before = {r["id"]: r["tool"] for r in rows}
relabel(rows, lambda r: r["true"])                       # the audit's decisions become the reviewers' CSV
reviews = [(r["id"], r["tool"]) for r in rows if r["tool"] != before[r["id"]]]
train, dev, lines = pp.build(L, {"golden": G}, reviews, {}, log=lambda m: None)
open("out/train_v2.jsonl", "w").write("\n".join(lines) + "\n")
ok = json.loads(lines[0])
def m(user=None, call=None, roles=None):
    x = json.loads(json.dumps(ok)); msgs = x["messages"]
    if user is not None: msgs[1]["content"] = user
    if call is not None: msgs[2]["content"] = call
    if roles: x["messages"] = [dict(mm, role=r) for mm, r in zip(msgs, roles)]
    return json.dumps(x)
bad = [lines[0], lines[1],
       m(call='{"tool": "Refund Status", "args": {}}'),
       m(user="where is KF123456, ring me on +44 7700 900123"),
       lines[0].replace("where", "WHERE"),
       '{"messages": [{"role": "system", "content": "x"}',
       m(call='{"tool": "track_shipment", "args": {"tracking": "KF12"}}'),
       m(roles=["system", "assistant", "user"]),
       m(user="my parcel log: " + "ERR 504 at hub; " * 400),
       m(call="track_shipment")]
open("out/bad_batch.jsonl", "w").write("\n".join(bad) + "\n")
print(f"reviews applied {len(reviews)}; train_v2.jsonl {len(lines)} lines; bad_batch.jsonl {len(bad)} lines")
