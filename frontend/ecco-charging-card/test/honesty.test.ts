import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCardModel } from "../src/model/card.ts";
import type { CardModel } from "../src/model/card.ts";
import { IDS, NOW, TZ, asStates, autoInputs, base, charging, config, local, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";

const run = (s: States, nowMs = NOW): CardModel => buildCardModel(config(), asStates(s), nowMs, TZ);

const NUMERAL = /\d/;

/** A figure without a value must print no digit at all: not in its numeral, not in its one-line text. */
function assertNoNumber(f: { figure: { n: string; unit: string; hasValue: boolean; text: string; state: string; reason: string } }, label: string): void {
  assert.equal(f.figure.hasValue, false, `${label}: has a value`);
  assert.doesNotMatch(f.figure.n, NUMERAL, `${label}: numeral ${f.figure.n}`);
  assert.match(f.figure.n, /^(--|Not available|Done|Not in time)$/, `${label}: ${f.figure.n}`);
}

test("a stale telemetry blanks every measured number: the power, the level, the ETA, the meter, the gauge", () => {
  // telemetry went offline: the dongle is not sending readings
  for (const p of [{ [IDS.telemetry_online]: "off" }, { [IDS.telemetry_online]: "unavailable" }]) {
    const m = run(charging(p));
    assertNoNumber(m.hero.figures.power, "power");
    assert.equal(m.hero.gauge.levelPct, null, "no carried-over level");
    assert.equal(m.hero.meter.visible, false);
    assert.notEqual(m.hero.eta?.kind, "on_track", "no ETA from stale telemetry");
    assert.doesNotMatch(m.hero.figures.finish.figure.n, /\d{2}:\d{2}/);
    assert.equal(m.hero.chips.some((c) => /points to go/.test(c.text)), false, "no points to go from an unknown level");
  }
  // the last reading is old although the dongle says online (the clock is trusted)
  const old = run(charging({ [IDS.telemetry_updated]: local(NOW - 5 * 60_000) }));
  assertNoNumber(old.hero.figures.power, "power (old reading)");
  assert.equal(old.hero.gauge.levelPct, null);
  assert.equal(old.inputs.telemetry.fresh, false);
  // a reading just inside the limit is fresh; one second over is stale
  assert.equal(run(charging({ [IDS.telemetry_updated]: local(NOW - 90_000) })).inputs.telemetry.fresh, true);
  assert.equal(run(charging({ [IDS.telemetry_updated]: local(NOW - 91_000) })).inputs.telemetry.fresh, false);
  // a stamp in the future is a clock problem, not a fresh reading
  assert.equal(run(charging({ [IDS.telemetry_updated]: local(NOW + 120_000) })).inputs.telemetry.fresh, false);
  // the time stamp unreadable while the clock is trusted: cannot be proven fresh
  assert.equal(run(charging({ [IDS.telemetry_updated]: "unavailable" })).inputs.telemetry.fresh, false);
  // the clock itself is not trusted: the age check cannot run, online alone counts (data map FR-TEL)
  assert.equal(run(charging({ [IDS.time_trusted]: "off", [IDS.telemetry_updated]: local(NOW - 600_000) })).inputs.telemetry.fresh, true);
});

test("a BAD, short or garbled automatic-law text never produces a time, an energy or a points-to-go energy", () => {
  const cases = [
    "BAD;TELEMETRY_OFFLINE;the dongle telemetry is not online",
    "unavailable",
    autoInputs().split(";").slice(0, 22).join(";"),
    autoInputs() + ";9",
    autoInputs().replace("3500", "3.5k"),
    "OK;tou;80",
  ];
  for (const t of cases) {
    const m = run(charging({ [IDS.auto_inputs]: t }));
    assert.equal(m.hero.state, "charging", t);
    assert.equal(m.hero.eta?.kind, "none", t);
    assertNoNumber(m.hero.figures.finish, `finish (${t})`);
    assert.doesNotMatch(m.hero.figures.finish.sub, /\d/, t);
    assert.equal(m.hero.tonight.text, "--");
    const points = m.hero.chips.find((c) => /points to go/.test(c.text));
    assert.ok(points, "the points to go come from the level and the target alone");
    assert.doesNotMatch(points?.text ?? "", /kWh/, "no energy without the law's inputs");
    assert.equal(m.hero.rail?.est ?? null, null, "no diamond");
    assert.equal(m.hero.why.layer2.length, 0, "layer 2 is omitted, not guessed");
    assert.equal(m.hero.why.assumptions, null);
  }
});

test("the target: unreadable is 'Not available' with 'No target set', never 0", () => {
  const m = run(patch(base(), { [IDS.target_effective]: "unavailable", [IDS.target_configured]: "unavailable", [IDS.auto_inputs]: "BAD;TARGET_INVALID;x", [IDS.window_start]: "unavailable", [IDS.window_end]: "unavailable" }));
  // the table still carries its Grid slot target, so a target is known from the table
  assert.equal(m.hero.figures.target.figure.n, "80");
  assert.equal(m.hero.figures.target.sub, "your configured target (from the inverter table)");
  const none = base();
  for (let n = 1; n <= 6; n += 1) none[`sensor.ecco_clock_dongle_ecco_timezone${n}_charge`] = { state: "None" };
  patch(none, { [IDS.target_effective]: "unavailable", [IDS.target_configured]: "unavailable", [IDS.auto_inputs]: "BAD;TARGET_INVALID;x" });
  const t = run(none).hero.figures.target;
  assert.equal(t.figure.n, "Not available");
  assert.equal(t.sub, "No target set");
  assert.equal(t.figure.hasValue, false);
  assert.equal(t.na, true);
  // a value that is not a percentage is not a target
  const bad = run(patch(base(), { [IDS.target_effective]: "180", [IDS.target_configured]: "abc" }));
  assert.equal(bad.inputs.targetEffective, null);
  assert.equal(bad.inputs.targetConfigured, null);
});

test("the power: only above 300 W into the battery counts as a charge", () => {
  assert.equal(run(charging({ [IDS.battery_power]: "-3000" })).hero.figures.power.figure.text, "3.0 kW");
  assert.equal(run(charging({ [IDS.battery_power]: "-350" })).hero.figures.power.figure.text, "350 W");
  assertNoNumber(run(charging({ [IDS.battery_power]: "-300" })).hero.figures.power, "300 W is not above the threshold");
  assertNoNumber(run(charging({ [IDS.battery_power]: "400" })).hero.figures.power, "discharging");
  assertNoNumber(run(charging({ [IDS.battery_power]: "unavailable" })).hero.figures.power, "unreadable");
  assertNoNumber(run(charging({ [IDS.battery_power]: "12 W" })).hero.figures.power, "not a plain decimal");
  assert.equal(run(charging({ [IDS.battery_power]: "unavailable" })).hero.figures.power.sub, "Not reporting");
  assert.equal(run(charging({ [IDS.battery_power]: "-3000" })).hero.figures.power.kind, "Measured");
});

test("the level: out of range or unreadable is not a number on the gauge", () => {
  for (const v of ["unavailable", "unknown", "", "-5", "140", "x"]) {
    const m = run(charging({ [IDS.battery_soc]: v }));
    assert.equal(m.hero.gauge.levelPct, null, v);
    assert.equal(m.hero.gauge.grey, true, v);
    assert.equal(m.hero.headline, "Charging towards 80 %.", v);
  }
});

test("the finish time: 'Not in time' states the rate it would reach, and is never a time", () => {
  const m = run(charging({ [IDS.auto_inputs]: autoInputs({ whneed: 9000, soc: 40, tgt: 80, lendS: 7200 }), [IDS.auto_status]: "Charging at 60 A (Auto); at this rate it will reach about 62% by 05:30, not 80%." }));
  assert.equal(m.hero.state, "charging");
  const f = m.hero.figures.finish;
  assert.equal(f.figure.n, "Not in time");
  assert.match(f.sub, /^At this rate about \d+ % by 05:30, not 80 %\.$/);
  assert.equal(m.hero.gauge.predictedPct !== null && m.hero.gauge.predictedPct < 80, true);
  assert.match(m.hero.gauge.caption, /^Predicted \d+ %$/);
  assert.equal(m.hero.rail?.est ?? null, null, "no diamond when the finish cannot be reached");
  assert.equal(m.hero.rail?.p, 96, "the hatched part runs to the end of the window");
});

test("the finish time while charging: an estimate with the dotted-underline state, equal to the sentence", () => {
  const m = run(charging());
  const f = m.hero.figures.finish;
  assert.equal(f.figure.state, "estimate");
  assert.equal(f.figure.n, "03:22");
  assert.equal(f.kind, "Estimate");
  assert.equal(f.sub, "not guaranteed");
  assert.equal(m.hero.sentence?.includes("03:22"), true);
  assert.equal(m.hero.tonight.text, "~03:22");
  assert.equal(m.hero.tonight.estimate, true);
  assert.equal(m.hero.tonight.sub, "Expected to reach 80 %. Finish by 05:30.");
});

test("no finish time is forecast before the charge starts, while held, or with no charge measured", () => {
  for (const s of [base(), patch(charging(), { [IDS.lease_holding]: "on" }), patch(charging(), { [IDS.battery_power]: "-50" })]) {
    const m = run(s);
    assertNoNumber(m.hero.figures.finish, m.hero.state);
    assert.doesNotMatch(m.hero.figures.finish.sub, /\d/);
  }
});

test("the house import meter hides with a reason when the reading is not trusted or not reporting; the limit is never above 11 kW", () => {
  const hidden = run(charging({ [IDS.import_trusted]: "off" }));
  assert.equal(hidden.hero.meter.visible, false);
  assert.match(hidden.hero.meter.hiddenWhy, /Meter not trusted/);
  assert.equal(run(charging({ [IDS.import_trusted]: "unavailable" })).hero.meter.visible, false, "unknown is not trusted");
  assert.equal(run(charging({ [IDS.grid_power]: "unavailable" })).hero.meter.visible, false);
  const shown = run(charging());
  assert.equal(shown.hero.meter.visible, true);
  assert.equal(shown.hero.meter.valueText, "4.4 kW of the 11 kW limit");
  assert.equal(shown.hero.meter.fillPct, 40);
  assert.equal(shown.hero.meter.setByYou, false);
  // an import above the limit fills the bar to its end, never past it
  assert.equal(run(charging({ [IDS.grid_power]: "12500" })).hero.meter.fillPct, 100);
  // exporting is zero import
  assert.equal(run(charging({ [IDS.grid_power]: "-800" })).hero.meter.importW, 0);
  // a ceiling above 11 kW is not a ceiling the card shows: it falls back to the owner's helper
  const over = run(charging({ [IDS.import_ceiling]: "15000", [IDS.import_ceiling_helper]: "9000" }));
  assert.equal(over.hero.meter.limitW, 9000);
  assert.equal(over.hero.meter.setByYou, true);
  // outside a session the helper is the limit, labelled as the owner's
  const idle = run(base());
  assert.equal(idle.hero.meter.limitW, 11000);
  assert.equal(idle.hero.meter.setByYou, true);
});

test("Intelligence's suggestion is a pill, only while VALID, and not when the target already follows it", () => {
  const valid = run(patch(base(), { [IDS.intent_status]: "VALID", [IDS.intent_target]: "85" }));
  assert.ok(valid.hero.chips.some((c) => c.tone === "advice" && c.text === "Advice only: Intelligence suggests 85 %"));
  for (const st of ["STALE", "BLOCKED", "NO_ADVICE", "unavailable"]) {
    const m = run(patch(base(), { [IDS.intent_status]: st, [IDS.intent_target]: "85" }));
    assert.equal(m.hero.chips.some((c) => c.tone === "advice"), false, st);
  }
  const same = run(patch(base(), { [IDS.intent_status]: "VALID", [IDS.intent_target]: "80" }));
  assert.equal(same.hero.chips.some((c) => c.tone === "advice"), false, "a suggestion equal to the target says nothing new");
  const followed = run(patch(base(), { [IDS.intent_status]: "VALID", [IDS.intent_target]: "85", [IDS.target_basis]: "INTENT_ACCEPTED", [IDS.target_effective]: "85" }));
  assert.equal(followed.hero.chips.some((c) => c.tone === "advice"), false);
});

test("the cost is never computed: 'Not available' and 'No verified tariff'", () => {
  const m = run(charging());
  assert.deepEqual(m.hero.cost, { label: "Cost of tonight", value: "Not available", sub: "No verified tariff" });
});

test("the last-reading stamp may be the dongle's local text or an ISO timestamp; 'Waiting' (the dongle's boot text) is not a stamp", () => {
  const iso = new Date(NOW - 10_000).toISOString().replace(".000Z", "+00:00");
  assert.equal(run(charging({ [IDS.telemetry_updated]: iso })).inputs.telemetry.fresh, true);
  assert.equal(run(charging({ [IDS.telemetry_updated]: "Waiting" })).inputs.telemetry.fresh, false, "a clock that is trusted and a stamp that cannot be read: not proven fresh");
  const oldIso = new Date(NOW - 300_000).toISOString().replace(".000Z", "+00:00");
  assert.equal(run(charging({ [IDS.telemetry_updated]: oldIso })).inputs.telemetry.fresh, false);
});
