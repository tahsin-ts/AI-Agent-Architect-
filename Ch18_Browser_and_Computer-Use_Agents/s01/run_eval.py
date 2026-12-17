# Today's bot and the grounded agent on the three page versions and the five first-month shapes.
from minibrowser import Browser
from pages import page
from naive_bot import naive
from agent import book_pickup

JOB = {"date": "2026-05-16", "pallets": 6, "ref": "TW-88412"}

def run(version, fn):
    b = Browser(page(version), render=lambda s: page(version, server=s))
    status, detail = fn(b)
    return status, detail, ", ".join(b.server.log) or "-"

if __name__ == "__main__":
    print(f"{'page':<9}{'bot':<10}{'result':<46}portal side effects")
    for v in ("v1", "v2", "v3"):
        for name, fn in (("today", lambda b: naive(b, JOB)),
                         ("grounded", lambda b: book_pickup(b, JOB, []))):
            st, d, se = run(v, fn)
            print(f"{v:<9}{name:<10}{(st + ': ' + d)[:44]:<46}{se}")
    b, log = Browser(page("v3")), []
    book_pickup(b, JOB, log)
    print("\ngrounded agent on v3, step by step:")
    print("\n".join("  " + l for l in log))
