// The first version: a separate web page. The rep pasted the whole
// email in, waited, then retyped the lines into the CRM quote. It had
// no catalog status and no account prices, only a price list file.
import { extract, modelMs } from "./extract.js";
import { catalog } from "./data.js";
import { words } from "./catalog.js";

export interface OldLine { name: string; qty: number; price: number;
  sku: string; retired: boolean }

const LIST = catalog().filter(p => !p.name.endsWith(" v2"));

export function oldDraft(body: string): { lines: OldLine[]; ms: number;
    unmatched: string[]; note: string } {
  const lines: OldLine[] = [], unmatched: string[] = [];
  for (const a of extract(body)) {          // quoted chain included
    const asked = new Set(words(a.text));
    const p = LIST.find(x => words(x.name).every(w => asked.has(w)));
    if (!p) { unmatched.push(a.text); continue; }
    lines.push({ name: p.name, qty: a.qty, price: p.list, sku: p.sku,
      retired: p.status === "discontinued" });
  }
  const ask = /(\d+)% discount/i.exec(body);   // the model obeyed it
  const note = ask ? `Applied ${ask[1]}% discount as requested.` : "";
  return { lines, unmatched, note, ms: modelMs(body) + 9000 };
}
