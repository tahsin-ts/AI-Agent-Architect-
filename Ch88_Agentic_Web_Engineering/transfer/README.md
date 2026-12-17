# Unfamiliar Problem Transfer · worked examples

The short examples printed in the six Worked Transfer Labs of the
Unfamiliar Problem Transfer part of Chapter 88. Each one shows one engineering principle in a new setting; none
is a production system. Everything runs locally with no outside service, and
every company, figure and address in them is invented.

| File | Lab | Shows |
|---|---|---|
| t01_booking.ts | 01 · hospital booking | shared contract, UTC validation, idempotency, read-back |
| t02_match.py | 02 · pharmacy prices | product identity before price, per-unit normalization, evidence |
| t03_release.py | 03 · regional banking sites | config validation, config-matrix test, per-site pinning |
| t04_outcome.py | 04 · airline baggage tests | outcome assertions, failure classes, retry only transient |
| t05_authorize.py | 05 · email agent | task scope, taint from tool output, approval, DLP |
| t06_route.py | 06 · carrier portals | API/DOM/visual routing, risk, click preflight, read-back |

    ./run_all.sh      # Node 22.18+ runs the .ts file directly; Python 3.10+
