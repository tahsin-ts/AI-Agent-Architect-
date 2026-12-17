// Step 5.8: a CI check that runs before a graph release. It compares
// the two graph specs, and blocks the release if any waiting run
// sits at a node that is gone and has no mapping.
export type Spec = { tag: string; nodes: string[];
                     edges: [string, string][] };
export type Waiting = Record<string, number>;   // node -> runs
export type Report = {
  removed: string[]; added: string[]; mapped: Record<string, string>;
  stranded: { node: string; runs: number }[];
  badTargets: string[]; ship: boolean };

export function diff(oldS: Spec, newS: Spec, waiting: Waiting,
                     map: Record<string, string>): Report {
  const now = new Set(newS.nodes), was = new Set(oldS.nodes);
  const removed = oldS.nodes.filter(n => !now.has(n));
  const added = newS.nodes.filter(n => !was.has(n));
  const mapped: Record<string, string> = {};
  const badTargets: string[] = [];
  for (const n of removed) {
    if (!(n in map)) continue;
    mapped[n] = map[n];
    if (!now.has(map[n])) badTargets.push(`${n}->${map[n]}`);
  }
  const stranded = Object.entries(waiting)
    .filter(([n, runs]) => runs > 0 && !now.has(n) && !(n in mapped))
    .map(([node, runs]) => ({ node, runs }))
    .sort((a, b) => b.runs - a.runs);
  return { removed, added, mapped, stranded, badTargets,
           ship: stranded.length === 0 && badTargets.length === 0 };
}

export function summary(r: Report): string {
  if (r.ship) return `ship: ${Object.keys(r.mapped).length} renamed `
    + `node(s) mapped, ${r.added.length} added`;
  const s = r.stranded.map(x => `${x.runs} runs at ${x.node}`);
  return `block: ${[...s, ...r.badTargets.map(b => `bad map ${b}`)]
    .join("; ")}`;
}
