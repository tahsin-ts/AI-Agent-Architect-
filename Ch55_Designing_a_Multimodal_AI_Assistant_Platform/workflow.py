# Q3. One voice note, several questions: plan -> identify the
# unit once -> answer each part -> one reply with citations.
# MOCK planner (the LLM): a JSON list of parts, checked before use.
import json, re
from rag import answer, unit_from, SPEECH

SPEECH["voice_1130.wav"] = ("on this unit what's the factory charge "
    "the target superheat and what does E17 mean")
PARTS = {                                 # what each part reads
    "charge": (r"Factory charge.{0,60}?([\d.]+ kg)", r"[\d.]+ kg"),
    "superheat": (r"superheat.{0,40}?(\d+ K)\b", r"\d+ K\b"),
    "fault": (r"CODE means ([a-z ]+)", r"E\d\d means [a-z ]+"),
}
MAX_PARTS = 5

def plan(words):
    """MOCK planner: what a model returns for this voice note."""
    out = []
    if "charge" in words: out.append({"kind": "charge"})
    if "superheat" in words: out.append({"kind": "superheat"})
    for code in re.findall(r"\bE\d\d\b", words):
        out.append({"kind": "fault", "code": code})
    return json.dumps(out)

def check_plan(raw):
    """Never trust the planner: parse, cap, and allow known kinds."""
    try:
        parts = json.loads(raw)
    except json.JSONDecodeError:
        return None, "planner did not return JSON"
    if not isinstance(parts, list) or not parts:
        return None, "planner returned no parts"
    if len(parts) > MAX_PARTS:
        return None, f"{len(parts)} parts, limit is {MAX_PARTS}"
    bad = [p for p in parts if p.get("kind") not in PARTS]
    if bad:
        return None, f"unknown part kind {bad[0].get('kind')}"
    return parts, None

def run(store, text="", photo=None, voice=None, tenant="*"):
    words = text + " " + SPEECH.get(voice, "")
    unit, clash = unit_from(text, photo, voice)   # once, not per part
    if clash or unit is None:
        return {"status": "ask", "why": clash or "which unit is it?"}
    parts, why = check_plan(plan(words))
    if why:
        return {"status": "failed", "why": why}
    state = []                                    # one row per part
    for p in parts:
        pat, shape = PARTS[p["kind"]]
        pat = pat.replace("CODE", p.get("code", ""))
        r = answer(store, {"text": f"{unit} {p['kind']} "
                           f"{p.get('code', '')}", "pattern": pat,
                           "shape": shape}, tenant)
        state.append({"part": p, "status": r["status"],
                      "answer": r.get("answer"), "cite": r.get("cite"),
                      "why": r.get("why")})
    done = [s for s in state if s["status"] == "answered"]
    status = ("answered" if len(done) == len(state) else
              "partial" if done else "refused")
    return {"status": status, "unit": unit, "parts": state}

def reply(result):
    if result["status"] in ("ask", "failed"):
        return result["why"]
    lines = [f"{result['unit']}:"]
    for s in result["parts"]:
        name = s["part"]["kind"] + (" " + s["part"].get("code", "")
                                    ).rstrip()
        lines.append(f"- {name}: {s['answer']} [{s['cite']}]"
                     if s["answer"] else
                     f"- {name}: not in the manual ({s['why']})")
    return "\n".join(lines)
