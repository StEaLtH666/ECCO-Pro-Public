// UI3: the TOU settings card lays out by its own width (UI_SPEC 3.0 item 7, layout brief R4), not by the window's: a 760 px column on a 390 px phone
// gets the wide table layout. The stylesheet uses container queries on the host and no viewport media query.
import { test } from "node:test";
import assert from "node:assert/strict";
import { MOBILE_BREAKPOINT_PX, STYLES } from "../src/styles.ts";

test("the breakpoint is 700 px and both layouts are container queries on the host", () => {
  assert.equal(MOBILE_BREAKPOINT_PX, 700);
  assert.match(STYLES, /:host\{display:block;container-type:inline-size;/);
  assert.ok(STYLES.includes("@container (min-width:700px)"));
  assert.ok(STYLES.includes("@container (max-width:699px)"));
});

test("no viewport media query is left in the stylesheet", () => {
  assert.doesNotMatch(STYLES, /@media\s*\((?:min|max)-width/);
});

test("the wide layout still carries the seven-column slot grid and the narrow one the compact padding", () => {
  const wide = /@container \(min-width:700px\)\{([\s\S]*?)\n\}/.exec(STYLES)?.[1] ?? "";
  const narrow = /@container \(max-width:699px\)\{([\s\S]*?)\n\}/.exec(STYLES)?.[1] ?? "";
  assert.match(wide, /\.slot\{grid-template-columns:3\.2em 7\.5em/);
  assert.match(narrow, /\.card\{padding:12px\}/);
  assert.match(narrow, /\.slot\.hdrrow\{display:none\}/);
});

test("UI3 (render-rig finding): no text is under 12 px at Home Assistant's 14 px root size, and a disabled pencil is dashed, not faded below legibility", () => {
  for (const m of STYLES.matchAll(/font-size:(\d*\.?\d+)rem/g)) assert.ok(Number(m[1]) * 14 >= 12, `font-size ${m[0]} is ${Number(m[1]) * 14} px at a 14 px root`);
  assert.match(STYLES, /\.pen\[disabled\]\{color:var\(--tou-muted\);cursor:not-allowed;border-style:dashed\}/);
});

test("UI3 (render-rig finding): every focusable control shows a 3 px ring when focused from the keyboard", () => {
  assert.match(STYLES, /\n:focus-visible\{outline:3px solid var\(--primary-color,#2f9bff\);outline-offset:2px\}\n/);
});
