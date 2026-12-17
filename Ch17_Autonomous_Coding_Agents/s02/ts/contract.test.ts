// 8 checks for diffContract(). tsc -p . && node dist/contract.test.js
import { diffContract, breaking } from "./contract.js";
import { SNAP } from "./snapshots.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const tests: [string, () => void][] = [
  ["same response: no changes", () => check(diffContract(SNAP.before, SNAP.before).length === 0, "same")],
  ["symbol rename keeps the contract", () => check(diffContract(SNAP.before, SNAP.symbol).length === 0, "sym")],
  ["naive rename removes calc_total", () =>
    check(breaking(diffContract(SNAP.before, SNAP.naive)).some((c) => c.path === "$.calc_total"), "naive")],
  ["naive rename adds compute_total, not breaking", () => {
    const c = diffContract(SNAP.before, SNAP.naive);
    check(c.some((x) => x.kind === "added") && breaking(c).length === 1, JSON.stringify(c)); }],
  ["number to string is a type change", () =>
    check(diffContract({ t: 1 }, { t: "1" })[0].kind === "type", "type")],
  ["nested field removal is found", () =>
    check(diffContract({ a: { b: 1, c: 2 } }, { a: { b: 1 } })[0].path === "$.a.c", "nested")],
  ["arrays compare their first element", () =>
    check(diffContract({ l: [{ x: 1 }] }, { l: [{ y: 1 }] }).length === 2, "array")],
  ["null to object is a type change", () =>
    check(diffContract({ a: null }, { a: {} })[0].kind === "type", "null")],
];
let failed = 0;
for (const [name, fn] of tests) {
  try { fn(); console.log(`ok   ${name}`); }
  catch (e) { failed++; console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${tests.length - failed} of ${tests.length} passed`);
if (failed) process.exitCode = 1;
