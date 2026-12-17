import test from "node:test";
import assert from "node:assert/strict";
import { WALL_MIN_WIDTH, applyDensity, applyPerf, applyTheme, normaliseSurface, normaliseThemeChoice, resolveDensity, resolveTheme, setAttr } from "../src/theme.ts";
import type { AttrHost } from "../src/theme.ts";

class FakeHost implements AttrHost {
  attrs = new Map<string, string>();
  writes = 0;
  getAttribute(n: string): string | null {
    return this.attrs.has(n) ? (this.attrs.get(n) as string) : null;
  }
  setAttribute(n: string, v: string): void {
    this.writes += 1;
    this.attrs.set(n, v);
  }
  removeAttribute(n: string): void {
    this.writes += 1;
    this.attrs.delete(n);
  }
}
const DARK = { themes: { darkMode: true } };
const LIGHT = { themes: { darkMode: false } };

test("a dock keeps the density its shell gave it: the dock's own width never clears it (an explicit wall in its config still wins)", () => {
  const dock = new FakeHost();
  dock.setAttribute("data-surface", "dock");
  dock.setAttribute("data-ecco-density", "wall");
  assert.equal(applyDensity(dock, undefined, 520), "wall", "auto: the shell's value stays, whatever the dock's own width");
  assert.equal(dock.getAttribute("data-ecco-density"), "wall");
  assert.equal(applyDensity(dock, "auto", null), "wall");
  assert.equal(applyDensity(dock, false, 520), "normal", "wall: false in the dock's own config wins");
  assert.equal(dock.getAttribute("data-ecco-density"), null);
  assert.equal(applyDensity(dock, true, 520), "wall", "wall: true wins too");
  const plain = new FakeHost();
  plain.setAttribute("data-surface", "dock");
  assert.equal(applyDensity(plain, undefined, 1700), "normal", "a dock the shell left at normal density stays normal");
  const flat = new FakeHost();
  flat.setAttribute("data-ecco-density", "wall");
  assert.equal(applyDensity(flat, undefined, 800), "normal", "a flat card still decides from its own width");
  assert.equal(flat.getAttribute("data-ecco-density"), null);
});

test("scene and dock surfaces are always dark, whatever Home Assistant or the config say (D-UI-1)", () => {
  for (const surface of ["scene", "dock"] as const) {
    for (const hass of [DARK, LIGHT, null, undefined, {}]) {
      for (const cfg of [{}, { theme: "light" }, { theme: "auto" }, { ecco_theme: "light" }, { theme: "dark" }]) {
        assert.equal(resolveTheme(hass, cfg, surface), "dark", `${surface} ${JSON.stringify(hass)} ${JSON.stringify(cfg)}`);
      }
    }
  }
});

test("a flat surface follows the config, then Home Assistant's darkMode, then dark", () => {
  assert.equal(resolveTheme(LIGHT, {}, "flat"), "light");
  assert.equal(resolveTheme(DARK, {}, "flat"), "dark");
  assert.equal(resolveTheme(null, {}, "flat"), "dark", "no hass: dark, the identity");
  assert.equal(resolveTheme({ themes: null }, {}, "flat"), "dark");
  assert.equal(resolveTheme({ themes: {} }, {}, "flat"), "dark", "darkMode absent is not light");
  assert.equal(resolveTheme(LIGHT, { theme: "dark" }, "flat"), "dark");
  assert.equal(resolveTheme(DARK, { theme: "light" }, "flat"), "light");
  assert.equal(resolveTheme(DARK, { theme: "auto" }, "flat"), "dark");
  assert.equal(resolveTheme(LIGHT, { theme: "auto" }, "flat"), "light");
});

test("ecco_theme is accepted as the older spelling and theme wins when both are given", () => {
  assert.equal(resolveTheme(DARK, { ecco_theme: "light" }, "flat"), "light");
  assert.equal(resolveTheme(DARK, { theme: "dark", ecco_theme: "light" }, "flat"), "dark");
});

test("the surface comes from the argument first, then the config; anything unknown is flat", () => {
  assert.equal(resolveTheme(LIGHT, { surface: "scene" }), "dark");
  assert.equal(resolveTheme(LIGHT, { surface: "scene" }, "flat"), "light", "an explicit surface argument wins over the config");
  assert.equal(normaliseSurface("scene"), "scene");
  assert.equal(normaliseSurface("dock"), "dock");
  for (const v of ["flat", "", "SCENE", "sky", 3, null, undefined, {}]) assert.equal(normaliseSurface(v), "flat", String(v));
  for (const v of ["light", "dark", "auto"] as const) assert.equal(normaliseThemeChoice(v), v);
  for (const v of ["LIGHT", "", 1, null, undefined]) assert.equal(normaliseThemeChoice(v), "auto");
});

test("applyTheme sets data-ecco-theme, data-surface and data-ecco-motion, and returns the theme", () => {
  const h = new FakeHost();
  assert.equal(applyTheme(h, LIGHT, { surface: "flat" }), "light");
  assert.equal(h.getAttribute("data-ecco-theme"), "light");
  assert.equal(h.getAttribute("data-surface"), "flat");
  assert.equal(h.getAttribute("data-ecco-motion"), null);
  assert.equal(applyTheme(h, LIGHT, { surface: "dock", motion: "off" }), "dark");
  assert.equal(h.getAttribute("data-ecco-theme"), "dark");
  assert.equal(h.getAttribute("data-surface"), "dock");
  assert.equal(h.getAttribute("data-ecco-motion"), "off");
  assert.equal(applyTheme(h, LIGHT, { surface: "dock" }), "dark");
  assert.equal(h.getAttribute("data-ecco-motion"), null, "motion back to auto removes the attribute");
});

test("the shell forces a dock child dark through the surface argument even when the child's own config says flat or light", () => {
  const h = new FakeHost();
  assert.equal(applyTheme(h, LIGHT, { theme: "light", surface: "flat" }, "dock"), "dark");
  assert.equal(h.getAttribute("data-surface"), "dock");
});

test("applyTheme writes only what changed: 100 identical calls make no further write", () => {
  const h = new FakeHost();
  applyTheme(h, DARK, { surface: "flat", motion: "off" });
  const writes = h.writes;
  for (let i = 0; i < 100; i += 1) applyTheme(h, DARK, { surface: "flat", motion: "off" });
  assert.equal(h.writes, writes);
});

test("setAttr sets, skips an equal value, and removes on null only when present", () => {
  const h = new FakeHost();
  setAttr(h, "a", null);
  assert.equal(h.writes, 0);
  setAttr(h, "a", "1");
  setAttr(h, "a", "1");
  assert.equal(h.writes, 1);
  setAttr(h, "a", null);
  assert.equal(h.getAttribute("a"), null);
});

test("a hostile config does not throw", () => {
  const h = new FakeHost();
  for (const cfg of [null, undefined, { theme: {} }, { surface: [] }, { motion: 5 }]) assert.doesNotThrow(() => applyTheme(h, null, cfg as never));
});

test("wall density: the config wins, otherwise 1600 px of the card's own width", () => {
  assert.equal(WALL_MIN_WIDTH, 1600);
  assert.equal(resolveDensity(undefined, 1599), "normal");
  assert.equal(resolveDensity(undefined, 1600), "wall");
  assert.equal(resolveDensity("auto", 2560), "wall");
  assert.equal(resolveDensity(true, 390), "wall");
  assert.equal(resolveDensity(false, 2560), "normal");
  for (const w of [null, undefined, Number.NaN, Number.POSITIVE_INFINITY, "1700" as never]) assert.equal(resolveDensity(undefined, w), "normal", String(w));
  const h = new FakeHost();
  assert.equal(applyDensity(h, undefined, 1700), "wall");
  assert.equal(h.getAttribute("data-ecco-density"), "wall");
  assert.equal(applyDensity(h, undefined, 800), "normal");
  assert.equal(h.getAttribute("data-ecco-density"), null);
});

test("applyPerf sets the resolved level and writes nothing when it is unchanged", () => {
  const h = new FakeHost();
  applyPerf(h, "low");
  assert.equal(h.getAttribute("data-ecco-perf"), "low");
  const w = h.writes;
  applyPerf(h, "low");
  assert.equal(h.writes, w);
  applyPerf(h, "full");
  assert.equal(h.getAttribute("data-ecco-perf"), "full");
});
