# Step 5.6 run: the client reads coalesced live events, its connection drops after 20 events,
# and it reconnects with Last-Event-ID. The resume path replays stored tokens with seq > id.
from model import TOKENS, MockModel
from coalesce import coalesce_buggy, coalesce

TIMED = [(MockModel.FIRST_TOKEN_S + i * MockModel.PER_TOKEN_S, t) for i, t in enumerate(TOKENS)]
FULL = "".join(TOKENS)

def session(chunker, drop_after=20):
    live = chunker(TIMED)
    seen = live[:drop_after]
    last_id = seen[-1][0]
    replay = TOKENS[last_id:]                      # stream_events WHERE seq > last_id
    text = "".join(c for _, c in seen) + "".join(replay)
    return live, seen, last_id, text

if __name__ == "__main__":
    for name, fn in (("buggy ids (chunk numbers)", coalesce_buggy), ("fixed ids (token offsets)", coalesce)):
        live, seen, last_id, text = session(fn)
        shown = len("".join(c for _, c in seen))
        print(f"== {name} ==")
        print(f"live events for one answer: {len(live)} (instead of {len(TOKENS)} token events)")
        print(f"last 3 events before the drop: {seen[-3:]}")
        print(f"reconnect with Last-Event-ID: {last_id} -> replay starts at token {last_id + 1}: "
              f"{TOKENS[last_id]!r}")
        print(f"answer on screen {len(text)} chars vs {len(FULL)} expected; correct: {text == FULL}")
        if text != FULL:
            print(f"   repeated text after the reconnect: {FULL[len(''.join(TOKENS[:last_id])):shown]!r}")
        print()
