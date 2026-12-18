// Lab 02: clause suggestions inside the editor, rolled out in stages.
type Week = { teams: number; shown: number; kept: number;
  wrongClause: number; p95ms: number };
type Guard = { name: string; bad: (w: Week) => boolean };

const STAGES = [3, 12, 40];            // teams on the panel [A]
const GUARDS: Guard[] = [
  { name: "kept below 85%", bad: (w) => w.kept / w.shown < 0.85 },
  { name: "wrong clause > 0", bad: (w) => w.wrongClause > 0 },
  { name: "p95 above 2500 ms", bad: (w) => w.p95ms > 2500 },
];

// what each week looked like (seeded pilot numbers) [S]
const WEEKS: Omit<Week, "teams">[] = [
  { shown: 140, kept: 127, wrongClause: 0, p95ms: 1900 },
  { shown: 150, kept: 138, wrongClause: 0, p95ms: 2000 },
  { shown: 610, kept: 470, wrongClause: 9, p95ms: 2100 },
  { shown: 160, kept: 147, wrongClause: 0, p95ms: 1950 },
  { shown: 155, kept: 143, wrongClause: 0, p95ms: 1900 },
  { shown: 640, kept: 589, wrongClause: 0, p95ms: 2200 },
  { shown: 655, kept: 600, wrongClause: 0, p95ms: 2150 },
];

export function step(stage: number, w: Week, calm: number) {
  const failed = GUARDS.filter((g) => g.bad(w)).map((g) => g.name);
  if (failed.length) return { stage: Math.max(0, stage - 1), calm: 0,
    action: "roll back: " + failed.join(", ") };
  if (calm + 1 >= 2 && stage < STAGES.length - 1)
    return { stage: stage + 1, calm: 0, action: "advance" };
  return { stage, calm: calm + 1, action: "hold" };
}

let stage = 0, calm = 0;
WEEKS.forEach((raw, i) => {
  const w = { ...raw, teams: STAGES[stage] };
  const r = step(stage, w, calm);
  const kept = ((100 * w.kept) / w.shown).toFixed(1);
  console.log(`week ${i + 1}: ${w.teams} teams, kept ${kept}%,` +
    ` wrong ${w.wrongClause} -> ${r.action}`);
  stage = r.stage; calm = r.calm;
});
console.log(`end: ${STAGES[stage]} teams on the panel`);
