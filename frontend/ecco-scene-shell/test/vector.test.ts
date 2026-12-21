import { test } from "node:test";
import assert from "node:assert/strict";
import { V4_ROUTING } from "../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import { DAY, NIGHT, moonSvg, vectorDataUrl, vectorSceneSvg } from "../src/scene/vector.ts";

const night = vectorSceneSvg({ night: true });
const day = vectorSceneSvg({ night: false });
const count = (s: string, re: RegExp): number => (s.match(re) ?? []).length;

test("the fallback is drawn on the plate canvas 1448 x 1086 (anchors, crops, pins and routes line up)", () => {
  assert.match(night, /viewBox="0 0 1448 1086"/);
  assert.match(night, /preserveAspectRatio="xMidYMid slice"/);
  assert.deepEqual([V4_ROUTING.canvas.width, V4_ROUTING.canvas.height], [1448, 1086]);
});

test("it is drawn, not a gradient: sky, ridges, lawn, path, array, house, windows, inverter, pool, cabinet, pylon, hedges and lamps", () => {
  assert.ok(count(night, /<(path|rect|circle|ellipse|line|polygon)\b/g) >= 120, "a real drawing has many shapes");
  for (const part of ["ecco-vs-sky", "ecco-vs-lawn", "ecco-vs-panel", "ecco-vs-pool", "ecco-vs-win", "ecco-vs-lamp"]) assert.match(night, new RegExp(`id="${part}"`));
  assert.ok(count(night, /fill="url\(#ecco-vs-win\)"/g) >= 5, "five lit windows (and the porch)");
});

test("it carries no text, no image, no external reference and no script", () => {
  for (const s of [night, day]) {
    assert.doesNotMatch(s, /<text|<image|<script|<foreignObject|href=|xlink:|https?:\/\/(?!www\.w3\.org\/2000\/svg)/);
    assert.ok(!/[^\x20-\x7e]/.test(s), "plain ASCII");
  }
});

test("the equipment stands on the V4 anchors, so the V4 routes end on the right things", () => {
  const a = V4_ROUTING.anchors;
  const eq = Object.fromEntries(V4_ROUTING.equipment.map((e) => [e.label, e]));
  const inside = (e: { x: number; y: number; w: number; h: number }, p: { x: number; y: number }): boolean => p.x >= e.x && p.x <= e.x + e.w && p.y >= e.y && p.y <= e.y + e.h;
  assert.ok(inside(eq["Battery cabinet"]!, a.battery_cabinet) && inside(eq["Array 1"]!, a.main_pv) && inside(eq["Pylon"]!, a.pylon_light));
  // the cabinet, the first array, the second array, the inverter and the pylon light are drawn at those places
  assert.match(night, /M100 432 L170 438 L170 526 L100 516Z/, "cabinet front inside the cabinet box 93..207 x 393..527");
  assert.match(night, /M500 298 L810 284 L812 440 L480 452Z/, "array 1 inside 478..812 x 256..448");
  assert.match(night, /M992 486 L1118 545 L1299 500 L1171 446Z/, "array 2 inside 985..1301 x 443..555");
  assert.match(night, /<rect x="958" y="526" width="60" height="112"/, "inverter inside 954..1026 x 526..650");
  assert.match(night, /<circle cx="1319.5" cy="89.5" r="5"/, "pylon top light on the pylon_light anchor");
  assert.match(night, /<rect x="905" y="256" width="72" height="222"/, "chimney box");
});

test("night draws stars, a moon and glowing windows; day drops them (windows at 25 %, lamps nearly off, a blue sky)", () => {
  assert.ok(count(night, /<circle[^>]*r="2"/g) >= 2 && night.includes(NIGHT.skyTop) && count(night, /stop-opacity="1"/g) >= 2);
  assert.ok(night.includes('fill="#e8eefc"'), "moon");
  assert.ok(!day.includes('fill="#cfe1ff"') && !day.includes('fill="#e8eefc"'), "no stars or moon by day");
  assert.ok(day.includes(DAY.skyTop) && day.includes("#2f6b3a"), "day sky and lawn");
  assert.ok(day.includes('stop-opacity="0.25"'), "window glow at 25 %");
  assert.equal(DAY.skyTop, "#6fb1ea");
  assert.equal(DAY.skyLow, "#cfe6fb");
  assert.equal(NIGHT.skyTop, "#070f26");
  assert.equal(NIGHT.skyLow, "#274a6b");
});

test("the glows read --ecco-scene-lamp (inline use); an image copy gets a fixed colour instead", () => {
  assert.match(night, /stop-color:rgb\(var\(--ecco-scene-lamp\)\)/);
  const url = vectorDataUrl({ night: true });
  assert.ok(url.startsWith("data:image/svg+xml;utf8,"));
  const decoded = decodeURIComponent(url.slice("data:image/svg+xml;utf8,".length));
  assert.doesNotMatch(decoded, /var\(--/);
  assert.match(decoded, /xmlns="http:\/\/www\.w3\.org\/2000\/svg"/);
  assert.ok(!url.includes('"') && !url.includes("<"), "safe inside a CSS url()");
});

test("moon: a fixed disc without sun data; a phase draws the lit part (new = dark disc, full = whole disc, waxing right, waning left)", () => {
  assert.match(moonSvg(100, 100, 30, null), /<circle cx="100" cy="100" r="30" fill="#e8eefc"/);
  assert.doesNotMatch(moonSvg(100, 100, 30, 0), /<path/);
  const full = moonSvg(100, 100, 30, 0.5);
  assert.match(full, /<path d="M100 70 A30 30 0 0 [01] 100 130 A30 30 0 0 [01] 100 70Z"/, "a full moon is the whole disc");
  const wax = moonSvg(100, 100, 30, 0.1);
  assert.match(wax, /A30 30 0 0 1 100 130 A\d+(\.\d)? 30 0 0 0 100 70Z/, "crescent, lit on the right");
  const wane = moonSvg(100, 100, 30, 0.9);
  assert.match(wane, /A30 30 0 0 0 100 130 A\d+(\.\d)? 30 0 0 1 100 70Z/, "crescent, lit on the left");
  assert.match(moonSvg(100, 100, 30, 0.35), /A30 30 0 0 1 100 130 A\d+(\.\d)? 30 0 0 1 100 70Z/, "waxing gibbous");
});

test("night and day are two palette objects; the drawing differs but keeps the same size", () => {
  assert.notEqual(night, day);
  assert.ok(Math.abs(night.length - day.length) < night.length * 0.2);
});

// ---- the Christmas option (L1-C3, owner decision D1) ---------------------------------------------------------------------------
import { MAIN_ROOF, ROOF_LINES, TREE_BOX, TREE_WRAPS, christmasLayers, snowflakes } from "../src/scene/christmas.ts";

const xmasNight = vectorSceneSvg({ night: true, christmas: true });
const xmasDay = vectorSceneSvg({ night: false, christmas: true });

test("Christmas off (or absent) draws exactly the garden as before: byte for byte", () => {
  assert.equal(vectorSceneSvg({ night: true, christmas: false }), night);
  assert.equal(vectorSceneSvg({ night: false, christmas: false }), day);
  assert.equal(vectorSceneSvg({ night: true, moonPhase: 0.3 }), vectorSceneSvg({ night: true, moonPhase: 0.3, christmas: false }));
});

test("Christmas adds warm lights on the roof lines, wrapped trees, a tree, a wreath, frost and light snow (day and night variants)", () => {
  for (const [label, svg] of [["night", xmasNight], ["day", xmasDay]] as const) {
    assert.ok(svg.length > (label === "night" ? night : day).length + 2000, `${label}: the layer is drawn`);
    for (const d of ROOF_LINES) assert.ok(svg.includes(`d="${d}"`), `${label}: lights along ${d}`);
    assert.ok(count(svg, /stroke-dasharray="0\.1 \d+"/g) >= ROOF_LINES.length * 3 + TREE_WRAPS.length * 2 + 3, `${label}: dotted bulb strings`);
    assert.ok(svg.includes("#ffb256") && svg.includes("#fff1c9"), `${label}: warm white and amber bulbs`);
    assert.ok(svg.includes('fill="#ffd966"'), `${label}: the star on the tree`);
    assert.ok(svg.includes("#2f7a45") && svg.includes("#d9483b"), `${label}: a wreath with a bow`);
    assert.ok(count(svg, /<circle cx="[\d.]+" cy="[\d.]+" r="[\d.]+" opacity="[\d.]+"\/>/g) >= 46, `${label}: light snow (46 flakes)`);
    assert.ok(svg.includes(`d="${MAIN_ROOF}" fill="#f2f7fb"`), `${label}: frost on the main roof`);
  }
  assert.notEqual(xmasNight, xmasDay);
  assert.ok(xmasNight.includes('opacity="0.36"') && !xmasDay.includes('opacity="0.36"'), "the bulb glow is strong at night only");
  assert.ok(xmasNight.includes("#0f4a2c") && xmasDay.includes("#1c6b3d"), "two greens for the tree");
});

test("Christmas lights are the drawn scene's own lights: day has them at half strength, night full", () => {
  assert.match(xmasDay, /stroke="#fff1c9"[^>]*opacity="0\.5"/);
  assert.match(xmasNight, /stroke="#fff1c9"[^>]*opacity="1"/);
});

test("the Christmas layer is plain drawing: no text, no image, no URL, ASCII only, valid number formats, deterministic", () => {
  for (const s of [xmasNight, xmasDay]) {
    assert.doesNotMatch(s, /<text|<image|<script|<foreignObject|href=|xlink:|https?:\/\/(?!www\.w3\.org\/2000\/svg)/);
    assert.ok(!/[^\x20-\x7e]/.test(s), "plain ASCII");
    assert.doesNotMatch(s, /NaN|undefined|Infinity/);
  }
  assert.equal(vectorSceneSvg({ night: true, christmas: true }), xmasNight);
  assert.equal(snowflakes(true), snowflakes(true));
  assert.deepEqual(christmasLayers(false), christmasLayers(false));
});

test("the tree stands clear of every power route (24 plate px or more) and of the equipment boxes", () => {
  const near = (px: number, py: number, ax: number, ay: number, bx: number, by: number): number => {
    const dx = bx - ax;
    const dy = by - ay;
    const t = dx === 0 && dy === 0 ? 0 : Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)));
    return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
  };
  const b = TREE_BOX;
  const gap = (ax: number, ay: number, bx: number, by: number): number => {
    let best = Infinity;
    for (let i = 0; i <= 40; i++) {
      const px = b.x + (b.w * i) / 40;
      for (const py of [b.y, b.y + b.h]) best = Math.min(best, near(px, py, ax, ay, bx, by));
      const qy = b.y + (b.h * i) / 40;
      for (const px2 of [b.x, b.x + b.w]) best = Math.min(best, near(px2, qy, ax, ay, bx, by));
    }
    const inside = (ax >= b.x && ax <= b.x + b.w && ay >= b.y && ay <= b.y + b.h) || (bx >= b.x && bx <= b.x + b.w && by >= b.y && by <= b.y + b.h);
    return inside ? 0 : best;
  };
  for (const [name, pts] of Object.entries(V4_ROUTING.power)) {
    for (let i = 1; i < pts.length; i++) assert.ok(gap(pts[i - 1]!.x, pts[i - 1]!.y, pts[i]!.x, pts[i]!.y) >= 24, `${name} segment ${i}`);
  }
  for (const e of V4_ROUTING.equipment) assert.ok(b.x + b.w < e.x || e.x + e.w < b.x || b.y + b.h < e.y || e.y + e.h < b.y, `${e.label}`);
  for (const a of Object.values(V4_ROUTING.anchors)) assert.ok(a.x < b.x - 24 || a.x > b.x + b.w + 24 || a.y < b.y - 24 || a.y > b.y + b.h + 24, `anchor ${a.label}`);
});

test("the image copy for the blurred chrome carries the Christmas layer too, with no page variable", () => {
  const url = vectorDataUrl({ night: true, christmas: true });
  const decoded = decodeURIComponent(url.slice("data:image/svg+xml;utf8,".length));
  assert.ok(decoded.includes("#ffd966"));
  assert.doesNotMatch(decoded, /var\(--/);
});
