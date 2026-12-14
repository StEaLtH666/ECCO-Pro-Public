// The Production text lint of lane D's design package (`productionViolations`), with ONE allowance: its "advises-action" heuristic reads the
// words "raise the current" as advice to raise a current, but the specification's own copy says "ECCO will not raise the current until ..." and
// "not enough spare import room to raise the current safely" (UI_SPEC 3.3.4, 5.1.5): a statement of what ECCO will not do, never advice. A match
// that follows "not " or "to " is a statement and is dropped; an imperative ("Raise the current") still fails. See the handover (NEEDS COORDINATOR).
import { productionViolations } from "../../../ecco-design/src/wording.ts";
import type { Violation } from "../../../ecco-design/src/wording.ts";

export function violations(text: string): Violation[] {
  return productionViolations(text).filter((v) => {
    if (v.rule !== "advises-action") return true;
    const at = text.toLowerCase().indexOf(v.match.toLowerCase());
    if (at < 0) return true;
    return !/\b(?:not|to)\s+$/i.test(text.slice(Math.max(0, at - 8), at));
  });
}
