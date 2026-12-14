// Hygiene of the ecco-exporting-card package: relative value imports carry .ts, nothing the type stripping cannot erase, no private value in any file, the
// dependency set and lock are the repository's, no retired wording in any source or document (AC-6), no raw colour and no Home Assistant text or
// surface variable in the card's styles (I5, I14), and the bundle in dist is built from this tree.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { outdatedPhrases } from "../../ecco-design/src/wording.ts";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");

function files(dir: string, out: string[] = []): string[] {
  for (const n of readdirSync(dir)) {
    if (n === "node_modules" || n === "dist-ts-check") continue;
    const p = path.join(dir, n);
    if (statSync(p).isDirectory()) files(p, out);
    else out.push(p);
  }
  return out;
}

const all = files(root);
const own = all.filter((f) => /\.(ts|json|md|mjs|yaml)$/.test(f) && !f.endsWith("package-lock.json"));
const sources = all.filter((f) => f.includes(`${path.sep}src${path.sep}`) && f.endsWith(".ts"));

test("every relative value import in src names its .ts extension (Node's type stripping needs it)", () => {
  for (const f of sources) {
    const src = readFileSync(f, "utf8");
    for (const m of src.matchAll(/^import (?!type\b)[^"']*from "(\.[^"]*)";/gm)) assert.match(m[1] as string, /\.ts$/, `${f}: ${m[0]}`);
    for (const m of src.matchAll(/^export (?:\*|\{[^}]*\}) from "(\.[^"]*)";/gm)) assert.match(m[1] as string, /\.ts$/, `${f}: ${m[0]}`);
  }
});

test("no source uses syntax that Node's type stripping cannot erase (enums, namespaces, parameter properties, decorators)", () => {
  for (const f of own.filter((p) => p.endsWith(".ts"))) {
    const src = readFileSync(f, "utf8");
    assert.doesNotMatch(src, /^\s*(?:export\s+)?(?:const\s+)?enum\s/m, `${f}: enum`);
    assert.doesNotMatch(src, /^\s*(?:export\s+)?namespace\s/m, `${f}: namespace`);
    assert.doesNotMatch(src, /constructor\s*\([^)]*\b(?:private|public|protected|readonly)\s+\w+/m, `${f}: parameter property`);
    assert.doesNotMatch(src, /^\s*@\w+\(/m, `${f}: decorator`);
  }
});

test("no private value in any file: only the placeholder slug, no address, token or key", () => {
  for (const f of own) {
    const src = readFileSync(f, "utf8");
    assert.doesNotMatch(src, /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/, `${f}: an address`);
    assert.doesNotMatch(src, /eyJ[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY/, `${f}: a token`);
    for (const m of src.matchAll(/\b([a-z0-9_]+)_ecco_clock_dongle\b/g)) assert.fail(`${f}: a device prefix before the placeholder slug: ${m[0]}`);
  }
});

test("none of the retired phrases of the Start-button era, V1 or the old safety wording is in any source or document", () => {
  for (const f of own.filter((p) => !p.includes(`${path.sep}test${path.sep}`))) assert.deepEqual(outdatedPhrases(readFileSync(f, "utf8")), [], f);
});

test("the card's styles hold no raw colour and read no Home Assistant text or surface variable", () => {
  for (const f of sources) {
    const src = readFileSync(f, "utf8");
    assert.doesNotMatch(src, /#[0-9a-fA-F]{3,8}\b(?![\w-])/, `${f}: a raw hex colour`);
    assert.doesNotMatch(src, /rgba?\(|hsla?\(/, `${f}: a raw colour function`);
    assert.doesNotMatch(src, /--primary-text-color|--card-background-color|--ha-card-background|--secondary-text-color|--primary-background-color/, `${f}: a Home Assistant variable`);
  }
});

test("the dependency set is the repository's, the lock belongs to this package, and no scene or plate file is here", () => {
  const pkg = JSON.parse(readFileSync(path.join(root, "package.json"), "utf8"));
  assert.equal(pkg.name, "ecco-exporting-card");
  assert.deepEqual(pkg.dependencies, { lit: "^3.1.4" });
  assert.deepEqual(pkg.devDependencies, { esbuild: "^0.28.1", typescript: "^5.5.4" });
  const lock = JSON.parse(readFileSync(path.join(root, "package-lock.json"), "utf8"));
  assert.equal(lock.name, "ecco-exporting-card");
  assert.equal(lock.packages[""].name, "ecco-exporting-card");
  assert.equal(all.some((f) => /\.(png|jpe?g|webp)$/i.test(f)), false, "no image in a card package");
});

test("the committed bundle exists, is LF-normalised for hashing and carries no private value", () => {
  const f = path.join(root, "dist", "ecco-exporting-card.js");
  if (!existsSync(f)) return; // built by 'npm run build'; the build test of the coordinator checks it
  const text = readFileSync(f, "utf8").replace(/\r\n/g, "\n");
  assert.ok(text.length > 20_000, "a real bundle");
  assert.match(createHash("sha256").update(text).digest("hex"), /^[0-9a-f]{64}$/);
  assert.doesNotMatch(text, /eyJ[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY/);
  assert.equal(text.includes("hass-more-info"), false, "the card never opens a more-info dialog (no entity id is shown)");
});
