// Dry run, as printed in the book. tsc -p . && node dist/demo.js
import { minor, problems, Store } from "./review.js";
import { inv } from "./fake.js";
for (const s of ["£3,821.10", "(£1,234.56)", "-1.234,56 €", "£12.5", "n/a"]) console.log(`minor(${JSON.stringify(s)}) = ${minor(s)}`);
console.log("problems(c/f misread) =", JSON.stringify(problems(inv({ subtotal: "£2,025.18", total: "£2,025.18" }))));
const st = new Store(); st.put(inv({ subtotal: "£2,025.18", total: "£2,025.18" }));
console.log("Ana saves fix, seen v1 ->", JSON.stringify(st.save("INV66061", { subtotal: "£3,821.10", total: "£3,821.10" }, 1)));
console.log("Ben saves his edit, seen v1 ->", JSON.stringify(st.save("INV66061", { total: "£2,025.18" }, 1)));
console.log("Ben reloads, edits a wrong total, seen v2 ->", JSON.stringify(st.save("INV66061", { total: "£3,812.10" }, 2)));
