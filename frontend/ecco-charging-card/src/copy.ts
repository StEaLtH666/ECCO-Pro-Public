// Every string the Charging card prints (UI_SPEC 3.0 item 8, 5.1, 5.3, 5.4; COPY_AUDIT section 10; DATA_MAP 3.7, 4.1).
//
// One file, so the text lint of UI_SPEC 6.4 reads one place. British English, 24 hour clock, "80 %" with a space, kW to one decimal,
// plain ASCII, at most 200 characters, no exclamation mark. Production words only: no register, lease, snapshot, SOC, PV, CT, F4,
// dead-man, SHADOW, fallback, V1, TOU, END as an instruction, Force or Accept. Nothing here advises END, Force, Accept, Start or a raise.
//
// Strings that carry values are functions: the model passes the values in, the view prints what comes back. A function never prints a
// number it was not given, and the model never gives it one it could not read.

const cap = (s: string): string => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);

export const COPY = {
  // ---- names, eyebrows, kinds
  cardName: "ECCO Charging",
  config: {
    title: "ECCO Charging: the card is not set up correctly.",
    notConfigured: "Not configured.",
    waiting: "Waiting for Home Assistant.",
    zone: "Home Assistant's time zone is not known, so times are not shown.",
    pickerDescription: "The master Charging card and the Gentle Charging interface: progress, actual power, target, expected finish, the charging window and why.",
  },
  eyebrowGentle: "Gentle Charging",
  eyebrowTonight: "Tonight's charge",
  eyebrowCharging: "Charging",
  kind: { measured: "Measured", estimate: "Estimate", setting: "Setting", reported: "Reported" },
  advicePill: "Advice only",

  // ---- state pills (the word beside the headline)
  pill: {
    planned: "Planned",
    planned_not_ready: "Not ready",
    charging: "Charging",
    charging_no_charge: "No charge",
    reduced: "Reduced",
    held: "Held",
    ending: "Ending",
    stopping: "Stopping",
    target_reached: "Target reached",
    window_over: "Window over",
    skipped: "Skipped",
    held_off: "Held off",
    stopped: "Stopped",
    fault: "Needs you",
    off: "Off",
    no_plan: "No plan",
    unknown: "Unknown",
    needs_look: "Needs a look",
  },

  // ---- the three large figures
  figure: {
    power: "Actual power",
    finish: "Expected finish",
    target: "Target",
  },
  powerSub: {
    charging: "into the battery",
    none: "No charge measured",
    notReporting: "Not reporting",
    notStarted: "Not charging yet",
  },
  finishSub: {
    estimate: "not guaranteed",
    notStarted: "No forecast until the charge starts",
    noForecast: "No forecast: an input cannot be read.",
    noCurrent: "No forecast: the current ECCO will ask for is not known.",
    done: "Target reached",
    over: "The window is over",
    nothing: "Nothing left to add",
    notInTime: "Not in time",
    noChargeMeasured: "No forecast: no charge is measured",
    held: "No forecast while held",
    notCharging: "Not charging",
  },
  targetSub: {
    none: "No target set",
    zero: "This slot charges nothing (target 0 %)",
    configured: "your configured target",
    table: "your configured target (from the inverter table)",
    manual: "your manual target",
  },
  notAvailable: "Not available",
  dashes: "--",

  // ---- the Cost tile (UI5 lane C, owner item 5): worked out only from the tariff layer's price lists (src/model/cost.ts); "Not available, No verified tariff" whenever there is no price for EVERY
  // half-hour of the window, and then a line that says why. An estimate (a slot of today's rates standing in for tomorrow's) always says "Estimate, today's rates".
  cost: {
    label: "Cost of tonight",
    value: "Not available",
    sub: "No verified tariff",
    estimateLabel: "Estimate, today's rates",
    publishedLabel: "At the published rates",
    batteryOnly: "Battery charge only, no standing charge and no house use.",
    tomorrowPartly: "Tomorrow's rates are not all published yet.",
    tooShort: "The window is too short to add it all, so this is for what it can add.",
    why: {
      gap: "Rates are missing for part of the charging window, so no cost is worked out.",
      negative: "A rate in the window is below zero, so no cost is shown.",
      no_window: "There is no charging window to price.",
      no_energy: "The energy to add cannot be worked out: the battery size or level is not known.",
      no_power: "The charging current is not known, so the cost cannot be worked out.",
    },
  },

  // ---- "In use now" (UI5 lane C, owner items 5 and 8): what the system is actually using, apart from your manual settings
  inUse: {
    title: "In use now",
    labels: {
      control: "In control",
      window: "Charging window",
      chargesTo: "Charges to",
      level: "Battery level now",
      toAdd: "Still to add",
      requested: "Requested current",
      actual: "Actual current",
      finish: "Expected finish",
      room: "Room for charging",
      rate: "Why this rate",
    },
    control: {
      inverter: "The inverter's own schedule. Gentle Charging is off.",
      auto: "Gentle Charging, current chosen by ECCO (Auto).",
      manual: "Gentle Charging, current set by you (Manual).",
      unknown: "Not known: the Gentle Charging settings cannot be read.",
    },
    chip: {
      inverter: "Inverter schedule",
      gentle: "Gentle Charging",
      manual: "Your manual settings",
      none: "Nothing set",
      unknown: "Not known",
    },
    window: { none: "None", noneNote: "No charging window is set.", manualNote: "From your manual finish time. There is no start time." },
    notSet: "Not set",
    notAvailable: "Not available",
    kindEstimate: "Estimate",
    switchOnLead: "To switch on automatic charging you need:",
    switchOnUnreadable: "a readable readiness status",
    actualNone: "No charge measured",
    actualNoneNote: "Nothing is going into the battery.",
    actualNotReporting: "Not reporting",
    actualNotReportingNote: "The battery readings are not fresh.",
    roomNote: "This is what the start check would allow now. It is a limit, not a promise.",
  },

  // ---- window and rail
  window: {
    none: "No charging window is set.",
    slotsUnreadable: "The inverter's time slots cannot be read, so tonight's window is not shown.",
  },
  rail: {
    now: "now",
    est: "est.",
    finishBy: "finish by",
    aim: "aim",
    over: "Window over",
  },

  // ---- the house import meter (the only place the ceiling sentence is written on the Gentle screen)
  meter: {
    label: "House import now",
    notTrusted: "Meter not trusted",
    notTrustedWhy: "The house import reading is not trusted right now.",
    notReporting: "The house import reading is not available.",
    setByYou: "set by you",
    note: "The limit is never raised. If the house needs the power, ECCO lowers its own charging first.",
  },

  // ---- why box
  why: {
    title: "Why",
    unavailable: "The Gentle charge status is not available.",
    onGeek: "The full status sentence is on the Geek dashboard.",
    assumptionsTitle: "How this is worked out",
    fullNote: "The battery may take longer near full.",
    unknownReason: "ECCO Intelligence gave a reason this card does not know.",
  },

  // ---- the why box folded on a phone (HA7): the heading says what is inside, the status line is the package's own sentence; the held line says why the panel cannot fold
  whyFold: {
    title: "Why this charge",
    hint: "What is in use, the reason and the cost",
    held: "Kept open: the charge is held, reduced or needs a look.",
  },

  // ---- controls
  controls: {
    changeTarget: "Change target",
    // UI5: the target of tonight lives in the inverter's schedule, so the button says so and goes to the slot editor
    changeTargetInSettings: "See the inverter schedule",
    setInSettings: "Set the target in Settings and Scheduling.",
    manualSheetNote: "These are your manual settings. They are used only when the inverter has no charging slot that applies.",
    manualTarget: "Target battery level (%)",
    manualFinish: "Finish by (HH:MM)",
    editsWords: "This edits your manual target and manual finish time, not the inverter table.",
    save: "Save",
    cancelEdit: "Cancel",
    invalidTarget: "The target must be a whole number from 0 to 100.",
    invalidFinish: "The finish time must be a time such as 05:30.",
    skip: "Skip tonight",
    skipIsOn: "Skip tonight is on. Cancel",
    skipNote: "Skip tonight holds back ECCO's Gentle charge for tonight. It does not change the inverter's own cheap-rate charging.",
    skipUnavailable: "Skip tonight is not available:",
    stopPointer: "Stop it with STOP GRID CHARGING at the top of the page.",
    settingsNote: "Target and finish time are settings; changing them never starts a charge.",
    openGentle: "Open Gentle Charging",
    navigating: "Opening",
  },

  // ---- safety lines that must stay visible
  safety: {
    stopPointerStopped: "STOP GRID CHARGING stays at the top of the page if grid charging is still running.",
    refusalHead: "Why a start was refused",
  },

  // ---- settings view (Settings and Scheduling)
  settings: {
    title: "Gentle Charging settings",
    mode: "Mode",
    modeAuto: "Auto",
    modeManual: "Manual",
    modeHint: "Auto: ECCO chooses the current. Manual: you choose it.",
    modeUnreadable: "The mode cannot be read, so ECCO treats it as Manual.",
    current: "Current",
    currentAuto: "chosen by ECCO (read only)",
    currentWaiting: "waiting for measurements",
    currentNotSet: "not set",
    currentRange: "5 A to 185 A, in steps of 5 A.",
    target: "Target battery level",
    targetHint: "0 % to 100 % (0 means not set).",
    finish: "Finish by",
    finishHint: "A time of day such as 05:30.",
    rule: "ECCO picks the charging current and the dongle enforces the limits. Your target and window decide when it starts and where it stops.",
    neverStarts: "These settings never start a charge.",
    status: "Status",
    // UI5 lane C (owner item 5, decision D7): "In use now" first, then your manual pair folded as "not in use" with the reason it differs
    inUseTitle: "In use now",
    gentleControls: "Gentle Charging controls",
    manualTitleSpare: "Your manual settings (not in use)",
    manualTitleInUse: "Your manual settings (in use)",
    manualSpare: "Manual settings are a spare. ECCO uses them only when the inverter has no charging slot that applies.",
    manualIgnoredToday: "Today the inverter slot applies, so they are ignored.",
    manualNoSlot: "No inverter slot applies, so ECCO is using these.",
    manualTargetLabel: "Target battery level",
    manualFinishNote: "Not used until a target is set.",
    seeSchedule: "See the inverter schedule",
    scheduleNote: "The charging window and target in use come from the inverter's time slots. Change them in the slot editor on this page.",
  },

  // ---- master view
  master: {
    title: "Charging",
    summaryLead: "Tonight",
    ready: "Ready.",
    notReady: "Not ready.",
    readyAttended: "Ready, but only when you start it.",
    readinessUnknown: "Readiness cannot be read.",
    freePowerSlot: "Free Power",
    pillReady: "Ready",
    // UI5 (owner item 7): "Ready" only when something can really start; otherwise Not ready (a start would not go through) or Standby (nothing is planned and nothing is running)
    pillNotReady: "Not ready",
    pillStandby: "Standby",
    pillRunning: "Running",
    pillHeld: "Held",
    pillNeedsYou: "Needs you",
    // a Free Power session that is scheduled, ended for safety or cannot be read takes the head from Standby (the kit's own pill words)
    pillScheduled: "Scheduled",
    pillEnded: "Ended",
    pillUnavailable: "Unavailable",
    // Free Power's own flag is on while the session cannot be shown as running (its restore waits, the inverter is busy, a reading is missing): its settings may still be in force
    pillStillOn: "Still on",
    fpEnding: "Free Power is ending. Its settings are waiting to be put back.",
    fpStarting: "Free Power is starting or ending.",
    fpDeferredOn: "Charging may carry on until your settings are back.",
    fpDeferredOff: "Waiting for the inverter. ECCO retries by itself.",
    fpBusyOn: "Your original settings are put back at the end.",
    fpUnreadableOn1: "Its settings may still be changed.",
    fpUnreadableOn2: "If grid charging is still running, use STOP GRID CHARGING at the top.",
    // Free Power's own on flag cannot be read at all: it is not known whether a session is running, so nothing is said about starting, and the stop pointer is the same one
    fpUnknownIfOn: "Free Power cannot be read right now, so it is not known whether it is on.",
    fpUnknownIfOn1: "If it is on, its settings may still be changed.",
    idle: "No charging session is running.",
    freePowerRunning: "Free Power is running.",
    // Free Power is running but the measured charging power says otherwise: said in words, never a requested number in its place
    freePowerNoCharge: "No charge is being measured right now.",
    freePowerPowerNotReporting: "The charging power is not being reported, so no figure is shown.",
    open: "Open",
    close: "Close",
  },

  // ---- states
  unknownGeneric: "Gentle Charging cannot be read. Nothing new will start; charging already running is watched by the dongle.",
  unknownDetail: "Progress, power and finish time: not available (never shown as 0).",
  statusFallback: "Gentle charging status cannot be read. Nothing new will start.",
  detailsGeek: "Details: Geek dashboard.",
  recoveryPointer: "Open Geek dashboard, Recovery.",
} as const;

// ---------------------------------------------------------------------------------------------------------------------------------
// the word tables (Production words; the status strip carries the same closed lists, a test keeps the keys in step)
// ---------------------------------------------------------------------------------------------------------------------------------

/** Readiness blockers in words. Entries that the strip words differently are written here in Production words. */
export const BLOCKER_WORDS: Readonly<Record<string, string>> = Object.freeze({
  AUTOMATION_DISABLED: "Gentle automation is switched off",
  RECOVERY_LATCH: "a recovery is waiting to be cleared",
  DONGLE_UNAVAILABLE: "the dongle is not reporting",
  FIRMWARE_NOT_R1: "the dongle firmware is not the expected release",
  SUPERVISION_UNSTABLE: "the Home Assistant link has not been steady for 10 minutes",
  URM_NOT_READY: "recovery is not ready",
  PROFILE_NOT_VALID: "the saved profile is not valid",
  LIVE_NOT_MATCH: "the inverter does not match the saved profile",
  IMPORT_DATA_UNTRUSTED: "the grid measurement is not trusted",
  OVERRIDE_ACTIVE: "an override (Hold battery, Skip tonight or Prepare for power cut) is on",
  PLAN_INVALID: "there is no valid plan right now",
  NO_HEADROOM: "there is not enough import headroom",
  LEGACY_NOT_RETIRED: "an older writer is not yet confirmed retired",
  OWNER_NOT_PRESENT: "no commissioning session is open",
  UNATTENDED_NOT_ALLOWED: "unattended charging is not allowed yet",
  ALERT_DRILL_STALE: "the alert drill is more than 30 days old",
  RESTORE_MODE_NOT_FULL: "the dongle recovery mode is not FULL (set it to FULL in the Recovery panel)",
  OUTSIDE_WINDOW: "it is outside the charging window",
});
export const BLOCKER_UNKNOWN = "a start condition is not met";

/** UI5 (owner item 5): the plan blocker, said the way the law's own text explains it. Outside the charging window "no window is open" is the normal state, not a fault. */
export const PLAN_WORDS: Readonly<Record<string, string>> = Object.freeze({
  WINDOW_UNDERIVABLE: "no charging window is open right now",
  TARGET_INVALID: "no target battery level is set",
});

/**
 * UI5 (decision D3, owner item 5): what each readiness blocker asks for, said as a thing you need ("To switch on automatic charging you need: ..."). Calm: it names no control to press and
 * never advises raising a limit. The keys are the readiness blockers of BLOCKER_WORDS (a test keeps them in step).
 */
export const NEED_WORDS: Readonly<Record<string, string>> = Object.freeze({
  AUTOMATION_DISABLED: "Gentle automation switched on",
  RECOVERY_LATCH: "the recovery cleared",
  DONGLE_UNAVAILABLE: "the dongle reporting",
  FIRMWARE_NOT_R1: "the expected dongle firmware",
  SUPERVISION_UNSTABLE: "a steady Home Assistant link for 10 minutes",
  URM_NOT_READY: "recovery ready",
  PROFILE_NOT_VALID: "a valid saved profile",
  LIVE_NOT_MATCH: "the inverter matching the saved profile",
  IMPORT_DATA_UNTRUSTED: "a trusted grid measurement",
  OVERRIDE_ACTIVE: "no override on (Hold battery, Skip tonight or Prepare for power cut)",
  PLAN_INVALID: "a valid plan",
  NO_HEADROOM: "enough import headroom",
  LEGACY_NOT_RETIRED: "the older charging writer confirmed retired",
  OWNER_NOT_PRESENT: "a commissioning session opened by you",
  UNATTENDED_NOT_ALLOWED: "unattended charging allowed by you",
  ALERT_DRILL_STALE: "an alert drill within the last 30 days",
  RESTORE_MODE_NOT_FULL: "the dongle recovery mode set to FULL",
  OUTSIDE_WINDOW: "to be inside the charging window",
});
export const NEED_PLAN_WORDS: Readonly<Record<string, string>> = Object.freeze({
  WINDOW_UNDERIVABLE: "a charging window that is open now or opens within 12 hours",
  TARGET_INVALID: "a target battery level above 0 %",
});

/** Start inhibits in words (the closed list of the strip, in Production words). Overrides carry the owner's rewrites SS-09 to SS-11. */
export const INHIBIT_WORDS: Readonly<Record<string, string>> = Object.freeze({
  RECOVERY_LATCH: "A recovery is waiting to be cleared, so no charge will start.",
  SKIP_TONIGHT: "Skip tonight is on: no charge will start tonight.",
  HOLD_BATTERY: "Hold battery is on: ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",
  PREPARE_POWER_CUT: "Prepare for power cut is on: ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup.",
  PROFILE_NOT_VALID: "The saved profile is not valid, so charging will not start.",
  PROFILE_MISMATCH: "The inverter no longer matches the saved profile, so charging will not start.",
  SUPERVISION_NOT_STABLE: "The Home Assistant link is not steady yet, so charging will not start.",
  CT_UNTRUSTED: "The grid measurement is not trusted, so charging will not start.",
  OTHER_LEASE: "Another ECCO operation is running, so a new one will not start.",
  DEADMAN_SUSPECT: "Home Assistant has been quiet for a while, so a new charge will not start.",
});
/** The non-override start inhibits as a short phrase for the "not ready" line. */
export const INHIBIT_PHRASE: Readonly<Record<string, string>> = Object.freeze({
  RECOVERY_LATCH: "a recovery is waiting to be cleared",
  PROFILE_NOT_VALID: "the saved profile is not valid",
  PROFILE_MISMATCH: "the inverter no longer matches the saved profile",
  SUPERVISION_NOT_STABLE: "the Home Assistant link is not steady yet",
  CT_UNTRUSTED: "the grid measurement is not trusted",
  OTHER_LEASE: "another ECCO operation is running",
  DEADMAN_SUSPECT: "Home Assistant has been quiet for a while",
});
export const INHIBIT_UNKNOWN = "A start condition is not met, so charging will not start.";

export const OVERRIDE_TOKENS: readonly string[] = ["SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT"];
/** What each override means for tonight's charge (the rest of the strip's sentence after "X is on:"). */
export const OVERRIDE_DETAIL: Readonly<Record<string, string>> = Object.freeze({
  HOLD_BATTERY: "ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",
  PREPARE_POWER_CUT: "ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup.",
  SKIP_TONIGHT: "No charge will start tonight.",
});
export const OVERRIDE_NAME: Readonly<Record<string, string>> = Object.freeze({
  SKIP_TONIGHT: "Skip tonight",
  HOLD_BATTERY: "Hold battery",
  PREPARE_POWER_CUT: "Prepare for power cut",
});

/** Why the target is what it is (the strip's BASIS_TEXT, in Production words). */
export const BASIS_WORDS: Readonly<Record<string, string>> = Object.freeze({
  CONFIGURED: "your configured target",
  INTENT_ACCEPTED: "Intelligence's target, accepted",
  INTENT_CLAMPED: "Intelligence's target, limited by your bounds",
  INTENT_INVALID_FALLBACK: "Intelligence advice was not usable, so your configured target",
  UNAVAILABLE: "no target available",
});

/** The dongle's own refusal, in plain words (UI_SPEC 5.1.5). The unknown form is for a name this table does not have. */
export const REFUSAL_WORDS: Readonly<Record<string, string>> = Object.freeze({
  R_START_RECOVERY_REQUIRED: "Not started: a recovery is open. Clear it on the Geek dashboard first.",
  R_START_SKIP_TONIGHT: "Not started: Skip tonight is on.",
  R_START_OVERRIDE_ACTIVE: "Not started: Hold battery or Prepare for power cut is on.",
  R_START_PROFILE_NOT_VALID: "Not started: there is no valid saved profile. Review and save it on the Geek dashboard.",
  R_START_PROFILE_MISMATCH: "Not started: the inverter no longer matches the saved profile (Gentle only).",
  R_START_SUPERVISION_NOT_STABLE: "Not started: the Home Assistant link is not steady yet.",
  R_START_CT_UNTRUSTED: "Not started: the grid measurement is not trusted.",
  R_START_NO_HEADROOM: "Not started: there is not enough spare grid import room right now.",
  R_START_OTHER_LATCH: "Not started: another operation is waiting to be put back.",
  R_DUMP_START_CLOCK_MARGIN: "Not started: a cheap-rate charging slot starts within 5 minutes.",
  R_RAISE_NO_HEADROOM: "Held: not enough spare import room to raise the current safely. Nothing was changed.",
  R_F4_LATCHED: "Not changed: a recovery is open.",
});
export const REFUSAL_UNKNOWN = "Not started: refused, retry later. Tell the owner if it persists.";

/** Words for Intelligence's charge-target advice (a stop-gap for lane C's reasonWords: see the handover). Codes are never printed. */
export const BINDING_WORDS: Readonly<Record<string, string>> = Object.freeze({
  DEMAND: "what the house is expected to use overnight",
  RESERVE: "your reserve plus a margin",
  DESIRED_MORNING_SOC: "the battery level you want in the morning",
  MAX_SOC: "the most the battery can hold",
  CHARGE_WINDOW: "how much the charging window can add",
  NO_DEMAND_EVIDENCE: "not having enough evidence yet of what the house uses overnight",
});
export const REASON_CLAUSES: Readonly<Record<string, string>> = Object.freeze({
  TARGET: "the target covers what the house is expected to use",
  SHORTFALL: "even a full charge may not cover the whole period",
  CHARGE_WINDOW_LIMIT: "the window cannot reach the target at the charging power allowed",
  CONSERVATIVE_DEMAND_DEFAULT: "overnight use is still a cautious default, not learned yet",
  RETAIN_BATTERY: "there is not enough evidence to charge to less than full",
  PV_CREDIT_IGNORED: "a solar credit was not used",
  SOC_NOT_FRESH: "the battery level reading is old",
  WINDOW_NOT_OPEN: "the window has not opened yet",
  CHANGED: "the target moved since the last advice",
});

// ---------------------------------------------------------------------------------------------------------------------------------
// state texts (headline, detail)
// ---------------------------------------------------------------------------------------------------------------------------------

export const T = {
  plannedHeadline: (target: number, by: string): string => `Tonight: charge to ${target} % by ${by}.`,
  tonightCharging: (target: number): string => `Charging to ${target} %`,
  tonightPlanned: (target: number, by: string): string => `Charge to ${target} % by ${by}`,
  plannedAttendedHeadline: "Ready, but ECCO will not start it by itself.",
  plannedDetail: (window: string | null, targetWords: string, currentSentence: string | null): string =>
    [window ? `Window ${window}.` : "", `Target: ${targetWords}.`, currentSentence ?? ""].filter(Boolean).join(" "),
  plannedAttendedDetail: (target: number, by: string, window: string | null): string =>
    `Tonight: charge to ${target} % by ${by}${window ? ` (window ${window})` : ""}. Unattended charging is not switched on.`,
  windowText: (a: string, b: string): string => `${a} to ${b}`,
  manualFinish: (b: string): string => `Finish by ${b}`,
  aboutCurrentAuto: (n: number): string => `About ${n} A, chosen by ECCO (Auto).`,
  aboutCurrentManual: (n: number): string => `About ${n} A, set by you (Manual).`,

  notReadyHeadline: "Not ready for tonight.",
  notReadyDetail: (words: readonly string[]): string => {
    const first = words[0];
    if (!first) return "Tonight's charge will not start until this is fixed.";
    const second = words[1];
    const more = words.length - 2;
    const list = second ? `${cap(first)}; ${second}${more > 0 ? ` (${more} more)` : ""}` : cap(first);
    return `${list}. Tonight's charge will not start until this is fixed.`;
  },

  chargingHeadline: (soc: number | null, target: number | null): string =>
    soc !== null && target !== null ? `Charging: ${soc} % of ${target} %.` : target !== null ? `Charging towards ${target} %.` : "Charging.",
  chargingDetailFallback: (a: number | null, mode: "Auto" | "Manual" | null): string =>
    a !== null ? `Charging at ${a} A${mode ? ` (${mode})` : ""}.` : "Charging.",

  noChargeHeadline: "Gentle is open, but no charge is measured.",
  noChargeDetail: (shows: string | null): string =>
    `${shows ? `The battery shows ${shows}.` : "The battery power cannot be read."} It may be full, the import limit may be at its floor, or the reading is old.`,

  reducedHeadline: (a: number | null): string =>
    a !== null ? `Reduced to ${a} A because the house is using more power.` : "Reduced because the house is using more power.",
  reducedDetail: "ECCO only ever lowers its own charging when the house needs power. It can go back up when the load drops.",

  heldHeadline: (until: string): string => `Held. ECCO will not raise the current until ${until}.`,
  heldDetail: "Charging continues at the current it has, or stops, as the dongle decides.",
  heldUntil: {
    recovery: "recovery is cleared",
    link: "the Home Assistant link is steady again",
    override: "the override ends",
    generic: "the hold ends",
  },

  endingHeadline: "Putting the inverter settings back.",
  endingDetailFallback: "ECCO is putting the inverter settings back the way they were.",

  stoppingHeadline: "Stopping grid charging. Confirming it has stopped.",
  stoppingDetail: "The strip shows the result.",

  reachedHeadline: (t: number): string => `Target reached (${t} %).`,
  reachedDetail: "Grid charging stopped as planned. ECCO puts the cheap-rate charge back on after the window ends.",

  overHeadline: (end: string, soc: number | null): string => `The charging window ended at ${end}.${soc !== null ? ` Battery ${soc} %.` : " Battery level not available."}`,
  skippedHeadline: "Tonight's charge is skipped (Skip tonight is on).",
  skippedDetail: "Cancel Skip tonight to charge tonight.",
  heldOffHeadline: (name: string): string => `Tonight's charge will not start: ${name} is on.`,
  heldOffTail: "Cancel it on the Controls card.",

  stoppedHeadline: (why: string): string => `ECCO stopped grid charging (${why}).`,
  stoppedDetail:
    "Check the inverter display: Grid ticks should be off. Do not change settings. Nothing new will start until recovery is cleared (Geek dashboard, Recovery).",
  stoppedWhy: {
    open: "a recovery is open",
    unreadable: "the recovery state cannot be read",
  },
  latchUnreadableDetail:
    "ECCO cannot read its recovery state, so it treats ECCO as stopped until it can. Nothing new will start. Charging already running is watched by the dongle.",

  faultHeadline: "Grid charging may NOT have stopped. At the inverter display untick Grid on every slot now.",
  faultDetail: {
    unconfirmed: "The stop could not be confirmed. ECCO is retrying every 15 seconds.",
    needsOwner: "ECCO could not confirm that grid charging stopped. Nothing new will start.",
    untrusted: "The grid measurement is not trusted while ECCO is charging. ECCO has lowered the current and stops grid charging within 30 seconds. Change nothing.",
    inverterLink: "The dongle cannot talk to the inverter, so it cannot stop grid charging. At the display untick Grid on every slot.",
  },
  tickOverdue: "A cheap-rate charge tick was left off after a planned stop and has not been put back. Tomorrow's cheap charge will not run.",

  offHeadline: "Gentle Charging is off.",
  offDetail: "ECCO will not start a charge by itself. (Switch it on: Geek dashboard, Readiness.) The inverter still charges on its own schedule in any time slot that has grid charging ticked.",
  // the master head's line under "Gentle Charging is off.": the short form of the same fact, said only as far as it is true (a time slot with grid charging ticked; none ticked, nothing charges)
  offInverter: "The inverter still charges in any time slot that has grid charging ticked.",
  // Free Power that is still on while it cannot be shown as running: the measured charging power (a dash when it cannot be read, never a requested number) is in the sentence
  fpStillOnDeferred: (kw: string): string => `Free Power is still on (charging power ${kw}). Its settings are waiting to be put back.`,
  fpOnBusy: (kw: string): string => `Free Power is on (charging power ${kw}). It is starting or ending.`,
  fpOnUnreadable: (kw: string): string => `Free Power is on (charging power ${kw}), but part of it cannot be read right now.`,
  // a dated Free Power is armed but its start is held
  fpArmedHeld: (when: string | null, reason: string): string => `Free Power is armed${when ? ` for ${when}` : ""}, but held: ${reason}.`,
  noPlanHeadline: "No charge is planned: no target or finish time is set.",
  noPlanDetail: "Set the target in Settings and Scheduling.",
  zeroTargetDetail: "This slot charges nothing (target 0 %). Set the target in Settings and Scheduling.",

  unknownHeadline: COPY.unknownGeneric,
  unknownDetail: COPY.unknownDetail,

  floorNote: (text: string): string => text,
} as const;

// ---------------------------------------------------------------------------------------------------------------------------------
// the figures, chips and small texts
// ---------------------------------------------------------------------------------------------------------------------------------

export const F = {
  chipCurrent: (a: number, auto: boolean): string => `${a} A, ${auto ? "chosen by ECCO" : "set by you"}`,
  chipCurrentNext: (a: number, auto: boolean): string => `will ask for ${a} A, ${auto ? "chosen by ECCO" : "set by you"}`,
  chipCurrentNone: "-- A, waiting for measurements",
  chipPoints: (points: number, kwh: string | null): string => `${points} points to go${kwh ? `, about ${kwh} kWh` : ""}`,
  chipWindow: (a: string, b: string): string => `Window ${a} to ${b}`,
  chipOpens: (inText: string): string => `Opens in ${inText}`,
  chipAdvice: (n: number): string => `Advice only: Intelligence suggests ${n} %`,
  predicted: (n: number): string => `Predicted ${n} %`,
  pointsToGo: (n: number): string => `${n} points to go`,
  reachSub: (reach: number, end: string, target: number): string => `At this rate about ${reach} % by ${end}, not ${target} %.`,
  finishTilde: (hm: string): string => `~${hm}`,
  finishLine: (hm: string): string => `Finish by ${hm}`,
  railNow: (hm: string): string => `now ${hm}`,
  railEst: (hm: string): string => `${hm} est.`,
  railFinishBy: (hm: string): string => `finish by ${hm}`,
  railAim: (hm: string): string => `aim ${hm}`,
  railOpens: (inText: string): string => `Opens in ${inText}`,
  meterValue: (kw: string, limit: string): string => `${kw} kW of the ${limit} kW limit`,
  meterValueW: (w: string, limit: string): string => `${w} W of the ${limit} kW limit`,
  meterNotes: (setByYou: boolean): string => (setByYou ? COPY.meter.setByYou : ""),
  tonightSummary: (window: string | null, target: number | null, current: number | null, mode: "Auto" | "Manual" | null, readiness: string): string => {
    const parts: string[] = [];
    parts.push(window ? `Tonight ${window}` : "Tonight: no window set");
    if (target !== null) parts[0] = `${parts[0]}, to ${target} %`;
    if (current !== null) parts[0] = `${parts[0]}, about ${current} A${mode ? `, ${mode}` : ""}`;
    return `${parts[0]}. ${readiness}`;
  },
  goalAria: (level: string | null, target: string | null, predicted: string | null): string =>
    `Battery level ${level ?? "not available"}, target ${target ?? "not set"}${predicted ? `, predicted ${predicted}` : ""}`,
  gaugeCaptionNone: "Level not available",
  assumptions: (wpa: number, eff: number): string => `${wpa} W per amp and ${eff.toFixed(2)} efficiency are assumed constants, not measured at every current.`,
  askingLimited: (a: number): string => `ECCO is asking for ${a} A, limited by the house import limit.`,
  askingGentlest: (a: number): string => `ECCO is asking for ${a} A, the gentlest allowed current.`,
  askingLowest: (a: number, aim: string): string => `ECCO is asking for ${a} A, the lowest current that still finishes by ${aim}.`,
  windowAim: (win: string, aim: string): string => `The window is ${win}; ECCO aims to finish by ${aim}.`,
  houseAllowance: (kw: string): string => `It allows for the house using about ${kw} kW (the larger of now and the last 15 minutes).`,
  intelLimited: (words: string): string => `Intelligence's advice is limited by ${words}.`,
  intelClause: (clause: string): string => cap(clause) + ".",
  // UI5 lane C: why this rate, by who is in control
  askingManual: (a: number): string => `You set ${a} A. ECCO does not change it.`,
  rateOff: (limit: number | null): string =>
    `ECCO is not choosing a rate. Gentle Charging is off, so the inverter charges on its own schedule in any time slot that has grid charging ticked${limit !== null ? `, up to its limit of ${limit} A` : ""}.`,
  // UI5 lane C: the rows of "In use now"
  windowIn: (src: string): string => `From ${src}.`,
  slotName: (n: number): string => `inverter slot ${n}`,
  slotsName: "the inverter's time slots",
  opensIn: (t: string): string => `Opens in ${t}.`,
  openNow: "Open now.",
  chargesToNote: (words: string): string => `${cap(words)}.`,
  toAddValue: (points: number, gridKwh: string | null): string => `${points} points${gridKwh ? `, about ${gridKwh} kWh from the grid` : ""}`,
  toAddNote: (batteryKwh: string): string => `About ${batteryKwh} kWh goes into the battery.`,
  toAddDone: "Nothing left to add",
  requestedValue: (a: number): string => `${a} A`,
  requestedNote: (auto: boolean): string => (auto ? "Chosen by ECCO (Auto)." : "Set by you (Manual)."),
  requestedNone: "None",
  requestedNoneNote: (limit: number | null): string =>
    `ECCO is not asking for a current. The inverter charges on its own schedule in any time slot that has grid charging ticked${limit !== null ? `, up to its limit of ${limit} A` : ""}.`,
  actualValue: (a: number): string => `${a} A`,
  finishIfStarts: (hm: string, start: string | null, a: number): string => `${start ? `If it starts at ${start}` : "If it starts now"}, at ${a} A: about ${hm}.`,
  finishShort: (reach: number, end: string): string => `At this current about ${reach} % by ${end}; the window is too short for more.`,
  finishAtRate: "At the present charge rate. Not guaranteed.",
  finishNoCurrent: "The current it would charge at is not known.",
  roomValue: (a: number, kw: string): string => `Up to ${a} A (about ${kw} kW)`,
  roomLimit: (kw: string): string => `The house import limit is ${kw} kW.`,
  manualSummary: (target: string, finish: string, note: string | null): string => `Target ${target.replace(/^Not /, "not ")}. Finish by ${finish}${note ? ` (${note.replace(/\.$/, "").toLowerCase()})` : ""}.`,
  whyDifferent: (inUse: number, slot: number | null, manual: string): string =>
    `Other pages show ${inUse} % because the inverter slot${slot !== null ? ` (slot ${slot})` : ""} is in use. The manual target below (${manual.replace(/^Not /, "not ")}) is a spare that is not in use.`,
} as const;

export { cap };
