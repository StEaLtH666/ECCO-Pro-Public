// Seeded fixtures: for every probe of UI_SPEC 6.3 a page that BREAKS the rule on purpose (the probe must fail on it, naming the offence) and a sibling that keeps
// it (the probe must pass). "A probe that cannot fail is not accepted" (UI_SPEC 8.3, lane F): test/fixtures.test.mjs loads every entry in headless Chrome and
// checks the verdict. Several fixtures hide their offender inside a shadow root, because the cards live in shadow roots (declarative shadow DOM, parsed by
// setHTMLUnsafe). Plain ASCII, synthetic, no entity of a real house.
const sh = (inner) => `<template shadowrootmode="open">${inner}</template>`;
const world = (states = {}) => ({ nowMs: 1797127800000, states: Object.fromEntries(Object.entries(states).map(([k, v]) => [k, { state: v, attributes: {} }])), series: {}, energy: {}, forecast: { daily: [], hourly: [] }, connected: true, isAdmin: true });

/** Each entry: id, probe (id of the probe), fixture html, optional define/setup scripts, ctx for the probe, viewport, and the expected verdict. */
export const FIXTURES = [
  // ---- overflow
  { id: 'overflow-bad-child-wider', probe: 'overflow', expect: 'fail', kinds: ['x'], viewport: 'phone390',
    html: `<div id="h">${sh('<div style="width:200px;height:40px;background:#334"><span style="display:inline-block;width:320px;height:20px;background:#668">too wide</span></div>')}</div>` },
  { id: 'overflow-bad-page-wider', probe: 'overflow', expect: 'fail', kinds: ['document-x'], viewport: 'phone390',
    html: '<div style="width:1200px;height:10px;background:#446"></div>' },
  { id: 'overflow-good', probe: 'overflow', expect: 'pass', viewport: 'phone390',
    html: `<div id="h">${sh('<div style="width:200px;height:40px;background:#334"><span style="display:inline-block;width:120px;height:20px;background:#668">fits</span></div>')}</div>` },

  { id: 'overflow-good-clipped-inert-glow', probe: 'overflow', expect: 'pass', viewport: 'phone390',
    html: `<div id="h">${sh('<div style="position:relative;overflow:hidden;width:200px;height:60px;background:#223"><div style="position:absolute;inset:-40% -10% auto -10%;height:140%;pointer-events:none;background:#468"></div><span>glow inside a clipped card</span></div>')}</div>` },
  { id: 'overflow-bad-absolute-label-outside', probe: 'overflow', expect: 'fail', kinds: ['x'], viewport: 'phone390',
    html: `<div id="h">${sh('<div style="position:relative;width:200px;height:60px;background:#223"><span style="position:absolute;left:150px;top:10px;width:160px">a label that leaves its card</span></div>')}</div>` },
  { id: 'overflow-good-window-label-judged-against-the-window', probe: 'overflow', expect: 'pass', viewport: 'phone390',
    html: `<div id="h">${sh('<div class="ecco-win" style="position:relative;width:300px;height:60px;background:#223"><div style="position:relative;height:14px;top:30px"><span class="ecco-win__mk" style="position:absolute;left:150px;width:0;height:14px"><span class="ecco-win__lab" style="position:absolute;left:-30px;top:0;width:60px;height:12px">now 02:10</span></span></div></div>')}</div>` },
  { id: 'overflow-bad-window-label-outside-the-window', probe: 'overflow', expect: 'fail', kinds: ['x'], viewport: 'phone390',
    html: `<div id="h">${sh('<div class="ecco-win" style="position:relative;width:300px;height:60px;background:#223"><div style="position:relative;height:14px;top:30px"><span class="ecco-win__mk" style="position:absolute;left:290px;width:0;height:14px"><span class="ecco-win__lab" style="position:absolute;left:0;top:0;width:60px;height:12px">past the end</span></span></div></div>')}</div>` },
  // ---- text size
  { id: 'text-size-bad-9px', probe: 'text-size', expect: 'fail', kinds: ['text-size'], viewport: 'phone390',
    html: `<div id="h">${sh('<span style="font-size:9px">tiny text</span>')}</div>` },
  { id: 'text-size-bad-11px-plain', probe: 'text-size', expect: 'fail', kinds: ['text-size'], viewport: 'phone390',
    html: `<div id="h">${sh('<span style="font-size:11px;letter-spacing:.1em">eleven pixel sentence case</span>')}</div>` },
  { id: 'text-size-bad-wall-label', probe: 'text-size', expect: 'fail', kinds: ['text-size'], viewport: 'wall1920',
    html: `<div data-ecco-density="wall"><span class="ecco-metric__label" style="font-size:12px">wall label</span><span class="ecco-metric__value" style="font-size:24px">3.0</span></div>` },
  { id: 'text-size-good', probe: 'text-size', expect: 'pass', viewport: 'phone390',
    html: `<div id="h">${sh('<span style="font-size:12px">twelve</span> <span style="font-size:11px;letter-spacing:.1em;text-transform:uppercase">tracked caps</span>')}</div>` },
  { id: 'text-size-good-wall', probe: 'text-size', expect: 'pass', viewport: 'wall1920',
    html: `<div data-ecco-density="wall"><span class="ecco-metric__label" style="font-size:14px">wall label</span><span class="ecco-metric__value" style="font-size:28px">3.0</span></div>` },

  // ---- tap targets
  { id: 'tap-bad-30px', probe: 'tap-targets', expect: 'fail', kinds: ['tap-target'], viewport: 'phone390',
    html: `<div id="h">${sh('<button style="width:30px;height:30px">x</button>')}</div>` },
  { id: 'tap-bad-f4-48px', probe: 'tap-targets', expect: 'fail', kinds: ['tap-target'], viewport: 'phone390',
    html: `<div id="h">${sh('<button style="width:220px;height:48px">STOP GRID CHARGING</button>')}</div>` },
  { id: 'tap-good', probe: 'tap-targets', expect: 'pass', viewport: 'phone390',
    html: `<div id="h">${sh('<button style="width:60px;height:44px">ok</button><button style="width:220px;height:56px">STOP GRID CHARGING</button>')}</div>` },

  // ---- contrast (rendered pixels)
  { id: 'contrast-bad-grey-on-grey', probe: 'contrast', expect: 'fail', kinds: ['contrast'], viewport: 'phone390',
    html: `<div id="h">${sh('<div style="background:#777;padding:12px"><span style="color:#8a8a8a;font-size:16px">low contrast sentence</span></div>')}</div>` },
  { id: 'contrast-bad-light-on-bright-patch', probe: 'contrast', expect: 'fail', kinds: ['contrast'], viewport: 'phone390',
    html: `<div style="background:linear-gradient(90deg,#102040,#f2f2f2);padding:12px"><span style="color:#e8e8f0;font-size:16px;display:block;width:300px">light text over a bright part of the picture</span></div>` },
  { id: 'contrast-bad-body-6to1', probe: 'contrast', expect: 'fail', kinds: ['contrast'], viewport: 'phone390',
    // 6 : 1 passes 4.5 for a label but fails the 7 : 1 of body text (a headline figure)
    html: '<div style="background:#0f1830;padding:12px"><span class="ecco-metric__value" style="color:#8190b0;font-size:28px">3.0 kW</span></div>' },
  { id: 'contrast-bad-graphic-bar-1to1', probe: 'contrast', expect: 'fail', kinds: ['contrast-graphic'], viewport: 'phone390',
    html: '<div style="background:#3a3d46;padding:20px"><div data-ecco-meaning style="width:120px;height:14px;background:#4a4d56"></div></div>' },
  { id: 'contrast-bad-graphic-svg-ring', probe: 'contrast', expect: 'fail', kinds: ['contrast-graphic'], viewport: 'phone390',
    html: `<div id="h">${sh('<svg width="80" height="80" style="display:block;margin:10px"><circle data-ecco-meaning cx="40" cy="40" r="26" fill="none" stroke="#3f434b" stroke-width="5"></circle></svg>')}</div>` },
  { id: 'contrast-good-graphic', probe: 'contrast', expect: 'pass', viewport: 'phone390',
    html: '<div style="background:#20242c;padding:20px"><div data-ecco-meaning style="width:120px;height:14px;background:#e8eefc"></div></div>' },
  { id: 'contrast-good', probe: 'contrast', expect: 'pass', viewport: 'phone390',
    html: '<div style="background:#0f1830;padding:12px"><span class="ecco-metric__value" style="color:#f4f7ff;font-size:28px">3.0 kW</span> <span style="color:#b4c0d8;font-size:14px">secondary label</span></div>' },

  // ---- console and network
  { id: 'console-bad-error-and-network', probe: 'console', expect: 'fail', kinds: ['exception', 'console.error', 'network-blocked'], viewport: 'phone390', waitMs: 400,
    html: '<div>page with a failing card</div>',
    setup: "setTimeout(function(){ throw new Error('seeded exception'); }, 0); console.error('seeded console error'); fetch('https://example.invalid/leak').catch(function(){});" },
  { id: 'console-good', probe: 'console', expect: 'pass', viewport: 'phone390', html: '<div>quiet page</div>', setup: "console.log('quiet');" },
  { id: 'console-allowed-with-reason', probe: 'console', expect: 'pass', viewport: 'phone390', html: '<div>allowed noise</div>', waitMs: 300,
    setup: "console.error('known Home Assistant warning: seeded');", ctx: { allow: [{ pattern: 'known Home Assistant warning', reason: 'seeded: proves that an allow-list entry needs and carries a reason' }] } },

  // ---- reduced motion
  { id: 'motion-bad-infinite-spin', probe: 'reduced-motion', expect: 'fail', kinds: ['infinite-animation', 'screenshots-differ'], viewport: 'phone390', ctx: { waitMs: 1700 },
    html: `<div id="h">${sh('<style>@keyframes spin{to{transform:rotate(1turn)}}</style><div style="margin:20px;width:60px;height:60px;background:#e55;animation:spin 3.3s linear infinite"></div>')}</div>` },
  { id: 'motion-good-stops-under-reduce', probe: 'reduced-motion', expect: 'pass', viewport: 'phone390', ctx: { waitMs: 800 },
    html: `<div id="h">${sh('<style>@keyframes spin{to{transform:rotate(1turn)}}.s{margin:20px;width:60px;height:60px;background:#5e5;animation:spin 3.3s linear infinite}@media (prefers-reduced-motion:reduce){.s{animation:none}}</style><div class="s"></div>')}</div>` },

  // ---- data-ecco-perf low
  { id: 'perf-bad-backdrop-and-translucent-dock', probe: 'perf-low', expect: 'fail', kinds: ['backdrop-filter', 'dock-not-solid'], viewport: 'phone390',
    html: '<div class="ecco-dock" style="--ecco-dock-solid:#0f1830;backdrop-filter:blur(12px);background:rgba(20,30,58,.5);padding:12px;color:#fff">dock</div>' },
  { id: 'perf-good-solid-dock', probe: 'perf-low', expect: 'pass', viewport: 'phone390',
    html: '<div class="ecco-dock" style="--ecco-dock-solid:#0f1830;backdrop-filter:none;background:#0f1830;padding:12px;color:#fff">dock</div>' },

  { id: 'perf-good-nested-card-host-gets-the-pair', probe: 'perf-low', expect: 'pass', viewport: 'phone390',
    html: `<div id="h">${sh('<ecco-inner><template shadowrootmode="open"><style>.ecco-dock{--ecco-dock-solid:#0f1830;backdrop-filter:blur(12px);background:rgba(20,30,58,.5);padding:12px;color:#fff}:host([data-ecco-perf="low"]) .ecco-dock{backdrop-filter:none;background:#0f1830}</style><div class="ecco-dock">a dock inside a card inside the shell</div></template></ecco-inner>')}</div>` },
  { id: 'perf-bad-nested-card-host-ignores-the-pair', probe: 'perf-low', expect: 'fail', kinds: ['backdrop-filter', 'dock-not-solid'], viewport: 'phone390',
    html: `<div id="h">${sh('<ecco-inner><template shadowrootmode="open"><style>.ecco-dock{--ecco-dock-solid:#0f1830;backdrop-filter:blur(12px);background:rgba(20,30,58,.5);padding:12px;color:#fff}</style><div class="ecco-dock">a dock that ignores perf low</div></template></ecco-inner>')}</div>` },

  // ---- theme
  { id: 'theme-bad-scene-follows-theme', probe: 'theme', expect: 'fail', kinds: ['theme'], viewport: 'phone390', theme: 'light',
    html: '<div class="ecco-shell" data-ecco-theme="light">scene that went light</div>' },
  { id: 'theme-bad-flat-stays-dark', probe: 'theme', expect: 'fail', kinds: ['theme'], viewport: 'phone390', theme: 'light',
    html: '<div data-ecco-theme="dark" data-surface="flat">flat card that ignores the theme</div>' },
  { id: 'theme-good', probe: 'theme', expect: 'pass', viewport: 'phone390', theme: 'light',
    html: '<div class="ecco-shell" data-ecco-theme="dark">night scene</div><div data-ecco-theme="light" data-surface="flat">flat follows</div>' },

  // ---- geometry (a stand-in shell: the class names are the ones of scene.css)
  { id: 'geometry-bad-lip-and-pins', probe: 'geometry', expect: 'fail', kinds: ['lip', 'pin-overlap', 'pin-title-overlap', 'pin-in-lip-band'], viewport: 'phone390',
    html: `<div class="ecco-shell" style="width:360px;position:relative;--ecco-lip:44px">
      <div class="ecco-scene" style="height:300px;position:relative;background:#123">
        <div class="ecco-title-chip" style="position:absolute;left:10px;top:10px;width:100px;height:30px">ECCO</div>
        <div class="ecco-pin" style="position:absolute;left:20px;top:20px;width:90px;height:40px">pin a</div>
        <div class="ecco-pin" style="position:absolute;left:20px;top:30px;width:90px;height:40px">pin b</div>
        <div class="ecco-pin" style="position:absolute;left:200px;top:260px;width:90px;height:36px">too low</div>
      </div>
      <div class="ecco-dock" style="margin-top:0;height:80px">dock does not overlap the stage</div></div>` },
  { id: 'geometry-good', probe: 'geometry', expect: 'pass', viewport: 'phone390',
    html: `<div class="ecco-shell" style="width:360px;position:relative;--ecco-lip:44px">
      <div class="ecco-scene" style="height:300px;position:relative;background:#123">
        <div class="ecco-title-chip" style="position:absolute;left:10px;top:10px;width:100px;height:30px">ECCO</div>
        <div class="ecco-pin" style="position:absolute;left:20px;top:80px;width:90px;height:40px">pin a</div>
        <div class="ecco-pin" style="position:absolute;left:200px;top:120px;width:90px;height:40px">pin b</div>
      </div>
      <div class="ecco-dock" style="margin-top:-44px;position:relative;height:80px">dock overlaps by the lip</div></div>` },

  // ---- F4
  { id: 'f4-bad-two-buttons-short-and-beside', probe: 'f4', expect: 'fail', kinds: ['f4-count', 'f4-height', 'f4-beside-button'], viewport: 'phone390', ctx: { expectF4: true },
    html: `<div id="h">${sh('<div class="ecco-emergency"><button style="height:48px;width:200px">STOP GRID CHARGING</button><button style="height:56px">END</button></div><button style="height:56px;width:200px">STOP GRID CHARGING</button>')}</div>` },
  { id: 'f4-bad-visible-when-not-expected', probe: 'f4', expect: 'fail', kinds: ['f4-count'], viewport: 'phone390', ctx: { expectF4: false },
    html: '<div class="ecco-emergency"><button style="height:56px;width:200px">STOP GRID CHARGING</button></div>' },
  { id: 'f4-bad-disabled-although-available', probe: 'f4', expect: 'fail', kinds: ['f4-disabled-while-available'], viewport: 'phone390', ctx: { expectF4: true, expectEnabled: true },
    html: '<div class="ecco-emergency"><button disabled style="height:56px;width:200px">STOP GRID CHARGING</button></div>' },
  { id: 'f4-good-one-alone', probe: 'f4', expect: 'pass', viewport: 'phone390', ctx: { expectF4: true, expectEnabled: true },
    html: '<div class="ecco-emergency"><button style="height:56px;width:200px">STOP GRID CHARGING</button></div>' },
  { id: 'f4-good-none-when-not-expected', probe: 'f4', expect: 'pass', viewport: 'phone390', ctx: { expectF4: false }, html: '<div>no emergency region</div>' },
  { id: 'f4-na-without-expectation', probe: 'f4', expect: 'n/a', viewport: 'phone390', html: '<div class="ecco-emergency"><button style="height:56px">STOP GRID CHARGING</button></div>' },

  // ---- scroll budget
  { id: 'scroll-bad-over-budget', probe: 'scroll-budget', expect: 'fail', kinds: ['over-budget'], viewport: 'phone390', ctx: { viewId: 'overview' },
    html: '<div style="height:5200px;background:#223"></div>' },
  { id: 'scroll-good-within-budget', probe: 'scroll-budget', expect: 'pass', viewport: 'phone390', ctx: { viewId: 'overview' }, html: '<div style="height:1200px;background:#223"></div>' },
  { id: 'scroll-na-no-budget', probe: 'scroll-budget', expect: 'n/a', viewport: 'tablet820', ctx: { viewId: 'system-health' }, html: '<div style="height:1200px"></div>' },

  // ---- hosting (F1): a stand-in shell and child registered for hass pushes
  ...hostingFixtures(),

  // ---- accessibility basics
  { id: 'a11y-bad-everything', probe: 'a11y', expect: 'fail', kinds: ['strip-role', 'control-name', 'gauge-label', 'positive-tabindex', 'title-only', 'focus-ring'], viewport: 'phone390', ctx: { maxTabs: 4 },
    html: `<div id="h">${sh('<style>button:focus{outline:none}</style><div class="ecco-strip ecco-strip--loud" role="status">Stopped</div><button></button><button>Go</button><div class="ecco-ring"></div><div tabindex="3">x</div><span title="only a title"></span>')}</div>` },
  { id: 'a11y-good', probe: 'a11y', expect: 'pass', viewport: 'phone390', ctx: { maxTabs: 4 },
    html: `<div id="h">${sh('<style>button:focus-visible{outline:3px solid #fff;outline-offset:2px}</style><div class="ecco-strip ecco-strip--loud" role="alert">Stopped</div><div class="ecco-strip" role="status">Fine</div><button>Go</button><div class="ecco-ring" aria-label="Battery 57 percent, target 80 percent"></div>')}</div>` },
  { id: 'a11y-good-card-root-with-its-own-level', probe: 'a11y', expect: 'pass', viewport: 'phone390', ctx: { maxTabs: 4 },
    html: `<div id="h">${sh('<style>button:focus-visible{outline:3px solid #fff;outline-offset:2px}</style><div class="ecco-card card" data-level="fault">a card that names its own level, not a strip</div><button>Go</button>')}</div>` },
  { id: 'a11y-good-label-wrapped-input', probe: 'a11y', expect: 'pass', viewport: 'phone390', ctx: { maxTabs: 4 },
    html: `<div id="h">${sh('<style>button:focus-visible,input:focus-visible{outline:3px solid #fff;outline-offset:2px}</style><label>Search <input type="search"></label>')}</div>` },
  { id: 'a11y-bad-unlabelled-input', probe: 'a11y', expect: 'fail', kinds: ['control-name'], viewport: 'phone390', ctx: { maxTabs: 4 },
    html: `<div id="h">${sh('<style>button:focus-visible,input:focus-visible{outline:3px solid #fff;outline-offset:2px}</style><input type="search" placeholder="only a placeholder">')}</div>` },
  { id: 'a11y-bad-bare-level-without-a-role', probe: 'a11y', expect: 'fail', kinds: ['strip-role'], viewport: 'phone390', ctx: { maxTabs: 4 },
    html: `<div id="h">${sh('<div data-level="attention">a bare status element with no role</div>')}</div>` },

  // ---- identity (DOM)
  { id: 'identity-bad-two-shells-bad-crop-safety-in-details', probe: 'identity', expect: 'fail', kinds: ['I1-shell-count', 'I1-crop', 'I3-title-chip', 'I13-safety-in-closed-details'], viewport: 'phone390', ctx: { expectShell: true },
    html: '<ecco-scene-shell crop="forest"></ecco-scene-shell><ecco-scene-shell crop="garden"></ecco-scene-shell><details><summary>More</summary>The 5-minute safety timer is armed.</details>' },
  { id: 'identity-good', probe: 'identity', expect: 'pass', viewport: 'phone390', ctx: { expectShell: true },
    html: '<ecco-scene-shell crop="garden"><span class="ecco-title-chip">ECCO</span></ecco-scene-shell><details><summary>What Hold battery does</summary>It keeps the battery where it is.</details>' },
];

function hostingFixtures() {
  const define = (bad) => `
    class FxChild extends HTMLElement {
      constructor() { super(); this.attachShadow({ mode: 'open' }).innerHTML = '<b id="fig">-</b>'; }
      set hass(h) { this._h = h; if (!this.constructor.dead) { const o = h.states['sensor.fx']; this.shadowRoot.getElementById('fig').textContent = o ? o.state : '-'; } }
    }
    class FxShell extends HTMLElement {
      constructor() { super(); const r = this.attachShadow({ mode: 'open' });
        r.innerHTML = '<div class="plate" id="plate" style="height:40px;background:#345"></div><div class="wrap" style="${bad === 'root' ? 'filter:drop-shadow(0 0 1px #000)' : ''}"><div class="ecco-dock" style="backdrop-filter:blur(8px);background:rgba(20,30,58,.6);padding:8px"><slot></slot></div></div>'; }
      set hass(h) {
        ${bad === 'plate' ? "const old = this.shadowRoot.getElementById('plate'); const n = old.cloneNode(true); old.replaceWith(n);" : ''}
      }
    }
    ${bad === 'child' ? 'FxChild.dead = true;' : ''}
    customElements.define('fx-child', FxChild); customElements.define('fx-shell', FxShell);`;
  const html = '<fx-shell data-rig-hass id="shell"><fx-child data-rig-hass id="child"></fx-child></fx-shell>';
  const cfg = { shell: 'fx-shell', plate: '#plate', child: 'fx-child', figure: '#fig', dock: '.ecco-dock', patch: { 'sensor.fx': { state: '42', attributes: {} } } };
  const base = { probe: 'hosting-f1', viewport: 'phone390', world: world({ 'sensor.fx': '1' }), html, ctx: { hosting: cfg } };
  return [
    { ...base, id: 'hosting-bad-shell-replaces-plate', expect: 'fail', kinds: ['plate-replaced', 'shell-rerendered'], define: define('plate') },
    { ...base, id: 'hosting-bad-backdrop-root', expect: 'fail', kinds: ['backdrop-root'], define: define('root') },
    { ...base, id: 'hosting-bad-child-does-not-update', expect: 'fail', kinds: ['child-did-not-update'], define: define('child') },
    { ...base, id: 'hosting-good', expect: 'pass', define: define('none') },
  ];
}
