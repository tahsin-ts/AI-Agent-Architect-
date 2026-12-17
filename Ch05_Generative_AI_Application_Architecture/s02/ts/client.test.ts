// 10 checks for askSupport with a fake server and a fake clock. tsc -p . && node dist/client.test.js
import { askSupport, Deps, UiState } from "./client.js";

type Step = { status?: number; body?: unknown; after?: number; hang?: boolean; netErr?: boolean;
              retryAfter?: string };

function fake(steps: Step[]) {
  let t = 0, i = 0;
  const seen: { at: number; key: string; deadline: string }[] = [];
  let pending: { at: number; fn: () => void } | null = null;
  const deps: Deps = {
    now: () => t,
    sleep: async (ms) => { t += ms; },
    timer: (ms, fn) => { const p = { at: t + ms, fn }; pending = p; return () => { if (pending === p) pending = null; }; },
    newKey: () => "k-1",
    fetch: async (_url, init) => {
      const h = init.headers as Record<string, string>;
      seen.push({ at: t, key: h["Idempotency-Key"], deadline: h["X-Deadline-Ms"] });
      const s = steps[i++] ?? { status: 503 };
      if (s.hang) { const p = pending!; t = p.at; p.fn(); throw new DOMException("aborted", "AbortError"); }
      t += s.after ?? 300;
      if (s.netErr) throw new TypeError("network down");
      const headers = new Headers(s.retryAfter ? { "Retry-After": s.retryAfter } : {});
      return new Response(JSON.stringify(s.body ?? {}), { status: s.status ?? 200, headers });
    },
  };
  return { deps, seen, clock: () => t };
}

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const OK: Step = { status: 200, body: { text: "Your refund is on its way.", provider: "nimbus" } };
const run = async (steps: Step[]) => { const f = fake(steps); const s: UiState = await askSupport("refund?", f.deps); return { s, ...f }; };

const tests: [string, () => Promise<void>][] = [
  ["200 shows the answer and who gave it", async () => {
    const { s } = await run([OK]); check(s.kind === "answer" && s.via === "nimbus", JSON.stringify(s)); }],
  ["both attempts carry the same idempotency key", async () => {
    const { seen } = await run([{ status: 503 }, OK]); check(seen.length === 2 && seen[0].key === seen[1].key, "key"); }],
  ["second attempt gets the time that is left", async () => {
    const { seen } = await run([{ status: 503, after: 2000 }, OK]);
    check(seen[0].deadline === "8000" && seen[1].deadline === "6000", JSON.stringify(seen)); }],
  ["503 then 200 is an answer after two calls", async () => {
    const { s, seen } = await run([{ status: 503 }, OK]); check(s.kind === "answer" && seen.length === 2, "retry"); }],
  ["503 twice shows unavailable", async () => {
    const { s, seen } = await run([{ status: 503 }, { status: 503 }]); check(s.kind === "unavailable" && seen.length === 2, "two"); }],
  ["400 is not retried", async () => {
    const { s, seen } = await run([{ status: 400, body: { error: "message too long" } }]);
    check(s.kind === "rejected" && s.reason === "message too long" && seen.length === 1, JSON.stringify(s)); }],
  ["429 with a short Retry-After waits, then answers", async () => {
    const { s, seen } = await run([{ status: 429, retryAfter: "2" }, OK]);
    check(s.kind === "answer" && seen[1].at - seen[0].at === 2300, String(seen[1].at)); }],
  ["429 with a long Retry-After shows busy at once", async () => {
    const { s, seen } = await run([{ status: 429, retryAfter: "30" }]);
    check(s.kind === "busy" && s.retryInS === 30 && seen.length === 1, JSON.stringify(s)); }],
  ["a hung call is aborted at the deadline and not retried", async () => {
    const { s, seen, clock } = await run([{ hang: true }, OK]);
    check(s.kind === "unavailable" && seen.length === 1 && clock() === 8000, `${s.kind} ${clock()}`); }],
  ["a network error is retried with time left", async () => {
    const { s, seen } = await run([{ netErr: true, after: 500 }, OK]); check(s.kind === "answer" && seen.length === 2, "net"); }],
];

let passed = 0;
for (const [name, fn] of tests) {
  try { await fn(); passed++; console.log(`ok   ${name}`); } catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${passed}/${tests.length} passed`);
if (passed !== tests.length) process.exitCode = 1;
