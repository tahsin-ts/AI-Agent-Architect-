// Test helpers: invoices for the review screen (invented).
import { Inv } from "./review.js";
export const inv = (o: Partial<Inv> = {}): Inv => ({ id: "INV66061", vendor: "Dunmore Paper Mills",
  subtotal: "£3,821.10", tax: "£0.00", total: "£3,821.10", lines: ["£1,795.92", "£2,025.18"],
  reasons: [], ageH: 3, version: 1, ...o });
