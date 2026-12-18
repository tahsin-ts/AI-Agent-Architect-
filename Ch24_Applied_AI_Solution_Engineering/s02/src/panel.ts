// Q3: the draft service behind the CRM side panel. The rep presses
// "Draft lines" on the email they already have open; lines land in
// the quote table they already use. The rep never waits past budget.
import { DatabaseSync } from "node:sqlite";
import { DraftRequest, DraftResponse, DraftLine, validate }
  from "./contract.js";
import { extract, modelMs } from "./extract.js";
import { match, price } from "./catalog.js";

export const BUDGET_MS = 2500;       // longest a rep should wait [A]
const MAX_CHARS = 6000;              // longer emails are cut here
const ASKS_DISCOUNT = /\b(discount|% off|knock off|price match)\b/i;

export function clean(body: string): string {
  return body.split(/\n\s*>/)[0].slice(0, MAX_CHARS);
}

export function draftQuote(db: DatabaseSync, req: DraftRequest,
    budget = BUDGET_MS): DraftResponse {
  const seen = db.prepare("SELECT payload FROM drafts WHERE " +
    "email_id = ?").get(req.emailId) as { payload: string } | undefined;
  if (seen) return JSON.parse(seen.payload);    // double click: same
  const body = clean(req.body);
  const flags: string[] = [];
  if (ASKS_DISCOUNT.test(body))
    flags.push("email asks for a discount: prices are from the CRM");
  const ms = modelMs(body);
  const res: DraftResponse = { draftId: `D${req.emailId}`, lines: [],
    unmatched: [], flags, mode: "full", ms: Math.min(ms, budget) };
  if (ms > budget) {                  // too slow: the rep quotes now
    res.mode = "fallback";
    flags.push("no draft in time: quote by hand");
  } else {
    for (const a of extract(body)) {
      const m = match(db, a.text);
      if (!m) { res.unmatched.push(a.text); continue; }
      const sku = m.p.successor ?? m.p.sku;
      const pr = price(db, req.account, sku);
      const line: DraftLine = { sku, name: pr.name, qty: a.qty,
        price: pr.price, confidence: +m.conf.toFixed(2), asked: a.text,
        source: m.p.successor ? "successor" : "catalog" };
      res.lines.push(line);
    }
  }
  const errs = validate(res);
  if (errs.length) throw new Error("contract: " + errs.join("; "));
  db.prepare("INSERT INTO drafts VALUES (?,?,?)")
    .run(req.emailId, res.draftId, JSON.stringify(res));
  return res;
}
