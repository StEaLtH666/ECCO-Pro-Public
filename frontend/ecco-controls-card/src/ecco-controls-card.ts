// ecco-controls-card: the Overrides and Your reserve panels of the Overview. A thin Lit element: all behaviour is in core.ts (tested in node); this
// file wires `hass`, the theme and look attributes, the render gate and the slow tick (an override's time left changes by the minute) to it.
import { LitElement, css, html, unsafeCSS } from "lit";
import type { TemplateResult } from "lit";
import { ECCO_COMPONENTS_CSS, ECCO_TOKENS_CSS } from "../../ecco-design/src/ecco-design.css.ts";
import { RenderGate } from "../../ecco-design/src/fingerprint.ts";
import { PerfSession, readPerfEnv } from "../../ecco-design/src/perf.ts";
import { applyDensity, applyPerf, applyTheme } from "../../ecco-design/src/theme.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import { PANEL_CSS } from "../../ecco-session-kit/src/view/parts.ts";
import { CARD_TYPE, STUB_CONFIG } from "./config.ts";
import { ControlsCore } from "./core.ts";


interface HassLike {
  states: StatesLike;
  callService?: (domain: string, service: string, data?: Record<string, unknown>) => Promise<unknown>;
  themes?: { darkMode?: boolean } | null;
  config?: { time_zone?: string };
}

const TICK_MS = 30_000;

export class EccoControlsCard extends LitElement {
  static styles = [
    unsafeCSS(ECCO_TOKENS_CSS),
    unsafeCSS(ECCO_COMPONENTS_CSS),
    PANEL_CSS,
    css`
      :host {
        display: block;
      }
      :host([data-surface="dock"]),
      :host([data-surface="scene"]) {
        container-type: inline-size;
      }
      .ecco-panel-head {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        justify-content: space-between;
        gap: var(--ecco-s-1) var(--ecco-s-3);
      }
      .ecco-panel-head .ecco-field__v {
        text-align: right;
      }
      .ecco-chip--btn[data-default] {
        border-color: var(--ecco-a-line);
      }
    `,
  ];

  private _hass: HassLike | undefined;
  private _core: ControlsCore;
  private readonly _gate = new RenderGate();
  private readonly _perf = new PerfSession();
  private _tick: ReturnType<typeof setInterval> | undefined;
  private _revision = 0;

  constructor() {
    super();
    this._core = new ControlsCore({
      states: () => this._hass?.states ?? {},
      call: (domain, service, data) => void this._hass?.callService?.(domain, service, data),
      now: () => Date.now(),
      requestUpdate: () => this.requestUpdate(),
      timeZone: () => this._hass?.config?.time_zone,
    });
  }

  static getStubConfig(): Record<string, unknown> {
    return JSON.parse(JSON.stringify(STUB_CONFIG)) as Record<string, unknown>;
  }

  setConfig(config: unknown): void {
    this._core.setConfig(config);
    this._gate.setIds(this._core.ids());
    this._revision += 1;
    this._look();
    this.requestUpdate();
  }

  set hass(value: HassLike) {
    this._hass = value;
    if (!this._core.config) return;
    this._look();
    if (this._gate.update(value.states, [this._lookKey(), this._revision])) this.requestUpdate();
  }

  get hass(): HassLike | undefined {
    return this._hass;
  }

  getCardSize(): number {
    return 3;
  }

  getGridOptions(): { columns: "full"; rows: "auto" } {
    return { columns: "full", rows: "auto" };
  }

  connectedCallback(): void {
    super.connectedCallback();
    this._look();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._stopTick();
  }

  private _lookKey(): string {
    const c = this._core.config;
    return `${this.getAttribute("data-ecco-theme")}|${this.getAttribute("data-ecco-perf")}|${c?.surface ?? "flat"}`;
  }

  private _look(): void {
    const c = this._core.config;
    if (!c) return;
    applyTheme(this, this._hass, c, c.surface);
    applyDensity(this, c.wall, this.getBoundingClientRect?.().width);
    applyPerf(this, this._perf.resolve(c.perf, readPerfEnv(typeof window !== "undefined" ? window : undefined)));
  }

  protected updated(): void {
    const need = this._core.needsTick();
    if (need && this._tick === undefined) this._tick = setInterval(() => this.requestUpdate(), TICK_MS);
    else if (!need) this._stopTick();
  }

  private _stopTick(): void {
    if (this._tick !== undefined) clearInterval(this._tick);
    this._tick = undefined;
  }

  protected render(): TemplateResult {
    return this._core.template() ?? html``;
  }
}

if (typeof customElements !== "undefined" && !customElements.get(CARD_TYPE)) customElements.define(CARD_TYPE, EccoControlsCard);

declare global {
  interface Window {
    customCards?: { type: string; name: string; description: string; preview?: boolean }[];
  }
}
if (typeof window !== "undefined") {
  window.customCards = window.customCards ?? [];
  window.customCards.push({ type: CARD_TYPE, name: "ECCO Controls", description: "Overrides (Hold battery, Skip tonight, Prepare for power cut) and your reserve, each through its one guarded script.", preview: false });
}
