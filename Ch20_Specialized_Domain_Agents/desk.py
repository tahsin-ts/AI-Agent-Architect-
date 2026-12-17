# Q5c · One worker: resume, ask, check, retry, guard, publish once.
import json
import guard
import jobs
from ledger import METRICS, calc
from periods import parse_period
from resilience import call, Fatal, Transient
from verify import Cite, verify

SENTENCES = 7                         # sentences in the summary plan
TOOLS = {"get_fact", "compute_metric"}      # read-only, nothing else
WORDS = {"revenue": "revenue", "cogs": "cost of",
         "operating_income": "operating income",
         "net_income": "net income"}
MTAG = {name: f"M{i}" for i, name in enumerate(METRICS, 1)}
REMOVED = "[One sentence removed: its number could not be checked.]"

def run_tool(req, facts):
    if req["tool"] not in TOOLS:
        raise ValueError(f"tool not allowed: {req['tool']}")
    if req["tool"] == "get_fact":
        key = (req["metric"], req["period"])
        f = next((f for f in facts.values()
                  if (f.metric, f.period) == key), None)
        if f is None:
            raise ValueError(f"no fact {key}")
        return f.fid, Cite(f.value, "usd", f.period, WORDS[f.metric])
    expr, words, period = METRICS[req["name"]]
    return MTAG[req["name"]], Cite(calc(expr, facts)[0], "pct",
                                   period, words)

def render(c):                          # code writes every digit
    if c.kind == "pct":
        return f"{c.value:.1f}%"
    if c.value >= 10**9:
        return f"${c.value / 10**9:.2f} billion"
    return f"${c.value / 10**6:.1f} million"

def write_sentence(llm, n, facts, guards, tries=3):
    why = []
    for _ in range(tries):
        raw = call(lambda timeout: llm.pick(n, timeout), **guards,
                   note=lambda msg: why.append(f"api {msg}"))
        try:
            req = json.loads(raw)
            if req.get("tool", "none") == "none":
                text, cites = req["text"], {}
            else:
                tag, cite = run_tool(req, facts)
                v = f"{render(cite)} [{tag}]"
                text, cites = req["text"].replace("{v}", v), {tag: cite}
        except (ValueError, KeyError) as err:   # bad JSON is ValueError
            why.append(f"retry, bad reply: {err}")
            continue
        problems = verify(text, cites, period_of=parse_period)
        if not problems:
            return text, why
        why.append(f"retry, {problems[0][1]}: {text}")
    return REMOVED, why

def process(db, job, worker, llm, facts, guards, clock):
    """Returns 'published', 'repeat', 'held', 'requeued' or 'dead'."""
    llm.new_draft()
    done = jobs.done_so_far(db, job)          # resume after a crash
    try:
        for n in range(1, SENTENCES + 1):
            if n in done:
                continue
            text, why = write_sentence(llm, n, facts, guards)
            for w in why:
                jobs.log(db, clock(), job, worker, f"s{n} {w}")
            jobs.save_sentence(db, job, worker, n, text)
            done[n] = text
        extra = call(lambda timeout: llm.closing(timeout), **guards)
    except Fatal as err:
        return jobs.fail(db, job, str(err), fatal=True)
    except Transient as err:
        return jobs.fail(db, job, str(err), now=clock())
    body = " ".join(done[n] for n in sorted(done)) + " " + extra
    body, found, escalate = guard.apply(body.strip())
    for n, action, reason in found:
        jobs.log(db, clock(), job, worker, f"{action}: {reason}")
    if escalate:
        return jobs.hold(db, job, "compliance review")
    body += f" Source: {job[0]} v{job[1]}."
    new = jobs.publish(db, job, worker, body, clock())
    return "published" if new else "repeat"
