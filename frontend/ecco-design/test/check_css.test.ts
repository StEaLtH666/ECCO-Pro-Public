import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const PKG = fileURLToPath(new URL("..", import.meta.url));
const REPO = path.resolve(PKG, "..", "..");
const PY = process.env.ECCO_PYTHON || "python";
const have = spawnSync(PY, ["-I", "-B", "-X", "utf8", "-c", "print(1)"], { encoding: "utf8" }).status === 0;
const opts = have ? {} : { skip: "no python on PATH (set ECCO_PYTHON)" };

const check = (args: string[]): { code: number | null; out: string } => {
  const r = spawnSync(PY, ["-I", "-B", "-X", "utf8", path.join(REPO, "tools", "check_css.py"), ...args], { encoding: "utf8", env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" } });
  return { code: r.status, out: `${r.stdout}${r.stderr}` };
};

function scratch(): string {
  const root = mkdtempSync(path.join(tmpdir(), "ecco-design-css-"));
  const src = path.join(root, "frontend", "ecco-design", "src");
  mkdirSync(src, { recursive: true });
  for (const f of ["tokens.css", "components.css", "scene.css", "ecco-design.css.ts"]) cpSync(path.join(PKG, "src", f), path.join(src, f));
  return root;
}
const edit = (root: string, file: string, fn: (t: string) => string): void => {
  const p = path.join(root, "frontend", "ecco-design", "src", file);
  writeFileSync(p, fn(readFileSync(p, "utf8")), "utf8");
};

test("the real stylesheets pass", opts, () => {
  const r = check([]);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /check_css: OK \(0 finding\(s\)\)/);
});

test("a probe that cannot fail is not accepted: each rule fails on a seeded defect", opts, () => {
  const seeds: Array<[string, string, (t: string) => string, RegExp]> = [
    ["non-ASCII", "components.css", (t) => `${t}\n/* caf\u00e9 */\n`, /components\.css: 1 non-ASCII/],
    ["brace left open", "components.css", (t) => `${t}\n.ecco-x {\n`, /braces do not balance/],
    ["early close", "scene.css", (t) => `}\n${t}`, /braces do not balance/],
    ["undefined variable", "components.css", (t) => `${t}\n.ecco-y { color: var(--ecco-nope); }\n`, /never defined: --ecco-nope/],
    ["misspelt optional variable", "components.css", (t) => `${t}\n.ecco-y { gap: var(--ecco-gapp, 4px); }\n`, /never defined: --ecco-gapp/],
    ["raw colour in components", "components.css", (t) => `${t}\n.ecco-y { color: #123456; }\n`, /raw colour\(s\) outside tokens\.css: #123456/],
    ["raw colour in scene", "scene.css", (t) => `${t}\n.ecco-y { color: #abc; }\n`, /raw colour\(s\) outside tokens\.css: #abc/],
    ["Home Assistant text variable", "components.css", (t) => `${t}\n.ecco-y { color: var(--primary-text-color); }\n`, /reads Home Assistant variable\(s\) --primary-text-color/],
    ["Home Assistant surface variable", "scene.css", (t) => `${t}\n.ecco-y { background: var(--card-background-color, #000); }\n`, /reads Home Assistant variable\(s\) --card-background-color/],
    ["disabled feature button with a gradient", "components.css", (t) => `${t}\n.ecco-btn--feature[disabled] { background: linear-gradient(red, blue); }\n`, /disabled primary or feature button rule draws a gradient/],
    ["disabled primary button with a gradient", "components.css", (t) => `${t}\n.ecco-btn--primary[aria-disabled="true"] { background-image: radial-gradient(red, blue); }\n`, /disabled primary or feature button rule draws a gradient/],
    ["stale generated module", "tokens.css", (t) => t.replace("--ecco-s-1: 4px;", "--ecco-s-1: 5px;"), /ecco-design\.css\.ts: stale for tokens\.css/],
  ];
  for (const [name, file, fn, want] of seeds) {
    const root = scratch();
    try {
      edit(root, file, fn);
      const r = check(["--root", root]);
      assert.equal(r.code, 1, `${name}: ${r.out}`);
      assert.match(r.out, want, name);
      assert.match(r.out, /check_css: FAIL/);
    } finally {
      rmSync(root, { recursive: true, force: true });
    }
  }
});

test("a missing stylesheet or generated module and a missing package are reported, not skipped", opts, () => {
  const root = scratch();
  try {
    rmSync(path.join(root, "frontend", "ecco-design", "src", "scene.css"));
    const r = check(["--root", root]);
    assert.equal(r.code, 1);
    assert.match(r.out, /scene\.css: cannot be read/);
    rmSync(path.join(root, "frontend", "ecco-design", "src", "ecco-design.css.ts"));
    rmSync(path.join(root, "frontend", "ecco-design", "src", "tokens.css"));
    assert.match(check(["--root", root]).out, /tokens\.css: cannot be read/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
  const none = mkdtempSync(path.join(tmpdir(), "ecco-design-none-"));
  try {
    assert.equal(check(["--root", none]).code, 2);
  } finally {
    rmSync(none, { recursive: true, force: true });
  }
});

test("--cards: a raw colour (I5) and a Home Assistant text or surface variable (I14) are found in card sources; tokens, comments and the drawn scene are not", opts, () => {
  const root = scratch();
  try {
    const card = path.join(root, "frontend", "ecco-new-card", "src");
    mkdirSync(path.join(card, "scene"), { recursive: true });
    writeFileSync(path.join(card, "ok.ts"), "// colour #35e08a is only in a comment\n/* #fff too */\nconst css = `color: var(--ecco-text);`;\nconst a = '#i-sun';\n", "utf8");
    writeFileSync(path.join(card, "scene", "vector.ts"), "export const SKY = '#070f26';\n", "utf8");
    assert.equal(check(["--root", root, "--cards", "frontend/ecco-new-card/src"]).code, 0);
    writeFileSync(path.join(card, "bad1.ts"), "const c = '#35e08a';\n", "utf8");
    let r = check(["--root", root, "--cards", "frontend/ecco-new-card/src"]);
    assert.equal(r.code, 1);
    assert.match(r.out, /bad1\.ts:1: raw colour #35e08a/);
    writeFileSync(path.join(card, "bad1.ts"), "", "utf8");
    writeFileSync(path.join(card, "bad2.ts"), "const css = `\ncolor: var(--primary-text-color, #fff);\n`;\n", "utf8");
    r = check(["--root", root, "--cards", "frontend/ecco-new-card/src"]);
    assert.equal(r.code, 1);
    assert.match(r.out, /bad2\.ts:2: raw colour #fff/);
    assert.match(r.out, /bad2\.ts:2: reads Home Assistant variable --primary-text-color/);
    writeFileSync(path.join(card, "bad2.ts"), "", "utf8");
    writeFileSync(path.join(card, "x.css"), ".a { background: var(--ha-card-background); }\n", "utf8");
    r = check(["--root", root, "--cards", "frontend/ecco-new-card/src"]);
    assert.equal(r.code, 1);
    assert.match(r.out, /x\.css:1: reads Home Assistant variable --ha-card-background/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
