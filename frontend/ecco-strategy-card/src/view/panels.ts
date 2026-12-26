// The three read-only panels (Lit templates): Solar trust, the Morning report and the Road to everyday use. A function of the model and the config only: no state, no clock,
// no hass, no control and no link. Every unreadable figure is drawn at figure size as "Not available" with its reason (the tile does that), never as a calm number.
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { COPY } from "../copy.ts";
import type { StrategyConfig } from "../config.ts";
import type { MorningModel, RoadModel, RoadRow, SolarTrustModel } from "../model/panels.ts";
import type { PanelModel } from "../model/strategy.ts";
import { tileEl } from "./parts.ts";

const section = (cfg: StrategyConfig, accent: string, label: string, inner: TemplateResult): TemplateResult => {
  const flat = cfg.surface === "flat";
  return html`<section class="ecco-day ${flat ? "ecco-panel" : "ecco-dock"} ${accent}" aria-label="${label}">${inner}</section>`;
};

const kv = (k: string, v: string): TemplateResult => html`<div class="ecco-kv"><span class="ecco-kv__k">${k}</span><span class="ecco-kv__v">${v}</span></div>`;

export function solarEl(m: SolarTrustModel, cfg: StrategyConfig): TemplateResult {
  const T = COPY.solarTrust;
  return section(cfg, "ecco-a-solar", T.aria, html`
    <header class="ecco-dock__head"><div class="ecco-dock__titles"><p class="ecco-strat__date">${m.eyebrow}</p><h2 class="ecco-strat__h">${T.title}</h2></div></header>
    <div class="ecco-strat" data-panel="solar">
      <p class="ecco-caption ecco-detail-line" data-part="headline">${m.headline}</p>
      <div class="ecco-day__tiles">${m.tiles.map(tileEl)}</div>
      <div data-part="facts">${m.facts.map((f) => (f.label ? kv(f.label, f.value) : html`<p class="ecco-caption">${f.value}</p>`))}</div>
    </div>`);
}

export function morningEl(m: MorningModel, cfg: StrategyConfig): TemplateResult {
  const T = COPY.morning;
  return section(cfg, "ecco-a-gentle", T.aria, html`
    <header class="ecco-dock__head"><div class="ecco-dock__titles"><p class="ecco-strat__date">${m.eyebrow}</p><h2 class="ecco-strat__h">${m.headline}</h2></div></header>
    <div class="ecco-strat" data-panel="morning">
      ${kv(T.who, m.who.word)}
      ${m.resultLine ? kv(T.lastResult, m.resultLine) : nothing}
      <div class="ecco-day__tiles">${m.tiles.map(tileEl)}</div>
      <p class="ecco-caption" data-part="note">${m.note}</p>
    </div>`);
}

const TONE: Record<RoadRow["nowTone"], string> = { ok: "ecco-t-ok", warn: "ecco-t-warn", neutral: "ecco-t-neutral" };

function roadRowEl(r: RoadRow): TemplateResult {
  const T = COPY.road;
  return html`<div class="ecco-tile ecco-tile--bar ecco-a-${r.feature === "free_power" ? "free" : r.feature === "dump" ? "dump" : r.feature === "solar" ? "solar" : "gentle"}" data-feature="${r.feature}">
    <div class="ecco-tile__body">
      <span class="ecco-tile__label">${r.name}</span>
      <span class="ecco-tile__sub" data-part="now" data-tone="${r.nowTone}"><span class="ecco-tag ecco-tag--quiet ${TONE[r.nowTone]}">${T.nowLabel}</span> ${r.now}</span>
      <span class="ecco-tile__sub" data-part="proof"><span class="ecco-tag ecco-tag--quiet">${T.proofLabel}</span> ${r.proof ?? T.noProof}</span>
      <span class="ecco-tile__sub" data-part="next"><span class="ecco-tag ecco-tag--quiet">${T.nextLabel}</span> ${r.next ?? T.noNext}</span>
    </div>
  </div>`;
}

export function roadEl(m: RoadModel, cfg: StrategyConfig): TemplateResult {
  const T = COPY.road;
  return section(cfg, "ecco-a-gentle", T.aria, html`
    <header class="ecco-dock__head"><div class="ecco-dock__titles"><p class="ecco-strat__date">${m.eyebrow}</p><h2 class="ecco-strat__h">${T.title}</h2></div></header>
    <div class="ecco-strat" data-panel="road">
      <p class="ecco-caption ecco-detail-line">${m.intro}</p>
      <div class="ecco-day__tiles">${m.rows.map(roadRowEl)}</div>
      <p class="ecco-caption" data-part="note">${m.note}</p>
    </div>`);
}

export function panelEl(p: PanelModel, cfg: StrategyConfig): TemplateResult {
  if (p === null) return html`<div class="ecco-root"><p class="ecco-caption ecco-notice" role="status">${COPY.notes.failed}</p></div>`;
  switch (p.kind) {
    case "solar": return solarEl(p.solar, cfg);
    case "morning": return morningEl(p.morning, cfg);
    case "road": return roadEl(p.road, cfg);
  }
}
