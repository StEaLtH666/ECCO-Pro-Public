// ecco-exporting-card: the master Exporting card (Dump to Grid). A thin Lit element: all behaviour is in core.ts (tested in node); this file wires
// `hass`, the theme and look attributes, the render gate and the one-second tick to it.
//
//   - It re-renders only when the state object of an entity it reads changed (the shared RenderGate), so a push about something else never
//     rebuilds the DOM under a focused slider or a pressed button.
//   - It ticks once a second only while a live countdown is on screen.
//   - It sets data-ecco-theme, data-surface, data-ecco-motion, data-ecco-density and data-ecco-perf on itself from the shared design package.
import { LitElement, css, unsafeCSS } from "lit";
import type { TemplateResult } from "lit";
import { ECCO_COMPONENTS_CSS, ECCO_TOKENS_CSS } from "../../ecco-design/src/ecco-design.css.ts";
import { RenderGate } from "../../ecco-design/src/fingerprint.ts";
import { PerfSession, readPerfEnv } from "../../ecco-design/src/perf.ts";
import { PHONE_FOLD_CSS, foldMode, measureFoldWidth } from "../../ecco-design/src/phonefold.ts";
import { applyDensity, applyPerf, applyTheme } from "../../ecco-design/src/theme.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import { PANEL_CSS } from "../../ecco-session-kit/src/view/parts.ts";
import { CARD_TYPE, STUB_CONFIG } from "./config.ts";
import { ExportingCore } from "./core.ts";

interface HassLike {
  states: StatesLike;
  callService?: (domain: string, service: string, data?: Record<string, unknown>) => Promise<unknown>;
  themes?: { darkMode?: boolean } | null;
  config?: { time_zone?: string };
}

const TICK_MS = 1000;

export class EccoExportingCard extends LitElement {
  static styles = [
    unsafeCSS(ECCO_TOKENS_CSS),
    unsafeCSS(ECCO_COMPONENTS_CSS),
    PANEL_CSS,
    unsafeCSS(PHONE_FOLD_CSS), // HA7: the shared phone fold (inert unless the card is opted in and is a phone card)
    css`
      :host {
        display: block;
      }
      /* the shared small pill is tracked at 0.04em; the text-size floor wants 0.06em for 11 px capitals (reported to the design owner) */
      .ecco-pill--sm {
        letter-spacing: 0.06em;
      }
      .ecco-level-stop {
        background: var(--ecco-text);
        box-shadow: 0 0 8px var(--ecco-a-glow);
      }
      :host([data-surface="dock"]),
      :host([data-surface="scene"]) {
        container-type: inline-size;
      }
    `,
  ];

  private _hass: HassLike | undefined;
  private _core: ExportingCore;
  private readonly _gate = new RenderGate();
  private readonly _perf = new PerfSession();
  private _tick: ReturnType<typeof setInterval> | undefined;
  private _revision = 0;
  /** HA7: the card's own width (null until it is measured). */
  private _width: number | null = null;
  private _resize: ResizeObserver | undefined;

  constructor() {
    super();
    this._core = new ExportingCore({
      states: () => this._hass?.states ?? {},
      call: (domain, service, data) => void this._hass?.callService?.(domain, service, data),
      now: () => Date.now(),
      requestUpdate: () => this.requestUpdate(),
      timeZone: () => this._hass?.config?.time_zone,
    });
    this._core.widthPx = () => this._width;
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
    if (this._resize === undefined && typeof ResizeObserver !== "undefined") {
      this._resize = new ResizeObserver(() => this._measure());
      this._resize.observe(this);
    }
    this._measure();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._stopTick();
    this._core.dispose();
    this._resize?.disconnect();
    this._resize = undefined;
  }

  /** HA7: read the card's own width; a redraw only when the card crosses the 600 px line (a rotation), never on every pixel. */
  private _measure(): void {
    const next = measureFoldWidth(this as unknown as Parameters<typeof measureFoldWidth>[0]); // the card's own width, on a page that is itself under 600 px (a dock on a wide page is not a phone)
    const before = foldMode({ enabled: true, widthPx: this._width, forced: false, userOpen: null }) === "plain";
    const after = foldMode({ enabled: true, widthPx: next, forced: false, userOpen: null }) === "plain";
    this._width = next;
    if (before !== after) this.requestUpdate();
  }

  private _lookKey(): string {
    const c = this._core.config;
    return `${this.getAttribute("data-ecco-theme")}|${this.getAttribute("data-ecco-perf")}|${c?.surface ?? "flat"}`;
  }

  /** Theme, surface, motion, density and perf attributes (written only when they changed). */
  private _look(): void {
    const c = this._core.config;
    if (!c) return;
    applyTheme(this, this._hass, c, c.surface);
    applyDensity(this, c.wall, this.getBoundingClientRect?.().width);
    const win = typeof window !== "undefined" ? window : undefined;
    applyPerf(this, this._perf.resolve(c.perf, readPerfEnv(win)));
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
    return this._core.template();
  }
}

if (typeof customElements !== "undefined" && !customElements.get(CARD_TYPE)) customElements.define(CARD_TYPE, EccoExportingCard);

declare global {
  interface Window {
    customCards?: { type: string; name: string; description: string; preview?: boolean }[];
  }
}
if (typeof window !== "undefined") {
  window.customCards = window.customCards ?? [];
  window.customCards.push({ type: CARD_TYPE, name: "ECCO Exporting", description: "Dump to Grid: export stored battery energy to the grid, down to a stop level you choose.", preview: false });
}
