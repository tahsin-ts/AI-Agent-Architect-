// The incident replayed, then the rebuilt feature, on the same page.
import { openDb, seed, probeSchema } from "./db.js";
import { RESTOCK, validate, asPrompt } from "./contract.js";
import { makePOST } from "./route.js";
import { legacyPOST, legacyView } from "./legacy.js";
import { view, a11yProblems } from "./ui.js";
import { Page } from "./minipage.js";
import { restockApp, legacyApp } from "./apps.js";
import { toastOnlyTest, outcomeTest, run } from "./e2e.js";

console.log("== shipped feature (two agents, ticket text)");
const old = openDb("legacy_schema.sql"); seed(old);
console.log(await run("generated toast test",
  () => toastOnlyTest(new Page(legacyApp(legacyPOST(old), 7)))));
console.log("stored:", JSON.stringify(old.prepare(
  "SELECT sku, email FROM restock_alerts").all()));
console.log("contract check of the payload it sent:",
  validate(RESTOCK.request, { productId: 7, email: "ana@example.com" }));
console.log("a11y check of its form:", a11yProblems(legacyView(7, {
  phase: "idle", message: "" })));
console.log(await run("outcome test",
  () => outcomeTest(new Page(legacyApp(legacyPOST(openLegacy()), 7)),
                    old, "LAMP-2041")));
console.log(await run("toast test + one check of the stored row",
  async () => { const d = openLegacy();
    await toastOnlyTest(new Page(legacyApp(legacyPOST(d), 7)));
    const r = d.prepare("SELECT sku FROM restock_alerts").get() as
      { sku: string | null };
    if (r.sku !== "LAMP-2041") throw new Error(`stored sku: ${r.sku}`); }));

console.log("\n== rebuilt feature (one contract, outcome test)");
const db = openDb(); seed(db);
console.log("contract both agents get:\n" + asPrompt(RESTOCK));
console.log("schema the backend agent reads:\n" + probeSchema(db));
console.log("a11y check of its form:", a11yProblems(view("LAMP-2041", {
  phase: "idle", message: "" })));
console.log(await run("outcome test",
  () => outcomeTest(new Page(restockApp(makePOST(db), "LAMP-2041")),
                    db, "LAMP-2041")));
console.log("stored:", JSON.stringify(db.prepare(
  "SELECT sku, email FROM restock_alerts").all()));

function openLegacy() { const d = openDb("legacy_schema.sql"); seed(d);
                        return d; }
