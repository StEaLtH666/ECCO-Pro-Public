// Every probe against its seeded fixtures in headless Chrome: the breaking fixture must FAIL with the named offence, the keeping one must PASS, n/a must stay n/a.
// "A probe that cannot fail is not accepted": this file is that proof.
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { startRig, sleep } from './helpers.mjs';
import { FIXTURES } from '../fixtures/fixtures.mjs';
import { BY_ID, PROBES } from '../probes/index.mjs';
import { errorVerdict } from '../probes/common.mjs';

let rig;
before(async () => { rig = await startRig(); });
after(async () => { if (rig) await rig.stop(); });

test('every probe has at least one failing and one passing fixture', () => {
  for (const p of PROBES) {
    if (p.id === 'theme' || p.id === 'geometry' || p.id === 'identity') { /* judged below as well */ }
    const mine = FIXTURES.filter((f) => f.probe === p.id);
    assert.ok(mine.some((f) => f.expect === 'fail'), `${p.id}: no seeded failing fixture`);
    assert.ok(mine.some((f) => f.expect === 'pass'), `${p.id}: no passing fixture`);
  }
});

for (const f of FIXTURES) {
  test(`${f.probe}: ${f.id} -> ${f.expect}`, async () => {
    await rig.load({ viewport: f.viewport || 'phone390', theme: f.theme || 'dark', world: f.world || null, fixture: f.html, fixtureDefine: f.define, fixtureSetup: f.setup, settleMs: 250 });
    if (f.waitMs) await sleep(f.waitMs);
    let v;
    try { v = await BY_ID[f.probe].run(rig, { theme: f.theme || 'dark', ...(f.ctx || {}) }); } catch (e) { v = errorVerdict(f.probe, f.probe, e); }
    assert.equal(v.status, f.expect, `${f.id}: ${v.status}; offenders ${JSON.stringify(v.offenders.slice(0, 4))}; notes ${v.notes}`);
    if (f.expect === 'fail') {
      const kinds = new Set(v.offenders.flatMap((o) => o.kinds || []));
      for (const k of f.kinds) assert.ok(kinds.has(k), `${f.id}: expected offence ${k}, found ${[...kinds].join(', ')}`);
    }
    if (f.expect === 'pass') assert.ok(v.checked > 0, 'a pass checked something');
  });
}
