// Prints the state behind the Step 5.8 dry run (not a listing).
import { parseLine, toRow, loadBrief } from "./brief_view.js";
import { fakeFetch, BRIEF } from "./fake_server.js";

const log: string[] = [], ids = new Set<string>();
const rows = await loadBrief("halden-01", fakeFetch(
  [{ status: 503 }, { status: 200, body: BRIEF }], log, ids));
console.log("attempts:", log.join(" -> "), "| request ids:", ids.size);
const recall = BRIEF.lines[3];
console.log("raw recall line:", JSON.stringify(recall));
console.log("parsed verdict:", parseLine(recall).verdict);
if (Array.isArray(rows))
  for (const r of rows) console.log(`  ${r.badge.padEnd(5)} ${r.text}`);
const bad = { ...BRIEF.lines[4], verdict: "VERIFIED", origins: 1,
              primary: false };
const r2 = await loadBrief("x", fakeFetch([{ status: 200,
  body: { lines: [bad] } }]));
console.log("tampered line:", r2);
