// Q1: the contract between the CRM's quote screen and the draft
// service. The panel drops lines straight into the quote table, so
// the answer is structured lines, never a paragraph of prose.
export interface DraftRequest {
  emailId: number;       // idempotency: one draft per email
  account: string;       // whose prices apply
  body: string;          // the customer's email, treated as data
}
export interface DraftLine {
  sku: string; name: string; qty: number; price: number;
  source: "catalog" | "successor";   // successor: old item replaced
  confidence: number;                // 0-1, how sure the match is
  asked: string;                     // the customer's own words
}
export interface DraftResponse {
  draftId: string;
  lines: DraftLine[];
  unmatched: string[];   // the rep prices these by hand
  flags: string[];       // e.g. "email asks for a discount"
  mode: "full" | "fallback";
  ms: number;
}

export function validate(x: unknown): string[] {
  const e: string[] = [];
  const r = x as Partial<DraftResponse>;
  if (typeof r?.draftId !== "string") e.push("draftId missing");
  if (!Array.isArray(r?.lines)) return [...e, "lines not a list"];
  r.lines.forEach((l, i) => {
    if (!/^[A-Z0-9]+-[\w. ]+$/.test(l.sku)) e.push(`line ${i}: sku`);
    if (!Number.isInteger(l.qty) || l.qty < 1) e.push(`line ${i}: qty`);
    if (!(l.price > 0)) e.push(`line ${i}: price`);
    if (!(l.confidence >= 0 && l.confidence <= 1))
      e.push(`line ${i}: confidence`);
  });
  if (!Array.isArray(r.unmatched)) e.push("unmatched not a list");
  if (r.mode !== "full" && r.mode !== "fallback") e.push("mode");
  return e;
}
