// Q4 · The restock form the frontend agent generates. React is not
// installed on the build machine, so h() below mirrors
// React.createElement; view() is the component body, submit() its
// event handler (useState + onSubmit in React).
export type VNode = { tag: string; props: Props;
                      kids: (VNode | string)[] };
export type Props = Record<string, unknown>;
export const h = (tag: string, props: Props = {},
                  ...kids: (VNode | string | false)[]): VNode =>
  ({ tag, props,
     kids: kids.filter((k): k is VNode | string => k !== false) });

export type State = { phase: "idle" | "pending" | "done" | "error";
                      message: string };
export type Fetch = (url: string, init: RequestInit) =>
  Promise<Response>;

export const MESSAGES: Record<number, (email: string) => string> = {
  201: (e) => `We’ll email ${e} when it’s back.`,
  200: (e) => `${e} is already on the list.`,
  400: () => "Please check the email address.",
  404: () => "This item can no longer be ordered.",
};

export function view(sku: string, s: State): VNode {
  return h("form", { method: "post", action: "/api/restock-alerts",
                     "data-sku": sku },
    h("label", { htmlFor: "restock-email" }, "Email for restock alert"),
    h("input", { id: "restock-email", name: "email", type: "email",
                 required: true, autocomplete: "email" }),
    h("input", { type: "hidden", name: "sku", value: sku }),
    h("button", { type: "submit", disabled: s.phase === "pending" },
      s.phase === "pending" ? "Saving…" : "Notify me"),
    h("p", { role: "status", "aria-live": "polite" }, s.message));
}

export async function submit(fetch: Fetch, sku: string,
                             email: string): Promise<State> {
  try {
    const res = await fetch("/api/restock-alerts", {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ sku, email }) });
    const msg = MESSAGES[res.status];
    if (!msg)
      return { phase: "error", message: "Couldn’t save, try again." };
    return { phase: res.ok ? "done" : "error", message: msg(email) };
  } catch {
    return { phase: "error", message: "Couldn’t save, try again." };
  }
}

// The check the UI agent's loop runs on every generated component.
export function a11yProblems(n: VNode, ids = labelled(n)): string[] {
  const out: string[] = [];
  const p = n.props;
  if (n.tag === "input" && p.type !== "hidden" &&
      !(p["aria-label"] || (p.id && ids.has(p.id as string))))
    out.push(`input ${p.name ?? "?"} has no label`);
  if (n.tag === "button" && !textOf(n).trim())
    out.push("button has no name");
  if (n.tag === "form" && !find(n, (k) => k.props.role === "status"))
    out.push("form has no status region for results");
  for (const k of n.kids) if (typeof k !== "string")
    out.push(...a11yProblems(k, ids));
  return out;
}

export function textOf(n: VNode | string): string {
  return typeof n === "string" ? n : n.kids.map(textOf).join("");
}
export function find(n: VNode, f: (v: VNode) => boolean): VNode | null {
  if (f(n)) return n;
  for (const k of n.kids)
    if (typeof k !== "string") {
      const r = find(k, f); if (r) return r;
    }
  return null;
}
function labelled(n: VNode, s = new Set<string>()): Set<string> {
  if (n.tag === "label" && n.props.htmlFor)
    s.add(n.props.htmlFor as string);
  for (const k of n.kids) if (typeof k !== "string") labelled(k, s);
  return s;
}
