// Stacked layout (UI5 lane A, L3 C1 to C3): the code default, the section rules, the rows that are kept and dropped, and the guarantees
// that an alarm is never folded away. The decisions are pure functions (src/core/layout.ts); the card file is checked as text for the
// wiring that cannot run without a browser (the card needs a DOM; the Node suite has none).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { DEFAULT_LAYOUT, layoutOf, validateConfig } from "../src/config.ts";
import { forecastLine, healthLine, reserveRowShown, scheduleRow, sectionOpen, sessionRowShown, systemAttention, todaySummary } from "../src/core/layout.ts";
import { resolveHealth, resolveReserveRuntime, resolveSession, resolveTouSlot, type SessionView, type States } from "../src/core/status.ts";

const card = fileURLToPath(new URL("..", import.meta.url));
const read = (rel: string) => readFileSync(join(card, rel), "utf-8");
const NOW = Date.parse("2026-12-19T12:00:00Z");

// --- the default ---------------------------------------------------------------------------------------------------------------------

test("stacked is the code default: a missing layout key, null and any case of the word resolve; anything else is refused", () => {
  assert.equal(DEFAULT_LAYOUT, "stacked");
  assert.equal(layoutOf(undefined), "stacked");
  assert.equal(layoutOf(null), "stacked");
  assert.equal(layoutOf("Stacked"), "stacked");
  assert.equal(layoutOf(" side "), "side");
  assert.equal(layoutOf("grid"), null);
  assert.equal(layoutOf(true), null);
  const base = { type: "custom:ecco-flow-3d-card", nodes: { home: { power: "sensor.x" } } };
  assert.doesNotThrow(() => validateConfig(base));
  assert.doesNotThrow(() => validateConfig({ ...base, features: { layout: "side" } }));
  assert.throws(() => validateConfig({ ...base, features: { layout: "wide" } }), /features\.layout/);
});

test("the pinned Real House block and the example carry no layout key (the default is in code, so the block hash is unchanged)", () => {
  assert.doesNotMatch(read("examples/ecco-example.yaml"), /^\s*layout\s*:/m);
  for (const dash of ["ecco_production.yaml", "ecco_pro.yaml"]) {
    const text = readFileSync(join(card, "..", "..", "home-assistant", "dashboards", dash), "utf-8");
    assert.doesNotMatch(text, /^\s*layout\s*:\s*(stacked|side)\b/m, dash);
  }
});

// --- when the System section holds itself open ----------------------------------------------------------------------------------------

const H = (state: Record<string, string>, attrs: Record<string, Record<string, unknown>> = {}): States =>
  Object.fromEntries(Object.entries(state).map(([id, s]) => [id, { state: s, attributes: attrs[id] }]));
const IDS = ["sensor.ecco_health_a", "sensor.ecco_health_rtc", "sensor.ecco_health_c"];
const idle = (kind: "free_power" | "dump"): SessionView =>
  resolveSession({ active: "off", endsAtText: "Inactive", scheduleStatus: "IDLE", statusText: "Inactive", anyConfigured: true }, NOW, kind);
const running = (kind: "free_power" | "dump"): SessionView =>
  resolveSession({ active: "on", endsAtText: "Active - end time unavailable", scheduleStatus: "ACTIVE", statusText: "ACTIVE", anyConfigured: true }, NOW, kind);
const failedSession = (kind: "free_power" | "dump"): SessionView =>
  resolveSession({ active: "off", endsAtText: "Inactive", scheduleStatus: "FAILED", statusText: "Inactive", anyConfigured: true }, NOW, kind);
const sessions = (fp: SessionView, dump: SessionView) => [
  { name: "Free Power", view: fp },
  { name: "Dump to Grid", view: dump },
];
const healthy = resolveHealth(IDS, [], H({ [IDS[0]!]: "HEALTHY", [IDS[1]!]: "HEALTHY", [IDS[2]!]: "HEALTHY" }));

test("all healthy, grid connected, nothing running: the section stays folded and says so", () => {
  const a = systemAttention({ health: healthy, gridConnected: "on", sessions: sessions(idle("free_power"), idle("dump")) });
  assert.equal(a.open, false);
  assert.equal(a.tone, "ok");
  assert.equal(a.word, "All healthy");
  assert.deepEqual(a.reasons, []);
});

test("every alarm holds the section open and names itself on the closed bar", () => {
  const failed = resolveHealth(IDS, [], H({ [IDS[0]!]: "FAILED", [IDS[1]!]: "HEALTHY", [IDS[2]!]: "HEALTHY" }));
  const f = systemAttention({ health: failed, gridConnected: "on", sessions: sessions(idle("free_power"), idle("dump")) });
  assert.deepEqual([f.open, f.tone, f.word], [true, "alert", "Attention"]);
  const degraded = resolveHealth(IDS, [], H({ [IDS[0]!]: "DEGRADED", [IDS[1]!]: "HEALTHY", [IDS[2]!]: "HEALTHY" }));
  assert.deepEqual([systemAttention({ health: degraded, gridConnected: "on", sessions: [] }).open, systemAttention({ health: degraded, gridConnected: "on", sessions: [] }).tone], [true, "warn"]);
  const warned = resolveHealth(IDS, [], H({ [IDS[0]!]: "HEALTHY", [IDS[1]!]: "WARNING", [IDS[2]!]: "HEALTHY" }, { [IDS[1]!]: { reason_codes: ["RTC_STALL_DETECTED"] } }));
  const w = systemAttention({ health: warned, gridConnected: "on", sessions: [] });
  assert.deepEqual([w.open, w.tone, w.word], [true, "warn", "Check"]);
  const attention = resolveHealth(IDS, ["binary_sensor.ecco_dump_limits_attention"], H({ [IDS[0]!]: "HEALTHY", [IDS[1]!]: "HEALTHY", [IDS[2]!]: "HEALTHY", "binary_sensor.ecco_dump_limits_attention": "on" }));
  assert.equal(systemAttention({ health: attention, gridConnected: "on", sessions: [] }).open, true);
  const grid = systemAttention({ health: healthy, gridConnected: "off", sessions: [] });
  assert.deepEqual([grid.open, grid.tone, grid.word], [true, "alert", "Grid disconnected"]);
  const run = systemAttention({ health: healthy, gridConnected: "on", sessions: sessions(running("free_power"), idle("dump")) });
  assert.deepEqual([run.open, run.tone, run.word], [true, "accent", "Free Power active"]);
  const bad = systemAttention({ health: healthy, gridConnected: "on", sessions: sessions(idle("free_power"), failedSession("dump")) });
  assert.deepEqual([bad.open, bad.tone, bad.word], [true, "alert", "Dump to Grid failed"]);
  // Several at once: the most serious first, two named at most.
  const many = systemAttention({ health: failed, gridConnected: "off", sessions: sessions(running("free_power"), idle("dump")) });
  assert.equal(many.word, "Attention · Grid disconnected");
  assert.equal(many.reasons.length, 3);
});

test("a routine clock correction does not hold the section open; a stuck one does; unknown health is a word, not an alarm", () => {
  const routine = resolveHealth(IDS, [], H({ [IDS[0]!]: "HEALTHY", [IDS[1]!]: "WARNING", [IDS[2]!]: "HEALTHY" }, { [IDS[1]!]: { reason_codes: ["RTC_CORRECTION_ACTIVE"] } }));
  const r = systemAttention({ health: routine, gridConnected: "on", sessions: [] });
  assert.deepEqual([r.open, r.tone, r.word], [false, "ok", "All healthy · clock correction running"]);
  const stuck = resolveHealth(IDS, [], H({ [IDS[0]!]: "HEALTHY", [IDS[1]!]: "FAILED", [IDS[2]!]: "HEALTHY" }, { [IDS[1]!]: { reason_codes: ["RTC_CORRECTION_STUCK"] } }));
  assert.equal(systemAttention({ health: stuck, gridConnected: "on", sessions: [] }).open, true);
  const unknown = resolveHealth(IDS, [], H({}));
  const u = systemAttention({ health: unknown, gridConnected: "unknown", sessions: [] });
  assert.deepEqual([u.open, u.tone, u.word], [false, "muted", "Health unknown"]);
});

test("some, but not all, health sensors unreadable: the closed bar never says All healthy, and the section is not forced open", () => {
  const partial = resolveHealth(IDS, [], H({ [IDS[0]!]: "HEALTHY", [IDS[2]!]: "HEALTHY" }));
  assert.equal(partial.unknown.length, 1);
  const p = systemAttention({ health: partial, gridConnected: "on", sessions: [] });
  assert.deepEqual([p.open, p.tone, p.word], [false, "muted", "1 unknown"]);
  const two = resolveHealth(IDS, [], H({ [IDS[0]!]: "HEALTHY" }));
  assert.equal(systemAttention({ health: two, gridConnected: "on", sessions: [] }).word, "2 unknown");
  // A real alarm still wins over the unknown count.
  const failedPlus = resolveHealth(IDS, [], H({ [IDS[0]!]: "FAILED", [IDS[2]!]: "HEALTHY" }));
  const fp = systemAttention({ health: failedPlus, gridConnected: "on", sessions: [] });
  assert.deepEqual([fp.open, fp.tone, fp.word], [true, "alert", "Attention"]);
});

test("open = needs attention OR the owner opened it", () => {
  assert.equal(sectionOpen(false, false), false);
  assert.equal(sectionOpen(true, false), true);
  assert.equal(sectionOpen(false, true), true);
  assert.equal(sectionOpen(true, true), true);
});

// --- the rows kept and the rows dropped -----------------------------------------------------------------------------------------------

test("Free Power and Dump rows appear only while there is something to say", () => {
  assert.equal(sessionRowShown(idle("free_power"), true), false);
  assert.equal(sessionRowShown(running("dump"), true), true);
  assert.equal(sessionRowShown(failedSession("free_power"), true), true);
  const armed = resolveSession({ active: "off", endsAtText: "Inactive", scheduleStatus: "ARMED", statusText: "Inactive", scheduleAttrs: { scheduled_start: "02:00:00", duration_minutes: 60 }, anyConfigured: true }, NOW, "free_power");
  assert.equal(sessionRowShown(armed, true), true);
  const completed = resolveSession({ active: "off", endsAtText: "Inactive", scheduleStatus: "COMPLETED", statusText: "Inactive", anyConfigured: true }, NOW, "dump");
  assert.equal(sessionRowShown(completed, true), false);
  // An unreadable lease is shown (it is information) when configured, and never when the feature is not configured at all.
  const unreadable = resolveSession({ active: "unknown", endsAtText: undefined, scheduleStatus: undefined, statusText: undefined, anyConfigured: true }, NOW, "dump");
  assert.equal(sessionRowShown(unreadable, true), true);
  assert.equal(sessionRowShown(resolveSession({ active: "unknown", endsAtText: undefined, scheduleStatus: undefined, statusText: undefined, anyConfigured: false }, NOW, "dump"), false), false);
});

test("the time-to-reserve row only when the Battery pill is not already showing it", () => {
  const id = "sensor.ecco_battery_time_to_reserve";
  assert.equal(reserveRowShown(undefined), false);
  assert.equal(reserveRowShown(resolveReserveRuntime(id, 120, { status: "discharging" })), false);
  assert.equal(reserveRowShown(resolveReserveRuntime(id, 0, { status: "at_reserve" })), false);
  assert.equal(reserveRowShown(resolveReserveRuntime(id, 0, { status: "charging" })), true);
  assert.equal(reserveRowShown(resolveReserveRuntime(id, null, { status: "insufficient_data" })), true);
});

test("health is ONE line, N of N subsystems healthy, and counts a routine correction as healthy", () => {
  assert.equal(healthLine(healthy), "3 of 3 subsystems healthy");
  const mixed = resolveHealth(IDS, [], H({ [IDS[0]!]: "FAILED", [IDS[1]!]: "WARNING", [IDS[2]!]: "UNAVAILABLE" }, { [IDS[1]!]: { reason_codes: ["RTC_STALL_DETECTED"] } }));
  assert.equal(healthLine(mixed), "0 of 3 subsystems healthy");
  const routine = resolveHealth(IDS, [], H({ [IDS[0]!]: "HEALTHY", [IDS[1]!]: "WARNING", [IDS[2]!]: "HEALTHY" }, { [IDS[1]!]: { reason_codes: ["RTC_CORRECTION_ACTIVE"] } }));
  assert.equal(healthLine(routine), "3 of 3 subsystems healthy");
  assert.equal(healthLine(resolveHealth([], [], {})), null);
});

test("one schedule row names the inverter's current slot; an unknown schedule stays unknown", () => {
  const starts = [30, 330, 600, 960, 1140, 1410];
  const v = resolveTouSlot(starts, 60, "on");
  assert.deepEqual(scheduleRow(v, "Grid", 100), { label: "Inverter schedule now", value: "Slot 1", note: "00:30–05:30 · Grid · 100%" });
  assert.equal(scheduleRow(v, undefined, null).note, "00:30–05:30");
  assert.equal(scheduleRow(v, "unavailable", 100).note, "00:30–05:30 · 100%");
  const unknown = scheduleRow(resolveTouSlot([null, null, null, null, null, null], 60, "on"), "Grid", 100);
  assert.equal(unknown.value, "--");
  assert.equal(unknown.note, "Schedule unavailable");
});

test("Today: the closed bar's summary leaves out a missing figure; the forecast row reads like the old tile", () => {
  assert.equal(todaySummary("12.3 kWh", "9.1 kWh", "57 %"), "Solar 12.3 kWh · Home 9.1 kWh · 57 % from solar");
  assert.equal(todaySummary(null, "9.1 kWh", null), "Home 9.1 kWh");
  assert.equal(todaySummary(null, null, null), "");
  const fmt = (v: number | null) => (v === null ? "--" : `${v} kWh`);
  assert.deepEqual(forecastLine(20, 8, 12, true, fmt), { value: "20 kWh", sub: "8 kWh still expected · 12 kWh so far", known: true });
  assert.equal(forecastLine(20, null, 12, true, fmt).sub, "12 kWh generated so far");
  assert.equal(forecastLine(null, null, null, true, fmt).sub, "Remaining forecast unavailable");
  assert.deepEqual(forecastLine(null, null, null, false, fmt), { value: "--", sub: "No forecast entity configured", known: false });
});

// --- the card file: wiring that needs a browser to run -------------------------------------------------------------------------------

const src = read("src/ecco-flow-3d-card.ts");

test("the card renders the stacked layout unless features.layout says side, and keeps the side markup", () => {
  assert.match(src, /layoutOf\(config\.features\?\.layout\) \?\? DEFAULT_LAYOUT\) === "stacked"\) return this\._renderStacked/);
  for (const keep of ['<div class="body">', '<div class="side">', "@container (min-width: 760px)", "minmax(0, 1.75fr) minmax(300px, 1fr)"]) assert.ok(src.includes(keep), `side layout keeps ${keep}`);
});

test("stacked: the tile grid is not rendered, so no tile repeats what the strip, pills and cards show", () => {
  const start = src.indexOf("private _renderStacked(");
  const stacked = src.slice(start, src.indexOf("\n  // ----", start));
  assert.ok(!stacked.includes("_renderStatus("), "no status tile grid in stacked mode");
  assert.ok(!stacked.includes("_renderDetails("), "no second details dropdown in stacked mode");
  const fold = src.slice(src.indexOf("private _renderSystemFold("), src.indexOf("private _renderStacked("));
  for (const dropped of ['"TOU Slot"', '"Charge Source"', '"Target SOC"', '"Runtime"', "status-age", '"Forecast tomorrow"', '"Time to charge target"', '"Home load"', '"Grid power"', '"Battery power"', '"State of charge"']) {
    assert.ok(!fold.includes(dropped), `the System section drops ${dropped}`);
  }
});

test("stacked: a section that needs attention cannot be folded away, and the open state is component state only", () => {
  assert.match(src, /if \(attn\.open\) e\.preventDefault\(\)/);
  assert.match(src, /sectionOpen\(attn\.open, this\._systemOpen\)/);
  assert.match(src, /@state\(\) private _systemOpen = false/);
  assert.doesNotMatch(src, /localStorage|sessionStorage/);
});

test("stacked: the dead-space rules are in the card CSS", () => {
  assert.match(src, /\.card\.stacked \{\s*padding: 0;/);
  assert.match(src, /\.pad \{\s*padding: 8px;/);
  assert.match(src, /@container \(max-width: 519px\) \{\s*\.pad \{\s*padding: 6px;/);
  assert.match(src, /\.stacked \.scene \{\s*max-height: none;/);
  assert.match(src, /\.stacked \.diag-metrics \.metric-label \{\s*min-height: 0;/);
  assert.match(src, /@container \(min-width: 640px\) \{\s*\.dock \{\s*grid-template-columns: repeat\(2, minmax\(0, 1fr\)\);/);
  assert.match(src, /\.dock \.fold\[open\] \{\s*grid-column: 1 \/ -1;/);
});
