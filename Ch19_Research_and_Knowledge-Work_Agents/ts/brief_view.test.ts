// 8 checks for the brief viewer client.
// tsc -p . && node dist/brief_view.test.js
import { parseLine, toRow, loadBrief, BadShape } from "./brief_view.js";
import { fakeFetch, BRIEF } from "./fake_server.js";

function check(ok: boolean, msg: string) {
  if (!ok) throw new Error(msg);
}
const L = (i: number) => structuredClone(BRIEF.lines[i]);
const bad = (x: unknown) => {
  try { parseLine(x); return false; }
  catch (e) { return e instanceof BadShape; } };

const tests: [string, () => void | Promise<void>][] = [
  ["renders all five lines of the brief", () => {
    const rows = BRIEF.lines.map(parseLine).map(toRow);
    check(rows.map((r: {badge: string}) => r.badge).join() ===
      "green,blue,green,amber,grey", "badges"); }],
  ["contested shows both values", () => {
    const r = toRow(parseLine(L(3)));
    check(r.text.includes("1,200") && r.text.includes("12,000"),
          r.text); }],
  ["superseded names the old value", () => {
    check(toRow(parseLine(L(1))).text.includes("was 8 until 2024-09"),
          "old value"); }],
  ["single-source never gets a green badge", () => {
    check(toRow(parseLine(L(4))).badge === "grey", "badge"); }],
  ["rejects verified with one origin, no primary", () => {
    const x = L(0); x.origins = 1; x.primary = false;
    check(bad(x), "should throw"); }],
  ["rejects a line without citations", () => {
    const x = L(4); x.cites = []; check(bad(x), "should throw"); }],
  ["retries once on 503 with the same request id", async () => {
    const log: string[] = [], ids = new Set<string>();
    const r = await loadBrief("halden-01", fakeFetch(
      [{ status: 503 }, { status: 200, body: BRIEF }], log, ids));
    check(Array.isArray(r) && log.join() === "503,200", log.join());
    check(ids.size === 1, "one request id"); }],
  ["gives up after the timeout, twice", async () => {
    const log: string[] = [];
    const r = await loadBrief("x", fakeFetch(["hang"], log), 20);
    check(typeof r === "string" && log.length === 2, log.join()); }]];

let passed = 0;
for (const [i, [name, fn]] of tests.entries()) {
  let ok = true;
  try { await fn(); } catch { ok = false; }
  passed += Number(ok);
  console.log(`Viewer     ${String(i + 1).padStart(2, "0")} `
    + `${name.padEnd(46)} ${ok ? "ok" : "FAIL"}`);
}
console.log(`${passed}/${tests.length} passed`);
