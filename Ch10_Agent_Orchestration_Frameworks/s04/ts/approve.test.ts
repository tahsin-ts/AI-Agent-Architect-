// 11 checks for decide() with a fake server. tsc -p . && node dist/approve.test.js
import { decide, Deps, Result } from "./approve.js";

type Step = { status?: number; body?: unknown; netErr?: boolean };
function fake(steps: Step[]) {
  let i = 0, waited = 0;
  const ids: string[] = [];
  const deps: Deps = {
    sleep: async (ms) => { waited += ms; },
    newId: () => `d-${ids.length + 1}`,
    fetch: async (_u, init) => {
      ids.push(JSON.parse(init.body as string).id);
      const s = steps[i++] ?? { status: 503 };
      if (s.netErr) throw new TypeError("network down");
      return new Response(JSON.stringify(s.body ?? {}),
                          { status: s.status ?? 200 });
    } };
  return { deps, ids, waited: () => waited };
}
function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const OK: Step = { status: 200, body: { status: "running" } };
const YES = { ok: true, by: "j.okafor" };
const run = async (steps: Step[], t = "req-0700") => {
  const f = fake(steps); const r: Result = await decide(t, YES, f.deps);
  return { r, ids: f.ids, waited: f.waited() }; };

const tests: [string, () => Promise<void>][] = [
  ["200 records the decision", async () => {
    const { r } = await run([OK]); check(r.kind === "recorded", JSON.stringify(r)); }],
  ["network error then 200 sends the same id twice", async () => {
    const { r, ids } = await run([{ netErr: true }, OK]);
    check(r.kind === "recorded" && ids.length === 2 && ids[0] === ids[1], ids.join()); }],
  ["503, 503, 200 waits 1 s then 2 s", async () => {
    const { r, ids, waited } = await run([{ status: 503 }, { status: 503 }, OK]);
    check(r.kind === "recorded" && ids.length === 3 && waited === 3000, `${waited}`); }],
  ["three network errors leave it offline with the id kept", async () => {
    const { r, ids } = await run([{ netErr: true }, { netErr: true }, { netErr: true }]);
    check(r.kind === "offline" && r.id === ids[0] && ids.length === 3, JSON.stringify(r)); }],
  ["409 says who decided first", async () => {
    const { r } = await run([{ status: 409, body: { decided_by: "r.chen", ok: false } }]);
    check(r.kind === "taken" && r.by === "r.chen" && r.ok === false, JSON.stringify(r)); }],
  ["410 shows the request expired", async () => {
    const { r } = await run([{ status: 410 }]); check(r.kind === "expired", r.kind); }],
  ["403 shows the reason and is not retried", async () => {
    const { r, ids } = await run([{ status: 403, body: { error: "you raised this request" } }]);
    check(r.kind === "forbidden" && r.reason === "you raised this request" && ids.length === 1, JSON.stringify(r)); }],
  ["404 is not found", async () => {
    const { r } = await run([{ status: 404 }]); check(r.kind === "not_found", r.kind); }],
  ["400 is not retried", async () => {
    const { r, ids } = await run([{ status: 400, body: { error: "bad body" } }]);
    check(r.kind === "rejected" && ids.length === 1, JSON.stringify(r)); }],
  ["a double click sends one request", async () => {
    const f = fake([OK, OK]);
    const [a, b] = await Promise.all([decide("req-0701", YES, f.deps), decide("req-0701", YES, f.deps)]);
    check(f.ids.length === 1 && a === b, `${f.ids.length}`); }],
  ["a retry later with the kept id reuses it", async () => {
    const f = fake([OK]); const r = await decide("req-0702", YES, f.deps, "d-kept");
    check(r.kind === "recorded" && f.ids[0] === "d-kept", f.ids.join()); }],
];
let passed = 0;
for (const [name, fn] of tests) {
  try { await fn(); passed++; console.log(`ok   ${name}`); }
  catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${passed}/${tests.length} passed`);
if (passed !== tests.length) process.exitCode = 1;
