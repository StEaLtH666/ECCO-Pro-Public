// Card-specific styles of the Strategy card. Tokens only (no raw colour, no Home Assistant text or surface variable); container queries only,
// at the card's own width (UI_SPEC 3.0 item 7: 420, 520, 640, 760, 880, 1000, 1600). The components of the shared stylesheet (docks, lanes,
// steps, confidence, details, tiles, pills) are used as shipped; this file adds only the parts that are particular to this card.
import { css, unsafeCSS } from "lit";
import { ECCO_COMPONENTS_CSS, ECCO_TOKENS_CSS } from "../../ecco-design/src/ecco-design.css.ts";

export const cardCss = css`
  :host {
    display: block;
  }
  .ecco-bare {
    display: block;
  }
  .ecco-root {
    container-type: inline-size;
    display: grid;
    gap: var(--ecco-s-4);
    min-width: 0;
  }
  .ecco-card__head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    padding: 0 var(--ecco-s-1);
  }
  .ecco-notice {
    padding: var(--ecco-s-4);
  }

  /* the two days: one column, two from 640 px of card width */
  .ecco-days {
    display: grid;
    gap: var(--ecco-s-4);
    grid-template-columns: minmax(0, 1fr);
    align-items: start;
  }
  @container (min-width: 640px) {
    .ecco-days {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  .ecco-day {
    container-type: inline-size;
    min-width: 0;
  }
  .ecco-panel.ecco-day {
    padding: var(--ecco-s-4);
  }

  /* status line and advice bar */
  .ecco-statusline {
    display: flex;
    flex-wrap: wrap;
    gap: 4px var(--ecco-s-4);
    margin: 0;
    padding: 0 var(--ecco-s-1);
    font-size: var(--ecco-fs-sm);
    color: var(--ecco-text-2);
  }
  .ecco-sl__i b {
    font-weight: var(--ecco-fw-strong);
    color: var(--ecco-text);
  }
  .ecco-sl__i + .ecco-sl__i::before {
    content: "\\00b7";
    margin-right: var(--ecco-s-4);
    color: var(--ecco-text-3);
  }
  .ecco-statusline[data-tone="warn"] .ecco-sl__i:first-child {
    color: var(--ecco-warn-ink);
  }
  .ecco-statusline[data-tone="alert"] .ecco-sl__i:first-child {
    color: var(--ecco-alert-ink);
  }
  .ecco-sl__i[data-stale="true"] {
    color: var(--ecco-warn-ink);
    font-weight: var(--ecco-fw-strong);
  }

  /* one dock */
  .ecco-day__detail {
    display: grid;
    gap: var(--ecco-s-1);
  }
  .ecco-detail-line {
    font-size: var(--ecco-fs-sm);
  }
  .ecco-conf-row {
    padding: var(--ecco-s-2) 0;
  }
  .ecco-conf-cap {
    flex: 1 1 200px;
  }
  .ecco-dock__head .ecco-chips {
    justify-content: flex-end;
  }
  .ecco-reasons > summary span {
    flex: 1 1 auto;
  }

  /* lanes */
  .ecco-timeline__label {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 2px var(--ecco-s-3);
  }
  .ecco-lane-note {
    font-weight: var(--ecco-fw-body);
    color: var(--ecco-text-2);
  }
  .ecco-lane-note[data-state="unreadable"] {
    color: var(--ecco-warn-ink);
    font-weight: var(--ecco-fw-strong);
  }
  /* the axis words are essential text: 12 px, and a label that the "now" flag would cover is hidden */
  .ecco-timeline__axis {
    font-size: var(--ecco-fs-caption);
    height: 18px;
  }
  .ecco-tick--under-now {
    visibility: hidden;
  }
  .ecco-seg--past {
    opacity: 0.45;
  }
  .ecco-seg--suggested {
    border-style: dotted;
  }
  /* the sun curve is for wide docks only (UI_SPEC 3.6.2: 600 px and more; 640 px is the nearest allowed breakpoint) */
  .ecco-sunlane,
  .ecco-sun-caption {
    display: none;
  }
  @container (min-width: 640px) {
    .ecco-sunlane {
      display: grid;
    }
    .ecco-sun-caption {
      display: block;
    }
  }
  .ecco-sunlane__track {
    height: 40px;
    overflow: hidden;
  }
  .ecco-sun {
    display: block;
    width: 100%;
    height: 100%;
  }
  .ecco-sun__area {
    fill: var(--ecco-solar-soft);
    stroke: none;
  }
  .ecco-sun__line {
    fill: none;
    stroke: var(--ecco-solar);
    stroke-width: 1.4;
    stroke-dasharray: 3 3;
    vector-effect: non-scaling-stroke;
  }
  .ecco-step__est {
    display: grid;
    justify-items: end;
    gap: 0;
  }
  .ecco-tag--quiet {
    margin-left: 4px;
    text-transform: none;
    letter-spacing: 0;
    font-size: var(--ecco-fs-caption);
    font-weight: var(--ecco-fw-label);
  }

  /* energy and cost */
  .ecco-day__tiles {
    display: grid;
    gap: var(--ecco-s-2);
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  @container (min-width: 760px) {
    .ecco-day__tiles {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
  }
  .ecco-tile__value .ecco-unit {
    font-size: max(0.72em, var(--ecco-fs-caption));
  }
  .ecco-tile--na .ecco-value__n {
    font-size: clamp(18px, 5.4cqi, 24px);
    letter-spacing: -0.02em;
  }
  .ecco-tile--na .ecco-tile__sub {
    color: var(--ecco-text-2);
  }
  .ecco-cost {
    margin-top: var(--ecco-s-1);
  }

  /* the small Home dock */
  .ecco-compact {
    display: grid;
    gap: var(--ecco-s-2);
    align-content: start;
  }
  .ecco-compact__link {
    justify-self: start;
    text-decoration: none;
  }
  .ecco-compact__solar,
  .ecco-compact__weather {
    margin: 0;
  }

  /* Geek */
  .ecco-geek {
    display: grid;
    gap: var(--ecco-s-1);
    padding: var(--ecco-s-3);
    border: 1px solid var(--ecco-border);
    border-radius: var(--ecco-r-sub);
    font-size: var(--ecco-fs-sm);
  }
  .ecco-geek .ecco-banner {
    margin: 0 0 var(--ecco-s-2);
    padding: var(--ecco-s-2) var(--ecco-s-3);
    border: 1px solid var(--ecco-warn-line);
    border-radius: var(--ecco-r-sub);
    background: var(--ecco-warn-soft);
    color: var(--ecco-warn-ink);
    font-weight: var(--ecco-fw-strong);
  }
  .ecco-geek .ecco-mono,
  .ecco-geek-codes .ecco-mono {
    font-size: var(--ecco-fs-caption);
  }
  .ecco-geek-codes {
    margin-top: var(--ecco-s-2);
  }
  /* the Tonight list: the one divider where the date changes at midnight, and the small word of who acts */
  .ecco-step--divider .ecco-step__detail {
    font-weight: var(--ecco-fw-strong);
    color: var(--ecco-text-2);
  }
`;

export const strategyStyles = [unsafeCSS(ECCO_TOKENS_CSS), unsafeCSS(ECCO_COMPONENTS_CSS), cardCss];
