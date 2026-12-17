// The CLOSED list of service calls the Controls card can make, and nothing else (UI_SPEC 3.0 item 5, 3.5). These controls can write, so this list is
// stricter than the Energy Actions card's own `isPlanServiceCall`, which also accepts the four Gentle settings writes and the guarded Dump to Grid start:
//
//   * the override START script, for Hold battery and Prepare for power cut ONLY (Skip tonight is started from the Gentle card, never here), with
//     exactly one length (a whole number of minutes within the kind's hard ceiling, or the "until" choice for Hold battery) and an optional revision;
//   * the override CANCEL script, for any of the three kinds, with an optional revision;
//   * the guarded RESERVE script, with a whole percent from 0 to 80 and a boolean confirmation (the Energy Actions card's own `isReserveServiceCall`).
//
// Nothing else: no Gentle write, no button, no switch, no number, no inverter, dongle or time-of-use entity.
import { isReserveServiceCall } from "../../ecco-energy-actions-card/src/plan/reserveActions.ts";
import { PLAN_CONTROL_IDS } from "../../ecco-energy-actions-card/src/plan/planActions.ts";

/** The hard ceilings the guarded start script applies, in minutes (the same numbers as the script). */
export const CEILING_MIN = { hold_battery: 4320, prepare_power_cut: 10080 } as const;

const onlyKeys = (o: object, keys: readonly string[]): boolean => Object.keys(o).every((k) => keys.includes(k));
const wholeRevision = (v: unknown): boolean => typeof v === "number" && Number.isInteger(v) && v >= 0 && v <= 1_000_000_000;

function isStart(c: { domain?: unknown; service?: unknown; data?: unknown }): boolean {
  if (c.domain !== "script" || c.service !== "turn_on" || typeof c.data !== "object" || c.data === null || Array.isArray(c.data)) return false;
  const d = c.data as { entity_id?: unknown; variables?: unknown };
  if (!onlyKeys(c.data, ["entity_id", "variables"]) || d.entity_id !== PLAN_CONTROL_IDS.start_script) return false;
  if (typeof d.variables !== "object" || d.variables === null || Array.isArray(d.variables)) return false;
  const v = d.variables as Record<string, unknown>;
  if (!onlyKeys(v, ["kind", "expiry_min", "until_local", "expected_revision"])) return false;
  if (v["kind"] !== "hold_battery" && v["kind"] !== "prepare_power_cut") return false;
  if ("expected_revision" in v && !wholeRevision(v["expected_revision"])) return false;
  const hasLength = "expiry_min" in v;
  const hasUntil = "until_local" in v;
  if (hasLength === hasUntil) return false; // exactly one of them
  if (hasUntil) return v["until_local"] === true && v["kind"] === "hold_battery";
  const m = v["expiry_min"];
  return typeof m === "number" && Number.isInteger(m) && m >= 1 && m <= CEILING_MIN[v["kind"] as "hold_battery" | "prepare_power_cut"];
}

function isCancel(c: { domain?: unknown; service?: unknown; data?: unknown }): boolean {
  if (c.domain !== "script" || c.service !== "turn_on" || typeof c.data !== "object" || c.data === null || Array.isArray(c.data)) return false;
  const d = c.data as { entity_id?: unknown; variables?: unknown };
  if (!onlyKeys(c.data, ["entity_id", "variables"]) || d.entity_id !== PLAN_CONTROL_IDS.cancel_script) return false;
  if (typeof d.variables !== "object" || d.variables === null || Array.isArray(d.variables)) return false;
  const v = d.variables as Record<string, unknown>;
  if (!onlyKeys(v, ["kind", "expected_revision"])) return false;
  if (v["kind"] !== "hold_battery" && v["kind"] !== "skip_tonight" && v["kind"] !== "prepare_power_cut") return false;
  return !("expected_revision" in v) || wholeRevision(v["expected_revision"]);
}

/** The allow-list: exactly one of the three calls above, whoever built it. */
export function isAllowedCall(call: unknown): boolean {
  if (typeof call !== "object" || call === null || Array.isArray(call)) return false;
  const c = call as { domain?: unknown; service?: unknown; data?: unknown };
  if (!onlyKeys(c, ["domain", "service", "data"])) return false;
  return isStart(c) || isCancel(c) || isReserveServiceCall(call);
}
