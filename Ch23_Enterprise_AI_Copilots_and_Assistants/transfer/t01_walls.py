"""Lab 01: matter copilot. Ethical walls filter rows first, in SQL."""
import sqlite3, re

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE para (id TEXT, matter TEXT, text TEXT);
CREATE TABLE wall (user TEXT, matter TEXT);  -- who may read what
INSERT INTO para VALUES
 ('P1','M-104','Notice must be served within 28 days of the breach.'),
 ('P2','M-104','The client accepted a cap of 2x annual fees.'),
 ('P3','M-221','Rival bid: our client will offer 41 per share.'),
 ('P4','FIRM', 'Standard notice period in our templates is 30 days.');
INSERT INTO wall VALUES ('ana','M-104'),('ana','FIRM'),
                        ('raj','M-221'),('raj','FIRM');
""")

def retrieve(user, words):
    sql = """SELECT p.id, p.text FROM para p
             JOIN wall w ON w.matter = p.matter AND w.user = ?"""
    rows = db.execute(sql, (user,)).fetchall()       # filter first
    score = lambda t: sum(w in t.lower() for w in words)
    return sorted([r for r in rows if score(r[1])],
                  key=lambda r: -score(r[1]))[:2]

def mock_model(paras):                # stands in for the model
    return " ".join(f"{t} [{pid}]" for pid, t in paras)

def cited_ok(answer, paras):
    ids = {pid for pid, _ in paras}
    sents = [s for s in re.split(r"(?<=\])\s*", answer) if s]
    return all(set(re.findall(r"\[(P\d)\]", s)) <= ids and
               re.search(r"\[P\d\]", s) for s in sents)

def ask(user, question):
    words = [w for w in re.findall(r"[a-z]+", question.lower())
             if len(w) > 3]
    paras = retrieve(user, words)
    if not paras:
        return "I can't find that in the documents you can open."
    ans = mock_model(paras)
    return ans if cited_ok(ans, paras) else "Withheld: citation failed."

for user, q in [("ana", "What notice period applies?"),
                ("ana", "What will the rival bid offer per share?"),
                ("raj", "What will the rival bid offer per share?")]:
    print(f"{user}: {q}\n  -> {ask(user, q)}")
leak = [u for u in ("ana",) if any(pid == "P3" for pid, _ in
        retrieve(u, ["bid", "share", "offer", "rival"]))]
print(f"walled paragraphs reachable by ana: {len(leak)}")
