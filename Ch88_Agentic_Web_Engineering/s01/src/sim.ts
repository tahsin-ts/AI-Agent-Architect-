// Step 7 · A quarter of agent-built features (300 FE + BE pairs) through
// four ways of working. Field names and UI handling are generated with
// stated error rates [A]; the checks are the real validate() and the
// real decision rules of each test. Seeded, so the output is fixed.
import { validate, type Schema } from "./contract.js";
import { rng, pct } from "./util.js";

const POOL: [string, string, "string" | "int"][] = [
  ["sku", "productId", "string"], ["email", "emailAddress", "string"],
  ["quantity", "qty", "int"], ["postcode", "zip", "string"],
  ["rating", "stars", "int"], ["note", "message", "string"],
  ["size", "variant", "string"], ["store", "shop", "string"]];
const A = { drift: 0.03, typeSlip: 0.02, ignoresStatus: 0.12,
            followSlip: 0.04, hoursFE: 1.0, hoursBE: 1.0, contract: 0.2,
            outcomeTest: 0.3, rework: 6 };                     // [A]

type Design = { name: string; shared: boolean; contract: boolean;
                outcome: boolean };
const DESIGNS: Design[] = [
  { name: "today: 2 agents, ticket text, toast test", shared: false,
    contract: false, outcome: false },
  { name: "1 full-stack agent, toast test", shared: true, contract: false,
    outcome: false },
  { name: "2 agents + shared contract", shared: false, contract: true,
    outcome: false },
  { name: "2 agents + contract + outcome test", shared: false,
    contract: true, outcome: true }];

function gen(fields: typeof POOL, r: () => number, slip: number) {
  const s: Schema = {};
  for (const [name, alias, type] of fields) {
    const n = r() < slip ? alias : name;
    const t = r() < A.typeSlip ? (type === "int" ? "string" : "int") : type;
    s[n] = t === "int" ? { type: "int" } : { type: "string" };
  }
  return s;
}
const sample = (s: Schema): Record<string, unknown> => Object.fromEntries(
  Object.entries(s).map(([k, f]) => [k, f.type === "int" ? 1 : "x"]));

export function simulate(d: Design, n = 300, seed = 7) {
  const r = rng(seed), g = rng(seed + 1);   // features | generation
  let lost = 0, wrongMsg = 0, caught = 0, hours = 0;
  for (let i = 0; i < n; i++) {
    const k = 2 + Math.floor(r() * 3);
    const fields = [...POOL].sort(() => r() - 0.5).slice(0, k);
    const truth = gen(fields, () => 1, 0);             // the contract
    const slip = d.contract ? A.followSlip : A.drift;
    let fe = gen(fields, g, slip);
    let be = d.shared ? fe : gen(fields, g, slip);
    if (d.contract) {                                   // gen-time check
      if (validate(truth, sample(fe)).length) { caught++; fe = truth; }
      if (validate(truth, sample(be)).length) { caught++; be = truth; }
    }
    const mismatch = validate(be, sample(fe)).length > 0;
    const ignores = r() < A.ignoresStatus;   // UI says yes to every answer
    if (d.outcome && (mismatch || ignores)) caught++;  // row + error path
    else {
      if (mismatch) lost++;      // loose backend stores nulls, says 200
      if (ignores) wrongMsg++;   // 400/404 shown as "we'll email you"
    }
    hours += (d.shared ? A.hoursFE + A.hoursBE
                       : Math.max(A.hoursFE, A.hoursBE)) +
      (d.contract ? A.contract : 0) + (d.outcome ? A.outcomeTest : 0);
  }
  return { lost, wrongMsg, caught, hours, rework: (lost + wrongMsg) *
           A.rework };
}

if (process.argv[1]?.endsWith("sim.js")) {
  console.log("300 features a quarter; rates", JSON.stringify(A));
  console.log("design".padEnd(42) + "silent loss  wrong msg  caught" +
              "  build h  rework h");
  for (const d of DESIGNS) {
    const s = simulate(d);
    console.log(d.name.padEnd(42) +
      `${String(s.lost).padStart(5)} ${pct(s.lost, 300).padStart(6)}` +
      `${String(s.wrongMsg).padStart(9)}${String(s.caught).padStart(9)}` +
      `${s.hours.toFixed(0).padStart(9)}${String(s.rework).padStart(10)}`);
  }
}
