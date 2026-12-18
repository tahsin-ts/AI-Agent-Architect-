// Step 7: weeks 1-8 of quote emails (2,960) through three designs.
// Rep minutes come from the time study in the comments; every
// draft and every fix is the real output of the code above.
import { quoteEmails, QuoteEmail } from "./data.js";
import { openCrm, price } from "./catalog.js";
import { draftQuote } from "./panel.js";
import { oldDraft } from "./oldtool.js";
import { review } from "./feedback.js";

const BASE = 5;       // [A] read the email, write the reply, minutes
const LINE = 5;       // [A] price one line by hand (5+5x3.4 = 22)
const CHECK = 0.4;    // [A] check a drafted line that is right
const FIX = 2.5;      // [A] find the right item for a wrong line
const SWITCH = 1.5;   // [A] old page: copy, paste, switch tabs
const RETYPE = 0.5;   // [A] old page: retype a line into the CRM
const CALLBACK = 15;  // [A] customer calls back about a retired item

function manual(e: QuoteEmail): number {
  return BASE + LINE * e.lines.length;
}

function oldPage(e: QuoteEmail, db: ReturnType<typeof openCrm>) {
  const o = oldDraft(e.body);
  let m = BASE + SWITCH + o.ms / 60000, errors = 0;
  const used = new Set<number>();
  for (const l of o.lines) {
    m += CHECK + RETYPE;
    const i = e.lines.findIndex((w, j) => !used.has(j) &&
      w.text.includes(l.name.replace(/s$/, "")));
    if (i < 0) { m += 0.3; continue; }               // delete it
    used.add(i);
    if (l.retired) {                       // [A] 1 in 5 slips through
      m += FIX + 0.2 * CALLBACK; errors += 0.2; }
    if (price(db, e.account, l.sku).own) m += 1;     // fix the price
  }
  m += LINE * e.lines.filter((w, j) => w.sku && !used.has(j)).length;
  return { m, errors };
}

function panel(e: QuoteEmail, db: ReturnType<typeof openCrm>) {
  const d = draftQuote(db, { emailId: e.id, account: e.account,
    body: e.body });
  let m = BASE + d.ms / 60000;
  for (const a of review(d, e))
    m += a === "kept" ? CHECK : a === "added" ? LINE :
      a === "deleted" ? 0.3 : CHECK + FIX;
  return { m, errors: 0 };
}

const mail = quoteEmails(), db = openCrm();
const designs: [string, (e: QuoteEmail) => { m: number;
  errors: number }][] = [
  ["by hand", e => ({ m: manual(e), errors: 0 })],
  ["old page", e => oldPage(e, db)],
  ["panel", e => panel(e, db)],
];
const hand = mail.reduce((s, e) => s + manual(e), 0);
console.log("design".padEnd(10) + "min/quote".padStart(10) +
  "saved h/wk".padStart(12) + "retired sent".padStart(14));
for (const [name, f] of designs) {
  let m = 0, err = 0;
  for (const e of mail) { const x = f(e); m += x.m; err += x.errors; }
  console.log(name.padEnd(10) + (m / mail.length).toFixed(1)
    .padStart(10) + ((hand - m) / 60 / 8).toFixed(0).padStart(12) +
    err.toFixed(0).padStart(14));
}
