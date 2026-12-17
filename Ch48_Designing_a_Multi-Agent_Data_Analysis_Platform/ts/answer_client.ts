// Q7: typed client for Analyst Desk's /ask endpoint (the BI panel).
export type Cell = string | number | null;
export type Badge = "reconciled" | "checked" | "unverified";
export type Answer =
  | { status: "answered"; badge: Badge; cols: string[];
      rows: Cell[][] }
  | { status: "withheld" | "refused" | "error"; reason: string };

export type View = {
  kind: "table" | "held" | "wait" | "failed";
  label: string;              // the badge text the user always sees
  total: string | null;       // headline number, reconciled only
  rows: Cell[][];
};

export class BadShape extends Error {}
const BADGES = new Set(["reconciled", "checked", "unverified"]);
const LABEL: Record<Badge, string> = {
  reconciled: "Reconciled with finance",
  checked: "Checked: ranges and shape",
  unverified: "Not verified: no agreed definition",
};

const isObj = (x: unknown): x is Record<string, unknown> =>
  typeof x === "object" && x !== null && !Array.isArray(x);
const isCell = (v: unknown): v is Cell =>
  v === null || typeof v === "string" ||
  (typeof v === "number" && Number.isFinite(v));

export function parseAnswer(x: unknown): Answer {
  if (!isObj(x)) throw new BadShape("not an object");
  if (x.status !== "answered") {
    if (x.status !== "withheld" && x.status !== "refused" &&
        x.status !== "error")
      throw new BadShape(`unknown status ${String(x.status)}`);
    if (typeof x.reason !== "string")
      throw new BadShape(`${x.status} without a reason`);
    return { status: x.status, reason: x.reason };
  }
  if (typeof x.badge !== "string" || !BADGES.has(x.badge))
    throw new BadShape("answer without a known badge");
  const cols = x.cols, rows = x.rows;
  if (!Array.isArray(cols) || !cols.every(c => typeof c === "string"))
    throw new BadShape("cols must be a list of names");
  if (!Array.isArray(rows) || !rows.every(r => Array.isArray(r) &&
      r.length === cols.length && r.every(isCell)))
    throw new BadShape("each row needs one cell per column");
  return { status: "answered", badge: x.badge as Badge,
           cols: cols as string[], rows: rows as Cell[][] };
}

export function toView(a: Answer, metric: string): View {
  switch (a.status) {
    case "answered": {
      const j = a.cols.indexOf(metric);
      const nums = a.rows.map(r => r[j]);
      const ok = a.badge === "reconciled" && j >= 0 &&
        nums.every(v => typeof v === "number");
      const sum = nums.reduce<number>((s, v) => s + Number(v), 0);
      return { kind: "table", label: LABEL[a.badge], rows: a.rows,
               total: ok ? sum.toLocaleString("en-US",
                 { minimumFractionDigits: 2,
                   maximumFractionDigits: 2 }) : null };
    }
    case "withheld":                  // never draw an empty table
      return { kind: "held", label: "Held back: not reconciled",
               total: null, rows: [] };
    case "refused":
      return { kind: "wait", label: a.reason, total: null, rows: [] };
    case "error":
      return { kind: "failed", label: "Data is unavailable right now",
               total: null, rows: [] };
  }
}

type Fetch = (url: string, init: RequestInit) => Promise<Response>;
const failed = (label: string): View =>
  ({ kind: "failed", label, total: null, rows: [] });

export async function ask(question: string, metric: string,
                          fetchFn: Fetch, timeoutMs = 15000,
                          tries = 2): Promise<View> {
  const id = crypto.randomUUID();     // same id on every try
  for (let i = 1; i <= tries; i++) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), timeoutMs);
    try {
      const res = await fetchFn("/ask", {
        method: "POST", signal: ctl.signal,
        headers: { "content-type": "application/json",
                   "x-request-id": id },
        body: JSON.stringify({ question }) });
      if (res.status >= 500 && i < tries) continue;
      if (!res.ok) return failed(`Analyst Desk returned ${res.status}`);
      return toView(parseAnswer(await res.json()), metric);
    } catch (e) {
      if (e instanceof BadShape)
        return failed("The answer could not be read");
      if (i === tries) return failed("Analyst Desk is not answering");
    } finally {
      clearTimeout(timer);
    }
  }
  return failed("Analyst Desk is not answering");
}
