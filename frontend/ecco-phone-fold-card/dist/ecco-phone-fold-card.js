var w=`:host,
:root {
  --ecco-s-1: 4px;
  --ecco-s-2: 8px;
  --ecco-s-3: 12px;
  --ecco-s-4: 16px;
  --ecco-s-5: 20px;
  --ecco-s-6: 24px;
  --ecco-s-8: 32px;
  --ecco-s-10: 40px;
  --ecco-s-12: 48px;
  --ecco-r-card: var(--ecco-theme-radius-card, 24px);
  --ecco-r-panel: 20px;
  --ecco-r-sub: 16px;
  --ecco-r-tile: 14px;
  --ecco-r-field: 12px;
  --ecco-r-bar: 6px;
  --ecco-r-chip: 999px;
  --ecco-tap: 44px;
  --ecco-tap-lg: 56px;
  --ecco-icon: 22px;
  --ecco-icon-sm: 16px;
  --ecco-icon-lg: 28px;
  --ecco-badge: 36px;
  --ecco-stroke: 1.9;
  --ecco-font: var(--ecco-theme-font, var(--ha-font-family-body, var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif)));
  --ecco-font-mono: ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, "Liberation Mono", monospace;
  --ecco-fs-eyebrow: 11px;
  --ecco-fs-caption: 12px;
  --ecco-fs-sm: 13px;
  --ecco-fs-base: 14px;
  --ecco-fs-md: 16px;
  --ecco-fs-lg: 19px;
  --ecco-fs-xl: 24px;
  --ecco-fs-2xl: 32px;
  --ecco-fs-display: clamp(40px, 7cqi + 16px, 68px);
  --ecco-fw-body: 500;
  --ecco-fw-label: 600;
  --ecco-fw-strong: 700;
  --ecco-fw-num: 800;
  --ecco-fw-brand: 900;
  --ecco-ls-tight: -0.02em;
  --ecco-ls-num: -0.01em;
  --ecco-ls-eyebrow: 0.08em;
  --ecco-ls-wordmark: 0.34em;
  --ecco-lh-tight: 1.1;
  --ecco-lh-snug: 1.25;
  --ecco-lh-body: 1.4;
  --ecco-lh-loose: 1.55;
  --ecco-dur-fast: 160ms;
  --ecco-dur: 280ms;
  --ecco-dur-slow: 600ms;
  --ecco-dur-fade: 900ms;
  --ecco-breathe: 4.5s;
  --ecco-ease: cubic-bezier(0.2, 0.7, 0.2, 1);
  --ecco-ease-inout: cubic-bezier(0.45, 0, 0.25, 1);
  --ecco-glass-blur: 6px;
}
:host,
:root,
[data-ecco-theme="dark"] {
  color-scheme: dark;
  --ecco-bg-top: #14213a;
  --ecco-bg-mid: #0a1220;
  --ecco-bg-low: #0d1626;
  --ecco-panel: rgba(255, 255, 255, 0.045);
  --ecco-panel-2: rgba(255, 255, 255, 0.07);
  --ecco-tile: rgba(255, 255, 255, 0.035);
  --ecco-border: rgba(255, 255, 255, 0.09);
  --ecco-border-strong: rgba(255, 255, 255, 0.16);
  --ecco-hairline: rgba(255, 255, 255, 0.05);
  --ecco-track: rgba(255, 255, 255, 0.1);
  --ecco-glass: rgba(9, 14, 26, 0.84);
  --ecco-scrim: rgba(3, 7, 16, 0.62);
  --ecco-sheen: rgba(255, 255, 255, 0.07);
  --ecco-text: #e9eefb;
  --ecco-text-2: #9aa7c2;
  --ecco-text-3: #6b7894;
  --ecco-on-solid: #07101d;
  --ecco-focus: #7fe3ff;
  --ecco-shadow-card: 0 18px 50px rgba(0, 0, 0, 0.45);
  --ecco-shadow-raised: 0 8px 24px rgba(0, 0, 0, 0.35);
  --ecco-shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.55);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  --ecco-tint: 22%;
  --ecco-tint-soft: 14%;
  --ecco-line-mix: 45%;
  --ecco-glow-mix: 42%;
  --ecco-solar: #f7c948;
  --ecco-solar-ink: #ffd96b;
  --ecco-battery: #35e08a;
  --ecco-battery-ink: #62eaa6;
  --ecco-house: #22d3ee;
  --ecco-house-ink: #5de2f5;
  --ecco-import: #3ea6ff;
  --ecco-import-ink: #7cc0ff;
  --ecco-export: #f472b6;
  --ecco-export-ink: #f79bc9;
  --ecco-gentle: #b8a4ff;
  --ecco-gentle-ink: #cdbfff;
  --ecco-free: #5eead4;
  --ecco-free-ink: #8ff2e1;
  --ecco-dump: #ff8a3d;
  --ecco-dump-ink: #ffa66b;
  --ecco-accent: var(--ecco-theme-accent, #5aa9ff);
  --ecco-accent-ink: #8cc2ff;
  --ecco-accent-2: #7a6bff;
  --ecco-ok: #35e08a;
  --ecco-ok-ink: #62eaa6;
  --ecco-info: var(--ecco-theme-accent, #5aa9ff);
  --ecco-info-ink: #8cc2ff;
  --ecco-warn: #f5b942;
  --ecco-warn-ink: #ffcf70;
  --ecco-alert: #ff6b6b;
  --ecco-alert-ink: #ff9a9a;
  --ecco-alert-solid: #ff5c6c;
  --ecco-neutral: #8e9bb7;
  --ecco-neutral-ink: #aab6cf;
  --ecco-state-live: #6fdca0;
  --ecco-state-stale: #f2bd5c;
  --ecco-state-unavailable: #ff9d94;
  --ecco-state-unknown: #b4bfce;
  --ecco-state-simulated: #c9b0ff;
  --ecco-state-unverified: #f2bd5c;
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  color-scheme: light;
  --ecco-bg-top: #ffffff;
  --ecco-bg-mid: #edf2fa;
  --ecco-bg-low: #e2eaf5;
  --ecco-panel: rgba(255, 255, 255, 0.78);
  --ecco-panel-2: rgba(255, 255, 255, 0.96);
  --ecco-tile: rgba(255, 255, 255, 0.62);
  --ecco-border: rgba(16, 38, 78, 0.13);
  --ecco-border-strong: rgba(16, 38, 78, 0.26);
  --ecco-hairline: rgba(16, 38, 78, 0.08);
  --ecco-track: rgba(16, 38, 78, 0.1);
  --ecco-glass: rgba(255, 255, 255, 0.9);
  --ecco-scrim: rgba(13, 26, 51, 0.38);
  --ecco-sheen: rgba(255, 255, 255, 0.85);
  --ecco-text: #0d1a33;
  --ecco-text-2: #475877;
  --ecco-text-3: #7a88a6;
  --ecco-on-solid: #ffffff;
  --ecco-focus: #0b57d0;
  --ecco-shadow-card: 0 14px 40px rgba(25, 50, 100, 0.14);
  --ecco-shadow-raised: 0 6px 18px rgba(25, 50, 100, 0.12);
  --ecco-shadow-pop: 0 12px 32px rgba(25, 50, 100, 0.2);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.9);
  --ecco-tint: 14%;
  --ecco-tint-soft: 11%;
  --ecco-line-mix: 55%;
  --ecco-glow-mix: 30%;
  --ecco-solar: #b58000;
  --ecco-solar-ink: #7a5200;
  --ecco-battery: #0f9a53;
  --ecco-battery-ink: #0a7340;
  --ecco-house: #0891b2;
  --ecco-house-ink: #0e6f8a;
  --ecco-import: #2477e0;
  --ecco-import-ink: #1a5fb8;
  --ecco-export: #db2777;
  --ecco-export-ink: #b0195f;
  --ecco-gentle: #7c5cf0;
  --ecco-gentle-ink: #5b3fd0;
  --ecco-free: #0d9488;
  --ecco-free-ink: #0d6b64;
  --ecco-dump: #c2410c;
  --ecco-dump-ink: #9a3412;
  --ecco-accent: var(--ecco-theme-accent, #1a66e6);
  --ecco-accent-ink: #1a5fb8;
  --ecco-accent-2: #5b3fd0;
  --ecco-ok: #0f9a53;
  --ecco-ok-ink: #0a7340;
  --ecco-info: var(--ecco-theme-accent, #1a66e6);
  --ecco-info-ink: #1a5fb8;
  --ecco-warn: #b58000;
  --ecco-warn-ink: #8a4b00;
  --ecco-alert: #d92d3a;
  --ecco-alert-ink: #b3261e;
  --ecco-alert-solid: #d92d3a;
  --ecco-neutral: #5b6c8a;
  --ecco-neutral-ink: #475877;
  --ecco-state-live: #13693b;
  --ecco-state-stale: #8a4b00;
  --ecco-state-unavailable: #a8201a;
  --ecco-state-unknown: #515c6b;
  --ecco-state-simulated: #5b32a8;
  --ecco-state-unverified: #7a4d00;
}
:host,
:root,
[data-ecco-theme] {
  --ecco-solar-soft: color-mix(in srgb, var(--ecco-solar) var(--ecco-tint-soft), transparent);
  --ecco-solar-line: color-mix(in srgb, var(--ecco-solar) var(--ecco-line-mix), transparent);
  --ecco-solar-glow: color-mix(in srgb, var(--ecco-solar) var(--ecco-glow-mix), transparent);
  --ecco-battery-soft: color-mix(in srgb, var(--ecco-battery) var(--ecco-tint-soft), transparent);
  --ecco-battery-line: color-mix(in srgb, var(--ecco-battery) var(--ecco-line-mix), transparent);
  --ecco-battery-glow: color-mix(in srgb, var(--ecco-battery) var(--ecco-glow-mix), transparent);
  --ecco-house-soft: color-mix(in srgb, var(--ecco-house) var(--ecco-tint-soft), transparent);
  --ecco-house-line: color-mix(in srgb, var(--ecco-house) var(--ecco-line-mix), transparent);
  --ecco-house-glow: color-mix(in srgb, var(--ecco-house) var(--ecco-glow-mix), transparent);
  --ecco-import-soft: color-mix(in srgb, var(--ecco-import) var(--ecco-tint-soft), transparent);
  --ecco-import-line: color-mix(in srgb, var(--ecco-import) var(--ecco-line-mix), transparent);
  --ecco-import-glow: color-mix(in srgb, var(--ecco-import) var(--ecco-glow-mix), transparent);
  --ecco-export-soft: color-mix(in srgb, var(--ecco-export) var(--ecco-tint-soft), transparent);
  --ecco-export-line: color-mix(in srgb, var(--ecco-export) var(--ecco-line-mix), transparent);
  --ecco-export-glow: color-mix(in srgb, var(--ecco-export) var(--ecco-glow-mix), transparent);
  --ecco-gentle-soft: color-mix(in srgb, var(--ecco-gentle) var(--ecco-tint-soft), transparent);
  --ecco-gentle-line: color-mix(in srgb, var(--ecco-gentle) var(--ecco-line-mix), transparent);
  --ecco-gentle-glow: color-mix(in srgb, var(--ecco-gentle) var(--ecco-glow-mix), transparent);
  --ecco-free-soft: color-mix(in srgb, var(--ecco-free) var(--ecco-tint-soft), transparent);
  --ecco-free-line: color-mix(in srgb, var(--ecco-free) var(--ecco-line-mix), transparent);
  --ecco-free-glow: color-mix(in srgb, var(--ecco-free) var(--ecco-glow-mix), transparent);
  --ecco-dump-soft: color-mix(in srgb, var(--ecco-dump) var(--ecco-tint-soft), transparent);
  --ecco-dump-line: color-mix(in srgb, var(--ecco-dump) var(--ecco-line-mix), transparent);
  --ecco-dump-glow: color-mix(in srgb, var(--ecco-dump) var(--ecco-glow-mix), transparent);
  --ecco-accent-soft: color-mix(in srgb, var(--ecco-accent) var(--ecco-tint-soft), transparent);
  --ecco-accent-line: color-mix(in srgb, var(--ecco-accent) var(--ecco-line-mix), transparent);
  --ecco-accent-glow: color-mix(in srgb, var(--ecco-accent) var(--ecco-glow-mix), transparent);
  --ecco-ok-soft: color-mix(in srgb, var(--ecco-ok) var(--ecco-tint-soft), transparent);
  --ecco-ok-line: color-mix(in srgb, var(--ecco-ok) var(--ecco-line-mix), transparent);
  --ecco-ok-glow: color-mix(in srgb, var(--ecco-ok) var(--ecco-glow-mix), transparent);
  --ecco-info-soft: color-mix(in srgb, var(--ecco-info) var(--ecco-tint-soft), transparent);
  --ecco-info-line: color-mix(in srgb, var(--ecco-info) var(--ecco-line-mix), transparent);
  --ecco-info-glow: color-mix(in srgb, var(--ecco-info) var(--ecco-glow-mix), transparent);
  --ecco-warn-soft: color-mix(in srgb, var(--ecco-warn) var(--ecco-tint-soft), transparent);
  --ecco-warn-line: color-mix(in srgb, var(--ecco-warn) var(--ecco-line-mix), transparent);
  --ecco-warn-glow: color-mix(in srgb, var(--ecco-warn) var(--ecco-glow-mix), transparent);
  --ecco-alert-soft: color-mix(in srgb, var(--ecco-alert) var(--ecco-tint-soft), transparent);
  --ecco-alert-line: color-mix(in srgb, var(--ecco-alert) var(--ecco-line-mix), transparent);
  --ecco-alert-glow: color-mix(in srgb, var(--ecco-alert) var(--ecco-glow-mix), transparent);
  --ecco-neutral-soft: color-mix(in srgb, var(--ecco-neutral) var(--ecco-tint-soft), transparent);
  --ecco-neutral-line: color-mix(in srgb, var(--ecco-neutral) var(--ecco-line-mix), transparent);
  --ecco-neutral-glow: color-mix(in srgb, var(--ecco-neutral) var(--ecco-glow-mix), transparent);
  --ecco-gradient-accent: linear-gradient(135deg, var(--ecco-accent), var(--ecco-accent-2));
  --ecco-page: radial-gradient(120% 90% at 20% 0%, var(--ecco-bg-top) 0%, var(--ecco-bg-mid) 48%, var(--ecco-bg-low) 100%);
  --ecco-a: var(--ecco-accent);
  --ecco-a-ink: var(--ecco-accent-ink);
  --ecco-a-soft: var(--ecco-accent-soft);
  --ecco-a-line: var(--ecco-accent-line);
  --ecco-a-glow: var(--ecco-accent-glow);
}
:host,
:root,
[data-ecco-theme] {
  --ecco-scene-lamp: 255, 178, 86;
  --ecco-scene-shadow: 5, 10, 22;
  --ecco-scene-bg: #050a14;
  --ecco-lip: 52px;
  --ecco-lip-narrow: 44px;
  --ecco-blur-dock: 16px;
  --ecco-blur-chrome: 46px;
  --ecco-wall-k: 1;
  --ecco-feature-fill: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
}
:host,
:root,
[data-ecco-theme="dark"] {
  --ecco-dock-fill-1: rgba(20, 30, 58, 0.92);
  --ecco-dock-fill-2: rgba(9, 14, 27, 0.90);
  --ecco-dock-solid: #0f1830;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 8%;
  --ecco-dock-border: rgba(255, 255, 255, 0.14);
  --ecco-dock-text-2: #b4c0d8;
  --ecco-pin-fill: rgba(9, 14, 26, 0.84);
  --ecco-chip-glass: rgba(9, 14, 26, 0.74);
  --ecco-strip-fill-1: rgba(26, 38, 70, 0.80);
  --ecco-strip-fill-2: rgba(9, 14, 27, 0.78);
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  --ecco-dock-fill-1: rgba(255, 255, 255, 0.94);
  --ecco-dock-fill-2: rgba(244, 248, 255, 0.92);
  --ecco-dock-solid: #ffffff;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 0%;
  --ecco-dock-border: rgba(16, 38, 78, 0.16);
  --ecco-dock-text-2: #475877;
  --ecco-pin-fill: rgba(255, 255, 255, 0.9);
  --ecco-chip-glass: rgba(255, 255, 255, 0.82);
  --ecco-strip-fill-1: rgba(255, 255, 255, 0.92);
  --ecco-strip-fill-2: rgba(244, 248, 255, 0.9);
}
`;function p(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}var g=600,P=56;function U(e){return typeof e=="number"&&Number.isFinite(e)&&e>0&&e<g}function I(e,t){let o=typeof e=="number"&&Number.isFinite(e)&&e>0?e:null;if(o===null)return null;let c=typeof t=="number"&&Number.isFinite(t)&&t>0?t:null;return c!==null&&c>=g?Math.max(o,c):o}function _(e){let t=typeof e.clientWidth=="number"?e.clientWidth:null,o=e.ownerDocument?.defaultView??null,c=o!==null&&typeof o.innerWidth=="number"?o.innerWidth:null;return I(t,c)}function k(e){return e.enabled!==!0||!U(e.widthPx)?"plain":e.forced?"held":e.userOpen===!0?"open":"folded"}function y(e,t){return t==="folded"?!0:t==="open"?!1:e}var z=e=>`ecco-pfold-${e}-head`,E=e=>`ecco-pfold-${e}-body`,X=e=>e!=="open",f=e=>String(e).replace(/\s+/g," ").trim();function C(e){let t=e.mode==="folded",o=X(e.mode)&&f(e.status)!==""?`<span class="ecco-pfold__status" data-pfold-status title="${p(f(e.status))}">${p(f(e.status))}</span>`:"";return`<div class="ecco-pfold__head"><button type="button" class="ecco-pfold__btn" id="${z(e.id)}" aria-expanded="${t?"false":"true"}" aria-controls="${E(e.id)}" aria-disabled="${e.mode==="held"?"true":"false"}" data-pfold-toggle><span class="ecco-pfold__text"><span class="ecco-pfold__title">${p(f(e.title))}</span><span class="ecco-pfold__hint">${p(f(e.hint))}</span>${o}</span><span class="ecco-pfold__chev" aria-hidden="true"></span></button></div>`}function H(e,t){let o=e.firstElementChild?.firstElementChild??null,c=typeof e.getRootNode=="function"?e.getRootNode():null,a=o!==null&&c!==null&&c.activeElement===o;e.innerHTML=t;let r=e.firstElementChild?.firstElementChild??null;a&&r!==null&&typeof r.focus=="function"&&r.focus({preventScroll:!0})}function S(e){return{id:E(e.id),role:"region","aria-labelledby":z(e.id),"data-pfold-mode":e.mode,hidden:e.mode==="folded"?"":null}}var T=`
.ecco-pfold { display: block; min-width: 0; }
.ecco-pfold__head { margin: 0; }
.ecco-pfold__btn { display: flex; align-items: center; gap: 12px; box-sizing: border-box; width: 100%; min-height: ${P}px; margin: 0; padding: 8px 14px; text-align: left; font: inherit; color: var(--ecco-text); background: var(--ecco-tile); border: 1px solid var(--ecco-border-strong); border-radius: var(--ecco-r-field); cursor: pointer; -webkit-tap-highlight-color: transparent; }
.ecco-pfold__btn:focus-visible { outline: 3px solid var(--ecco-focus); outline-offset: 2px; }
.ecco-pfold__btn[aria-disabled="true"] { cursor: default; }
.ecco-pfold__text { display: grid; gap: 2px; flex: 1 1 auto; min-width: 0; }
.ecco-pfold__title { font-size: 16px; font-weight: 600; line-height: 1.25; overflow-wrap: anywhere; }
.ecco-pfold__hint { font-size: 13px; line-height: 1.3; color: var(--ecco-text-2); overflow-wrap: anywhere; }
.ecco-pfold__status { display: block; min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; font-size: 13px; font-weight: 600; line-height: 1.3; color: var(--ecco-text); }
.ecco-pfold__chev { flex: none; width: 9px; height: 9px; margin: 0 4px 3px 0; border-right: 2px solid currentColor; border-bottom: 2px solid currentColor; transform: rotate(45deg); transition: transform 160ms ease; }
.ecco-pfold__btn[aria-expanded="true"] .ecco-pfold__chev { margin: 3px 4px 0 0; transform: rotate(-135deg); }
.ecco-pfold__btn[aria-disabled="true"] .ecco-pfold__chev { display: none; }
.ecco-pfold__body { margin-top: 12px; min-width: 0; }
.ecco-pfold__body[hidden] { display: none; }
@media (prefers-reduced-motion: reduce) { .ecco-pfold__chev { transition: none; } }
`;function L(e){return e==="scene"||e==="dock"?e:"flat"}function B(e){return e==="light"||e==="dark"?e:"auto"}function K(e,t,o){if(L(o!==void 0?o:t?.surface)!=="flat")return"dark";let a=B(t?.theme!==void 0?t.theme:t?.ecco_theme);return a==="light"||a==="dark"?a:e?.themes?.darkMode===!1?"light":"dark"}function u(e,t,o){o===null?e.getAttribute(t)!==null&&e.removeAttribute(t):e.getAttribute(t)!==o&&e.setAttribute(t,o)}function A(e,t,o,c){let a=L(c!==void 0?c:o?.surface),r=K(t,o,a);return u(e,"data-ecco-theme",r),u(e,"data-surface",a),u(e,"data-ecco-motion",o?.motion==="off"?"off":null),r}var i="ecco-phone-fold-card",q="0.1.0";var G="Weather and forecast dampening",V="The daily weather forecast and the forecast dampening in use",l={dampening:"Forecast dampening in use",weatherUnread:"Open: the weather forecast cannot be read",weatherStale:"Open: the weather forecast is out of date",dampeningUnread:"Open: the forecast dampening cannot be read",tileUnread:"Open: a forecast value cannot be read",notInstalled:"A card in this panel is not installed.",notBuilt:"A card in this panel could not be built."},O=["visibility","grid_options","layout_options","view_layout"],Y=new Set(["type","title","contents","weather","dampening","stale_hours","theme","cards","card_mod",...O]),v=/^[a-z0-9_]+\.[a-z0-9_]+$/,b=e=>e!==null&&typeof e=="object"&&!Array.isArray(e),$=(e,t)=>typeof e=="string"&&e.length<=t&&/^[\x20-\x7e]+$/.test(e);function N(e){if(!b(e))throw new Error(`${i}: the configuration must be a mapping`);for(let n of Object.keys(e))if(!Y.has(n))throw new Error(`${i}: unknown option '${n}'`);let t=e.title===void 0?G:e.title;if(!$(t,80))throw new Error(`${i}: title must be plain text of at most 80 characters`);let o=e.contents===void 0?V:e.contents;if(!$(o,200))throw new Error(`${i}: contents must be plain text of at most 200 characters`);if(typeof e.weather!="string"||!v.test(e.weather))throw new Error(`${i}: weather must be the weather entity id`);if(typeof e.dampening!="string"||!v.test(e.dampening))throw new Error(`${i}: dampening must be the dampening factor's entity id`);let c=e.stale_hours===void 0?3:e.stale_hours;if(typeof c!="number"||!Number.isFinite(c)||c<=0||c>168)throw new Error(`${i}: stale_hours must be 0 to 168 hours`);let a=e.theme===void 0?"auto":e.theme;if(a!=="auto"&&a!=="light"&&a!=="dark")throw new Error(`${i}: theme must be auto, light or dark`);let r=e.cards;if(!Array.isArray(r)||r.length<1||r.length>6)throw new Error(`${i}: cards must list one to six cards`);for(let n of r)if(!b(n)||typeof n.type!="string"||n.type==="")throw new Error(`${i}: every card needs a type`);return{title:t,contents:o,weather:e.weather,dampening:e.dampening,staleHours:c,theme:a,cards:r,tiles:Q(r,[e.weather,e.dampening])}}var J=24;function Q(e,t){let o=[],c=a=>{typeof a=="string"&&v.test(a)&&!t.includes(a)&&!o.includes(a)&&o.length<J&&o.push(a)};for(let a of e)if(c(a.entity),Array.isArray(a.entities))for(let r of a.entities)c(b(r)?r.entity:r);return o}function R(e){let t={type:e.type};for(let[o,c]of Object.entries(e))o!=="type"&&!O.includes(o)&&(t[o]=c);return t}var Z=new Set(["","unknown","unavailable","none","null","nan"]),M=e=>e&&typeof e.state=="string"&&!Z.has(e.state.trim().toLowerCase())?e.state.trim():null,ee=e=>{let t=e?typeof e.last_updated=="string"?e.last_updated:typeof e.last_changed=="string"?e.last_changed:null:null,o=t===null?Number.NaN:Date.parse(t);return Number.isFinite(o)?o:null},oe=new Set(["","unknown","unavailable"]),ce=e=>e&&typeof e.state=="string"&&!oe.has(e.state.trim().toLowerCase())?e.state.trim():null;function F(e,t,o){let c=[],a=e[t.weather];if(M(a)===null)c.push("weather");else{let s=ee(a);(s===null||o-s>t.staleHours*36e5)&&c.push("weather-stale")}let r=M(e[t.dampening]),n=r===null?Number.NaN:Number(r);(r===null||!Number.isFinite(n)||n<0||n>1)&&c.push("dampening"),(t.tiles??[]).some(s=>ce(e[s])===null)&&c.push("tile");let d=c.includes("weather")?l.weatherUnread:c.includes("weather-stale")?l.weatherStale:c.includes("dampening")?l.dampeningUnread:c.includes("tile")?l.tileUnread:`${l.dampening}: ${n.toFixed(2)}`;return{forced:c.length>0,reasons:c,status:d}}var te=3e3,ae=`${w}
:host { display: block; }
.kids { display: grid; gap: var(--row-gap, 8px); min-width: 0; }
.kids[hidden] { display: none; }
.kid { min-width: 0; }
.kid[hidden] { display: none; }
.miss { margin: 0; padding: 8px 12px; color: var(--ecco-text-2); font-size: 13px; }
${T}`;function re(){let e=typeof window<"u"?window:{};return{loadCardHelpers:typeof e.loadCardHelpers=="function"?()=>e.loadCardHelpers():void 0,isDefined:t=>customElements.get(t)!==void 0,whenDefined:t=>customElements.whenDefined(t),createElement:t=>document.createElement(t),delay:t=>new Promise(o=>setTimeout(()=>o("timeout"),t))}}var W=e=>e.type.startsWith("custom:")?e.type.slice(7):`hui-${e.type}-card`;async function D(e,t){let o=R(e),c=W(e);try{if(e.type.startsWith("custom:")&&!t.isDefined(c)&&(await Promise.race([t.whenDefined(c).then(()=>"defined"),t.delay(te)]),!t.isDefined(c)))return{kind:"placeholder",reason:"not-installed"};if(t.loadCardHelpers){let n=await(await t.loadCardHelpers()).createCardElement(o);return!n||n.localName==="hui-error-card"?{kind:"placeholder",reason:"not-built"}:{kind:"element",element:n}}let a=t.createElement(c);return typeof a.setConfig=="function"&&a.setConfig(o),{kind:"element",element:a}}catch{return{kind:"placeholder",reason:"not-built"}}}var ne=typeof HTMLElement<"u"?HTMLElement:class{},h=class extends ne{constructor(){super(...arguments);this.now=()=>Date.now();this._config=null;this._hass=null;this._root=null;this._env=null;this._wired=!1;this._width=null;this._resizeWatch=null;this._user=null;this._mode="plain";this._kids=[];this._started=!1;this._shown="";this.widthPx=()=>this._width}static getStubConfig(){return{weather:"weather.forecast_home",dampening:"sensor.ecco_intent_pv_dampening",cards:[{type:"markdown",content:"A display tile."}]}}setConfig(o){this._config=N(o),this._kids=this._config.cards.map(c=>({cfg:c,wrap:null,made:null})),this._started=!1,this._shown="",this._build(),this._render()}set hass(o){this._hass=o!==null&&typeof o=="object"?o:null,this._look();for(let c of this._kids)this._push(c);this._render()}getCardSize(){return this._mode==="folded"?1:6}getGridOptions(){return{columns:"full",rows:"auto"}}connectedCallback(){if(this._ensureRoot(),this._resizeWatch===null&&typeof ResizeObserver<"u"){let o=new ResizeObserver(()=>this._measure());o.observe(this),this._resizeWatch=o}this._measure()}disconnectedCallback(){this._resizeWatch?.disconnect(),this._resizeWatch=null}_ensureRoot(){if(this._root)return this._root;let o=this;return this._root=o.shadowRoot??(typeof o.attachShadow=="function"?o.attachShadow({mode:"open"}):null),this._env||(this._env=re()),this._root}useEnv(o){this._env=o}_build(){let o=this._ensureRoot();!o||!this._config||(o.innerHTML=`<style>${ae}</style><div data-region="fold"></div><div class="kids" data-region="kids"></div>`,this._wired||(o.addEventListener("click",c=>this._onClick(c)),this._wired=!0))}_region(o){return this._root?this._root.querySelector(`[data-region="${o}"]`):null}_look(){!this._config||typeof this.setAttribute!="function"||A(this,this._hass,{theme:this._config.theme},"flat")}_measure(){let o=_(this),c=this._width!==null&&this._width<g,a=o!==null&&o<g;this._width=o,c!==a&&this._render()}_onClick(o){let c=o.target;c&&typeof c.closest=="function"&&c.closest("[data-pfold-toggle]")&&(this._user=y(this._user,this._mode),this._render())}_decide(){let o=this._config,c=this._hass&&typeof this._hass.states=="object"&&this._hass.states!==null?this._hass.states:{},a=F(c,o,this.now());return{mode:k({enabled:!0,widthPx:this.widthPx(),forced:a.forced,userOpen:this._user}),status:a.status}}_render(){let o=this._config;if(!o||!this._root||!this._hass)return;let{mode:c,status:a}=this._decide();this._mode=c,c!=="folded"&&this._start();let r=c==="plain"?null:{id:"weather",mode:c,title:o.title,hint:o.contents,status:a},n=this._region("fold"),d=this._region("kids"),s=r?C(r):"";if(n&&this._shown!==s&&(H(n,s),this._shown=s),d){let j=r?S(r):{id:null,role:null,"aria-labelledby":null,"data-pfold-mode":null,hidden:null};for(let[x,m]of Object.entries(j))m===null?d.removeAttribute(x):d.setAttribute(x,m)}}_doc(){let o=this._root;return o&&o.ownerDocument||(typeof document<"u"?document:null)}_start(){if(this._started||!this._env)return;let o=this._region("kids"),c=this._doc();if(!(!o||!c)){this._started=!0;for(let a of this._kids){let r=c.createElement("div");r.className="kid",o.appendChild(r),a.wrap=r}for(let a of this._kids)D(a.cfg,this._env).then(r=>{this._kids.includes(a)&&(a.made=r,this._fill(a),r.kind==="placeholder"&&r.reason==="not-installed"&&this._lateRegistration(a))})}}_lateRegistration(o){let c=this._env;if(!c)return;let a=()=>this._kids.includes(o)&&o.made!==null&&o.made.kind==="placeholder";c.whenDefined(W(o.cfg)).then(()=>a()?D(o.cfg,c):null).then(r=>{let n=o.wrap;if(!(r===null||!a()||!n||r.kind!=="element")){for(;n.children&&n.children.length>0&&typeof n.removeChild=="function";)n.removeChild(n.children[0]);o.made=r,this._fill(o)}},()=>{})}_fill(o){let c=o.wrap,a=this._doc();if(!(!c||!o.made||!a))if(o.made.kind==="element")c.appendChild(o.made.element),this._push(o);else{let r=a.createElement("p");r.className="miss",r.textContent=o.made.reason==="not-installed"?l.notInstalled:l.notBuilt,c.appendChild(r)}}_push(o){if(!(!this._hass||!o.made||o.made.kind!=="element"))try{o.made.element.hass=this._hass}catch{}}};if(typeof customElements<"u"&&typeof HTMLElement<"u"&&(customElements.get(i)||customElements.define(i,h),typeof window<"u")){let e=window;e.customCards=e.customCards||[],e.customCards.some(t=>t&&t.type===i)||e.customCards.push({type:i,name:"ECCO Phone Fold",description:"Hosts the weather card and the forecast dampening tile and folds them behind one heading on a phone. Held open while the forecast cannot be trusted.",preview:!1})}export{h as EccoPhoneFoldCard,te as REGISTER_WAIT_MS,i as TAG,q as VERSION,re as browserEnv,D as createChild};
