import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { ECCO_COMPONENTS_CSS, ECCO_DESIGN_SOURCE_SHA256, ECCO_SCENE_CSS, ECCO_TOKENS_CSS } from "../src/ecco-design.css.ts";
import { lf, toRuntimeCss } from "../tools/sync_design.mjs";

const SRC = new URL("../src/", import.meta.url);
const read = (name: string): string => lf(readFileSync(new URL(name, SRC), "utf8"));
const sha = (s: string): string => createHash("sha256").update(s, "utf8").digest("hex");

// The three stylesheets are copies of the specification's tokens.css, components.css and scene.css (UI_SPEC 3.0 item 2). The pins are
// the sha256 of the LF-normalised text as copied on 14 Dec 2026. "As delivered" is the same text with CRLF line ends, as the
// specification folder holds it; the repository stores LF. Later edits go through the specification: change the copy AND these pins.
const PIN_LF = {
  "tokens.css": "5679b3d1c92d39c1151d2b020470efc4f8f7d2afb651a5ea91029620b33fbc13",
  "components.css": "40074b40e9f2f09e1c4619abf0476d764f8bc79d14918169e7f674a2da36923f",
  "scene.css": "c500849a008ffdfc4f346181c33e4c3b804e3ca3e175f2b2505b221e60ee3f93",
} as const;
const PIN_AS_DELIVERED_CRLF = {
  "tokens.css": "3afc247a68702b0fa648c6150481a3312b0d5cc90b0ce27092f45902c6aa1901",
  "components.css": "bc40098147543b432bb9df8790651f7b9aa19859f2334551bc142040cfcca59a",
  "scene.css": "b3c49d41d3a02c49e3621f60c64cab7bbb3853f59bffaefa9edc685d7f08479c",
} as const;

test("the three stylesheets are the specification copies (LF-normalised sha256 pins, and the CRLF form equals the delivered bytes)", () => {
  for (const name of Object.keys(PIN_LF) as Array<keyof typeof PIN_LF>) {
    const text = read(name);
    assert.equal(sha(text), PIN_LF[name], `${name} changed: edit the specification, copy it and update the pin together`);
    assert.equal(sha(text.replace(/\n/g, "\r\n")), PIN_AS_DELIVERED_CRLF[name], `${name} is not the delivered file after CRLF expansion`);
  }
});

test("the generated module carries the hashes of the sources and the runtime form of each stylesheet", () => {
  assert.deepEqual({ ...ECCO_DESIGN_SOURCE_SHA256 }, { tokens: PIN_LF["tokens.css"], components: PIN_LF["components.css"], scene: PIN_LF["scene.css"] });
  assert.equal(ECCO_TOKENS_CSS, toRuntimeCss(read("tokens.css")));
  assert.equal(ECCO_COMPONENTS_CSS, toRuntimeCss(read("components.css")));
  assert.equal(ECCO_SCENE_CSS, toRuntimeCss(read("scene.css")));
});

test("the runtime strings are plain ASCII, free of comments and of anything String.raw or a template literal would treat specially", () => {
  for (const [name, css] of Object.entries({ tokens: ECCO_TOKENS_CSS, components: ECCO_COMPONENTS_CSS, scene: ECCO_SCENE_CSS })) {
    assert.match(css, /^[\x20-\x7e\n]*$/, `${name}: plain ASCII`);
    assert.ok(!css.includes("/*") && !css.includes("*/"), `${name}: no comment left`);
    assert.ok(!/[`\\]|\$\{/.test(css), `${name}: no backtick, backslash or dollar-brace`);
    assert.ok(css.endsWith("}\n"), `${name}: ends with a closed rule and one newline`);
    assert.ok(!css.includes("\n\n"), `${name}: no blank line`);
    assert.ok(css.length < read(`${name}.css`).length, `${name}: smaller than the commented original`);
  }
});

test("braces balance in each runtime string", () => {
  for (const css of [ECCO_TOKENS_CSS, ECCO_COMPONENTS_CSS, ECCO_SCENE_CSS]) {
    let depth = 0;
    for (const ch of css) {
      if (ch === "{") depth += 1;
      if (ch === "}") depth -= 1;
      assert.ok(depth >= 0, "never closes early");
    }
    assert.equal(depth, 0);
  }
});

test("the attributes applyTheme and the shell set are real hooks in the stylesheets", () => {
  const all = ECCO_TOKENS_CSS + ECCO_COMPONENTS_CSS + ECCO_SCENE_CSS;
  for (const hook of ['[data-ecco-theme="dark"]', '[data-ecco-theme="light"]', '[data-surface="scene"]', '[data-ecco-motion="off"]', '[data-ecco-perf="low"]', '[data-ecco-density="wall"]', "[data-stopped]", '[data-state="estimate"]']) {
    assert.ok(all.includes(hook), `hook ${hook}`);
  }
});

test("every var(--ecco-*) read is defined, set inline by a card, or read only with a fallback (the Python check says the same)", () => {
  const all = ECCO_TOKENS_CSS + ECCO_COMPONENTS_CSS + ECCO_SCENE_CSS;
  const defined = new Set([...all.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
  const inline = new Set(["--ecco-p", "--ecco-pred", "--ecco-v", "--ecco-from", "--ecco-to", "--ecco-now", "--ecco-share", "--ecco-fill", "--ecco-mark", "--ecco-gauge-size", "--ecco-ring-size", "--ecco-ring-w", "--ecco-flow-dur", "--ecco-dash-on", "--ecco-phase", "--ecco-plate-url", "--ecco-badge", "--ecco-n", "--ecco-theme-font", "--ecco-theme-accent", "--ecco-theme-radius-card", "--ecco-at", "--ecco-flow-h", "--ecco-gap", "--ecco-min"]);
  const missing = [...new Set([...all.matchAll(/var\(\s*(--ecco-[a-z0-9-]+)/g)].map((m) => m[1] as string))].filter((n) => !defined.has(n) && !inline.has(n));
  assert.deepEqual(missing, []);
});
