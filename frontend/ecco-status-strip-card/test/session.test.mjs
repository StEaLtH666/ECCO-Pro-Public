// Free Power and Dump to Grid on the strip: time left, the end clock, a late session, an unreadable end time and the End link.
// Display only: no test here may find a second service call. Every loop has a fixed bound.
import test from 'node:test';
import assert from 'node:assert/strict';
import { installFakeDom, actTarget } from './fakedom.mjs';
import { IDS, CFG, NOW, pack, getter, card } from './helpers.mjs';

const FP_END = 'sensor.example_free_power_ends_at';
const DUMP_END = 'sensor.example_dump_ends_at';
const EX = Object.freeze({ ...IDS, free_power_ends_at: FP_END, dump_ends_at: DUMP_END });
const CFG_X = Object.freeze({ ...CFG, entities: EX });
const CFG_PATH = Object.freeze({ ...CFG_X, end_path: '/ecco-production/ecco-charge-export' });

/** NOW is 12 Dec 2026 20:00 UTC (London winter time). An end time is the dongle's plain local time. */
const at = (h, m, s = 0) => `2026-12-12 ${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;

function derive(over = {}, ends = {}, cfg = CFG_X, now = NOW, tz = 'UTC') {
  const states = pack(over);
  for (const [k, v] of Object.entries(ends)) if (v !== null) states[EX[k]] = { state: v, attributes: {} };
  return card.deriveStatus(cfg, getter(states), now, { timeZone: tz });
}

test('parseSessionEnd reads the plain local time in the Home Assistant zone, and nothing else', () => {
  const p = card.parseSessionEnd;
  assert.equal(p('2026-12-12 21:30:00', 'UTC'), Date.UTC(2026, 11, 12, 21, 30, 0));
  assert.equal(p('2026-12-12T21:30:00', 'UTC'), Date.UTC(2026, 11, 12, 21, 30, 0));
  // summer time: 13:00 local in London is 12:00 UTC
  assert.equal(p('2026-07-12 13:00:00', 'Europe/London'), Date.UTC(2026, 6, 12, 12, 0, 0));
  assert.equal(p('2026-12-12 13:00:00', 'Europe/London'), Date.UTC(2026, 11, 12, 13, 0, 0));
  // a text with its own offset is that instant
  assert.equal(p('2026-12-12T21:30:00+00:00', 'Europe/London'), Date.UTC(2026, 11, 12, 21, 30, 0));
  assert.equal(p('2026-12-12T21:30:00Z', 'UTC'), Date.UTC(2026, 11, 12, 21, 30, 0));
  // the repeated autumn hour reads as its first pass; the skipped spring hour moves forward, never fails
  assert.equal(p('2026-10-25 01:30:00', 'Europe/London'), Date.UTC(2026, 9, 25, 0, 30, 0));
  assert.notEqual(p('2026-03-29 01:30:00', 'Europe/London'), null);
  for (const bad of [null, undefined, 5, '', 'Inactive', 'unknown', 'unavailable', '2026-13-40 99:99:99', '12:30', '2026-12-12 21:30', '2026-12-12 21:30:00 extra']) {
    assert.equal(p(bad, 'UTC'), null, String(bad));
  }
  assert.equal(p('2026-12-12 21:30:00', 'Not/AZone'), null, 'an unknown zone is unknown, never a guess');
});

test('leftText: minutes below an hour, hours and minutes above, never zero or negative', () => {
  assert.equal(card.leftText(42 * 60000), '42m left');
  assert.equal(card.leftText(60 * 60000), '1h 0m left');
  assert.equal(card.leftText(65 * 60000), '1h 5m left');
  assert.equal(card.leftText(150 * 60000), '2h 30m left');
  assert.equal(card.leftText(1), 'under 1m left');
  assert.equal(card.leftText(59999), 'under 1m left');
  assert.equal(card.leftText(42 * 60000 + 3000), '42m left', 'rounds down, as the Charging and Exporting cards do');
  assert.equal(card.leftText(59 * 60000 + 59000), '59m left');
  assert.equal(card.leftText(72 * 60000 + 30000), '1h 12m left', 'the cards print this as 1h 12m');
});

test('endClockText: a clock on today, the weekday when it is another day', () => {
  assert.equal(card.endClockText(Date.UTC(2026, 11, 12, 21, 30), NOW, 'UTC'), '21:30');
  assert.equal(card.endClockText(Date.UTC(2026, 11, 13, 0, 15), NOW, 'UTC'), 'Sun 00:15');
});

test('a running Free Power session says the time left and when it ends', () => {
  const m = derive({ free_power_active: 'on' }, { free_power_ends_at: at(20, 42) });
  assert.equal(m.level, 'active');
  assert.equal(m.headline, 'Free Power is running.');
  assert.equal(m.detail, 'Free Power: 42m left, ends 20:42.');
  assert.equal(m.sessions.length, 1);
  assert.equal(m.sessions[0].state, 'running');
  assert.equal(m.sessions[0].leftMs, 42 * 60000);
});

test('under a minute left is still a running session with its end time, never a due-now sentence', () => {
  const m = derive({ free_power_active: 'on' }, { free_power_ends_at: at(20, 0, 30) });
  assert.equal(m.sessions[0].state, 'running');
  assert.equal(m.detail, 'Free Power: under 1m left, ends 20:00.');
  assert.equal(m.level, 'active');
});

test('a running Dump to Grid session says the same, in the same words', () => {
  const m = derive({ dump_active: 'on' }, { dump_ends_at: at(21, 5) });
  assert.equal(m.headline, 'Dump to Grid is running.');
  assert.equal(m.detail, 'Dump to Grid: 1h 5m left, ends 21:05.');
  assert.equal(m.accent, 'dump');
});

test('the time is read in the Home Assistant zone, not the browser zone', () => {
  // 12 Jul 2026 12:00 UTC is 13:00 in London; the session ends at 13:40 London time, so 40 minutes are left
  const now = Date.UTC(2026, 6, 12, 12, 0, 0);
  const m = derive({ free_power_active: 'on' }, { free_power_ends_at: '2026-07-12 13:40:00' }, CFG_X, now, 'Europe/London');
  assert.equal(m.detail, 'Free Power: 40m left, ends 13:40.');
});

test('a session that ends after midnight names the day', () => {
  const m = derive({ free_power_active: 'on' }, { free_power_ends_at: '2026-12-13 00:15:00' });
  assert.equal(m.detail, 'Free Power: 4h 15m left, ends Sun 00:15.');
});

test('just past the end time is still ending; long past is a session still running late, said as such', () => {
  const ending = derive({ free_power_active: 'on' }, { free_power_ends_at: at(19, 59, 0) });
  assert.equal(ending.level, 'active');
  assert.equal(ending.detail, 'Free Power: due to end at 19:59.');
  const late = derive({ free_power_active: 'on' }, { free_power_ends_at: at(19, 40) });
  assert.equal(late.level, 'attention');
  assert.equal(late.levelLabel, 'Needs a look');
  assert.equal(late.headline, 'Free Power is still running after its end time.');
  assert.equal(late.detail, 'Free Power was due to end at 19:40.');
  assert.equal(late.sessions[0].state, 'overdue');
  // the edge: exactly the grace is still ending, one second more is late
  const edgeIn = derive({ dump_active: 'on' }, { dump_ends_at: at(19, 57, 0) });
  assert.equal(edgeIn.sessions[0].state, 'ending');
  const edgeOut = derive({ dump_active: 'on' }, { dump_ends_at: at(19, 56, 59) });
  assert.equal(edgeOut.sessions[0].state, 'overdue');
});

test('an end time that cannot be read is said, never skipped and never a calm countdown', () => {
  for (const v of ['unavailable', 'unknown', 'Inactive', 'soon', '']) {
    const m = derive({ free_power_active: 'on' }, { free_power_ends_at: v });
    assert.equal(m.detail, 'Free Power: the end time cannot be read.', JSON.stringify(v));
    assert.equal(m.sessions[0].state, 'unreadable');
  }
  // the configured sensor is missing altogether
  const missing = derive({ free_power_active: 'on' }, { free_power_ends_at: null });
  assert.equal(missing.detail, 'Free Power: the end time cannot be read.');
});

test('an older dashboard that names no end sensor still works: no time words, no claim', () => {
  const m = derive({ free_power_active: 'on' }, {}, CFG);
  assert.equal(m.headline, 'Free Power is running.');
  assert.equal(m.detail, '');
  assert.equal(m.sessions[0].state, 'unset');
  assert.equal(m.endLink.visible, false);
});

test('no session running: no time words, whatever the end sensors still hold', () => {
  const m = derive({}, { free_power_ends_at: at(20, 42), dump_ends_at: at(20, 42) });
  assert.equal(m.sessions.length, 0);
  assert.equal(m.detail, '');
  assert.deepEqual(m.notes, []);
});

test('Gentle keeps its own detail; a stop in progress or an alert keeps the headline and the time left becomes a note', () => {
  const g = derive({ gentle_active: 'on' }, {});
  assert.equal(g.detail, 'Waiting for the window.');
  const withAlert = derive({ free_power_active: 'on', alert_active: 'on' }, { free_power_ends_at: at(20, 42) });
  assert.equal(withAlert.level, 'attention');
  assert.match(withAlert.headline, /alert is active/);
  assert.deepEqual(withAlert.notes, ['Free Power: 42m left, ends 20:42.']);
  const withLatch = derive({ free_power_active: 'on', recovery_latch: 'on' }, { free_power_ends_at: at(20, 42) });
  assert.equal(withLatch.level, 'critical');
  assert.deepEqual(withLatch.notes, ['Free Power: 42m left, ends 20:42.']);
});

test('all session sentences are plain ASCII, bounded and never advise END, Force, Accept, START or a raise', () => {
  const advice = /\b(END|Force|Accept|START|raise|increase)\b/;
  const cases = [
    [{ free_power_active: 'on' }, { free_power_ends_at: at(20, 42) }],
    [{ dump_active: 'on' }, { dump_ends_at: at(20, 42) }],
    [{ free_power_active: 'on', dump_active: 'on' }, { free_power_ends_at: at(20, 42), dump_ends_at: 'unavailable' }],
    [{ free_power_active: 'on' }, { free_power_ends_at: at(19, 0) }],
    [{ free_power_active: 'on' }, { free_power_ends_at: 'Inactive' }],
  ];
  for (const [over, ends] of cases) {
    const m = derive(over, ends, CFG_PATH);
    for (const text of [m.headline, m.detail, m.endLink.text, ...m.notes, ...m.sessions.map((x) => x.text)]) {
      assert.match(text, /^[\x20-\x7e]*$/);
      assert.ok(text.length <= 260);
      assert.doesNotMatch(text, advice, text);
    }
  }
});

test('validateConfig: end_path is a dashboard path inside Home Assistant, never a URL', () => {
  const ok = (p) => card.validateConfig({ ...CFG_X, end_path: p }).ok;
  assert.equal(ok('/ecco-production/ecco-charge-export'), true);
  assert.equal(ok('/ecco-charge-export'), true);
  for (const bad of ['ecco-charge-export', 'https://example.test/x', '//example.test/x', '/a/../b', '/a b', 5, null, '']) assert.equal(ok(bad), false, String(bad));
  assert.equal(card.validateConfig({ ...CFG_X }).ok, true, 'optional');
  assert.equal(card.validateConfig({ ...CFG, entities: { ...IDS, free_power_ends_at: 'sensor.x', dump_ends_at: 'sensor.y' } }).ok, true);
  assert.equal(card.validateConfig({ ...CFG, entities: { ...IDS, free_power_ends_at: 'not an id' } }).ok, false);
});

test('the End link is drawn only while Free Power or Dump to Grid runs and a page is named', () => {
  const running = derive({ free_power_active: 'on' }, { free_power_ends_at: at(20, 42) }, CFG_PATH);
  assert.deepEqual({ ...running.endLink }, { visible: true, path: '/ecco-production/ecco-charge-export', text: 'Open End and restore' });
  const html = card.renderBody(running);
  assert.match(html, /<p class="ecco-strip__action" data-part="endlink"><a class="ecco-btn ecco-btn--tonal" href="\/ecco-production\/ecco-charge-export" data-act="end-link">Open End and restore<\/a><\/p>/);
  // not on the page that already holds it
  assert.doesNotMatch(card.renderBody(running, { endHere: true }), /end-link/);
  // not without a page, not while only Gentle runs, not while nothing runs
  assert.doesNotMatch(card.renderBody(derive({ free_power_active: 'on' }, {}, CFG_X)), /end-link/);
  assert.doesNotMatch(card.renderBody(derive({ gentle_active: 'on' }, {}, CFG_PATH)), /end-link/);
  assert.doesNotMatch(card.renderBody(derive({}, {}, CFG_PATH)), /end-link/);
  // Dump to Grid has it too, and a session that is late or unreadable still has it
  assert.equal(derive({ dump_active: 'on' }, { dump_ends_at: at(20, 42) }, CFG_PATH).endLink.visible, true);
  assert.equal(derive({ free_power_active: 'on' }, { free_power_ends_at: at(19, 0) }, CFG_PATH).endLink.visible, true);
  assert.equal(derive({ free_power_active: 'on' }, { free_power_ends_at: 'unavailable' }, CFG_PATH).endLink.visible, true);
  // a hostile path in a hand-made model is not drawn as a link
  assert.equal(derive({ free_power_active: 'on' }, {}, { ...CFG_X, end_path: 'javascript:alert(1)' }).endLink.visible, false);
});

test('the End link is also drawn while the Free Power or Dump to Grid flag cannot be read: a session that may be open is never left without the way to End it', () => {
  for (const flag of ['free_power_active', 'dump_active']) {
    for (const bad of ['unavailable', 'unknown']) {
      const m = derive({ [flag]: bad }, {}, CFG_PATH);
      assert.equal(m.endLink.visible, true, `${flag} ${bad}`);
      assert.match(card.renderBody(m), /data-act="end-link"/, `${flag} ${bad}`);
      assert.doesNotMatch(card.renderBody(m, { endHere: true }), /end-link/, 'not on the page that already holds it');
      // no page named: no link
      assert.equal(derive({ [flag]: bad }, {}, CFG_X).endLink.visible, false);
    }
  }
  // the Gentle flag alone, or both flags readable and off, draws none
  assert.equal(derive({ gentle_active: 'unavailable' }, {}, CFG_PATH).endLink.visible, false);
  assert.equal(derive({}, {}, CFG_PATH).endLink.visible, false);
  // the one service call of the card is still the stop button
  assert.deepEqual(card.renderF4(derive({ free_power_active: 'unavailable' }, {}, CFG_PATH).f4), card.renderF4(derive({ free_power_active: 'unavailable' }, {}, CFG_X).f4));
});

test('the STOP GRID CHARGING region is exactly as before while a session runs, with or without the link', () => {
  const plain = derive({ free_power_active: 'on' }, { free_power_ends_at: at(20, 42) }, CFG_X);
  const linked = derive({ free_power_active: 'on' }, { free_power_ends_at: at(20, 42) }, CFG_PATH);
  assert.equal(card.renderF4(linked.f4), card.renderF4(plain.f4));
  assert.equal(linked.f4.mode, 'open');
  assert.match(card.renderF4Button(linked.f4), /data-act="f4">STOP GRID CHARGING<\/button>/);
  assert.equal(linked.f4.visible, true);
});

test('element: one trusted tap on the End link navigates once, calls no service and writes nothing', async () => {
  const dom = installFakeDom();
  const nav = [];
  const events = [];
  globalThis.history = { pushState: (_a, _b, url) => nav.push(url) };
  globalThis.window.dispatchEvent = (e) => events.push(e);
  const mod = await import('../ecco-status-strip-card.js?session');
  assert.ok(dom.defs[mod.TAG]);
  const el = new mod.EccoStatusStripCard();
  el.connectedCallback();
  const calls = [];
  el._now = () => NOW;
  el.setConfig(CFG_PATH);
  const states = pack({ free_power_active: 'on', f4_button: 'unknown' });
  states[FP_END] = { state: at(20, 42), attributes: {} };
  el.hass = { states, config: { time_zone: 'UTC' }, callService: (d, s, data) => calls.push([d, s, data]) };
  const root = el.shadowRoot;
  assert.match(root.innerHTML, /data-act="end-link"/);
  assert.match(root.innerHTML, /Free Power: 42m left, ends 20:42\./);
  root.click(actTarget('end-link'), false);
  assert.deepEqual(nav, [], 'an untrusted click does nothing');
  root.click(actTarget('end-link'), true);
  assert.deepEqual(nav, ['/ecco-production/ecco-charge-export']);
  assert.equal(events.length, 1);
  assert.equal(events[0].type, 'location-changed');
  assert.equal(calls.length, 0, 'the link is not a service call');
  // the STOP button is untouched by the link: still one press, one call
  root.click(actTarget('f4'), true);
  assert.deepEqual(calls, [['button', 'press', { entity_id: IDS.f4_button }]]);
  assert.equal(nav.length, 1);
  el.disconnectedCallback();
});

test('element: on the page that holds End the link is not drawn; a configuration without a page never navigates', async () => {
  installFakeDom();
  const nav = [];
  globalThis.history = { pushState: (_a, _b, url) => nav.push(url) };
  globalThis.window.dispatchEvent = () => undefined;
  globalThis.window.location = { pathname: '/ecco-production/ecco-charge-export' };
  const mod = await import('../ecco-status-strip-card.js?session2');
  const states = pack({ free_power_active: 'on' });
  states[FP_END] = { state: at(20, 42), attributes: {} };
  const here = new mod.EccoStatusStripCard();
  here.connectedCallback();
  here._now = () => NOW;
  here.setConfig(CFG_PATH);
  here.hass = { states, config: { time_zone: 'UTC' }, callService: () => undefined };
  assert.doesNotMatch(here.shadowRoot.innerHTML, /end-link/);
  assert.match(here.shadowRoot.innerHTML, /42m left/);
  const nopath = new mod.EccoStatusStripCard();
  nopath.connectedCallback();
  nopath._now = () => NOW;
  nopath.setConfig(CFG_X);
  nopath.hass = { states, config: { time_zone: 'UTC' }, callService: () => undefined };
  assert.equal(nopath.goEnd({ preventDefault() {} }), false);
  assert.deepEqual(nav, []);
  here.disconnectedCallback();
  nopath.disconnectedCallback();
});

test('Gentle, Free Power and Dump to Grid all running: the detail keeps the 200 character contract and no session line is lost (a line that does not fit is a note)', () => {
  const long = `Charging at 60 A towards 80 %. ${'The charge is going to plan. '.repeat(4)}`.trim();
  const m = derive({ gentle_active: 'on', free_power_active: 'on', dump_active: 'on', auto_status: long }, { free_power_ends_at: at(20, 42), dump_ends_at: at(21, 5) });
  assert.equal(m.level, 'active');
  assert.ok(m.detail.length > 0 && m.detail.length <= card.MAX_TEXT, `detail is ${m.detail.length} characters`);
  const said = `${m.detail} ${m.notes.join(' ')}`;
  assert.ok(said.includes('Charging at 60 A towards 80 %.'));
  assert.ok(said.includes('Free Power: 42m left, ends 20:42.'), said);
  assert.ok(said.includes('Dump to Grid: 1h 5m left, ends 21:05.'), said);
  // the short case: everything in the detail, nothing in the notes, and the time left and the end come first
  const short = derive({ gentle_active: 'on', free_power_active: 'on' }, { free_power_ends_at: at(20, 42) });
  assert.equal(short.detail, 'Free Power: 42m left, ends 20:42. Waiting for the window.');
  assert.deepEqual(short.notes, []);
});

test('DASH-R10: a Gentle status of the full 200 characters never pushes the time left and the end time out of the detail', () => {
  const full = `Charging at 60 A towards 80 %. ${'The charge is going to plan. '.repeat(8)}`.trim(); // far over 200: the card cleans it to 200
  assert.ok(full.length > card.MAX_TEXT);
  for (const [over, ends, want] of [
    [{ gentle_active: 'on', free_power_active: 'on', auto_status: full }, { free_power_ends_at: at(20, 42) }, ['Free Power: 42m left, ends 20:42.']],
    [{ gentle_active: 'on', dump_active: 'on', auto_status: full }, { dump_ends_at: at(21, 5) }, ['Dump to Grid: 1h 5m left, ends 21:05.']],
    [{ gentle_active: 'on', free_power_active: 'on', dump_active: 'on', auto_status: full }, { free_power_ends_at: at(20, 42), dump_ends_at: at(21, 5) },
      ['Free Power: 42m left, ends 20:42.', 'Dump to Grid: 1h 5m left, ends 21:05.']],
    // a session that is late or whose end cannot be read is also said first
    [{ gentle_active: 'on', free_power_active: 'on', auto_status: full }, { free_power_ends_at: at(19, 40) }, ['Free Power was due to end at 19:40.']],
    [{ gentle_active: 'on', free_power_active: 'on', auto_status: full }, { free_power_ends_at: 'unavailable' }, ['Free Power: the end time cannot be read.']],
  ]) {
    const m = derive(over, ends);
    assert.ok(m.detail.length <= card.MAX_TEXT, `detail is ${m.detail.length} characters`);
    assert.equal(m.detail.startsWith(want.join(' ')), true, m.detail);
    // the Gentle status that did not fit is a note, whole as the card cleans it: never cut at a longer limit, never lost
    assert.equal(m.notes.includes(card.clean(full)), true, 'the long Gentle status is kept as a note');
    for (const line of [m.detail, ...m.notes]) assert.ok(line.length <= card.MAX_TEXT, `a line is ${line.length} characters`);
    // and it is on the screen
    assert.ok(card.renderBody(m).includes(want[0]), 'the time left is drawn');
  }
});

test('DASH-R10: the detail is never above the 200 character contract, whatever the Gentle status and the sessions say', () => {
  const sizes = [0, 1, 80, 120, 150, 160, 170, 200, 260];
  for (const n of sizes) {
    for (const [over, ends] of [
      [{ gentle_active: 'on' }, {}],
      [{ gentle_active: 'on', free_power_active: 'on' }, { free_power_ends_at: at(20, 42) }],
      [{ gentle_active: 'on', free_power_active: 'on', dump_active: 'on' }, { free_power_ends_at: at(20, 42), dump_ends_at: at(23, 59) }],
      [{ gentle_active: 'on', free_power_active: 'on', dump_active: 'on' }, { free_power_ends_at: '2026-12-13 07:15:00', dump_ends_at: '2026-12-14 23:59:00' }],
    ]) {
      const m = derive({ ...over, auto_status: 'x'.repeat(n) }, ends);
      assert.ok(m.detail.length <= card.MAX_TEXT, `n=${n}: detail is ${m.detail.length} characters`);
      assert.ok(m.notes.every((t) => t.length <= card.MAX_TEXT), `n=${n}: a note is above the limit`);
      // every session sentence reaches the screen, in the detail or the notes
      const said = `${m.detail} ${m.notes.join(' ')}`;
      for (const s of m.sessions) assert.ok(said.includes(s.text), `n=${n}: ${s.text}`);
    }
  }
});

test('DASH-R3-6: the detail limit is exact: a detail of exactly 200 characters is kept whole, one character more becomes a note', () => {
  const base = derive({ gentle_active: 'on', free_power_active: 'on' }, { free_power_ends_at: at(20, 42) });
  const session = base.sessions[0].text;
  assert.equal(session, 'Free Power: 42m left, ends 20:42.');
  // the Gentle status that makes the joined detail (session sentence, one space, Gentle status) exactly the contract length
  const n = card.MAX_TEXT - session.length - 1;
  assert.ok(n > 0 && n < card.MAX_TEXT);
  const exact = derive({ gentle_active: 'on', free_power_active: 'on', auto_status: 'x'.repeat(n) }, { free_power_ends_at: at(20, 42) });
  assert.equal(exact.detail.length, card.MAX_TEXT, 'the detail is exactly 200 characters');
  assert.equal(exact.detail, `${session} ${'x'.repeat(n)}`, 'and it holds both lines');
  assert.deepEqual(exact.notes, []);
  const over = derive({ gentle_active: 'on', free_power_active: 'on', auto_status: 'x'.repeat(n + 1) }, { free_power_ends_at: at(20, 42) });
  assert.equal(over.detail, session, 'the line that would make 201 characters is not joined');
  assert.deepEqual(over.notes, ['x'.repeat(n + 1)], 'it is a note, whole');
  assert.ok(over.detail.length <= card.MAX_TEXT);
});

test('DASH-R3-5: a Free Power or Dump to Grid flag with no state at all (the entity does not exist) keeps the End link, like an unreadable one', () => {
  for (const flag of ['free_power_active', 'dump_active']) {
    const m = derive({ [flag]: null }, {}, CFG_PATH);
    assert.equal(m.endLink.visible, true, `${flag}: configured but missing`);
    assert.match(card.renderBody(m), /data-act="end-link"/, flag);
    assert.doesNotMatch(card.renderBody(m, { endHere: true }), /end-link/, 'not on the page that already holds it');
    assert.equal(derive({ [flag]: null }, {}, CFG_X).endLink.visible, false, 'no page named: no link');
  }
  // a flag that is not configured at all is not a flag that cannot be read
  const bare = { ...CFG_PATH, entities: Object.fromEntries(Object.entries(CFG_PATH.entities).filter(([k]) => k !== 'dump_active')) };
  assert.equal(card.deriveStatus(bare, getter(pack({ dump_active: null })), NOW, { timeZone: 'UTC' }).endLink.visible, false);
});
