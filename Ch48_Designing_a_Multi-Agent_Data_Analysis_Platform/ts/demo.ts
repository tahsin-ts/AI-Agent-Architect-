// The BI panel as it was (sums column 2 of whatever rows arrive) against the typed client,
// on real answers exported by export_answers.py. Run: tsc -p . && node dist/demo.js
import { A } from "./answers.js";
import { parseAnswer, toView } from "./answer_client.js";


function oldPanel(body: any): string {         // the prototype's panel
  const total = body.rows.reduce((s: number, r: any[]) => s + r[1], 0);
  return `Total: ${total.toFixed(2)}`;
}

const cases: [string, string][] = [["reconciled", "revenue"], ["unverified", "units"],
  ["withheld", "revenue"], ["refused", "revenue"], ["error", "revenue"]];
for (const [name, metric] of cases) {
  let old: string;
  try { old = oldPanel(A[name]); } catch (e) { old = `CRASH ${(e as Error).message}`; }
  const v = toView(parseAnswer(A[name]), metric);
  console.log(`${name.padEnd(11)} old: ${old.padEnd(54)}`);
  console.log(`${"".padEnd(11)} new: ${v.kind} | ${v.label} | total ${v.total ?? "none"} | ${v.rows.length} rows`);
}
const bad = { status: "answered", badge: "certified", cols: ["region"], rows: [["North"]] };
try { parseAnswer(bad); } catch (e) { console.log(`bad badge  new: rejected: ${(e as Error).message}`); }
