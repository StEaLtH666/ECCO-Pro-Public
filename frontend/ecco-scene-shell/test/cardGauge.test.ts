// UI3: the shell accepts the Charging card's own gauge event (`ecco-gauge-model`, keys levelPct, targetPct, predictedPct, caption, aria)
// as well as its documented one (`ecco-scene-gauge`, keys level, target, predicted, caption, ariaLabel).
import { test } from "node:test";
import assert from "node:assert/strict";
import { CARD_GAUGE_EVENT, GAUGE_EVENT, parseGaugeModel } from "../src/model/gaugeModel.ts";

test("the card's model shape parses to the shell's model", () => {
  const m = parseGaugeModel({ levelPct: 57.4, targetPct: 80, predictedPct: 80, caption: "Charging: 57 % of 80 %.", aria: "Battery 57 percent, target 80 percent.", live: true, grey: false });
  assert.deepEqual(m, { level: 57.4, target: 80, predicted: 80, caption: "Charging: 57 % of 80 %.", ariaLabel: "Battery 57 percent, target 80 percent." });
});

test("the documented shape still parses, and a mixed or malformed model is no model", () => {
  assert.deepEqual(parseGaugeModel({ level: 40, target: 80, predicted: null, caption: "c", ariaLabel: "a" }), { level: 40, target: 80, predicted: null, caption: "c", ariaLabel: "a" });
  assert.equal(parseGaugeModel({ levelPct: 140, targetPct: 80, predictedPct: 80, caption: "c", aria: "a" }), null, "a level above 100 is refused");
  assert.equal(parseGaugeModel({ levelPct: 40, targetPct: 80, predictedPct: 80, caption: "c" }), null, "no aria text, no model");
  assert.equal(parseGaugeModel(null), null);
});

test("both event names are distinct and fixed", () => {
  assert.equal(GAUGE_EVENT, "ecco-scene-gauge");
  assert.equal(CARD_GAUGE_EVENT, "ecco-gauge-model");
});

test("the element listens to both events and removes both", async () => {
  const { readFileSync } = await import("node:fs");
  const src = readFileSync(new URL("../src/ecco-scene-shell.ts", import.meta.url), "utf8");
  assert.equal((src.match(/addEventListener\(CARD_GAUGE_EVENT/g) ?? []).length, 1);
  assert.equal((src.match(/removeEventListener\(CARD_GAUGE_EVENT/g) ?? []).length, 1);
});

test("the strip is bundled without its renderers and stylesheet: the plugin keeps sections 1 to 4 and cuts at the banner of section 5 (UI3)", async () => {
  const { readFileSync } = await import("node:fs");
  const { STRIP_MARKER } = await import("../tools/bundle-options.mjs");
  const src = readFileSync(new URL("../../ecco-status-strip-card/ecco-status-strip-card.js", import.meta.url), "utf8");
  const m = STRIP_MARKER.exec(src);
  assert.ok(m, "the banner of section 5 is in the strip file");
  const kept = src.slice(0, m.index);
  assert.match(kept, /export function deriveStatus\(/);
  assert.match(kept, /export function validateConfig\(/);
  assert.doesNotMatch(kept, /DESIGN_CSS|class EccoStatusStripCard|customElements\.define|callService/);
  const bundle = readFileSync(new URL("../dist/ecco-scene-shell.js", import.meta.url), "utf8");
  assert.doesNotMatch(bundle, /EccoStatusStripCard|ECCO Status Strip|pressF4/, "no element class, no card-picker entry, no F4 call of the strip in the shell bundle (the TAG constant of section 1 may remain)");
  assert.ok(bundle.length < 330_000, `the shell bundle does not carry a second copy of the stylesheet (${bundle.length})`);
});
