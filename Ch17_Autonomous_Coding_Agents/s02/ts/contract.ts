// Step 5.8: the contract check the mobile team runs on every
// PR. Compares a JSON response before and after a change.
export type Change = { path: string;
  kind: "removed" | "added" | "type"; from?: string; to?: string };

const kindOf = (v: unknown): string =>
  v === null ? "null" : Array.isArray(v) ? "array" : typeof v;

export function diffContract(a: unknown, b: unknown,
                             path = "$"): Change[] {
  const ka = kindOf(a), kb = kindOf(b);
  if (ka !== kb) return [{ path, kind: "type", from: ka, to: kb }];
  if (ka === "array") {
    const xs = a as unknown[], ys = b as unknown[];
    return xs.length && ys.length
      ? diffContract(xs[0], ys[0], `${path}[0]`) : [];
  }
  if (ka !== "object") return [];
  const x = a as Record<string, unknown>;
  const y = b as Record<string, unknown>;
  const out: Change[] = [];
  for (const k of Object.keys(x)) {
    if (!(k in y)) out.push({ path: `${path}.${k}`,
                              kind: "removed" });
    else out.push(...diffContract(x[k], y[k], `${path}.${k}`));
  }
  for (const k of Object.keys(y)) {
    if (!(k in x)) out.push({ path: `${path}.${k}`,
                              kind: "added" });
  }
  return out;
}

// Removing or retyping a field breaks old app versions;
// adding one does not.
export const breaking = (c: Change[]) =>
  c.filter((x) => x.kind !== "added");
