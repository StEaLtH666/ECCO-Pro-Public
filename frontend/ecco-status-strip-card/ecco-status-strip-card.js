/*
 * ECCO Status Strip card: ONE plain-language state for the Production view, tonight's plan, the recovery banner while the
 * recovery latch is on, and the F4 STOP GRID CHARGING button while anything that can charge from the grid is open.
 *
 * One dependency-free ES module: no build step, no npm packages, no network, no CDN, no web fonts, no images. Home Assistant
 * loads it as a JavaScript module resource; the node tests in ./test import the same file, so the pure core is EXPORTED. Its
 * one import-time side effect registers the custom element (guarded) and the card-picker entry.
 *
 * What this card does, and nothing else:
 *   - It READS entities from hass.states and says one thing in plain words (derive -> render).
 *   - Its ONE control is the F4 button: a single tap calls button.press on the configured F4 entity (entities.f4_button).
 *     No dialog, no arm, no phrase (contract OP-04, FW-001). The press happens ONLY from a trusted click handler
 *     (event.isTrusted), never from a timer, a render or a state change, and the card never retries by itself. F4 only
 *     ever STOPS grid charging; it never raises anything. It is drawn in its own region, never beside an END or RESTORE
 *     control (this card has none).
 *   - It has no other service call, no websocket message, no fetch, no storage and no eval.
 *
 * Fail closed (contract 1.4): an unknown, unavailable or missing LATCH reads as "latched", never as "off". An unknown
 * dead-man or lease flag shows the F4 region rather than hiding it. A configured safety input (alert, owed stop, overdue stop,
 * start inhibit, override hold, stop state, lease and dead-man flags) that cannot be read withholds the green "All clear"
 * (review UI-02). The F4 BUTTON entity is the one exception to unknown-is-down: Home Assistant reports a button that was never
 * pressed as unknown, and it is pressable (review UI-01). A text never advises END, Force, Accept, START or any raise of current.
 *
 * Every entity id comes from the card configuration. No id is spelled in this file.
 *
 * Layout: 1 constants and configuration; 2 parsing helpers; 3 text tables; 4 derivation; 5 renderers (pure strings);
 * 6 the custom element.
 */

// ===========================================================================
// 1. constants and configuration
// ===========================================================================
export const TAG = 'ecco-status-strip-card';
export const VERSION = '0.3.0';
export const DEFAULT_TITLE = 'ECCO status';
export const MAX_TEXT = 200; // contract 1.4: plain ASCII, at most 200 characters
export const F4_PENDING_MS = 15000; // after a press, show "stop sent" for at most this long
export const F4_DEBOUNCE_MS = 1000;

/** Every key of config.entities this card understands. Only f4_button and recovery_latch are required. */
export const ENTITY_KEYS = Object.freeze([
  'recovery_latch', 'recovery_banner', 'recovery_status', 'f4_state', 'f4_button', 'deadman_armed',
  'gentle_active', 'free_power_active', 'dump_active', 'free_power_ends_at', 'dump_ends_at',
  'readiness', 'readiness_blockers', 'target_soc', 'target_basis', 'window_start', 'window_end', 'auto_status',
  'start_inhibit', 'alert_active', 'plan_export_hold', 'intent_status', 'intent_target',
  'planned_stop_owed', 'baseline_tick_overdue', 'grid_connected',
]);
export const REQUIRED_KEYS = Object.freeze(['recovery_latch', 'f4_button']);
/** The two chips a view that already shows tonight's plan elsewhere may hide (config hide_chips): the plan chip and the Intelligence suggestion. No safety chip is ever hideable. */
export const HIDEABLE_CHIPS = Object.freeze(['tonight', 'intent']);
const ID_RE = /^[a-z_]+\.[a-z0-9_]+$/;
/** end_path: a page inside this Home Assistant (never a URL), the page that holds the End control of Free Power and Dump to Grid. */
const PATH_RE = /^\/(?!\/)[A-Za-z0-9_\-./]*$/; // one slash, then the path: "//host/x" is a web address, not a page of this Home Assistant

export function validateConfig(cfg) {
  const errors = [];
  if (!cfg || typeof cfg !== 'object') return { ok: false, errors: ['The card needs a configuration.'] };
  const ents = cfg.entities;
  if (!ents || typeof ents !== 'object' || Array.isArray(ents)) {
    return { ok: false, errors: ['The card needs an entities mapping.'] };
  }
  for (const k of REQUIRED_KEYS) if (typeof ents[k] !== 'string' || !ents[k]) errors.push(`entities.${k} is required.`);
  for (const [k, v] of Object.entries(ents)) {
    if (!ENTITY_KEYS.includes(k)) errors.push(`entities.${k} is not a known key.`);
    else if (typeof v !== 'string' || !ID_RE.test(v)) errors.push(`entities.${k} must be an entity id.`);
  }
  if (typeof ents.f4_button === 'string' && !ents.f4_button.startsWith('button.')) {
    errors.push('entities.f4_button must be a button entity.');
  }
  if (cfg.f4_always !== undefined && typeof cfg.f4_always !== 'boolean') errors.push('f4_always must be true or false.');
  if (cfg.end_path !== undefined && (typeof cfg.end_path !== 'string' || !PATH_RE.test(cfg.end_path) || cfg.end_path.includes('..'))) errors.push('end_path must be a dashboard path such as /ecco-production/ecco-charge-export.');
  if (cfg.theme !== undefined && !['auto', 'light', 'dark'].includes(cfg.theme)) errors.push('theme must be auto, light or dark.');
  if (cfg.surface !== undefined && !['flat', 'scene', 'dock'].includes(cfg.surface)) errors.push('surface must be flat, scene or dock.');
  if (cfg.perf !== undefined && !['auto', 'low', 'full'].includes(cfg.perf)) errors.push('perf must be auto, low or full.');
  if (cfg.motion !== undefined && !['auto', 'off'].includes(cfg.motion)) errors.push('motion must be auto or off.');
  if (cfg.hide_chips !== undefined
      && (!Array.isArray(cfg.hide_chips) || cfg.hide_chips.some((k) => !HIDEABLE_CHIPS.includes(k)))) errors.push('hide_chips must be a list of tonight and intent.');
  return { ok: errors.length === 0, errors };
}

// ===========================================================================
// 2. parsing helpers
// ===========================================================================
export const DOWN = Object.freeze(['unknown', 'unavailable']);
export const esc = (s) =>
  String(s === null || s === undefined ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');

/** Plain ASCII, bounded. A sentence from an entity is never trusted to be short or clean. */
export function clean(s, max = MAX_TEXT) {
  const t = String(s === null || s === undefined ? '' : s).replace(/[^\x20-\x7e]/g, ' ').replace(/\s+/g, ' ').trim();
  return t.length > max ? `${t.slice(0, max - 3)}...` : t;
}

/** Read one configured entity: {id, state, attrs, down, missing, on}. A key that is not configured has id null. */
export function readEntity(cfg, getState, key) {
  const id = cfg.entities && cfg.entities[key] ? cfg.entities[key] : null;
  if (!id) return { id: null, configured: false, missing: true, down: true, state: null, attrs: {}, on: false };
  const o = getState(id);
  if (!o || o.state === undefined || o.state === null) {
    return { id, configured: true, missing: true, down: true, state: null, attrs: {}, on: false };
  }
  const state = String(o.state);
  const down = DOWN.includes(state); // Home Assistant's own two words, exactly: the token UNAVAILABLE is not a down state
  return { id, configured: true, missing: false, down, state, attrs: o.attributes || {}, on: !down && state === 'on' };
}

/**
 * Can a BUTTON entity be pressed? Yes unless it is missing or unavailable. Home Assistant reports a button that has never been
 * pressed as "unknown" (its state is the time of the last press), so unknown means "pressable, never pressed yet" and must NOT be
 * treated as down: the new STOP GRID CHARGING button is exactly such an entity from the flash until it is first pressed. This is
 * for button entities only; a sensor or switch that reads unknown is still an unreadable value.
 */
export function buttonAvailable(ent) {
  return !!ent && ent.configured === true && ent.missing !== true && ent.state !== 'unavailable';
}
/** The same rule on a raw state object (what hass.states[id] holds), for the press path. */
export function buttonStatePressable(o) {
  return !!o && o.state !== undefined && o.state !== null && String(o.state) !== 'unavailable';
}

export const tokens = (s) => String(s || '').split(/[,;]/).map((t) => t.trim()).filter(Boolean);

export function parseTime(s) {
  if (typeof s !== 'string' || !s) return null;
  const t = Date.parse(s);
  return Number.isFinite(t) ? t : null;
}

function partsIn(ms, timeZone) {
  const f = new Intl.DateTimeFormat('en-GB', {
    timeZone, hour12: false, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short',
  });
  const o = {};
  for (const p of f.formatToParts(new Date(ms))) o[p.type] = p.value;
  return { y: +o.year, mo: +o.month, d: +o.day, h: +o.hour % 24, mi: +o.minute, wd: o.weekday };
}
const dayNumber = (p) => Math.floor(Date.UTC(p.y, p.mo - 1, p.d) / 86400000);
const hhmm = (p) => `${String(p.h).padStart(2, '0')}:${String(p.mi).padStart(2, '0')}`;

/** "tonight 00:30 to 05:30", "now until 05:30", "tomorrow 00:30 to 05:30", "Sat 12 Dec 00:30 to 05:30". */
export function windowText(startMs, endMs, nowMs, timeZone = 'UTC') {
  if (startMs === null || endMs === null) return null;
  const s = partsIn(startMs, timeZone);
  const e = partsIn(endMs, timeZone);
  const n = partsIn(nowMs, timeZone);
  if (nowMs >= startMs && nowMs < endMs) return `now until ${hhmm(e)}`;
  if (endMs <= nowMs) return `last window ended ${hhmm(e)}`;
  const dd = dayNumber(s) - dayNumber(n);
  let when;
  if (dd === 0) when = 'today';
  else if (dd === 1 && n.h >= 12 && s.h < 12) when = 'tonight';
  else if (dd === 1) when = 'tomorrow';
  else when = `${s.wd} ${s.d}/${String(s.mo).padStart(2, '0')}`;
  return `${when} ${hhmm(s)} to ${hhmm(e)}`;
}

/** The wall clock of an instant in an IANA zone (numeric parts only, so no locale punctuation can leak in); null for a zone this runtime does not know. */
function wallClock(ms, timeZone) {
  if (typeof ms !== 'number' || !Number.isFinite(ms)) return null;
  try {
    const f = new Intl.DateTimeFormat('en-GB', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
    const p = {};
    for (const part of f.formatToParts(new Date(ms))) if (part.type !== 'literal') p[part.type] = Number(part.value);
    const w = { y: p.year, mo: p.month, d: p.day, h: p.hour, mi: p.minute, s: p.second };
    return Object.values(w).every((v) => Number.isFinite(v)) ? w : null;
  } catch (e) {
    return null;
  }
}
const asUtc = (w) => Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi, w.s);
const NAIVE_RE = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;

/**
 * The dongle's session end time is a plain local time "YYYY-MM-DD HH:MM:SS" with no zone (the same shape the session kit reads): it is the wall clock of the Home Assistant zone.
 * A text that carries its own offset (Z or +hh:mm) is read as that instant. Anything else, "Inactive" included, is null: the end time is then unknown, never guessed.
 * In the repeated autumn hour the first pass is read (a known limitation of the data); in the skipped spring hour the offset from before the change is used.
 */
export function parseSessionEnd(text, timeZone = 'UTC') {
  if (typeof text !== 'string') return null;
  const t = text.trim();
  const m = NAIVE_RE.exec(t);
  if (!m) return /(?:[zZ]|[+-]\d{2}:?\d{2})$/.test(t) && /^\d{4}-\d{2}-\d{2}T/.test(t) ? parseTime(t) : null;
  const want = { y: +m[1], mo: +m[2], d: +m[3], h: +m[4], mi: +m[5], s: +m[6] };
  if (want.mo < 1 || want.mo > 12 || want.d < 1 || want.d > 31 || want.h > 23 || want.mi > 59 || want.s > 59) return null;
  const naive = asUtc(want);
  if (!Number.isFinite(naive)) return null;
  const before = wallClock(naive - 12 * 3600000, timeZone);
  const after = wallClock(naive + 12 * 3600000, timeZone);
  if (before === null || after === null) return null;
  const o1 = asUtc(before) - (naive - 12 * 3600000);
  const o2 = asUtc(after) - (naive + 12 * 3600000);
  const reads = (x) => { const w = wallClock(x, timeZone); return w !== null && asUtc(w) === naive; };
  const found = [naive - o1, naive - o2].filter(reads);
  return found.length ? Math.min(...found) : naive - o1;
}

/**
 * "1h 12m left", "42m left", "under 1m left": the words and the rounding (down) of the Charging and Exporting cards ("1h 12m", "42m 03s"), minus the seconds, because this
 * strip redraws by the minute and a frozen seconds figure would be wrong. A time that is not ahead is the caller's case (see sessionTimes).
 */
export function leftText(leftMs) {
  const m = Math.floor(leftMs / 60000);
  if (m < 1) return 'under 1m left';
  if (m < 60) return `${m}m left`;
  return `${Math.floor(m / 60)}h ${m % 60}m left`;
}

/** The end as a clock "13:30", or with the weekday ("Sat 00:15") when it is not on today's date. */
export function endClockText(endMs, nowMs, timeZone = 'UTC') {
  const e = partsIn(endMs, timeZone);
  const n = partsIn(nowMs, timeZone);
  return dayNumber(e) === dayNumber(n) ? hhmm(e) : `${e.wd} ${hhmm(e)}`;
}

// ===========================================================================
// 3. text tables (every user-visible string)
// ===========================================================================
export const BLOCKER_TEXT = Object.freeze({
  AUTOMATION_DISABLED: 'Gentle automation is switched off',
  RECOVERY_LATCH: 'a recovery is waiting to be cleared',
  DONGLE_UNAVAILABLE: 'the dongle is not reporting',
  FIRMWARE_NOT_R1: 'the dongle firmware is not the expected release',
  SUPERVISION_UNSTABLE: 'supervision has not been steady for 10 minutes',
  URM_NOT_READY: 'recovery is not ready',
  PROFILE_NOT_VALID: 'the saved profile is not valid',
  LIVE_NOT_MATCH: 'the inverter does not match the saved profile',
  IMPORT_DATA_UNTRUSTED: 'the grid measurement is not trusted',
  OVERRIDE_ACTIVE: 'an override (Hold battery, Skip tonight or Prepare for power cut) is on',
  PLAN_INVALID: 'the plan is not valid',
  NO_HEADROOM: 'there is not enough import headroom',
  LEGACY_NOT_RETIRED: 'an older writer (SmartDeye) is not yet confirmed retired',
  OWNER_NOT_PRESENT: 'no commissioning session is open',
  UNATTENDED_NOT_ALLOWED: 'unattended charging is not allowed yet',
  ALERT_DRILL_STALE: 'the alert drill is more than 30 days old',
  RESTORE_MODE_NOT_FULL: 'the dongle recovery mode is not FULL (set it to FULL in the Recovery panel)',
  OUTSIDE_WINDOW: 'it is outside the charging window',
});
export const blockerText = (t) => BLOCKER_TEXT[t] || `condition ${clean(t, 40)}`;
/** Readiness blockers about the safety footing (profile, recovery, data trust, supervision): while one is listed the strip does not say that nothing needs the owner (UI-02). */
export const SAFETY_BLOCKERS = Object.freeze(['PROFILE_NOT_VALID', 'LIVE_NOT_MATCH', 'URM_NOT_READY', 'IMPORT_DATA_UNTRUSTED', 'DONGLE_UNAVAILABLE', 'FIRMWARE_NOT_R1', 'SUPERVISION_UNSTABLE']);
/** The configured safety inputs whose loss withholds the green "All clear", with the words used to name them (UI-02). The latch has its own, stronger rule. */
export const WATCHED_INPUTS = Object.freeze([
  ['alert_active', 'the alert flag'], ['f4_state', 'the stop state'], ['planned_stop_owed', 'the owed-stop flag'], ['baseline_tick_overdue', 'the overdue-stop flag'],
  ['start_inhibit', 'the start inhibits'], ['plan_export_hold', 'the override hold'], ['gentle_active', 'the Gentle flag'], ['free_power_active', 'the Free Power flag'],
  ['dump_active', 'the Dump to Grid flag'], ['deadman_armed', 'the safety timer flag'],
]);
export function listText(items) {
  const shown = items.slice(0, 3);
  const more = items.length - shown.length;
  if (more > 0) return `${shown.join(', ')} and ${more} more`;
  return shown.length > 1 ? `${shown.slice(0, -1).join(', ')} and ${shown[shown.length - 1]}` : shown[0] || '';
}

export const INHIBIT_TEXT = Object.freeze({
  RECOVERY_LATCH: 'A recovery is waiting to be cleared, so no charge will start.',
  SKIP_TONIGHT: 'Skip tonight is on: no charge will start tonight.',
  HOLD_BATTERY: 'Hold battery is on: the battery is being kept where it is.',
  PREPARE_POWER_CUT: 'Prepare for power cut is on: tonight\'s charge goes to 100 %.',
  PROFILE_NOT_VALID: 'The saved profile is not valid, so charging will not start.',
  PROFILE_MISMATCH: 'The inverter no longer matches the saved profile, so charging will not start.',
  SUPERVISION_NOT_STABLE: 'Supervision is not steady yet, so charging will not start.',
  CT_UNTRUSTED: 'The grid measurement is not trusted, so charging will not start.',
  OTHER_LEASE: 'Another ECCO operation is running, so a new one will not start.',
  DEADMAN_SUSPECT: 'Home Assistant has been quiet for a while, so a new charge will not start.',
});
export const inhibitText = (t) => INHIBIT_TEXT[t] || `A start inhibit is active (${clean(t, 40)}).`;

export const BASIS_TEXT = Object.freeze({
  CONFIGURED: 'your configured target',
  INTENT_ACCEPTED: 'Intelligence\'s target, accepted',
  INTENT_CLAMPED: 'Intelligence\'s target, limited by your bounds',
  INTENT_INVALID_FALLBACK: 'Intelligence advice was not usable, so your configured target',
  UNAVAILABLE: 'no target available',
});
export const basisText = (t) => BASIS_TEXT[t] || clean(t, 60).toLowerCase();

/** The calm posture while only Gentle automation is switched off (UI5 D3): protection is on, nothing is wrong, nothing is asked of the owner. */
export const POSTURE_LABEL = 'Protection on';
export const POSTURE_TEXT = 'Protection only. ECCO is watching and protecting your system. Automatic charging is off by your choice.';
export const AUTOMATION_OFF_CHIP = 'Automatic charging: off';

export const LEVELS = Object.freeze(['ok', 'active', 'notice', 'attention', 'critical']);
export const LEVEL_LABEL = Object.freeze({
  ok: 'All clear', active: 'Working', notice: 'Note', attention: 'Needs a look', critical: 'Stopped for safety',
});

// ===========================================================================
// 4. derivation
// ===========================================================================
/** A running Free Power or Dump to Grid session may pass its end time by this much (the dongle ends it on its next tick) before the strip calls it late. */
export const SESSION_GRACE_MS = 180000;
export const END_LINK_TEXT = 'Open End and restore';

/**
 * The time facts of ONE running session, from its end-time sensor (display only). `ent` is readEntity() of the configured end sensor.
 * unset: no end sensor is configured (an older dashboard), so nothing is said. unreadable: configured but missing, unknown, unavailable or not a time: said,
 * never skipped. running: time left and the clock of the end. ending: due now, inside the grace. overdue: the session is still open after its end time.
 */
export function sessionTimes(name, ent, nowMs, timeZone) {
  if (!ent || !ent.configured) return { name, state: 'unset', text: '' };
  const endMs = ent.down ? null : parseSessionEnd(ent.state, timeZone);
  if (endMs === null) return { name, state: 'unreadable', text: `${name}: the end time cannot be read.` };
  const clock = endClockText(endMs, nowMs, timeZone);
  const leftMs = endMs - nowMs;
  if (leftMs > 0) return { name, state: 'running', endMs, leftMs, clock, text: `${name}: ${leftText(leftMs)}, ends ${clock}.` };
  if (-leftMs <= SESSION_GRACE_MS) return { name, state: 'ending', endMs, leftMs, clock, text: `${name}: due to end at ${clock}.` };
  return { name, state: 'overdue', endMs, leftMs, clock, text: `${name} was due to end at ${clock}.` };
}

/**
 * deriveStatus: the one model of the strip. `getState(id)` returns {state, attributes} or undefined.
 * Returns {level, headline, detail, tonight, chips[], f4:{visible, enabled, why, state, pending}, latched, notes[]}.
 */
export function deriveStatus(cfg, getState, nowMs, opts = {}) {
  const timeZone = opts.timeZone || 'UTC';
  const E = {};
  for (const k of ENTITY_KEYS) E[k] = readEntity(cfg, getState, k);
  const notes = [];

  // --- the latch: unknown is never off (contract 1.4, OP-03) ---
  const latchOn = E.recovery_latch.on;
  const latchDown = E.recovery_latch.down;
  const latched = latchOn || latchDown;

  // --- F4 progress ---
  const f4s = E.f4_state.down ? null : String(E.f4_state.state).toUpperCase();
  const f4Pending = f4s === 'PENDING';
  const f4Unconfirmed = f4s === 'UNCONFIRMED';

  // --- open obligations that can charge from the grid ---
  const leases = [];
  if (E.gentle_active.on) leases.push('Gentle charging');
  if (E.free_power_active.on) leases.push('Free Power');
  if (E.dump_active.on) leases.push('Dump to Grid');
  const leaseUnknown = ['gentle_active', 'free_power_active', 'dump_active'].filter((k) => E[k].configured && E[k].down);
  const deadman = E.deadman_armed.on;
  const deadmanUnknown = E.deadman_armed.configured && E.deadman_armed.down;
  const owed = E.planned_stop_owed.on;
  const overdue = E.baseline_tick_overdue.on;

  // --- tonight's plan ---
  const tonight = deriveTonight(E, nowMs, timeZone);

  // --- how long a running Free Power or Dump to Grid session has left (display only; nothing here ends or changes anything) ---
  const sessions = [];
  if (E.free_power_active.on) sessions.push(sessionTimes('Free Power', E.free_power_ends_at, nowMs, timeZone));
  if (E.dump_active.on) sessions.push(sessionTimes('Dump to Grid', E.dump_ends_at, nowMs, timeZone));
  const lateSession = sessions.find((x) => x.state === 'overdue') || null;

  // --- safety inputs that cannot be read (UI-02): a configured entity that is missing, unknown or unavailable ---
  const unreadable = WATCHED_INPUTS.filter(([k]) => E[k].configured && E[k].down).map(([, label]) => label);
  const safetyBlockers = tonight.readiness === 'NOT_READY' ? tonight.blockers.filter((b) => SAFETY_BLOCKERS.includes(String(b).toUpperCase())).map((b) => String(b).toUpperCase()) : [];
  let unreadableSaid = false;
  let outageSaid = false;
  let sessionSaid = false;

  // --- the mains (owner direction 14 Dec 2026): an outage is said ONLY when the grid-connected flag reads exactly off. Unknown, unavailable,
  // missing or any other word is "cannot be read", never an outage. ---
  const gridState = gridWord(E.grid_connected);
  const gridOut = gridState === 'outage';
  const gridUnknown = gridState === 'unknown';

  // --- inhibits ---
  const inhibitTokens = E.start_inhibit.down ? [] : tokens(E.start_inhibit.state).filter((t) => t.toUpperCase() !== 'NONE');
  const hold = E.plan_export_hold.configured && !E.plan_export_hold.down && E.plan_export_hold.state !== 'clear';
  const heldBy = hold ? holdList(E.plan_export_hold.attrs.held_by) : [];

  // --- the one sentence, by priority ---
  let level = 'ok';
  let posture = null;
  let headline;
  let detail = '';
  // Automation switched off is the owner's choice, not a fault: it is the one NOT_READY reason that is calm (UI5 D3). The posture applies only when
  // nothing above it in this ladder (latch, stop, alert, running charge, outage, inhibit, unreadable input, safety blocker) speaks.
  const automationOff = tonight.readiness === 'NOT_READY' && tonight.blockers.some((b) => String(b).toUpperCase() === 'AUTOMATION_DISABLED');
  if (latched) {
    level = 'critical';
    if (latchDown) {
      headline = 'ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.';
      detail = 'Nothing new will start. Charging that is already running is being watched by the dongle.';
    } else {
      const banner = !E.recovery_banner.down && E.recovery_banner.state.toUpperCase() !== 'NONE' ? clean(E.recovery_banner.state) : '';
      const status = !E.recovery_status.down ? clean(E.recovery_status.state) : '';
      headline = banner || status || 'ECCO has stopped charging and is waiting for a recovery to finish.';
      if (banner && status && status !== banner) detail = status;
      else detail = 'Nothing new will start until the recovery is cleared on the Geek dashboard.';
    }
  } else if (f4Unconfirmed) {
    level = 'critical';
    headline = 'Grid charging may NOT have stopped. ECCO is retrying.';
    detail = 'At the inverter display, untick Grid on every slot now.';
  } else if (f4Pending) {
    level = 'attention';
    headline = 'Stopping grid charging: confirming that the Grid source is clear.';
  } else if (E.alert_active.on) {
    level = 'attention';
    headline = 'An ECCO alert is active. The Geek dashboard has the details.';
  } else if (overdue) {
    level = 'attention';
    headline = 'A planned stop is still owed back to the saved profile and is overdue.';
    detail = 'Tomorrow\'s cheap-rate charge may not start until it is put back.';
  } else if (leases.length) {
    level = 'active';
    headline = `${leases.join(' and ')} ${leases.length > 1 ? 'are' : 'is'} running.`;
    // the time left and the end of a Free Power or Dump to Grid session come FIRST (they are short and the owner needs them); the longer Gentle status follows
    const lines = [];
    for (const x of sessions) if (x.text) lines.push(x.text);
    const gentleLine = !E.auto_status.down && E.auto_status.configured && E.gentle_active.on ? clean(E.auto_status.state) : '';
    if (gentleLine !== '') lines.push(gentleLine);
    if (lateSession) {
      // still open after its end time: a session that should have finished is never shown as a calm "running" (the strip only says so; it changes nothing)
      level = 'attention';
      headline = `${lateSession.name} is still running after its end time.`;
    }
    // the detail keeps the 200 character contract: the lines that fit are joined in this order, a line that does not fit is a note (never cut, never lost)
    for (const line of lines) {
      const next = detail === '' ? line : `${detail} ${line}`;
      if (next.length <= MAX_TEXT) detail = next;
      else notes.push(line);
    }
    sessionSaid = true;
  } else if (owed) {
    level = 'notice';
    headline = 'Grid charging was stopped at the target. The charging tick returns after the slot ends.';
  } else if (gridOut) {
    level = 'attention';
    headline = 'Grid outage: the mains supply is lost.';
    detail = 'ECCO cannot charge from the grid until it returns.';
    outageSaid = true;
  } else if (inhibitTokens.length || hold) {
    level = 'notice';
    headline = inhibitTokens.length ? inhibitText(inhibitTokens[0]) : holdText(heldBy);
    const more = inhibitTokens.length - 1;
    if (more > 0) detail = `${more} more reason${more === 1 ? '' : 's'} are on the Geek dashboard.`;
  } else if (unreadable.length) {
    level = 'attention';
    headline = `ECCO cannot read ${listText(unreadable)}, so it cannot say that all is clear.`;
    detail = 'The Geek dashboard shows which sensor is missing or unavailable.';
    unreadableSaid = true;
  } else if (safetyBlockers.length) {
    level = 'notice';
    headline = `ECCO is watching, but Gentle charging is not ready: ${blockerText(safetyBlockers[0])}.`;
    const more = safetyBlockers.length - 1;
    if (more > 0) detail = `${more} more reason${more === 1 ? '' : 's'} are on the Geek dashboard.`;
  } else if (automationOff) {
    level = 'ok';
    posture = 'protection';
    headline = POSTURE_TEXT;
  } else if (tonight.readiness === 'NOT_READY') {
    // Automation is on but Gentle is not ready: a note with the first reason, never a green "All clear" beside an amber "Not ready".
    level = 'notice';
    headline = tonight.blockers.length ? `ECCO is watching, but Gentle charging is not ready: ${blockerText(tonight.blockers[0])}.` : 'ECCO is watching, but Gentle charging is not ready.';
    const more = tonight.blockers.length - 1;
    if (more > 0) detail = `${more} more reason${more === 1 ? '' : 's'} are on the Geek dashboard.`;
  } else if (tonight.readinessText && tonight.readinessTone === 'notice') {
    level = 'notice';
    headline = tonight.readiness === null ? 'Gentle readiness cannot be read, so ECCO cannot say that all is clear.' : `ECCO is watching, but Gentle readiness reads ${clean(tonight.readiness, 30)}.`;
  } else {
    level = 'ok';
    headline = 'All clear. ECCO is watching and nothing needs you.';
  }
  // a stop, a latch or an alert above takes the headline: the time left of a running session is then a note, never lost
  if (!sessionSaid) for (const x of sessions) if (x.text) notes.push(x.text);
  if (!latched && unreadable.length && !unreadableSaid) notes.push(`Cannot be read right now: ${listText(unreadable)}.`);
  if (!latched && !f4Pending && !f4Unconfirmed) {
    if (leaseUnknown.length) notes.push('A charging flag cannot be read, so the stop button stays visible.');
    if (deadmanUnknown) notes.push('The safety timer flag cannot be read, so the stop button stays visible.');
  }

  // --- chips (small facts, never advice) ---
  const chips = [];
  if (posture === 'protection') chips.push({ key: 'auto', tone: 'info', text: AUTOMATION_OFF_CHIP });
  else if (tonight.readinessText) chips.push({ key: 'readiness', tone: tonight.readinessTone, text: tonight.readinessText });
  if (hold && !inhibitTokens.length) chips.push({ tone: 'notice', text: holdText(heldBy) });
  else if (inhibitTokens.length && !latched) chips.push({ tone: 'notice', text: `${inhibitTokens.length} start inhibit${inhibitTokens.length === 1 ? '' : 's'}` });
  if (tonight.intentText) chips.push({ key: 'intent', tone: 'info', text: tonight.intentText });
  if (gridOut && !outageSaid) chips.push({ tone: 'notice', text: 'GRID OUTAGE: mains supply lost' });
  if (gridUnknown) chips.push({ tone: 'info', text: 'Grid power unknown' });

  // --- the F4 region ---
  const f4always = !!cfg.f4_always;
  const f4Open = latched || leases.length > 0 || deadman || deadmanUnknown || leaseUnknown.length > 0 || f4Pending || f4Unconfirmed || owed;
  const f4Visible = f4always || f4Open;
  const btn = E.f4_button;
  const f4Enabled = buttonAvailable(btn); // unknown = never pressed = pressable (UI-01); only missing or unavailable is disabled
  const f4 = {
    visible: f4Visible,
    enabled: f4Enabled,
    // UIFIX (owner direction 4, coordinator decision D2): the region is a compact bar AT REST (visible only because it is always on: nothing is charging or owed, no stop is in progress, no flag
    // is unreadable, and the button can be pressed) and the full region as soon as a charge, an export, a recovery, a stop in progress or an unreadable flag is open, or the button is unavailable.
    mode: f4Open || !f4Enabled ? 'open' : 'rest',
    why: f4Visible ? f4Why({ latched, leases, deadman, owed, f4Pending, f4Unconfirmed, deadmanUnknown, leaseUnknown }) : '',
    state: f4s,
    stateText: f4s ? f4StateText(f4s) : 'stop state unknown',
    disabledText: f4Enabled ? '' : 'The stop button is not available right now. Use the inverter display to untick Grid.',
  };

  // the way to the End control: one tap to the page that holds it (a link, never a call); while Free Power or Dump to Grid is running, and also while one of those two flags cannot be read
  // (a session that may be open is never left without the way to End it), and only when the dashboard names that page
  const endPath = typeof cfg.end_path === 'string' && PATH_RE.test(cfg.end_path) && !cfg.end_path.includes('..') ? cfg.end_path : null;
  const endFlagUnreadable = ['free_power_active', 'dump_active'].some((k) => E[k].configured && E[k].down);
  const endLink = { visible: (sessions.length > 0 || endFlagUnreadable) && endPath !== null, path: endPath, text: END_LINK_TEXT };

  const accent = E.gentle_active.on ? 'gentle' : E.free_power_active.on ? 'free' : E.dump_active.on ? 'dump' : 'info';
  return { level, levelLabel: posture === 'protection' ? POSTURE_LABEL : LEVEL_LABEL[level], posture, accent, headline, detail, tonight, chips, f4, latched, notes, inhibits: inhibitTokens, grid: gridState, sessions, endLink };
}

/** The mains word of the grid-connected flag: 'connected' (on), 'outage' (exactly off), else 'unknown' (also when it is not configured). */
export function gridWord(ent) {
  if (!ent || !ent.configured || ent.missing || ent.down) return ent && ent.configured ? 'unknown' : 'unset';
  if (ent.state === 'on') return 'connected';
  if (ent.state === 'off') return 'outage';
  return 'unknown';
}

function holdList(v) {
  if (Array.isArray(v)) return v.map((x) => clean(x, 40)).filter(Boolean);
  if (typeof v === 'string' && v) return tokens(v).map((x) => clean(x, 40));
  return [];
}
function holdText(by) {
  return by.length ? `Override on: ${by.join(', ')}.` : 'An override is on.';
}
function f4Why(c) {
  if (c.latched) return 'A recovery is open.';
  if (c.f4Unconfirmed) return 'The last stop was not confirmed.';
  if (c.f4Pending) return 'A stop is in progress.';
  if (c.leases.length) return `${c.leases.join(' and ')} ${c.leases.length > 1 ? 'are' : 'is'} open.`;
  if (c.deadman) return 'The 5-minute safety timer is armed. It stops grid charging by itself if Home Assistant is lost.';
  if (c.owed) return 'A cheap-rate charge is waiting to be put back.';
  if (c.deadmanUnknown || c.leaseUnknown.length) return 'A charging flag cannot be read, so the stop button stays visible.';
  return 'Always available.';
}
export function f4StateText(s) {
  switch (s) {
    case 'NONE': return 'no stop in progress';
    case 'PENDING': return 'stop in progress, confirming';
    case 'VERIFIED': return 'last stop confirmed (two clear reads)';
    case 'UNCONFIRMED': return 'last stop NOT confirmed, retrying';
    default: return `stop state ${clean(s, 30)}`;
  }
}

export function deriveTonight(E, nowMs, timeZone) {
  const t = { target: null, basis: '', windowText: null, readiness: null, readinessText: '', readinessTone: 'info', blockers: [], intentText: '', has: false };
  if (E.target_soc.configured && !E.target_soc.down) {
    const v = Number(E.target_soc.state);
    if (Number.isFinite(v) && v >= 0 && v <= 100) t.target = Math.round(v);
  }
  if (E.target_basis.configured && !E.target_basis.down) t.basis = basisText(E.target_basis.state);
  const s = E.window_start.configured && !E.window_start.down ? parseTime(E.window_start.state) : null;
  const e = E.window_end.configured && !E.window_end.down ? parseTime(E.window_end.state) : null;
  if (s !== null && e !== null && e > s) t.windowText = windowText(s, e, nowMs, timeZone);
  if (E.readiness.configured && !E.readiness.down) {
    t.readiness = E.readiness.state.toUpperCase();
    t.blockers = E.readiness_blockers.configured && !E.readiness_blockers.down
      ? tokens(E.readiness_blockers.state).filter((x) => x.toUpperCase() !== 'NONE') : [];
    if (t.readiness === 'UNATTENDED_READY') { t.readinessText = 'Ready to run unattended'; t.readinessTone = 'good'; }
    else if (t.readiness === 'ATTENDED_READY') { t.readinessText = 'Ready when you are (attended)'; t.readinessTone = 'good'; }
    else if (t.readiness === 'NOT_READY') {
      const b = t.blockers.slice(0, 2).map(blockerText);
      const more = t.blockers.length - b.length;
      t.readinessText = b.length ? `Not ready: ${b.join('; ')}${more > 0 ? ` (and ${more} more)` : ''}` : 'Not ready';
      t.readinessTone = 'notice';
    } else { t.readinessText = `Readiness ${clean(t.readiness, 30)}`; t.readinessTone = 'notice'; }
  } else if (E.readiness.configured) { t.readinessText = 'Readiness cannot be read'; t.readinessTone = 'notice'; }
  if (E.intent_status.configured && !E.intent_status.down && E.intent_status.state.toUpperCase() === 'VALID'
      && E.intent_target.configured && !E.intent_target.down) {
    const iv = Number(E.intent_target.state);
    if (Number.isFinite(iv) && iv >= 0 && iv <= 100) t.intentText = `Intelligence suggests ${Math.round(iv)} %`;
  }
  t.has = t.target !== null || t.windowText !== null || t.readinessText !== '';
  return t;
}

// ===========================================================================
// 5. renderers (pure: they return strings)
// ===========================================================================
// <ecco-design:begin>
// Generated by frontend/ecco-design/tools/sync_design.mjs (tokens=5679b3d1c92d components=40074b40e9f2). Do not edit by hand.
const DESIGN_CSS = String.raw`:host,
:root {
  --ecco-s-1: 4px;
  --ecco-s-2: 8px;
  --ecco-s-3: 12px;
  --ecco-s-4: 16px;
  --ecco-s-5: 20px;
  --ecco-s-6: 24px;
  --ecco-s-8: 32px;
  --ecco-s-10: 40px;
  --ecco-s-12: 48px;
  --ecco-r-card: var(--ecco-theme-radius-card, 24px);
  --ecco-r-panel: 20px;
  --ecco-r-sub: 16px;
  --ecco-r-tile: 14px;
  --ecco-r-field: 12px;
  --ecco-r-bar: 6px;
  --ecco-r-chip: 999px;
  --ecco-tap: 44px;
  --ecco-tap-lg: 56px;
  --ecco-icon: 22px;
  --ecco-icon-sm: 16px;
  --ecco-icon-lg: 28px;
  --ecco-badge: 36px;
  --ecco-stroke: 1.9;
  --ecco-font: var(--ecco-theme-font, var(--ha-font-family-body, var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif)));
  --ecco-font-mono: ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, "Liberation Mono", monospace;
  --ecco-fs-eyebrow: 11px;
  --ecco-fs-caption: 12px;
  --ecco-fs-sm: 13px;
  --ecco-fs-base: 14px;
  --ecco-fs-md: 16px;
  --ecco-fs-lg: 19px;
  --ecco-fs-xl: 24px;
  --ecco-fs-2xl: 32px;
  --ecco-fs-display: clamp(40px, 7cqi + 16px, 68px);
  --ecco-fw-body: 500;
  --ecco-fw-label: 600;
  --ecco-fw-strong: 700;
  --ecco-fw-num: 800;
  --ecco-fw-brand: 900;
  --ecco-ls-tight: -0.02em;
  --ecco-ls-num: -0.01em;
  --ecco-ls-eyebrow: 0.08em;
  --ecco-ls-wordmark: 0.34em;
  --ecco-lh-tight: 1.1;
  --ecco-lh-snug: 1.25;
  --ecco-lh-body: 1.4;
  --ecco-lh-loose: 1.55;
  --ecco-dur-fast: 160ms;
  --ecco-dur: 280ms;
  --ecco-dur-slow: 600ms;
  --ecco-dur-fade: 900ms;
  --ecco-breathe: 4.5s;
  --ecco-ease: cubic-bezier(0.2, 0.7, 0.2, 1);
  --ecco-ease-inout: cubic-bezier(0.45, 0, 0.25, 1);
  --ecco-glass-blur: 6px;
}
:host,
:root,
[data-ecco-theme="dark"] {
  color-scheme: dark;
  --ecco-bg-top: #14213a;
  --ecco-bg-mid: #0a1220;
  --ecco-bg-low: #0d1626;
  --ecco-panel: rgba(255, 255, 255, 0.045);
  --ecco-panel-2: rgba(255, 255, 255, 0.07);
  --ecco-tile: rgba(255, 255, 255, 0.035);
  --ecco-border: rgba(255, 255, 255, 0.09);
  --ecco-border-strong: rgba(255, 255, 255, 0.16);
  --ecco-hairline: rgba(255, 255, 255, 0.05);
  --ecco-track: rgba(255, 255, 255, 0.1);
  --ecco-glass: rgba(9, 14, 26, 0.84);
  --ecco-scrim: rgba(3, 7, 16, 0.62);
  --ecco-sheen: rgba(255, 255, 255, 0.07);
  --ecco-text: #e9eefb;
  --ecco-text-2: #9aa7c2;
  --ecco-text-3: #6b7894;
  --ecco-on-solid: #07101d;
  --ecco-focus: #7fe3ff;
  --ecco-shadow-card: 0 18px 50px rgba(0, 0, 0, 0.45);
  --ecco-shadow-raised: 0 8px 24px rgba(0, 0, 0, 0.35);
  --ecco-shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.55);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  --ecco-tint: 22%;
  --ecco-tint-soft: 14%;
  --ecco-line-mix: 45%;
  --ecco-glow-mix: 42%;
  --ecco-solar: #f7c948;
  --ecco-solar-ink: #ffd96b;
  --ecco-battery: #35e08a;
  --ecco-battery-ink: #62eaa6;
  --ecco-house: #22d3ee;
  --ecco-house-ink: #5de2f5;
  --ecco-import: #3ea6ff;
  --ecco-import-ink: #7cc0ff;
  --ecco-export: #f472b6;
  --ecco-export-ink: #f79bc9;
  --ecco-gentle: #b8a4ff;
  --ecco-gentle-ink: #cdbfff;
  --ecco-free: #5eead4;
  --ecco-free-ink: #8ff2e1;
  --ecco-dump: #ff8a3d;
  --ecco-dump-ink: #ffa66b;
  --ecco-accent: var(--ecco-theme-accent, #5aa9ff);
  --ecco-accent-ink: #8cc2ff;
  --ecco-accent-2: #7a6bff;
  --ecco-ok: #35e08a;
  --ecco-ok-ink: #62eaa6;
  --ecco-info: var(--ecco-theme-accent, #5aa9ff);
  --ecco-info-ink: #8cc2ff;
  --ecco-warn: #f5b942;
  --ecco-warn-ink: #ffcf70;
  --ecco-alert: #ff6b6b;
  --ecco-alert-ink: #ff9a9a;
  --ecco-alert-solid: #ff5c6c;
  --ecco-neutral: #8e9bb7;
  --ecco-neutral-ink: #aab6cf;
  --ecco-state-live: #6fdca0;
  --ecco-state-stale: #f2bd5c;
  --ecco-state-unavailable: #ff9d94;
  --ecco-state-unknown: #b4bfce;
  --ecco-state-simulated: #c9b0ff;
  --ecco-state-unverified: #f2bd5c;
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  color-scheme: light;
  --ecco-bg-top: #ffffff;
  --ecco-bg-mid: #edf2fa;
  --ecco-bg-low: #e2eaf5;
  --ecco-panel: rgba(255, 255, 255, 0.78);
  --ecco-panel-2: rgba(255, 255, 255, 0.96);
  --ecco-tile: rgba(255, 255, 255, 0.62);
  --ecco-border: rgba(16, 38, 78, 0.13);
  --ecco-border-strong: rgba(16, 38, 78, 0.26);
  --ecco-hairline: rgba(16, 38, 78, 0.08);
  --ecco-track: rgba(16, 38, 78, 0.1);
  --ecco-glass: rgba(255, 255, 255, 0.9);
  --ecco-scrim: rgba(13, 26, 51, 0.38);
  --ecco-sheen: rgba(255, 255, 255, 0.85);
  --ecco-text: #0d1a33;
  --ecco-text-2: #475877;
  --ecco-text-3: #7a88a6;
  --ecco-on-solid: #ffffff;
  --ecco-focus: #0b57d0;
  --ecco-shadow-card: 0 14px 40px rgba(25, 50, 100, 0.14);
  --ecco-shadow-raised: 0 6px 18px rgba(25, 50, 100, 0.12);
  --ecco-shadow-pop: 0 12px 32px rgba(25, 50, 100, 0.2);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.9);
  --ecco-tint: 14%;
  --ecco-tint-soft: 11%;
  --ecco-line-mix: 55%;
  --ecco-glow-mix: 30%;
  --ecco-solar: #b58000;
  --ecco-solar-ink: #7a5200;
  --ecco-battery: #0f9a53;
  --ecco-battery-ink: #0a7340;
  --ecco-house: #0891b2;
  --ecco-house-ink: #0e6f8a;
  --ecco-import: #2477e0;
  --ecco-import-ink: #1a5fb8;
  --ecco-export: #db2777;
  --ecco-export-ink: #b0195f;
  --ecco-gentle: #7c5cf0;
  --ecco-gentle-ink: #5b3fd0;
  --ecco-free: #0d9488;
  --ecco-free-ink: #0d6b64;
  --ecco-dump: #c2410c;
  --ecco-dump-ink: #9a3412;
  --ecco-accent: var(--ecco-theme-accent, #1a66e6);
  --ecco-accent-ink: #1a5fb8;
  --ecco-accent-2: #5b3fd0;
  --ecco-ok: #0f9a53;
  --ecco-ok-ink: #0a7340;
  --ecco-info: var(--ecco-theme-accent, #1a66e6);
  --ecco-info-ink: #1a5fb8;
  --ecco-warn: #b58000;
  --ecco-warn-ink: #8a4b00;
  --ecco-alert: #d92d3a;
  --ecco-alert-ink: #b3261e;
  --ecco-alert-solid: #d92d3a;
  --ecco-neutral: #5b6c8a;
  --ecco-neutral-ink: #475877;
  --ecco-state-live: #13693b;
  --ecco-state-stale: #8a4b00;
  --ecco-state-unavailable: #a8201a;
  --ecco-state-unknown: #515c6b;
  --ecco-state-simulated: #5b32a8;
  --ecco-state-unverified: #7a4d00;
}
:host,
:root,
[data-ecco-theme] {
  --ecco-solar-soft: color-mix(in srgb, var(--ecco-solar) var(--ecco-tint-soft), transparent);
  --ecco-solar-line: color-mix(in srgb, var(--ecco-solar) var(--ecco-line-mix), transparent);
  --ecco-solar-glow: color-mix(in srgb, var(--ecco-solar) var(--ecco-glow-mix), transparent);
  --ecco-battery-soft: color-mix(in srgb, var(--ecco-battery) var(--ecco-tint-soft), transparent);
  --ecco-battery-line: color-mix(in srgb, var(--ecco-battery) var(--ecco-line-mix), transparent);
  --ecco-battery-glow: color-mix(in srgb, var(--ecco-battery) var(--ecco-glow-mix), transparent);
  --ecco-house-soft: color-mix(in srgb, var(--ecco-house) var(--ecco-tint-soft), transparent);
  --ecco-house-line: color-mix(in srgb, var(--ecco-house) var(--ecco-line-mix), transparent);
  --ecco-house-glow: color-mix(in srgb, var(--ecco-house) var(--ecco-glow-mix), transparent);
  --ecco-import-soft: color-mix(in srgb, var(--ecco-import) var(--ecco-tint-soft), transparent);
  --ecco-import-line: color-mix(in srgb, var(--ecco-import) var(--ecco-line-mix), transparent);
  --ecco-import-glow: color-mix(in srgb, var(--ecco-import) var(--ecco-glow-mix), transparent);
  --ecco-export-soft: color-mix(in srgb, var(--ecco-export) var(--ecco-tint-soft), transparent);
  --ecco-export-line: color-mix(in srgb, var(--ecco-export) var(--ecco-line-mix), transparent);
  --ecco-export-glow: color-mix(in srgb, var(--ecco-export) var(--ecco-glow-mix), transparent);
  --ecco-gentle-soft: color-mix(in srgb, var(--ecco-gentle) var(--ecco-tint-soft), transparent);
  --ecco-gentle-line: color-mix(in srgb, var(--ecco-gentle) var(--ecco-line-mix), transparent);
  --ecco-gentle-glow: color-mix(in srgb, var(--ecco-gentle) var(--ecco-glow-mix), transparent);
  --ecco-free-soft: color-mix(in srgb, var(--ecco-free) var(--ecco-tint-soft), transparent);
  --ecco-free-line: color-mix(in srgb, var(--ecco-free) var(--ecco-line-mix), transparent);
  --ecco-free-glow: color-mix(in srgb, var(--ecco-free) var(--ecco-glow-mix), transparent);
  --ecco-dump-soft: color-mix(in srgb, var(--ecco-dump) var(--ecco-tint-soft), transparent);
  --ecco-dump-line: color-mix(in srgb, var(--ecco-dump) var(--ecco-line-mix), transparent);
  --ecco-dump-glow: color-mix(in srgb, var(--ecco-dump) var(--ecco-glow-mix), transparent);
  --ecco-accent-soft: color-mix(in srgb, var(--ecco-accent) var(--ecco-tint-soft), transparent);
  --ecco-accent-line: color-mix(in srgb, var(--ecco-accent) var(--ecco-line-mix), transparent);
  --ecco-accent-glow: color-mix(in srgb, var(--ecco-accent) var(--ecco-glow-mix), transparent);
  --ecco-ok-soft: color-mix(in srgb, var(--ecco-ok) var(--ecco-tint-soft), transparent);
  --ecco-ok-line: color-mix(in srgb, var(--ecco-ok) var(--ecco-line-mix), transparent);
  --ecco-ok-glow: color-mix(in srgb, var(--ecco-ok) var(--ecco-glow-mix), transparent);
  --ecco-info-soft: color-mix(in srgb, var(--ecco-info) var(--ecco-tint-soft), transparent);
  --ecco-info-line: color-mix(in srgb, var(--ecco-info) var(--ecco-line-mix), transparent);
  --ecco-info-glow: color-mix(in srgb, var(--ecco-info) var(--ecco-glow-mix), transparent);
  --ecco-warn-soft: color-mix(in srgb, var(--ecco-warn) var(--ecco-tint-soft), transparent);
  --ecco-warn-line: color-mix(in srgb, var(--ecco-warn) var(--ecco-line-mix), transparent);
  --ecco-warn-glow: color-mix(in srgb, var(--ecco-warn) var(--ecco-glow-mix), transparent);
  --ecco-alert-soft: color-mix(in srgb, var(--ecco-alert) var(--ecco-tint-soft), transparent);
  --ecco-alert-line: color-mix(in srgb, var(--ecco-alert) var(--ecco-line-mix), transparent);
  --ecco-alert-glow: color-mix(in srgb, var(--ecco-alert) var(--ecco-glow-mix), transparent);
  --ecco-neutral-soft: color-mix(in srgb, var(--ecco-neutral) var(--ecco-tint-soft), transparent);
  --ecco-neutral-line: color-mix(in srgb, var(--ecco-neutral) var(--ecco-line-mix), transparent);
  --ecco-neutral-glow: color-mix(in srgb, var(--ecco-neutral) var(--ecco-glow-mix), transparent);
  --ecco-gradient-accent: linear-gradient(135deg, var(--ecco-accent), var(--ecco-accent-2));
  --ecco-page: radial-gradient(120% 90% at 20% 0%, var(--ecco-bg-top) 0%, var(--ecco-bg-mid) 48%, var(--ecco-bg-low) 100%);
  --ecco-a: var(--ecco-accent);
  --ecco-a-ink: var(--ecco-accent-ink);
  --ecco-a-soft: var(--ecco-accent-soft);
  --ecco-a-line: var(--ecco-accent-line);
  --ecco-a-glow: var(--ecco-accent-glow);
}
:host,
:root,
[data-ecco-theme] {
  --ecco-scene-lamp: 255, 178, 86;
  --ecco-scene-shadow: 5, 10, 22;
  --ecco-scene-bg: #050a14;
  --ecco-lip: 52px;
  --ecco-lip-narrow: 44px;
  --ecco-blur-dock: 16px;
  --ecco-blur-chrome: 46px;
  --ecco-wall-k: 1;
  --ecco-feature-fill: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
}
:host,
:root,
[data-ecco-theme="dark"] {
  --ecco-dock-fill-1: rgba(20, 30, 58, 0.92);
  --ecco-dock-fill-2: rgba(9, 14, 27, 0.90);
  --ecco-dock-solid: #0f1830;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 8%;
  --ecco-dock-border: rgba(255, 255, 255, 0.14);
  --ecco-dock-text-2: #b4c0d8;
  --ecco-pin-fill: rgba(9, 14, 26, 0.84);
  --ecco-chip-glass: rgba(9, 14, 26, 0.74);
  --ecco-strip-fill-1: rgba(26, 38, 70, 0.80);
  --ecco-strip-fill-2: rgba(9, 14, 27, 0.78);
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  --ecco-dock-fill-1: rgba(255, 255, 255, 0.94);
  --ecco-dock-fill-2: rgba(244, 248, 255, 0.92);
  --ecco-dock-solid: #ffffff;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 0%;
  --ecco-dock-border: rgba(16, 38, 78, 0.16);
  --ecco-dock-text-2: #475877;
  --ecco-pin-fill: rgba(255, 255, 255, 0.9);
  --ecco-chip-glass: rgba(255, 255, 255, 0.82);
  --ecco-strip-fill-1: rgba(255, 255, 255, 0.92);
  --ecco-strip-fill-2: rgba(244, 248, 255, 0.9);
}
.ecco-scope {
  box-sizing: border-box;
  color: var(--ecco-text);
  font-family: var(--ecco-font);
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-body);
  line-height: var(--ecco-lh-body);
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
}
.ecco-scope *,
.ecco-scope *::before,
.ecco-scope *::after {
  box-sizing: inherit;
}
.ecco-scope button,
.ecco-scope input,
.ecco-scope select {
  font: inherit;
  color: inherit;
}
.ecco-scope :focus-visible {
  outline: 3px solid var(--ecco-focus);
  outline-offset: 2px;
}
.ecco-scope :focus:not(:focus-visible) {
  outline: none;
}
.ecco-card {
  position: relative;
  display: block;
  container-type: inline-size;
  padding: var(--ecco-s-4);
  overflow: hidden;
  color: var(--ecco-text);
  background: var(--ecco-page);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-card);
  box-shadow: var(--ecco-shadow-card);
}
.ecco-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-1) var(--ecco-s-1) var(--ecco-s-3);
}
.ecco-wordmark {
  margin-bottom: 2px;
  font-size: 15px;
  font-weight: var(--ecco-fw-brand);
  letter-spacing: var(--ecco-ls-wordmark);
  color: var(--ecco-text);
}
.ecco-wordmark__e {
  color: var(--ecco-ok);
}
.ecco-sr {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: 0;
}
.ecco-mono {
  font-family: var(--ecco-font-mono);
  font-size: 0.92em;
  letter-spacing: 0;
  overflow-wrap: anywhere;
}
.ecco-a-solar { --ecco-a: var(--ecco-solar); --ecco-a-ink: var(--ecco-solar-ink); --ecco-a-soft: var(--ecco-solar-soft); --ecco-a-line: var(--ecco-solar-line); --ecco-a-glow: var(--ecco-solar-glow); }
.ecco-a-battery { --ecco-a: var(--ecco-battery); --ecco-a-ink: var(--ecco-battery-ink); --ecco-a-soft: var(--ecco-battery-soft); --ecco-a-line: var(--ecco-battery-line); --ecco-a-glow: var(--ecco-battery-glow); }
.ecco-a-house { --ecco-a: var(--ecco-house); --ecco-a-ink: var(--ecco-house-ink); --ecco-a-soft: var(--ecco-house-soft); --ecco-a-line: var(--ecco-house-line); --ecco-a-glow: var(--ecco-house-glow); }
.ecco-a-import { --ecco-a: var(--ecco-import); --ecco-a-ink: var(--ecco-import-ink); --ecco-a-soft: var(--ecco-import-soft); --ecco-a-line: var(--ecco-import-line); --ecco-a-glow: var(--ecco-import-glow); }
.ecco-a-export { --ecco-a: var(--ecco-export); --ecco-a-ink: var(--ecco-export-ink); --ecco-a-soft: var(--ecco-export-soft); --ecco-a-line: var(--ecco-export-line); --ecco-a-glow: var(--ecco-export-glow); }
.ecco-a-gentle { --ecco-a: var(--ecco-gentle); --ecco-a-ink: var(--ecco-gentle-ink); --ecco-a-soft: var(--ecco-gentle-soft); --ecco-a-line: var(--ecco-gentle-line); --ecco-a-glow: var(--ecco-gentle-glow); }
.ecco-a-free { --ecco-a: var(--ecco-free); --ecco-a-ink: var(--ecco-free-ink); --ecco-a-soft: var(--ecco-free-soft); --ecco-a-line: var(--ecco-free-line); --ecco-a-glow: var(--ecco-free-glow); }
.ecco-a-dump { --ecco-a: var(--ecco-dump); --ecco-a-ink: var(--ecco-dump-ink); --ecco-a-soft: var(--ecco-dump-soft); --ecco-a-line: var(--ecco-dump-line); --ecco-a-glow: var(--ecco-dump-glow); }
.ecco-a-accent { --ecco-a: var(--ecco-accent); --ecco-a-ink: var(--ecco-accent-ink); --ecco-a-soft: var(--ecco-accent-soft); --ecco-a-line: var(--ecco-accent-line); --ecco-a-glow: var(--ecco-accent-glow); }
.ecco-t-ok { --ecco-a: var(--ecco-ok); --ecco-a-ink: var(--ecco-ok-ink); --ecco-a-soft: var(--ecco-ok-soft); --ecco-a-line: var(--ecco-ok-line); --ecco-a-glow: var(--ecco-ok-glow); }
.ecco-t-info { --ecco-a: var(--ecco-info); --ecco-a-ink: var(--ecco-info-ink); --ecco-a-soft: var(--ecco-info-soft); --ecco-a-line: var(--ecco-info-line); --ecco-a-glow: var(--ecco-info-glow); }
.ecco-t-warn { --ecco-a: var(--ecco-warn); --ecco-a-ink: var(--ecco-warn-ink); --ecco-a-soft: var(--ecco-warn-soft); --ecco-a-line: var(--ecco-warn-line); --ecco-a-glow: var(--ecco-warn-glow); }
.ecco-t-alert { --ecco-a: var(--ecco-alert); --ecco-a-ink: var(--ecco-alert-ink); --ecco-a-soft: var(--ecco-alert-soft); --ecco-a-line: var(--ecco-alert-line); --ecco-a-glow: var(--ecco-alert-glow); }
.ecco-t-neutral { --ecco-a: var(--ecco-neutral); --ecco-a-ink: var(--ecco-neutral-ink); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); --ecco-a-glow: var(--ecco-neutral-glow); }
.ecco-eyebrow {
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  line-height: var(--ecco-lh-snug);
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-title {
  margin: 0;
  font-size: var(--ecco-fs-xl);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-tight);
  line-height: var(--ecco-lh-tight);
  color: var(--ecco-text);
}
.ecco-title--sm {
  font-size: var(--ecco-fs-lg);
}
.ecco-subtitle {
  margin: 3px 0 0;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-text {
  margin: 0;
  font-size: var(--ecco-fs-base);
  line-height: var(--ecco-lh-loose);
  color: var(--ecco-text);
}
.ecco-caption {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  line-height: 1.35;
  color: var(--ecco-text-2);
}
.ecco-muted {
  color: var(--ecco-text-2);
}
.ecco-ink {
  color: var(--ecco-a-ink);
}
.ecco-num {
  font-variant-numeric: tabular-nums;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1;
}
.ecco-num--md {
  font-size: var(--ecco-fs-md);
}
.ecco-num--lg {
  font-size: var(--ecco-fs-2xl);
  letter-spacing: var(--ecco-ls-tight);
}
.ecco-num--display {
  font-size: var(--ecco-fs-display);
  letter-spacing: -0.03em;
}
.ecco-unit {
  margin-left: 0.2em;
  font-size: 0.48em;
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0;
  color: var(--ecco-text-2);
}
.ecco-stack {
  display: flex;
  flex-direction: column;
  gap: var(--ecco-gap, var(--ecco-s-3));
  min-width: 0;
}
.ecco-row {
  display: flex;
  align-items: center;
  gap: var(--ecco-gap, var(--ecco-s-3));
  min-width: 0;
}
.ecco-row--wrap {
  flex-wrap: wrap;
}
.ecco-row--between {
  justify-content: space-between;
}
.ecco-grow {
  flex: 1 1 0;
  min-width: 0;
}
.ecco-grid {
  display: grid;
  gap: var(--ecco-gap, var(--ecco-s-3));
  grid-template-columns: repeat(auto-fit, minmax(var(--ecco-min, 220px), 1fr));
}
.ecco-icon {
  flex: none;
  width: var(--ecco-icon);
  height: var(--ecco-icon);
  fill: none;
  stroke: currentColor;
  stroke-width: var(--ecco-stroke);
  stroke-linecap: round;
  stroke-linejoin: round;
}
.ecco-icon--sm {
  width: var(--ecco-icon-sm);
  height: var(--ecco-icon-sm);
}
.ecco-icon--lg {
  width: var(--ecco-icon-lg);
  height: var(--ecco-icon-lg);
}
.ecco-icon-badge {
  flex: none;
  display: grid;
  place-items: center;
  width: var(--ecco-badge);
  height: var(--ecco-badge);
  border-radius: 50%;
  color: var(--ecco-a-ink);
  background: var(--ecco-panel-2);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-icon-badge--lg {
  width: 48px;
  height: 48px;
}
.ecco-icon-badge--tint {
  background: var(--ecco-a-soft);
  box-shadow: inset 0 0 0 1px var(--ecco-a-line);
}
.ecco-icon-badge--glow {
  background: var(--ecco-a-soft);
  box-shadow: inset 0 0 0 1px var(--ecco-a-line), 0 0 16px -2px var(--ecco-a-glow);
}
.ecco-panel {
  position: relative;
  padding: var(--ecco-s-3);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-panel);
  box-shadow: var(--ecco-edge);
}
.ecco-panel--sub {
  border-radius: var(--ecco-r-sub);
}
.ecco-panel--raised {
  background: var(--ecco-panel-2);
  box-shadow: var(--ecco-edge), var(--ecco-shadow-raised);
}
.ecco-panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: 28px;
  padding: 0 var(--ecco-s-1) var(--ecco-s-2);
}
.ecco-glass {
  background: var(--ecco-glass);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-tile);
  -webkit-backdrop-filter: blur(var(--ecco-glass-blur));
  backdrop-filter: blur(var(--ecco-glass-blur));
}
.ecco-tiles {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
@container (min-width: 620px) {
  .ecco-tiles {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@container (min-width: 1000px) {
  .ecco-tiles {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.ecco-tile {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  min-height: 72px;
  padding: 10px 12px;
  text-align: left;
  color: inherit;
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-tile);
}
.ecco-tile__body {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.ecco-tile__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.25;
  color: var(--ecco-text-2);
}
.ecco-tile__value {
  font-size: 17px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text);
  overflow-wrap: anywhere;
}
.ecco-tile__value .ecco-unit {
  font-size: 0.72em;
}
.ecco-tile__sub {
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
}
.ecco-tile__chev {
  flex: none;
  width: 14px;
  height: 14px;
  fill: none;
  stroke: var(--ecco-text-3);
  stroke-width: 2.2;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.ecco-tile--bar {
  padding-left: 16px;
}
.ecco-tile--bar::before {
  content: "";
  position: absolute;
  left: 6px;
  top: 10px;
  bottom: 10px;
  width: 2px;
  border-radius: 2px;
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-tile--compact {
  min-height: 56px;
  padding: 8px 10px;
}
.ecco-tile--action {
  cursor: pointer;
  min-height: max(72px, var(--ecco-tap));
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease, transform var(--ecco-dur-fast) ease;
}
.ecco-tile--action:hover {
  background: var(--ecco-panel-2);
  border-color: var(--ecco-border-strong);
}
.ecco-tile--action:active {
  transform: translateY(1px);
}
.ecco-tile--tone {
  background: var(--ecco-a-soft);
  border-color: var(--ecco-a-line);
}
.ecco-hero {
  position: relative;
  isolation: isolate;
  display: grid;
  gap: var(--ecco-s-4);
  padding: clamp(14px, 4cqi, 24px);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-a-line);
  background:
    radial-gradient(120% 100% at 12% 0%, color-mix(in srgb, var(--ecco-a) var(--ecco-tint), transparent) 0%, transparent 62%),
    linear-gradient(160deg, var(--ecco-panel-2), var(--ecco-panel));
  box-shadow: var(--ecco-edge), 0 0 36px -14px var(--ecco-a-glow);
}
.ecco-hero[data-active]::after {
  content: "";
  position: absolute;
  inset: -1px;
  z-index: -1;
  border-radius: inherit;
  border: 1.5px solid var(--ecco-a);
  opacity: 0.42;
  filter: drop-shadow(0 0 6px var(--ecco-a-glow));
  pointer-events: none;
  animation: ecco-breathe var(--ecco-breathe) ease-in-out infinite;
  animation-delay: var(--ecco-phase, 0s);
}
.ecco-hero__head {
  display: flex;
  align-items: center;
  gap: var(--ecco-s-3);
  flex-wrap: wrap;
}
.ecco-hero__titles {
  flex: 1 1 180px;
  min-width: 0;
}
.ecco-hero__body {
  display: grid;
  gap: var(--ecco-s-4);
  align-items: center;
}
@container (min-width: 520px) {
  .ecco-hero__body {
    grid-template-columns: minmax(0, auto) minmax(0, 1fr);
    gap: var(--ecco-s-6);
  }
}
.ecco-hero__figure {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}
.ecco-hero__figure .ecco-num--display {
  text-shadow: 0 0 28px var(--ecco-a-glow);
}
.ecco-why {
  display: flex;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-3) var(--ecco-s-4);
  border-radius: var(--ecco-r-tile);
  border-left: 3px solid var(--ecco-a);
  background: var(--ecco-a-soft);
}
.ecco-why__icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-a-ink);
}
.ecco-why__text {
  margin: 0;
  font-size: var(--ecco-fs-base);
  line-height: var(--ecco-lh-loose);
}
.ecco-ring {
  position: relative;
  flex: none;
  width: var(--ecco-ring-size, 72px);
  height: var(--ecco-ring-size, 72px);
}
.ecco-ring--sm { --ecco-ring-size: 44px; }
.ecco-ring--lg { --ecco-ring-size: 120px; }
.ecco-ring--xl { --ecco-ring-size: 168px; }
.ecco-ring > svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
  transform: rotate(-90deg);
}
.ecco-ring__track {
  fill: none;
  stroke: var(--ecco-track);
  stroke-width: var(--ecco-ring-w, 5);
}
.ecco-ring__fill {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5);
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-p, 0) 100;
  filter: drop-shadow(0 0 4px var(--ecco-a-glow));
  transition: stroke-dasharray var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-ring__pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5);
  stroke-linecap: butt;
  stroke-dasharray: 0 var(--ecco-p, 0) max(0, calc(var(--ecco-pred, 0) - var(--ecco-p, 0))) 100;
  opacity: 0.38;
}
.ecco-ring__label {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  gap: 1px;
  text-align: center;
}
.ecco-ring__value {
  font-size: calc(var(--ecco-ring-size, 72px) * 0.25);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1;
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text);
}
.ecco-ring__cap {
  font-size: max(11px, calc(var(--ecco-ring-size, 72px) * 0.09));
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-ring--sm .ecco-ring__cap {
  display: none;
}
.ecco-ring--sm .ecco-ring__value {
  font-size: 12px;
}
.ecco-progress {
  position: relative;
  padding: 24px 0 28px;
}
.ecco-progress--bare {
  padding: 0;
}
.ecco-progress__bar {
  position: relative;
  height: var(--ecco-bar-h, 12px);
  overflow: hidden;
  border-radius: var(--ecco-r-bar);
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-progress--sm {
  --ecco-bar-h: 8px;
}
.ecco-progress--lg {
  --ecco-bar-h: 16px;
}
.ecco-progress__fill {
  position: absolute;
  inset: 0 auto 0 0;
  width: calc(var(--ecco-v, 0) * 1%);
  border-radius: inherit;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 70%, transparent), var(--ecco-a));
  box-shadow: 0 0 12px var(--ecco-a-glow);
  transition: width var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-progress__fill::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: linear-gradient(100deg, transparent 30%, rgba(255, 255, 255, 0.35) 50%, transparent 70%);
  background-size: 220% 100%;
  opacity: 0;
}
.ecco-progress[data-active] .ecco-progress__fill::after {
  opacity: 1;
  animation: ecco-sheen 3.2s linear infinite;
}
.ecco-progress__pred {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--ecco-v, 0) * 1%);
  width: calc((var(--ecco-pred, 0) - var(--ecco-v, 0)) * 1%);
  background: repeating-linear-gradient(135deg, var(--ecco-a-line) 0 4px, transparent 4px 8px);
}
.ecco-marker {
  position: absolute;
  left: calc(var(--ecco-at, 0) * 1%);
  width: 0;
}
.ecco-marker__label {
  position: absolute;
  left: 0;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-marker--start .ecco-marker__label { transform: translateX(-8px); }
.ecco-marker--end .ecco-marker__label { transform: translateX(calc(-100% + 8px)); }
.ecco-marker--target {
  top: 20px;
  height: calc(var(--ecco-bar-h, 12px) + 8px);
}
.ecco-marker--target::before {
  content: "";
  position: absolute;
  left: -1px;
  top: 0;
  bottom: 0;
  width: 3px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 8px var(--ecco-a-glow);
}
.ecco-marker--target .ecco-marker__label {
  bottom: calc(100% + 4px);
  color: var(--ecco-text);
}
.ecco-marker--pred {
  top: calc(24px + var(--ecco-bar-h, 12px) / 2);
}
.ecco-marker--pred::before {
  content: "";
  position: absolute;
  left: -7px;
  top: -7px;
  width: 14px;
  height: 14px;
  transform: rotate(45deg);
  border-radius: 3px;
  background: var(--ecco-bg-top);
  border: 2px solid var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a-glow);
}
.ecco-marker--pred .ecco-marker__label {
  top: calc(var(--ecco-bar-h, 12px) / 2 + 12px);
  color: var(--ecco-a-ink);
}
.ecco-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 30px;
  padding: 4px 14px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  line-height: 1.2;
  white-space: nowrap;
}
.ecco-pill__dot {
  position: relative;
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a);
}
.ecco-pill--live .ecco-pill__dot::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-pill--sm {
  min-height: 24px;
  padding: 2px 10px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.ecco-pill--solid {
  background: var(--ecco-a);
  border-color: transparent;
  color: var(--ecco-on-solid);
}
.ecco-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.ecco-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 28px;
  padding: 3px 12px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.25;
}
.ecco-chip--tone {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
}
.ecco-chip--btn {
  min-height: var(--ecco-tap);
  min-width: var(--ecco-tap);
  padding: 0 16px;
  cursor: pointer;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-chip--btn[aria-pressed="true"],
.ecco-chip--btn[aria-checked="true"] {
  border-color: var(--ecco-a);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
  box-shadow: 0 0 14px -4px var(--ecco-a-glow);
}
.ecco-tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--ecco-a-soft);
  border: 1px solid var(--ecco-a-line);
  color: var(--ecco-a-ink);
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.06em;
  line-height: 1.4;
  text-transform: uppercase;
  vertical-align: middle;
}
.ecco-value {
  display: inline-flex;
  align-items: baseline;
  gap: 0.15em;
  font-variant-numeric: tabular-nums;
}
.ecco-value[data-state="estimate"] .ecco-value__n {
  border-bottom: 2px dotted var(--ecco-text-2);
}
.ecco-value[data-state="estimate"] .ecco-value__n::before {
  content: "~";
  margin-right: 0.05em;
  color: var(--ecco-text-2);
}
.ecco-value[data-state="stale"] {
  opacity: 0.72;
  color: var(--ecco-state-stale);
}
.ecco-value[data-state="unknown"],
.ecco-value[data-state="unavailable"] {
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0;
}
.ecco-value[data-state="unknown"] {
  color: var(--ecco-state-unknown);
}
.ecco-value[data-state="unavailable"] {
  color: var(--ecco-state-unavailable);
}
.ecco-value[data-state="simulated"] {
  color: var(--ecco-state-simulated);
}
.ecco-value[data-state="simulated"] .ecco-value__n {
  border-bottom: 2px dashed var(--ecco-state-simulated);
}
.ecco-tag[data-state="estimate"] { --ecco-a-ink: var(--ecco-text-2); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); }
.ecco-tag[data-state="stale"] { --ecco-a-ink: var(--ecco-state-stale); --ecco-a-soft: var(--ecco-warn-soft); --ecco-a-line: var(--ecco-warn-line); }
.ecco-tag[data-state="unknown"] { --ecco-a-ink: var(--ecco-state-unknown); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); }
.ecco-tag[data-state="unavailable"] { --ecco-a-ink: var(--ecco-state-unavailable); --ecco-a-soft: var(--ecco-alert-soft); --ecco-a-line: var(--ecco-alert-line); }
.ecco-tag[data-state="simulated"] { --ecco-a-ink: var(--ecco-state-simulated); --ecco-a-soft: var(--ecco-gentle-soft); --ecco-a-line: var(--ecco-gentle-line); border-style: dashed; }
.ecco-timeline {
  display: grid;
  gap: 6px;
}
.ecco-timeline__axis {
  position: relative;
  height: 16px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text-2);
  font-variant-numeric: tabular-nums;
}
.ecco-timeline__tick {
  position: absolute;
  left: calc(var(--ecco-at, 0) * 1%);
  transform: translateX(-50%);
}
.ecco-timeline__tick--first { transform: none; }
.ecco-timeline__tick--last { transform: translateX(-100%); }
.ecco-timeline__lanes {
  position: relative;
  display: grid;
  gap: 10px;
}
.ecco-timeline__lane {
  display: grid;
  gap: 4px;
}
.ecco-timeline__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text-2);
}
.ecco-timeline__track {
  position: relative;
  height: 28px;
  border-radius: 9px;
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-hairline);
  background-image: linear-gradient(90deg, var(--ecco-hairline) 1px, transparent 1px);
  background-size: 25% 100%;
}
.ecco-timeline__seg {
  position: absolute;
  top: 3px;
  bottom: 3px;
  left: calc(var(--ecco-from, 0) * 1%);
  width: calc((var(--ecco-to, 0) - var(--ecco-from, 0)) * 1%);
  min-width: 6px;
  border-radius: 7px;
  border: 1px solid var(--ecco-a);
  background: linear-gradient(180deg, color-mix(in srgb, var(--ecco-a) 55%, transparent), color-mix(in srgb, var(--ecco-a) 30%, transparent));
  box-shadow: 0 0 12px -2px var(--ecco-a-glow);
}
.ecco-timeline__seg--planned {
  border-style: dashed;
  background: repeating-linear-gradient(135deg, var(--ecco-a-soft) 0 5px, transparent 5px 10px);
  box-shadow: none;
}
.ecco-timeline--now .ecco-timeline__track::after {
  content: "";
  position: absolute;
  top: -3px;
  bottom: -3px;
  left: calc(var(--ecco-now, 0) * 1%);
  width: 2px;
  margin-left: -1px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 10px var(--ecco-accent-glow);
  pointer-events: none;
}
.ecco-timeline--now .ecco-timeline__axis::after {
  content: "now";
  position: absolute;
  top: -1px;
  left: calc(var(--ecco-now, 0) * 1%);
  transform: translateX(-50%);
  padding: 1px 7px;
  border-radius: var(--ecco-r-chip);
  background: var(--ecco-text);
  color: var(--ecco-bg-mid);
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.06em;
  line-height: 1.3;
  text-transform: uppercase;
}
.ecco-steps {
  display: grid;
  margin: 0;
  padding: 0;
  list-style: none;
}
.ecco-step {
  position: relative;
  display: grid;
  grid-template-columns: 48px 14px minmax(0, 1fr) auto;
  column-gap: 10px;
  align-items: start;
  padding: 9px 0;
}
.ecco-step:not(:last-child)::before {
  content: "";
  position: absolute;
  left: calc(48px + 10px + 7px);
  top: 26px;
  bottom: -9px;
  width: 2px;
  margin-left: -1px;
  background: var(--ecco-border-strong);
}
.ecco-step__time {
  padding-top: 1px;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text-2);
}
.ecco-step__dot {
  position: relative;
  width: 14px;
  height: 14px;
  margin-top: 3px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a-glow);
}
.ecco-step--planned .ecco-step__dot {
  background: var(--ecco-bg-top);
  border: 2px dashed var(--ecco-a);
  box-shadow: none;
}
.ecco-step--now .ecco-step__dot::after {
  content: "";
  position: absolute;
  inset: -5px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-step__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-strong);
  line-height: 1.3;
}
.ecco-step__detail {
  margin-top: 2px;
  font-size: var(--ecco-fs-caption);
  line-height: 1.35;
  color: var(--ecco-text-2);
}
.ecco-step__est .ecco-unit,
.ecco-kv__v .ecco-unit,
.ecco-chip .ecco-unit {
  font-size: 0.85em;
}
.ecco-step__est {
  white-space: nowrap;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
  color: var(--ecco-a-ink);
}
.ecco-conf {
  display: inline-flex;
  align-items: flex-end;
  gap: 8px;
  min-height: 24px;
}
.ecco-conf__bars {
  display: inline-flex;
  align-items: flex-end;
  gap: 3px;
  height: 20px;
}
.ecco-conf__bars i {
  display: block;
  width: 5px;
  border-radius: 2px;
  background: var(--ecco-track);
}
.ecco-conf__bars i:nth-child(1) { height: 7px; }
.ecco-conf__bars i:nth-child(2) { height: 10px; }
.ecco-conf__bars i:nth-child(3) { height: 13px; }
.ecco-conf__bars i:nth-child(4) { height: 16px; }
.ecco-conf__bars i:nth-child(5) { height: 20px; }
.ecco-conf[data-n="1"] i:nth-child(-n + 1),
.ecco-conf[data-n="2"] i:nth-child(-n + 2),
.ecco-conf[data-n="3"] i:nth-child(-n + 3),
.ecco-conf[data-n="4"] i:nth-child(-n + 4),
.ecco-conf[data-n="5"] i:nth-child(-n + 5) {
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-conf[data-n="0"] i {
  background: transparent;
  border: 1px dashed var(--ecco-text-3);
}
.ecco-conf__label {
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  color: var(--ecco-text);
}
.ecco-conf[data-n="0"] .ecco-conf__label {
  color: var(--ecco-state-unknown);
}
.ecco-banner {
  position: relative;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  min-height: var(--ecco-tap);
  padding: 10px 14px;
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-text);
}
.ecco-banner__icon {
  position: relative;
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  color: var(--ecco-a-ink);
}
.ecco-banner__body {
  min-width: 0;
}
.ecco-banner__eyebrow {
  margin-bottom: 2px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
}
.ecco-banner__title {
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  line-height: 1.25;
  overflow-wrap: anywhere;
}
.ecco-banner__text {
  margin-top: 2px;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-banner__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--ecco-s-2);
  justify-content: flex-end;
}
@container (max-width: 520px) {
  .ecco-banner {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .ecco-banner__actions {
    grid-column: 1 / -1;
    justify-content: stretch;
  }
  .ecco-banner__actions > * {
    flex: 1 1 auto;
  }
}
.ecco-banner--calm {
  min-height: 40px;
  padding: 6px 12px;
  background: var(--ecco-tile);
  border-color: var(--ecco-border);
}
.ecco-banner--calm .ecco-banner__icon {
  width: 22px;
  height: 22px;
}
.ecco-banner--calm .ecco-banner__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-strong);
}
.ecco-banner--note {
  border-left-width: 4px;
  border-left-color: var(--ecco-a);
}
.ecco-banner--loud {
  padding: 14px 16px;
  border-width: 2px;
  border-color: var(--ecco-a);
  border-left-width: 8px;
  background:
    linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 24%, transparent), var(--ecco-a-soft) 70%),
    var(--ecco-panel);
  box-shadow: 0 0 0 1px var(--ecco-a-soft), 0 0 30px -6px var(--ecco-a-glow);
}
.ecco-banner--loud .ecco-banner__icon {
  width: 36px;
  height: 36px;
  background: var(--ecco-a);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 18px var(--ecco-a-glow);
}
.ecco-banner--loud .ecco-banner__icon::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 1.4s ease-out infinite;
  pointer-events: none;
}
.ecco-banner--loud .ecco-banner__title {
  font-size: var(--ecco-fs-lg);
}
.ecco-banner--loud .ecco-banner__text {
  font-size: var(--ecco-fs-base);
  color: var(--ecco-text);
}
.ecco-banner--sticky {
  position: sticky;
  top: 0;
  z-index: 5;
}
.ecco-emergency {
  display: grid;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-3) var(--ecco-s-4);
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-alert-line);
  background: var(--ecco-alert-soft);
}
@container (min-width: 520px) {
  .ecco-emergency {
    grid-template-columns: minmax(0, 1fr) minmax(220px, 280px);
    align-items: center;
  }
}
.ecco-emergency__why {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-btn {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-width: var(--ecco-tap);
  min-height: var(--ecco-tap);
  padding: 0 var(--ecco-s-5);
  border-radius: var(--ecco-r-tile);
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-panel-2);
  color: var(--ecco-text);
  font-size: 15px;
  font-weight: var(--ecco-fw-strong);
  line-height: 1.2;
  text-align: center;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease, box-shadow var(--ecco-dur) ease, transform var(--ecco-dur-fast) ease;
}
.ecco-btn:hover {
  border-color: var(--ecco-a-line);
  background: color-mix(in srgb, var(--ecco-a) 10%, var(--ecco-panel-2));
}
.ecco-btn:active {
  transform: translateY(1px);
}
.ecco-btn[disabled],
.ecco-btn[aria-disabled="true"] {
  opacity: 0.5;
  cursor: not-allowed;
  box-shadow: none;
  transform: none;
}
.ecco-btn--primary {
  border-color: transparent;
  background: var(--ecco-gradient-accent);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 20px -4px var(--ecco-accent-glow);
}
.ecco-btn--primary:hover {
  border-color: transparent;
  background: var(--ecco-gradient-accent);
  filter: brightness(1.08);
}
.ecco-btn--primary[disabled],
.ecco-btn--primary[aria-disabled="true"],
.ecco-btn--feature[disabled],
.ecco-btn--feature[aria-disabled="true"] {
  border: 1px dashed var(--ecco-border-strong);
  background: var(--ecco-tile);
  color: var(--ecco-text-2);
  opacity: 1;
  filter: none;
  box-shadow: none;
}
.ecco-btn--tonal {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
}
.ecco-btn--ghost {
  border-color: transparent;
  background: transparent;
  color: var(--ecco-a-ink);
}
.ecco-btn--danger {
  border-color: var(--ecco-alert-line);
  background: var(--ecco-alert-soft);
  color: var(--ecco-alert-ink);
}
.ecco-btn--lg {
  min-height: var(--ecco-tap-lg);
}
.ecco-btn--block {
  display: flex;
  width: 100%;
}
.ecco-btn--emergency {
  min-height: var(--ecco-tap-lg);
  width: 100%;
  border-color: var(--ecco-alert-solid);
  background: var(--ecco-alert-solid);
  color: var(--ecco-on-solid);
  font-size: 16px;
  font-weight: var(--ecco-fw-brand);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  box-shadow: 0 0 22px var(--ecco-alert-glow);
}
.ecco-btn--emergency:hover {
  border-color: var(--ecco-alert-solid);
  background: var(--ecco-alert-solid);
  filter: brightness(1.08);
}
.ecco-btn[aria-busy="true"] {
  cursor: progress;
  opacity: 0.8;
}
.ecco-seg {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  gap: 4px;
  padding: 4px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-seg__opt {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: var(--ecco-tap);
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ecco-text-2);
  font-size: 14px;
  font-weight: var(--ecco-fw-strong);
  cursor: pointer;
  transition: background var(--ecco-dur) ease, color var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-seg__opt:hover {
  color: var(--ecco-text);
}
.ecco-seg__opt[aria-checked="true"],
.ecco-seg__opt[aria-pressed="true"] {
  border-color: var(--ecco-a-line);
  background: var(--ecco-panel-2);
  color: var(--ecco-text);
  box-shadow: var(--ecco-edge), 0 0 14px -4px var(--ecco-a-glow);
}
.ecco-switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: var(--ecco-tap);
}
.ecco-switch {
  appearance: none;
  -webkit-appearance: none;
  position: relative;
  flex: none;
  width: 52px;
  height: 32px;
  padding: 0;
  border-radius: 16px;
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-track);
  cursor: pointer;
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-switch::before {
  content: "";
  position: absolute;
  inset: -6px -4px;
}
.ecco-switch::after {
  content: "";
  position: absolute;
  top: 3px;
  left: 3px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
  transition: transform var(--ecco-dur) var(--ecco-ease), background var(--ecco-dur) ease;
}
.ecco-switch[aria-checked="true"] {
  border-color: var(--ecco-a);
  background: color-mix(in srgb, var(--ecco-a) 55%, var(--ecco-track));
  box-shadow: 0 0 14px -3px var(--ecco-a-glow);
}
.ecco-switch[aria-checked="true"]::after {
  transform: translateX(20px);
}
.ecco-slider {
  --ecco-fill: 50%;
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: var(--ecco-tap);
  margin: 0;
  padding: 0;
  background: transparent;
  cursor: pointer;
}
.ecco-slider::-webkit-slider-runnable-track {
  height: 8px;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--ecco-a) var(--ecco-fill), var(--ecco-track) var(--ecco-fill));
}
.ecco-slider::-moz-range-track {
  height: 8px;
  border-radius: 4px;
  background: var(--ecco-track);
}
.ecco-slider::-moz-range-progress {
  height: 8px;
  border-radius: 4px;
  background: var(--ecco-a);
}
.ecco-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 28px;
  height: 28px;
  margin-top: -10px;
  border-radius: 50%;
  border: 3px solid var(--ecco-a);
  background: var(--ecco-bg-top);
  box-shadow: 0 0 14px var(--ecco-a-glow);
}
.ecco-slider::-moz-range-thumb {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 3px solid var(--ecco-a);
  background: var(--ecco-bg-top);
  box-shadow: 0 0 14px var(--ecco-a-glow);
}
.ecco-details {
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-panel);
}
.ecco-details > summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: var(--ecco-tap);
  padding: 10px 14px;
  list-style: none;
  cursor: pointer;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text);
}
.ecco-details > summary::-webkit-details-marker {
  display: none;
}
.ecco-details > summary .ecco-icon {
  transform: rotate(90deg);
  transition: transform var(--ecco-dur) ease;
}
.ecco-details[open] > summary .ecco-icon {
  transform: rotate(-90deg);
}
.ecco-details__body {
  padding: 0 14px 14px;
}
.ecco-kv {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  padding: 7px 0;
  border-bottom: 1px solid var(--ecco-hairline);
  font-size: var(--ecco-fs-sm);
}
.ecco-kv:last-child {
  border-bottom: 0;
}
.ecco-kv__k {
  min-width: 0;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-kv__v {
  flex: none;
  max-width: 60%;
  font-weight: var(--ecco-fw-strong);
  font-variant-numeric: tabular-nums;
  text-align: right;
  overflow-wrap: anywhere;
}
.ecco-flowline {
  position: relative;
  height: var(--ecco-flow-h, 26px);
}
.ecco-flow {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.ecco-flow__base {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 3;
  stroke-linecap: round;
  opacity: 0.29;
}
.ecco-flow__packets {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 3;
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-dash-on, 7) calc(15 - var(--ecco-dash-on, 7));
  opacity: 0.92;
  filter: drop-shadow(0 0 3px var(--ecco-a-glow));
  animation: ecco-dash var(--ecco-flow-dur, 1.4s) linear infinite;
}
.ecco-flowline[data-dir="rev"] .ecco-flow__packets {
  animation-direction: reverse;
}
.ecco-flowline--idle .ecco-flow__base {
  opacity: 0.12;
}
.ecco-flowline--idle .ecco-flow__packets {
  animation-play-state: paused;
  opacity: 0;
}
.ecco-flowline__arrow {
  position: absolute;
  top: 50%;
  right: -2px;
  width: 14px;
  height: 14px;
  margin-top: -7px;
  fill: var(--ecco-a);
  opacity: 0;
}
.ecco-flowline[data-dir="rev"] .ecco-flowline__arrow {
  right: auto;
  left: -2px;
  transform: scaleX(-1);
}
.ecco-node {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px 8px 8px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-glass);
  border: 1.4px solid var(--ecco-a);
  box-shadow: 0 0 12px -2px var(--ecco-a-glow);
  color: var(--ecco-text);
}
.ecco-node--idle {
  border-color: var(--ecco-a-line);
  box-shadow: none;
}
.ecco-split {
  display: flex;
  gap: 3px;
  height: 14px;
}
.ecco-split > span {
  flex: var(--ecco-share, 1) 1 0;
  min-width: 4px;
  border-radius: 4px;
  background: var(--ecco-a);
  box-shadow: 0 0 10px -2px var(--ecco-a-glow);
}
.ecco-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-text-2);
}
.ecco-legend li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.ecco-legend i {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  background: var(--ecco-a);
}
.ecco-skeleton {
  display: block;
  min-height: 1em;
  border-radius: 8px;
  background: linear-gradient(100deg, var(--ecco-tile) 30%, var(--ecco-panel-2) 50%, var(--ecco-tile) 70%);
  background-size: 220% 100%;
  animation: ecco-sheen 1.8s linear infinite;
}
:host([data-ecco-mode="geek"]) .ecco-tile,
[data-ecco-mode="geek"] .ecco-tile {
  min-height: 56px;
  padding: 8px 10px;
}
:host([data-ecco-mode="geek"]) .ecco-tile__value,
[data-ecco-mode="geek"] .ecco-tile__value {
  font-size: 15px;
}
:host([data-ecco-mode="geek"]) .ecco-kv,
[data-ecco-mode="geek"] .ecco-kv {
  padding: 4px 0;
  font-size: var(--ecco-fs-caption);
}
:host([data-ecco-mode="geek"]) .ecco-kv__k,
[data-ecco-mode="geek"] .ecco-kv__k {
  font-family: var(--ecco-font-mono);
}
:host([data-ecco-mode="geek"]) .ecco-hero,
[data-ecco-mode="geek"] .ecco-hero {
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-4);
}
@keyframes ecco-breathe {
  0%, 100% { opacity: 0.42; }
  50% { opacity: 1; }
}
@keyframes ecco-orb {
  0% { transform: scale(0.85); opacity: 0.7; }
  100% { transform: scale(1.8); opacity: 0; }
}
@keyframes ecco-dash {
  to { stroke-dashoffset: -30; }
}
@keyframes ecco-sheen {
  from { background-position: 120% 0; }
  to { background-position: -120% 0; }
}
@property --ecco-n {
  syntax: "<integer>";
  inherits: false;
  initial-value: 0;
}
.ecco-count {
  --ecco-n: 0;
  transition: --ecco-n var(--ecco-dur-slow) var(--ecco-ease);
  counter-reset: ecco-n var(--ecco-n);
}
.ecco-count::after {
  content: counter(ecco-n);
}
@media (prefers-reduced-motion: reduce) {
  .ecco-hero[data-active]::after,
  .ecco-pill--live .ecco-pill__dot::after,
  .ecco-step--now .ecco-step__dot::after,
  .ecco-banner--loud .ecco-banner__icon::after,
  .ecco-progress[data-active] .ecco-progress__fill::after,
  .ecco-skeleton,
  .ecco-flow__packets {
    animation: none;
  }
  .ecco-hero[data-active]::after { opacity: 0.8; }
  .ecco-pill--live .ecco-pill__dot::after,
  .ecco-step--now .ecco-step__dot::after,
  .ecco-banner--loud .ecco-banner__icon::after,
  .ecco-progress[data-active] .ecco-progress__fill::after { opacity: 0; }
  .ecco-flow__packets { stroke-dasharray: none; opacity: 0.55; }
  .ecco-flowline__arrow { opacity: 0.95; }
  .ecco-flowline--idle .ecco-flowline__arrow { opacity: 0.12; }
  .ecco-ring__fill,
  .ecco-progress__fill,
  .ecco-switch::after,
  .ecco-count {
    transition: none;
  }
}
:host([data-ecco-motion="off"]) .ecco-hero[data-active]::after,
:host([data-ecco-motion="off"]) .ecco-pill--live .ecco-pill__dot::after,
:host([data-ecco-motion="off"]) .ecco-step--now .ecco-step__dot::after,
:host([data-ecco-motion="off"]) .ecco-banner--loud .ecco-banner__icon::after,
:host([data-ecco-motion="off"]) .ecco-progress[data-active] .ecco-progress__fill::after,
:host([data-ecco-motion="off"]) .ecco-skeleton,
:host([data-ecco-motion="off"]) .ecco-flow__packets,
[data-ecco-motion="off"] .ecco-hero[data-active]::after,
[data-ecco-motion="off"] .ecco-pill--live .ecco-pill__dot::after,
[data-ecco-motion="off"] .ecco-step--now .ecco-step__dot::after,
[data-ecco-motion="off"] .ecco-banner--loud .ecco-banner__icon::after,
[data-ecco-motion="off"] .ecco-progress[data-active] .ecco-progress__fill::after,
[data-ecco-motion="off"] .ecco-skeleton,
[data-ecco-motion="off"] .ecco-flow__packets {
  animation: none;
}
:host([data-ecco-motion="off"]) .ecco-hero[data-active]::after,
[data-ecco-motion="off"] .ecco-hero[data-active]::after { opacity: 0.8; }
:host([data-ecco-motion="off"]) .ecco-pill--live .ecco-pill__dot::after,
:host([data-ecco-motion="off"]) .ecco-step--now .ecco-step__dot::after,
:host([data-ecco-motion="off"]) .ecco-banner--loud .ecco-banner__icon::after,
:host([data-ecco-motion="off"]) .ecco-progress[data-active] .ecco-progress__fill::after,
[data-ecco-motion="off"] .ecco-pill--live .ecco-pill__dot::after,
[data-ecco-motion="off"] .ecco-step--now .ecco-step__dot::after,
[data-ecco-motion="off"] .ecco-banner--loud .ecco-banner__icon::after,
[data-ecco-motion="off"] .ecco-progress[data-active] .ecco-progress__fill::after { opacity: 0; }
:host([data-ecco-motion="off"]) .ecco-flow__packets,
[data-ecco-motion="off"] .ecco-flow__packets { stroke-dasharray: none; opacity: 0.55; }
:host([data-ecco-motion="off"]) .ecco-flowline__arrow,
[data-ecco-motion="off"] .ecco-flowline__arrow { opacity: 0.95; }
:host([data-ecco-motion="off"]) .ecco-flowline--idle .ecco-flowline__arrow,
[data-ecco-motion="off"] .ecco-flowline--idle .ecco-flowline__arrow { opacity: 0.12; }
:host([data-ecco-motion="off"]) .ecco-ring__fill,
:host([data-ecco-motion="off"]) .ecco-progress__fill,
:host([data-ecco-motion="off"]) .ecco-switch::after,
:host([data-ecco-motion="off"]) .ecco-count,
[data-ecco-motion="off"] .ecco-ring__fill,
[data-ecco-motion="off"] .ecco-progress__fill,
[data-ecco-motion="off"] .ecco-switch::after,
[data-ecco-motion="off"] .ecco-count {
  transition: none;
}
.ecco-dock,
.ecco-scene-chrome {
  --ecco-text-2: var(--ecco-dock-text-2);
}
.ecco-dock {
  position: relative;
  container-type: inline-size;
  box-sizing: border-box;
  min-width: 0;
  padding: var(--ecco-s-4);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-dock-border);
  background: linear-gradient(165deg, var(--ecco-dock-fill-1), var(--ecco-dock-fill-2));
  -webkit-backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  box-shadow: var(--ecco-edge), 0 20px 44px -18px rgba(0, 0, 0, 0.65);
  color: var(--ecco-text);
}
.ecco-dock::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
  background: radial-gradient(110% 80% at 0% 0%, color-mix(in srgb, var(--ecco-a) var(--ecco-dock-tint), transparent) 0%, transparent 62%);
}
.ecco-dock::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
  background: linear-gradient(0deg, color-mix(in srgb, rgb(var(--ecco-scene-lamp)) var(--ecco-dock-leak), transparent) 0%, transparent 34%);
}
.ecco-dock > * {
  position: relative;
  z-index: 1;
}
.ecco-dock--live {
  border-color: var(--ecco-a-line);
  box-shadow: var(--ecco-edge), 0 20px 44px -18px rgba(0, 0, 0, 0.65), 0 0 40px -16px var(--ecco-a-glow);
}
.ecco-dock__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--ecco-s-3);
  margin-bottom: var(--ecco-s-3);
  min-width: 0;
}
.ecco-dock__titles {
  flex: 1 1 auto;
  min-width: 0;
}
.ecco-dock__title {
  margin: 0;
  font-size: 17px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.01em;
  line-height: 1.2;
}
.ecco-lip {
  position: relative;
  z-index: 3;
  margin-top: calc(var(--ecco-lip) * -1);
}
@container (max-width: 639px) {
  .ecco-lip {
    margin-top: calc(var(--ecco-lip-narrow) * -1);
  }
}
.ecco-strip {
  position: relative;
  container-type: inline-size;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) minmax(0, 330px);
  align-items: center;
  gap: 8px 18px;
  padding: 12px 14px;
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-a-line);
  background: linear-gradient(165deg, var(--ecco-panel-2), var(--ecco-panel)), var(--ecco-page);
  box-shadow: var(--ecco-edge), 0 0 40px -18px var(--ecco-a-glow);
  color: var(--ecco-text);
  font-family: var(--ecco-font);
}
.ecco-strip[data-surface="scene"] {
  background: linear-gradient(165deg, var(--ecco-strip-fill-1), var(--ecco-strip-fill-2));
  -webkit-backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
}
.ecco-strip--calm {
  grid-template-columns: auto minmax(0, 1fr);
  min-height: 64px;
  padding: 10px 14px;
}
.ecco-strip--loud {
  border-width: 2px;
  border-color: var(--ecco-a);
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 22%, var(--ecco-bg-mid)), var(--ecco-bg-mid) 70%);
  box-shadow: 0 0 0 1px var(--ecco-a-soft), 0 0 46px -10px var(--ecco-a-glow);
}
.ecco-strip--loud::before {
  content: "";
  position: absolute;
  left: -2px;
  top: -2px;
  bottom: -2px;
  width: 9px;
  border-radius: 20px 0 0 20px;
  background: var(--ecco-a);
  box-shadow: 0 0 22px var(--ecco-a-glow);
}
.ecco-strip__body {
  display: grid;
  gap: 3px;
  min-width: 0;
}
.ecco-strip__level {
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-a-ink);
  line-height: 1.2;
}
.ecco-strip__title {
  margin: 0;
  font-size: var(--ecco-fs-lg);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.015em;
  line-height: 1.2;
  overflow-wrap: anywhere;
}
.ecco-strip__text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-strip--loud .ecco-strip__title {
  font-size: 21px;
}
.ecco-strip--loud .ecco-strip__text {
  font-size: var(--ecco-fs-base);
  color: var(--ecco-text);
}
.ecco-strip__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}
.ecco-orb {
  position: relative;
  flex: none;
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  color: var(--ecco-on-solid);
  background: radial-gradient(circle at 34% 28%, color-mix(in srgb, var(--ecco-a) 55%, #ffffff) 0%, var(--ecco-a) 52%, color-mix(in srgb, var(--ecco-a) 62%, #000000) 100%);
  box-shadow: 0 0 0 4px var(--ecco-a-soft), 0 0 24px var(--ecco-a-glow);
}
.ecco-orb::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-strip--calm .ecco-orb::after {
  animation-duration: 4.2s;
}
.ecco-strip--loud .ecco-orb::after {
  animation-duration: 1.2s;
}
.ecco-strip .ecco-emergency {
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
  padding: 10px;
  border-radius: var(--ecco-r-sub);
  min-width: 0;
}
.ecco-emergency__label {
  margin: 0;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-alert-ink);
}
@container (max-width: 639px) {
  .ecco-strip,
  .ecco-strip--calm {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .ecco-strip .ecco-emergency,
  .ecco-strip__chips {
    grid-column: 1 / -1;
  }
}
.ecco-metric {
  position: relative;
  display: grid;
  gap: 3px;
  align-content: start;
  min-width: 0;
  padding: 10px 12px 10px 14px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-metric::before {
  content: "";
  position: absolute;
  left: 5px;
  top: 11px;
  bottom: 11px;
  width: 2px;
  border-radius: 2px;
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-metric__top {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 2px 8px;
  min-width: 0;
}
.ecco-metric__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.2;
  color: var(--ecco-text-2);
}
.ecco-kind {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.2;
  color: var(--ecco-text-2);
  font-style: italic;
}
.ecco-metric__value {
  font-size: 24px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.ecco-metric__value .ecco-unit {
  font-size: 0.6em;
}
.ecco-metric__sub {
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
}
.ecco-metric--lg .ecco-metric__value {
  font-size: clamp(30px, 7cqi, 44px);
  letter-spacing: -0.03em;
}
.ecco-metric--na .ecco-metric__value {
  font-size: clamp(20px, 6.2cqi, 30px);
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
  color: var(--ecco-state-unknown);
}
.ecco-metrics {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
@container (min-width: 440px) {
  .ecco-metrics--3 {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
.ecco-gauge {
  position: relative;
  flex: none;
  width: var(--ecco-gauge-size, 220px);
  height: var(--ecco-gauge-size, 220px);
}
.ecco-gauge > svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.ecco-gauge__track {
  fill: none;
  stroke: var(--ecco-track);
  stroke-width: 9;
  stroke-linecap: round;
}
.ecco-gauge__fill {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 9;
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-p, 0) 100;
  filter: drop-shadow(0 0 5px var(--ecco-a-glow));
  transition: stroke-dasharray var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-gauge__pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 9;
  stroke-linecap: butt;
  stroke-dasharray: 1.3 1.5;
  opacity: 0.85;
}
.ecco-gauge__tick {
  stroke: var(--ecco-text-3);
  stroke-width: 1.4;
  stroke-linecap: round;
  opacity: 0.7;
}
.ecco-gauge__tick[data-major] {
  stroke-width: 2.2;
  opacity: 1;
}
.ecco-gauge__tick[data-lit] {
  stroke: var(--ecco-a);
  opacity: 1;
}
.ecco-gauge__flag-line {
  stroke: var(--ecco-text);
  stroke-width: 2.6;
  stroke-linecap: round;
}
.ecco-gauge__flag-box {
  fill: var(--ecco-text);
}
.ecco-gauge__flag-text {
  fill: var(--ecco-on-solid);
  font-size: 12px;
  font-weight: var(--ecco-fw-num);
  text-anchor: middle;
  dominant-baseline: central;
}
.ecco-gauge__label {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  gap: 2px;
  text-align: center;
}
.ecco-gauge__value {
  font-size: calc(var(--ecco-gauge-size, 220px) * 0.26);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.03em;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-gauge__cap {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
}
.ecco-ring--target svg .tick {
  stroke: var(--ecco-text);
  stroke-width: 2.6;
  stroke-linecap: round;
}
.ecco-ring--target svg .pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5.5);
  stroke-dasharray: 1.3 1.5;
  opacity: 0.9;
}
.ecco-win {
  position: relative;
  padding: 26px 0 36px;
  --a: 8;
  --b: 92;
  --n: 36;
  --p: 56;
  --d: 92;
}
.ecco-win__track {
  position: relative;
  height: 14px;
  border-radius: 8px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-win__open {
  position: absolute;
  top: -4px;
  bottom: -4px;
  left: calc(var(--a) * 1%);
  width: calc((var(--b) - var(--a)) * 1%);
  border-radius: 11px;
  border: 1.5px dashed var(--ecco-gentle-line);
  pointer-events: none;
}
.ecco-win__done {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--a) * 1%);
  width: calc((var(--n) - var(--a)) * 1%);
  border-radius: 8px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-gentle) 55%, transparent), var(--ecco-gentle));
  box-shadow: 0 0 14px var(--ecco-gentle-glow);
}
.ecco-win__pred {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--n) * 1%);
  width: calc((var(--p) - var(--n)) * 1%);
  border-radius: 0 8px 8px 0;
  background: repeating-linear-gradient(135deg, var(--ecco-gentle-line) 0 4px, transparent 4px 8px);
}
.ecco-win__mk {
  position: absolute;
  top: 0;
  height: 14px;
  width: 0;
  left: calc(var(--at) * 1%);
}
.ecco-win__now::before {
  content: "";
  position: absolute;
  left: -1.5px;
  top: -8px;
  width: 3px;
  height: 30px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 10px var(--ecco-gentle-glow);
}
.ecco-win__est::before {
  content: "";
  position: absolute;
  left: -7px;
  top: 0;
  width: 14px;
  height: 14px;
  transform: rotate(45deg);
  border-radius: 3px;
  background: var(--ecco-bg-top);
  border: 2px solid var(--ecco-gentle);
  box-shadow: 0 0 10px var(--ecco-gentle-glow);
}
.ecco-win__dead::before {
  content: "";
  position: absolute;
  left: -1px;
  top: -10px;
  width: 2px;
  height: 34px;
  background: var(--ecco-text-2);
}
.ecco-win__dead::after {
  content: "";
  position: absolute;
  left: 1px;
  top: -10px;
  width: 12px;
  height: 9px;
  background: var(--ecco-text-2);
  clip-path: polygon(0 0, 100% 50%, 0 100%);
}
.ecco-win__lab {
  position: absolute;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-win__lab--above { bottom: calc(100% + 10px); }
.ecco-win__lab--below { top: calc(100% + 11px); }
.ecco-win__lab--r { transform: translateX(-100%); }
.ecco-win__lab--l { transform: none; }
.ecco-win__now .ecco-win__lab {
  bottom: calc(100% + 12px);
  padding: 3px 7px;
  border-radius: var(--ecco-r-chip);
  background: var(--ecco-border-strong);
  color: var(--ecco-text);
}
.ecco-win__est .ecco-win__lab { color: var(--ecco-gentle-ink); }
.ecco-win__dead .ecco-win__lab { color: var(--ecco-text-2); }
.ecco-win__edge {
  position: absolute;
  top: calc(100% + 11px);
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-win__ticks {
  position: absolute;
  left: 0;
  right: 0;
  top: 20px;
  height: 8px;
  pointer-events: none;
}
.ecco-win__ticks i {
  position: absolute;
  top: 0;
  width: 1px;
  height: 7px;
  background: var(--ecco-text-3);
  opacity: 0.8;
  left: calc(var(--at) * 1%);
}
.ecco-meter {
  display: grid;
  gap: 6px;
}
.ecco-meter__row {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 2px 12px;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-meter__row b {
  color: var(--ecco-text);
  font-size: var(--ecco-fs-lg);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-meter__bar {
  position: relative;
  height: 10px;
  border-radius: 6px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
  overflow: visible;
}
.ecco-meter__fill {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: calc(var(--ecco-v, 0) * 1%);
  max-width: 100%;
  border-radius: 6px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-import) 55%, transparent), var(--ecco-import));
}
.ecco-meter__limit {
  position: absolute;
  right: -1px;
  top: -5px;
  bottom: -5px;
  width: 3px;
  border-radius: 2px;
  background: var(--ecco-alert);
  box-shadow: 0 0 8px var(--ecco-alert-glow);
}
.ecco-protect {
  display: grid;
  gap: 0 28px;
  grid-template-columns: minmax(0, 1fr);
}
.ecco-protect__item {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr);
  gap: 10px;
  align-items: start;
  padding: 8px 0;
  border-bottom: 1px solid var(--ecco-hairline);
}
.ecco-protect__item:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}
.ecco-protect__item:first-child {
  padding-top: 0;
}
.ecco-protect__item .ecco-icon-badge {
  --ecco-badge: 30px;
}
.ecco-protect__text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-protect__text b {
  color: var(--ecco-text);
  font-weight: var(--ecco-fw-strong);
}
@container (min-width: 640px) {
  .ecco-protect {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ecco-protect__item {
    border-bottom: 0;
    padding: 0 0 8px;
  }
}
@container (min-width: 1000px) {
  .ecco-protect {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  .ecco-protect__item {
    padding: 0;
  }
}
.ecco-nav-tiles {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: minmax(0, 1fr);
}
@container (min-width: 480px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@container (min-width: 880px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.ecco-nav-tile {
  appearance: none;
  -webkit-appearance: none;
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) 14px;
  gap: 10px;
  align-items: center;
  min-height: 64px;
  padding: 10px 12px;
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  text-align: left;
  font: inherit;
  cursor: pointer;
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.ecco-nav-tile:hover {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
}
.ecco-nav-tile__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-num);
  line-height: 1.2;
}
.ecco-nav-tile__line {
  display: block;
  margin-top: 2px;
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-nav-tile > .ecco-icon:last-child {
  color: var(--ecco-text-2);
}
.ecco-master {
  padding: 0;
  overflow: hidden;
}
.ecco-master__head {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  grid-template-areas: "b t c" "b m c";
  column-gap: 12px;
  align-items: center;
  padding: 14px 14px 14px 16px;
  min-height: 76px;
}
.ecco-master__b { grid-area: b; }
.ecco-master__title {
  grid-area: t;
  align-self: end;
  margin: 0;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
  line-height: 1.2;
}
.ecco-master__main { grid-area: m; align-self: start; min-width: 0; }
.ecco-master__ctl { grid-area: c; display: flex; align-items: center; gap: var(--ecco-s-2); }
.ecco-master__headline {
  margin: 2px 0 0;
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.01em;
  line-height: 1.25;
}
.ecco-master__sub {
  margin: 2px 0 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-master__x {
  appearance: none;
  -webkit-appearance: none;
  display: grid;
  place-items: center;
  width: var(--ecco-tap);
  height: var(--ecco-tap);
  padding: 0;
  border-radius: var(--ecco-r-field);
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  cursor: pointer;
}
.ecco-master__x .ecco-icon {
  transition: transform var(--ecco-dur) ease;
  transform: rotate(90deg);
}
.ecco-master[data-open] .ecco-master__x .ecco-icon {
  transform: rotate(-90deg);
}
.ecco-master__body {
  display: grid;
  gap: var(--ecco-s-4);
  padding: 4px 16px 16px;
  border-top: 1px solid var(--ecco-hairline);
}
.ecco-master__body > :first-child {
  margin-top: var(--ecco-s-3);
}
@container (max-width: 639px) {
  .ecco-master__head {
    grid-template-areas: "b t c" "m m m";
    row-gap: var(--ecco-s-2);
  }
  .ecco-master__title { align-self: center; }
}
.ecco-field {
  display: grid;
  gap: 4px;
}
.ecco-field__row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}
.ecco-field__k {
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
}
.ecco-field__v {
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-field__v .ecco-unit {
  font-size: 0.8em;
}
.ecco-slider-wrap {
  position: relative;
}
.ecco-slider__mark {
  position: absolute;
  left: calc(var(--ecco-mark, 0) * 1%);
  top: 50%;
  width: 3px;
  height: 22px;
  margin-top: -11px;
  border-radius: 2px;
  background: var(--ecco-warn);
  box-shadow: 0 0 8px var(--ecco-warn-glow);
  pointer-events: none;
}
.ecco-bar {
  position: relative;
  height: 12px;
  border-radius: 6px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
  overflow: hidden;
}
.ecco-bar > i {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: calc(var(--v, 0) * 1%);
  border-radius: 6px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 55%, transparent), var(--ecco-a));
  box-shadow: 0 0 12px var(--ecco-a-glow);
}
.ecco-timebox {
  display: grid;
  gap: var(--ecco-s-2);
  padding: var(--ecco-s-3);
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-held {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-warn-soft);
  border: 1px solid var(--ecco-warn-line);
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-held > .ecco-icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-warn-ink);
}
.ecco-refuse {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-alert-soft);
  border: 1px solid var(--ecco-alert-line);
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-refuse > .ecco-icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-alert-ink);
}
.ecco-ctl {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.ecco-ctl > .ecco-btn {
  width: 100%;
  padding: 0 10px;
}
.ecco-ctl__note {
  grid-column: 1 / -1;
  margin: 0;
  font-size: var(--ecco-fs-caption);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-strat {
  display: grid;
  gap: var(--ecco-s-4);
  align-content: start;
}
.ecco-strat__date {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
}
.ecco-strat__h {
  margin: 2px 0 0;
  font-size: 21px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.02em;
  line-height: 1.2;
}
.ecco-strat__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
}
.ecco-advice-bar {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: var(--ecco-s-3);
  align-items: center;
  padding: 10px 14px;
  border-radius: var(--ecco-r-sub);
  background: color-mix(in srgb, var(--ecco-gentle) 12%, var(--ecco-dock-solid));
  border: 1px solid var(--ecco-gentle-line);
}
.ecco-advice-bar p {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-lanes .ecco-timeline__track {
  height: 26px;
}
.ecco-lane-empty {
  position: absolute;
  inset: 0;
  z-index: 0;
  display: flex;
  align-items: center;
  padding-left: 10px;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-text-2);
}
.ecco-sec {
  display: grid;
  gap: var(--ecco-s-2);
}
.ecco-sec__h {
  margin: 0;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-whylist {
  margin: 0;
  padding: 0 0 0 18px;
  display: grid;
  gap: 6px;
  font-size: var(--ecco-fs-sm);
  line-height: 1.45;
  color: var(--ecco-text-2);
}
.ecco-whylist b {
  color: var(--ecco-text);
  font-weight: var(--ecco-fw-strong);
}
.ecco-chart {
  display: grid;
  gap: var(--ecco-s-3);
}
.ecco-chart__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--ecco-s-3);
}
.ecco-chart__titles {
  flex: 1 1 200px;
  min-width: 0;
}
.ecco-nav {
  display: inline-flex;
  gap: var(--ecco-s-2);
}
.ecco-nav > .ecco-btn {
  min-width: var(--ecco-tap);
  padding: 0;
}
.ecco-periods {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 4px;
  padding: 4px;
  border-radius: var(--ecco-r-sub);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-periods .ecco-seg__opt {
  padding: 0 6px;
  font-size: var(--ecco-fs-sm);
  white-space: nowrap;
}
@container (min-width: 640px) {
  .ecco-periods {
    grid-auto-flow: column;
    grid-auto-columns: 1fr;
    grid-template-columns: none;
  }
}
.ecco-svgbox {
  position: relative;
  border-radius: var(--ecco-r-sub);
  background: linear-gradient(180deg, var(--ecco-tile), transparent);
  border: 1px solid var(--ecco-border);
  overflow: hidden;
}
.ecco-svgbox > svg {
  display: block;
  width: 100%;
  height: auto;
}
.ecco-live {
  display: flex;
  flex-wrap: wrap;
  gap: var(--ecco-s-2);
}
.ecco-livechip {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: var(--ecco-tap);
  padding: 4px 14px 4px 10px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-text);
  font: inherit;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-label);
  cursor: pointer;
}
.ecco-livechip i {
  flex: none;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a);
}
.ecco-livechip i[data-dash] {
  width: 14px;
  height: 0;
  border-radius: 2px;
  border-top: 2.5px dashed var(--ecco-a);
  background: none;
  box-shadow: none;
}
.ecco-livechip b {
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-livechip[aria-pressed="false"] {
  opacity: 0.55;
  background: transparent;
  border-style: dashed;
}
.ecco-ptip {
  position: absolute;
  z-index: 2;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-dock-fill-2);
  border: 1px solid var(--ecco-border-strong);
  box-shadow: var(--ecco-shadow-pop);
  font-size: var(--ecco-fs-caption);
  line-height: 1.5;
  color: var(--ecco-text);
  pointer-events: none;
}
.ecco-ptip div {
  display: flex;
  justify-content: space-between;
  gap: 14px;
}
.ecco-ptip b {
  font-variant-numeric: tabular-nums;
}
.ecco-ptip i {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
}
.ecco-ov-window {
  fill: var(--ecco-gentle-soft);
  stroke: var(--ecco-gentle-line);
  stroke-dasharray: 5 4;
}
.ecco-ov-rest {
  fill: var(--ecco-gentle-line);
  opacity: 0.55;
}
.ecco-ov-solar {
  fill: none;
  stroke: var(--ecco-solar);
  stroke-width: 2;
  stroke-dasharray: 4 5;
  opacity: 0.8;
}
.ecco-ov-soc {
  fill: none;
  stroke: var(--ecco-text);
  stroke-width: 2;
  stroke-dasharray: 7 5;
}
.ecco-ov-target {
  fill: var(--ecco-bg-top);
  stroke: var(--ecco-gentle);
  stroke-width: 2.5;
}
.ecco-btn--feature {
  border-color: transparent;
  background: var(--ecco-feature-fill);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 18px -6px var(--ecco-a-glow);
}
.ecco-btn--feature:hover {
  border-color: transparent;
  background: var(--ecco-feature-fill);
  filter: brightness(1.08);
}
.ecco-dock .ecco-btn[disabled],
.ecco-dock .ecco-btn[aria-disabled="true"] {
  color: var(--ecco-dock-text-2);
}
:host([data-ecco-density="wall"]) .ecco-metric__value,
[data-ecco-density="wall"] .ecco-metric__value {
  font-size: calc(32px * var(--ecco-wall-k));
}
:host([data-ecco-density="wall"]) .ecco-metric__label,
:host([data-ecco-density="wall"]) .ecco-metric__sub,
:host([data-ecco-density="wall"]) .ecco-kind,
[data-ecco-density="wall"] .ecco-metric__label,
[data-ecco-density="wall"] .ecco-metric__sub,
[data-ecco-density="wall"] .ecco-kind {
  font-size: 14px;
}
:host([data-ecco-perf="low"]) .ecco-dock,
:host([data-ecco-perf="low"]) .ecco-strip[data-surface="scene"],
:host([data-ecco-perf="low"]) .ecco-ptip,
[data-ecco-perf="low"] .ecco-dock,
[data-ecco-perf="low"] .ecco-strip[data-surface="scene"],
[data-ecco-perf="low"] .ecco-ptip {
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
  background: var(--ecco-dock-solid);
}
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .ecco-dock,
  .ecco-strip[data-surface="scene"],
  .ecco-ptip {
    background: var(--ecco-dock-solid);
  }
}
@media (prefers-reduced-transparency: reduce) {
  .ecco-dock,
  .ecco-strip[data-surface="scene"],
  .ecco-ptip {
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
    background: var(--ecco-dock-solid);
  }
}
@media (prefers-reduced-motion: reduce) {
  .ecco-orb::after { animation: none; opacity: 0; }
  .ecco-gauge__fill,
  .ecco-master__x .ecco-icon { transition: none; }
}
:host([data-ecco-motion="off"]) .ecco-orb::after,
[data-ecco-motion="off"] .ecco-orb::after { animation: none; opacity: 0; }
:host([data-ecco-motion="off"]) .ecco-gauge__fill,
:host([data-ecco-motion="off"]) .ecco-master__x .ecco-icon,
[data-ecco-motion="off"] .ecco-gauge__fill,
[data-ecco-motion="off"] .ecco-master__x .ecco-icon { transition: none; }
`;
// <ecco-design:end>

/** Card-specific rules, tokens only (UI_SPEC I14: no raw colour, no Home Assistant text or surface variable). */
const CARD_CSS = `
:host{display:block}
[hidden]{display:none!important}
.ecco-scope{display:block;container-type:inline-size}
.ecco-strip__chips:empty{display:none}
/* the design reset (.ecco-scope button, colour inherit) is more specific than .ecco-btn--emergency, so the dark on-solid text of the emergency button was lost (2.6 : 1 on the red fill, measured in the render rig); restated here with the scope in front */
.ecco-scope .ecco-btn--emergency{color:var(--ecco-on-solid)}
/* the orb is drawn with a gradient; its flat colour is stated too, so the meaning-graphic check reads the accent and not the dark glyph colour */
.ecco-scope .ecco-orb{background-color:var(--ecco-a)}
.ecco-strip__notes{font-size:var(--ecco-fs-caption)}
.ecco-strip__action{margin:6px 0 0}
.ecco-scope a.ecco-btn{text-decoration:none}
.ecco-emergency__ctl,.ecco-emergency__txt{min-width:0;display:grid;gap:var(--ecco-s-2)}
.ecco-emergency__txt:empty,.ecco-emergency__ctl:empty{display:none}
.ecco-chip{overflow-wrap:anywhere}
/* UIFIX (round 3; owner direction 4 and coordinator decision D2): the always-visible STOP GRID CHARGING is a COMPACT BAR at rest and the full region as soon as something is open.
   AT REST (data-f4mode="rest": visible only because it is always on): one bordered red row, the sentence as a caption beside a 56 px button that is never smaller (the label of the group is its
   aria-label, the "Emergency stop" eyebrow is dropped). OPEN (a charge, an export, a recovery, a stop in progress, an unreadable flag, or a button that is not available): the full region,
   its why-line and its refusal text in full. The region spans the strip at rest and whenever the strip is calm (a calm strip has only two columns, so from 640 px the region used to land in
   the orb column and squeezed the text into a 290 px column: the strip was 400 px high at 768 px); an open region of a busy strip keeps the design's third column from 640 px, as before;
   from 860 px it is the third column of the one row in every state. */
.ecco-scope .ecco-strip--calm .ecco-emergency,.ecco-scope .ecco-strip[data-f4mode="rest"] .ecco-emergency{grid-column:1/-1}
.ecco-scope .ecco-strip[data-f4mode="rest"]{grid-template-columns:auto minmax(0,1fr)}
.ecco-scope .ecco-strip[data-f4mode="rest"] .ecco-emergency{grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:4px 12px;padding:8px 8px 8px 14px;border-radius:var(--ecco-r-tile)}
.ecco-scope .ecco-strip[data-f4mode="rest"] .ecco-emergency__label{display:none}
.ecco-scope .ecco-strip[data-f4mode="rest"] .ecco-emergency__why{font-size:var(--ecco-fs-caption);line-height:1.3}
.ecco-scope .ecco-strip[data-f4mode="rest"] .ecco-btn--emergency{min-width:132px;max-width:220px;padding:0 14px;font-size:14px;line-height:1.15;white-space:normal;letter-spacing:.02em}
@container (max-width: 439px){
  .ecco-scope .ecco-strip[data-f4mode="rest"] .ecco-btn--emergency{width:132px}
}
@container (min-width: 520px) and (max-width: 639px){
  .ecco-scope .ecco-strip[data-f4mode="open"] .ecco-emergency{grid-template-columns:minmax(0,1fr) minmax(200px,280px);align-items:center}
}
@container (min-width: 640px) and (max-width: 859px){
  .ecco-scope .ecco-strip--calm[data-f4mode="open"] .ecco-emergency{grid-template-columns:minmax(0,1fr) minmax(200px,280px);align-items:center}
}
@container (min-width: 860px){
  .ecco-scope .ecco-strip,.ecco-scope .ecco-strip--calm,.ecco-scope .ecco-strip[data-f4mode]{grid-template-columns:auto minmax(0,1fr) minmax(320px,400px);align-items:center}
  .ecco-scope .ecco-strip .ecco-emergency,.ecco-scope .ecco-strip[data-f4mode] .ecco-emergency{grid-column:3;grid-row:1}
}
/* a phone: the orb stands beside the three text lines only, and the chips use the whole width under them (they were stacked one per row in the narrow text column) */
@container (max-width: 639px){
  .ecco-scope .ecco-strip{row-gap:3px;column-gap:12px;padding:8px 12px}
  .ecco-scope .ecco-strip[data-f4mode="rest"] .ecco-emergency{padding:6px 6px 6px 12px}
  .ecco-scope .ecco-strip__body{display:contents}
  .ecco-scope .ecco-strip .ecco-orb{grid-column:1;grid-row:1/span 3;align-self:start}
  .ecco-scope .ecco-strip__level,.ecco-scope .ecco-strip__title,.ecco-scope .ecco-strip__text,.ecco-scope .ecco-strip__action{grid-column:2}
  .ecco-scope .ecco-strip__chips{grid-column:1/-1;margin-top:5px;gap:4px}
  .ecco-scope .ecco-strip__chips .ecco-chip{padding:2px 8px;min-height:26px}
  .ecco-scope .ecco-strip .ecco-emergency{margin-top:5px}
}
.ecco-cfgerr{margin:0;padding:var(--ecco-s-3) var(--ecco-s-4);border-radius:var(--ecco-r-sub);border:1px solid var(--ecco-a-line);background:var(--ecco-a-soft);color:var(--ecco-a-ink);font-size:var(--ecco-fs-sm)}
`;
export const STYLE = `${DESIGN_CSS}\n${CARD_CSS}`;

const ICON = Object.freeze({
  ok: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  active: '<path d="M13 3L5 13.5h6L10 21l8-10.5h-6z"/>',
  notice: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
  attention: '<path d="M12 4l9.5 16.5h-19z"/><path d="M12 10v4.5M12 17.5v.01"/>',
  critical: '<path d="M8.2 3h7.6L21 8.2v7.6L15.8 21H8.2L3 15.8V8.2z"/><path d="M12 8v5M12 16v.01"/>',
  protect: '<path d="M12 3l7 3v5.5c0 4.2-2.9 7.6-7 9.5-4.1-1.9-7-5.3-7-9.5V6z"/><path d="M9 12l2.2 2.2L15 10"/>',
});
const ACCENT_CLASS = Object.freeze({ gentle: 'ecco-a-gentle', free: 'ecco-a-free', dump: 'ecco-a-dump', info: 'ecco-t-info' });
const CHIP_TONE = Object.freeze({ good: 'ecco-t-ok', notice: 'ecco-t-warn', info: 'ecco-t-info' });

/** The classes of the strip frame: one of the six drawn states (UI_SPEC 3.2): calm, working, note, needs a look, stopped. */
export function stripClass(model, ui = {}) {
  const surface = ui.surface === 'scene' ? ' ecco-strip--scene' : '';
  switch (model.level) {
    case 'ok': return `ecco-strip ${model.posture === 'protection' ? 'ecco-t-info' : 'ecco-t-ok'} ecco-strip--calm${surface}`;
    case 'active': return `ecco-strip ${ACCENT_CLASS[model.accent] || ACCENT_CLASS.info}${surface}`;
    case 'critical': return `ecco-strip ecco-t-alert ecco-strip--loud${surface}`;
    default: return `ecco-strip ecco-t-warn${surface}`;
  }
}
/** A loud (stopped) strip is an alert, every other one a polite status (a screen reader announces the stop). */
export const stripRole = (model) => (model.level === 'critical' ? 'alert' : 'status');

export function renderOrb(level, posture = null) {
  return `<svg class="ecco-icon ecco-icon--lg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${posture === 'protection' ? ICON.protect : ICON[level] || ICON.ok}</svg>`;
}

/** "Tonight 00:30 to 05:30, to 80 %": one chip (the ring of the first version moved into the words). */
export function renderTonight(t) {
  if (!t.has) return '';
  const when = t.windowText ? `${t.windowText.charAt(0).toUpperCase()}${t.windowText.slice(1)}` : '';
  const target = t.target !== null ? `to ${t.target} %` : '';
  const text = when && target ? `${when}, ${target}` : when || (target ? `Tonight's target ${t.target} %` : '');
  if (!text) return '';
  return `<span class="ecco-chip ecco-chip--tone ecco-t-info" data-part="tonight"${t.basis ? ` title="${esc(t.basis)}"` : ''}>${esc(text)}</span>`;
}

/** `hide` (config hide_chips) may name only the plan chip ('tonight') and the Intelligence suggestion ('intent'); every other chip is always drawn. */
export function renderChips(chips, tonight, hide = []) {
  const t = tonight && !hide.includes('tonight') ? renderTonight(tonight) : '';
  const shown = chips.filter((c) => !(c.key && c.key === 'intent' && hide.includes('intent')));
  if (!shown.length && !t) return '';
  return `<div class="ecco-strip__chips" data-part="chips">${t}${shown.map((c) => `<span class="ecco-chip ecco-chip--tone ${CHIP_TONE[c.tone] || 'ecco-t-info'}">${esc(c.text)}</span>`).join('')}</div>`;
}

/**
 * The way to the End control while Free Power or Dump to Grid runs: a plain link to the page that holds it (config end_path), one tap, no call, no dialog.
 * It is not drawn on that page itself (ui.endHere), and not at all when the dashboard names no page. The End control itself is not here and is not slowed by anything here.
 */
export function renderEndLink(model, ui = {}) {
  const l = model.endLink;
  if (!l || !l.visible || ui.endHere) return '';
  return `<p class="ecco-strip__action" data-part="endlink"><a class="ecco-btn ecco-btn--tonal" href="${esc(l.path)}" data-act="end-link">${esc(l.text)}</a></p>`;
}

/** The text block: level word, headline, detail, notes, the End link and chips. */
export function renderBody(model, ui = {}) {
  const title = ui.title && ui.title !== '' ? `${esc(ui.title)} &middot; ` : '';
  const detail = model.detail ? `<p class="ecco-strip__text">${esc(model.detail)}</p>` : '';
  const notes = model.notes.length ? `<p class="ecco-strip__text ecco-strip__notes">${model.notes.map(esc).join(' ')}</p>` : '';
  return `<div class="ecco-strip__level">${title}${esc(model.levelLabel)}</div>`
    + `<p class="ecco-strip__title" data-part="headline">${esc(model.headline)}</p>${detail}${notes}${renderEndLink(model, ui)}${renderChips(model.chips, model.tonight, ui.hideChips || [])}`;
}

/** The emergency region in two parts, so the pressed or focused button is never replaced by a text change. */
export function renderF4Button(f4) {
  if (!f4.visible) return '';
  const dis = f4.enabled ? '' : ' disabled aria-disabled="true"';
  return `<p class="ecco-emergency__label">Emergency stop</p><button class="ecco-btn ecco-btn--emergency" type="button" data-act="f4"${dis}>STOP GRID CHARGING</button>`;
}
export function renderF4Text(f4, ui = {}) {
  if (!f4.visible) return '';
  const state = f4.stateText.charAt(0).toUpperCase() + f4.stateText.slice(1);
  const pending = ui.f4PendingText ? `<p class="ecco-emergency__why" role="status">${esc(ui.f4PendingText)}</p>` : '';
  const off = f4.enabled ? '' : `<p class="ecco-emergency__why">${esc(f4.disabledText)}</p>`;
  return `<p class="ecco-emergency__why">${esc(f4.why)} It stops grid charging only; it changes nothing else. ${esc(state)}.</p>${pending}${off}`;
}
export function renderF4(f4, ui = {}) {
  if (!f4.visible) return '';
  return `<div class="ecco-emergency" data-part="f4" role="group" aria-label="Emergency stop"><div class="ecco-emergency__txt">${renderF4Text(f4, ui)}</div><div class="ecco-emergency__ctl">${renderF4Button(f4)}</div></div>`;
}

export function renderStatus(model, ui = {}) {
  const live = stripRole(model) === 'alert' ? 'role="alert"' : 'role="status" aria-live="polite"';
  return `<div class="ecco-scope"><div class="${stripClass(model, ui)}" data-level="${esc(model.level)}"${ui.surface ? ` data-surface="${esc(ui.surface)}"` : ''} ${live} data-f4mode="${model.f4.mode}">`
    + `<span class="ecco-orb" aria-hidden="true">${renderOrb(model.level, model.posture)}</span>`
    + `<div class="ecco-strip__body">${renderBody(model, ui)}</div>${renderF4(model.f4, ui)}</div></div>`;
}

export function renderConfigError(errors) {
  return `<div class="ecco-scope"><div class="ecco-t-warn" data-level="attention"><p class="ecco-cfgerr" role="alert">ECCO status strip: ${errors.map(esc).join(' ')}</p></div></div>`;
}

/** The skeleton of the region path: built once, then only the regions whose markup changed are written (the focused button stays put). */
export const SKELETON = '<div class="ecco-scope"><div class="ecco-strip" data-region="frame"><span class="ecco-orb" data-region="orb" aria-hidden="true"></span>'
  + '<div class="ecco-strip__body" data-region="body"></div>'
  + '<div class="ecco-emergency" data-region="f4" data-part="f4" role="group" aria-label="Emergency stop" hidden>'
  + '<div class="ecco-emergency__txt" data-region="f4text"></div><div class="ecco-emergency__ctl" data-region="f4btn"></div></div></div></div>';

/**
 * The region plan of one render: what each region of SKELETON must hold now. Pure, so the "only what changed is written" rule has a
 * unit test of its own. `attrs` are the frame attributes, `html` the innerHTML of each region.
 */
export function regionPlan(model, ui = {}) {
  return {
    attrs: {
      class: stripClass(model, ui), 'data-level': model.level, 'data-posture': model.posture || null, 'data-surface': ui.surface || 'flat',
      role: stripRole(model), 'aria-live': stripRole(model) === 'alert' ? null : 'polite', 'data-f4mode': model.f4.mode,
    },
    f4Visible: model.f4.visible,
    html: { orb: renderOrb(model.level, model.posture), body: renderBody(model, ui), f4text: renderF4Text(model.f4, ui), f4btn: renderF4Button(model.f4) },
  };
}

// ===========================================================================
// 6. the custom element
// ===========================================================================
const Base = typeof HTMLElement !== 'undefined' ? HTMLElement : class {};

/** Entity state objects of the configured ids, for the render gate (Home Assistant replaces a state object when it changes). */
export function stateObjects(cfg, states) {
  const ents = (cfg && cfg.entities) || {};
  return Object.values(ents).map((id) => (states ? states[id] : undefined));
}

export class EccoStatusStripCard extends Base {
  constructor() {
    super();
    this._cfg = null;
    this._hass = null;
    this._lastPress = 0;
    this._pressedAt = null;
    this._timer = null;
    this._root = null;
    this._cfgErrors = null;
    this._seen = null;
    this._built = false;
    this._last = {};
    this._els = {};
    this.renderCount = 0;
  }

  static getStubConfig() {
    return { entities: { recovery_latch: 'binary_sensor.example_latch', f4_button: 'button.example_stop' } };
  }

  setConfig(cfg) {
    const v = validateConfig(cfg);
    this._cfgErrors = v.ok ? null : v.errors;
    this._cfg = v.ok ? cfg : null;
    this._seen = null;
    this._render();
  }

  set hass(h) {
    this._hass = h;
    if (this._unchanged(h)) return; // 100 unrelated pushes cause no render at all
    this._render();
  }

  get hass() { return this._hass; }

  getCardSize() { return 3; }

  getGridOptions() { return { columns: 'full', min_columns: 6, rows: 'auto' }; }

  connectedCallback() {
    if (!this._root && this.attachShadow) {
      this._root = this.attachShadow({ mode: 'open' });
      this._root.addEventListener('click', (ev) => this._onClick(ev));
    }
    this._seen = null;
    this._render();
  }

  disconnectedCallback() {
    if (this._timer) { clearTimeout(this._timer); this._timer = null; }
  }

  _now() { return Date.now(); }

  /** The look: theme, surface, motion and perf as attributes on the host (written only when they changed). */
  _look() {
    const c = this._cfg || {};
    const h = this._hass;
    const surface = c.surface === 'scene' || c.surface === 'dock' ? c.surface : 'flat';
    const theme = surface !== 'flat' ? 'dark' : (c.theme === 'light' || c.theme === 'dark' ? c.theme : (h && h.themes && h.themes.darkMode === false ? 'light' : 'dark'));
    const set = (k, v) => {
      if (typeof this.setAttribute !== 'function') return;
      const cur = this.getAttribute(k);
      if (v === null) { if (cur !== null && cur !== undefined) this.removeAttribute(k); } else if (cur !== v) this.setAttribute(k, v);
    };
    set('data-ecco-theme', theme);
    set('data-surface', surface);
    set('data-ecco-motion', c.motion === 'off' ? 'off' : null);
    set('data-ecco-perf', c.perf === 'low' ? 'low' : null);
    return { surface, theme, key: `${theme}|${surface}|${c.motion || ''}|${c.perf || ''}` };
  }

  /** The render gate: false when no configured entity object, no look setting, no time zone and no wall-clock minute changed. */
  _unchanged(h) {
    if (!this._cfg || !this._seen) return false;
    const states = (h && h.states) || {};
    const objs = stateObjects(this._cfg, states);
    const look = this._look();
    const tz = (h && h.config && h.config.time_zone) || '';
    const minute = Math.floor(this._now() / 60000);
    const prev = this._seen;
    const same = prev.look === look.key && prev.tz === tz && prev.minute === minute && prev.objs.length === objs.length
      && objs.every((o, i) => o === prev.objs[i]);
    if (!same) this._seen = null;
    return same;
  }

  _model() {
    const states = (this._hass && this._hass.states) || {};
    const tz = (this._hass && this._hass.config && this._hass.config.time_zone) || undefined;
    return deriveStatus(this._cfg, (id) => states[id], this._now(), { timeZone: tz });
  }

  _region(name) {
    if (!this._els[name]) this._els[name] = this._root.querySelector(`[data-region="${name}"]`);
    return this._els[name];
  }

  _render() {
    if (!this._root) { if (this.attachShadow && !this._root) this.connectedCallback(); if (!this._root) return; }
    const regions = typeof this._root.querySelector === 'function';
    let model = null;
    let ui = {};
    let body;
    if (!this._cfg) body = renderConfigError(this._cfgErrors || ['Not configured.']);
    else if (!this._hass) body = renderConfigError(['Waiting for Home Assistant.']);
    else {
      const look = this._look();
      model = this._model();
      const pend = this._pressedAt !== null && this._now() - this._pressedAt < F4_PENDING_MS && model.f4.state !== 'VERIFIED' && model.f4.state !== 'UNCONFIRMED';
      ui = { title: this._cfg.title === undefined ? '' : this._cfg.title, f4PendingText: pend ? 'Stop sent. Waiting for the dongle to confirm.' : '', surface: look.surface, hideChips: Array.isArray(this._cfg.hide_chips) ? this._cfg.hide_chips : [], endHere: this._onEndPage() };
      this._seen = { objs: stateObjects(this._cfg, this._hass.states), look: look.key, tz: (this._hass.config && this._hass.config.time_zone) || '', minute: Math.floor(this._now() / 60000) };
    }
    this.renderCount += 1;
    if (!model) {
      this._built = false; this._last = {}; this._els = {};
      this._root.innerHTML = `<style>${STYLE}</style>${body}`;
      return;
    }
    if (!regions) { this._root.innerHTML = `<style>${STYLE}</style>${renderStatus(model, ui)}`; return; }
    if (!this._built) {
      this._root.innerHTML = `<style>${STYLE}</style>${SKELETON}`;
      this._built = true; this._last = {}; this._els = {};
    }
    const plan = regionPlan(model, ui);
    const frame = this._region('frame');
    for (const [k, v] of Object.entries(plan.attrs)) {
      if (this._last[`a:${k}`] === v) continue;
      this._last[`a:${k}`] = v;
      if (v === null) frame.removeAttribute(k); else frame.setAttribute(k, v);
    }
    for (const [name, html] of Object.entries(plan.html)) {
      if (this._last[name] === html) continue; // nothing changed: the node (and its focus) stays
      this._last[name] = html;
      this._region(name).innerHTML = html;
    }
    const f4 = this._region('f4');
    if (this._last.f4hidden !== !plan.f4Visible) {
      this._last.f4hidden = !plan.f4Visible;
      if (plan.f4Visible) f4.removeAttribute('hidden'); else f4.setAttribute('hidden', '');
    }
  }

  _onClick(ev) {
    if (!ev || ev.isTrusted !== true) return;
    const t = ev.target && ev.target.closest ? ev.target.closest('[data-act]') : null;
    if (!t || !t.dataset) return;
    if (t.dataset.act === 'end-link') { this.goEnd(ev); return; }
    if (t.dataset.act !== 'f4') return;
    this.pressF4();
  }

  /** True while the dashboard is already showing the page that holds the End control (the link is then not drawn). */
  _onEndPage() {
    const path = this._cfg && this._cfg.end_path;
    return typeof path === 'string' && typeof window !== 'undefined' && !!window.location && window.location.pathname === path;
  }

  /**
   * The End link: ONE tap to the page that holds the End control. Navigation inside Home Assistant only (history and the location-changed event, as the other ECCO cards do);
   * it is not a service call and it asks nothing. Trusted click only (see _onClick). Returns false when it cannot navigate: the anchor then follows its own href.
   */
  goEnd(ev) {
    const path = this._cfg && this._cfg.end_path;
    if (typeof path !== 'string' || !PATH_RE.test(path) || path.includes('..')) return false;
    if (typeof history === 'undefined' || typeof window === 'undefined' || typeof window.dispatchEvent !== 'function' || typeof CustomEvent === 'undefined') return false;
    if (ev && typeof ev.preventDefault === 'function') ev.preventDefault();
    history.pushState(null, '', path);
    window.dispatchEvent(new CustomEvent('location-changed', { detail: { replace: false } }));
    return true;
  }

  /** The ONE service call of the card. Trusted click only (see _onClick); tests call it through the click path. */
  pressF4() {
    if (!this._cfg || !this._hass) return false;
    const now = this._now();
    if (now - this._lastPress < F4_DEBOUNCE_MS) return false;
    const id = this._cfg.entities.f4_button;
    const o = this._hass.states && this._hass.states[id];
    if (!buttonStatePressable(o)) return false; // missing or unavailable; unknown (never pressed) is pressable
    this._lastPress = now;
    this._pressedAt = now;
    this._hass.callService('button', 'press', { entity_id: id });
    if (this._timer) clearTimeout(this._timer);
    this._timer = setTimeout(() => { this._timer = null; this._render(); }, F4_PENDING_MS + 50);
    if (this._timer && typeof this._timer.unref === 'function') this._timer.unref(); // node tests only; browsers return a number
    this._render();
    return true;
  }
}

if (typeof customElements !== 'undefined' && typeof HTMLElement !== 'undefined') {
  if (!customElements.get(TAG)) customElements.define(TAG, EccoStatusStripCard);
  if (typeof window !== 'undefined') {
    window.customCards = window.customCards || [];
    if (!window.customCards.some((c) => c && c.type === TAG)) {
      window.customCards.push({
        type: TAG, name: 'ECCO Status Strip',
        description: 'One plain-language ECCO state, tonight\'s plan, the recovery banner and the F4 stop button.',
      });
    }
  }
}
