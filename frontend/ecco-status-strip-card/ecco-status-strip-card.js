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
export const VERSION = '0.1.0';
export const DEFAULT_TITLE = 'ECCO status';
export const MAX_TEXT = 200; // contract 1.4: plain ASCII, at most 200 characters
export const F4_PENDING_MS = 15000; // after a press, show "stop sent" for at most this long
export const F4_DEBOUNCE_MS = 1000;

/** Every key of config.entities this card understands. Only f4_button and recovery_latch are required. */
export const ENTITY_KEYS = Object.freeze([
  'recovery_latch', 'recovery_banner', 'recovery_status', 'f4_state', 'f4_button', 'deadman_armed',
  'gentle_active', 'free_power_active', 'dump_active',
  'readiness', 'readiness_blockers', 'target_soc', 'target_basis', 'window_start', 'window_end', 'auto_status',
  'start_inhibit', 'alert_active', 'plan_export_hold', 'intent_status', 'intent_target',
  'planned_stop_owed', 'baseline_tick_overdue',
]);
export const REQUIRED_KEYS = Object.freeze(['recovery_latch', 'f4_button']);
const ID_RE = /^[a-z_]+\.[a-z0-9_]+$/;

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
  PROFILE_NOT_VALID: 'the saved fallback profile is not valid',
  LIVE_NOT_MATCH: 'the inverter does not match the saved profile',
  IMPORT_DATA_UNTRUSTED: 'the grid measurement is not trusted',
  OVERRIDE_ACTIVE: 'an override (Hold battery, Skip tonight or Prepare for power cut) is on',
  PLAN_INVALID: 'the plan is not valid',
  NO_HEADROOM: 'there is not enough import headroom',
  LEGACY_NOT_RETIRED: 'an older writer (SmartDeye) is not yet confirmed retired',
  OWNER_NOT_PRESENT: 'no commissioning session is open',
  UNATTENDED_NOT_ALLOWED: 'unattended charging is not allowed yet',
  ALERT_DRILL_STALE: 'the alert drill is more than 30 days old',
  OUTSIDE_WINDOW: 'it is outside the charging window',
});
export const blockerText = (t) => BLOCKER_TEXT[t] || `condition ${clean(t, 40)}`;
/** Readiness blockers about the safety footing (profile, recovery, data trust, supervision): while one is listed the strip does not say that nothing needs the owner (UI-02). */
export const SAFETY_BLOCKERS = Object.freeze(['PROFILE_NOT_VALID', 'LIVE_NOT_MATCH', 'URM_NOT_READY', 'IMPORT_DATA_UNTRUSTED', 'DONGLE_UNAVAILABLE', 'FIRMWARE_NOT_R1', 'SUPERVISION_UNSTABLE']);
/** The configured safety inputs whose loss withholds the green "All clear", with the words used to name them (UI-02). The latch has its own, stronger rule. */
export const WATCHED_INPUTS = Object.freeze([
  ['alert_active', 'the alert flag'], ['f4_state', 'the stop state'], ['planned_stop_owed', 'the owed-stop flag'], ['baseline_tick_overdue', 'the overdue-stop flag'],
  ['start_inhibit', 'the start inhibits'], ['plan_export_hold', 'the override hold'], ['gentle_active', 'the Gentle flag'], ['free_power_active', 'the Free Power flag'],
  ['dump_active', 'the Dump to Grid flag'], ['deadman_armed', 'the dead-man flag'],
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
  PROFILE_NOT_VALID: 'The saved fallback profile is not valid, so charging will not start.',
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

export const LEVELS = Object.freeze(['ok', 'active', 'notice', 'attention', 'critical']);
export const LEVEL_LABEL = Object.freeze({
  ok: 'All clear', active: 'Working', notice: 'Note', attention: 'Needs a look', critical: 'Stopped for safety',
});

// ===========================================================================
// 4. derivation
// ===========================================================================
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

  // --- safety inputs that cannot be read (UI-02): a configured entity that is missing, unknown or unavailable ---
  const unreadable = WATCHED_INPUTS.filter(([k]) => E[k].configured && E[k].down).map(([, label]) => label);
  const safetyBlockers = tonight.readiness === 'NOT_READY' ? tonight.blockers.filter((b) => SAFETY_BLOCKERS.includes(String(b).toUpperCase())).map((b) => String(b).toUpperCase()) : [];
  let unreadableSaid = false;

  // --- inhibits ---
  const inhibitTokens = E.start_inhibit.down ? [] : tokens(E.start_inhibit.state).filter((t) => t.toUpperCase() !== 'NONE');
  const hold = E.plan_export_hold.configured && !E.plan_export_hold.down && E.plan_export_hold.state !== 'clear';
  const heldBy = hold ? holdList(E.plan_export_hold.attrs.held_by) : [];

  // --- the one sentence, by priority ---
  let level = 'ok';
  let headline;
  let detail = '';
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
    headline = 'The stop could not be confirmed. ECCO is retrying every 15 seconds.';
    detail = 'The Grid source has not been seen clear on two reads yet.';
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
    if (!E.auto_status.down && E.auto_status.configured && E.gentle_active.on) detail = clean(E.auto_status.state);
  } else if (owed) {
    level = 'notice';
    headline = 'Grid charging was stopped at the target. The charging tick returns after the slot ends.';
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
  } else {
    level = 'ok';
    headline = 'All clear. ECCO is watching and nothing needs you.';
  }
  if (!latched && unreadable.length && !unreadableSaid) notes.push(`Cannot be read right now: ${listText(unreadable)}.`);
  if (!latched && !f4Pending && !f4Unconfirmed) {
    if (leaseUnknown.length) notes.push('One of the charging flags cannot be read, so the stop button stays visible.');
    if (deadmanUnknown) notes.push('The dead-man flag cannot be read, so the stop button stays visible.');
  }

  // --- chips (small facts, never advice) ---
  const chips = [];
  if (tonight.readinessText) chips.push({ tone: tonight.readinessTone, text: tonight.readinessText });
  if (hold && !inhibitTokens.length) chips.push({ tone: 'notice', text: holdText(heldBy) });
  else if (inhibitTokens.length && !latched) chips.push({ tone: 'notice', text: `${inhibitTokens.length} start inhibit${inhibitTokens.length === 1 ? '' : 's'}` });
  if (tonight.intentText) chips.push({ tone: 'info', text: tonight.intentText });

  // --- the F4 region ---
  const f4always = !!cfg.f4_always;
  const f4Visible = f4always || latched || leases.length > 0 || deadman || deadmanUnknown || leaseUnknown.length > 0
    || f4Pending || f4Unconfirmed || owed;
  const btn = E.f4_button;
  const f4Enabled = buttonAvailable(btn); // unknown = never pressed = pressable (UI-01); only missing or unavailable is disabled
  const f4 = {
    visible: f4Visible,
    enabled: f4Enabled,
    why: f4Visible ? f4Why({ latched, leases, deadman, owed, f4Pending, f4Unconfirmed, deadmanUnknown, leaseUnknown }) : '',
    state: f4s,
    stateText: f4s ? f4StateText(f4s) : 'stop state unknown',
    disabledText: f4Enabled ? '' : 'The stop button is not available right now. Use the inverter display to untick Grid.',
  };

  return { level, levelLabel: LEVEL_LABEL[level], headline, detail, tonight, chips, f4, latched, notes, inhibits: inhibitTokens };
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
  if (c.deadman) return 'The dead-man timer is armed.';
  if (c.owed) return 'A planned stop is owed.';
  if (c.deadmanUnknown || c.leaseUnknown.length) return 'A charging flag cannot be read.';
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
export const STYLE = `
:host{display:block}
ha-card,.card{display:block;border-radius:var(--ha-card-border-radius,16px);overflow:hidden;color:var(--primary-text-color,#e7ecf3);
  background:var(--ha-card-background,var(--card-background-color,#161b24));position:relative;font-family:var(--paper-font-body1_-_font-family,system-ui,sans-serif)}
.card{--c:#3ddc97;--c2:#2bb67c;border:1px solid color-mix(in srgb,var(--c) 38%,transparent)}
.card[data-level="active"]{--c:#42aaff;--c2:#2b86d4}
.card[data-level="notice"]{--c:#8fa3ff;--c2:#6b82f0}
.card[data-level="attention"]{--c:#ffbd3d;--c2:#e09a12}
.card[data-level="critical"]{--c:#ff5c6c;--c2:#d63a4b}
.glow{position:absolute;inset:-40% -10% auto -10%;height:140%;pointer-events:none;
  background:radial-gradient(60% 50% at 12% 0%,color-mix(in srgb,var(--c) 26%,transparent),transparent 70%)}
.row{position:relative;display:flex;gap:14px;align-items:center;padding:14px 16px;flex-wrap:wrap}
.orb{flex:0 0 auto;width:46px;height:46px;border-radius:50%;position:relative;
  background:radial-gradient(circle at 35% 30%,color-mix(in srgb,var(--c) 90%,#fff),var(--c2) 70%);box-shadow:0 0 0 4px color-mix(in srgb,var(--c) 20%,transparent),0 0 22px color-mix(in srgb,var(--c) 55%,transparent)}
.orb::after{content:"";position:absolute;inset:-7px;border-radius:50%;border:2px solid var(--c);opacity:.5;animation:pulse 2.6s ease-out infinite}
.card[data-level="ok"] .orb::after{animation-duration:4.2s}
.card[data-level="critical"] .orb::after{animation-duration:1.2s}
@keyframes pulse{0%{transform:scale(.85);opacity:.7}100%{transform:scale(1.35);opacity:0}}
@media (prefers-reduced-motion:reduce){.orb::after{animation:none}}
.main{flex:1 1 220px;min-width:0}
.label{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:color-mix(in srgb,var(--c) 62%,var(--primary-text-color,#e7ecf3));font-weight:800}
.headline{font-size:17px;line-height:1.3;font-weight:700;margin-top:2px;overflow-wrap:anywhere}
.detail{font-size:13px;line-height:1.4;opacity:.78;margin-top:3px;overflow-wrap:anywhere}
.tonight{flex:0 1 auto;display:flex;gap:10px;align-items:center;padding:8px 12px;border-radius:14px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08)}
.ring{--p:0;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:13px;
  background:conic-gradient(var(--c) calc(var(--p)*1%),rgba(255,255,255,.1) 0)}
.ring span{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--ha-card-background,var(--card-background-color,#161b24))}
.tn-label{font-size:11px;letter-spacing:.12em;text-transform:uppercase;opacity:.65;font-weight:700}
.tn-line{font-size:13px;line-height:1.35}
.chips{position:relative;display:flex;gap:6px;flex-wrap:wrap;padding:0 16px 12px}
.chip{font-size:12px;padding:3px 10px;border-radius:999px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.05)}
.chip.good{border-color:rgba(61,220,151,.5);color:color-mix(in srgb,#3ddc97 50%,var(--primary-text-color,#e7ecf3))}.chip.notice{border-color:rgba(255,189,61,.5);color:color-mix(in srgb,#ffbd3d 50%,var(--primary-text-color,#e7ecf3))}.chip.info{border-color:rgba(66,170,255,.45);color:color-mix(in srgb,#42aaff 50%,var(--primary-text-color,#e7ecf3))}
.f4{position:relative;margin:0 16px 14px;padding:10px 12px;border-radius:14px;border:1px solid rgba(255,92,108,.55);background:rgba(255,92,108,.08);display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.f4 .why{flex:1 1 180px;font-size:12px;line-height:1.4;opacity:.85}
.f4 .why b{display:block;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:color-mix(in srgb,#ff5c6c 55%,var(--primary-text-color,#e7ecf3));margin-bottom:2px}
button.f4btn{appearance:none;border:2px solid #ff5c6c;background:#ff5c6c;color:#1a0408;font:inherit;font-weight:900;letter-spacing:.06em;
  padding:12px 22px;border-radius:12px;cursor:pointer;min-height:48px;box-shadow:0 0 18px rgba(255,92,108,.45)}
button.f4btn:hover:not([disabled]){filter:brightness(1.08)}button.f4btn:focus-visible{outline:3px solid #fff;outline-offset:2px}
button.f4btn[disabled]{opacity:.45;cursor:not-allowed;box-shadow:none}
.f4note{flex:1 1 100%;font-size:12px;opacity:.8}
.cfgerr{padding:12px 16px;color:color-mix(in srgb,#ffbd3d 55%,var(--primary-text-color,#e7ecf3));font-size:13px}
.notes{padding:0 16px 10px;font-size:12px;opacity:.7}
`;

export function renderTonight(t) {
  if (!t.has) return '';
  const ring = t.target !== null
    ? `<div class="ring" style="--p:${t.target}" role="img" aria-label="Target ${t.target} percent"><span>${t.target}%</span></div>` : '';
  const lines = [];
  if (t.windowText) lines.push(`<div class="tn-line">${esc(t.windowText)}</div>`);
  if (t.basis && t.target !== null) lines.push(`<div class="tn-line" style="opacity:.7">${esc(t.basis)}</div>`);
  return `<div class="tonight" data-part="tonight">${ring}<div><div class="tn-label">Tonight's charge</div>${lines.join('') || '<div class="tn-line">no window</div>'}</div></div>`;
}

export function renderF4(f4, ui = {}) {
  if (!f4.visible) return '';
  const pending = ui.f4PendingText ? `<div class="f4note" role="status">${esc(ui.f4PendingText)}</div>` : '';
  const dis = f4.enabled ? '' : ' disabled aria-disabled="true"';
  const off = f4.enabled ? '' : `<div class="f4note">${esc(f4.disabledText)}</div>`;
  return `<div class="f4" data-part="f4"><button class="f4btn" type="button" data-act="f4"${dis}>STOP GRID CHARGING</button>`
    + `<div class="why"><b>Emergency stop</b>${esc(f4.why)} Stops grid charging only; it changes nothing else. ${esc(f4.stateText.charAt(0).toUpperCase() + f4.stateText.slice(1))}.</div>${pending}${off}</div>`;
}

export function renderChips(chips) {
  if (!chips.length) return '';
  return `<div class="chips" data-part="chips">${chips.map((c) => `<span class="chip ${esc(c.tone)}">${esc(c.text)}</span>`).join('')}</div>`;
}

export function renderStatus(model, ui = {}) {
  const title = ui.title && ui.title !== '' ? `<span class="label" style="opacity:.6">${esc(ui.title)} &middot; </span>` : '';
  const detail = model.detail ? `<div class="detail">${esc(model.detail)}</div>` : '';
  const notes = model.notes.length ? `<div class="notes">${model.notes.map(esc).join(' ')}</div>` : '';
  return `<div class="card" data-level="${esc(model.level)}"><div class="glow"></div>`
    + `<div class="row" role="status" aria-live="polite"><div class="orb" aria-hidden="true"></div>`
    + `<div class="main"><div class="label">${title}${esc(model.levelLabel)}</div><div class="headline" data-part="headline">${esc(model.headline)}</div>${detail}</div>`
    + `${renderTonight(model.tonight)}</div>${renderChips(model.chips)}${renderF4(model.f4, ui)}${notes}</div>`;
}

export function renderConfigError(errors) {
  return `<div class="card" data-level="attention"><div class="cfgerr" role="alert">ECCO status strip: ${errors.map(esc).join(' ')}</div></div>`;
}

// ===========================================================================
// 6. the custom element
// ===========================================================================
const Base = typeof HTMLElement !== 'undefined' ? HTMLElement : class {};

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
  }

  static getStubConfig() {
    return { entities: { recovery_latch: 'binary_sensor.example_latch', f4_button: 'button.example_stop' } };
  }

  setConfig(cfg) {
    const v = validateConfig(cfg);
    this._cfgErrors = v.ok ? null : v.errors;
    this._cfg = v.ok ? cfg : null;
    this._render();
  }

  set hass(h) {
    this._hass = h;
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
    this._render();
  }

  disconnectedCallback() {
    if (this._timer) { clearTimeout(this._timer); this._timer = null; }
  }

  _now() { return Date.now(); }

  _model() {
    const states = (this._hass && this._hass.states) || {};
    const tz = (this._hass && this._hass.config && this._hass.config.time_zone) || undefined;
    return deriveStatus(this._cfg, (id) => states[id], this._now(), { timeZone: tz });
  }

  _render() {
    if (!this._root) { if (this.attachShadow && !this._root) this.connectedCallback(); if (!this._root) return; }
    let body;
    if (!this._cfg) body = renderConfigError(this._cfgErrors || ['Not configured.']);
    else if (!this._hass) body = renderConfigError(['Waiting for Home Assistant.']);
    else {
      const m = this._model();
      const pend = this._pressedAt !== null && this._now() - this._pressedAt < F4_PENDING_MS && m.f4.state !== 'VERIFIED' && m.f4.state !== 'UNCONFIRMED';
      body = renderStatus(m, { title: this._cfg.title === undefined ? '' : this._cfg.title,
        f4PendingText: pend ? 'Stop sent. Waiting for the dongle to confirm.' : '' });
    }
    this._root.innerHTML = `<style>${STYLE}</style><ha-card>${body}</ha-card>`;
  }

  _onClick(ev) {
    if (!ev || ev.isTrusted !== true) return;
    const t = ev.target && ev.target.closest ? ev.target.closest('[data-act]') : null;
    if (!t || !t.dataset || t.dataset.act !== 'f4') return;
    this.pressF4();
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
