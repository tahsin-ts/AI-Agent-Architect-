// Dry run for Step 5.8: the bot on the six diffs today's
// loop produced (diffs.ts is written by make_diffs.py).
import { flagDiff, verdict } from "./flagdiff.js";
import { DIFFS } from "./diffs.js";

for (const [task, diff] of Object.entries(DIFFS)) {
  const f = flagDiff(diff);
  console.log(`${task}  ${verdict(f).padEnd(6)} ` +
    (f.map((x) => `${x.rule} (${x.file})`).join("; ") || "-"));
}
