// Planned actions (pure): the 24 hour lanes and the step list of one day, built from what ECCO has actually been told about (data map D04):
//   * the Grid slot of the six inverter time slots (the cheap-rate window, every night);
//   * an armed Free Power schedule and an armed Dump to Grid schedule;
//   * a Saving Session export or a Dump to Grid suggestion from Intelligence, always marked "suggested, not scheduled";
//   * Hold battery, Skip tonight and Prepare for power cut ONLY while the owner has one running (Intelligence never proposes them, G9).
// Solid is real, hatched is planned; a lane that is empty says "Nothing planned" or "Nothing armed" ONLY when every source of that lane
// was read, otherwise "Cannot be read". Nothing here is invented: no start time of a run (none is published), no finish time.
import { fmtDuration, fmtKw } from "../../../ecco-design/src/honest.ts";
import { readText } from "../../../ecco-design/src/read.ts";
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

export function readSources(states: States, cfg: StrategyConfig, intel: IntelRead, nowMs: number, tz: string): Sources {
  const e = cfg.entities;
  const holdText = e.plan_export_hold ? readText(states, e.plan_export_hold) : null;
  const sug = suggestionsOf(intel, tz);
  return {
    windows: readWindows(states, cfg.entity_prefix),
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

  // Gentle Charging: the same window, drawn as the plan of the charge (solid up to now while it runs, hatched for the rest)
  if (src.windows.readable && !(today && src.running.unreadable.includes("gentle"))) {
    const w = src.windows.windows;
    const segs: LaneSeg[] = [];
    let inside = false;
    for (const win of w) {
      const r = segsFor(windowClips(win, ctx.dn), ctx, today && gentleOn);
      segs.push(...r.segs);
      inside = inside || r.runningInside;
    }
    let note: string;
    if (w.length === 0) note = today && gentleOn ? COPY.plan.runningOutside : COPY.plan.nothingPlanned;
    else {
      const parts = windowText(w);
      const base = parts.map((x) => fill(today && gentleOn && inside ? COPY.plan.windowRunning : COPY.plan.windowNote, x)).join("; ");
      note = today && gentleOn && !inside ? COPY.plan.runningOutside : base;
    }
    lanes.push({ key: "gentle", label: COPY.plan.lane.gentle, accent: "gentle", segs, note, state: w.length === 0 && !(today && gentleOn) ? "empty" : "ok" });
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

export function buildSteps(src: Sources, ctx: DayCtx, inp: StepInputs): StepModel[] {
  const today = ctx.which === "today";
  const steps: StepModel[] = [];
  const abs0 = ctx.dn * DAY_MIN;
  const gentleOn = src.running.on.includes("gentle");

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
            const target = inp.gentleTargetPct ?? win.targetPct;
            steps.push({
              id: `win-open-${c.from}`,
              time: t,
              title: COPY.plan.windowOpens,
              detail: target !== null ? fill(COPY.plan.windowOpensTarget, { target: Math.round(target) }) : COPY.plan.windowOpensNoTarget,
              estimate: !today && inp.gridKwh !== null ? { text: fill(COPY.plan.gridEstimate, { x: kwhText(inp.gridKwh) }), kind: "Forecast" } : null,
              state: "planned",
              tag: null,
              sortAbs: abs,
            });
          }
        }
        if (!c.toAfter) {
          const abs = abs0 + c.to;
          if (today && abs <= ctx.nowAbs) continue;
          steps.push({ id: `win-close-${c.to}`, time: hhmm(c.to % DAY_MIN), title: COPY.plan.windowCloses, detail: COPY.plan.windowClosesDetail, estimate: null, state: "planned", tag: null, sortAbs: abs });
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
