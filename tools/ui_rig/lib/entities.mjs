// The entity table of the render rig: one parameterised house -> the states of every entity the dashboards read (the 219 ids of the
// UI2 data map plus the ids the existing cards at the release candidate need). SYNTHETIC DATA, NOT A LIVE SYSTEM. Entity ids use the repository
// placeholder device slug only. A scenario (lib/scenarios.mjs) changes a few parameters of the moment `m`; buildStates turns `m` into states.
// A value that a real entity would not have (a window sensor outside its 12 hour reach, a never-pressed button) is left unavailable or unknown on
// purpose: honest fallbacks are scenarios, not accidents (data map section 8).
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { autoInputs, hhmm, sentence, etaMs, CEILING_W } from './gentle_math.mjs';

const here = dirname(fileURLToPath(import.meta.url));
// The lifetime counters of the scenario table start at this many kWh, so that two years of seeded long-term statistics (about 11,000 kWh of house load) fit under the
// counter and the running sum can end exactly on its state (ecco_sim/seed/seed_history.py). It was 1200 before the isolated Home Assistant run.
export const TOTAL_BASE_KWH = 30000;

export const SD = createRequire(import.meta.url)(join(here, '..', 'browser', 'synthday.cjs'));

export const DEV = 'ecco_clock_dongle';
export const d = (kind, name) => `${kind}.${DEV}_${name}`;
export const ts = (ms) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, '+00:00');
export const stamp = (ms) => { const x = new Date(ms); const p = (n) => String(n).padStart(2, '0'); return `${x.getUTCFullYear()}-${p(x.getUTCMonth() + 1)}-${p(x.getUTCDate())} ${p(x.getUTCHours())}:${p(x.getUTCMinutes())}:${p(x.getUTCSeconds())}`; };
const r1 = (v) => Math.round(v * 10) / 10;
const r2 = (v) => Math.round(v * 100) / 100;
const HOUR = 3600000, DAY = 86400000;

/** The default moment: a quiet winter afternoon, nothing running, everything readable. Scenarios override fields. */
export function defaultMoment(nowMs) {
  const sim = SD.makeWorld();
  const rows = sim.day(nowMs);
  const row = SD.rowAt(rows, nowMs);
  const totals = {};
  for (const k of ['solar', 'house', 'import', 'export', 'charge', 'discharge']) totals[k] = SD.kwhOf(rows, k, nowMs);
  const day0 = SD.midnightUtc(nowMs);
  // the cheap-rate window of the reference site: 00:30 to 05:30 (the Grid slot of the inverter table)
  const startMs = (nowMs - day0) < 5.5 * HOUR ? day0 + 0.5 * HOUR : day0 + DAY + 0.5 * HOUR;
  return {
    nowMs, row: { ...row }, totals,
    capacityKwh: 15, houseOnlyW: null,
    latch: 'off', banner: 'NONE', recoveryStatus: 'ECCO is idle and supervised.',
    f4State: 'NONE', f4Button: 'pressed', f4LastReason: 'NONE', f4LastSlots: '0', f4LastEpoch: '0',
    deadman: false, deadmanRemainingS: null, supervision: 'SUPERVISED', requestAck: 'OK', inverterLink: true,
    gentle: { active: false, status: 'Inactive', stopState: 'NONE', holding: false, operatorNeeded: false, stopNeedsOwner: false, amps: 60, mode: 'Auto', kind: 'planned', reducedFrom: null, endsMs: null, lastReason: 'NONE', alert: 'NONE', planLost: false, importAbove: false, monitorBlind: false },
    window: { startMs, endMs: startMs + 5 * HOUR }, bufferMin: 30, lo: 60, hi: 185, ceilingW: CEILING_W,
    target: 80, configuredTarget: 80, basis: 'CONFIGURED', targetSource: 'CONFIGURED',
    intent: { status: 'VALID', target: 80 },
    readiness: 'UNATTENDED_READY', blockers: 'NONE', startInhibit: 'NONE', hold: 'clear', heldBy: [], automation: true, unattendedAllowed: true, commissioning: false,
    autoInputsOverride: null, autoStatusOverride: null, nightlyResult: 'Waiting for the window.', gentleResult: 'No Gentle charge yet tonight.',
    fp: { active: false, status: 'Inactive', endsMs: null, powerW: 3000, durationMin: 60, opInProgress: false, snapshot: false, armed: false, startMs: null, scheduleStatus: 'IDLE', scheduleResult: 'CANCELLED' },
    dump: { active: false, status: 'Inactive', endsMs: null, exportW: 2500, stopSoc: 30, durationMin: 45, armed: false, startMs: null, scheduleStatus: 'IDLE', scheduleResult: 'CANCELLED', lastEnd: 'NONE', controller: 'IDLE' },
    controlOwner: 'NONE', chargeState: 'IDLE', exportState: 'IDLE',
    overrides: { skipUntilMs: null, holdUntilMs: null, cutUntilMs: null, enabled: true },
    reserve: { yours: 5, effective: 5, floorStatus: 'MATCH', floorBelow: false },
    alert: { on: false, cause: 'NONE', pathReady: true },
    plannedStopOwed: false, baselineOverdue: false,
    telemetry: { online: true, ctFresh: true, importTrusted: true, ageS: 8 },
    intel: { status: 'OK', fresh: true, watchdog: true, paused: false, confidence: 'HIGH', dataQuality: 'OK', genAgeS: 600, items: 'OK' },
    weather: { condition: 'cloudy', temp: 8, humidity: 82, cloud: 88 },
    forecastTodayKwh: 4.1, forecastTomorrowKwh: 3.8, tomorrowCondition: 'cloudy',
    tariff: { band: 'CHEAP', rate: 0.075, next: 0.2745, cheap: 0.075, peak: 0.2745, nextMin: 0.075, nextMax: 0.2745, ready: true, slots: 48 },
    tou: { starts: [30, 330, 540, 780, 1020, 1260], soc: [80, 5, 5, 5, 5, 5], charge: ['Grid', 'None', 'None', 'None', 'None', 'None'], power: [5000, 5000, 5000, 5000, 5000, 5000] },
    buttons: 'pressed',          // 'pressed' | 'never' (Home Assistant reports a never-pressed button as unknown)
    simpleOverrides: {},         // id -> {state, attributes} applied last: a scenario's own surgical change
    removeIds: [],               // ids that do not exist at all in this scenario
    ha: { connected: true, isAdmin: true },
  };
}

/** The states of every entity, from the moment m: {id: {state, attributes, ageS?}}. */
export function buildStates(m) {
  const S = {};
  const put = (id, state, attrs = {}, ageS) => {
    const o = { state: String(state), attributes: { friendly_name: friendly(id), ...attrs } };
    if (ageS !== undefined) o.ageS = ageS;
    S[id] = o;
  };
  const now = m.nowMs;
  const row = m.row;
  const tOk = m.telemetry.online;
  const num = (v, dp = 0) => (dp ? String(Math.round(v * 10 ** dp) / 10 ** dp) : String(Math.round(v)));
  const unav = 'unavailable';

  // ---- 3.1 telemetry (canonical aliases): the house convention is battery positive = DISCHARGE, grid positive = import
  const pv = row.pv < 5 ? 0 : row.pv;
  const tel = (id, v, unit, extra = {}) => put(id, tOk ? v : unav, { unit_of_measurement: unit, state_class: 'measurement', ...extra }, tOk ? m.telemetry.ageS : 400);
  tel('sensor.ecco_battery_soc', row.soc.toFixed(1), '%', { device_class: 'battery' });
  tel(d('sensor', 'ecco_battery_soc'), row.soc.toFixed(1), '%', { device_class: 'battery' });
  tel('sensor.ecco_battery_power', num(-row.bat), 'W', { device_class: 'power' });
  tel(d('sensor', 'ecco_battery_output_power'), num(-row.bat), 'W', { device_class: 'power' });
  tel('sensor.ecco_battery_current', r1(-row.bat / 51.2), 'A', { device_class: 'current' });
  tel('sensor.ecco_grid_power', num(row.grid), 'W', { device_class: 'power' });
  tel(d('sensor', 'ecco_grid_power_ct_clamp'), num(row.grid), 'W', { device_class: 'power' });
  tel('sensor.ecco_house_power', num(row.house), 'W', { device_class: 'power' });
  tel('sensor.ecco_pv_power', num(pv), 'W', { device_class: 'power' });
  tel(d('sensor', 'ecco_pv_power'), num(pv), 'W', { device_class: 'power' });
  tel(d('sensor', 'ecco_pv1_power'), num(pv * 0.62), 'W'); tel(d('sensor', 'ecco_pv2_power'), num(pv - Math.round(pv * 0.62)), 'W');
  tel(d('sensor', 'ecco_inverter_output_power'), num(Math.max(0, row.house - Math.max(0, row.grid))), 'W');
  put(d('sensor', 'ecco_inverter_system_state'), 'Normal'); put(d('sensor', 'ecco_inverter_warning'), '00000000'); put(d('sensor', 'ecco_inverter_fault'), '0000000000000000'); put(d('binary_sensor', 'ecco_grid_connected'), 'on');
  put(d('sensor', 'ecco_grid_voltage_l1'), '241.3', { unit_of_measurement: 'V' }); put(d('sensor', 'ecco_grid_frequency'), '50.02', { unit_of_measurement: 'Hz' });
  put(d('binary_sensor', 'telemetry_online'), tOk ? 'on' : 'off'); put(d('binary_sensor', 'configuration_online'), 'on');
  // UI5: the two start conditions the generated dashboards name beside these (the Ready badges read them; a configured one that cannot be read holds the start)
  put(d('binary_sensor', 'rtc_correction_in_progress'), 'off'); put(d('binary_sensor', 'manual_write_in_progress'), 'off');
  put(d('sensor', 'last_telemetry_update'), ts(now - m.telemetry.ageS * 1000), { device_class: 'timestamp' }); put(d('sensor', 'last_configuration_update'), ts(now - 40000), { device_class: 'timestamp' });
  put('binary_sensor.ecco_time_trusted_for_ha_schedules', 'on'); put('binary_sensor.ecco_time_trusted_for_leases', 'on');
  put(d('binary_sensor', 'ecco_ct_fresh'), m.telemetry.ctFresh ? 'on' : 'off'); put(d('binary_sensor', 'ecco_import_data_trusted'), m.telemetry.importTrusted ? 'on' : 'off');
  put(d('sensor', 'ecco_temperature_ac_transformer'), '38.4', { unit_of_measurement: '°C' }); put(d('sensor', 'ecco_temperature_dc_transformer'), '41.7', { unit_of_measurement: '°C' });
  put(d('sensor', 'ecco_battery_temperature'), '12.8', { unit_of_measurement: '°C' });

  // today's running counters and the energy totals (the chart reads both)
  const T = m.totals;
  const counters = { pv: T.solar, load: T.house, grid_import: T.import, grid_export: T.export, battery_charge: T.charge, battery_discharge: T.discharge };
  for (const [k, v] of Object.entries(counters)) {
    put(`sensor.ecco_energy_${k}_today`, tOk ? r2(v) : unav, { unit_of_measurement: 'kWh', device_class: 'energy', state_class: 'total_increasing' });
    put(`sensor.ecco_energy_${k}_total`, tOk ? r2(TOTAL_BASE_KWH + v) : unav, { unit_of_measurement: 'kWh', device_class: 'energy', state_class: 'total_increasing' });
  }
  const dayK = { pv: 'ecco_day_pv_energy', load: 'ecco_day_load_energy', grid_import: 'ecco_day_grid_import', grid_export: 'ecco_day_grid_export', battery_charge: 'ecco_day_battery_charge', battery_discharge: 'ecco_day_battery_discharge' };
  for (const [k, v] of Object.entries(counters)) put(d('sensor', dayK[k]), r2(v), { unit_of_measurement: 'kWh' });
  // the planning aliases of the data map (D07)
  put('sensor.ecco_energy_pv_today', tOk ? r2(T.solar) : unav, { unit_of_measurement: 'kWh', device_class: 'energy', state_class: 'total_increasing' });
  put('sensor.ecco_energy_grid_import_today', tOk ? r2(T.import) : unav, { unit_of_measurement: 'kWh', device_class: 'energy', state_class: 'total_increasing' });

  // ---- the recovery family and F4 (E01, E03)
  put('binary_sensor.ecco_recovery_latch', m.latch);
  put('sensor.ecco_recovery_banner', m.banner);
  put(d('sensor', 'ecco_recovery_status'), m.recoveryStatus);
  put(d('sensor', 'ecco_f4_state'), m.f4State);
  put(d('sensor', 'ecco_last_event'), m.latch === 'on' ? 'F4 pressed: grid charging stopped' : 'No event since boot'); put(d('sensor', 'ecco_f4_last_reason'), m.f4LastReason); put(d('sensor', 'ecco_f4_last_slots'), m.f4LastSlots); put(d('sensor', 'ecco_f4_last_epoch'), m.f4LastEpoch);
  const btn = (id) => put(id, m.buttons === 'never' ? 'unknown' : ts(now - 2 * DAY), { device_class: 'restart' });
  btn(d('button', 'stop_grid_charging'));
  put(d('binary_sensor', 'ecco_deadman_armed'), m.deadman ? 'on' : 'off');
  put(d('sensor', 'ecco_deadman_remaining_s'), m.deadman ? String(m.deadmanRemainingS === null ? 295 : m.deadmanRemainingS) : 'unavailable', { unit_of_measurement: 's' });
  put(d('sensor', 'ecco_supervision_state'), m.supervision); put(d('sensor', 'ecco_request_ack'), m.requestAck);
  put(d('binary_sensor', 'ecco_inverter_link_ok'), m.inverterLink ? 'on' : 'off');
  put(d('binary_sensor', 'ecco_planned_stop_owed'), m.plannedStopOwed ? 'on' : 'off');
  put(d('binary_sensor', 'ecco_baseline_tick_overdue'), m.baselineOverdue ? 'on' : 'off');
  put('binary_sensor.ecco_alert_active', m.alert.on ? 'on' : 'off'); put('input_text.ecco_alert_cause', m.alert.cause); put('binary_sensor.ecco_alert_path_ready', m.alert.pathReady ? 'on' : 'off');

  // ---- Gentle (A01 to A14)
  const g = m.gentle;
  const hasWindow = !!m.window;
  const win = m.window;
  put(d('binary_sensor', 'gentle_charge_active'), g.active ? 'on' : 'off');
  put(d('sensor', 'gentle_charge_status'), g.status);
  put(d('sensor', 'ecco_gentle_stop_state'), g.stopState);
  put(d('binary_sensor', 'gentle_charge_holding'), g.holding ? 'on' : 'off');
  put(d('binary_sensor', 'gentle_charge_operator_needed'), g.operatorNeeded ? 'on' : 'off');
  put(d('binary_sensor', 'gentle_charge_stop_needs_owner'), g.stopNeedsOwner ? 'on' : 'off');
  put(d('binary_sensor', 'gentle_charge_plan_lost'), g.planLost ? 'on' : 'off'); put(d('binary_sensor', 'gentle_charge_import_above_ceiling'), g.importAbove ? 'on' : 'off');
  put(d('binary_sensor', 'gentle_charge_monitor_blind'), g.monitorBlind ? 'on' : 'off');
  put(d('binary_sensor', 'gentle_charge_snapshot_valid'), g.active ? 'on' : 'off'); put(d('binary_sensor', 'gentle_charge_operation_in_progress'), 'off');
  put(d('sensor', 'gentle_charge_last_reason'), g.lastReason); put(d('sensor', 'gentle_charge_alert'), g.alert);
  put('sensor.ecco_readiness_gentle', m.readiness); put('sensor.ecco_readiness_gentle_blockers', m.blockers);
  put(d('sensor', 'ecco_start_inhibit'), m.startInhibit);
  // UI5 display twins (the profile status package, 20 second hold of a profile-mismatch blink): the strip and the Gentle Charging cards of the generated dashboards read these; in a calm world they equal the raw readings
  put('sensor.ecco_readiness_gentle_display', m.readiness); put('sensor.ecco_readiness_gentle_blockers_display', m.blockers); put('sensor.ecco_start_inhibit_display', m.startInhibit);
  put('sensor.ecco_plan_export_hold', m.hold, m.hold === 'clear' ? {} : { held_by: m.heldBy });
  put('input_boolean.ecco_gentle_automation_enabled', m.automation ? 'on' : 'off');
  put('input_boolean.ecco_gentle_unattended_allowed', m.unattendedAllowed ? 'on' : 'off'); put('input_boolean.ecco_commissioning_session', m.commissioning ? 'on' : 'off');
  put('input_select.ecco_gentle_mode', g.mode, { options: ['Auto', 'Manual'] });
  put('input_number.ecco_gentle_request_manual', '60', { min: 5, max: 185, step: 5, unit_of_measurement: 'A' });
  put('input_number.ecco_gentle_manual_target_soc', '80', { min: 0, max: 100, step: 1, unit_of_measurement: '%' });
  put('input_datetime.ecco_gentle_manual_window_end', '05:30:00', { has_time: true, has_date: false });
  put('input_number.ecco_gentle_aim_buffer', String(m.bufferMin), { min: 0, max: 120, unit_of_measurement: 'min' });
  put('input_number.ecco_gentle_start_offset_min', '0', { min: 0, max: 60, unit_of_measurement: 'min' });
  put('input_number.ecco_gentle_import_ceiling', String(m.ceilingW), { min: 3000, max: 11000, step: 100, unit_of_measurement: 'W' });
  put('input_number.ecco_gentle_accept_min_soc', '60', { min: 0, max: 100 }); put('input_number.ecco_gentle_accept_max_soc', '90', { min: 0, max: 100 });
  put('input_select.ecco_gentle_target_source', m.targetSource, { options: ['CONFIGURED', 'ASSISTED_ACCEPT'] });
  put('input_text.ecco_gentle_last_result', m.gentleResult); put('input_text.ecco_nightly_last_result', m.nightlyResult);
  put(d('sensor', 'gentle_charge_commanded_current'), g.active ? String(g.amps) : 'unavailable', { unit_of_measurement: 'A' });
  put(d('sensor', 'gentle_charge_pending_current'), g.active ? String(g.amps) : 'unavailable', { unit_of_measurement: 'A' });
  put(d('sensor', 'gentle_charge_original_current'), '185', { unit_of_measurement: 'A' });
  put(d('sensor', 'gentle_charge_import_ceiling_in_force'), g.active ? String(m.ceilingW) : 'unavailable', { unit_of_measurement: 'W' });
  put(d('sensor', 'gentle_charge_ends_at'), g.active && g.endsMs ? ts(g.endsMs) : 'unavailable', { device_class: 'timestamp' });
  put(d('sensor', 'gentle_charge_changes_this_lease'), g.active ? '0' : '0'); put(d('sensor', 'gentle_charge_forced_decreases'), '0'); put(d('sensor', 'gentle_charge_writes_tonight'), g.active ? '1' : '0');
  put(d('sensor', 'gentle_charge_plan_age'), g.active ? '12' : 'unavailable', { unit_of_measurement: 's' }); put(d('sensor', 'gentle_charge_latched_minimum'), g.active ? '60' : 'unavailable', { unit_of_measurement: 'A' });
  put(d('number', 'gentle_charge_minimum_current'), '5', { min: 5, max: 185, unit_of_measurement: 'A' }); put(d('number', 'gentle_charge_maximum_current'), '185', { min: 5, max: 185, unit_of_measurement: 'A' });
  put('sensor.ecco_gentle_plan_inputs', g.active ? 'OK' : 'IDLE');
  // window sensors read the Grid slot that contains now or starts within 12 h; outside that reach they are unavailable (data map G4)
  put('sensor.ecco_gentle_window_start', hasWindow ? ts(win.startMs) : unav, { device_class: 'timestamp' });
  put('sensor.ecco_gentle_window_end', hasWindow ? ts(win.endMs) : unav, { device_class: 'timestamp' });
  put('sensor.ecco_nightly_next_start', hasWindow ? ts(win.startMs) : unav, { device_class: 'timestamp' });
  put('sensor.ecco_gentle_effective_target_soc', String(m.target), { unit_of_measurement: '%' });
  put('sensor.ecco_gentle_configured_target_soc', String(m.configuredTarget), { unit_of_measurement: '%' });
  put('sensor.ecco_gentle_target_basis', m.basis);
  put('sensor.ecco_intent_tonight_status', m.intent.status); put('sensor.ecco_intent_tonight_target_soc', m.intent.status === 'VALID' ? String(m.intent.target) : unav, { unit_of_measurement: '%' });
  put('sensor.ecco_intent_tonight_latest_finish', hasWindow ? ts(win.endMs - m.bufferMin * 60000) : unav, { device_class: 'timestamp' });
  put('sensor.ecco_intent_pv_dampening', '0.85'); put('sensor.ecco_intent_dump_window', 'NONE');

  // the 23 fields and the package sentence, from the package's own arithmetic
  let auto, autoStatus;
  const houseFig = Math.max(row.house, 1400);
  if (m.autoInputsOverride) auto = m.autoInputsOverride;
  else if (!hasWindow) auto = 'BAD;WINDOW_UNDERIVABLE;No charging window is derivable from the inverter table.';
  else if (!tOk) auto = 'BAD;TELEMETRY_OFFLINE;The dongle telemetry is offline.';
  else if (!Number.isFinite(row.soc)) auto = 'BAD;SOC_UNKNOWN;The battery level cannot be read.';
  else auto = autoInputs({ src: 'tou', target: m.target, soc: row.soc, endMs: win.endMs, bufferMin: m.bufferMin, nowMs: now, lo: m.lo, hi: m.hi, capacityKwh: m.capacityKwh, houseW: houseFig, ceilingW: m.ceilingW, done: row.soc >= m.target, over: now >= win.endMs });
  const whneed = Math.max(0, Math.round((m.target - row.soc) / 100 * m.capacityKwh * 1000));
  if (m.autoStatusOverride) autoStatus = m.autoStatusOverride;
  else if (auto.startsWith('BAD')) autoStatus = 'Waiting: ' + auto.split(';')[2];
  else if (g.active) autoStatus = g.kind === 'reduced' ? sentence({ kind: 'reduced', amps: g.amps, reducedFrom: g.reducedFrom }) : sentence({ kind: 'charging', amps: g.amps, targetPct: m.target, nowMs: now, whneed });
  else if (hasWindow && row.soc >= m.target) autoStatus = sentence({ kind: 'target', targetPct: m.target });
  else if (hasWindow) autoStatus = sentence({ kind: 'planned', amps: g.amps, targetPct: m.target, finishMs: win.endMs - m.bufferMin * 60000 });
  else autoStatus = 'Idle (no charging window).';
  put('sensor.ecco_gentle_auto_inputs', auto);
  put('sensor.ecco_gentle_auto_status', autoStatus);
  put('sensor.ecco_gentle_request_current', g.active ? String(g.amps) : String(g.amps), { unit_of_measurement: 'A' });
  put('sensor.ecco_gentle_auto_request', String(g.amps), { unit_of_measurement: 'A' });
  put('sensor.ecco_gentle_desired_power', String(Math.round(g.amps * 53.5)), { unit_of_measurement: 'W' });
  put('sensor.ecco_gentle_house_load_peak_15m', String(Math.round(Math.max(houseFig, row.house))), { unit_of_measurement: 'W' });

  // ---- the six TOU slots of the inverter table (B04)
  for (let n = 1; n <= 6; n++) {
    const i = n - 1;
    const hh = (min) => `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;
    put(d('sensor', `ecco_timezone${n}_time`), hh(m.tou.starts[i])); put(d('sensor', `ecco_timezone${n}_power`), String(m.tou.power[i]), { unit_of_measurement: 'W' });
    put(d('sensor', `ecco_timezone${n}_soc`), String(m.tou.soc[i]), { unit_of_measurement: '%' }); put(d('sensor', `ecco_timezone${n}_charge`), m.tou.charge[i]);
    put(d('sensor', `ecco_timezone${n}_mode`), m.tou.charge[i] === 'Grid' ? 'Grid charge' : 'Self use');
    put(`sensor.ecco_tou_slot_${n}_start_minute`, String(m.tou.starts[i]), { unit_of_measurement: 'min' });
  }
  put('sensor.ecco_tou_defaults', 'DEFAULTS'); put('binary_sensor.ecco_tou_schedule_valid', 'on');

  // ---- Free Power and the start gate (B01 to B11)
  const fp = m.fp;
  put(d('binary_sensor', 'free_power_active'), fp.active ? 'on' : 'off'); put(d('binary_sensor', 'free_power_operation_in_progress'), fp.opInProgress ? 'on' : 'off');
  put(d('binary_sensor', 'free_power_snapshot_valid'), fp.snapshot || fp.active ? 'on' : 'off');
  put(d('sensor', 'free_power_status'), fp.status); put(d('sensor', 'free_power_ends_at'), fp.active && fp.endsMs ? ts(fp.endsMs) : 'Inactive');
  put(d('number', 'free_power_max_charge_power'), String(fp.powerW), { unit_of_measurement: 'W', min: 500, max: 5000, step: 100 }); put(d('number', 'free_power_duration'), String(fp.durationMin), { unit_of_measurement: 'min', min: 5, max: 240 });
  put('input_boolean.ecco_free_power_schedule_armed', fp.armed ? 'on' : 'off');
  put('input_datetime.ecco_free_power_schedule_start', stamp(fp.startMs || now + HOUR), { has_time: true, has_date: true });
  put('input_number.ecco_free_power_schedule_duration', String(fp.durationMin), { unit_of_measurement: 'min' }); put('input_number.ecco_free_power_schedule_power', String(fp.powerW), { unit_of_measurement: 'W' });
  put('sensor.ecco_free_power_schedule_status', fp.scheduleStatus, { scheduled_start: fp.startMs ? hhmm(fp.startMs) + ':00' : '', duration_minutes: fp.durationMin, requested_power_w: fp.powerW });
  put('input_text.ecco_free_power_schedule_last_result', fp.scheduleResult); put('script.ecco_free_power_cancel_schedule', 'off');
  put('sensor.ecco_charge_control_state', m.chargeState, { why: m.chargeWhy || '', next_action: m.chargeNext || '', blocked_by: m.chargeBlockedBy || [], start_allowed: m.chargeState === 'IDLE' || m.chargeState === 'PLANNED' });
  put('binary_sensor.ecco_charge_start_allowed', m.chargeState === 'IDLE' || m.chargeState === 'PLANNED' ? 'on' : 'off', { blocked_by: m.chargeBlockedBy || [] });
  put('sensor.ecco_control_owner', m.controlOwner);
  put('binary_sensor.ecco_free_power_now', m.tariff.rate <= 0.001 ? 'on' : 'off'); put('input_number.ecco_free_power_threshold', '0', { unit_of_measurement: 'GBP/kWh' });
  put('binary_sensor.ecco_tariff_charge_opportunity', m.tariff.band === 'CHEAP' ? 'on' : 'off');
  put('sensor.ecco_import_rate', String(m.tariff.rate), { unit_of_measurement: 'GBP/kWh' }); put('sensor.ecco_next_import_rate', String(m.tariff.next), { unit_of_measurement: 'GBP/kWh' });
  put('sensor.ecco_tariff_band', m.tariff.band);
  put('sensor.ecco_today_cheap_import_rate', String(m.tariff.cheap), { unit_of_measurement: 'GBP/kWh' }); put('sensor.ecco_today_peak_import_rate', String(m.tariff.peak), { unit_of_measurement: 'GBP/kWh' });
  put('sensor.ecco_next_day_minimum_import_rate', m.tariff.ready ? String(m.tariff.nextMin) : unav, { unit_of_measurement: 'GBP/kWh' });
  put('sensor.ecco_next_day_maximum_import_rate', m.tariff.ready ? String(m.tariff.nextMax) : unav, { unit_of_measurement: 'GBP/kWh' });
  put('sensor.ecco_next_day_import_slots', m.tariff.ready ? String(m.tariff.slots) : unav); put('binary_sensor.ecco_next_day_tariff_ready', m.tariff.ready ? 'on' : 'off', { slot_count: m.tariff.ready ? m.tariff.slots : 0, expected_slots: 48 });
  put('binary_sensor.ecco_next_day_export_tariff_ready', m.tariff.ready ? 'on' : 'off', { slot_count: m.tariff.ready ? m.tariff.slots : 0, expected_slots: 48 });
  put('sensor.ecco_cheap_energy_delivered_cost', 'unavailable'); put('input_number.ecco_battery_wear_cost', '0.04', { unit_of_measurement: 'GBP/kWh' });
  put('input_number.ecco_battery_model_capacity', String(m.capacityKwh), { unit_of_measurement: 'kWh', min: 1, max: 60 }); put('input_number.ecco_round_trip_efficiency', '0.90', { min: 0.5, max: 1 });

  // ---- overrides and the reserve (B07, C04)
  const ov = m.overrides;
  put('input_boolean.ecco_plan_overrides_enabled', ov.enabled ? 'on' : 'off');
  const ovTs = (ms) => (ms ? stamp(ms) : '1970-01-01 00:00:00');
  put('input_datetime.ecco_plan_override_skip_tonight_expires', ovTs(ov.skipUntilMs), { has_date: true, has_time: true, timestamp: ov.skipUntilMs ? ov.skipUntilMs / 1000 : 0 });
  put('input_datetime.ecco_plan_override_hold_battery_expires', ovTs(ov.holdUntilMs), { has_date: true, has_time: true, timestamp: ov.holdUntilMs ? ov.holdUntilMs / 1000 : 0 });
  put('input_datetime.ecco_plan_override_prepare_power_cut_expires', ovTs(ov.cutUntilMs), { has_date: true, has_time: true, timestamp: ov.cutUntilMs ? ov.cutUntilMs / 1000 : 0 });
  put('input_number.ecco_minimum_reserve_soc', String(m.reserve.yours), { min: 0, max: 80, unit_of_measurement: '%' });
  put('sensor.ecco_plan_effective_reserve', String(m.reserve.effective), { unit_of_measurement: '%' });
  put('sensor.ecco_reserve_floor_status', m.reserve.floorStatus, { reason: 'the registers read a floor of 5 percent, matching the effective reserve of 5 percent', floor_percent: 5, effective_reserve_percent: m.reserve.effective });
  put('binary_sensor.ecco_reserve_floor_registers_below_reserve', m.reserve.floorBelow ? 'on' : 'off');
  put('sensor.ecco_start_inhibit_sync_state', 'IN_SYNC'); put('sensor.ecco_start_inhibit_sync_age', '12', { unit_of_measurement: 's' });
  put(d('sensor', 'ecco_r1_contract'), 'R1.0');
  for (const kind of ['hold_battery', 'skip_tonight', 'prepare_power_cut']) put(`input_number.ecco_plan_override_${kind}_expires_epoch`, '0');
  put('script.ecco_plan_override_start', 'off'); put('script.ecco_plan_override_cancel', 'off'); put('input_text.ecco_plan_last_result', ''); put('input_number.ecco_plan_revision', '12');
  put('input_boolean.ecco_defaults_initialized', 'on'); put('input_text.ecco_reserve_set_result', ''); put('script.ecco_reserve_set', 'off');

  // ---- Dump to Grid (C01 to C09)
  const dg = m.dump;
  put(d('binary_sensor', 'dump_to_grid_active'), dg.active ? 'on' : 'off'); put(d('binary_sensor', 'dump_to_grid_operation_in_progress'), 'off'); put(d('binary_sensor', 'dump_to_grid_snapshot_valid'), dg.active ? 'on' : 'off');
  put(d('sensor', 'dump_to_grid_status'), dg.status); put(d('sensor', 'dump_to_grid_ends_at'), dg.active && dg.endsMs ? ts(dg.endsMs) : 'Inactive');
  put(d('sensor', 'dump_to_grid_last_end_reason'), dg.lastEnd);
  put(d('number', 'dump_to_grid_export_power'), String(dg.exportW), { unit_of_measurement: 'W', min: 500, max: 5000 }); put(d('number', 'dump_to_grid_stop_soc'), String(dg.stopSoc), { unit_of_measurement: '%', min: 5, max: 100 });
  put(d('sensor', 'dump_to_grid_active_export_power'), dg.active ? String(dg.exportW) : unav, { unit_of_measurement: 'W' }); put(d('sensor', 'dump_to_grid_active_stop_soc'), dg.active ? String(dg.stopSoc) : unav, { unit_of_measurement: '%' });
  put(d('sensor', 'dump_to_grid_controller_state'), dg.controller); put(d('sensor', 'dump_to_grid_commanded_battery_ceiling'), dg.active ? String(dg.exportW + 1400) : unav, { unit_of_measurement: 'W' });
  put(d('number', 'dump_to_grid_max_grid_export'), '5000', { unit_of_measurement: 'W' }); put(d('number', 'dump_to_grid_power_ceiling'), '5000', { unit_of_measurement: 'W' });
  put(d('number', 'dump_to_grid_duration'), String(dg.durationMin), { unit_of_measurement: 'min' });
  put('sensor.ecco_export_control_state', m.exportState, { why: m.exportWhy || '', next_action: m.exportNext || '', facts: { hold: m.hold, held_by: m.heldBy, reserve_pct: m.reserve.effective, floor: 'OK' } });
  put('binary_sensor.ecco_export_start_allowed', m.exportState === 'IDLE' || m.exportState === 'PLANNED' ? 'on' : 'off');
  put('sensor.ecco_export_proposal', 'Export 3.3 kWh in 83 min at 2.4 kW', { net_export_kwh: 3.3 }); put('sensor.ecco_export_proposal_energy', '3.3', { unit_of_measurement: 'kWh' });
  put('sensor.ecco_export_proposal_duration', '83', { unit_of_measurement: 'min' }); put('sensor.ecco_export_proposal_net_export', '2400', { unit_of_measurement: 'W' });
  put('sensor.ecco_export_rate', '0.15', { unit_of_measurement: 'GBP/kWh' }); put('sensor.ecco_next_day_maximum_export_rate', m.tariff.ready ? '0.15' : unav, { unit_of_measurement: 'GBP/kWh' });
  put('input_boolean.ecco_dump_to_grid_schedule_armed', dg.armed ? 'on' : 'off'); put('input_datetime.ecco_dump_to_grid_schedule_start', stamp(dg.startMs || now + 5 * HOUR), { has_time: true, has_date: true });
  put('input_number.ecco_dump_to_grid_schedule_duration', String(dg.durationMin), { unit_of_measurement: 'min' }); put('input_number.ecco_dump_to_grid_schedule_power', String(dg.exportW), { unit_of_measurement: 'W' });
  put('input_number.ecco_dump_to_grid_schedule_stop_soc', String(dg.stopSoc), { unit_of_measurement: '%' });
  put('sensor.ecco_dump_to_grid_schedule_status', dg.scheduleStatus, { scheduled_start: dg.startMs ? hhmm(dg.startMs) + ':00' : '', duration_minutes: dg.durationMin, requested_power_w: dg.exportW, requested_stop_soc: dg.stopSoc });
  put('input_text.ecco_dump_to_grid_schedule_last_result', dg.scheduleResult); put('script.ecco_dump_to_grid_cancel_schedule', 'off'); put('script.ecco_dump_to_grid_start_guarded', 'off');
  put('sensor.ecco_dump_limits_state', 'OK'); put('sensor.ecco_dump_ceiling_assessment', 'WITHIN_PROVEN'); put('input_number.ecco_dump_supervised_proven_w', '2500', { unit_of_measurement: 'W' }); put('binary_sensor.ecco_dump_limits_attention', 'off');

  // ---- Intelligence (D01 to D05): SHADOW, advice only. The integration entities carry the contract fields the card checks.
  const I = m.intel;
  const gen = now - I.genAgeS * 1000;
  const contract = (kind, status, extra = {}) => ({ mode: 'SHADOW', applies_nothing: true, contract_version: 'ecco-intel-entities/1', integration_version: '1.0.0', engine_version: '1.0.0', kind, status, generated_at: ts(gen), valid_until: ts(gen + HOUR), ...extra });
  const itemOk = I.status === 'OK';
  put('sensor.ecco_intel_status', I.status, contract('status', I.status, { blockers: I.status === 'BLOCKED' ? [['BLOCKER', 'The battery capacity is not confirmed.']] : [], reason_codes: [], tariff: { provenance: 'UNVERIFIED' }, plan: { precharge_by: ts(now + 3 * HOUR), headroom_ceiling_pct: 80, reserve_runout_at: null }, input_ages: { soc: 8, pv: 120 } }), I.genAgeS);
  const item = (id, value, unit, extra = {}) => put(id, itemOk ? value : unav, contract('item', I.status, { confidence: I.confidence, reason_codes: itemOk ? ['TARGET'] : [], blockers: [], unit_of_measurement: unit, ...extra }), I.genAgeS);
  item('sensor.ecco_intel_charge_target', '80', '%', { advice: { binding_constraint: 'DESIRED_MORNING_SOC', conservative_fallback: false, net_need_kwh: 6.25, grid_charge_kwh: 4.5 } });
  item('sensor.ecco_intel_overnight_demand', '3.1', 'kWh', { p10: 2.6, p90: 3.9, reason_codes: ['OVERNIGHT_LEARNED'] });
  item('sensor.ecco_intel_export_event', '0.0', 'kWh', { reason_codes: ['NO_EXPORT_NEEDED'] }); item('sensor.ecco_intel_dump_to_grid', '0.0', 'kWh');
  item('sensor.ecco_intel_predicted_day_load', '9.4', 'kWh', { p10: 8.1, p90: 11.2 }); item('sensor.ecco_intel_pv_tomorrow', String(m.forecastTomorrowKwh), 'kWh', { p10: r1(m.forecastTomorrowKwh * 0.7), p90: r1(m.forecastTomorrowKwh * 1.3) });
  item('sensor.ecco_intel_predicted_morning_soc', '76', '%', { p10: 68, p90: 83 });
  put('sensor.ecco_intel_data_quality', I.dataQuality, contract('data_quality', I.status), I.genAgeS);
  put('sensor.ecco_intel_accuracy', '0.9', contract('accuracy', I.status), I.genAgeS);
  put('binary_sensor.ecco_intel_fresh', I.fresh ? 'on' : 'off'); put('binary_sensor.ecco_intel_watchdog_fresh', I.watchdog ? 'on' : 'off'); put('input_boolean.ecco_intel_paused', I.paused ? 'on' : 'off');
  put('sensor.ecco_solar_forecast_tomorrow', String(m.forecastTomorrowKwh), { forecast_solar_kwh: r2(m.forecastTomorrowKwh * 0.9), solcast_kwh: r2(m.forecastTomorrowKwh * 1.1), unit_of_measurement: 'kWh' }, 120);
  put('sensor.ecco_solar_forecast_today', String(m.forecastTodayKwh), { forecast_solar_kwh: r2(m.forecastTodayKwh * 0.86), solcast_kwh: r2(m.forecastTodayKwh * 1.14), blend_method: '50/50 mean when both sources valid; single-source fallback', unit_of_measurement: 'kWh' }, 120);
  const rem = Math.max(0, m.forecastTodayKwh - T.solar);
  put('sensor.ecco_solar_forecast_remaining', r2(rem), { forecast_solar_kwh: r2(rem * 0.86), solcast_kwh: r2(rem * 1.14), unit_of_measurement: 'kWh' }, 120);
  put('sensor.ecco_solar_forecast_power_now', String(Math.round(pv * 1.05)), { unit_of_measurement: 'W' }); put('sensor.ecco_live_solar_forecast_ratio', pv > 20 ? '0.95' : unav);
  const reserveKwh = Math.max(0, (row.soc - 5) / 100 * m.capacityKwh);
  const out = -row.bat;
  if (out > 100) put('sensor.ecco_battery_time_to_reserve', String(Math.round(reserveKwh / (out / 1000) * 60)), { unit_of_measurement: 'min', status: 'discharging', summary: 'About ' + Math.round(reserveKwh / (out / 1000)) + ' h to the 5% reserve at recent usage (estimate)', beyond_horizon: false, solar_assisted: pv > 200 });
  else put('sensor.ecco_battery_time_to_reserve', 'unknown', { unit_of_measurement: 'min', status: out < -100 ? 'charging' : 'holding', summary: out < -100 ? 'Charging' : 'Holding: the batteries are neither charging nor discharging significantly', beyond_horizon: false, solar_assisted: false });
  // the Weather and Solar card's own default sources (Solcast, Forecast.Solar, scorecard)
  const solarShape = (h) => Math.exp(-Math.pow((h + 0.5 - 12.1) / 1.9, 2) / 2) * (h >= 7 && h <= 16 ? 1 : 0);
  const hourly = (d0, total) => { const w = Array.from({ length: 24 }, (_, h) => solarShape(h)); const sum = w.reduce((a, b) => a + b, 0); return w.map((x, h) => { const est = Math.round(x / sum * total * 10000) / 10000; return { period_start: ts(d0 + h * HOUR), pv_estimate: est, pv_estimate10: Math.round(est * 0.8 * 10000) / 10000, pv_estimate90: Math.round(est * 1.2 * 10000) / 10000 }; }); };
  const day0 = SD.midnightUtc(now);
  put('sensor.solcast_pv_forecast_forecast_today', r2(m.forecastTodayKwh * 1.14), { estimate: r2(m.forecastTodayKwh * 1.14), detailedHourly: hourly(day0, m.forecastTodayKwh * 1.14) }, 7200);
  put('sensor.solcast_pv_forecast_forecast_tomorrow', r2(m.forecastTomorrowKwh * 1.1), { estimate: r2(m.forecastTomorrowKwh * 1.1), detailedHourly: hourly(day0 + DAY, m.forecastTomorrowKwh * 1.1) }, 7200);
  put('sensor.solcast_pv_forecast_forecast_remaining_today', r2(rem * 1.14), {}, 300); put('sensor.solcast_pv_forecast_api_last_polled', ts(now - 7200000), { device_class: 'timestamp' }, 7200);
  put('sensor.energy_production_today', r2(m.forecastTodayKwh * 0.86), {}, 1500); put('sensor.energy_production_today_remaining', r2(rem * 0.86), {}, 1500);
  put('sensor.energy_production_tomorrow', r2(m.forecastTomorrowKwh * 0.9), {}, 1500); put('sensor.energy_current_hour', r2(pv / 1000 * 0.9), {}, 1500); put('sensor.energy_next_hour', r2(pv / 1000 * 0.8), {}, 1500);
  for (const [k, v] of Object.entries({ blend_mae: '0.412', solcast_mae: '0.538', forecast_solar_mae: '0.366' })) put(`sensor.ecco_${k}`, v);
  for (const [k, v, e] of [['blend', '0.29', 8.1], ['solcast', '0.44', 12.4], ['forecast_solar', '0.17', 4.7]]) put(`sensor.ecco_${k}_error`, v, { error_percent: e, scored_date: ts(now - DAY).slice(0, 10) });
  put('sensor.ecco_forecast_best_source', 'Forecast.Solar', { completed_days: 41 }); put('sensor.ecco_forecast_learning_days', '41');

  // ---- sun and weather (real names, not the ecco family)
  const sun = SD.sunAt(now);
  put('sun.sun', sun.el > -0.833 ? 'above_horizon' : 'below_horizon', { elevation: r1(sun.el), azimuth: 180, rising: sun.rising, next_rising: ts(SD.nextCrossing(now, true)), next_setting: ts(SD.nextCrossing(now, false)) });
  const W = m.weather;
  put('weather.forecast_home', W.condition, { temperature: W.temp, temperature_unit: '°C', humidity: W.humidity, cloud_coverage: W.cloud, pressure: 1011.2, pressure_unit: 'hPa', wind_bearing: 230, wind_speed: 14.4, wind_speed_unit: 'km/h', precipitation_unit: 'mm', uv_index: 0.3, supported_features: 3 }, 120);
  HEALTH_IDS.forEach((id) => put(id, 'HEALTHY', { summary: 'OK' }));

  // ---- surgical overrides and ids that do not exist
  for (const [id, v] of Object.entries(m.simpleOverrides)) {
    if (v === null) delete S[id]; else put(id, v.state, v.attributes || {}, v.ageS);
  }
  for (const id of m.removeIds) delete S[id];
  return S;
}

export const HEALTH_IDS = ['communications', 'inverter_telemetry', 'runtime_configuration', 'configuration', 'manual_write_system', 'rtc', 'free_power', 'start_failures', 'supervision', 'fallback'].map((n) => 'sensor.ecco_health_' + n);

const FIXED = { soc: 'SOC', ct: 'CT', f4: 'F4', pv: 'PV', tou: 'TOU', urm: 'URM', ac: 'AC', dc: 'DC', r1: 'R1', l1: 'L1', ha: 'HA', ecco: 'ECCO' };
export function friendly(id) {
  let obj = id.split('.')[1];
  if (obj.startsWith(DEV + '_')) obj = obj.slice(DEV.length + 1);
  if (obj.startsWith('ecco_')) obj = obj.slice(5);
  const words = obj.split('_').map((w) => FIXED[w] || w);
  const s = words.join(' ');
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** The series the history and statistics stand-in serves, by entity id (battery positive = DISCHARGE: the sensor's own convention). */
export function seriesMap() {
  const pv = { field: 'pv' }, house = { field: 'house' }, grid = { field: 'grid' }, soc = { field: 'soc' }, bat = { field: 'battery_out' };
  return {
    'sensor.ecco_pv_power': pv, [d('sensor', 'ecco_pv_power')]: pv, 'sensor.ecco_house_power': house, 'sensor.ecco_battery_power': bat, [d('sensor', 'ecco_battery_output_power')]: bat,
    'sensor.ecco_grid_power': grid, [d('sensor', 'ecco_grid_power_ct_clamp')]: grid, 'sensor.ecco_battery_soc': soc, [d('sensor', 'ecco_battery_soc')]: soc,
  };
}
export function energyMap() {
  const out = {};
  for (const [k, field] of Object.entries({ pv: 'solar', load: 'house', grid_import: 'import', grid_export: 'export', battery_charge: 'charge', battery_discharge: 'discharge' })) {
    out[`sensor.ecco_energy_${k}_total`] = field; out[`sensor.ecco_energy_${k}_today`] = field;
  }
  return out;
}
export { hhmm, etaMs };
