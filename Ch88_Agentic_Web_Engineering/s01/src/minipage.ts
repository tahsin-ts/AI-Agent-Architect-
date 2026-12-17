// A small simulated page with the Playwright locator API the tests
// use (getByRole, getByLabel, fill, click, expect(...).toHaveText).
// No browser can be downloaded on the build machine, so this stands
// in for Chromium; the tests are written as they would be under
// @playwright/test, and they auto-wait the same way.
import { find, textOf, type VNode } from "./ui.js";

export interface App {
  render(): VNode;
  values: Map<string, string>;
  submit(): Promise<void>;            // what the form's submit does
}

const roleOf = (n: VNode): string | null =>
  (n.props.role as string) ?? (n.tag === "button" ? "button"
  : n.tag === "input" && n.props.type !== "hidden" ? "textbox" : null);

function nameOf(n: VNode, root: VNode): string {
  if (n.props["aria-label"]) return n.props["aria-label"] as string;
  const lab = n.props.id ? find(root, (k) =>
    k.tag === "label" && k.props.htmlFor === n.props.id) : null;
  if (lab) return textOf(lab);
  if (n.tag === "input") return (n.props.placeholder as string) ?? "";
  return textOf(n);
}

export class Locator {
  constructor(private page: Page, private pick: (r: VNode) => VNode | null,
              readonly desc: string) {}
  node(): VNode | null { return this.pick(this.page.app.render()); }
  async resolve(timeout = 1000): Promise<VNode> {
    const t0 = Date.now();
    for (;;) {                                   // auto-wait
      const n = this.node();
      if (n && !n.props.disabled) return n;
      if (Date.now() - t0 > timeout) throw new Error(`timeout: ${this.desc}`);
      await new Promise((r) => setTimeout(r, 10));
    }
  }
  async fill(v: string) {
    const n = await this.resolve();
    this.page.app.values.set((n.props.id ?? n.props.name) as string, v);
    this.page.log.push(`fill ${this.desc} = ${v}`);
  }
  async click() {
    await this.resolve();
    this.page.log.push(`click ${this.desc}`);
    void this.page.app.submit();       // like a real click: no await
  }
}

export class Page {
  log: string[] = [];
  constructor(readonly app: App) {}
  getByRole(role: string, opt: { name?: string } = {}): Locator {
    return new Locator(this, (r) => find(r, (n) => roleOf(n) === role &&
      (opt.name === undefined || nameOf(n, r) === opt.name)),
      `${role}${opt.name ? ` "${opt.name}"` : ""}`);
  }
  getByLabel(label: string): Locator {
    return new Locator(this, (r) => find(r, (n) => n.tag === "input" &&
      (n.props["aria-label"] === label || (n.props.id !== undefined &&
       find(r, (k) => k.tag === "label" && k.props.htmlFor === n.props.id &&
            textOf(k) === label) !== null))), `label "${label}"`);
  }
  getByText(text: string): Locator {
    return new Locator(this, (r) => find(r, (n) =>
      n.kids.some((k) => typeof k === "string" && k === text)),
      `text "${text}"`);
  }
}

export function expect(loc: Locator) {
  return {
    async toHaveText(want: string, timeout = 1000) {
      const t0 = Date.now();
      for (;;) {
        const n = loc.node(); const got = n ? textOf(n) : "<none>";
        if (got === want) return;
        if (Date.now() - t0 > timeout)
          throw new Error(`${loc.desc}: expected "${want}", got "${got}"`);
        await new Promise((r) => setTimeout(r, 10));
      }
    },
  };
}
