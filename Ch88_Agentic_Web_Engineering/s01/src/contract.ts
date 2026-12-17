// Q1 · The contract both agents build from: one file, read by the
// frontend agent, the backend agent, the tests and the route itself.
export type Field =
  | { type: "string"; pattern?: RegExp; max?: number;
      optional?: boolean }
  | { type: "int"; min?: number; optional?: boolean }
  | { type: "enum"; values: readonly string[]; optional?: boolean }
  | { type: "list"; optional?: boolean };
export type Schema = Record<string, Field>;

export interface Contract {
  name: string; version: number; method: "POST"; path: string;
  request: Schema; responses: Record<number, Schema>;
}

export function validate(schema: Schema, value: unknown): string[] {
  if (typeof value !== "object" || value === null ||
      Array.isArray(value))
    return ["body: expected an object"];
  const v = value as Record<string, unknown>;
  const errs: string[] = [];
  for (const k of Object.keys(v))
    if (!(k in schema)) errs.push(`${k}: unknown field`);
  for (const [k, f] of Object.entries(schema)) {
    const x = v[k];
    if (x === undefined || x === null) {
      if (!f.optional) errs.push(`${k}: required`);
      continue;
    }
    if (f.type === "string") {
      if (typeof x !== "string") errs.push(`${k}: expected string`);
      else if (f.max !== undefined && x.length > f.max)
        errs.push(`${k}: longer than ${f.max}`);
      else if (f.pattern && !f.pattern.test(x))
        errs.push(`${k}: bad format`);
    } else if (f.type === "int") {
      if (!Number.isInteger(x)) errs.push(`${k}: expected integer`);
      else if (f.min !== undefined && (x as number) < f.min)
        errs.push(`${k}: below ${f.min}`);
    } else if (f.type === "enum") {
      if (!f.values.includes(x as string))
        errs.push(`${k}: not one of ${f.values.join("|")}`);
    } else if (!Array.isArray(x)) errs.push(`${k}: expected list`);
  }
  return errs;
}

export const SKU = /^[A-Z]{2,5}-\d{3,6}$/;
export const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export const RESTOCK: Contract = {
  name: "restock-alerts", version: 1, method: "POST",
  path: "/api/restock-alerts",
  request: { sku: { type: "string", pattern: SKU },
             email: { type: "string", pattern: EMAIL, max: 254 } },
  responses: {
    201: { status: { type: "enum", values: ["subscribed"] },
           sku: { type: "string" } },
    200: { status: { type: "enum", values: ["already_subscribed"] },
           sku: { type: "string" } },
    400: { error: { type: "enum", values: ["invalid"] },
           details: { type: "list" } },
    404: { error: { type: "enum", values: ["unknown_sku"] } },
  },
};

// What each agent is handed: the contract as text, not the ticket.
export function asPrompt(c: Contract): string {
  const f = (s: Schema) => Object.entries(s).map(([k, x]) =>
    `${k}${x.optional ? "?" : ""}: ${x.type}`).join(", ");
  const r = Object.entries(c.responses)
    .map(([code, s]) => `  ${code} {${f(s)}}`).join("\n");
  return `${c.method} ${c.path} (v${c.version})\n` +
         `  request {${f(c.request)}}\n${r}`;
}
