# Chapter 29 · Worked transfer labs

One short example per scenario, used in the worked transfer lab at the end of it.
No model or outside service is called; every number is assumed [A] or seeded [S].

| File | Lab | Language |
|---|---|---|
| t01_resume.py | Visa agent API: one application per key, resume by version | Python + SQL |
| t02_lanes.ts | Overnight translation jobs: a turn per firm, leases and fences | TypeScript |
| t03_resume.ts | Courier dispatch: numbered events, resume from the last one, state first | TypeScript |
| t04_tokens.py | Hospital rota agent: a run token for one ward, checked by the tool gateway | Python |
| t05_inbox.py | Marketplace order webhooks: signature, inbox, apply in version order | Python + SQL |
| t06_history.py | Telecom support chat: append-only messages, resume by number with a summary | Python + SQL |

Run: `sh run_all.sh` (Python 3, Node 22 with type stripping). Output goes to `out/`.
