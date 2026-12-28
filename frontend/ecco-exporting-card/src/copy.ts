// Every string the Exporting card prints, in one file (UI_SPEC 3.0 item 8): plain ASCII, British English, at most 200 characters, "80 %" with a
// space, Production words only. `{}` markers are filled by the model; nothing here carries a value. The buttons, the refusal table and the
// interlock sentences are the session kit's own (ecco-session-kit/src/copy.ts); this file holds what is Dump to Grid's alone.
//
// Source: UI_SPEC 3.4.1 (the seven states), 5.1.3 and 5.1.4 (the shared lines, verbatim), COPY_AUDIT section 10 and rows EA-22, EA-23, EA-25.

export const CARD = {
  title: "Exporting",
  open: "Open Exporting",
  close: "Close Exporting",
  notConfigured: "Dump to Grid is not set up on this card.",
} as const;

/** The pill of the head, by state (the kit's PILL carries the same words; the card picks by state and arm). */
export const PILL = {
  idle: "Ready",
  /** UI5 (owner item 7): idle, but a start would not go through (a hold, a missing guarded start, a stop level below the reserve, a charging slot): never "Ready". */
  idleNotReady: "Not ready",
  armed: "Armed",
  planned: "Scheduled",
  running: "Running",
  held: "Held",
  stopped: "Ended",
  needs_you: "Needs you",
  unknown: "Unavailable",
} as const;

/** The seven states: headline and detail (UI_SPEC 3.4.1). */
export const DECK = {
  idleHeadline: "Nothing is exporting.",
  idleDetail: "Dump to Grid exports stored battery energy to the grid, down to the level you choose.",
  /** Said in the head only while the card is closed; once it is open the full reserve line stands next to the stop-level slider (one statement per view). */
  idleReserve: "Your reserve is a planning limit, not a guaranteed emergency reserve.",
  idleLastEnded: "Last export ended: {why}.",
  plannedHeadline: "Export starts {when}: {kw} down to {stop}, up to {dur}.",
  plannedDetail: "Starts in {t}.",
  plannedStarting: "Starting now.",
  runningHeadline: "Exporting {kw}. Battery {level}, stops at {stop}. {left} left, ends {end}.",
  runningHeadlineNoTarget: "Exporting. Battery {level}, stops at {stop}. {left} left, ends {end}.",
  // K1 (F5): the same two sentences without the time-left clause, used while the time left is not known (it used to print "-- left.")
  runningHeadlineNoLeft: "Exporting {kw}. Battery {level}, stops at {stop}.",
  runningHeadlineNoTargetNoLeft: "Exporting. Battery {level}, stops at {stop}.",
  /** The end time has passed (no time left to count): the same sentences say when it was due, as the Free Power headline does. Not said when no end time is known. */
  runningLate: "It was due to end at {end}.",
  runningDetail: "Your original settings are saved and will be put back at the end.",
  runningActual: "Actual export {kw} (meter reading).",
  runningTargetMissing: "The export target is not reported.",
  heldHeadline: "Held: {reason}.",
  heldDetail: "Nothing will export.",
  stoppedHeadline: "Export ended: {why}.",
  stoppedDetail: "Your settings are back as they were.",
  needsYouHeadline: "Export needs you. Your settings may not be back to normal and ECCO will not retry by itself.",
  needsYouDetail: "New exports are blocked. If anything is still exporting, use the inverter display. Recovery: Geek dashboard, Recovery.",
  unknownHeadline: "Dump to Grid cannot be read right now. Nothing will start.",
  unknownDetail: "Values show --, never 0.",
} as const;

/** Figures: the label row and the kind of each (data map C03 to C05). */
export const FIGURES = {
  batteryNow: "Battery level now",
  stopLevel: "Stop level",
  exportPower: "Export power",
  timeLeft: "Time left",
  actualExport: "Actual export",
  meterReading: "meter reading",
  energyToStop: "Energy to the stop level",
  worth: "Worth",
  worthNote: "at today's rate",
  notAvailable: "Not available",
  noEnergy: "No figure: a reading is missing.",
  noRate: "No rate is available, so no money figure.",
  lastEnded: "Last export ended",
  barAria: "Battery level {level} %, the export stops at {stop} %",
  barAriaReserve: ", your reserve is {res} %",
} as const;

/** The reserve (UI_SPEC 5.1.4 verbatim, and the mark's words). */
export const RESERVE = {
  line: "Your reserve is a planning limit inside ECCO. It is not a guaranteed emergency reserve: the house can still use the battery below it, and it does nothing if Home Assistant fails.",
  mark: "The amber mark on the slider is your reserve ({n} %).",
  unreadable: "Your reserve cannot be read right now.",
  plain: "Your reserve is {n} %.",
  heading: "Your reserve",
} as const;

/** Why the card's own pre-check switches Start off (the guarded script would refuse it). */
export const START_OFF = {
  reserveUnreadable: "your reserve cannot be read",
  stopUnreadable: "the stop level cannot be read",
  stopBelowReserve: "the stop level is below your reserve ({n} %)",
  /** UI5: the dongle refuses an export that would run into a charging slot of the inverter (or start within 5 minutes after it), so the Ready badge is not shown for it. */
  slotClash: "a cheap-rate charging slot would start during the export or within 5 minutes after it",
  slotsUnreadable: "the inverter's time slots or the duration cannot be read",
} as const;

/** UI5: the line under the idle headline while the badge says Not ready. */
export const NOT_READY = {
  detail: "Not ready to start: {why}.",
} as const;

/**
 * The export limits (session cards lane): what the dongle permits, shown read-only, and why a start or an Arm schedule is held back by them. The dongle and Home Assistant enforce the limits;
 * the card only shows them and holds back. Plain words only: no entity id, no code.
 */
export const LIMITS = {
  heading: "Export limits",
  permitted: "Permitted export",
  ceiling: "Power ceiling",
  proven: "Proven level",
  cap: "Export power cap",
  notSet: "Not set",
  notePermittedNotSet: "The dongle refuses every start until it is set.",
  noteUnreadable: "Cannot be read.",
  noteCeilingAbove: "Above the proven level.",
  noteProven: "your record of the highest supervised test",
  noteCap: "the most any export may ask for, Start now included",
  noteDongle: "These are the dongle's own limits. This card only shows them and holds Start back; the dongle and Home Assistant do the checking.",
} as const;

/** Why the limits hold a start, or Arm schedule, back (phrases that follow "Not ready to start: " and "Start is off: "; no full stop). */
export const LIMIT_HOLD = {
  unreadable: "the export limits cannot be read",
  notSet: "the permitted export is not set",
  invalid: "the export limits need setting again",
  awaiting: "one export limit still needs setting again",
  cannotCheck: "the export limits cannot be checked",
  permittedUnreadable: "the permitted export cannot be read",
  ceilingUnreadable: "the power ceiling cannot be read",
  provenUnreadable: "the proven level cannot be read",
  capUnreadable: "the export power cap cannot be read",
  startPowerUnreadable: "the export power cannot be read",
  schedulePowerUnreadable: "the scheduled power cannot be read",
  startAbove: "the export power is above the {what} ({kw})",
  scheduleAbove: "the scheduled power is above the {what} ({kw})",
  startTooClose: "the export power is too close to the permitted export, at most {kw}",
  scheduleTooClose: "the scheduled power is too close to the permitted export, at most {kw}",
  gateUnreadable: "the schedule check cannot be read",
  gateLatch: "a recovery is open",
  gateAboveCap: "the schedule check says the power is above the cap",
  what: { permitted: "permitted export", proven: "proven level", cap: "export power cap", ceiling: "power ceiling" },
} as const;

/** The refusals of the guarded start script (home-assistant/packages/ecco_dump_to_grid_guarded_start.yaml), in plain words. */
export const SCRIPT_REFUSALS: Record<string, string> = {
  // VD-05 (HA-ISO-15): the guarded start refuses BEFORE the press when the dongle's start button is unavailable, so the dongle is not answering and nothing was sent
  START_BUTTON_UNAVAILABLE: "Not started: the dongle is not answering, so nothing was pressed.",
  OVERRIDE_ACTIVE: "Not started: Hold battery, Skip tonight or Prepare for power cut is on.",
  OVERRIDE_UNREADABLE: "Not started: the overrides cannot be read, so ECCO will not start an export.",
  RESERVE_INVALID: "Not started: your reserve cannot be read.",
  RESERVE_UNKNOWN: "Not started: your reserve cannot be read.",
  STOP_SOC_UNREADABLE: "Not started: the stop level cannot be read.",
  STOP_SOC_BELOW_RESERVE: "Not started: the stop level is below your reserve.",
};

/**
 * HA7: the export controls folded on a phone. The heading says what is inside; the status line says, in one line and from the entities the panel already reads, whether an export is running; the held
 * line says why the controls cannot fold (a session is starting, running, ending, owing a stop, refused or failed, or its state cannot be read).
 */
export const FOLD = {
  title: "Export controls",
  hint: "Power, stop level, duration and the Start button",
  state: {
    idle: "No export is running",
    planned: "An export is scheduled",
    running: "An export is running",
    held: "An export is on hold",
    stopped: "The last export ended early",
    needs_you: "An export needs you",
    unknown: "The export state cannot be read",
  },
  armed: "Armed, waiting for Start",
  answer: "Waiting for the dongle's answer to Start",
  refused: "The last Start was refused",
  look: "The export needs a look",
  setting: "A setting is being sent",
} as const;

/** Words for the head's expander and the live regions. */
export const A11Y = {
  group: "Exporting: Dump to Grid",
  expand: "Show the controls",
  collapse: "Hide the controls",
} as const;
