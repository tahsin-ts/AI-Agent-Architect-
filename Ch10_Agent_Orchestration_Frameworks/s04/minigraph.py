# Q1: a minimal graph runtime in the style of LangGraph (not it).
# State is a dict, nodes return updates, edges pick the next node,
# a checkpointer saves the state after every node.
import json, sqlite3

END = "__end__"

class Interrupt(Exception):
    def __init__(self, payload): self.payload = payload

class Graph:
    def __init__(self, name, version):
        self.name, self.version = name, version
        self.nodes, self.edges, self.routes = {}, {}, {}
        self.entry = None
    def node(self, name, fn): self.nodes[name] = fn; return self
    def edge(self, a, b): self.edges[a] = b; return self
    def route(self, a, fn): self.routes[a] = fn; return self
    def start(self, name): self.entry = name; return self
    def next_node(self, node, state):
        if node in self.routes: return self.routes[node](state)
        return self.edges.get(node, END)
    @property
    def tag(self): return f"{self.name}@{self.version}"

class Ctx:
    def __init__(self, thread, node, resume):
        self.thread, self.node, self.resume = thread, node, resume
    def interrupt(self, payload):
        # first call pauses; on resume the node runs again from
        # its first line and this call returns the answer
        if self.resume is not None: return self.resume
        raise Interrupt(payload)

class SqliteSaver:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS ckpt(thread TEXT, step INT,"
            " graph TEXT, next TEXT, state TEXT, status TEXT,"
            " PRIMARY KEY(thread, step))")
    def put(self, thread, step, graph, nxt, state, status):
        self.db.execute(
            "INSERT OR REPLACE INTO ckpt VALUES(?,?,?,?,?,?)",
            (thread, step, graph, nxt, json.dumps(state), status))
        self.db.commit()
    def latest(self, thread):
        r = self.db.execute(
            "SELECT step, graph, next, state, status FROM ckpt"
            " WHERE thread=? ORDER BY step DESC LIMIT 1",
            (thread,)).fetchone()
        if r is None: return None
        return dict(step=r[0], graph=r[1], next=r[2],
                    state=json.loads(r[3]), status=r[4])

class Runner:
    def __init__(self, graph, saver, fault=None):
        self.g, self.saver, self.fault = graph, saver, fault
    def run(self, thread, inputs=None, resume=None):
        cp = self.saver.latest(thread)
        if cp and cp["status"] == "done":
            return {"status": "done", "state": cp["state"]}
        if cp: state, node, step = cp["state"], cp["next"], cp["step"]
        else: state, node, step = dict(inputs), self.g.entry, 0
        while node != END:
            ctx = Ctx(thread, node, resume)
            try:
                upd = self.g.nodes[node](state, ctx)
            except Interrupt as e:
                self.saver.put(thread, step, self.g.tag, node, state,
                               "interrupted")
                return {"status": "interrupted", "node": node,
                        "payload": e.payload}
            resume = None
            state = {**state, **(upd or {})}
            if self.fault: self.fault(node)  # dies before the save
            node, step = self.g.next_node(node, state), step + 1
            self.saver.put(thread, step, self.g.tag, node, state,
                           "done" if node == END else "running")
        return {"status": "done", "state": state}
