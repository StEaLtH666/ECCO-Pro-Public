// Small view parts (Lit templates). No state, no model: each takes finished view-model data and returns markup. Every string it prints
// comes from the model or from copy.ts; every class is a component of the shared stylesheets (ecco-design/src/components.css).
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import { icon } from "../../../ecco-design/src/icons.ts";
import type { IconName } from "../../../ecco-design/src/icons.ts";
import type { Figure } from "../../../ecco-design/src/honest.ts";
import { COPY, fill } from "../copy.ts";
import type { ConfidenceView } from "../model/confidence.ts";
import type { Pill } from "../model/strategy.ts";
import type { Tile } from "../model/energy.ts";
import type { LaneSeg, StepModel } from "../model/actions.ts";
import type { SunCurve } from "../model/sun.ts";

/** A decorative icon (the word beside it carries the meaning). */
export const ico = (name: IconName, cls = ""): TemplateResult => html`${unsafeHTML(icon(name, cls ? { cls } : {}))}`;

export function pillEl(p: Pill): TemplateResult {
  const dot = p.live ? html`<span class="ecco-pill__dot"></span>` : nothing;
  return html`<span class="ecco-pill ${toneClass(p.tone)} ${p.live ? "ecco-pill--live" : ""}">${dot}${p.text}</span>`;
}

export function toneClass(t: Pill["tone"]): string {
  switch (t) {
    case "gentle": return "ecco-a-gentle";
    case "free": return "ecco-a-free";
    case "dump": return "ecco-a-dump";
    case "ok": return "ecco-t-ok";
    case "warn": return "ecco-t-warn";
    case "alert": return "ecco-t-alert";
    case "neutral": return "ecco-t-neutral";
    default: return "ecco-a-accent";
  }
}

/** The five rising bars and the word. The word is the information; the bars are the glance. */
export function confidenceEl(c: ConfidenceView, accent: string): TemplateResult {
  const label = fill(COPY.aria.confidence, { word: c.word });
  return html`<span class="ecco-conf ${accent}" data-n="${String(c.n)}" role="meter" aria-label="${COPY.confidence.label}" aria-valuemin="0" aria-valuemax="5" aria-valuenow="${String(c.n)}" aria-valuetext="${label}"
    ><span class="ecco-conf__bars"><i></i><i></i><i></i><i></i><i></i></span><span class="ecco-conf__label">${c.word}</span></span
  >`;
}

/** A figure's number: the numeral and its unit, in the honest-value markup (an estimate carries the tilde and dotted underline from its data-state). */
export function valueEl(f: Figure): TemplateResult {
  return html`<span class="ecco-value" data-state="${f.state}"><span class="ecco-value__n">${f.n}</span>${f.unit ? html`<span class="ecco-unit">${f.unit}</span>` : nothing}</span>`;
}

/** One energy tile: label with its plain kind word, the figure (or "Not available" at figure size with its reason) and a sub-line. */
export function tileEl(t: Tile): TemplateResult {
  return html`<div class="ecco-tile ecco-tile--bar ecco-a-${t.accent} ${t.figure.hasValue ? "" : "ecco-tile--na"}">
    <div class="ecco-tile__body">
      <span class="ecco-tile__label">${t.label}${t.kindLabel ? html` <span class="ecco-kind">${t.kindLabel}</span>` : nothing}</span>
      <span class="ecco-tile__value">${valueEl(t.figure)}</span>
      <span class="ecco-tile__sub">${t.sub}</span>
    </div>
  </div>`;
}

const SEG_CLASS: Record<LaneSeg["kind"], string> = {
  real: "",
  planned: "ecco-timeline__seg--planned",
  past: "ecco-timeline__seg--planned ecco-seg--past",
  suggested: "ecco-timeline__seg--planned ecco-seg--suggested",
};

export const segEl = (s: LaneSeg, accent: string): TemplateResult =>
  html`<span class="ecco-timeline__seg ecco-a-${accent} ${SEG_CLASS[s.kind]}" style="--ecco-from:${s.fromPct.toFixed(2)};--ecco-to:${s.toPct.toFixed(2)}" aria-hidden="true"></span>`;

/** The sun-forecast curve: the shape of the day's hourly forecast on the same 24 hour axis as the lanes (decoration; the figure is in the tiles). */
export function sunEl(curve: SunCurve): TemplateResult {
  const W = 240;
  const H = 40;
  const pts = curve.points;
  const x = (m: number): number => (m / 1440) * W;
  const y = (k: number): number => H - 3 - (curve.peakKwh > 0 ? (k / curve.peakKwh) * (H - 8) : 0);
  const first = pts[0] as { minute: number; kwh: number };
  const last = pts[pts.length - 1] as { minute: number; kwh: number };
  const line = pts.map((p, i) => `${i === 0 ? "M" : "L"}${x(p.minute + 30).toFixed(1)},${y(p.kwh).toFixed(1)}`).join(" ");
  const area = `${line} L${x(last.minute + 30).toFixed(1)},${H - 3} L${x(first.minute + 30).toFixed(1)},${H - 3} Z`;
  return html`<div class="ecco-timeline__lane ecco-sunlane">
    <div class="ecco-timeline__label">${COPY.plan.sun}</div>
    <div class="ecco-timeline__track ecco-sunlane__track">
      <svg class="ecco-sun" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${COPY.aria.sun}">
        <path class="ecco-sun__area" d="${area}"></path>
        <path class="ecco-sun__line" d="${line}"></path>
      </svg>
    </div>
  </div>`;
}

const STEP_ACCENT: Record<string, string> = { gentle: "ecco-a-gentle", free: "ecco-a-free", dump: "ecco-a-dump", export: "ecco-a-dump", ov: "ecco-t-warn", win: "ecco-a-gentle" };

export function stepEl(s: StepModel): TemplateResult {
  const key = s.id.split("-")[0] ?? "";
  const accent = STEP_ACCENT[key] ?? "ecco-a-accent";
  return html`<li class="ecco-step ecco-step--${s.state} ${accent}">
    <span class="ecco-step__time">${s.time}</span>
    <span class="ecco-step__dot"></span>
    <div>
      <div class="ecco-step__title">${s.title}${s.tag ? html` <span class="ecco-tag ecco-tag--quiet">${s.tag}</span>` : nothing}</div>
      <div class="ecco-step__detail">${s.detail}</div>
    </div>
    ${s.estimate ? html`<span class="ecco-step__est"><span>${s.estimate.text}</span><span class="ecco-kind">${s.estimate.kind}</span></span>` : html`<span></span>`}
  </li>`;
}
