// The Exporting card's view model (pure): the session view model of the kit in, the words and figures of the master card out. Every number
// on screen comes from a function here or in the kit, each with a unit test; an unreadable source prints "--" or says so, never a digit.
import { attention } from "../../../ecco-design/src/attention.ts";
import type { AttentionIds } from "../../../ecco-design/src/attention.ts";
import { readNumber, readOn } from "../../../ecco-design/src/read.ts";
import { heldPieces } from "../../../ecco-session-kit/src/deck.ts";
import { durText, fill, kwText, pctText } from "../../../ecco-session-kit/src/format.ts";
import type { SessionState, StatesLike } from "../../../ecco-session-kit/src/types.ts";
import type { SessionVM } from "../../../ecco-session-kit/src/vm.ts";
import type { ExportingConfig } from "../config.ts";
import { DECK, FIGURES, NOT_READY, PILL } from "../copy.ts";
import { energyView } from "./energy.ts";
import { limitsView, readLimits } from "./limits.ts";
import type { LimitsView } from "./limits.ts";
import { EXPORT_HOLD_ID, reserveView } from "./reserve.ts";
import type { ReserveView } from "./reserve.ts";

export type KindWord = "Measured" | "Reported" | "Setting" | "Estimate";

export interface FigureRow {
  key: "battery" | "stop" | "power" | "timeLeft" | "actual" | "energy" | "worth" | "lastEnded";
  label: string;
  /** What is printed: "52 %", "about 2.1 kWh", "--". */
  text: string;
  /** The kind label beside the number (plain small italic text), when it is not a plain fact. */
  kind: KindWord | null;
  /** The data-state of the value: only an estimate is marked on the number itself. */
  state: "known" | "estimate" | "unknown";
  /** A short clause after the kind ("meter reading"), or null. */
  note: string | null;
}

export interface ExportView {
  state: SessionState;
  /** The pill: a state word, or "Armed" while idle and armed. */
  pill: string;
  headline: string;
  detail: string[];
  /** The short reserve sentence of the idle head: shown only while the card is closed (the body has the full line). null for every other state. */
  reserveShort: string | null;
  figures: FigureRow[];
  /** While running: the battery level against the stop level and your reserve, for the level bar. null when the level or the stop level cannot be read. */
  bar: { level: number; stop: number; reserve: number | null; aria: string } | null;
  reserve: ReserveView;
  /** The export limits the dongle holds and the export power cap, read-only, for the sources the card was given; null when it was given none or the state cannot be read (nothing is drawn). */
  limits: LimitsView | null;
  /** The shared attention rule, or a state that is armed, scheduled, running, held or failed: the card opens by itself. */
  autoOpen: boolean;
  /** A running session and a failed one keep the card open whatever the owner tapped. */
  forcedOpen: boolean;
  /** HA7: the shared attention rule alone (any item of the exporting scope that opens the card: held, starting, scheduled, ending, a failure, a recovery not settled, a state that cannot be read). */
  attentionOpen: boolean;
}

const row = (key: FigureRow["key"], label: string, text: string, kind: KindWord | null, state: FigureRow["state"], note: string | null = null): FigureRow => ({ key, label, text, kind, state, note });
const none = (t: string): FigureRow["state"] => (t === "--" ? "unknown" : "known");

/** The actual export in watts (max(0, -grid)): the grid power is positive import, so export is negative. null when the meter or the telemetry cannot be trusted. */
export function actualExportW(states: StatesLike, cfg: ExportingConfig): number | null {
  const s = cfg.sources ?? {};
  if (s.telemetry_online && readOn(states, s.telemetry_online) !== true) return null;
  const grid = readNumber(states, s.grid_power);
  return grid === null ? null : Math.max(0, -grid);
}

export function buildExportView(cfg: ExportingConfig, states: StatesLike, session: SessionVM): ExportView {
  const s = cfg.sources ?? {};
  const state = session.state;
  const sched = session.schedule;

  // ---- the words (UI_SPEC 3.4.1, verbatim) ----
  let headline: string;
  const detail: string[] = [];
  switch (state) {
    case "planned":
      headline = fill(DECK.plannedHeadline, { when: sched.startText, kw: kwText(sched.powerW), stop: pctText(sched.stopSoc), dur: durText(sched.durationMin) });
      detail.push(sched.startsIn ? fill(DECK.plannedDetail, { t: sched.startsIn }) : DECK.plannedStarting);
      break;
    case "running": {
      const left = session.countdown;   // K1 (F5): an unknown time left drops the clause, it never prints "-- left."
      const end = session.endsClock ?? "";
      const common = { level: pctText(session.batterySoc), stop: pctText(session.latchedStopSoc), left: left ?? "", end };
      if (session.latchedPowerW === null) {
        headline = fill(left ? DECK.runningHeadlineNoTarget : DECK.runningHeadlineNoTargetNoLeft, common);
        detail.push(DECK.runningTargetMissing);
      } else headline = fill(left ? DECK.runningHeadline : DECK.runningHeadlineNoLeft, { ...common, kw: kwText(session.latchedPowerW) });
      // the end time has passed (no time left): say when it was due, as the Free Power headline does; no end time known, no clause
      if (!left && end) headline += ` ${fill(DECK.runningLate, { end })}`;
      detail.push(DECK.runningDetail);
      const actual = actualExportW(states, cfg);
      if (actual !== null) detail.push(fill(DECK.runningActual, { kw: kwText(actual) }));
      break;
    }
    case "held": {
      const h = heldPieces(session);
      headline = fill(DECK.heldHeadline, { reason: h.reason });
      detail.push(DECK.heldDetail, ...h.extra);
      break;
    }
    case "stopped":
      headline = fill(DECK.stoppedHeadline, { why: session.lastEnd.words ?? "ended" });
      detail.push(DECK.stoppedDetail);
      break;
    case "needs_you":
      headline = DECK.needsYouHeadline;
      detail.push(DECK.needsYouDetail);
      if (session.failureLine) detail.push(session.failureLine);
      break;
    case "unknown":
      headline = DECK.unknownHeadline;
      detail.push(DECK.unknownDetail);
      break;
    default:
      headline = DECK.idleHeadline;
      detail.push(DECK.idleDetail);
      // UI5: an idle card whose start would not go through says so (the pill reads Not ready, never Ready)
      if (!session.startable && session.startOffWhy) detail.push(fill(NOT_READY.detail, { why: session.startOffWhy }));
      if (session.lastEnd.kind === "normal" && session.lastEnd.words) detail.push(fill(DECK.idleLastEnded, { why: session.lastEnd.words }));
  }

  // ---- the figures ----
  const figures: FigureRow[] = [];
  const reserve = reserveView(states);
  const limits = state !== "needs_you" && state !== "unknown" ? limitsView(readLimits(states, s)) : null;
  if (state !== "needs_you" && state !== "unknown") {
    const running = state === "running";
    const stopField = session.fields.find((f) => f.key === "stop_soc");
    const stopPct = running ? session.latchedStopSoc : stopField?.value ?? null;
    const level = session.batterySoc;
    figures.push(row("battery", FIGURES.batteryNow, pctText(level), "Measured", none(pctText(level))));
    if (running) {
      figures.push(row("stop", FIGURES.stopLevel, pctText(session.latchedStopSoc), "Reported", none(pctText(session.latchedStopSoc))));
      const power = session.latchedPowerW === null ? "--" : kwText(session.latchedPowerW);
      figures.push(row("power", FIGURES.exportPower, power, "Reported", none(power), power === "--" ? DECK.runningTargetMissing : null));
      figures.push(row("timeLeft", FIGURES.timeLeft, session.countdown ?? "--", "Reported", session.countdown === null ? "unknown" : "known"));
      const actual = actualExportW(states, cfg);
      const text = actual === null ? "--" : kwText(actual);
      figures.push(row("actual", FIGURES.actualExport, text, "Measured", none(text), FIGURES.meterReading));
    }
    const energy = energyView(level, stopPct, readNumber(states, s.battery_capacity), readNumber(states, s.round_trip), readNumber(states, s.export_rate));
    figures.push(row("energy", FIGURES.energyToStop, energy.kwh === null ? "--" : energy.kwhText, "Estimate", energy.kwh === null ? "unknown" : "estimate", energy.kwh === null ? FIGURES.noEnergy : null));
    if (energy.kwh !== null) {
      figures.push(
        energy.gbpText === null
          ? row("worth", FIGURES.worth, "--", "Estimate", "unknown", FIGURES.noRate)
          : row("worth", FIGURES.worth, energy.gbpText, "Estimate", "estimate", FIGURES.worthNote),
      );
    }
    if (!running && session.lastEnd.words) figures.push(row("lastEnded", FIGURES.lastEnded, session.lastEnd.words, "Reported", "known"));
  }

  // ---- the level bar (running only): numbers it draws are the ones above, never invented ----
  const bar =
    state === "running" && session.batterySoc !== null && session.latchedStopSoc !== null
      ? {
          level: session.batterySoc,
          stop: session.latchedStopSoc,
          reserve: reserve.pct,
          aria: fill(FIGURES.barAria, { level: String(Math.round(session.batterySoc)), stop: String(Math.round(session.latchedStopSoc)) }) + (reserve.pct === null ? "" : fill(FIGURES.barAriaReserve, { res: String(Math.round(reserve.pct)) })),
        }
      : null;

  // ---- the attention rule: the shared function, plus the card's own state ----
  const ids: AttentionIds = { plan_export_hold: EXPORT_HOLD_ID };
  if (s.recovery_latch) ids.recovery_latch = s.recovery_latch;
  if (s.export_control_state) ids.export_control_state = s.export_control_state;
  if (s.dump_recovery_state) ids.dump_recovery_state = s.dump_recovery_state;
  const att = attention(states, { ids });
  const autoOpen = att.open.exporting || session.armed || ["planned", "running", "held", "needs_you", "stopped"].includes(state);
  return {
    state,
    reserveShort: state === "idle" ? DECK.idleReserve : null,
    pill: state === "idle" ? (session.armed ? PILL.armed : session.startable ? PILL.idle : PILL.idleNotReady) : PILL[state],
    headline,
    detail,
    figures,
    bar,
    reserve,
    limits,
    autoOpen,
    forcedOpen: state === "running" || state === "needs_you",
    attentionOpen: att.open.exporting,
  };
}
