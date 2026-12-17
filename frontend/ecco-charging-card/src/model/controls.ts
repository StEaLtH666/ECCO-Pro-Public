// The controls of the card and the closed list of calls it can make (UI_SPEC 3.3.5). Pure: data in, data out; nothing here sends anything.
//
//   Change target   `src` of the automatic law says where the target lives:
//                     tou      the target is the Grid slot of the inverter table: the card NAVIGATES to Settings and Scheduling (no write)
//                     manual   an inline sheet: target % and finish time, saved through the two helper writes (the card names them)
//                     unknown  "Set the target in Settings and Scheduling." (navigation)
//                   It never writes a slot, a profile or an inverter value.
//   Skip tonight    the existing guarded override (script.ecco_plan_override_start / _cancel), through the plan controls model of the Energy
//                   Actions card. It says why when it cannot be offered: no silent failure.
//
// `isAllowedCall` is the allow-list every call passes: the four Gentle helper writes (mode and current from the settings view only), the
// override scripts for Skip tonight ONLY (any other kind is dropped), and the session-kit calls of the Free Power slot (phase 2, judged by
// the slot's own predicate). Anything else, including a hand-built button press, is dropped.
import { GENTLE_IDS, buildGentleVM, gentleFinishCall, gentleTargetCall, isGentleServiceCall } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import type { GentleServiceCall, GentleVM } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { buildControlsVM } from "../../../ecco-energy-actions-card/src/plan/controlsModel.ts";
import { buildPlanSnapshotWithHelpers } from "../../../ecco-energy-actions-card/src/plan/helpers.ts";
import { PLAN_CONTROL_IDS, isPlanServiceCall } from "../../../ecco-energy-actions-card/src/plan/planActions.ts";
import type { PlanScriptCall } from "../../../ecco-energy-actions-card/src/plan/planActions.ts";
import { clockContextFrom } from "../../../ecco-energy-actions-card/src/plan/clock.ts";
import type { EccoEnergyActionsCardConfig, PlanConfig } from "../../../ecco-energy-actions-card/src/config.ts";
import { COPY } from "../copy.ts";
import type { HeroState } from "./gentleHero.ts";
import type { StatesLike } from "./inputs.ts";
import { offsetWestMin } from "./time.ts";

export type CardView = "tonight" | "gentle" | "master" | "settings" | "full";
export type CardCall = GentleServiceCall | PlanScriptCall | SlotCall;

/** A call of the Free Power slot (lane B's session kit, phase 2): the card passes it through the slot's own predicate. */
export interface SlotCall {
  readonly domain: string;
  readonly service: string;
  readonly data: Readonly<Record<string, unknown>>;
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Change target
// ---------------------------------------------------------------------------------------------------------------------------------

export interface ChangeTargetModel {
  kind: "navigate" | "edit";
  label: string;
  /** Plain words for what is being edited (the edit sheet names it; navigation says where it goes). */
  words: string;
  /** The values the edit sheet starts with, or null when unreadable. */
  initialTarget: number | null;
  initialFinish: string | null;
}

export function changeTargetModel(src: "tou" | "manual" | null, gentle: GentleVM | null): ChangeTargetModel {
  if (src === "manual") {
    return {
      kind: "edit",
      label: COPY.controls.changeTarget,
      words: COPY.controls.editsWords,
      initialTarget: gentle ? gentle.targetSoc : null,
      initialFinish: gentle ? gentle.finishTime : null,
    };
  }
  if (src === "tou") return { kind: "navigate", label: COPY.controls.changeTargetInSettings, words: COPY.controls.changeTargetInSettings, initialTarget: null, initialFinish: null };
  return { kind: "navigate", label: COPY.controls.setInSettings, words: COPY.controls.setInSettings, initialTarget: null, initialFinish: null };
}

export type SaveResult = { ok: true; calls: GentleServiceCall[] } | { ok: false; error: string };

/** The two writes of the manual sheet, or the reason they cannot be sent. Each value goes through the Gentle block's own builder. */
export function manualSaveCalls(targetRaw: string, finishRaw: string): SaveResult {
  const t = gentleTargetCall(targetRaw);
  if (!t) return { ok: false, error: COPY.controls.invalidTarget };
  const f = gentleFinishCall(finishRaw);
  if (!f) return { ok: false, error: COPY.controls.invalidFinish };
  return { ok: true, calls: [t, f] };
}

export const gentleSettingsVM = (states: StatesLike): GentleVM | null => buildGentleVM(states);

// ---------------------------------------------------------------------------------------------------------------------------------
// Skip tonight
// ---------------------------------------------------------------------------------------------------------------------------------

export interface SkipModel {
  /** The control is drawn: a planned state (start) or the skipped state (cancel). */
  offered: boolean;
  /** start: the button starts Skip tonight; cancel: it cancels it; blocked: drawn disabled with the reason. */
  mode: "start" | "cancel" | "blocked" | "hidden";
  label: string;
  call: PlanScriptCall | null;
  reason: string | null;
}

const HIDDEN: SkipModel = { offered: false, mode: "hidden", label: COPY.controls.skip, call: null, reason: null };

const READINESS_WORDS: Readonly<Record<string, string>> = {
  not_installed: "the override scripts are not installed",
  partial: "the override scripts are only partly installed",
  needs_confirmation: "the override limits have not been confirmed yet",
  confirmation_unreadable: "the override confirmation cannot be read",
  limits_unusable: "the override limits are not usable",
  revision_unreadable: "the plan revision cannot be read",
};

/** The plan config the Energy Actions helpers take, from this card's own `plan:` block. */
export function planConfigFor(plan: PlanConfig | undefined): EccoEnergyActionsCardConfig {
  return { type: "ecco-charging-card", show_plan: true, plan: plan ?? {} };
}

export function skipModel(state: HeroState, states: StatesLike, plan: PlanConfig | undefined, nowMs: number, tz: string): SkipModel {
  if (state !== "planned" && state !== "planned_not_ready" && state !== "skipped") return HIDDEN;
  const blocked = (reason: string): SkipModel => ({ offered: true, mode: "blocked", label: COPY.controls.skip, call: null, reason: `${COPY.controls.skipUnavailable} ${reason}.` });
  const snap = buildPlanSnapshotWithHelpers(planConfigFor(plan), states, Math.floor(nowMs / 60000));
  if (!snap.helpers) return blocked("the plan helpers are not installed");
  const vm = buildControlsVM({ snap, states, nowMs, clock: clockContextFrom(nowMs, (ms) => offsetWestMin(ms, tz)), guardedStart: null });
  if (!vm) return blocked("the plan helpers are not installed");
  const k = vm.kinds.find((x) => x.kind === "skip_tonight");
  if (!k) return blocked("the override is not known");
  if ((k.active || k.held) && k.cancel) return { offered: true, mode: "cancel", label: COPY.controls.skipIsOn, call: k.cancel, reason: null };
  if (state === "skipped") return blocked("it cannot be cancelled from here");
  const why = READINESS_WORDS[vm.readiness.kind];
  if (why) return blocked(why);
  if (k.choices.length === 0) return blocked((k.blockedReason ? "no length fits the owner's limits" : "no length is offered").replace(/\.$/, ""));
  const choice = k.choices.find((c) => c.isDefault) ?? k.choices[0];
  if (!choice) return blocked("no length is offered");
  return { offered: true, mode: "start", label: COPY.controls.skip, call: choice.call, reason: null };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// the allow-list
// ---------------------------------------------------------------------------------------------------------------------------------

/** True for a call of Skip tonight (and no other override kind): the start or the cancel script, with a kind of skip_tonight. */
export function isSkipCall(call: unknown): boolean {
  if (!isPlanServiceCall(call, null) || isGentleServiceCall(call)) return false;
  const c = call as PlanScriptCall;
  const id = c.data.entity_id;
  if (id !== PLAN_CONTROL_IDS.start_script && id !== PLAN_CONTROL_IDS.cancel_script) return false;
  const v = c.data.variables as { kind?: unknown } | undefined;
  return v !== undefined && v.kind === "skip_tonight";
}

/** The two writes of the manual sheet; the settings view adds the mode and the manual current. */
const TARGET_ONLY_IDS: readonly string[] = [GENTLE_IDS.target_soc, GENTLE_IDS.finish_time];

export interface AllowContext {
  view: CardView;
  /** The Free Power slot's own predicate (session kit, phase 2). Absent: no slot call is allowed. */
  slotPredicate?: ((call: unknown) => boolean) | null;
}

export function isAllowedCall(call: unknown, ctx: AllowContext): boolean {
  if (isGentleServiceCall(call)) {
    const id = (call as GentleServiceCall).data["entity_id"];
    if (typeof id === "string" && TARGET_ONLY_IDS.includes(id)) return true;
    return ctx.view === "settings";
  }
  if (isSkipCall(call)) return true;
  if (ctx.view === "master" || ctx.view === "full") return !!ctx.slotPredicate && ctx.slotPredicate(call) === true;
  return false;
}
