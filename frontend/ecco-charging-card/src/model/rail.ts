// The charging window rail (UI_SPEC 3.3.4 "Window rail", components.css section 25). Pure geometry: percent positions along an axis from the
// window start to the window end, with 4 % of padding each side so the edge labels fit.
//
//   done fill      from the start to NOW (empty before the window opens)
//   hatched        from NOW to the expected finish (projected, never a fact)
//   diamond        the expected finish (an estimate); not drawn when the finish cannot be reached inside the window
//   flag           the finish-by time (Intelligence's latest-finish setting, else the aim of the automatic law)
//   hour ticks     one per whole hour inside the window (the Gentle screen only; the compact rail on Home has none)
//
// A marker outside the window is not drawn: no position is invented for it.
import { F } from "../copy.ts";
import { hm } from "./time.ts";

export const RAIL_A = 4;
export const RAIL_B = 96;

export interface RailInput {
  startMs: number;
  endMs: number;
  nowMs: number;
  tz: string;
  /** The expected finish in ms, when the charge can finish inside the window; null otherwise. */
  etaMs: number | null;
  /** True when the rate cannot reach the target by the end: the hatched part runs to the end and there is no diamond. */
  cannotFinish: boolean;
  finishByMs: number | null;
  /** The text of the "Opens in" label while the window is ahead ("2 h 50 min"), else null. */
  opensIn: string | null;
  /** The finish time in the package sentence's own words, when the figure was aligned with it (the diamond label). */
  etaHm?: string | null;
}

export interface RailModel {
  phase: "ahead" | "open" | "over";
  a: number;
  b: number;
  /** NOW along the axis (percent), or null before the window opens and after it ends. */
  n: number | null;
  /** The end of the hatched part (percent), or null when nothing is projected. */
  p: number | null;
  /** The diamond (percent), or null when the finish cannot be placed inside the window. */
  est: number | null;
  /** The finish-by flag (percent), or null. */
  d: number | null;
  ticks: number[];
  startLabel: string;
  endLabel: string;
  nowLabel: string | null;
  estLabel: string | null;
  finishByLabel: string | null;
  opensLabel: string | null;
  /** The rail is dim: the window is over. */
  dim: boolean;
  /** Where each label sits so that none runs off the card or over a neighbour (a marker never moves; only its words do). */
  place: {
    now: Anchor;
    est: { anchor: Anchor; side: "above" | "below" } | null;
    finishBy: Anchor | null;
  };
}

export type Anchor = "l" | "c" | "r";

/** Labels near an end of the axis are anchored to that end, so they stay inside the card. */
const EDGE = 14;
const anchorOf = (pct: number): Anchor => (pct < EDGE ? "l" : pct > 100 - EDGE ? "r" : "c");
const close = (a: number | null, b: number | null, within: number): boolean => a !== null && b !== null && Math.abs(a - b) < within;

const round1 = (x: number): number => Math.round(x * 10) / 10;

export function railModel(i: RailInput): RailModel | null {
  const { startMs, endMs } = i;
  if (!(endMs > startMs)) return null;
  const span = endMs - startMs;
  const pos = (t: number): number => round1(RAIL_A + ((t - startMs) / span) * (RAIL_B - RAIL_A));
  const inside = (t: number): boolean => t >= startMs && t <= endMs;
  const phase = i.nowMs < startMs ? "ahead" : i.nowMs >= endMs ? "over" : "open";

  // whole hours inside the window
  const ticks: number[] = [pos(startMs)];
  const HOUR = 3_600_000;
  let t = Math.ceil(startMs / HOUR) * HOUR;
  // the first whole hour of the zone's wall clock (zones with a half-hour offset are not corrected: a tick may sit half an hour out)
  for (; t < endMs && ticks.length < 26; t += HOUR) if (t > startMs) ticks.push(pos(t));
  ticks.push(pos(endMs));

  const n = phase === "open" ? pos(i.nowMs) : null;
  let est: number | null = null;
  let p: number | null = null;
  if (phase === "open" && n !== null) {
    if (i.cannotFinish) p = RAIL_B;
    else if (i.etaMs !== null && inside(i.etaMs)) {
      est = pos(i.etaMs);
      p = est;
    }
  }
  const d = i.finishByMs !== null && inside(i.finishByMs) ? pos(i.finishByMs) : null;
  // label placement: the now flag and the finish flag speak above the track, the estimate below it (the edge times are below too)
  let estPlace: { anchor: Anchor; side: "above" | "below" } | null = null;
  if (est !== null) {
    const inEdge = est < EDGE + 2 || est > 100 - EDGE - 2;
    if (!inEdge) estPlace = { anchor: anchorOf(est), side: "below" };
    else if (!close(est, n, 22) && !close(est, d, 22)) estPlace = { anchor: anchorOf(est), side: "above" };
    // else: the diamond stays, its time is the Expected finish figure and the aria label; the word would sit on a neighbour
  }
  const finishPlace: Anchor | null = d !== null && !close(d, n, 24) && !(estPlace?.side === "above" && close(d, est, 22)) ? "r" : null;
  return {
    phase,
    a: RAIL_A,
    b: RAIL_B,
    n,
    p,
    est,
    d,
    ticks,
    startLabel: hm(startMs, i.tz),
    endLabel: hm(endMs, i.tz),
    nowLabel: n !== null ? F.railNow(hm(i.nowMs, i.tz)) : null,
    estLabel: est !== null && i.etaMs !== null ? F.railEst(i.etaHm ?? hm(i.etaMs, i.tz)) : null,
    // the flag is the deadline when the aim is the window end, else the aim ("aim 05:15" while the window closes at 05:30)
    finishByLabel: d !== null && i.finishByMs !== null ? (Math.abs(i.finishByMs - endMs) < 60_000 ? F.railFinishBy(hm(endMs, i.tz)) : F.railAim(hm(i.finishByMs, i.tz))) : null,
    opensLabel: phase === "ahead" && i.opensIn ? F.railOpens(i.opensIn) : null,
    dim: phase === "over",
    place: { now: n !== null ? anchorOf(n) : "c", est: estPlace, finishBy: finishPlace },
  };
}
