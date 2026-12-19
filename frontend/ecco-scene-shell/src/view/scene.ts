// The stage: plate or drawn scene, routes, aura, veils, title chip, pins and the docked gauge. Templates only: every number and every
// text arrives in the view model from src/model (nothing is computed or typed here). Nothing here is a control.

import { html, nothing, svg, type TemplateResult } from "lit";
import { keyed } from "lit/directives/keyed.js";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import type { PinSpec } from "../model/pins.ts";
import { ringAria, ringLabel, type TitleChipBox } from "../model/pins.ts";
import type { Rect } from "../model/geometry.ts";
import type { RouteVM } from "../model/routes.ts";
import type { TitleVM } from "../model/title.ts";
import { COPY } from "../copy.ts";
import { gaugeSvg, type GaugeModel } from "./gauge.ts";
import { icon } from "./icons.ts";

export type Accent = "gentle" | "free" | "battery";

export interface SceneView {
  sh: number;
  crop: string;
  /** The named view of the scene (`full`, `battery`, `grid`, `solar`, `panorama`), or null when the page names none. */
  focus: string | null;
  /** Plate transform in stage px. */
  plate: { pw: number; pl: number; pt: number };
  mode: "plate" | "vector";
  plateUrl: string | null;
  previousUrl: string | null;
  crossfadeMs: number;
  vectorSvg: string | null;
  /** A plate is fading in over the drawn scene: the drawn scene stays underneath until the fade ends. */
  fromVector: boolean;
  routes: RouteVM[];
  aura: { x: number; y: number; accent: Accent; idle: boolean } | null;
  stopped: boolean;
  title: TitleVM;
  chip: TitleChipBox;
  pins: Array<{ spec: PinSpec; box: Rect }>;
  gauge: { model: GaugeModel; rect: Rect; grey: boolean } | null;
  onPlateError: (url: string) => void;
}

const TONE_CLASS: Record<PinSpec["tone"], string> = {
  house: "ecco-a-house",
  solar: "ecco-a-solar",
  battery: "ecco-a-battery",
  import: "ecco-a-import",
  export: "ecco-a-export",
  alert: "ecco-t-alert",
  warn: "ecco-t-warn",
  neutral: "ecco-t-neutral",
};

export function routesView(routes: RouteVM[]): TemplateResult {
  return html`<svg class="ecco-scene__routes" viewBox="0 0 1448 1086" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">
    ${routes.map(
      (r) => svg`<g style=${`--rc:var(${r.colour})`} data-route=${r.key} data-state=${r.state} ?data-dim=${r.dim}>${
        r.state === "moving"
          ? svg`<path class="ecco-route ecco-route--glow" d=${r.d}></path><path class="ecco-route ecco-route--base" d=${r.d}></path><path class="ecco-route ecco-route--pk" d=${r.d} style=${`animation-duration:${(r.cycleS ?? 2.6).toFixed(2)}s;animation-direction:${r.reversed ? "reverse" : "normal"}`}></path>`
          : r.state === "idle"
            ? svg`<path class="ecco-route ecco-route--base ecco-route--idle" d=${r.d}></path>`
            : svg`<path class="ecco-route ecco-route--base ecco-route--dead" d=${r.d}></path>`
      }</g>`,
    )}
  </svg>`;
}

export function pinView(spec: PinSpec, box: Rect): TemplateResult {
  return html`<div class=${`ecco-pin ecco-scene__over ${TONE_CLASS[spec.tone]}`} ?data-idle=${spec.idle} ?data-unknown=${spec.unknown} data-pin=${spec.key} role="group" aria-label=${spec.aria} style=${`left:${box.x.toFixed(1)}px;top:${box.y.toFixed(1)}px`}>
    <span class="ecco-pin__badge">${icon(spec.icon)}</span>
    <span class="ecco-pin__body">
      <span class="ecco-pin__label">${spec.label}${spec.kind ? html` <span class="ecco-kind">${spec.kind}</span>` : nothing}</span>
      <span class="ecco-pin__value">${spec.value.text}${spec.value.unit ? html`<span class="ecco-unit">${spec.value.unit}</span>` : nothing}</span>
      ${spec.sub ? html`<span class="ecco-pin__sub">${spec.sub}</span>` : nothing}
      ${spec.key === "grid" && spec.detail ? html`<span class="ecco-sr">${spec.detail}</span>` : nothing}
    </span>
    ${spec.ring
      ? html`<span class="ecco-ring ecco-ring--sm ecco-a-battery" role="img" aria-label=${ringAria(spec.ring.pct)} style=${`--ecco-p:${Math.round(spec.ring.pct)}`}
          ><svg viewBox="0 0 48 48" aria-hidden="true"><circle class="ecco-ring__track" cx="24" cy="24" r="21" pathLength="100"></circle><circle class="ecco-ring__fill" cx="24" cy="24" r="21" pathLength="100"></circle></svg
          ><span class="ecco-ring__label"><span class="ecco-ring__value">${ringLabel(spec.ring.pct)}</span></span></span
        >`
      : nothing}
  </div>`;
}

export function gaugeView(g: NonNullable<SceneView["gauge"]>): TemplateResult {
  const parts = gaugeSvg(g.model);
  return html`<div class=${`ecco-gauge ecco-a-gentle ecco-scene__over ecco-scene__gauge${g.grey ? " ecco-gauge--grey" : ""}`} ?data-grey=${g.grey} role="img" aria-label=${g.model.ariaLabel} style=${`left:${g.rect.x.toFixed(1)}px;top:${g.rect.y.toFixed(1)}px;--ecco-gauge-size:${g.rect.w}px`}>
    ${unsafeHTML(parts.svg)}
    <div class="ecco-gauge__label"><span class="ecco-gauge__value">${parts.valueText}${parts.valueText === "--" ? nothing : html`<span class="ecco-unit">${COPY.pins.unitPct}</span>`}</span><span class="ecco-gauge__cap">${g.model.caption}</span></div>
  </div>`;
}

export function sceneView(v: SceneView): TemplateResult {
  const plateStyle = `--pw:${v.plate.pw.toFixed(1)}px;--pl:${v.plate.pl.toFixed(1)}px;--pt:${v.plate.pt.toFixed(1)}px`;
  const entering = v.previousUrl !== null || v.fromVector;
  return html`<div class="ecco-scene ecco-a-battery" style=${`--sh:${Math.round(v.sh)}px;--ecco-crossfade:${v.crossfadeMs}ms`} data-scene=${v.mode} data-crop=${v.crop} data-focus=${v.focus ?? "none"} role="group" aria-label=${v.mode === "plate" ? COPY.scene.ariaPlate : COPY.scene.ariaVector}>
    <div class="ecco-scene__plate" style=${plateStyle}>
      ${v.mode === "plate" && v.previousUrl ? html`<img class="ecco-scene__img ecco-scene__img--prev" src=${v.previousUrl} alt="" aria-hidden="true" @error=${() => v.onPlateError(v.previousUrl!)} />` : nothing}
      ${v.mode === "plate" && v.plateUrl ? keyed(v.plateUrl, html`<img class="ecco-scene__img ecco-scene__img--cur" ?data-entering=${entering} src=${v.plateUrl} alt="" aria-hidden="true" @error=${() => v.onPlateError(v.plateUrl!)} />`) : nothing}
      ${(v.mode === "vector" || v.fromVector) && v.vectorSvg ? html`<div class="ecco-scene__vector">${unsafeHTML(v.vectorSvg)}</div>` : nothing}
      ${routesView(v.routes)}
    </div>
    ${v.aura ? html`<div class=${`ecco-scene__aura ecco-a-${v.aura.accent}`} ?data-idle=${v.aura.idle} style=${`left:${v.aura.x.toFixed(1)}px;top:${v.aura.y.toFixed(1)}px`} aria-hidden="true"></div>` : nothing}
    <div class="ecco-scene__veil ecco-scene__veil--top"></div>
    <div class="ecco-scene__veil ecco-scene__veil--bottom"></div>
    ${v.stopped ? html`<div class="ecco-scene__veil ecco-scene__veil--alert" aria-hidden="true"></div>` : nothing}
    <div class="ecco-title-chip ecco-scene__over" ?data-compact=${v.chip.compact} style=${`left:${v.chip.x}px;top:${v.chip.y}px`}>
      <span class="ecco-title-chip__brand"><b>${v.title.brand.first}</b>${v.title.brand.rest}</span>
      <h2 class="ecco-title-chip__h">${v.title.headline}</h2>
      ${v.title.subtitle ? html`<p class="ecco-title-chip__s">${v.title.subtitle}</p>` : nothing}
    </div>
    ${v.gauge ? gaugeView(v.gauge) : nothing}
    ${v.pins.map((p) => pinView(p.spec, p.box))}
  </div>`;
}
