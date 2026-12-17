// Fixtures for the reserve panel: the states a house with the guarded reserve script, the floor read-back and the plan sensors shows. The ids are
// restated here from the packages (not taken from the card), so a test that reads them proves the card names the packages' entities. The defaults are
// today's house: your reserve 5 %, the plan uses 5 %, the inverter's floor registers read 0 % (BELOW), no answer from the script yet.
import { PLAN_CONFIG, planConfig, planStates } from "./planFixtures.ts";
import type { States } from "./fixtures.ts";

export const OWNER_ID = "input_number.ecco_minimum_reserve_soc";
export const SCRIPT_ID = "script.ecco_reserve_set";
export const RESULT_ID = "input_text.ecco_reserve_set_result";
export const STATUS_ID = "sensor.ecco_reserve_floor_status";
export const FLAG_ID = "binary_sensor.ecco_reserve_floor_registers_below_reserve";
export const EFFECTIVE_ID = "sensor.ecco_plan_effective_reserve";
export const FIRST_RUN_ID = "input_boolean.ecco_defaults_initialized";

/**
 * The standing sentence of the reserve panel, word for word (owner decision of 14 Dec 2026: the software reserve must not be represented as a guaranteed
 * emergency reserve during ordinary household consumption or Home Assistant failure; an independent reserve is a v1.1 priority). Restated here, not read
 * from the card, so a test that compares against it pins the wording itself.
 */
export const STANDING =
  "Your reserve is a setting inside ECCO's plan. Ordinary use of the house can still take the battery below it, and it does nothing if Home Assistant is down. An independent reserve is planned for a later version.";

export interface ReserveOpts {
  /** Your reserve: a number, a raw state text, or null (the entity does not exist). */
  owner?: number | string | null;
  /** The helper's own range attributes; null leaves them out. */
  min?: number | null;
  max?: number | null;
  /** The reserve the plan uses: a number, a raw state text, or null (the sensor does not exist). */
  effective?: number | string | null;
  /** The read-back status text, or null (the sensor does not exist). */
  status?: string | null;
  floor?: number | null;
  /** The warning sensor: on, off, a raw state text, "derived" (on for BELOW and UNREADABLE), or null (it does not exist). */
  flag?: string | null;
  reason?: string;
  /** The script's last answer, or null (the text does not exist). */
  result?: string | null;
  /** Whether the guarded script exists. */
  script?: boolean;
  /** The first-run flag: a raw state text (default on), or null (the entity does not exist). */
  firstRun?: string | null;
}

export function reserveStates(o: ReserveOpts = {}): States {
  const s = planStates(false) as Record<string, { state: string; attributes?: Record<string, unknown> } | undefined>;
  const owner = o.owner === undefined ? 5 : o.owner;
  if (owner === null) delete s[OWNER_ID];
  else {
    const attributes: Record<string, unknown> = {};
    if (o.min !== null) attributes["min"] = o.min ?? 0;
    if (o.max !== null) attributes["max"] = o.max ?? 80;
    s[OWNER_ID] = { state: String(owner), attributes };
  }
  const effective = o.effective === undefined ? 5 : o.effective;
  if (effective === null) delete s[EFFECTIVE_ID];
  else s[EFFECTIVE_ID] = { state: String(effective) };
  const status = o.status === undefined ? "BELOW" : o.status;
  if (status === null) delete s[STATUS_ID];
  else {
    const attributes: Record<string, unknown> = { reason: o.reason ?? "the registers read a floor of 0 percent, below the effective reserve of 5 percent" };
    if (o.floor !== null) attributes["floor_percent"] = o.floor ?? 0;
    attributes["effective_reserve_percent"] = typeof effective === "number" ? effective : 5;
    s[STATUS_ID] = { state: status, attributes };
  }
  const flag = o.flag === undefined ? "derived" : o.flag;
  if (flag === null) delete s[FLAG_ID];
  else s[FLAG_ID] = { state: flag === "derived" ? (status === "BELOW" || status === "UNREADABLE" ? "on" : "off") : flag };
  const result = o.result === undefined ? "" : o.result;
  if (result === null) delete s[RESULT_ID];
  else s[RESULT_ID] = { state: result };
  const firstRun = o.firstRun === undefined ? "on" : o.firstRun;
  if (firstRun === null) delete s[FIRST_RUN_ID];
  else s[FIRST_RUN_ID] = { state: firstRun };
  if (o.script === false) delete s[SCRIPT_ID];
  else s[SCRIPT_ID] = { state: "off" };
  return s as States;
}

/** The card config with the reserve panel switched on (the plan's reserve entity is the helper the script writes). */
export function panelConfig(extra: Record<string, unknown> = {}, plan: Record<string, unknown> = {}) {
  return planConfig(extra, { reserve_panel: true, ...plan });
}

export { PLAN_CONFIG };

/** The script's own result texts, as its source writes them (home-assistant/packages/ecco_reserve_control.yaml), one per code. */
export const STAMP = "2026-11-29 14:05:00";
export const TEXT = {
  ok: (want: number, was: number) => `OK ${STAMP} - your reserve is now ${want} percent (it was ${was}). The plan reserve is now ${want} percent. Nothing was written to the inverter or the dongle.`,
  noChange: (v: number) => `OK ${STAMP} - NO CHANGE: your reserve already is ${v} percent; nothing was written`,
  NOT_A_NUMBER: `REFUSED NOT_A_NUMBER ${STAMP} - the value must be one number; nothing was written`,
  OUT_OF_RANGE: `REFUSED OUT_OF_RANGE ${STAMP} - the value must be from 0 to 80 percent; nothing was written`,
  NOT_WHOLE: `REFUSED NOT_WHOLE ${STAMP} - the value must be a whole percent; nothing was written`,
  HELPER_UNREADABLE: `REFUSED HELPER_UNREADABLE ${STAMP} - your reserve helper (or its range) cannot be read, so a change cannot be judged; nothing was written`,
  DEFAULTS_PENDING: `REFUSED DEFAULTS_PENDING ${STAMP} - the first-run defaults are still pending (ECCO Defaults Initialized is not on), so the first-run seed would put its starting value over your reserve at the next start; nothing was written`,
  RESERVE_UNREADABLE: `REFUSED RESERVE_UNREADABLE ${STAMP} - the plan reserve cannot be read, so a lowering cannot be judged; nothing was written`,
  CONFIRM_NEEDED: (was: number, want: number) => `REFUSED CONFIRM_NEEDED ${STAMP} - your reserve ${was} -> ${want} is a lowering; nothing was written; call again with confirm true to lower it`,
  WRITE_NOT_CONFIRMED: (want: number) => `FAILED WRITE_NOT_CONFIRMED ${STAMP} - the helper reads 5 after the write of ${want} percent; nothing was retried and nothing else was written`,
  writing: (want: number) => `WRITING ${STAMP} - writing ${want} percent; if this text stays, the run did not finish and your reserve may or may not have changed (it was 5)`,
};
