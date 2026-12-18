// Step 8: 1x, 3x and 10x. 1x is the full roll-out: every regional
// manager, analyst and director in Finance and Claims [D].
const PEOPLE = 180;                 // [D] 1x
const PER_DAY = 6;                  // [M] questions a person, pilot
const CLOSE_HOUR = 0.25;            // [A] share in the busiest hour
const OUR_MS = 0.3;                 // [M] perf.ts, rounded up
const MODEL_TOKENS = 1600;          // [A] plan prompt + answer
const PRICE_PER_MTOK = 3;           // [A] dollars per million
const SAVED_PER_Q = 17.8;           // [S] minutes, sim.ts production
for (const [x, label] of [[1, "1x"], [3, "3x"], [10, "10x"]]) {
  const people = PEOPLE * Number(x), q = people * PER_DAY;
  const perMin = q * CLOSE_HOUR / 60;
  console.log(`${label}: ${people} people [D], ${q} questions a day ` +
    `[S], ${perMin.toFixed(1)} a minute in the busiest hour [S]`);
  console.log(`    model calls ${q} a day, cost $` +
    `${(q * MODEL_TOKENS * PRICE_PER_MTOK / 1e6).toFixed(2)} a day ` +
    `[S]; warehouse ${(perMin / 60).toFixed(2)} queries a second ` +
    `[S]; our CPU ${(q * OUR_MS / 1000).toFixed(1)} s a day [S]`);
  console.log(`    hours saved a week ${(q * 5 * SAVED_PER_Q / 60)
    .toFixed(0)} [S]`);
}
