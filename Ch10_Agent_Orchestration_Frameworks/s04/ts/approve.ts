// Step 5.8: the manager's Approve / Reject buttons. One decision id
// per click, reused on every retry, so the server can drop repeats.
export type Decision = { ok: boolean; by: string };
export type Result =
  | { kind: "recorded"; status: string; id: string }
  | { kind: "taken"; by: string; ok: boolean }
  | { kind: "expired" }
  | { kind: "not_found" }
  | { kind: "forbidden"; reason: string }
  | { kind: "rejected"; reason: string }
  | { kind: "offline"; id: string };
export type Deps = {
  fetch: (url: string, init: RequestInit) => Promise<Response>;
  sleep: (ms: number) => Promise<void>;
  newId: () => string;
};
const BACKOFF = [1000, 2000];               // waits between tries
const inFlight = new Map<string, Promise<Result>>();

export function decide(thread: string, d: Decision, deps: Deps,
                       id = deps.newId()): Promise<Result> {
  const busy = inFlight.get(thread);        // double click: reuse
  if (busy) return busy;
  const p = send(thread, d, id, deps)
    .finally(() => inFlight.delete(thread));
  inFlight.set(thread, p);
  return p;
}

async function send(thread: string, d: Decision, id: string,
                    deps: Deps): Promise<Result> {
  for (let i = 0; ; i++) {
    let r: Response | null = null;
    try {
      r = await deps.fetch(`/runs/${thread}/decision`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, ok: d.ok, by: d.by }) });
    } catch { r = null; }                   // network failure
    if (r && r.status < 500) return read(r, id);
    if (i === BACKOFF.length) return { kind: "offline", id };
    await deps.sleep(BACKOFF[i]);           // same id next time
  }
}

async function read(r: Response, id: string): Promise<Result> {
  const b = await r.json().catch(() => ({})) as Record<string, any>;
  switch (r.status) {
    case 200: return { kind: "recorded", status: b.status, id };
    case 409: return { kind: "taken", by: b.decided_by, ok: b.ok };
    case 410: return { kind: "expired" };
    case 404: return { kind: "not_found" };
    case 403: return { kind: "forbidden", reason: b.error ?? "" };
    default:  return { kind: "rejected", reason: b.error ?? "" };
  }
}
