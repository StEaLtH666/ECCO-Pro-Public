// Every string the Controls card prints, in one file (UI_SPEC 3.0 item 8, 3.5, 5.1.4 and 5.1.6): plain ASCII, British English, at most 200
// characters, "80 %" with a space, Production words only. `{}` markers are filled by the model; nothing here carries a value.
//
// Sources: COPY_AUDIT rows EP-10 to EP-16 (the three overrides), ER-01 to ER-05 (the reserve), SS-10 and SS-11 (what Hold battery and Prepare for
// power cut do), and the table of UI_SPEC 5.1.6 (the Start-button statement, chosen by data). The outdated "partial protection" paragraph is NOT here.

export const CARD = {
  overrides: "Overrides",
  reserve: "Your reserve",
  open: "Show",
  close: "Hide",
  notInstalled: "Overrides are not installed here.",
  startFold: "Start an override",
  reserveFold: "Change your reserve",
  set: "Set",
  group: "Overrides and your reserve",
  cancelOne: "Cancel {label}",
  startOne: "{label}: start for {len}",
  startGroup: "{label}: {verb}",
} as const;

/** What each override does, in one line (EP-12 and EP-13, SS-10 and SS-11). */
export const ONE_LINER: Record<string, string> = {
  hold_battery: "ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",
  skip_tonight: "ECCO will not start an export or a Gentle charge tonight. The inverter's own cheap-rate charging is not changed.",
  prepare_power_cut: "Raises the reserve ECCO plans with and holds back exports and Gentle charging. It does not charge the battery and is not a guaranteed backup.",
};

/** Lines of the panel's summary and of each override. */
export const LINES = {
  summaryNone: "No override is on.",
  summaryOn: "{names} on.",
  running: "Override on until {until} ({left} left).",
  runningUnknown: "An override is on but its end time cannot be read.",
  idle: "Not on.",
  skipIdle: "Skip tonight is off. You can start it on the Gentle card.",
  startFor: "Start for",
  startAgainFor: "Start again for",
  cancel: "Cancel",
  reserveNow: "Your reserve {now}. Power cut target {target}.",
  belowReserve: "The battery is at {level} %, below the {res} % reserve this override raised. Nothing is charging.",
  notOffered: "{label} cannot be started right now. Your override limits do not allow a length.",
  prepareNotRaising: "Prepare for power cut is not offered: its reserve is not above your reserve.",
  prepareReserveUnknown: "Prepare for power cut is not offered: your reserve cannot be read.",
  cancelPending: "Cancel sent for {label}. Waiting for Home Assistant to confirm it.",
  cancelConfirmed: "{label} cancelled.",
  cancelNotConfirmed: "Cancel NOT confirmed for {label}: it may still be on. Check the line above.",
  cancelNothing: "Nothing to cancel: {label} is not on.",
  started: "{label} started.",
  cancelled: "{label} cancelled.",
} as const;

/** Why overrides cannot be started, in plain words (the model's own readiness kinds). */
export const READINESS: Record<string, string | null> = {
  ready: null,
  ready_with_gaps: "Some override status cannot be read right now.",
  needs_confirmation: "The override limits have not been confirmed, so no override can be started. Confirm them on the Geek dashboard.",
  confirmation_unreadable: "Overrides cannot be read, so ECCO will not start a charge or an export.",
  limits_unusable: "The override limits are not usable, so no override can be started.",
  revision_unreadable: "Overrides cannot be started right now: the plan state cannot be read.",
  partial: "Overrides are only partly installed, so they cannot be started or cancelled here.",
  not_installed: "Overrides are not installed here.",
};

/** The Start-button statement, chosen by data (UI_SPEC 5.1.6, data map B07 and F-1). */
export const START_SENTENCE = {
  dongleRefuses: "The dongle also refuses a start while this is on.",
  notConfirmed: "The dongle has not confirmed this yet; ECCO's own starts are held back.",
  oldFirmware: "ECCO's own starts are held back. Until the R1 firmware is running, this does not stop a press of the dongle's own Start button.",
  administrator: "Overrides and your reserve are ECCO settings that an administrator can still change.",
  unreadable: "Overrides cannot be read, so ECCO will not start a charge or an export.",
} as const;

/** The answers of the two override scripts, in plain words (home-assistant/packages/ecco_plan_helpers.yaml). */
export const SCRIPT_ANSWERS: Record<string, string> = {
  POLICY_UNCONFIRMED: "Not started: the override limits have not been confirmed.",
  POLICY_INVALID: "Not started: the override limits are not valid.",
  UNKNOWN_KIND: "Not changed: ECCO does not know that override.",
  EXPIRY_NOT_WHOLE: "Not started: the length must be a whole number of minutes.",
  UNTIL_NOT_ALLOWED: "Not started: Prepare for power cut has no until-a-time choice.",
  RESERVE_UNKNOWN: "Not started: your reserve cannot be read.",
  RESERVE_BELOW_CURRENT: "Not started: the power cut reserve is below your reserve. An override never lowers a reserve.",
  EXPIRY_MISSING: "Not started: an override needs an end time.",
  EXPIRY_BELOW_MIN: "Not started: that is shorter than the shortest allowed override.",
  EXPIRY_ABOVE_CAP: "Not started: that is longer than your limit for this override.",
  EXPIRY_ABOVE_CEILING: "Not started: that is longer than the longest allowed override.",
  REVISION_UNREADABLE: "Not changed: the plan state cannot be read.",
  REVISION_CONFLICT: "Not changed: the plan changed since you looked. Look again and try once more.",
  NOT_ACTIVE: "Nothing to cancel: that override is not on.",
};
export const SCRIPT_ANSWER_UNKNOWN = "Home Assistant refused this. Nothing was changed.";

/** Your reserve (ER-01 to ER-05). The standing line is the deck's, verbatim (UI_SPEC 5.1.4). */
export const RESERVE = {
  summary: "{now} (planning limit).",
  summaryUnknown: "Cannot be read right now.",
  yours: "Your reserve (planning limit)",
  plan: "Plan is using",
  line: "Your reserve is a planning limit inside ECCO. It is not a guaranteed emergency reserve: the house can still use the battery below it, and it does nothing if Home Assistant fails.",
  effect: "Changing your reserve changes what ECCO's plan uses. It does not change the inverter.",
  fieldLabel: "Set your reserve (whole percent, {lo} to {hi})",
  fieldAria: "Your reserve in percent, {lo} to {hi}",
  confirmLower: "Lowering your reserve from {from} % to {to} % lets ECCO plan and start exports down to {to} %. It does not change the inverter.",
  confirmKeeps: " A power-cut reserve is running, so the plan keeps using {plan} % until it ends.",
  confirmAsked: "Home Assistant asked for a confirmation before setting your reserve to {to} %. Nothing is changed until you confirm.",
  confirmBelowPlan: "Your reserve {from} % to {to} % stays below the reserve ECCO's plan uses now ({plan} %), because a power-cut reserve is running.",
  blockedLowering: "A lowering needs the reserve ECCO's plan uses, and that cannot be read right now.",
  floorNote: "The inverter's own floor is below your reserve, so your reserve is a planning limit only.",
  sent: "Sent: set your reserve to {n} %{confirmed}.",
  sentConfirmed: " (confirmed)",
  waiting: "Waiting for Home Assistant's answer.",
  noAnswer: "No answer after 30 seconds. Your reserve may or may not have changed: check the value above.",
  done: "Done: your reserve reads {n} %.",
  notConfirmed: "Not confirmed: your reserve reads {now} now, not {n} %. Check it above.",
  notFinished: "Not finished: Home Assistant has not written its final answer. Your reserve reads {now} now.",
  unknownAnswer: "Home Assistant gave an answer ECCO does not know. Your reserve reads {now} now.",
  alreadyThat: "This is already your reserve.",
  noChange: "Home Assistant reports that your reserve already was that value. Nothing was changed.",
} as const;

/** Why the reserve cannot be changed here (the model's gate reasons, in plain words). */
export const RESERVE_OFF: Record<string, string> = {
  notSetUp: "Changing your reserve is not set up here.",
  ownerUnreadable: "Your reserve cannot be read, so it cannot be changed here.",
  rangeUnreadable: "The allowed range of your reserve cannot be read, so it cannot be changed here.",
  firstRun: "ECCO's first-run defaults are still being set, so a change now would not last.",
  resultUnavailable: "Changing your reserve is off: Home Assistant's answer to it cannot be read.",
  floorUnreadable: "Changing your reserve is off while the inverter's own floor cannot be read.",
  waiting: "Waiting for Home Assistant to answer the last change.",
  other: "Changing your reserve is not available right now.",
};

/** The answers of the guarded reserve script, by reason name (REFUSED CODE, FAILED CODE). */
export const RESERVE_ANSWERS: Record<string, string> = {
  NOT_A_NUMBER: "Not changed: the value was not one number.",
  OUT_OF_RANGE: "Not changed: the value is outside the allowed range.",
  NOT_WHOLE: "Not changed: the value must be a whole percent.",
  HELPER_UNREADABLE: "Not changed: your reserve or its range cannot be read.",
  DEFAULTS_PENDING: "Not changed: ECCO's first-run defaults are still being set, so a change now would not last.",
  RESERVE_UNREADABLE: "Not changed: the reserve ECCO's plan uses cannot be read, so a lowering cannot be judged.",
  CONFIRM_NEEDED: "Not changed: Home Assistant asks you to confirm this change first.",
  WRITE_NOT_CONFIRMED: "Not confirmed: your reserve did not read back as requested after the change.",
};

export const BUTTON = { set: "Set to {n} %", lower: "Lower to {n} %", confirm: "Confirm: set {n} %", keep: "Keep {n} %" } as const;
