// 8 checks for the review client.
// tsc -p . && node dist/review_client.test.js
import { parseGate, toPanel, approve, BadShape, User }
  from "./review_client.js";
import { fakeFetch, READY } from "./fake_server.js";

const rahim: User = { name: "rahim", role: "senior" };
const nadia: User = { name: "nadia", role: "senior" };
const eng: User = { name: "sumi", role: "engineer" };
function check(ok: boolean, msg: string) {
  if (!ok) throw new Error(msg);
}

const tests: [string, () => void | Promise<void>][] = [
  ["parses a ready verdict", () => {
    const g = parseGate(READY);
    check(g.verdict === "ready" && g.diff.length === 2, "ready"); }],
  ["rejects an unknown verdict", () => {
    try { parseGate({ id: "C-1", verdict: "ok" }); check(false, "");}
    catch (e) { check(e instanceof BadShape, "wrong error"); } }],
  ["no Approve on escalate", () => {
    const p = toPanel(parseGate({ id: "C-9", verdict: "escalate",
      why: "no progress", findings: ["ERROR PROTECTED"] }), nadia);
    check(!p.approve, p.banner); }],
  ["no self-approval above LOW", () => {
    check(!toPanel(parseGate(READY), rahim).approve, "self"); }],
  ["engineer cannot approve MEDIUM", () => {
    check(!toPanel(parseGate(READY), eng).approve, "rank"); }],
  ["retries once on 503, same key", async () => {
    const log: string[] = [], keys = new Set<string>();
    const r = await approve(parseGate(READY), nadia,
                            fakeFetch([503, 200], log, keys));
    check(r === "approved" && log.length === 2, log.join());
    check(keys.size === 1, "a retry must reuse the key"); }],
  ["409 means stale, no retry", async () => {
    const log: string[] = [];
    const r = await approve(parseGate(READY), nadia,
                            fakeFetch([409, 200], log));
    check(r.startsWith("stale") && log.length === 1, r); }],
  ["gives up after two timeouts", async () => {
    const log: string[] = [];
    const r = await approve(parseGate(READY), nadia,
                            fakeFetch(["hang"], log), 20);
    check(r === "not sent: try again" && log.length === 2, r); }]];

let passed = 0;
for (const [i, [name, fn]] of tests.entries()) {
  let ok = true;
  try { await fn(); } catch { ok = false; }
  passed += Number(ok);
  console.log(`Review     ${String(i + 1).padStart(2, "0")} `
    + `${name.padEnd(38)} ${ok ? "ok" : "FAIL"}`);
}
console.log(`${tests.length} tests, ${passed} passed`);
