// A scripted stand-in for the brief service (not a listing).
export { BRIEF } from "./brief_data.js";
export type Step = { status: number; body?: unknown } | "hang";

export function fakeFetch(script: Step[], log: string[] = [],
                          ids = new Set<string>()) {
  let n = 0;
  return (url: string, init: RequestInit): Promise<Response> => {
    const step = script[Math.min(n++, script.length - 1)];
    ids.add(String((init.headers as Record<string, string>)
      ["x-request-id"]));
    log.push(step === "hang" ? "hang" : String(step.status));
    if (step === "hang")
      return new Promise((_, reject) =>
        init.signal?.addEventListener("abort", () =>
          reject(new DOMException("aborted", "AbortError"))));
    return Promise.resolve(new Response(
      JSON.stringify(step.body ?? {}), { status: step.status }));
  };
}
