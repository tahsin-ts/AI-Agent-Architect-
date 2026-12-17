// 10 checks for the ask API. tsc -p . && node dist/ask_api.test.js
import { AskApi } from "./ask_api.js";
import { verify, service, newId, H, PHOTO } from "./fake.js";

const ask = { text: "factory charge", media: [PHOTO] };
function check(ok: boolean, msg: string) {
  if (!ok) throw new Error(msg);
}
const api = (log: string[] = [], ms = 5, fail = false, t = 200) =>
  new AskApi({ verify, answer: service(log, ms, fail), newId,
               timeoutMs: t });
const code = async (p: Promise<{ code: number }>) => (await p).code;

const tests: [string, () => Promise<void>][] = [
  ["no token is 401", async () => {
    check(await code(api().post({}, ask)) === 401, "401"); }],
  ["no Idempotency-Key is 400", async () => {
    check(await code(api().post({ authorization: "Bearer tok-ana" },
      ask)) === 400, "400"); }],
  ["base64 bytes are refused", async () => {
    const m = [{ ...PHOTO, data: "/9j/4AAQ..." }];
    check(await code(api().post(H("tok-ana"), { text: "x",
      media: m })) === 400, "400"); }],
  ["wrong type is 415, too big 413", async () => {
    const a = api();
    check(await code(a.post(H("tok-ana"), { text: "x", media: [{
      ...PHOTO, mime: "image/heic" }] })) === 415, "415");
    check(await code(a.post(H("tok-ana"), { text: "x", media: [{
      ...PHOTO, bytes: 9e6 }] })) === 413, "413"); }],
  ["answered job reads back", async () => {
    const a = api(), r: any = (await a.post(H("tok-ana"), ask)).body;
    await a.running.get(r.job);
    const j: any = (await a.get(H("tok-ana"), r.job)).body;
    check(j.status === "answered" && j.cite.includes(".B-"), j); }],
  ["retry with same key: one job", async () => {
    const log: string[] = [], a = api(log);
    const r1: any = (await a.post(H("tok-ana"), ask)).body;
    const r2: any = (await a.post(H("tok-ana"), ask)).body;
    check(r1.job === r2.job && log.length === 1, log.join()); }],
  ["same key, other question: 409", async () => {
    const a = api();
    await a.post(H("tok-ana"), ask);
    check(await code(a.post(H("tok-ana"), { text: "superheat",
      media: [] })) === 409, "409"); }],
  ["other tenant gets 404", async () => {
    const a = api(), r: any = (await a.post(H("tok-ana"), ask)).body;
    check(await code(a.get(H("tok-ng"), r.job)) === 404, "404");
    check(await code(a.get(H("tok-raj"), r.job)) === 200, "200"); }],
  ["slow service times out", async () => {
    const a = api([], 500, false, 30);
    const r: any = (await a.post(H("tok-ana"), ask)).body;
    await a.running.get(r.job);
    const j: any = (await a.get(H("tok-ana"), r.job)).body;
    check(j.status === "failed" && j.why === "timed out", j); }],
  ["service error hides the stack", async () => {
    const a = api([], 5, true);
    const r: any = (await a.post(H("tok-ana"), ask)).body;
    await a.running.get(r.job);
    const j: any = (await a.get(H("tok-ana"), r.job)).body;
    check(j.status === "failed" && !("stack" in j), j); }]];

let passed = 0;
for (const [i, [name, fn]] of tests.entries()) {
  let ok = true;
  try { await fn(); } catch { ok = false; }
  passed += Number(ok);
  console.log(`API        ${String(i + 1).padStart(2, "0")} `
    + `${name.padEnd(38)} ${ok ? "ok" : "FAIL"}`);
}
console.log(`${tests.length} tests, ${passed} passed`);
