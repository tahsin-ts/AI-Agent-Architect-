"""Lab 06: a telecom support agent's chat history. Messages are rows,
added once and numbered per session; a resume loads the summary
plus recent turns, in number order, not time order."""
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE msgs (session TEXT, n INTEGER, at_ms INTEGER, who TEXT,
                   text TEXT, PRIMARY KEY (session, n));
CREATE TABLE summary (session TEXT PRIMARY KEY, upto INTEGER,
                      text TEXT);
""")

def add(s, at, who, text):            # append; never rewrite the chat
    db.execute("INSERT INTO msgs SELECT ?, COALESCE(MAX(n), 0) + 1, ?,"
               " ?, ? FROM msgs WHERE session = ?",
               (s, at, who, text, s))

turns = [(100, "user", "My bill doubled this month"),
         (900, "agent", "Looking up your plan"),
         (950, "tool", "plan=Talk 20, roaming 41.20"),   # same ms as
         (950, "tool", "trip=Spain 3-9 May"),            # the next
         (1400, "agent", "Roaming in Spain added 41.20"),
         (2000, "user", "Can you remove it?"),
         (2600, "agent", "I can offer a one-off credit of 20.00")]
for at, who, text in turns:
    add("S1", at, who, text)
db.execute("INSERT INTO summary VALUES ('S1', 4, 'Bill up: roaming "
           "in Spain on plan Talk 20')")

def resume(s, recent=3, order="n"):
    up, text = db.execute("SELECT upto, text FROM summary WHERE "
                          "session = ?", (s,)).fetchone()
    rows = db.execute(f"SELECT n, who, text FROM msgs WHERE session "
                      f"= ? AND n > ? ORDER BY {order} LIMIT ?",
                      (s, up, recent)).fetchall()
    return [f"summary to {up}: {text}"] + [f"{n} {w}: {t}"
                                           for n, w, t in rows]

for line in resume("S1"):
    print(line)
ties = db.execute("SELECT COUNT(*) FROM (SELECT at_ms FROM msgs GROUP "
                  "BY session, at_ms HAVING COUNT(*) > 1)").fetchone()
print("timestamps shared by two messages:", ties[0])
print("rows written for 7 turns:", db.execute(
      "SELECT COUNT(*) FROM msgs").fetchone()[0])
