import { test } from "node:test";
import assert from "node:assert/strict";
import { DEFAULT_NAV_PATHS, MODE_DEFAULTS, MODES, parseConfig, readIds, tagOfDock } from "../src/config.ts";
import { COPY } from "../src/copy.ts";
import { baseConfig, NODES, STRIP } from "./helpers.ts";

test("the mode decides layout and crop unless the YAML says otherwise (UI_SPEC 4.2)", () => {
  for (const mode of MODES) {
    const r = parseConfig({ mode });
    assert.ok(r.ok, mode);
    assert.equal(r.config!.layout, MODE_DEFAULTS[mode].layout);
    assert.equal(r.config!.crop, MODE_DEFAULTS[mode].crop);
  }
  assert.deepEqual([MODE_DEFAULTS.home, MODE_DEFAULTS.masters, MODE_DEFAULTS.strategy, MODE_DEFAULTS.history, MODE_DEFAULTS.gentle].map((d) => `${d.layout}/${d.crop}`), ["side/garden", "band/corridor", "band/sky", "band/sky", "side/garden"]);
  assert.equal(parseConfig({ mode: "home", layout: "band", crop: "sky" }).config!.layout, "band");
});

test("defaults: perf auto, motion auto, wall auto, no title, diagnostics off, no docks", () => {
  const c = parseConfig({}).config!;
  assert.equal(c.perf, "auto");
  assert.equal(c.motion, "auto");
  assert.equal(c.wall, "auto");
  assert.equal(c.title, null);
  assert.equal(c.diagnostics, false);
  assert.deepEqual(c.docks, []);
});

test("a title is plain text of at most 60 characters; every default title is in copy.ts", () => {
  assert.equal(parseConfig({ title: "Tonight at home" }).config!.title, "Tonight at home");
  assert.equal(parseConfig({ title: "x".repeat(61) }).ok, false);
  assert.deepEqual(Object.keys(COPY.titles).sort(), [...MODES].sort());
});

test("bad values are reported, never silently defaulted", () => {
  for (const bad of [{ mode: "Home" }, { layout: "wide" }, { crop: "garage" }, { perf: "high" }, { motion: "on" }, { wall: "yes" }, { nodes: { solar: "not an id" } }, { nodes: { sun: "sensor.x" } }, { docks: "none" }, { docks: [{ nope: 1 }] }, { scene: { pack: `${"https:"}//cdn.invalid/x/` } }, { scene: { media: { night: `${"http:"}//x.invalid` } } }, { nav: { paths: { masters: "../x" } } }, { nav: { paths: { masters: `${"https:"}//x.invalid/p` } } }, { strip_entities: { a: "x" } }]) {
    const r = parseConfig(bad);
    assert.equal(r.ok, false, JSON.stringify(bad));
    assert.ok(r.errors.length > 0);
  }
  assert.equal(parseConfig(null).ok, false);
  assert.equal(parseConfig([]).ok, false);
});

test("at most four docks; any card type with a plain name is accepted", () => {
  const dock = { type: "custom:ecco-charging-card", view: "tonight" };
  assert.equal(parseConfig({ docks: [dock, dock, dock, dock] }).ok, true);
  assert.equal(parseConfig({ docks: [dock, dock, dock, dock, dock] }).ok, false);
});

test("tagOfDock: custom cards keep their tag, built-in cards map to hui-*-card", () => {
  assert.equal(tagOfDock({ type: "custom:ecco-charging-card" }), "ecco-charging-card");
  assert.equal(tagOfDock({ type: "markdown" }), "hui-markdown-card");
});

test("scene.pack must be a local path, media ids must be media-source ids", () => {
  assert.equal(parseConfig({ scene: { pack: "/local/example-scenes/" } }).ok, true);
  assert.equal(parseConfig({ scene: { media: { night: "media-source://media_source/local/example-plate.webp" } } }).ok, true);
  assert.equal(parseConfig({ scene: { media: { night: "/media/x.webp" } } }).ok, false);
});

test("readIds lists every entity the shell reads, once, sorted (the render gate uses it)", () => {
  const ids = readIds(baseConfig({ scene: { sun: "sun.sun", weather: "weather.forecast_home" }, nav: { health: "sensor.ecco_health_word" } }));
  assert.deepEqual(ids, [...new Set(ids)].sort());
  for (const id of [...Object.values(NODES), ...Object.values(STRIP), "sun.sun", "weather.forecast_home", "sensor.ecco_health_word"]) assert.ok(ids.includes(id), id);
});

test("default navigation paths are the four view paths of UI_SPEC 4.2 (relative, resolved inside the current dashboard)", () => {
  assert.deepEqual({ ...DEFAULT_NAV_PATHS }, { masters: "ecco-charge-export", strategy: "intelligence", history: "ecco-power-flow", health: "ecco-system-health" });
});

test("focus, chrome and scene.profile: the new keys of the scene views (L2-C1, L2-C2)", () => {
  const ok = parseConfig({ mode: "masters", focus: "grid", chrome: { aura: true, pins: ["battery", "grid"], dim_routes: false }, scene: { profile: "generic" } });
  assert.equal(ok.ok, true, ok.errors.join("; "));
  assert.equal(ok.config!.focus, "grid");
  assert.deepEqual(ok.config!.chrome, { aura: true, pins: ["battery", "grid"], dim_routes: false });
  assert.equal(ok.config!.scene.profile, "generic");
  const none = parseConfig({}).config!;
  assert.equal(none.focus, null);
  assert.deepEqual(none.chrome, {});
  assert.equal(parseConfig({ chrome: { pins: [] } }).config!.chrome.pins!.length, 0, "an empty list is a page with no pins");
  assert.deepEqual(parseConfig({ chrome: { pins: ["grid", "grid"] } }).config!.chrome.pins, ["grid"], "duplicates fold");
  for (const bad of [{ focus: "side" }, { focus: 3 }, { chrome: "none" }, { chrome: { aura: "yes" } }, { chrome: { dim_routes: 1 } }, { chrome: { pins: ["battery", "moon"] } }, { chrome: { pins: "battery" } }, { chrome: { title: false } }, { scene: { profile: "Bad Name" } }]) {
    const r = parseConfig(bad);
    assert.equal(r.ok, false, JSON.stringify(bad));
  }
});
