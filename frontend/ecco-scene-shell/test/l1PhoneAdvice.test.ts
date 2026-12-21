// L1 (19 Dec 2026, L1-4): on a phone the forecast words live in the advice bar (K1), which made the Intelligence page 4 px taller than its 3300 px phone budget. The bar is now
// snugger in the shell's phone layout (spacing only: padding 8 / 12, a 1.3 line); no word is removed. Pinned from the shell's own stylesheet; the rig budget itself is unchanged.
import { test } from "node:test";
import assert from "node:assert/strict";
import { SHELL_EXTRA_CSS } from "../src/shell-extras.css.ts";

/** The text of the phone container block (the one that also carries the navigation tiles). */
function phoneBlock(): string {
  const start = SHELL_EXTRA_CSS.indexOf("@container (max-width: 479px) {");
  assert.ok(start >= 0, "the phone container block exists");
  let depth = 0;
  for (let i = SHELL_EXTRA_CSS.indexOf("{", start); i < SHELL_EXTRA_CSS.length; i++) {
    const ch = SHELL_EXTRA_CSS[i];
    if (ch === "{") depth++;
    if (ch === "}") {
      depth--;
      if (depth === 0) return SHELL_EXTRA_CSS.slice(start, i + 1);
    }
  }
  throw new Error("unbalanced phone block");
}

test("the phone advice bar is snugger: 8 px above and below, 12 px at the sides, a 1.3 line", () => {
  const block = phoneBlock();
  const bar = /\.ecco-shell__docks > \.ecco-advice-bar \{([^}]*)\}/.exec(block);
  assert.ok(bar, "the phone rule for the advice bar exists");
  assert.match(bar![1]!, /padding:\s*8px 12px;/);
  assert.match(bar![1]!, /gap:\s*var\(--ecco-s-2\);/);
  const p = /\.ecco-shell__docks > \.ecco-advice-bar p \{([^}]*)\}/.exec(block);
  assert.ok(p, "the phone rule for the advice text exists");
  assert.match(p![1]!, /line-height:\s*1\.3;/);
});

test("the trim is spacing only: the advice text is never clipped, hidden or truncated on a phone", () => {
  const block = phoneBlock();
  const rules = [...block.matchAll(/\.ecco-advice-bar[^{]*\{([^}]*)\}/g)].map((m) => m[1]!);
  assert.ok(rules.length >= 2);
  for (const r of rules) assert.doesNotMatch(r, /display:\s*none|overflow:\s*hidden|text-overflow|-webkit-line-clamp|max-height|(?<![-\w])height:\s*\d/);
});

test("the wide layout keeps the design's own advice bar (the trim exists only inside the phone container query)", () => {
  const outside = SHELL_EXTRA_CSS.replace(phoneBlock(), "");
  assert.doesNotMatch(outside, /\.ecco-advice-bar[^{]*\{[^}]*padding/);
});
