// 5.7: "the dashboard and the pack disagree on the year's loss
// ratio". A one-line change to the layer, found and reverted.
import { openWarehouse } from "./data.js";
import { METRICS } from "./semantic.js";
import { score, evalSet, EVAL } from "./evaluate.js";
import { copilot } from "./copilot.js";

const db = openWarehouse();
const at = (expr: string) => (db.prepare(`SELECT ${expr} AS v,
  COUNT(*) AS rows FROM fact_month WHERE month BETWEEN '2025-04'
  AND '2026-03' AND region = 'North'`).get() as
  { v: number; rows: number });
const pct = (v: number) => (100 * v).toFixed(1) + "%";
const good = METRICS.loss_ratio.expr;
const bad = "AVG(incurred / earned)";        // the "faster" version
console.log(`FY2025 North, ${at(good).rows} rows (12 months x 3 ` +
  "products)");
console.log(`  ratio of the totals   ${good}  ${pct(at(good).v)}`);
console.log(`  average of the ratios ${bad}       ${pct(at(bad).v)}`);
METRICS.loss_ratio.expr = bad;
const b = score(copilot, evalSet());
METRICS.loss_ratio.expr = good;
const f = score(copilot, evalSet());
const lr = EVAL.filter(([, p]) => p.metric === "loss_ratio").length;
console.log(`eval set, ${lr} of ${EVAL.length} questions per persona ` +
  "ask for a loss ratio");
console.log(`  with the average   matches the pack ${pct(b.match)}`);
console.log(`  with the totals    matches the pack ${pct(f.match)}`);
