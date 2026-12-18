// Step 8: where the time goes for one question, measured on the
// build machine [M]. The model call is assumed [A].
import { performance } from "node:perf_hooks";
import { openWarehouse } from "./data.js";
import { planText } from "./mock_model.js";
import { Plan, check, compile, chart } from "./semantic.js";
import { guard } from "./guard.js";
import { regionsToday } from "./prod.js";
import { evalSet, Row } from "./evaluate.js";
import { say, suppress } from "./copilot.js";

const db = openWarehouse(), qs = evalSet(), ROUNDS = 30;
const t: Record<string, number> = { plan: 0, regions: 0,
  compile: 0, guard: 0, query: 0, answer: 0 };
let n = 0;
for (let k = 0; k < ROUNDS; k++) for (const q of qs) {
  let a = performance.now();
  const tick = (name: string) => { const b = performance.now();
    t[name] += b - a; a = b; };
  const plan = JSON.parse(planText(q.q, q.today)) as Plan;
  if (check(plan)) continue;
  tick("plan");
  const regions = regionsToday(db, q.user, q.today); tick("regions");
  const c = compile(plan, regions, "2026-10");
  if ("refused" in c) continue;
  tick("compile");
  const v = guard(db, c.sql, c.params); tick("guard");
  const rows = db.prepare(v.sql).all(...c.params) as Row[];
  tick("query");
  say(plan, suppress(plan, rows)); chart(plan); tick("answer");
  n++;
}
let total = 0;
console.log(`${n} questions (${qs.length} x ${ROUNDS} rounds), ` +
  "average per question:");
for (const [name, ms] of Object.entries(t)) {
  total += ms / n;
  console.log(`  ${name.padEnd(9)} ${(ms / n).toFixed(3)} ms`);
}
console.log(`  our code  ${total.toFixed(3)} ms`);
console.log("  model call (plan only) 700 ms typical, " +
  "1,800 ms p95 [A]");
