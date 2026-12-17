# Step 8: scaling the index and the rename service. Labels: [A] assumption, [D] vendor
# documentation, [S] from the Step 7 simulation or perf.py, [M] measured by Kestrel.
import json

rows = json.load(open("out/sim_rows.json"))
US_LINE, REPARSE_MS = 15.7, 12.7                    # perf.py, all four packages / one big file
LINES, FILES = 1_200_000, 9_000                     # the monorepo [M]
n = len(rows)
correct = {d: sum(r[d] == "correct" for r in rows) / n for d in ("naive", "scoped", "production")}
notes = sum(r["notes"] for r in rows) / n

def line(label, value, tag):
    print(f"  {label:62} {value:>14} {tag}")

print("Today")
line("monorepo size", "1.2M lines, 9,000 files", "[M]")
line("index build per line, standard library sample", f"{US_LINE} us", "[S]")
full = LINES * US_LINE / 1e6
line("full index build, one core", f"{full:.0f} s", "[S]")
line("full index build, 8 workers (files split, merged after)", f"{full / 8:.1f} s", "[S]")
line("commits a day touching Python files", "1,400", "[M]")
line("files per commit (median)", "3", "[A]")
line("incremental update per changed file (re-parse + rescope)", f"{REPARSE_MS * 2:.0f} ms", "[S]")
line("index CPU a day for incremental updates", f"{1400 * 3 * REPARSE_MS * 2 / 1000 / 60:.1f} min", "[S]")
REFS_LINE = (43 + 993 + 308 + 366) / 32_645            # perf.py: resolved uses per line
mem = LINES * REFS_LINE
line(f"index rows ({REFS_LINE:.3f} resolved uses per line, perf.py)", f"{mem / 1e3:,.0f}k", "[S]")
line("SQLite size at ~80 bytes a row", f"{mem * 80 / 1e6:.1f} MB", "[A]")
line("rename requests a week", "40", "[M]")
for d in ("naive", "scoped", "production"):
    line(f"share left correct, {d}", f"{correct[d]:.1%}", "[S]")
line("spots per rename left for a person (strings, untyped calls)", f"{notes:.2f}", "[S]")
print("Scaling table: 1x / 3x / 10x repository size, same rename rate")
for m in (1, 3, 10):
    line(f"{m}x: lines", f"{LINES * m / 1e6:.1f}M", "[A]")
    line(f"{m}x: full build on 8 workers", f"{LINES * m * US_LINE / 1e6 / 8:.0f} s", "[S]")
    line(f"{m}x: index size", f"{mem * m * 80 / 1e6:,.1f} MB", "[A]")
    line(f"{m}x: incremental CPU a day (commits scale with size)", f"{1400 * m * 3 * REPARSE_MS * 2 / 60000:.1f} min", "[S]")
print("Sensitivity: how often each trap appears [S, from sim rows]")
for trap in ("same name in another module", "public JSON field", "relative import"):
    has = [r for r in rows if trap in r["traps"]]
    no = [r for r in rows if trap not in r["traps"]]
    for d in ("naive", "scoped"):
        a = sum(r[d] == "correct" for r in has) / len(has)
        b = sum(r[d] == "correct" for r in no) / len(no)
        line(f"{d}: correct with / without '{trap}'", f"{a:.0%} / {b:.0%}", "[S]")
