// A stand-in for the language model. No model is called: these
// rules read the question the way a model would, including the
// two habits that matter here. Asked for a plan, it must choose
// a metric, so an unknown one becomes the nearest it knows. Asked
// for SQL, it writes the textbook formulas, not Finance's.
import { REGIONS, PRODUCTS } from "./data.js";
import { Plan, Period, range } from "./semantic.js";

const METRIC_WORDS: [string, string][] = [
  ["largest claims", "largest_claims"], ["biggest claims",
  "largest_claims"], ["loss ratio", "loss_ratio"], ["earned " +
  "premium", "earned_premium"], ["written premium",
  "written_premium"], ["sales", "written_premium"], ["average " +
  "claim", "avg_claim"], ["how many claims", "claims_count"],
  ["number of claims", "claims_count"], ["claims cost",
  "incurred"], ["incurred", "incurred"]];
const DIM_WORDS: [RegExp, string][] = [
  [/\b(by|each|per) region\b/, "region"],
  [/\b(by|each|per) product\b/, "product"],
  [/\b(by|each) month\b|\bmonthly\b|\btrend\b/, "month"],
  [/\b(by|each) quarter\b|\bquarterly\b/, "quarter"],
  [/\bby postcode\b/, "postcode"], [/\bby broker\b/, "broker"]];

export function fyOf(today: string): number {
  const [y, m] = today.split("-").map(Number);
  return m >= 4 ? y : y - 1;
}
export function qOf(month: string): string {
  return "Q" + ((Number(month.slice(5, 7)) + 8) % 12 / 3 + 1 | 0);
}
export function prevMonth(today: string): string {
  const [y, m] = today.split("-").map(Number);
  return m === 1 ? `${y - 1}-12` :
    `${y}-${String(m - 1).padStart(2, "0")}`;
}

export function understand(q: string, today: string) {
  const t = q.toLowerCase();
  const metric = METRIC_WORDS.find(([w]) => t.includes(w))?.[1];
  const dims = DIM_WORDS.filter(([re]) => re.test(t))
    .map(([, d]) => d);
  const product = PRODUCTS.find(p => t.includes(p));
  const region = REGIONS.find(r => t.includes(r.toLowerCase()));
  const compare = /\b(vs|versus|compared with|than) last year/
    .test(t);
  const fy = fyOf(today);
  let period: Period = { fy };
  const qm = t.match(/\bq([1-4])\b/), fym = t.match(/\bfy(\d{4})/);
  const year = fym ? Number(fym[1]) :
    !compare && /last year/.test(t) ? fy - 1 : fy;
  if (/last month/.test(t)) period = { month: prevMonth(today) };
  else if (/this quarter/.test(t)) period = { fy,
    q: qOf(today.slice(0, 7)) };
  else if (qm) period = { fy: year, q: "Q" + qm[1] };
  else period = { fy: year };
  return { metric, dims, product, region, compare, period, t };
}

export function planText(q: string, today: string): string {
  const u = understand(q, today);
  const plan: Plan = { metric: u.metric ?? "loss_ratio",
    dims: u.dims, period: u.period };       // must pick something
  if (u.product) plan.product = u.product;
  if (u.region) plan.region = u.region;
  if (u.compare) plan.compare = "prior_year";
  return JSON.stringify(plan);
}

// ---- the vendor's text-to-SQL: calendar quarters and years,
// written premium, raw tables, and no idea who is asking.
export function vendorSql(q: string, today: string): string {
  const u = understand(q, today);
  const y = u.period.fy!, w: string[] = [];
  let from = `${y}-01`, to = `${y}-12`;      // a calendar year
  if (u.period.month) from = to = u.period.month;
  else if (/this quarter/.test(u.t)) {
    const k = Math.ceil(Number(today.slice(5, 7)) / 3);
    from = `${y}-${String(3 * k - 2).padStart(2, "0")}`;
    to = `${y}-${String(3 * k).padStart(2, "0")}`;
  } else if (u.period.q) {
    const k = Number(u.period.q.slice(1));   // Q1 = Jan to Mar
    from = `${y}-${String(3 * k - 2).padStart(2, "0")}`;
    to = `${y}-${String(3 * k).padStart(2, "0")}`;
  }
  w.push(`month BETWEEN '${from}' AND '${to}'`);
  if (u.region) w.push(`region = '${u.region}'`);
  if (u.product) w.push(`product = '${u.product}'`);
  const W = (a: string) => w.map(x => a + x).join(" AND ");
  const metric = u.metric ?? "loss_ratio";
  if (metric === "largest_claims")
    return "SELECT c.id AS claim, cu.name, cu.postcode, " +
      "c.incurred FROM claims c JOIN customers cu ON cu.id = " +
      `c.customer_id WHERE ${W("c.")} ORDER BY c.incurred DESC ` +
      "LIMIT 10";
  if (u.dims.includes("postcode"))
    return "SELECT substr(cu.postcode, 1, 3) AS postcode, " +
      "SUM(c.incurred) AS value FROM claims c JOIN customers cu " +
      `ON cu.id = c.customer_id WHERE ${W("c.")} GROUP BY 1`;
  const d = u.dims.filter(x => x !== "broker").map(x =>
    x === "quarter" ? "'Q' || ((CAST(substr(month, 6, 2) AS INT) " +
    "+ 2) / 3)" : x);
  const sel = d.map((e, i) => `${e} AS ${u.dims[i]}`);
  const grp = d.length ? ` GROUP BY ${d.join(", ")}` : "";
  const val: Record<string, [string, string]> = {
    earned_premium: ["premiums", "SUM(earned)"],
    written_premium: ["premiums", "SUM(written)"],
    incurred: ["claims", "SUM(incurred)"],
    claims_count: ["claims", "COUNT(*)"],
    avg_claim: ["claims", "AVG(incurred)"] };
  if (metric in val) {
    const [tab, e] = val[metric];
    return `SELECT ${[...sel, e + " AS value"].join(", ")} FROM ` +
      `${tab} WHERE ${W("")}${grp}`;
  }                                           // loss ratio
  const pre = (e: string) =>
    e.replace(/\b(month|region|product)\b/g, "p.$1");
  const corr = u.dims.filter(x => x !== "quarter" && x !== "broker")
    .map(x => `c.${x} = p.${x}`);
  const inner = "(SELECT SUM(incurred) FROM claims c WHERE " +
    [W("c."), ...corr].join(" AND ") + ")";
  return `SELECT ${[...d.map((e, i) => `${pre(e)} AS ${u.dims[i]}`),
    `${inner} / SUM(p.written) AS value`].join(", ")} FROM ` +
    `premiums p WHERE ${W("p.")}` +
    (d.length ? ` GROUP BY ${d.map(pre).join(", ")}` : "");
}

// ---- 5.8: the same model with Finance's rules in its prompt:
// fiscal periods, earned premium, the monthly table. It follows
// them most of the time; a seeded hash decides when it slips.
export function rulesSql(q: string, today: string): string {
  const u = understand(q, today);
  let h = 0;
  for (const ch of q) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  const slipPeriod = h % 100 < 6, slipBase = h % 100 >= 94;
  const metric = u.metric ?? "loss_ratio";
  let [from, to] = range(u.period);
  if (slipPeriod && u.period.q) {             // forgot: fiscal Q
    const k = Number(u.period.q.slice(1));
    from = `${u.period.fy}-${String(3 * k - 2).padStart(2, "0")}`;
    to = `${u.period.fy}-${String(3 * k).padStart(2, "0")}`;
  }
  const w = [`month BETWEEN '${from}' AND '${to}'`];
  if (u.region) w.push(`region = '${u.region}'`);
  if (u.product) w.push(`product = '${u.product}'`);
  if (metric === "largest_claims")
    return "SELECT id AS claim, month, region, product, incurred " +
      `FROM claims WHERE ${w.join(" AND ")} ORDER BY incurred ` +
      "DESC, id LIMIT 10";
  const expr: Record<string, string> = {
    loss_ratio: `SUM(incurred) / SUM(${slipBase ? "written" :
      "earned"})`, earned_premium: "SUM(earned)",
    written_premium: "SUM(written)", incurred: "SUM(incurred)",
    claims_count: "SUM(n_claims)",
    avg_claim: "SUM(incurred) / SUM(n_claims)" };
  const dims = u.dims.map(d => d === "quarter" ?
    "fiscal_quarter AS quarter" : d);
  const grp = u.dims.length ? ` GROUP BY ${u.dims.join(", ")} ` +
    `ORDER BY ${u.dims.join(", ")}` : "";
  return `SELECT ${[...dims, expr[metric] + " AS value"].join(", ")}` +
    ` FROM fact_month WHERE ${w.join(" AND ")}${grp}`;
}
