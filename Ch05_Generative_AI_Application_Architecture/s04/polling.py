# Alternative: short polling instead of SSE. The client asks every
# `every` s "anything after token N?"; the server answers from the
# same stored events. Plain request/response: no long-lived socket.
import json

def poll_answer(stored, after):
    """Server side: one poll. stored = tokens produced so far."""
    new = stored[after:]
    return {"tokens": new, "next": after + len(new)}

def run_polling(timed_tokens, every, header_bytes=420):
    """Client side on a simulated clock. timed_tokens: [(t, tok)]
    with the time each token was produced. Returns what the user
    saw and what it cost the network and the server."""
    t, after, first, polls, sent = 0.0, 0, None, 0, 0
    end = timed_tokens[-1][0]
    while after < len(timed_tokens):
        t += every
        polls += 1
        ready = [tok for at, tok in timed_tokens if at <= t]
        body = json.dumps(poll_answer(ready, after))
        sent += header_bytes + len(body)       # request + reply
        got = len(ready) - after
        if got and first is None:
            first = t
        after = len(ready)
    return {"first_text_s": first, "done_s": t, "polls": polls,
            "bytes": sent, "late_by_s": round(t - end, 3)}
