// K1 (19 Dec 2026, F4): on a phone-wide card the live chips (mark, name, value) WRAP instead of centring a row wider than the chip: the real render at 390 px put the chip's colour mark 2.5 px outside
// its own button (the rig's overflow probe). Pinned from the card's own stylesheet.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const src = readFileSync(new URL('../ecco-power-flow-chart-card.js', import.meta.url), 'utf8');

test('the phone rule of the live chips wraps its contents and keeps the 3 column legend', () => {
  const i = src.indexOf('@container (max-width:419px){');
  assert.ok(i > 0, 'the phone container rule exists');
  const block = src.slice(i, src.indexOf('\n}\n', i));
  assert.match(block, /\.ecco-live\{display:grid;grid-template-columns:repeat\(3,minmax\(0,1fr\)\)\}/);
  assert.match(block, /\.ecco-live \.ecco-livechip\{[^}]*flex-wrap:wrap/);
  assert.match(block, /\.ecco-live \.ecco-livechip\{[^}]*min-width:0/);
});

test('the chip keeps its 44 px target (min-height from the tap token) and the mark never shrinks', () => {
  const m = src.match(/\.ecco-livechip \{([^}]*)\}/);
  assert.ok(m);
  assert.match(m[1], /min-height:\s*var\(--ecco-tap\)/);
  assert.match(src.match(/\.ecco-livechip i \{([^}]*)\}/)[1], /flex:\s*none/);
});
