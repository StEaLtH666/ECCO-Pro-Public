// L1 (19 Dec 2026, L1-3): the docked gauge on the generic garden plate. Since the gauge moved below the title chip it lies over the lighter lawn, and the render rig measured
// the scale marks at 2.4 : 1 against 3 : 1 and the percent unit at 5.4 : 1 against 7 : 1. The glass disc behind the gauge now covers the marks too, and the unit takes the
// primary text colour. Pinned from the shell's own stylesheet (the rig judge itself is unchanged).
import { test } from "node:test";
import assert from "node:assert/strict";
import { SHELL_EXTRA_CSS } from "../src/shell-extras.css.ts";

function ruleBody(selector: string): string {
  const esc = selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const m = new RegExp(`(?:^|\\n)${esc} \\{([^}]*)\\}`).exec(SHELL_EXTRA_CSS);
  assert.ok(m, `the ${selector} rule exists`);
  return m![1]!;
}

test("the glass disc covers the whole gauge, scale marks included (inset 0, a round dark translucent plate)", () => {
  const body = ruleBody(".ecco-scene__gauge::before");
  assert.match(body, /inset:\s*0;/, "the disc spans the full gauge box, not just the figure");
  assert.doesNotMatch(body, /inset:\s*[1-9]\d*px/);
  assert.match(body, /border-radius:\s*50%/);
  assert.match(body, /background:\s*var\(--ecco-pin-fill\)/);
  assert.match(body, /z-index:\s*-1/, "behind the figure and the marks");
});

test("the disc keeps its opaque-friendly fallbacks under perf low and reduced transparency", () => {
  assert.match(SHELL_EXTRA_CSS, /\[data-ecco-perf="low"\] \.ecco-scene__gauge::before/);
  assert.match(SHELL_EXTRA_CSS, /prefers-reduced-transparency: reduce\)[\s\S]*?\.ecco-scene__gauge::before/);
});

test("the percent unit beside the docked gauge figure is in the primary text colour, not the muted one", () => {
  const body = ruleBody(".ecco-scene__gauge .ecco-gauge__value .ecco-unit");
  assert.match(body, /color:\s*var\(--ecco-text\);/);
});

test("the scale marks stay in the secondary text colour (the earlier K-round fix) and the generic gauge is the only one touched", () => {
  assert.match(SHELL_EXTRA_CSS, /\.ecco-gauge__tick \{\s*stroke: var\(--ecco-text-2\);/);
  assert.doesNotMatch(SHELL_EXTRA_CSS, /ecco-gauge__tick[^}]*(rgba|#[0-9a-f]{3,6})/i, "no hard-coded mark colour");
});
