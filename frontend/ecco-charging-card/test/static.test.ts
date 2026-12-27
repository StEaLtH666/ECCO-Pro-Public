import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { build } from "esbuild";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { STRIP_CORE_MARKER, stripCoreSource, stripCorePlugin } from "../tools/strip-core-plugin.mjs";

const ROOT = resolve(import.meta.dirname, "..");
const REPO = resolve(ROOT, "..", "..");
const SRC = join(ROOT, "src");

function walk(dir: string, out: string[] = []): string[] {
  for (const n of readdirSync(dir)) {
    const p = join(dir, n);
    if (statSync(p).isDirectory()) walk(p, out);
    else if (/\.(ts|mjs|js)$/.test(n)) out.push(p);
  }
  return out;
}

const read = (p: string): string => readFileSync(p, "utf8");
const stripComments = (s: string): string => s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'`\\])\/\/.*$/gm, "$1");
const IMPORT_RE = /^(?:import|export)\s+(type\s+)?[^;]*?\bfrom\s+["'](\.{1,2}\/[^"']+)["']/gm;

function resolveImport(from: string, spec: string): string | null {
  const base = resolve(dirname(from), spec);
  for (const cand of [base, `${base}.ts`, `${base}.js`, join(base, "index.ts")]) if (existsSync(cand) && statSync(cand).isFile()) return cand;
  return null;
}

/** Every file the card's source reaches by relative import (type imports included), transitively. */
function importGraph(entry: string): Set<string> {
  const seen = new Set<string>();
  const stack = [entry];
  while (stack.length) {
    const f = stack.pop() as string;
    if (seen.has(f)) continue;
    seen.add(f);
    for (const m of read(f).matchAll(IMPORT_RE)) {
      const r = resolveImport(f, m[2] as string);
      if (r) stack.push(r);
    }
  }
  return seen;
}

const rel = (p: string): string => relative(REPO, p).replace(/\\/g, "/");
// UI3: the bundle's entry is entry.ts (the card plus the session kit's Free Power slot); the card module alone stays kit-free except for the panel stylesheet
const graph = (): string[] => [...importGraph(join(SRC, "entry.ts"))].map(rel).sort();

test("import graph: the Energy Actions pure modules named in 3.3.3 are imported, by relative path, and no other card's Lit class is", () => {
  const g = graph();
  for (const must of [
    "frontend/ecco-energy-actions-card/src/plan/gentleAuto.ts",
    "frontend/ecco-energy-actions-card/src/plan/planActions.ts",
    "frontend/ecco-energy-actions-card/src/plan/adapter.ts",
    "frontend/ecco-energy-actions-card/src/plan/controlsModel.ts",
    "frontend/ecco-energy-actions-card/src/plan/helpers.ts",
    "frontend/ecco-status-strip-card/ecco-status-strip-card.js",
    "frontend/ecco-design/src/honest.ts",
    "frontend/ecco-design/src/wording.ts",
    "frontend/ecco-design/src/fingerprint.ts",
    "frontend/ecco-design/src/theme.ts",
    "frontend/ecco-plan-core/src/index.ts",
  ]) assert.ok(g.includes(must), `missing from the import graph: ${must}`);
  // the Energy Actions card's own element, the 3D card, the flow card and the intelligence card are never imported
  for (const never of ["frontend/ecco-energy-actions-card/src/ecco-energy-actions-card.ts", "frontend/ecco-flow-3d-card/", "frontend/ecco-energy-flow-card/", "frontend/ecco-intelligence-card/"]) {
    assert.equal(g.some((x) => x.startsWith(never) || x === never), false, `must not import ${never}`);
  }
  // the card imports from its own tree and the packages named above, nothing under offline or another worktree
  for (const x of g) assert.match(x, /^frontend\/(ecco-charging-card|ecco-design|ecco-energy-actions-card|ecco-plan-core|ecco-status-strip-card|ecco-session-kit)\//, x);
});

test("import graph: the Free Power state modules arrive through the session kit (UI_SPEC 3.3.3; the phase-2 todo, now real)", () => {
  const g = graph();
  for (const must of ["freePowerState.ts", "schedule.ts", "interlock.ts"]) assert.ok(g.some((x) => x.endsWith(`ecco-energy-actions-card/src/${must}`)), must);
  for (const must of ["frontend/ecco-session-kit/src/controller.ts", "frontend/ecco-session-kit/src/view/freePowerPanel.ts", "frontend/ecco-session-kit/src/calls.ts"]) assert.ok(g.includes(must), must);
  // the card module alone reaches no kit controller: only the entry plugs the slot in (the card's own tests run without one)
  const cardOnly = [...importGraph(join(SRC, "ecco-charging-card.ts"))].map(rel);
  assert.equal(cardOnly.includes("frontend/ecco-charging-card/src/freePowerKit.ts"), false);
  assert.equal(cardOnly.includes("frontend/ecco-charging-card/src/entry.ts"), false);
  assert.match(read(join(SRC, "entry.ts")), /EccoChargingCard\.defaultSlot = \(\) => new FreePowerKitSlot\(\)/);
});

test("the card does not define the logic it imports: no classifyFreePower, gentleTargetCall or startOverrideCall of its own", () => {
  for (const f of walk(SRC)) {
    const code = stripComments(read(f));
    assert.doesNotMatch(code, /\b(?:function|const|let|var)\s+(classifyFreePower|gentleTargetCall|gentleFinishCall|gentleModeCall|gentleCurrentCall|startOverrideCall|cancelOverrideCall|isGentleServiceCall|isPlanServiceCall|deriveStatus)\b/, rel(f));
  }
});

test("exactly one service call is made in the card, inside send(), after the allow-list", () => {
  const hits: string[] = [];
  for (const f of walk(SRC)) {
    const code = stripComments(read(f));
    for (const m of code.matchAll(/\bcallService\b/g)) hits.push(`${rel(f)}:${m.index}`);
  }
  const files = new Set(hits.map((h) => h.split(":")[0]));
  assert.deepEqual([...files], ["frontend/ecco-charging-card/src/ecco-charging-card.ts"]);
  const card = stripComments(read(join(SRC, "ecco-charging-card.ts")));
  // the call and the type that declares it
  assert.equal((card.match(/\.callService\(/g) ?? []).length, 1);
  const sendBody = /send\(call: unknown\): boolean \{[\s\S]*?\n  \}/.exec(card)?.[0] ?? "";
  assert.match(sendBody, /isAllowedCall\(call/);
  assert.match(sendBody, /callService\(c\.domain, c\.service, c\.data/);
  assert.ok(sendBody.indexOf("isAllowedCall") < sendBody.indexOf("callService("), "the allow-list comes first");
});

test("no button press, no switch, no websocket, no fetch, no storage, no innerHTML, no eval in the card", () => {
  for (const f of walk(SRC)) {
    const code = stripComments(read(f));
    assert.doesNotMatch(code, /["']press["']|button\.press|["']turn_on["']\s*,\s*["']switch|\bfetch\(|XMLHttpRequest|WebSocket|sendMessagePromise|localStorage|sessionStorage|innerHTML|\beval\(|new Function\(/, rel(f));
  }
});

test("tokens only: no raw colour, no Home Assistant text or surface variable, no real site slug, no address", () => {
  for (const f of walk(SRC)) {
    const code = stripComments(read(f));
    assert.doesNotMatch(code, /#[0-9a-fA-F]{3,8}\b/, `${rel(f)}: raw hex colour`);
    assert.doesNotMatch(code, /\brgba?\(/, `${rel(f)}: raw colour function`);
    assert.doesNotMatch(code, /--(?:primary-text-color|secondary-text-color|card-background-color|primary-background-color|ha-card-background|paper-)/, `${rel(f)}: a Home Assistant variable`);
    assert.doesNotMatch(code, /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/, `${rel(f)}: an address`);
  }
});

test("every relative VALUE import has an explicit extension (Node type stripping needs it); type imports may omit it", () => {
  for (const f of walk(SRC)) {
    const code = read(f);
    for (const m of code.matchAll(IMPORT_RE)) {
      if (m[1]) continue; // import type
      assert.match(m[2] as string, /\.(ts|js|mjs)$/, `${rel(f)}: ${m[2]}`);
    }
  }
});

test("plain ASCII everywhere in the package (sources, tests, tools, README, examples)", () => {
  const files = [...walk(ROOT).filter((p) => !p.includes("node_modules") && !p.includes(`${"/"}dist${"/"}`) && !p.includes("\\dist\\"))];
  for (const n of ["README.md", "package.json", "hacs.json", "tsconfig.json", "build.mjs"]) if (existsSync(join(ROOT, n))) files.push(join(ROOT, n));
  const exDir = join(ROOT, "examples");
  if (existsSync(exDir)) for (const n of readdirSync(exDir)) files.push(join(exDir, n));
  for (const f of files) assert.doesNotMatch(read(f), /[^\x00-\x7f]/, rel(f));
});

test("the strip-core plugin cuts the strip file before its custom element and fails loudly without the banner", () => {
  const stripFile = join(REPO, "frontend", "ecco-status-strip-card", "ecco-status-strip-card.js");
  const src = read(stripFile);
  assert.match(src, STRIP_CORE_MARKER);
  const core = stripCoreSource(src);
  assert.match(core, /export function deriveStatus\(/);
  assert.match(core, /export const BLOCKER_TEXT/);
  assert.doesNotMatch(core, /class EccoStatusStripCard|customElements|pressF4|HTMLElement/);
  assert.throws(() => stripCoreSource("export const x = 1;\n"), /section 5 banner/);
});

test("the built bundle carries the strip's pure core and NOT its custom element, and defines only its own tag", async () => {
  const dir = mkdtempSync(join(tmpdir(), "ecco-charging-bundle-"));
  const outfile = join(dir, "card.js");
  await build({ entryPoints: [join(SRC, "entry.ts")], outfile, bundle: true, format: "esm", target: ["es2021"], minify: false, logLevel: "silent", plugins: [stripCorePlugin()], alias: { lit: join(ROOT, "node_modules", "lit") } });
  const out = read(outfile);
  assert.match(out, /function deriveStatus\(/);
  assert.doesNotMatch(out, /EccoStatusStripCard|pressF4|F4_PENDING_MS\s*=\s*15000;\s*\n\s*export/);
  assert.doesNotMatch(out, /EccoEnergyActionsCard|["']ecco-energy-actions-card["']/);
  const defines = [...out.matchAll(/customElements\.define\(\s*([^,)]+)/g)].map((m) => m[1] as string);
  assert.equal(defines.length, 1, "one element is registered");
  assert.match(out, new RegExp(`(?:var|let|const)\\s+${defines[0]}\\s*=\\s*"ecco-charging-card"`), "and it is the Charging card's own tag");
  assert.ok(out.length < 600_000, `bundle size ${out.length}`);
  assert.doesNotMatch(out, /[^\x00-\x7f]/);
});

// FE2-3: the committed bundle must be the build of the current sources. The test above only builds in memory, so a changed word in copy.ts (or any source) whose rebuild was forgotten left every
// test green while the old words shipped. The bundle is rebuilt in memory with the options of build.mjs (the one-off production build) and compared by sha256 over LF-normalised text (the clone may
// check files out with CRLF on Windows; esbuild writes LF), like frontend/ecco-scene-shell/test/build.test.ts.
test("dist/ecco-charging-card.js is the build of the current sources (sha256 over LF), so a changed word cannot ship without its rebuild", async () => {
  const dist = join(ROOT, "dist", "ecco-charging-card.js");
  assert.ok(existsSync(dist), "run `npm run build` in frontend/ecco-charging-card and commit dist/");
  // the options below are the production options of build.mjs: if build.mjs changes one of them, this copy must follow, so its lines are pinned
  const script = read(join(ROOT, "build.mjs"));
  for (const line of [
    'entryPoints: ["src/entry.ts"]',
    'outfile: "dist/ecco-charging-card.js"',
    "bundle: true",
    'format: "esm"',
    'target: ["es2021"]',
    "minify: !watch",
    "sourcemap: watch ? \"inline\" : false",
    'legalComments: "eof"',
    "plugins: [stripCorePlugin()]",
    'alias: { lit: path.join(here, "node_modules", "lit") }',
  ]) assert.ok(script.includes(line), `build.mjs no longer has the option "${line}": update the options of this test to match`);
  const sha = (s: string): string => createHash("sha256").update(s.replace(/\r\n/g, "\n")).digest("hex");
  const r = await build({
    absWorkingDir: ROOT,
    entryPoints: ["src/entry.ts"],
    outfile: "dist/ecco-charging-card.js",
    bundle: true,
    format: "esm",
    target: ["es2021"],
    minify: true,
    sourcemap: false,
    legalComments: "eof",
    plugins: [stripCorePlugin()],
    alias: { lit: join(ROOT, "node_modules", "lit") },
    write: false,
    logLevel: "silent",
  });
  assert.equal(r.outputFiles.length, 1, "one bundle file and nothing else is built");
  const fresh = (r.outputFiles[0] as { text: string }).text;
  assert.equal(sha(readFileSync(dist, "utf8")), sha(fresh), "the committed dist/ecco-charging-card.js is not the build of the current sources: run `npm run build` in frontend/ecco-charging-card and commit dist/");
});
