# What the training loop sees for one chat: the buggy collator vs the fixed one.
# A whitespace "tokenizer" and a bigram counter stand in for the real tokenizer and model.
from collections import Counter, defaultdict

CHAT = [("system", "you are the returns agent for brightcart . answer in one short paragraph ."),
        ("user", "can i return shoes i wore once ?"),
        ("assistant", "yes , within 30 days if the soles are clean . start it under orders ."),
        ("user", "and the refund ?"),
        ("assistant", "it reaches your card 5 days after we receive them .")]

def render_train_v1(chat):          # what the data team wrote: plain headers, no end-of-turn marker
    return [t for role, text in chat for t in [f"###{role}:"] + text.split()] + ["<eos>"]

def render_serving(chat):           # the base model's own chat template, used by the serving stack
    out = []
    for role, text in chat:
        out += [f"<|{role}|>"] + text.split() + ["<|eot|>"]
    return out

def labels_buggy(tokens):           # labels = inputs: every token, every role, is trained
    return list(tokens)

def labels_fixed(chat):             # serving template; loss only on assistant text and its <|eot|>
    toks, labs = [], []
    for role, text in chat:
        part = [f"<|{role}|>"] + text.split() + ["<|eot|>"]
        toks += part
        labs += ([None] + part[1:]) if role == "assistant" else [None] * len(part)
    return toks, labs

def bigram_generate(seqs, start, n=12):
    """Count next-token pairs only where a label exists, then decode greedily from `start`."""
    nxt = defaultdict(Counter)
    for toks, labs in seqs:
        for a, b, lab in zip(toks, toks[1:], labs[1:]):
            if lab is not None: nxt[a][b] += 1
    out, cur = [], start
    for _ in range(n):
        if not nxt[cur]: break
        cur = nxt[cur].most_common(1)[0][0]; out.append(cur)
        if cur in ("<|eot|>", "<eos>"): break
    return " ".join(out)

if __name__ == "__main__":
    tv1 = render_train_v1(CHAT); lb = labels_buggy(tv1)
    tf, lf = labels_fixed(CHAT)
    asst = sum(len(t.split()) for r, t in CHAT if r == "assistant")
    print(f"tokens in the chat: {len(tv1)} (training template), {len(tf)} (serving template)")
    print(f"BUGGY  trained tokens {sum(l is not None for l in lb):>3}  of which assistant text {asst} "
          f"({asst / len(lb):.0%});  end-of-turn markers trained: 0")
    n = sum(l is not None for l in lf)
    print(f"FIXED  trained tokens {n:>3}  of which assistant text {asst} ({asst / n:.0%});  "
          f"end-of-turn markers trained: {lf.count('<|eot|>')}")
    print("first tokens, training v1 vs serving:", tv1[:2], "vs", render_serving(CHAT)[:2])
    print("\nposition  token            buggy label            fixed label")
    for i in [1, 15, 16, 17, 26, 27, 41, 42, 43, 44]:
        bug = ("not in data" if tf[i] == "<|eot|>" else
               f"train as ###{tf[i][2:-2]}:" if tf[i].startswith("<|") else "train")
        print(f"{i:>8}  {tf[i]:<16} {bug:<22} {'train' if lf[i] else 'masked'}")
    print("\ngreedy decode of the next tokens after '... start it under orders' :")
    print("  buggy data :", bigram_generate([(tv1, lb)], "orders", 8))
    print("  fixed data :", bigram_generate([(tf, lf)], "orders", 8))
