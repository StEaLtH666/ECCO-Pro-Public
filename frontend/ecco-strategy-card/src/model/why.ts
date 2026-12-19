// The reasoning of a dock, in plain words (pure). "Why this advice?" (Tomorrow) and "Why this current?" / "What this is based on" (Today).
// Tomorrow's clauses come from the advice's own binding constraint and numbers and from the reason codes (reasonWords.ts); an unknown
// code is never hidden. Today's clauses come from what is running: the Gentle package's own sentence, the overrides, the tariff band
// now and the battery outlook. Two to four clauses on Production; the rest is counted and left to the Geek view.
import { fmtDuration, fmtPence } from "../../../ecco-design/src/honest.ts";
import { clean } from "../../../ecco-design/src/text.ts";
import { productionViolations, productionWords } from "../../../ecco-design/src/wording.ts";
import { COPY, fill } from "../copy.ts";
import { adviceNumber } from "./intel.ts";
import type { IntelRead } from "./intel.ts";
import { bindingWords, reasonWords } from "./reasonWords.ts";
import type { ReasonWords } from "./reasonWords.ts";
import type { OverrideRow } from "./schedule.ts";

export const MAX_CLAUSES = 4;

/**
 * UI_SPEC 4.4: a strategy dock opens its reasoning by itself when confidence is Low, Intelligence is not OK, or the advice differs from what is
 * applied. This is the strategy rule of attention() of the design package, written out here so that this bundle does not carry that module (it
 * brings the other scopes and a health table with ids that the repository's reserved-token scan only allows in declared files). A test replays
 * both over the whole input matrix, so they cannot drift apart.
 */
export function strategyOpens(c: { confidence: string | null; intelligenceOk: boolean | null; adviceDiffers: boolean | null }): boolean {
  return (typeof c.confidence === "string" && c.confidence.trim().toLowerCase() === "low") || c.intelligenceOk === false || c.adviceDiffers === true;
}

export interface WhyGeekRow {
  code: string;
  words: string;
  tier: 1 | 2 | 3;
  known: boolean;
  /** Which item published it. */
  from: string;
}

export interface WhyModel {
  summary: string;
  /** True when the box opens by itself (confidence Low or not rated, Intelligence not OK, advice differs from what is applied). */
  open: boolean;
  clauses: string[];
  /** "3 more notes are listed on the Geek dashboard." when clauses were left out. */
  moreNote: string | null;
  statement: string;
  neverProposes: string | null;
  /** What the figures assume, one fixed line (Tomorrow only; the engine does not publish its assumptions, so this mirrors its fixed ones). */
  assumptions: string | null;
  codes: WhyGeekRow[];
}

const FROM_LABEL: Record<string, string> = { charge_target: "charge target", overnight_demand: "overnight use", pv_tomorrow: "solar tomorrow", predicted_morning_soc: "morning level", export_event: "export event", dump_to_grid: "Dump to Grid" };

/** Every reason code the advice published for the items Tomorrow rests on, with where it came from (a code that appears twice is kept once). */
function codesOf(intel: IntelRead): { code: string; from: string }[] {
  const seen = new Set<string>();
  const out: { code: string; from: string }[] = [];
  const push = (codes: readonly string[], from: string): void => {
    for (const c of codes) {
      if (seen.has(c)) continue;
      seen.add(c);
      out.push({ code: c, from });
    }
  };
  for (const k of ["charge_target", "overnight_demand", "pv_tomorrow", "predicted_morning_soc"] as const) push(intel.items[k].reasons, FROM_LABEL[k] ?? k);
  push(intel.reasons, "status");
  return out;
}

const kwh = (v: number): string => v.toFixed(1);

export interface TomorrowWhyInput {
  intel: IntelRead;
  open: boolean;
}

export function tomorrowWhy(inp: TomorrowWhyInput): WhyModel {
  const { intel } = inp;
  const ct = intel.items.charge_target;
  const clauses: { text: string; rank: number }[] = [];
  const topics: string[] = [];
  const geekRows: WhyGeekRow[] = [];

  const bind = bindingWords(ct.advice ? ct.advice.binding_constraint : null);
  if (bind) clauses.push({ text: fill(COPY.why.binding, { what: bind }), rank: 0 });

  const use = adviceNumber(ct, "demand_planning_kwh");
  const pvUsed = adviceNumber(ct, "pv_credit_used_kwh");
  const need = adviceNumber(ct, "net_need_kwh");
  if (use !== null && need !== null) {
    clauses.push({ text: pvUsed !== null && pvUsed > 0 ? fill(COPY.why.need, { use: kwh(use), pv: kwh(pvUsed), need: kwh(need) }) : fill(COPY.why.needNoSolar, { use: kwh(use), need: kwh(need) }), rank: 1 });
  }

  const hasNeed = use !== null && need !== null;
  for (const { code, from } of codesOf(intel)) {
    const w: ReasonWords = reasonWords(code);
    geekRows.push({ code, words: w.words, tier: w.tier, known: w.known, from });
    if (!w.known) clauses.push({ text: w.words, rank: 2 });
    else if (w.tier === 1) {
      if (code === "TARGET" && (bind || hasNeed)) continue; // the binding and need clauses already say it
      clauses.push({ text: w.words, rank: 2 });
    } else if (w.tier === 2) {
      if (w.topic && !topics.includes(w.topic)) topics.push(w.topic);
    }
  }

  const pv = intel.items.pv_tomorrow;
  if (pv.value !== null && pvUsed !== null) clauses.push({ text: fill(COPY.why.solar, { x: kwh(pv.value), use: pvUsed > 0 ? COPY.why.solarCounted : COPY.why.solarNotCounted }), rank: 3 });
  const reserve = adviceNumber(ct, "effective_reserve_pct");
  if (reserve !== null) clauses.push({ text: fill(COPY.why.reserve, { x: Math.round(reserve) }), rank: 4 });
  if (topics.length > 0) clauses.push({ text: fill(COPY.why.background, { topics: topics.join(", ") }), rank: 5 });

  clauses.sort((a, b) => a.rank - b.rank);
  const shown = clauses.slice(0, MAX_CLAUSES).map((c) => c.text);
  const left = clauses.length - shown.length;
  return {
    summary: COPY.why.advice,
    open: inp.open,
    clauses: shown.length > 0 ? shown : [intel.numbersAllowed ? COPY.why.none : COPY.why.unreadable],
    moreNote: left > 0 ? COPY.why.more : null,
    statement: COPY.why.statement,
    neverProposes: COPY.why.neverProposes,
    assumptions: COPY.why.assumptions,
    codes: geekRows,
  };
}

export interface TodayWhyInput {
  gentleRunning: boolean;
  gentleSentence: string | null;
  overrides: readonly OverrideRow[];
  /** The tariff band now ("Cheap", "Standard", "Peak") and the rate in p/kWh, each when readable. */
  tariffBand: string | null;
  ratePence: number | null;
  /** The battery outlook in minutes to the reserve (an estimate), when readable. */
  outlookMin: number | null;
  open: boolean;
  fmtUntil: (o: OverrideRow) => string;
}

/** A sentence that came from an entity, in plain ASCII and Production words; null when a forbidden word is left after the swaps. */
export function safeSentence(text: string | null): string | null {
  if (text === null) return null;
  const t = clean(productionWords(text), 190);
  return t.length > 0 && productionViolations(t).length === 0 ? t : null;
}

export function todayWhy(inp: TodayWhyInput): WhyModel {
  const clauses: string[] = [];
  if (inp.gentleRunning) {
    const s = safeSentence(inp.gentleSentence);
    clauses.push(s ? fill(COPY.why.todayAuto, { sentence: s }) : COPY.why.todayRunning);
  }
  for (const o of inp.overrides) clauses.push(fill(COPY.why.todayOverride, { label: o.label, until: inp.fmtUntil(o) }));
  if (inp.tariffBand) {
    const band = clean(inp.tariffBand, 24).toLowerCase();
    if (inp.ratePence !== null && inp.ratePence >= 0) clauses.push(fill(COPY.why.todayTariff, { band, rate: fmtPence(inp.ratePence).n }));
    else clauses.push(fill(COPY.why.todayTariffBand, { band }));
  }
  if (inp.outlookMin !== null && inp.outlookMin >= 0) clauses.push(fill(COPY.why.todayOutlook, { time: fmtDuration(inp.outlookMin).text }));
  const shown = clauses.slice(0, MAX_CLAUSES);
  return {
    summary: inp.gentleRunning ? COPY.why.current : COPY.why.today,
    open: inp.open,
    clauses: shown.length > 0 ? shown : [COPY.why.todayNone],
    moreNote: clauses.length > shown.length ? COPY.why.more : null,
    statement: COPY.why.statement,
    neverProposes: null,
    assumptions: null,
    codes: [],
  };
}

