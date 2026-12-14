// The scenario table of the render rig: every state the pages must survive (UI_SPEC 4.5, 7.1 and the fallbacks of data map section 8),
// the viewports of 6.1 and 6.2, and what each scenario is EXPECTED to make the status strip say. SYNTHETIC DATA, NOT A LIVE SYSTEM.
// A scenario changes a few parameters of the default moment (lib/entities.mjs); the arithmetic of the Gentle sentence is the package's own.
import { defaultMoment, buildStates, seriesMap, energyMap, SD, d } from './entities.mjs';

const H = 3600000, MIN = 60000;
const D12 = SD.D12, D13 = SD.D13;
export const T = {
  AFTERNOON: D12 + 15 * H,             // Sat 12 Dec 15:00, tonight's window known (9.5 h away), nothing running
  EVENING: D12 + 21 * H + 40 * MIN,    // Sat 12 Dec 21:40 (the concept's "planned" moment)
  NOON: D12 + 12 * H,                  // Sat 12 Dec 12:00
  FREE_POWER: D12 + 12 * H + 40 * MIN, // Sat 12 Dec 12:40
  DUMP: D12 + 17 * H + 20 * MIN,       // Sat 12 Dec 17:20
  MORNING: D12 + 10 * H,               // Sat 12 Dec 10:00: the window sensors are out of their 12 hour reach
  NIGHT: D13 + 2 * H + 10 * MIN,       // Sun 13 Dec 02:10 (Gentle running: house 1.4 kW, battery 3.0 kW, grid 4.4 kW, 57 %)
  NIGHT_LATER: D13 + 2 * H + 40 * MIN,
  F4: D13 + 2 * H + 20 * MIN,
  LATCH: D13 + 2 * H + 31 * MIN,       // the concept's "stopped" moment
};

const runGentle = (m, over = {}) => {
  m.gentle = { ...m.gentle, active: true, status: 'ACTIVE - VERIFIED OK', amps: 60, kind: 'charging', endsMs: m.window.endMs + 10 * MIN, lastReason: 'NONE', ...over };
  m.deadman = true; m.deadmanRemainingS = 295;
  m.nightlyResult = 'Started 00:30 (all checks passed).'; m.gentleResult = 'Charging.';
};

/** id, label, the moment, how to change it, and the strip's expected level and F4 visibility (the model of record is deriveStatus of the strip card). */
export const SCENARIOS = {
  idle: { label: 'Idle: nothing running, tonight planned', nowMs: T.AFTERNOON, apply() {}, expect: { level: 'ok', f4Visible: false } },
  gentle_planned: { label: 'Gentle planned (21:40)', nowMs: T.EVENING, apply() {}, expect: { level: 'ok', f4Visible: false } },
  gentle_running: { label: 'Gentle running, 60 A (02:10)', nowMs: T.NIGHT, apply(m) { runGentle(m); }, expect: { level: 'active', f4Visible: true } },
  gentle_reduced: {
    label: 'Gentle reduced because the house load rose (02:40)', nowMs: T.NIGHT_LATER,
    apply(m) { runGentle(m, { amps: 40, kind: 'reduced', reducedFrom: 60 }); m.row.house = 2900; m.row.bat = 2000; m.row.grid = m.row.house + m.row.bat - m.row.pv; },
    expect: { level: 'active', f4Visible: true },
  },
  free_power_armed: {
    label: 'Free Power armed for 13:00', nowMs: T.NOON,
    apply(m) { m.fp = { ...m.fp, armed: true, startMs: T.NOON + H, scheduleStatus: 'ARMED' }; m.chargeState = 'ARMED'; m.chargeNext = 'Free Power starts at 13:00.'; },
    expect: { level: 'ok', f4Visible: false },
  },
  free_power_running: {
    label: 'Free Power running (12:40)', nowMs: T.FREE_POWER,
    apply(m) {
      m.fp = { ...m.fp, active: true, status: 'Running', endsMs: T.FREE_POWER + 40 * MIN, snapshot: true };
      m.chargeState = 'RUNNING'; m.controlOwner = 'CHARGE'; m.deadman = true; m.deadmanRemainingS = 290; m.chargeWhy = 'Free Power is charging the battery.'; m.chargeNext = 'It ends by itself.';
      m.row.bat = 3000; m.row.grid = m.row.house + m.row.bat - m.row.pv;
    },
    expect: { level: 'active', f4Visible: true },
  },
  dump_running: {
    label: 'Dump to Grid running (17:20)', nowMs: T.DUMP,
    apply(m) {
      m.dump = { ...m.dump, active: true, status: 'Running', endsMs: T.DUMP + 30 * MIN, controller: 'EXPORTING' };
      m.exportState = 'RUNNING'; m.controlOwner = 'EXPORT'; m.deadman = true; m.deadmanRemainingS = 288;
      m.row.pv = 0; m.row.house = 1500; m.row.bat = -4000; m.row.grid = m.row.house + m.row.bat - m.row.pv;
    },
    expect: { level: 'active', f4Visible: true },
  },
  override_on: {
    label: 'Skip tonight is on (21:40)', nowMs: T.EVENING,
    apply(m) {
      m.startInhibit = 'SKIP_TONIGHT'; m.hold = 'held'; m.heldBy = ['SKIP_TONIGHT']; m.readiness = 'NOT_READY'; m.blockers = 'OVERRIDE_ACTIVE';
      m.overrides = { ...m.overrides, skipUntilMs: D13 + 7 * H }; m.nightlyResult = 'OVERRIDE: Skip tonight is on.';
    },
    expect: { level: 'notice', f4Visible: false },
  },
  needs_look: {
    label: 'Stop in progress, confirming (02:15)', nowMs: T.NIGHT + 5 * MIN,
    apply(m) { runGentle(m); m.f4State = 'PENDING'; },
    expect: { level: 'attention', f4Visible: true },
  },
  recovery_latched: {
    label: 'Recovery latched after STOP GRID CHARGING (02:31)', nowMs: T.LATCH,
    apply(m) {
      m.latch = 'on'; m.banner = 'A Gentle charge was stopped. Recovery is waiting for an owner decision.'; m.recoveryStatus = 'RECOVERY LATCHED';
      m.f4State = 'VERIFIED'; m.f4LastReason = 'F4_PRESSED'; m.startInhibit = 'RECOVERY_LATCH'; m.readiness = 'NOT_READY'; m.blockers = 'RECOVERY_LATCH';
      m.row.bat = 0; m.row.grid = m.row.house - m.row.pv; m.nightlyResult = 'LATCH: a recovery is waiting.';
    },
    expect: { level: 'critical', f4Visible: true },
  },
  f4_unconfirmed: {
    label: 'Stop not confirmed (02:20)', nowMs: T.F4,
    apply(m) { m.f4State = 'UNCONFIRMED'; m.f4LastReason = 'F4_PRESSED'; m.deadman = true; m.deadmanRemainingS = 280; m.row.bat = 3000; },
    expect: { level: 'critical', f4Visible: true },
  },
  deadman_armed: {
    label: 'Dead-man timer armed with no session shown (21:40)', nowMs: T.EVENING,
    apply(m) { m.deadman = true; m.deadmanRemainingS = 240; },
    expect: { level: 'ok', f4Visible: true },
  },
  ha_lost: {
    label: 'Home Assistant lost: the dongle has not been answered (02:10)', nowMs: T.NIGHT,
    apply(m) {
      runGentle(m); m.supervision = 'LOST'; m.requestAck = 'STALE'; m.deadmanRemainingS = 140; m.telemetry.ageS = 150;
      m.ha = { connected: false, isAdmin: true };
    },
    expect: { level: 'active', f4Visible: true },
  },
  telemetry_stale: {
    label: 'Telemetry stale: no battery or house readings (02:10)', nowMs: T.NIGHT,
    apply(m) { runGentle(m); m.telemetry = { online: false, ctFresh: false, importTrusted: false, ageS: 400 }; },
    expect: { level: 'active', f4Visible: true },
  },
  intelligence_stale: {
    label: 'Intelligence stale (21:40)', nowMs: T.EVENING,
    apply(m) { m.intel = { ...m.intel, status: 'STALE', fresh: false, watchdog: false, genAgeS: 9000 }; m.intent = { status: 'STALE', target: 80 }; },
    expect: { level: 'ok', f4Visible: false },
  },
  bad_auto_inputs: {
    label: 'BAD auto_inputs (21:40)', nowMs: T.EVENING,
    apply(m) { m.autoInputsOverride = 'BAD;IMPORT_INVALID;The import ceiling setting is not valid.'; m.autoStatusOverride = 'Waiting: The import ceiling setting is not valid.'; },
    expect: { level: 'ok', f4Visible: false },
  },
  no_grid_slot: {
    label: 'No Grid slot within 12 h: window sensors unavailable (10:00)', nowMs: T.MORNING,
    apply(m) { m.window = null; },
    expect: { level: 'ok', f4Visible: false },
  },
  latch_unreadable: {
    label: 'Recovery latch unreadable (21:40)', nowMs: T.EVENING,
    apply(m) { m.latch = 'unavailable'; },
    expect: { level: 'critical', f4Visible: true },
  },
  install_day: {
    label: 'Install day: buttons never pressed read unknown (Gentle running)', nowMs: T.NIGHT,
    apply(m) { runGentle(m); m.buttons = 'never'; },
    // review finding UI-01: a never-pressed button is unknown, not unavailable, so STOP GRID CHARGING must be enabled
    expect: { level: 'active', f4Visible: true, f4Enabled: true },
  },
  intel_blocked: {
    label: 'Intelligence BLOCKED (21:40)', nowMs: T.EVENING,
    apply(m) { m.intel = { ...m.intel, status: 'BLOCKED', confidence: 'LOW', items: 'BLOCKED' }; m.intent = { status: 'BLOCKED', target: 80 }; },
    expect: { level: 'ok', f4Visible: false },
  },
  intel_paused: {
    label: 'Intelligence PAUSED (21:40)', nowMs: T.EVENING,
    apply(m) { m.intel = { ...m.intel, status: 'PAUSED', paused: true, fresh: false }; m.intent = { status: 'NO_ADVICE', target: 80 }; },
    expect: { level: 'ok', f4Visible: false },
  },
  intel_no_advice: {
    label: 'Intelligence NO_ADVICE (21:40)', nowMs: T.EVENING,
    apply(m) { m.intel = { ...m.intel, status: 'NO_ADVICE', confidence: 'LOW' }; m.intent = { status: 'NO_ADVICE', target: 80 }; },
    expect: { level: 'ok', f4Visible: false },
  },
};

/** The 17 states of UI_SPEC 4.5, in the spec's order. */
export const STATES_4_5 = ['idle', 'gentle_planned', 'gentle_running', 'gentle_reduced', 'free_power_armed', 'free_power_running', 'dump_running', 'override_on', 'recovery_latched',
  'f4_unconfirmed', 'deadman_armed', 'ha_lost', 'telemetry_stale', 'intelligence_stale', 'bad_auto_inputs', 'no_grid_slot', 'latch_unreadable'];
/** The six drawn strip states (UI_SPEC 3.2 and 7.1), each as a scenario. */
export const STRIP_STATES = { 'all clear': 'idle', working: 'gentle_running', note: 'override_on', 'needs a look': 'needs_look', 'stopped, recovery latched': 'recovery_latched', 'stopped, stop not confirmed': 'f4_unconfirmed' };
export const INTEL_VARIANTS = ['gentle_planned', 'intelligence_stale', 'intel_blocked', 'intel_paused', 'intel_no_advice'];

/** Viewports of UI_SPEC 6.2 (CSS px). dpr 2 unless noted. `sidebar`: hidden for the wall. */
export const VIEWPORTS = {
  phone360: { w: 360, h: 740, dpr: 2 }, phone390: { w: 390, h: 844, dpr: 2 }, phone412: { w: 412, h: 915, dpr: 2 },
  tablet820: { w: 820, h: 1180, dpr: 2 }, tablet1180: { w: 1180, h: 820, dpr: 2 }, docked900: { w: 900, h: 1100, dpr: 2 },
  desktop1440: { w: 1440, h: 900, dpr: 2 }, large1696: { w: 1696, h: 960, dpr: 2 },
  // UI3: the three widths of the coordinator's mobile-scrolling table (the scroll-budget classes are the same: phone, tablet, desktop)
  tablet768: { w: 768, h: 1024, dpr: 2 }, desktop1280: { w: 1280, h: 800, dpr: 2 },
  wall1920: { w: 1920, h: 1080, dpr: 2, sidebar: 'hidden' }, wall2560: { w: 2560, h: 1440, dpr: 2, sidebar: 'hidden' },
};
/** The three owner sizes: phone, tablet, desktop. */
export const OWNER_SIZES = ['phone390', 'tablet820', 'desktop1440'];
export const sizeClass = (w) => (w < 600 ? 'phone' : w < 1200 ? 'tablet' : w < 1900 ? 'desktop' : 'wall');

const HOURLY_WORDS = ['cloudy', 'rainy', 'partlycloudy', 'cloudy', 'pouring', 'sunny'];
function forecastFor(nowMs, m) {
  const d0 = SD.midnightUtc(nowMs);
  const iso = (ms) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, '+00:00');
  const daily = [0, 1, 2, 3, 4, 5].map((i) => ({ datetime: iso(d0 + i * 86400000 + 12 * H), condition: i === 1 ? m.tomorrowCondition : HOURLY_WORDS[i], temperature: [8, 9, 7, 6, 8, 5][i], templow: [4, 6, 3, 2, 5, 1][i], precipitation: [0, 3.4, 0.2, 0, 8.1, 0][i], wind_speed: 16, wind_bearing: 230, humidity: 78 }));
  const start = Math.floor(nowMs / H) * H;
  const hourly = Array.from({ length: 48 }, (_, i) => ({ datetime: iso(start + i * H), condition: i % 11 === 6 ? 'rainy' : 'cloudy', temperature: 6 + ((i % 24) > 8 && (i % 24) < 17 ? 3 : 0), humidity: 80, cloud_coverage: 60 + (i * 7) % 40, precipitation: i % 11 === 6 ? 0.4 : 0, wind_speed: 15, wind_bearing: 230, uv_index: 0 }));
  return { daily, hourly };
}

/** The world of one scenario: states, the series the history stand-in serves, forecasts, the clock and the connection. `extra(m)` may adjust the moment first. */
export function buildWorld(scenarioId, extra) {
  const sc = SCENARIOS[scenarioId];
  if (!sc) throw new Error('unknown scenario ' + scenarioId);
  const m = defaultMoment(sc.nowMs);
  sc.apply(m);
  if (extra) extra(m);
  const states = buildStates(m);
  return {
    id: scenarioId, label: sc.label, nowMs: sc.nowMs, states, series: seriesMap(), energy: energyMap(), forecast: forecastFor(sc.nowMs, m),
    connected: m.ha.connected, isAdmin: m.ha.isAdmin, expect: sc.expect, moment: m,
  };
}
export { d };
