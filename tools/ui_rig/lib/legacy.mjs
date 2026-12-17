// States for the ids the EXISTING cards of the release candidate name in their configuration but the data map does not list
// (the legacy Energy Actions blocks, the Geek instruments, the button-card tiles). Two tiers, both reported, neither invented silently:
//   1. modelled: the Energy Actions free_power / schedule / dump_to_grid blocks, keyed by config key (the earlier demo's own table);
//   2. generic: an id that is named but not modelled gets a quiet, domain-typed value (off, 0, unknown) and is LISTED in the coverage report.
// A generic value is never a claim about the house: it only keeps a card from drawing "entity not found" over the layout under test.
import { ts, stamp, d } from './entities.mjs';

const ID = /^(sensor|binary_sensor|input_number|input_boolean|input_select|input_text|input_datetime|number|button|script|weather|sun|select|switch|light|automation|update|event|text|calendar)\.[a-z0-9_]+$/;

export function idsIn(obj, out = new Set()) {
  if (obj && typeof obj === 'object') { for (const v of Array.isArray(obj) ? obj : Object.values(obj)) idsIn(v, out); }
  else if (typeof obj === 'string' && ID.test(obj)) out.add(obj);
  return out;
}

function genericState(id, m) {
  const dom = id.split('.')[0];
  switch (dom) {
    case 'binary_sensor': case 'input_boolean': case 'switch': case 'light': case 'automation': return { state: 'off' };
    case 'button': return { state: m.buttons === 'never' ? 'unknown' : ts(m.nowMs - 2 * 86400000) };
    case 'input_number': case 'number': return { state: '0' };
    case 'input_datetime': return { state: stamp(m.nowMs), attributes: { has_date: true, has_time: true } };
    case 'input_text': case 'text': return { state: '' };
    case 'script': return { state: 'off' };
    default: return { state: 'unknown' };
  }
}

/** Fill the Energy Actions blocks from the moment (values follow the data map's own meaning of each key). */
function eaaStates(cfg, m, put) {
  const fp = cfg.free_power || {}, sch = cfg.schedule || {}, dg = cfg.dump_to_grid || {};
  const btn = () => (m.buttons === 'never' ? 'unknown' : ts(m.nowMs - 2 * 86400000));
  const fpv = { active: m.fp.active ? 'on' : 'off', operation_in_progress: 'off', snapshot_valid: m.fp.active ? 'on' : 'off', status: m.fp.status, ends_at: m.fp.active && m.fp.endsMs ? ts(m.fp.endsMs) : 'Inactive',
    failures: '0', start_attempts: '0', start_successes: '0', restore_successes: '0', write_enable: 'off', max_charge_power: String(m.fp.powerW), duration: String(m.fp.durationMin), start: btn(), end_restore: btn() };
  for (const [k, v] of Object.entries(fpv)) if (fp[k]) put(fp[k], v);
  const sv = { armed: m.fp.armed ? 'on' : 'off', start: stamp(m.fp.startMs || m.nowMs + 3600000), duration: String(m.fp.durationMin), power: String(m.fp.powerW), last_result: m.fp.scheduleResult, status: m.fp.scheduleStatus, cancel: 'off' };
  for (const [k, v] of Object.entries(sv)) if (sch[k]) put(sch[k], v);
  const dgv = { active: m.dump.active ? 'on' : 'off', operation_in_progress: 'off', snapshot_valid: m.dump.active ? 'on' : 'off', status: m.dump.status, ends_at: m.dump.active && m.dump.endsMs ? ts(m.dump.endsMs) : 'Inactive',
    battery_soc: String(Math.round(m.row.soc)), failures: '0', start_attempts: '0', start_successes: '0', restore_successes: '0', write_enable: 'off', export_power: String(m.dump.exportW),
    stop_soc: String(m.dump.stopSoc), duration: String(m.dump.durationMin), start: btn(), end_restore: btn(), active_export_power: m.dump.active ? String(m.dump.exportW) : 'unavailable',
    active_stop_soc: m.dump.active ? String(m.dump.stopSoc) : 'unavailable', last_end_reason: m.dump.lastEnd, recovery_arm: 'off', recovery_force_restore: btn(), recovery_accept: btn(), recovery_state: 'NONE', guarded_start: 'off' };
  for (const [k, v] of Object.entries(dgv)) if (dg[k]) put(dg[k], v);
  const ds = dg.schedule || {};
  const dsv = { armed: m.dump.armed ? 'on' : 'off', start: stamp(m.dump.startMs || m.nowMs + 5 * 3600000), duration: String(m.dump.durationMin), power: String(m.dump.exportW), stop_soc: String(m.dump.stopSoc), last_result: m.dump.scheduleResult, status: m.dump.scheduleStatus, cancel: 'off' };
  for (const [k, v] of Object.entries(dsv)) if (ds[k]) put(ds[k], v);
}

/** Add states for the ids of `cards` (card configs) that `states` lacks. Returns {modelled, generic}. */
export function legacyFill(states, cards, m) {
  const modelled = [], generic = [];
  const put = (id, state, attributes = {}) => { if (!(id in states)) { states[id] = { state: String(state), attributes: { friendly_name: id.split('.')[1], ...attributes } }; modelled.push(id); } };
  for (const c of cards) if (c && c.type === 'custom:ecco-energy-actions-card') eaaStates(c, m, put);
  const named = new Set();
  for (const c of cards) idsIn(c, named);
  for (const id of [...named].sort()) {
    if (id in states || m.removeIds.includes(id)) continue;
    const g = genericState(id, m);
    states[id] = { state: g.state, attributes: { friendly_name: id.split('.')[1], ...(g.attributes || {}) } };
    generic.push(id);
  }
  return { modelled, generic };
}
export { d };
