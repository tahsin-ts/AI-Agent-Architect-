// Dry run for Step 5.8: the check on deploy morning, before and
// after the node map is added to the release.
import { diff, summary, Spec } from "./graphdiff.js";

const v1: Spec = { tag: "purchase_order@1",
  nodes: ["extract", "price", "approve", "issue_po", "notify"], edges: [] };
const v2: Spec = { tag: "purchase_order@2",
  nodes: ["extract", "price", "budget_check", "manager_approval", "issue_po", "notify"],
  edges: [] };
const waiting = { approve: 212, price: 6 };   // stranded_by_release + running
const maps: Record<string, string>[] = [{}, { approve: "budget_check" }];
for (const map of maps) {
  const r = diff(v1, v2, waiting, map);
  console.log(`map ${JSON.stringify(map)}`);
  console.log(`  removed ${JSON.stringify(r.removed)} added ${JSON.stringify(r.added)}`);
  console.log(`  stranded ${JSON.stringify(r.stranded)} bad ${JSON.stringify(r.badTargets)}`);
  console.log(`  ${summary(r)}`);
}
