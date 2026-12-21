// The templates every view is made of (Lit). Pure view: the model decides what is shown, this file decides how it looks. Every value reaches the
// DOM through a Lit binding, never innerHTML (the one `unsafeHTML` is the icon sprite and the gauge SVG, both built here from numbers and fixed
// strings, never from entity text). Markup follows the specification's proof page (spec/proof) and components.css sections 21 to 29.
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import { icon, sprite } from "../../../ecco-design/src/icons.ts";
import type { IconName } from "../../../ecco-design/src/icons.ts";
import { COPY } from "../copy.ts";
import type { GaugeModel, HeroChip, HeroFigure, HeroModel, MeterModel, Tone } from "../model/gentleHero.ts";
import type { InUseModel, InUseRow } from "../model/inUse.ts";
import type { RailModel } from "../model/rail.ts";
import type { WhyModel } from "../model/why.ts";
import { gaugeSvg, ringSvg } from "./gauge.ts";

export const ICONS_USED: readonly IconName[] = ["moon", "bolt", "clock", "check", "alert", "info", "chevron", "target", "gauge", "calendar", "sliders", "undo", "lock", "plug", "battery", "stop", "leaf"];

/** One hidden symbol block per shadow root, holding only the icons the card uses. */
export const spriteTpl = (): TemplateResult => html`${unsafeHTML(sprite(ICONS_USED))}`;
export const iconTpl = (name: IconName, size?: "sm" | "lg"): TemplateResult => html`${unsafeHTML(icon(name, size ? { size } : {}))}`;

/** The class that colours a state: violet for the Gentle identity, a status tone otherwise. */
export function toneClass(tone: Tone): string {
  switch (tone) {
    case "ok": return "ecco-t-ok";
    case "info": return "ecco-t-info";
    case "warn": return "ecco-t-warn";
    case "alert": return "ecco-t-alert";
    case "neutral": return "ecco-t-neutral";
    default: return "ecco-a-gentle";
  }
}

/** The state pill: a live dot while it is charging. */
export function pillTpl(hero: HeroModel): TemplateResult {
  return html`<span class="ecco-pill ecco-pill--sm ${toneClass(hero.tone)} ${hero.live ? "ecco-pill--live" : ""}" data-pill=${hero.state}>${hero.live ? html`<span class="ecco-pill__dot"></span>` : nothing}${hero.pill}</span>`;
}

// ---- figures --------------------------------------------------------------------------------------------------------------------------

function valueTpl(f: HeroFigure): TemplateResult {
  const fig = f.figure;
  if (fig.state === "estimate") return html`<span class="ecco-value" data-state="estimate"><span class="ecco-value__n">${fig.n}</span></span>`;
  if (fig.unit) return html`${fig.n}<span class="ecco-unit">${fig.unit}</span>`;
  return html`${fig.n}`;
}

const figureAria = (f: HeroFigure): string => `${f.label}: ${f.figure.text}. ${f.kind}.`;

export function metricTpl(f: HeroFigure, key: string, large = true): TemplateResult {
  return html`<div class="ecco-metric ${large ? "ecco-metric--lg" : ""} ${f.na ? "ecco-metric--na" : ""}" data-fig=${key} data-fig-state=${f.figure.state} aria-label=${figureAria(f)}>
    <div class="ecco-metric__top"><span class="ecco-metric__label">${f.label}</span><span class="ecco-kind">${f.kind}</span></div>
    <div class="ecco-metric__value">${valueTpl(f)}</div>
    <div class="ecco-metric__sub">${f.sub}</div>
  </div>`;
}

export function costTpl(c: NonNullable<HeroModel["cost"]>): TemplateResult {
  // a figure (an estimate, with its label) or "Not available" with the plain reason it is not one
  const na = c.value === COPY.cost.value;
  return html`<div class="ecco-metric ${na ? "ecco-metric--na" : ""}" data-fig="cost" data-cost=${na ? "na" : "priced"} aria-label=${`${c.label}: ${c.value}. ${c.sub}.${c.why ? ` ${c.why}` : ""}`}>
    <div class="ecco-metric__top"><span class="ecco-metric__label">${c.label}</span><span class="ecco-kind">${COPY.kind.estimate}</span></div>
    <div class="ecco-metric__value">${c.value}</div>
    <div class="ecco-metric__sub">${c.sub}</div>
    ${c.why ? html`<div class="ecco-metric__sub" data-cost-why>${c.why}</div>` : nothing}
  </div>`;
}

// ---- "In use now" ---------------------------------------------------------------------------------------------------------------------

/** The rows the Settings view shows (the rest are the Gentle page's). */
export const SETTINGS_ROWS: readonly InUseRow["key"][] = ["control", "window", "chargesTo", "requested"];

/** The block of what is in use: label, value, its kind (Measured, Setting, Estimate) and a note. Nothing here is a control. */
export function inUseTpl(m: InUseModel, only?: readonly InUseRow["key"][]): TemplateResult | typeof nothing {
  if (!m.visible) return nothing;
  const rows = only ? m.rows.filter((r) => only.includes(r.key)) : m.rows;
  return html`<section class="ecco-inuse" data-inuse aria-label=${COPY.inUse.title}>
    <header class="ecco-inuse__head"><b class="ecco-eyebrow">${COPY.inUse.title}</b><span class="ecco-chip" data-inuse-chip>${m.chip}</span></header>
    <div class="ecco-inuse__rows">
      ${rows.map(
        (r) => html`<div class="ecco-inuse__row ${r.na ? "ecco-inuse__row--na" : ""}" data-inuse-row=${r.key}>
          <span class="ecco-inuse__k">${r.label}</span>
          <span class="ecco-inuse__d"><span class="ecco-inuse__v" data-inuse-value>${r.value}</span>${r.kind ? html` <span class="ecco-kind">${r.kind}</span>` : nothing}${r.note ? html`<span class="ecco-ctl__note ecco-inuse__n">${r.note}</span>` : nothing}</span>
        </div>`,
      )}
    </div>
    ${m.switchOn
      ? html`<div class="ecco-inuse__need" data-switch-on><p class="ecco-ctl__note" style="margin:0">${m.switchOn.lead}</p><ul class="ecco-inuse__list">${m.switchOn.items.map((x) => html`<li>${x}</li>`)}</ul></div>`
      : nothing}
  </section>`;
}

export function chipsTpl(chips: readonly HeroChip[]): TemplateResult | typeof nothing {
  if (!chips.length) return nothing;
  return html`<div class="ecco-chips" data-chips>${chips.map((c) => html`<span class="ecco-chip ${c.tone === "advice" ? "ecco-chip--tone ecco-a-gentle" : c.tone === "warn" ? "ecco-chip--tone ecco-t-warn" : ""}" data-chip=${c.tone}>${c.text}</span>`)}</div>`;
}

// ---- the gauge ------------------------------------------------------------------------------------------------------------------------

/** The big gauge (a wrapper, the SVG and the label). `size` is the pixel size of the square. */
export function gaugeTpl(g: GaugeModel, size: number, title: string): TemplateResult {
  const level = g.levelPct;
  return html`<div class="ecco-gauge ecco-a-gentle ${g.grey ? "ecco-gauge--grey" : ""}" data-gauge data-grey=${g.grey ? "1" : "0"} data-dim=${g.dim ? "1" : "0"} data-frozen=${g.frozen ? "1" : "0"} role="img" aria-label=${g.aria}
    style=${`--ecco-p:${level === null ? 0 : level.toFixed(1)}`}>
    ${unsafeHTML(gaugeSvg(level, g.targetPct, g.predictedPct, size))}
    <div class="ecco-gauge__label"><span class="ecco-gauge__value">${level === null ? COPY.dashes : html`${Math.round(level)}<span class="ecco-unit">%</span>`}</span><span class="ecco-gauge__cap">${g.cap ? `${g.cap}. ` : ""}${g.caption}</span></div>
    <span class="ecco-sr">${title}</span>
  </div>`;
}

/** The compact ring of the Home dock. */
export function ringTpl(g: GaugeModel): TemplateResult {
  const level = g.levelPct;
  return html`<div class="ecco-ring ecco-ring--target ecco-ring--lg ecco-a-gentle" data-ring data-grey=${g.grey ? "1" : "0"} data-dim=${g.dim ? "1" : "0"} role="img" aria-label=${g.aria} style=${`--ecco-ring-size:96px;--ecco-ring-w:5.5;--ecco-p:${level === null ? 0 : level.toFixed(1)}`}>
    ${unsafeHTML(ringSvg(level, g.targetPct, g.predictedPct))}
    <div class="ecco-ring__label"><span class="ecco-ring__value">${level === null ? COPY.dashes : `${Math.round(level)} %`}</span></div>
  </div>`;
}

// ---- the window rail ------------------------------------------------------------------------------------------------------------------

const anchorClass = (a: "l" | "c" | "r"): string => (a === "l" ? "ecco-win__lab--l" : a === "r" ? "ecco-win__lab--r" : "");

export function railTpl(r: RailModel, withTicks: boolean, withOpens = true): TemplateResult {
  const n = r.n ?? r.a;
  const p = r.p ?? n;
  const d = r.d ?? r.b;
  const aria = [`Charging window ${r.startLabel} to ${r.endLabel}`, r.nowLabel, r.estLabel, r.finishByLabel, r.opensLabel].filter(Boolean).join(", ");
  return html`<div class="ecco-rail"><div class="ecco-win ${r.dim ? "ecco-win--dim" : ""}" data-rail=${r.phase} role="img" aria-label=${aria} style=${`--a:${r.a};--b:${r.b};--n:${n};--p:${p};--d:${d}`}>
    ${withTicks ? html`<div class="ecco-win__ticks">${r.ticks.map((t) => html`<i style=${`--at:${t}`}></i>`)}</div>` : nothing}
    <div class="ecco-win__track">
      <span class="ecco-win__open"></span><span class="ecco-win__done"></span>${r.p !== null ? html`<span class="ecco-win__pred"></span>` : nothing}
      ${r.n !== null && r.nowLabel ? html`<span class="ecco-win__mk ecco-win__now" style=${`--at:${r.n}`}><span class="ecco-win__lab ${anchorClass(r.place.now)}">${r.nowLabel}</span></span>` : nothing}
      ${r.est !== null && r.estLabel ? html`<span class="ecco-win__mk ecco-win__est" style=${`--at:${r.est}`}>${r.place.est ? html`<span class="ecco-win__lab ecco-win__lab--${r.place.est.side} ${anchorClass(r.place.est.anchor)}">${r.estLabel}</span>` : nothing}</span>` : nothing}
      ${r.d !== null && r.finishByLabel ? html`<span class="ecco-win__mk ecco-win__dead" style=${`--at:${r.d}`}>${r.place.finishBy ? html`<span class="ecco-win__lab ecco-win__lab--r ecco-win__lab--above">${r.finishByLabel}</span>` : nothing}</span>` : nothing}
      <span class="ecco-win__edge" style="left:0">${r.startLabel}</span><span class="ecco-win__edge" style="right:0">${r.endLabel}</span>
    </div>
  </div>${withOpens && r.opensLabel ? html`<p class="ecco-ctl__note" data-opens style="margin:0">${r.opensLabel}</p>` : nothing}</div>`;
}

// ---- the house import meter -----------------------------------------------------------------------------------------------------------

export function meterTpl(m: MeterModel): TemplateResult {
  if (!m.visible) return html`<div class="ecco-meter" data-meter="hidden"><div class="ecco-meter__row"><span>${COPY.meter.label}</span><span data-meter-why>${m.hiddenWhy}</span></div></div>`;
  return html`<div class="ecco-meter" data-meter="visible">
    <div class="ecco-meter__row"><span>${COPY.meter.label}</span><span><b>${m.valueText}</b>${m.setByYou ? html` <i>${COPY.meter.setByYou}</i>` : nothing}</span></div>
    <div class="ecco-meter__bar" role="img" aria-label=${m.valueText}><span class="ecco-meter__fill" style=${`--ecco-v:${m.fillPct}`}></span><span class="ecco-meter__limit"></span></div>
    <p class="ecco-ctl__note" data-meter-note>${COPY.meter.note}</p>
  </div>`;
}

// ---- the why box ----------------------------------------------------------------------------------------------------------------------

export function whyTpl(w: WhyModel): TemplateResult {
  return html`<div class="ecco-why ecco-a-gentle" data-why>
    <span class="ecco-why__icon">${iconTpl("info")}</span>
    <div class="ecco-why__text">
      <b class="ecco-eyebrow">${COPY.why.title}</b>
      <p data-why-1 style="margin:2px 0 0">${w.layer1}</p>
      ${w.hasMore
        ? html`<details class="ecco-details" ?open=${w.open} data-why-more>
            <summary>${COPY.why.assumptionsTitle}</summary>
            <div class="ecco-details__body">
              ${w.layer2.map((l) => html`<p data-why-2 style="margin:4px 0">${l}</p>`)}
              ${w.layer3.map((l) => html`<p data-why-3 style="margin:4px 0">${l}</p>`)}
              ${w.assumptions ? html`<p data-why-assume class="ecco-ctl__note" style="margin:4px 0">${w.assumptions}</p>` : nothing}
            </div>
          </details>`
        : nothing}
    </div>
  </div>`;
}
