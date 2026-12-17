// Measured on the build machine [M]: handler, validate() and a11y check.
import { openDb, seed } from "./db.js";
import { RESTOCK, validate } from "./contract.js";
import { makePOST } from "./route.js";
import { makeProdPOST } from "./prod_route.js";
import { view, a11yProblems } from "./ui.js";

const time = async (n: number, f: (i: number) => unknown) => {
  for (let i = 0; i < 500; i++) await f(n + i);          // warm up
  const t0 = performance.now();
  for (let i = 0; i < n; i++) await f(i);
  return (performance.now() - t0) * 1000 / n;            // µs each
};
const ip = (i: number) => `10.0.${Math.floor(i / 256) % 256}.${i % 256}`;
const req = (i: number) => new Request("http://x.test/api/restock-alerts",
  { method: "POST", headers: { "content-type": "application/json",
    "x-forwarded-for": ip(i) },
    body: JSON.stringify({ sku: "LAMP-2041", email: `p${i}@example.com` }) });

const body = { sku: "LAMP-2041", email: "ana@example.com" };
console.log(`validate(): ${(await time(100_000, () =>
  validate(RESTOCK.request, body))).toFixed(2)} µs`);
const v = view("LAMP-2041", { phase: "idle", message: "" });
console.log(`a11yProblems(): ${(await time(100_000, () =>
  a11yProblems(v))).toFixed(2)} µs`);
const d1 = openDb(); seed(d1); const P = makePOST(d1);
console.log(`Q2 POST incl. SQLite insert: ${(await time(5000, (i) =>
  P(req(i)))).toFixed(1)} µs`);
const d2 = openDb(); seed(d2); const Q = makeProdPOST(d2);
console.log(`production POST: ${(await time(5000, (i) =>
  Q(req(i)))).toFixed(1)} µs`);
