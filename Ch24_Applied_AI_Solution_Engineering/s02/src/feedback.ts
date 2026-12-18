// Q4: what the rep did with each drafted line, stored per line when
// the quote is saved. Acceptance counts typed lines against us too.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { DraftResponse } from "./contract.js";
import { QuoteEmail } from "./data.js";

export type Action = "kept" | "qty_edited" | "sku_changed" |
  "deleted" | "added";
const HERE = new URL("../", import.meta.url);
const Q2 = "--" + readFileSync(new URL("queries.sql", HERE), "utf8")
  .split("-- q2")[1];

// The rep checks every drafted line against what was asked.
export function review(d: DraftResponse, e: QuoteEmail): Action[] {
  const used = new Set<number>();
  const out: Action[] = d.lines.map(l => {
    const fits = e.lines.map((x, i) => i).filter(i => !used.has(i) &&
      e.lines[i].text.includes(l.asked));
    const i = fits.find(j => e.lines[j].qty === l.qty) ?? fits[0];
    if (i === undefined) return "deleted";   // not asked for at all
    used.add(i);
    if (e.lines[i].sku !== l.sku) return "sku_changed";
    return e.lines[i].qty === l.qty ? "kept" : "qty_edited";
  });
  e.lines.forEach((w, i) => {
    if (w.sku && !used.has(i)) out.push("added");  // rep types it
  });
  return out;
}

export function record(db: DatabaseSync, d: DraftResponse,
    acts: Action[]): void {
  const ins = db.prepare("INSERT OR IGNORE INTO line_events " +
    "VALUES (?,?,?)");
  acts.forEach((a, i) => ins.run(d.draftId, i, a));
}

export function acceptance(db: DatabaseSync): number {
  const row = db.prepare(Q2).get() as Record<string, number>;
  return Object.values(row)[0];
}

export function mix(db: DatabaseSync): Record<string, number> {
  const rows = db.prepare("SELECT action, COUNT(*) n FROM " +
    "line_events GROUP BY action").all() as
    { action: string; n: number }[];
  return Object.fromEntries(rows.map(r => [r.action, r.n]));
}
