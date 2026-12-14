// The Your reserve panel's view model (pure). The reserve model of the Energy Actions card (`buildReserveVM`) decides everything that matters: whether the
// control is offered, what a press does and which call it builds (only ever the guarded reserve script; a lowering builds NO call until a second,
// separate Confirm). This file puts its answer in Production words. Two things move to Geek and are NOT drawn here: the inverter's floor registers and
// their chips (ER-02, ER-06), and every register word.
import { attention } from "../../../ecco-design/src/attention.ts";
import { BACKEND_SENSOR_IDS, readPlanReserve } from "../../../ecco-energy-actions-card/src/plan/controlsModel.ts";
import { readCurrentReserve } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import { RESERVE_PANEL_IDS, buildReserveVM } from "../../../ecco-energy-actions-card/src/plan/reserveModel.ts";
import type { ReserveUi, ReserveVM } from "../../../ecco-energy-actions-card/src/plan/reserveModel.ts";
import { RESERVE_SCRIPT_ID } from "../../../ecco-energy-actions-card/src/plan/reserveActions.ts";
import { fill } from "../../../ecco-session-kit/src/format.ts";
import type { StatesLike } from "../../../ecco-session-kit/src/types.ts";
import { reserveEntity } from "../config.ts";
import type { ControlsConfig } from "../config.ts";
import { RESERVE, RESERVE_ANSWERS, RESERVE_OFF } from "../copy.ts";

export interface ReservePanel {
  shown: boolean;
  /** "Your reserve (planning limit): 5 %." */
  summary: string;
  owner: number | null;
  plan: number | null;
  ownerText: string;
  planText: string;
  enabled: boolean;
  /** Why the control is off, in words (null when it is on). */
  offWhy: string | null;
  fieldText: string;
  lo: number;
  hi: number;
  fieldAria: string;
  fieldLabel: string;
  /** "Set to 3 %", "Lower to 3 %" or null when there is nothing to set. */
  setText: string | null;
  action: ReserveVM["edit"]["action"];
  problem: string | null;
  /** While a lowering waits for its separate Confirm: the words and the two buttons. */
  confirm: { text: string; yes: string; keep: string } | null;
  /** The request this page sent and the answer, in words, or null. */
  request: string | null;
  /** The shared attention rule's reserve notes (the inverter's floor below the reserve, the plan using another figure). */
  notes: string[];
  autoOpen: boolean;
  /** The model's own view model, for the handlers (which judge a press against it, never against this text). */
  vm: ReserveVM;
}

/** The model's reason a change is off, mapped to the owner's words. Each of the model's reasons is matched by its own opening words (a test drives them all). */
export function offReason(why: string | null): string | null {
  if (why === null) return null;
  if (/^The guarded reserve script was not found|^No reserve entity is configured|^This card's reserve entity/.test(why)) return RESERVE_OFF["notSetUp"] as string;
  if (/^Your reserve cannot be read \(/.test(why)) return RESERVE_OFF["ownerUnreadable"] as string;
  if (/^The allowed range of your reserve cannot be read/.test(why)) return RESERVE_OFF["rangeUnreadable"] as string;
  if (/^The first-run defaults are still pending/.test(why)) return RESERVE_OFF["firstRun"] as string;
  if (/^Your reserve cannot be changed here\./.test(why)) return RESERVE_OFF["resultUnavailable"] as string;
  if (/floor read-back/.test(why)) return RESERVE_OFF["floorUnreadable"] as string;
  if (/^Waiting for Home Assistant to answer/.test(why)) return RESERVE_OFF["waiting"] as string;
  return RESERVE_OFF["other"] as string;
}

/** The lowering text, built from the numbers (the model's own wording carries the TOU editor and other Geek words). */
export function confirmWords(owner: number, plan: number | null, to: number): string {
  const keeps = plan !== null && plan > owner ? fill(RESERVE.confirmKeeps, { plan: String(plan) }) : "";
  if (to < owner) return fill(RESERVE.confirmLower, { from: String(owner), to: String(to) }) + keeps;
  if (!(plan !== null && to < plan)) return fill(RESERVE.confirmAsked, { to: String(to) });
  return fill(RESERVE.confirmBelowPlan, { from: String(owner), to: String(to), plan: String(plan) });
}

export function buildReservePanel(cfg: ControlsConfig, states: StatesLike, nowMs: number, ui: ReserveUi): ReservePanel {
  const ownerEntityId = reserveEntity(cfg);
  const vm = buildReserveVM({ states, ownerEntity: ownerEntityId, scriptPresent: states[RESERVE_SCRIPT_ID] !== undefined, ui, nowMs });
  const ownerRead = readCurrentReserve(states, ownerEntityId);
  const planRead = readPlanReserve(states);
  const owner = ownerRead.known ? ownerRead.value : null;
  const plan = planRead.known ? planRead.value : null;
  const e = vm.edit;

  let problem: string | null = e.problem;
  if (e.action === "blocked") problem = RESERVE.blockedLowering;
  let confirm: ReservePanel["confirm"] = null;
  if (e.enabled && e.confirm && owner !== null) confirm = { text: confirmWords(owner, plan, e.confirm.value), yes: e.confirm.confirmText, keep: e.confirm.keepText };

  // the request this page sent, and Home Assistant's answer
  const req = vm.request;
  let request: string | null = null;
  if (req.sentText !== null) {
    if (req.phase === "waiting") request = `${req.sentText} ${RESERVE.waiting}`;
    else if (req.phase === "no_answer") request = `${req.sentText} ${RESERVE.noAnswer}`;
    else if (req.phase === "answered" && req.readback) {
      const r = vm.result;
      if (r.kind === "refused" || r.kind === "failed") request = `${req.sentText} ${RESERVE_ANSWERS[r.code ?? ""] ?? RESERVE_ANSWERS["WRITE_NOT_CONFIRMED"]} ${req.readback.text}`;
      else if (r.kind === "ok" && r.noChange) request = `${req.sentText} ${RESERVE.noChange}`;
      else request = `${req.sentText} ${req.readback.text}`;
    }
  }

  const att = attention(states, { ids: { reserve_floor_status: RESERVE_PANEL_IDS.floor_status, plan_effective_reserve: BACKEND_SENSOR_IDS.effective_reserve, reserve_setting: ownerEntityId } });
  const notes = att.byScope.controls.filter((i) => i.code.startsWith("FLOOR_") || i.code.startsWith("RESERVE_")).map((i) => i.text);
  return {
    shown: cfg.reserve_panel !== false,
    summary: owner === null ? RESERVE.summaryUnknown : fill(RESERVE.summary, { now: `${owner} %` }),
    owner,
    plan,
    ownerText: owner === null ? "--" : `${owner} %`,
    planText: plan === null ? "--" : `${plan} %`,
    enabled: e.enabled,
    offWhy: offReason(e.disabledWhy),
    fieldText: e.fieldText,
    lo: e.lo,
    hi: e.hi,
    fieldAria: fill(RESERVE.fieldAria, { lo: String(e.lo), hi: String(e.hi) }),
    fieldLabel: fill(RESERVE.fieldLabel, { lo: String(e.lo), hi: String(e.hi) }),
    setText: e.setText,
    action: e.action,
    problem,
    confirm,
    request,
    notes,
    autoOpen: notes.length > 0 || req.phase === "waiting" || req.phase === "no_answer" || confirm !== null,
    vm,
  };
}
