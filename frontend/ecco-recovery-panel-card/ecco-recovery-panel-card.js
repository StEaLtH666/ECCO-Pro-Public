/*
 * ECCO Recovery panel card (Geek, admin): the Universal Recovery Manager (URM) on one panel. State, the record of the
 * current or last episode, the journal, the readiness checks, the saved fallback profile as the owner saved it, and the
 * operator controls: Restore fallback profile, Re-activate, Accept, Set mode, the two END buttons and the Gentle recovery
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
 *   - The card never writes a register, never edits the fallback profile and never toggles anything else. The firmware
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
  ['FIRMWARE_IDENTITY', 'Firmware is the expected release'],
  ['PROTECTION_UNTRUSTED', 'Protection data trusted'],
]);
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
  restore: { label: 'Restore fallback profile', kind: 'script', script: 'restore_profile',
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
  gentle_force: { label: 'Gentle: force restore original', kind: 'button', entity: 'gentle_force_restore', needsArm: true,
    does: 'Asks the dongle to write the original charge current back. The dongle refuses and runs the stop if a Grid source is ticked.',
    doesNot: 'It never re-ticks a grid source.' },
  gentle_accept: { label: 'Gentle: accept current state', kind: 'button', entity: 'gentle_accept', needsArm: true,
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
    readiness: { ok: rdOk, known: rdRaw !== null, failing: rdTokens || [], checks, extra, ready: E.recovery_ready.on, urmReady: E.urm_ready.on, urmReadyKnown: !E.urm_ready.down },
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
    m.profile.generation !== null ? `Restore the saved fallback profile (generation ${m.profile.generation})` : '');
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
  mk('gentle_force', buttonAvailable(E.gentle_force_restore) && armOn, !armOn ? 'Arm first (the arm lasts 60 seconds).' : 'The button is not available.', 'Gentle: force restore the original current');
  mk('gentle_accept', buttonAvailable(E.gentle_accept) && armOn, !armOn ? 'Arm first (the arm lasts 60 seconds).' : 'The button is not available.', 'Gentle: accept the current state');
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
export const STYLE = `
:host{display:block}
.card{position:relative;overflow:hidden;border-radius:var(--ha-card-border-radius,16px);color:var(--primary-text-color,#e7ecf3);
  background:var(--ha-card-background,var(--card-background-color,#161b24));font-family:var(--paper-font-body1_-_font-family,system-ui,sans-serif);padding:14px 16px 16px;--c:#3ddc97}
.card[data-level="active"]{--c:#42aaff}.card[data-level="hold"]{--c:#ffbd3d}.card[data-level="fault"]{--c:#ff5c6c}.card[data-level="unknown"]{--c:#8fa3ff}
.glow{position:absolute;inset:-30% -10% auto -10%;height:100%;pointer-events:none;background:radial-gradient(60% 50% at 10% 0%,color-mix(in srgb,var(--c) 22%,transparent),transparent 70%)}
.top{position:relative;display:flex;gap:14px;flex-wrap:wrap;align-items:stretch}
.hero{flex:1 1 300px;min-width:0}
.title{font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:800;opacity:.7}
.state{display:inline-block;margin-top:6px;padding:4px 12px;border-radius:999px;font-weight:900;letter-spacing:.06em;font-size:13px;background:color-mix(in srgb,var(--c) 22%,transparent);border:1px solid var(--c);color:color-mix(in srgb,var(--c) 62%,var(--primary-text-color,#e7ecf3))}
.line{margin-top:8px;font-size:15px;line-height:1.4;font-weight:600}.sub{margin-top:4px;font-size:13px;line-height:1.4;opacity:.78}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}.chip{font-size:12px;padding:3px 10px;border-radius:999px;border:1px solid rgba(255,255,255,.16);background:rgba(255,255,255,.05)}
.chip.good{border-color:rgba(61,220,151,.5);color:color-mix(in srgb,#3ddc97 50%,var(--primary-text-color,#e7ecf3))}.chip.warn{border-color:rgba(255,189,61,.55);color:color-mix(in srgb,#ffbd3d 50%,var(--primary-text-color,#e7ecf3))}.chip.bad{border-color:rgba(255,92,108,.6);color:color-mix(in srgb,#ff5c6c 55%,var(--primary-text-color,#e7ecf3))}
.emerg{flex:0 1 250px;padding:12px;border-radius:14px;border:1px solid rgba(255,92,108,.55);background:rgba(255,92,108,.08);display:flex;flex-direction:column;gap:8px;justify-content:center}
.emerg b{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:color-mix(in srgb,#ff5c6c 55%,var(--primary-text-color,#e7ecf3))}.emerg span{font-size:12px;opacity:.85;line-height:1.4}
button{appearance:none;font:inherit;color:inherit;cursor:pointer}
button:focus-visible{outline:3px solid #7ab8ff;outline-offset:2px}
button.f4btn{border:2px solid #ff5c6c;background:#ff5c6c;color:#1a0408;font-weight:900;letter-spacing:.06em;padding:12px 18px;border-radius:12px;min-height:48px;box-shadow:0 0 16px rgba(255,92,108,.4)}
button[disabled]{opacity:.4;cursor:not-allowed;box-shadow:none}
.sect{position:relative;margin-top:16px}.sect h3{margin:0 0 8px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;opacity:.7}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px}
.kv{padding:8px 10px;border-radius:12px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08)}.kv span{display:block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;opacity:.65}.kv b{display:block;margin-top:2px;font-size:14px;overflow-wrap:anywhere}
.checks{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:4px 12px}
.checks li{font-size:13px;display:flex;gap:8px;align-items:baseline}.checks .mk{width:18px;text-align:center;font-weight:900}
.pass .mk{color:color-mix(in srgb,#3ddc97 75%,var(--primary-text-color,#e7ecf3))}.fail .mk{color:color-mix(in srgb,#ff5c6c 80%,var(--primary-text-color,#e7ecf3))}.unknown .mk{color:color-mix(in srgb,#8fa3ff 70%,var(--primary-text-color,#e7ecf3))}.fail{color:color-mix(in srgb,#ff5c6c 45%,var(--primary-text-color,#e7ecf3))}
.slots{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px}.slot{padding:6px;border-radius:10px;background:rgba(255,255,255,.05);text-align:center;font-size:12px}.slot b{display:block;font-size:15px}
.ctl{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:8px}
button.act{display:block;width:100%;text-align:left;padding:10px 12px;border-radius:12px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.06);min-height:44px}
button.act b{display:block;font-size:14px}button.act small{display:block;font-size:11.5px;opacity:.75;margin-top:2px;line-height:1.35}
.confirm{margin-top:10px;padding:12px;border-radius:14px;border:2px solid #ffbd3d;background:rgba(255,189,61,.1)}
.confirm p{margin:4px 0;font-size:13px;line-height:1.45}.confirm .row{display:flex;gap:8px;margin-top:8px;flex-wrap:wrap}
button.go{padding:10px 16px;border-radius:10px;border:2px solid #ffbd3d;background:#ffbd3d;color:#1d1400;font-weight:900;min-height:44px}
button.no{padding:10px 16px;border-radius:10px;border:1px solid rgba(255,255,255,.3);background:transparent;min-height:44px}
.pending{margin-top:8px;font-size:13px;color:color-mix(in srgb,#42aaff 50%,var(--primary-text-color,#e7ecf3))}
.ev{font-size:13px;line-height:1.5}.cfgerr{padding:12px 4px;color:color-mix(in srgb,#ffbd3d 55%,var(--primary-text-color,#e7ecf3));font-size:13px}
details{margin-top:12px}summary{cursor:pointer;font-size:12px;letter-spacing:.1em;text-transform:uppercase;opacity:.75}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
`;

const chip = (tone, text) => `<span class="chip ${esc(tone)}">${esc(text)}</span>`;
const kv = (label, value) => `<div class="kv"><span>${esc(label)}</span><b>${esc(value)}</b></div>`;

export function renderEmergency(m, ui = {}) {
  const dis = m.f4.enabled ? '' : ' disabled aria-disabled="true"';
  const pend = ui.f4Pending ? `<span role="status">Stop sent. Waiting for the dongle to confirm.</span>` : '';
  return `<div class="emerg" data-part="emergency"><b>Emergency stop</b><button class="f4btn" type="button" data-act="f4"${dis}>STOP GRID CHARGING</button>`
    + `<span>Stops grid charging only; it changes nothing else. ${esc(m.journal.f4.stateText)}.</span>${pend}</div>`;
}

export function renderHero(m, ui = {}) {
  const chips = [];
  chips.push(m.latched ? chip('bad', m.latchDown ? 'Latch unreadable (treated as latched)' : 'Latch ON') : chip('good', 'Latch off'));
  chips.push(chip(m.mode === 'FULL' ? 'warn' : 'good', `Mode ${m.mode ? m.mode.replace('_', ' ') : 'unknown'}`));
  if (m.readiness.urmReadyKnown) chips.push(chip(m.readiness.urmReady ? 'good' : 'warn', m.readiness.urmReady ? 'Safety recovery ready' : 'Safety recovery NOT ready'));
  if (m.unresolved) chips.push(chip('bad', 'Unresolved fault'));
  const status = m.status ? `<div class="sub">${esc(m.status)}</div>` : '';
  const step = m.step ? `<div class="sub" data-part="step">${esc(m.step)}</div>` : '';
  return `<div class="hero"><div class="title">${esc(ui.title || DEFAULT_TITLE)}</div><div class="state" data-part="state">${esc(m.state || 'UNKNOWN')}</div>`
    + `<div class="line">${esc(m.stateText)}</div>${status}${step}<div class="chips">${chips.join('')}</div><div class="sub">${esc(m.modeText)}</div></div>`;
}

export function renderRecord(m) {
  const cells = [kv('Event', m.seq === null ? 'not readable' : `#${m.seq}`), kv('Started', m.started || 'not readable'),
    kv('Reason', m.reason && m.reason !== 'NONE' ? `${m.reason}: ${m.reasonText}` : 'none'), kv('Result', m.result ? `${m.result}: ${m.resultText}` : 'not readable')];
  if (m.fault && m.fault !== 'NONE') cells.push(kv('Fault code', m.fault));
  const held = m.held.length
    ? `<div class="sub" style="margin-top:8px"><b>Held back, not restored:</b></div><ul data-part="held">${m.held.map((h) => `<li>${esc(h.label)}${h.reasonText ? `: ${esc(h.reasonText)}` : ''}</li>`).join('')}</ul>`
    : `<div class="sub" style="margin-top:8px" data-part="held">Nothing is held back.</div>`;
  return `<div class="sect" data-part="record"><h3>Record</h3><div class="grid">${cells.join('')}</div>${held}</div>`;
}

export function renderJournal(m) {
  const j = m.journal;
  const ev = j.event
    ? `<div class="ev" data-part="event">Last safety event: <b>${esc(j.event.kind || 'unknown')}</b>${j.event.reason ? `, reason ${esc(j.event.reason)}` : ''}${j.event.result ? `, result ${esc(j.event.result)}` : ''}${j.event.detail ? ` (${esc(clean(j.event.detail, 80))})` : ''}${j.event.seq ? `, number ${esc(j.event.seq)}` : ''}.</div>`
    : '<div class="ev" data-part="event">No safety event line has been published.</div>';
  const f4 = j.f4.reason && j.f4.reason !== 'NONE'
    ? `<div class="ev">Last stop: ${esc(j.f4.reasonText)} (${j.f4.planned ? 'planned' : 'emergency'}), slots ${esc(j.f4.slots || 'none')}, ${esc(j.f4.epochText)}.</div>`
    : '<div class="ev">No stop has been recorded.</div>';
  const counters = j.counters.length ? `<div class="chips">${j.counters.map((c) => chip('', `${c.label}: ${c.value}`)).join('')}</div>` : '';
  return `<div class="sect" data-part="journal"><h3>Journal</h3>${ev}${f4}${counters}</div>`;
}

export function renderReadiness(m) {
  const r = m.readiness;
  const head = !r.known ? 'Readiness cannot be read.' : r.ok ? 'Every re-activation check passes.' : `${r.failing.length} check${r.failing.length === 1 ? '' : 's'} failing.`;
  const mark = { pass: '&#10003;', fail: '&#10007;', unknown: '?' };
  const rows = r.checks.map((c) => `<li class="${c.state}"><span class="mk">${mark[c.state]}</span><span>${esc(c.label)}</span></li>`).join('');
  const extra = r.extra.length ? `<div class="sub">Other failing checks: ${esc(r.extra.map((t) => clean(t, 40)).join(', '))}.</div>` : '';
  return `<div class="sect" data-part="readiness"><h3>Re-activation readiness</h3><div class="sub" style="margin:0 0 6px">${esc(head)}</div><ul class="checks">${rows}</ul>${extra}</div>`;
}

export function renderProfile(m) {
  const p = m.profile;
  const slots = p.targets ? `<div class="slots" data-part="targets">${p.targets.map((t, i) => `<div class="slot">Slot ${i + 1}<b>${t}%</b></div>`).join('')}</div>`
    + '<div class="sub">Your saved targets, shown exactly as saved. They are never replaced by defaults.</div>' : '<div class="sub">Saved targets cannot be read.</div>';
  const cells = [kv('Profile', p.stateText), kv('Generation', p.generation === null ? 'not readable' : `${p.generation}${p.saves ? ` (saved ${p.saves} times)` : ''}`),
    kv('Normal charge current', p.normalA === null ? 'not readable' : `${p.normalA} A`), kv('Live match', p.matchText + (p.unexplained && p.unexplained !== '0' ? `; ${p.unexplained} unexplained change(s)` : ''))];
  return `<div class="sect" data-part="profile"><h3>Saved fallback profile</h3><div class="grid">${cells.join('')}</div><div style="margin-top:8px">${slots}</div>`
    + '<div class="sub">Saving a new profile (Review, Arm, Save) is on the Fallback / Recovery card next to this panel.</div></div>';
}

export function renderControls(m, ui = {}) {
  const order = ['restore', 'reactivate', 'accept', 'mode_full', 'mode_protect', 'end_lease', 'end_keep'];
  const gentle = ['gentle_arm', 'gentle_force', 'gentle_accept'];
  const btn = (id) => {
    const a = m.actions[id];
    const dis = a.enabled ? '' : ' disabled aria-disabled="true"';
    return `<button class="act" type="button" data-act="ask" data-id="${id}"${dis}><b>${esc(a.label)}</b><small>${esc(a.enabled ? a.does : a.why)}</small></button>`;
  };
  const confirm = ui.confirm && m.actions[ui.confirm] ? renderConfirm(m.actions[ui.confirm]) : '';
  const pend = ui.pending ? `<div class="pending" role="status">${esc(ui.pending)}</div>` : '';
  return `<div class="sect" data-part="controls"><h3>Recovery controls (administrator)</h3><div class="ctl">${order.map(btn).join('')}</div>${confirm}${pend}`
    + `<details><summary>Gentle recovery tools (arm lasts 60 seconds)</summary><div class="ctl" style="margin-top:8px">${gentle.map(btn).join('')}</div></details></div>`;
}

export function renderConfirm(a) {
  return `<div class="confirm" data-part="confirm" role="alertdialog" aria-label="Confirm"><p><b>${esc(a.phrase || a.label)}?</b></p><p>${esc(a.does)}</p><p>${esc(a.doesNot)}</p>`
    + `<div class="row"><button class="go" type="button" data-act="go" data-id="${esc(a.id)}">Confirm: ${esc(a.label)}</button><button class="no" type="button" data-act="cancel">Cancel</button></div></div>`;
}

export function renderPanel(m, ui = {}) {
  return `<div class="card" data-level="${esc(m.level)}"><div class="glow"></div><div class="top">${renderHero(m, ui)}${renderEmergency(m, ui)}</div>`
    + `${renderRecord(m)}${renderJournal(m)}${renderReadiness(m)}${renderProfile(m)}${renderControls(m, ui)}</div>`;
}

export function renderConfigError(errors) {
  return `<div class="card" data-level="unknown"><div class="cfgerr" role="alert">ECCO recovery panel: ${errors.map(esc).join(' ')}</div></div>`;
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

  _render() {
    if (!this._root) { if (this.attachShadow) this.connectedCallback(); if (!this._root) return; }
    let body;
    if (!this._cfg) body = renderConfigError(this._cfgErrors || ['Not configured.']);
    else if (!this._hass) body = renderConfigError(['Waiting for Home Assistant.']);
    else {
      const m = this._model();
      const now = this._now();
      if (this._confirm && !(m.actions[this._confirm] && m.actions[this._confirm].enabled)) this._confirm = null; // the situation changed: ask again
      const f4Pending = this._f4At && now - this._f4At < 15000 && m.journal.f4.state !== 'VERIFIED' && m.journal.f4.state !== 'UNCONFIRMED';
      const pending = this._pending && now - this._pendingAt < PENDING_MS ? this._pending : '';
      body = renderPanel(m, { title: this._cfg.title, confirm: this._confirm, pending, f4Pending });
    }
    this._root.innerHTML = `<style>${STYLE}</style><ha-card>${body}</ha-card>`;
  }

  _onClick(ev) {
    if (!ev || ev.isTrusted !== true || !this._cfg || !this._hass) return;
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
