// Traces used for the dry runs under each listing.
import { openDb, seed } from "./db.js";
import { RESTOCK, validate } from "./contract.js";
import { makePOST } from "./route.js";
import { makeProdPOST } from "./prod_route.js";
import { view, a11yProblems, submit } from "./ui.js";
import { Page } from "./minipage.js";
import { restockApp, fetchTo } from "./apps.js";
import { outcomeTest } from "./e2e.js";

const show = async (r: Response) => `${r.status} ${await r.text()}`;
const post = (body: string, h: Record<string, string> = {}) =>
  new Request("http://fernhill.test/api/restock-alerts", { method: "POST",
    headers: { "content-type": "application/json", ...h }, body });

console.log("== Q1 validate()");
for (const b of [{ productId: 7, email: "ana@example.com" },
                 { sku: "LAMP-2041", email: "ana@example" },
                 { sku: "LAMP-2041", email: "ana@example.com" }])
  console.log(JSON.stringify(b), "->", validate(RESTOCK.request, b));

console.log("\n== Q2 POST, four requests in a row");
const db = openDb(); seed(db);
const POST = makePOST(db, () => "2026-11-22T09:00:00Z");
for (const b of ['{"sku":"LAMP-2041","email":"ana@example.com"}',
                 '{"sku":"LAMP-2041","email":"ana@example.com"}',
                 '{"sku":"LAMP-9999","email":"ana@example.com"}',
                 '{"productId":7,"email":"ana@example.com"}'])
  console.log(b, "->", await show(await POST(post(b))));
console.log("rows:", JSON.stringify(db.prepare(
  "SELECT sku, email FROM restock_alerts").all()));

console.log("\n== Q4 view + submit");
console.log("problems:", a11yProblems(view("LAMP-2041",
  { phase: "idle", message: "" })));
for (const e of ["ben@example.com", "ben@example.com", "nope"])
  console.log(e, "->", JSON.stringify(
    await submit(fetchTo(POST), "LAMP-2041", e)));

console.log("\n== Q5 outcome test on a fresh database");
const db2 = openDb(); seed(db2);
const page = new Page(restockApp(makePOST(db2), "LAMP-2041"));
await outcomeTest(page, db2, "LAMP-2041");
console.log(page.log.join("\n"));
console.log("status:", JSON.stringify(page.getByRole("status").node()?.kids));

console.log("\n== Q6 production POST, clock in seconds");
const db3 = openDb(); seed(db3); let t = 0;
const P = makeProdPOST(db3, { now: () => t * 1000 });
const form = { "content-type": "application/x-www-form-urlencoded",
               "x-forwarded-for": "10.0.0.9" };
for (const [sec, b, h] of [
  [0, '{"sku":"LAMP-2041","email":"Ana@Example.com"}', {}],
  [1, '{"sku":"LAMP-2041","email":"ana@example.com"}', {}],
  [2, "sku=RUG-310&email=ben%40example.com", form],
  [3, '{"sku":"MUG-1180","email":"cy@example.com"}', {}]] as
  [number, string, Record<string, string>][]) {
  t = sec; const r = await P(post(b, h));
  console.log(`t=${sec}s`, b, "->", r.status,
              r.headers.get("location") ?? await r.text());
}
console.log("rows:", JSON.stringify(db3.prepare(
  "SELECT sku, email FROM restock_alerts").all()));
