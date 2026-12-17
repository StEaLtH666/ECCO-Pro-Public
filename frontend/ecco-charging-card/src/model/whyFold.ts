// When the Gentle WHY panel may fold on a phone (HA7, the owner's final dashboard decision of 16 Dec 2026). Pure.
//
// The panel (the package's sentence, how it is worked out, the cost) folds behind one heading on a phone ONLY while everything is exactly as planned. It is HELD OPEN, whatever the person tapped and
// whatever the width, as soon as ANY of these is true (each has a reason code, tested one by one, and an unknown case is a held case: the rule is a whitelist, not a blacklist):
//   state      the hero state is not one of planned, charging, target_reached, window_over: so reduced (a protective step-down), held (a protective hold: an override, the recovery, the link),
//              ending (the inverter settings are being put back), charging_no_charge (no charge measured), and every other state, the fault, stopped, stopping, needs_look and unknown ones included
//   floor      the status strip was more severe than the card's own ladder (its state was taken)
//   severity   the hero severity is notice or above; tone    the hero tone is warn or alert
//   attention  the shared attention rule opens the Why box (held, reduced, blocked, degraded, start_inhibited, stopped, fault)
//   note, refusal   a strip note or a refusal sentence is on the card
//   sentence-unreadable   the package's sentence cannot be read or is not fit for Production (the card shows its fixed fallback line instead)
//   sentence-unknown      the sentence is not one of the calm forms below: a reason class this card does not know is never folded (FOREIGN values, a lock-out, a latch, a stale or untrusted input,
//                         "Reduced to N A", "Not enough time", "Charging is paused", "Waiting for measurements", "cannot be read", "is not enough" ... all land here)
//   telemetry-stale, inputs-unreadable   the battery readings are stale or the law's 23 inputs cannot be read (the card then draws no numbers of its own)
//   latch, operator, owner-stop, alert, stop-owed, tick-overdue, import-untrusted, link   a recovery latch, the owner is needed, a stop is owed, an alert, the import figure or the inverter link
//              is anything but a readable, healthy value (unknown is never off)
// The running charge itself (the gauge, the three figures, the state) is NOT in the fold: only the WHY body is.
import type { HeroModel, HeroState } from "./gentleHero.ts";
import type { GentleInputs } from "./inputs.ts";

/** The only states in which the panel may fold: nothing is wrong and the charge is as planned (or finished, or its window is over). */
export const FOLDABLE_STATES: readonly HeroState[] = ["planned", "charging", "target_reached", "window_over"];

/**
 * The package sentences that say "all as planned", after the card's wording swaps ("80%" reads "80 %"). Anything else is NOT calm: a shortfall ("at this rate it will reach about ... not ..."), a limit
 * ("Not enough time ..."), a pause, a step-down, a missing input, a refusal. Written against the templates of home-assistant/packages/ecco_gentle_charge.yaml (sensor.ecco_gentle_auto_status).
 */
export const CALM_SENTENCES: readonly RegExp[] = [
  /^Ready: will charge to \d{1,3} ?% by \d{2}:\d{2}(?:, about \d{1,3} A)? \((?:Auto|Manual)\)\.$/,
  /^Ready: will charge at \d{1,3} A \((?:Auto|Manual)\), which is enough to reach \d{1,3} ?% by \d{2}:\d{2}\.$/,
  /^Charging at \d{1,3} A \((?:Auto|Manual)\), on track to reach \d{1,3} ?% by \d{2}:\d{2}\.$/,
  /^Target reached \(\d{1,3} ?%\)\.$/,
  /^The charging window is over\.$/,
  /^The charging window is not open yet; it opens at \d{2}:\d{2}(?: tomorrow)? \(finish \d{2}:\d{2}\)\.$/,
];

export interface WhyFold {
  /** True while the panel must stay open. */
  forced: boolean;
  /** The reason codes (empty when the panel may fold). */
  reasons: string[];
}

export function isCalmSentence(s: string | null): boolean {
  return s !== null && CALM_SENTENCES.some((re) => re.test(s));
}

export function whyFold(hero: HeroModel, inp: GentleInputs): WhyFold {
  const r: string[] = [];
  if (!FOLDABLE_STATES.includes(hero.state)) r.push("state");
  if (hero.floor) r.push("floor");
  if (hero.severity >= 2) r.push("severity");
  if (hero.tone === "warn" || hero.tone === "alert") r.push("tone");
  if (hero.attentionWord !== null) r.push("attention");
  if (hero.note !== null) r.push("note");
  if (hero.refusal !== null) r.push("refusal");
  if (hero.sentence === null) r.push("sentence-unreadable");
  else if (!isCalmSentence(hero.sentence)) r.push("sentence-unknown");
  if (!inp.telemetry.fresh) r.push("telemetry-stale");
  if (!inp.autoInputs.ok) r.push("inputs-unreadable");
  if (inp.latch !== false) r.push("latch");
  if (inp.operatorNeeded !== false) r.push("operator");
  if (inp.stopNeedsOwner !== false) r.push("owner-stop");
  if (inp.alertActive !== false) r.push("alert");
  if (inp.plannedStopOwed !== false) r.push("stop-owed");
  if (inp.baselineOverdue !== false) r.push("tick-overdue");
  if (inp.importTrusted !== true) r.push("import-untrusted");
  if (inp.inverterLinkOk !== true) r.push("link");
  return { forced: r.length > 0, reasons: r };
}
