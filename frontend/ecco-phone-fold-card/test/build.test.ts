// The committed bundle is exactly what `node build.mjs` produces from these sources (deterministic build), and the package metadata matches the other ECCO cards' conventions.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";

const CARD = join(dirname(fileURLToPath(import.meta.url)), "..");
const DIST = join(CARD, "dist", "ecco-phone-fold-card.js");
const sha = (b: Buffer): string => createHash("sha256").update(b).digest("hex");
const haveEsbuild = existsSync(join(CARD, "node_modules", "esbuild", "package.json"));

describe("deterministic build", () => {
  it("rebuilding twice gives byte-identical output, equal to the committed dist", { skip: haveEsbuild ? false : "esbuild is not installed (run npm ci)" }, () => {
    const dir = mkdtempSync(join(tmpdir(), "ecco-pfc-"));
    try {
      const outs = [join(dir, "a.js"), join(dir, "b.js")];
      for (const out of outs) execFileSync(process.execPath, ["build.mjs", "--outfile", out], { cwd: CARD, stdio: "pipe" });
      const [a, b] = outs.map((o) => readFileSync(o));
      assert.equal(sha(a!), sha(b!));
      assert.equal(sha(a!), sha(readFileSync(DIST)), "dist/ is stale: run `npm run build` and commit the result");
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("the bundle carries the card tag and version, LF line endings, and the shared fold's markers", () => {
    const js = readFileSync(DIST, "utf8");
    assert.ok(js.includes('"0.1.0"'));
    assert.ok(js.includes("ecco-phone-fold-card"));
    assert.ok(js.includes("ecco-pfold__btn") && js.includes("data-pfold-toggle"));
    assert.ok(!js.includes("\r\n"));
  });
});

describe("package metadata", () => {
  const pkg = JSON.parse(readFileSync(join(CARD, "package.json"), "utf8")) as Record<string, unknown> & { scripts: Record<string, string>; devDependencies: Record<string, string> };
  const lock = JSON.parse(readFileSync(join(CARD, "package-lock.json"), "utf8")) as { lockfileVersion: number; name: string; packages: Record<string, { name?: string; devDependencies?: Record<string, string> }> };

  it("is private, GPL-3.0-or-later, with no runtime dependency and exactly pinned build tools, and the lock agrees", () => {
    assert.equal(pkg.name, "ecco-phone-fold-card");
    assert.equal(pkg.private, true);
    assert.equal(pkg.license, "GPL-3.0-or-later");
    assert.equal(pkg.dependencies, undefined);
    assert.deepEqual(pkg.devDependencies, { esbuild: "0.28.1", typescript: "5.9.3" });
    assert.equal(lock.lockfileVersion, 3);
    assert.equal(lock.name, "ecco-phone-fold-card");
    assert.deepEqual(lock.packages[""]?.devDependencies, pkg.devDependencies);
    assert.equal(pkg.scripts.build, "node build.mjs");
    assert.ok(pkg.scripts.test.includes("test/*.test.ts"));
  });
});
