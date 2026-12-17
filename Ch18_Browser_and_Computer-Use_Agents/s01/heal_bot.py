# Today's bot with self-healing selectors (the 5.7 alternative), same sleeps as today.
from alt_heal import heal, record

STEPS = record("v1")

def healed(b, job):
    try:
        b.sleep(1000)
        for op, fp, field in STEPS:
            n = heal(b, fp)
            if n is None:
                return "stopped", f"no element like recorded {fp['tag']} '{fp['text'] or fp['name']}'"
            if op == "type": b.type(n, job[field])
            elif op == "click": b.click(n); b.sleep(1000)
            else:
                return ("ok", n.text) if "booked" in n.text.lower() else ("failed", "no confirmation")
    except Exception as e:
        return "error", f"{type(e).__name__}: {e}"
