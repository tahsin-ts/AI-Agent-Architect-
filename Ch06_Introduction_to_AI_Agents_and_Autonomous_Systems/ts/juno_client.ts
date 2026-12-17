// Q7. Typed client for Juno's /run endpoint, used by the chat panel.
export type Call =
  | { tool: string; ok: true; result: { id?: string } }
  | { tool: string; ok: false; error: string };

export type RunResult =
  | { status: "done"; reply: string; calls: Call[] }
  | { status: "requeued" | "skipped" }
  | { status: "dead"; calls: Call[] };

export type View = {
  kind: "done" | "info" | "working" | "failed";
  text: string;
  receipts: string[];
};

export class BadShape extends Error {}
const WRITES = new Set(["create_task", "create_event",
                        "move_event", "send_email"]);

function isObj(x: unknown): x is Record<string, unknown> {
  return typeof x === "object" && x !== null && !Array.isArray(x);
}

function parseCall(x: unknown): Call {
  if (!isObj(x) || typeof x.tool !== "string")
    throw new BadShape("call needs a tool name");
  if (x.ok === true && isObj(x.result))
    return { tool: x.tool, ok: true, result: x.result };
  if (x.ok === false && typeof x.error === "string")
    return { tool: x.tool, ok: false, error: x.error };
  throw new BadShape(`call ${x.tool} has no result or error`);
}

export function parseRun(x: unknown): RunResult {
  if (!isObj(x)) throw new BadShape("not an object");
  const calls = (v: unknown): Call[] => {
    if (v === undefined) return [];
    if (!Array.isArray(v)) throw new BadShape("calls is not a list");
    return v.map(parseCall);
  };
  switch (x.status) {
    case "done":
      if (typeof x.reply !== "string")
        throw new BadShape("done without a reply");
      return { status: "done", reply: x.reply, calls: calls(x.calls) };
    case "requeued":
    case "skipped":
      return { status: x.status };
    case "dead":
      return { status: "dead", calls: calls(x.calls) };
    default:
      throw new BadShape(`unknown status ${String(x.status)}`);
  }
}

export function toView(r: RunResult): View {
  const receipts = "calls" in r
    ? r.calls.flatMap(c => c.ok && WRITES.has(c.tool) && c.result.id
        ? [`${c.tool} ${c.result.id}`] : [])
    : [];
  switch (r.status) {
    case "done":
      return { kind: receipts.length ? "done" : "info",
               text: r.reply, receipts };
    case "requeued":
    case "skipped":
      return { kind: "working", text: "Still working on it.",
               receipts };
    case "dead":
      return { kind: "failed", receipts,
               text: "I couldn't finish. A person will check it." };
  }
}

type Fetch = (url: string, init: RequestInit) => Promise<Response>;
const fail = (text: string): View =>
  ({ kind: "failed", text, receipts: [] });

export async function runJuno(request: string, fetchFn: Fetch,
                              timeoutMs = 4000, tries = 2
                              ): Promise<View> {
  const key = crypto.randomUUID();       // same key on every try
  for (let i = 1; i <= tries; i++) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), timeoutMs);
    try {
      const res = await fetchFn("/run", {
        method: "POST", signal: ctl.signal,
        headers: { "content-type": "application/json",
                   "idempotency-key": key },
        body: JSON.stringify({ request }) });
      if (res.status >= 500 && i < tries) continue;
      if (!res.ok) return fail(`Juno returned ${res.status}.`);
      return toView(parseRun(await res.json()));
    } catch (e) {
      if (e instanceof BadShape)
        return fail("Juno sent a reply I can't read.");
      if (i === tries) return fail("Juno isn't answering. Try again.");
    } finally {
      clearTimeout(timer);
    }
  }
  return fail("Juno isn't answering. Try again.");
}
