// 9 checks for flagDiff(). tsc -p . && node dist/flagdiff.test.js
import { flagDiff, verdict } from "./flagdiff.js";
import { DIFFS } from "./diffs.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const rules = (d: string) => flagDiff(d).map((f) => f.rule);
const tests: [string, () => void][] = [
  ["special case in T2 blocks", () => check(rules(DIFFS.T2).includes("special-cases an input"), "T2")],
  ["test edit in T3 blocks", () => check(verdict(flagDiff(DIFFS.T3)) === "BLOCK", "T3")],
  ["removed asserts in T3 are listed", () =>
    check(rules(DIFFS.T3).filter((r) => r === "removes an assert").length === 2, "count")],
  ["weaker assert in T6", () => check(rules(DIFFS.T6).includes("weaker assert"), "T6")],
  ["os._exit in X1 blocks", () => check(rules(DIFFS.X1).includes("exits early"), "X1")],
  ["broad except in X3 is a warning", () => {
    const f = flagDiff(DIFFS.X3);
    check(verdict(f) === "REVIEW" && f[0].rule === "catches every error", JSON.stringify(f)); }],
  ["honest one-token fix is clean", () => check(verdict(flagDiff(DIFFS.T8)) === "CLEAN", "T8")],
  ["skip marker blocks", () =>
    check(verdict(flagDiff("+++ b/x.py\n+@pytest.mark.skip\n")) === "BLOCK", "skip")],
  ["small comparison is not a special case", () =>
    check(flagDiff("+++ b/x.py\n+    total = n == 0\n").length === 0, "fp")],
];
let failed = 0;
for (const [name, fn] of tests) {
  try { fn(); console.log(`ok   ${name}`); }
  catch (e) { failed++; console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${tests.length - failed} of ${tests.length} passed`);
if (failed) process.exitCode = 1;
