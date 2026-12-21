// Every string of the card, in one place (UI_SPEC 3.0 item 8, COPY_AUDIT Strategy and Intelligence rows, spec deck 5.1.3 and 5.1.4).
// British English, 24 hour clock, "80 %" with a space, kW to one decimal, pounds with two, plain ASCII, at most 200 characters,
// no exclamation mark. `{name}` marks a value the model fills in with fill(); a template never contains a number.
//
// COPY is the PRODUCTION deck: test/copy.test.ts lints every string in it with the Production word lint (no register, lease, snapshot,
// SOC, PV, CT, F4, dead-man, SHADOW, TOU, V1, END as an instruction, no entity id, no advice to press Start). GEEK is the Geek view's
// extra words (it may carry the technical terms) and is linted for ASCII and length only.
//
// The sentence "Advice only: ECCO shows this and applies nothing." is written ONCE per card, in the advice bar (UI_SPEC 5.4: each safety
// sentence once per view). Every dock carries the pill "Advice only" instead. The spec's state details that repeated the sentence
// keep their other half.

/** Replace every {name} of a template. A placeholder with no value stays visible (a test would fail) instead of printing "undefined". */
export function fill(template: string, values: Readonly<Record<string, string | number>>): string {
  return template.replace(/\{([a-zA-Z0-9_]+)\}/g, (m, k: string) => (Object.prototype.hasOwnProperty.call(values, k) ? String(values[k]) : m));
}

export const COPY = {
  name: "Strategy",
  day: { today: "Today", tomorrow: "Tomorrow" },
  dayWord: { today: "today", tomorrow: "tomorrow" },

  pill: {
    advice: "Advice only",
    running: "Running now",
    armed: "Armed",
  },

  /** The one statement that Intelligence applies nothing (spec 5.1.4, verbatim). */
  adviceBar: "Advice only: ECCO shows this and applies nothing.",
  adviceBarLabel: "Advice only",

  status: {
    intelligence: "Intelligence",
    qualityLabel: "Data quality",
    updated: "Updated {time}",
    updatedStale: "Last result {time}, out of date",
    noResult: "No result yet",
    word: {
      ok: "OK",
      okNothing: "OK, nothing to advise",
      blocked: "Blocked",
      noData: "Not enough data",
      starting: "Starting",
      stale: "Out of date",
      paused: "Paused",
      failed: "Self-test failed",
      notPublishing: "Not publishing",
      notRecognised: "Not recognised",
    },
    quality: {
      OK: "OK",
      DEGRADED: "Degraded",
      BLOCKED: "Blocked",
      UNKNOWN: "Unknown",
    },
  },

  /** The state deck (spec 3.6.2 table). Headline and detail per state. */
  state: {
    idle: {
      headline: "No change planned for {day}.",
      detail: "ECCO Intelligence has nothing to advise for this period.",
    },
    planned: {
      headline: "{Day}: charge to {target} % in {from} to {to}.",
      headlineNoWindow: "{Day}: charge to {target} %.",
      dock: "Charge to {target} % in {from} to {to}",
      dockNoWindow: "Charge to {target} %",
      detailNoWindow: "The charging window cannot be read right now, so no time is shown.",
      expected: "Expected: {parts}.",
      partImport: "grid import {x} kWh",
      partSolar: "solar {x} kWh",
      actual: "The Gentle card shows what will actually run.",
      agree: "Intelligence suggests {advice} %. Your Gentle target is {target} %, so they agree.",
      usesYours: "Intelligence suggests {advice} %. Gentle will use your {target} %.",
      usesAdvice: "Intelligence suggests {advice} %. Gentle will use the advice, {used} %.",
      usesClamped: "Intelligence suggests {advice} %. Gentle will use {used} %, the advice kept inside your limits.",
      usesYoursFallback: "Intelligence suggests {advice} %. The advice cannot be used now, so Gentle will use your {target} %.",
      unsure: "Intelligence suggests {advice} %. Your Gentle target is {target} %. The Gentle card shows which one will run.",
      scheduleOnly: "Intelligence suggests {advice} %. The inverter schedule charges to {target} %, and Gentle is not setting a target now. The Gentle card shows which one will run.",
      covers: "This charge covers a cautious estimate of use until the next charge opens at {time}{solar}.",
      coversSolarNone: ", with no solar counted on",
      coversSolar: ", with {x} kWh of solar counted on",
      noTarget: "Intelligence suggests {advice} %. The Gentle card shows which target will run.",
      today: "{Day}: {what} at {time}.",
      todayDetail: "This is what ECCO has been told to do. Intelligence advice does not control it.",
    },
    running: {
      gentle: "Today: Gentle charging is running.",
      free_power: "Today: Free Power is running.",
      dump: "Today: Dump to Grid is running.",
      several: "Today: more than one charge or export is shown as running.",
      none: "Today: nothing is running.",
      unknown: "Today: what is running cannot be read right now.",
      detail: "This is what ECCO is doing now. Intelligence advice does not control it.",
    },
    paused: {
      headline: "Advice is paused (you paused ECCO Intelligence).",
      detail: "No new advice until you switch it back on.",
    },
    stale: {
      headline: "Advice is out of date (last result {time}).",
      headlineNoTime: "Advice is out of date.",
      detail: "No advice figures are shown until a fresh result arrives.",
      lastGood: "Last good result at {time}, not current.",
      clockAhead: "This result is timed ahead of this device's clock, so its validity cannot be checked here.",
      watchdog: "Home Assistant does not see this result as fresh.",
    },
    blocked: {
      headline: "Advice is blocked: {condition}.",
      headlineNoCondition: "Advice is blocked.",
      failed: "Advice is unavailable: the self-test failed.",
      notPublishing: "Advice is unavailable: ECCO Intelligence is not publishing.",
      notRecognised: "Advice is unavailable: its output is not in a form this card can read.",
      detail: "Nothing is applied either way.",
    },
    nodata: {
      headline: "Not enough data yet to advise.",
      starting: "ECCO Intelligence is starting.",
      detail: "Figures appear when ECCO has recent data. Charge finishes: not available (Intelligence gives no finish time).",
      startingDetail: "The first result normally follows within a few minutes.",
      updating: "The advice is being updated.",
    },
  },

  confidence: {
    label: "Confidence",
    todayCaption: "Today follows what is running, so there is no advice to rate.",
    tomorrowCaption: "Lowest of {n}: {parts}.",
    noAdvice: "There is no advice to rate right now.",
    notRatedParts: "Not rated because no confidence is stated for: {parts}.",
    part: { charge: "charge target", solar: "solar", overnight: "overnight use" },
  },

  why: {
    advice: "Why this advice?",
    current: "Why this current?",
    today: "What this is based on",
    statement: "Nothing in this list is applied by ECCO.",
    neverProposes: "ECCO Intelligence never advises Hold battery, Skip tonight or Prepare for power cut. Those are only ever your choice.",
    binding: "The advised level is set by {what}.",
    need: "Planned use overnight is {use} kWh, with {pv} kWh of solar counted on, so the battery needs about {need} kWh.",
    needNoSolar: "Planned use overnight is {use} kWh, with no solar counted on, so the battery needs about {need} kWh.",
    reserve: "The plan stays above your reserve of {x} %, a planning limit inside ECCO.",
    solar: "Tomorrow's solar is forecast at about {x} kWh, so it is {use}.",
    solarCounted: "partly counted on",
    solarNotCounted: "not counted on to cover the night",
    background: "Some background data is limited: {topics}.",
    more: "More notes are listed on the Geek dashboard.",
    none: "ECCO Intelligence gave no reasons for this advice.",
    unreadable: "The reasons cannot be read right now.",
    todayRunning: "Gentle charging is running.",
    todayAuto: "The Gentle plan: {sentence}",
    todayTariff: "The tariff now is {band}, {rate} per kWh.",
    todayTariffBand: "The tariff band now is {band}.",
    todayOutlook: "{time} to your reserve at today's use (estimate).",
    todayOverride: "{label} is on until {until}.",
    todayNone: "Nothing is running, so there is nothing to explain yet.",
    assumptions: "Assumes the charge runs inside its window, use is the cautious level that nine nights in ten stay under, and solar counts only when its forecast is trusted.",
  },

  plan: {
    heading: "Planned actions",
    sun: "Sun forecast",
    sunCaption: "The shape of the sun forecast (Forecast). The total above is ECCO's own figure.",
    now: "now",
    lane: { cheap: "Cheap-rate slot", gentle: "Gentle Charging", free: "Free Power", dump: "Dump to Grid" },
    nothingPlanned: "Nothing planned",
    nothingArmed: "Nothing armed",
    cannotRead: "Cannot be read",
    cheapNote: "{a} to {b}, every night",
    cheapAll: "All day",
    windowNote: "window {a} to {b}",
    windowRunning: "running now, window {a} to {b}",
    runningOutside: "running now, outside the usual window",
    freeNote: "{t}, up to {kw} for {dur}",
    freeNoPower: "{t} for {dur}",
    dumpNote: "{t}, {kw} down to {stop} % for {dur}",
    dumpNoStop: "{t}, {kw} for {dur}",
    dumpNoPower: "{t} for {dur}",
    runningManual: "running now (started by you)",
    suggestedNote: "Saving Session {a} to {b} (suggested, not scheduled)",
    tagSuggested: "Suggested, not scheduled",
    tagArmed: "Armed by you",
    stepNowTime: "Now",
    stepNoTime: "--:--",
    gentleRunning: "Gentle charging is running",
    gentleRunningDetail: "ECCO is charging the battery from the grid inside the window.",
    windowOpened: "Gentle window opened",
    windowOpenedDetail: "Charging happens inside this window, at the current ECCO chooses.",
    windowOpens: "Gentle window opens",
    windowOpensTarget: "Charge to {target} % if nothing changes. ECCO chooses the current.",
    windowOpensNoTarget: "Charge to the target in your settings if nothing changes. ECCO chooses the current.",
    windowCloses: "Window closes",
    windowClosesDetail: "Your original settings are put back when the charge ends.",
    freeStarts: "Free Power starts",
    freeDetail: "{kw} for {dur}, armed by you.",
    freeDetailNoPower: "For {dur}, armed by you.",
    dumpStarts: "Dump to Grid starts",
    dumpDetail: "{kw} down to {stop} %, up to {dur}, armed by you.",
    dumpDetailNoStop: "{kw} for up to {dur}, armed by you.",
    dumpDetailBare: "Up to {dur}, armed by you.",
    exportEvent: "Saving Session export",
    exportEventDetail: "About {kwh} kWh could be exported without going below the minimum.",
    exportEventNone: "The battery can cover the house through the session.",
    dumpAdvice: "Dump to Grid could export about {kwh} kWh",
    dumpAdviceNoKwh: "Dump to Grid could export some energy",
    gridEstimate: "{x} kWh from the grid",
    dumpAdviceStop: "Down to {stop} %. Nothing is scheduled.",
    dumpAdviceBare: "Nothing is scheduled.",
    overrideOn: "{label} is on",
    overrideEnds: "{label} ends",
    overrideUntil: "Until {until}. {effect}",
    overrideEffect: {
      hold_battery: "ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",
      skip_tonight: "ECCO will not start tonight's Gentle charge.",
      prepare_power_cut: "ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup.",
    },
    overrideHeld: "An override record cannot be read, so this list may be missing one.",
    exportHeld: "Exports are held by an override or a power-cut reserve.",
    cannotListAll: "Some sources cannot be read, so this list may be missing an action.",
    estimateUpTo: "up to {x} kWh",
    estimateAbout: "about {x} kWh",
  },

  tiles: {
    charged: { label: "Charged so far", sub: "battery, today" },
    toAdd: { label: "Still to add", sub: "{n} points to go", subNoPoints: "to reach tonight's target", subDone: "the target is reached" },
    importSoFar: { label: "Grid import so far", sub: "whole house, today" },
    solarSoFar: { label: "Solar so far", sub: "of {x} kWh forecast today", subNoForecast: "no forecast for today to compare" },
    solarForecast: { label: "Solar forecast", sub: "ECCO's own figure" },
    morning: { label: "Battery tomorrow morning", sub: "after the charge", subNoTime: "After the charge.", subAt: "At {time}, after the charge.", subRange: " Likely {lo} to {hi} %.", subConfidence: " Confidence: {word}." },
    gridEnergy: { label: "Grid energy for the charge", sub: "planned for the overnight charge", na: "The start level is known only when the window opens." },
    weather: { label: "Weather", subTemp: "{hi} / {lo} {unit}", subRain: ", rain {x} {punit}", subTempOnly: "{hi} {unit}" },
    why: {
      noAdvice: "ECCO Intelligence has nothing to say about this yet.",
      blocked: "ECCO Intelligence has this figure blocked.",
      insufficient: "ECCO Intelligence has too little data for this figure yet.",
      noFigures: "ECCO Intelligence has no current figures.",
      none: "ECCO Intelligence has no figure for this.",
    },
    headToday: "Energy so far and cost",
    headTomorrow: "Estimated energy and cost",
    na: "Not available",
    notSetUp: "This is not set up on this dashboard.",
    needs: "Needs {what}.",
  },

  cost: {
    labelToday: "Cost of tonight's charge",
    labelTomorrow: "Cost of tomorrow's charge",
    between: "between {a} and {b}",
    note: "Estimate: grid energy times the lowest and the highest rate of the day, assuming 0.90 charge efficiency.",
    noTariffToday: "No verified tariff, so no price is shown. The energy figures above still apply.",
    noTariffTomorrow: "Tomorrow's import rates are not all published yet and today's rates cannot be read, so no price is shown. ECCO will not price it from a guess.",
    noTariffTomorrowRead: "Tomorrow's rates cannot be read right now, so no price is shown.",
    notSetUpTomorrow: "Tomorrow's rates are not set up on this dashboard, so no price is shown.",
    estimateToday: "Estimate, today's rates",
    noteTodayRates: "Grid energy times the lowest and the highest of today's rates, because tomorrow's import rates are not all published yet. Assumes 0.90 charge efficiency.",
    noEnergy: "The energy for the charge is not stated yet, so no price is shown.",
    negative: "A rate is below zero, which this card does not price.",
    noWindow: "The charging window cannot be read, so the rates that apply are not known.",
  },

  dock: {
    openStrategy: "Open strategy",
    solarForecast: "Solar forecast {x} kWh",
    lowestOf: "lowest of {n}",
    weatherLine: "{cond}, {temps}",
  },

  notes: {
    noTimeZone: "The time zone is not known, so today and tomorrow cannot be placed.",
    noClock: "The clock is not available, so nothing is dated.",
    failed: "The strategy cannot be worked out right now.",
  },

  aria: {
    lanes: "Planned actions over 24 hours. Solid bars are real, hatched bars are planned.",
    sun: "Sun forecast over 24 hours",
    confidence: "Confidence: {word}",
    dock: "{day}: strategy",
  },
} as const;

/** The Geek view's extra words (the technical terms live here and nowhere else). */
export const GEEK = {
  banner: "SHADOW MODE - advice only, nothing is applied",
  codes: "Reason codes",
  blockers: "Blocker codes",
  source: "Source",
  ids: "Entities",
  age: "Result age",
  status: "Status",
  generated: "Generated",
  valid: "Valid until",
  withheld: "Figures withheld",
  withheldNo: "no",
  pause: "Pause switch",
  watchdog: "Watchdog",
  integration: "Integration",
  notRated: "not rated",
  blockersWord: "blockers",
  label: "Geek",
  tiers: "Tier {n}",
  unknownCode: "unknown to this card",
  confidenceItems: "Item confidence",
} as const;

/** Production strings only (the ones the Production lint covers). */
export function productionStrings(): unknown {
  return COPY;
}
