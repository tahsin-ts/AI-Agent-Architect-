// The two product pages under test: the shipped one and the fixed one,
// each wired to its route handler through a fetch() that builds a real
// Request and calls the handler in-process.
import type { App } from "./minipage.js";
import type { Handler } from "./route.js";
import { view, submit, type State, type Fetch } from "./ui.js";
import { legacyView, legacySubmit } from "./legacy.js";

export const fetchTo = (POST: Handler): Fetch => (url, init) =>
  POST(new Request("http://fernhill.test" + url, init));

export function restockApp(POST: Handler, sku: string): App {
  let s: State = { phase: "idle", message: "" };
  const values = new Map<string, string>();
  return { values, render: () => view(sku, s),
    async submit() {
      s = { phase: "pending", message: "" };
      s = await submit(fetchTo(POST), sku, values.get("restock-email") ?? "");
    } };
}

export function legacyApp(POST: Handler, productId: number): App {
  let s: State = { phase: "idle", message: "" };
  const values = new Map<string, string>();
  return { values, render: () => legacyView(productId, s),
    async submit() {
      s = await legacySubmit(fetchTo(POST), productId,
                             values.get("email") ?? "");
    } };
}
