# Q2: run each thread on the graph version its checkpoint names.
# mode "naive": always the newest graph (what broke on deploy day)
# mode "pin":   the version the thread started on, kept deployed
# mode "migrate": move it to the newest version with a Migration
from minigraph import END, Ctx, Interrupt

class Migration:
    def __init__(self, src, dst, node_map, state_fn):
        self.src, self.dst = src, dst      # "purchase_order@1" ...
        self.node_map, self.state_fn = node_map, state_fn
    def apply(self, node, state):
        if node not in self.node_map:
            raise LookupError(f"no mapping for node {node!r}")
        return self.node_map[node], self.state_fn(dict(state))

class VersionedRunner:
    def __init__(self, graphs, saver, mode, migration=None):
        self.graphs = {g.tag: g for g in graphs}
        self.newest = graphs[-1]
        self.saver, self.mode, self.mig = saver, mode, migration

    def pick(self, cp):
        tag, node, state = cp["graph"], cp["next"], cp["state"]
        if self.mode == "naive": return self.newest, node, state
        if self.mode == "pin" or tag == self.newest.tag:
            return self.graphs[tag], node, state
        node, state = self.mig.apply(node, state)  # mode "migrate"
        return self.newest, node, state

    def run(self, thread, inputs=None, resume=None):
        cp = self.saver.latest(thread)
        if cp and cp["status"] == "done":
            return {"status": "done", "state": cp["state"]}
        if cp:
            g, node, state = self.pick(cp)
            step = cp["step"]
        else:
            g, node, state, step = self.newest, self.newest.entry, \
                dict(inputs), 0
        while node != END:
            try:
                upd = g.nodes[node](state, Ctx(thread, node, resume))
            except Interrupt as e:
                self.saver.put(thread, step, g.tag, node, state,
                               "interrupted")
                return {"status": "interrupted", "node": node}
            resume, state = None, {**state, **(upd or {})}
            node, step = g.next_node(node, state), step + 1
            self.saver.put(thread, step, g.tag, node, state,
                           "done" if node == END else "running")
        return {"status": "done", "state": state, "graph": g.tag}
