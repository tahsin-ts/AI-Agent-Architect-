// Step 8: month-end at 1x, 3x and 10x. 1x is the full launch: all
// 1,400 accounts. Labels: [D] given, [A] assumed, [S] computed.
const PILOT_ACCOUNTS = 40, PILOT_JOBS = 7717;        // [D]
const STEPS = 30534 / 7717;                          // [M] per job
const STEP_S = 5;                                    // [A] average
const TARGET_H = 2;                                  // [D] close in
const WRITES = 3;                         // claim, save, beat
const rows: number[][] = [];
for (const x of [1, 3, 10]) {
  const jobs = 1400 * x / PILOT_ACCOUNTS * PILOT_JOBS;
  const calls = jobs * STEPS;
  const permits = calls * STEP_S / (TARGET_H * 3600);
  const slots = permits * 1.3;                       // [A] headroom
  const perSec = calls / (TARGET_H * 3600) * WRITES;
  rows.push([jobs, calls, permits, Math.ceil(slots / 8), perSec,
             jobs * 2 / 1000]);
}
const names = ["Jobs at month-end", "Model calls",
  "Permits for a 2-hour close", "Worker hosts (8 slots)",
  "Queue writes a second", "Queue rows a month (k)"];
console.log("".padEnd(28) + ["1x", "3x", "10x"]
  .map(s => s.padStart(11)).join(""));
names.forEach((n, i) => console.log(n.padEnd(28) + rows.map(r =>
  Math.round(r[i]).toLocaleString("en-GB").padStart(11)).join("")));
