// L1 (19 Dec 2026): two fixes found by the private captures of the Real House card.
//  1. The words on a closed bar (the Today summary, the System and diagnostics status) are never cut. The rule used to be a one-line, overflow-hidden
//     flex box; a flex box pushes its overflow to the START, so "Solar 10.8 kWh ..." read "olar 10.8 kWh ..." and "Attention - Grid disconnected" read
//     "ttention - Grid disconnected" on a 374 px phone card. The summary now wraps (right aligned) and nothing is hidden.
//  2. The System rows built from entity ids read "Rtc" and "Ecco Dump Limits Attention": they now come from a small label table with a clean fallback.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { HEALTH_LABELS, healthRowLabel } from "../src/core/labels.ts";

const src = readFileSync(new URL("../src/ecco-flow-3d-card.ts", import.meta.url), "utf8");

function rule(selector: string): string {
  const esc = selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const m = src.match(new RegExp(`(?:^|\\n)\\s*${esc}\\s*\\{([^}]*)\\}`));
  assert.ok(m, `the ${selector} rule exists`);
  return m![1]!;
}

test("the fold summary wraps and is never clipped: no hidden overflow, no ellipsis, no forced single line", () => {
  const body = rule(".fold-sum");
  assert.doesNotMatch(body, /overflow:\s*hidden/);
  assert.doesNotMatch(body, /text-overflow/);
  assert.doesNotMatch(body, /white-space:\s*nowrap/);
  assert.match(body, /white-space:\s*normal/);
  assert.match(body, /text-align:\s*right/);
  assert.match(body, /display:\s*block/, "ordinary text flow, so a long summary wraps instead of overflowing to its start as a flex box does");
  assert.doesNotMatch(body, /display:\s*(inline-)?flex/);
  assert.doesNotMatch(body, /justify-content/);
  assert.match(body, /min-width:\s*0/);
  assert.match(body, /flex:\s*1 1 auto/);
  assert.match(body, /margin-left:\s*auto/);
});

test("the fold title stays on one line and the chevron keeps its place", () => {
  const title = rule(".fold-title");
  assert.match(title, /flex:\s*none/);
  assert.match(title, /white-space:\s*nowrap/);
  assert.match(src, /\.fold > summary svg\s*\{\s*flex:\s*none;/);
});

test("no rule of the card gives a fold summary an overflow clip again", () => {
  // every rule that names .fold-sum (the tone variants included) stays free of a clip
  const rules = [...src.matchAll(/\.fold-sum[^{,]*\{([^}]*)\}/g)];
  assert.ok(rules.length >= 3, "the base rule and the two tone rules");
  for (const r of rules) {
    assert.doesNotMatch(r[1]!, /overflow:\s*hidden|text-overflow|white-space:\s*nowrap/);
  }
});

test("the tone dot of the System summary sits in the text flow, beside the first word, not pinned to the far edge", () => {
  const dot = rule(".fold-sum .dot");
  assert.match(dot, /display:\s*inline-block/);
  assert.match(dot, /vertical-align:\s*middle/);
  assert.match(dot, /margin-right:\s*7px/);
});

test("both folds still draw their summary in a .fold-sum span, the system one with its tone and dot", () => {
  assert.match(src, /<span class="fold-sum">\$\{summary\}<\/span>/);
  assert.match(src, /<span class=\$\{`fold-sum tone-\$\{attn\.tone\}`\}><span class="dot"><\/span>\$\{attn\.word\}<\/span>/);
});

test("the System rows take their names from the label table, not from the entity id", () => {
  assert.match(src, /import \{ healthRowLabel \} from "\.\/core\/labels\.ts";/);
  assert.equal((src.match(/healthRowLabel\(id\)/g) ?? []).length, 3, "health sensors, attention flags, and the details panel");
  assert.doesNotMatch(src, /id\.replace\(\/\^\.\*\?\\\.\/, ""\)\.replace\(\/_\/g, " "\)/, "the old id-to-text derivation is gone");
});

test("known health and attention ids read as plain names", () => {
  assert.equal(healthRowLabel("sensor.ecco_health_rtc"), "Inverter clock");
  assert.equal(healthRowLabel("binary_sensor.ecco_dump_limits_attention"), "Dump to Grid limits");
  assert.equal(healthRowLabel("sensor.ecco_health_communications"), "Communications");
  assert.equal(healthRowLabel("sensor.ecco_health_inverter_telemetry"), "Inverter readings");
  assert.equal(healthRowLabel("sensor.ecco_health_free_power"), "Free Power");
  assert.equal(healthRowLabel("sensor.ecco_health_fallback"), "Saved profile");
  assert.equal(healthRowLabel("sensor.ecco_health_supervision"), "Supervision");
});

test("every id the production dashboard configures has a table entry", () => {
  for (const id of [
    "ecco_health_communications", "ecco_health_inverter_telemetry", "ecco_health_runtime_configuration", "ecco_health_configuration", "ecco_health_manual_write_system",
    "ecco_health_rtc", "ecco_health_free_power", "ecco_health_start_failures", "ecco_health_supervision", "ecco_health_fallback", "ecco_dump_limits_attention",
  ]) {
    assert.ok(HEALTH_LABELS[id], id);
  }
});

test("an unknown id gets a clean fallback: prefix and trailing attention word dropped, sentence case, never empty", () => {
  assert.equal(healthRowLabel("sensor.ecco_health_something_new"), "Something new");
  assert.equal(healthRowLabel("binary_sensor.ecco_export_cap_attention"), "Export cap");
  assert.equal(healthRowLabel("binary_sensor.other_thing"), "Other thing");
  assert.equal(healthRowLabel("sensor.ecco_attention"), "Attention", "an id that is only the attention word keeps it rather than showing nothing");
  assert.notEqual(healthRowLabel("sensor.ecco_"), "");
});

test("no label shows a word production copy avoids (fallback, SOC, TOU), in the table or from the fallback", () => {
  const all = [...Object.values(HEALTH_LABELS), healthRowLabel("sensor.ecco_health_fallback_state"), healthRowLabel("sensor.ecco_soc_low_attention"), healthRowLabel("sensor.ecco_tou_slot_check")];
  for (const label of all) assert.doesNotMatch(label, /\b(fallback|soc|tou)\b/i, label);
  assert.equal(healthRowLabel("sensor.ecco_soc_low_attention"), "Battery level low");
});
