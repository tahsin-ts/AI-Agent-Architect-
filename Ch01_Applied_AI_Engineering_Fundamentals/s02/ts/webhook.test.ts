// 10 checks for the webhook gateway. tsc -p . && node dist/webhook.test.js
import { Gateway, Note } from "./webhook.js";
import { SECRETS, Clock, req } from "./fake.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const note = (id = "N-1", text = "box crushed at hub") => ({ noteId: id, text, at: "2026-11-10T09:00Z" });
function gw(clock = new Clock(), rate = 20, burst = 40) {
  const q: Note[] = [];
  return { g: new Gateway({ secrets: SECRETS, now: clock.now, enqueue: (n) => q.push(n), rate, burst }), q, clock };
}

const tests: [string, () => Promise<void>][] = [
  ["signed note is 202 and queued", async () => {
    const { g, q, clock } = gw(); const r = await req("C07", note(), clock.t);
    check((await g.handle(r.h, r.body)).code === 202 && q.length === 1, "202"); }],
  ["same note twice: 200, queued once", async () => {
    const { g, q, clock } = gw(); const r = await req("C07", note(), clock.t);
    await g.handle(r.h, r.body); const b = await g.handle(r.h, r.body);
    check(b.code === 200 && q.length === 1, "dup"); }],
  ["same noteId from another carrier is a new note", async () => {
    const { g, q, clock } = gw();
    for (const c of ["C07", "C41"]) { const r = await req(c, note(), clock.t); await g.handle(r.h, r.body); }
    check(q.length === 2, "two"); }],
  ["wrong secret is 401", async () => {
    const { g, clock } = gw(); const r = await req("C07", note(), clock.t, "guess");
    check((await g.handle(r.h, r.body)).msg === "bad signature", "401"); }],
  ["body changed after signing is 401", async () => {
    const { g, clock } = gw(); const r = await req("C07", note(), clock.t);
    const body = r.body.replace("crushed", "fine");
    check((await g.handle(r.h, body)).code === 401, "401"); }],
  ["unknown carrier is 401", async () => {
    const { g, clock } = gw(); const r = await req("C99", note(), clock.t, "x");
    check((await g.handle(r.h, r.body)).msg === "unknown carrier", "401"); }],
  ["request older than 5 minutes is 401", async () => {
    const { g, clock } = gw(); const r = await req("C07", note(), clock.t - 301);
    check((await g.handle(r.h, r.body)).code === 401, "stale"); }],
  ["too large is 413, before any signature work", async () => {
    const { g, clock } = gw(); const r = await req("C07", note("N-2", "x".repeat(3000)), clock.t);
    check((await g.handle(r.h, r.body)).code === 413, "413"); }],
  ["bad JSON and bad fields are 400", async () => {
    const { g, clock } = gw(); const a = await req("C07", "{oops", clock.t);
    const b = await req("C07", note("N 3"), clock.t);
    check((await g.handle(a.h, a.body)).code === 400 && (await g.handle(b.h, b.body)).code === 400, "400"); }],
  ["burst of 5 with burst size 3: 3 queued, 2 slowed; refills", async () => {
    const { g, q, clock } = gw(new Clock(), 1, 3); const codes: number[] = [];
    for (let i = 0; i < 5; i++) { const r = await req("C41", note(`N-${i}`), clock.t); codes.push((await g.handle(r.h, r.body)).code); }
    clock.t += 2; const r = await req("C41", note("N-3"), clock.t);
    check(codes.join() === "202,202,202,429,429" && (await g.handle(r.h, r.body)).code === 202 && q.length === 4, codes.join()); }],
];

let pass = 0;
for (const [name, f] of tests) {
  try { await f(); pass++; console.log(`ok   ${name}`); }
  catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${pass}/${tests.length} passed`);
