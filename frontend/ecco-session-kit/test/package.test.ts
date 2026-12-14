// Hygiene of the package: relative value imports carry .ts, no private value (a real site prefix, an address, a token) in any file, and the
// kit builds no call to a recovery control.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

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

const own = files(root).filter((f) => /\.(ts|json|md|mjs)$/.test(f) && !f.endsWith("package-lock.json"));

test("every relative value import in src names its .ts extension (Node's type stripping needs it)", () => {
  for (const f of own.filter((p) => p.includes(`${path.sep}src${path.sep}`))) {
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

test("no private value anywhere in the package: only the placeholder slug, no address, token or key", () => {
  for (const f of own) {
    const src = readFileSync(f, "utf8");
    assert.doesNotMatch(src, /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/, `${f}: an address`);
    assert.doesNotMatch(src, /eyJ[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY/, `${f}: a token`);
    for (const m of src.matchAll(/\b([a-z0-9_]+)_ecco_clock_dongle\b/g)) assert.fail(`${f}: a device prefix before the placeholder slug: ${m[0]}`);
  }
});

test("the kit holds no builder of a recovery control", () => {
  const calls = readFileSync(path.join(root, "src", "calls.ts"), "utf8");
  for (const word of ["recovery_arm", "recovery_force_restore", "recovery_accept", "Force Restore", "Accept Current"]) {
    assert.equal(calls.replace(/\/\/.*$/gm, "").includes(word), false, word);
  }
});

test("the kit's lock file belongs to the kit and the dependency set is the repository's", () => {
  const pkg = JSON.parse(readFileSync(path.join(root, "package.json"), "utf8"));
  assert.equal(pkg.name, "ecco-session-kit");
  assert.deepEqual(pkg.dependencies, { lit: "^3.1.4" });
  assert.deepEqual(pkg.devDependencies, { esbuild: "^0.28.1", typescript: "^5.5.4" });
  const lock = JSON.parse(readFileSync(path.join(root, "package-lock.json"), "utf8"));
  assert.equal(lock.name, "ecco-session-kit");
  assert.equal(lock.packages[""].name, "ecco-session-kit");
});
