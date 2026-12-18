// 5.7 debugging: the old page's dashboard showed 96% "acceptance"
// while reps had stopped using it. The metric counted a draft as
// accepted when the rep pressed Copy, which every use needed.
import { quoteEmails } from "./data.js";
import { openCrm } from "./catalog.js";
import { draftQuote } from "./panel.js";
import { oldDraft } from "./oldtool.js";
import { review, record, acceptance } from "./feedback.js";

const week = quoteEmails().filter(e => e.week === 1);
// Bug: accepted = the draft had something to copy.
const copied = week.filter(e => oldDraft(e.body).lines.length > 0);
console.log(`old dashboard "acceptance": ` +
  `${(100 * copied.length / week.length).toFixed(1)}% of drafts`);
// What reps actually kept, line by line, on the old page.
let kept = 0, total = 0;
for (const e of week) {
  const o = oldDraft(e.body), used = new Set<number>();
  for (const l of o.lines) {
    const i = e.lines.findIndex((w, j) => !used.has(j) &&
      w.sku === l.sku && w.qty === l.qty);
    if (i >= 0) { used.add(i); kept++; }
  }
  total += o.lines.length + e.lines.filter((w, j) => w.sku &&
    !used.has(j)).length;
}
console.log(`old page, lines kept unchanged: ` +
  `${(100 * kept / total).toFixed(1)}% of quote lines`);
// The panel, measured the honest way from the start.
const db = openCrm();
let clean = 0;
for (const e of week) {
  const d = draftQuote(db, { emailId: e.id, account: e.account,
    body: e.body });
  const acts = review(d, e);
  clean += Number(acts.every(a => a === "kept"));
  record(db, d, acts);
}
console.log(`panel, lines kept unchanged: ` +
  `${(100 * acceptance(db)).toFixed(1)}% of quote lines`);
console.log(`panel, quotes needing no change: ` +
  `${(100 * clean / week.length).toFixed(1)}%`);
