// The three stylesheets are TEMPORARY byte-identical copies of the specification's (src/design-copy/README_TEMPORARY.md).
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { ECCO_COMPONENTS_CSS, ECCO_SCENE_CSS, ECCO_TOKENS_CSS } from "../src/design-copy/design-css.ts";

const dir = fileURLToPath(new URL("../src/design-copy/", import.meta.url));
const lf = (s: string): string => s.replace(/\r\n/g, "\n");
const read = (f: string): string => lf(readFileSync(dir + f, "utf8"));
const manifest = JSON.parse(readFileSync(dir + "MANIFEST.json", "utf8")) as { files: Record<string, { sha256: string; bytes: number }> };
const GENERATED: Record<string, string> = { "tokens.css": ECCO_TOKENS_CSS, "components.css": ECCO_COMPONENTS_CSS, "scene.css": ECCO_SCENE_CSS };

test("each stylesheet copy matches the manifest (sha256 over LF-normalised content)", () => {
  for (const f of ["tokens.css", "components.css", "scene.css"]) {
    const text = read(f);
    assert.equal(createHash("sha256").update(text).digest("hex"), manifest.files[f]!.sha256, f);
    assert.equal(Buffer.byteLength(text), manifest.files[f]!.bytes, f);
  }
});

test("the generated module equals the stylesheet copies (run `npm run sync-design` after a change)", () => {
  for (const [f, css] of Object.entries(GENERATED)) assert.equal(css, read(f), f);
});

test("the stylesheets are plain ASCII with balanced braces", () => {
  for (const [f, css] of Object.entries(GENERATED)) {
    assert.ok(!/[^\x00-\x7f]/.test(css), `${f} is not ASCII`);
    const stripped = css.replace(/\/\*[\s\S]*?\*\//g, "");
    assert.equal((stripped.match(/\{/g) ?? []).length, (stripped.match(/\}/g) ?? []).length, `${f} braces`);
  }
});

test("every var(--ecco-*) the shell stylesheets read is defined somewhere in the three files (the spec's check_css rule)", () => {
  const all = Object.values(GENERATED).join("\n").replace(/\/\*[\s\S]*?\*\//g, "");
  const defined = new Set([...all.matchAll(/(--ecco-[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
  // custom properties the cards set inline or per component (documented in the stylesheets)
  // the spec's own check_css.py INLINE set (set per card or per modifier class, documented in the stylesheets), plus the shell's two inline ones
  const inline = new Set(["--ecco-p", "--ecco-pred", "--ecco-v", "--ecco-from", "--ecco-to", "--ecco-now", "--ecco-share", "--ecco-fill", "--ecco-mark", "--ecco-gauge-size", "--ecco-ring-size", "--ecco-ring-w", "--ecco-flow-dur", "--ecco-dash-on", "--ecco-phase", "--ecco-plate-url", "--ecco-badge", "--ecco-n", "--ecco-theme-font", "--ecco-theme-accent", "--ecco-theme-radius-card", "--ecco-gap", "--ecco-min", "--ecco-at", "--ecco-crossfade"]);
  const missing = new Set<string>();
  // a read with a fallback (var(--x, 26px)) is an optional hook, not a missing definition
  for (const m of all.matchAll(/var\((--ecco-[a-z0-9-]+)\s*([,)])/g)) if (m[2] === ")" && !defined.has(m[1]!) && !inline.has(m[1]!)) missing.add(m[1]!);
  assert.deepEqual([...missing], []);
});
