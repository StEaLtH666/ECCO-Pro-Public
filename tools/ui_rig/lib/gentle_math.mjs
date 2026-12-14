// The arithmetic of the Gentle package (DATA_MAP 3.5, A05, A08, A09), written once so the scenario table and the ETA tests compare like with like.
// Pure functions of plain numbers. The constants are the package's own: 53.5 W of grid AC per register amp (measured at 120 A and 150 A, an estimate
// below), a grid-to-battery efficiency of 0.90 (the planner's pessimistic value), a 10 A hysteresis step and a 600 s dwell.
export const WPA = 53.5;
export const EFF = 0.90;
export const RSTEP = 10;
export const DWELL_S = 600;
export const CEILING_W = 11000;      // the enforced import ceiling: never raised, never adjustable
export const MARGIN_W = 500;

export const hhmm = (ms, tz = 'UTC') => new Intl.DateTimeFormat('en-GB', { timeZone: tz, hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(ms));

/**
 * The 23 fields of sensor.ecco_gentle_auto_inputs as a semicolon string. `p`: {src, target, soc, endMs, bufferMin, nowMs, lo, hi, capacityKwh, houseW, done, over}
 * Rounding follows the package: needed amps rounded UP to 5 A, the cap DOWN to 5 A.
 */
export function autoInputs(p) {
  const aimMs = p.endMs - p.bufferMin * 60000;
  const left = Math.max(0, Math.round((aimMs - p.nowMs) / 1000));
  const lend = Math.max(0, Math.round((p.endMs - p.nowMs) / 1000));
  const whneed = Math.max(0, Math.round((p.target - p.soc) / 100 * p.capacityKwh * 1000));
  const needw = left > 60 ? Math.round(whneed / EFF / (left / 3600)) : Math.round(whneed / EFF / (Math.max(lend, 60) / 3600));
  const needwe = lend > 0 ? Math.round(whneed / EFF / (lend / 3600)) : 0;
  const capw = Math.max(0, Math.round(p.ceilingW - MARGIN_W - 1.2 * p.houseW));
  const needa = Math.ceil(needw / WPA / 5) * 5;
  const capa = Math.floor(capw / WPA / 5) * 5;
  const f = ['OK', p.src, String(Math.round(p.target)), p.soc.toFixed(1), String(Math.round(aimMs / 1000)), String(Math.round(p.endMs / 1000)), String(left), String(lend),
    String(p.lo), String(p.hi), String(whneed), String(needw), String(needwe), String(capw), String(needa), String(capa), String(WPA), String(EFF), String(RSTEP),
    String(Math.round(p.houseW)), p.done ? '1' : '0', p.over ? '1' : '0', String(DWELL_S)];
  return f.join(';');
}
export function parseAutoInputs(s) {
  const v = String(s).split(';');
  if (v[0] === 'BAD') return { ok: false, code: v[1] || '', text: v[2] || '', fields: v.length };
  if (v.length !== 23) return { ok: false, code: 'FIELD_COUNT', text: `${v.length} fields`, fields: v.length };
  const n = (i) => Number(v[i]);
  return { ok: true, fields: 23, src: v[1], target: n(2), soc: n(3), aimS: n(4), endS: n(5), leftS: n(6), lendS: n(7), lo: n(8), hi: n(9), whneed: n(10), needw: n(11), needwe: n(12), capw: n(13),
    needa: n(14), capa: n(15), wpa: n(16), eff: n(17), rstep: n(18), house: n(19), done: n(20) === 1, over: n(21) === 1, dwell: n(22) };
}
/** Expected finish: now + whneed / (I x wpa x eff) hours, to the nearest minute (the arithmetic behind "on track to reach T% by HH:MM"). */
export function etaMs(nowMs, whneed, amps, wpa = WPA, eff = EFF) {
  if (!(amps > 0) || !(whneed >= 0)) return null;
  return Math.round((nowMs + whneed / (amps * wpa * eff) * 3600000) / 60000) * 60000;
}
/** The package's sentences (Auto mode), the ones the cards recompute and must equal to the minute. */
export function sentence({ kind, amps, targetPct, nowMs, whneed, soc, reducedFrom, tz = 'UTC', finishMs }) {
  const eta = etaMs(nowMs, whneed, amps);
  const t = `${targetPct}%`;
  switch (kind) {
    case 'charging': return `Charging at ${amps} A (Auto), on track to reach ${t} by ${hhmm(eta, tz)}.`;
    case 'reduced': return `Reduced to ${amps} A because the house is using more power${reducedFrom ? ` (was ${reducedFrom} A)` : ''}.`;
    case 'planned': return `Ready: will charge to ${t} by ${hhmm(finishMs, tz)}, about ${amps} A (Auto).`;
    case 'target': return `Target reached (${t}).`;
    default: throw new Error('unknown sentence kind ' + kind);
  }
}
