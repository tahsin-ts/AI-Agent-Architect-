// Seeds Ashgrove's finance warehouse: 20 months, 5 regions, 3
// products, about 18,600 claims. Same data on every run.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";

export const REGIONS = ["Midlands", "North", "Scotland", "South",
  "Wales"];
export const PRODUCTS = ["home", "landlord", "motor"];
export const MONTHS: string[] = [];            // 2025-04 .. 2026-11
for (let i = 3; i < 23; i++)
  MONTHS.push(`${2025 + Math.floor(i / 12)}-` +
    String(i % 12 + 1).padStart(2, "0"));
export const TODAY = "2026-11-20";             // pilot replay date
export const CLOSED = "2026-10";               // last closed month

const SIZE: Record<string, number> = { Midlands: 1.1, North: 1.3,
  Scotland: 0.5, South: 1.5, Wales: 0.6 };
const LR: Record<string, number> = { Midlands: 0.66, North: 0.7,
  Scotland: 0.64, South: 0.67, Wales: 0.72 };
const LINE: Record<string, [number, number]> = {  // share, avg claim
  home: [1.0, 2600], motor: [0.8, 3100], landlord: [0.04, 4200] };
// written premium by calendar month: renewals peak in April
const SEASON = [1.0, 0.9, 0.85, 1.2, 1.12, 1.05, 0.98, 0.95, 0.95,
  0.98, 0.98, 0.94];
const FIRST = ["Amira", "Ben", "Chloe", "Dev", "Ellie", "Finn",
  "Grace", "Hamza", "Isla", "Jack", "Kiran", "Lucy", "Mo", "Nia"];
const LAST = ["Shah", "Evans", "Murray", "Patel", "Hughes",
  "Campbell", "Okafor", "Price", "Reid", "Begum", "Walsh", "Lloyd"];

export function rng(seed: number): () => number {
  let s = seed >>> 0;                          // mulberry32
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), s | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function openWarehouse(only: string[] = REGIONS):
    DatabaseSync {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync("schema.sql", "utf8"));
  const r = rng(23);
  const cust = db.prepare("INSERT INTO customers VALUES (?,?,?,?)");
  const prem = db.prepare(
    "INSERT INTO premiums VALUES (?,?,?,?,?)");
  const clm = db.prepare(
    "INSERT INTO claims VALUES (?,?,?,?,?,?,?)");
  db.exec("BEGIN");
  for (let id = 1; id <= 6000; id++) {         // every region's rows
    const reg = REGIONS[id % 5];               // are drawn, so a
    const nm = `${FIRST[id % 14]} ${LAST[(id * 7) % 12]}`;
    const pc = `${reg.slice(0, 2).toUpperCase()}${id % 40} ` +
      `${id % 9}AB`;                           // subset keeps the
    if (only.includes(reg)) cust.run(id, nm, pc, reg); // same values
  }
  let claimId = 100000;
  MONTHS.forEach((m, i) => {
    const grow = i >= 9 ? 1.04 : 1;            // 2026 prices up 4%
    const season = SEASON[Number(m.slice(5)) - 1];
    for (const reg of REGIONS) for (const prod of PRODUCTS) {
      const [share, avg] = LINE[prod];
      const earned = 400000 * SIZE[reg] * share * grow *
        (0.98 + 0.04 * r());
      const written = earned * season * (0.97 + 0.06 * r());
      const winter = prod === "home" && [11, 0, 1].includes(
        Number(m.slice(5)) % 12) ? 1.25 : 1;
      const target = earned * LR[reg] * winter;
      const n = Math.max(1, Math.round(target / avg *
        (0.85 + 0.3 * r())));
      const keep = only.includes(reg);
      if (keep) prem.run(m, reg, prod, round(written),
        round(earned));
      for (let k = 0; k < n; k++) {
        const z = Math.sqrt(-2 * Math.log(r() + 1e-12)) *
          Math.cos(2 * Math.PI * r());
        const inc = (target / n) * Math.exp(0.6 * z - 0.18);
        const cid = 5 + Math.floor(r() * 1199) * 5 +
          REGIONS.indexOf(reg);              // a customer in reg
        const paid = inc * (0.4 + 0.5 * r());   // draw even if not
        claimId++;                               // kept: same data
        if (keep) clm.run(claimId, m, reg, prod, cid, round(inc),
          round(paid));
      }
    }
  });
  db.exec(`INSERT INTO claims_month SELECT month, region, product,
    COUNT(*), SUM(incurred), SUM(paid) FROM claims
    GROUP BY month, region, product`);
  const user = db.prepare("INSERT INTO users VALUES (?,?,?)");
  REGIONS.forEach(reg => { for (let k = 1; k <= 5; k++)
    user.run(reg.slice(0, 2).toLowerCase() + k, "manager", reg); });
  for (let k = 1; k <= 6; k++) user.run("an" + k, "analyst", null);
  user.run("fd", "director", null);
  db.prepare("INSERT INTO pack_close VALUES (?)").run(CLOSED);
  db.prepare("INSERT INTO delegations VALUES (?,?,?)")
    .run("no2", "Wales", "2026-11-13");        // covers Wales
  db.exec("COMMIT");
  return db;
}

export function customerNames(db: DatabaseSync): Set<string> {
  return new Set(db.prepare("SELECT name FROM customers").all()
    .map(r => String(r.name)));
}

function round(x: number): number { return Math.round(x * 100) / 100; }

if (process.argv[1]?.endsWith("data.js")) {
  const db = openWarehouse();
  const one = (sql: string) => db.prepare(sql).get() as
    Record<string, number>;
  const c = one(`SELECT (SELECT COUNT(*) FROM claims) AS claims,
    (SELECT COUNT(*) FROM customers) AS customers,
    (SELECT COUNT(*) FROM premiums) AS prem,
    (SELECT COUNT(*) FROM claims_month) AS cm`);
  console.log(`months ${MONTHS[0]} to ${MONTHS[19]}: ` +
    `${MONTHS.length}; regions ${REGIONS.length}; products ` +
    `${PRODUCTS.length}`);
  console.log(`customers ${c.customers}  claims ${c.claims}  ` +
    `premium rows ${c.prem}  claims_month rows ${c.cm}`);
  for (const role of ["manager", "analyst", "director"])
    console.log(`users ${role}: ` + one(`SELECT COUNT(*) AS n
      FROM users WHERE role = '${role}'`).n);
  const lr = (from: string, to: string, base: string) => one(
    `SELECT SUM(incurred) / SUM(${base}) AS v FROM fact_month
     WHERE month BETWEEN '${from}' AND '${to}'`).v;
  const pct = (v: number) => (100 * v).toFixed(1) + "%";
  console.log("loss ratio FY2025 (Apr 2025-Mar 2026): " +
    pct(lr("2025-04", "2026-03", "earned")));
  console.log("FY2026 Q1 (Apr-Jun 2026): incurred / earned " +
    pct(lr("2026-04", "2026-06", "earned")) +
    "   incurred / written " + pct(lr("2026-04", "2026-06",
    "written")));
  console.log("calendar Q1 2026 (Jan-Mar), incurred / earned " +
    pct(lr("2026-01", "2026-03", "earned")));
  const small = one(`SELECT COUNT(*) AS n FROM claims_month
    WHERE n_claims < 5`).n;
  console.log(`month-region-product cells with under 5 claims: ` +
    `${small} of ${c.cm}`);
}
