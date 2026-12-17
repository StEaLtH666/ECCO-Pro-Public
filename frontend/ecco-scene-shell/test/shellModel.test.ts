// The whole model for every mode at every width, and the stage's size rules.
import { test } from "node:test";
import assert from "node:assert/strict";
import { MODES } from "../src/config.ts";
import { SIDE_COLUMN_W, buildShellModel, estimateStage } from "../src/model/shellModel.ts";
import { NIGHT_MS, NODES, STRIP, baseConfig, calmStates } from "./helpers.ts";

const build = (mode: (typeof MODES)[number], w: number, over: Parameters<typeof calmStates>[0] = {}, extra: Record<string, unknown> = {}, measured?: Parameters<typeof buildShellModel>[0]["measured"]) =>
  buildShellModel({ config: baseConfig({ mode, ...extra }), states: calmStates(over), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: w, measured });

test("one scene per view: the crop and layout follow the mode; the stage height follows the layout class", () => {
  const rows: Array<[string, number, string, number]> = [
    ["masters", 1440, "corridor", 270],
    ["masters", 820, "corridor", 220],
    ["masters", 390, "corridor", 176],
    ["strategy", 1440, "sky", 270],
    ["history", 820, "sky", 220],
    ["history", 390, "sky", 176],
  ];
  for (const [mode, w, crop, h] of rows) {
    const m = build(mode as never, w);
    assert.equal(m.sh >= h, true, `${mode}@${w} stage height ${m.sh}`);
    assert.equal(m.sh <= h * 1.5, true);
    assert.equal(m.transform.pl, 0, `${crop} is a full-width band`);
  }
  assert.equal(build("home", 390).sh, 340);
});

test("the side layout's stage is beside the 440 px dock column from 1000 px (520 px from 1600 px)", () => {
  assert.deepEqual(estimateStage("side", "wide", 1184, 560), { w: 1184 - SIDE_COLUMN_W - 14, h: 560 });
  assert.deepEqual(estimateStage("side", "wide", 1600, 560), { w: 1600 - 520 - 14, h: 560 });
  assert.deepEqual(estimateStage("side", "mid", 820, 420), { w: 820, h: 420 });
  assert.deepEqual(estimateStage("band", "wide", 1184, 270), { w: 1184, h: 270 });
});

test("a measured stage replaces the estimate in the side layout (the stage stretches to the dock column)", () => {
  const m = build("home", 1184, {}, {}, { stage: { w: 700, h: 820 } });
  assert.deepEqual(m.stage, { w: 700, h: 820 });
  assert.ok(m.transform.ph >= 820 && m.transform.pw >= 700);
});

test("wall density from 1600 px; the lip follows the layout", () => {
  assert.equal(build("home", 1599).wall, false);
  assert.equal(build("home", 1600).wall, true);
  assert.equal(build("home", 1184).lip, 0);
  assert.equal(build("home", 820).lip, 52);
  assert.equal(build("home", 390).lip, 44);
  assert.equal(build("masters", 1440).lip, 52);
});

test("routes in the model are the five V4 power routes and the aura sits on the battery cabinet while charging", () => {
  const m = build("home", 1440, {}, {}, { stage: { w: 960, h: 600 } });
  assert.equal(m.routes.length, 5);
  assert.equal(m.aura!.accent, "gentle");
  assert.equal(m.aura!.idle, false);
  const idle = build("home", 1440, { [STRIP.gentle_active]: "off" }, {}, { stage: { w: 960, h: 600 } });
  assert.equal(idle.aura!.idle, true);
  assert.equal(idle.aura!.accent, "battery");
  const free = build("home", 1440, { [STRIP.gentle_active]: "off", [STRIP.free_power_active]: "on" });
  assert.equal(free.aura!.accent, "free");
  assert.equal(build("strategy", 1440).aura, null);
  assert.equal(build("history", 1440).aura, null);
});

test("nothing is invented when every reading is missing: pins say --, the routes are idle, the protections still print", () => {
  const nothingStates = Object.fromEntries(Object.values({ ...NODES, ...STRIP }).map((id) => [id, undefined]));
  for (const mode of MODES) {
    const m = build(mode, 1184, nothingStates);
    for (const s of m.specs) assert.ok(s.unknown || s.key === "grid" || s.value.text === "--" || s.idle, `${mode} ${s.key}`);
    assert.ok(m.routes.every((r) => r.state === "idle" || r.state === "dead"));
    assert.equal(m.stopped.stopped, true, "an unreadable latch is stopped");
    if (m.protections.length) assert.ok(m.protections.every((p) => p.title.length > 0));
  }
});

test("diagnostics are off on Production; on, they say 'Scene: drawn view' (and that the stopped state was not computed)", () => {
  assert.deepEqual(build("home", 1184).diagnostics, []);
  const d = buildShellModel({ config: baseConfig({ diagnostics: true, strip_entities: undefined }), states: calmStates(), nowMs: NIGHT_MS, shellW: 1184 });
  assert.deepEqual(d.diagnostics, ["Scene: drawn view", "Stopped state: not computed (strip entities missing)"]);
});

test("the model is pure: the same inputs give the same model", () => {
  const a = build("home", 1440, {}, {}, { stage: { w: 960, h: 600 } });
  const b = build("home", 1440, {}, {}, { stage: { w: 960, h: 600 } });
  const plain = (m: typeof a) => ({ ...m, layoutV4: undefined }); // the layout carries closures (path builders); compare everything else
  assert.deepEqual(plain(a), plain(b));
  assert.deepEqual(a.layoutV4.paths(), b.layoutV4.paths());
});

test("Gentle: while the gauge is on the scene the battery pin has no mini ring (one level on screen); below 640 px it keeps its ring", () => {
  const gauge = { level: 57, target: 80, predicted: 76, caption: "23 points to go", ariaLabel: "Charging 57 percent" };
  const wide = buildShellModel({ config: baseConfig({ mode: "gentle" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1184, measured: { stage: { w: 700, h: 600 } }, gauge });
  assert.equal(wide.gaugeOnScene, true);
  assert.equal(wide.specs.find((s) => s.key === "battery")!.ring, null);
  const phone = buildShellModel({ config: baseConfig({ mode: "gentle" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 390, gauge });
  assert.equal(phone.gaugeOnScene, false);
  assert.deepEqual(phone.specs.find((s) => s.key === "battery")!.ring, { pct: 57 });
  const noModel = buildShellModel({ config: baseConfig({ mode: "gentle" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1184, measured: { stage: { w: 700, h: 600 } }, gauge: null });
  assert.deepEqual(noModel.specs.find((s) => s.key === "battery")!.ring, { pct: 57 }, "no model from the dock: the pin keeps its ring so the level is never lost");
  assert.deepEqual(build("home", 1184).specs.find((s) => s.key === "battery")!.ring, { pct: 57 }, "home keeps the Real House mini ring");
});

test("beside the dock column --sh is the stage's MINIMUM height, never the measured height (a measured value would ratchet and never shrink)", () => {
  const tall = build("home", 1184, {}, {}, { stage: { w: 700, h: 900 } });
  const short = build("home", 1184, {}, {}, { stage: { w: 700, h: 600 } });
  assert.equal(tall.sh, 560);
  assert.equal(short.sh, 560);
  assert.deepEqual(tall.stage, { w: 700, h: 900 }, "the crop still uses the measured stage");
  assert.equal(build("home", 820).sh, 420, "stacked layouts use the table height");
});
