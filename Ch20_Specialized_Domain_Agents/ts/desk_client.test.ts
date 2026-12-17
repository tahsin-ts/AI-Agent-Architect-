// 10 checks for the typed draft client.
// tsc -p . && node dist/desk_client.test.js
import { parseDraft, toView, loadDraft, BadShape } from "./desk_client.js";
import { fakeFetch, READY, SOURCES, withSentences } from "./fake_portal.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const ok200 = (body: unknown) => ({ status: 200, body });

const tests: [string, () => void | Promise<void>][] = [
  ["parses a ready draft, two links", () => {
    const v = toView(parseDraft(READY), 1);
    check(v.badge === "checked" && v.lines.every(l => l.links.length === 1), v.badge); }],
  ["rejects an unknown status", () => {
    try { parseDraft({ ...READY, status: "done" }); check(false, "no throw"); }
    catch (e) { check(e instanceof BadShape, "wrong error"); } }],
  ["number without a tag is unverified", () => {
    const v = toView(parseDraft(withSentences([{ n: 1, status: "ok",
      text: "Revenue was about $41 million." }])), 1);
    check(v.lines[0].flag === "unverified" && v.badge === "partial", v.badge); }],
  ["tag with no source is unverified", () => {
    const v = toView(parseDraft(withSentences([{ n: 6, status: "ok",
      text: "Net income for the quarter was $33.7 million [F6]." }])), 1);
    check(v.lines[0].flag === "unverified", String(v.lines[0].flag)); }],
  ["newer filing version marks stale", () => {
    check(toView(parseDraft(READY), 2).badge === "stale", "not stale"); }],
  ["source from another version marks stale", () => {
    const d = { ...READY, sources: [{ ...SOURCES[0], version: 2 }, SOURCES[1]] };
    check(toView(parseDraft(d), 1).badge === "stale", "not stale"); }],
  ["removed sentence shows the marker", () => {
    const v = toView(parseDraft(withSentences([{ n: 4, status: "removed",
      reason: "period" }], { status: "partial" })), 1);
    check(v.lines[0].flag === "removed" && v.badge === "partial", v.badge); }],
  ["held shows no text", () => {
    const v = toView(parseDraft({ status: "held", filing: "X", version: 1,
      reason: "compliance" }), 1);
    check(v.badge === "held" && v.lines.length === 0, v.badge); }],
  ["retries once on 503, never on 404", async () => {
    const a: string[] = [], b: string[] = [];
    const v = await loadDraft("ACME-10Q", 1, fakeFetch([{ status: 503 }, ok200(READY)], a));
    await loadDraft("ACME-10Q", 1, fakeFetch([{ status: 404 }, ok200(READY)], b));
    check(v.badge === "checked" && a.length === 2 && b.length === 1, `${a} ${b}`); }],
  ["gives up after the timeout, twice", async () => {
    const log: string[] = [];
    const v = await loadDraft("ACME-10Q", 1, fakeFetch(["hang"], log), 20);
    check(v.badge === "error" && log.length === 2, log.join()); }]];

let passed = 0;
for (const [i, [name, fn]] of tests.entries()) {
  let ok = true;
  try { await fn(); } catch { ok = false; }
  passed += Number(ok);
  console.log(`Client     ${String(i + 1).padStart(2, "0")} ${name.padEnd(42)} ${ok ? "ok" : "FAIL"}`);
}
console.log(`${passed}/${tests.length} passed`);
