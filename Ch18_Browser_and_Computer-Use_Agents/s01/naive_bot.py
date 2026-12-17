# Today's bot: selectors recorded on v1, fixed sleeps, no check that anything happened.
from minibrowser import Browser

RECORDED = [("sleep", 1000, None),
            ("type", "input[name=date]", "date"), ("type", "input[name=pallets]", "pallets"),
            ("type", "input[name=ref]", "ref"),
            ("click", "form button:nth-of-type(1)", None),   # "the first button" when recorded
            ("sleep", 1000, None), ("read", "#conf", None)]

def naive(b: Browser, job):
    try:
        for op, arg, field in RECORDED:
            if op == "sleep": b.sleep(arg)
            elif op == "type": b.type(b.select(arg), job[field])
            elif op == "click": b.click(b.select(arg))
            elif op == "read":
                text = b.select(arg).text
                return ("ok", text) if text else ("failed", "no confirmation")
    except Exception as e:
        return "error", f"{type(e).__name__}: {e}"
