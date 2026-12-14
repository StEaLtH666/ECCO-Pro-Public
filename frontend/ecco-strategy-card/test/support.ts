// Shared test helpers (not a test file: the test glob is test/*.test.ts).
// The ECCO Intelligence states come from the golden contract fixtures READ IN PLACE (intelligence/tests/fixtures/advisory_contract, the same
// files the Intelligence card's own suite uses); nothing is copied. Entity ids are the repository placeholder slug only.
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { COPY } from "../src/copy.ts";
import { normaliseConfig } from "../src/config.ts";
import type { StrategyConfig } from "../src/config.ts";
import { buildStrategy } from "../src/model/strategy.ts";
import type { StrategyModel } from "../src/model/strategy.ts";
import type { WeatherInputs } from "../src/model/energy.ts";
import type { States } from "../../ecco-design/src/types.ts";

export const here = path.dirname(fileURLToPath(import.meta.url));
export const cardDir = path.resolve(here, "..");
export const repoRoot = path.resolve(cardDir, "..", "..");
export const fixtureDir = path.join(repoRoot, "intelligence", "tests", "fixtures", "advisory_contract");
export const TZ = "Europe/London";
export const SLUG = "ecco_clock_dongle";

export const IDS = {
  status: "sensor.ecco_intel_status",
  charge_target: "sensor.ecco_intel_charge_target",
  paused: "input_boolean.ecco_intel_paused",
  watchdog: "binary_sensor.ecco_intel_watchdog_fresh",
} as const;

export const FIXTURES = ["all_open_blocked", "synthetic_ok", "stale", "paused", "self_test_failed", "starting"] as const;
export type FixtureName = (typeof FIXTURES)[number];

interface FixtureEntity {
  state: unknown;
  recorded: Record<string, unknown>;
  unrecorded: Record<string, unknown>;
}
interface Fixture {
  entities: Record<string, FixtureEntity>;
}

export function loadFixture(name: FixtureName): Fixture {
  return JSON.parse(readFileSync(path.join(fixtureDir, `${name}.json`), "utf8")) as Fixture;
}

/** A Home Assistant state string for a published value: null is unknown, a boolean on or off, a number as Python prints it. */
export function haState(v: unknown): string {
  if (v === null || v === undefined) return "unknown";
  if (v === true) return "on";
  if (v === false) return "off";
  if (typeof v === "number") return Number.isInteger(v) ? v.toFixed(1) : String(v);
  return String(v);
}

export function intelStates(name: FixtureName, o: { paused?: string | null; watchdog?: string | null } = {}): States {
  const f = loadFixture(name);
  const out: States = {};
  for (const [eid, e] of Object.entries(f.entities)) {
    out[eid] = { state: haState(e.state), attributes: structuredClone({ ...e.recorded, ...e.unrecorded }) };
  }
  const paused = o.paused === undefined ? "off" : o.paused;
  const dog = o.watchdog === undefined ? "on" : o.watchdog;
  if (paused !== null) out["input_boolean.ecco_intel_paused"] = { state: paused, attributes: {} };
  if (dog !== null) out["binary_sensor.ecco_intel_watchdog_fresh"] = { state: dog, attributes: {} };
  return out;
}

export function generatedMs(name: FixtureName): number {
  const f = loadFixture(name);
  return Date.parse(String((f.entities[IDS.status] as FixtureEntity).recorded.generated_at));
}

const ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})$/;
/** Move every ISO timestamp of the Intelligence states by `deltaMs` (so a fixture can be read at another time of day). */
export function retime(states: States, deltaMs: number): States {
  const walk = (v: unknown): unknown => {
    if (typeof v === "string" && ISO.test(v)) return new Date(Date.parse(v) + deltaMs).toISOString().replace(".000Z", "+00:00");
    if (Array.isArray(v)) return v.map(walk);
    if (v && typeof v === "object") return Object.fromEntries(Object.entries(v as Record<string, unknown>).map(([k, x]) => [k, walk(x)]));
    return v;
  };
  const out: States = {};
  for (const [k, o] of Object.entries(states)) out[k] = o ? { state: o.state, attributes: walk(o.attributes) as Record<string, unknown> } : o;
  return out;
}

export const ENTITIES = {
  gentle_active: "binary_sensor.ecco_clock_dongle_gentle_charge_active",
  free_power_active: "binary_sensor.ecco_clock_dongle_free_power_active",
  dump_active: "binary_sensor.ecco_clock_dongle_dump_to_grid_active",
  gentle_status: "sensor.ecco_gentle_auto_status",
  gentle_auto_inputs: "sensor.ecco_gentle_auto_inputs",
  gentle_target: "sensor.ecco_gentle_effective_target_soc",
  gentle_target_basis: "sensor.ecco_gentle_target_basis",
  plan_export_hold: "sensor.ecco_plan_export_hold",
  free_power_armed: "input_boolean.ecco_free_power_schedule_armed",
  free_power_start: "input_datetime.ecco_free_power_schedule_start",
  free_power_duration: "input_number.ecco_free_power_schedule_duration",
  free_power_power: "input_number.ecco_free_power_schedule_power",
  dump_armed: "input_boolean.ecco_dump_to_grid_schedule_armed",
  dump_start: "input_datetime.ecco_dump_to_grid_schedule_start",
  dump_duration: "input_number.ecco_dump_to_grid_schedule_duration",
  dump_power: "input_number.ecco_dump_to_grid_schedule_power",
  dump_stop_soc: "input_number.ecco_dump_to_grid_schedule_stop_soc",
  solar_today: "sensor.ecco_solar_forecast_today",
  solar_tomorrow: "sensor.ecco_solar_forecast_tomorrow",
  solcast_today: "sensor.solcast_pv_forecast_forecast_today",
  solcast_tomorrow: "sensor.solcast_pv_forecast_forecast_tomorrow",
  weather: "weather.forecast_home",
  energy_battery_charge_today: "sensor.ecco_energy_battery_charge_today",
  energy_grid_import_today: "sensor.ecco_energy_grid_import_today",
  energy_pv_today: "sensor.ecco_energy_pv_today",
  battery_time_to_reserve: "sensor.ecco_battery_time_to_reserve",
  tariff_band: "sensor.ecco_tariff_band",
  import_rate: "sensor.ecco_import_rate",
  tariff_ready: "binary_sensor.ecco_next_day_tariff_ready",
  next_day_min_rate: "sensor.ecco_next_day_minimum_import_rate",
  next_day_max_rate: "sensor.ecco_next_day_maximum_import_rate",
  today_cheap_rate: "sensor.ecco_today_cheap_import_rate",
  today_peak_rate: "sensor.ecco_today_peak_import_rate",
} as const;

export function config(over: Record<string, unknown> = {}): StrategyConfig {
  return normaliseConfig({ type: "custom:ecco-strategy-card", plan: { entity_prefix: SLUG }, entities: { ...ENTITIES }, ...over });
}

/** The six inverter slots: a Grid slot 00:30 to 05:30 charging to 80 %, then five quiet slots. */
export function slotStates(rows: ReadonlyArray<readonly [string, number, number, "Grid" | "None"]> = [["00:30", 8000, 80, "Grid"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["22:00", 8000, 5, "None"]]): States {
  const out: States = {};
  rows.forEach(([time, power, soc, charge], i) => {
    const b = `sensor.${SLUG}_ecco_timezone${i + 1}_`;
    out[`${b}time`] = { state: time, attributes: {} };
    out[`${b}power`] = { state: String(power), attributes: {} };
    out[`${b}soc`] = { state: String(soc), attributes: {} };
    out[`${b}charge`] = { state: charge, attributes: {} };
  });
  return out;
}

export function s(state: string, attributes: Record<string, unknown> = {}): { state: string; attributes: Record<string, unknown> } {
  return { state, attributes };
}

/** auto_inputs text with the fields this card reads (everything else a plausible filler): OK;src;tgt;soc;aim;end;left;lend;lo;hi;whneed;needw;needwe;capw;needa;capa;wpa;eff;rstep;house;done;over;dwell */
export function autoInputs(o: { tgt?: number; soc?: number; whneed?: number; eff?: number; done?: 0 | 1 } = {}): string {
  const f = ["OK", "tou", String(o.tgt ?? 80), String(o.soc ?? 57), "1800000000", "1800003600", "3000", "6600", "5", "185", String(o.whneed ?? 7300), "3000", "2600", "6000", "60", "120", "53.5", String(o.eff ?? 0.9), "10", "800", String(o.done ?? 0), "0", "600"];
  return f.join(";");
}

/** A complete, healthy set of states at a given instant: Intelligence OK (retimed to `nowMs`), six slots, nothing running, counters, tariff. */
export function baseStates(nowMs: number, over: States = {}): States {
  const gen = generatedMs("synthetic_ok");
  const intel = retime(intelStates("synthetic_ok"), nowMs - 120000 - gen);
  return {
    ...intel,
    ...slotStates(),
    ...overrideStates({}, nowMs),
    [ENTITIES.gentle_active]: s("off"),
    [ENTITIES.free_power_active]: s("off"),
    [ENTITIES.dump_active]: s("off"),
    [ENTITIES.gentle_status]: s("Charging at 60 A towards 80 %."),
    [ENTITIES.gentle_auto_inputs]: s(autoInputs()),
    [ENTITIES.gentle_target]: s("80"),
    [ENTITIES.gentle_target_basis]: s("CONFIGURED"),
    [ENTITIES.plan_export_hold]: s("clear", { held_by: "" }),
    [ENTITIES.free_power_armed]: s("off"),
    [ENTITIES.free_power_start]: s("2030-01-16 12:00:00"),
    [ENTITIES.free_power_duration]: s("60"),
    [ENTITIES.free_power_power]: s("5000"),
    [ENTITIES.dump_armed]: s("off"),
    [ENTITIES.dump_start]: s("2030-01-16 16:30:00"),
    [ENTITIES.dump_duration]: s("40"),
    [ENTITIES.dump_power]: s("2000"),
    [ENTITIES.dump_stop_soc]: s("30"),
    [ENTITIES.solar_today]: s("3.8"),
    [ENTITIES.solar_tomorrow]: s("4.4"),
    [ENTITIES.energy_battery_charge_today]: s("5.3"),
    [ENTITIES.energy_grid_import_today]: s("7.3"),
    [ENTITIES.energy_pv_today]: s("0.4"),
    [ENTITIES.battery_time_to_reserve]: s("500"),
    [ENTITIES.tariff_band]: s("Cheap"),
    [ENTITIES.import_rate]: s("7.5"),
    [ENTITIES.tariff_ready]: s("on"),
    [ENTITIES.next_day_min_rate]: s("7.5"),
    [ENTITIES.next_day_max_rate]: s("29.8"),
    [ENTITIES.today_cheap_rate]: s("7.5"),
    [ENTITIES.today_peak_rate]: s("29.8"),
    ...over,
  };
}

/** The charge target item with the full advice summary the engine publishes (grid energy, need, reserve, binding), in place of the fixture's trimmed one. */
export function richAdvice(states: States, extra: Record<string, unknown> = {}): States {
  const id = IDS.charge_target;
  const cur = states[id];
  if (!cur) return states;
  const adv = { target_soc_pct: 80, binding_constraint: "DEMAND", grid_charge_kwh: 3.8, demand_planning_kwh: 6.4, pv_credit_used_kwh: 0, net_need_kwh: 6.4, effective_reserve_pct: 5, ...extra };
  return { ...states, [id]: { state: cur.state, attributes: { ...(cur.attributes as Record<string, unknown>), advice: adv } } };
}

export const NOW = Date.parse("2030-01-16T02:10:00Z");

export function model(states: States, cfg: StrategyConfig = config(), nowMs = NOW, weather: WeatherInputs | null = null): StrategyModel {
  return buildStrategy({ states, cfg, nowMs, tz: TZ, weather });
}

// ---- rendering a Lit template to text without a DOM ------------------------------------------------------------------------------------

const ESC: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" };
const escape = (s: string): string => s.replace(/[&<>"]/g, (c) => ESC[c] as string);
const DEC: Record<string, string> = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"' };

/** Serialise a Lit TemplateResult (and anything nested in it) to markup. Event handlers and `nothing` print nothing; unsafeHTML prints its raw text. */
export function templateToString(v: unknown): string {
  if (v === null || v === undefined) return "";
  if (typeof v === "boolean") return String(v);
  if (typeof v === "string") return escape(v);
  if (typeof v === "number") return String(v);
  if (typeof v === "function") return "";
  if (Array.isArray(v)) return v.map(templateToString).join("");
  const o = v as { _$litType$?: unknown; strings?: readonly string[]; values?: unknown[]; _$litDirective$?: unknown };
  if (o._$litType$ !== undefined && o.strings) {
    let out = "";
    o.strings.forEach((str, i) => {
      out += str;
      if (i < (o.values ?? []).length) out += templateToString((o.values as unknown[])[i]);
    });
    return out;
  }
  if (o._$litDirective$ !== undefined) return String((o.values ?? [""])[0] ?? "");
  return "";
}

/** The visible text: tags and the style block removed, entities decoded, blanks collapsed. */
export function textOf(markup: string): string {
  return markup
    .replace(/<style>[\s\S]*?<\/style>/g, "")
    .replace(/<svg class="ecco-sprite"[\s\S]*?<\/svg>/g, "")
    .replace(/<[^>]+>/g, " ")
    .replace(/&(amp|lt|gt|quot);/g, (e) => DEC[e] as string)
    .replace(/\s+/g, " ")
    .trim();
}

/** Every text node of the rendered markup as its own string (what a text lint reads one by one). */
export function textNodes(markup: string): string[] {
  return markup
    .replace(/<svg class="ecco-sprite"[\s\S]*?<\/svg>/g, "")
    .split(/<[^>]+>/g)
    .map((t) => t.replace(/&(amp|lt|gt|quot);/g, (e) => DEC[e] as string).replace(/\s+/g, " ").trim())
    .filter((t) => t.length > 0);
}

export { COPY };

// ---- override helpers (the plan helper package's three kinds, each with a start, an expiry and the absolute epoch record) -----------------

const KINDS = ["hold_battery", "skip_tonight", "prepare_power_cut"] as const;
export type OverrideKindName = (typeof KINDS)[number];

const pad2 = (n: number): string => String(n).padStart(2, "0");
/** A local wall-clock text "YYYY-MM-DD HH:MM:SS" of an instant in Europe/London (the tests use January, so GMT: the same as UTC). */
export function localText(ms: number): string {
  const d = new Date(ms);
  return `${d.getUTCFullYear()}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())} ${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}:00`;
}

/** All override helpers; the kinds in `running` are on from `startMs` to `endMs`, the others read as ended long ago (never unreadable). */
export function overrideStates(running: Partial<Record<OverrideKindName, { startMs: number; endMs: number }>>, nowMs: number): States {
  const out: States = {};
  const old = nowMs - 5 * 86400000;
  for (const k of KINDS) {
    const r = running[k];
    const start = r ? r.startMs : old - 3600000;
    const end = r ? r.endMs : old;
    out[`input_datetime.ecco_plan_override_${k}_start`] = s(localText(start), { timestamp: start / 1000 });
    out[`input_datetime.ecco_plan_override_${k}_expires`] = s(localText(end), { timestamp: end / 1000 });
    out[`input_number.ecco_plan_override_${k}_expires_epoch`] = s(String(end / 1000));
  }
  out["input_number.ecco_plan_override_prepare_power_cut_reserve"] = s("30");
  return out;
}

/** The healthy base with the Intelligence states of another golden fixture, retimed so that `nowMs` is 120 s after its publish. */
export function statesWith(fixture: FixtureName, nowMs: number, over: States = {}, o: { paused?: string | null; watchdog?: string | null } = {}): States {
  const intel = retime(intelStates(fixture, o), nowMs - 120000 - generatedMs(fixture));
  return { ...baseStates(nowMs), ...intel, ...over };
}

/** Set one attribute of one state (the others stay). */
export function withAttr(states: States, id: string, attrs: Record<string, unknown>, state?: string): States {
  const cur = states[id];
  return { ...states, [id]: { state: state ?? cur?.state ?? "unknown", attributes: { ...((cur?.attributes as Record<string, unknown>) ?? {}), ...attrs } } };
}
