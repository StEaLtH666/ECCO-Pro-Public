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
import type { GridWindow, RunningRead } from "./schedule.ts";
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

/**
 * Who acts in one step. A window step follows who starts the Gentle charge; while a Gentle charge runs now it is ECCO's only for the window that contains now
 * (`openIds`: the step ids of that window), so a later window still says who will start it. `openIds` null means every window step (the old rule, kept for callers
 * that do not know the windows).
 */
export function whoOf(s: StepModel, gentle: GentleStartRead, gentleRunning: boolean, openIds: ReadonlySet<string> | null = null): Who {
  if (s.id === "export-event" || s.id === "dump-advice" || s.tag === COPY.plan.tagSuggested) return "advice";
  if (s.id.startsWith("ov-") || s.id === "export-hold") return "you";
  if (s.id === "free" || s.id === "dump" || s.id === "gentle-now" || s.id === "free-now" || s.id === "dump-now") return "ecco";
  if (gentleRunning && (openIds === null || !s.id.startsWith("win-") || openIds.has(s.id))) return "ecco";
  return gentle.who;
}

/** The cheap-rate windows that contain this minute (a table that fills the day has none: it names no window). */
export function openWindowsAt(windows: readonly GridWindow[] | null, nowMinute: number): GridWindow[] {
  return (windows ?? []).filter((w) => !w.whole && (nowMinute - w.startMin + DAY_MIN) % DAY_MIN < w.lengthMin);
}

/** The ids the day steps give to the opening and the closing of a window. */
const stepIdsOf = (w: GridWindow): string[] => [`win-open-${w.startMin}`, `win-close-${w.endMin}`];

/** A Free Power or Dump to Grid run that is on now, whether or not an armed schedule exists for it (a run started by hand has no step of its own). */
export function sessionNowRows(running: RunningRead | null, nowAbs: number): TonightRow[] {
  const out: TonightRow[] = [];
  for (const [kind, id, title] of [["free_power", "free-now", COPY.tonight.freeNow], ["dump", "dump-now", COPY.tonight.dumpNow]] as const) {
    if (!running || !running.on.includes(kind)) continue;
    out.push({ id, time: COPY.plan.stepNowTime, title, detail: COPY.tonight.sessionNowDetail, tag: null, estimate: null, state: "now", who: "ecco", whoWord: COPY.tonight.who.ecco, afterMidnight: false, sortAbs: nowAbs });
  }
  return out;
}

/**
 * The rows of the cheap-rate windows that are open now (the window, and when it closes while that falls in this night), told as the inverter's own charge;
 * "Not known" when the running flags cannot be read. The close is worked out across midnight from the minutes left in the window.
 */
export function openWindowRows(open: readonly GridWindow[], nowMinute: number, nowAbs: number, toAbs: number, midnight: number, flagUnreadable: boolean): TonightRow[] {
  const out: TonightRow[] = [];
  for (const w of open) {
    const who: Who = flagUnreadable ? "unknown" : "inverter";
    const base = { tag: null, estimate: null, who, whoWord: COPY.tonight.who[who] };
    out.push({ ...base, id: "win-now", time: COPY.plan.stepNowTime, title: COPY.tonight.windowOpenNow, detail: flagUnreadable ? COPY.tonight.windowOpenNowUnknown : COPY.tonight.windowOpenNowDetail, state: "now", afterMidnight: false, sortAbs: nowAbs });
    const closeAbs = nowAbs + (w.lengthMin - ((nowMinute - w.startMin + DAY_MIN) % DAY_MIN));
    // a window that closes at 08:00 or later is not part of this night (the night is 18:00 up to, not including, 08:00: the same edge as the day steps use)
    if (closeAbs < toAbs) out.push({ ...base, id: `win-close-${w.endMin}`, time: hhmm(w.endMin), title: COPY.plan.cheapWindowCloses, detail: COPY.plan.cheapWindowClosesDetail, state: "planned", afterMidnight: closeAbs >= midnight, sortAbs: closeAbs });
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
  const gentleRunning = today.activity === "gentle" || (m.running !== null && m.running.on.includes("gentle"));
  const gentle = today.gentle;
  const nowAbs = dn * DAY_MIN + nowMinute;
  // the running flags: a session that is on, or a flag that cannot be read, is a fact about the night even when no step names it
  const running = m.running;
  const sessionsOn = running ? running.on.filter((k) => k !== "gentle") : [];
  const flagGap = running === null || running.notSetUp || running.unreadable.length > 0;
  const open = openWindowsAt(m.windows, nowMinute);
  const openIds = new Set(open.flatMap(stepIdsOf));
  const pool: StepModel[] = underway ? today.steps : [...today.steps, ...m.tomorrow.steps];
  const chosen = pool.filter((s) => (s.state === "now" ? true : s.sortAbs >= fromAbs && s.sortAbs < toAbs)).sort((a, b) => a.sortAbs - b.sortAbs);
  const all: TonightRow[] = chosen.map((s) => {
    const who = whoOf(s, gentle, gentleRunning, openIds);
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
  let rows = all.filter((r) => r.who !== "advice");
  // when ECCO's nightly start is due, only while ECCO is the one set to start Gentle and the moment is still ahead (a past one says nothing about whether the ask happened)
  const ask = m.nightlyAsk;
  if (ask && gentle.who === "ecco" && !gentleRunning && ask.abs > nowAbs && ask.abs >= fromAbs && ask.abs < toAbs) {
    rows.push({ id: "nightly-ask", time: ask.clock, title: COPY.tonight.ask, detail: COPY.tonight.askDetail, tag: null, estimate: null, state: "planned", who: "ecco", whoWord: COPY.tonight.who.ecco, afterMidnight: ask.abs >= midnight, sortAbs: ask.abs });
  }
  // a Free Power or Dump to Grid run that is on now (armed or started by hand) is its own row: the night is not quiet and the inverter is not on its own schedule
  rows.push(...sessionNowRows(running, nowAbs));
  // a cheap-rate window that is open now while Gentle is not running (any time of the night, also one that opened before midnight): the day steps drop it, and the close step they
  // keep would promise that original settings are put back for a charge that is not running, so both are replaced by the inverter's own rows. While a Free Power or Dump to Grid run
  // is on, the inverter is not simply following its schedule: no such sentence is said.
  const inNight = nowAbs >= fromAbs && nowAbs < toAbs;
  if (!gentleRunning && inNight && open.length > 0) {
    rows = rows.filter((r) => !openIds.has(r.id));
    if (sessionsOn.length === 0) rows.push(...openWindowRows(open, nowMinute, nowAbs, toAbs, midnight, flagGap));
  }
  rows.sort((a, b) => a.sortAbs - b.sortAbs);
  const advice = all.filter((r) => r.who === "advice");
  // the sentence about who starts Gentle speaks of a window that has not opened yet: said only for the coming night, never while the night is under way
  const hasWindow = !underway && rows.some((r) => r.id.startsWith("win-open") && r.state === "planned");
  // a running flag that cannot be read (or is not set up) means a run could be missing from the list: said, never a quiet night
  const footnote = today.stepsFootnote ?? (flagGap ? COPY.plan.cannotListAll : null);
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
