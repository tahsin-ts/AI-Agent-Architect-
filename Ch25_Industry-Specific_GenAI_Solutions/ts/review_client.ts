// Q6. Typed client for the change-review panel: read the gate's
// verdict, show Approve only when this user may approve, and send the
// approval once, tied to the config the gate checked.
export type Level = "LOW" | "MEDIUM" | "HIGH";
export type Gate =
  | { verdict: "ready"; id: string; level: Level; score: number;
      requester: string; baseHash: string; diff: string[] }
  | { verdict: "escalate"; id: string; why: string;
      findings: string[] }
  | { verdict: "stale" | "blocked"; id: string; findings: string[] };
export type User = { name: string; role: "engineer" | "senior" |
  "cab" };
export type Panel = { approve: boolean; banner: string;
  lines: string[] };

export class BadShape extends Error {}
const RANK = { engineer: 1, senior: 2, cab: 3 } as const;
const NEEDS = { LOW: 1, MEDIUM: 2, HIGH: 3 } as const;

const obj = (x: unknown): x is Record<string, unknown> =>
  typeof x === "object" && x !== null && !Array.isArray(x);
const strs = (x: unknown, what: string): string[] => {
  if (Array.isArray(x) && x.every(s => typeof s === "string"))
    return x;
  throw new BadShape(`${what} is not a list of text`);
};

export function parseGate(x: unknown): Gate {
  if (!obj(x) || typeof x.id !== "string")
    throw new BadShape("verdict needs a change id");
  const id = x.id;
  switch (x.verdict) {
    case "ready":
      if (!(x.level === "LOW" || x.level === "MEDIUM" ||
            x.level === "HIGH") || typeof x.score !== "number" ||
          typeof x.requester !== "string" ||
          typeof x.baseHash !== "string")
        throw new BadShape(`ready ${id} is missing fields`);
      return { verdict: "ready", id, level: x.level, score: x.score,
               requester: x.requester, baseHash: x.baseHash,
               diff: strs(x.diff, "diff") };
    case "escalate":
      return { verdict: "escalate", id, why: String(x.why),
               findings: strs(x.findings, "findings") };
    case "stale":
    case "blocked":
      return { verdict: x.verdict, id,
               findings: strs(x.findings ?? [], "findings") };
    default:
      throw new BadShape(`unknown verdict ${String(x.verdict)}`);
  }
}

export function mayApprove(g: Gate, u: User): string | null {
  if (g.verdict !== "ready") return `change is ${g.verdict}`;
  if (RANK[u.role] < NEEDS[g.level])
    return `${g.level} needs a higher approver`;
  if (g.level !== "LOW" && u.name === g.requester)
    return "you cannot approve your own change";
  return null;
}

export function toPanel(g: Gate, u: User): Panel {
  const why = mayApprove(g, u);
  if (g.verdict === "ready")
    return { approve: why === null, lines: g.diff, banner:
      `${g.level} risk ${g.score}` + (why ? ` (${why})` : "") };
  if (g.verdict === "escalate")
    return { approve: false, lines: g.findings,
             banner: `Sent to an engineer: ${g.why}` };
  return { approve: false, lines: g.findings, banner: g.verdict ===
    "stale" ? "Config changed since the check; re-checking"
            : "Blocked by the gate" };
}

type Fetch = (u: string, i: RequestInit) => Promise<Response>;

export async function approve(g: Gate, u: User, f: Fetch,
                              ms = 4000): Promise<string> {
  const why = mayApprove(g, u);
  if (why || g.verdict !== "ready") return `refused: ${why}`;
  const key = `${g.id}:${u.name}`;           // same on the retry
  const body = JSON.stringify({ id: g.id, baseHash: g.baseHash });
  for (let n = 0; n < 2; n++) {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), ms);
    try {
      const r = await f("/approve", { method: "POST", body,
        signal: stop.signal, headers: { "idempotency-key": key } });
      if (r.status === 200) return "approved";
      if (r.status === 409) return "stale: re-check first";
      if (r.status < 500) return `refused: HTTP ${r.status}`;
    } catch (e) {
      if ((e as Error).name !== "AbortError") throw e;
    } finally {
      clearTimeout(timer);
    }
  }
  return "not sent: try again";
}
