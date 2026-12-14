import test from "node:test";
import assert from "node:assert/strict";
import { ICON_NAMES, ICON_PATHS, icon, iconId, isIconName, sprite } from "../src/icons.ts";
import type { IconName } from "../src/icons.ts";

// ---- a small SVG path reader: exact bounding box including arcs, so an icon that leaves the 24 x 24 grid is found --------------------
type Box = { x0: number; y0: number; x1: number; y1: number };
const grow = (b: Box, x: number, y: number): void => {
  b.x0 = Math.min(b.x0, x);
  b.y0 = Math.min(b.y0, y);
  b.x1 = Math.max(b.x1, x);
  b.y1 = Math.max(b.y1, y);
};

function arcExtremes(b: Box, x1: number, y1: number, rxIn: number, ryIn: number, large: number, sweep: number, x2: number, y2: number): void {
  // rotation is always 0 in these icons; the standard endpoint to centre conversion
  let rx = Math.abs(rxIn);
  let ry = Math.abs(ryIn);
  if (rx === 0 || ry === 0) return;
  const dx = (x1 - x2) / 2;
  const dy = (y1 - y2) / 2;
  const lam = (dx * dx) / (rx * rx) + (dy * dy) / (ry * ry);
  if (lam > 1) {
    rx *= Math.sqrt(lam);
    ry *= Math.sqrt(lam);
  }
  const num = rx * rx * ry * ry - rx * rx * dy * dy - ry * ry * dx * dx;
  const den = rx * rx * dy * dy + ry * ry * dx * dx;
  const k = (large === sweep ? -1 : 1) * Math.sqrt(Math.max(0, num / den));
  const cxp = (k * rx * dy) / ry;
  const cyp = (-k * ry * dx) / rx;
  const cx = cxp + (x1 + x2) / 2;
  const cy = cyp + (y1 + y2) / 2;
  const ang = (ux: number, uy: number, vx: number, vy: number): number => Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy);
  const t1 = ang(1, 0, (dx - cxp) / rx, (dy - cyp) / ry);
  let dt = ang((dx - cxp) / rx, (dy - cyp) / ry, (-dx - cxp) / rx, (-dy - cyp) / ry);
  if (!sweep && dt > 0) dt -= 2 * Math.PI;
  if (sweep && dt < 0) dt += 2 * Math.PI;
  for (let q = 0; q < 4; q += 1) {
    const a = (q * Math.PI) / 2;
    // is angle a inside [t1, t1 + dt]?
    let d = (a - t1) % (2 * Math.PI);
    if (dt >= 0 ? d < 0 : d > 0) d += dt >= 0 ? 2 * Math.PI : -2 * Math.PI;
    if (Math.abs(d) <= Math.abs(dt)) grow(b, cx + rx * Math.cos(a), cy + ry * Math.sin(a));
  }
  grow(b, x1, y1);
  grow(b, x2, y2);
}

function pathBox(d: string): Box {
  const tokens = d.match(/[a-zA-Z]|-?\d*\.?\d+(?:e-?\d+)?/g) as string[];
  const b: Box = { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
  let i = 0;
  let cmd = "";
  let x = 0;
  let y = 0;
  let sx = 0;
  let sy = 0;
  let last: [number, number] | null = null; // the second control point of the previous cubic, for a smooth one
  const num = (): number => {
    const t = tokens[i];
    i += 1;
    assert.ok(t !== undefined && !/^[a-zA-Z]$/.test(t), `number expected in ${d}`);
    return Number(t);
  };
  while (i < tokens.length) {
    const t = tokens[i] as string;
    if (/^[a-zA-Z]$/.test(t)) {
      cmd = t;
      i += 1;
      if (cmd === "z" || cmd === "Z") {
        x = sx;
        y = sy;
        continue;
      }
    }
    const rel = cmd === cmd.toLowerCase();
    switch (cmd.toUpperCase()) {
      case "M": {
        const nx = num();
        const ny = num();
        x = rel ? x + nx : nx;
        y = rel ? y + ny : ny;
        sx = x;
        sy = y;
        grow(b, x, y);
        cmd = rel ? "l" : "L"; // further pairs after a move are line-tos
        break;
      }
      case "L": {
        const nx = num();
        const ny = num();
        x = rel ? x + nx : nx;
        y = rel ? y + ny : ny;
        grow(b, x, y);
        break;
      }
      case "H": {
        const nx = num();
        x = rel ? x + nx : nx;
        grow(b, x, y);
        break;
      }
      case "V": {
        const ny = num();
        y = rel ? y + ny : ny;
        grow(b, x, y);
        break;
      }
      case "S": {
        const c1: [number, number] = last ? [2 * x - last[0], 2 * y - last[1]] : [x, y];
        grow(b, c1[0], c1[1]);
        const cx2 = num();
        const cy2 = num();
        const nx = num();
        const ny = num();
        const a2: [number, number] = [rel ? x + cx2 : cx2, rel ? y + cy2 : cy2];
        const e: [number, number] = [rel ? x + nx : nx, rel ? y + ny : ny];
        grow(b, a2[0], a2[1]);
        grow(b, e[0], e[1]);
        last = a2;
        x = e[0];
        y = e[1];
        continue;
      }
      case "C": {
        // a cubic stays inside the hull of its control points, so the control polygon is a safe (slightly generous) bound
        for (let k = 0; k < 3; k += 1) {
          const nx = num();
          const ny = num();
          grow(b, rel ? x + nx : nx, rel ? y + ny : ny);
          if (k === 1) last = [rel ? x + nx : nx, rel ? y + ny : ny];
          if (k === 2) {
            x = rel ? x + nx : nx;
            y = rel ? y + ny : ny;
          }
        }
        break;
      }
      case "A": {
        const rx = num();
        const ry = num();
        num(); // rotation
        const large = num();
        const sweep = num();
        const nx = num();
        const ny = num();
        const ex = rel ? x + nx : nx;
        const ey = rel ? y + ny : ny;
        arcExtremes(b, x, y, rx, ry, large, sweep, ex, ey);
        x = ex;
        y = ey;
        break;
      }
      default:
        assert.fail(`unsupported path command ${cmd} in ${d}`);
    }
    if (cmd.toUpperCase() !== "C") last = null;
  }
  return b;
}

test("40 icons: the 32 of the design system plus the 8 named by UI_SPEC 2.6, each name once", () => {
  assert.equal(ICON_NAMES.length, 40);
  assert.equal(new Set(ICON_NAMES).size, 40);
  for (const n of ["sun", "pylon", "home", "battery", "clock", "plug", "target", "leaf", "swap", "heart", "chevron", "forecast", "inverter", "alert", "moon", "shield", "shieldcheck", "bolt", "calendar", "info", "check", "stop", "gauge", "sparkle", "chart", "lock", "undo", "bell", "eye", "arrowin", "arrowout", "close", "cloud", "sliders", "play", "pause", "menu", "plus", "minus", "back"]) {
    assert.ok(isIconName(n), n);
  }
});

test("every path uses only the commands the reader knows and stays inside the 24 x 24 grid", () => {
  for (const n of ICON_NAMES) {
    const d = ICON_PATHS[n];
    assert.match(d, /^[MmLlHhVvAaCcSsZz0-9 .,-]+$/, n);
    const b = pathBox(d);
    for (const v of [b.x0, b.y0, b.x1, b.y1]) assert.ok(Number.isFinite(v), `${n} has a finite box`);
    assert.ok(b.x0 >= 1.9 && b.y0 >= 1.9 && b.x1 <= 22.1 && b.y1 <= 22.1, `${n} stays inside the grid with a margin: ${JSON.stringify(b)}`);
    assert.ok(b.x1 - b.x0 >= 6 || b.y1 - b.y0 >= 6, `${n} is not a speck: ${JSON.stringify(b)}`);
  }
});

test("the bounding box reader is itself right: a circle of radius 4.5 at 12,12 spans 7.5 to 16.5 (so the grid test cannot pass by accident)", () => {
  const b = pathBox("M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9z");
  assert.ok(Math.abs(b.x0 - 7.5) < 1e-6 && Math.abs(b.x1 - 16.5) < 1e-6 && Math.abs(b.y0 - 7.5) < 1e-6 && Math.abs(b.y1 - 16.5) < 1e-6, JSON.stringify(b));
  const out = pathBox("M2 12 a12 12 0 0 1 20 0");
  assert.ok(Math.abs(out.y0 - 6.6332) < 0.01, `an arc that rises above its end points is measured: ${JSON.stringify(out)}`);
});

test("sprite: one hidden svg with a symbol per requested icon, in order, duplicates dropped", () => {
  const s = sprite(["sun", "home", "sun", "battery"]);
  assert.match(s, /^<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">/);
  assert.ok(s.endsWith("</svg>"));
  assert.deepEqual([...s.matchAll(/<symbol id="([^"]+)"/g)].map((m) => m[1]), ["i-sun", "i-home", "i-battery"]);
  assert.equal(sprite(["sun"]), sprite(["sun"]), "deterministic");
  assert.ok(s.includes(`d="${ICON_PATHS.sun}"`));
  assert.equal(sprite([]), '<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute"></svg>');
});

test("sprite and icon refuse an unknown name loudly (a coding error, never a silently missing glyph)", () => {
  assert.throws(() => sprite(["sun", "nope" as IconName]), RangeError);
  assert.throws(() => icon("nope" as IconName), RangeError);
  assert.throws(() => sprite(["__proto__" as IconName]), RangeError);
  assert.throws(() => sprite(["constructor" as IconName]), RangeError);
});

test("icon: a decorative svg that references its symbol", () => {
  assert.equal(icon("sun"), '<svg class="ecco-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#i-sun"/></svg>');
  assert.match(icon("alert", { size: "lg" }), /class="ecco-icon ecco-icon--lg"/);
  assert.match(icon("alert", { size: "sm", cls: "ecco-t-warn" }), /class="ecco-icon ecco-icon--sm ecco-t-warn"/);
  assert.ok(!icon("alert", { cls: 'x" onload="y' }).includes("onload"), "an unsafe class is dropped");
  assert.equal(iconId("sun"), "i-sun");
});

test("the markup is plain ASCII and uses only attributes a shadow root accepts", () => {
  assert.match(sprite([...ICON_NAMES]), /^[\x20-\x7e]*$/);
  assert.ok(!/(javascript:|<script|on[a-z]+=)/i.test(sprite([...ICON_NAMES])));
});
