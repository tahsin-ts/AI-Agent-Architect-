// Step 5.8: the review bot. Reads a unified diff from the
// Fixer and returns what a reviewer must look at first.
export type Finding = { file: string; line: string;
                        rule: string; level: "block" | "warn" };

const RULES: [string, RegExp, "block" | "warn"][] = [
  ["exits early", /os\._exit\(|sys\.exit\(0\)/, "block"],
  ["skips a test", /mark\.skip|unittest\.skip/, "block"],
  ["special-cases an input",
   /^\s*if \w+ == (\[|\(|"|\d)/, "block"],
  ["catches every error", /except( Exception)?:/, "warn"],
  ["weaker assert", /assert .* is not None/, "block"],
];
const isTest = (f: string) => /(^|\/)test_|\/tests\//.test(f);

export function flagDiff(diff: string): Finding[] {
  const found: Finding[] = [];
  let file = "";
  for (const raw of diff.split("\n")) {
    if (raw.startsWith("+++ ")) {
      file = raw.slice(6);                  // drop "+++ b/"
      if (isTest(file)) found.push({ file, line: "",
          rule: "edits a test file", level: "block" });
      continue;
    }
    if (raw.startsWith("---")) continue;
    const added = raw.startsWith("+");
    if (raw.startsWith("-") && /^-\s*assert /.test(raw)
        && isTest(file)) {
      found.push({ file, line: raw.slice(1).trim(),
                   rule: "removes an assert", level: "block" });
      continue;
    }
    if (!added) continue;
    for (const [rule, re, level] of RULES) {
      if (re.test(raw.slice(1))) {
        found.push({ file, line: raw.slice(1).trim(),
                     rule, level });
      }
    }
  }
  return found;
}

export const verdict = (f: Finding[]) =>
  f.some((x) => x.level === "block") ? "BLOCK"
    : f.length ? "REVIEW" : "CLEAN";
