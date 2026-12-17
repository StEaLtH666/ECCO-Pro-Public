#!/usr/bin/env node
// ECCO design package: the one script that turns the three spec stylesheets into code.
//
//   node frontend/ecco-design/tools/sync_design.mjs --check [--root <repo>] [file ...]   verify (default; exit 1 on any difference)
//   node frontend/ecco-design/tools/sync_design.mjs --write [--root <repo>] [file ...]   regenerate
//
// It maintains two things, both derived ONLY from src/tokens.css, src/components.css and src/scene.css:
//   1. src/ecco-design.css.ts, the generated string module (ECCO_TOKENS_CSS, ECCO_COMPONENTS_CSS, ECCO_SCENE_CSS) the Lit cards
//      and the scene shell import: `static styles = [unsafeCSS(ECCO_TOKENS_CSS), unsafeCSS(ECCO_COMPONENTS_CSS), css`...`]`.
//   2. The marked regions of the PLAIN-JS cards (status strip, recovery panel, Power Flow chart ...): the lines between
//        // <ecco-design:begin>
//        // <ecco-design:end>
//      hold `const DESIGN_CSS = String.raw`...`;`. A card opts in by adding the two marker lines; the tool finds every such file
//      under frontend/ by itself (no list to keep), so a new plain-JS card is covered the moment it carries the markers.
//      The begin line may carry options: `// <ecco-design:begin parts=tokens,components,scene const=DESIGN_CSS>` (defaults:
//      parts=tokens,components and const=DESIGN_CSS). The test suite fails when any region differs from the sources.
//
// What goes into a string is the source with its comments and blank lines removed (toRuntimeCss): the reviewed originals stay in
// src/*.css, the cards carry only what the browser needs. Comparison is always over LF-normalised text (core.autocrlf makes Windows
// checkouts CRLF). The script reads and writes only inside <root>/frontend; it makes no network call and spawns nothing.
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const PKG_DIR = path.resolve(HERE, "..");
export const REPO_ROOT = path.resolve(PKG_DIR, "..", "..");

export const PARTS = Object.freeze(["tokens", "components", "scene"]);
export const DEFAULT_REGION_PARTS = Object.freeze(["tokens", "components"]);
export const DEFAULT_CONST = "DESIGN_CSS";
export const END_LINE = "// <ecco-design:end>";
const BEGIN_RE = /^\/\/ <ecco-design:begin((?: [a-z]+=[A-Za-z0-9_,]+)*)>[ \t]*$/;
const END_RE = /^\/\/ <ecco-design:end>[ \t]*$/;
const SKIP_DIRS = new Set(["node_modules", "dist", "dist-ts-check", ".git", "ecco-design"]);
const TARGET_EXT = new Set([".js", ".mjs", ".ts"]);

export class SyncError extends Error {
  constructor(message) {
    super(message);
    this.name = "SyncError";
  }
}

/** LF-normalise (CRLF and lone CR become LF). */
export const lf = (s) => String(s).replace(/\r\n?/g, "\n");
export const sha256Hex = (s) => createHash("sha256").update(lf(s), "utf8").digest("hex");

/**
 * Remove every /* ... *\/ comment. A small scanner, not a regex: a quote opens a CSS string in which a slash-star is data,
 * so a rule such as `content: "/*"` would survive intact. An unterminated comment or string is an error, never silently cut.
 */
export function stripComments(css) {
  const s = lf(css);
  let out = "";
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (c === "/" && s[i + 1] === "*") {
      const end = s.indexOf("*/", i + 2);
      if (end < 0) throw new SyncError("unterminated comment in a stylesheet");
      i = end + 2;
      continue;
    }
    if (c === '"' || c === "'") {
      let j = i + 1;
      while (j < s.length && s[j] !== c && s[j] !== "\n") {
        if (s[j] === "\\") j += 1;
        j += 1;
      }
      if (j >= s.length || s[j] !== c) throw new SyncError("unterminated string in a stylesheet");
      out += s.slice(i, j + 1);
      i = j + 1;
      continue;
    }
    out += c;
    i += 1;
  }
  return out;
}

/**
 * The runtime form of a stylesheet: comments removed, trailing blanks trimmed, blank lines dropped, one final newline.
 * Fails closed on anything that cannot sit safely inside String.raw (a backtick, a dollar-brace or a backslash) or is not ASCII.
 */
export function toRuntimeCss(css) {
  const lines = stripComments(css)
    .split("\n")
    .map((l) => l.replace(/[ \t]+$/g, ""))
    .filter((l) => l !== "");
  const out = `${lines.join("\n")}\n`;
  if (/[`\\]|\$\{/.test(out)) throw new SyncError("a stylesheet holds a backtick, a backslash or a dollar-brace outside a comment");
  for (let k = 0; k < out.length; k += 1) {
    if (out.charCodeAt(k) > 126 || (out.charCodeAt(k) < 32 && out[k] !== "\n")) throw new SyncError("a stylesheet is not plain ASCII");
  }
  return out;
}

export function readSources(srcDir) {
  const original = {};
  const runtime = {};
  const hashes = {};
  for (const p of PARTS) {
    const file = path.join(srcDir, `${p}.css`);
    if (!existsSync(file)) throw new SyncError(`missing stylesheet ${file}`);
    original[p] = lf(readFileSync(file, "utf8"));
    runtime[p] = toRuntimeCss(original[p]);
    hashes[p] = sha256Hex(original[p]);
  }
  return { original, runtime, hashes };
}

// An UNTAGGED template literal on purpose: it is a pure expression, so esbuild drops the strings a card does not import (a tagged
// String.raw call would be kept). It is identical to String.raw because toRuntimeCss refuses any backslash, backtick or dollar-brace.
const raw = (name, css) => `export const ${name}: string = \`${css}\`;`;

/** The text of src/ecco-design.css.ts (LF). */
export function generateCssModule(src) {
  const { runtime, hashes } = src;
  return [
    "// GENERATED by frontend/ecco-design/tools/sync_design.mjs from src/tokens.css, src/components.css and src/scene.css.",
    "// Do not edit by hand: change the specification, copy the stylesheet, run `node tools/sync_design.mjs --write`.",
    "// Each string is its stylesheet with comments and blank lines removed; the hashes are the sha256 of the LF-normalised originals.",
    "",
    `export const ECCO_DESIGN_SOURCE_SHA256 = {`,
    `  tokens: "${hashes.tokens}",`,
    `  components: "${hashes.components}",`,
    `  scene: "${hashes.scene}",`,
    `} as const;`,
    "",
    raw("ECCO_TOKENS_CSS", runtime.tokens),
    "",
    raw("ECCO_COMPONENTS_CSS", runtime.components),
    "",
    raw("ECCO_SCENE_CSS", runtime.scene),
    "",
  ].join("\n");
}

// ---------------------------------------------------------------------------------------------------------------- regions
export function parseBeginLine(line) {
  const m = BEGIN_RE.exec(line);
  if (!m) throw new SyncError(`malformed ecco-design begin marker: ${line}`);
  const opts = { parts: [...DEFAULT_REGION_PARTS], const: DEFAULT_CONST };
  for (const kv of (m[1] || "").trim().split(" ").filter(Boolean)) {
    const [k, v] = kv.split("=");
    if (k === "parts") {
      const parts = (v || "").split(",").filter(Boolean);
      if (!parts.length || parts.some((p) => !PARTS.includes(p)) || new Set(parts).size !== parts.length) {
        throw new SyncError(`bad parts option in ecco-design marker: ${kv}`);
      }
      opts.parts = parts;
    } else if (k === "const") {
      if (!/^[A-Z][A-Z0-9_]*$/.test(v || "")) throw new SyncError(`bad const option in ecco-design marker: ${kv}`);
      opts.const = v;
    } else {
      throw new SyncError(`unknown option in ecco-design marker: ${k}`);
    }
  }
  return opts;
}

/** Locate the one region of a file: {begin, end, opts} as line indexes of the LF-normalised lines, or null when it has none. */
export function findRegion(text) {
  const lines = lf(text).split("\n");
  let begin = -1;
  let end = -1;
  for (let i = 0; i < lines.length; i += 1) {
    const l = lines[i];
    if (l.startsWith("// <ecco-design:begin")) {
      if (begin >= 0) throw new SyncError("more than one ecco-design begin marker in one file");
      parseBeginLine(l);
      begin = i;
    } else if (l.startsWith("// <ecco-design:end")) {
      if (!END_RE.test(l)) throw new SyncError(`malformed ecco-design end marker: ${l}`);
      if (begin < 0) throw new SyncError("ecco-design end marker before its begin marker");
      if (end >= 0) throw new SyncError("more than one ecco-design end marker in one file");
      end = i;
    }
  }
  if (begin < 0 && end < 0) return null;
  if (begin < 0 || end < 0) throw new SyncError("an ecco-design marker has no partner");
  return { begin, end, opts: parseBeginLine(lines[begin]), lines };
}

/** The lines a region must hold for these sources (without the two marker lines). */
export function regionLines(opts, src) {
  const css = opts.parts.map((p) => src.runtime[p]).join("");
  const stamp = opts.parts.map((p) => `${p}=${src.hashes[p].slice(0, 12)}`).join(" ");
  const head = `// Generated by frontend/ecco-design/tools/sync_design.mjs (${stamp}). Do not edit by hand.`;
  return [head, `const ${opts.const} = String.raw\`${css}\`;`].join("\n").split("\n");
}

/** 'equal' | 'differs' | 'none' (no region in the file). Compared over LF-normalised text. */
export function checkRegion(text, src) {
  const r = findRegion(text);
  if (!r) return "none";
  const want = regionLines(r.opts, src);
  const have = r.lines.slice(r.begin + 1, r.end);
  return want.length === have.length && want.every((l, i) => l === have[i]) ? "equal" : "differs";
}

/** The file text with its region rewritten; the file's own line ending (LF or CRLF) is kept. Throws when there is no region. */
export function applyRegion(text, src) {
  const r = findRegion(text);
  if (!r) throw new SyncError("the file has no ecco-design region");
  const eol = /\r\n/.test(text) ? "\r\n" : "\n";
  const lines = [...r.lines.slice(0, r.begin + 1), ...regionLines(r.opts, src), ...r.lines.slice(r.end)];
  return lines.join(eol);
}

/** Every file under <root>/frontend (never node_modules, dist or this package) that carries a begin marker, sorted. */
export function discoverTargets(root) {
  const base = path.join(root, "frontend");
  const found = [];
  const walk = (dir) => {
    for (const name of readdirSync(dir)) {
      const full = path.join(dir, name);
      const st = statSync(full);
      if (st.isDirectory()) {
        if (!SKIP_DIRS.has(name)) walk(full);
      } else if (TARGET_EXT.has(path.extname(name)) && st.size < 4_000_000) {
        const t = readFileSync(full, "utf8");
        if (/^\/\/ <ecco-design:begin/m.test(t)) found.push(full);
      }
    }
  };
  if (existsSync(base)) walk(base);
  return found.sort();
}

// ------------------------------------------------------------------------------------------------------------------ CLI
/**
 * main(argv, io): returns the exit code. io = {out(line), err(line)} (defaults print).
 *   0 everything equal (or written), 1 a difference in --check mode, 2 usage error or a malformed file.
 */
export function main(argv, io = { out: (l) => console.log(l), err: (l) => console.error(l) }) {
  let mode = "check";
  let root = REPO_ROOT;
  const files = [];
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === "--write") mode = "write";
    else if (a === "--check") mode = "check";
    else if (a === "--root") {
      i += 1;
      if (!argv[i]) {
        io.err("--root needs a folder");
        return 2;
      }
      root = path.resolve(argv[i]);
    } else if (a.startsWith("--")) {
      io.err(`unknown option ${a}`);
      return 2;
    } else files.push(path.resolve(a));
  }
  const pkg = path.join(root, "frontend", "ecco-design");
  let src;
  try {
    src = readSources(path.join(pkg, "src"));
  } catch (e) {
    io.err(`ERROR ${e.message}`);
    return 2;
  }
  let code = 0;
  const rel = (f) => path.relative(root, f).split(path.sep).join("/");

  // Plan first, write after: a malformed card file or a missing region stops the run before ANY file is touched.
  const modFile = path.join(pkg, "src", "ecco-design.css.ts");
  const wantModule = generateCssModule(src);
  const haveModule = existsSync(modFile) ? lf(readFileSync(modFile, "utf8")) : null;
  const plan = [{ file: modFile, equal: haveModule === wantModule, next: wantModule, note: "differs from the stylesheets" }];
  const targets = files.length ? files : discoverTargets(root);
  for (const f of targets) {
    try {
      const text = readFileSync(f, "utf8");
      const state = checkRegion(text, src);
      if (state === "none") {
        io.err(`ERROR  ${rel(f)} has no ecco-design region`);
        return 2;
      }
      plan.push({ file: f, equal: state === "equal", next: state === "equal" ? text : applyRegion(text, src), note: "region differs from the stylesheets" });
    } catch (e) {
      io.err(`ERROR  ${rel(f)}: ${e.message}`);
      return 2;
    }
  }
  for (const p of plan) {
    if (p.equal) io.out(`ok     ${rel(p.file)}`);
    else if (mode === "write") {
      writeFileSync(p.file, p.next, "utf8");
      io.out(`wrote  ${rel(p.file)}`);
    } else {
      io.out(`DIFF   ${rel(p.file)} (${p.note})`);
      code = 1;
    }
  }
  if (!targets.length) io.out("note   no plain-JS card carries an ecco-design region yet");
  return code;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2));
}
