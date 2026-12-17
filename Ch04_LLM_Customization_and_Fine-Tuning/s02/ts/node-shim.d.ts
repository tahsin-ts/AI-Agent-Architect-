// The two Node APIs the demo uses (no @types/node on this machine).
declare module "node:fs" {
  export function readFileSync(path: string, enc: "utf8"): string;
}
declare const process: { argv: string[]; exitCode?: number };
