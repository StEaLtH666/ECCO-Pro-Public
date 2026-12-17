// UIFIX (round 3, mobile scrolling): on a phone the four navigation tiles are a 2 x 2 grid of compact tiles instead of four full-width rows. The tile stays a real link of 44 px or more,
// keeps its icon, its title and its live line in full (the line wraps; nothing is cut), and the wide layouts are untouched. Fails on the release candidate (the shell had no such rule).
import { test } from "node:test";
import assert from "node:assert/strict";
import { ECCO_COMPONENTS_CSS } from "../src/design-copy/design-css.ts";
import { SHELL_EXTRA_CSS } from "../src/shell-extras.css.ts";

const block = (css: string, head: string): string => {
  const i = css.indexOf(head);
  assert.ok(i >= 0, `${head} is present`);
  let depth = 0;
  for (let j = css.indexOf("{", i); j < css.length; j++) {
    if (css[j] === "{") depth++;
    else if (css[j] === "}" && --depth === 0) return css.slice(css.indexOf("{", i) + 1, j);
  }
  throw new Error("unbalanced");
};

test("a phone gets the 2 x 2 compact navigation tiles; the tile keeps a 44 px target and its text", () => {
  const phone = block(SHELL_EXTRA_CSS, "@container (max-width: 479px)");
  assert.match(phone, /\.ecco-nav-tiles \{\s*grid-template-columns: repeat\(2, minmax\(0, 1fr\)\);/);
  assert.match(phone, /\.ecco-nav-tile \{[^}]*min-height: var\(--ecco-tap\);/, "a 44 px target");
  assert.match(phone, /\.ecco-nav-tile > \.ecco-icon:last-child \{\s*display: none;/, "only the chevron goes");
  assert.doesNotMatch(phone, /__line|__title|overflow: hidden|text-overflow|-webkit-line-clamp|display: none;[^}]*__/, "the title and the live line are never cut");
  assert.doesNotMatch(phone, /font-size/, "no text is made smaller");
});

test("the design's own tile rules are untouched: one column below 480 px before this rule, two from 480 px, four from 880 px", () => {
  assert.ok(ECCO_COMPONENTS_CSS.includes("@container (min-width: 480px) {\n  .ecco-nav-tiles {\n    grid-template-columns: repeat(2, minmax(0, 1fr));"));
  assert.ok(ECCO_COMPONENTS_CSS.includes("@container (min-width: 880px) {\n  .ecco-nav-tiles {\n    grid-template-columns: repeat(4, minmax(0, 1fr));"));
  assert.ok(!SHELL_EXTRA_CSS.includes("min-width: 480px"), "the shell adds a phone rule only");
});
