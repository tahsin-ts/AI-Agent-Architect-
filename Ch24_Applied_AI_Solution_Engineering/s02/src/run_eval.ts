// The old separate page and the new panel, on the same labelled
// week of quote emails (week 1, 370 emails, every line checked).
import { quoteEmails } from "./data.js";
import { openCrm } from "./catalog.js";
import { draftQuote } from "./panel.js";
import { oldDraft } from "./oldtool.js";
import { review, record, acceptance, mix } from "./feedback.js";
import { pct } from "./stats.js";


const week = quoteEmails().filter(e => e.week === 1);
const db = openCrm();
const ms: number[] = [];
let fallback = 0, flagged = 0;
for (const e of week) {
  const d = draftQuote(db, { emailId: e.id, account: e.account,
    body: e.body });
  ms.push(d.ms);
  fallback += Number(d.mode === "fallback");
  flagged += Number(d.flags.some(f => f.includes("discount")));
  record(db, d, review(d, e));
}
const m = mix(db);
console.log(`== panel on week 1 (${week.length} emails)`);
console.log(`  line acceptance ${(acceptance(db) * 100).toFixed(1)}%`,
  JSON.stringify(m));
console.log(`  wait p50 ${pct(ms, 0.5)} ms, p95 ${pct(ms, 0.95)} ms,` +
  ` fallback ${(100 * fallback / week.length).toFixed(1)}%,` +
  ` discount asks flagged ${flagged}`);
const oms: number[] = [];
let olines = 0, oretired = 0, oquoted = 0;
for (const e of week) {
  const o = oldDraft(e.body);
  oms.push(o.ms);
  olines += o.lines.length;
  oretired += o.lines.filter(l => l.retired).length;
  oquoted += Math.max(0, o.lines.length + o.unmatched.length -
    e.lines.length);
}
console.log(`== old page on the same week`);
console.log(`  wait p50 ${pct(oms, 0.5)} ms, p95 ${pct(oms, 0.95)} ms`);
console.log(`  lines ${olines}: retired items ${oretired}, ` +
  `lines taken` +
  ` from old quoted quotes ${oquoted}, all at list price`);
