// Step 8 input: time the panel's own code on one week (370 emails).
// The model call is mocked, so its latency is the [A] model in
// extract.ts; everything else is measured here [M].
import { quoteEmails } from "./data.js";
import { openCrm, match, price } from "./catalog.js";
import { clean } from "./panel.js";
import { extract, modelMs } from "./extract.js";
import { pct } from "./stats.js";

const week = quoteEmails().filter(e => e.week === 1);
const db = openCrm();
const t = (f: () => void): number => {
  const t0 = performance.now();
  f();
  return (performance.now() - t0) / week.length;
};
const asked = week.map(e => extract(clean(e.body)));
const rows: [string, number][] = [
  ["clean + cut", t(() => week.forEach(e => clean(e.body)))],
  ["read lines (mock)", t(() => week.forEach(e => extract(e.body)))],
  ["catalog match", t(() => asked.forEach(a => a.forEach(x =>
    match(db, x.text))))],
  ["account price SQL", t(() => week.forEach(e =>
    price(db, e.account, "TE-2.5mm")))],
];
let total = 0;
for (const [n, ms] of rows) {
  total += ms;
  console.log(n.padEnd(20) + ms.toFixed(3).padStart(8) +
    " ms/quote [M]");
}
console.log(`${"code path total".padEnd(20)}` +
  `${total.toFixed(3).padStart(8)} ms/quote [M]`);
const model = week.map(e => modelMs(clean(e.body)));
console.log(`model call p50 ${pct(model, 0.5)} ms, p95 ` +
  `${pct(model, 0.95)} ms, max ${Math.max(...model)} ms [A]`);
