// Stand-in for the model that reads a quote email and lists what the
// customer asked for. No model is called: a fixed parser does the
// reading and a seeded hash adds latency like a hosted model.
export interface Asked { text: string; qty: number }

const ROW = /^(.+?)\s+-\s+qty\s+(\d+)$|^(\d+)\s*(?:x|off)?\s+(.+)$/i;

export function hash(s: string): number {
  let h = 2166136261;
  for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return (h >>> 0) / 4294967296;
}

export function extract(body: string): Asked[] {
  const out: Asked[] = [];
  for (const raw of body.split("\n")) {
    const line = raw.replace(/^>\s?/, "").trim();
    const m = ROW.exec(line);
    if (!m) continue;
    const qty = Number(m[2] ?? m[3]);
    const text = (m[1] ?? m[4]).trim();
    if (/^total\b/i.test(text)) continue;
    out.push({ text, qty });
  }
  return out;
}

export function modelMs(body: string): number {   // [A] latency
  return Math.round(600 + body.length * 4 + 900 * hash(body));
}

export function tokens(body: string): number {
  return 350 + Math.ceil(body.length / 4);
}
