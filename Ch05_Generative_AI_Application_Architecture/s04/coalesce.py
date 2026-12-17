# Step 5.6: tokens arriving within 50 ms go out as one event, to cut
# the event count by about three. The bug was in the id each chunk got.
def coalesce_buggy(timed_tokens, window=0.05):
    """timed_tokens: [(seconds, token)]. Returns [(id, text)]."""
    chunks, start, buf = [], None, []
    for t, tok in timed_tokens:
        if buf and t - start >= window:
            chunks.append((len(chunks) + 1, "".join(buf)))  # chunk no.
            buf = []
        if not buf:
            start = t
        buf.append(tok)
    if buf:
        chunks.append((len(chunks) + 1, "".join(buf)))
    return chunks

def coalesce(timed_tokens, window=0.05):
    """Same chunks, but each id is the offset of its last token, the
    same numbering the resume path (stream_events.seq) uses."""
    chunks, start, buf, n = [], None, [], 0
    for t, tok in timed_tokens:
        if buf and t - start >= window:
            chunks.append((n, "".join(buf)))           # token offset
            buf = []
        if not buf:
            start = t
        buf.append(tok)
        n += 1
    if buf:
        chunks.append((n, "".join(buf)))
    return chunks
