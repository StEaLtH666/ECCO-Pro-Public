// The expected finish of tonight's Gentle charge (data map A09), computed the way the Gentle package computes the time in its own sentence
// (home-assistant/packages/ecco_gentle_charge.yaml, sensor.ecco_gentle_auto_status):
//
//   i        = the commanded current while a charge session is open (and at least 5 A), else the request current
//   rate     = i x wpa x eff                    (battery-side watts: 53.5 W per amp, 0.90 efficiency: ASSUMED constants)
//   on_track = whneed > 0 and rate > 0 and rate x lend / 3600 >= whneed
//   eta      = now + whneed / rate hours        ("Charging at 60 A (Auto), on track to reach 80 % by 03:22.")
//   reach_at = round_half_even(min(soc + ((rate x lend / 3600) / whneed) x (tgt - soc), tgt))
//                                               ("... at this rate it will reach about 76 % by 05:30, not 80 %.")
//
// The card does the same arithmetic so that the time can move on between the package's own updates; the test replays 12 fixtures
// against a port of the template and requires the same minute. It never runs from stale telemetry or a BAD automatic-law text (the caller
// passes `ai` only when the text is OK and the reading is fresh), and it never invents a time: every other case is `none` with a reason.
//
// Pure: `nowMs` and `tz` are arguments.
import type { AutoInputsOk } from "./autoInputs.ts";
import { hm, pyRound } from "./time.ts";

export type EtaNoneReason =
  | "no_inputs" // the automatic-law text is BAD or unreadable, or telemetry is not fresh
  | "no_current" // no current is known (neither a commanded current nor a request)
  | "target_reached"
  | "window_over"
  | "nothing_to_add";

export type EtaResult =
  | { kind: "on_track"; etaMs: number; hm: string; currentA: number; rateW: number }
  | { kind: "short"; reachPct: number; endHm: string; targetPct: number; currentA: number; rateW: number }
  | { kind: "none"; reason: EtaNoneReason };

export interface EtaInput {
  /** The parsed automatic-law inputs, or null when they are BAD, unreadable or not trusted (stale telemetry). */
  ai: AutoInputsOk | null;
  /** The dongle's charge session flag (true), false, or null when unreadable (never treated as on). */
  leaseActive: boolean | null;
  commandedA: number | null;
  requestA: number | null;
  nowMs: number;
  tz: string;
}

const validCurrent = (a: number | null): a is number => a !== null && Number.isFinite(a) && a >= 5;

/** The current the package uses for its sentence. */
export function etaCurrent(leaseActive: boolean | null, commandedA: number | null, requestA: number | null): number | null {
  const i = leaseActive === true && validCurrent(commandedA) ? commandedA : requestA;
  return validCurrent(i) ? i : null;
}

export function computeEta(inp: EtaInput): EtaResult {
  const ai = inp.ai;
  if (!ai) return { kind: "none", reason: "no_inputs" };
  if (ai.done) return { kind: "none", reason: "target_reached" };
  if (ai.over) return { kind: "none", reason: "window_over" };
  const i = etaCurrent(inp.leaseActive, inp.commandedA, inp.requestA);
  if (i === null) return { kind: "none", reason: "no_current" };
  const rate = i * ai.wpa * ai.eff;
  if (!(ai.whneed > 0 && rate > 0)) return { kind: "none", reason: "nothing_to_add" };
  const possibleWh = (rate * ai.lendS) / 3600;
  if (possibleWh >= ai.whneed) {
    const etaMs = inp.nowMs + (ai.whneed / rate) * 3600 * 1000;
    return { kind: "on_track", etaMs, hm: hm(etaMs, inp.tz), currentA: i, rateW: rate };
  }
  const reach = pyRound(Math.min(ai.soc + (possibleWh / ai.whneed) * (ai.tgt - ai.soc), ai.tgt));
  return { kind: "short", reachPct: reach, endHm: hm(ai.endS * 1000, inp.tz), targetPct: ai.tgt, currentA: i, rateW: rate };
}

/** The finish time written in a package sentence ("... on track to reach 80% by 03:22."), or null. Used to line the figure up with the sentence. */
export function sentenceFinish(sentence: string | null | undefined): string | null {
  if (typeof sentence !== "string") return null;
  const m = /on track to reach \d{1,3} ?% by (\d{2}:\d{2})\./.exec(sentence);
  return m ? (m[1] as string) : null;
}

const toMin = (t: string): number => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));

/**
 * The time to print. The package re-renders its sentence at its own instants, the card at its own, so the two can differ by one minute
 * without either being wrong; printing both on one screen would look like a defect. Within one minute the figure takes the sentence's time
 * (the authority the owner can also read); further apart it keeps its own and says `agrees: false`.
 */
export function alignWithSentence(eta: Extract<EtaResult, { kind: "on_track" }>, sentence: string | null | undefined): { hm: string; agrees: boolean | null } {
  const s = sentenceFinish(sentence);
  if (s === null) return { hm: eta.hm, agrees: null };
  const d = Math.abs(toMin(s) - toMin(eta.hm));
  const wrapped = Math.min(d, 1440 - d);
  if (wrapped === 0) return { hm: eta.hm, agrees: true };
  if (wrapped === 1) return { hm: s, agrees: true };
  return { hm: eta.hm, agrees: false };
}
