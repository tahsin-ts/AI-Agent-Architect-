"""Q3. Conversation memory and context-window management."""
import hashlib, math, re

STOP = set("a an the to of in on at for and or is it my me i you "
           "your with by be this that what can please".split())

def tokens(text):
    return max(1, math.ceil(len(text) / 4))   # ~4 chars a token

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower())
            if w not in STOP}

class ConversationMemory:
    def __init__(self, budget=160, recent=4, k=2):
        self.budget, self.recent, self.k = budget, recent, k
        self.turns = []               # every turn, oldest first
        self.facts = {}               # pinned facts, one per key
        self.last = {}                # stats of the last context

    def add(self, role, text):
        text = " ".join(text.split())
        h = hashlib.sha1(f"{role}|{text.lower()}".encode()).hexdigest()
        if self.turns and self.turns[-1]["hash"] == h:
            return False              # double send: keep one copy
        self.turns.append({"i": len(self.turns), "role": role,
                           "text": text, "tok": tokens(text),
                           "words": words(text), "hash": h})
        return True

    def remember(self, key, value):
        self.facts[key] = value       # update, never append

    def record(self, reply, calls):
        for c in calls:
            r = c.get("result")
            if c["ok"] and isinstance(r, dict) and "start" in r \
                    and "id" in r:
                self.remember("last event", f"event {r['id']} "
                              f"{r['title']}, {r['day']} {r['start']}")
        self.add("assistant", reply)

    def relevant(self, query, older):
        q = words(query)
        scored = [(len(q & t["words"]), t["i"], t) for t in older]
        best = sorted((s for s in scored if s[0] > 0), reverse=True)
        return [t for _, _, t in best[: self.k]]

    def context(self, query):
        lines = [f"fact: {k} = {v}" for k, v in self.facts.items()]
        left = self.budget - sum(tokens(l) for l in lines)
        chosen, hashes = [], set()
        for t in reversed(self.turns[-self.recent:]):
            if t["tok"] > left:
                break
            chosen.append(t); hashes.add(t["hash"]); left -= t["tok"]
        older = self.turns[: max(0, len(self.turns) - self.recent)]
        for t in self.relevant(query, older):
            if t["hash"] not in hashes and t["tok"] <= left:
                chosen.append(t); hashes.add(t["hash"])
                left -= t["tok"]
        chosen.sort(key=lambda t: t["i"])
        lines += [f"{t['role']}: {t['text']}" for t in chosen]
        self.last = {"turns": len(self.turns), "used": len(chosen),
                     "tokens": self.budget - left,
                     "picked": [t["i"] for t in chosen]}
        return "\n".join(lines)
