// The Tonight list (pure): ONE plain list of the night from 18:00 to 08:00, across midnight, built from the two days' step lists that the card already
// draws. Nothing new is read and nothing is invented: each row is a step of Today or Tomorrow with its own words, plus one more fact, who acts:
//   inverter  the inverter's own schedule (the cheap-rate window when ECCO is not set to start Gentle in it)
//   ecco      ECCO (Gentle when ECCO is set to start it or runs it now, an armed Free Power or Dump to Grid run)
//   you       the owner (an override he switched on, or a window that waits for him to start Gentle)
//   advice    only advice from Intelligence, never scheduled (listed apart, under its own heading)
//   unknown   the settings that say who starts Gentle cannot be read: said as "Not known", never as a plan
// Before 08:00 the night is the one in progress (it began at 18:00 yesterday); from 08:00 it is the coming night. A list that could not read every source says
// so instead of saying the night is quiet. No clock but the injected one; no call; no storage.
import { COPY, fill } from "../copy.ts";
import type { GentleStartRead, StepModel } from "./actions.ts";
import type { GridWindow } from "./schedule.ts";
import type { StrategyModel } from "./strategy.ts";
import { DAY_MIN, dayLabel, dayNumber, hhmm, localMinute } from "./time.ts";

export const NIGHT_START_MIN = 18 * 60;
export const NIGHT_END_MIN = 8 * 60;

export type Who = "inverter" | "ecco" | "you" | "advice" | "unknown";

export interface TonightRow {
  id: string;
  time: string;
  title: string;
  detail: string;
  tag: string | null;
  estimate: StepModel["estimate"];
  state: StepModel["state"];
  who: Who;
  whoWord: string;
  /** After midnight of the evening the night began on (the list draws one divider before the first of these). */
  afterMidnight: boolean;
  sortAbs: number;
}

export interface TonightModel {
  ready: boolean;
  notice: string | null;
  /** True before 08:00: the night in progress, not the coming one. */
  underway: boolean;
  eyebrow: string;
  range: string;
  /** The one sentence about who starts the Gentle charge; null when no window is listed. */
  actor: string | null;
  rows: TonightRow[];
  advice: TonightRow[];
  /** Said when the list is empty: "Nothing is planned" only when every source was read. */
  empty: string | null;
  footnote: string | null;
  /** The label of the date the divider names, or null when no row follows midnight. */
  dividerLabel: string | null;
}

const NOT_READY: TonightModel = {
  ready: false, notice: null, underway: false, eyebrow: "", range: "", actor: null, rows: [], advice: [], empty: null, footnote: null, dividerLabel: null,
};

/** Who acts in one step. A window step follows who starts the Gentle charge (or ECCO while a Gentle charge runs now). */
export function whoOf(s: StepModel, gentle: GentleStartRead, gentleRunning: boolean): Who {
  if (s.id === "export-event" || s.id === "dump-advice" || s.tag === COPY.plan.tagSuggested) return "advice";
  if (s.id.startsWith("ov-") || s.id === "export-hold") return "you";
  if (s.id === "free" || s.id === "dump" || s.id === "gentle-now") return "ecco";
  if (gentleRunning) return "ecco";
  return gentle.who;
}

/** The rows of a window that is open now (the window and when it closes), told as the inverter's own charge; "Not known" when the running flag cannot be read. */
export function openWindowRows(windows: readonly GridWindow[] | null, nowMinute: number, dn: number, flagUnreadable: boolean): TonightRow[] {
  const out: TonightRow[] = [];
  for (const w of windows ?? []) {
    if (w.whole || !((nowMinute - w.startMin + DAY_MIN) % DAY_MIN < w.lengthMin)) continue;
    const who: Who = flagUnreadable ? "unknown" : "inverter";
    const base = { tag: null, estimate: null, who, whoWord: COPY.tonight.who[who], afterMidnight: true };
    out.push({ ...base, id: "win-now", time: COPY.plan.stepNowTime, title: COPY.tonight.windowOpenNow, detail: flagUnreadable ? COPY.tonight.windowOpenNowUnknown : COPY.tonight.windowOpenNowDetail, state: "now", sortAbs: dn * DAY_MIN + nowMinute });
    // it closes later this morning when its end is still ahead of now (a window that closes after 08:00 is not part of this night)
    const closeMin = w.endMin;
    if (closeMin > nowMinute && closeMin <= NIGHT_END_MIN) out.push({ ...base, id: `win-close-${closeMin}`, time: hhmm(closeMin), title: COPY.plan.cheapWindowCloses, detail: COPY.plan.cheapWindowClosesDetail, state: "planned", sortAbs: dn * DAY_MIN + closeMin });
  }
  return out;
}

export function buildTonight(m: StrategyModel): TonightModel {
  if (!m.ready || !m.today || !m.tomorrow || !m.tz) return { ...NOT_READY, notice: m.notice ?? COPY.notes.noClock };
  const today = m.today;
  const dn = dayNumber(today.key);
  if (dn === null) return { ...NOT_READY, notice: COPY.notes.noClock };
  const nowMinute = localMinute(m.nowMs, m.tz);
  const underway = nowMinute < NIGHT_END_MIN;
  const fromAbs = (underway ? dn - 1 : dn) * DAY_MIN + NIGHT_START_MIN;
  const toAbs = (underway ? dn : dn + 1) * DAY_MIN + NIGHT_END_MIN;
  const midnight = (underway ? dn : dn + 1) * DAY_MIN;
  const gentleRunning = today.activity === "gentle";
  const gentle = today.gentle;
  const pool: StepModel[] = underway ? today.steps : [...today.steps, ...m.tomorrow.steps];
  const chosen = pool.filter((s) => (s.state === "now" ? true : s.sortAbs >= fromAbs && s.sortAbs < toAbs)).sort((a, b) => a.sortAbs - b.sortAbs);
  const all: TonightRow[] = chosen.map((s) => {
    const who = whoOf(s, gentle, gentleRunning);
    return {
      id: s.id,
      time: s.time,
      title: s.title,
      detail: s.detail,
      tag: s.tag,
      estimate: s.estimate,
      state: s.state,
      who,
      whoWord: COPY.tonight.who[who],
      afterMidnight: s.state !== "now" && s.sortAbs >= midnight,
      sortAbs: s.sortAbs,
    };
  });
  const rows = all.filter((r) => r.who !== "advice");
  // when ECCO's nightly start is due, only while ECCO is the one set to start Gentle and the moment is still ahead (a past one says nothing about whether the ask happened)
  const ask = m.nightlyAsk;
  const nowAbs = dn * DAY_MIN + nowMinute;
  if (ask && gentle.who === "ecco" && !gentleRunning && ask.abs > nowAbs && ask.abs >= fromAbs && ask.abs < toAbs) {
    rows.push({ id: "nightly-ask", time: ask.clock, title: COPY.tonight.ask, detail: COPY.tonight.askDetail, tag: null, estimate: null, state: "planned", who: "ecco", whoWord: COPY.tonight.who.ecco, afterMidnight: ask.abs >= midnight, sortAbs: ask.abs });
  }
  // a cheap-rate window that is open now and that no step names (its opening is over and Gentle is not running): the inverter is charging in it, so the night is not quiet
  if (underway && !gentleRunning && !rows.some((r) => r.id.startsWith("win-"))) rows.push(...openWindowRows(m.windows, nowMinute, dn, today.activity === "unknown"));
  rows.sort((a, b) => a.sortAbs - b.sortAbs);
  const advice = all.filter((r) => r.who === "advice");
  // the sentence about who starts Gentle speaks of a window that has not opened yet: said only for the coming night, never while the night is under way
  const hasWindow = !underway && rows.some((r) => r.id.startsWith("win-"));
  const footnote = today.stepsFootnote;
  const eveningKey = m.todayKey;
  const date = eveningKey ? dayLabel(eveningKey) : "";
  const afterKey = m.tomorrowKey;
  const dividerLabel = !underway && rows.some((r) => r.afterMidnight) && afterKey ? fill(COPY.tonight.afterMidnight, { date: dayLabel(afterKey) }) : null;
  let empty: string | null = null;
  if (rows.length === 0) empty = footnote ? COPY.tonight.emptyUnreadable : COPY.tonight.empty;
  return {
    ready: true,
    notice: null,
    underway,
    eyebrow: fill(underway ? COPY.tonight.eyebrowUnderway : COPY.tonight.eyebrow, { date }),
    range: underway ? COPY.tonight.rangeUnderway : COPY.tonight.range,
    actor: hasWindow ? COPY.plan.who.detail[gentle.why] : null,
    rows,
    advice,
    empty,
    footnote,
    dividerLabel,
  };
}
