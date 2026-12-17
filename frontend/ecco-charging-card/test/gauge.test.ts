import { test } from "node:test";
import assert from "node:assert/strict";
import { arcPath, arcPoint, gaugeGeometry, gaugeSvg, ringSvg } from "../src/view/gauge.ts";

test("the arc runs 270 degrees: it starts lower left and ends lower right, on the specification's numbers", () => {
  const a = arcPoint(0, 86);
  const b = arcPoint(100, 86);
  assert.equal(a.x.toFixed(1), "49.2");
  assert.equal(a.y.toFixed(1), "170.8");
  assert.equal(b.x.toFixed(1), "170.8");
  assert.equal(b.y.toFixed(1), "170.8");
  assert.equal(arcPath(0, 100), "M49.2 170.8 A86 86 0 1 1 170.8 170.8");
  const top = arcPoint(50, 86);
  assert.equal(top.x.toFixed(1), "110.0");
  assert.equal(top.y.toFixed(1), "24.0");
});

test("51 ticks, a major one every 10 points, the ones at or below the level lit", () => {
  const g = gaugeGeometry(57, 80, 80);
  assert.equal(g.ticks.length, 51);
  assert.equal(g.ticks.filter((t) => t.major).length, 11);
  assert.deepEqual(g.ticks.filter((t) => t.major).map((t) => t.at), [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]);
  const lit = g.ticks.filter((t) => t.lit).map((t) => t.at);
  assert.equal(Math.max(...lit), 56);
  assert.equal(lit.length, 29);
  for (const t of g.ticks) assert.equal(t.lit, t.at <= 57);
});

test("the target is a flag at the target, labelled with the rounded number", () => {
  const g = gaugeGeometry(57, 80, null);
  assert.ok(g.flag);
  assert.equal(g.flag?.label, "80");
  const t = arcPoint(80, 86);
  assert.equal(g.flag?.line.x1.toFixed(1), t.x.toFixed(1));
  assert.equal(g.flag?.line.y1.toFixed(1), t.y.toFixed(1));
  assert.equal(gaugeGeometry(57, 79.6, null).flag?.label, "80");
});

test("the predicted arc is dotted from the level to min(predicted, target); below the target it ends left of the flag", () => {
  assert.equal(gaugeGeometry(57, 80, 80).predictedEnd, 80);
  assert.equal(gaugeGeometry(57, 80, 95).predictedEnd, 80, "never past the target");
  assert.equal(gaugeGeometry(57, 80, 76).predictedEnd, 76, "a prediction under the target ends before the flag");
  assert.equal(gaugeGeometry(57, 80, 50).predictedEnd, null, "a prediction at or below the level draws nothing");
  assert.equal(gaugeGeometry(57, 80, null).predictedEnd, null);
  const svg = gaugeSvg(57, 80, 76);
  assert.match(svg, /class="ecco-gauge__pred"/);
  assert.match(svg, /pathLength="19\.0"/, "dash units are points of the arc");
});

test("level null draws the track only: no fill, no lit tick, no predicted arc, and never a NaN", () => {
  const g = gaugeGeometry(null, 80, 80);
  assert.equal(g.fill, null);
  assert.equal(g.predicted, null);
  assert.equal(g.predictedEnd, null);
  assert.equal(g.ticks.some((t) => t.lit), false);
  const svg = gaugeSvg(null, 80, 80);
  assert.doesNotMatch(svg, /ecco-gauge__fill|ecco-gauge__pred|data-lit/);
  assert.doesNotMatch(svg, /NaN|undefined|Infinity/);
  assert.match(svg, /ecco-gauge__track/);
  assert.match(svg, /ecco-gauge__flag-text/);
});

test("bad numbers are never drawn", () => {
  for (const bad of [Number.NaN, Number.POSITIVE_INFINITY, "57" as unknown as number, undefined as unknown as number]) {
    const svg = gaugeSvg(bad, bad, bad);
    assert.doesNotMatch(svg, /NaN|undefined|Infinity/);
    assert.doesNotMatch(svg, /ecco-gauge__fill/);
    assert.doesNotMatch(svg, /ecco-gauge__flag/);
  }
  assert.doesNotMatch(gaugeSvg(150, -5, 400), /NaN/);
  assert.equal(gaugeGeometry(150, null, null).level, 100, "a level above 100 is clamped to the arc, never beyond it");
});

test("the svg is decorative and carries no entity id or colour", () => {
  const svg = gaugeSvg(57.4, 80, 80, 220);
  assert.match(svg, /aria-hidden="true"/);
  assert.match(svg, /--ecco-p:57\.4/);
  assert.doesNotMatch(svg, /#[0-9a-fA-F]{3,8}\b|rgb\(/);
  assert.doesNotMatch(svg, /\b(sensor|binary_sensor)\./);
});

test("the compact ring has a tick at the target and a dotted predicted arc, and nothing for a null level", () => {
  const r = ringSvg(57, 80, 80);
  assert.match(r, /class="tick"/);
  assert.match(r, /ecco-ring__pred/);
  assert.match(r, /ecco-ring__fill/);
  const none = ringSvg(null, 80, 80);
  assert.doesNotMatch(none, /ecco-ring__fill|ecco-ring__pred|NaN/);
  assert.match(none, /ecco-ring__track/);
});
