// 5.8: the gateway in front of the adapter servers. It finds the
// tenant from a signed token (never a header), picks prod or canary,
// and sends each adapter to the same replica so its cache stays warm.
export interface Version { id: number; hash: string; percent?: number }
export interface Entry { prod: Version; canary?: Version }
export interface Route {
  code: number; tenant?: string; adapter?: number; replica?: string;
  reason?: string;
}

const enc = new TextEncoder();
async function hmac(secret: string, msg: string): Promise<string> {
  const k = await crypto.subtle.importKey("raw", enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const s = await crypto.subtle.sign("HMAC", k, enc.encode(msg));
  return [...new Uint8Array(s)].map((b) =>
    b.toString(16).padStart(2, "0")).join("");
}

function sameHex(a: string, b: string): boolean {   // constant time
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++)
    d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

export function fnv1a(s: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  h ^= h >>> 16; h = Math.imul(h, 0x85ebca6b) >>> 0;  // final mix
  h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35) >>> 0;
  return (h ^ (h >>> 16)) >>> 0;
}

/** Rendezvous hashing: highest score wins. Removing a replica
 *  moves only the adapters that lived on it. */
export function pickReplica(adapter: number, replicas: string[]) {
  let best = "", top = -1;
  for (const r of replicas) {
    const s = fnv1a(`${adapter}|${r}`);
    if (s > top) { top = s; best = r; }
  }
  return best;
}

export class Gateway {
  private tokens = new Map<string, { left: number; at: number }>();
  constructor(private o: {
    secret: string; registry: Record<string, Entry>;
    replicas: string[]; now: () => number;
    rate: number; burst: number;           // per tenant, per second
  }) {}

  async tenantOf(token: string): Promise<string | null> {
    const [tenant, exp, sig] = token.split(".");
    if (!tenant || !exp || !sig) return null;
    if (Number(exp) < this.o.now()) return null;
    const want = await hmac(this.o.secret, `${tenant}.${exp}`);
    return sameHex(want, sig) ? tenant : null;
  }

  private allow(tenant: string): boolean {
    const t = this.o.now();
    const b = this.tokens.get(tenant) ?? { left: this.o.burst, at: t };
    b.left = Math.min(this.o.burst, b.left + (t - b.at) * this.o.rate);
    b.at = t;
    this.tokens.set(tenant, b);
    if (b.left < 1) return false;
    b.left -= 1;
    return true;
  }

  async route(token: string, conversation: string): Promise<Route> {
    const tenant = await this.tenantOf(token);
    if (!tenant) return { code: 401, reason: "bad or expired token" };
    const e = this.o.registry[tenant];
    if (!e) return { code: 404, tenant, reason: "no adapter" };
    if (!this.allow(tenant)) return { code: 429, tenant };
    const c = e.canary;
    const v = c && fnv1a(conversation) % 100 < (c.percent ?? 0)
      ? c : e.prod;                        // sticky per conversation
    return { code: 200, tenant, adapter: v.id,
             replica: pickReplica(v.id, this.o.replicas) };
  }
}

export async function sign(secret: string, tenant: string,
                           exp: number): Promise<string> {
  return `${tenant}.${exp}.${await hmac(secret, `${tenant}.${exp}`)}`;
}
