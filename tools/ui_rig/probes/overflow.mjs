// 6.3 Overflow: the page is no wider than the viewport, and every element lies inside its container (the plate, route and veil layers of the scene
// are exempt: .ecco-scene clips them). Zero offenders to pass.
import { verdict } from './common.mjs';
export const id = 'overflow';
export const title = 'Overflow';

export function judge(data) {
  const off = [];
  if (data.docOverflow) off.push({ path: 'document', kinds: ['document-x'], message: `scrollWidth ${data.scrollWidth} > innerWidth ${data.innerWidth}`, over: data.scrollWidth - data.innerWidth });
  for (const o of data.offenders) off.push(o);
  return verdict({ id, title, checked: data.checked + 1, offenders: off, measured: { innerWidth: data.innerWidth, scrollWidth: data.scrollWidth } });
}
export async function run(rig, ctx = {}) { return judge(await rig.page.call('overflow', ctx.overflow || {})); }
