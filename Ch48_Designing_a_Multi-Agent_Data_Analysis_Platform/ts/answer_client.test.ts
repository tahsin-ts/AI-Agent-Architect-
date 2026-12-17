// 8 checks for the typed client. Run: tsc -p . && node dist/answer_client.test.js
import { A } from "./answers.js";
import { parseAnswer, toView, ask, BadShape } from "./answer_client.js";
import { fakeFetch } from "./fake_server.js";
function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const throws = (x: unknown) => { try { parseAnswer(x); return false; } catch (e) { return e instanceof BadShape; } };

const tests: [string, () => void | Promise<void>][] = [
  ["reconciled answer shows a total", () => {
    const v = toView(parseAnswer(A.reconciled), "revenue");
    check(v.total === "309,398.41" && v.rows.length === 4, String(v.total)); }],
  ["unverified answer has rows, no total", () => {
    const v = toView(parseAnswer(A.unverified), "units");
    check(v.total === null && v.label.startsWith("Not verified"), v.label); }],
  ["withheld never shows a number", () => {
    const v = toView(parseAnswer(A.withheld), "revenue");
    check(v.kind === "held" && v.rows.length === 0 && v.total === null, v.kind); }],
  ["unknown badge is rejected", () =>
    check(throws({ status: "answered", badge: "certified", cols: [], rows: [] }), "accepted")],
  ["ragged row is rejected", () =>
    check(throws({ status: "answered", badge: "checked", cols: ["a", "b"], rows: [["x"]] }), "accepted")],
  ["NaN cell is rejected", () =>
    check(throws({ status: "answered", badge: "checked", cols: ["a"], rows: [[NaN]] }), "accepted")],
  ["retries once on 503 with the same id", async () => {
    const log: string[] = [], ids = new Set<string>();
    const v = await ask("q", "revenue", fakeFetch([{ status: 503 }, { status: 200, body: A.reconciled }], log, ids));
    check(v.kind === "table" && log.join() === "503,200" && ids.size === 1, log.join()); }],
  ["gives up after two timeouts", async () => {
    const log: string[] = [];
    const v = await ask("q", "revenue", fakeFetch(["hang"], log), 20);
    check(v.kind === "failed" && log.length === 2, v.label); }],
];
let passed = 0;
for (const [name, fn] of tests) {
  try { await fn(); passed++; console.log(`PASS  ${name}`); }
  catch (e) { console.log(`FAIL  ${name}: ${(e as Error).message}`); }
}
console.log(`${passed}/${tests.length} passed`);
