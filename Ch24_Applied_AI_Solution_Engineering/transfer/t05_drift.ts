// Lab 05: claims-document classifier. Watch true accuracy, not the
// dashboard that grades the model against its own confirmed labels.
type Month = { name: string; dash: number; trueAcc: number;
  newWords: number };

const MONTHS: Month[] = [               // seeded months [S]
  { name: "Jan", dash: 0.991, trueAcc: 0.962, newWords: 0.005 },
  { name: "Feb", dash: 0.992, trueAcc: 0.958, newWords: 0.008 },
  { name: "Mar", dash: 0.990, trueAcc: 0.941, newWords: 0.027 },
  { name: "Apr", dash: 0.989, trueAcc: 0.915, newWords: 0.061 },
  { name: "May", dash: 0.990, trueAcc: 0.897, newWords: 0.074 },
];
const AUDIT_N = 60;          // documents a person re-reads each week
const FLOOR = 0.93;          // promised accuracy
const NEW_WORD_ALARM = 0.02; // share of words not seen in training

function rng(seed: number) {   // small seeded generator
  return () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
}

export function audit(trueAcc: number, seed: number) {
  const r = rng(seed);
  let right = 0;
  for (let i = 0; i < AUDIT_N; i++) if (r() < trueAcc) right++;
  return right / AUDIT_N;
}

MONTHS.forEach((m, i) => {
  const a = audit(m.trueAcc, 101 + i);
  const alarms: string[] = [];
  if (m.newWords > NEW_WORD_ALARM) alarms.push("new words");
  if (a < FLOOR) alarms.push("audit below floor");
  console.log(`${m.name}: dashboard ${(m.dash * 100).toFixed(1)}%,` +
    ` audit ${(a * 100).toFixed(1)}%, new words ` +
    `${(m.newWords * 100).toFixed(1)}% -> ` +
    (alarms.length ? "ALARM: " + alarms.join(" + ") : "ok"));
});
