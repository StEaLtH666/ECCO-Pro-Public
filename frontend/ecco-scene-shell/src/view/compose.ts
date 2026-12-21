// The shell's DOM: one function from the model to the template, used by the element and by the view tests alike.

import { html, nothing, type TemplateResult } from "lit";
import type { ShellConfig } from "../config.ts";
import type { ShellModel } from "../model/shellModel.ts";
import type { PlateView } from "../model/plate.ts";
import { vectorSceneSvg } from "../scene/vector.ts";
import { adviceBar, navTiles, protectionsRow, todayDock } from "./sections.ts";
import { iconSprite } from "./icons.ts";
import type { SceneView } from "./scene.ts";

/** The stage's view model: the plate if one is showing, the drawn scene otherwise. */
export function sceneViewOf(m: ShellModel, c: ShellConfig, plate: PlateView, onPlateError: (url: string) => void): SceneView {
  const useVector = plate.vector;
  const fromVector = !useVector && plate.enteringFromVector === true;
  return {
    sh: m.sh,
    crop: c.crop,
    focus: m.focus,
    plate: { pw: m.transform.pw, pl: m.transform.pl, pt: m.transform.pt },
    mode: useVector ? "vector" : "plate",
    plateUrl: plate.url,
    previousUrl: plate.previousUrl,
    crossfadeMs: c.scene.crossfade_ms ?? 900,
    vectorSvg: useVector || fromVector ? vectorSceneSvg({ night: m.scene.night, moonPhase: m.scene.moonPhase, christmas: m.scene.season === "christmas" }) : null,
    fromVector,
    routes: m.routes,
    aura: m.aura,
    stopped: m.stopped.stopped,
    title: m.title,
    chip: m.chip,
    pins: m.placement.placed.map((p) => ({ spec: m.specs.find((s) => s.key === p.key)!, box: p.box })),
    gauge: m.gauge,
    onPlateError,
  };
}

export interface ComposeArgs {
  m: ShellModel;
  c: ShellConfig;
  perf: "low" | "full";
  style: string;
  scene: TemplateResult;
  /** One entry per configured dock: the slot's inner content (a placeholder, or nothing while a child is hosted into it). */
  slots: Array<TemplateResult | typeof nothing>;
  go: (href: string, ev: Event) => void;
}

export function composeShell(a: ComposeArgs): TemplateResult {
  const { m, c } = a;
  return html`<div
    class="ecco-shell ecco-scope"
    data-ecco-theme="dark"
    data-ecco-density=${m.wall ? "wall" : "normal"}
    data-ecco-perf=${a.perf}
    data-layout=${c.layout}
    data-mode=${c.mode}
    data-focus=${m.focus ?? "none"}
    data-cls=${m.cls}
    ?data-stopped=${m.stopped.stopped}
    style=${a.style}
  >
    ${iconSprite()}
    <div class=${`ecco-shell__grid ecco-shell__grid--${c.layout}`}>
      ${a.scene}
      <div class="ecco-lip">
        <div class=${`ecco-shell__docks${c.layout === "band" ? " ecco-shell__docks--two" : ""}`}>
          ${m.advice ? adviceBar(m.adviceForecast) : nothing} ${a.slots.map((ph, i) => html`<div class="ecco-shell__dockslot" data-dock=${i}>${ph}</div>`)} ${m.today ? todayDock(m.today) : nothing}
        </div>
      </div>
    </div>
    ${protectionsRow(m.protections)} ${m.nav.length ? navTiles(m.nav, a.go) : nothing}
    ${m.diagnostics.length ? html`<p class="ecco-shell__diag">${m.diagnostics.join(". ")}</p>` : nothing}
  </div>`;
}
