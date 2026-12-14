// 6.3 Reduced motion: under prefers-reduced-motion: reduce no animation may run forever (the strip orb, route packets and breathing borders are stopped), a
// static mark still shows direction, and two screenshots 2 s apart are identical.
import { createHash } from 'node:crypto';
import { verdict } from './common.mjs';
export const id = 'reduced-motion';
export const title = 'Reduced motion';

export function judge(data) {
  const off = [];
  for (const a of data.animations.rows) if (a.infinite && a.playState === 'running') off.push({ path: a.target || a.name, kinds: ['infinite-animation'], name: a.name, kind: a.kind });
  if (data.identical === false) off.push({ path: 'page', kinds: ['screenshots-differ'], message: 'two screenshots 2 s apart differ' });
  return verdict({ id, title, checked: data.animations.checked + (data.identical === null ? 0 : 1), offenders: off, measured: { animations: data.animations.checked }, naReason: 'no animation and no screenshot to compare' });
}
const sha = (b) => createHash('sha256').update(b).digest('hex');

export async function run(rig, ctx = {}) {
  const page = rig.page;
  await page.emulate({ colorScheme: rig.theme || 'dark', reducedMotion: true });
  try {
    await page.evaluate('window.__rig.settle(600)');
    const animations = await page.call('animations');
    const a = await page.screenshot({ fullPage: false });
    await new Promise((r) => setTimeout(r, ctx.waitMs === undefined ? 2000 : ctx.waitMs));
    const b = await page.screenshot({ fullPage: false });
    return judge({ animations, identical: sha(a) === sha(b) });
  } finally { await page.emulate({ colorScheme: rig.theme || 'dark', reducedMotion: false }); }
}
