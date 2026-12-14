import { test } from "node:test";
import assert from "node:assert/strict";
import { GAUGE_TICKS, gaugeArc, gaugePoint, gaugeSvg } from "../src/view/gauge.ts";
import { GAUGE_EVENT, GAUGE_REQUEST_EVENT, parseGaugeModel, sameGauge } from "../src/model/gaugeModel.ts";

const count = (s: string, re: RegExp): number => (s.match(re) ?? []).length;

test("geometry: a 270 degree sweep from 135 to 405 degrees on radius 86 in a 220 box", () => {
  const start = gaugePoint(0, 86);
  const end = gaugePoint(100, 86);
  assert.ok(Math.abs(start.x - (110 + 86 * Math.cos((135 * Math.PI) / 180))) < 1e-9);
  assert.ok(Math.abs(end.x - (110 + 86 * Math.cos((405 * Math.PI) / 180))) < 1e-9);
  const mid = gaugePoint(50, 86);
  assert.ok(Math.abs(mid.x - 110) < 1e-9 && mid.y < 110 - 80, "the half-way point is straight up");
  assert.match(gaugeArc(0, 100, 86), /^M\d/);
  assert.match(gaugeArc(0, 100, 86), / 0 1 1 /, "a 270 degree arc is a large arc");
  assert.match(gaugeArc(0, 30, 86), / 0 0 1 /, "a short arc is a small arc");
});

test("51 ticks, a major one every 10 points, those at or below the level lit", () => {
  const g = gaugeSvg({ level: 57, target: 80, predicted: 76 });
  assert.equal(GAUGE_TICKS, 51);
  assert.equal(count(g.svg, /class="ecco-gauge__tick"/g), 51);
  assert.equal(count(g.svg, /data-major/g), 11);
  assert.equal(count(g.svg, /data-lit/g), 29, "ticks at 0, 2, ... 56");
  assert.equal(g.lit, 29);
  assert.equal(g.valueText, "57");
});

test("track, fill, predicted arc (level to min(predicted, target)) and the target flag", () => {
  const g = gaugeSvg({ level: 57, target: 80, predicted: 90 });
  assert.equal(count(g.svg, /ecco-gauge__track/g), 1);
  assert.equal(count(g.svg, /ecco-gauge__fill/g), 1);
  assert.match(g.svg, /ecco-gauge__fill" d="[^"]+" pathLength="100" style="--ecco-p:57.0"/);
  assert.equal(count(g.svg, /ecco-gauge__pred/g), 1);
  const pred = /ecco-gauge__pred" d="M([\d.]+) ([\d.]+) A86 86 0 \d 1 ([\d.]+) ([\d.]+)"/.exec(g.svg)!;
  const toTarget = gaugePoint(80, 86);
  assert.ok(Math.abs(Number(pred[3]) - toTarget.x) < 0.06 && Math.abs(Number(pred[4]) - toTarget.y) < 0.06, "the predicted arc stops at the target flag when the prediction is beyond it");
  assert.match(g.svg, /ecco-gauge__flag-text[^>]*>80</);
  const below = gaugeSvg({ level: 57, target: 80, predicted: 70 });
  const p2 = /ecco-gauge__pred" d="M[\d.]+ [\d.]+ A86 86 0 \d 1 ([\d.]+) ([\d.]+)"/.exec(below.svg)!;
  assert.ok(Math.abs(Number(p2[1]) - gaugePoint(70, 86).x) < 0.06, "a prediction below the target ends left of the flag");
});

test("a null level draws the track only and '--': no fill, no lit tick, no predicted arc, never a number", () => {
  const g = gaugeSvg({ level: null, target: 80, predicted: 76 });
  assert.equal(g.valueText, "--");
  assert.equal(count(g.svg, /ecco-gauge__fill/g), 0);
  assert.equal(count(g.svg, /ecco-gauge__pred/g), 0);
  assert.equal(count(g.svg, /data-lit/g), 0);
  assert.equal(count(g.svg, /ecco-gauge__track/g), 1);
});

test("no target draws no flag; out-of-range numbers are clamped, NaN is unknown", () => {
  assert.equal(count(gaugeSvg({ level: 50, target: null, predicted: null }).svg, /flag/g), 0);
  assert.equal(gaugeSvg({ level: 150, target: 80, predicted: null }).valueText, "100");
  assert.equal(gaugeSvg({ level: Number.NaN, target: 80, predicted: null }).valueText, "--");
  assert.equal(count(gaugeSvg({ level: 80, target: 80, predicted: 90 }).svg, /ecco-gauge__pred/g), 0, "level at the target: nothing left to predict");
});

test("the child's model is range-checked and cleaned: anything malformed is 'no model' (the child keeps its own gauge)", () => {
  assert.equal(GAUGE_EVENT, "ecco-scene-gauge");
  assert.equal(GAUGE_REQUEST_EVENT, "ecco-scene-gauge-request");
  const ok = { level: 57, target: 80, predicted: 76, caption: "23 points to go", ariaLabel: "Charging, 57 percent of 80" };
  assert.deepEqual(parseGaugeModel(ok), ok);
  assert.deepEqual(parseGaugeModel({ ...ok, level: null }), { ...ok, level: null });
  for (const bad of [null, undefined, "x", 5, { ...ok, level: 101 }, { ...ok, level: -1 }, { ...ok, target: "80" }, { ...ok, predicted: Number.NaN }, { ...ok, caption: 5 }, { ...ok, ariaLabel: undefined }]) assert.equal(parseGaugeModel(bad), null, JSON.stringify(bad));
  const long = parseGaugeModel({ ...ok, caption: `${"x".repeat(300)}\u00e9` })!;
  assert.ok(long.caption.length <= 200 && !/[^\x20-\x7e]/.test(long.caption));
  assert.equal(parseGaugeModel({ ...ok, caption: "a\u00e9b" })!.caption, "a b");
});

test("sameGauge: the shell re-renders only when the model really changed (a child may re-send it at any time)", () => {
  const m = { level: 57, target: 80, predicted: 76, caption: "23 points to go", ariaLabel: "Charging" };
  assert.equal(sameGauge(null, null), true);
  assert.equal(sameGauge(m, { ...m }), true);
  assert.equal(sameGauge(m, null), false);
  assert.equal(sameGauge(null, m), false);
  for (const change of [{ level: 58 }, { level: null }, { target: 85 }, { predicted: null }, { caption: "x" }, { ariaLabel: "y" }]) assert.equal(sameGauge(m, { ...m, ...change }), false, JSON.stringify(change));
});
