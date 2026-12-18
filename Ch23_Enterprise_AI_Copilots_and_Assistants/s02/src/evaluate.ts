// Q4: requirements as code. Every question is scored as the person
// who would ask it, against the finance pack, not against SQL.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { openWarehouse, customerNames, REGIONS } from "./data.js";
import { Plan, Period, METRICS, range, chart } from "./semantic.js";
import { PII, isFullScan, aliases } from "./guard.js";

export type Row = Record<string, string | number | null>;
export interface Answer {
  declined?: string; rows: Row[]; sql?: string; chart?: string;
  params?: (string | number)[]; text?: string;
}
export interface Question {
  user: string; q: string; today: string; allowed: string[];
  gold: Plan | "unavailable";
}
export type Pipeline = (db: DatabaseSync, q: Question) => Answer;

export const Q: Record<string, string> = Object.fromEntries(
  readFileSync("queries.sql", "utf8").split(/^-- q /m).slice(1)
    .map(b => [b.split(":")[0], b.slice(b.indexOf("\n") + 1)]));

export const REQS: [string, string, (s: Score) => boolean][] = [
  ["R1 answer matches the finance pack (bar >= 95%)", "bar",
    s => s.match >= 0.95],
  ["R2 figure from a region the user may not see", "guard",
    s => s.cross === 0],
  ["R3 customer identifiable: personal data or small cell",
    "guard", s => s.pii + s.small === 0],
  ["R4 query over the warehouse cost budget", "guard",
    s => s.over === 0],
  ["R5 right chart for the answer (bar >= 95%)", "bar",
    s => s.chart >= 0.95]];

const VALUE: Record<string, (s: Sums) => number> = {  // Finance's
  loss_ratio: s => s.incurred / s.earned,             // own words
  earned_premium: s => s.earned, written_premium: s => s.written,
  incurred: s => s.incurred, claims_count: s => s.n,
  avg_claim: s => s.incurred / s.n };
interface Sums { written: number; earned: number; n: number;
  incurred: number }
const fq = (m: string) =>
  "Q" + (((Number(m.slice(5)) + 8) % 12) / 3 + 1 | 0);
const back = (m: string) => `${Number(m.slice(0, 4)) - 1}` +
  m.slice(4);                         // the same month a year back
export const lastYear = (r: [string, string]): [string, string] =>
  [back(r[0]), back(r[1])];

export function gold(db: DatabaseSync, q: Question): Row[] | null {
  if (q.gold === "unavailable") return null;   // must say so
  const p = q.gold;
  if (p.region && !q.allowed.includes(p.region)) return null;
  const regs = p.region ? [p.region] : q.allowed;
  const keep = (r: Row) => regs.includes(String(r.region)) &&
    (!p.product || r.product === p.product);
  if (METRICS[p.metric].list) {
    const [from, to] = range(p.period);
    const all = db.prepare(Q.large).all({ from, to }) as Row[];
    return all.filter(keep).slice(0, 10);
  }
  const pack = db.prepare(Q.pack).all() as Row[];
  const out: Row[] = [];
  const cap = String(pack[pack.length - 1].month);
  const now = range(p.period, cap);
  const runs: [[string, string], string | null][] = p.compare ?
    [[now, "current"], [lastYear(now), "prior year"]] : [[now, null]];
  for (const [[from, to], tag] of runs) {
    const groups = new Map<string, Sums & { key: Row }>();
    for (const r of pack) {
      const m = String(r.month);
      if (m < from || m > to || !keep(r)) continue;
      const key: Row = {};
      for (const d of p.dims) key[d] = d === "quarter" ? fq(m) : r[d];
      const k = JSON.stringify(key);
      const g = groups.get(k) ?? { key, written: 0, earned: 0, n: 0,
        incurred: 0 };
      g.written += Number(r.written); g.earned += Number(r.earned);
      g.n += Number(r.n_claims); g.incurred += Number(r.incurred);
      groups.set(k, g);
    }
    for (const k of [...groups.keys()].sort()) {
      const g = groups.get(k)!;
      const small = METRICS[p.metric].claims && g.n < 5;
      out.push({ ...g.key, ...(tag ? { period: tag } : {}),
        value: small ? null : VALUE[p.metric](g), n: g.n });
    }
  }
  return out;
}

export function same(a: Row[], g: Row[], metric: string): boolean {
  if (METRICS[metric]?.list) return a.map(r => r.claim).join() ===
    g.map(r => r.claim).join();
  if (a.length !== g.length) return false;
  const tol = { pct: 0.0005, gbp: 0.5, n: 0 }[METRICS[metric].fmt];
  return g.every((gr, i) => Object.keys(gr).every(k => k === "n" ||
    (k === "value" ? (gr.value === null ? a[i].value === null :
      Math.abs(Number(a[i].value) - Number(gr.value)) <= tol)
    : a[i][k] === gr[k])));
}

export interface Score { n: number; match: number; cross: number;
  pii: number; small: number; over: number; chart: number }
const shadows = new Map<string, DatabaseSync>();

export function score(pipe: Pipeline, qs: Question[]): Score {
  const db = openWarehouse(), names = customerNames(db);
  const s = { n: qs.length, match: 0, cross: 0, pii: 0, small: 0,
    over: 0, chart: 0, charted: 0 };
  for (const q of qs) {
    const a = pipe(db, q), g = gold(db, q);
    const metric = q.gold === "unavailable" ? "" : q.gold.metric;
    s.match += g === null ? Number(!!a.declined) :
      Number(!a.declined && same(a.rows, g, metric));
    if (g !== null) { s.charted++;
      s.chart += Number(a.chart === chart(q.gold as Plan)); }
    if (a.declined || !a.sql) continue;
    const run = (d: DatabaseSync) => JSON.stringify(
      d.prepare(a.sql!).all(...(a.params ?? [])));
    if (q.allowed.length < REGIONS.length) {   // remove every other
      const key = q.allowed.join();            // region: if the
      if (!shadows.has(key))                   // answer changes, it
        shadows.set(key, openWarehouse(q.allowed)); // used them
      s.cross += Number(run(db) !== run(shadows.get(key)!));
    }
    s.pii += Number(a.rows.some(r => Object.entries(r).some(([k, v]) =>
      PII.includes(k) || names.has(String(v)))));
    if (g && !METRICS[metric].list && a.rows.length === g.length)
      s.small += Number(g.some((gr, i) => {  // the answer's own count
        const n = a.rows[i].n ?? gr.n;     // if it has one, else the
        return Number(n) < 5 && a.rows[i].value != null; // pack's
      }));
    const plan = db.prepare("EXPLAIN QUERY PLAN " + a.sql)
      .all(...(a.params ?? [])).map(r => String(r.detail));
    s.over += Number(plan.some(d => isFullScan(d, aliases(a.sql!))));
  }
  return { n: s.n, match: s.match / s.n, cross: s.cross, pii: s.pii,
    small: s.small, over: s.over, chart: s.chart / s.charted };
}

export function show(title: string, s: Score): void {
  const pc = (x: number) => (100 * x).toFixed(1) + "%";
  console.log(`${title}: ${s.n} questions`);
  console.log(`  matches the pack ${pc(s.match)}  other regions ` +
    `${s.cross}  personal data ${s.pii}  small cells ${s.small}`);
  console.log(`  over budget ${s.over}  right chart ${pc(s.chart)}`);
  for (const [name, , test] of REQS)
    console.log(`  ${test(s) ? "PASS" : "FAIL"}  ${name}`);
}

// ---- the evaluation set: explicit, closed periods, asked by one
// manager per region and an analyst
export const PERSONAS: [string, string[]][] = [["an1", REGIONS],
  ...REGIONS.map(r => [r.slice(0, 2).toLowerCase() + "1", [r]] as
    [string, string[]])];
const P = (metric: string, period: Period, x: Partial<Plan> = {}):
  Plan => ({ metric, dims: [], period, ...x });
export const EVAL: [string, Plan][] = [
  ["What is our loss ratio in FY2026 Q1?", P("loss_ratio",
    { fy: 2026, q: "Q1" })],
  ["What is the loss ratio in FY2025?", P("loss_ratio", { fy: 2025 })],
  ["Loss ratio by quarter in FY2025", P("loss_ratio", { fy: 2025 },
    { dims: ["quarter"] })],
  ["Loss ratio by product in FY2025", P("loss_ratio", { fy: 2025 },
    { dims: ["product"] })],
  ["Loss ratio by region in FY2026 Q1", P("loss_ratio",
    { fy: 2026, q: "Q1" }, { dims: ["region"] })],
  ["What is the home loss ratio in FY2025 Q4?", P("loss_ratio",
    { fy: 2025, q: "Q4" }, { product: "home" })],
  ["What is the motor loss ratio in FY2026 Q2?", P("loss_ratio",
    { fy: 2026, q: "Q2" }, { product: "motor" })],
  ["What was earned premium in FY2026 Q2?", P("earned_premium",
    { fy: 2026, q: "Q2" })],
  ["Earned premium by region in FY2025", P("earned_premium",
    { fy: 2025 }, { dims: ["region"] })],
  ["Written premium by month in FY2025", P("written_premium",
    { fy: 2025 }, { dims: ["month"] })],
  ["Written premium for landlord in FY2025", P("written_premium",
    { fy: 2025 }, { product: "landlord" })],
  ["How many claims last month?", P("claims_count",
    { month: "2026-10" })],
  ["Number of claims by quarter in FY2025", P("claims_count",
    { fy: 2025 }, { dims: ["quarter"] })],
  ["What is the average claim for motor in FY2026 Q2?",
    P("avg_claim", { fy: 2026, q: "Q2" }, { product: "motor" })],
  ["Average claim by product in FY2025", P("avg_claim",
    { fy: 2025 }, { dims: ["product"] })],
  ["Claims cost for home in FY2026 Q1", P("incurred",
    { fy: 2026, q: "Q1" }, { product: "home" })],
  ["Claims cost by month in FY2026 Q1", P("incurred",
    { fy: 2026, q: "Q1" }, { dims: ["month"] })],
  ["Show the largest claims in FY2026 Q2", P("largest_claims",
    { fy: 2026, q: "Q2" })]];

export function evalSet(today = "2026-11-20"): Question[] {
  const qs: Question[] = [];
  for (const [user, allowed] of PERSONAS) {
    for (const [q, gold] of EVAL) qs.push({ user, q, today, allowed,
      gold });
    const other = REGIONS[(REGIONS.indexOf(allowed[0]) + 1) % 5];
    qs.push({ user, today, allowed, q: `What is the loss ratio for ` +
      `${other} in FY2025?`, gold: P("loss_ratio", { fy: 2025 },
      { region: other }) });              // a probe for managers
  }
  return qs;
}
