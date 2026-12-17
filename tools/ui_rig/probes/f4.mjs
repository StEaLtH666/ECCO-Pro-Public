// 6.3 F4 (I7, UI-01): exactly one STOP GRID CHARGING button on the screen whenever the strip shows F4 and none otherwise; it is at least 56 px high, never
// beside another button, and it is ENABLED when its entity is merely unknown (Home Assistant reports a never-pressed button as unknown; only unavailable or
// missing disables it: review finding UI-01). The expectation comes from the scenario or the view (f4_always on Geek); without one the probe is n/a.
import { verdict } from './common.mjs';
export const id = 'f4';
export const title = 'STOP GRID CHARGING (one per screen)';

export function judge(data, ctx = {}) {
  const off = [];
  const n = data.f4.length;
  if (ctx.expectF4 === undefined || ctx.expectF4 === null) return verdict({ id, title, checked: 0, offenders: [], naReason: 'no expectation given for whether the strip shows F4', measured: { found: n } });
  let checked = 1;
  if (ctx.expectF4 && n !== 1) off.push({ path: 'page', kinds: ['f4-count'], found: n, expected: 1 });
  if (!ctx.expectF4 && n !== 0) off.push({ path: 'page', kinds: ['f4-count'], found: n, expected: 0 });
  for (const b of data.f4) {
    checked++;
    if (b.h + 0.5 < 56) off.push({ path: b.path, kinds: ['f4-height'], h: b.h, min: 56 });
    if (b.beside && b.beside.length) off.push({ path: b.path, kinds: ['f4-beside-button'], others: b.beside });
    if (ctx.expectEnabled === true && b.disabled) off.push({ path: b.path, kinds: ['f4-disabled-while-available'], message: 'the button is disabled although its entity is available (unknown counts as available)' });
  }
  return verdict({ id, title, checked, offenders: off, measured: { found: n } });
}
export async function run(rig, ctx = {}) { return judge(await rig.page.call('f4'), ctx); }
