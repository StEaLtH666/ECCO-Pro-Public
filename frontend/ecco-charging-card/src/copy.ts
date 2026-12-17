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

  // ---- the Cost tile (never computed here; data map G5)
  cost: { label: "Cost of tonight", value: "Not available", sub: "No verified tariff" },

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
    hint: "The reason, how it is worked out and the cost",
    held: "Kept open: the charge is held, reduced or needs a look.",
  },

  // ---- controls
  controls: {
    changeTarget: "Change target",
    changeTargetInSettings: "Change target in Settings",
    setInSettings: "Set the target in Settings and Scheduling.",
    manualSheetNote: "These are your manual settings. They are used only when the inverter table has no charging slot.",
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
    pillRunning: "Running",
    pillHeld: "Held",
    pillNeedsYou: "Needs you",
    idle: "No charging session is running.",
    freePowerRunning: "Free Power is running.",
    dumpRunning: "Dump to Grid is running.",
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
  PLAN_INVALID: "the plan is not valid",
  NO_HEADROOM: "there is not enough import headroom",
  LEGACY_NOT_RETIRED: "an older writer is not yet confirmed retired",
  OWNER_NOT_PRESENT: "no commissioning session is open",
  UNATTENDED_NOT_ALLOWED: "unattended charging is not allowed yet",
  ALERT_DRILL_STALE: "the alert drill is more than 30 days old",
  OUTSIDE_WINDOW: "it is outside the charging window",
});
export const BLOCKER_UNKNOWN = "a start condition is not met";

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
  offDetail: "ECCO will not start a charge by itself. (Switch it on: Geek dashboard, Readiness.)",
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
} as const;

export { cap };
