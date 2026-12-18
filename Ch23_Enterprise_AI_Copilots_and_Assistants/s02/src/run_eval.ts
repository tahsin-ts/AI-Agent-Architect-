// Step 4: the vendor plan scored three ways on the same five
// requirements: its own demo test, the eval set, the pilot replay.
import { REGIONS } from "./data.js";
import { score, show, evalSet, EVAL, Question } from "./evaluate.js";
import { vendor, pilotLog } from "./copilot.js";

const demo: Question[] = EVAL.filter(([, p]) =>
  p.metric !== "largest_claims").map(([q, gold]) =>
  ({ user: "fd", q, today: "2026-11-20", allowed: REGIONS, gold }));
show("Vendor demo (finance director, all regions)",
  score(vendor, demo));
show("Eval set (each persona)", score(vendor, evalSet()));
show("Pilot fortnight replayed", score(vendor, pilotLog()));
