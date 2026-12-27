// ECCO Strategy card: today's and tomorrow's strategies side by side (UI_SPEC 3.6). Read-only: it presents what ECCO is doing and what
// ECCO Intelligence advises, and applies nothing (isAllowedCall is the constant false; there is no call path).
//
// This file is the thin Lit shell around two pure layers: model/strategy.ts (states in, view model out) and view/dock.ts (view model to
// markup). It owns only what needs a browser: the host attributes (theme, perf, motion), the render gate (re-render only when a read
// entity's state object changed, the clock moved or a forecast arrived), the read-only weather forecast subscription of the Weather and
// Solar card's reader, and one navigation (the "Open strategy" link of the small Home dock).
import { LitElement, html } from "lit";
import type { TemplateResult } from "lit";
import { RenderGate } from "../../ecco-design/src/fingerprint.ts";
import { PerfSession, readPerfEnv } from "../../ecco-design/src/perf.ts";
import { applyDensity, applyPerf, applyTheme } from "../../ecco-design/src/theme.ts";
import type { States } from "../../ecco-design/src/types.ts";
import { DEFAULT_ENTITIES } from "../../ecco-intelligence-card/ecco-intelligence-card.js";
import { touSlotIds } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import { HELPER_IDS } from "../../ecco-energy-actions-card/src/plan/helpers.ts";
import { readerFor } from "../../ecco-weather-solar-card/src/reader.ts";
import type { Reader } from "../../ecco-weather-solar-card/src/reader.ts";
import type { ForecastEntry } from "../../ecco-weather-solar-card/src/types.ts";
import { TAG, configuredIds, normaliseConfig } from "./config.ts";
import type { StrategyConfig } from "./config.ts";
import { safeStrategy } from "./model/strategy.ts";
import type { WeatherInputs } from "./model/energy.ts";
import { strategyStyles } from "./styles.ts";
import { renderCard } from "./view/dock.ts";

export const TICK_MS = 30000;

/** The part of the Home Assistant object this card reads. It stores none of it beyond hass.states, the clock settings and the reader. */
interface HassLike {
  states: States;
  config?: { time_zone?: string; unit_system?: Record<string, unknown> };
  themes?: { darkMode?: boolean } | null;
  connection?: unknown;
}

export class EccoStrategyCard extends LitElement {
  static styles = strategyStyles;

  private _cfg: StrategyConfig | null = null;
  private _hass: HassLike | null = null;
  private _gate = new RenderGate([]);
  private _perf = new PerfSession();
  private _timer: ReturnType<typeof setInterval> | null = null;
  private _now: () => number = () => Date.now();
  // the weather forecast subscription
  private _reader: Reader | null = null;
  private _weatherId: string | null = null;
  private _unsub: (() => void) | null = null;
  private _subGen = 0;
  private _daily: readonly ForecastEntry[] | null = null;
  private _rev = 0;

  static getStubConfig(): { type: string } {
    return { type: `custom:${TAG}` };
  }

  setConfig(config: unknown): void {
    const cfg = normaliseConfig(config);
    this._cfg = cfg;
    this._gate.setIds(this._ids(cfg));
    this._daily = null;
    this._unsubscribeWeather();
    this._reader = null;
    this._weatherId = null;
    if (this._hass) this._applyLook();
    this._syncWeather();
    this.requestUpdate();
  }

  getCardSize(): number {
    return this._cfg?.view === "tomorrow-dock" ? 4 : this._cfg?.view === "tonight" ? 7 : this._cfg?.view === "road" || this._cfg?.view === "solar" || this._cfg?.view === "morning" ? 6 : 9;
  }

  getGridOptions(): { columns: "full"; rows: "auto" } {
    return { columns: "full", rows: "auto" };
  }

  get hass(): HassLike | null {
    return this._hass;
  }

  set hass(hass: HassLike | null) {
    this._hass = hass;
    const cfg = this._cfg;
    if (!cfg || !hass) return;
    const theme = this._applyLook();
    this._syncWeather();
    if (!this._gate.update(hass.states, [theme, this._rev, this._perf.isLow])) return;
    this.requestUpdate();
  }

  connectedCallback(): void {
    super.connectedCallback();
    if (this._timer === null) this._timer = setInterval(() => this.requestUpdate(), TICK_MS);
    this._syncWeather();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    if (this._timer !== null) clearInterval(this._timer);
    this._timer = null;
    this._unsubscribeWeather();
    this._reader = null;
    this._weatherId = null;
  }

  protected render(): TemplateResult {
    const cfg = this._cfg;
    if (!cfg) return html``;
    const model = safeStrategy({
      states: this._hass?.states ?? {},
      cfg,
      nowMs: this._now(),
      tz: this._hass?.config?.time_zone,
      weather: this._weatherInputs(),
    });
    return renderCard(model, cfg, this._navigate);
  }

  // ---- look attributes -------------------------------------------------------------------------------------------------------------------

  private _applyLook(): string {
    const cfg = this._cfg as StrategyConfig;
    const theme = applyTheme(this, this._hass, { theme: cfg.theme, surface: cfg.surface, motion: cfg.motion }, cfg.surface);
    applyPerf(this, this._perf.resolve(cfg.perf, readPerfEnv(typeof window !== "undefined" ? window : null)));
    applyDensity(this, cfg.wall, null);
    this.setAttribute("data-ecco-mode", cfg.mode);
    return theme;
  }

  // ---- ids for the render gate ---------------------------------------------------------------------------------------------------------

  private _ids(cfg: StrategyConfig): string[] {
    const ids = [...configuredIds(cfg), ...Object.values(DEFAULT_ENTITIES as Record<string, string>), ...Object.values(HELPER_IDS)];
    if (cfg.entity_prefix) {
      for (let n = 1; n <= 6; n += 1) {
        const s = touSlotIds(cfg.entity_prefix, n);
        ids.push(s.time, s.power, s.soc, s.charge);
      }
    }
    return ids;
  }

  // ---- the weather forecast (read-only) ----------------------------------------------------------------------------------------------

  private _weatherInputs(): WeatherInputs | null {
    const hass = this._hass;
    const tz = hass?.config?.time_zone;
    if (!hass || !tz) return null;
    const us = hass.config?.unit_system ?? {};
    const t = typeof us.temperature === "string" ? us.temperature : null;
    const p = typeof us.accumulated_precipitation === "string" ? us.accumulated_precipitation : us.length === "km" ? "mm" : us.length === "mi" ? "in" : null;
    return { daily: this._daily, tz, tempUnit: t, precipUnit: p };
  }

  private _syncWeather(): void {
    const cfg = this._cfg;
    const hass = this._hass;
    if (!cfg || !hass) return;
    const id = cfg.entities.weather ?? null;
    const wants = id !== null && (cfg.view === "both" || cfg.view === "tomorrow" || cfg.view === "tomorrow-dock"); // the other views use no weather
    const reader = wants ? readerFor(hass.connection) : null;
    if (reader === this._reader && id === this._weatherId) return;
    this._unsubscribeWeather();
    this._reader = reader;
    this._weatherId = id;
    if (!reader || !id) return;
    const gen = ++this._subGen;
    reader
      .subscribeForecast(id, "daily", (entries) => {
        if (gen !== this._subGen) return;
        this._daily = entries;
        this._rev += 1;
        this.requestUpdate();
      })
      .then((unsub) => {
        if (gen !== this._subGen) unsub();
        else this._unsub = unsub;
      })
      .catch(() => undefined);
  }

  private _unsubscribeWeather(): void {
    this._subGen += 1;
    const u = this._unsub;
    this._unsub = null;
    if (u) u();
  }

  // ---- navigation (the one thing a tap does) ---------------------------------------------------------------------------------------------

  private _navigate = (e: Event): void => {
    const link = this._cfg?.link;
    if (!link || typeof window === "undefined" || typeof history === "undefined") return;
    e.preventDefault();
    history.pushState(null, "", link);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  };
}

// The only import-time side effects: register the element and the card picker entry (guarded, so loading the module twice is harmless).
if (typeof customElements !== "undefined" && !customElements.get(TAG)) customElements.define(TAG, EccoStrategyCard);
if (typeof window !== "undefined") {
  const w = window as unknown as { customCards?: Array<{ type: string }> };
  w.customCards = w.customCards ?? [];
  if (!w.customCards.some((c) => c && c.type === TAG)) {
    w.customCards.push({
      type: TAG,
      name: "ECCO Strategy Card",
      description: "Today's and tomorrow's strategies: confidence, reasons, planned actions, estimated energy and cost bounds. Shows ECCO Intelligence advice and applies nothing.",
      preview: false,
    } as { type: string });
  }
}
