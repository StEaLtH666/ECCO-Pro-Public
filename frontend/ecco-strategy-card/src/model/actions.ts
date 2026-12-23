// Planned actions (pure): the 24 hour lanes and the step list of one day, built from what ECCO has actually been told about (data map D04):
//   * the Grid slot of the six inverter time slots (the cheap-rate window, every night: the inverter's own schedule). It is called a Gentle charge
//     only as far as the Gentle automation switch, the unattended setting, the readiness verdict and the nightly start automation say ECCO will
//     start Gentle in it; an input that cannot be read says "not known";
//   * an armed Free Power schedule and an armed Dump to Grid schedule;
//   * a Saving Session export or a Dump to Grid suggestion from Intelligence, always marked "suggested, not scheduled";
//   * Hold battery, Skip tonight and Prepare for power cut ONLY while the owner has one running (Intelligence never proposes them, G9).
// Solid is real, hatched is planned; a lane that is empty says "Nothing planned" or "Nothing armed" ONLY when every source of that lane
// was read, otherwise "Cannot be read". Nothing here is invented: no start time of a run (none is published), no finish time.
import { fmtDuration, fmtKw } from "../../../ecco-design/src/honest.ts";
import { readEntity, readOn, readText } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";
import { COPY, fill } from "../copy.ts";
import type { StrategyConfig } from "../config.ts";
import { DAY_MIN, absMinute, clipToDay, dayLabel, hhmm, localStamp, pct } from "./time.ts";
import type { Clip } from "./time.ts";
import { adviceNumber } from "./intel.ts";
import type { IntelRead } from "./intel.ts";
import { readOverrides, readRunning, readSchedule, readWindows } from "./schedule.ts";
import type { ArmedEvent, GridWindow, OverridesRead, RunningRead, ScheduleRead, WindowsRead } from "./schedule.ts";
import type { SunCurve } from "./sun.ts";

export interface DayCtx {
  which: "today" | "tomorrow";
  key: string;
  /** Day number of the day this dock shows. */
  dn: number;
  nowMs: number;
  /** The absolute wall-clock minute of now (day number of today times 1440 plus the minute). */
  nowAbs: number;
  nowMinute: number;
  tz: string;
}

export interface ExportSuggestion {
  startAbs: number;
  lengthMin: number;
  startMinute: number;
  endMinute: number;
  kwh: number | null;
}
export interface DumpSuggestion {
  kwh: number | null;
  stopPct: number | null;
}
export interface Sources {
  windows: WindowsRead;
  /** Who starts tonight's Gentle charge in the window (the inverter alone, ECCO, you), or that this cannot be told. */
  gentleStart: GentleStartRead;
  free: ScheduleRead;
  dump: ScheduleRead;
  overrides: OverridesRead;
  running: RunningRead;
  exportEvent: ExportSuggestion | null;
  dumpAdvice: DumpSuggestion | null;
  /** The export-hold sensor: true held, false clear, null unreadable or not set up. */
  exportHold: boolean | null;
}

function suggestionsOf(intel: IntelRead, tz: string): { exportEvent: ExportSuggestion | null; dumpAdvice: DumpSuggestion | null } {
  let exportEvent: ExportSuggestion | null = null;
  let dumpAdvice: DumpSuggestion | null = null;
  const ex = intel.items.export_event;
  if (ex.status === "OK" && ex.advice && ex.advice.export_advised === true) {
    const ev = ex.advice.event;
    const st = ev && typeof ev === "object" ? (ev as Record<string, unknown>) : null;
    const a = st && typeof st.start === "string" ? Date.parse(st.start) : NaN;
    const b = st && typeof st.end === "string" ? Date.parse(st.end) : NaN;
    if (Number.isFinite(a) && Number.isFinite(b) && b > a) {
      const sa = localStamp(a, tz);
      const sb = localStamp(b, tz);
      const startAbs = absMinute(sa.key, sa.minute);
      const endAbs = absMinute(sb.key, sb.minute);
      if (startAbs !== null && endAbs !== null && endAbs > startAbs) {
        exportEvent = { startAbs, lengthMin: endAbs - startAbs, startMinute: sa.minute, endMinute: sb.minute, kwh: adviceNumber(ex, "export_kwh") };
      }
    }
  }
  const dg = intel.items.dump_to_grid;
  if (dg.status === "OK" && dg.advice && dg.advice.dump_advisable === true) {
    dumpAdvice = { kwh: adviceNumber(dg, "export_kwh"), stopPct: adviceNumber(dg, "stop_soc_pct") };
  }
  return { exportEvent, dumpAdvice };
}

// ---- who starts tonight's Gentle charge -----------------------------------------------------------------------------------------------

export type GentleWho = "ecco" | "you" | "inverter" | "unknown";
export type GentleWhy =
  | "ready"
  | "attended"
  | "pending"
  | "attended_pending"
  | "session_off"
  | "scheduler_off"
  | "automation_off"
  | "not_ready"
  | "not_ready_no_check"
  | "unreadable"
  | "not_set_up"
  | "conflict";
export interface GentleStartRead {
  who: GentleWho;
  why: GentleWhy;
}
export interface GentleStartIds {
  /** The owner's standing Gentle automation switch (on or off). */
  automation?: string;
  /** The owner's unattended decision (on or off). */
  unattended?: string;
  /** The readiness verdict: NOT_READY, ATTENDED_READY or UNATTENDED_READY. */
  readiness?: string;
  /** The nightly start automation (on or off). */
  scheduler?: string;
  /** The display twin of the readiness verdict (sensor.ecco_readiness_gentle_display): its attribute held names the readiness tokens that have been failing for less than 20 s (the re-read flicker). */
  readinessHeld?: string;
  /** The Gentle working figures (sensor.ecco_gentle_auto_inputs): their first words tell whether the cheap-rate window is open now. */
  autoInputs?: string;
}

const READINESS_WORDS: readonly string[] = ["NOT_READY", "ATTENDED_READY", "UNATTENDED_READY"];
const BLOCKER_TOKEN = /^[A-Z][A-Z0-9_]*$/;

/**
 * One blocker list of the readiness sensor (its attributes attended_blockers and unattended_blockers: comma separated tokens, NONE when nothing blocks).
 * null when the attribute is missing, empty, says the readiness cannot be read, or is not a list of tokens: nothing is guessed from it.
 */
function blockerList(attrs: Record<string, unknown>, key: string): string[] | null {
  const v = attrs[key];
  if (typeof v !== "string") return null;
  const t = v.trim();
  if (t === "" || t === "READINESS_UNREADABLE") return null;
  if (t === "NONE") return [];
  const parts = t.split(",").map((x) => x.trim());
  return parts.every((x) => BLOCKER_TOKEN.test(x) && x !== "READINESS_UNREADABLE") ? parts : null;
}

/** The only two readiness tokens that flip for a few seconds of every minute while the dongle re-reads the inverter settings (the display hold names them in the held attribute of the display twin). */
const HOLDABLE_TOKENS: readonly string[] = ["LIVE_NOT_MATCH", "URM_NOT_READY"];

/**
 * The readiness tokens the display twin says are held: failing for less than 20 s, so not yet a fault (its attribute held, comma separated). Only the two
 * flicker tokens count, whatever the attribute says. A twin that is missing, unreadable or has no held list means nothing is held: nothing is dropped.
 */
function heldTokens(states: States, id: string | undefined): string[] {
  if (!id) return [];
  const r = readEntity(states, id);
  if (r.status !== "ok") return [];
  const v = r.attrs.held;
  if (typeof v !== "string") return [];
  return v.split(",").map((x) => x.trim()).filter((x) => HOLDABLE_TOKENS.includes(x));
}

/** True when the Gentle working figures say that no cheap-rate window is open now (and no manual pair is set): the plan is then not yet derivable, which is the normal state before a window opens. */
function windowNotOpenYet(states: States, id: string | undefined): boolean {
  const t = id ? readText(states, id) : null;
  if (t === null) return false;
  const f = t.split(";");
  return f[0] === "BAD" && f[1] === "WINDOW_UNDERIVABLE";
}

/**
 * Who starts the charge in the cheap-rate window, from what the Gentle settings say now (pure). ECCO is named only when the automation switch is
 * on, the nightly start automation is on, and the readiness says a scheduled start can go through, or says so but for the one thing that cannot be
 * true before the window opens: the plan needs a window that contains now, so before every window the verdict reads NOT_READY with the plan the only
 * blocker. That case is worded as a check at the opening ("ECCO checks when the window opens"), never as a certainty. Any other blocker says not
 * ready now (ECCO checks again at the opening, said only while the nightly start automation is on: without it nothing checks and no check is promised).
 * The two readiness tokens that flip for about 5 s of every minute (the dongle re-reading the inverter settings) are ignored while the display twin says they
 * have not been failing for 20 s, so the answer does not flicker. A switch that is off says ECCO will not start it. A missing, unreadable or unrecognised input, a
 * readiness without its blocker lists, or two inputs that contradict each other say "not known". Nothing here is a plan: it is what the settings say
 * now, and the lines that print it say "if it is still ready then" or "checks when the window opens".
 */
export function readGentleStart(states: States, ids: GentleStartIds): GentleStartRead {
  const unknown = (why: "unreadable" | "not_set_up" | "conflict"): GentleStartRead => ({ who: "unknown", why });
  if (!ids.automation) return unknown("not_set_up");
  const automation = readOn(states, ids.automation);
  if (automation === null) return unknown("unreadable");
  if (automation === false) return { who: "inverter", why: "automation_off" };
  if (!ids.readiness) return unknown("not_set_up");
  const rd = readEntity(states, ids.readiness);
  let verdict = rd.status === "ok" ? rd.state : null;
  if (verdict === null || !READINESS_WORDS.includes(verdict)) return unknown("unreadable");
  // a scheduled start also needs the nightly start automation to exist and be on: said (or "not known") before any ECCO or "needs you" answer
  const scheduler = (): GentleStartRead | null => {
    if (!ids.scheduler) return unknown("not_set_up");
    const on = readOn(states, ids.scheduler);
    if (on === null) return unknown("unreadable");
    return on === false ? { who: "you", why: "scheduler_off" } : null;
  };
  if (verdict === "NOT_READY") {
    // The real house reads NOT_READY before every window (the plan needs a window that contains now), so the verdict alone says nothing: the two blocker
    // lists do. A scheduled start needs the unattended list clear, or the attended list clear while the commissioning session is on (then it is not a blocker).
    const attendedRaw = blockerList(rd.attrs, "attended_blockers");
    const unattendedRaw = blockerList(rd.attrs, "unattended_blockers");
    if (attendedRaw === null || unattendedRaw === null) return unknown("unreadable");
    // The flicker: for about 5 s of every minute the live comparison fails (the dongle re-reads the inverter settings), so LIVE_NOT_MATCH and URM_NOT_READY join
    // both lists. The display twin names the tokens that have been failing for under 20 s: only those are dropped here, so the answer does not change for those seconds.
    const held = heldTokens(states, ids.readinessHeld);
    const attended = attendedRaw.filter((x) => !held.includes(x));
    const unattended = unattendedRaw.filter((x) => !held.includes(x));
    // when dropping the held tokens empties a list, the verdict is the ready one (the same rule as the display twin): unattended first, then attended
    if (unattendedRaw.length > 0 && unattended.length === 0) verdict = "UNATTENDED_READY";
    else if (attendedRaw.length > 0 && attended.length === 0) verdict = "ATTENDED_READY";
    else {
      const early = windowNotOpenYet(states, ids.autoInputs);
      const real = (list: readonly string[]): string[] => (early ? list.filter((x) => x !== "PLAN_INVALID") : [...list]);
      const sessionOn = !attended.includes("OWNER_NOT_PRESENT");
      const unattendedReal = real(unattended);
      const attendedReal = real(attended);
      if (unattendedReal.length === 0 || (sessionOn && attendedReal.length === 0)) {
        const blocked = scheduler();
        if (blocked) return blocked;
        return { who: "ecco", why: unattendedReal.length === 0 ? "pending" : "attended_pending" };
      }
      // only the commissioning session is missing: switching it on would let the scheduled start through
      if (!sessionOn && attendedReal.every((x) => x === "OWNER_NOT_PRESENT")) return scheduler() ?? { who: "you", why: "session_off" };
      // a real fault: ECCO checks again at the opening only if the nightly start automation is there and on, so without it nothing is said about a check
      return { who: "inverter", why: scheduler() === null ? "not_ready" : "not_ready_no_check" };
    }
  }
  const allowed = ids.unattended ? readOn(states, ids.unattended) : null;
  const blocked = scheduler();
  if (blocked) return blocked;
  if (verdict === "ATTENDED_READY") return { who: "ecco", why: "attended" };
  // unattended ready cannot hold while the unattended setting is off or unreadable: the two disagree, so nothing is promised
  if (!ids.unattended) return unknown("not_set_up");
  if (allowed === null) return unknown("unreadable");
  if (allowed === false) return unknown("conflict");
  return { who: "ecco", why: "ready" };
}

/** True when the line that says who starts the charge is printed under the headline: every case where ECCO is not simply "set to start it". */
export function saysWhoStarts(start: GentleStartRead): boolean {
  return !(start.who === "ecco" && (start.why === "ready" || start.why === "attended"));
}

export function readSources(states: States, cfg: StrategyConfig, intel: IntelRead, nowMs: number, tz: string): Sources {
  const e = cfg.entities;
  const holdText = e.plan_export_hold ? readText(states, e.plan_export_hold) : null;
  const sug = suggestionsOf(intel, tz);
  return {
    windows: readWindows(states, cfg.entity_prefix),
    gentleStart: readGentleStart(states, { automation: e.gentle_automation, unattended: e.gentle_unattended, readiness: e.gentle_readiness, scheduler: e.gentle_scheduler, autoInputs: e.gentle_auto_inputs, readinessHeld: e.gentle_readiness_held }),
    free: readSchedule(states, "free_power", { armed: e.free_power_armed, start: e.free_power_start, duration: e.free_power_duration, power: e.free_power_power }),
    dump: readSchedule(states, "dump", { armed: e.dump_armed, start: e.dump_start, duration: e.dump_duration, power: e.dump_power, stop: e.dump_stop_soc }),
    overrides: readOverrides(states, nowMs, tz),
    running: readRunning(states, { gentle: e.gentle_active, free_power: e.free_power_active, dump: e.dump_active }),
    exportEvent: sug.exportEvent,
    dumpAdvice: sug.dumpAdvice,
    exportHold: holdText === null ? null : holdText.toLowerCase() === "held" ? true : holdText.toLowerCase() === "clear" ? false : null,
  };
}

// ---- lanes ----------------------------------------------------------------------------------------------------------------------------

export type SegKind = "real" | "planned" | "past" | "suggested";
export interface LaneSeg {
  fromPct: number;
  toPct: number;
  kind: SegKind;
}
export type LaneKey = "cheap" | "gentle" | "free" | "dump";
export interface Lane {
  key: LaneKey;
  label: string;
  accent: "import" | "gentle" | "free" | "dump";
  segs: LaneSeg[];
  note: string;
  state: "ok" | "empty" | "unreadable";
}
export interface LanesModel {
  isToday: boolean;
  nowPct: number | null;
  axis: string[];
  lanes: Lane[];
  /** False when any lane could not be fully read (a footnote says the list may be incomplete). */
  allReadable: boolean;
  sun: SunCurve | null;
}

const kw = (w: number | null): string | null => (w === null ? null : fmtKw(w).text);
const dur = (m: number): string => fmtDuration(m).text;

function windowClips(w: GridWindow, dn: number): Clip[] {
  if (w.whole) return [{ from: 0, to: DAY_MIN, fromBefore: false, toAfter: false }];
  const out: Clip[] = [];
  for (const d of [dn - 1, dn]) {
    const c = clipToDay(d * DAY_MIN + w.startMin, w.lengthMin, dn);
    if (c) out.push(c);
  }
  return out;
}

function segsFor(clips: readonly Clip[], ctx: DayCtx, running: boolean, kindWhenPlanned: SegKind = "planned"): { segs: LaneSeg[]; runningInside: boolean } {
  const segs: LaneSeg[] = [];
  let inside = false;
  for (const c of clips) {
    const n = ctx.nowMinute;
    if (ctx.which === "today") {
      if (running && n >= c.from && n < c.to) {
        inside = true;
        if (n > c.from) segs.push({ fromPct: pct(c.from), toPct: pct(n), kind: "real" });
        segs.push({ fromPct: pct(n), toPct: pct(c.to), kind: kindWhenPlanned });
      } else if (c.to <= n) {
        segs.push({ fromPct: pct(c.from), toPct: pct(c.to), kind: "past" });
      } else {
        segs.push({ fromPct: pct(c.from), toPct: pct(c.to), kind: kindWhenPlanned });
      }
    } else {
      segs.push({ fromPct: pct(c.from), toPct: pct(c.to), kind: kindWhenPlanned });
    }
  }
  return { segs, runningInside: inside };
}

function windowText(windows: readonly GridWindow[]): { a: string; b: string }[] {
  return windows.map((w) => ({ a: hhmm(w.startMin), b: hhmm(w.endMin) }));
}

function armedNote(ev: ArmedEvent): string {
  const t = hhmm(ev.startMinute);
  const d = dur(ev.lengthMin);
  const p = kw(ev.powerW);
  if (ev.kind === "free_power") return p ? fill(COPY.plan.freeNote, { t, kw: p, dur: d }) : fill(COPY.plan.freeNoPower, { t, dur: d });
  if (p && ev.stopPct !== null) return fill(COPY.plan.dumpNote, { t, kw: p, stop: Math.round(ev.stopPct), dur: d });
  if (p) return fill(COPY.plan.dumpNoStop, { t, kw: p, dur: d });
  return fill(COPY.plan.dumpNoPower, { t, dur: d });
}

export function buildLanes(src: Sources, ctx: DayCtx, sun: SunCurve | null): LanesModel {
  const today = ctx.which === "today";
  const lanes: Lane[] = [];
  const gentleOn = src.running.on.includes("gentle");

  // cheap-rate slot (the table itself is real)
  if (src.windows.readable) {
    const w = src.windows.windows;
    const segs: LaneSeg[] = [];
    for (const win of w) for (const c of windowClips(win, ctx.dn)) segs.push({ fromPct: pct(c.from), toPct: pct(c.to), kind: "real" });
    const note = w.length === 0 ? COPY.plan.nothingPlanned : w.some((x) => x.whole) ? COPY.plan.cheapAll : windowText(w).map((x) => fill(COPY.plan.cheapNote, x)).join("; ");
    lanes.push({ key: "cheap", label: COPY.plan.lane.cheap, accent: "import", segs, note, state: w.length === 0 ? "empty" : "ok" });
  } else {
    lanes.push({ key: "cheap", label: COPY.plan.lane.cheap, accent: "import", segs: [], note: COPY.plan.cannotRead, state: "unreadable" });
  }

  // Gentle Charging: the window drawn as a plan only as far as the settings say ECCO starts Gentle in it. Solid up to now while it runs (a fact);
  // hatched while ECCO is set to start it; dotted while it needs you; nothing when the inverter charges by itself; "not known" when that cannot be told.
  if (src.windows.readable && !(today && src.running.unreadable.includes("gentle"))) {
    const w = src.windows.windows;
    const running = today && gentleOn;
    const start = src.gentleStart;
    const segs: LaneSeg[] = [];
    let note: string;
    let state: Lane["state"] = "ok";
    if (w.length === 0) {
      note = running ? COPY.plan.runningOutside : COPY.plan.nothingPlanned;
      state = running ? "ok" : "empty";
    } else if (running) {
      let inside = false;
      for (const win of w) {
        const r = segsFor(windowClips(win, ctx.dn), ctx, true);
        segs.push(...r.segs);
        inside = inside || r.runningInside;
      }
      const base = windowText(w).map((x) => fill(inside ? COPY.plan.windowRunning : COPY.plan.windowNote, x)).join("; ");
      note = inside ? base : COPY.plan.runningOutside;
    } else {
      const notes: string[] = [];
      let live = 0;
      for (const win of w) {
        const clips = windowClips(win, ctx.dn);
        const x = { a: hhmm(win.startMin), b: hhmm(win.endMin) };
        // a window that is already over today says nothing about ECCO's plan: it stays a dim bar with its neutral note
        if (today && clips.length > 0 && clips.every((c) => c.to <= ctx.nowMinute)) {
          segs.push(...segsFor(clips, ctx, false).segs);
          notes.push(fill(COPY.plan.windowNote, x));
          continue;
        }
        live += 1;
        if (start.who === "ecco" || start.who === "you") {
          segs.push(...segsFor(clips, ctx, false, start.who === "you" ? "suggested" : "planned").segs);
          // a window that is open now with no Gentle charge running is not promised again (ECCO was due to start it already): its neutral note
          const openNow = today && clips.some((c) => c.from <= ctx.nowMinute && ctx.nowMinute < c.to);
          notes.push(fill(openNow ? COPY.plan.windowNote : COPY.plan.who.lane[start.why], x));
        }
      }
      if (live > 0 && (start.who === "inverter" || start.who === "unknown")) notes.push(COPY.plan.who.lane[start.why]);
      if (live > 0) state = start.who === "unknown" ? "unreadable" : start.who === "inverter" ? "empty" : "ok";
      note = notes.join("; ");
    }
    lanes.push({ key: "gentle", label: COPY.plan.lane.gentle, accent: "gentle", segs, note, state });
  } else {
    lanes.push({ key: "gentle", label: COPY.plan.lane.gentle, accent: "gentle", segs: [], note: COPY.plan.cannotRead, state: "unreadable" });
  }

  // Free Power and Dump to Grid: an armed schedule, or a session that is running now
  for (const [key, read, kind, label, accent] of [
    ["free", src.free, "free_power", COPY.plan.lane.free, "free"],
    ["dump", src.dump, "dump", COPY.plan.lane.dump, "dump"],
  ] as const) {
    const running = today && src.running.on.includes(kind);
    const unreadableFlag = today && src.running.unreadable.includes(kind);
    if (!read.readable || unreadableFlag) {
      lanes.push({ key, label, accent, segs: [], note: COPY.plan.cannotRead, state: "unreadable" });
      continue;
    }
    const segs: LaneSeg[] = [];
    const notes: string[] = [];
    const ev = read.event;
    if (ev) {
      const clip = clipToDay(ev.startAbs, ev.lengthMin, ctx.dn);
      if (clip) {
        const endAbs = ev.startAbs + ev.lengthMin;
        const insideNow = today && running && ctx.nowAbs >= ev.startAbs && ctx.nowAbs < endAbs;
        if (insideNow) {
          if (ctx.nowMinute > clip.from) segs.push({ fromPct: pct(clip.from), toPct: pct(ctx.nowMinute), kind: "real" });
          segs.push({ fromPct: pct(ctx.nowMinute), toPct: pct(clip.to), kind: "planned" });
        } else if (today && endAbs <= ctx.nowAbs) segs.push({ fromPct: pct(clip.from), toPct: pct(clip.to), kind: "past" });
        else segs.push({ fromPct: pct(clip.from), toPct: pct(clip.to), kind: "planned" });
        notes.push(armedNote(ev));
      }
    }
    if (key === "dump" && src.exportEvent) {
      const clip = clipToDay(src.exportEvent.startAbs, src.exportEvent.lengthMin, ctx.dn);
      if (clip) {
        segs.push({ fromPct: pct(clip.from), toPct: pct(clip.to), kind: "suggested" });
        notes.push(fill(COPY.plan.suggestedNote, { a: hhmm(src.exportEvent.startMinute), b: hhmm(src.exportEvent.endMinute) }));
      }
    }
    if (running && segs.every((s) => s.kind !== "real")) notes.push(COPY.plan.runningManual);
    const empty = notes.length === 0;
    lanes.push({ key, label, accent, segs, note: empty ? COPY.plan.nothingArmed : notes.join("; "), state: empty ? "empty" : "ok" });
  }

  return {
    isToday: today,
    nowPct: today ? pct(ctx.nowMinute) : null,
    axis: ["00:00", "06:00", "12:00", "18:00", "24:00"],
    lanes,
    allReadable: lanes.every((l) => l.state !== "unreadable"),
    sun,
  };
}

// ---- the step list ------------------------------------------------------------------------------------------------------------------

export interface StepModel {
  id: string;
  time: string;
  title: string;
  detail: string;
  /** The estimate on the right of the row, with its kind label. */
  estimate: { text: string; kind: "Estimate" | "Forecast" } | null;
  state: "done" | "now" | "planned";
  tag: string | null;
  sortAbs: number;
}

export interface StepInputs {
  /** The Gentle package's own sentence (already in Production words), shown while Gentle runs. */
  gentleSentence: string | null;
  /** The target the Gentle charge will aim for, percent, when known. */
  gentleTargetPct: number | null;
  /** The grid energy Intelligence plans for the overnight charge, kWh (Tomorrow). */
  gridKwh: number | null;
}

const kwhText = (x: number): string => x.toFixed(1);

/** The title, the line and the tag of a window that has not opened yet, by who starts the charge in it. Only "ECCO is set to start Gentle" (or checks at the opening) is a Gentle step. */
function openWords(start: GentleStartRead, target: number | null): { title: string; detail: string; tag: string | null } {
  if (start.who === "ecco") {
    const w = COPY.plan.who;
    const lines: [string, string] = start.why === "attended" ? [w.openAttendedTarget, w.openAttendedNoTarget] : start.why === "pending" ? [w.openPendingTarget, w.openPendingNoTarget] : start.why === "attended_pending" ? [w.openAttendedPendingTarget, w.openAttendedPendingNoTarget] : [w.openTarget, w.openNoTarget];
    const detail = target !== null ? fill(lines[0], { target: Math.round(target) }) : lines[1];
    return { title: COPY.plan.windowOpens, detail, tag: null };
  }
  return { title: COPY.plan.cheapWindowOpens, detail: COPY.plan.who.detail[start.why], tag: start.who === "you" ? COPY.plan.tagNeedsYou : null };
}

export function buildSteps(src: Sources, ctx: DayCtx, inp: StepInputs): StepModel[] {
  const today = ctx.which === "today";
  const steps: StepModel[] = [];
  const abs0 = ctx.dn * DAY_MIN;
  const gentleOn = src.running.on.includes("gentle");
  const start = src.gentleStart;

  if (today && gentleOn) {
    steps.push({ id: "gentle-now", time: COPY.plan.stepNowTime, title: COPY.plan.gentleRunning, detail: inp.gentleSentence ?? COPY.plan.gentleRunningDetail, estimate: null, state: "now", tag: null, sortAbs: ctx.nowAbs });
  }

  if (src.windows.readable) {
    for (const win of src.windows.windows) {
      if (win.whole) continue;
      for (const c of windowClips(win, ctx.dn)) {
        if (!c.fromBefore) {
          const abs = abs0 + c.from;
          const done = today && abs <= ctx.nowAbs;
          if (done && !gentleOn) continue;
          const t = hhmm(win.startMin);
          if (done) steps.push({ id: `win-open-${c.from}`, time: t, title: COPY.plan.windowOpened, detail: COPY.plan.windowOpenedDetail, estimate: null, state: "done", tag: null, sortAbs: abs });
          else {
            const words = openWords(start, inp.gentleTargetPct ?? win.targetPct);
            steps.push({
              id: `win-open-${c.from}`,
              time: t,
              title: words.title,
              detail: words.detail,
              estimate: !today && inp.gridKwh !== null ? { text: fill(COPY.plan.gridEstimate, { x: kwhText(inp.gridKwh) }), kind: "Forecast" } : null,
              state: "planned",
              tag: words.tag,
              sortAbs: abs,
            });
          }
        }
        if (!c.toAfter) {
          const abs = abs0 + c.to;
          if (today && abs <= ctx.nowAbs) continue;
          // "your original settings are put back" belongs to a Gentle charge: said only when ECCO is set to start one, or one runs inside this window now
          const gentleCloses = start.who === "ecco" || (gentleOn && ctx.nowMinute >= c.from && ctx.nowMinute < c.to);
          steps.push({
            id: `win-close-${c.to}`,
            time: hhmm(c.to % DAY_MIN),
            title: gentleCloses ? COPY.plan.windowCloses : COPY.plan.cheapWindowCloses,
            detail: gentleCloses ? COPY.plan.windowClosesDetail : COPY.plan.cheapWindowClosesDetail,
            estimate: null,
            state: "planned",
            tag: null,
            sortAbs: abs,
          });
        }
      }
    }
  }

  for (const [read, kind] of [[src.free, "free_power"], [src.dump, "dump"]] as const) {
    if (!read.readable || !read.event) continue;
    const ev = read.event;
    const clip = clipToDay(ev.startAbs, ev.lengthMin, ctx.dn);
    if (!clip || clip.fromBefore) continue;
    const abs = abs0 + clip.from;
    if (today && abs < ctx.nowAbs && !src.running.on.includes(kind)) continue;
    const p = kw(ev.powerW);
    const d = dur(ev.lengthMin);
    const upTo = ev.powerW !== null ? (ev.powerW / 1000) * (ev.lengthMin / 60) : null;
    const estimate = upTo !== null ? { text: fill(COPY.plan.estimateUpTo, { x: kwhText(upTo) }), kind: "Estimate" as const } : null;
    if (kind === "free_power") {
      steps.push({ id: "free", time: hhmm(ev.startMinute), title: COPY.plan.freeStarts, detail: p ? fill(COPY.plan.freeDetail, { kw: p, dur: d }) : fill(COPY.plan.freeDetailNoPower, { dur: d }), estimate, state: today && abs <= ctx.nowAbs ? "done" : "planned", tag: COPY.plan.tagArmed, sortAbs: abs });
    } else {
      const detail = p && ev.stopPct !== null ? fill(COPY.plan.dumpDetail, { kw: p, stop: Math.round(ev.stopPct), dur: d }) : p ? fill(COPY.plan.dumpDetailNoStop, { kw: p, dur: d }) : fill(COPY.plan.dumpDetailBare, { dur: d });
      steps.push({ id: "dump", time: hhmm(ev.startMinute), title: COPY.plan.dumpStarts, detail, estimate, state: today && abs <= ctx.nowAbs ? "done" : "planned", tag: COPY.plan.tagArmed, sortAbs: abs });
    }
  }

  if (src.exportEvent) {
    const clip = clipToDay(src.exportEvent.startAbs, src.exportEvent.lengthMin, ctx.dn);
    if (clip && !clip.fromBefore && !(today && abs0 + clip.from < ctx.nowAbs)) {
      steps.push({
        id: "export-event",
        time: hhmm(src.exportEvent.startMinute),
        title: COPY.plan.exportEvent,
        detail: src.exportEvent.kwh !== null ? fill(COPY.plan.exportEventDetail, { kwh: kwhText(src.exportEvent.kwh) }) : COPY.plan.exportEventNone,
        estimate: src.exportEvent.kwh !== null ? { text: fill(COPY.plan.estimateAbout, { x: kwhText(src.exportEvent.kwh) }), kind: "Forecast" } : null,
        state: "planned",
        tag: COPY.plan.tagSuggested,
        sortAbs: abs0 + clip.from,
      });
    }
  }
  if (today && src.dumpAdvice) {
    const d = src.dumpAdvice;
    steps.push({
      id: "dump-advice",
      time: COPY.plan.stepNoTime,
      title: d.kwh !== null ? fill(COPY.plan.dumpAdvice, { kwh: kwhText(d.kwh) }) : COPY.plan.dumpAdviceNoKwh,
      detail: d.stopPct !== null ? fill(COPY.plan.dumpAdviceStop, { stop: Math.round(d.stopPct) }) : COPY.plan.dumpAdviceBare,
      estimate: d.kwh !== null ? { text: fill(COPY.plan.estimateAbout, { x: kwhText(d.kwh) }), kind: "Forecast" } : null,
      state: "planned",
      tag: COPY.plan.tagSuggested,
      sortAbs: ctx.nowAbs + 1,
    });
  }

  // The owner's overrides, only while one is running
  for (const o of src.overrides.rows) {
    const effect = COPY.plan.overrideEffect[o.kind];
    if (today) {
      const dayNote = o.dayKey === ctx.key ? hhmm(o.minute) : `${dayLabel(o.dayKey)} ${hhmm(o.minute)}`;
      steps.push({ id: `ov-${o.kind}`, time: COPY.plan.stepNowTime, title: fill(COPY.plan.overrideOn, { label: o.label }), detail: fill(COPY.plan.overrideUntil, { until: dayNote, effect }), estimate: null, state: "now", tag: null, sortAbs: ctx.nowAbs + 0.5 });
    } else if (o.dayKey === ctx.key) {
      steps.push({ id: `ov-${o.kind}`, time: hhmm(o.minute), title: fill(COPY.plan.overrideEnds, { label: o.label }), detail: effect, estimate: null, state: "planned", tag: null, sortAbs: o.expiresAbs });
    }
  }
  if (today && src.overrides.rows.length === 0 && src.exportHold === true) {
    steps.push({ id: "export-hold", time: COPY.plan.stepNowTime, title: COPY.plan.exportHeld, detail: COPY.plan.overrideEffect.hold_battery, estimate: null, state: "now", tag: null, sortAbs: ctx.nowAbs + 0.5 });
  }

  steps.sort((a, b) => a.sortAbs - b.sortAbs);
  return steps;
}

/** The note under the list when a source could not be read or an override record is not trusted (never silence). */
export function stepsFootnote(src: Sources): string | null {
  if (src.overrides.incomplete) return COPY.plan.overrideHeld;
  if (!src.windows.readable || !src.free.readable || !src.dump.readable || !src.overrides.readable) return COPY.plan.cannotListAll;
  return null;
}

/** The first upcoming action of today that starts something (a window opening, an armed Free Power or Dump to Grid), or null. */
export function nextPlannedToday(steps: readonly StepModel[]): StepModel | null {
  return steps.find((s) => s.state === "planned" && /^\d\d:\d\d$/.test(s.time) && (s.id === "free" || s.id === "dump" || s.id.startsWith("win-open"))) ?? null;
}
