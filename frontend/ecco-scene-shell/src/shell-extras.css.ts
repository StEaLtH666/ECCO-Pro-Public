// Shell-only CSS on top of the specification's three stylesheets: the crossfade of the plate, the unknown-pin colour, the compact title
// chip, the grey docked gauge and a few spacings. Plain CSS in a string so test/cssLint.test.ts can read it.
export const SHELL_EXTRA_CSS = `
/* shell-only additions (everything else is the specification's three stylesheets) */
.ecco-scene__img--cur[data-entering] {
  animation: ecco-scene-plate-in var(--ecco-crossfade, 900ms) ease-in-out both;
}
@keyframes ecco-scene-plate-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .ecco-scene__img--cur[data-entering] {
    animation: none;
  }
}
:host([data-ecco-motion="off"]) .ecco-scene__img--cur[data-entering] {
  animation: none;
}
/* a page's focus (L2-C2): the routes outside the page's subject are toned down, never removed */
.ecco-scene__routes g[data-dim] {
  opacity: 0.42;
}
.ecco-pin[data-unknown] .ecco-pin__sub {
  color: var(--ecco-state-unknown);
}
.ecco-pin .ecco-ring__value {
  white-space: nowrap;
}
.ecco-title-chip[data-compact] .ecco-title-chip__s {
  display: none;
}
/* the docked gauge sits on the battery cabinet: a glass disc behind its figure keeps the number legible over a bright plate.
   L1 (19 Dec 2026): the disc covers the whole gauge, scale marks included. It used to stop inside the ring of marks, so on the generic garden plate (the gauge now sits below the title
   chip, over the lighter lawn) the marks lay straight on the picture: 2.4 : 1 against the 3 : 1 the rig wants. The unit beside the figure takes the primary text colour (the muted one measured
   5.4 : 1 against the 7 : 1 a small text needs). */
.ecco-scene__gauge::before {
  content: "";
  position: absolute;
  inset: 0;
  z-index: -1;
  border-radius: 50%;
  background: var(--ecco-pin-fill);
  -webkit-backdrop-filter: blur(6px);
  backdrop-filter: blur(6px);
  box-shadow: 0 0 22px -6px var(--ecco-a-glow);
}
:host([data-ecco-perf="low"]) .ecco-scene__gauge::before,
[data-ecco-perf="low"] .ecco-scene__gauge::before {
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}
@media (prefers-reduced-transparency: reduce) {
  .ecco-scene__gauge::before {
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
.ecco-scene__gauge .ecco-gauge__value .ecco-unit {
  color: var(--ecco-text);
}
.ecco-scene__gauge[data-grey] {
  --ecco-a: var(--ecco-neutral);
  --ecco-a-ink: var(--ecco-neutral-ink);
  --ecco-a-glow: transparent;
}
/* the docks overlap the foot of the scene by exactly the lip (52 px, 44 px on a phone): with a row gap the overlap would be lip - gap */
.ecco-shell__grid {
  row-gap: 0;
}
.ecco-shell__dockslot {
  min-width: 0;
}
/* the advice bar and the Today dock span the docks grid; a lone dock (Power flow) spans it too */
.ecco-shell__docks > .ecco-advice-bar,
.ecco-shell__docks > .ecco-shell__today,
.ecco-shell__docks > .ecco-shell__dockslot:only-child {
  grid-column: 1 / -1;
}
/* mid layout of the side views: scene full width, docks below in two columns (UI_SPEC 6.1 R5); from 1000 px the column is one */
@container shell (min-width: 640px) and (max-width: 999px) {
  .ecco-shell__grid--side .ecco-shell__docks {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
.ecco-shell__dockslot > * {
  display: block;
}
.ecco-shell__placeholder-text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-shell__protect-h {
  margin: 0 0 10px;
}
.ecco-shell__tariff {
  margin-top: var(--ecco-s-3);
}
.ecco-shell__diag {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-dock-text-2);
}
/* the unit beside a pin figure is never under 12 px (the design rule says 11 px at the narrow size; the render rig measured it on a phone) */
.ecco-pin__value .ecco-unit {
  font-size: max(12px, 0.62em);
}
/* the gauge scale marks are drawn in the secondary text colour, not the decorative one: the render rig measured the decorative colour at 2.7 : 1 on the scene (the rule wants 3 : 1) */
.ecco-gauge__tick {
  stroke: var(--ecco-text-2);
}
/* UIFIX (round 3, mobile scrolling): on a phone the four navigation tiles are a 2 x 2 grid of compact tiles (30 px badge, no chevron, 44 px or more high) instead of four full-width rows; every
   title and live line is kept in full (the line wraps instead of being cut) */
@container (max-width: 479px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ecco-nav-tile {
    grid-template-columns: 30px minmax(0, 1fr);
    align-items: start;
    gap: 8px;
    min-height: var(--ecco-tap);
    padding: 8px 10px;
  }
  .ecco-nav-tile .ecco-icon-badge {
    --ecco-badge: 30px;
  }
  .ecco-nav-tile > .ecco-icon:last-child {
    display: none;
  }
  /* L1 (L1-4): on a phone the advice bar is snugger (8 px above and below, 12 px at the sides, a tighter line) so the forecast words that now sit in it do not push the page
     over its budget; every word stays, nothing is cut */
  .ecco-shell__docks > .ecco-advice-bar {
    padding: 8px 12px;
    gap: var(--ecco-s-2);
  }
  .ecco-shell__docks > .ecco-advice-bar p {
    line-height: 1.3;
  }
}
`;
