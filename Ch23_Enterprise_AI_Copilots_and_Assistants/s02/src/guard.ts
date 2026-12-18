// Q3: every query passes this guard before it reaches the
// warehouse, however it was written: by the layer, an analyst,
// or a model.
import { DatabaseSync } from "node:sqlite";

export const PII = ["name", "postcode", "customer_id"];
export const BIG = ["claims", "customers"];   // never scan in full
export const MAX_ROWS = 200;
const WRITES = ["insert", "update", "delete", "drop", "alter",
  "create", "attach", "pragma", "replace", "vacuum"];
export interface Verdict {
  ok: boolean; reason?: string; sql: string; plan: string[];
}

export function guard(db: DatabaseSync, sql: string,
    params: (string | number)[] = []): Verdict {
  const no = (reason: string, plan: string[] = []): Verdict =>
    ({ ok: false, reason, sql, plan });
  const s = sql.trim().replace(/;\s*$/, "");
  if (s.includes(";")) return no("more than one statement");
  if (!/^(select|with)\b/i.test(s)) return no("not a SELECT");
  const bare = s.replace(/'[^']*'/g, "''");  // ignore text values
  if (new RegExp(`\\b(${WRITES.join("|")})\\b`, "i").test(bare))
    return no("would change the warehouse");
  const pii = PII.find(c => new RegExp(`\\b${c}\\b`, "i").test(s));
  if (pii) return no(`personal data: ${pii}`);
  const limited = /\blimit\s+\d+\s*$/i.test(s) ? s :
    `${s} LIMIT ${MAX_ROWS}`;
  let plan: string[];
  try {
    plan = db.prepare("EXPLAIN QUERY PLAN " + limited)
      .all(...params).map(r => String(r.detail));
  } catch (e) { return no("does not run: " + (e as Error).message); }
  const scan = plan.find(d => isFullScan(d, aliases(s)));
  if (scan) return no(`over the cost budget: ${scan}`, plan);
  return { ok: true, sql: limited, plan };
}

export function aliases(sql: string): Record<string, string> {
  const out: Record<string, string> = {};    // "claims c" -> c
  const re = /\b(claims|customers)\s+(?:as\s+)?(\w+)/gi;
  for (const m of sql.matchAll(re)) out[m[2]] = m[1];
  return out;
}

export function isFullScan(detail: string,
    alias: Record<string, string> = {}): boolean {
  const m = detail.match(/^SCAN (\w+)/);    // SQLite names the alias
  return !!m && BIG.includes(alias[m[1]] ?? m[1]);
}
