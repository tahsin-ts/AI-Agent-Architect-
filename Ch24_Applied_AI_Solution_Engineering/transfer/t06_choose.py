"""Lab 06: hotel concierge over 3,000 facts that change daily."""
Q = 90_000                      # guest questions a month [A]
WRONG_COST = 2.40               # $ per wrong answer [A]
CHANGE = 0.04                   # share of facts changed each week [A]
# option: base accuracy, $ model per 1k questions, weeks to build,
#         stale share (how many answers use out-of-date facts)
OPTIONS = {
    "prompt only": (0.42, 1.10, 1, 0.00),
    "RAG over the fact table": (0.90, 2.60, 4, 0.00),
    "fine-tune monthly": (0.91, 1.40, 7, CHANGE * 2),
    "agent with tools": (0.94, 9.80, 6, 0.00),
}

def month(name):
    acc, per_k, weeks, stale = OPTIONS[name]
    right = acc * (1 - stale)
    wrong = Q * (1 - right)
    model = Q / 1000 * per_k
    return right, model, wrong * WRONG_COST, weeks

best = None
for name in OPTIONS:
    right, model, wrong, weeks = month(name)
    total = model + wrong
    print(f"{name:24} right {right:5.1%}  model ${model:>6,.0f}"
          f"  wrong ${wrong:>7,.0f}  total ${total:>7,.0f}"
          f"  {weeks} wk")
    if best is None or total < best[1]:
        best = (name, total)
print(f"cheapest in total: {best[0]}")
# mix: RAG answers; the agent takes only questions RAG is unsure of.
# RAG is 98% right when sure, 54% when unsure; agent 86% there [A]
UNSURE, SURE_OK, UNSURE_OK, AGENT_OK = 0.18, 0.98, 0.54, 0.86
rag = (1 - UNSURE) * SURE_OK + UNSURE * UNSURE_OK
right = (1 - UNSURE) * SURE_OK + UNSURE * AGENT_OK
model = Q / 1000 * (2.60 + UNSURE * 9.80)
wrong = Q * (1 - right) * WRONG_COST
print(f"check: RAG alone {rag:.1%} (matches the table)")
print(f"mix: right {right:.1%}, model ${model:,.0f}, "
      f"total ${model + wrong:,.0f}")
