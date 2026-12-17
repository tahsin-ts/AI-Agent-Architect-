// A scripted stand-in for the /approve endpoint (not a listing).
export type Step = number | "hang";

export function fakeFetch(script: Step[], log: string[] = [],
                          keys = new Set<string>()) {
  let n = 0;
  return (url: string, init: RequestInit): Promise<Response> => {
    const step = script[Math.min(n++, script.length - 1)];
    keys.add(String((init.headers as Record<string, string>)
      ["idempotency-key"]));
    log.push(String(step));
    if (step === "hang")
      return new Promise((_, reject) =>
        init.signal?.addEventListener("abort", () =>
          reject(new DOMException("aborted", "AbortError"))));
    return Promise.resolve(new Response("{}", { status: step }));
  };
}

export const READY = { verdict: "ready", id: "C-1042",
  level: "MEDIUM", score: 5.5, requester: "rahim",
  baseHash: "633f5ed9", diff: ["+ vlan 130", "+   name GUEST"] };
