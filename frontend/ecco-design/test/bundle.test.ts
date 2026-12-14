import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

// The consumers (the other cards) bundle this package with esbuild through relative imports. This proves it with the real esbuild,
// when one is installed beside the package (a directory junction to another card's node_modules is enough); without esbuild the
// tests are skipped and say so. Nothing is downloaded.
let esbuild: { build: (o: Record<string, unknown>) => Promise<{ outputFiles: Array<{ text: string }> }> } | null = null;
try {
  esbuild = (await import("esbuild")) as never;
} catch {
  esbuild = null;
}
const opts = esbuild ? {} : { skip: "esbuild is not installed beside this package" };
const SRC = path.join(fileURLToPath(new URL("..", import.meta.url)), "src").split(path.sep).join("/");

async function bundle(entry: string): Promise<string> {
  const dir = mkdtempSync(path.join(tmpdir(), "ecco-design-bundle-"));
  try {
    const file = path.join(dir, "entry.ts");
    writeFileSync(file, entry, "utf8");
    const r = await (esbuild as NonNullable<typeof esbuild>).build({ entryPoints: [file], bundle: true, write: false, format: "esm", target: ["es2021"], minify: false, treeShaking: true, logLevel: "silent" });
    return (r.outputFiles[0] as { text: string }).text;
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

test("a consumer that imports every module bundles to plain JavaScript that runs", opts, async () => {
  const code = await bundle(`
    export * from "${SRC}/index.ts";
    export { ECCO_TOKENS_CSS, ECCO_COMPONENTS_CSS, ECCO_SCENE_CSS } from "${SRC}/ecco-design.css.ts";
  `);
  const dir = mkdtempSync(path.join(tmpdir(), "ecco-design-run-"));
  try {
    const out = path.join(dir, "bundle.mjs");
    writeFileSync(out, code, "utf8");
    const m = (await import(pathToFileURL(out).href)) as Record<string, unknown>;
    assert.equal(typeof m.attention, "function");
    assert.equal((m.fmtPct as (n: number) => { text: string })(80).text, "80 %");
    assert.equal((m.productionWords as (s: string) => string)("lease ends 05:30"), "The charge ends 05:30");
    assert.match(m.sprite ? (m.sprite as (n: string[]) => string)(["sun"]) : "", /<symbol id="i-sun"/);
    assert.ok((m.ECCO_SCENE_CSS as string).includes(".ecco-shell"));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("a card that imports only the tokens and components does not carry the scene stylesheet (the strings tree-shake)", opts, async () => {
  const code = await bundle(`
    import { ECCO_TOKENS_CSS, ECCO_COMPONENTS_CSS } from "${SRC}/ecco-design.css.ts";
    export const css = ECCO_TOKENS_CSS + ECCO_COMPONENTS_CSS;
  `);
  assert.ok(code.includes("--ecco-s-1: 4px;"));
  assert.ok(code.includes(".ecco-dock {"));
  assert.ok(!code.includes(".ecco-shell"), "the scene stylesheet is not in the bundle");
});

test("a card that imports a few helpers by relative path does not carry the rest of the package", opts, async () => {
  const code = await bundle(`
    import { fmtKw } from "${SRC}/honest.ts";
    export const text = fmtKw(3000).text;
  `);
  assert.ok(code.includes("fmtKw"));
  assert.ok(!code.includes("--ecco-s-1"), "no stylesheet");
  assert.ok(!code.includes("healthWord") && !code.includes("PerfSession"), "no unrelated module");
});
