# Q2: run agent-written SQL safely. The rules live in the database
# engine (SQLite's authorizer), not in the prompt.
import os, sqlite3, time

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                  "shop.db")
ALLOWED = {"orders", "customers", "order_items", "order_promos"}
PII = {("customers", "email")}
OK, DENY = sqlite3.SQLITE_OK, sqlite3.SQLITE_DENY

class Blocked(Exception):
    """The guard refused the query; the message says why."""

def authorizer(action, arg1, arg2, dbname, source):
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION,
                  sqlite3.SQLITE_RECURSIVE):
        return OK
    if action == sqlite3.SQLITE_READ:
        if arg1 not in ALLOWED or (arg1, arg2) in PII:
            return DENY
        return OK
    return DENY        # INSERT, UPDATE, DELETE, PRAGMA, ATTACH, ...

def run_guarded(sql, max_rows=1000, max_seconds=2.0, path=DB):
    if not sql or not sql.strip():
        raise ValueError("empty SQL")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    deadline = time.perf_counter() + max_seconds
    db.set_progress_handler(
        lambda: time.perf_counter() > deadline, 10_000)
    db.set_authorizer(authorizer)
    try:
        cur = db.execute(sql)
        rows = cur.fetchmany(max_rows + 1)
        cols = [d[0] for d in cur.description]
    except sqlite3.DatabaseError as e:
        raise Blocked(str(e)) from None
    finally:
        db.close()
    if len(rows) > max_rows:
        raise Blocked(f"over {max_rows} rows: aggregate or add LIMIT")
    return cols, rows
