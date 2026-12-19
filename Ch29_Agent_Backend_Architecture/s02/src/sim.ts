// Step 7: the month-end pilot through four designs, and what each
// costs the finance teams in rework. [S]
import { MIN } from "./data.js";
import { PILOT, pilot, play } from "./evaluate.js";
import { plan } from "./plan.js";
import { pool } from "./pool.js";
import { alt } from "./alt_dispatch.js";
import { prod } from "./prod.js";

const REVERSE = 30, CHASE = 15;           // minutes each [A]

console.log(`${"design".padEnd(24)}${"twice".padStart(6)}`
  + `${"lost".padStart(6)}${"live p95".padStart(10)}`
  + `${"small p95".padStart(11)}${"429s".padStart(7)}`
  + `${"crashes".padStart(9)}${"rework h".padStart(10)}`);
for (const d of [plan, pool(), alt, prod]) {
  const r = await play(d, pilot(), PILOT);
  const hours = (r.dup * REVERSE + r.lost * CHASE) / 60;
  console.log(`${d.name.padEnd(24)}${String(r.dup).padStart(6)}`
    + `${String(r.lost).padStart(6)}`
    + `${(r.p95Live / 1000).toFixed(1).padStart(8)} s`
    + `${(r.p95Small / MIN).toFixed(1).padStart(7)} min`
    + `${(r.r429 * 100).toFixed(1).padStart(6)}%`
    + `${String(r.crashes).padStart(9)}`
    + `${hours.toFixed(0).padStart(10)}`);
}
