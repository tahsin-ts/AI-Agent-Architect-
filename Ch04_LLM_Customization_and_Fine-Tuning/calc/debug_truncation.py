# Scenario 03, Step 4.5 debugging exercise: after the masking fix, long chats still run on.
# Cause: the collator cuts every row at MAX_LEN from the right, so the last reply loses its <|eot|>.
# Run: python3 debug_truncation.py
import random
from mask import labels_fixed
random.seed(11)
MAX_LEN = 256
SYS = "you are the returns agent for brightcart . answer in one short paragraph ."
def chat():
    c = [("system", SYS)]
    for _ in range(random.choice([1, 1, 2, 2, 3, 4, 6, 9])):
        paste = " ".join(["item"] * random.choice([0, 0, 0, 20, 60]))      # pasted order history [A]
        c += [("user", f"order {random.randint(1000, 9999)} {paste} can i return it ?"),
              ("assistant", "yes , start it under orders and print the label . " * random.choice([1, 1, 2, 4]))]
    return c
CORPUS = [chat() for _ in range(6000)]

def cut_right(toks, labs):
    return toks[:MAX_LEN], labs[:MAX_LEN]

def cut_turns(chat):
    """Keep the system turn, drop the oldest user+assistant pairs whole until the row fits."""
    sys, rest = chat[:1], chat[1:]
    while rest:
        toks, labs = labels_fixed(sys + rest)
        if len(toks) <= MAX_LEN: return toks, labs
        rest = rest[2:]
    return None                                     # a single pair longer than MAX_LEN: drop the example

def audit(rows):
    open_end = trained_turns = 0
    for toks, labs in rows:
        in_reply = False
        for t, l in zip(toks, labs):
            if l is not None and not in_reply: in_reply = True; trained_turns += 1
            if l == "<|eot|>": in_reply = False
        open_end += in_reply
    return open_end, trained_turns

full = [labels_fixed(c) for c in CORPUS]
long_rows = sum(len(t) > MAX_LEN for t, _ in full)
print(f"rows: {len(full)}; longer than {MAX_LEN} tokens: {long_rows} ({long_rows / len(full):.1%})")
right = [cut_right(t, l) for t, l in full]
o, n = audit(right)
print(f"RIGHT-CUT  trained replies {n:,}; replies with no <|eot|> (cut mid-reply): {o} ({o / n:.1%} of replies, "
      f"{o / long_rows:.0%} of long rows)")
turns = [r for r in (cut_turns(c) for c in CORPUS) if r]
o2, n2 = audit(turns)
dropped = len(CORPUS) - len(turns)
print(f"TURN-CUT   trained replies {n2:,}; replies with no <|eot|>: {o2}; examples dropped whole: {dropped}")
print("\nLOG SAMPLE: the tail of one right-cut row")
for t, l in right:
    if len(t) == MAX_LEN and l[-1] is not None:
        print("  ...", " ".join(t[-10:]), "   <- row ends here, label on the last token:", l[-1]); break
print("\nGATE: fail the build if any trained reply lacks its <|eot|> (right-cut:", o, "-> fail; turn-cut:", o2, "-> pass)")
