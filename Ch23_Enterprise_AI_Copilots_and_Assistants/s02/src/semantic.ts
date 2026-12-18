// Q2, part 1: the semantic layer. Finance's definitions live here
// once; the model only picks names from these lists.
import { PRODUCTS } from "./data.js";

export interface Period { fy?: number; q?: string; month?: string }
export interface Plan {
  metric: string; dims: string[]; period: Period;
  product?: string; region?: string; compare?: "prior_year";
}
export interface Compiled { sql: string; params: (string | number)[] }
interface Metric {
  expr: string; fmt: "pct" | "gbp" | "n"; label: string;
  words: string[]; claims: boolean; list?: boolean;
}

export const METRICS: Record<string, Metric> = {
  loss_ratio: { expr: "SUM(incurred) / SUM(earned)", fmt: "pct",
    label: "Loss ratio", words: ["loss ratio"], claims: true },
  earned_premium: { expr: "SUM(earned)", fmt: "gbp", claims: false,
    label: "Earned premium", words: ["earned premium"] },
  written_premium: { expr: "SUM(written)", fmt: "gbp", claims: false,
    label: "Written premium", words: ["written premium", "sales"] },
  incurred: { expr: "SUM(incurred)", fmt: "gbp", claims: true,
    label: "Claims incurred", words: ["incurred", "claims cost"] },
  claims_count: { expr: "SUM(n_claims)", fmt: "n", claims: true,
    label: "Claims", words: ["how many claims", "number of claims"] },
  avg_claim: { expr: "SUM(incurred) / SUM(n_claims)", fmt: "gbp",
    label: "Average claim", words: ["average claim"], claims: true },
  largest_claims: { expr: "", fmt: "gbp", label: "Largest claims",
    words: ["largest claims", "biggest claims"], claims: true,
    list: true },
};
export const DIMS: Record<string, string> = { region: "region",
  product: "product", month: "month", quarter: "fiscal_quarter" };

const ym = (y: number, m: number) =>   // month 13 = next January
  `${y + Math.floor((m - 1) / 12)}-` +
  String((m - 1) % 12 + 1).padStart(2, "0");

export function range(p: Period, cap?: string): [string, string] {
  let r: [string, string];
  if (p.month) r = [p.month, p.month];
  else if (!p.q) r = [ym(p.fy!, 4), ym(p.fy!, 15)];
  else {
    const start = 4 + 3 * (Number(p.q.slice(1)) - 1);
    r = [ym(p.fy!, start), ym(p.fy!, start + 2)];
  }
  if (cap && r[1] > cap) r[1] = cap;   // stop at the closed month
  return r;
}

export function periodLabel(p: Period): string {
  return p.month ?? `FY${p.fy}` + (p.q ? ` ${p.q}` : "");
}

export function check(plan: Plan): string | null {
  if (!(plan.metric in METRICS)) return `no metric ${plan.metric}`;
  const bad = plan.dims.find(d => !(d in DIMS));
  if (bad) return `no breakdown by ${bad}`;
  if (plan.product && !PRODUCTS.includes(plan.product))
    return `no product ${plan.product}`;
  if (plan.period.q && !/^Q[1-4]$/.test(plan.period.q))
    return `no quarter ${plan.period.q}`;
  return null;
}

export function compile(plan: Plan, regions: string[], cap?: string,
    span?: [string, string]): Compiled | { refused: string } {
  if (plan.region && !regions.includes(plan.region))
    return { refused: "region" };
  const regs = plan.region ? [plan.region] : regions;
  const [from, to] = span ?? range(plan.period, cap);
  const where = ["month BETWEEN ? AND ?",
    `region IN (${regs.map(() => "?").join(", ")})`];
  const params: (string | number)[] = [from, to, ...regs];
  if (plan.product) { where.push("product = ?");
    params.push(plan.product); }
  const m = METRICS[plan.metric];
  if (m.list) return { params, sql: "SELECT id AS claim, month, " +
    "region, product, incurred FROM claims WHERE " +
    where.join(" AND ") + " ORDER BY incurred DESC, id LIMIT 10" };
  const cols = plan.dims.map(d => DIMS[d] === d ? d :
    `${DIMS[d]} AS ${d}`);
  const sql = `SELECT ${[...cols, `${m.expr} AS value`,
    "SUM(n_claims) AS n"].join(", ")} FROM fact_month WHERE ` +
    where.join(" AND ") + (plan.dims.length ? ` GROUP BY ` +
    `${plan.dims.join(", ")} ORDER BY ${plan.dims.join(", ")}` : "")
    + " LIMIT 200";
  return { sql, params };
}

export function chart(plan: Plan): string {
  if (METRICS[plan.metric]?.list) return "table";
  if (!plan.dims.length) return plan.compare ? "bar" : "number";
  return plan.dims.some(d => d === "month" || d === "quarter")
    ? "line" : "bar";
}

export function show(metric: string, v: number | null): string {
  if (v === null) return "not shown (fewer than 5 claims)";
  const f = METRICS[metric]?.fmt ?? "n";
  if (f === "pct") return (100 * v).toFixed(1) + "%";
  if (f === "gbp") return "£" + Math.round(v).toLocaleString("en-GB");
  return String(v);
}
