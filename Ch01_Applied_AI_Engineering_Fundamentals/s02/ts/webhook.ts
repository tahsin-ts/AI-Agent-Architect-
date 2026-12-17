// 5.8 The carrier webhook gateway, in front of the labeller.
// Checks who sent the note, drops replays and duplicates,
// limits each carrier, and only then queues the note.
export type Note = { carrier: string; noteId: string;
                     text: string; at: string };
export type Reply = { code: number; msg: string };
type Opts = { secrets: Record<string, string>;
  now: () => number; enqueue: (n: Note) => void;
  maxBytes?: number; windowS?: number;
  rate?: number; burst?: number; keepS?: number };

const enc = new TextEncoder();
export async function sign(secret: string, ts: number,
                           body: string): Promise<string> {
  const key = await crypto.subtle.importKey("raw",
    enc.encode(secret), { name: "HMAC", hash: "SHA-256" },
    false, ["sign"]);
  const mac = await crypto.subtle.sign("HMAC", key,
    enc.encode(`${ts}.${body}`));
  return [...new Uint8Array(mac)]
    .map((b) => b.toString(16).padStart(2, "0")).join("");
}

function same(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let d = 0;                       // no early exit on a match
  for (let i = 0; i < a.length; i++)
    d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

const ID = /^[A-Za-z0-9-]{1,40}$/;
export class Gateway {
  private seen = new Map<string, number>();
  private tokens = new Map<string, [number, number]>();
  constructor(private o: Opts) {}

  async handle(h: Record<string, string>,
               body: string): Promise<Reply> {
    const o = this.o, now = o.now();
    if (enc.encode(body).length > (o.maxBytes ?? 2048))
      return { code: 413, msg: "too large" };
    const secret = o.secrets[h["x-carrier"] ?? ""];
    if (!secret) return { code: 401, msg: "unknown carrier" };
    const ts = Number(h["x-timestamp"]);
    if (!(Math.abs(now - ts) <= (o.windowS ?? 300)))
      return { code: 401, msg: "stale or missing time" };
    const want = await sign(secret, ts, body);
    if (!same(want, h["x-signature"] ?? ""))
      return { code: 401, msg: "bad signature" };
    let p: any;
    try { p = JSON.parse(body); }
    catch { return { code: 400, msg: "not JSON" }; }
    if (typeof p?.noteId !== "string" || !ID.test(p.noteId)
        || typeof p.text !== "string" || !p.text.trim()
        || p.text.length > 500 || typeof p.at !== "string")
      return { code: 400, msg: "bad fields" };
    const key = `${h["x-carrier"]}:${p.noteId}`;
    this.prune(now);
    if (this.seen.has(key))
      return { code: 200, msg: "duplicate, already queued" };
    if (!this.take(h["x-carrier"], now))
      return { code: 429, msg: "slow down" };
    this.seen.set(key, now);
    o.enqueue({ carrier: h["x-carrier"], noteId: p.noteId,
                text: p.text, at: p.at });
    return { code: 202, msg: "queued" };
  }

  private take(c: string, now: number): boolean {
    const rate = this.o.rate ?? 20, size = this.o.burst ?? 40;
    const [left, at] = this.tokens.get(c) ?? [size, now];
    const t = Math.min(size, left + (now - at) * rate);
    if (t < 1) { this.tokens.set(c, [t, now]); return false; }
    this.tokens.set(c, [t - 1, now]);
    return true;
  }

  private prune(now: number) {
    const keep = this.o.keepS ?? 86400;   // a day of ids
    for (const [k, t] of this.seen)
      if (now - t > keep) this.seen.delete(k);
  }
}
