# Q5: the production runner. Same graph and keys as Q2-Q3, plus:
# first write wins, attempt limits, checked decisions, deadlines
# for the manager, and large values kept outside the state.
import hashlib, json, sqlite3
from minigraph import END, Ctx, Interrupt

MAX_TRIES, REMIND, ESCALATE, EXPIRE = 3, 48, 96, 14 * 24   # hours
BIG = 4096                               # bytes kept inline at most

class Conflict(Exception): pass

class ProdRunner:
    def __init__(self, graph, mail, approvers, clock):
        self.g, self.mail, self.clock = graph, mail, clock
        self.approvers, self.blobs = approvers, {}
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(
            "CREATE TABLE ckpt(thread, step, next, state, status, t,"
            " PRIMARY KEY(thread, step));"
            "CREATE TABLE tries(thread, node, n, PRIMARY KEY(thread,"
            " node)); CREATE TABLE decided(id PRIMARY KEY, thread);")

    def put(self, thread, step, nxt, state, status):
        try:                             # INSERT, never REPLACE
            self.db.execute("INSERT INTO ckpt VALUES(?,?,?,?,?,?)",
                            (thread, step, nxt, json.dumps(state),
                             status, self.clock()))
            self.db.commit()
        except sqlite3.IntegrityError:
            raise Conflict(f"{thread} step {step} already written")

    def latest(self, thread):
        r = self.db.execute("SELECT step, next, state, status, t FROM"
                            " ckpt WHERE thread=? ORDER BY step DESC"
                            " LIMIT 1", (thread,)).fetchone()
        return r and dict(step=r[0], next=r[1], state=json.loads(r[2]),
                          status=r[3], t=r[4])

    def offload(self, state):            # big values -> blob store
        out = {}
        for k, v in state.items():
            if isinstance(v, str) and len(v) > BIG:
                h = hashlib.sha256(v.encode()).hexdigest()
                ref = "blob:" + h[:12]
                self.blobs[ref] = v; v = ref
            out[k] = v
        return out

    def tried(self, thread, node):       # counted before the node runs
        self.db.execute("INSERT INTO tries VALUES(?,?,1) ON CONFLICT"
                        " DO UPDATE SET n = n + 1", (thread, node))
        return self.db.execute("SELECT n FROM tries WHERE thread=? AND"
                               " node=?", (thread, node)).fetchone()[0]

    def run(self, thread, inputs=None, resume=None, stale=None):
        cp = stale or self.latest(thread)
        if cp and cp["status"] in ("done", "failed"):
            return cp["status"]
        if cp: state, node, step = cp["state"], cp["next"], cp["step"]
        else:
            state = self.offload(dict(inputs))
            node, step = self.g.entry, 0
            self.put(thread, 0, node, state, "running")
        while node != END:
            n = self.tried(thread, node)
            try:
                ctx = Ctx(thread, node, resume)
                upd = self.g.nodes[node](state, ctx)
            except Interrupt:
                self.put(thread, step + 1, node, state, "interrupted")
                return "interrupted"
            except Exception as e:       # a bug or a bad request
                if n < MAX_TRIES: raise  # the queue retries it
                self.put(thread, step + 1, node, state, "failed")
                self.mail.send(state["requester"], f"{thread} failed at"
                               f" {node}: {e}", f"{thread}:failed")
                return "failed"
            resume, step = None, step + 1
            state = self.offload({**state, **(upd or {})})
            node = self.g.next_node(node, state)
            self.put(thread, step, node, state,
                     "done" if node == END else "running")
        return "done"

    def decide(self, thread, d):         # d: id, ok, by
        cp = self.latest(thread)
        if self.db.execute("SELECT 1 FROM decided WHERE id=?",
                           (d["id"],)).fetchone(): return "repeat"
        if not cp or cp["status"] != "interrupted": return "conflict"
        st = cp["state"]
        allowed = (self.approvers.get(st["team"], [])
                   + st.get("extra", []))
        if d["by"] not in allowed or d["by"] == st["requester"]:
            return "forbidden"
        self.db.execute("INSERT INTO decided VALUES(?,?)",
                        (d["id"], thread))
        return self.run(thread, resume=d)

    def tick(self):                      # hourly: chase old waits
        rows = self.db.execute(
            "SELECT thread FROM ckpt GROUP BY thread HAVING"
            " MAX(step) = MAX(CASE WHEN status='interrupted'"
            " THEN step END)").fetchall()
        for (thread,) in rows:
            cp = self.latest(thread)
            hours = (self.clock() - cp["t"]) / 3600
            st = cp["state"]
            if hours > EXPIRE:
                self.put(thread, cp["step"] + 1, cp["next"], st,
                         "failed")
                self.mail.send(st["requester"], f"{thread} expired",
                               f"{thread}:expired")
            elif hours > ESCALATE and "extra" not in st:
                st["extra"] = [self.approvers["backup"][0]]
                self.db.execute("UPDATE ckpt SET state=? WHERE thread=?"
                                " AND step=?", (json.dumps(st), thread,
                                                cp["step"]))
                self.mail.send(st["extra"][0], f"approve {thread}",
                               f"{thread}:escalate")
            elif hours > REMIND:
                self.mail.send("manager", f"reminder {thread}",
                               f"{thread}:remind")
