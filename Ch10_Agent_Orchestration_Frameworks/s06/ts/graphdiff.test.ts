// 10 checks for diff(). tsc -p . && node dist/graphdiff.test.js
import { diff, summary, Spec } from "./graphdiff.js";

const V1: Spec = { tag: "purchase_order@1",
  nodes: ["extract", "price", "approve", "issue_po", "notify"],
  edges: [["extract", "price"], ["price", "approve"],
          ["approve", "issue_po"], ["issue_po", "notify"]] };
const V2: Spec = { tag: "purchase_order@2",
  nodes: ["extract", "price", "budget_check", "manager_approval",
          "issue_po", "notify"],
  edges: [["extract", "price"], ["price", "budget_check"],
          ["budget_check", "manager_approval"],
          ["manager_approval", "issue_po"], ["issue_po", "notify"]] };
const MAP = { approve: "budget_check" };
function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }

const tests: [string, () => void][] = [
  ["finds the removed node", () => {
    const r = diff(V1, V2, {}, MAP); check(r.removed.join() === "approve", r.removed.join()); }],
  ["finds the two added nodes", () => {
    const r = diff(V1, V2, {}, MAP); check(r.added.join() === "budget_check,manager_approval", r.added.join()); }],
  ["no map: 212 waiting at approve blocks", () => {
    const r = diff(V1, V2, { approve: 212 }, {});
    check(!r.ship && r.stranded[0].runs === 212, JSON.stringify(r)); }],
  ["with the map it ships", () => {
    const r = diff(V1, V2, { approve: 212, price: 6 }, MAP); check(r.ship, JSON.stringify(r)); }],
  ["waiting at a kept node is fine", () => {
    check(diff(V1, V2, { price: 6 }, {}).ship, "price"); }],
  ["map to a node that does not exist blocks", () => {
    const r = diff(V1, V2, { approve: 1 }, { approve: "approval" });
    check(!r.ship && r.badTargets[0] === "approve->approval", r.badTargets.join()); }],
  ["zero waiting runs at a removed node do not block", () => {
    check(diff(V1, V2, { approve: 0 }, {}).ship, "zero"); }],
  ["stranded sorted by runs", () => {
    const V3 = { ...V2, nodes: V2.nodes.filter(n => n !== "issue_po") };
    const r = diff(V1, V3, { approve: 3, issue_po: 6 }, {});
    check(r.stranded.map(s => s.node).join() === "issue_po,approve", JSON.stringify(r.stranded)); }],
  ["summary for a block names the runs", () => {
    check(summary(diff(V1, V2, { approve: 212 }, {})) === "block: 212 runs at approve", "s"); }],
  ["summary for a ship counts the mapping", () => {
    check(summary(diff(V1, V2, { approve: 212 }, MAP)) === "ship: 1 renamed node(s) mapped, 2 added", "s2"); }],
];
let passed = 0;
for (const [name, fn] of tests) {
  try { fn(); passed++; console.log(`ok   ${name}`); }
  catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${passed}/${tests.length} passed`);
if (passed !== tests.length) process.exitCode = 1;
