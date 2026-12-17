// Q6 · Typed client for the research portal's draft view.
export type Sentence =
  | { n: number; status: "ok"; text: string }
  | { n: number; status: "removed"; reason: string };
export type Source = { tag: string; label: string; value: number;
                       version: number; page: number };
export type Draft =
  | { status: "ready" | "partial"; filing: string; version: number;
      sentences: Sentence[]; sources: Source[] }
  | { status: "held"; filing: string; version: number; reason: string }
  | { status: "queued"; filing: string; version: number };

export type Line = { text: string; links: Source[];
                     flag?: "unverified" | "removed" };
export type Badge = "checked" | "partial" | "stale" | "held"
                  | "pending" | "error";
export type View = { badge: Badge; lines: Line[]; note: string };

export class BadShape extends Error {}
const NUMBER = /\$?\d[\d,.]*\s?(million|billion|%|bps)/g;
const TAG = /\[([FM]\d+)\]/g;

function need(ok: unknown, what: string): asserts ok {
  if (!ok) throw new BadShape(what);
}

export function parseDraft(x: any): Draft {
  need(x && typeof x.filing === "string", "filing");
  need(Number.isInteger(x.version), "version");
  if (x.status === "queued") return x;
  if (x.status === "held") {
    need(typeof x.reason === "string", "reason"); return x;
  }
  need(x.status === "ready" || x.status === "partial", "status");
  need(Array.isArray(x.sentences) && Array.isArray(x.sources),
       "lists");
  for (const s of x.sentences)
    need(s.status === "ok" ? typeof s.text === "string"
         : s.status === "removed", `sentence ${s.n}`);
  for (const s of x.sources)
    need(typeof s.tag === "string" && typeof s.value === "number"
         && Number.isInteger(s.version), `source ${s.tag}`);
  return x;
}

function line(s: Sentence, src: Map<string, Source>): Line {
  if (s.status === "removed")
    return { text: "One sentence removed: its number could not be "
             + "checked.", links: [], flag: "removed" };
  const tags = [...s.text.matchAll(TAG)].map(m => m[1]);
  const links = tags.flatMap(t => src.get(t) ?? []);
  const nums = s.text.match(NUMBER) ?? [];
  const ok = links.length === tags.length
    && nums.length === tags.length;
  return { text: s.text.replace(/\s*\[[FM]\d+\]/g, ""),
           links, ...(ok ? {} : { flag: "unverified" as const }) };
}

export function toView(d: Draft, latest: number): View {
  if (d.status === "queued")
    return { badge: "pending", lines: [],
             note: "Draft not ready yet." };
  if (d.status === "held")
    return { badge: "held", lines: [],
             note: "Held for compliance review." };
  const src = new Map<string, Source>();
  for (const s of d.sources) src.set(s.tag, s);
  const lines = d.sentences.map(s => line(s, src));
  const stale = d.version < latest
    || d.sources.some(s => s.version !== d.version);
  const bad = lines.some(l => l.flag) || d.status === "partial";
  return { badge: stale ? "stale" : bad ? "partial" : "checked", lines,
           note: stale ? `Filing restated: version ${latest} is newer.`
                       : "" };
}

type Fetch = (url: string, init: RequestInit) => Promise<Response>;

export async function loadDraft(filing: string, latest: number,
                                fetchFn: Fetch = fetch,
                                timeoutMs = 4000): Promise<View> {
  let why = "";
  for (let attempt = 1; attempt <= 2; attempt++) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), timeoutMs);
    try {
      const r = await fetchFn(`/drafts/${filing}`,
                              { signal: ctl.signal });
      if (r.ok) return toView(parseDraft(await r.json()), latest);
      why = `HTTP ${r.status}`;
      if (r.status < 500) break;       // 4xx: asking again won't help
    } catch (e) {
      why = e instanceof BadShape ? `bad shape: ${e.message}`
          : "timed out";
      if (e instanceof BadShape) break;
    } finally { clearTimeout(timer); }
  }
  return { badge: "error", lines: [], note: `Could not load: ${why}` };
}
