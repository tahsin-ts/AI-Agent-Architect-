// Q5 · The end-to-end test, as written for @playwright/test, run here
// on minipage.ts. It checks the outcome (the stored row), not the
// toast.
import type { DatabaseSync } from "node:sqlite";
import { Page, expect } from "./minipage.js";

export type Rows = { sku: string | null; email: string | null }[];

// The test the frontend agent generated with the feature
export async function toastOnlyTest(page: Page) {
  await page.getByRole("textbox", { name: "Your email" })
    .fill("ana@example.com");
  await page.getByRole("button", { name: "Notify me" }).click();
  await expect(page.getByText("We’ll email you when it’s back."))
    .toHaveText("We’ll email you when it’s back.");
}

// The test that would have caught it
export async function outcomeTest(page: Page, db: DatabaseSync,
                                  sku: string) {
  await page.getByLabel("Email for restock alert")
    .fill("ana@example.com");
  await page.getByRole("button", { name: "Notify me" }).click();
  await expect(page.getByRole("status"))
    .toHaveText("We’ll email ana@example.com when it’s back.");
  const rows = db.prepare("SELECT sku, email FROM restock_alerts")
    .all() as Rows;                          // the outcome, from the DB
  if (rows.length !== 1 || rows[0].sku !== sku ||
      rows[0].email !== "ana@example.com")
    throw new Error(`stored rows: ${JSON.stringify(rows)}`);
}

export async function run(name: string, f: () => Promise<void>) {
  try { await f(); return `PASS  ${name}`; }
  catch (e) { return `FAIL  ${name}\n      ${(e as Error).message}`; }
}
