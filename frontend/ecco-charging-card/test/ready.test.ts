// UI5 lane C (owner item 7): the Ready badge of the master Charging card says Ready only when something can really start. Gentle Charging says Ready when it would start tonight; Free Power says
// Ready when its start conditions hold (telemetry, configuration readback, clock, clock correction, manual write, and the Home Assistant start gate when that package is installed). Held, Running
// and Needs you are never changed, and a Free Power that cannot start never turns a Ready into anything else. Nothing here turns a control on.
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { FreePowerKitSlot } from "../src/freePowerKit.ts";
import { validateConfig } from "../src/config.ts";
import { masterPillWord } from "../src/view/views.ts";
import type { ViewCtx } from "../src/view/views.ts";
import { FP, FP_SCHEDULE, idleStates, withStates } from "../../ecco-session-kit/test/support/fixtures.ts";
import { DEV, IDS, NOW, TZ, base, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { flatten, loadCardClass, textOf } from "./support/loadCard.ts";
import type { CardClass } from "./support/loadCard.ts";

let Card: CardClass;
before(async () => {
  Card = await loadCardClass("src/entry.ts");
});

const G = {
  telemetry_online: IDS.telemetry_online,
  configuration_online: `binary_sensor.${DEV}_configuration_online`,
  time_trusted: "binary_sensor.ecco_time_trusted_for_leases",
  rtc_correction: `binary_sensor.${DEV}_rtc_correction_in_progress`,
  manual_write: `binary_sensor.${DEV}_manual_write_in_progress`,
  start_gate: "binary_sensor.ecco_charge_start_allowed",
};
const SOURCES = { start_inhibit: IDS.start_inhibit, gates: G };
const CFG = { type: "custom:ecco-charging-card", view: "master", device: DEV, free_power: FP as unknown as Record<string, string>, schedule: FP_SCHEDULE as unknown as Record<string, string>, sources: SOURCES };

/** The Charging card's calm states plus the kit's idle Free Power states, with every start condition healthy. */
function states(over: Record<string, string | { state: string; attributes?: Record<string, unknown> } | null> = {}): States {
  const s = { ...base(), ...(idleStates() as States) } as States;
  return patch(s, {
    [G.configuration_online]: "on",
    [G.time_trusted]: "on",
    [G.rtc_correction]: "off",
    [G.manual_write]: "off",
    [G.start_gate]: { state: "on", attributes: { blocked_by: [] } },
    ...over,
  });
}

function mount(s: States, cfg: Record<string, unknown> = CFG) {
  const card = new Card();
  card.now = () => NOW;
  card.setConfig(cfg);
  card.hass = { states: s, config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  return { card, markup: () => flatten(card.render()) };
}
const pillOf = (markup: string): string => {
  const m = /data-pill="[^"]*">(?:<span class="ecco-pill__dot"><\/span>)?([^<]*)<\/span>/.exec(markup);
  return (m?.[1] ?? "").trim();
};
/** A Gentle that is off (protection only): the hero says Standby on its own. */
const gentleOff = (extra: Record<string, string | { state: string; attributes?: Record<string, unknown> } | null> = {}): States =>
  states({ [IDS.automation_enabled]: "off", [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "AUTOMATION_DISABLED", ...extra });

test("config: the start conditions are one nested mapping of entity ids under sources, refused when a leaf is not an id", () => {
  assert.equal(validateConfig(CFG).ok, true);
  const bad = validateConfig({ ...CFG, sources: { ...SOURCES, gates: { ...G, start_gate: "not an id" } } });
  assert.equal(bad.ok, false);
  assert.match(bad.errors.join(" "), /sources\.gates\.start_gate must be an entity id/);
  assert.equal(validateConfig({ ...CFG, sources: { ...SOURCES, gates: { a: { b: "sensor.x" } } } }).ok, false, "nesting stops at one level");
});

test("the Free Power slot says whether it can really start: healthy conditions are ready, each failing one is not, in words", () => {
  const slot = new FreePowerKitSlot();
  const config = validateConfig(CFG).config as unknown as Record<string, unknown>;
  const ctx = (s: States) => ({ states: s, nowMs: NOW, tz: TZ, send: () => true, config });
  assert.deepEqual(slot.startability(ctx(states())), { ready: true, why: null });
  const cases: [Record<string, string | { state: string; attributes?: Record<string, unknown> } | null>, string][] = [
    [{ [G.rtc_correction]: "on" }, "the inverter clock is being corrected"],
    [{ [G.manual_write]: "on" }, "a manual inverter write is in progress"],
    [{ [G.configuration_online]: "off" }, "the inverter settings are not being read back"],
    [{ [G.time_trusted]: "off" }, "the clock is not trusted yet"],
    [{ [G.telemetry_online]: "off" }, "the dongle is not sending readings"],
    [{ [G.start_gate]: { state: "off", attributes: { blocked_by: ["TELEMETRY_STALE"] } } }, "the last reading from the dongle is too old"],
    [{ [G.manual_write]: "unavailable" }, "the manual write state cannot be read"],
    [{ [IDS.start_inhibit]: "SKIP_TONIGHT" }, "Skip tonight is on"],
  ];
  for (const [over, why] of cases) assert.deepEqual(slot.startability(ctx(states(over))), { ready: false, why }, why);
  // a card with no Free Power block cannot say
  assert.equal(slot.startability({ ...ctx(states()), config: { ...config, free_power: undefined } }), null);
});

test("a site that configures no start conditions is judged exactly as before (the kit's own inhibit list only)", () => {
  const slot = new FreePowerKitSlot();
  const plain = validateConfig({ ...CFG, sources: { start_inhibit: IDS.start_inhibit } }).config as unknown as Record<string, unknown>;
  const s = states({ [G.rtc_correction]: "on", [G.manual_write]: "unavailable" });
  assert.deepEqual(slot.startability({ states: s, nowMs: NOW, tz: TZ, send: () => true, config: plain }), { ready: true, why: null });
});

test("the master head: Gentle off reads Standby; Free Power really startable upgrades it to Ready; a Free Power that cannot start leaves it Standby", () => {
  assert.equal(pillOf(mount(gentleOff()).markup()), "Ready", "Free Power can start, so the head says Ready");
  assert.equal(pillOf(mount(gentleOff({ [G.rtc_correction]: "on" })).markup()), "Standby");
  assert.equal(pillOf(mount(gentleOff({ [G.start_gate]: { state: "off", attributes: { blocked_by: ["IMPORT_HEADROOM"] } } })).markup()), "Standby");
  assert.equal(pillOf(mount(gentleOff({ [G.manual_write]: "unavailable" })).markup()), "Standby", "unreadable is never ready");
  // without a Free Power block the head is Gentle's alone
  const { free_power: _f, schedule: _s, ...noFp } = CFG;
  assert.equal(pillOf(mount(gentleOff(), noFp).markup()), "Standby");
});

test("Gentle ready tonight is Ready whatever Free Power says; Held, Running and Needs you are never changed by Free Power", () => {
  assert.equal(pillOf(mount(states({ [G.rtc_correction]: "on" })).markup()), "Ready");
  assert.equal(pillOf(mount(states({ [IDS.start_inhibit]: "SKIP_TONIGHT" })).markup()), "Held");
  assert.equal(pillOf(mount(states({ [IDS.latch]: "on" })).markup()), "Needs you");
  assert.equal(pillOf(mount(states({ [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PROFILE_NOT_VALID", [G.rtc_correction]: "on" })).markup()), "Not ready");
});

test("the master pill word function is pure: only Standby and Not ready are upgraded, and only by a Free Power that can start", () => {
  const ctx = (pill: string, slotReady: boolean | null): ViewCtx => ({ model: { hero: { master: { pill } } }, slotReady }) as unknown as ViewCtx;
  assert.equal(masterPillWord(ctx("Standby", true)), "Ready");
  assert.equal(masterPillWord(ctx("Not ready", true)), "Ready");
  for (const p of ["Held", "Running", "Needs you", "Ready"]) assert.equal(masterPillWord(ctx(p, true)), p);
  for (const slotReady of [false, null]) assert.equal(masterPillWord(ctx("Standby", slotReady)), "Standby");
});

test("the master view still draws no control of its own beside the badge, and the card text holds no entity id or code", () => {
  const m = mount(gentleOff({ [G.start_gate]: { state: "off", attributes: { blocked_by: ["MANUAL_WRITE"] } } }), { ...CFG, view: "full" });
  const text = textOf(m.markup());
  assert.doesNotMatch(text, /MANUAL_WRITE|binary_sensor|blocked_by/);
  assert.match(text, /a manual inverter write is in progress/);
});
