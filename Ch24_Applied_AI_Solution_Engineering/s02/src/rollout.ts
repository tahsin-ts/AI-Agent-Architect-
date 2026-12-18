// Q6: the panel goes live branch by branch behind a feature flag.
// Each week the guards are checked; one failing guard rolls the flag
// back a stage and pages the owner. Week 4 replays a real fault: the
// nightly catalog sync dropped every successor link.
import { DatabaseSync } from "node:sqlite";
import { quoteEmails, QuoteEmail } from "./data.js";
import { openCrm } from "./catalog.js";
import { draftQuote, BUDGET_MS } from "./panel.js";
import { review, record, acceptance } from "./feedback.js";
import { pct } from "./stats.js";

export const STAGES = [2, 8, 38];          // branches with the flag on
export const GUARDS = { acceptance: 0.9, retired: 0, fallback: 0.05 };

export function weekStats(db: DatabaseSync, mail: QuoteEmail[]) {
  db.exec("DELETE FROM drafts; DELETE FROM line_events");
  const ms: number[] = [];
  let retired = 0, fb = 0;
  for (const e of mail) {
    const d = draftQuote(db, { emailId: e.id, account: e.account,
      body: e.body });
    retired += d.lines.filter(l => (db.prepare("SELECT status FROM " +
      "products WHERE sku = ?").get(l.sku) as { status: string })
      .status === "discontinued").length;
    fb += Number(d.mode === "fallback");
    ms.push(d.ms);
    record(db, d, review(d, e));
  }
  return { n: mail.length, acc: acceptance(db), retired,
    fallback: fb / mail.length, p95: pct(ms, 0.95) };
}

export function failing(s: ReturnType<typeof weekStats>): string[] {
  const f: string[] = [];
  if (s.acc < GUARDS.acceptance) f.push("acceptance");
  if (s.retired > GUARDS.retired) f.push("retired items");
  if (s.fallback > GUARDS.fallback) f.push("fallback");
  if (s.p95 > BUDGET_MS) f.push("wait");
  return f;
}

if (process.argv[1]?.endsWith("rollout.js")) {
  const db = openCrm(), all = quoteEmails();
  type Link = { sku: string; successor: string };
  const keep = db.prepare("SELECT sku, successor FROM products WHERE " +
    "successor IS NOT NULL").all() as Link[];
  let stage = 0;
  for (let w = 2; w <= 8; w++) {
    if (w === 4) db.exec("UPDATE products SET successor = NULL");
    if (w === 5) for (const k of keep)             // sync fixed
      db.prepare("UPDATE products SET successor = ? WHERE sku = ?")
        .run(k.successor, k.sku);
    const on = STAGES[stage];
    const mail = all.filter(e => e.week === w && e.id % 38 < on);
    const s = weekStats(db, mail), bad = failing(s);
    let act = "hold";
    if (bad.length) { stage = Math.max(0, stage - 1);
      act = `ROLL BACK to ${STAGES[stage]}, page owner`; }
    else if (stage < STAGES.length - 1 && w % 2 === 1) {
      stage++; act = `advance to ${STAGES[stage]}`; }
    console.log(`week ${w}  branches ${String(on).padStart(2)}  ` +
      `quotes ${String(s.n).padStart(3)}  acc ` +
      `${(100 * s.acc).toFixed(1)}%  retired ${s.retired}  p95 ` +
      `${s.p95} ms  ${bad.length ? "FAIL " + bad.join(",") : "ok"}` +
      `  -> ${act}`);
  }
}
