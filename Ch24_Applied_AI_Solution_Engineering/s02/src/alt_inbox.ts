// 5.8 alternative: draft every quote email the moment it arrives, so
// the draft is waiting when the rep opens it. Compared with drafting
// on demand (the panel) and with a mix: read the lines on arrival,
// price them when the rep opens the email.
import { quoteEmails, rng } from "./data.js";
import { openCrm, price } from "./catalog.js";
import { draftQuote } from "./panel.js";
import { modelMs, tokens } from "./extract.js";

const QUEUE_H = 26;        // [A] mean hours from arrival to opening
const NEVER = 0.12;        // [A] quote emails never quoted (cancelled)
const DAILY = 0.02;        // [A] share of prices changed each day
const PRICE = 0.003;       // [A] USD per 1,000 tokens
type Ev = { t: number; k: "arrive" | "open" | "reprice"; i: number };

const mail = quoteEmails().filter(e => e.week === 1);
const r = rng(5), db = openCrm(), ev: Ev[] = [];
mail.forEach((e, i) => {
  const t = (i / mail.length) * 168;                 // over one week
  ev.push({ t, k: "arrive", i });
  if (r() > NEVER)
    ev.push({ t: t - QUEUE_H * Math.log(1 - r()), k: "open", i });
});
for (let d = 1; d <= 14; d++)
  ev.push({ t: d * 24, k: "reprice", i: d });
ev.sort((a, b) => a.t - b.t);

const pre = new Map<number, ReturnType<typeof draftQuote>>();
const skus = (db.prepare("SELECT sku FROM products WHERE status = " +
  "'active'").all() as { sku: string }[]).map(x => x.sku);
const accs = db.prepare("SELECT account, sku FROM account_prices")
  .all() as { account: string; sku: string }[];
let opened = 0, stale = 0, lines = 0, waitOn = 0, tokPre = 0, tokOn = 0;
let staleMix = 0, sqlMs = 0;
for (const x of ev) {
  const e = mail[x.i];
  if (x.k === "reprice") {                 // the nightly price file
    for (const s of skus) if (r() < DAILY) db.prepare("UPDATE " +
      "products SET list = round(list * 1.04, 2) WHERE sku = ?").run(s);
    for (const a of accs) if (r() < DAILY) db.prepare("UPDATE " +
      "account_prices SET price = round(price * 1.04, 2) WHERE " +
      "account = ? AND sku = ?").run(a.account, a.sku);
  } else if (x.k === "arrive") {
    pre.set(e.id, draftQuote(db, { emailId: e.id, account: e.account,
      body: e.body }));
    tokPre += tokens(e.body);
  } else {
    opened++;
    const t0 = performance.now();
    for (const l of pre.get(e.id)!.lines) {
      lines++;
      const now = price(db, e.account, l.sku).price;   // price on open
      stale += Number(l.price !== now);
      staleMix += Number(now !== price(db, e.account, l.sku).price);
    }
    sqlMs += performance.now() - t0;
    waitOn += modelMs(e.body);
    tokOn += tokens(e.body);
  }
}
const row = (n: string, wait: string, st: string, tok: number) =>
  console.log(n.padEnd(22) + wait.padEnd(14) + st.padEnd(14) +
    "$" + (tok / 1000 * PRICE).toFixed(2) + "/week");
console.log(`${opened} of ${mail.length} quote emails opened, ` +
  `${lines} drafted lines`);
console.log("design".padEnd(22) + "rep waits".padEnd(14) +
  "stale prices".padEnd(14) + "model cost");
row("on demand (panel)", (waitOn / opened / 1000).toFixed(1) +
  " s each", "0", tokOn);
row("draft on arrival", "0 s", `${stale} lines`, tokPre);
row("read on arrival,", (sqlMs / opened).toFixed(2) + " ms",
  `${staleMix} lines`, tokPre);
console.log("  price on open");
