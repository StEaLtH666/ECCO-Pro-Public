// Reserve panel actions: the ONE service call the reserve panel can make, and nothing else. This is the only file of the card that names the
// guarded reserve script; it is on the caller allow-list of home-assistant/tests/test_ecco_reserve_control.py (section [7]) with the text that
// says how the confirmation is obtained from a person (a second, separate Confirm press after the lowering text is shown).
//
//   * The call is `script.turn_on` on that one script with exactly two variables: `value` (a whole percent from 0 to 80) and `confirm` (a boolean).
//   * The script, not this card, decides: it checks the value against the helper's own range, asks for a confirmation when the value is below
//     the reserve now, writes only the owner's reserve helper, reads it back and leaves a result text. It writes no inverter, dongle or TOU entity.
//   * `isReserveServiceCall` is the allow-list: the card drops any call that is not exactly this one, whoever built it. It is a SEPARATE list from
//     the plan allow-list (planActions.ts), which stays the closed list of three and refuses this call.
// Pure: no DOM, no Lit, no Home Assistant object, no clock, no storage. It builds data; the card is what sends it.

// What the card and the script share, as strict JSON (a Python test reads this block and checks the package defines exactly these).
// BEGIN RESERVE_PANEL_CONTRACT_JSON
export const RESERVE_PANEL_CONTRACT = {
  "script": "script.ecco_reserve_set",
  "result_text": "input_text.ecco_reserve_set_result",
  "fields": ["value", "confirm"],
  "refusal_codes": ["NOT_A_NUMBER", "OUT_OF_RANGE", "NOT_WHOLE", "HELPER_UNREADABLE", "DEFAULTS_PENDING", "RESERVE_UNREADABLE", "CONFIRM_NEEDED"],
  "failure_codes": ["WRITE_NOT_CONFIRMED"],
  "result_prefixes": ["OK", "REFUSED", "FAILED", "WRITING"],
  "min": 0,
  "max": 80
} as const;
// END RESERVE_PANEL_CONTRACT_JSON

/** The guarded reserve script. The one place its id is written in the card's sources. */
export const RESERVE_SCRIPT_ID: string = RESERVE_PANEL_CONTRACT.script;
export const RESERVE_MIN = RESERVE_PANEL_CONTRACT.min;
export const RESERVE_MAX = RESERVE_PANEL_CONTRACT.max;

/** One service call, as data. Its domain and service are fixed: the reserve panel can only run its one script. */
export interface ReserveServiceCall {
  readonly domain: "script";
  readonly service: "turn_on";
  readonly data: { readonly entity_id: string; readonly variables: { readonly value: number; readonly confirm: boolean } };
}

/** A whole percent inside the script's own range (0 to 80), or not. */
export function isReserveValue(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v) && Number.isInteger(v) && v >= RESERVE_MIN && v <= RESERVE_MAX;
}

/**
 * The call that asks the script to set the owner's reserve to `value`. `confirmed` is whether a person pressed the separate Confirm after being
 * shown the lowering text; it is passed on as it is and never made up here. A value the script would refuse for its form (not a whole percent from
 * 0 to 80) builds no call at all: the script is still the judge of everything else (the helper's own range, a lowering, an unreadable reserve).
 */
export function reserveSetCall(value: unknown, confirmed: boolean): ReserveServiceCall | null {
  if (!isReserveValue(value) || typeof confirmed !== "boolean") return null;
  return { domain: "script", service: "turn_on", data: { entity_id: RESERVE_SCRIPT_ID, variables: { value, confirm: confirmed } } };
}

/**
 * The allow-list. True only for `script.turn_on` on the reserve script, with no data other than `entity_id` and `variables`, and no variable other
 * than `value` (a whole percent from 0 to 80) and `confirm` (a boolean).
 */
export function isReserveServiceCall(call: unknown): boolean {
  if (typeof call !== "object" || call === null) return false;
  const c = call as { domain?: unknown; service?: unknown; data?: unknown };
  if (c.domain !== "script" || c.service !== "turn_on") return false;
  if (typeof c.data !== "object" || c.data === null || Array.isArray(c.data)) return false;
  const d = c.data as { entity_id?: unknown; variables?: unknown };
  if (Object.keys(c.data).some((k) => k !== "entity_id" && k !== "variables")) return false;
  if (d.entity_id !== RESERVE_SCRIPT_ID) return false;
  if (typeof d.variables !== "object" || d.variables === null || Array.isArray(d.variables)) return false;
  const v = d.variables as { value?: unknown; confirm?: unknown };
  const keys = Object.keys(d.variables);
  if (keys.length !== 2 || !keys.includes("value") || !keys.includes("confirm")) return false;
  return isReserveValue(v.value) && typeof v.confirm === "boolean";
}
