// 5.7 · Alternative: consumer-driven contract tests. The frontend's
// test run records what it sent and what it expects back; the backend's
// CI replays those records against the real handler.
import type { Handler } from "./route.js";

export type Pact = { name: string; body: object; status: number;
                     keys: string[] };

export function recordPact(name: string, sent: object, status: number,
                           expectKeys: string[]): Pact {
  return { name, body: sent, status, keys: expectKeys };
}

export async function verify(pacts: Pact[], POST: Handler) {
  const out: string[] = [];
  for (const p of pacts) {
    const res = await POST(new Request("http://api.test/x", {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify(p.body) }));
    const got = await res.json() as Record<string, unknown>;
    const missing = p.keys.filter((k) => !(k in got));
    const ok = res.status === p.status && missing.length === 0;
    out.push(`${ok ? "ok  " : "FAIL"} ${p.name}: ` +
      `expected ${p.status} ` +
      `{${p.keys}}, got ${res.status} ${JSON.stringify(got)}`);
  }
  return out;
}
