// 5.4 · The first month's four incidents through the Q2 route and the
// production route (Q6). Each starts from a fresh database.
import type { DatabaseSync } from "node:sqlite";
import { openDb, seed } from "./db.js";
import { makePOST, type Handler } from "./route.js";
import { makeProdPOST } from "./prod_route.js";

type Mk = (db: DatabaseSync) => Handler;
const req = (body: string, ip = "10.0.0.1", type = "application/json") =>
  new Request("http://fernhill.test/api/restock-alerts", { method: "POST",
    headers: { "content-type": type, "x-forwarded-for": ip }, body });
const rows = (db: DatabaseSync) => (db.prepare(
  "SELECT COUNT(*) AS n FROM restock_alerts").get() as { n: number }).n;

const INCIDENTS: [string, (P: Handler) => Promise<string>][] = [
  ["I1 same person, two spellings", async (P) => {
    const a = await P(req('{"sku":"LAMP-2041","email":"Ana@Example.com"}'));
    const b = await P(req('{"sku":"LAMP-2041","email":"ana@example.com"}'));
    return `${a.status}, ${b.status}`; }],
  ["I2 300 sign-ups from one address in a minute", async (P) => {
    const n: Record<number, number> = {};
    for (let i = 0; i < 300; i++) {
      const r = await P(req(`{"sku":"LAMP-2041","email":"bot${i}@spam.io"}`,
                            "203.0.113.7"));
      n[r.status] = (n[r.status] ?? 0) + 1; }
    return Object.entries(n).map(([s, c]) => `${c}x${s}`).join(" "); }],
  ["I3 form posted without JavaScript", async (P) => {
    const r = await P(req("sku=RUG-310&email=ben%40example.com", "10.0.0.2",
                          "application/x-www-form-urlencoded"));
    return `${r.status}`; }],
  ["I4 sign-up for an item already back", async (P) => {
    const r = await P(req('{"sku":"MUG-1180","email":"cy@example.com"}',
                          "10.0.0.3"));
    return `${r.status}`; }],
];

const DESIGNS: [string, Mk][] = [
  ["Q2 route", (db) => makePOST(db)],
  ["production", (db) => makeProdPOST(db, { now: () => 0 })]];

for (const [name, run] of INCIDENTS) {
  console.log(name);
  for (const [d, mk] of DESIGNS) {
    const db = openDb(); seed(db);
    const codes = await run(mk(db));
    console.log(`  ${d.padEnd(11)} responses ${codes.padEnd(16)} ` +
                `rows stored ${rows(db)}`);
  }
}
