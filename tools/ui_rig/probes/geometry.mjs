// 6.3 Geometry (R11, I2, I4): the first dock overlaps the stage foot by the lip (44 px in a narrow shell, 52 px in a mid one, none beside the scene in a wide
// one); pins never overlap each other or the title chip, never sit lower than the stage foot minus the lip minus 8 px, and at most 4 on a phone.
import { verdict, lipFor, rectsOverlap, sizeClass } from './common.mjs';
export const id = 'geometry';
export const title = 'Geometry of the scene (lip, pins)';
const TOL = 1.5;

export function judge(data, ctx = {}) {
  const off = [];
  if (!data.stage || data.shells === 0) return verdict({ id, title, checked: 0, offenders: [], naReason: 'no scene shell on this page' });
  let checked = 0;
  const lip = lipFor(data.shellWidth);
  const foot = data.stage.y + data.stage.h;
  const docks = data.docks.slice().sort((a, b) => a.r.y - b.r.y || a.r.x - b.r.x);
  if (lip > 0 && docks.length) {
    checked++;
    const over = foot - docks[0].r.y;
    if (Math.abs(over - lip) > TOL) off.push({ path: docks[0].path, kinds: ['lip'], found: Math.round(over * 10) / 10, expected: lip, shellWidth: data.shellWidth });
  }
  const pins = data.pins, chips = data.chips;
  pins.forEach((p, i) => {
    checked++;
    for (let j = i + 1; j < pins.length; j++) if (rectsOverlap(p.r, pins[j].r)) off.push({ path: p.path, kinds: ['pin-overlap'], other: pins[j].path });
    for (const c of chips) if (rectsOverlap(p.r, c.r)) off.push({ path: p.path, kinds: ['pin-title-overlap'], other: c.path });
    if (lip > 0 && p.r.y + p.r.h > foot - lip - 8 + TOL) off.push({ path: p.path, kinds: ['pin-in-lip-band'], bottom: p.r.y + p.r.h, limit: foot - lip - 8 });
  });
  const w = ctx.viewportWidth || data.shellWidth;
  if (sizeClass(w) === 'phone' && pins.length > 4) off.push({ path: 'pins', kinds: ['pin-count'], found: pins.length, max: 4 });
  return verdict({ id, title, checked, offenders: off, measured: { shellWidth: data.shellWidth, lip, pins: pins.length, docks: docks.length } });
}
export async function run(rig, ctx = {}) { return judge(await rig.page.call('geometry'), { viewportWidth: rig.viewport && rig.viewport.w, ...ctx }); }
