// A scripted stand-in for Juno's /run endpoint (not a listing).
export type Step = { status: number; body?: unknown } | "hang";

export function fakeFetch(script: Step[], log: string[] = [],
                          keys = new Set<string>()) {
  let n = 0;
  return (url: string, init: RequestInit): Promise<Response> => {
    const step = script[Math.min(n++, script.length - 1)];
    keys.add(String((init.headers as Record<string, string>)
      ["idempotency-key"]));
    log.push(step === "hang" ? "hang" : String(step.status));
    if (step === "hang")
      return new Promise((_, reject) =>
        init.signal?.addEventListener("abort", () =>
          reject(new DOMException("aborted", "AbortError"))));
    return Promise.resolve(new Response(
      JSON.stringify(step.body ?? {}), { status: step.status }));
  };
}

export const EVENT = { tool: "create_event", ok: true,
  result: { id: "E1", day: "friday", start: "09:00" } };
export const SLOT = { tool: "find_free_slot", ok: true,
  result: { day: "friday", start: "09:00" } };
