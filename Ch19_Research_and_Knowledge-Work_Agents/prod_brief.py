"""Q5c. One research job, production shape: lease the job, fetch
each search hit once through the guarded Fetcher, save it durably,
skip what failed, then verify and publish the brief exactly once.
A crash part-way is resumed by the next worker from the store."""
from extract import extract_claims
from origins import origins
from verdict import verdict
from brief import LABEL, mock_search, write_line
from fetch import FetchError

class Crash(Exception):
    pass

def url_of(d):
    return f"https://{d['publisher']}/{d['id']}"

def run_job(store, fetcher, corpus, job, worker, queries, now,
            crash_after=None, max_searches=60):
    if store.state(job) == "done":            # published already
        return {"status": "already", "key": f"{job}:v1"}
    if not store.lease(job, worker, now):
        return {"status": "busy"}               # someone else has it
    hits = {}
    for q in queries[:max_searches]:          # budget from 19.1 [D]
        for d in mock_search(corpus, q):
            hits[url_of(d)] = d
    done = store.fetched(job)                 # resume: skip these
    skipped, new, fetched_now = [], 0, 0
    for url, d in sorted(hits.items()):
        if url in done:
            continue
        if crash_after is not None and fetched_now == crash_after:
            raise Crash(f"worker {worker} died after "
                        f"{fetched_now} fetches")
        try:
            text, flags = fetcher.fetch(url)
        except FetchError as e:
            skipped.append((d["id"], str(e)))
            continue
        fetched_now += 1
        new += store.save_doc(job, url, text, bool(flags))
    rows = store.db.execute(
        "SELECT url, body FROM doc WHERE job=?", (job,)).fetchall()
    docs = []
    for url, body in rows:                   # metadata + saved body
        meta = dict(hits[url])
        meta["text"] = body
        docs.append(meta)
    claims = [c for d in docs for c in extract_claims(d)]
    origin = origins(docs)
    dtype = {d["id"]: d["type"] for d in docs}
    by_id = {d["id"]: d for d in docs}
    lines = []
    for attr in LABEL:
        cs = [c for c in claims if c["attr"] == attr]
        if cs:
            v, g, gs = verdict(cs, origin, dtype)
            lines.append([v, write_line(attr, v, g, gs, by_id,
                                        origin)])
    if skipped:                               # say what is missing
        ids = ", ".join(i for i, _ in skipped)
        lines.append(["NOT READ", f"{ids}: failed after retries"])
    key, first = store.publish(job, 1, lines)
    return {"status": "published" if first else "already",
            "key": key, "docs": len(docs), "new": new,
            "skipped": skipped, "lines": lines}
