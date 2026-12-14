// The build: the one plugin cuts the Intelligence card's element registration out of the bundle and nothing else; the bundle registers exactly one
// element; the committed dist file equals a fresh build of the sources.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { INTELLIGENCE_FILTER, REGISTRATION_MARKER, options, withoutRegistration } from "../build.config.mjs";
import { cardDir, repoRoot } from "./support.ts";

const INTEL = path.join(repoRoot, "frontend", "ecco-intelligence-card", "ecco-intelligence-card.js");
const intelText = readFileSync(INTEL, "utf8");
const lf = (s: string): string => s.replace(/\r\n/g, "\n");

test("the plugin removes the registration block of the Intelligence card and nothing before it", () => {
  const text = lf(intelText);
  const cut = withoutRegistration(text);
  assert.ok(cut.length < text.length);
  assert.ok(text.startsWith(cut), "everything before the marker is kept byte for byte");
  assert.ok(cut.includes("export function deriveModel("));
  assert.ok(cut.includes("export class EccoIntelligenceCard"), "the class is kept (it is inert without the registration)");
  assert.ok(!cut.includes("customElements.define"));
  assert.ok(!cut.includes("window.customCards"));
  const tail = text.slice(cut.length);
  assert.ok(tail.startsWith(REGISTRATION_MARKER));
  assert.ok(tail.includes("customElements.define(TAG, EccoIntelligenceCard)"));
  assert.ok(!/\nexport /.test(tail), "the removed block exports nothing, so no importer can lose a name");
});

test("the plugin fails loudly when the marker is not there (the Intelligence card changed and the cut must be looked at again)", () => {
  assert.throws(() => withoutRegistration("export const x = 1;\n"), /registration marker/);
});

test("the plugin filter matches the Intelligence card on both path styles and nothing else", () => {
  assert.ok(INTELLIGENCE_FILTER.test("C:\\repo\\frontend\\ecco-intelligence-card\\ecco-intelligence-card.js"));
  assert.ok(INTELLIGENCE_FILTER.test("/repo/frontend/ecco-intelligence-card/ecco-intelligence-card.js"));
  assert.ok(!INTELLIGENCE_FILTER.test("/repo/frontend/ecco-mode-shell/ecco-mode-shell.js"));
  assert.ok(!INTELLIGENCE_FILTER.test("/repo/frontend/ecco-intelligence-card/test/helpers.mjs"));
});

async function freshBundle(): Promise<string | null> {
  let esbuild: typeof import("esbuild");
  try {
    esbuild = await import("esbuild");
  } catch {
    return null;
  }
  const r = await esbuild.build({ ...(options as object), absWorkingDir: cardDir, write: false, minify: true, sourcemap: false } as import("esbuild").BuildOptions);
  const out = r.outputFiles?.[0];
  assert.ok(out, "esbuild produced one output file");
  return (out as { text: string }).text;
}

test("the bundle registers exactly one element (this card's), one picker entry, no call API, and nothing of the Intelligence card's registration", async (t) => {
  const js = await freshBundle();
  if (js === null) return t.skip("esbuild is not installed beside this package (link a node_modules directory to run this check)");
  assert.equal((js.match(/customElements\.define\(/g) ?? []).length, 1);
  assert.ok(js.includes("ecco-strategy-card"));
  assert.equal((js.match(/customCards/g) ?? []).length >= 1, true);
  assert.ok(!js.includes("ECCO Intelligence Card"), "the Intelligence card's picker entry is not in this bundle");
  assert.ok(!js.includes('customElements.define("ecco-intelligence-card"'), "no define of the Intelligence tag");
  assert.ok(!/callService/.test(js), "no service call in the bundle");
  assert.ok(js.includes("sensor.ecco_intel_status"), "the contract's own ids are in the bundle (held by the imported Intelligence code)");
  assert.ok(js.length < 900_000, `bundle size ${js.length}`);
});

test("the committed dist bundle equals a fresh build of the sources (hashed over LF-normalised text)", async (t) => {
  const dist = path.join(cardDir, "dist", "ecco-strategy-card.js");
  assert.ok(existsSync(dist), "dist/ecco-strategy-card.js is missing: run node build.mjs");
  const fresh = await freshBundle();
  if (fresh === null) return t.skip("esbuild is not installed beside this package");
  const a = createHash("sha256").update(lf(readFileSync(dist, "utf8"))).digest("hex");
  const b = createHash("sha256").update(lf(fresh)).digest("hex");
  assert.equal(a, b, "dist is stale: run node build.mjs and commit the result");
});
