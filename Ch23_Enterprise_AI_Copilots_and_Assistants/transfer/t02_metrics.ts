// Lab 02: store managers ask questions; the semantic layer decides
// what each metric means and which rows each role may see.
type Plan = { metric: string; by: string; weeks: number };
type Role = { name: string; region?: string };

const METRICS: Record<string, string> = {      // one meaning each
  sales: "SUM(net_amount)",
  basket: "SUM(net_amount) / COUNT(DISTINCT order_id)",
};
const DIMS = new Set(["store", "week", "region"]);

export function check(p: Plan, r: Role): string {
  if (!(p.metric in METRICS))
    throw new Error(`unknown metric ${p.metric}`);
  if (!DIMS.has(p.by)) throw new Error(`unknown dimension ${p.by}`);
  if (p.weeks > 52) throw new Error("more than 52 weeks");
  const where = [`week > CURRENT_WEEK - ${p.weeks}`];
  if (r.region) where.push(`region = '${r.region}'`); // role adds it
  return `SELECT ${p.by}, ${METRICS[p.metric]} AS ${p.metric} ` +
    `FROM orders WHERE ${where.join(" AND ")} GROUP BY ${p.by}`;
}

export function chart(p: Plan): string {
  return p.by === "week" ? "line" : "bar, sorted";
}

// what the mock model returned for three questions
const ASKS: [string, Plan, Role][] = [
  ["sales by store, last 4 weeks", { metric: "sales", by: "store",
    weeks: 4 }, { name: "manager", region: "North" }],
  ["basket size by week", { metric: "basket", by: "week", weeks: 8 },
    { name: "director" }],
  ["margin by store", { metric: "margin", by: "store", weeks: 4 },
    { name: "manager", region: "North" }],
];

for (const [q, plan, role] of ASKS) {
  try {
    const sql = check(plan, role);
    console.log(`${role.name}: "${q}" -> ${chart(plan)}\n  ${sql}`);
  } catch (e) {
    const why = (e as Error).message;
    console.log(`${role.name}: "${q}" -> refused: ${why}`);
  }
}
