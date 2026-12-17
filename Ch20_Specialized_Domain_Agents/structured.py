# Alternative · One structured call per draft; code owns the words.
import json
from desk import REMOVED, render, run_tool
from periods import parse_period
from resilience import call
from verify import verify

TEMPLATES = {
    1: "Third-quarter revenue was {v}.",
    2: "Revenue growth from the third quarter a year ago was {v}.",
    3: "Gross margin was {v} in the third quarter.",
    4: "Operating income for the quarter was {v}.",
    5: "Operating margin was {v} in the quarter.",
    6: "Net income for the quarter was {v}.",
    7: "Year-to-date revenue reached {v}.",
}
KEYS = {"get_fact": {"tool", "metric", "period"},
        "compute_metric": {"tool", "name"}}

def check_slot(slot):
    """The slot must match the schema exactly: no extra fields."""
    if set(slot) != KEYS.get(slot.get("tool"), set()):
        raise ValueError(f"bad slot {sorted(slot)}")

def draft(llm, facts, guards, rounds=3):
    done, todo, log = {}, list(TEMPLATES), []
    for _ in range(rounds):
        if not todo:
            break
        raw = call(lambda timeout: llm.fill(todo, timeout), **guards)
        try:
            slots = json.loads(raw)["slots"]
        except (ValueError, KeyError) as err:
            log.append(f"bad reply: {err}")
            continue
        for n in list(todo):        # re-ask only the slots that failed
            try:
                check_slot(slots[str(n)])
                tag, cite = run_tool(slots[str(n)], facts)
            except (ValueError, KeyError) as err:
                log.append(f"s{n} {err}")
                continue
            text = TEMPLATES[n].format(v=f"{render(cite)} [{tag}]")
            problems = verify(text, {tag: cite}, parse_period)
            if problems:
                log.append(f"s{n} {problems[0][1]}")
                continue
            done[n] = text
            todo.remove(n)
    body = " ".join(done.get(n, REMOVED) for n in TEMPLATES)
    return body, log
