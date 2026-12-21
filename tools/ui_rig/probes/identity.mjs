// The checkable parts of the identity rules of UI_SPEC 1.4: I1 (one shell per Production view, crop garden, corridor or sky), I3 (the title chip), I13 (no safety
// sentence inside a closed details). I5, I12 and I14 are source checks (lib/sourcelint.mjs); I7 is the F4 probe; I9 the motion probes; I11 text size and tap targets.
import { verdict } from './common.mjs';
export const id = 'identity';
export const title = 'Identity rules (DOM)';
export const CROPS = ['garden', 'corridor', 'sky'];
// The named views of the scene (L2-C2). A shell that reports no focus (or 'none') names none and is judged by its crop alone.
export const FOCUSES = ['full', 'battery', 'grid', 'solar', 'panorama'];
export const SAFETY = /guaranteed emergency reserve|never raised|5[- ]minute|5 minutes|STOP GRID CHARGING|Advice only|Recovery:|Stopped for safety/i;

export function judge(data, ctx = {}) {
  const off = [];
  let checked = 0;
  if (ctx.expectShell) {
    checked++;
    if (data.shells.length !== 1) off.push({ path: 'page', kinds: ['I1-shell-count'], found: data.shells.length, expected: 1 });
    for (const s of data.shells) if (!CROPS.includes(s.crop)) off.push({ path: 'ecco-scene-shell', kinds: ['I1-crop'], found: s.crop, expected: CROPS });
    for (const s of data.shells) if (s.focus !== undefined && s.focus !== null && s.focus !== 'none' && !FOCUSES.includes(s.focus)) off.push({ path: 'ecco-scene-shell', kinds: ['I1-focus'], found: s.focus, expected: FOCUSES });
    checked++;
    if (data.titleChips < data.shells.length) off.push({ path: 'page', kinds: ['I3-title-chip'], found: data.titleChips, expected: data.shells.length });
  }
  for (const d of data.closedDetails) { checked++; if (SAFETY.test(d.text)) off.push({ path: d.path, kinds: ['I13-safety-in-closed-details'], text: d.text.slice(0, 80) }); }
  return verdict({ id, title, checked, offenders: off, naReason: 'no scene shell expected and no closed details on this page' });
}
export async function run(rig, ctx = {}) { return judge(await rig.page.call('identity'), ctx); }
