// Q6: the production copilot. Only what the four incidents need
// changes; everything else is the Q5 copilot as it was.
import { DatabaseSync } from "node:sqlite";
import { planText } from "./mock_model.js";
import { Plan, METRICS, check, compile, chart, range } from
  "./semantic.js";
import { guard } from "./guard.js";
import { Answer, Question, Row, Q, lastYear } from "./evaluate.js";
import { say, suppress } from "./copilot.js";

const CAN = Object.values(METRICS).map(m => m.label.toLowerCase())
  .join(", ");

export function regionsToday(db: DatabaseSync, user: string,
    today: string): string[] {                  // I2: cover counts
  return db.prepare(Q.regions).all({ user, today })   // until its
    .map(r => String(r.region));                      // last day
}

export function named(plan: Plan, question: string): boolean {
  const t = question.toLowerCase();             // I3: the metric's
  return METRICS[plan.metric].words.some(w => t.includes(w));
}

export function answerProd(db: DatabaseSync, q: Question): Answer {
  const plan = JSON.parse(planText(q.q, q.today)) as Plan;
  const problem = check(plan) ??
    (named(plan, q.q) ? null : "no metric with that name");
  if (problem) return { declined: "unavailable", rows: [],
    text: `That isn't in the finance figures (${problem}). ` +
      `I can answer: ${CAN}.` };
  const regions = regionsToday(db, q.user, q.today);
  const cap = String((db.prepare("SELECT last_closed FROM " +
    "pack_close").get() as Row).last_closed);   // I4: closed months
  const now = range(plan.period, cap);
  const parts: [[string, string], string][] = plan.compare ?
    [[now, "current"], [lastYear(now), "prior year"]] : [[now, ""]];
  const sqls: string[] = [], params: (string | number)[] = [];
  for (const [span, tag] of parts) {            // I1: both periods
    const c = compile(plan, regions, cap, span);
    if ("refused" in c) return { declined: "region", rows: [],
      text: `You can see figures for ${regions.join(", ")}.` };
    sqls.push(tag ? `SELECT '${tag}' AS period, * FROM (${c.sql})`
      : c.sql);
    params.push(...c.params);
  }
  const v = guard(db, sqls.join(" UNION ALL "), params);
  if (!v.ok) return { declined: "guard", rows: [], text: v.reason };
  const rows = suppress(plan, db.prepare(v.sql).all(...params) as
    Row[]);
  const note = now[1] < range(plan.period)[1] ? ` (to ${now[1]}, ` +
    "the last month the finance pack has closed)" : "";
  return { rows, sql: v.sql, params, chart: chart(plan),
    text: say(plan, rows) + note };
}
