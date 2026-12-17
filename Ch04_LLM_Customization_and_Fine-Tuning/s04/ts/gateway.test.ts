// 10 checks for the gateway. tsc -p . && node dist/gateway.test.js
import { Gateway, pickReplica, sign, Entry } from "./gateway.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const SECRET = "test-secret";
const REG: Record<string, Entry> = {
  T00: { prod: { id: 80, hash: "a" } },
  T07: { prod: { id: 7, hash: "b" }, canary: { id: 91, hash: "c", percent: 10 } } };
const REPL = ["r1", "r2", "r3", "r4"];
const gw = (t = { v: 1000 }, rate = 5, burst = 3) =>
  ({ g: new Gateway({ secret: SECRET, registry: REG, replicas: REPL, now: () => t.v, rate, burst }), t });

const tests: [string, () => Promise<void>][] = [
  ["signed token routes to its tenant", async () => {
    const r = await gw().g.route(await sign(SECRET, "T00", 2000), "c1");
    check(r.code === 200 && r.tenant === "T00" && r.adapter === 80, "route"); }],
  ["token for T07 never reaches T00's adapter", async () => {
    const r = await gw().g.route(await sign(SECRET, "T07", 2000), "c1");
    check(r.tenant === "T07" && r.adapter !== 80, "iso"); }],
  ["forged signature is 401", async () => {
    const t = (await sign(SECRET, "T07", 2000)).replace("T07", "T00");
    check((await gw().g.route(t, "c1")).code === 401, "forged"); }],
  ["expired token is 401", async () => {
    check((await gw().g.route(await sign(SECRET, "T00", 999), "c1")).code === 401, "exp"); }],
  ["unknown tenant is 404", async () => {
    check((await gw().g.route(await sign(SECRET, "T99", 2000), "c1")).code === 404, "404"); }],
  ["canary share near 10%", async () => {
    const { g } = gw({ v: 1000 }, 1e6, 1e6); const tok = await sign(SECRET, "T07", 2000); let n = 0;
    for (let i = 0; i < 2000; i++) if ((await g.route(tok, `conv-${i}`)).adapter === 91) n++;
    check(n > 150 && n < 250, `canary ${n}`); }],
  ["same conversation always gets the same version", async () => {
    const { g } = gw({ v: 1000 }, 1e6, 1e6); const tok = await sign(SECRET, "T07", 2000);
    const a = (await g.route(tok, "conv-42")).adapter;
    for (let i = 0; i < 20; i++) check((await g.route(tok, "conv-42")).adapter === a, "sticky"); }],
  ["same adapter, same replica", async () => {
    check(pickReplica(80, REPL) === pickReplica(80, [...REPL].reverse()), "order"); }],
  ["removing one replica moves only its adapters", async () => {
    let moved = 0, onR2 = 0;
    for (let a = 0; a < 400; a++) {
      const before = pickReplica(a, REPL), after = pickReplica(a, REPL.filter((r) => r !== "r2"));
      if (before === "r2") onR2++; else if (before !== after) moved++; }
    check(moved === 0 && onR2 > 60, `moved ${moved}`); }],
  ["burst of 5 with burst 3: 3 pass, 2 are 429, refills", async () => {
    const { g, t } = gw(); const tok = await sign(SECRET, "T00", 9999); const codes: number[] = [];
    for (let i = 0; i < 5; i++) codes.push((await g.route(tok, "c")).code);
    t.v += 1; const later = (await g.route(tok, "c")).code;
    check(codes.join() === "200,200,200,429,429" && later === 200, codes.join()); }],
];
let passed = 0;
for (const [name, fn] of tests) {
  try { await fn(); passed++; console.log(`ok   ${name}`); } catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${passed}/${tests.length} passed`);
