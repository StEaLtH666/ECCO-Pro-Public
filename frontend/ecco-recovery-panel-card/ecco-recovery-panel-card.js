/*
 * ECCO Recovery panel card (Geek, admin): the Universal Recovery Manager (URM) on one panel. State, the record of the
 * current or last episode, the journal, the readiness checks, the saved profile as the owner saved it, and the
 * operator controls: Restore saved profile, Re-activate, Accept, Set mode, the two END buttons and the lease recovery
 * tools. F4 STOP GRID CHARGING has its own region at the top and is never next to an END or RESTORE control.
 *
 * One dependency-free ES module: no build step, no npm packages, no network, no CDN, no web fonts, no images. Home
 * Assistant loads it as a JavaScript module resource; the node tests in ./test import the same file, so the pure core is
 * EXPORTED. Its one import-time side effect registers the custom element (guarded) and the picker entry.
 *
 * It sits NEXT TO the existing ecco-fallback-recovery-card (profile Review, Arm and Save, unchanged) on the Geek dashboard:
 * the old card owns saving the profile; this card owns recovery from it.
 *
 * What this card may do (and nothing else):
 *   - READ the contract's recovery, F4, profile and readiness entities from hass.states.
 *   - Call exactly these services, each ONLY from a trusted click (event.isTrusted), never from a timer, a render or a state
 *     change, and never retried by the card:
 *       button.press on the configured F4 button (one tap, no dialog);
 *       a confirmation first (the panel's own inline confirm, naming the event or generation), then: script.<name> for the
 *       four configured recovery scripts (restore_profile, reactivate, accept, set_mode with the field mode), and
 *       button.press on the two configured END buttons; the Gentle recovery tools: switch.turn_on of the configured arm,
 *       then button.press of Force restore original or Accept current state while the arm reads on.
 *   - The card never writes a register, never edits the saved profile and never toggles anything else. The firmware
 *     decides every request; a refused request is the firmware's answer, not an error of the card.
 *
 * Texts never advise END, Force, Accept, START or raising anything: they say what a control does, and what it does not.
 * Every entity id comes from the card configuration. No id is spelled in this file.
 *
 * Layout: 1 constants and configuration; 2 parsing; 3 text tables; 4 derivation; 5 renderers; 6 the custom element.
 */

// ===========================================================================
// 1. constants and configuration
// ===========================================================================
export const TAG = 'ecco-recovery-panel-card';
export const VERSION = '0.1.0';
export const DEFAULT_TITLE = 'Recovery';
export const MAX_TEXT = 200;
export const PENDING_MS = 30000;
export const DEBOUNCE_MS = 1500;

export const ENTITY_KEYS = Object.freeze([
  'recovery_state', 'recovery_required', 'recovery_reason', 'recovery_result', 'recovery_held_back', 'recovery_unresolved_fault',
  'recovery_fault_code', 'recovery_event_seq', 'recovery_event_epoch', 'recovery_step', 'recovery_mode', 'recovery_readiness',
  'recovery_ready', 'urm_ready', 'recovery_status', 'f4_state', 'f4_last_reason', 'f4_last_slots', 'f4_last_epoch', 'f4_button',
  'profile_state', 'profile_summary', 'profile_live_match', 'profile_targets', 'profile_normal_current', 'live_match',
  'last_event', 'counter_recoveries', 'counter_f4_runs', 'counter_unexplained_changes',
  'end_lease', 'end_keep_stopped', 'gentle_recovery_arm', 'gentle_force_restore', 'gentle_accept',
]);
export const SCRIPT_KEYS = Object.freeze(['restore_profile', 'reactivate', 'accept', 'set_mode']);
export const REQUIRED_KEYS = Object.freeze(['recovery_state', 'recovery_required', 'f4_button']);
const ID_RE = /^[a-z_]+\.[a-z0-9_]+$/;
const DOMAIN_OF = { f4_button: 'button', end_lease: 'button', end_keep_stopped: 'button', gentle_force_restore: 'button', gentle_accept: 'button', gentle_recovery_arm: 'switch' };

export function validateConfig(cfg) {
  const errors = [];
  if (!cfg || typeof cfg !== 'object') return { ok: false, errors: ['The card needs a configuration.'] };
  const e = cfg.entities;
  if (!e || typeof e !== 'object' || Array.isArray(e)) return { ok: false, errors: ['The card needs an entities mapping.'] };
  for (const k of REQUIRED_KEYS) if (typeof e[k] !== 'string' || !e[k]) errors.push(`entities.${k} is required.`);
  for (const [k, v] of Object.entries(e)) {
    if (!ENTITY_KEYS.includes(k)) errors.push(`entities.${k} is not a known key.`);
    else if (typeof v !== 'string' || !ID_RE.test(v)) errors.push(`entities.${k} must be an entity id.`);
    else if (DOMAIN_OF[k] && !v.startsWith(`${DOMAIN_OF[k]}.`)) errors.push(`entities.${k} must be a ${DOMAIN_OF[k]} entity.`);
  }
  const s = cfg.scripts;
  if (s !== undefined) {
    if (!s || typeof s !== 'object' || Array.isArray(s)) errors.push('scripts must be a mapping.');
    else {
      for (const [k, v] of Object.entries(s)) {
        if (!SCRIPT_KEYS.includes(k)) errors.push(`scripts.${k} is not a known key.`);
        else if (typeof v !== 'string' || !/^script\.[a-z0-9_]+$/.test(v)) errors.push(`scripts.${k} must be a script entity.`);
      }
    }
  }
  if (cfg.show_f4 !== undefined && typeof cfg.show_f4 !== 'boolean') errors.push('show_f4 must be true or false.');
  if (cfg.surface !== undefined && !['flat', 'dock', 'scene'].includes(cfg.surface)) errors.push('surface must be flat, dock or scene.');
  if (cfg.theme !== undefined && !['auto', 'light', 'dark'].includes(cfg.theme)) errors.push('theme must be auto, light or dark.');
  if (cfg.perf !== undefined && !['auto', 'low', 'full'].includes(cfg.perf)) errors.push('perf must be auto, low or full.');
  if (cfg.motion !== undefined && !['auto', 'off'].includes(cfg.motion)) errors.push('motion must be auto or off.');
  return { ok: errors.length === 0, errors };
}

// ===========================================================================
// 2. parsing
// ===========================================================================
export const DOWN = Object.freeze(['unknown', 'unavailable']);
export const esc = (s) =>
  String(s === null || s === undefined ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
export function clean(s, max = MAX_TEXT) {
  const t = String(s === null || s === undefined ? '' : s).replace(/[^\x20-\x7e]/g, ' ').replace(/\s+/g, ' ').trim();
  return t.length > max ? `${t.slice(0, max - 3)}...` : t;
}

export function readEntity(cfg, getState, key) {
  const id = cfg.entities && cfg.entities[key] ? cfg.entities[key] : null;
  if (!id) return { id: null, configured: false, missing: true, down: true, state: null, attrs: {}, on: false };
  const o = getState(id);
  if (!o || o.state === undefined || o.state === null) return { id, configured: true, missing: true, down: true, state: null, attrs: {}, on: false };
  const state = String(o.state);
  const down = DOWN.includes(state); // Home Assistant's own two words, exactly
  return { id, configured: true, missing: false, down, state, attrs: o.attributes || {}, on: !down && state === 'on' };
}

/**
 * Can a BUTTON entity be pressed? Yes unless it is missing or unavailable. Home Assistant reports a button that has never been
 * pressed as "unknown" (its state is the time of the last press), so unknown means "pressable, never pressed yet" and must NOT be
 * treated as down: STOP GRID CHARGING, both END buttons and the two Gentle recovery buttons are new entities that read unknown from
 * the flash until each is first pressed (review UI-01). Only for button entities; the arm SWITCH and every sensor keep the
 * unknown-is-unreadable rule.
 */
export function buttonAvailable(ent) {
  return !!ent && ent.configured === true && ent.missing !== true && ent.state !== 'unavailable';
}
/** The same rule on a raw state object (what hass.states[id] holds), for the press path. */
export function buttonStatePressable(o) {
  return !!o && o.state !== undefined && o.state !== null && String(o.state) !== 'unavailable';
}

/** "k=v;k=v" text -> {k: v}; unknown keys are kept and ignored by callers (contract 1.4). */
export function parseKv(s) {
  const out = {};
  if (typeof s !== 'string') return out;
  for (const part of s.split(';')) {
    const i = part.indexOf('=');
    if (i > 0) out[part.slice(0, i).trim()] = part.slice(i + 1).trim();
  }
  return out;
}
export const tokens = (s) => String(s || '').split(/[,;]/).map((t) => t.trim()).filter(Boolean);

/** "EV/1;seq=4;up=1234;k=F4;r=OWNER_STOP;x=VERIFIED;d=slots 1" -> fields, or null when it is not EV/1. */
export function parseEvent(s) {
  if (typeof s !== 'string' || !s.startsWith('EV/1')) return null;
  const f = parseKv(s.slice(4).replace(/^;/, ''));
  return { seq: f.seq || '', up: f.up || '', kind: f.k || '', reason: f.r || '', result: f.x || '', detail: f.d || '' };
}

/** "r230:NO_HEADROOM;s1src:CT_UNTRUSTED" -> [{key, reason}] ; NONE gives []. */
export function parseHeldBack(s) {
  if (typeof s !== 'string' || !s || s.toUpperCase() === 'NONE') return [];
  return s.split(';').map((p) => p.trim()).filter(Boolean).map((p) => {
    const i = p.indexOf(':');
    return i > 0 ? { key: p.slice(0, i), reason: p.slice(i + 1) } : { key: p, reason: '' };
  });
}

export function heldLabel(key) {
  const m = /^s([1-6])(src|pwr|soc)$/.exec(key);
  if (m) return `slot ${m[1]} ${{ src: 'grid source', pwr: 'power', soc: 'target SOC' }[m[2]]}`;
  if (key === 'r230') return 'grid charge current';
  if (key === 'r244') return 'export mode';
  return `setting ${clean(key, 24)}`;
}

export function parseTargets(s) {
  if (typeof s !== 'string') return null;
  const p = s.split(',').map((x) => x.trim());
  if (p.length !== 6) return null;
  const v = p.map((x) => (/^\d{1,3}$/.test(x) ? Number(x) : NaN));
  return v.every((n) => n >= 0 && n <= 100) ? v : null;
}

export function epochText(s, timeZone = 'UTC') {
  const n = Number(s);
  if (!Number.isFinite(n) || n <= 0) return 'clock was not trusted';
  const f = new Intl.DateTimeFormat('en-GB', { timeZone, day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
  return f.format(new Date(n * 1000));
}

// ===========================================================================
// 3. text tables
// ===========================================================================
export const STATE_TEXT = Object.freeze({
  NONE: 'No recovery is open. ECCO is idle and supervised.',
  PROTECTING: 'Stopping grid charging and ending the open operation. Nothing is being raised.',
  RESTORING: 'Putting your saved settings back, one safe step at a time.',
  PROTECTED: 'Stopped and made safe. Your saved settings have not been put back yet.',
  PROTECTIVE_HOLD: 'A fault is unresolved: something is held back. The inverter stays in the protected state.',
  RECOVERED: 'Your saved settings are back and verified. The latch stays on until you re-activate.',
});
export const RESULT_TEXT = Object.freeze({
  NONE: 'No result yet.',
  PREEMPTED_ONLY: 'Stopped and ended; no profile was applied.',
  PREEMPTED_NO_PROFILE: 'Stopped and ended; there is no saved profile to restore.',
  ALREADY_AT_PROFILE: 'The inverter already matched the saved profile.',
  APPLIED_VERIFIED: 'Restored and verified by a fresh read.',
  BLOCKED_LEASE_RESTORE_LOCKED: 'Blocked: a lease restore is locked.',
  BLOCKED_MARKER_DIVERGENCE: 'Blocked: the lease marker and the live state disagree.',
  BLOCKED_PROFILE_UNAVAILABLE: 'Blocked: the saved profile cannot be used.',
  BLOCKED_CONTEXT_MISMATCH: 'Blocked: a context setting differs from the saved profile.',
  BLOCKED_LIVE_OUT_OF_DOMAIN: 'Blocked: a live value is outside the safe range.',
  BLOCKED_SITE_CEILING: 'Blocked: the site import ceiling.',
  BLOCKED_APPLY_FAILED: 'Blocked: a write could not be confirmed.',
  PROTECTED_ONLY_BLOCKED_RAISE: 'Protected only: raising settings is not enabled in this mode.',
  PROTECTED_COMPLETE: 'Protected; the restore is complete as far as it is safe.',
  PROTECTED_PARTIAL: 'Protected; part of the restore is held back.',
  BLOCKED_HEADROOM: 'Held: there is no import headroom for the next step.',
  BLOCKED_CT: 'Held: the grid measurement is not trusted.',
  BLOCKED_PROTECT_UNCONFIRMED: 'Blocked: the stop could not be confirmed.',
  BLOCKED_DUAL_OBLIGATION: 'Blocked: two open operations at once.',
  DURABLE_LOST: 'The durable record was lost; no restore writes were made.',
  ACCEPTED_BY_OWNER: 'Accepted as it is by you; the saved profile was NOT restored.',
});
export const REASON_TEXT = Object.freeze({
  NONE: 'none', SUPERVISION_LOST: 'Home Assistant was silent for 5 minutes', OPERATOR_APPLY: 'you asked for a restore',
  BOOT_OPEN_OBLIGATION: 'the dongle restarted with an operation open', PLAN_LOST: 'the plan was lost', SAFETY_TRIP: 'a safety trip',
  OWNER_STOP: 'you pressed STOP GRID CHARGING', OWNER_RESTORE: 'you asked for a restore', GRID_LOSS: 'the grid was lost',
  PROTECTION_DATA_UNTRUSTED: 'the grid measurement was not trusted', OWNER_END_KEEP: 'you ended the lease and kept the grid stopped',
  BREACH_AT_FLOOR: 'the import limit was exceeded at the lowest current', HA_HAZARD: 'Home Assistant raised a hazard',
  RUNNER_HAZARD: 'the commissioning runner raised a hazard', TARGET_REACHED: 'the target was reached (planned)', WINDOW_END: 'the window ended (planned)',
});
export const PLANNED_REASONS = Object.freeze(['TARGET_REACHED', 'WINDOW_END']);
export const MODE_TEXT = Object.freeze({
  PROTECT_ONLY: 'PROTECT ONLY: stops and makes safe; restoring runs only when you ask.',
  FULL: 'FULL: restoring runs by itself, every raise through the safety gate.',
});
/** The dongle's own readiness tokens (FW-031 of the entity contract), in the contract's order; a test compares this list with the contract. */
export const READINESS_CHECKS = Object.freeze([
  ['SUPERVISION_NOT_STABLE', 'Supervision steady for 10 minutes'],
  ['PROFILE_NOT_VALID', 'Saved profile valid'],
  ['PROFILE_GENERATION_CHANGED', 'Profile generation unchanged'],
  ['RESULT_NOT_VERIFIED', 'Restore verified (or live state matches)'],
  ['OBLIGATION_OPEN', 'No operation still open'],
  ['UNEXPLAINED_CHANGE', 'No unexplained change since the episode began'],
  ['CT_NOT_FRESH', 'Grid measurement fresh'],
  ['CLOCK_NOT_TRUSTED', 'Clock trusted'],
  ['GRID_DISCONNECTED', 'Grid connected'],
  ['PROTECTION_UNTRUSTED', 'Protection data trusted'],
]);
/** One plain sentence for a failing check that clears by itself (VC-12 / F9): the dongle believes the live settings again only after two configuration reads after any change ECCO made. */
export const READINESS_HINTS = Object.freeze({
  RESULT_NOT_VERIFIED: 'The dongle is checking the inverter again. This usually clears within one to two minutes after a stop or a restore.',
  // UI5 (L7 C6): the recovery record is stamped with the profile generation only when a recovery begins, so a profile saved afterwards differs until the next one. Shown only while nothing is latched.
  PROFILE_GENERATION_CHANGED: 'You saved a newer profile after the last recovery. This clears itself when the next recovery starts. Nothing to do.',
});
/** The readiness hints that are only true while nothing is latched (with a recovery open the same failing check can block re-activation, so it gets no "nothing to do"). */
export const IDLE_ONLY_HINTS = Object.freeze(['PROFILE_GENERATION_CHANGED']);
/** The head line of the readiness fold while no recovery is open: the checks are for re-activation only. */
export const READINESS_IDLE_TEXT = 'Re-activation checks apply only while a recovery is open.';
export const PROFILE_STATE_TEXT = Object.freeze({
  NOT_CAPTURED: 'No profile saved yet', VALID: 'Saved and valid', INVALIDATED: 'Invalidated', CORRUPT: 'Corrupt', CORRUPT_DOMAIN: 'Corrupt (out of range)',
  UNREADABLE: 'Cannot be read', PROFILE_LOST: 'Lost', SAVE_UNCONFIRMED: 'Save not confirmed', PROFILE_STALE: 'Old format: save it again',
});
export const MATCH_TEXT = Object.freeze({
  MATCH: 'Inverter matches the saved profile', DRIFT: 'Inverter differs from the saved profile', CONTEXT: 'A context setting differs', EXPORT: 'Export mode differs',
  OUT_OF_DOMAIN: 'A live value is out of range', PAUSED: 'Comparison paused', PAUSED_IO: 'Comparison paused (inverter busy)', UNKNOWN: 'Not compared yet',
});
export const F4_STATE_TEXT = Object.freeze({
  NONE: 'No stop in progress', PENDING: 'Stop in progress, confirming', VERIFIED: 'Last stop confirmed (two clear reads)', UNCONFIRMED: 'Last stop NOT confirmed, retrying',
});
export const gloss = (table, token, fallback) => (token && Object.prototype.hasOwnProperty.call(table, token) ? table[token] : fallback);

/** Every operator control: what it does, what it does not, and the sentence of its confirmation. */
export const ACTIONS = Object.freeze({
  restore: { label: 'Restore saved profile', kind: 'script', script: 'restore_profile',
    does: 'Puts your saved settings back, one safe step at a time, restrictive steps first and every raise through the safety gate.',
    doesNot: 'It never writes over the saved profile and never writes protection limits.' },
  reactivate: { label: 'Re-activate ECCO', kind: 'script', script: 'reactivate',
    does: 'Clears the latch so automation can resume. The firmware refuses unless every readiness check passes.',
    doesNot: 'It does not restore anything.' },
  accept: { label: 'Accept the inverter as it is', kind: 'script', script: 'accept',
    does: 'Keeps the inverter exactly as it is now and clears the latch.',
    doesNot: 'It does NOT restore your saved profile. The live match stays off, so Gentle stays not ready until you save a new profile or fix the settings.' },
  mode_full: { label: 'Set mode FULL', kind: 'script', script: 'set_mode', fields: { mode: 'FULL' },
    does: 'Lets recovery put your saved settings back by itself, every raise through the safety gate.',
    doesNot: 'Use it only after a supervised recovery test. It never writes protection limits.' },
  mode_protect: { label: 'Set mode PROTECT ONLY', kind: 'script', script: 'set_mode', fields: { mode: 'PROTECT_ONLY' },
    does: 'Recovery stops and makes safe, and restores only when you press Restore.', doesNot: 'It changes no inverter setting.' },
  end_lease: { label: 'End lease (restore normal current when safe)', kind: 'button', entity: 'end_lease',
    does: 'An orderly end: the normal charge current is written back only when the safety gate allows it.',
    doesNot: 'It is NOT an emergency stop (use STOP GRID CHARGING for that) and it never re-ticks a grid source.' },
  end_keep: { label: 'End and keep grid stopped', kind: 'button', entity: 'end_keep_stopped',
    does: 'Stops grid charging first and waits for it to be confirmed, then puts the normal current back as a neutral step. The recovery latch is set.',
    doesNot: 'It does not start any charge.' },
  gentle_arm: { label: 'Arm the Gentle recovery tools (60 s)', kind: 'switch_on', entity: 'gentle_recovery_arm',
    does: 'Switches the arm on for 60 seconds. Nothing is written by arming.', doesNot: 'The arm switches itself off after 60 seconds.' },
  gentle_force: { label: 'Put the original charging current back (Gentle)', kind: 'button', entity: 'gentle_force_restore', needsArm: true,
    does: 'Asks the dongle to write the original charge current back. The dongle refuses and runs the stop if a Grid source is ticked.',
    doesNot: 'It never re-ticks a grid source.' },
  gentle_accept: { label: 'Keep the current state and close the Gentle session', kind: 'button', entity: 'gentle_accept', needsArm: true,
    does: 'Keeps the current state and closes the Gentle lease. Refused while any Grid source is set unless the stop ran first.',
    doesNot: 'It never re-ticks a grid source.' },
});

// ===========================================================================
// 4. derivation
// ===========================================================================
export function deriveRecovery(cfg, getState, nowMs, opts = {}) {
  const tz = opts.timeZone || 'UTC';
  const E = {};
  for (const k of ENTITY_KEYS) E[k] = readEntity(cfg, getState, k);
  const up = (k) => (E[k].configured && !E[k].down ? E[k].state : null);
  const upU = (k) => { const v = up(k); return v === null ? null : v.toUpperCase(); };

  const latchDown = E.recovery_required.down;
  const latched = E.recovery_required.on || latchDown;
  const state = upU('recovery_state');
  const stateText = state ? gloss(STATE_TEXT, state, `State ${clean(state, 30)}.`) : 'The recovery state cannot be read.';
  let level = 'unknown';
  if (state === 'NONE' && !latched) level = 'clear';
  else if (state === 'PROTECTIVE_HOLD') level = 'fault';
  else if (state === 'PROTECTING' || state === 'RESTORING') level = 'active';
  else if (state === 'PROTECTED' || state === 'RECOVERED') level = 'hold';
  else if (latched) level = 'hold';
  if (E.recovery_unresolved_fault.on) level = 'fault';

  const heldRaw = up('recovery_held_back');
  const held = parseHeldBack(heldRaw).map((h) => ({ key: h.key, label: heldLabel(h.key), reason: h.reason, reasonText: h.reason ? h.reason.toLowerCase().replace(/^r_/, '').replace(/_/g, ' ') : '' }));
  const result = upU('recovery_result');
  const reason = upU('recovery_reason');
  const mode = upU('recovery_mode');
  const seqRaw = up('recovery_event_seq');
  const seq = seqRaw !== null && /^\d+$/.test(seqRaw) ? Number(seqRaw) : null;

  // readiness (the firmware evaluates it; the card only lists it)
  const rdRaw = up('recovery_readiness');
  const rdTokens = rdRaw === null ? null : tokens(rdRaw).filter((t) => t.toUpperCase() !== 'READY').map((t) => t.toUpperCase());
  const rdOk = rdRaw !== null && rdRaw.toUpperCase() === 'READY';
  const checks = READINESS_CHECKS.map(([token, label]) => ({
    token, label, state: rdRaw === null ? 'unknown' : rdOk ? 'pass' : rdTokens.includes(token) ? 'fail' : 'pass',
  }));
  const extra = rdTokens ? rdTokens.filter((t) => !READINESS_CHECKS.some(([k]) => k === t)) : [];
  const hints = checks.filter((c) => c.state === 'fail' && Object.prototype.hasOwnProperty.call(READINESS_HINTS, c.token) && !(IDLE_ONLY_HINTS.includes(c.token) && latched)).map((c) => READINESS_HINTS[c.token]);

  // profile
  const sum = parseKv(up('profile_summary') || '');
  const lm = parseKv(up('profile_live_match') || '');
  const generation = /^\d+$/.test(sum.g || '') ? Number(sum.g) : null;
  const profile = {
    state: upU('profile_state'),
    stateText: upU('profile_state') ? gloss(PROFILE_STATE_TEXT, upU('profile_state'), `State ${clean(upU('profile_state'), 30)}`) : 'Profile state cannot be read',
    valid: upU('profile_state') === 'VALID', generation, saves: sum.sv || '', idShort: (sum.id || '').slice(0, 8),
    match: lm.m ? lm.m.toUpperCase() : null, unexplained: lm.u || '', compareAgeS: lm.t || '',
    matchText: lm.m ? gloss(MATCH_TEXT, lm.m.toUpperCase(), `Match state ${clean(lm.m, 30)}`) : 'Not compared yet',
    liveMatchOn: E.live_match.on, targets: parseTargets(up('profile_targets')),
    normalA: Number.isFinite(Number(up('profile_normal_current'))) && up('profile_normal_current') !== null ? Number(up('profile_normal_current')) : null,
  };

  // journal
  const ev = parseEvent(up('last_event'));
  const f4Reason = upU('f4_last_reason');
  const f4State = upU('f4_state');
  const journal = {
    event: ev, f4: {
      state: f4State, stateText: f4State ? gloss(F4_STATE_TEXT, f4State, `Stop state ${clean(f4State, 30)}`) : 'Stop state cannot be read',
      reason: f4Reason, reasonText: f4Reason ? gloss(REASON_TEXT, f4Reason, clean(f4Reason, 40)) : '',
      planned: f4Reason && f4Reason !== 'NONE' ? PLANNED_REASONS.includes(f4Reason) : null, slots: up('f4_last_slots'),
      epochText: up('f4_last_epoch') !== null ? epochText(up('f4_last_epoch'), tz) : '',
    },
    counters: ['counter_recoveries', 'counter_f4_runs', 'counter_unexplained_changes'].filter((k) => E[k].configured)
      .map((k) => ({ key: k, label: { counter_recoveries: 'Recoveries', counter_f4_runs: 'F4 runs', counter_unexplained_changes: 'Unexplained changes' }[k], value: up(k) === null ? 'cannot read' : up(k) })),
  };

  const model = {
    latched, latchDown, level, state, stateText, mode, modeText: mode ? gloss(MODE_TEXT, mode, `Mode ${clean(mode, 30)}`) : 'Mode cannot be read',
    reason, reasonText: reason ? gloss(REASON_TEXT, reason, clean(reason, 40)) : '', result, resultText: result ? gloss(RESULT_TEXT, result, `Result ${clean(result, 40)}`) : '',
    held, fault: upU('recovery_fault_code'), unresolved: E.recovery_unresolved_fault.on, seq,
    started: up('recovery_event_epoch') !== null ? epochText(up('recovery_event_epoch'), tz) : '',
    step: up('recovery_step') ? clean(up('recovery_step')) : '', status: up('recovery_status') ? clean(up('recovery_status')) : '',
    readiness: { ok: rdOk, known: rdRaw !== null, failing: rdTokens || [], checks, extra, hints, ready: E.recovery_ready.on, urmReady: E.urm_ready.on, urmReadyKnown: !E.urm_ready.down },
    profile, journal,
    f4: { enabled: buttonAvailable(E.f4_button) },
  };
  model.actions = deriveActions(cfg, E, model);
  return model;
}

export function deriveActions(cfg, E, m) {
  const scripts = cfg.scripts || {};
  const a = {};
  const mk = (id, enabled, why, phrase) => { a[id] = { id, ...ACTIONS[id], enabled: !!enabled, why: enabled ? '' : why, phrase: phrase || '' }; };
  const hasScript = (k) => typeof scripts[k] === 'string';
  mk('restore', hasScript('restore_profile') && m.profile.valid && m.profile.generation !== null,
    !hasScript('restore_profile') ? 'The restore script is not configured.' : !m.profile.valid ? 'There is no valid saved profile.' : 'The profile generation cannot be read.',
    m.profile.generation !== null ? `Restore the saved profile (generation ${m.profile.generation})` : '');
  mk('reactivate', hasScript('reactivate') && m.latched && E.recovery_ready.on,
    !hasScript('reactivate') ? 'The re-activate script is not configured.' : !m.latched ? 'Nothing is latched.' : m.readiness.failing.length ? `Not ready: ${m.readiness.failing.slice(0, 3).join(', ')}.` : 'The firmware does not report ready yet.',
    m.seq !== null ? `Re-activate after event ${m.seq}` : '');
  mk('accept', hasScript('accept') && m.latched && m.seq !== null, !hasScript('accept') ? 'The accept script is not configured.' : !m.latched ? 'Nothing is latched.' : 'The event number cannot be read.',
    m.seq !== null ? `Accept the inverter as it is after event ${m.seq}` : '');
  mk('mode_full', hasScript('set_mode') && m.mode !== 'FULL', !hasScript('set_mode') ? 'The set-mode script is not configured.' : 'Already FULL.', 'Set recovery mode FULL');
  mk('mode_protect', hasScript('set_mode') && m.mode !== 'PROTECT_ONLY', !hasScript('set_mode') ? 'The set-mode script is not configured.' : 'Already PROTECT ONLY.', 'Set recovery mode PROTECT ONLY');
  mk('end_lease', buttonAvailable(E.end_lease), 'The END button is not available.', 'End the lease and restore normal current when safe');
  mk('end_keep', buttonAvailable(E.end_keep_stopped), 'The button is not available.', 'End the lease and keep grid charging stopped');
  const armOn = E.gentle_recovery_arm.on;
  mk('gentle_arm', E.gentle_recovery_arm.configured && !E.gentle_recovery_arm.down && !armOn, !E.gentle_recovery_arm.configured ? 'The arm switch is not configured.' : E.gentle_recovery_arm.down ? 'The arm switch is not available.' : 'Already armed.', 'Arm the Gentle recovery tools for 60 seconds');
  mk('gentle_force', buttonAvailable(E.gentle_force_restore) && armOn, !armOn ? 'Arm first (the arm lasts 60 seconds).' : 'The button is not available.', 'Put the original charging current back (Gentle)');
  mk('gentle_accept', buttonAvailable(E.gentle_accept) && armOn, !armOn ? 'Arm first (the arm lasts 60 seconds).' : 'The button is not available.', 'Keep the current state and close the Gentle session');
  return a;
}

/** The ONE place that turns a confirmed action into a service call spec; pure and tested. */
export function serviceFor(cfg, action) {
  const def = ACTIONS[action];
  if (!def) return null;
  if (def.kind === 'script') {
    const id = (cfg.scripts || {})[def.script];
    if (typeof id !== 'string' || !id.startsWith('script.')) return null;
    return { domain: 'script', service: id.slice('script.'.length), data: { ...(def.fields || {}) } };
  }
  const id = cfg.entities[def.entity];
  if (!id) return null;
  if (def.kind === 'button') return { domain: 'button', service: 'press', data: { entity_id: id } };
  if (def.kind === 'switch_on') return { domain: 'switch', service: 'turn_on', data: { entity_id: id } };
  return null;
}

// ===========================================================================
// 5. renderers (pure strings)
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
.ecco-scope{display:block}
.card{display:grid;gap:var(--ecco-s-4);align-content:start;min-width:0}
.top{display:grid;gap:var(--ecco-s-3);min-width:0}
@container (min-width:640px){.top{grid-template-columns:minmax(0,1fr) minmax(250px,320px);align-items:stretch}}
.hero{min-width:0}
.title{margin:0}
.state{display:inline-flex;align-items:center;margin-top:var(--ecco-s-2);min-height:28px;padding:3px 14px;border-radius:var(--ecco-r-chip);border:1px solid var(--ecco-a-line);background:var(--ecco-a-soft);color:var(--ecco-a-ink);font-size:var(--ecco-fs-sm);font-weight:var(--ecco-fw-brand);letter-spacing:.06em;overflow-wrap:anywhere}
.line{margin-top:var(--ecco-s-2);font-size:var(--ecco-fs-md);line-height:var(--ecco-lh-snug);font-weight:var(--ecco-fw-strong)}
.sub{margin-top:var(--ecco-s-1);font-size:var(--ecco-fs-sm);line-height:var(--ecco-lh-body);color:var(--ecco-text-2)}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:var(--ecco-s-2)}
.chip{display:inline-flex;align-items:center;min-height:28px;padding:3px 12px;border-radius:var(--ecco-r-chip);border:1px solid var(--ecco-border);background:var(--ecco-tile);font-size:var(--ecco-fs-caption);font-weight:var(--ecco-fw-label);line-height:1.25}
.chip.good{border-color:var(--ecco-ok-line);background:var(--ecco-ok-soft);color:var(--ecco-ok-ink)}
.chip.warn{border-color:var(--ecco-warn-line);background:var(--ecco-warn-soft);color:var(--ecco-warn-ink)}
.chip.bad{border-color:var(--ecco-alert-line);background:var(--ecco-alert-soft);color:var(--ecco-alert-ink)}
.emerg{align-content:center;min-width:0}
.emerg.ecco-emergency{grid-template-columns:minmax(0,1fr)}
.top.solo{grid-template-columns:minmax(0,1fr)}
.emerg .ecco-emergency__txt{display:grid;gap:var(--ecco-s-2);min-width:0}
button.f4btn{min-height:56px;width:100%;padding:12px 18px}
.ecco-scope .ecco-btn--emergency{color:var(--ecco-on-solid)}
.sect{min-width:0}
.sect>h3,.ecco-sec__h{margin:0 0 var(--ecco-s-2)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:var(--ecco-s-2)}
.kv{padding:var(--ecco-s-2) var(--ecco-s-3);border-radius:var(--ecco-r-field);background:var(--ecco-tile);border:1px solid var(--ecco-border)}
.kv span{display:block;font-size:var(--ecco-fs-eyebrow);letter-spacing:var(--ecco-ls-eyebrow);text-transform:uppercase;color:var(--ecco-text-2)}
.kv b{display:block;margin-top:2px;font-size:var(--ecco-fs-base);overflow-wrap:anywhere}
.held{margin-top:var(--ecco-s-2)}
.held ul,ul.held{margin:var(--ecco-s-1) 0 0;padding-left:20px;font-size:var(--ecco-fs-sm)}
.checks{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:4px var(--ecco-s-3)}
.checks li{font-size:var(--ecco-fs-sm);display:flex;gap:var(--ecco-s-2);align-items:baseline}
.checks .mk{width:18px;text-align:center;font-weight:var(--ecco-fw-brand)}
.pass .mk{color:var(--ecco-ok-ink)}
.fail .mk,.fail{color:var(--ecco-alert-ink)}
.unknown .mk{color:var(--ecco-neutral-ink)}
.slots{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
@container (min-width:520px){.slots{grid-template-columns:repeat(6,minmax(0,1fr))}}
.slot{padding:6px;border-radius:var(--ecco-r-field);background:var(--ecco-tile);border:1px solid var(--ecco-border);text-align:center;font-size:var(--ecco-fs-caption)}
.slot b{display:block;font-size:var(--ecco-fs-md)}
.ctl{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:var(--ecco-s-2)}
button.act{display:block;width:100%;min-width:0;overflow-wrap:anywhere;text-align:left;padding:10px var(--ecco-s-3);border-radius:var(--ecco-r-tile);border:1px solid var(--ecco-border-strong);background:var(--ecco-panel-2);color:var(--ecco-text);min-height:44px;cursor:pointer}
button.act:hover:not([disabled]){border-color:var(--ecco-a-line);background:var(--ecco-a-soft)}
button.act b{display:block;font-size:var(--ecco-fs-base)}
button.act small{display:block;font-size:var(--ecco-fs-caption);color:var(--ecco-text-2);margin-top:2px;line-height:1.35}
button[disabled]{opacity:.55;cursor:not-allowed}
button.act[disabled]{opacity:1;border-style:dashed;background:var(--ecco-tile);cursor:not-allowed}
button.act[disabled] small{color:var(--ecco-text-2)}
.confirm{margin-top:var(--ecco-s-3);padding:var(--ecco-s-3);border-radius:var(--ecco-r-sub);border:2px solid var(--ecco-warn);background:var(--ecco-warn-soft)}
.confirm p{margin:4px 0;font-size:var(--ecco-fs-sm);line-height:1.45}
.confirm .row{display:flex;gap:var(--ecco-s-2);margin-top:var(--ecco-s-2);flex-wrap:wrap}
button.go{padding:10px var(--ecco-s-4);border-radius:var(--ecco-r-tile);border:2px solid var(--ecco-warn);background:var(--ecco-warn);color:var(--ecco-on-solid);font-weight:var(--ecco-fw-brand);min-height:44px;cursor:pointer}
button.no{padding:10px var(--ecco-s-4);border-radius:var(--ecco-r-tile);border:1px solid var(--ecco-border-strong);background:transparent;color:var(--ecco-text);min-height:44px;cursor:pointer}
.pending{margin-top:var(--ecco-s-2);font-size:var(--ecco-fs-sm);color:var(--ecco-info-ink)}
.ev{font-size:var(--ecco-fs-sm);line-height:1.5;margin-bottom:var(--ecco-s-1)}
.cfgerr{margin:0;padding:var(--ecco-s-3) var(--ecco-s-4);border-radius:var(--ecco-r-sub);border:1px solid var(--ecco-warn-line);background:var(--ecco-warn-soft);color:var(--ecco-warn-ink);font-size:var(--ecco-fs-sm)}
.fold-h{display:flex;flex-direction:column;min-width:0}
.fold-h b{font-size:var(--ecco-fs-sm);font-weight:var(--ecco-fw-strong)}
.fold-h small{font-size:var(--ecco-fs-caption);font-weight:var(--ecco-fw-body);color:var(--ecco-text-2);overflow-wrap:anywhere}
details.ecco-details>summary::after{content:"";flex:none;width:8px;height:8px;border-right:2px solid var(--ecco-text-2);border-bottom:2px solid var(--ecco-text-2);transform:rotate(-45deg);transition:transform var(--ecco-dur) ease}
details.ecco-details[open]>summary::after{transform:rotate(45deg)}
/* Chromium puts the content of a details element inside ::details-content, which is content-box, and the design reset (box-sizing: inherit) hands that down: the fold body states border-box itself */
details.ecco-details>.ecco-details__body{box-sizing:border-box;padding-top:var(--ecco-s-1)}
details.lease{margin-top:var(--ecco-s-3)}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
`;
export const STYLE = `${DESIGN_CSS}\n${CARD_CSS}`;

const TONE = Object.freeze({ clear: 'ecco-t-ok', active: 'ecco-t-info', hold: 'ecco-t-warn', fault: 'ecco-t-alert', unknown: 'ecco-t-neutral' });
const chip = (tone, text) => `<span class="chip ${esc(tone)}">${esc(text)}</span>`;
const kv = (label, value) => `<div class="kv"><span>${esc(label)}</span><b>${esc(value)}</b></div>`;

/** A folded section. `auto` is the card's own decision (open on a latch, a held-back item or an unresolved fault); a fold the user has toggled keeps the user's choice. */
function fold(key, title, brief, inner, ui, auto, cls = '') {
  const mine = ui && ui.open && Object.prototype.hasOwnProperty.call(ui.open, key) ? ui.open[key] : null;
  const open = mine === null ? auto : mine;
  return `<details class="ecco-details sect${cls ? ` ${cls}` : ''}" data-part="${key}" data-fold="${key}"${open ? ' open' : ''}><summary><span class="fold-h"><b>${esc(title)}</b>${brief ? `<small>${esc(brief)}</small>` : ''}</span></summary><div class="ecco-details__body">${inner}</div></details>`;
}

export function renderEmergency(m, ui = {}) {
  const dis = m.f4.enabled ? '' : ' disabled aria-disabled="true"';
  const pend = ui.f4Pending ? `<span role="status">Stop sent. Waiting for the dongle to confirm.</span>` : '';
  return `<div class="emerg ecco-emergency" data-part="emergency" role="group" aria-label="Emergency stop"><div class="ecco-emergency__txt"><p class="ecco-emergency__label">Emergency stop</p>`
    + `<p class="ecco-emergency__why">Stops grid charging only; it changes nothing else. ${esc(m.journal.f4.stateText)}.</p>${pend}</div>`
    + `<div class="ecco-emergency__ctl"><button class="f4btn ecco-btn ecco-btn--emergency" type="button" data-act="f4"${dis}>STOP GRID CHARGING</button></div></div>`;
}

export function renderHero(m, ui = {}) {
  const chips = [];
  chips.push(m.latched ? chip('bad', m.latchDown ? 'Latch unreadable (treated as latched)' : 'Latch ON') : chip('good', 'Latch off'));
  chips.push(chip(m.mode === 'FULL' ? 'warn' : 'good', `Mode ${m.mode ? m.mode.replace('_', ' ') : 'unknown'}`));
  if (m.readiness.urmReadyKnown) chips.push(chip(m.readiness.urmReady ? 'good' : 'warn', m.readiness.urmReady ? 'Safety recovery ready' : 'Safety recovery NOT ready'));
  if (m.unresolved) chips.push(chip('bad', 'Unresolved fault'));
  const status = m.status ? `<div class="sub">${esc(m.status)}</div>` : '';
  const step = m.step ? `<div class="sub" data-part="step">${esc(m.step)}</div>` : '';
  return `<div class="hero"><p class="ecco-eyebrow title">${esc(ui.title || DEFAULT_TITLE)}</p><div class="state" data-part="state">${esc(m.state || 'UNKNOWN')}</div>`
    + `<div class="line">${esc(m.stateText)}</div>${status}${step}<div class="chips">${chips.join('')}</div><div class="sub">${esc(m.modeText)}</div></div>`;
}

/** The record, journal and readiness folds open by themselves while a latch is set, something is held back or a fault is unresolved (UI_SPEC 4.3). */
export const attentionOpen = (m) => !!(m.latched || m.unresolved || (m.held && m.held.length));

export function renderRecord(m, ui = {}) {
  const cells = [kv('Event', m.seq === null ? 'not readable' : `#${m.seq}`), kv('Started', m.started || 'not readable'),
    kv('Reason', m.reason && m.reason !== 'NONE' ? `${m.reason}: ${m.reasonText}` : 'none'), kv('Result', m.result ? `${m.result}: ${m.resultText}` : 'not readable')];
  if (m.fault && m.fault !== 'NONE') cells.push(kv('Fault code', m.fault));
  const held = m.held.length
    ? `<div class="sub held"><b>Held back, not restored:</b></div><ul data-part="held">${m.held.map((h) => `<li>${esc(h.label)}${h.reasonText ? `: ${esc(h.reasonText)}` : ''}</li>`).join('')}</ul>`
    : `<div class="sub held" data-part="held">Nothing is held back.</div>`;
  const brief = m.seq === null ? 'Event not readable' : `Event #${m.seq}${m.held.length ? `, ${m.held.length} held back` : ''}`;
  return fold('record', 'Record', brief, `<div class="grid">${cells.join('')}</div>${held}`, ui, attentionOpen(m));
}

export function renderJournal(m, ui = {}) {
  const j = m.journal;
  const ev = j.event
    ? `<div class="ev" data-part="event">Last safety event: <b>${esc(j.event.kind || 'unknown')}</b>${j.event.reason ? `, reason ${esc(j.event.reason)}` : ''}${j.event.result ? `, result ${esc(j.event.result)}` : ''}${j.event.detail ? ` (${esc(clean(j.event.detail, 80))})` : ''}${j.event.seq ? `, number ${esc(j.event.seq)}` : ''}.</div>`
    : '<div class="ev" data-part="event">No safety event line has been published.</div>';
  const f4 = j.f4.reason && j.f4.reason !== 'NONE'
    ? `<div class="ev">Last stop: ${esc(j.f4.reasonText)} (${j.f4.planned ? 'planned' : 'emergency'}), slots ${esc(j.f4.slots || 'none')}, ${esc(j.f4.epochText)}.</div>`
    : '<div class="ev">No stop has been recorded.</div>';
  const counters = j.counters.length ? `<div class="chips">${j.counters.map((c) => chip('', `${c.label}: ${c.value}`)).join('')}</div>` : '';
  return fold('journal', 'Journal', 'Last safety event, last stop and counters', `${ev}${f4}${counters}`, ui, attentionOpen(m));
}

export function renderReadiness(m, ui = {}) {
  const r = m.readiness;
  const idle = m.level === 'clear';
  const head = !r.known ? 'Readiness cannot be read.' : idle ? READINESS_IDLE_TEXT : r.ok ? 'Every re-activation check passes.' : `${r.failing.length} check${r.failing.length === 1 ? '' : 's'} failing.`;
  const mark = { pass: '&#10003;', fail: '&#10007;', unknown: '?' };
  const rows = r.checks.map((c) => `<li class="${c.state}"><span class="mk">${mark[c.state]}</span><span>${esc(c.label)}</span></li>`).join('');
  const hints = (r.hints || []).map((t) => `<div class="sub" data-part="readiness-hint">${esc(t)}</div>`).join('');
  const extra = r.extra.length ? `<div class="sub">Other failing checks: ${esc(r.extra.map((t) => clean(t, 40)).join(', '))}.</div>` : '';
  return fold('readiness', 'Re-activation readiness', head, `<ul class="checks">${rows}</ul>${hints}${extra}`, ui, attentionOpen(m) && !r.ok);
}

export function renderProfile(m, ui = {}) {
  const p = m.profile;
  const slots = p.targets ? `<div class="slots" data-part="targets">${p.targets.map((t, i) => `<div class="slot">Slot ${i + 1}<b>${t}%</b></div>`).join('')}</div>`
    + '<div class="sub">Your saved targets, shown exactly as saved. They are never replaced by defaults.</div>' : '<div class="sub">Saved targets cannot be read.</div>';
  const cells = [kv('Profile', p.stateText), kv('Generation', p.generation === null ? 'not readable' : `${p.generation}${p.saves ? ` (saved ${p.saves} times)` : ''}`),
    kv('Normal charge current', p.normalA === null ? 'not readable' : `${p.normalA} A`), kv('Live match', p.matchText + (p.unexplained && p.unexplained !== '0' ? `; ${p.unexplained} unexplained change(s)` : ''))];
  const brief = p.generation === null ? p.stateText : `${p.stateText}, generation ${p.generation}`;
  return fold('profile', 'Saved profile', brief, `<div class="grid">${cells.join('')}</div><div class="slotwrap">${slots}</div>`
    + '<div class="sub">Review and save a new profile on the Saved profile card below.</div>', ui, !p.valid);
}

export function renderControls(m, ui = {}) {
  const order = ['restore', 'reactivate', 'accept', 'mode_full', 'mode_protect', 'end_lease', 'end_keep'];
  const gentle = ['gentle_arm', 'gentle_force', 'gentle_accept'];
  const btn = (id) => {
    const a = m.actions[id];
    const dis = a.enabled ? '' : ' disabled aria-disabled="true"';
    return `<button class="act ecco-btn" type="button" data-act="ask" data-id="${id}"${dis}><b>${esc(a.label)}</b><small>${esc(a.enabled ? a.does : a.why)}</small></button>`;
  };
  const confirm = ui.confirm && m.actions[ui.confirm] ? renderConfirm(m.actions[ui.confirm]) : '';
  const pend = ui.pending ? `<div class="pending" role="status">${esc(ui.pending)}</div>` : '';
  const armed = !!(m.actions.gentle_force && m.actions.gentle_force.enabled) || !!(m.actions.gentle_accept && m.actions.gentle_accept.enabled);
  const lease = fold('lease', 'Lease recovery tools (rarely needed)', 'The arm lasts 60 seconds. Each tool is named by what it does to the inverter.', `<div class="ctl">${gentle.map(btn).join('')}</div>`, ui, armed, 'lease');
  return `<div class="sect" data-part="controls"><h3 class="ecco-sec__h">Recovery controls (administrator)</h3><div class="ctl">${order.map(btn).join('')}</div>${confirm}${pend}${lease}</div>`;
}

export function renderConfirm(a) {
  return `<div class="confirm" data-part="confirm" role="alertdialog" aria-label="Confirm"><p><b>${esc(a.phrase || a.label)}?</b></p><p>${esc(a.does)}</p><p>${esc(a.doesNot)}</p>`
    + `<div class="row"><button class="go ecco-btn" type="button" data-act="go" data-id="${esc(a.id)}">Confirm: ${esc(a.label)}</button><button class="no ecco-btn" type="button" data-act="cancel">Cancel</button></div></div>`;
}

/** Top (state and the F4 region), then the recovery controls, then the folded record, journal, readiness and saved profile (UI_SPEC 4.3: controls above the record). */
export function renderPanel(m, ui = {}) {
  const root = ui.surface === 'dock' ? 'ecco-dock' : 'ecco-card';
  return `<div class="ecco-scope"><div class="${root} card ${TONE[m.level] || TONE.unknown}" data-level="${esc(m.level)}" data-surface="${ui.surface === 'dock' ? 'dock' : 'flat'}"><div class="top${ui.showF4 === false ? ' solo' : ''}">${renderHero(m, ui)}${ui.showF4 === false ? '' : renderEmergency(m, ui)}</div>`
    + `${renderControls(m, ui)}${renderRecord(m, ui)}${renderJournal(m, ui)}${renderReadiness(m, ui)}${renderProfile(m, ui)}</div></div>`;
}

export function renderConfigError(errors) {
  return `<div class="ecco-scope"><div class="ecco-t-warn"><p class="cfgerr" role="alert">ECCO recovery panel: ${errors.map(esc).join(' ')}</p></div></div>`;
}

// ===========================================================================
// 6. the custom element
// ===========================================================================
const Base = typeof HTMLElement !== 'undefined' ? HTMLElement : class {};

export class EccoRecoveryPanelCard extends Base {
  constructor() {
    super();
    this._cfg = null; this._cfgErrors = null; this._hass = null; this._root = null;
    this._confirm = null; this._pending = null; this._pendingAt = 0; this._f4At = 0; this._lastAt = 0; this._timer = null;
    this._open = {}; this._lastBody = null; // a fold the user opened or closed keeps that choice; an unchanged panel is not painted again
  }

  static getStubConfig() {
    return { entities: { recovery_state: 'sensor.example_recovery_state', recovery_required: 'binary_sensor.example_recovery_required', f4_button: 'button.example_stop' } };
  }

  setConfig(cfg) {
    const v = validateConfig(cfg);
    this._cfgErrors = v.ok ? null : v.errors;
    this._cfg = v.ok ? cfg : null;
    this._confirm = null;
    this._render();
  }

  set hass(h) { this._hass = h; this._render(); }
  get hass() { return this._hass; }
  getCardSize() { return 12; }
  getGridOptions() { return { columns: 'full', min_columns: 6, rows: 'auto' }; }

  connectedCallback() {
    if (!this._root && this.attachShadow) {
      this._root = this.attachShadow({ mode: 'open' });
      this._root.addEventListener('click', (ev) => this._onClick(ev));
    }
    this._render();
  }

  disconnectedCallback() { if (this._timer) { clearTimeout(this._timer); this._timer = null; } }

  _now() { return Date.now(); }
  _model() {
    const states = (this._hass && this._hass.states) || {};
    const tz = (this._hass && this._hass.config && this._hass.config.time_zone) || undefined;
    return deriveRecovery(this._cfg, (id) => states[id], this._now(), { timeZone: tz });
  }

  /** The look: theme, surface, motion and perf as attributes on the host (written only when they changed); a dock is always Night. */
  _look() {
    const c = this._cfg || {};
    const h = this._hass;
    const surface = c.surface === 'scene' || c.surface === 'dock' ? c.surface : 'flat';
    const theme = surface !== 'flat' ? 'dark' : (c.theme === 'light' || c.theme === 'dark' ? c.theme : (h && h.themes && h.themes.darkMode === false ? 'light' : 'dark'));
    if (typeof this.setAttribute === 'function') {
      const set = (k, v) => {
        const cur = this.getAttribute(k);
        if (v === null) { if (cur !== null && cur !== undefined) this.removeAttribute(k); } else if (cur !== v) this.setAttribute(k, v);
      };
      set('data-ecco-theme', theme);
      set('data-surface', surface);
      set('data-ecco-motion', c.motion === 'off' ? 'off' : null);
      set('data-ecco-perf', c.perf === 'low' ? 'low' : null);
    }
    return surface;
  }

  _render() {
    if (!this._root) { if (this.attachShadow) this.connectedCallback(); if (!this._root) return; }
    const surface = this._look();
    let body;
    if (!this._cfg) body = renderConfigError(this._cfgErrors || ['Not configured.']);
    else if (!this._hass) body = renderConfigError(['Waiting for Home Assistant.']);
    else {
      const m = this._model();
      const now = this._now();
      if (this._confirm && !(m.actions[this._confirm] && m.actions[this._confirm].enabled)) this._confirm = null; // the situation changed: ask again
      const f4Pending = this._f4At && now - this._f4At < 15000 && m.journal.f4.state !== 'VERIFIED' && m.journal.f4.state !== 'UNCONFIRMED';
      const pending = this._pending && now - this._pendingAt < PENDING_MS ? this._pending : '';
      body = renderPanel(m, { title: this._cfg.title, confirm: this._confirm, pending, f4Pending, surface, open: this._open, showF4: this._cfg.show_f4 !== false });
    }
    if (body === this._lastBody && this._root.innerHTML) return; // nothing a person can see changed: keep the DOM, the focus and every fold as they are
    this._lastBody = body;
    this._root.innerHTML = `<style>${STYLE}</style>${body}`;
  }

  _onClick(ev) {
    if (!ev || ev.isTrusted !== true || !this._cfg || !this._hass) return;
    const sum = ev.target && ev.target.closest ? ev.target.closest('summary') : null;
    const fd = sum && sum.parentElement && sum.parentElement.dataset ? sum.parentElement : null;
    if (fd && fd.dataset.fold) { this._open[fd.dataset.fold] = !fd.open; return; } // the browser flips the fold after this click: remember the new state
    const t = ev.target && ev.target.closest ? ev.target.closest('[data-act]') : null;
    if (!t || !t.dataset) return;
    const act = t.dataset.act;
    if (act === 'f4') this.pressF4();
    else if (act === 'ask') { const m = this._model(); if (m.actions[t.dataset.id] && m.actions[t.dataset.id].enabled) { this._confirm = t.dataset.id; this._render(); } }
    else if (act === 'cancel') { this._confirm = null; this._render(); }
    else if (act === 'go') this.confirmAction(t.dataset.id);
  }

  /** F4: one tap, no dialog, always (contract OP-04). */
  pressF4() {
    if (!this._cfg || !this._hass) return false;
    const now = this._now();
    if (now - this._f4At < 1000) return false;
    const id = this._cfg.entities.f4_button;
    const o = this._hass.states && this._hass.states[id];
    if (!buttonStatePressable(o)) return false; // missing or unavailable; unknown (never pressed) is pressable
    this._f4At = now;
    this._hass.callService('button', 'press', { entity_id: id });
    this._schedule();
    this._render();
    return true;
  }

  /** The confirmed action: only the action the card is asking about, only while it is still enabled. */
  confirmAction(id) {
    if (!this._cfg || !this._hass || this._confirm !== id) return false;
    const now = this._now();
    if (now - this._lastAt < DEBOUNCE_MS) return false;
    const m = this._model();
    const a = m.actions[id];
    if (!a || !a.enabled) { this._confirm = null; this._render(); return false; }
    const spec = serviceFor(this._cfg, id);
    if (!spec) { this._confirm = null; this._render(); return false; }
    this._lastAt = now;
    this._confirm = null;
    this._pending = `Sent: ${a.label}. Waiting for the dongle to answer.`;
    this._pendingAt = now;
    this._hass.callService(spec.domain, spec.service, spec.data);
    this._schedule();
    this._render();
    return true;
  }

  _schedule() {
    if (this._timer) clearTimeout(this._timer);
    this._timer = setTimeout(() => { this._timer = null; this._render(); }, PENDING_MS + 50);
    if (this._timer && typeof this._timer.unref === 'function') this._timer.unref(); // node tests only
  }
}

if (typeof customElements !== 'undefined' && typeof HTMLElement !== 'undefined') {
  if (!customElements.get(TAG)) customElements.define(TAG, EccoRecoveryPanelCard);
  if (typeof window !== 'undefined') {
    window.customCards = window.customCards || [];
    if (!window.customCards.some((c) => c && c.type === TAG)) {
      window.customCards.push({ type: TAG, name: 'ECCO Recovery panel', description: 'The Universal Recovery Manager: state, record, journal, readiness and the recovery controls.' });
    }
  }
}
