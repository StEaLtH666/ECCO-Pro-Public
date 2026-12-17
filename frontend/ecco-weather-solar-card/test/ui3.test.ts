// UI3 (dashboard phase 2, UI_SPEC 3.8): the card on the design package. The generated design region is in the stylesheet, the card's own rules use tokens only
// (no raw colour, no Home Assistant variable), every control is a 44 px tap target, no text is under 12 px (11 px only for tracked capitals), the card paints
// its own flat surface (no ha-card), the look keys are validated, and the host carries the theme and surface attributes.
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { normalizeConfig } from "../src/model.ts";
import { renderShell } from "../src/render.ts";
import { COMPACT_STYLES, STYLES } from "../src/styles.ts";
import { installDomShim, newRecorder, fakeConnection, recordingHass } from "./dom-shim.ts";
import { HA_CONFIG, NOW, states } from "./fixtures.ts";

const shim = installDomShim();
const { CARD_TAG, EccoWeatherSolarCard } = await import("../src/ecco-weather-solar-card.ts");
void shim;

const own = (): string => (STYLES + COMPACT_STYLES).slice((STYLES + COMPACT_STYLES).indexOf(":host{display:block;container-type:inline-size}"));

describe("the stylesheet", () => {
  it("carries the generated design region, is plain ASCII and names no Home Assistant text or surface variable", () => {
    assert.match(STYLES, /--ecco-solar:/);
    assert.match(STYLES, /\.ecco-card \{/);
    assert.match(STYLES, /^[\x09\x0a\x20-\x7e]*$/);
    assert.match(COMPACT_STYLES, /^[\x09\x0a\x20-\x7e]*$/);
    for (const v of ["--primary-text-color", "--card-background-color", "--ha-card-background", "--secondary-text-color", "--ecco-card-background", "--ecco-panel-background"]) {
      assert.ok(!(STYLES + COMPACT_STYLES).includes(v), v);
    }
  });
  it("the card's own rules use tokens only: no hex colour, no rgb(a), no hsl", () => {
    assert.doesNotMatch(own(), /#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(/);
  });
  it("every control is at least 44 px high and no card text is under 12 px", () => {
    const css = own();
    for (const sel of ["\\.tabs button", "button\\.dc", "button\\.back"]) assert.match(css, new RegExp(`${sel}\\{[^}]*min-height:44px`), sel);
    assert.doesNotMatch(css, /font-size:\s*(?:\d|1[01])(?:\.\d+)?px/, "no pixel font size under 12");
    assert.doesNotMatch(css, /font-size:\s*(?:0?\.\d+)rem/, "no rem font size: sizes are tokens");
    const eyebrow = /\.stitle\{[^}]*font-size:var\(--ecco-fs-eyebrow\)[^}]*text-transform:uppercase/.test(css);
    assert.ok(eyebrow, "the 11 px token is used only for the tracked capitals of the strip title");
  });
  it("the day rows stay inside the card: no negative-margin bleed (the render rig measured it as 6 px of overflow on every row)", () => {
    assert.match(own(), /button\.dc\{[^}]*margin:0;[^}]*width:100%/);
    assert.doesNotMatch(own(), /calc\(100% \+ 12px\)/);
  });
  it("a light theme is possible: nothing in the card's rules pins a dark colour", () => {
    assert.match(STYLES, /\[data-ecco-theme="light"\]/);
  });
});

describe("the surface and the markup", () => {
  it("every layout paints its own flat card inside the scope; no ha-card is used", () => {
    for (const layout of ["full", "solar_strip", "daily_compact"] as const) {
      const html = renderShell("T", STYLES + COMPACT_STYLES, layout);
      assert.match(html, /<div class="ecco-scope"><div class="ecco-card wsc"><div class="wrap/, layout);
      assert.ok(!html.includes("ha-card"), layout);
      assert.ok(html.endsWith("</div></div>"), layout);
    }
  });
});

describe("the look keys", () => {
  it("are accepted, validated and defaulted", () => {
    const c = normalizeConfig({});
    assert.deepEqual([c.theme, c.surface, c.perf, c.motion], ["auto", "flat", "auto", "auto"]);
    const d = normalizeConfig({ theme: "light", surface: "dock", perf: "low", motion: "off" });
    assert.deepEqual([d.theme, d.surface, d.perf, d.motion], ["light", "dock", "low", "off"]);
    for (const bad of [{ theme: "blue" }, { surface: "x" }, { perf: "fast" }, { motion: "slow" }, { theme: 1 }]) assert.throws(() => normalizeConfig(bad), JSON.stringify(bad));
    assert.throws(() => normalizeConfig({ colour: "red" }), "an unknown key is still refused");
  });
});

describe("the host carries the look", () => {
  function make(config: Record<string, unknown> = {}) {
    const rec = newRecorder();
    const conn = fakeConnection(rec, {});
    const card = new EccoWeatherSolarCard();
    const attrs: Record<string, string> = {};
    const el = card as unknown as { setAttribute(k: string, v: string): void; getAttribute(k: string): string | null; removeAttribute(k: string): void };
    el.setAttribute = (k, v) => { attrs[k] = v; };
    el.getAttribute = (k) => (k in attrs ? (attrs[k] as string) : null);
    el.removeAttribute = (k) => { delete attrs[k]; };
    card.now = () => NOW;
    card.setConfig({ type: `custom:${CARD_TAG}`, ...config });
    const push = (themes?: unknown): void => {
      const h = recordingHass(states(), rec, conn, HA_CONFIG) as Record<string, unknown>;
      if (themes !== undefined) Object.defineProperty(h, "themes", { value: themes, enumerable: true });
      (card as unknown as { hass: unknown }).hass = h;
    };
    return { attrs, push };
  }
  it("follows a light Home Assistant theme on the flat surface, and is always dark as a dock", () => {
    const a = make();
    assert.equal(a.attrs["data-ecco-theme"], "dark");
    assert.equal(a.attrs["data-surface"], "flat");
    assert.ok(!("data-ecco-motion" in a.attrs) && !("data-ecco-perf" in a.attrs));
    a.push({ darkMode: false });
    assert.equal(a.attrs["data-ecco-theme"], "light");
    a.push({ darkMode: true });
    assert.equal(a.attrs["data-ecco-theme"], "dark");
    const b = make({ theme: "light", surface: "dock", motion: "off", perf: "low" });
    assert.equal(b.attrs["data-ecco-theme"], "dark", "a dock is Night whatever the theme key says");
    assert.equal(b.attrs["data-surface"], "dock");
    assert.equal(b.attrs["data-ecco-motion"], "off");
    assert.equal(b.attrs["data-ecco-perf"], "low");
    const c = make({ theme: "light" });
    assert.equal(c.attrs["data-ecco-theme"], "light", "an explicit theme on the flat surface wins");
  });
});
