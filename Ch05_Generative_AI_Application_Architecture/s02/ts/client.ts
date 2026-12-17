// Step 5.8: the support panel's client for POST /ai/chat.
// One deadline for the whole exchange, one idempotency key for
// every attempt, and a screen state for every outcome.
export type UiState =
  | { kind: "answer"; text: string; via: string }
  | { kind: "busy"; retryInS: number }     // tenant over its quota
  | { kind: "unavailable" }                // no answer in time
  | { kind: "rejected"; reason: string };  // the request was bad

export interface Deps {
  fetch: (url: string, init: RequestInit) => Promise<Response>;
  now: () => number;                                  // ms
  sleep: (ms: number) => Promise<void>;
  timer: (ms: number, fn: () => void) => () => void;  // cancel
  newKey: () => string;
}

export async function askSupport(question: string, deps: Deps,
                                 deadlineMs = 8000): Promise<UiState> {
  const start = deps.now(), key = deps.newKey();
  for (let attempt = 0; attempt < 2; attempt++) {
    const left = deadlineMs - (deps.now() - start);
    if (left < 1000) break;              // too late to be useful
    const ctl = new AbortController();
    const cancel = deps.timer(left, () => ctl.abort());
    let res: Response;
    try {
      res = await deps.fetch("/ai/chat", {
        method: "POST", signal: ctl.signal,
        headers: { "Content-Type": "application/json",
                   "Idempotency-Key": key,
                   "X-Deadline-Ms": String(left) },
        body: JSON.stringify({ feature: "support_chat", question }),
      });
    } catch {
      continue;                  // network error or our own abort
    } finally {
      cancel();
    }
    if (res.ok) {
      const b = await res.json();
      return { kind: "answer", text: b.text, via: b.provider };
    }
    if (res.status === 400 || res.status === 413) {
      return { kind: "rejected", reason: (await res.json()).error };
    }
    if (res.status === 429) {
      const wait = Number(res.headers.get("Retry-After") ?? 1) * 1000;
      if (attempt > 0 || wait > left - 1000) {
        return { kind: "busy", retryInS: Math.ceil(wait / 1000) };
      }
      await deps.sleep(wait);
    }                                   // 5xx: try once more
  }
  return { kind: "unavailable" };
}
