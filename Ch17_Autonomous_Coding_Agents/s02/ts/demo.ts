// Dry run for Step 5.8: the check on the real responses
// from before and after each rename (snapshots.ts).
import { diffContract, breaking } from "./contract.js";
import { SNAP } from "./snapshots.js";

for (const name of ["naive", "symbol"]) {
  const c = diffContract(SNAP.before, SNAP[name]);
  const b = breaking(c);
  console.log(`${name.padEnd(7)} ${b.length ? "BLOCK" : "PASS "} ` +
    (c.map((x) => `${x.kind} ${x.path}`).join("; ") || "no change"));
}
