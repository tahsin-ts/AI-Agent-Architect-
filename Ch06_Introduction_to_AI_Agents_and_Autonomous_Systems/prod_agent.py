"""Q5c. Juno for production: every tool call is authorised, rate
limited, timed out, retried with jitter, guarded by a breaker,
made idempotent and checkpointed, so a crashed worker resumes."""
import hashlib, json
from agent import Agent, CLAIM, check_args
from guards import (Retry, Breaker, Bucket, authorize,
                    untrusted, with_timeout, TimeoutError)
from llm_client import LLMError
from tools import Workspace

class Crash(Exception):
    """Test hook: the worker dies at this point."""

class ProdWorkspace(Workspace):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.done, self.outbox, self.replays = {}, [], 0

    def create_event(self, title, day, start, minutes, key=None):
        if key in self.done:        # the API takes a request key
            self.replays += 1
            return self.done[key]
        e = super().create_event(title, day, start, minutes)
        if key:
            self.done[key] = e
        return e

    def send_email(self, to, body, key=None):
        self.outbox.append((to, body))
        return {"id": f"M{len(self.outbox)}", "to": to}

class ProdAgent(Agent):
    def __init__(self, llm, reg, store, role="member", confirmed=(),
                 keys="step", checkpoint=True, **kw):
        super().__init__(llm, reg, **kw)
        self.store, self.role = store, role
        self.confirmed, self.keys = set(confirmed), keys
        self.checkpoint, self.crash_at = checkpoint, None
        self.retry = Retry(tries=3, base=0.2, deadline=5,
                           sleep=lambda s: None)
        self.breakers = {n: Breaker(limit=5) for n in reg.tools}
        self.bucket = Bucket(rate=2, size=10)
        self.events, self.worker = [], "-"

    def say(self, job, step, msg):
        self.events.append(f"t={self.store.clock():.0f} "
                           f"{self.worker} {job} s{step} {msg}")

    def run_job(self, job, worker="w1"):
        self.worker = worker
        if not self.store.lease(job, worker):
            return {"status": "skipped"}
        request = self.store.db.execute(
            "SELECT request FROM jobs WHERE job_id=?",
            (job,)).fetchone()[0]
        step, st = self.store.load(job) if self.checkpoint \
            else (0, None)
        obs, calls = (st["obs"], st["calls"]) if st else ([], [])
        if step:
            self.say(job, step, f"resume from checkpoint ({worker})")
        while step < self.max_steps:
            step += 1
            try:
                act = self.llm.generate({
                    "tools": self.reg.describe(), "context": "",
                    "observations": "\n".join(map(json.dumps, obs)),
                    "request": request})
            except LLMError as e:
                tries = self.store.db.execute(
                    "SELECT tries FROM jobs WHERE job_id=?",
                    (job,)).fetchone()[0]
                if tries >= 3:
                    self.store.dead_letter(job, str(e), {"obs": obs})
                    self.say(job, step, "dead-lettered after 3 tries")
                    return {"status": "dead"}
                self.store.release(job)
                self.say(job, step, f"model down, requeued ({tries})")
                return {"status": "requeued"}
            if act["action"] == "final":
                if CLAIM.search(act["reply"]) and not any(
                        c["ok"] and self.reg.tools[c["tool"]].writes
                        for c in calls):
                    obs.append({"tool": "reply", "ok": False,
                                "error": "claim without a receipt"})
                    continue
                self.store.finish(job)
                self.say(job, step, f"done, {len(calls)} tool calls")
                return {"status": "done", "reply": act["reply"],
                        "calls": calls}
            o = self.call(job, step, act["tool"], act["args"])
            obs.append(o)
            calls.append(o)
            if self.crash_at == (act["tool"], "after_tool"):
                self.crash_at = None
                raise Crash(f"worker died after {act['tool']}")
            state = {"obs": obs, "calls": calls}
            self.store.save_step(job, step, state if self.checkpoint
                                 else None, o.get("key"),
                                 o.get("result") if o["ok"] else None)
        self.store.dead_letter(job, "step budget", {"obs": obs})
        self.say(job, step, "dead-lettered: step budget")
        return {"status": "dead", "calls": calls}

    def call(self, job, step, name, args):
        tool = self.reg.tools.get(name)
        if tool is None or not tool.enabled:
            return {"tool": name, "ok": False,
                    "error": f"unknown or unavailable tool '{name}'"}
        bad = check_args(tool, args) or authorize(
            self.role, name, name in self.confirmed)
        if bad:
            self.say(job, step, f"{name} refused: {bad}")
            return {"tool": name, "ok": False, "error": bad}
        if not self.bucket.take():
            return {"tool": name, "ok": False,
                    "error": "rate limited, try again shortly"}
        key = None
        if tool.writes and self.keys == "step":
            key = f"{job}:{step}"
        elif tool.writes and self.keys == "args":
            raw = json.dumps([name, args], sort_keys=True)
            key = "h" + hashlib.sha1(raw.encode()).hexdigest()[:6]
        if key and self.store.seen(key) is not None:
            self.say(job, step, f"{name} skipped, key {key} seen")
            return {"tool": name, "ok": True, "args": args,
                    "key": key, "result": self.store.seen(key)}
        kw = dict(args, key=key) if tool.writes and key else args
        try:
            out, waits = self.retry.run(
                lambda: self.breakers[name].call(
                    lambda: with_timeout(lambda: tool.fn(**kw), 2.0)),
                lambda e: getattr(e, "transient", False)
                or isinstance(e, TimeoutError))
        except Exception as e:          # BreakerOpen included
            self.say(job, step, f"{name} failed: {e}")
            return {"tool": name, "ok": False, "args": args,
                    "error": str(e)}
        clean = {k: untrusted(v)["data"] if isinstance(v, str) else v
                 for k, v in out.items()} if isinstance(out, dict) \
            else out
        shown = clean.get("id") or clean.get("start", "") \
            if isinstance(clean, dict) else ""
        self.say(job, step, f"{name} ok {shown}"
                 f"{' key=' + key if key else ''}"
                 f"{' retries=' + str(len(waits)) if waits else ''}")
        return {"tool": name, "ok": True, "args": args, "key": key,
                "result": clean}

def make_prod(ws, api, store, **kw):
    from juno import make_registry
    from llm_client import LLMClient
    reg = make_registry(ws)
    reg.tools["send_email"].enabled = True
    llm = LLMClient(api, sleep=lambda s: None)
    return ProdAgent(llm, reg, store, **kw)
