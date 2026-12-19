// F1 hazard (UI_SPEC 3.1.3 point 3): backdrop blur works across the shadow boundary only while no ANCESTOR of a dock creates a
// backdrop root. So no rule may put filter, opacity below 1, mask, will-change, mix-blend-mode, clip-path or backdrop-filter on
// .ecco-shell, its grid, the docks column, the lip, or a dock slot. Pseudo-elements (the blurred plate copy is .ecco-shell::before,
// a sibling layer) are not ancestors and are allowed. Also: no raw colours in the shell's own CSS (identity rule I5/I14).
import { test } from "node:test";
import assert from "node:assert/strict";
import { ECCO_COMPONENTS_CSS, ECCO_SCENE_CSS, ECCO_TOKENS_CSS } from "../src/design-copy/design-css.ts";
import { SHELL_EXTRA_CSS } from "../src/shell-extras.css.ts";

interface Rule {
  selector: string;
  decls: Array<[string, string]>;
}

function parse(css: string): Rule[] {
  const text = css.replace(/\/\*[\s\S]*?\*\//g, "");
  const rules: Rule[] = [];
  function block(s: string): void {
    let i = 0;
    while (i < s.length) {
      const open = s.indexOf("{", i);
      if (open < 0) break;
      const head = s.slice(i, open).trim();
      let depth = 1;
      let j = open + 1;
      while (j < s.length && depth > 0) {
        if (s[j] === "{") depth++;
        else if (s[j] === "}") depth--;
        j++;
      }
      const body = s.slice(open + 1, j - 1);
      if (head.startsWith("@")) {
        if (/^@(container|media|supports|layer)/.test(head)) block(body);
      } else {
        const decls: Array<[string, string]> = [];
        for (const d of body.split(";")) {
          const k = d.indexOf(":");
          if (k > 0) decls.push([d.slice(0, k).trim().toLowerCase(), d.slice(k + 1).trim()]);
        }
        rules.push({ selector: head, decls });
      }
      i = j;
    }
  }
  block(text);
  return rules;
}

const ANCESTORS = [".ecco-shell", ".ecco-shell__grid", ".ecco-shell__grid--side", ".ecco-shell__grid--band", ".ecco-shell__docks", ".ecco-shell__docks--two", ".ecco-lip", ".ecco-shell__dockslot"];

function lastCompound(sel: string): string {
  let depth = 0;
  let cut = 0;
  for (let i = 0; i < sel.length; i++) {
    const ch = sel[i]!;
    if (ch === "(" || ch === "[") depth++;
    else if (ch === ")" || ch === "]") depth--;
    else if (depth === 0 && (ch === " " || ch === ">" || ch === "+" || ch === "~")) cut = i + 1;
  }
  return sel.slice(cut).trim();
}

const all = [...parse(ECCO_TOKENS_CSS), ...parse(ECCO_COMPONENTS_CSS), ...parse(ECCO_SCENE_CSS), ...parse(SHELL_EXTRA_CSS)];

test("the CSS parser finds the shell's rules", () => {
  assert.ok(all.length > 400);
  assert.ok(all.some((r) => r.selector.includes(".ecco-shell::before")));
});

test("no ancestor of a dock creates a backdrop root (filter, opacity < 1, mask, will-change, mix-blend-mode, clip-path, backdrop-filter)", () => {
  const offenders: string[] = [];
  for (const r of all) {
    for (const sel of r.selector.split(",").map((x) => x.trim())) {
      const last = lastCompound(sel);
      if (last.includes("::")) continue;
      const base = last.replace(/:[a-z-]+(\([^)]*\))?/g, "").replace(/\[[^\]]*\]/g, "");
      const hitsAncestor = ANCESTORS.some((a) => base === a || base.split(".").filter(Boolean).map((c) => `.${c}`).includes(a)) || base === "";
      if (!hitsAncestor || base === "") continue;
      for (const [k, v] of r.decls) {
        const bad =
          (k === "filter" && v !== "none") ||
          (k === "backdrop-filter" && v !== "none") ||
          (k === "-webkit-backdrop-filter" && v !== "none") ||
          (k === "opacity" && Number(v) < 1) ||
          ["mask", "mask-image", "-webkit-mask-image", "will-change", "clip-path"].includes(k) ||
          (k === "mix-blend-mode" && v !== "normal");
        if (bad) offenders.push(`${sel} { ${k}: ${v} }`);
      }
    }
  }
  assert.deepEqual(offenders, []);
});

test("the blurred plate copy is a pseudo-element of the shell (a sibling layer, never an ancestor of a dock)", () => {
  const before = all.filter((r) => r.selector.split(",").some((s) => s.trim() === ".ecco-shell::before"));
  assert.ok(before.length >= 1);
  assert.ok(before.some((r) => r.decls.some(([k, v]) => k === "filter" && v.includes("blur"))));
});

test("a dock paints its own heavy glass (backdrop-filter) and has an opaque fallback for low perf, no backdrop-filter support and reduced transparency", () => {
  assert.match(ECCO_COMPONENTS_CSS, /\.ecco-dock \{[^}]*backdrop-filter: blur\(var\(--ecco-blur-dock\)\)/);
  assert.match(ECCO_COMPONENTS_CSS, /\[data-ecco-perf="low"\] \.ecco-dock/);
  assert.match(ECCO_COMPONENTS_CSS, /@supports not \(\(backdrop-filter: blur\(1px\)\)/);
  assert.match(ECCO_COMPONENTS_CSS, /prefers-reduced-transparency: reduce[\s\S]*?\.ecco-dock/);
});

test("the shell's own CSS reads tokens only: no raw hex or rgb colour, no Home Assistant surface variable (I5, I14)", () => {
  assert.doesNotMatch(SHELL_EXTRA_CSS, /#[0-9a-fA-F]{3,8}\b|rgba?\(/);
  assert.doesNotMatch(SHELL_EXTRA_CSS, /--primary-text-color|--card-background-color|--primary-color|--secondary-text-color|--ha-card/);
  for (const css of [ECCO_TOKENS_CSS, ECCO_COMPONENTS_CSS, ECCO_SCENE_CSS]) assert.doesNotMatch(css, /var\(--(primary-text-color|card-background-color|primary-color|secondary-text-color|ha-card-)/);
});

test("every loop stops under prefers-reduced-motion and data-ecco-motion off (route packets and the plate crossfade)", () => {
  assert.match(ECCO_SCENE_CSS, /prefers-reduced-motion: reduce\)[\s\S]*?\.ecco-route--pk[\s\S]*?animation: none/);
  assert.match(ECCO_SCENE_CSS, /\[data-ecco-motion="off"\] \.ecco-route--pk/);
  assert.match(SHELL_EXTRA_CSS, /prefers-reduced-motion: reduce\)[\s\S]*?animation: none/);
  assert.match(SHELL_EXTRA_CSS, /data-ecco-motion="off"/);
});

test("the docked gauge has a glass disc behind its figure (legible over a bright plate), opaque-friendly under perf low and reduced transparency", () => {
  assert.match(SHELL_EXTRA_CSS, /\.ecco-scene__gauge::before \{[^}]*background: var\(--ecco-pin-fill\)/);
  assert.match(SHELL_EXTRA_CSS, /\[data-ecco-perf="low"\] \.ecco-scene__gauge::before/);
  assert.match(SHELL_EXTRA_CSS, /prefers-reduced-transparency: reduce\)[\s\S]*?\.ecco-scene__gauge::before/);
});

test("a page's focus tones the routes outside its subject down, never off: reduced strength, not hidden (L2-C2)", () => {
  const m = /\.ecco-scene__routes g\[data-dim\] \{([^}]*)\}/.exec(SHELL_EXTRA_CSS);
  assert.ok(m, "the dim rule exists");
  const opacity = /opacity:\s*([\d.]+)/.exec(m![1]!);
  assert.ok(opacity && Number(opacity[1]) >= 0.3 && Number(opacity[1]) < 1, "dimmed but clearly visible");
  assert.doesNotMatch(m![1]!, /display:\s*none|visibility:\s*hidden/);
});
