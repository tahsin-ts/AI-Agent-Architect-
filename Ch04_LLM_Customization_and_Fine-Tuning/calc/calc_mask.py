# Scenario 03 worked numbers: the BrightCart run-on fine-tune over a synthetic corpus of 6,000 chats.
# A whitespace tokenizer and a bigram counter stand in for the tokenizer and the model (no real training).
# Run: python3 calc_mask.py
import random, statistics
from collections import Counter, defaultdict
from mask import render_train_v1, labels_buggy, labels_fixed
random.seed(3)
SYS = "you are the returns agent for brightcart . answer in one short paragraph ."
QS = ["can i return shoes i wore once ?", "where is my refund ?", "can i swap the size ?",
      "do you collect from home ?", "the box is damaged , what now ?", "how long do returns take ?",
      "can i return a gift ?", "is return shipping free ?"]
AS = ["yes , within 30 days if the soles are clean . start it under orders .",
      "it reaches your card 5 days after we receive the item .",
      "yes , pick the new size when you start the return .",
      "yes , book a courier slot under orders .",
      "send a photo under help and we will replace it .",
      "most returns are checked within 3 days .",
      "yes , use the gift receipt code under returns .",
      "yes , the label is free for orders over 20 pounds ."]
def chat():
    c = [("system", SYS)]
    for _ in range(random.randint(1, 3)):
        i = random.randrange(len(QS)); c += [("user", QS[i]), ("assistant", AS[i])]
    return c
CORPUS = [chat() for _ in range(6000)]

def fit(rows):
    nxt = defaultdict(Counter)
    for toks, labs in rows:
        for a, b, lab in zip(toks, toks[1:], labs[1:]):
            if lab is not None: nxt[a][b] += 1
    return nxt
def sample(nxt, start, stops, limit=60):
    out, cur = [], start
    for _ in range(limit):
        if not nxt[cur]: break
        ch = nxt[cur]; tot = sum(ch.values()); r = random.random() * tot
        for tok, n in ch.items():
            r -= n
            if r <= 0: break
        cur = tok
        if cur in stops: return out, True
        out.append(cur)
    return out, False

buggy = [(render_train_v1(c), labels_buggy(render_train_v1(c))) for c in CORPUS]
fixed = [labels_fixed(c) for c in CORPUS]
tb = sum(len(t) for t, _ in buggy); tf = sum(sum(l is not None for l in ls) for _, ls in fixed)
asst = sum(len(x.split()) for c in CORPUS for r, x in c if r == "assistant")
print("CORPUS: 6,000 chats,", sum(len(c) // 2 for c in CORPUS), "assistant turns")
print(f"BUGGY trained tokens {tb:,}; assistant text {asst:,} ({asst / tb:.0%}); end-of-turn markers 0; <eos> {len(CORPUS)}")
print(f"FIXED trained tokens {tf:,}; assistant text {asst:,} ({asst / tf:.0%}); <|eot|> trained {sum(len(c) // 2 for c in CORPUS):,}")
mb, mf = fit(buggy), fit(fixed)
random.seed(9)
ref = statistics.median(len(a.split()) for a in AS)
res = {}
for name, m, start, stops in [("buggy", mb, "###assistant:", {"<eos>"}), ("fixed", mf, "<|assistant|>", {"<|eot|>"})]:
    runs = lens = 0; L = []; header = 0
    for _ in range(500):
        out, stopped = sample(m, start, stops)
        user_turn = any(t in ("###user:", "<|user|>") for t in out)
        runs += user_turn or not stopped; L.append(len(out))
        header += any(t.startswith("###") for t in out)
    res[name] = (runs / 500, statistics.median(L), header / 500)
    print(f"{name.upper()} 500 sampled replies: run on {runs / 500:.0%}; median length {statistics.median(L)} tokens "
          f"(training median {ref}); '###' printed in {header / 500:.0%}")
print("\nTEMPLATE MISMATCH: training starts '###system:', serving starts '<|system|>'")
seen = sum(1 for t, _ in buggy for x in t if x.startswith("<|"))
print(f"  serving header tokens seen in the buggy training data: {seen}")

# ---- cost of the bug and of the fix, and the same pipeline at 10x and 100x data [A] inputs, [D] arithmetic
REPLIES, GOOD, BAD, PRICE_OUT = 120_000, 48, 190, 0.60          # replies a month; median tokens; $ per M output
print("\nCOST OF THE BUG [D]")
print(f"  output tokens a month: good {REPLIES * GOOD / 1e6:.1f}M, buggy {REPLIES * BAD / 1e6:.1f}M "
      f"({BAD / GOOD:.1f}x); extra serving ${REPLIES * (BAD - GOOD) / 1e6 * PRICE_OUT:,.0f} a month at ${PRICE_OUT}/M")
print(f"  a third of {REPLIES:,} replies run on: {REPLIES // 3:,} replies a month a customer must ignore")
print("  stop-sequence patch at serving: catches '###user:' only if the model prints it; misses run-ons that "
      "start a new answer without a header")
for k in (1, 10, 100):
    chats = 6000 * k; toks = chats * 55 * 2          # 55 tokens per chat x 2 epochs (buggy trains all of them)
    print(f"  {k:>3}x data: {chats:>7,} chats, buggy trains {toks / 1e6:6.1f}M tokens, fixed "
          f"{toks * 0.444 / 1e6:6.1f}M (loss on 44% of tokens); GPU-hours at 2,500 tok/s {toks / 2500 / 3600:5.1f}")
