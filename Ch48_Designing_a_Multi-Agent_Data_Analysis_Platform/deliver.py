# Q5d: the Monday revenue report reaches the leadership channel once,
# even when the job is retried or a worker dies halfway through.
import sqlite3

OUTBOX = """CREATE TABLE IF NOT EXISTS outbox(
  key     TEXT PRIMARY KEY,         -- report and week, e.g. rev:W41
  msg_id  TEXT NOT NULL,
  sent_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"""

def render(result, week):
    """Numbers go out only with a badge; a withheld answer says so."""
    if result["status"] != "answered":
        return (f"Q3 revenue ({week}): held back, finance is "
                "checking it. No number is shown until it reconciles.")
    total = sum(r[1] for r in result["rows"])
    return (f"Q3 revenue ({week}): {total:,.2f} "
            f"[{result['badge']}]")

def deliver(report, week, result, chat, outbox, crash=None):
    outbox.execute(OUTBOX)
    key = f"{report}:{week}"
    row = outbox.execute("SELECT msg_id FROM outbox WHERE key = ?",
                         (key,)).fetchone()
    if row:
        return row[0], "already sent"     # our own record says done
    msg_id = chat.post("#leadership", render(result, week), key=key)
    if crash == "after_post":
        raise SystemExit("worker died before recording the send")
    with outbox:
        outbox.execute("INSERT INTO outbox(key, msg_id) VALUES (?, ?)",
                       (key, msg_id))
    return msg_id, "sent"
