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
