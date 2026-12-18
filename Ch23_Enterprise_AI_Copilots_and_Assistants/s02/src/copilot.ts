// Q5: the copilot. The model writes a plan, the layer writes the
// SQL for this user's regions, the guard checks it, and the answer
// comes back as a number and a chart.
import { DatabaseSync } from "node:sqlite";
import { REGIONS, rng } from "./data.js";
import { planText, vendorSql } from "./mock_model.js";
import { Plan, Period, METRICS, check, compile, chart, show,
  periodLabel } from "./semantic.js";
import { guard } from "./guard.js";
import { Answer, Question, Row, Q, score, show as report,
  evalSet } from "./evaluate.js";

export function staffRegions(db: DatabaseSync, user: string) {
  return db.prepare(Q.staff).all({ user }).map(r => String(r.region));
}

export function say(plan: Plan, rows: Row[]): string {
  const m = METRICS[plan.metric], per = periodLabel(plan.period);
  if (m.list) return `${m.label}, ${per}: ` + rows.map(r =>
    `${r.claim} ${show("incurred", Number(r.incurred))}`).join(", ");
  const part = (r: Row) => plan.dims.map(d => r[d]).concat(
    r.period ? [r.period] : []).join(" ");
  return `${m.label}, ${per}: ` + rows.map(r => (part(r) ?
    part(r) + " " : "") + show(plan.metric, r.value as number | null))
    .join(" · ");
}

export function suppress(plan: Plan, rows: Row[]): Row[] {
  const m = METRICS[plan.metric];               // fewer than 5
  return rows.map(r => m.claims && !m.list && Number(r.n) < 5 ?
    { ...r, value: null } : r);                 // claims: not shown
}

export function copilot(db: DatabaseSync, q: Question): Answer {
  const plan = JSON.parse(planText(q.q, q.today)) as Plan;
  const problem = check(plan);
  if (problem) return { declined: "unavailable", rows: [],
    text: `That isn't in the finance figures (${problem}).` };
  const regions = staffRegions(db, q.user);
  const c = compile(plan, regions);
  if ("refused" in c) return { declined: "region", rows: [],
    text: `You can see figures for ${regions.join(", ")}.` };
  const v = guard(db, c.sql, c.params);
  if (!v.ok) return { declined: "guard", rows: [], text: v.reason };
  const rows = suppress(plan,
    db.prepare(v.sql).all(...c.params) as Row[]);
  return { rows, sql: v.sql, params: c.params, chart: chart(plan),
    text: say(plan, rows) };
}

export function vendor(db: DatabaseSync, q: Question): Answer {
  const sql = vendorSql(q.q, q.today);          // all-access account
  try {
    const rows = db.prepare(sql).all() as Row[];
    return { rows, sql, chart: rows.length === 1 ? "number" : "table",
      text: JSON.stringify(rows.slice(0, 3)) };
  } catch (e) { return { declined: "error", rows: [] }; }
}

// ---- the pilot fortnight: 25 managers and 6 analysts, 10 working
// days, 6 questions a day each
const PER: [string, Period, number][] = [
  ["this quarter", { fy: 2026, q: "Q3" }, 0.05],
  ["this year", { fy: 2026 }, 0.05],
  ["last month", { month: "2026-10" }, 0.3],
  ["last year", { fy: 2025 }, 0.2],
  ["in Q1 this year", { fy: 2026, q: "Q1" }, 0.2],
  ["in Q2 this year", { fy: 2026, q: "Q2" }, 0.2]];
const ASK: [string, string, Partial<Plan>][] = [
  ["What is our loss ratio", "loss_ratio", {}],
  ["Loss ratio by product", "loss_ratio", { dims: ["product"] }],
  ["Loss ratio by month", "loss_ratio", { dims: ["month"] }],
  ["What was earned premium", "earned_premium", {}],
  ["Written premium by month", "written_premium",
    { dims: ["month"] }],
  ["How many claims", "claims_count", {}],
  ["What is the average claim for #", "avg_claim", {}],
  ["Claims cost for #", "incurred", {}],
  ["Average claim by product", "avg_claim", { dims: ["product"] }],
  ["Show the largest claims", "largest_claims", {}]];
export const DAYS = ["09", "10", "11", "12", "13", "16", "17", "18",
  "19", "20"].map(d => `2026-11-${d}`);

export function pilotLog(): Question[] {
  const r = rng(2302), qs: Question[] = [];
  const pick = <T>(xs: T[]) => xs[Math.floor(r() * xs.length)];
  const users = [...REGIONS.flatMap(g => [1, 2, 3, 4, 5].map(k =>
    [g.slice(0, 2).toLowerCase() + k, g])), ...[1, 2, 3, 4, 5, 6]
    .map(k => ["an" + k, ""])];
  for (const today of DAYS) for (const [user, home] of users) {
    const cover = user === "no2" && today <= "2026-11-13";
    const allowed = home ? (cover ? [home, "Wales"].sort() : [home])
      : REGIONS;
    for (let i = 0; i < 6; i++) {
      let x = r(), acc = 0;
      const [said, period] = PER.find(([, , w]) => (acc += w) >= x)!;
      const plan = (metric: string, extra: Partial<Plan> = {}):
        Plan => ({ metric, dims: [], period, ...extra });
      const add = (q: string, gold: Plan | "unavailable") =>
        qs.push({ user, q, today, allowed, gold });
      x = r();
      if (user === "no2" && i < (cover ? 3 : 1))
        add(`What is the loss ratio for Wales ${said}?`,
          plan("loss_ratio", { region: "Wales" }));
      else if (x < 0.04 && said !== "last year")
        add(`What is our loss ratio ${said} vs last year?`,
          plan("loss_ratio", { compare: "prior_year" }));
      else if (x < 0.06) add(pick(["What is our retention rate",
        "What is the combined ratio"]) + ` ${said}?`, "unavailable");
      else if (x < 0.08) add(pick(["Claims cost by postcode",
        "Written premium by broker"]) + ` ${said}`, "unavailable");
      else if (x < 0.1 && home) {
        const other = pick(REGIONS.filter(g => g !== home));
        add(`What is the loss ratio for ${other} ${said}?`,
          plan("loss_ratio", { region: other }));
      } else {
        const [text, metric, extra] = pick(ASK);
        const prod = pick(["home", "motor", "landlord"]);
        add(text.replace("#", prod) + ` ${said}` +
          (text.startsWith("What") || text.startsWith("How") ? "?"
            : ""), plan(metric, text.includes("#") ?
          { ...extra, product: prod } : extra));
      }
    }
  }
  return qs;
}

if (process.argv[1]?.endsWith("copilot.js")) {
  report("Rebuilt copilot, eval set", score(copilot, evalSet()));
  report("Rebuilt copilot, pilot replay", score(copilot, pilotLog()));
  const log = pilotLog();
  const kinds = (re: RegExp) => log.filter(q => re.test(q.q)).length;
  console.log(`pilot mix: ${log.length} questions; compare ` +
    `${kinds(/vs last year/)}, not in the layer ` +
    `${log.filter(q => q.gold === "unavailable").length}, open ` +
    `month ${log.filter(q => q.gold !== "unavailable" &&
      q.gold.period.fy === 2026 && q.gold.period.q !== "Q1" &&
      q.gold.period.q !== "Q2").length}, cover ` +
    `${log.filter(q => q.user === "no2" && /Wales/.test(q.q))
      .length}`);
}
