# Scenario 6 numbers: the agent database that kept growing.
# [A] assumed, [D] derived, [M] measured in the review, [S] simulated.
import random

TOTAL_TB = 1.8              # [M] the transcripts table today
GROWTH_GB = 140             # [M] growth a month
RUNS_MONTH = 25_200 * 30    # [D] batch runs a month (Scenario 01 volume)
CHATS_MONTH = 96_000        # [A] chat sessions a month
CHAT_TURNS = 38             # [M] average turns in a chat session
TURN_KB = 9.0               # [M] new content a turn, before any saving
RUN_STEPS = 4.6             # [M] steps in a batch run
STEP_KB = 22.0              # [M] new content a step (tool outputs are big)
LOAD_MB_S = 1.2             # [A] fetch + parse speed for one JSON blob

# where the bytes go, from a sample of 10,000 sessions [M]
PARTS = [("tool outputs (ERP pages, PDF text)", 0.61),
         ("system prompt and tool list, every turn", 0.18),
         ("model messages", 0.12),
         ("metadata and indexes", 0.06),
         ("user messages", 0.03)]
TOOL_REPEAT = 0.40          # [M] tool outputs identical to one seen before
ZSTD = 4.0                  # [A] compression ratio on JSON text
PRICE = {"database SSD x3 copies": 0.60, "object storage": 0.02,
         "archive": 0.004}  # [A] GBP per GB-month


def rewrite_kb(turns, kb):
    """Whole transcript rewritten every turn: 1 + 2 + ... + n chunks."""
    return kb * turns * (turns + 1) / 2


def month():
    chat_new = CHATS_MONTH * CHAT_TURNS * TURN_KB / 1e6       # GB
    run_new = RUNS_MONTH * RUN_STEPS * STEP_KB / 1e6
    chat_w = CHATS_MONTH * rewrite_kb(CHAT_TURNS, TURN_KB) / 1e6
    run_w = RUNS_MONTH * rewrite_kb(RUN_STEPS, STEP_KB) / 1e6
    return chat_new, run_new, chat_w, run_w


def design_gb(new_gb):
    """What the redesign keeps: tool outputs de-duplicated and compressed
    in object storage; prompts once per version; rows in the database."""
    share = dict(PARTS)
    tool = new_gb * share["tool outputs (ERP pages, PDF text)"]
    obj = tool * (1 - TOOL_REPEAT) / ZSTD
    db = new_gb * (share["model messages"] + share["user messages"]
                   + share["metadata and indexes"])
    return db, obj


def load_s(mb):
    return mb / LOAD_MB_S


def ties(rng, runs=20_000):
    """Runs restored in the wrong order when steps are sorted by time."""
    tied = wrong = 0
    for _ in range(runs):
        n = max(2, int(rng.gauss(RUN_STEPS * 2, 3)))
        t, stamps = 0, []
        for i in range(n):
            # parallel tool calls finish in the same millisecond [A]
            t += 0 if (i and rng.random() < 0.004) else rng.randint(5, 4000)
            stamps.append((t, i))
        if len({s for s, _ in stamps}) < n:
            tied += 1
            order = sorted(stamps, key=lambda s: (s[0], rng.random()))
            if [i for _, i in order] != list(range(n)):
                wrong += 1
    return tied, wrong, runs


def show():
    print("== The transcripts table today [M]")
    print(f"  size {TOTAL_TB} TB, growing {GROWTH_GB} GB a month")
    for k, v in PARTS:
        print(f"  {k:<42} {v:>5.0%}")
    c_new, r_new, c_w, r_w = month()
    print("\n== Bytes a month: kept versus written [D]")
    print(f"  chat sessions: new content {c_new:,.0f} GB, written "
          f"{c_w / 1000:,.1f} TB ({c_w / c_new:,.1f}x, whole blob each turn)")
    print(f"  batch runs:    new content {r_new:,.0f} GB, written "
          f"{r_w:,.0f} GB ({r_w / r_new:,.1f}x)")
    p95_turns = 120                                       # [M] long sessions
    blob = p95_turns * TURN_KB / 1000
    print(f"  a 120-turn session is a {blob:.2f} MB blob; loading it takes "
          f"{load_s(blob):.1f} s, and every turn rewrites it")

    print("\n== The redesign, per month [D]")
    new = GROWTH_GB
    db, obj = design_gb(new)
    print(f"  database rows (messages, steps, metadata) {db:>7,.1f} GB")
    print(f"  object storage (tool outputs, deduped, compressed) "
          f"{obj:>5,.1f} GB")
    print(f"  prompts and tool lists: stored once per version, ~0 GB")
    print(f"  written per turn: only the new rows ({TURN_KB:.0f} KB),"
          f" not the whole session")
    ckpt = 20 * TURN_KB / 1000                            # summary + last 20
    print(f"  resume a 120-turn session: summary + last 20 turns,"
          f" {ckpt * 1000:,.0f} KB, {load_s(ckpt) * 1000:,.0f} ms")

    print("\n== Storage cost a month, after 3 years [D]")
    months = 36
    today = TOTAL_TB * 1000 + GROWTH_GB * months
    cost_old = today * PRICE["database SSD x3 copies"]
    hot = db * 3                                          # 3 months hot [A]
    warm_db = db * (months - 3)
    cost_new = ((hot + warm_db) * PRICE["database SSD x3 copies"] * 0.5
                + obj * months * PRICE["object storage"]
                + TOTAL_TB * 1000 * PRICE["archive"])
    print(f"  as today: {today / 1000:,.1f} TB on database disks,"
          f" £{cost_old:,.0f} a month")
    print(f"  redesign: £{cost_new:,.0f} a month (old partitions"
          f" compressed; old blobs archived)")

    print("\n== Keeping and deleting [D]")
    print("  payment decisions (who approved, what was paid, evidence hash):"
          " keep 7 years")
    print("  personal data in tool outputs: erase within 30 days of a request")
    print("  as today: erasing one person = rewrite every blob that mentions"
          " them;")
    print(f"    a scan of {TOTAL_TB} TB at 400 MB/s takes "
          f"{TOTAL_TB * 1e6 / 400 / 3600:,.1f} h per request")
    print("  redesign: personal fields in their own table, keyed by person;"
          " blobs per tenant encrypted, key deleted to erase a tenant")

    print("\n== Restoring a run from its checkpoint [S]")
    t, w, n = ties(random.Random(29))
    print(f"  runs with two steps in the same millisecond: {t:,} of {n:,}"
          f" ({t / n:.1%})")
    print(f"  restored in the wrong order when sorted by time: {w:,}"
          f" ({w / n:.2%})")
    print(f"  sorted by step number: 0")

    print("\n== Three options [A]")
    rows = [("Rework in Postgres", 10, "low", "keeps SQL, joins, one backup"),
            ("Document database", 16, "medium", "second database to run"),
            ("Event store + objects", 22, "high", "replays, but new skills")]
    for name, wk, risk, note in rows:
        print(f"  {name:<24} {wk:>3} engineer-weeks  risk {risk:<7} {note}")

    print("\n== Scale [D]")
    for x in (1, 3, 10):
        db_x, obj_x = db * x, obj * x
        old_x = GROWTH_GB * x
        print(f"  {x:>2}x  growth as today {old_x:>6,.0f} GB/month   redesign "
              f"db {db_x:>5,.0f} GB + objects {obj_x:>4,.0f} GB   "
              f"writes/s at peak {(CHATS_MONTH * CHAT_TURNS + RUNS_MONTH * RUN_STEPS) * x / (30 * 86_400) * 3:>6,.0f}")


if __name__ == "__main__":
    show()
