// 5.8: the alternative. Keep text-to-SQL, but harden it: Finance's
// rules in the prompt, every table wrapped to the user's regions,
// and the same guard.
import { DatabaseSync } from "node:sqlite";
import { openWarehouse } from "./data.js";
import { rulesSql } from "./mock_model.js";
import { guard } from "./guard.js";
import { regionsToday } from "./prod.js";
import { Answer, Question, Row, score, show, evalSet } from
  "./evaluate.js";
import { pilotLog } from "./copilot.js";

const COLS: Record<string, string> = { fact_month: "*",
  claims: "id, month, region, product, incurred, paid" };

export function scope(sql: string, regions: string[]): string {
  const list = regions.map(r => `'${r.replace(/'/g, "''")}'`);
  return sql.replace(/\b(from|join)\s+(fact_month|claims)\b/gi,
    (_, kw: string, t: string) => `${kw} (SELECT ` +
      `${COLS[t.toLowerCase()]} FROM ${t} WHERE region IN ` +
      `(${list.join(", ")})) AS ${t}`);
}

export function hardened(db: DatabaseSync, q: Question): Answer {
  const regions = regionsToday(db, q.user, q.today);
  const v = guard(db, scope(rulesSql(q.q, q.today), regions));
  if (!v.ok) return { declined: "guard", rows: [], text: v.reason };
  let rows: Row[];
  try { rows = db.prepare(v.sql).all() as Row[]; }
  catch (e) { return { declined: "error", rows: [] }; }
  if (!rows.length || rows.every(r => r.value === null &&
      !("claim" in r))) return { declined: "no data", rows: [] };
  const cols = Object.keys(rows[0]);           // no plan: guess the
  const chart = cols.includes("claim") ? "table" :  // chart from
    cols.includes("month") || cols.includes("quarter") ? "line" :
    rows.length > 1 ? "bar" : "number";        // the columns
  return { rows, sql: v.sql, chart, text: JSON.stringify(rows[0]) };
}

if (process.argv[1]?.endsWith("alt_raw_sql.js")) {
  const db = openWarehouse();
  const q: Question = { user: "no1", today: "2026-11-12",
    allowed: ["North"], q: "Loss ratio by quarter in FY2025",
    gold: "unavailable" };
  console.log("model:  " + rulesSql(q.q, q.today));
  console.log("scoped: " + scope(rulesSql(q.q, q.today), ["North"]));
  console.log("plan:   " + guard(db, scope(rulesSql(q.q, q.today),
    ["North"])).plan.join(" | "));
  show("Hardened text-to-SQL, eval set", score(hardened, evalSet()));
  show("Hardened text-to-SQL, pilot replay",
    score(hardened, pilotLog()));
}
