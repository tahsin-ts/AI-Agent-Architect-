// 5.8 The AP clerk's review screen, the logic behind it.
// Money in whole minor units (pence, cents), never floats;
// the queue puts risk first; two clerks cannot overwrite.
export type Inv = { id: string; vendor: string;
  subtotal: string; tax: string; total: string;
  lines: string[]; reasons: string[]; ageH: number;
  version: number };

export function minor(s: string): number | null {
  const neg = /^\s*[-(]/.test(s);
  let t = s.replace(/[^\d.,]/g, "");
  if (/,\d{2}$/.test(t))                // 1.234,56 (EU)
    t = t.replace(/\./g, "").replace(",", ".");
  else t = t.replace(/,/g, "");
  const m = /^(\d+)(?:\.(\d{1,2}))?$/.exec(t);
  if (!m) return null;
  const v = Number(m[1]) * 100 + Number((m[2] ?? "0")
    .padEnd(2, "0"));
  return neg ? -v : v;
}

export function problems(i: Inv): string[] {
  const [s, t, tot] = [i.subtotal, i.tax, i.total].map(minor);
  const ls = i.lines.map(minor);
  if (s === null || t === null || tot === null
      || ls.includes(null)) return ["unreadable amount"];
  const out: string[] = [];
  if (s + t !== tot) out.push(`${s} + ${t} != ${tot}`);
  const sum = (ls as number[]).reduce((a, b) => a + b, 0);
  if (sum !== s) out.push(`lines ${sum} != subtotal ${s}`);
  return out;
}

const WEIGHT: Record<string, number> = {
  "bank details differ from master": 3,
  "same supplier and number posted": 2 };
export function queue(xs: Inv[]): Inv[] {
  const risk = (i: Inv) => Math.max(0,
    ...i.reasons.map((r) => WEIGHT[r] ?? 1));
  const amt = (i: Inv) => Math.abs(minor(i.total) ?? 0);
  return [...xs].sort((a, b) => risk(b) - risk(a)
    || amt(b) - amt(a) || b.ageH - a.ageH);
}

export class Store {
  private rows = new Map<string, Inv>();
  put(i: Inv) { this.rows.set(i.id, i); }
  get(id: string) { return this.rows.get(id); }
  save(id: string, edit: Partial<Inv>, seen: number):
      { code: number; msg: string } {
    const cur = this.rows.get(id);
    if (!cur) return { code: 404, msg: "no such invoice" };
    if (cur.version !== seen)          // someone saved first
      return { code: 409, msg: `now at v${cur.version}` };
    const next = { ...cur, ...edit, version: seen + 1 };
    const bad = problems(next);
    if (bad.length) return { code: 422, msg: bad.join("; ") };
    this.rows.set(id, next);
    return { code: 200, msg: `saved v${next.version}` };
  }
}
