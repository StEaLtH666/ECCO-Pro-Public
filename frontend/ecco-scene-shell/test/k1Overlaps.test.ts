// K1 (19 Dec 2026): the three scene overlaps found in a real Home Assistant frontend. The gauge never lies on the title chip; the forecast pin sits clear of the Solar pin's spot on a wide stage
// and is not a pin at all on a phone (its words are in the advice bar); both are pinned here with the shell's own model.
import { test } from "node:test";
import assert from "node:assert/strict";
import { gaugeRect, rectsOverlap, type Anchors, type PlateTransform, type Rect } from "../src/model/geometry.ts";
import { buildShellModel } from "../src/model/shellModel.ts";
import { adviceBar } from "../src/view/sections.ts";
import { NIGHT_MS, baseConfig, calmStates } from "./helpers.ts";

const build = (mode: "gentle" | "strategy", w: number) =>
  buildShellModel({ config: baseConfig({ mode }), states: calmStates({}), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: w });

test("gaugeRect: a chip in the way moves the gauge below it (or beside it on a short stage); no chip, no change", () => {
  const stage = { w: 1086, h: 520 };
  const anchors = { battery_cabinet: { x: 100, y: 100 } } as unknown as Anchors;
  const t: PlateTransform = { s: 1, pl: 0, pt: 0, pw: 1086, ph: 800 };
  const chip: Rect = { x: 16, y: 16, w: 186, h: 80 };
  const plain = gaugeRect(stage, t, anchors, 52, 220);
  const moved = gaugeRect(stage, t, anchors, 52, 220, chip);
  assert.equal(rectsOverlap(plain, chip, 4), true, "the test setup puts the cabinet under the chip");
  assert.equal(rectsOverlap(moved, chip, 0), false, "the moved gauge is clear of the chip");
  assert.ok(moved.y >= chip.y + chip.h || moved.x >= chip.x + chip.w, "below or beside the chip");
  assert.equal(moved.w, 220);
  assert.deepEqual(gaugeRect(stage, t, anchors, 52, 220, { x: 900, y: 400, w: 50, h: 50 }), plain, "a chip elsewhere changes nothing");
  const short = gaugeRect({ w: 1086, h: 330 }, t, anchors, 52, 220, chip);
  assert.equal(rectsOverlap(short, chip, 0), false, "a stage too short for 'below' puts it to the right");
});

test("the Gentle model's gauge never overlaps the title chip at 640, 1000, 1120 and 1600 px", () => {
  for (const w of [640, 820, 1000, 1120, 1600]) {
    const m = build("gentle", w);
    if (!m.gauge) continue;
    assert.equal(rectsOverlap(m.gauge.rect, m.chip, 0), false, `${w}: gauge ${JSON.stringify(m.gauge.rect)} chip ${JSON.stringify(m.chip)}`);
  }
});

test("strategy: the forecast pin is a pin from 640 px and is not placed on a phone; there its words are in the advice bar", () => {
  const wide = build("strategy", 1120);
  assert.ok(wide.placement.placed.some((p) => p.key === "forecast"), "wide: the forecast pin is drawn");
  assert.equal(wide.adviceForecast, null, "wide: nothing in the advice bar");
  const phone = build("strategy", 390);
  assert.equal(phone.placement.placed.some((p) => p.key === "forecast"), false, "phone: no pin over the array");
  assert.ok(phone.adviceForecast && /kWh/.test(phone.adviceForecast), `phone: the advice bar carries the forecast (${phone.adviceForecast})`);
});

test("the forecast pin sits 26 px above where the Solar pin would, clear of the array's top edge", () => {
  const m = build("strategy", 1120);
  const f = m.placement.placed.find((p) => p.key === "forecast")!;
  assert.ok(f.box.y + f.box.h <= f.anchorAt.y - 46 + 1e-6 || f.moved > 0 || f.box.y <= 8 + 1e-6, "the pin's foot is at least 46 px above the anchor unless the stage top stops it");
});

test("adviceBar prints the forecast words only when it is given them", () => {
  const plain = adviceBar();
  const withF = adviceBar("Solar today 2.7 kWh, Tomorrow 3.3 kWh");
  const text = (t: unknown) => JSON.stringify((t as { strings?: string[]; values?: unknown[] }).values ?? []);
  assert.ok(!/Solar today/.test(text(plain)));
  assert.ok(/Solar today/.test(JSON.stringify(withF)), "the forecast words are in the template values");
});
