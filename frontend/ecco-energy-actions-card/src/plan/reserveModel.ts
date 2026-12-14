// The reserve panel's view model: what the panel shows (your reserve, the reserve ECCO's plan uses, what the inverter's floor registers read) and
// whether the edit control is offered, with every wording in one place. Pure data in, data out: no DOM, no Lit, no clock (the caller passes the
// moment), no storage and no service call except that it builds the one call of reserveActions.ts, which the card sends after its own allow-list check.
//
// Honesty rules (each has a test):
//   * A register is not behaviour. The read-back says what the inverter's floor registers READ and how that compares with the reserve. No text here
//     says that anything is held, enforced, guaranteed or protected by the inverter: the panel never claims what only a proof could show.
//   * Fail closed. The edit control is offered only when the guarded script, the owner's reserve helper (and its range), the script's result text and
//     the floor read-back (both sensors, agreeing) can all be read. Otherwise it is disabled and says why. An unreadable value is never replaced by a guess.
//   * The card pre-checks only what the script checks first (a whole percent in range, the lowering question); the script is the judge, and its own
//     answer is shown verbatim next to anything the card says about it.
//   * A lowering (below your reserve now, or below the reserve the plan uses now) needs a second, separate Confirm press before the call is built
//     with confirm set. The first press builds no call.
import { readCurrentReserve, stateText } from "./adapter.ts";
import type { StatesLike } from "./adapter.ts";
import { readPlanReserve } from "./controlsModel.ts";
import type { PlanReserveReading } from "./controlsModel.ts";
import { RESERVE_MAX, RESERVE_MIN, RESERVE_PANEL_CONTRACT, reserveSetCall } from "./reserveActions.ts";
import type { ReserveServiceCall } from "./reserveActions.ts";

// The entities the panel READS beyond the reserve ECCO's plan uses (BACKEND_SENSOR_IDS in controlsModel.ts) and the script's result text (in
// reserveActions.ts). The block between the markers is strict JSON (a Python test reads it and checks the packages define exactly these).
// BEGIN RESERVE_PANEL_IDS_JSON
export const RESERVE_PANEL_IDS = {
  "owner_reserve": "input_number.ecco_minimum_reserve_soc",
  "first_run_flag": "input_boolean.ecco_defaults_initialized",
  "floor_status": "sensor.ecco_reserve_floor_status",
  "floor_below": "binary_sensor.ecco_reserve_floor_registers_below_reserve"
} as const;
// END RESERVE_PANEL_IDS_JSON

export const RESERVE_RESULT_ID: string = RESERVE_PANEL_CONTRACT.result_text;
/** After this long without a new answer the card stops saying "waiting" and says it has no answer. */
export const ANSWER_WAIT_MS = 30_000;

// ---- the read-back ---------------------------------------------------------------------------------------------------------------------

export type FloorStatus = "MATCH" | "BELOW" | "ABOVE" | "PENDING" | "UNREADABLE";
export const FLOOR_STATUSES: readonly FloorStatus[] = ["MATCH", "BELOW", "ABOVE", "PENDING", "UNREADABLE"];

export interface ReadbackVM {
  /** The status sensor reads one of its five states, the warning sensor reads on or off, and the two agree. */
  available: boolean;
  status: FloorStatus | "UNAVAILABLE";
  /** The floor the registers read and the reserve the plan uses, as the status sensor states them (null when it does not). */
  floorPct: number | null;
  planPct: number | null;
  /** One or two sentences in words; never says held or enforced. */
  headline: string;
  /** The status sensor's own reason, verbatim (null when it states none). */
  reason: string | null;
  flagState: "on" | "off" | "unavailable";
  flagText: string;
  /** Why the read-back is not available, or null. */
  problem: string | null;
}

const NOT_BEHAVIOUR = "A register reading is not proof of how the battery behaves.";

function wholePct(v: unknown): number | null {
  return typeof v === "number" && Number.isFinite(v) && Number.isInteger(v) && v >= 0 && v <= 100 ? v : null;
}

function plainText(v: unknown, max: number): string | null {
  if (typeof v !== "string") return null;
  const t = v.replace(/\s+/g, " ").trim();
  return t === "" ? null : t.slice(0, max);
}

export function readFloorReadback(states: StatesLike): ReadbackVM {
  const sId = RESERVE_PANEL_IDS.floor_status;
  const fId = RESERVE_PANEL_IDS.floor_below;
  const gone = (problem: string): ReadbackVM => ({
    available: false, status: "UNAVAILABLE", floorPct: null, planPct: null, headline: problem, reason: null, flagState: "unavailable",
    flagText: "The warning sensor was not read.", problem,
  });
  if (states[sId] === undefined) return gone("The floor read-back was not found, so nothing can be said about the inverter's floor registers.");
  const raw = stateText(states, sId);
  if (raw === null) return gone("The floor read-back cannot be read (it is unavailable or unknown), so nothing can be said about the inverter's floor registers.");
  if (!(FLOOR_STATUSES as readonly string[]).includes(raw)) return gone("The floor read-back reads a state this card does not know (" + raw.slice(0, 24) + "), so it is not used.");
  const status = raw as FloorStatus;
  const attrs = states[sId]?.attributes ?? {};
  const floorPct = wholePct(attrs["floor_percent"]);
  const planPct = wholePct(attrs["effective_reserve_percent"]);
  const reason = plainText(attrs["reason"], 200);
  let headline: string;
  if (status === "MATCH") {
    headline = (floorPct !== null && planPct !== null ? "The inverter's floor registers read " + floorPct + " %, the same as the reserve ECCO's plan uses (" + planPct + " %). " : "The inverter's floor registers read the same as the reserve ECCO's plan uses. ") + NOT_BEHAVIOUR;
  } else if (status === "BELOW") {
    headline = (floorPct !== null && planPct !== null ? "The inverter's floor registers read " + floorPct + " %, below the reserve ECCO's plan uses (" + planPct + " %). " : "The inverter's floor registers read below the reserve ECCO's plan uses. ") +
      "For now your reserve is a setting inside ECCO: it shapes ECCO's own plan and export starts, and the inverter has not been set to it.";
  } else if (status === "ABOVE") {
    headline = (floorPct !== null && planPct !== null ? "The inverter's floor registers read " + floorPct + " %, above the reserve ECCO's plan uses (" + planPct + " %). " : "The inverter's floor registers read above the reserve ECCO's plan uses. ") + NOT_BEHAVIOUR;
  } else if (status === "PENDING") {
    headline = "Waiting: the registers cannot be compared with the reserve right now (a lease, a restore, another write, an edit or a fresh configuration read is pending). Nothing is wrong.";
  } else {
    headline = "The inverter's floor registers cannot be read, so nothing can be said about them.";
  }
  const flagRaw = states[fId] === undefined ? null : stateText(states, fId);
  if (flagRaw !== "on" && flagRaw !== "off") {
    return {
      available: false, status, floorPct, planPct, headline, reason, flagState: "unavailable", flagText: "The warning sensor cannot be read.",
      problem: states[fId] === undefined ? "The floor read-back warning sensor was not found." : "The floor read-back warning sensor cannot be read.",
    };
  }
  const flagState: "on" | "off" = flagRaw;
  const expectOn = status === "BELOW" || status === "UNREADABLE";
  const flagText = flagState === "on"
    ? "Warning on: the registers read below the reserve, or cannot be read."
    : "Warning off. That is only what the registers say; it does not tell what the battery will do.";
  if ((flagState === "on") !== expectOn) {
    return { available: false, status, floorPct, planPct, headline, reason, flagState, flagText, problem: "The two floor read-back sensors disagree (" + status + ", warning " + flagState + ")." };
  }
  return { available: true, status, floorPct, planPct, headline, reason, flagState, flagText, problem: null };
}

// ---- the script's answer -----------------------------------------------------------------------------------------------------------------

export type ResultKind = "none" | "ok" | "refused" | "failed" | "writing" | "unknown" | "unavailable";

export interface ResultVM {
  kind: ResultKind;
  /** The refusal or failure code of the closed list, or null. */
  code: string | null;
  /** The script's own text, verbatim (null when there is none). */
  text: string | null;
  /** The card's one-sentence reading of it. The script's text is always shown next to this, never instead. */
  lead: string;
  noChange: boolean;
}

const REFUSAL_LEADS: Record<string, string> = {
  NOT_A_NUMBER: "Refused: the value was not one number. Nothing was written.",
  OUT_OF_RANGE: "Refused: the value is outside the allowed range. Nothing was written.",
  NOT_WHOLE: "Refused: the value must be a whole percent. Nothing was written.",
  HELPER_UNREADABLE: "Refused: your reserve (or its range) cannot be read, so a change cannot be judged. Nothing was written.",
  DEFAULTS_PENDING: "Refused: the first-run defaults are still pending, so a value written now would not last (the first-run seed would put its starting value over it at the next start). Nothing was written.",
  RESERVE_UNREADABLE: "Refused: the reserve ECCO's plan uses cannot be read, so a lowering cannot be judged. Nothing was written.",
  CONFIRM_NEEDED: "Not changed: Home Assistant asks you to confirm this change first. Nothing was written.",
};
const FAILURE_LEADS: Record<string, string> = {
  WRITE_NOT_CONFIRMED: "Not confirmed: your reserve did not read back as requested after the write. Check it above. Nothing was retried.",
};
const OK_LEAD = "Home Assistant reports the request went through.";
const NO_CHANGE_LEAD = "Home Assistant reports that your reserve already was that value. Nothing was written.";
const WRITING_LEAD = "Not finished: Home Assistant has not written its final answer. If this stays, the run did not finish and your reserve may or may not have changed.";
const NONE_LEAD = "No answer yet.";
const UNKNOWN_LEAD = "An answer this card does not know. It is shown as it is.";

export function readResult(states: StatesLike): ResultVM {
  const id = RESERVE_RESULT_ID;
  if (states[id] === undefined) return { kind: "unavailable", code: null, text: null, lead: "The script's result text was not found, so its answers cannot be shown.", noChange: false };
  const raw = states[id]?.state;
  if (typeof raw !== "string" || raw === "unavailable") return { kind: "unavailable", code: null, text: null, lead: "The script's result text cannot be read, so its answers cannot be shown.", noChange: false };
  const text = plainText(raw === "unknown" ? "" : raw, 255);
  if (text === null) return { kind: "none", code: null, text: null, lead: NONE_LEAD, noChange: false };
  const prefixes = RESERVE_PANEL_CONTRACT.result_prefixes as readonly string[];
  const word = /^[A-Z]+/.exec(text)?.[0] ?? "";
  if (!prefixes.includes(word)) return { kind: "unknown", code: null, text, lead: UNKNOWN_LEAD, noChange: false };
  if (word === "OK") {
    const noChange = /NO CHANGE/.test(text);
    return { kind: "ok", code: null, text, lead: noChange ? NO_CHANGE_LEAD : OK_LEAD, noChange };
  }
  if (word === "WRITING") return { kind: "writing", code: null, text, lead: WRITING_LEAD, noChange: false };
  const code = /^[A-Z]+ ([A-Z_]+)\b/.exec(text)?.[1] ?? "";
  if (word === "REFUSED") {
    const known = (RESERVE_PANEL_CONTRACT.refusal_codes as readonly string[]).includes(code);
    return known ? { kind: "refused", code, text, lead: REFUSAL_LEADS[code] ?? UNKNOWN_LEAD, noChange: false } : { kind: "unknown", code: null, text, lead: UNKNOWN_LEAD, noChange: false };
  }
  const known = (RESERVE_PANEL_CONTRACT.failure_codes as readonly string[]).includes(code);
  return known ? { kind: "failed", code, text, lead: FAILURE_LEADS[code] ?? UNKNOWN_LEAD, noChange: false } : { kind: "unknown", code: null, text, lead: UNKNOWN_LEAD, noChange: false };
}

// ---- what the person typed ------------------------------------------------------------------------------------------------------------------

export type DraftRead = { ok: true; value: number } | { ok: false; code: "EMPTY" | "NOT_A_NUMBER" | "NOT_WHOLE" | "OUT_OF_RANGE"; text: string };

const SIMPLE_NUMBER = /^[+-]?\d+(?:\.\d+)?$/;

/** A typed value as the script would read it, but stricter: plain decimals only. A refusal here sends nothing; the script still judges what it is sent. */
export function readDraft(text: string, lo: number, hi: number): DraftRead {
  const t = text.trim();
  if (t === "") return { ok: false, code: "EMPTY", text: "Type a whole percent from " + lo + " to " + hi + "." };
  if (!SIMPLE_NUMBER.test(t)) return { ok: false, code: "NOT_A_NUMBER", text: "That is not a number. Type a whole percent from " + lo + " to " + hi + "." };
  const n = Number(t);
  if (!Number.isFinite(n)) return { ok: false, code: "NOT_A_NUMBER", text: "That is not a number. Type a whole percent from " + lo + " to " + hi + "." };
  if (!Number.isInteger(n)) return { ok: false, code: "NOT_WHOLE", text: "Your reserve must be a whole percent." };
  if (n < lo || n > hi) return { ok: false, code: "OUT_OF_RANGE", text: "Your reserve must be from " + lo + " to " + hi + " percent." };
  return { ok: true, value: n };
}

// ---- the person's page state ---------------------------------------------------------------------------------------------------------------

/** What the panel remembers on this page (a reload forgets it, and the card then makes no claim about an earlier request). */
export interface ReserveUi {
  /** What the number field holds as typed, or null while it is untouched (it then shows your reserve). */
  readonly draft: string | null;
  /** Set by the first press of a lowering: the value the lowering text was shown for. */
  readonly confirming: { readonly value: number } | null;
  /** The last request this page sent: its value, whether it carried the confirmation, the script's answer text before it, and when. */
  readonly sent: { readonly value: number; readonly confirm: boolean; readonly answerBefore: string | null; readonly atMs: number } | null;
}

export function emptyReserveUi(): ReserveUi {
  return { draft: null, confirming: null, sent: null };
}

export type RequestPhase = "none" | "waiting" | "no_answer" | "answered";

export interface RequestVM {
  phase: RequestPhase;
  /** The state text of the script's result at this render (what a click remembers as "the answer before"). */
  answerRaw: string | null;
  /** The card's reading of the answer to this page's last request, read back against the helper; null unless phase is answered. */
  readback: { outcome: "confirmed" | "not_confirmed" | "refused" | "pending" | "unknown"; text: string } | null;
  /** What this page sent, in words ("Sent: set your reserve to 3 %."), or null. */
  sentText: string | null;
}

export type EditAction = "none" | "no_change" | "set" | "lower_confirm" | "blocked";

export interface EditVM {
  enabled: boolean;
  /** Why the control is disabled, or null. */
  disabledWhy: string | null;
  lo: number;
  hi: number;
  /** What the number field shows. */
  fieldText: string;
  /** The typed value when it is a valid whole percent, else null. */
  value: number | null;
  /** What is wrong with the typed value, or the reason a lowering cannot be judged (null when nothing is wrong). */
  problem: string | null;
  action: EditAction;
  /** The text of the Set button, or null when there is nothing to set. */
  setText: string | null;
  /** While the lowering text is shown: that text and the two button texts. */
  confirm: { value: number; text: string; confirmText: string; keepText: string } | null;
}

export interface ReserveVM {
  /**
   * The standing sentence of the panel, drawn in EVERY state of it (owner decision of 14 Dec 2026): what your reserve is, and is not, in this version.
   * It is a setting inside ECCO's plan; ordinary use of the house can still take the battery below it; it does nothing if Home Assistant is down; an
   * independent reserve is planned for a later version. It is a property of the model, not of any state: it never depends on a read.
   */
  standing: string;
  ownerText: string;
  ownerKnown: boolean;
  planText: string;
  planKnown: boolean;
  floorText: string;
  readback: ReadbackVM;
  result: ResultVM;
  request: RequestVM;
  edit: EditVM;
}

export interface ReserveInputs {
  states: StatesLike;
  /** The card's `plan.reserve`: the owner's reserve helper it reads. */
  ownerEntity: string | undefined;
  /** Whether the guarded reserve script exists in the states. */
  scriptPresent: boolean;
  ui: ReserveUi;
  nowMs: number;
}

const WORD_EFFECT = "Changing your reserve changes what ECCO's plan uses. It does not change the inverter.";
export const EFFECT_LINE = WORD_EFFECT;

function pctText(v: number | null): string {
  return v === null ? "unknown" : v + " %";
}

function helperRange(states: StatesLike, id: string): { lo: number; hi: number } | null {
  const a = states[id]?.attributes ?? {};
  const mn = typeof a["min"] === "number" ? a["min"] : null;
  const mx = typeof a["max"] === "number" ? a["max"] : null;
  if (mn === null || mx === null || !Number.isFinite(mn) || !Number.isFinite(mx)) return null;
  const lo = Math.max(RESERVE_MIN, Math.ceil(mn));
  const hi = Math.min(RESERVE_MAX, Math.floor(mx));
  return lo <= hi ? { lo, hi } : null;
}

function lowerText(owner: number, plan: PlanReserveReading, value: number): string {
  const keeps = plan.known && plan.value !== null && plan.value > owner ? " A power-cut reserve is running, so the plan keeps using " + plan.value + " % until it ends." : "";
  if (value < owner) {
    return "Lowering your reserve from " + owner + " % to " + value + " % lets ECCO's own export starts, and what the TOU editor accepts, go down to " + value + " %. It does not change the inverter." + keeps;
  }
  if (!(plan.known && plan.value !== null && value < plan.value)) {
    return "Home Assistant asked for a confirmation before setting your reserve to " + value + " %. Nothing is written until you confirm. It does not change the inverter.";
  }
  return "Your reserve " + owner + " % to " + value + " % stays below the reserve ECCO's plan uses now (" + (plan.value ?? "?") + " %), because a power-cut reserve is running. The plan keeps using " + (plan.value ?? "?") + " % until it ends.";
}

/** What the registers read, in a few words: the floor when the sensor states one, else why there is no figure. */
function floorText(r: ReadbackVM): string {
  if ((r.status === "MATCH" || r.status === "BELOW" || r.status === "ABOVE") && r.floorPct !== null) return r.floorPct + " %";
  if (r.status === "PENDING") return "waiting";
  if (r.status === "UNREADABLE") return "cannot be read";
  return "unknown";
}

export function buildReserveVM(inp: ReserveInputs): ReserveVM {
  const { states, ownerEntity, ui } = inp;
  const owner = readCurrentReserve(states, ownerEntity);
  const plan = readPlanReserve(states);
  const readback = readFloorReadback(states);
  const result = readResult(states);
  const answerRaw = states[RESERVE_RESULT_ID] === undefined ? null : (states[RESERVE_RESULT_ID]?.state ?? null);
  const range = ownerEntity === RESERVE_PANEL_IDS.owner_reserve ? helperRange(states, RESERVE_PANEL_IDS.owner_reserve) : null;
  const lo = range ? range.lo : RESERVE_MIN;
  const hi = range ? range.hi : RESERVE_MAX;

  // What this page sent, and whether the script has answered it: only a CHANGE of the answer text is read as an answer to it.
  let phase: RequestPhase = "none";
  let readbackOfRequest: RequestVM["readback"] = null;
  const sent = ui.sent;
  if (sent !== null) {
    if (answerRaw === sent.answerBefore) phase = inp.nowMs - sent.atMs > ANSWER_WAIT_MS ? "no_answer" : "waiting";
    else phase = "answered";
  }
  if (sent !== null && phase === "answered") {
    const now = owner.known ? owner.value : null;
    if (result.kind === "ok") {
      readbackOfRequest = now === sent.value
        ? { outcome: "confirmed", text: "Confirmed: your reserve reads " + sent.value + " %." }
        : { outcome: "not_confirmed", text: "NOT confirmed: Home Assistant reported OK, but your reserve reads " + pctText(now) +" now, not " + sent.value + " %." };
    } else if (result.kind === "refused") {
      readbackOfRequest = { outcome: "refused", text: "Your reserve reads " + pctText(now) +"." };
    } else if (result.kind === "failed") {
      readbackOfRequest = { outcome: "not_confirmed", text: "Your reserve reads " + pctText(now) +" now. Check it in Home Assistant's settings." };
    } else if (result.kind === "writing") {
      readbackOfRequest = { outcome: "pending", text: "Your reserve reads " + pctText(now) +" now; the request has not finished." };
    } else {
      readbackOfRequest = { outcome: "unknown", text: "Your reserve reads " + pctText(now) +"." };
    }
  }
  const request: RequestVM = {
    phase,
    answerRaw,
    readback: readbackOfRequest,
    sentText: sent === null ? null : "Sent: set your reserve to " + sent.value + " %" + (sent.confirm ? " (confirmed)." : "."),
  };

  // Why the control is off (the first reason that applies).
  let disabledWhy: string | null = null;
  if (!inp.scriptPresent) disabledWhy = "The guarded reserve script was not found, so your reserve cannot be changed here.";
  else if (ownerEntity !== RESERVE_PANEL_IDS.owner_reserve) {
    disabledWhy = ownerEntity === undefined || ownerEntity === ""
      ? "No reserve entity is configured (plan.reserve), so your reserve cannot be changed here."
      : "This card's reserve entity (plan.reserve) is not the helper the guarded reserve script writes, so your reserve cannot be changed here.";
  } else if (!owner.known || owner.value === null) disabledWhy = "Your reserve cannot be read (" + owner.reason.replace(/\.$/, "") + "), so it cannot be changed here.";
  else if (range === null) disabledWhy = "The allowed range of your reserve cannot be read, so it cannot be changed here.";
  else if (stateText(states, RESERVE_PANEL_IDS.first_run_flag) !== "on") {
    disabledWhy = "The first-run defaults are still pending (the first-run flag does not read on), so a value written now would not last and the guarded reserve script would refuse it. Nothing is sent.";
  }
  else if (result.kind === "unavailable") disabledWhy = "Your reserve cannot be changed here. " + result.lead;
  else if (!readback.available) disabledWhy = (readback.problem ?? "The floor read-back is not available.").replace(/\.$/, "") + ", so the control is off until it is.";
  else if (phase === "waiting") disabledWhy = "Waiting for Home Assistant to answer the last request.";
  const enabled = disabledWhy === null;

  // The number field and the decision on what Set does.
  const ownerNow = owner.known && owner.value !== null ? owner.value : null;
  const fieldText = ui.draft !== null ? ui.draft : ownerNow === null ? "" : String(ownerNow);
  const draft = readDraft(fieldText, lo, hi);
  let problem: string | null = null;
  let value: number | null = null;
  let action: EditAction = "none";
  let setText: string | null = null;
  let confirm: EditVM["confirm"] = null;
  if (!draft.ok) {
    problem = ui.draft === null ? null : draft.text;
  } else if (ownerNow !== null) {
    value = draft.value;
    const serverAsked = sent !== null && phase === "answered" && !sent.confirm && sent.value === value && result.kind === "refused" && result.code === "CONFIRM_NEEDED";
    if (value === ownerNow) {
      action = "no_change";
      problem = ui.draft === null ? null : "This is already your reserve.";
    } else if (!plan.known && value < ownerNow) {
      action = "blocked";
      problem = "The reserve ECCO's plan uses cannot be read (" + plan.reason + "), so a lowering cannot be judged and is not offered.";
    } else if (serverAsked || (plan.known && plan.value !== null && (value < ownerNow || value < plan.value))) {
      action = "lower_confirm";
      setText = "Lower to " + value + " %";
      if (ui.confirming !== null && ui.confirming.value === value) {
        confirm = {
          value,
          text: lowerText(ownerNow, plan, value),
          confirmText: "Confirm: set " + value + " %",
          keepText: "Keep " + ownerNow + " %",
        };
      }
    } else {
      action = "set";
      setText = "Set to " + value + " %";
    }
  }
  const edit: EditVM = { enabled, disabledWhy, lo, hi, fieldText, value, problem, action, setText, confirm };
  return {
    standing: "Your reserve is a setting inside ECCO's plan. Ordinary use of the house can still take the battery below it, and it does nothing if Home Assistant is down. An independent reserve is planned for a later version.",
    ownerText: pctText(ownerNow),
    ownerKnown: ownerNow !== null,
    planText: pctText(plan.known ? plan.value : null),
    planKnown: plan.known,
    floorText: floorText(readback),
    readback,
    result,
    request,
    edit,
  };
}

// ---- the person's presses (pure: the new page state, and the one call to send or none) --------------------------------------------------------

export interface Pressed {
  ui: ReserveUi;
  call: ReserveServiceCall | null;
}

/** The person typed in the number field: the text is kept, and a lowering text shown for an earlier value is dropped (a new value needs its own Confirm). */
export function typeDraft(ui: ReserveUi, text: string): ReserveUi {
  return { draft: text, confirming: null, sent: ui.sent };
}

/** The first press. A raise sends at once (confirm not set). A lowering builds NO call: it shows the lowering text and waits for the separate Confirm. */
export function pressSet(ui: ReserveUi, vm: ReserveVM, nowMs: number): Pressed {
  const e = vm.edit;
  if (!e.enabled || e.value === null || vm.request.phase === "waiting") return { ui, call: null };
  if (e.action === "lower_confirm") return { ui: { draft: ui.draft, confirming: { value: e.value }, sent: ui.sent }, call: null };
  if (e.action !== "set") return { ui, call: null };
  const call = reserveSetCall(e.value, false);
  if (call === null) return { ui, call: null };
  return { ui: { draft: ui.draft, confirming: null, sent: { value: e.value, confirm: false, answerBefore: vm.request.answerRaw, atMs: nowMs } }, call };
}

/** The second, separate press. Only while the lowering text for this very value is shown; the call then carries the confirmation the person just gave. */
export function pressConfirm(ui: ReserveUi, vm: ReserveVM, nowMs: number): Pressed {
  const e = vm.edit;
  if (!e.enabled || e.value === null || e.action !== "lower_confirm" || vm.request.phase === "waiting") return { ui, call: null };
  const confirmed = ui.confirming !== null && ui.confirming.value === e.value;
  if (!confirmed) return { ui, call: null };
  const call = reserveSetCall(e.value, confirmed);
  if (call === null) return { ui, call: null };
  return { ui: { draft: ui.draft, confirming: null, sent: { value: e.value, confirm: confirmed, answerBefore: vm.request.answerRaw, atMs: nowMs } }, call };
}

/** The person keeps the reserve as it is: the lowering text goes away and nothing is sent. */
export function pressKeep(ui: ReserveUi): ReserveUi {
  return { draft: null, confirming: null, sent: ui.sent };
}

