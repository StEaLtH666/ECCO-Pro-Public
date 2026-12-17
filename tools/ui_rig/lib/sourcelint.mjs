// The source checks of the identity rules (UI_SPEC 1.4): I5 no raw hex colour in a card source outside the design package, I12 a disabled feature button has no
// gradient, I14 no card reads a Home Assistant surface variable (--primary-text-color, --card-background-color ...) to paint its own surface and text.
// Plain functions over text, so a test can seed a failing source; lintTree reads the card folders of a worktree (read-only).
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join, relative } from 'node:path';

export const HA_SURFACE_VARS = ['--primary-text-color', '--secondary-text-color', '--card-background-color', '--ha-card-background', '--primary-background-color', '--secondary-background-color', '--lovelace-background'];

const strip = (s) => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
/** Raw hex colours (#rgb, #rrggbb, #rrggbbaa) in a source text; comments are skipped. */
export function rawHex(text) {
  const out = [];
  strip(text).split('\n').forEach((line, i) => { for (const m of line.matchAll(/#[0-9a-fA-F]{3,8}\b/g)) if ([4, 5, 7, 9].includes(m[0].length)) out.push({ line: i + 1, value: m[0] }); });
  return out;
}
/** Reads of Home Assistant surface variables: var(--primary-text-color ...). */
export function surfaceVarReads(text) {
  const out = [];
  strip(text).split('\n').forEach((line, i) => { for (const v of HA_SURFACE_VARS) if (line.includes(`var(${v}`)) out.push({ line: i + 1, value: v }); });
  return out;
}
/** I12: in a stylesheet, every rule whose selector names a disabled feature (or primary) button must not set a gradient background. */
export function disabledGradient(css) {
  const out = [];
  const re = /([^{}]+)\{([^{}]*)\}/g;
  for (const m of strip(css).matchAll(re)) {
    const sel = m[1].trim();
    if (/\.ecco-btn--(feature|primary)\b[^,{]*(\[disabled\]|:disabled|\[aria-disabled)/.test(sel) && /gradient\(/.test(m[2])) out.push({ selector: sel.slice(0, 80) });
  }
  return out;
}

const SKIP_DIRS = new Set(['node_modules', 'dist', 'dist-private', 'test', 'examples', 'preview', '.git']);
function* walk(dir) {
  for (const n of readdirSync(dir)) {
    if (SKIP_DIRS.has(n)) continue;
    const p = join(dir, n);
    const st = statSync(p);
    if (st.isDirectory()) yield* walk(p); else if (/\.(ts|js|mjs|css)$/.test(n)) yield p;
  }
}
/** Lint the source of the named card packages of a worktree. `allowHex`: file name patterns that may hold raw hex (the design package, the tokens). */
export function lintTree(worktree, cards, { allowHex = [/ecco-design[\\/]/, /tokens\.css$/, /\.css\.ts$/] } = {}) {
  const findings = [];
  for (const card of cards) {
    const root = join(worktree, 'frontend', card);
    if (!existsSync(root)) { findings.push({ rule: 'missing', file: card, detail: 'no such card folder' }); continue; }
    for (const file of walk(root)) {
      const rel = relative(worktree, file).replace(/\\/g, '/');
      const text = readFileSync(file, 'utf8');
      if (!allowHex.some((re) => re.test(rel))) for (const h of rawHex(text)) findings.push({ rule: 'I5-raw-hex', file: rel, line: h.line, detail: h.value });
      for (const v of surfaceVarReads(text)) findings.push({ rule: 'I14-surface-variable', file: rel, line: v.line, detail: v.value });
      if (file.endsWith('.css') || /css`|styles\s*=/.test(text)) for (const g of disabledGradient(text)) findings.push({ rule: 'I12-disabled-gradient', file: rel, detail: g.selector });
    }
  }
  return findings;
}
