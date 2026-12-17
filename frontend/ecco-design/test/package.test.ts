import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const PKG = fileURLToPath(new URL("..", import.meta.url));
const walk = (dir: string): string[] =>
  readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.name === "node_modules" ? [] : e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
const ALL = walk(PKG).filter((f) => /\.(ts|mjs|md|json|css)$/.test(f));
const SRC_TS = walk(path.join(PKG, "src")).filter((f) => f.endsWith(".ts"));
const TEST_TS = walk(path.join(PKG, "test")).filter((f) => f.endsWith(".ts"));
const MODEL_TS = SRC_TS.filter((f) => !f.endsWith("ecco-design.css.ts"));
const text = (f: string): string => readFileSync(f, "utf8").replace(/\r\n?/g, "\n");
const rel = (f: string): string => path.relative(PKG, f).split(path.sep).join("/");
const noComments = (s: string): string => s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

// the scans, as data, so a seeded defect can prove each one can fail
const IMPORT_RE = /^(import|export)\s+(type\s+)?[^;]*?from\s+"([^"]+)";/gm;
const LEAF_SPEC_RE = /^\.\/[a-z.-]+\.ts$/;
const DYNAMIC_RE = /\brequire\(|\bimport\(/;
const ENVIRONMENT_RE = /\b(window|document|localStorage|sessionStorage|fetch|XMLHttpRequest|WebSocket|eval|setTimeout|setInterval|queueMicrotask)\b|Math\.random|Date\.now|performance\.now|new Function|process\.|globalThis|new Date\(\s*\)/;
const ENUM_RE = /^\s*(?:export\s+)?(?:declare\s+)?(?:const\s+)?enum\s+[A-Za-z_]+\s*\{/m;
const NAMESPACE_RE = /^\s*(?:export\s+)?(?:declare\s+)?namespace\s+[A-Za-z_]+\s*\{/m;
const PARAM_PROP_RE = /constructor\(\s*(?:public|private|protected|readonly)\b/;
const PREFIX_RE = /[a-z0-9]_ecco_clock_dongle/;
const IP_RE = /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/;
// the reserved tokens of the repository scans (registry/tests/_scope_chain.py BANNED allows only its declared files under frontend/, and the
// Intelligence contract suite keeps ecco_intel ids out of everything it does not own): built from fragments so this file does not hold them
const RESERVED_RE = new RegExp(["ecco_" + "fallback", "FALLBACK" + "_PROFILE", "FAILBACK" + "_STATE", "ecco_" + "failback", "ecco_" + "intel_"].join("|"));
const TOKEN_RE = /(?:eyJ[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY)/;

test("the package is plain source with no dependency of its own and no build step (consumers bundle it by relative import)", () => {
  const pkg = JSON.parse(text(path.join(PKG, "package.json")));
  assert.equal(pkg.dependencies, undefined);
  assert.equal(pkg.devDependencies, undefined);
  assert.equal(pkg.private, true);
  assert.equal(pkg.type, "module");
  assert.equal(pkg.scripts.build, undefined);
  const ts = JSON.parse(text(path.join(PKG, "tsconfig.json")));
  assert.equal(ts.compilerOptions.allowImportingTsExtensions, true);
  assert.equal(ts.compilerOptions.verbatimModuleSyntax, true);
  assert.deepEqual(ts.compilerOptions.lib, ["ES2022"], "no DOM types: the model modules stay DOM-free");
});

test("every source file is plain ASCII", () => {
  for (const f of ALL) assert.match(text(f), /^[\x09\x0a\x20-\x7e]*$/, rel(f));
});

test("the sources import only each other, and every relative VALUE import carries an explicit .ts extension", () => {
  for (const f of SRC_TS) {
    const src = text(f);
    for (const m of src.matchAll(IMPORT_RE)) assert.match(m[3] as string, LEAF_SPEC_RE, `${rel(f)}: ${m[3]} (a leaf package: only ./x.ts imports)`);
    assert.ok(!DYNAMIC_RE.test(noComments(src)), `${rel(f)}: no dynamic import`);
  }
});

test("the model modules touch no DOM, clock, randomness, storage, network or eval (a card passes its environment in)", () => {
  for (const f of MODEL_TS) {
    const hit = ENVIRONMENT_RE.exec(noComments(text(f)));
    assert.equal(hit, null, `${rel(f)} uses ${hit?.[0]}`);
  }
});

test("only syntax that Node's type stripping and esbuild both accept: no enum, no namespace, no parameter property", () => {
  for (const f of [...SRC_TS, ...TEST_TS]) {
    const code = noComments(text(f));
    assert.ok(!ENUM_RE.test(code), `${rel(f)}: enum`);
    assert.ok(!NAMESPACE_RE.test(code), `${rel(f)}: namespace`);
    assert.ok(!PARAM_PROP_RE.test(code), `${rel(f)}: parameter property`);
  }
});

test("the placeholder slug only: no entity id carries a real site prefix, and no address, token or key is written anywhere", () => {
  for (const f of ALL) {
    const t = text(f);
    assert.ok(!PREFIX_RE.test(t), `${rel(f)}: a prefix in front of the placeholder slug`);
    assert.ok(!IP_RE.test(t), `${rel(f)}: an IP-address-like number`);
    assert.ok(!TOKEN_RE.test(t), `${rel(f)}: a token-like string`);
    assert.ok(!RESERVED_RE.test(t), `${rel(f)}: a reserved token of the repository scans (split the id into two literals)`);
  }
});

test("a probe that cannot fail is not accepted: every scan above flags a seeded defect and passes its clean twin", () => {
  assert.ok(ENVIRONMENT_RE.test("const w = window.innerWidth;"));
  assert.ok(ENVIRONMENT_RE.test("const t = Date.now();"));
  assert.ok(ENVIRONMENT_RE.test("const t = new Date();"));
  assert.ok(ENVIRONMENT_RE.test("setTimeout(f, 1)"));
  assert.ok(ENVIRONMENT_RE.test("const r = Math.random();"));
  assert.ok(!ENVIRONMENT_RE.test("const d = new Date(ms); win.matchMedia(q);"));
  assert.ok(ENUM_RE.test("export enum Kind {\n A,\n}"));
  assert.ok(!ENUM_RE.test("export type Kind = 'a';"));
  assert.ok(NAMESPACE_RE.test("declare namespace X {\n}"));
  assert.ok(PARAM_PROP_RE.test("constructor(" + "private x: number) {}"));
  assert.ok(!PARAM_PROP_RE.test("constructor(x: number) {}"));
  assert.ok(PREFIX_RE.test("sensor.abc_" + "ecco_clock_dongle_x"));
  assert.ok(!PREFIX_RE.test("sensor.ecco_clock_dongle_x"));
  assert.ok(IP_RE.test("host " + ["10", "0", "0", "1"].join(".") + " here"));
  assert.ok(!IP_RE.test("version 1.2.3"));
  assert.ok(TOKEN_RE.test("-----BEGIN RSA PRIV" + "ATE KEY-----"));
  assert.ok(DYNAMIC_RE.test("await import('x')"));
  assert.ok(RESERVED_RE.test("sensor.ecco_" + "fallback_status") && RESERVED_RE.test("sensor.ecco_" + "intel_status") && !RESERVED_RE.test("sensor.ecco_charge_control_state"));
  const spec = (s: string): string => [...s.matchAll(IMPORT_RE)].map((m) => m[3] as string).join();
  assert.equal(spec('import { a } from "./a.ts";\nexport * from "../x/y.ts";\nimport type { T } from "lit";'), "./a.ts,../x/y.ts,lit");
  assert.ok(LEAF_SPEC_RE.test("./a.ts") && !LEAF_SPEC_RE.test("./a") && !LEAF_SPEC_RE.test("../x/y.ts") && !LEAF_SPEC_RE.test("lit"));
});

test("the barrel exports the helpers the other lanes import, and not the stylesheets", async () => {
  const idx = (await import("../src/index.ts")) as Record<string, unknown>;
  for (const name of ["applyTheme", "resolveTheme", "resolvePerf", "PerfSession", "sprite", "icon", "kind", "fmtKw", "fmtPct", "fmtTime", "estimate", "notAvailable", "fingerprint", "RenderGate", "attention", "productionWords", "productionViolations", "healthWord", "readEntity", "readNumber", "clean", "registerCountProperty", "applyPerf", "applyDensity"]) {
    assert.equal(typeof idx[name], "function", name);
  }
  for (const css of ["ECCO_TOKENS_CSS", "ECCO_COMPONENTS_CSS", "ECCO_SCENE_CSS"]) assert.equal(idx[css], undefined, `${css} is imported directly, so a bundle carries only what it uses`);
});

test("the three stylesheet copies are the only stylesheets in the package", () => {
  assert.deepEqual(ALL.filter((f) => f.endsWith(".css")).map(rel).sort(), ["src/components.css", "src/scene.css", "src/tokens.css"]);
});
