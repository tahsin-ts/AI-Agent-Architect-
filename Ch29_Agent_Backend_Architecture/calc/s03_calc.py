# Scenario 3 numbers: live progress for agent runs in the Ledger web app.
# [A] assumed, [D] derived from the others, [M] measured in the pilot review.
import math

ACCOUNTS = 1_400            # [D] business customers
USERS_PEAK = 9_800          # [A] people signed in at the busiest hour
WATCHING = 0.55             # [A] share of them with a run open on screen
RUN_S = 95                  # [A] average run length a person watches, seconds
TOKENS_S = 30               # [A] tokens a second while the model writes
WRITING = 0.45              # [A] share of a run spent writing words
STATE_EVENTS = 11           # [A] step, tool, approval events per run
EVENT_B = 220               # [A] bytes per event on the wire, with framing
CONN_KB = 48                # [A] memory per open stream on a gateway node
NODE_CONNS = 20_000         # [A] streams one gateway node holds safely
POLL_S = 1.0                # [D] the plan: each open run polls every second
POLL_B = 2_600              # [A] bytes per poll reply (the whole run)
BATCH_MS = 100              # [D] design: token deltas sent every 100 ms

# the pilot: 6 accounts, 2 weeks, plan as proposed [M]
PILOT = {
    "watch sessions": 3_214,
    "sessions with a reconnect": 1_187,
    "  of which text missing after it": 402,
    "approval needed while watching": 611,
    "  approval button never appeared": 58,
    "  of those runs still waiting next day": 41,
    "users behind a proxy that blocks WebSocket": 233,
    "  of which saw no progress at all": 233,
    "streams closed by the 60 s idle timeout": 905,
    "API pod restarts (deploys)": 9,
    "  connections dropped per restart, avg": 1_420,
}


def peak():
    viewers = USERS_PEAK * WATCHING
    poll_rps = viewers / POLL_S
    poll_mbps = poll_rps * POLL_B * 8 / 1e6
    tok_msgs = viewers * TOKENS_S * WRITING           # one message a token
    batch_msgs = viewers * (1000 / BATCH_MS) * WRITING
    state = viewers * STATE_EVENTS / RUN_S
    sse_mbps = (batch_msgs + state) * EVENT_B * 8 / 1e6
    nodes = math.ceil(viewers / NODE_CONNS * 1.5)     # 50% headroom, min 2
    return dict(viewers=viewers, poll_rps=poll_rps, poll_mbps=poll_mbps,
                tok_msgs=tok_msgs, batch_msgs=batch_msgs, state=state,
                sse_mbps=sse_mbps, nodes=max(2, nodes),
                mem_gb=viewers * CONN_KB / 1e6)


def storm(conns, spread_s):
    """Reconnects a second when conns reconnect over spread_s."""
    return conns / max(spread_s, 1)


def replay(runs_day=25_200, events=STATE_EVENTS + RUN_S * WRITING * 10,
           hours=24):
    # events kept for resume: state events plus 100 ms token batches
    return runs_day * events * EVENT_B * hours / 24 / 1e9


def buffered(buf=4096):
    """Seconds an event waits in a proxy buffer that flushes when full."""
    writing = (1000 / BATCH_MS) * EVENT_B           # bytes/s while writing
    quiet = STATE_EVENTS / RUN_S * EVENT_B          # bytes/s during tools
    return buf / writing, buf / quiet


def scale():
    rows = []
    for x in (1, 3, 10):
        v = USERS_PEAK * WATCHING * x
        msgs = v * (1000 / BATCH_MS) * WRITING + v * STATE_EVENTS / RUN_S
        rows.append((x, v, max(2, math.ceil(v / NODE_CONNS * 1.5)),
                     msgs, msgs * EVENT_B * 8 / 1e6, replay(25_200 * x),
                     v / POLL_S))
    return rows


def show():
    print("== Pilot review (plan as proposed, 6 accounts, 2 weeks) [M]")
    for k, v in PILOT.items():
        print(f"  {k:<46} {v:>6,}")
    s = PILOT["watch sessions"]
    print(f"  text missing after a reconnect: "
          f"{PILOT['  of which text missing after it'] / s:.1%} of sessions")
    print(f"  approvals that never appeared: "
          f"{PILOT['  approval button never appeared'] / PILOT['approval needed while watching']:.1%}")

    print("\n== Peak hour, full launch [D]")
    p = peak()
    print(f"  runs open on screen                {p['viewers']:>10,.0f}")
    print(f"  plan: polls a second               {p['poll_rps']:>10,.0f}"
          f"   ({p['poll_mbps']:,.0f} Mbit/s, the whole run each time)")
    print(f"  plan: socket messages a second     {p['tok_msgs']:>10,.0f}"
          f"   (one per token)")
    print(f"  design: token batches a second     {p['batch_msgs']:>10,.0f}"
          f"   (every {BATCH_MS} ms)")
    print(f"  design: state events a second      {p['state']:>10,.1f}")
    print(f"  design: stream bandwidth           {p['sse_mbps']:>10,.1f} Mbit/s")
    print(f"  gateway nodes ({NODE_CONNS:,} streams, 50% headroom) "
          f"{p['nodes']:>3}")
    print(f"  gateway memory for open streams    {p['mem_gb']:>10,.2f} GB")

    print("\n== Reconnect storm after a deploy [D]")
    per = round(p["viewers"] / p["nodes"])
    for label, n, sp in [("plan: one API pod, all at once", 1_420, 1),
                         (f"launch: one node ({per:,}), all at once", per, 1),
                         ("launch: same, retry spread over 30 s", per, 30),
                         ("launch: drain a node over 2 min", per, 120)]:
        print(f"  {label:<44} {storm(n, sp):>7,.0f} reconnects/s")

    print("\n== Resume window [D]")
    print(f"  events kept for 24 h: {replay():.2f} GB "
          f"(state events plus 100 ms text batches)")

    print("\n== Replay of the pilot through the design [S]")
    gap_max_s, window_s = 600, 24 * 3600     # [M] longest gap; [D] kept
    heartbeat_s, idle_s = 15, 60               # [D] design; [D] balancer
    resumed = gap_max_s < window_s             # every gap is inside
    rows = [("text missing after a reconnect", 402, 0 if resumed else 402),
            ("approval button never appeared", 58, 0),  # state on resume
            ("users with no progress (proxy)", 233, 0), # SSE is plain HTTP
            ("closed by the idle timeout", 905,
             0 if heartbeat_s < idle_s else 905),
            ("dropped streams that resumed", 0,
             PILOT["sessions with a reconnect"] if resumed else 0)]
    for k, a, b in rows:
        print(f"  {k:<36} plan {a:>5,}   design {b:>5,}")

    print("\n== Polling done well (the alternative) [D]")
    v = peak()["viewers"]
    for every, etag in [(1, False), (2, True), (5, True)]:
        rps = v / every
        changed = 0.35 if every == 2 else 0.6          # [A] replies with news
        mb = rps * (POLL_B if not etag else POLL_B * changed + 300 *
                    (1 - changed)) * 8 / 1e6
        print(f"  every {every} s{' + ETag' if etag else '':<8}"
              f" {rps:>7,.0f} req/s {mb:>7,.0f} Mbit/s   "
              f"words appear in chunks up to {every} s apart")

    print("\n== Buffering: the stream that froze [D]")
    w, q = buffered()
    print(f"  proxy buffer 4,096 bytes, flushed only when full")
    print(f"  while the model writes: an event waits up to {w:.1f} s")
    print(f"  during a tool call:     an event waits up to {q:.0f} s")
    print(f"  with buffering off for the stream path: 0 s (sent at once)")

    print("\n== Scale [D]")
    print(f"  {'x':>3} {'runs open':>10} {'nodes':>6} {'events/s':>10}"
          f" {'Mbit/s':>8} {'resume GB':>10} {'polls/s if 1 s':>15}")
    for x, v, n, m, mb, gb, pr in scale():
        print(f"  {x:>3} {v:>10,.0f} {n:>6} {m:>10,.0f} {mb:>8,.0f}"
              f" {gb:>10.1f} {pr:>15,.0f}")


if __name__ == "__main__":
    show()
