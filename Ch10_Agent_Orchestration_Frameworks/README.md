# Chapter 10 · Standard scenarios · code (v2)

Everything here runs with Python 3 and the standard library; the TypeScript parts need `tsc` and Node 22.
No language model, ERP or mail service is called: all of them are mocks, and every number in the book comes
from the scripts below (outputs saved in each `out/` folder).

## s04 · The Purchase Order Issued Twice
    cd s04
    python3 crash.py            # Step 5.3 crash matrix
    python3 store.py            # Step 5.4 schema and queries
    python3 incidents.py        # Step 5.5 five incidents
    python3 debug_key.py bug; python3 debug_key.py fix   # Step 5.6
    python3 compare_designs.py  # Step 5.7 keys against look-up
    python3 dryrun.py           # every dry-run value in Step 5
    python3 sim.py              # Step 7: 200 requests, three designs
    python3 perf.py; python3 scale_calc.py   # Step 8
    python3 test_v2.py; python3 test_prod.py # 16 + 16 checks
    cd ts && tsc -p . && node dist/approve.test.js   # 11 checks

## s06 · The Deploy That Stranded 212 Paused Runs (uses ../s04)
    cd s06
    python3 deploy_sim.py       # Step 5.3 three deploys
    python3 store.py            # Step 5.4 release queries
    python3 incidents.py        # Step 5.5 five incidents
    python3 debug_budget.py     # Step 5.6
    python3 compare_designs.py  # Step 5.7 pin, migrate, restart
    python3 dryrun.py           # every dry-run value in Step 5
    python3 replay.py; python3 sim.py        # Step 7
    python3 perf.py; python3 scale_calc.py   # Step 8
    python3 test_v2.py; python3 test_prod.py # 13 + 13 checks
    cd ts && tsc -p . && node dist/graphdiff.test.js # 10 checks

The worked numbers for the four non-coding scenarios (S01, S02, S03, S05) come from ../calc.
