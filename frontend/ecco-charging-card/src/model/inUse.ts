// "In use now" (UI5 lane C, owner items 5 and 8): what the system is actually using, kept apart from your manual settings. Pure: the inputs the hero already derived in, a model out.
//
// The owner saw 0 % and 07:00 on Settings and 100 % and 00:30 to 05:30 elsewhere. Both are real, and neither is wrong: 0 % and 07:00 are the manual pair, a spare that ECCO uses only
// when no inverter slot applies (it starts at those values and is ignored while an inverter slot applies); 100 % and 00:30 to 05:30 are the inverter's own slot 1, which really
// charged the battery. This model says which is which: an "In use now" block built only from the inverter's schedule and live readings, and the manual pair named "not in use"
// while a slot applies. It never enables Gentle, never writes anything and never invents a number: every figure is a reading, a setting or a labelled estimate, and a reading that
// cannot be read is "Not available" with its reason.
import { fmtDuration, fmtPounds, estimate as markEstimate } from "../../../ecco-design/src/honest.ts";
import { BASIS_WORDS, BLOCKER_UNKNOWN, COPY, F, NEED_PLAN_WORDS, NEED_WORDS, PLAN_WORDS } from "../copy.ts";
import type { AutoInputs, AutoInputsOk } from "./autoInputs.ts";
import { ASSUMED_EFFICIENCY, GRID_W_MAX, GRID_W_PER_A, windowCost } from "./cost.ts";
import type { CostResult, CostWhy } from "./cost.ts";
import type { EtaResult } from "./gentleEta.ts";
import type { GentleInputs } from "./inputs.ts";
import { hm } from "./time.ts";
import type { WindowInfo } from "./window.ts";

export type RowKind = "Measured" | "Setting" | "Estimate" | "Reported";

export interface InUseRow {
  key: "control" | "window" | "chargesTo" | "level" | "toAdd" | "requested" | "actual" | "finish" | "room" | "rate";
  label: string;
  value: string;
  kind: RowKind | null;
  note: string | null;
  /** The value is "Not available" or a state of nothing (grey). */
  na: boolean;
}

export type ControlWho = "inverter" | "gentle_auto" | "gentle_manual" | "unknown";
export type InUseSource = "inverter_slot" | "manual" | "none" | "unreadable";

export interface ManualModel {
  targetPct: number | null;
  /** "Not set" for 0, "80 %", or "Not available". */
  targetText: string;
  finishText: string;
  /** "Not used until a target is set." while the target is 0 or unreadable, else null. */
  finishNote: string | null;
  /** The pair is what ECCO is using (no inverter slot applies). */
  inUse: boolean;
  /** The one sentence under the fold: it is a spare, and today it is ignored (or is being used). */
  note: string;
  /** "Other pages show 100 % because the inverter slot (slot 1) is in use. The Not set here is the unused manual spare.", only while the two differ and a slot applies. */
  whyDifferent: string | null;
  /** The closed fold's one line. */
  summary: string;
  /** The fold's title: "Your manual settings (not in use)" or "(in use)". */
  title: string;
}

export interface CostTile {
  label: string;
  value: string;
  sub: string;
  /** Why there is no figure (or what the figure leaves out); absent in the plain "no tariff" case. */
  why?: string;
}

export interface SwitchOn {
  lead: string;
  items: string[];
}

export interface InUseModel {
  /** Drawn at all: false in the states that stay quiet on purpose (stopped, fault, stopping, needs a look, unknown). */
  visible: boolean;
  who: ControlWho;
  source: InUseSource;
  slotNo: number | null;
  /** The short name of what is in use, for the block's head and the Settings chip. */
  chip: string;
  rows: InUseRow[];
  switchOn: SwitchOn | null;
  manual: ManualModel;
  /** The current ECCO would plan to charge at (or the inverter's limit while Gentle is off), A, and where it comes from. */
  plannedA: number | null;
  cost: CostTile;
  /** The energy still to add (null when the level or the target cannot be read, or nothing is left). */
  energy: { points: number; batteryKwh: number | null; gridKwh: number | null } | null;
}

export interface InUseInput {
  inp: GentleInputs;
  win: WindowInfo;
  aiRaw: AutoInputs;
  ai: AutoInputsOk | null;
  /** The target in use (effective, configured, the law's, or the inverter slot's) and the words for where it comes from. */
  target: number | null;
  targetWords: string;
  /** The hero state (a string, to keep this module free of the hero's types). */
  state: string;
  eta: EtaResult | null;
  /** The finish figure the hero already has while charging, "03:22", or null. */
  etaHm: string | null;
  /** The sentence of why this rate (buildWhy), or null. */
  rate: string | null;
}

const LOUD: readonly string[] = ["stopped", "fault", "unknown", "needs_look", "stopping"];
/**
 * The states in which the cost is not worked out: nothing is being planned, it is over, or the owner (Skip tonight, Hold battery) or a hold has
 * stopped it, so a figure would say what a charge would cost when there will be none. The Expected finish row shows no figure for the same states.
 */
const NO_COST_FIGURE: readonly string[] = ["target_reached", "window_over", "no_plan", "skipped", "held_off", "held"];

const oneDecimal = (n: number): string => (Math.round(n * 10) / 10).toFixed(1);

/** The blocker, in words; the plan blocker says what the law's own text says (no window open is normal outside the window, not a fault). */
export function blockerWord(token: string, aiRaw: AutoInputs, table: Readonly<Record<string, string>>, planTable: Readonly<Record<string, string>>, unknown: string): string {
  if (token === "PLAN_INVALID" && !aiRaw.ok) {
    const w = planTable[aiRaw.code];
    if (w) return w;
  }
  return table[token] ?? unknown;
}

/** Who is in control: the inverter's own schedule while Gentle Charging is off, else Gentle in its mode. */
export function whoIsInControl(inp: GentleInputs): ControlWho {
  if (inp.automation === false) return "inverter";
  if (inp.automation === null) return "unknown";
  if (inp.mode === "Auto") return "gentle_auto";
  if (inp.mode === "Manual") return "gentle_manual";
  return "unknown";
}

/** The current the charge would run at, A: what the dongle is running, else what ECCO would ask for, else (Gentle off) the inverter's own limit. */
export function plannedCurrent(inp: GentleInputs): { a: number | null; limitA: number | null } {
  const limitA = inp.gridChargeA;
  if (inp.automation === false) return { a: limitA, limitA };
  if (inp.leaseActive === true && inp.commandedA !== null && inp.commandedA >= 5) return { a: inp.commandedA, limitA };
  return { a: inp.requestA, limitA };
}

/** The power the charge takes from the grid, watts, at `a` amps (53.5 W an amp, at most 8,985 W). */
export const gridWatts = (a: number | null, wpa = GRID_W_PER_A): number | null => (a === null ? null : Math.min(a * wpa, GRID_W_MAX));

export function energyToAdd(inp: GentleInputs, ai: AutoInputsOk | null, target: number | null): InUseModel["energy"] {
  const level = inp.socPct;
  if (level === null || target === null || target <= 0) return null;
  const points = Math.round(target - level);
  if (points <= 0) return null;
  let batteryKwh: number | null = null;
  let eff = ASSUMED_EFFICIENCY;
  if (ai && !ai.done && ai.whneed > 0) {
    batteryKwh = ai.whneed / 1000;
    eff = ai.eff;
  } else if (inp.capacityKwh !== null) {
    batteryKwh = ((target - level) / 100) * inp.capacityKwh;
  }
  return { points, batteryKwh, gridKwh: batteryKwh === null ? null : batteryKwh / eff };
}

function windowRow(inp: GentleInputs, win: WindowInfo, source: InUseSource): InUseRow {
  const label = COPY.inUse.labels.window;
  if (!win.known || win.endMs === null) {
    return { key: "window", label, value: COPY.inUse.window.none, kind: null, note: win.reason || COPY.inUse.window.noneNote, na: true };
  }
  const opensIn = win.phase === "ahead" && win.opensMs !== null ? fmtDuration(Math.max(0, Math.round(((win.startMs ?? win.opensMs) - inp.nowMs) / 60000))).text : null;
  const from = source === "manual" ? COPY.inUse.window.manualNote : win.slotNo !== null ? F.windowIn(F.slotName(win.slotNo)) : F.windowIn(F.slotsName);
  const timing = win.phase === "open" ? F.openNow : opensIn ? F.opensIn(opensIn) : "";
  const value = win.startMs === null ? `Finish by ${hm(win.endMs, inp.tz)}` : `${hm(win.startMs, inp.tz)} to ${hm(win.endMs, inp.tz)}`;
  return { key: "window", label, value, kind: "Setting", note: [from, timing].filter(Boolean).join(" "), na: false };
}

function costTile(i: InUseInput, energy: InUseModel["energy"], a: number | null, wpa: number): CostTile {
  const legacy: CostTile = { label: COPY.cost.label, value: COPY.cost.value, sub: COPY.cost.sub };
  const { inp, win } = i;
  if (NO_COST_FIGURE.includes(i.state) || energy === null) return legacy;
  const res: CostResult = windowCost({
    rates: inp.rates,
    startMs: win.startMs,
    endMs: win.endMs,
    nowMs: inp.nowMs,
    gridKwh: energy.gridKwh,
    gridW: gridWatts(a, wpa),
  });
  if (res.kind === "na") {
    if (res.why === "no_tariff") return legacy;
    const why: CostWhy = res.why;
    return { ...legacy, why: COPY.cost.why[why] };
  }
  const value = markEstimate(fmtPounds(res.gbp)).text;
  const why = [COPY.cost.batteryOnly, res.estimate ? COPY.cost.tomorrowPartly : "", res.short ? COPY.cost.tooShort : ""].filter(Boolean).join(" ");
  return { label: COPY.cost.label, value, sub: res.estimate ? COPY.cost.estimateLabel : COPY.cost.publishedLabel, why };
}

/** The expected finish row: while charging, the hero's own estimate; before a start, "if it starts" at the planned current; never a guess without a current. */
function finishRow(i: InUseInput, energy: InUseModel["energy"], a: number | null, wpa: number, eff: number): InUseRow {
  const label = COPY.inUse.labels.finish;
  const { inp, win } = i;
  const none = (value: string, note: string | null): InUseRow => ({ key: "finish", label, value, kind: null, note, na: true });
  if (i.state === "charging" || i.state === "reduced") {
    if (i.eta?.kind === "on_track" && i.etaHm) return { key: "finish", label, value: `About ${i.etaHm}`, kind: "Estimate", note: F.finishAtRate, na: false };
    if (i.eta?.kind === "short") return { key: "finish", label, value: COPY.finishSub.notInTime, kind: "Estimate", note: F.finishShort(i.eta.reachPct, i.eta.endHm), na: false };
    return none(COPY.dashes, COPY.finishSub.nothing);
  }
  if (!["planned", "planned_not_ready", "off"].includes(i.state)) return none(COPY.dashes, null);
  if (energy === null) return none(COPY.dashes, COPY.finishSub.nothing);
  if (energy.batteryKwh === null) return none(COPY.dashes, COPY.inUse.notAvailable);
  if (a === null) return none(COPY.dashes, F.finishNoCurrent);
  const rateW = (gridWatts(a, wpa) as number) * eff;
  const startMs = win.known ? Math.max(win.startMs ?? inp.nowMs, inp.nowMs) : null;
  if (startMs === null) return none(COPY.dashes, COPY.window.none);
  const hours = (energy.batteryKwh * 1000) / rateW;
  const finishMs = startMs + hours * 3600_000;
  const startHm = win.phase === "open" ? null : hm(startMs, inp.tz);
  if (win.endMs !== null && finishMs > win.endMs) {
    const level = inp.socPct as number;
    const target = i.target as number;
    const possibleWh = (rateW * (win.endMs - startMs)) / 3600_000;
    const reach = Math.round(Math.min(level + (possibleWh / (energy.batteryKwh * 1000)) * (target - level), target));
    return { key: "finish", label, value: COPY.finishSub.notInTime, kind: "Estimate", note: F.finishShort(reach, hm(win.endMs, inp.tz)), na: false };
  }
  return { key: "finish", label, value: `About ${hm(finishMs, inp.tz)}`, kind: "Estimate", note: F.finishIfStarts(hm(finishMs, inp.tz), startHm, a), na: false };
}

export function buildInUse(i: InUseInput): InUseModel {
  const { inp, win, aiRaw, ai } = i;
  const who = whoIsInControl(inp);
  const source: InUseSource = win.source === "sensors" || win.source === "table" ? "inverter_slot" : win.source === "manual" ? "manual" : inp.tou.table === null && aiRaw.ok === false && aiRaw.code === "UNREADABLE" ? "unreadable" : "none";
  const wpa = ai?.wpa ?? GRID_W_PER_A;
  const eff = ai?.eff ?? ASSUMED_EFFICIENCY;
  const { a, limitA } = plannedCurrent(inp);
  const energy = energyToAdd(inp, ai, i.target);

  // ---- the manual pair
  const mt = inp.manualTargetPct;
  const targetText = mt === null ? COPY.inUse.notAvailable : mt === 0 ? COPY.inUse.notSet : `${Math.round(mt)} %`;
  const finishText = inp.manualFinish ?? COPY.inUse.notAvailable;
  const finishNote = mt === null || mt === 0 ? COPY.settings.manualFinishNote : null;
  const inUseManual = source === "manual";
  const slotApplies = source === "inverter_slot";
  const differs = slotApplies && mt !== null && i.target !== null && Math.round(mt) !== Math.round(i.target);
  const manual: ManualModel = {
    targetPct: mt,
    targetText,
    finishText,
    finishNote,
    inUse: inUseManual,
    note: inUseManual ? COPY.settings.manualNoSlot : slotApplies ? `${COPY.settings.manualSpare} ${COPY.settings.manualIgnoredToday}` : COPY.settings.manualSpare,
    whyDifferent: differs ? F.whyDifferent(Math.round(i.target as number), win.slotNo, targetText) : null,
    summary: F.manualSummary(targetText, finishText, finishNote),
    title: inUseManual ? COPY.settings.manualTitleInUse : COPY.settings.manualTitleSpare,
  };

  const chip =
    who === "inverter" ? (source === "inverter_slot" && win.slotNo !== null ? `${COPY.inUse.chip.inverter} (slot ${win.slotNo})` : COPY.inUse.chip.inverter)
    : who === "unknown" ? COPY.inUse.chip.unknown
    : COPY.inUse.chip.gentle;

  // ---- the rows
  const rows: InUseRow[] = [];
  // the target comes from the inverter's slot when the window does and the words say "your configured target" (the sensors and the table both read the slot)
  const fromSlot = source === "inverter_slot" && win.slotNo !== null && (i.targetWords === COPY.targetSub.table || i.targetWords === BASIS_WORDS["CONFIGURED"]);
  rows.push({ key: "control", label: COPY.inUse.labels.control, value: who === "inverter" ? COPY.inUse.control.inverter : who === "gentle_auto" ? COPY.inUse.control.auto : who === "gentle_manual" ? COPY.inUse.control.manual : COPY.inUse.control.unknown, kind: null, note: null, na: who === "unknown" });
  rows.push(windowRow(inp, win, source));
  rows.push(
    i.target === null || i.target <= 0
      ? { key: "chargesTo", label: COPY.inUse.labels.chargesTo, value: COPY.inUse.notSet, kind: null, note: i.target === 0 ? COPY.targetSub.zero : COPY.targetSub.none, na: true }
      : { key: "chargesTo", label: COPY.inUse.labels.chargesTo, value: `${Math.round(i.target)} %`, kind: "Setting", note: F.chargesToNote(fromSlot ? `your configured target, from ${F.slotName(win.slotNo as number)}` : i.targetWords), na: false },
  );
  rows.push(
    inp.socPct === null
      ? { key: "level", label: COPY.inUse.labels.level, value: COPY.inUse.notAvailable, kind: null, note: inp.telemetry.reason ? `${inp.telemetry.reason}.` : null, na: true }
      : { key: "level", label: COPY.inUse.labels.level, value: `${Math.round(inp.socPct)} %`, kind: "Measured", note: null, na: false },
  );
  if (inp.socPct !== null && i.target !== null && i.target > 0) {
    rows.push(
      energy === null
        ? { key: "toAdd", label: COPY.inUse.labels.toAdd, value: F.toAddDone, kind: null, note: null, na: true }
        : {
            key: "toAdd",
            label: COPY.inUse.labels.toAdd,
            value: F.toAddValue(energy.points, energy.gridKwh === null ? null : oneDecimal(energy.gridKwh)),
            kind: "Estimate",
            note: energy.batteryKwh === null ? null : F.toAddNote(oneDecimal(energy.batteryKwh)),
            na: false,
          },
    );
  }
  // requested and actual current, side by side
  const asking = who !== "inverter" && who !== "unknown" ? (inp.leaseActive === true && inp.commandedA !== null && inp.commandedA >= 5 ? inp.commandedA : inp.requestA) : null;
  rows.push(
    asking !== null
      ? { key: "requested", label: COPY.inUse.labels.requested, value: F.requestedValue(asking), kind: "Setting", note: F.requestedNote(who === "gentle_auto"), na: false }
      : { key: "requested", label: COPY.inUse.labels.requested, value: F.requestedNone, kind: null, note: who === "unknown" ? COPY.inUse.control.unknown : F.requestedNoneNote(limitA), na: true },
  );
  rows.push(
    !inp.telemetry.fresh || inp.chargeA === null
      ? { key: "actual", label: COPY.inUse.labels.actual, value: COPY.inUse.actualNotReporting, kind: null, note: COPY.inUse.actualNotReportingNote, na: true }
      : inp.chargeA >= 1
        ? { key: "actual", label: COPY.inUse.labels.actual, value: F.actualValue(Math.round(inp.chargeA)), kind: "Measured", note: null, na: false }
        : { key: "actual", label: COPY.inUse.labels.actual, value: COPY.inUse.actualNone, kind: null, note: COPY.inUse.actualNoneNote, na: true },
  );
  rows.push(finishRow(i, energy, a, wpa, eff));
  // the room for charging: the start check's headroom, only while the grid measurement can be trusted
  if (inp.importTrusted === true && inp.telemetry.fresh && inp.startHeadroomA !== null) {
    const kw = oneDecimal((gridWatts(inp.startHeadroomA, wpa) as number) / 1000);
    const limitW = inp.importCeilingHelperW ?? inp.importCeilingW;
    const limitKw = limitW === null ? null : String(limitW / 1000 === Math.round(limitW / 1000) ? limitW / 1000 : oneDecimal(limitW / 1000));
    rows.push({ key: "room", label: COPY.inUse.labels.room, value: F.roomValue(Math.round(inp.startHeadroomA), kw), kind: "Reported", note: [limitKw ? F.roomLimit(limitKw) : "", COPY.inUse.roomNote].filter(Boolean).join(" "), na: false });
  }
  if (i.rate) rows.push({ key: "rate", label: COPY.inUse.labels.rate, value: i.rate, kind: null, note: null, na: false });

  // ---- what you need to switch on automatic charging (decision D3: the calm strip no longer lists the readiness blockers, so this page says them)
  let switchOn: SwitchOn | null = null;
  if (inp.automation === false) {
    const items = (inp.blockers ?? []).map((b) => blockerWord(b, aiRaw, NEED_WORDS, NEED_PLAN_WORDS, BLOCKER_UNKNOWN));
    const unique = [...new Set(items)];
    if (inp.blockers === null) unique.push(COPY.inUse.switchOnUnreadable);
    if (unique.length === 0) unique.push(NEED_WORDS["AUTOMATION_DISABLED"] as string);
    switchOn = { lead: COPY.inUse.switchOnLead, items: unique };
  }

  return {
    visible: !LOUD.includes(i.state),
    who,
    source,
    slotNo: win.slotNo,
    chip,
    rows,
    switchOn,
    manual,
    plannedA: a,
    cost: costTile(i, energy, a, wpa),
    energy,
  };
}

/** The PLAN_WORDS table re-exported for the hero's not-ready line (one place for the words). */
export const planWord = (aiRaw: AutoInputs): string | null => (!aiRaw.ok ? PLAN_WORDS[aiRaw.code] ?? null : null);
