import { test } from "node:test";
import assert from "node:assert/strict";
import { validateConfig, VIEWS } from "../src/config.ts";
import { defaultGentleIds, GENTLE_ID_KEYS, isDeviceSlug, resolveGentleIds } from "../src/model/ids.ts";

test("a minimal configuration needs only the dongle's device name", () => {
  const r = validateConfig({ type: "custom:ecco-charging-card", device: "ecco_clock_dongle" });
  assert.equal(r.ok, true);
  assert.equal(r.config?.view, "gentle");
  assert.equal(r.config?.surface, "flat");
  assert.equal(r.config?.gauge, "dock");
  assert.deepEqual(r.config?.grid_options, { columns: "full", rows: "auto" });
  assert.equal(r.config?.plan.entity_prefix, "ecco_clock_dongle");
});

test("the device name may come from plan: entity_prefix, the same value the plan and TOU cards take", () => {
  const r = validateConfig({ view: "tonight", plan: { entity_prefix: "ecco_clock_dongle", reserve: "input_number.ecco_minimum_reserve_soc" } });
  assert.equal(r.ok, true);
  assert.equal(r.config?.device, "ecco_clock_dongle");
  assert.equal(validateConfig({ device: "a_b", plan: { entity_prefix: "c_d" } }).ok, false, "two different names are an error");
});

test("without a device name the card says so: it never guesses a slug", () => {
  const r = validateConfig({ view: "gentle" });
  assert.equal(r.ok, false);
  assert.match(r.errors.join(" "), /device name/);
  for (const bad of ["", "Ecco Dongle", "1abc", "a-b", "a.b", 7, null]) assert.equal(validateConfig({ device: bad }).ok, false, String(bad));
  assert.equal(validateConfig(null).ok, false);
  assert.equal(validateConfig("x").ok, false);
  assert.equal(validateConfig([]).ok, false);
});

test("views, surfaces and the look keys are checked", () => {
  for (const v of VIEWS) assert.equal(validateConfig({ device: "d", view: v }).ok, true, v);
  for (const bad of [{ view: "wide" }, { surface: "glass" }, { theme: "blue" }, { perf: "fast" }, { motion: "on" }, { wall: "yes" }, { gauge: "big" }]) assert.equal(validateConfig({ device: "d", ...bad }).ok, false, JSON.stringify(bad));
  const ok = validateConfig({ device: "d", surface: "dock", theme: "dark", perf: "low", motion: "off", wall: true, gauge: "scene" });
  assert.equal(ok.ok, true);
  assert.equal(ok.config?.surface, "dock");
  assert.equal(validateConfig({ device: "d", ecco_theme: "light" }).config?.theme, "light", "ecco_theme is the older spelling");
});

test("entity ids can be overridden one by one, with valid ids only", () => {
  const r = validateConfig({ device: "d", gentle: { auto_status: "sensor.my_status", latch: "binary_sensor.my_latch" } });
  assert.equal(r.ok, true);
  const ids = resolveGentleIds("d", r.config?.gentle);
  assert.equal(ids.auto_status, "sensor.my_status");
  assert.equal(ids.latch, "binary_sensor.my_latch");
  assert.equal(ids.readiness, "sensor.ecco_readiness_gentle");
  assert.equal(validateConfig({ device: "d", gentle: { auto_status: "not an id" } }).ok, false);
  assert.equal(validateConfig({ device: "d", gentle: { made_up: "sensor.x" } }).ok, false);
  assert.equal(validateConfig({ device: "d", gentle: "sensor.x" }).ok, false);
});

test("paths are paths inside Home Assistant, never a URL", () => {
  assert.equal(validateConfig({ device: "d", settings_path: "/ecco-settings", gentle_path: "/ecco-gentle" }).ok, true);
  for (const bad of ["https://example.com/x", "//evil.example/x", "ecco-settings", "/a b", "/a?x=1", "javascript:alert(1)", 5]) {
    assert.equal(validateConfig({ device: "d", settings_path: bad }).ok, false, String(bad));
  }
});

test("the default ids carry the device slug only where the dongle does", () => {
  const ids = defaultGentleIds("ecco_clock_dongle");
  assert.equal(ids.f4_state, "sensor.ecco_clock_dongle_ecco_f4_state");
  assert.equal(ids.lease_active, "binary_sensor.ecco_clock_dongle_gentle_charge_active");
  assert.equal(ids.readiness, "sensor.ecco_readiness_gentle");
  assert.equal(ids.battery_soc, "sensor.ecco_battery_soc");
  assert.equal(Object.keys(ids).length, GENTLE_ID_KEYS.length);
  for (const [k, v] of Object.entries(ids)) assert.match(v, /^[a-z_]+\.[a-z0-9_]+$/, k);
  const other = defaultGentleIds("my_site");
  assert.equal(other.f4_state, "sensor.my_site_ecco_f4_state");
  assert.equal(other.readiness, ids.readiness);
  assert.throws(() => defaultGentleIds("Bad Slug"), RangeError);
  assert.equal(isDeviceSlug("ecco_clock_dongle"), true);
});
