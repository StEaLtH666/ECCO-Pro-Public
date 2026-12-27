// Every string the session kit and its two panels print, in one place (UI_SPEC 3.0 item 8, 5.1.3 and 5.1.5): plain ASCII, British English,
// at most 200 characters, "80 %" with a space, Production words only (no register, lease, snapshot, SOC, F4, END as an instruction ...).
// The text lint (test/copy.test.ts) reads this one file. `{}` markers are filled by the callers; nothing here carries a value.
//
// Sources: COPY_AUDIT section 10 (the target deck), rows EA-05 to EA-16, EA-20, and UI_SPEC 5.1.3 to 5.1.5.

/** The two features, as the owner names them. */
export const FEATURE_NAME = { free_power: "Free Power", dump: "Dump to Grid" } as const;

/** Buttons, tabs and short labels. */
export const LABELS = {
  armFreePower: "Arm Free Power",
  armDump: "Arm Dump to Grid",
  disarm: "Disarm",
  startNow: "Start now",
  endRestore: "End and restore settings",
  confirmTap: "Tap again to confirm.",
  /** Arm schedule after its first tap (the second tap arms). */
  confirmArm: "Tap again to arm.",
  cancel: "Cancel",
  cancelScheduled: "Cancel the scheduled session",
  armSchedule: "Arm schedule",
  now: "Now",
  later: "Later",
  startField: "Start",
  setByYou: "set by you",
  duration: "Duration",
  maxChargePower: "Max charge power",
  exportPower: "Export power",
  stopLevel: "Stop at battery level",
  scheduledPower: "Scheduled power",
  scheduledExportPower: "Scheduled export power",
  scheduledStopLevel: "Scheduled stop level",
  scheduledDuration: "Scheduled duration",
  armedTag: "Armed",
  scheduledTag: "Scheduled",
} as const;

/** The pill of each state of the master head. */
export const PILL: Record<"idle" | "idleNotReady" | "armed" | "planned" | "running" | "held" | "stopped" | "needs_you" | "unknown", string> = {
  idle: "Ready",
  idleNotReady: "Not ready",
  armed: "Armed",
  planned: "Scheduled",
  running: "Running",
  held: "Held",
  stopped: "Ended",
  needs_you: "Needs you",
  unknown: "Unavailable",
};

/** Captions under the controls (EA-05, EA-06, EA-09, EA-07, UI_SPEC 5.1.3). */
export const CAPTIONS = {
  armedLine: "Armed. Ready to start.",
  startTwoSteps: "Start takes two steps: Arm, then Start now. The arm works once. The dongle checks again and can still refuse.",
  settingsSaved: "Your original settings are saved when it starts and put back when it ends.",
  scheduleFreePower: "Schedule a Free Power session. Home Assistant starts it at the time you set.",
  scheduleDump: "At the start time Home Assistant starts the export. The dongle checks the stop level and the cheap-rate slots again, and refuses a clash with Free Power or a charging slot.",
  scheduleLocked: "Fields are locked while this schedule is armed. Cancel it above to change them, then arm it again.",
  scheduleHelpersMissing: "Scheduling is not available.",
  settingsBack: "Settings go back when it is safe.",
  noEndLevel: "It runs until the timer ends; there is no stop at a battery level.",
  startsIn: "Starts in {t}.",
  timeLeft: "{t} left",
  noTimer: "--",
} as const;

/**
 * What the first tap on Arm schedule says back, before the second tap arms it (the first tap sends nothing): the start, the power, the length and, where there is one, the
 * stop level, as the helpers hold them now. Dump to Grid has a stop level; Free Power runs until its timer ends.
 */
export const ARM_SUMMARY = {
  free_power: "Check before arming: starts {when}, {kw} for {dur}. It runs until the timer ends.",
  dump: "Check before arming: starts {when}, exports {kw} down to {stop}, for up to {dur}.",
  nothingSent: "Nothing is sent until you tap again.",
} as const;

/** Words for the held reasons, from the dongle's own start inhibit list (the firmware's tokens, never printed). */
export const HOLD_REASON: Record<string, string> = {
  RECOVERY_LATCH: "a recovery is open",
  SKIP_TONIGHT: "Skip tonight is on",
  HOLD_BATTERY: "Hold battery is on",
  PREPARE_POWER_CUT: "Prepare for power cut is on",
  PROFILE_NOT_VALID: "there is no valid saved profile",
  SUPERVISION_NOT_STABLE: "the Home Assistant link is not steady yet",
  DEADMAN_SUSPECT: "the Home Assistant link is not steady",
  CT_UNTRUSTED: "the grid measurement is not trusted",
  OTHER_LEASE: "another operation is running",
};
/** Tokens that stop a start but are not about Free Power or Dump to Grid (the live match is a Gentle rule only). */
export const HOLD_IGNORED: readonly string[] = ["PROFILE_MISMATCH"];
export const HOLD_UNKNOWN_TOKEN = "a start condition is not met";
export const HOLD_UNREADABLE = "the start conditions cannot be checked right now";
export const HOLD_OVERRIDE_UNNAMED = "an override is on";
export const HOLD_OVERRIDES_UNREADABLE = "the overrides cannot be read, so ECCO will not start an export";
export const OVERRIDE_WORDS: Record<string, string> = {
  hold_battery: "Hold battery is on",
  skip_tonight: "Skip tonight is on",
  prepare_power_cut: "Prepare for power cut is on",
};

/**
 * The start conditions of the Ready badge (UI5, owner item 7): what holds a start, in plain words (no full stop). A reading that is configured and cannot be read holds the
 * start too: "Ready" is said only when the operation can really start. The codes are the Home Assistant start gate's own `blocked_by` list; a code this table does not know is
 * said as HOLD_UNKNOWN_TOKEN, never printed.
 */
export const GATE_READING = {
  telemetryOff: "the dongle is not sending readings",
  telemetryUnreadable: "the dongle's readings cannot be read",
  configurationOff: "the inverter settings are not being read back",
  configurationUnreadable: "the inverter settings readback cannot be read",
  timeOff: "the clock is not trusted yet",
  timeUnreadable: "the clock check cannot be read",
  rtcRunning: "the inverter clock is being corrected",
  rtcUnreadable: "the clock correction state cannot be read",
  manualWriteRunning: "a manual inverter write is in progress",
  manualWriteUnreadable: "the manual write state cannot be read",
  gateClosed: "the start conditions are not met",
} as const;

export const GATE_CODE_WORDS: Record<string, string> = {
  TIME_LEASES: "the clock is not trusted yet",
  TIME_SCHEDULES: "the Home Assistant clock is not trusted yet",
  TELEMETRY_OFFLINE: "the dongle is not sending readings",
  CONFIGURATION_OFFLINE: "the inverter settings are not being read back",
  TELEMETRY_STALE: "the last reading from the dongle is too old",
  RECOVERY_LATCH: "a recovery is open",
  FREE_POWER_ACTIVE: "Free Power is running or waiting to be put back",
  FREE_POWER_OPERATION: "Free Power is starting or being put back",
  FREE_POWER_SNAPSHOT: "Free Power is waiting to be put back",
  DUMP_ACTIVE: "Dump to Grid is running or waiting to be put back",
  DUMP_OPERATION: "Dump to Grid is starting or being put back",
  DUMP_SNAPSHOT: "Dump to Grid is waiting to be put back",
  MANUAL_WRITE: "a manual inverter write is in progress",
  OVERRIDE_ACTIVE: "Hold battery, Skip tonight or Prepare for power cut is on",
  OVERRIDE_UNREADABLE: "the overrides cannot be read",
  RESERVE_UNKNOWN: "your reserve cannot be read",
  RESERVE_INVALID: "your reserve cannot be read",
  REVISION_UNREADABLE: "the plan records cannot be read",
  IMPORT_CEILING_UNREADABLE: "the grid import limit cannot be read",
  IMPORT_CEILING_INVALID: "the grid import limit is not usable",
  IMPORT_UNREADABLE: "the grid import reading cannot be read",
  REQUEST_UNREADABLE: "the charge request cannot be read",
  IMPORT_HEADROOM: "there is not enough spare grid import room",
};

/** The two stop-level codes of the gate, as words (their keys are built in read.ts: the code names the stop level with a word this file may not contain). */
export const GATE_STOP_WORDS = {
  unreadable: "the stop level cannot be read",
  belowReserve: "the stop level is below your reserve",
} as const;

/** Interlock lines the legacy card never had: Gentle holds the inverter (data map F-3, B10, C07). */
export const INTERLOCK = {
  gentle: "Gentle Charging holds the inverter.",
  gentleUnreadable: "ECCO cannot tell who holds the inverter. Nothing new will start.",
} as const;

/** The dongle's own refusal of a start, in plain words (UI_SPEC 5.1.5, COPY_AUDIT section 10). Twelve codes plus the fallback. */
export const REFUSALS: Record<string, string> = {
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
};
export const REFUSAL_UNKNOWN = "Not started: refused, retry later. Tell the owner if it persists.";
export const REFUSAL_WAITING = "Start sent. Waiting for the dongle to answer.";
export const REFUSAL_NO_ANSWER = "No answer after 30 seconds. Check the state above before trying again.";

/** The Free Power deck (UI_SPEC 3.3.6). Dump to Grid has its own in the Exporting card's copy. */
export const FREE_POWER_DECK = {
  idleHeadline: "No charging session is running.",
  idleDetail: "Free Power: ready.",
  plannedHeadline: "Free Power starts {when}: {kw} for {dur}.",
  plannedDetail: "Starts in {t}. Your original settings are saved when it starts and put back when it ends.",
  runningHeadline: "Free Power charging: {kw}, {left} left, ends {end}.",
  // the end time has passed (no time left to count) or is not known: the sentence never prints "-- left" or "ends --" (K1, F5, the same rule as Dump to Grid's headline)
  runningHeadlineLate: "Free Power charging: {kw}. It was due to end at {end}.",
  runningHeadlineNoEnd: "Free Power charging: {kw}.",
  runningDetail: "Your original settings are saved and will be put back at the end. It runs until the timer ends; there is no stop at a battery level.",
  heldHeadline: "Held: {reason}.",
  heldDetailNothing: "Nothing is charging.",
  heldBusy: "Waiting for the inverter (busy). ECCO retries by itself.",
  stoppedHeadline: "Free Power ended: {why}.",
  stoppedDetail: "Your settings are back as they were.",
  needsYouHeadline: "Free Power needs you. Your settings may not be back to normal and ECCO will not retry by itself.",
  needsYouDetail: "New sessions are blocked. If grid charging is still running, use STOP GRID CHARGING at the top. Recovery: Geek dashboard, Recovery.",
  unknownHeadline: "Free Power cannot be read right now. Nothing will start.",
  unknownDetail: "Values show --, never 0.",
} as const;

/** Why a session ended, in the owner's words (COPY_AUDIT EA-25). */
export const END_WORDS = {
  stopLevel: "stop level reached",
  time: "time reached",
  you: "you ended it",
  safety: "stopped for safety",
} as const;

/** Section headings and small words used by the panels. */
export const PANEL = {
  nowSeg: "Start now or later",
  scheduleHeading: "Schedule",
  notReported: "not reported",
  heldBy: "Held",
  startOff: "Start is off: {why}.",
  /** Arm schedule is off while a value to be armed cannot be read, or the card itself holds the arm (the Exporting card's export limits). */
  scheduleHoldOff: "Arm schedule is off: {why}.",
  scheduleValueUnreadable: "a scheduled value cannot be read",
  /** A power, length, stop level or start time was just changed and Home Assistant has not confirmed it yet: the arm waits, so it can only arm what the line under the button says. */
  scheduleChangeSaving: "a change is still being saved",
  armFirst: "Arm first, then Start now.",
  durationChips: "Common lengths",
  lastAnswer: "Last answer: {t}",
  scheduleNotArmed: "Not armed: {t}",
  scheduleArmed: "Schedule armed.",
  scheduleCancelled: "Schedule cancelled.",
  scheduleStarted: "Started.",
  scheduleGeneric: "Home Assistant did not carry this out. Nothing was changed.",
  scheduleFailed: "Failed to start. Nothing was changed.",
  noValue: "--",
  valueNotAvailable: "not available",
  scheduleStartsIn: "Starts in {t}",
  scheduleStarting: "Starting...",
  runningHeading: "Running",
  endedLine: "Last session ended: {why}.",
} as const;
