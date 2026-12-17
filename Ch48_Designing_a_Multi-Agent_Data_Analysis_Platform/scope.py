# Q5a: every query runs in the asking user's scope. Temp views shadow
# the tables, so rows outside the user's region are not there, and
# neither is the email column. The model's SQL does not change.
import sqlite3, time
from guard import DB, Blocked

REGIONS = {"North", "South", "East", "West"}
VIEWS = {                      # {f} is the user's row filter
  "customers": "SELECT c.id, c.region, c.signup_date "
               "FROM main.customers c WHERE {f}",
  "orders": "SELECT o.* FROM main.orders o JOIN main.customers c "
            "ON c.id = o.customer_id WHERE {f}",
  "order_items": "SELECT i.* FROM main.order_items i "
                 "JOIN main.orders o ON o.id = i.order_id "
                 "JOIN main.customers c ON c.id = o.customer_id "
                 "WHERE {f}",
  "order_promos": "SELECT p.* FROM main.order_promos p "
                  "JOIN main.orders o ON o.id = p.order_id "
                  "JOIN main.customers c ON c.id = o.customer_id "
                  "WHERE {f}",
}
OK, DENY = sqlite3.SQLITE_OK, sqlite3.SQLITE_DENY

def scoped_auth(action, table, col, dbname, source):
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION,
                  sqlite3.SQLITE_RECURSIVE):
        return OK
    if action == sqlite3.SQLITE_READ:
        if dbname == "temp" and table in VIEWS:
            return OK                   # the user's view of a table
        if dbname == "main" and source in VIEWS:
            return OK                   # read on behalf of a view
    return DENY        # direct main.* reads, writes, PRAGMA, ATTACH

def connect_as(user, path=DB):
    """Two read-only connections in the user's scope, and the data
    version: one guarded for model SQL, one for trusted checks."""
    region = user.get("region")
    if region is not None and region not in REGIONS:
        raise PermissionError(f"unknown region {region!r}")
    f = "1 = 1" if region is None else f"c.region = '{region}'"
    conns = []
    for guarded in (True, False):
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        for name, body in VIEWS.items():
            db.execute(f"CREATE TEMP VIEW {name} AS "
                       + body.format(f=f))
        if guarded:
            db.set_authorizer(scoped_auth)
        conns.append(db)
    version = conns[1].execute(
        "SELECT value FROM main.meta WHERE key = 'data_version'"
    ).fetchone()[0]
    return conns[0], conns[1], version

def run_scoped(db, sql, max_rows=1000, max_seconds=2.0):
    deadline = time.perf_counter() + max_seconds
    db.set_progress_handler(
        lambda: time.perf_counter() > deadline, 10_000)
    try:
        cur = db.execute(sql)
        rows = cur.fetchmany(max_rows + 1)
    except sqlite3.DatabaseError as e:
        raise Blocked(str(e)) from None
    if len(rows) > max_rows:
        raise Blocked(f"over {max_rows} rows: aggregate or add LIMIT")
    return [d[0] for d in cur.description], rows
