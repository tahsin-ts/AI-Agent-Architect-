// Checks for every piece of Scenario 02. Run: node dist/tests.js
import { openWarehouse, REGIONS } from "./data.js";
import { Plan, check, compile, range } from "./semantic.js";
import { guard } from "./guard.js";
import { gold, score, evalSet, REQS, Question } from "./evaluate.js";
import { copilot, vendor, suppress, pilotLog } from "./copilot.js";
import { answerProd, regionsToday } from "./prod.js";

const results: [string, boolean][] = [];
const t = (name: string, ok: boolean) => results.push([name, ok]);
const db = openWarehouse();
const one = (sql: string) => Object.values(db.prepare(sql).get()!)[0];
const P = (metric: string, period: Plan["period"],
  x: Partial<Plan> = {}): Plan => ({ metric, dims: [], period, ...x });
const ask = (user: string, q: string, today = "2026-11-12"):
  Question => ({ user, q, today, allowed: [], gold: "unavailable" });
const passes = (s: ReturnType<typeof score>) =>
  REQS.every(([, , test]) => test(s));

const sum = "SELECT SUM(incurred) FROM claims WHERE region = 'Wales'";
t("data: the same on every run",
  one(sum) === Object.values(openWarehouse().prepare(sum).get()!)[0]);
t("data: a one-region copy keeps that region's values",
  one(sum) === Object.values(openWarehouse(["Wales"]).prepare(sum)
    .get()!)[0]);
t("layer: April is fiscal Q1, January is Q4 of the year before",
  one("SELECT fiscal_quarter || fy_start FROM fact_month WHERE " +
    "month = '2026-04' LIMIT 1") === "Q12026" &&
  one("SELECT fiscal_quarter || fy_start FROM fact_month WHERE " +
    "month = '2026-01' LIMIT 1") === "Q42025");
t("range: FY2026 Q4 is Jan-Mar 2027; the cap stops at October",
  range({ fy: 2026, q: "Q4" }).join() === "2027-01,2027-03" &&
  range({ fy: 2026 }, "2026-10").join() === "2026-04,2026-10");
t("check: unknown metric and breakdown are refused",
  check(P("retention", { fy: 2025 })) !== null &&
  check(P("incurred", { fy: 2025 }, { dims: ["postcode"] })) !== null);
const c = compile(P("loss_ratio", { fy: 2025 }), ["North"]);
t("compile: values are parameters, never pasted into the SQL",
  "sql" in c && !c.sql.includes("North") && c.params.includes("North"));
t("compile: a region the user may not see is refused",
  "refused" in compile(P("loss_ratio", { fy: 2025 },
    { region: "Wales" }), ["North"]));
t("guard: writes and second statements are blocked",
  !guard(db, "DELETE FROM claims").ok &&
  !guard(db, "SELECT 1; DROP TABLE claims").ok);
t("guard: personal data columns are blocked",
  !guard(db, "SELECT name FROM customers WHERE id = 5").ok);
t("guard: a full scan of claims is over budget, alias or not",
  !guard(db, "SELECT SUM(c.incurred) FROM claims c").ok &&
  guard(db, "SELECT SUM(incurred) FROM claims WHERE region = " +
    "'Wales' AND month = '2026-10'").ok);
t("guard: a row limit is added when missing",
  guard(db, "SELECT month FROM fact_month").sql.endsWith("LIMIT 200"));
const g = gold(db, { ...ask("an1", ""), allowed: REGIONS,
  gold: P("loss_ratio", { fy: 2025 }) });
t("gold: the loss ratio is a ratio of totals",
  g !== null && Math.abs(Number(g[0].value) - Number(one(
    "SELECT SUM(incurred) / SUM(earned) FROM fact_month WHERE month " +
    "BETWEEN '2025-04' AND '2026-03'"))) < 1e-9);
t("suppress: a claims figure from fewer than 5 claims is hidden",
  suppress(P("avg_claim", { month: "2026-10" }),
    [{ value: 4100, n: 3 }])[0].value === null);
t("vendor: leaks other regions on the eval set",
  score(vendor, evalSet()).cross > 0);
t("Q5: passes all five requirements on the eval set",
  passes(score(copilot, evalSet())));
t("prod: cover counts until its last day, then stops",
  regionsToday(db, "no2", "2026-11-13").includes("Wales") &&
  !regionsToday(db, "no2", "2026-11-14").includes("Wales"));
t("prod: a metric not in the layer is declined, not guessed",
  answerProd(db, ask("mi1", "What is our retention rate last " +
    "month?")).declined === "unavailable");
t("prod: the open month is left out and the answer says so",
  /to 2026-10/.test(answerProd(db, ask("an1",
    "What is our loss ratio this quarter?")).text ?? ""));
t("prod: a comparison returns both periods",
  answerProd(db, ask("no1", "What is our loss ratio in Q2 this " +
    "year vs last year?")).rows.length === 2);
t("prod: passes all five requirements on the pilot replay",
  passes(score(answerProd, pilotLog())));

for (const [name, ok] of results)
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}`);
console.log(`${results.filter(r => r[1]).length}/${results.length} ` +
  "passed");
