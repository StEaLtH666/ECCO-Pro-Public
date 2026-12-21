// K1 (19 Dec 2026, F8): the calm-state "Site idle" tag sits in the flow UNDER the picture. It used to float over the scene (top right, 92 px down), where it lay on the solar array at tablet widths
// and on the house at phone width. The rule is pinned from the card's own stylesheet.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const src = readFileSync(new URL("../src/ecco-flow-3d-card.ts", import.meta.url), "utf8");

test("the idle banner is a static block under the scene, never an absolutely placed overlay", () => {
  const m = src.match(/\.idle-banner\s*\{([^}]*)\}/);
  assert.ok(m, "the .idle-banner rule exists");
  const body = m![1]!;
  assert.match(body, /position:\s*static/);
  assert.doesNotMatch(body, /top:\s*\d+px/);
  assert.doesNotMatch(body, /right:\s*\d+px/);
  assert.doesNotMatch(body, /max-width:\s*\d+%/);
});

test("the banner is still rendered, once per layout, only while the site is idle, with its words unchanged", () => {
  const uses = src.match(/class="banner idle-banner">Site idle: no power is flowing above \$\{5\} W\./g) ?? [];
  assert.equal(uses.length, 2);
});
