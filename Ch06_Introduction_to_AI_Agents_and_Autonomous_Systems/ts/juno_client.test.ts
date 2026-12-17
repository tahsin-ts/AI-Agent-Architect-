// 8 checks for the typed client.
// tsc -p . && node dist/juno_client.test.js
import { parseRun, toView, runJuno, BadShape } from "./juno_client.js";
import { fakeFetch, EVENT, SLOT } from "./fake_server.js";

const done = (calls: unknown[], reply = "Booked it (event E1).") =>
  ({ status: 200, body: { status: "done", reply, calls } });
function check(ok: boolean, msg: string) {
  if (!ok) throw new Error(msg);
}

const tests: [string, () => void | Promise<void>][] = [
  ["parses a done run", () => {
    const r = parseRun(done([SLOT, EVENT]).body);
    check(r.status === "done" && r.calls.length === 2, "calls"); }],
  ["rejects an unknown status", () => {
    try { parseRun({ status: "ok" }); check(false, "no throw"); }
    catch (e) { check(e instanceof BadShape, "wrong error"); } }],
  ["dead without calls is fine", () => {
    const v = toView(parseRun({ status: "dead" }));
    check(v.kind === "failed" && v.receipts.length === 0, "dead"); }],
  ["no receipt, no done badge", () => {
    const v = toView(parseRun(done([SLOT]).body));
    check(v.kind === "info", v.kind); }],
  ["failed write is not a receipt", () => {
    const v = toView(parseRun(done([{ tool: "create_event",
      ok: false, error: "friday 09:00 is already booked" }]).body));
    check(v.receipts.length === 0, String(v.receipts)); }],
  ["retries once on 503", async () => {
    const log: string[] = [], keys = new Set<string>();
    const v = await runJuno("x", fakeFetch([{ status: 503 },
      done([EVENT])], log, keys));
    check(v.kind === "done" && log.length === 2, log.join());
    check(keys.size === 1, "a retry must reuse the key"); }],
  ["never retries a 401", async () => {
    const log: string[] = [];
    await runJuno("x", fakeFetch([{ status: 401 }, done([])], log));
    check(log.length === 1, log.join()); }],
  ["gives up after the timeout, twice", async () => {
    const log: string[] = [];
    const v = await runJuno("x", fakeFetch(["hang"], log), 20);
    check(v.kind === "failed" && log.length === 2, log.join()); }]];

let passed = 0;
for (const [i, [name, fn]] of tests.entries()) {
  let ok = true;
  try { await fn(); } catch { ok = false; }
  passed += Number(ok);
  console.log(`Client     ${String(i + 1).padStart(2, "0")} `
    + `${name.padEnd(38)} ${ok ? "ok" : "FAIL"}`);
}
console.log(`${tests.length} tests, ${passed} passed`);
