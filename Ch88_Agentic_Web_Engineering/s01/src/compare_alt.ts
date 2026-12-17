// 5.7 · The shipped mismatch, caught three ways.
import { openDb, seed } from "./db.js";
import { RESTOCK, validate } from "./contract.js";
import { makePOST } from "./route.js";
import { legacyPOST } from "./legacy.js";
import { recordPact, verify } from "./alt_pact.js";

const sent = { productId: 7, email: "ana@example.com" };
console.log("A shared contract, at generation:",
  validate(RESTOCK.request, sent));
const pacts = [recordPact("restock happy path", sent, 201, ["status"]),
  recordPact("restock unknown item", { sku: "NOPE-000",
    email: "ana@example.com" }, 404, ["error"])];
const d1 = openDb("legacy_schema.sql"); seed(d1);
console.log("B pacts against the shipped backend:");
for (const l of await verify(pacts, legacyPOST(d1))) console.log("  " + l);
const d2 = openDb(); seed(d2);
console.log("B pacts against the rebuilt backend:");
for (const l of await verify(pacts, makePOST(d2))) console.log("  " + l);
// A field the frontend never sends is never checked by a pact
const unused = recordPact("restock with variant (never sent)",
  { sku: "LAMP-2041", email: "x@example.com" }, 201, ["status"]);
console.log("B a pact only covers what the frontend exercised:",
  (await verify([unused], makePOST(d2)))[0].slice(0, 4));
