// The Exporting card's template (Lit, v0.2 components): the master head (badge, title, headline, sub-line, state pill, 44 px expander) and, when
// open, the figures, the Dump to Grid panel of the session kit and the reserve line. A template draws what the view model says and attaches the
// handlers of the PanelIO; it builds no call and reads no entity.
//
// Rules this file keeps: the reserve line is written ONCE per card, next to the stop-level control when there is one; an estimate carries its
// tilde (from data-state) and a hidden "about"; a figure with no source prints "--" with its reason; the loud state has role="alert"; the
// expander never hides safety words (the head carries the headline and the detail; only controls and figures fold).
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import { sprite } from "../../../ecco-design/src/icons.ts";
import { foldTpl } from "../../../ecco-design/src/phonefold.ts";
import type { FoldHead } from "../../../ecco-design/src/phonefold.ts";
import type { PanelIO } from "../../../ecco-session-kit/src/controller.ts";
import type { SessionVM } from "../../../ecco-session-kit/src/vm.ts";
import { PANEL_ICONS, ico } from "../../../ecco-session-kit/src/view/parts.ts";
import { dumpPanel } from "../../../ecco-session-kit/src/view/dumpPanel.ts";
import type { DumpPanelSlots } from "../../../ecco-session-kit/src/view/dumpPanel.ts";
import { fill, durText, kwText, pctText } from "../../../ecco-session-kit/src/format.ts";
import type { ExportingConfig } from "../config.ts";
import { A11Y, CARD, DECK, LIMITS, RESERVE } from "../copy.ts";
import type { ExportView, FigureRow } from "../model/exportVm.ts";

const SPRITE = sprite([...PANEL_ICONS, "arrowout", "chevron", "shield"]);

/** The tone of the pill, by state. */
const TONE: Record<string, string> = { idle: "ecco-t-ok", planned: "ecco-t-info", running: "ecco-t-info", held: "ecco-t-warn", stopped: "ecco-t-neutral", needs_you: "ecco-t-alert", unknown: "ecco-t-neutral" };

export interface ExportingProps {
  cfg: ExportingConfig;
  view: ExportView;
  vm: SessionVM;
  io: PanelIO;
  open: boolean;
  onToggle: () => void;
  /** HA7: the export controls folded on a phone (the heading with its status line; the panel under it only while open or held). Absent or null: drawn exactly as it always was. */
  fold?: { head: FoldHead; onToggle: () => void } | null;
}

/** "about 2.1 kWh" is an estimate: the number carries a tilde from its data-state, the word "about" is for screen readers. */
function figureValue(r: FigureRow): TemplateResult {
  if (r.state === "estimate" && r.text.startsWith("about ")) return html`<span class="ecco-sr">about </span>${r.text.slice(6)}`;
  return html`${r.text}`;
}

function figuresBlock(rows: FigureRow[]): TemplateResult | typeof nothing {
  if (!rows.length) return nothing;
  return html`
    <div class="ecco-panel-stack" data-section="figures">
      ${rows.map(
        (r) => html`
          <div class="ecco-field__row" data-figure=${r.key}>
            <span class="ecco-field__k">${r.label}${r.kind ? html` <span class="ecco-kind">${r.kind}${r.note ? `, ${r.note}` : ""}</span>` : r.note ? html` <span class="ecco-kind">${r.note}</span>` : nothing}</span>
            <span class="ecco-field__v ecco-value" data-state=${r.state}>${figureValue(r)}</span>
          </div>
        `,
      )}
    </div>
  `;
}

/**
 * The export limits, read-only: the permitted export, the power ceiling, the proven level and the schedule power cap, each with where it comes from, and one line that says whose limits they
 * are (the dongle's and Home Assistant's: the card only shows them). Nothing here is a control.
 */
function limitsBlock(limits: ExportView["limits"]): TemplateResult | typeof nothing {
  if (!limits) return nothing;
  return html`
    <div class="ecco-panel-stack" role="group" data-section="limits" aria-label=${LIMITS.heading}>
      ${limits.rows.map(
        (r) => html`
          <div class="ecco-field__row" data-limit=${r.key}>
            <span class="ecco-field__k">${r.label} <span class="ecco-kind">${r.kind}${r.note ? `, ${r.note}` : ""}</span></span>
            <span class="ecco-field__v ecco-value" data-state=${r.state}>${r.text}</span>
          </div>
        `,
      )}
      <p class="ecco-panel-note" data-limits-note>${limits.note}</p>
    </div>
  `;
}

/** The battery level against where the export stops and your reserve: two read-only marks on one bar. */
function levelBar(bar: NonNullable<ExportView["bar"]>): TemplateResult {
  const clamp = (v: number): number => Math.max(0, Math.min(100, v));
  return html`
    <div class="ecco-slider-wrap" data-figure="level-bar">
      <div class="ecco-bar" role="img" aria-label=${bar.aria}><i style=${`--v:${clamp(bar.level).toFixed(1)}`}></i></div>
      <i class="ecco-slider__mark ecco-level-stop" style=${`--ecco-mark:${clamp(bar.stop).toFixed(1)}`} aria-hidden="true"></i>
      ${bar.reserve === null ? nothing : html`<i class="ecco-slider__mark" style=${`--ecco-mark:${clamp(bar.reserve).toFixed(1)}`} aria-hidden="true"></i>`}
    </div>
  `;
}

const reserveBlock = (): TemplateResult => html`
  <div class="ecco-held" role="note" data-notice="reserve">
    ${ico("shield")}
    <p class="ecco-panel-banner__line" data-safety="reserve-line">${RESERVE.line}</p>
  </div>
`;

/** The sentence of a schedule banner while the run is waiting behind a hold: the deck's planned headline. */
export function bannerLine(vm: SessionVM): string {
  const s = vm.schedule;
  return fill(DECK.plannedHeadline, { when: s.startText, kw: kwText(s.powerW), stop: pctText(s.stopSoc), dur: durText(s.durationMin) });
}

function inner(p: ExportingProps): TemplateResult {
  const { view, vm, io } = p;
  // The reserve line stands next to the stop-level slider when there is one; otherwise once, below the panel.
  const sliderShown = (view.state === "idle" || view.state === "planned" || view.state === "stopped") && io.mode === "now";
  const slots: DumpPanelSlots = {
    reserve: { pct: view.reserve.pct, text: view.reserve.markText, plainText: view.reserve.plainText },
    afterStop: sliderShown ? reserveBlock() : nothing,
    bannerLine,
  };
  const tone = TONE[view.state] ?? "ecco-t-neutral";
  const head = html`
    <div class="ecco-master__head">
      <span class="ecco-icon-badge ecco-master__b">${ico("arrowout")}</span>
      <p class="ecco-master__title">${CARD.title}</p>
      <div class="ecco-master__main">
        <p class="ecco-master__headline" role=${view.state === "needs_you" ? "alert" : nothing} data-headline>${view.headline}</p>
        <p class="ecco-master__sub" data-detail>${[...view.detail, ...(!p.open && view.reserveShort ? [view.reserveShort] : [])].join(" ")}</p>
      </div>
      <div class="ecco-master__ctl">
        <span class="ecco-pill ecco-pill--sm ${tone}" data-pill>${view.state === "running" ? html`<span class="ecco-pill__dot"></span>` : nothing}${view.pill}</span>
        <button
          type="button"
          class="ecco-master__x"
          data-act="toggle"
          aria-expanded=${p.open ? "true" : "false"}
          aria-controls="ecco-export-body"
          aria-label=${p.open ? A11Y.collapse : A11Y.expand}
          ?disabled=${view.forcedOpen}
          @click=${() => p.onToggle()}
        >
          ${ico("chevron")}
        </button>
      </div>
    </div>
    ${p.open
      ? p.fold
        ? foldedBody(p, p.fold, slots, sliderShown)
        : html`<div class="ecco-master__body" id="ecco-export-body" data-section="body">
          ${view.bar ? levelBar(view.bar) : nothing} ${figuresBlock(view.figures)} ${limitsBlock(view.limits)} ${dumpPanel(vm, io, slots)} ${sliderShown ? nothing : reserveBlock()}
        </div>`
      : nothing}
  `;
  return head;
}

/**
 * HA7: the open master body with the Dump to Grid panel behind one phone heading. The level bar, the figures, the session's own status and the reserve sentence stay outside it. While the panel is
 * folded the stop-level slider is not drawn, so the reserve sentence (the one that stands beside that slider) is drawn once, below, as in every state without a slider.
 */
function foldedBody(p: ExportingProps, fold: NonNullable<ExportingProps["fold"]>, slots: DumpPanelSlots, sliderShown: boolean): TemplateResult {
  const { view, vm, io } = p;
  const folded = fold.head.mode === "folded";
  const panelSlots: DumpPanelSlots = folded ? { ...slots, afterStop: nothing } : slots;
  return html`<div class="ecco-master__body" id="ecco-export-body" data-section="body">
    ${view.bar ? levelBar(view.bar) : nothing} ${figuresBlock(view.figures)} ${limitsBlock(view.limits)} ${foldTpl(html, nothing, fold.head, dumpPanel(vm, io, panelSlots), fold.onToggle)} ${folded || !sliderShown ? reserveBlock() : nothing}
  </div>`;
}

/** The whole card. A flat surface paints its own card; a dock (hosted by the scene shell) is its own heavy-glass root. */
export function exportingCard(p: ExportingProps): TemplateResult {
  const unsafe = html`${unsafeHTML(SPRITE)}`;
  const label = A11Y.group;
  if ((p.cfg.surface ?? "flat") === "flat") {
    return html`<ha-card class="ecco-scope ecco-card ecco-master ecco-a-dump" role="group" aria-label=${label} ?data-open=${p.open}>${unsafe}${inner(p)}</ha-card>`;
  }
  return html`<section class="ecco-scope ecco-dock ecco-master ecco-a-dump" role="group" aria-label=${label} ?data-open=${p.open}>${unsafe}${inner(p)}</section>`;
}

export const notConfigured = (): TemplateResult => html`<ha-card class="ecco-scope ecco-card ecco-a-dump"><p class="ecco-panel-note" role="status">${CARD.notConfigured}</p></ha-card>`;
