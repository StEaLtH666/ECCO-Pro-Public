// Shared fixtures and a tiny Lit template serialiser for the node tests (no DOM needed: a TemplateResult is plain data).
// All entity ids are in the repository form (the placeholder prefix ecco_clock_dongle); no plate, URL or media id of the owner appears.
import { nothing } from "lit";
import { parseConfig, type ShellConfig } from "../src/config.ts";
import type { StatesLike } from "../../ecco-energy-actions-card/src/plan/adapter.ts";

export const NODES = {
  solar: "sensor.ecco_pv_power",
  house: "sensor.ecco_house_power",
  battery_power: "sensor.ecco_battery_power",
  battery_soc: "sensor.ecco_battery_soc",
  grid_power: "sensor.ecco_grid_power",
  grid_outage: "binary_sensor.ecco_clock_dongle_ecco_grid_connected",
  solar_forecast_today: "sensor.ecco_solar_forecast_today",
  solar_forecast_tomorrow: "sensor.ecco_solar_forecast_tomorrow",
};

export const STRIP = {
  recovery_latch: "binary_sensor.ecco_recovery_latch",
  recovery_banner: "sensor.ecco_recovery_banner",
  f4_state: "sensor.ecco_clock_dongle_ecco_f4_state",
  f4_button: "button.ecco_clock_dongle_stop_grid_charging",
  deadman_armed: "binary_sensor.ecco_clock_dongle_ecco_deadman_armed",
  gentle_active: "binary_sensor.ecco_clock_dongle_gentle_charge_active",
  free_power_active: "binary_sensor.ecco_clock_dongle_free_power_active",
  dump_active: "binary_sensor.ecco_clock_dongle_dump_to_grid_active",
  plan_export_hold: "sensor.ecco_plan_export_hold",
  intent_status: "sensor.ecco_intent_tonight_status",
  intent_target: "sensor.ecco_intent_tonight_target_soc",
  alert_active: "binary_sensor.ecco_alert_active",
  planned_stop_owed: "binary_sensor.ecco_clock_dongle_ecco_planned_stop_owed",
  baseline_tick_overdue: "binary_sensor.ecco_clock_dongle_ecco_baseline_tick_overdue",
};

export const TODAY = {
  pv: "sensor.ecco_energy_pv_today",
  load: "sensor.ecco_energy_load_today",
  grid_import: "sensor.ecco_energy_grid_import_today",
  grid_export: "sensor.ecco_energy_grid_export_today",
  battery_charge: "sensor.ecco_energy_battery_charge_today",
  battery_discharge: "sensor.ecco_energy_battery_discharge_today",
  solar_forecast: "sensor.ecco_solar_forecast_today",
  tariff_band: "sensor.ecco_tariff_band",
  import_rate: "sensor.ecco_import_rate",
};

export const PROT = { import_trusted: "binary_sensor.ecco_clock_dongle_ecco_import_data_trusted", reserve: "sensor.ecco_plan_effective_reserve" };

export function baseConfig(over: Record<string, unknown> = {}): ShellConfig {
  const r = parseConfig({ type: "custom:ecco-scene-shell", mode: "home", nodes: NODES, strip_entities: STRIP, today: TODAY, protections: PROT, ...over });
  if (!r.ok || !r.config) throw new Error(`bad fixture config: ${r.errors.join(" ")}`);
  return r.config;
}

/** A calm night: Gentle charging, 3 kW into the battery, 4.4 kW import, solar off. */
export function calmStates(over: Record<string, string | { state: string; attributes?: Record<string, unknown> } | undefined> = {}): StatesLike {
  const s: StatesLike = {
    [NODES.solar]: { state: "0" },
    [NODES.house]: { state: "1400" },
    [NODES.battery_power]: { state: "-3000" },
    [NODES.battery_soc]: { state: "57" },
    [NODES.grid_power]: { state: "4400" },
    [NODES.grid_outage]: { state: "on" },
    [NODES.solar_forecast_today]: { state: "3.8" },
    [NODES.solar_forecast_tomorrow]: { state: "4.4" },
    [STRIP.recovery_latch]: { state: "off" },
    [STRIP.recovery_banner]: { state: "none" },
    [STRIP.f4_state]: { state: "NONE" },
    [STRIP.f4_button]: { state: "unknown" },
    [STRIP.deadman_armed]: { state: "on" },
    [STRIP.gentle_active]: { state: "on" },
    [STRIP.free_power_active]: { state: "off" },
    [STRIP.dump_active]: { state: "off" },
    [STRIP.plan_export_hold]: { state: "clear" },
    [STRIP.intent_status]: { state: "VALID" },
    [STRIP.intent_target]: { state: "80" },
    [STRIP.alert_active]: { state: "off" },
    [STRIP.planned_stop_owed]: { state: "off" },
    [STRIP.baseline_tick_overdue]: { state: "off" },
    [TODAY.pv]: { state: "0.0" },
    [TODAY.load]: { state: "2.1" },
    [TODAY.grid_import]: { state: "7.3" },
    [TODAY.grid_export]: { state: "0.0" },
    [TODAY.battery_charge]: { state: "5.3" },
    [TODAY.battery_discharge]: { state: "0.0" },
    [TODAY.solar_forecast]: { state: "3.8" },
    [TODAY.tariff_band]: { state: "Cheap" },
    [TODAY.import_rate]: { state: "7.5" },
    [PROT.import_trusted]: { state: "on" },
    [PROT.reserve]: { state: "5" },
  };
  for (const [k, v] of Object.entries(over)) {
    if (v === undefined) delete s[k];
    else s[k] = typeof v === "string" ? { state: v } : v;
  }
  return s;
}

// 13 Dec 2026, 02:10 UTC (GMT in December)
export const NIGHT_MS = Date.UTC(2026, 11, 13, 2, 10);

// ---- Lit template serialiser ---------------------------------------------------------------------------------------------------
const esc = (s: string): string => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");

type Tpl = { _$litType$: number; strings: readonly string[]; values: unknown[] };
const isTpl = (v: unknown): v is Tpl => !!v && typeof v === "object" && "_$litType$" in (v as object);

export function renderToString(v: unknown): string {
  if (v === nothing || v === undefined || v === null || v === false || v === true) return "";
  if (typeof v === "string") return esc(v).replace(/&quot;/g, '"');
  if (typeof v === "number") return String(v);
  if (isTpl(v)) {
    let out = "";
    for (let i = 0; i < v.strings.length; i++) {
      const piece = v.strings[i]!;
      out += piece;
      if (i >= v.values.length) break;
      const val = v.values[i];
      const tagStart = out.lastIndexOf("<");
      const tagEnd = out.lastIndexOf(">");
      const inTag = tagStart > tagEnd;
      if (!inTag) {
        out += renderToString(val);
        continue;
      }
      const tail = out.slice(tagStart);
      const quoted = (tail.match(/"/g) ?? []).length % 2 === 1;
      const bool = /\?([\w-]+)=$/.exec(out);
      const evt = /@([\w-]+)=$/.exec(out);
      const prop = /\.([\w-]+)=$/.exec(out);
      if (bool) {
        out = out.slice(0, out.length - bool[0].length) + (val ? `${bool[1]}=""` : "");
      } else if (evt || prop) {
        out = out.slice(0, out.length - (evt ?? prop)![0].length);
      } else {
        const s = esc(String(val ?? ""));
        out += quoted ? s : `"${s}"`;
      }
    }
    return out;
  }
  if (typeof v === "object" && v !== null && "_$litDirective$" in v) {
    // class names are minified in Lit's production build: run the directive as a child-part directive and serialise what it renders
    const d = v as { _$litDirective$: new (info: { type: number }) => { render(...a: unknown[]): unknown }; values: unknown[] };
    try {
      return renderToString(new d._$litDirective$({ type: 2 }).render(...d.values));
    } catch {
      return "";
    }
  }
  if (typeof v === "object" && v !== null && Symbol.iterator in v) return [...(v as Iterable<unknown>)].map(renderToString).join("");
  return String(v);
}

/** Visible text of a serialised template: tags and symbol definitions dropped, whitespace collapsed. */
export function textOf(html: string): string {
  return html
    .replace(/<defs>[\s\S]*?<\/defs>/g, " ")
    .replace(/<style[\s\S]*?<\/style>/g, " ")
    .replace(/<[^>]*>/g, " ")
    .replace(/&quot;/g, '"')
    .replace(/&amp;/g, "&")
    .replace(/\s+/g, " ")
    .trim();
}
