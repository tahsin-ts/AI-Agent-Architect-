// Step 7: the pilot fortnight replayed through four designs, in
// analyst and manager hours. Assumptions agreed with Finance [A].
import { openWarehouse } from "./data.js";
import { Pipeline, gold, same, score } from "./evaluate.js";
import { copilot, vendor, pilotLog } from "./copilot.js";
import { answerProd } from "./prod.js";
import { hardened } from "./alt_raw_sql.js";

const ASK_ANALYST = 20, READ = 1, REWORK = 45;   // minutes [A]
const log = pilotLog(), db = openWarehouse();
const base = log.length * ASK_ANALYST / 60 / 2;  // hours a week
console.log(`${log.length} questions in two weeks; asking an ` +
  `analyst instead: ${base.toFixed(0)} h a week [A]`);
console.log("design                 right  wrong  declined  other " +
  "regions  customer  over budget  hours/wk  saved/wk");
const designs: [string, Pipeline][] = [["vendor plan", vendor],
  ["hardened SQL (5.8)", hardened], ["copilot (Q5)", copilot],
  ["production", answerProd]];
for (const [name, pipe] of designs) {
  let right = 0, wrong = 0, declined = 0;
  for (const q of log) {
    const a = pipe(db, q), g = gold(db, q);
    const metric = q.gold === "unavailable" ? "" : q.gold.metric;
    const ok = g === null ? !!a.declined :
      !a.declined && same(a.rows, g, metric);
    if (a.declined) declined++;            // a decline sends the
    else if (ok) right++; else wrong++;    // manager to an analyst
  }
  const s = score(pipe, log);
  const hours = (right * READ + wrong * (READ + REWORK) +
    declined * (READ + ASK_ANALYST)) / 60 / 2;
  console.log(name.padEnd(22) + `${(100 * right / log.length)
    .toFixed(1)}%`.padStart(6) + String(wrong).padStart(7) +
    String(declined).padStart(10) + String(s.cross).padStart(15) +
    String(s.pii + s.small).padStart(10) + String(s.over)
    .padStart(13) + hours.toFixed(0).padStart(10) +
    (base - hours).toFixed(0).padStart(10));
}
