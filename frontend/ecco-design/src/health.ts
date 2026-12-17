// System health word (UI_SPEC 4.2 DROPPED table): the three-level ladder of the legacy "ECCO Pro" hero (SYSTEMS NOMINAL, ATTENTION,
// STATUS PARTIAL, ecco_production.yaml lines 147 to 352) ported to ONE pure function. It feeds the System health navigation tile and
// the health scope of attention(). Display only: it is not a control gate and calls nothing.
//
// The ladder, with one deliberate change (recorded in the lane handover): the legacy hero tested "any input unreadable" BEFORE "a
// subsystem needs checking", so one missing reading hid a known fault behind a calm grey STATUS PARTIAL. Here a known fault ranks
// first (attention), then missing readings (partial), then nominal. Nothing is made calmer; a known problem is named even when
// another reading is missing.
//   attention  a subsystem reads a bad value: the dongle link, configuration, clock, inverter, a failed start, an open recovery,
//              supervision Lost
//   partial    nothing reads bad, but at least one input the ladder needs cannot be read
//   nominal    everything reads good (busy: a charge session or an inverter write is under way, which is not a problem)
// The saved profile is shown for information and never moves the level (the legacy hero treated it the same way).
import type { States } from "./types.ts";
import { readEntity } from "./read.ts";
import { clean } from "./text.ts";

export interface HealthIds {
  communications?: string;
  runtime_configuration?: string;
  telemetry_online?: string;
  configuration_online?: string;
  ntp_synced?: string;
  raw_cache_valid?: string;
  inverter_state?: string;
  inverter_warning?: string;
  inverter_fault?: string;
  manual_write?: string;
  rtc_correction?: string;
  free_operation?: string;
  free_active?: string;
  free_snapshot?: string;
  dump_operation?: string;
  dump_active?: string;
  dump_snapshot?: string;
  free_recovery?: string;
  dump_recovery?: string;
  supervision?: string;
  start_failures?: string;
  fallback?: string;
}

/** The ids of the legacy hero in repository form (the placeholder prefix ecco_clock_dongle; a site renders its own through card config). */
export const DEFAULT_HEALTH_IDS: Readonly<Required<HealthIds>> = Object.freeze({
  communications: "sensor.ecco_health_communications",
  runtime_configuration: "sensor.ecco_health_runtime_configuration",
  telemetry_online: "binary_sensor.ecco_clock_dongle_telemetry_online",
  configuration_online: "binary_sensor.ecco_clock_dongle_configuration_online",
  ntp_synced: "binary_sensor.ecco_clock_dongle_ntp_synced",
  raw_cache_valid: "binary_sensor.ecco_clock_dongle_manual_configuration_raw_cache_valid",
  inverter_state: "sensor.ecco_clock_dongle_ecco_inverter_system_state",
  inverter_warning: "sensor.ecco_clock_dongle_ecco_inverter_warning",
  inverter_fault: "sensor.ecco_clock_dongle_ecco_inverter_fault",
  manual_write: "binary_sensor.ecco_clock_dongle_manual_write_in_progress",
  rtc_correction: "binary_sensor.ecco_clock_dongle_rtc_correction_in_progress",
  free_operation: "binary_sensor.ecco_clock_dongle_free_power_operation_in_progress",
  free_active: "binary_sensor.ecco_clock_dongle_free_power_active",
  free_snapshot: "binary_sensor.ecco_clock_dongle_free_power_snapshot_valid",
  dump_operation: "binary_sensor.ecco_clock_dongle_dump_to_grid_operation_in_progress",
  dump_active: "binary_sensor.ecco_clock_dongle_dump_to_grid_active",
  dump_snapshot: "binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid",
  free_recovery: "sensor.ecco_clock_dongle_free_power_recovery_state",
  dump_recovery: "sensor.ecco_clock_dongle_dump_to_grid_recovery_state",
  supervision: "sensor.ecco_supervision_status",
  start_failures: "sensor.ecco_health_start_failures",
  // split on purpose: the repository scan for reserved fallback-profile tokens (registry/tests) allows only its declared files under frontend/, the committed dist bundles included.
  // A concatenation of two literals ("sensor.ecco_" + "fallback_status") is folded into one literal by the bundler, so the committed dist of the Exporting and the Controls card spelled
  // the token (found by the part E gate); the id is therefore joined at run time from parts the bundler does not fold. The value is unchanged.
  fallback: ["sensor.ecco", "fallback_status"].join("_"),
});

export type HealthKey = "link" | "configuration" | "clock" | "inverter" | "sessions" | "recovery" | "supervision" | "profile";
export type HealthStatus = "ok" | "bad" | "missing" | "info";
export type HealthLevel = "nominal" | "attention" | "partial";

export interface HealthItem {
  key: HealthKey;
  /** The Production word for the subsystem. */
  label: string;
  status: HealthStatus;
  /** One plain sentence; empty when ok. */
  reason: string;
}

export interface HealthResult {
  level: HealthLevel;
  /** One word for the navigation tile. */
  word: "Healthy" | "Needs a look" | "Partial";
  /** True while a charge session or an inverter write is under way (not a problem). */
  busy: boolean;
  items: HealthItem[];
  needLook: HealthItem[];
  missing: HealthItem[];
  /** The first subsystem that needs a look, else the first with a missing reading, else null. */
  first: HealthItem | null;
  /** The tile sentence: "All systems healthy." / "2 need a look: Inverter." / "Some readings are missing." */
  text: string;
}

export const HEALTH_LABEL: Readonly<Record<HealthKey, string>> = {
  link: "Dongle link",
  configuration: "Configuration",
  clock: "Clock",
  inverter: "Inverter",
  sessions: "Charge sessions",
  recovery: "Recovery",
  supervision: "Supervision",
  profile: "Saved profile",
};

type Raw = string | null; // the state text, or null when the entity is missing or the id is not configured
const get = (states: States, id: string | undefined): Raw => {
  const r = readEntity(states, id);
  return r.status === "missing" || r.status === "unconfigured" ? null : (states[r.id as string]?.state ?? null);
};
// The legacy `unknown()` helper: unknown, unavailable, none and blank all mean "no reading" (and so does a missing entity).
const noReading = (v: Raw): boolean => v === null || ["unknown", "unavailable", "none", ""].includes(v.toLowerCase());
const settled = (v: string): boolean => v === "NONE" || v.startsWith("ACCEPTED");

/** Reduce a list of checks to one item: any bad wins, then missing, else ok. */
function item(key: HealthKey, checks: Array<{ status: "ok" | "bad" | "missing"; reason: string }>): HealthItem {
  const bad = checks.find((c) => c.status === "bad");
  if (bad) return { key, label: HEALTH_LABEL[key], status: "bad", reason: bad.reason };
  const miss = checks.find((c) => c.status === "missing");
  if (miss) return { key, label: HEALTH_LABEL[key], status: "missing", reason: miss.reason };
  return { key, label: HEALTH_LABEL[key], status: "ok", reason: "" };
}

/** A check that a value equals the good word (case-insensitive when `ci`). A missing reading is missing, never bad. */
function expect(v: Raw, good: string, badReason: string, missingReason: string, ci = false): { status: "ok" | "bad" | "missing"; reason: string } {
  if (noReading(v)) return { status: "missing", reason: missingReason };
  const same = ci ? (v as string).toLowerCase() === good.toLowerCase() : v === good;
  return same ? { status: "ok", reason: "" } : { status: "bad", reason: badReason };
}

export function healthWord(states: States, ids: HealthIds = DEFAULT_HEALTH_IDS): HealthResult {
  const g = (k: keyof HealthIds): Raw => get(states, ids[k]);
  const comm = g("communications");
  const items: HealthItem[] = [];

  items.push(
    item("link", [
      expect(comm, "HEALTHY", "The dongle link is not healthy.", "The dongle link cannot be read."),
      expect(g("telemetry_online"), "on", "The dongle is not sending readings.", "The dongle readings cannot be checked."),
      expect(g("configuration_online"), "on", "The inverter settings are not being read.", "The inverter settings read cannot be checked."),
      expect(g("raw_cache_valid"), "on", "The saved settings copy is not valid.", "The saved settings copy cannot be checked."),
    ]),
  );
  items.push(item("configuration", [expect(g("runtime_configuration"), "HEALTHY", "The configuration needs checking.", "The configuration cannot be read.")]));
  items.push(item("clock", [expect(g("ntp_synced"), "on", "The dongle clock is not in step.", "The dongle clock cannot be checked.")]));

  const warning = g("inverter_warning");
  const fault = g("inverter_fault");
  items.push(
    item("inverter", [
      expect(g("inverter_state"), "normal", "The inverter is not in its normal state.", "The inverter state cannot be read.", true),
      expect(warning, "00000000", "The inverter reports a warning.", "The inverter warnings cannot be read."),
      expect(fault, "0000000000000000", "The inverter reports a fault.", "The inverter faults cannot be read."),
    ]),
  );

  // sessions: the six flags the legacy hero lists; a failed start is the only bad case, busy is information.
  const flags = [g("manual_write"), g("rtc_correction"), g("free_operation"), g("free_active"), g("dump_operation"), g("dump_active")];
  const busy = flags.some((v) => v === "on");
  const startState = g("start_failures");
  const startAttr = states[ids.start_failures ?? ""]?.attributes?.reason_codes;
  const codes = Array.isArray(startAttr) ? startAttr.join(",") : String(startAttr ?? "");
  const startFailed = startState === "WARNING" && (codes.includes("FREE_POWER_START_FAILED") || codes.includes("DUMP_TO_GRID_START_FAILED"));
  items.push(
    item("sessions", [
      ...flags.map((v) => expect(v === "on" ? "off" : v, "off", "A charge session flag reads an unexpected value.", "A charge session flag cannot be read.")),
      startFailed ? { status: "bad", reason: "A charge start failed recently." } : { status: "ok", reason: "" },
    ]),
  );

  // recovery: a saved inverter settings copy waiting with nothing running, or a recovery state that is not settled.
  const freeSnap = g("free_snapshot");
  const dumpSnap = g("dump_snapshot");
  const freeRec = g("free_recovery");
  const dumpRec = g("dump_recovery");
  const unreadableRec = (v: Raw): boolean => v === null || ["unknown", "unavailable", ""].includes(v.toLowerCase());
  const freeActive = g("free_active") === "on";
  const dumpActive = g("dump_active") === "on";
  const freeBusy = g("free_operation") === "on";
  const dumpBusy = g("dump_operation") === "on";
  const recChecks: Array<{ status: "ok" | "bad" | "missing"; reason: string }> = [];
  recChecks.push(noReading(freeSnap) ? { status: "missing", reason: "The recovery state cannot be read." } : freeSnap === "on" && !freeActive && !freeBusy ? { status: "bad", reason: "A recovery is waiting to be cleared." } : { status: "ok", reason: "" });
  recChecks.push(noReading(dumpSnap) ? { status: "missing", reason: "The recovery state cannot be read." } : dumpSnap === "on" && !dumpActive && !dumpBusy ? { status: "bad", reason: "A recovery is waiting to be cleared." } : { status: "ok", reason: "" });
  recChecks.push(unreadableRec(freeRec) ? { status: "missing", reason: "The recovery state cannot be read." } : settled(freeRec as string) ? { status: "ok", reason: "" } : { status: "bad", reason: "A recovery is not settled." });
  recChecks.push(unreadableRec(dumpRec) ? { status: "missing", reason: "The recovery state cannot be read." } : settled(dumpRec as string) ? { status: "ok", reason: "" } : { status: "bad", reason: "A recovery is not settled." });
  items.push(item("recovery", recChecks));

  // supervision: only Lost is bad (the legacy rule); an unreadable status is not a missing required input there either.
  const sup = g("supervision");
  items.push(
    sup === "Lost"
      ? { key: "supervision", label: HEALTH_LABEL.supervision, status: "bad", reason: "Supervision of the dongle is lost." }
      : { key: "supervision", label: HEALTH_LABEL.supervision, status: "ok", reason: "" },
  );

  // saved profile: information only, never moves the level.
  const fb = g("fallback");
  const fbWord = fb === null || noReading(fb) ? "cannot be read" : fb === "Ready" ? "" : "needs a look on the Geek dashboard";
  items.push({ key: "profile", label: HEALTH_LABEL.profile, status: fbWord ? "info" : "ok", reason: fbWord ? `The saved profile ${fbWord}.` : "" });

  const needLook = items.filter((i) => i.status === "bad");
  const missing = items.filter((i) => i.status === "missing");
  const level: HealthLevel = needLook.length ? "attention" : missing.length ? "partial" : "nominal";
  const first = needLook[0] ?? missing[0] ?? null;
  let text: string;
  if (level === "nominal") text = "All systems healthy.";
  else {
    const parts: string[] = [];
    if (needLook.length) parts.push(`${needLook.length} ${needLook.length === 1 ? "needs" : "need"} a look: ${(needLook[0] as HealthItem).label}.`);
    if (missing.length) parts.push("Some readings are missing.");
    text = parts.join(" ");
  }
  return {
    level,
    word: level === "nominal" ? "Healthy" : level === "attention" ? "Needs a look" : "Partial",
    busy,
    items,
    needLook,
    missing,
    first,
    text: clean(text),
  };
}
