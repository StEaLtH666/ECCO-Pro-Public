// Static rules over the card's own sources: read-only (no call API), tokens only, import extensions, no Intelligence id, no address or token, the
// package files in the repository's shape, and the examples use only keys the card knows.
import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { ENTITY_KEYS, normaliseConfig } from "../src/config.ts";
import { cardDir } from "./support.ts";

function walk(dir: string, out: string[] = []): string[] {
  for (const f of readdirSync(dir)) {
    if (f === "node_modules" || f === ".git") continue;
    const p = path.join(dir, f);
    if (statSync(p).isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
}

const SRC = walk(path.join(cardDir, "src")).filter((f) => f.endsWith(".ts"));
const rel = (f: string): string => path.relative(cardDir, f).replace(/\\/g, "/");
const TEXT = new Map(SRC.map((f) => [rel(f), readFileSync(f, "utf8")]));

test("the sources exist and are plain ASCII with LF line ends", () => {
  assert.ok(SRC.length >= 19, `found ${SRC.length} source files`);
  for (const [f, t] of TEXT) {
    assert.ok(/^[\x09\x0a\x20-\x7e]*$/.test(t), `${f} has a character outside printable ASCII`);
    assert.ok(!t.includes("\r"), `${f} has CR`);
  }
});

test("read-only: no service call, no storage, no network, no dynamic code anywhere in the card", () => {
  const banned: [string, RegExp][] = [
    ["callService", /\bcallService\b/],
    ["callApi / callWS", /\bcall(?:Api|WS)\b/],
    ["fetch", /\bfetch\s*\(/],
    ["XMLHttpRequest", /XMLHttpRequest/],
    ["WebSocket", /\bnew\s+WebSocket\b/],
    ["sendBeacon", /sendBeacon/],
    ["localStorage", /localStorage|sessionStorage|indexedDB/],
    ["cookie", /document\.cookie/],
    ["eval", /\beval\s*\(|new\s+Function\s*\(/],
    ["dynamic import", /\bimport\s*\(/],
    ["sendMessage", /sendMessage\b/],
    ["hass.callService", /hass\??\.callService/],
    ["button press", /\bbutton\.press\b/],
  ];
  for (const [f, t] of TEXT) {
    for (const [name, re] of banned) {
      // strip comments so a sentence that says "never calls callService" is not a call
      const code = t.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/.*$/gm, "$1");
      assert.ok(!re.test(code), `${f} contains ${name}`);
    }
  }
});

test("the websocket messages the card can send are exactly the read-only forecast subscription (the Weather and Solar card's reader is the only module that touches the connection)", () => {
  const users = [...TEXT.entries()].filter(([, t]) => /subscribeMessage|sendMessagePromise|connection\b/.test(t.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/.*$/gm, "$1"))).map(([f]) => f);
  assert.deepEqual(users, ["src/ecco-strategy-card.ts"], "only the element reads hass.connection, and only to hand it to the reader");
  const el = TEXT.get("src/ecco-strategy-card.ts") as string;
  assert.ok(!/subscribeMessage|sendMessagePromise/.test(el), "the element never sends a message itself");
  assert.match(el, /readerFor\(hass\.connection\)/);
  assert.match(el, /subscribeForecast\(id, "daily"/);
});

test("every relative value import carries an explicit .ts or .js extension (Node type stripping needs it); type-only imports may omit it", () => {
  const bad: string[] = [];
  for (const [f, t] of TEXT) {
    for (const m of t.matchAll(/^\s*(import|export)\s+(type\s+)?([^;]*?)\s+from\s+"(\.{1,2}\/[^"]+)"/gms)) {
      if (m[2]) continue;
      if (!/\.(ts|js)$/.test(m[4] as string)) bad.push(`${f}: ${m[4]}`);
    }
  }
  assert.deepEqual(bad, []);
});

test("tokens only: no raw colour, no Home Assistant text or surface variable, no viewport media query (container queries at the card's own width)", () => {
  for (const [f, t] of TEXT) {
    assert.ok(!/#[0-9a-fA-F]{3,8}\b/.test(t), `${f} has a raw hex colour`);
    assert.ok(!/\b(?:rgb|rgba|hsl|hsla)\(/.test(t), `${f} has a raw colour function`);
    assert.ok(!/--(?:primary-color|primary-text-color|secondary-text-color|card-background-color|ha-card-background|ha-card-border-radius|divider-color)/.test(t), `${f} reads a Home Assistant variable`);
    assert.ok(!/@media\s*\(/.test(t), `${f} has a viewport media query`);
  }
  const css = TEXT.get("src/styles.ts") as string;
  const widths = [...css.matchAll(/@container\s*\(min-width:\s*(\d+)px\)/g)].map((m) => Number(m[1]));
  assert.ok(widths.length >= 2);
  for (const w of widths) assert.ok([420, 520, 640, 760, 880, 1000, 1600].includes(w), `container width ${w}px is not one of the allowed breakpoints`);
});

test("no Intelligence entity id, no site device prefix, no address and no token is written in the card's sources", () => {
  for (const [f, t] of TEXT) {
    assert.ok(!/ecco_intel_/.test(t), `${f}: an Intelligence id (the contract's own ids live in the Intelligence card)`);
    assert.ok(!/\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/.test(t), `${f}: an IP address`);
    assert.ok(!/(?:api[_-]?key|secret|password|token)\s*[:=]\s*["'][^"']{8,}/i.test(t), `${f}: a credential`);
    for (const m of t.matchAll(/\b(?:sensor|binary_sensor|number|switch|button)\.([a-z0-9]+)_ecco_clock_dongle/g)) assert.fail(`${f}: a device slug in front of the placeholder: ${m[0]}`);
  }
});

test("no reserved fallback-profile token is written in any file of the package, bundle included (the repository scan allows only its declared files)", () => {
  // written from fragments so that this test file does not itself carry the tokens it looks for
  const re = new RegExp(["ecco_" + "fallback", "FALLBACK" + "_PROFILE", "FAILBACK" + "_STATE", "ecco_" + "failback"].join("|"));
  const files = walk(cardDir).filter((f) => !f.includes(`${path.sep}node_modules${path.sep}`) && !f.includes(`${path.sep}.git${path.sep}`));
  assert.ok(files.length > 30, `scanned ${files.length} files`);
  const hits = files.filter((f) => re.test(readFileSync(f, "utf8"))).map(rel);
  assert.deepEqual(hits, []);
});

test("the guard file is the constant false", () => {
  const g = TEXT.get("src/guard.ts") as string;
  assert.match(g, /export function isAllowedCall\(_call: unknown\): boolean \{\s*return false;\s*\}/);
});

test("the package files exist in the repository's shape and use the same dependency versions as the sibling cards", () => {
  for (const f of ["package.json", "package-lock.json", "build.mjs", "build.config.mjs", "tsconfig.json", "hacs.json", "README.md", ".gitignore"]) assert.ok(existsSync(path.join(cardDir, f)), f);
  const pkg = JSON.parse(readFileSync(path.join(cardDir, "package.json"), "utf8"));
  const sibling = JSON.parse(readFileSync(path.join(cardDir, "..", "ecco-energy-actions-card", "package.json"), "utf8"));
  assert.deepEqual(pkg.dependencies, sibling.dependencies);
  assert.deepEqual(pkg.devDependencies, sibling.devDependencies);
  assert.equal(pkg.name, "ecco-strategy-card");
  const lock = JSON.parse(readFileSync(path.join(cardDir, "package-lock.json"), "utf8"));
  assert.equal(lock.name, "ecco-strategy-card");
  assert.equal(lock.packages[""].name, "ecco-strategy-card");
  const sibLock = JSON.parse(readFileSync(path.join(cardDir, "..", "ecco-energy-actions-card", "package-lock.json"), "utf8"));
  assert.deepEqual(lock.packages["node_modules/lit"], sibLock.packages["node_modules/lit"]);
  assert.deepEqual(lock.packages["node_modules/esbuild"], sibLock.packages["node_modules/esbuild"]);
  assert.deepEqual(lock.packages["node_modules/typescript"], sibLock.packages["node_modules/typescript"]);
  const ts = JSON.parse(readFileSync(path.join(cardDir, "tsconfig.json"), "utf8"));
  assert.equal(ts.compilerOptions.allowImportingTsExtensions, true);
  const hacs = JSON.parse(readFileSync(path.join(cardDir, "hacs.json"), "utf8"));
  assert.equal(hacs.filename, "ecco-strategy-card.js");
});

// ---- the examples --------------------------------------------------------------------------------------------------------------------

/** A tiny reader for the examples: top-level scalars, the `plan:` and `entities:` blocks. The examples are written to stay inside that subset. */
function readExample(text: string): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  let block: Record<string, string> | null = null;
  for (const raw of text.split("\n")) {
    const line = raw.replace(/\s+#.*$/, "").replace(/\s+$/, "");
    if (!line.trim() || line.trim().startsWith("#")) continue;
    const m = /^(\s*)([A-Za-z_][\w-]*):\s*(.*)$/.exec(line);
    assert.ok(m, `cannot read example line: ${raw}`);
    const indent = (m as RegExpExecArray)[1]?.length ?? 0;
    const key = (m as RegExpExecArray)[2] as string;
    // UI3: the examples quote the device slug where it stands alone (the site renderer's rule), so a double-quoted scalar is read as its text
    const val = ((m as RegExpExecArray)[3] as string).replace(/^"(.*)"$/, "$1");
    if (indent === 0) {
      if (val === "") {
        block = {};
        out[key] = block;
      } else {
        block = null;
        out[key] = val === "true" ? true : val === "false" ? false : val;
      }
    } else {
      assert.ok(block, `an indented line outside a block: ${raw}`);
      (block as Record<string, string>)[key] = val;
    }
  }
  return out;
}

test("every example is a valid configuration, uses only known entity keys, and the full one covers every key", () => {
  const dir = path.join(cardDir, "examples");
  assert.ok(existsSync(dir));
  const files = readdirSync(dir).filter((f) => f.endsWith(".yaml"));
  assert.ok(files.length >= 3, `found ${files.join(", ")}`);
  let covered = new Set<string>();
  for (const f of files) {
    const raw = readExample(readFileSync(path.join(dir, f), "utf8"));
    assert.equal(raw.type, "custom:ecco-strategy-card", f);
    const cfg = normaliseConfig(raw);
    assert.ok(cfg.view, f);
    for (const k of Object.keys(cfg.entities)) assert.ok((ENTITY_KEYS as readonly string[]).includes(k), `${f}: ${k}`);
    if (f.includes("full")) covered = new Set(Object.keys(cfg.entities));
    const text = readFileSync(path.join(dir, f), "utf8");
    assert.ok(!/ecco_intel_/.test(text), `${f}: an Intelligence id in YAML`);
    assert.ok(/^[\x09\x0a\x20-\x7e]*$/.test(text), `${f}: not ASCII`);
  }
  assert.deepEqual([...ENTITY_KEYS].filter((k) => !covered.has(k)), [], "the full example names every entity key");
});
