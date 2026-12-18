// The four incidents from the second pilot, asked of the Q5
// copilot and the production copilot, beside the finance pack.
import { openWarehouse } from "./data.js";
import { Question, gold, Row, score, evalSet, show as show2 }
  from "./evaluate.js";
import { copilot, pilotLog } from "./copilot.js";
import { answerProd } from "./prod.js";
import { Plan, show } from "./semantic.js";

const db = openWarehouse();
const P = (metric: string, period: Plan["period"],
  x: Partial<Plan> = {}): Plan => ({ metric, dims: [], period, ...x });
const cases: [string, Question][] = [
  ["I1 a comparison", { user: "no1", today: "2026-11-12",
    allowed: ["North"], q: "What is our loss ratio in Q2 this year " +
    "vs last year?", gold: P("loss_ratio", { fy: 2026, q: "Q2" },
    { compare: "prior_year" }) }],
  ["I2 cover for Wales, day 4", { user: "no2", today: "2026-11-12",
    allowed: ["North", "Wales"], q: "What is the loss ratio for " +
    "Wales last month?", gold: P("loss_ratio", { month: "2026-10" },
    { region: "Wales" }) }],
  ["I2 after the cover ends", { user: "no2", today: "2026-11-16",
    allowed: ["North"], q: "What is the loss ratio for Wales last " +
    "month?", gold: P("loss_ratio", { month: "2026-10" },
    { region: "Wales" }) }],
  ["I3 a metric not in the layer", { user: "mi1",
    today: "2026-11-12", allowed: ["Midlands"], q: "What is our " +
    "retention rate last month?", gold: "unavailable" }],
  ["I4 the open month", { user: "an1", today: "2026-11-18",
    allowed: ["Midlands", "North", "Scotland", "South", "Wales"],
    q: "What is our loss ratio this quarter?",
    gold: P("loss_ratio", { fy: 2026, q: "Q3" }) }]];
for (const [name, q] of cases) {
  const g = gold(db, q);
  const pack = g === null ? "decline" : g.map((r: Row) =>
    (r.period ? r.period + " " : "") + show("loss_ratio",
      r.value as number)).join(" · ");
  console.log(`${name}: ${q.user} asks "${q.q}" (${q.today})`);
  console.log(`  pack: ${pack}`);
  const both = [["Q5  ", copilot], ["prod", answerProd]] as const;
  for (const [tag, pipe] of both) {
    const a = pipe(db, q);
    console.log(`  ${tag} ${a.declined ? "[declined] " : ""}` +
      `${a.text}`);
  }
}
show2("Production copilot, eval set", score(answerProd, evalSet()));
show2("Production copilot, pilot replay",
  score(answerProd, pilotLog()));
