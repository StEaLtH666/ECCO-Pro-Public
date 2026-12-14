// Reason codes in plain words (pure data and lookups). ECCO Intelligence publishes reason CODES, not prose (data map G3); this is the
// code-to-words table of the card. It was checked code by code against two sources (test/reasonWords.test.ts reads them again on every
// run, so the table cannot drift from them silently):
//   * the contract, intelligence/advisory_contract.py: how a code reaches an entity (item reason_codes, blockers, the status entity's own
//     STARTING, STALE and PAUSED), and which reasons the cards of this card's four plan items (charge_target, overnight_demand,
//     export_event, dump_to_grid) and the daily plan can publish;
//   * the integration source: charge_target.py, overnight.py, events.py, dump_advice.py, config.py (the reserve codes), daily_plan.py,
//     and shadow_cycle.py (the codes a cycle adds), with the quality, tariff, tou_table and site_decisions layers as FAMILIES.
//
// How a code is shown (Production):
//   tier 1  a reason about the plan itself: one clause in the "Why" list, in the words below
//   tier 2  background data is limited: all tier 2 codes of one advice share ONE clause that names their topics ("the tariff rates ...")
//   tier 3  internal bookkeeping: counted on the Geek view only, never a clause on Production
//   unknown a code this table has no words for: the honest fallback below, never a guess
// Geek shows every code with its words (or the fallback).
//
// Every string is plain ASCII, at most 200 characters, British English, and passes the Production word lint (test/copy.test.ts).
export type Tier = 1 | 2 | 3;

export interface ReasonWords {
  tier: Tier;
  /** A whole sentence (capital letter, full stop). */
  words: string;
  /** Tier 2 only: the noun phrase that names what is limited ("the tariff rates"). */
  topic?: string;
  /** False for the fallback (an unknown code). */
  known: boolean;
}

const t1 = (words: string): Omit<ReasonWords, "known"> => ({ tier: 1, words });
const t2 = (words: string, topic: string): Omit<ReasonWords, "known"> => ({ tier: 2, words, topic });
const t3 = (words: string): Omit<ReasonWords, "known"> => ({ tier: 3, words });

/** Words for the codes that carry owner-level meaning. Keys are the codes exactly as the integration publishes them. */
const EXACT: Readonly<Record<string, Omit<ReasonWords, "known">>> = Object.freeze({
  // ---- the charge target (charge_target.py) ----
  TARGET: t1("The advised level covers the planned use plus a margin above your reserve."),
  SHORTFALL: t1("Even a full charge may not cover the period, so some import is likely."),
  CHARGE_WINDOW_LIMIT: t1("The charging window is too short to reach the full advised level."),
  CONSERVATIVE_DEMAND_DEFAULT: t1("Overnight use is still a cautious default, not learned from your nights."),
  RETAIN_BATTERY: t1("There is not enough history of your use yet, so the advice is to keep the battery well charged."),
  PV_CREDIT_IGNORED: t1("Tomorrow's solar is not counted on to cover the night."),
  SOC_NOT_FRESH: t1("The battery level is not fresh, so the grid energy needed is not stated."),
  WINDOW_NOT_OPEN: t1("The charging window has not opened yet, so the grid energy needed is not stated yet."),
  CHANGED: t1("The advice has changed since last time."),
  WINDOW_OVER: t1("The charging window has already ended."),
  INVALID_DESIRED_MORNING_SOC: t1("The morning level you want is not a valid percentage."),
  WRONG_DEMAND_KIND: t3("The overnight use figure came in a form the plan cannot use."),
  // ---- overnight demand (overnight.py) ----
  OVERNIGHT_LEARNED: t1("Overnight use is learned from your recent nights."),
  PRIOR_BLENDED: t1("Overnight use blends a standard pattern with your few recorded nights."),
  INSUFFICIENT_HISTORY: t1("There is not enough history of your nights yet."),
  CONSERVATIVE_DEFAULT: t1("Overnight use is a cautious default until enough nights are learned."),
  REGIME_UNKNOWN: t1("A change in your routine cannot be judged yet."),
  REGIME_INSUFFICIENT_RECENT: t1("The last nights have too little data, so the older pattern is used."),
  REGIME_LOW_RECENT: t1("The last nights used far less than usual, so a return to normal use is planned for."),
  REGIME_HIGH_RECENT: t1("The last nights used far more than usual, so the plan allows for that while it lasts."),
  STALE_HISTORY: t1("No recent clean night was recorded, so older nights are used."),
  OUTLIERS_CLIPPED: t2("A few unusual nights were limited so that one odd night cannot move the plan far.", "unusual nights"),
  NIGHTS_EXCLUDED: t2("Some nights are left out of the learning.", "excluded nights"),
  DUPLICATE_NIGHTS_IGNORED: t2("Some nights were recorded twice and are ignored.", "duplicate nights"),
  INVALID_VALUES_IGNORED: t2("Some night totals were not valid and are ignored.", "invalid night totals"),
  // ---- the reserve (config.py, shadow_cycle.py) ----
  TECHNICAL_MIN_OVERRIDES_USER_RESERVE: t1("The battery and inverter need a higher minimum than your reserve, so that is used."),
  HA_RESERVE_RAISES_USER_RESERVE: t1("A higher reserve from your settings is used for this plan."),
  PREF_RESERVE_RAISE: t1("Your reserve raise preference is higher than your reserve, so it is used."),
  PREF_RESERVE_RAISE_UNKNOWN: t1("The reserve raise preference cannot be read."),
  HA_RESERVE_HELPER_RAISE_ONLY: t2("A reserve setting can only raise the advice, never lower it.", "the reserve setting"),
  HA_RESERVE_HELPER_IGNORED: t2("A reserve setting was ignored because it is old or not a percentage.", "the reserve setting"),
  // ---- export and Dump to Grid advice (events.py, dump_advice.py) ----
  NO_DUMP_RANGE: t1("A Dump to Grid would need a stop level above what the feature allows, so none is advised."),
  NO_HEADROOM: t1("The battery is at or below the level it must keep, so there is nothing to export."),
  POWER_NOT_CHECKED: t2("The export amount was not checked against the power limits.", "the export limits"),
  STOP_LEVEL: t1("A stop level keeps your reserve, a margin and the energy planned until the next refill."),
  EXPORT_LIMITS_UNKNOWN: t1("The export limits are not known, so no export amount is advised."),
  CANNOT_COVER: t1("The battery may not cover the house for the whole event, so some import is expected."),
  COVER: t1("The battery can carry the house through the event and still keep energy for after it."),
  EXPORT: t1("Some energy could also be exported without going below the minimum."),
  NO_EXPORT: t1("The energy available to export is below the amount worth advising."),
  NO_EVENT_AHEAD: t1("There is no Saving Session ahead."),
  NO_REFILL_AHEAD: t1("The time of the next refill is not usable, so no Dump to Grid advice is given."),
  EVENT_AFTER_REFILL_NOT_MODELLED: t1("The event comes after a charge window, which this advice does not plan for yet."),
  EVENT_SOC_OUT_OF_RANGE: t2("The battery level planned for the event is not possible, so the plan is withheld.", "the event plan"),
  EVENT_START_FROM_PLANNED_WINDOW_END: t2("The event plan starts from the planned end of the charge.", "the event plan"),
  EVENT_START_HELD_AT_RESERVE: t2("The event plan starts from your reserve.", "the event plan"),
  // ---- the older advisor's reasons (advisor.py) ----
  NO_SOC: t1("There is no battery level reading, so no recommendation is possible."),
  STALE_SOC: t1("The battery level reading is old, so export advice is withheld."),
  NO_WINDOW: t1("No cheap charging window is known ahead."),
  PRE_WINDOW_FLOOR: t1("The battery is predicted to fall below your reserve before the cheap window opens."),
  PRE_WINDOW_RISK: t1("On a cautious path the battery could reach your reserve before the cheap window opens."),
  FLOOR_ETA: t1("Without grid charging the battery would reach your reserve before the horizon."),
  EXPORT_WITHHELD: t1("No export advice is given because an input is missing or out of date."),
  SESSION: t1("A Saving Session is checked against what the battery can cover."),
  LOAD_BASELINE_GUARD: t1("Recent use is below the longer baseline, so the plan keeps the longer baseline to stay cautious."),
  PV_FORECAST_REJECTED: t1("A solar forecast was rejected as not plausible, so it is not used."),
  // ---- the daily plan (daily_plan.py) ----
  PRECHARGE_NEEDED: t1("The battery is predicted to reach your reserve before the charge window opens."),
  PRECHARGE_TIME_UNKNOWN: t2("A top-up before the window may be needed, but its time cannot be worked out.", "the plan before the window"),
  PRECHARGE_NOT_ASSESSED: t3("A top-up before the window was not assessed."),
  PLAN_NO_TARGET: t1("The plan has no charge target yet."),
  PLAN_BELOW_RESERVE_MARGIN: t1("The window cannot reach your reserve plus a margin, so no plan is shown."),
  PLAN_NOT_OK: t2("The morning level is not predicted because the plan is not ready.", "the plan"),
  CHARGE_TARGET_NOT_OK: t2("The morning level is not predicted because the charge target is not ready.", "the charge target"),
  TARGET_ABOVE_HEADROOM_CEILING: t2("The charge target is above the cautious solar headroom level; the target still applies.", "the solar headroom"),
  RESERVE_RUNOUT_AHEAD: t1("Without grid charging the battery would reach your reserve before the horizon."),
  MORNING_SOC_AT_RESERVE: t1("On a cautious path the battery reaches your reserve before the morning, so the grid carries the house below it."),
  MORNING_SOC_ASSUMES_CHARGE: t2("The morning level assumes the planned charge happens.", "the morning level"),
  MORNING_SOC_FROM_CHARGE_TARGET: t2("The morning level is worked out from the advised charge target.", "the morning level"),
  CYCLING_COST_NOT_STATED: t3("The battery wear cost is not stated."),
  // ---- the charging window (daily_plan.py, tou_table.py, shadow_cycle.py) ----
  CHARGE_WINDOW_FROM_TARIFF: t2("The charging window was checked against the verified tariff.", "the charging window"),
  CHARGE_WINDOW_FROM_TOU_TABLE: t2("The charging window comes from the inverter's schedule.", "the charging window"),
  CHARGE_WINDOW_FROM_SOURCE: t2("The cheap window comes from the charge window the plan judged.", "the charging window"),
  CHARGE_WINDOW_TOU_INSIDE_TARIFF: t2("The charging window lies inside the tariff's cheap band.", "the charging window"),
  CHARGE_WINDOW_TOU_UNCHECKED: t1("The tariff's rates do not cover the charging window, so it cannot be checked."),
  CHARGE_WINDOW_SOURCES_DISAGREE: t1("The charging window is priced above the tariff's cheap band, so no window is assumed."),
  CHARGE_WINDOW_TARIFF_NOT_VERIFIED: t2("The tariff is not verified, so it does not check the charging window.", "the charging window"),
  CHARGE_WINDOW_UNKNOWN: t1("No charging window is known: the inverter's schedule cannot be read or has none."),
  CHARGE_WINDOW_NOT_PRICED: t3("The charging window is not priced."),
  CHARGE_WINDOW_CROSSES_MIDNIGHT: t1("The charging window runs past midnight, which the advice cannot use yet."),
  CHARGE_WINDOW_NOT_REPRESENTABLE: t1("The charging window cannot be used by the advice (it covers the whole day or never occurs)."),
  GRID_CHARGE_CURRENT_LIMIT_NOT_MODELLED: t2("The charge current limit is not part of the model.", "the charge current limit"),
  GRID_CHARGE_LIMIT_UNKNOWN: t1("The grid charge limit cannot be read, so no advice is shown."),
  TOU_CLAIM_CONFIGURED: t3("The inverter's schedule has a grid charging slot."),
  TOU_CLAIM_NOT_EXPECTED: t3("The inverter's schedule does not expect grid charging in the window."),
  TOU_CLAIM_UNCERTAIN: t3("The advice cannot promise that the inverter will charge from the grid."),
  // ---- the status entity's own words ----
  STARTING: t1("ECCO Intelligence is starting. The first result normally follows within a few minutes."),
  STALE: t1("The last result is older than its validity."),
  PAUSED: t1("ECCO Intelligence is paused."),
  SELF_TEST_FAILED: t1("ECCO Intelligence failed its start-up self-test."),
  INPUT_EXPIRING: t1("An input to the advice runs out before the next refresh, so the advice is withheld for now."),
  INPUTS_NOT_VERIFIED: t1("The data checks did not pass, so this advice is withheld."),
  DATA_QUALITY_BLOCKED: t1("Data quality is blocked, so no advice is shown."),
  PLANNING_INPUTS_MISSING: t1("An input the plan rests on is not available."),
  CYCLE_INTERNAL_ERROR: t1("ECCO Intelligence met an internal error and withheld its advice."),
  QUALITY_INTERNAL_ERROR: t1("A data check met an internal error, so advice is withheld."),
  PAUSE_CONTROL_MISSING: t1("ECCO Intelligence cannot see its pause switch."),
  PAUSE_CONTROL_INVALID: t1("ECCO Intelligence cannot read its pause switch."),
  PUBLISHED_TEXT_REDACTED: t3("A detail of a finding is not shown in published text."),
  NOT_VERIFIED: t2("The tariff is not verified.", "the tariff rates"),
  TZ_INVALID: t1("The site time zone cannot be used, so no advice is shown."),
  SITE_DECISIONS_INVALID: t1("A recorded site decision is not valid, so no advice is shown until it is corrected."),
  BASE_CONFIG_MISSING: t1("There is no usable site configuration yet."),
  SITE_CONFIG_NOT_DECIDED: t1("The battery configuration is not fully decided yet."),
  SITECONFIG_INVALID: t1("The decided site values do not make a valid configuration."),
  DEMAND_NOT_AVAILABLE: t1("Overnight use is not available yet, so no charge target is advised."),
  DEMAND_UNKNOWN: t1("Tomorrow's use is missing or not a valid number."),
  DEMAND_INSUFFICIENT: t1("The use figures rest on too little history."),
  INVALID_INPUT: t1("An input to the advice is not valid."),
  INVALID_EVENT: t1("The Saving Session times are not valid."),
  INVALID_WINDOW: t1("The charging window times are not valid."),
  CHARGE_WINDOW: t1("The cheap charging window is open or its state is unknown, so no Dump to Grid is advised."),
  SAVING_SESSION: t1("A Saving Session is running or starts within three hours, so no Dump to Grid is advised."),
  OVERNIGHT_PERIOD_INVALID: t1("The period between one charging window and the next cannot be measured, so overnight use is withheld."),
  DECISIONS_MISSING: t1("The site decisions are missing, so no history is used for learning."),
  NOW_INVALID: t1("The time of this cycle is not valid, so no history is used."),
  INVALID_SESSION: t1("The Saving Session times are not valid."),
  INVERTER_STATUS: t1("The inverter is not reporting a healthy state, so export advice is withheld."),
  INVERTER_NOT_HEALTHY: t1("The inverter is not reporting a healthy state, so export advice is withheld."),
  INVERTER_CLOCK_OFFSET: t1("The inverter clock is out of step, so advice that depends on the window is withheld."),
  LOAD_HISTORY_INSUFFICIENT: t1("There is not enough history of the house's use to forecast it."),
  PV_FORECAST_INSUFFICIENT: t1("There is not enough solar history to rate tomorrow's forecast."),
  PV_FORECAST_IMPLAUSIBLE: t1("Tomorrow's solar forecast is not plausible, so it is not used."),
  PV_NO_OUTPUT_VS_FORECAST: t1("The solar panels made almost nothing on recent days although the forecast said they would, so the forecast is not rated."),
  PLANNING_FLOOR_ADVICE_HONOURS: t3("The advice honours the planning floor."),
  PLANNING_FLOOR_DISPLAY_ONLY: t3("The planning floor is shown but not applied to this advice."),
  VALUE_PROJECTED: t3("A savings range was projected against the baselines."),
});

/** Prefix families: a code with no exact entry takes the first family whose prefix it starts with (tier 2: a check on that topic raised a note). */
const FAMILIES: readonly (readonly [string, string])[] = [
  ["HISTORY_", "your usage history"],
  ["TARIFF_", "the tariff rates"],
  ["VALUE_", "the price estimate"],
  ["TOU_", "the inverter's schedule"],
  ["CHARGE_WINDOW_", "the charging window"],
  ["DST_", "the clock change"],
  ["DECISION_", "site settings"],
  ["EFFICIENCY_", "site settings"],
  ["CAPACITY_", "the battery capacity"],
  ["SITE_", "site settings"],
  ["ACCEPT_", "site settings"],
  ["PHYSICAL_", "site settings"],
  ["PLANNING_FLOOR_", "site settings"],
  ["FEATURE_STOP_", "site settings"],
  ["CALLER_", "site settings"],
  ["BASELINE_", "a comparison baseline"],
  ["RESERVE_HELPER_", "the reserve setting"],
  ["HA_RESERVE_", "the reserve setting"],
  ["PREF_RESERVE_", "the reserve setting"],
  ["FRESHNESS_OVERRIDE_", "freshness settings"],
  ["CONFIG_LIVENESS_", "live readings"],
  ["LIVENESS_", "live readings"],
  ["SNAPSHOT_", "live readings"],
  ["READING_", "live readings"],
  ["INPUT_", "live readings"],
  ["LIVE_INPUTS_", "live readings"],
  ["ONLINE_FLAG_", "live readings"],
  ["TELEMETRY_", "live readings"],
  ["SUPERVISION_", "live readings"],
  ["SOC_", "live readings"],
  ["BATTERY_SIGN_", "live readings"],
  ["CT_SIGN_", "live readings"],
  ["HOUSE_POWER_", "live readings"],
  ["POWER_BALANCE_", "live readings"],
  ["POWER_LOSS_", "live readings"],
  ["LOAD_FALSE_", "live readings"],
  ["PROTECTION_LEVEL_", "live readings"],
  ["PV_", "the solar forecast"],
  ["SOLCAST_", "the solar forecast"],
  ["EVENT_", "the event plan"],
];

/** Codes the integration builds from a name (a decision number, an input name): one pattern each, tried after the exact table. */
const PATTERNS: readonly (readonly [RegExp, Omit<ReasonWords, "known">])[] = [
  [/^DECISION_D[1-9]_OPEN$/, t1("A site decision has not been recorded yet, so battery advice is withheld.")],
  [/^DECISION_D[1-9]_INVALID$/, t1("A recorded site decision is not valid, so no advice is shown until it is corrected.")],
  [/^(?:STALE|UNKNOWN)_[A-Z0-9_]+$/, t2("An input to the advice is out of date or cannot be read.", "live readings")],
];

/** The words shown for a code nothing here knows. The code itself is printed so the owner can pass it on; it is never guessed at. */
export const UNKNOWN_REASON = "ECCO Intelligence gave a reason this card does not know ({code}).";
export const UNKNOWN_CONDITION = "ECCO Intelligence gave a condition this card does not know ({code}).";

const CODE_RE = /^[A-Z][A-Z0-9_]{1,63}$/;
const hasOwn = (o: object, k: string): boolean => Object.prototype.hasOwnProperty.call(o, k);

/** A code that is safe to print: the contract's shape (upper case, digits, underscores), else a fixed placeholder. */
export function safeCode(code: unknown): string {
  return typeof code === "string" && CODE_RE.test(code) ? code : "unreadable code";
}

export type WordsSource = "exact" | "pattern" | "family" | "fallback";

function lookup(code: unknown): { words: Omit<ReasonWords, "known">; source: WordsSource } | null {
  if (typeof code !== "string" || !CODE_RE.test(code)) return null;
  if (hasOwn(EXACT, code)) return { words: EXACT[code] as Omit<ReasonWords, "known">, source: "exact" };
  for (const [re, w] of PATTERNS) if (re.test(code)) return { words: w, source: "pattern" };
  for (const [prefix, topic] of FAMILIES) if (code.startsWith(prefix)) return { words: { tier: 2, words: `A check on ${topic} raised a note.`, topic }, source: "family" };
  return null;
}

/** True when the table has words for this code (an exact entry, a pattern or a family). */
export function isKnownCode(code: unknown): boolean {
  return lookup(code) !== null;
}

/** Where the words of a code come from (the Geek view shows it; a test pins it). */
export function wordsSource(code: unknown): WordsSource {
  return lookup(code)?.source ?? "fallback";
}

/** The words of one reason code. An unknown code returns the honest fallback (known: false, tier 1 so it is shown, never silent). */
export function reasonWords(code: unknown): ReasonWords {
  const hit = lookup(code);
  if (hit) return { ...hit.words, known: true };
  return { tier: 1, words: UNKNOWN_REASON.replace("{code}", safeCode(code)), known: false };
}

/** The same lookup as a clause for a blocker ("Advice is blocked: ..."): lower case start, no full stop. Unknown codes use the condition fallback. */
export function conditionWords(code: unknown): { text: string; known: boolean } {
  const hit = lookup(code);
  if (!hit) return { text: UNKNOWN_CONDITION.replace("{code}", safeCode(code)).replace(/\.$/, ""), known: false };
  const body = hit.source === "family" && hit.words.topic ? `a check on ${hit.words.topic} did not pass` : hit.words.words.replace(/\.$/, "");
  return { text: body.charAt(0).toLowerCase() + body.slice(1), known: true };
}

/** What sets the charge target (the advice's binding_constraint). */
const BINDING: Readonly<Record<string, string>> = Object.freeze({
  DEMAND: "tomorrow's use",
  RESERVE: "your reserve",
  DESIRED_MORNING_SOC: "the morning level you want",
  MAX_SOC: "the highest allowed level",
  CHARGE_WINDOW: "the window length",
  NO_DEMAND_EVIDENCE: "no history of your use yet",
});

/** The words for a binding constraint, or null when it is not a code this table knows (the view then says nothing about it). */
export function bindingWords(code: unknown): string | null {
  return typeof code === "string" && Object.prototype.hasOwnProperty.call(BINDING, code) ? (BINDING[code] as string) : null;
}

export const BINDING_CODES: readonly string[] = Object.freeze(Object.keys(BINDING));
export const EXACT_CODES: readonly string[] = Object.freeze(Object.keys(EXACT));
export const FAMILY_PREFIXES: readonly string[] = Object.freeze(FAMILIES.map((f) => f[0]));

/** Every table string, for the copy lint (the words, the family sentence template, the fallbacks, the binding phrases). */
export function allReasonStrings(): string[] {
  return [
    ...Object.values(EXACT).flatMap((e) => [e.words, ...(e.topic ? [e.topic] : [])]),
    ...FAMILIES.map((f) => `A check on ${f[1]} raised a note.`),
    ...PATTERNS.flatMap((p) => [p[1].words, ...(p[1].topic ? [p[1].topic] : [])]),
    UNKNOWN_REASON.replace("{code}", "SOME_CODE"),
    UNKNOWN_CONDITION.replace("{code}", "SOME_CODE"),
    ...Object.values(BINDING),
  ];
}
