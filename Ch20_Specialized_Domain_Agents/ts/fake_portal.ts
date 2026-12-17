// A scripted stand-in for the portal's /drafts endpoint (not a listing).
export type Step = { status: number; body?: unknown } | "hang";

export function fakeFetch(script: Step[], log: string[] = []) {
  let n = 0;
  return (url: string, init: RequestInit): Promise<Response> => {
    const step = script[Math.min(n++, script.length - 1)];
    log.push(step === "hang" ? "hang" : String(step.status));
    if (step === "hang")
      return new Promise((_, reject) =>
        init.signal?.addEventListener("abort", () =>
          reject(new DOMException("aborted", "AbortError"))));
    return Promise.resolve(new Response(
      JSON.stringify(step.body ?? {}), { status: step.status }));
  };
}

export const SOURCES = [
  { tag: "F1", label: "Revenue, three months ended Sep 30, 2026",
    value: 606000000, version: 1, page: 4 },
  { tag: "M2", label: "Gross margin = (revenue - cost of revenue) / revenue",
    value: 32.4, version: 1, page: 4 }];
export const READY = { status: "ready", filing: "ACME-10Q", version: 1,
  sentences: [
    { n: 1, status: "ok", text: "Third-quarter revenue was $606.0 million [F1]." },
    { n: 3, status: "ok", text: "Gross margin was 32.4% [M2] in the third quarter." }],
  sources: SOURCES };
export const withSentences = (sentences: unknown[], extra = {}) =>
  ({ ...READY, sentences, ...extra });
