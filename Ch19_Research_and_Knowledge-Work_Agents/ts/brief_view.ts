// Q8. Typed client for the Diligence Desk brief viewer.
type Value = number | string;
type Base = { label: string; cites: string[] };
export type Line =
  | Base & { verdict: "VERIFIED"; value: Value; origins: number;
             primary: boolean }
  | Base & { verdict: "SUPERSEDED"; value: Value; old: Value;
             old_as_of: string }
  | Base & { verdict: "SINGLE-SOURCE"; value: Value }
  | { verdict: "CONTESTED"; label: string;
      values: { value: Value; cites: string[] }[] };
export type Row = { badge: "green" | "blue" | "amber" | "grey";
                    text: string };
export class BadShape extends Error {}

const isObj = (x: unknown): x is Record<string, unknown> =>
  typeof x === "object" && x !== null && !Array.isArray(x);
const isVal = (x: unknown): x is Value =>
  typeof x === "number" || typeof x === "string";
const cites = (x: unknown): string[] => {
  if (!Array.isArray(x) || x.length === 0
      || !x.every(c => typeof c === "string"))
    throw new BadShape("a line needs at least one citation");
  return x;
};

export function parseLine(x: unknown): Line {
  if (!isObj(x) || typeof x.label !== "string")
    throw new BadShape("line needs a label");
  const label = x.label;
  if (x.verdict === "CONTESTED") {
    if (!Array.isArray(x.values) || x.values.length < 2)
      throw new BadShape(`${label}: contested needs 2+ values`);
    return { verdict: "CONTESTED", label, values: x.values.map(
      v => { if (!isObj(v) || !isVal(v.value))
               throw new BadShape(`${label}: bad value`);
             return { value: v.value, cites: cites(v.cites) }; }) };
  }
  if (!isVal(x.value)) throw new BadShape(`${label}: no value`);
  const c = cites(x.cites);
  switch (x.verdict) {
    case "VERIFIED":                     // the server's own rule
      if (typeof x.origins !== "number"
          || (x.origins < 2 && x.primary !== true))
        throw new BadShape(`${label}: verified on one origin`);
      return { verdict: "VERIFIED", label, value: x.value,
               cites: c, origins: x.origins,
               primary: x.primary === true };
    case "SUPERSEDED":
      if (!isVal(x.old) || typeof x.old_as_of !== "string")
        throw new BadShape(`${label}: superseded needs old value`);
      return { verdict: "SUPERSEDED", label, value: x.value,
               cites: c, old: x.old, old_as_of: x.old_as_of };
    case "SINGLE-SOURCE":
      return { verdict: "SINGLE-SOURCE", label, value: x.value,
               cites: c };
    default:
      throw new BadShape(`${label}: unknown verdict`);
  }
}

const num = (v: Value) =>
  typeof v === "number" ? v.toLocaleString("en-US") : v;
const refs = (c: string[]) => `[${c.join(", ")}]`;

export function toRow(l: Line): Row {
  switch (l.verdict) {
    case "VERIFIED":
      return { badge: "green", text:
        `${l.label}: ${num(l.value)} ${refs(l.cites)}` };
    case "SUPERSEDED":
      return { badge: "blue", text: `${l.label}: ${num(l.value)} `
        + `${refs(l.cites)} (was ${num(l.old)} until `
        + `${l.old_as_of.slice(0, 7)})` };
    case "CONTESTED":                    // show every value
      return { badge: "amber", text: `${l.label}: sources `
        + "disagree: " + l.values.map(v =>
          `${num(v.value)} ${refs(v.cites)}`).join(" vs ") };
    case "SINGLE-SOURCE":
      return { badge: "grey", text: `${l.label}: ${num(l.value)} `
        + `${refs(l.cites)}, one source only` };
  }
}

type Fetch = (url: string, init: RequestInit) => Promise<Response>;

export async function loadBrief(id: string, fetchFn: Fetch,
                                timeoutMs = 3000, tries = 2
                                ): Promise<Row[] | string> {
  const rid = crypto.randomUUID();      // same id on every try
  for (let i = 1; i <= tries; i++) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), timeoutMs);
    try {
      const res = await fetchFn(`/briefs/${encodeURIComponent(id)}`,
        { signal: ctl.signal, headers: { "x-request-id": rid } });
      if (res.status >= 500 && i < tries) continue;
      if (!res.ok) return `The brief service returned ${res.status}.`;
      const body: unknown = await res.json();
      if (!isObj(body) || !Array.isArray(body.lines))
        throw new BadShape("no lines");
      return body.lines.map(parseLine).map(toRow);
    } catch (e) {
      if (e instanceof BadShape)
        return `This brief can't be shown: ${e.message}.`;
      if (i === tries) return "The brief service isn't answering.";
    } finally {
      clearTimeout(timer);
    }
  }
  return "The brief service isn't answering.";
}
