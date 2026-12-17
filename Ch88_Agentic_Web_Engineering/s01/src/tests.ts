// 15 checks: contract, route, schema, UI, E2E, production, debug, alt, sim.
import { openDb, seed, probeSchema } from "./db.js";
import { RESTOCK, validate } from "./contract.js";
import { makePOST } from "./route.js";
import { makeProdPOST, RESTOCK_V2 } from "./prod_route.js";
import { legacyPOST, legacyView } from "./legacy.js";
import { view, a11yProblems, submit } from "./ui.js";
import { Page } from "./minipage.js";
import { restockApp, legacyApp, fetchTo } from "./apps.js";
import { toastOnlyTest, outcomeTest } from "./e2e.js";
import { recordPact, verify } from "./alt_pact.js";
import { simulate } from "./sim.js";

const check = (ok: unknown, msg: string) => { if (!ok) throw new Error(msg); };
const fresh = () => { const d = openDb(); seed(d); return d; };
const old = () => { const d = openDb("legacy_schema.sql"); seed(d); return d; };
const req = (body: string, ip = "1.1.1.1") =>
  new Request("http://t.test/api/restock-alerts", { method: "POST",
    headers: { "content-type": "application/json", "x-forwarded-for": ip },
    body });
const ANA = '{"sku":"LAMP-2041","email":"ana@example.com"}';

const tests: [string, () => Promise<void> | void][] = [
  ["contract rejects the shipped payload", () => check(validate(
    RESTOCK.request, { productId: 7, email: "a@b.co" }).length === 2, "2")],
  ["contract accepts a good payload", () => check(validate(
    RESTOCK.request, { sku: "LAMP-2041", email: "a@b.co" }).length === 0,
    "0")],
  ["route: 201 then 200 for the same person", async () => {
    const P = makePOST(fresh());
    check((await P(req(ANA))).status === 201, "201");
    check((await P(req(ANA))).status === 200, "200"); }],
  ["route: unknown sku is 404", async () => check((await makePOST(fresh())(
    req('{"sku":"LAMP-9999","email":"a@b.co"}'))).status === 404, "404")],
  ["route responses match the contract", async () => {
    const P = makePOST(fresh());
    for (const b of [ANA, ANA, '{"x":1}', '{"sku":"AB-123","email":"a@b.co"}']) {
      const r = await P(req(b));
      check(validate(RESTOCK.responses[r.status], await r.json()).length === 0,
            `status ${r.status}`); } }],
  ["schema: sku is NOT NULL and references products", () => check(
    probeSchema(fresh()).includes("sku TEXT NOT NULL -> products.sku"), "fk")],
  ["shipped form has no label; new form passes", () => {
    check(a11yProblems(legacyView(7, { phase: "idle", message: "" }))
      .length === 1, "legacy");
    check(a11yProblems(view("X-100", { phase: "idle", message: "" }))
      .length === 0, "new"); }],
  ["UI shows the server's answer, not a fixed toast", async () => {
    const s = await submit(fetchTo(makePOST(fresh())), "LAMP-2041", "bad");
    check(s.phase === "error", s.message); }],
  ["toast test passes on the broken feature (the incident)", async () => {
    const d = old();
    await toastOnlyTest(new Page(legacyApp(legacyPOST(d), 7)));
    check((d.prepare("SELECT sku FROM restock_alerts").get() as
      { sku: null }).sku === null, "null sku"); }],
  ["outcome test passes on the rebuilt feature", async () => {
    const d = fresh();
    await outcomeTest(new Page(restockApp(makePOST(d), "LAMP-2041")), d,
                      "LAMP-2041"); }],
  ["production: email case folded (I1)", async () => {
    const P = makeProdPOST(fresh(), { now: () => 0 });
    await P(req('{"sku":"LAMP-2041","email":"Ana@Example.com"}'));
    check((await P(req(ANA))).status === 200, "dup"); }],
  ["production: 6th request in a minute is 429 (I2)", async () => {
    const P = makeProdPOST(fresh(), { now: () => 0 });
    const codes = [];
    for (let i = 0; i < 6; i++) codes.push((await P(req(
      `{"sku":"LAMP-2041","email":"b${i}@x.io"}`, "9.9.9.9"))).status);
    check(codes[5] === 429 && codes[4] === 201, codes.join()); }],
  ["production: in-stock item is 409 and in contract v2 (I4)", async () => {
    const r = await makeProdPOST(fresh())(req(
      '{"sku":"MUG-1180","email":"a@b.co"}'));
    check(r.status === 409 && validate(RESTOCK_V2.responses[409],
      await r.json()).length === 0, String(r.status)); }],
  ["pact catches the shipped backend", async () => {
    const out = await verify([recordPact("p", { productId: 7,
      email: "a@b.co" }, 201, ["status"])], legacyPOST(old()));
    check(out[0].startsWith("FAIL"), out[0]); }],
  ["sim: contract + outcome test lets nothing through", () => {
    const s = simulate({ name: "p", shared: false, contract: true,
                         outcome: true });
    check(s.lost === 0 && s.wrongMsg === 0, JSON.stringify(s)); }],
];

let failed = 0;
for (const [name, f] of tests) {
  try { await f(); console.log(`ok   ${name}`); }
  catch (e) { failed++; console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${tests.length - failed} passed, ${failed} failed`);
if (failed) process.exitCode = 1;
