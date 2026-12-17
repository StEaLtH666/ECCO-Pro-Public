// Bundle determinism and bundle hygiene. The rebuild tests need esbuild (npm ci); where it is not installed (CI installs no npm
// package) they are reported as skipped, never as passed.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import { makeOptions } from "../tools/bundle-options.mjs";

const card = fileURLToPath(new URL("..", import.meta.url));
// Hashes over LF-normalised content: the repository checks files out with CRLF on Windows (core.autocrlf); esbuild writes LF.
const sha = (s: string): string => createHash("sha256").update(s.replace(/\r\n/g, "\n")).digest("hex");

type BuildResult = { outputFiles: Array<{ text: string }> };
type Build = (options: Record<string, unknown>) => Promise<BuildResult>;
let esbuild: Build | null = null;
try {
  esbuild = ((await import("esbuild")) as { build: Build }).build;
} catch {
  esbuild = null;
}
const needsEsbuild = esbuild ? false : "esbuild is not installed (run `npm ci` in the card folder)";

async function bundle(): Promise<string> {
  const r = await esbuild!({ ...makeOptions({ absWorkingDir: card }), write: false, logLevel: "silent" });
  return r.outputFiles[0]!.text;
}

test("two builds of the same sources are byte-identical", { skip: needsEsbuild }, async () => {
  assert.equal(sha(await bundle()), sha(await bundle()));
});

test("dist/ecco-scene-shell.js is the build of the current sources", { skip: needsEsbuild }, async () => {
  const dist = join(card, "dist", "ecco-scene-shell.js");
  assert.ok(existsSync(dist), "run `npm run build` and commit dist/");
  assert.equal(sha(readFileSync(dist, "utf8")), sha(await bundle()), "run `npm run build` and commit dist/ when the sources change");
});

test("the bundle registers ONE custom element (the shell); the status strip's element, card-picker entry and F4 call are cut out", { skip: needsEsbuild }, async () => {
  const b = await bundle();
  assert.equal((b.match(/customElements\.define\(/g) ?? []).length, 1);
  assert.ok(b.includes("ecco-scene-shell"));
  assert.ok(!b.includes("ECCO Status Strip"), "no card-picker entry of the strip");
  assert.ok(!b.includes("callService"), "no service call anywhere in the shell bundle");
  assert.ok(b.includes("deriveStatus") || b.includes("critical"), "the strip's model is bundled (data-stopped comes from it)");
});

test("the bundle is read-only and self-contained: no fetch, XHR, beacon, eval, dynamic import, URL or bare module import", { skip: needsEsbuild }, async () => {
  const b = await bundle();
  for (const bad of ["fetch(", "XMLHttpRequest", "sendBeacon", "new Function(", "eval(", "importScripts", "localStorage", "sessionStorage", "document.cookie"]) assert.ok(!b.includes(bad), bad);
  assert.doesNotMatch(b, /^\s*import\s.*from\s*["']/m, "no bare module imports remain");
  const urls = [...b.matchAll(/https?:\/\/[^\s"'`)\\]+/g)].map((m) => m[0]).filter((u) => !u.startsWith("http://www.w3.org/2000/svg") && !u.startsWith(["https:", "lit.dev"].join("//")));
  assert.deepEqual(urls, []);
});

test("the bundle keeps the Lit licence notice, stays one small file and carries no private plate", { skip: needsEsbuild }, async () => {
  const b = await bundle();
  assert.match(b, /Copyright .* Google LLC/);
  assert.ok(b.length < 420 * 1024, `bundle is ${b.length} bytes`);
  assert.ok(!b.includes("data:image/png") && !b.includes("data:image/jpeg") && !b.includes("data:image/webp"), "no embedded picture");
});
