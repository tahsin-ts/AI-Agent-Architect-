# Q2: permission-aware retrieval. The vendor ranks every paragraph
# and filters later; the design asks SQL which documents this user
# may read on the policy date, then ranks only those.
import math
import re
from collections import Counter, defaultdict

Q = {b.split()[1].rstrip(":"): b.split("\n", 1)[1]
     for b in open("queries.sql").read().split("-- q")[1:]}
STOP = set("a an the is of for on to in and or what how do i we "
           "my does can when much many must be by with it this "
           "that are which who".split())


def tokens(text):
    return [w for w in re.findall(r"[a-z0-9£]+", text.lower())
            if w not in STOP]


class Index:
    """BM25 over paragraphs: a plain stand-in for vector search."""

    def __init__(self, db, k1=1.2, b=0.75):
        self.text, self.doc, self.len = {}, {}, {}
        self.post = defaultdict(dict)       # word -> {para: count}
        for r in db.execute("SELECT id, doc, text FROM paras"):
            tf = Counter(tokens(r["text"]))
            self.text[r["id"]], self.doc[r["id"]] = r["text"], r["doc"]
            self.len[r["id"]] = sum(tf.values())
            for w, n in tf.items():
                self.post[w][r["id"]] = n
        self.N = len(self.text)
        self.avg = sum(self.len.values()) / self.N
        self.k1, self.b = k1, b

    def search(self, question, k=5, allowed=None):
        return [pid for pid, _ in self.scored(question, k, allowed)]

    def scored(self, question, k=5, allowed=None):
        score = Counter()
        for w in set(tokens(question)):
            ps = self.post.get(w, {})
            idf = math.log(1 + (self.N - len(ps) + .5) / (len(ps) + .5))
            for pid, n in ps.items():
                if allowed is not None and self.doc[pid] not in allowed:
                    continue      # pre-filter: never even scored
                norm = n + self.k1 * (1 - self.b + self.b *
                                      self.len[pid] / self.avg)
                score[pid] += idf * n * (self.k1 + 1) / norm
        ranked = sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))
        return ranked[:k]


def groups(db, user):
    return [r[0] for r in db.execute(Q["groups"], dict(user=user))]


def allowed_docs(db, user, as_of):
    return {r[0] for r in
            db.execute(Q["allowed"], dict(user=user, as_of=as_of))}


def post_filter(ix, db, user, question, k=5):
    """Vendor plan: rank everything, then drop what the user cannot
    read. Returns (what the model saw, what the user may cite)."""
    seen = ix.search(question, k)
    readable = {r[0] for r in
                db.execute(Q["readable"], dict(user=user))}
    return seen, [p for p in seen if ix.doc[p] in readable]


def pre_filter(ix, db, user, question, as_of, k=5):
    """Design: the allowed set comes first; the model sees only it."""
    ok = allowed_docs(db, user, as_of)
    hits = ix.search(question, k, allowed=ok)
    return hits, hits


if __name__ == "__main__":
    from data import load_db
    db = load_db()
    ix = Index(db)
    q = "What is the escape of water excess on Home Plus?"
    for user in ("home_handler", "siu_investigator"):
        print(f"{user}: groups {groups(db, user)}")
        seen, cite = post_filter(ix, db, user, q)
        print("  post-filter, model saw :", seen)
        print("  post-filter, may cite  :", cite)
        seen, _ = pre_filter(ix, db, user, q, "2026-09-14")
        print("  pre-filter, model saw  :", seen)
    print("audit", [tuple(r) for r in db.execute(
        Q["audit"], dict(para="SIU-EOW§1"))])
