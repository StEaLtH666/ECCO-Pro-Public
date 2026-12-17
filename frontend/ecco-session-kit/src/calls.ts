// The CLOSED list of service calls a master card can make, and nothing else (UI_SPEC 3.0 item 5, 3.3.5, 3.4.2). Pure: it builds data; the
// card sends it, and only after `isSessionCall` agrees. These cards can write, so the list is the strictest of the build: every call is
// checked against the entity ids the card was configured with, the domain of each id, the exact data keys and a hard range for every number.
//
//   switch.turn_on / turn_off      the write_enable arm of Free Power or Dump to Grid        (never the Gentle or recovery arm)
//   button.press                   Free Power start, and End and restore of either feature   (Dump start only through the guarded script)
//   script.turn_on                 the guarded Dump to Grid start, the two schedule cancels
//   number.set_value               the staged power, duration and stop level of the two features
//   input_boolean.turn_on          the schedule arm of either feature (never turn_off: a cancel is the script)
//   input_datetime.set_datetime    the scheduled start
//   input_number.set_value         the scheduled power, duration and stop level
//
// The recovery controls of the legacy card (Arm Recovery, Force Restore Original, Accept Current State) are NOT here: no call to them can
// be built and `isSessionCall` refuses one. Production shows no recovery control.
import { guardedDumpStartCall } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { scheduleArmServiceCall, scheduleCancelServiceCall, scheduleSetNumberServiceCall, scheduleSetStartServiceCall } from "../../ecco-energy-actions-card/src/schedule.ts";
import type { SessionCall, SessionConfig, SessionKind } from "./types.ts";

export const MAX_POWER_W = 30_000;
export const MAX_DURATION_MIN = 1440;
export const STOP_SOC_MIN = 10;
export const STOP_SOC_MAX = 90;

const call = (domain: string, service: string, data: Record<string, unknown>): SessionCall => ({ domain, service, data });

/** The arm switch: on when it is not armed now, off when it is (the card's `_toggleArm`). */
export function armCall(entityId: string, currentlyArmed: boolean): SessionCall {
  return call("switch", currentlyArmed ? "turn_off" : "turn_on", { entity_id: entityId });
}

export function pressCall(entityId: string): SessionCall {
  return call("button", "press", { entity_id: entityId });
}

export function setNumberCall(entityId: string, value: number): SessionCall {
  return call("number", "set_value", { entity_id: entityId, value });
}

/**
 * Start now. Free Power: the start button. Dump to Grid: ONLY the guarded script (it refuses during an override or below the reserve, then
 * presses the start button itself); with no valid script id there is no start at all (fail closed, stricter than the legacy card, which
 * pressed the raw button when none was set).
 */
export function startCall(kind: SessionKind, session: SessionConfig): SessionCall | null {
  if (kind === "free_power") return session.free_power ? pressCall(session.free_power.start) : null;
  const guarded = session.dump_to_grid?.guarded_start;
  return typeof guarded === "string" && guarded !== "" ? guardedDumpStartCall(guarded) : null;
}

/** End and restore settings: one button per running session. */
export function endCall(kind: SessionKind, session: SessionConfig): SessionCall | null {
  const id = kind === "free_power" ? session.free_power?.end_restore : session.dump_to_grid?.end_restore;
  return id ? pressCall(id) : null;
}

export const scheduleArm = (entityId: string): SessionCall => scheduleArmServiceCall(entityId);
export const scheduleCancel = (entityId: string): SessionCall => scheduleCancelServiceCall(entityId);
export const scheduleSetStart = (entityId: string, localTimestamp: string): SessionCall => scheduleSetStartServiceCall(entityId, localTimestamp);
export const scheduleSetNumber = (entityId: string, value: number): SessionCall => scheduleSetNumberServiceCall(entityId, value);

// ---- the allow-list ----------------------------------------------------------------------------------------------------------------------

type Role = "power" | "duration" | "stop_soc";

function inRole(role: Role, v: unknown): boolean {
  if (typeof v !== "number" || !Number.isFinite(v) || !Number.isInteger(v)) return false;
  if (role === "power") return v >= 0 && v <= MAX_POWER_W;
  if (role === "duration") return v >= 1 && v <= MAX_DURATION_MIN;
  return v >= STOP_SOC_MIN && v <= STOP_SOC_MAX;
}

const onlyKeys = (o: object, keys: readonly string[]): boolean => {
  const have = Object.keys(o);
  return have.length === keys.length && keys.every((k) => have.includes(k));
};

const idIs = (id: unknown, expected: string | undefined, domain: string): boolean =>
  typeof id === "string" && typeof expected === "string" && expected !== "" && id === expected && id.startsWith(domain + ".");

const DATETIME_RE = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/;

/**
 * The allow-list. True only for one of the calls above, built against the entity ids of `cfg`. A call with another domain, service, entity,
 * extra key, wrong type or out-of-range number is dropped, whoever built it. Every `entity_id` must also carry the domain its service needs.
 */
export function isSessionCall(raw: unknown, cfg: SessionConfig): boolean {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return false;
  const c = raw as { domain?: unknown; service?: unknown; data?: unknown };
  if (!onlyKeys(c, ["domain", "service", "data"])) return false;
  if (typeof c.data !== "object" || c.data === null || Array.isArray(c.data)) return false;
  const d = c.data as Record<string, unknown>;
  const fp = cfg.free_power;
  const dump = cfg.dump_to_grid;
  const fpSchedule = cfg.schedule;
  const dumpSchedule = dump?.schedule;
  const key = `${String(c.domain)}.${String(c.service)}`;

  switch (key) {
    case "switch.turn_on":
    case "switch.turn_off":
      return onlyKeys(d, ["entity_id"]) && (idIs(d["entity_id"], fp?.write_enable, "switch") || idIs(d["entity_id"], dump?.write_enable, "switch"));
    case "button.press": {
      if (!onlyKeys(d, ["entity_id"])) return false;
      const id = d["entity_id"];
      return idIs(id, fp?.start, "button") || idIs(id, fp?.end_restore, "button") || idIs(id, dump?.end_restore, "button");
    }
    case "script.turn_on": {
      if (!onlyKeys(d, ["entity_id"])) return false;
      const id = d["entity_id"];
      const guarded = dump?.guarded_start;
      const guardedOk = typeof guarded === "string" && /^script\.[a-z0-9_]+$/.test(guarded);
      return (guardedOk && idIs(id, guarded, "script")) || idIs(id, fpSchedule?.cancel, "script") || idIs(id, dumpSchedule?.cancel, "script");
    }
    case "number.set_value": {
      if (!onlyKeys(d, ["entity_id", "value"])) return false;
      const id = d["entity_id"];
      const v = d["value"];
      return (
        (idIs(id, fp?.max_charge_power, "number") && inRole("power", v)) ||
        (idIs(id, fp?.duration, "number") && inRole("duration", v)) ||
        (idIs(id, dump?.export_power, "number") && inRole("power", v)) ||
        (idIs(id, dump?.stop_soc, "number") && inRole("stop_soc", v)) ||
        (idIs(id, dump?.duration, "number") && inRole("duration", v))
      );
    }
    case "input_boolean.turn_on":
      return onlyKeys(d, ["entity_id"]) && (idIs(d["entity_id"], fpSchedule?.armed, "input_boolean") || idIs(d["entity_id"], dumpSchedule?.armed, "input_boolean"));
    case "input_datetime.set_datetime": {
      if (!onlyKeys(d, ["entity_id", "datetime"])) return false;
      const stamp = d["datetime"];
      return typeof stamp === "string" && DATETIME_RE.test(stamp) && (idIs(d["entity_id"], fpSchedule?.start, "input_datetime") || idIs(d["entity_id"], dumpSchedule?.start, "input_datetime"));
    }
    case "input_number.set_value": {
      if (!onlyKeys(d, ["entity_id", "value"])) return false;
      const id = d["entity_id"];
      const v = d["value"];
      return (
        (idIs(id, fpSchedule?.power, "input_number") && inRole("power", v)) ||
        (idIs(id, fpSchedule?.duration, "input_number") && inRole("duration", v)) ||
        (idIs(id, dumpSchedule?.power, "input_number") && inRole("power", v)) ||
        (idIs(id, dumpSchedule?.stop_soc, "input_number") && inRole("stop_soc", v)) ||
        (idIs(id, dumpSchedule?.duration, "input_number") && inRole("duration", v))
      );
    }
    default:
      return false;
  }
}
