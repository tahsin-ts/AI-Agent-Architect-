# Q5: the production release path for a graph change.
# 1 replay gate: recorded runs, migrated, re-run on the new graph
# 2 batched migration with checks; a bad batch is put back
# 3 no mapping -> the run is held for a person, never crashed
# 4 rollback only before the point of no return (issue_po ran)
# 5 a version fence: old workers cannot start new runs
import json, sys; sys.path.append("../s04")
from minigraph import SqliteSaver
from versioning import VersionedRunner

NO_RETURN = {"issue_po", "notify"}       # outside effects happened

class Fenced(Exception): pass

def checks(before, node, after, new_graph):
    bad = []
    if node not in new_graph.nodes: bad.append(f"node {node}")
    if "amount" in before and \
            after.get("amount_cents") != before["amount"] * 100:
        bad.append("amount_cents")
    if "team" not in after: bad.append("team")
    return bad

class Release:
    def __init__(self, old, new, migration, saver, ops_mail):
        self.old, self.new, self.mig = old, new, migration
        self.saver, self.mail = saver, ops_mail
        self.current = new.tag
        self.snap, self.log = {}, []      # pre-migration checkpoints

    def preflight(self, stranded):        # rows: graph, node, threads
        missing = [(n, c) for g, n, c in stranded
                   if n not in self.mig.node_map]
        return {"ship": not missing, "missing": missing}

    def replay_gate(self, recorded, build_new, expected):
        # recorded: (thread, checkpoint at approve, answer, v1 result)
        changed, unexpected = [], []
        for th, cp, answer, v1 in recorded:
            g = build_new()               # fresh mocks per replay
            node, st = self.mig.apply(cp["next"], cp["state"])
            s = SqliteSaver()
            s.put(th, cp["step"], g.tag, node, st, "running")
            vr = VersionedRunner([g], s, "pin")
            r = vr.run(th)
            if r["status"] == "interrupted":
                r = vr.run(th, resume=answer)
            got = outcome(r["state"])
            if got != v1:
                changed.append(th)
                if not expected(th, v1, got): unexpected.append(th)
        return {"replayed": len(recorded), "changed": len(changed),
                "unexpected": len(unexpected), "ship": not unexpected}

    def migrate(self, threads, batch=25):
        report = {"migrated": 0, "held": 0, "halted_at": None}
        for b in range(0, len(threads), batch):
            moved = []
            for th in threads[b:b + batch]:
                cp = self.saver.latest(th)
                if cp["graph"] != self.old.tag: continue
                try:
                    node, st = self.mig.apply(cp["next"], cp["state"])
                except LookupError as e:  # no mapping: hold it
                    self.saver.put(th, cp["step"] + 1, cp["graph"],
                                   cp["next"], cp["state"], "held")
                    self.mail.send("ops", f"{th} held: {e}")
                    report["held"] += 1; continue
                bad = checks(cp["state"], node, st, self.new)
                if bad:                   # put the whole batch back
                    for t in moved: self.restore(t)
                    report["halted_at"] = (b // batch + 1, th, bad)
                    report["migrated"] -= len(moved)
                    return report
                self.snap[th] = cp
                self.saver.put(th, cp["step"] + 1, self.new.tag, node,
                               st, cp["status"])
                moved.append(th); report["migrated"] += 1
        return report

    def restore(self, th):
        cp = self.snap.pop(th)
        last = self.saver.latest(th)["step"]
        self.saver.put(th, last + 1, cp["graph"], cp["next"],
                       cp["state"], cp["status"])

    def rollback(self, th):
        rows = self.saver.db.execute(
            "SELECT graph, next FROM ckpt WHERE thread=? ORDER BY step",
            (th,)).fetchall()
        ran = {rows[i][1] for i in range(len(rows) - 1)
               if rows[i][0] == self.new.tag}
        if ran & NO_RETURN or th not in self.snap:
            return "too late: outside effects under the new version"
        self.restore(th); return "rolled back"

    def start(self, worker_version, thread, inputs, runner):
        if worker_version != self.current:
            raise Fenced(f"{worker_version} may not start {thread}")
        return runner.run(thread, inputs)

def outcome(st):
    cents = st.get("amount_cents", st.get("amount", 0) * 100)
    return (bool(st.get("po")), cents, st.get("by"))
