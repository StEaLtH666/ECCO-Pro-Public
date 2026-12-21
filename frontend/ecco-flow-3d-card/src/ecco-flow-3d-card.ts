import { LitElement, html, css, nothing, type TemplateResult, type PropertyValues } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { DEFAULT_LAYOUT, DEFAULT_STALE_AFTER_S, layoutOf, linkStyleOf, normaliseSolarSources, validateConfig, type EccoFlow3dCardConfig } from "./config.ts";
import {
  aggregateSolarW,
  batteryState,
  buildFlowEdges,
  gridState,
  normaliseBatteryPower,
  normaliseGridPower,
  resolveHomeW,
  siteIsIdle,
  splitSolarFlows,
  type FlowEdge,
  type FlowId,
} from "./core/power.ts";
import { BORDER_ACTIVE_MIN, BORDER_IDLE_OPACITY, LINK_ACTIVE_MIN, LINK_IDLE_OPACITY, linkPulse, motionFor } from "./core/motion.ts";
import {
  formatAge,
  formatEnergy,
  formatFrequency,
  formatPercent,
  formatPower,
  formatPowerCompact,
  formatTemperature,
  formatVoltage,
  solarShareFraction,
  toNumber,
} from "./core/format.ts";
import {
  attrsOf,
  classifyOnOff,
  minutesOfDay,
  numberOf,
  reserveRuntimeLine,
  reserveRuntimeTile,
  reserveRuntimeTooltip,
  resolveDaylight,
  healthSensorView,
  resolveFreshness,
  resolveHealth,
  resolveReserveRuntime,
  resolveSession,
  resolveTimeToReserveMinutes,
  resolveTimeToTarget,
  resolveTouSlot,
  stateOf,
  type Freshness,
  type HassEntity,
  type SessionView,
  type States,
  type Tone,
  type TouView,
} from "./core/status.ts";
import { forecastLine, healthLine, reserveRowShown, scheduleRow, sectionOpen, sessionRowShown, systemAttention, todaySummary, type SystemAttention } from "./core/layout.ts";
import { renderScene, type PillData, type SceneModel } from "./scene/scene.ts";
import { v4Layout, v4ScaleForWidth, type ArtworkLayout, type RoutingOverride } from "./scene/iso.ts";
import { healthRowLabel } from "./core/labels.ts";
import { SCENE_KEYS, sceneUrl, selectScene, type SceneKey } from "./core/scenes.ts";
import { ICONS, type IconName } from "./scene/icons.ts";

interface HomeAssistantLike {
  states: States;
}

interface Tile {
  key: string;
  icon: IconName;
  label: string;
  value: string;
  sub: string;
  tone: Tone;
  entity?: string;
  wide?: boolean;
  title?: string;
}

const REFRESH_MS = 15000;

@customElement("ecco-flow-3d-card")
export class EccoFlow3dCard extends LitElement {
  @property({ attribute: false }) public hass?: HomeAssistantLike;
  @state() private _config?: EccoFlow3dCardConfig;
  @state() private _detailsOpen = false;
  /** Stacked layout: the owner's own open state of the two folded sections (component state only; nothing is stored). */
  @state() private _todayOpen = false;
  @state() private _systemOpen = false;
  @state() private _nowMs = Date.now();
  /** Scene plates currently drawn: the active one and, during a crossfade, the previous one underneath. */
  @state() private _layers: Array<{ url: string; key: string; entering: boolean }> = [];
  /** Plate URLs that failed to load; the vector scene takes over while the active plate is one of them. */
  private _failedPlates = new Set<string>();
  private _fadeTimer = 0;
  /** Card width in px (ResizeObserver): picks the overlay scale of the artwork layout. */
  @state() private _widthPx = 0;
  private _resize?: ResizeObserver;

  private _raf = 0;
  /** This render's breathing card links and borders (links "pulse"), collected in updated(). */
  private _breathers: SVGElement[] = [];
  private _timer = 0;
  private _lengthCache = new WeakMap<SVGPathElement, { d: string; length: number }>();
  private _reducedMotionQuery?: MediaQueryList;
  private _onMotionPref = (): void => {
    this.requestUpdate();
  };

  public static getStubConfig(): EccoFlow3dCardConfig {
    return {
      type: "custom:ecco-flow-3d-card",
      title: "Energy Flow",
      subtitle: "Live power overview",
      nodes: {
        solar: [{ label: "Array 1", power: "sensor.pv1_power" }],
        inverter: { power: "sensor.inverter_power" },
        home: { power: "sensor.house_power" },
        battery: { power: "sensor.battery_power", soc: "sensor.battery_soc", power_sign: "charge_positive" },
        grid: { power: "sensor.grid_power", power_sign: "import_positive" },
      },
    };
  }

  public setConfig(config: EccoFlow3dCardConfig): void {
    validateConfig(config);
    this._config = config;
    this._failedPlates = new Set();
  }

  /**
   * Which scene plate to show now: the pinned scene, else the pack's rules
   * over the date, the sun and the weather condition. Ambience only.
   */
  private _resolveScene(states: States, now: Date): { key: SceneKey; url: string } | null {
    const sc = this._config?.scene;
    if (!sc?.pack) return null;
    const ecco = this._config?.ecco ?? {};
    const sun = ecco.sun ? states[ecco.sun] : undefined;
    const elevation = typeof sun?.attributes?.elevation === "number" ? (sun.attributes.elevation as number) : null;
    const rising = typeof sun?.attributes?.rising === "boolean" ? (sun.attributes.rising as boolean) : null;
    const forced = sc.force && (SCENE_KEYS as string[]).includes(sc.force) ? (sc.force as SceneKey) : null;
    const key =
      forced ??
      selectScene({
        month: now.getMonth() + 1,
        day: now.getDate(),
        sunUp: sun ? (sun.state === "above_horizon" ? true : sun.state === "below_horizon" ? false : null) : null,
        elevation,
        rising,
        weather: ecco.weather ? stateOf(states, ecco.weather) : undefined,
        hour: now.getHours(),
      });
    return { key, url: sceneUrl(sc.pack, key, sc.scenes as Partial<Record<SceneKey, string>> | undefined) };
  }

  protected willUpdate(): void {
    const target = this._resolveScene(this.hass?.states ?? {}, new Date(this._nowMs));
    if (!target) {
      if (this._layers.length) this._layers = [];
      return;
    }
    const top = this._layers[this._layers.length - 1];
    if (top && top.url === target.url) return;
    // First plate: no fade. Later plates: enter on top and fade in; the old one stays beneath until the fade ends.
    this._layers = this._layers.length === 0 ? [{ url: target.url, key: target.key, entering: false }] : [...this._layers.slice(-1), { url: target.url, key: target.key, entering: true }];
  }

  private _plateLoaded(url: string): void {
    const top = this._layers[this._layers.length - 1];
    if (!top || top.url !== url || this._layers.length < 2) return;
    window.clearTimeout(this._fadeTimer);
    this._fadeTimer = window.setTimeout(
      () => {
        this._layers = this._layers.filter((l) => l.url === url).map((l) => ({ ...l, entering: false }));
      },
      (this._config?.scene?.crossfade_ms ?? 900) + 50
    );
  }

  private _plateFailed(url: string): void {
    this._failedPlates.add(url);
    this.requestUpdate();
  }

  public getCardSize(): number {
    return 8;
  }

  public connectedCallback(): void {
    super.connectedCallback();
    if (window.matchMedia) {
      this._reducedMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
      this._reducedMotionQuery.addEventListener?.("change", this._onMotionPref);
    }
    this._timer = window.setInterval(() => {
      this._nowMs = Date.now();
    }, REFRESH_MS);
    if (typeof ResizeObserver !== "undefined") {
      this._resize = new ResizeObserver((entries) => {
        const w = Math.round(entries[0]?.contentRect.width ?? 0);
        if (w && Math.abs(w - this._widthPx) > 8) this._widthPx = w;
      });
      this._resize.observe(this);
    }
    // Re-attached (e.g. a dashboard view switched away and back): the animation loop was cancelled on detach.
    if (this.hasUpdated && !this._raf) this._animate();
  }

  public disconnectedCallback(): void {
    super.disconnectedCallback();
    this._reducedMotionQuery?.removeEventListener?.("change", this._onMotionPref);
    window.clearInterval(this._timer);
    window.clearTimeout(this._fadeTimer);
    this._resize?.disconnect();
    cancelAnimationFrame(this._raf);
    this._raf = 0;
  }

  protected firstUpdated(): void {
    if (!this._raf) this._animate();
  }

  protected updated(_changed: PropertyValues): void {
    this._placeChevrons();
    // The breathing links and card borders of this render, given the current pulse before the first paint.
    const root = this.shadowRoot;
    this._breathers = root ? [...root.querySelectorAll<SVGElement>("svg.scene.links-pulse:not(.still) .pulse-link.active, svg.scene.links-pulse:not(.still):not(.stale) .pill.breathing .pill-border")] : [];
    this._applyLinkPulse(performance.now() / 1000);
  }

  // -------------------------------------------------------------------------
  // Model

  private get _reducedMotion(): boolean {
    return !!this._reducedMotionQuery?.matches;
  }

  private _moreInfo(entityId: string | undefined): void {
    if (!entityId) return;
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  protected render(): TemplateResult {
    const config = this._config;
    if (!config) return html``;
    const states: States = this.hass?.states ?? {};
    const nodes = config.nodes ?? {};
    const ecco = config.ecco ?? {};
    const now = new Date(this._nowMs);

    // --- powers (established model) ---
    const arrays = normaliseSolarSources(nodes.solar);
    const arrayW = arrays.map((a) => numberOf(states, a.power));
    const solarW = aggregateSolarW(numberOf(states, nodes.solar_total), arrayW);
    const inverterW = numberOf(states, nodes.inverter?.power);
    const batteryRaw = numberOf(states, nodes.battery?.power);
    const batteryW = batteryRaw === null ? null : normaliseBatteryPower(batteryRaw, nodes.battery?.power_sign);
    const gridRaw = numberOf(states, nodes.grid?.power);
    const gridW = gridRaw === null ? null : normaliseGridPower(gridRaw, nodes.grid?.power_sign);
    const homeW = resolveHomeW(numberOf(states, nodes.home?.power), inverterW, gridW);
    const soc = numberOf(states, nodes.battery?.soc);
    const edges = buildFlowEdges({ solarW, batteryW, gridW, homeW });
    const byId = Object.fromEntries(edges.map((e) => [e.id, e])) as Record<FlowId, FlowEdge>;
    // Artwork plates split the solar system: card -> main array carries the total; main array -> inverter carries
    // array 1 and garage array -> inverter carries array 2 when both are individually known (the Solar pill always
    // shows the authoritative total, so nothing is counted twice). With one array, or no per-array readings, the
    // main route carries the total and the garage route is not drawn.
    const split = splitSolarFlows(solarW, arrayW[0] ?? null, arrayW[1] ?? null, arrays.length);

    // --- freshness ---
    const telemetry = classifyOnOff(stateOf(states, ecco.telemetry_online));
    const fresh = resolveFreshness(
      [...arrays.map((a) => a.power), nodes.solar_total, nodes.inverter?.power, nodes.battery?.power, nodes.grid?.power, nodes.home?.power],
      states,
      telemetry,
      this._nowMs,
      config.features?.stale_after_s ?? DEFAULT_STALE_AFTER_S
    );
    const stale = fresh.stale;
    const animate = (config.features?.animate_flow ?? true) && !this._reducedMotion;

    // --- FE-1 runtime (shown in the battery pill and the Runtime tile) ---
    const ttrId = nodes.battery?.time_to_reserve;
    const rt = resolveReserveRuntime(ttrId, resolveTimeToReserveMinutes(ttrId, numberOf(states, ttrId), attrsOf(states, ttrId)?.unit_of_measurement), attrsOf(states, ttrId));
    const runtimeWord = rt && (rt.status === "discharging" || rt.status === "at_reserve") ? reserveRuntimeLine(rt) : "";

    // --- scene pills ---
    const bState = batteryState(batteryW);
    const gState = gridState(gridW);
    const gridConnected = classifyOnOff(stateOf(states, nodes.grid?.connected));
    const pills: Record<FlowId, PillData> = {
      solar: {
        label: "Solar Generation",
        value: formatPowerCompact(solarW),
        // Per-array figures, shown beside the authoritative total (never added to it).
        sub: arrays.length > 1 ? arrays.map((_, i) => formatPowerCompact(arrayW[i] ?? null)).join(" + ") : "",
        tone: solarW === null ? "muted" : "ok",
        icon: "sun",
        clickable: !!(nodes.solar_total ?? arrays[0]?.power),
      },
      grid: {
        label: "Grid",
        value: formatPowerCompact(gridW === null ? null : Math.abs(gridW)),
        sub: gridConnected === "off" ? "Disconnected" : gState === "importing" ? "Importing" : gState === "exporting" ? "Exporting" : gState === "idle" ? "Idle" : "Unknown",
        tone: gridConnected === "off" ? "alert" : gState === "unknown" ? "muted" : "ok",
        icon: "pylon",
        clickable: !!nodes.grid?.power,
      },
      home: {
        label: "Home Load",
        value: formatPowerCompact(homeW),
        sub: "",
        tone: homeW === null ? "muted" : "ok",
        icon: "home",
        clickable: !!nodes.home?.power,
      },
      battery: {
        label: "Battery Storage",
        value: formatPowerCompact(batteryW === null ? null : Math.abs(batteryW)),
        sub: bState === "charging" ? "Charging" : bState === "discharging" ? "Discharging" : bState === "idle" ? "Idle" : "Unknown",
        extra: runtimeWord,
        tone: bState === "unknown" ? "muted" : "ok",
        icon: "battery",
        clickable: !!(nodes.battery?.power ?? nodes.battery?.soc),
        soc,
      },
    };

    const daylight = resolveDaylight(ecco.sun ? states[ecco.sun] : undefined, now);
    const activePlate = this._layers[this._layers.length - 1];
    const artworkOn = !!activePlate && !this._failedPlates.has(activePlate.url);
    const scene: SceneModel = {
      daylight,
      artwork: artworkOn
        ? {
            layers: this._layers,
            layout: this._layout(v4ScaleForWidth(this._widthPx || this.getBoundingClientRect().width || 1200), config.scene?.routing),
            onError: (url) => this._plateFailed(url),
            onLoad: (url) => this._plateLoaded(url),
            debug: !!config.scene?.debug_anchors,
            links: linkStyleOf(config.scene?.links) ?? "pulse",
          }
        : undefined,
      solarSplit: artworkOn
        ? {
            card: { edge: split.card, motion: motionFor(split.card, stale) },
            main: { edge: split.main, motion: motionFor(split.main, stale) },
            garage: split.garage ? { edge: split.garage, motion: motionFor(split.garage, stale) } : null,
          }
        : undefined,
      flows: {
        solar: { edge: byId.solar, motion: motionFor(byId.solar, stale) },
        battery: { edge: byId.battery, motion: motionFor(byId.battery, stale) },
        grid: { edge: byId.grid, motion: motionFor(byId.grid, stale) },
        home: { edge: byId.home, motion: motionFor(byId.home, stale) },
      },
      stale,
      animate,
      pills,
      inverterLed: stale ? "warn" : edges.some((e) => !e.unknown) ? "ok" : "off",
      onPill: (id) => {
        const target =
          id === "solar" ? (nodes.solar_total ?? arrays[0]?.power) : id === "grid" ? nodes.grid?.power : id === "home" ? nodes.home?.power : (nodes.battery?.power ?? nodes.battery?.soc);
        this._moreInfo(target);
      },
    };

    const idle = siteIsIdle(edges) && !stale;
    const chip = this._chip(telemetry, fresh.ageS, stale, fresh.reason);

    if ((layoutOf(config.features?.layout) ?? DEFAULT_LAYOUT) === "stacked") return this._renderStacked(scene, idle, chip, fresh, states, now);

    return html`
      <ha-card style=${`--ef-crossfade:${config.scene?.crossfade_ms ?? 900}ms`}>
        <div class="card">
          <header class="head">
            <div class="titles">
              ${(config.brand ?? "ECCO") !== "" ? html`<div class="wordmark"><span class="wm-accent">${(config.brand ?? "ECCO").slice(0, 1)}</span>${(config.brand ?? "ECCO").slice(1)}</div>` : nothing}
              <div class="brand">${config.title ?? "Energy Flow"}</div>
              ${config.subtitle ? html`<div class="subtitle">${config.subtitle}</div>` : nothing}
            </div>
            <button class=${`chip tone-${chip.tone}`} type="button" @click=${() => this._moreInfo(ecco.telemetry_online)} title=${chip.title}>
              <span class="dot"></span>${chip.text}
            </button>
          </header>
          ${this._staleStrip(fresh)}
          <div class="body">
            <div class="scene-wrap">
              ${renderScene(scene)}
              ${idle ? html`<div class="banner idle-banner">Site idle: no power is flowing above ${5} W.</div>` : nothing}
            </div>
            <div class="side">
              ${config.features?.show_status_panel === false ? nothing : this._renderStatus(states, now, stale, fresh.ageS)}
              ${this._renderStrips(states)}
            </div>
            ${config.features?.show_details_panel === false ? nothing : html`<div class="more">${this._renderDetails(states, arrays, arrayW, solarW, inverterW, batteryW, gridW, homeW)}</div>`}
          </div>
        </div>
      </ha-card>
    `;
  }

  private _staleStrip(fresh: Freshness): TemplateResult | typeof nothing {
    if (!fresh.stale) return nothing;
    return html`<div class="strip stale-strip">${fresh.reason === "telemetry_offline" ? "Telemetry offline: the values shown are the last received, not live." : `Values are stale: the newest power reading is ${formatAge(fresh.ageS)}.`}</div>`;
  }

  private _chip(telemetry: ReturnType<typeof classifyOnOff>, ageS: number | null, stale: boolean, reason: string | null): { text: string; tone: Tone; title: string } {
    if (telemetry === "off") return { text: "Telemetry offline", tone: "alert", title: "The dongle's telemetry polling is offline" };
    if (stale && reason === "age") return { text: `Stale · ${formatAge(ageS)}`, tone: "warn", title: "No power reading has updated recently" };
    if (telemetry === "on") return { text: "System online", tone: "ok", title: ageS === null ? "Telemetry online" : `Telemetry online · updated ${formatAge(ageS)}` };
    return { text: ageS === null ? "Status unknown" : `Updated ${formatAge(ageS)}`, tone: "muted", title: "No telemetry-online entity configured" };
  }

  // -------------------------------------------------------------------------
  // Shared models (the side layout's tiles and the stacked layout's rows read the same ones)

  /** The inverter schedule slot containing `now`, from the six existing slot sensors, with that slot's own settings. */
  private _touModel(states: States, now: Date) {
    const tou = this._config?.ecco?.tou;
    const touView: TouView = resolveTouSlot(
      (tou?.slot_start_minutes ?? []).map((id) => numberOf(states, id)),
      minutesOfDay(now),
      tou?.valid ? classifyOnOff(stateOf(states, tou.valid)) : "unknown"
    );
    const slotIdx = touView.slot === null ? null : touView.slot - 1;
    const targetSocId = slotIdx === null ? undefined : tou?.slot_target_soc?.[slotIdx];
    const chargeSrcId = slotIdx === null ? undefined : tou?.slot_charge_source?.[slotIdx];
    const slotPowerId = slotIdx === null ? undefined : tou?.slot_power?.[slotIdx];
    return {
      touView,
      slotIdx,
      targetSocId,
      chargeSrcId,
      targetSoc: numberOf(states, targetSocId),
      chargeSrc: stateOf(states, chargeSrcId),
      slotPower: numberOf(states, slotPowerId),
    };
  }

  /** The Free Power and Dump to Grid session views, resolved from the existing entities. */
  private _sessionModel(states: States): { fp: SessionView; dump: SessionView; fpConfigured: boolean; dumpConfigured: boolean } {
    const ecco = this._config?.ecco ?? {};
    const fp = ecco.free_power;
    const dump = ecco.dump_to_grid;
    const fpConfigured = !!(fp?.active || fp?.status || fp?.schedule_status);
    const dumpConfigured = !!(dump?.active || dump?.status || dump?.schedule_status);
    return {
      fpConfigured,
      dumpConfigured,
      fp: resolveSession(
        {
          active: classifyOnOff(stateOf(states, fp?.active)),
          endsAtText: stateOf(states, fp?.ends_at),
          scheduleStatus: stateOf(states, fp?.schedule_status),
          statusText: stateOf(states, fp?.status),
          scheduleAttrs: attrsOf(states, fp?.schedule_status),
          anyConfigured: fpConfigured,
        },
        this._nowMs,
        "free_power"
      ),
      dump: resolveSession(
        {
          active: classifyOnOff(stateOf(states, dump?.active)),
          endsAtText: stateOf(states, dump?.ends_at),
          scheduleStatus: stateOf(states, dump?.schedule_status),
          statusText: stateOf(states, dump?.status),
          scheduleAttrs: attrsOf(states, dump?.schedule_status),
          exportPowerW: numberOf(states, dump?.export_power),
          stopSoc: numberOf(states, dump?.stop_soc),
          anyConfigured: dumpConfigured,
        },
        this._nowMs,
        "dump"
      ),
    };
  }

  /** The solar forecast for today (value and sub-line), with the entity a tap opens. */
  private _forecastModel(states: States) {
    const config = this._config!;
    const ecco = config.ecco ?? {};
    const fmt = (v: number | null) => formatEnergy(v, config.format);
    const line = forecastLine(numberOf(states, ecco.forecast?.today), numberOf(states, ecco.forecast?.remaining), numberOf(states, config.today?.solar), !!ecco.forecast?.today, fmt);
    return { ...line, entity: ecco.forecast?.remaining ?? ecco.forecast?.today };
  }

  // -------------------------------------------------------------------------
  // Status grid

  private _renderStatus(states: States, now: Date, stale: boolean, ageS: number | null): TemplateResult {
    const config = this._config!;
    const ecco = config.ecco ?? {};
    const nodes = config.nodes ?? {};
    const tiles: Tile[] = [];

    // TOU
    const tou = ecco.tou;
    const { touView, slotIdx, targetSocId, chargeSrcId, targetSoc, chargeSrc, slotPower } = this._touModel(states, now);
    tiles.push({
      key: "tou",
      icon: "clock",
      label: "TOU Slot",
      value: touView.value,
      sub: touView.sub,
      tone: touView.tone,
      entity: slotIdx === null ? tou?.slot_start_minutes?.[0] : tou?.slot_start_minutes?.[slotIdx],
      title: "The slot containing the current local time, from the six slot start sensors",
    });
    tiles.push({
      key: "charge",
      icon: "plug",
      label: "Charge Source",
      value: chargeSrcId ? (chargeSrc && chargeSrc !== "unknown" && chargeSrc !== "unavailable" ? chargeSrc : "--") : "--",
      sub: slotIdx === null ? "Needs the current slot" : slotPower !== null ? `Slot limit ${formatPower(slotPower, config.format)}` : "Current slot setting",
      tone: chargeSrc && chargeSrc.toLowerCase() === "grid" ? "accent" : "muted",
      entity: chargeSrcId,
    });
    tiles.push({
      key: "target",
      icon: "target",
      label: "Target SOC",
      value: formatPercent(targetSoc),
      sub: slotIdx === null ? "Needs the current slot" : `Slot ${touView.slot} setting`,
      tone: targetSoc === null ? "muted" : "accent",
      entity: targetSocId,
    });

    // Battery runtime (FE-1)
    const ttrId = nodes.battery?.time_to_reserve;
    const ttrMinutes = resolveTimeToReserveMinutes(ttrId, numberOf(states, ttrId), attrsOf(states, ttrId)?.unit_of_measurement);
    const rt = resolveReserveRuntime(ttrId, ttrMinutes, attrsOf(states, ttrId));
    const rtTile = reserveRuntimeTile(rt);
    tiles.push({ key: "runtime", icon: "battery", label: "Runtime", value: rtTile.value, sub: rtTile.sub, tone: rtTile.tone, entity: ttrId, title: rt ? reserveRuntimeTooltip(rt) : "No time-to-reserve entity configured" });

    // Sessions
    const fp = ecco.free_power;
    const dump = ecco.dump_to_grid;
    const { fp: fpView, dump: dumpView } = this._sessionModel(states);
    tiles.push({ key: "fp", icon: "leaf", label: "Free Power", value: fpView.value, sub: fpView.sub, tone: fpView.tone, entity: fp?.status ?? fp?.active ?? fp?.schedule_status, title: stateOf(states, fp?.status) });
    tiles.push({ key: "dump", icon: "swap", label: "Dump to Grid", value: dumpView.value, sub: dumpView.sub, tone: dumpView.tone, entity: dump?.status ?? dump?.active ?? dump?.schedule_status, title: stateOf(states, dump?.status) });

    // Health
    const health = resolveHealth(ecco.health?.sensors ?? [], ecco.health?.attention ?? [], states);
    tiles.push({
      key: "health",
      icon: health.grade === "FAILED" ? "alert" : "heart",
      label: "Health",
      value: health.value,
      sub: health.sub,
      tone: health.tone,
      entity: ecco.health?.sensors?.[0],
      wide: true,
      title: [...health.failed.map((n) => `FAILED: ${n}`), ...health.degraded.map((n) => `DEGRADED: ${n}`), ...health.warning.map((n) => `WARNING: ${n}`), ...health.attention.map((n) => `attention: ${n}`), ...health.unknown.map((n) => `unknown: ${n}`)].join("\n") || "All configured subsystems healthy",
    });

    // Forecast
    const fc = this._forecastModel(states);
    tiles.push({ key: "forecast", icon: "forecast", label: "Forecast Today", value: fc.value, sub: fc.sub, tone: fc.known ? "ok" : "muted", entity: fc.entity, wide: true });

    return html`
      <section class="status" aria-label="ECCO system status">
        <div class="status-head">
          <span class="status-title">ECCO System Status</span>
          <span class=${`status-age ${stale ? "stale" : ""}`}><span class="dot"></span>${ageS === null ? "No timestamp" : `Updated ${formatAge(ageS)}`}</span>
        </div>
        <div class="tiles">
          ${tiles.map(
            (t) => html`
              <button
                type="button"
                class=${`tile tone-${t.tone} ${t.wide ? "wide" : ""} ${t.entity ? "clickable" : ""}`}
                title=${t.title ?? ""}
                ?disabled=${!t.entity}
                @click=${() => this._moreInfo(t.entity)}
              >
                <span class="tile-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d=${ICONS[t.icon]}></path></svg></span>
                <span class="tile-text">
                  <span class="tile-label">${t.label}</span>
                  <span class="tile-value">${t.value}</span>
                  ${t.sub ? html`<span class="tile-sub">${t.sub}</span>` : nothing}
                </span>
                ${t.entity ? html`<svg class="tile-chev" viewBox="0 0 24 24" aria-hidden="true"><path d=${ICONS.chevron}></path></svg>` : nothing}
              </button>
            `
          )}
        </div>
      </section>
    `;
  }

  // -------------------------------------------------------------------------
  // Always-visible strips: live diagnostics and today's totals. The same
  // entities and formatting as the details panel, which leaves these rows out
  // while a strip shows them.

  private get _diagStripOn(): boolean {
    return this._config?.features?.show_diagnostics_strip !== false;
  }

  private get _todayStripOn(): boolean {
    return this._config?.features?.show_today_strip !== false && Object.values(this._config?.today ?? {}).some(Boolean);
  }

  /** One tappable figure of the strips and the folded sections. */
  private _metric(label: string, value: string, entity: string | undefined, tone = "", note = ""): TemplateResult {
    return html`
      <button type="button" class=${`metric ${tone} ${entity ? "clickable" : ""}`} ?disabled=${!entity} title=${note || (entity ?? "")} @click=${() => this._moreInfo(entity)}>
        <span class="metric-label">${label}</span>
        <span class="metric-value">${value}</span>
      </button>`;
  }

  /** The five live diagnostics figures (grid voltage, frequency and connection, AC and DC transformer temperatures). */
  private _diagMetrics(states: States): TemplateResult {
    const nodes = this._config?.nodes ?? {};
    const det = this._config?.inverter_details ?? {};
    const gridConn = classifyOnOff(stateOf(states, nodes.grid?.connected));
    return html`<div class="metrics diag-metrics">
      ${this._metric("Grid voltage", formatVoltage(numberOf(states, nodes.grid?.voltage)), nodes.grid?.voltage)}
      ${this._metric("Grid frequency", formatFrequency(numberOf(states, nodes.grid?.frequency)), nodes.grid?.frequency)}
      ${this._metric("Grid status", gridConn === "on" ? "Connected" : gridConn === "off" ? "Disconnected" : "Unknown", nodes.grid?.connected, gridConn === "on" ? "tone-ok" : gridConn === "off" ? "tone-alert" : "tone-muted")}
      ${this._metric("AC transformer", formatTemperature(numberOf(states, det.ac_temperature)), det.ac_temperature)}
      ${this._metric("DC transformer", formatTemperature(numberOf(states, det.dc_temperature)), det.dc_temperature)}
    </div>`;
  }

  /** Today's solar share pill: today's solar energy over today's home load (the Overview's definition). */
  private _shareButton(states: States): TemplateResult {
    const today = this._config?.today ?? {};
    const share = solarShareFraction(numberOf(states, today.solar), numberOf(states, today.load));
    return html`<button type="button" class="share" ?disabled=${!today.load} title="Solar Share: today's solar energy over today's home load (the Overview's definition)" @click=${() => this._moreInfo(today.solar)}>
      <span class="share-label">Solar Share</span>
      <span class="share-value">${share === null ? "--" : formatPercent(share * 100)}</span>
      <span class="share-bar" aria-hidden="true"><span style=${`width:${share === null ? 0 : Math.round(share * 100)}%`}></span></span>
    </button>`;
  }

  /** The six daily energy totals. */
  private _todayMetrics(states: States): TemplateResult {
    const today = this._config?.today ?? {};
    const f = this._config?.format;
    return html`<div class="metrics today-metrics">
      ${this._metric("Solar", formatEnergy(numberOf(states, today.solar), f), today.solar, "solar")}
      ${this._metric("Home load", formatEnergy(numberOf(states, today.load), f), today.load, "home")}
      ${this._metric("Grid import", formatEnergy(numberOf(states, today.import), f), today.import, "grid")}
      ${this._metric("Grid export", formatEnergy(numberOf(states, today.export), f), today.export, "grid")}
      ${this._metric("Battery charged", formatEnergy(numberOf(states, today.battery_charge), f), today.battery_charge, "battery")}
      ${this._metric("Battery discharged", formatEnergy(numberOf(states, today.battery_discharge), f), today.battery_discharge, "battery")}
    </div>`;
  }

  private _renderStrips(states: States): TemplateResult | typeof nothing {
    if (!this._diagStripOn && !this._todayStripOn) return nothing;
    return html`
      ${
        this._diagStripOn
          ? html`<section class="strip-panel diag" aria-label="Live diagnostics">
              <div class="strip-head"><span class="strip-title">Live diagnostics</span></div>
              ${this._diagMetrics(states)}
            </section>`
          : nothing
      }
      ${
        this._todayStripOn
          ? html`<section class="strip-panel today-strip" aria-label="Today">
              <div class="strip-head">
                <span class="strip-title">Today</span>
                ${this._shareButton(states)}
              </div>
              ${this._todayMetrics(states)}
            </section>`
          : nothing
      }
    `;
  }

  // -------------------------------------------------------------------------
  // Stacked layout: the picture over the full card width, then two folded sections.

  /** One labelled row (tap opens the entity's more-info dialogue). */
  private _row(label: string, value: string, entity?: string, note?: string): TemplateResult {
    return html`
      <div class=${`row ${entity ? "clickable" : ""}`} @click=${() => this._moreInfo(entity)} role=${entity ? "button" : "listitem"} tabindex=${entity ? 0 : -1}>
        <span class="row-label">${label}</span>
        <span class="row-value">${value}${note ? html`<span class="row-note">${note}</span>` : nothing}</span>
      </div>`;
  }

  /** What holds the System section open: health, grid and session state, from the same resolvers as the side layout's tiles. */
  private _attention(states: States): SystemAttention {
    const ecco = this._config?.ecco ?? {};
    const nodes = this._config?.nodes ?? {};
    const sess = this._sessionModel(states);
    return systemAttention({
      health: resolveHealth(ecco.health?.sensors ?? [], ecco.health?.attention ?? [], states),
      gridConnected: classifyOnOff(stateOf(states, nodes.grid?.connected)),
      sessions: [
        { name: "Free Power", view: sess.fp },
        { name: "Dump to Grid", view: sess.dump },
      ],
    });
  }

  private _foldToggle(which: "today" | "system", e: Event): void {
    const open = (e.target as HTMLDetailsElement).open;
    if (which === "today") this._todayOpen = open;
    else this._systemOpen = open;
  }

  private _renderTodayFold(states: States): TemplateResult | typeof nothing {
    const config = this._config!;
    const today = config.today ?? {};
    const f = config.format;
    if (!this._todayStripOn) return nothing;
    const solarKwh = numberOf(states, today.solar);
    const loadKwh = numberOf(states, today.load);
    const share = solarShareFraction(solarKwh, loadKwh);
    const summary = todaySummary(solarKwh === null ? null : formatEnergy(solarKwh, f), loadKwh === null ? null : formatEnergy(loadKwh, f), share === null ? null : formatPercent(share * 100));
    const fc = config.ecco?.forecast?.today || config.ecco?.forecast?.remaining ? this._forecastModel(states) : null;
    return html`
      <details class="fold today-fold" ?open=${this._todayOpen} @toggle=${(e: Event) => this._foldToggle("today", e)}>
        <summary>
          <span class="fold-title">Today</span>
          <span class="fold-sum">${summary}</span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${ICONS.chevron}></path></svg>
        </summary>
        <div class="fold-body">
          <div class="fold-tools">${this._shareButton(states)}</div>
          ${this._todayMetrics(states)}
          ${fc ? html`<div class="fold-rows">${this._row("Forecast today", fc.value, fc.entity, fc.sub)}</div>` : nothing}
        </div>
      </details>
    `;
  }

  private _renderSystemFold(states: States, now: Date, attn: SystemAttention): TemplateResult | typeof nothing {
    const config = this._config!;
    const ecco = config.ecco ?? {};
    const nodes = config.nodes ?? {};
    const det = config.inverter_details ?? {};
    const rows: TemplateResult[] = [];

    if (config.features?.show_status_panel !== false) {
      const { touView, chargeSrc, targetSoc } = this._touModel(states, now);
      if (ecco.tou?.slot_start_minutes?.length) {
        const sr = scheduleRow(touView, chargeSrc, targetSoc);
        rows.push(this._row(sr.label, sr.value, ecco.tou.slot_start_minutes[touView.slot === null ? 0 : touView.slot - 1], sr.note));
      }
      const sess = this._sessionModel(states);
      const fp = ecco.free_power;
      const dump = ecco.dump_to_grid;
      if (sessionRowShown(sess.fp, sess.fpConfigured)) rows.push(this._row("Free Power", sess.fp.value, fp?.status ?? fp?.active ?? fp?.schedule_status, sess.fp.sub));
      if (sessionRowShown(sess.dump, sess.dumpConfigured)) rows.push(this._row("Dump to Grid", sess.dump.value, dump?.status ?? dump?.active ?? dump?.schedule_status, sess.dump.sub));
      const ttrId = nodes.battery?.time_to_reserve;
      const rt = resolveReserveRuntime(ttrId, resolveTimeToReserveMinutes(ttrId, numberOf(states, ttrId), attrsOf(states, ttrId)?.unit_of_measurement), attrsOf(states, ttrId));
      if (rt && reserveRowShown(rt)) rows.push(this._row("Time to reserve", reserveRuntimeTooltip(rt).replace(/^Time to reserve: /, ""), ttrId));
      const health = resolveHealth(ecco.health?.sensors ?? [], ecco.health?.attention ?? [], states);
      const line = healthLine(health);
      if (line) rows.push(this._row("Health", line, ecco.health?.sensors?.[0], health.notes.length > 0 ? health.notes.join(", ") : undefined));
      for (const id of ecco.health?.sensors ?? []) {
        const v = healthSensorView(id, states);
        if (v.word === "Healthy") continue;
        const summaryText = typeof attrsOf(states, id)?.summary === "string" ? String(attrsOf(states, id)?.summary).trim().slice(0, 80) : undefined;
        rows.push(this._row(healthRowLabel(id), v.word, id, summaryText));
      }
      for (const id of ecco.health?.attention ?? []) {
        if (classifyOnOff(stateOf(states, id)) === "on") rows.push(this._row(healthRowLabel(id), "Needs attention", id));
      }
    }
    if (config.features?.show_details_panel !== false) {
      if (nodes.inverter?.state) rows.push(this._row("Inverter state", stateOf(states, nodes.inverter.state) ?? "--", nodes.inverter.state));
      if (nodes.inverter?.power) rows.push(this._row("AC output", formatPower(numberOf(states, nodes.inverter.power), config.format), nodes.inverter.power));
      if (det.temperature) rows.push(this._row("Inverter temperature", formatTemperature(numberOf(states, det.temperature)), det.temperature));
      if (det.battery_temperature) rows.push(this._row("Battery temperature", formatTemperature(numberOf(states, det.battery_temperature)), det.battery_temperature));
      if (!this._diagStripOn) {
        if (det.ac_temperature) rows.push(this._row("AC transformer", formatTemperature(numberOf(states, det.ac_temperature)), det.ac_temperature));
        if (det.dc_temperature) rows.push(this._row("DC transformer", formatTemperature(numberOf(states, det.dc_temperature)), det.dc_temperature));
        const gridConn = classifyOnOff(stateOf(states, nodes.grid?.connected));
        if (nodes.grid?.connected) rows.push(this._row("Grid connected", gridConn === "on" ? "Yes" : gridConn === "off" ? "No" : "Unknown", nodes.grid.connected));
        if (nodes.grid?.voltage) rows.push(this._row("Grid voltage", formatVoltage(numberOf(states, nodes.grid.voltage)), nodes.grid.voltage));
        if (nodes.grid?.frequency) rows.push(this._row("Grid frequency", formatFrequency(numberOf(states, nodes.grid.frequency)), nodes.grid.frequency));
      }
    }
    if (rows.length === 0 && !this._diagStripOn && !attn.open) return nothing;
    const open = sectionOpen(attn.open, this._systemOpen);
    return html`
      <details class="fold system-fold" ?open=${open} @toggle=${(e: Event) => this._foldToggle("system", e)}>
        <summary
          @click=${(e: Event) => {
            // While something needs attention the section stays open: a tap on the bar does not fold it away.
            if (attn.open) e.preventDefault();
          }}
        >
          <span class="fold-title">System and diagnostics</span>
          <span class=${`fold-sum tone-${attn.tone}`}><span class="dot"></span>${attn.word}</span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${ICONS.chevron}></path></svg>
        </summary>
        <div class="fold-body">
          ${this._diagStripOn ? this._diagMetrics(states) : nothing}
          ${rows.length > 0 ? html`<div class="fold-rows">${rows}</div>` : nothing}
        </div>
      </details>
    `;
  }

  private _renderStacked(scene: SceneModel, idle: boolean, chip: { text: string; tone: Tone; title: string }, fresh: Freshness, states: States, now: Date): TemplateResult {
    const config = this._config!;
    const ecco = config.ecco ?? {};
    const attn = this._attention(states);
    return html`
      <ha-card style=${`--ef-crossfade:${config.scene?.crossfade_ms ?? 900}ms`}>
        <div class="card stacked">
          <div class="pad">
            <header class="head one-line">
              <div class="brand" title=${config.subtitle ?? ""}>${config.title ?? "Energy Flow"}</div>
              <button class=${`chip tone-${chip.tone}`} type="button" @click=${() => this._moreInfo(ecco.telemetry_online)} title=${chip.title}>
                <span class="dot"></span>${chip.text}
              </button>
            </header>
            ${this._staleStrip(fresh)}
            <div class="scene-wrap">
              ${renderScene(scene)}
              ${idle ? html`<div class="banner idle-banner">Site idle: no power is flowing above ${5} W.</div>` : nothing}
            </div>
            <div class="dock">${this._renderTodayFold(states)}${this._renderSystemFold(states, now, attn)}</div>
          </div>
        </div>
      </ha-card>
    `;
  }

  // -------------------------------------------------------------------------
  // Details

  private _renderDetails(
    states: States,
    arrays: ReturnType<typeof normaliseSolarSources>,
    arrayW: Array<number | null>,
    solarW: number | null,
    inverterW: number | null,
    batteryW: number | null,
    gridW: number | null,
    homeW: number | null
  ): TemplateResult {
    const config = this._config!;
    const nodes = config.nodes ?? {};
    const ecco = config.ecco ?? {};
    const det = config.inverter_details ?? {};
    const f = config.format;
    const row = (label: string, value: string, entity?: string, note?: string) => html`
      <div class=${`row ${entity ? "clickable" : ""}`} @click=${() => this._moreInfo(entity)} role=${entity ? "button" : "listitem"} tabindex=${entity ? 0 : -1}>
        <span class="row-label">${label}</span>
        <span class="row-value">${value}${note ? html`<span class="row-note">${note}</span>` : nothing}</span>
      </div>`;
    const temp = (id?: string) => formatTemperature(numberOf(states, id));
    const ttt = resolveTimeToTarget(nodes.battery?.time_to_target, states);
    const gridConn = classifyOnOff(stateOf(states, nodes.grid?.connected));
    const ttrId = nodes.battery?.time_to_reserve;
    const rt = resolveReserveRuntime(ttrId, resolveTimeToReserveMinutes(ttrId, numberOf(states, ttrId), attrsOf(states, ttrId)?.unit_of_measurement), attrsOf(states, ttrId));
    const health = resolveHealth(ecco.health?.sensors ?? [], ecco.health?.attention ?? [], states);
    const today = config.today ?? {};
    // Rows an always-visible strip already shows are left out here (no duplicates).
    const diagInStrip = this._diagStripOn;
    const hasToday = Object.values(today).some(Boolean) && !this._todayStripOn;
    const fcTomorrow = numberOf(states, ecco.forecast?.tomorrow);
    return html`
      <details class="details" ?open=${this._detailsOpen} @toggle=${(e: Event) => (this._detailsOpen = (e.target as HTMLDetailsElement).open)}>
        <summary>
          <span>Inverter, grid and diagnostics</span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${ICONS.chevron}></path></svg>
        </summary>
        <div class="details-grid">
          <div class="group">
            <div class="group-title">Inverter</div>
            ${row("State", stateOf(states, nodes.inverter?.state) ?? "--", nodes.inverter?.state)}
            ${row("AC output", formatPower(inverterW, f), nodes.inverter?.power)}
            ${row("Home load", formatPower(homeW, f), nodes.home?.power, numberOf(states, nodes.home?.power) === 0 && homeW !== 0 ? "derived" : undefined)}
            ${diagInStrip ? nothing : row("AC transformer", temp(det.ac_temperature), det.ac_temperature)}
            ${diagInStrip ? nothing : row("DC transformer", temp(det.dc_temperature), det.dc_temperature)}
            ${det.temperature ? row("Temperature", temp(det.temperature), det.temperature) : nothing}
          </div>
          <div class="group">
            <div class="group-title">Grid</div>
            ${diagInStrip ? nothing : row("Connected", gridConn === "on" ? "Yes" : gridConn === "off" ? "No" : "Unknown", nodes.grid?.connected)}
            ${row("Power", gridW === null ? "--" : `${formatPower(Math.abs(gridW), f)} ${gridW >= 5 ? "import" : gridW <= -5 ? "export" : ""}`, nodes.grid?.power)}
            ${diagInStrip ? nothing : row("Voltage", formatVoltage(numberOf(states, nodes.grid?.voltage)), nodes.grid?.voltage)}
            ${diagInStrip ? nothing : row("Frequency", formatFrequency(numberOf(states, nodes.grid?.frequency)), nodes.grid?.frequency)}
          </div>
          <div class="group">
            <div class="group-title">Solar</div>
            ${arrays.map((a, i) => row(a.label ?? `Array ${i + 1}`, formatPower(arrayW[i] ?? null, f), a.power))}
            ${row("Total", formatPower(solarW, f), nodes.solar_total, nodes.solar_total ? undefined : arrays.length > 1 ? "sum of arrays" : undefined)}
            ${ecco.forecast?.tomorrow ? row("Forecast tomorrow", formatEnergy(fcTomorrow, f), ecco.forecast.tomorrow) : nothing}
          </div>
          <div class="group">
            <div class="group-title">Battery</div>
            ${row("Power", batteryW === null ? "--" : `${formatPower(Math.abs(batteryW), f)} ${batteryW >= 5 ? "discharge" : batteryW <= -5 ? "charge" : ""}`, nodes.battery?.power)}
            ${row("State of charge", formatPercent(numberOf(states, nodes.battery?.soc)), nodes.battery?.soc)}
            ${row("Time to reserve", rt ? reserveRuntimeTooltip(rt).replace(/^Time to reserve: /, "") : "No entity configured", ttrId)}
            ${row("Time to charge target", ttt.value, nodes.battery?.time_to_target, ttt.sub)}
            ${det.battery_temperature ? row("Temperature", temp(det.battery_temperature), det.battery_temperature) : nothing}
          </div>
          ${
            (ecco.health?.sensors?.length ?? 0) > 0
              ? html`<div class="group">
                  <div class="group-title">Health</div>
                  ${(ecco.health?.sensors ?? []).map((id) => {
                    const v = healthSensorView(id, states);
                    return row(
                      id
                        .replace(/^.*?\./, "")
                        .replace(/^ecco_health_/, "")
                        .replace(/_/g, " "),
                      v.word,
                      id,
                      v.note ?? (typeof attrsOf(states, id)?.summary === "string" && v.word !== "Healthy" ? String(attrsOf(states, id)?.summary).trim().slice(0, 80) : undefined)
                    );
                  })}
                  ${(ecco.health?.attention ?? []).map((id) => row(healthRowLabel(id), classifyOnOff(stateOf(states, id)) === "on" ? "Needs attention" : classifyOnOff(stateOf(states, id)) === "off" ? "Clear" : "Unknown", id))}
                  ${health.attention.length + health.failed.length > 0 ? html`<div class="row-note block">Warnings are listed in full above; the Health tile summarises them.</div>` : nothing}
                </div>`
              : nothing
          }
          ${
            hasToday
              ? html`<div class="group today">
                  <div class="group-title">Today</div>
                  ${row("Solar", formatEnergy(numberOf(states, today.solar), f), today.solar)}
                  ${row("Load", formatEnergy(numberOf(states, today.load), f), today.load)}
                  ${row("Import", formatEnergy(numberOf(states, today.import), f), today.import)}
                  ${row("Export", formatEnergy(numberOf(states, today.export), f), today.export)}
                  ${row("Battery charge", formatEnergy(numberOf(states, today.battery_charge), f), today.battery_charge)}
                  ${row("Battery discharge", formatEnergy(numberOf(states, today.battery_discharge), f), today.battery_discharge)}
                </div>`
              : nothing
          }
        </div>
      </details>
    `;
  }

  /** The artwork layout with the configuration's routing override; one that still cannot be laid out falls back to the defaults. */
  private _layout(k: number, routing: RoutingOverride | undefined): ArtworkLayout {
    try {
      return v4Layout(k, routing);
    } catch {
      return v4Layout(k);
    }
  }

  // -------------------------------------------------------------------------
  // Pulse animation: positions every .pulse along its path with getPointAtLength.

  private _pathFor(root: ShadowRoot, id: string): { path: SVGPathElement; length: number } | null {
    const path = root.querySelector<SVGPathElement>(`#${CSS.escape(id)}`);
    if (!path) return null;
    const d = path.getAttribute("d") ?? "";
    let cached = this._lengthCache.get(path);
    if (!cached || cached.d !== d) {
      cached = { d, length: path.getTotalLength() };
      this._lengthCache.set(path, cached);
    }
    return cached.length ? { path, length: cached.length } : null;
  }

  private _animate(): void {
    this._raf = requestAnimationFrame(() => this._animate());
    const root = this.shadowRoot;
    if (!root || this._reducedMotion) return;
    const nowS = performance.now() / 1000;
    this._applyLinkPulse(nowS);
    const pulses = root.querySelectorAll<SVGGElement>(".pulse");
    if (!pulses.length) return;
    pulses.forEach((pulse) => {
      const pathId = pulse.dataset.path;
      const duration = parseFloat(pulse.dataset.duration ?? "");
      const phase = parseFloat(pulse.dataset.phase ?? "0");
      if (!pathId || !duration) return;
      const target = this._pathFor(root, pathId);
      if (!target) return;
      let p = (nowS / duration + phase) % 1;
      if (pulse.dataset.reversed === "1") p = 1 - p;
      const pt = target.path.getPointAtLength(p * target.length);
      pulse.setAttribute("transform", `translate(${pt.x.toFixed(2)},${pt.y.toFixed(2)})`);
    });
  }

  /**
   * Card links (scene.links "pulse"): every breathing link and card border takes the one shared slow pulse. It is
   * written only on those few elements (not on the scene root, which would restyle the whole scene every frame), and
   * Lit never rewrites their style, so a re-render cannot drop it.
   */
  private _applyLinkPulse(nowS: number): void {
    if (!this._breathers.length || this._reducedMotion) return;
    const v = linkPulse(nowS).toFixed(3);
    for (const el of this._breathers) el.style.setProperty("--link-pulse", v);
  }

  /** Static direction chevrons for the no-motion rendering: placed once per render. */
  private _placeChevrons(): void {
    const root = this.shadowRoot;
    if (!root) return;
    root.querySelectorAll<SVGGElement>(".chevron").forEach((chev) => {
      const pathId = chev.dataset.path;
      const phase = parseFloat(chev.dataset.phase ?? "0.5");
      if (!pathId) return;
      const target = this._pathFor(root, pathId);
      if (!target) return;
      const reversed = chev.dataset.reversed === "1";
      const at = (reversed ? 1 - phase : phase) * target.length;
      const a = target.path.getPointAtLength(Math.max(0, at - 2));
      const b = target.path.getPointAtLength(Math.min(target.length, at + 2));
      const angle = (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI + (reversed ? 180 : 0);
      const p = target.path.getPointAtLength(at);
      chev.setAttribute("transform", `translate(${p.x.toFixed(2)},${p.y.toFixed(2)}) rotate(${angle.toFixed(1)})`);
    });
  }

  // -------------------------------------------------------------------------
  // Styles

  static styles = css`
    :host {
      display: block;
      --ef-bg-a: #0a1220;
      --ef-bg-b: #0d1626;
      --ef-surface: rgba(255, 255, 255, 0.045);
      --ef-surface-2: rgba(255, 255, 255, 0.07);
      --ef-border: rgba(255, 255, 255, 0.09);
      --ef-text: #e9eefb;
      --ef-muted: #8e9bb7;
      --ef-ok: #35e08a;
      --ef-warn: #f5b942;
      --ef-alert: #ff6b6b;
      --ef-accent: #5aa9ff;
      --ef-solar: #f7c948;
      --ef-grid: #3ea6ff;
      --ef-battery: #35e08a;
      --ef-home: #a9dcff;
      color: var(--ef-text);
      font-family: var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, sans-serif);
    }
    ha-card {
      background: radial-gradient(120% 90% at 20% 0%, #14213a 0%, var(--ef-bg-a) 48%, var(--ef-bg-b) 100%);
      border-radius: 24px;
      overflow: hidden;
      border: 1px solid rgba(255, 255, 255, 0.06);
      box-shadow: 0 18px 50px rgba(0, 0, 0, 0.45);
    }
    .card {
      container-type: inline-size;
      padding: 14px 14px 10px;
    }
    .head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      padding: 4px 4px 8px;
    }
    .wordmark {
      font-size: 15px;
      font-weight: 900;
      letter-spacing: 0.34em;
      color: #dfe7f7;
      margin-bottom: 2px;
    }
    .wm-accent {
      color: var(--ef-ok);
    }
    .brand {
      font-size: 24px;
      font-weight: 800;
      letter-spacing: -0.02em;
      line-height: 1.1;
    }
    .subtitle {
      color: var(--ef-muted);
      font-size: 13px;
      margin-top: 3px;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
      color: var(--ef-text);
      border-radius: 999px;
      padding: 8px 14px;
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--ef-muted);
      box-shadow: 0 0 10px currentColor;
      flex: none;
    }
    .tone-ok .dot,
    .status-age .dot {
      background: var(--ef-ok);
      color: var(--ef-ok);
    }
    .tone-warn .dot,
    .status-age.stale .dot {
      background: var(--ef-warn);
      color: var(--ef-warn);
    }
    .tone-alert .dot {
      background: var(--ef-alert);
      color: var(--ef-alert);
    }
    .body {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      grid-template-areas: "scene" "side" "more";
      gap: 12px;
    }
    .scene-wrap {
      grid-area: scene;
    }
    .side {
      grid-area: side;
    }
    .more {
      grid-area: more;
      min-width: 0;
    }
    /* Wide: the scene with the collapsible details under it; status, diagnostics and Today beside it. */
    @container (min-width: 760px) {
      .body {
        grid-template-columns: minmax(0, 1.75fr) minmax(300px, 1fr);
        grid-template-areas: "scene side" "more side";
        grid-template-rows: auto 1fr;
        align-items: start;
      }
    }
    /* Artwork plates: the whole 1448 x 1086 canvas at every width (no crop, so the hardware anchors never move). */
    .scene.artwork {
      aspect-ratio: 1448 / 1086;
      max-height: none;
      height: auto;
      background: #0a1322;
    }
    .scene.artwork .plate {
      image-rendering: auto;
    }
    .scene.artwork .plate.entering {
      animation: ef3d-plate-in var(--ef-crossfade, 900ms) ease-in-out both;
    }
    @keyframes ef3d-plate-in {
      from {
        opacity: 0;
      }
      to {
        opacity: 1;
      }
    }
    .scene.artwork .pill-label {
      font-size: calc(11px * var(--k, 1));
    }
    .scene.artwork .pill-value {
      font-size: calc(19px * var(--k, 1));
    }
    .scene.artwork .pill-sub {
      font-size: calc(10px * var(--k, 1));
    }
    .scene.artwork .ring-value {
      font-size: calc(12px * var(--k, 1));
    }
    .scene.artwork .ring-caption {
      font-size: calc(6.5px * var(--k, 1));
    }
    .scene.artwork .pill-border {
      stroke-width: calc(1.4px * var(--k, 1));
    }
    .scene.artwork .ring-track,
    .scene.artwork .ring-fill {
      stroke-width: calc(5px * var(--k, 1));
    }
    .scene.artwork .pill-bg {
      fill: rgba(7, 12, 24, 0.78);
    }
    .scene.artwork .chevron path {
      stroke-width: 2;
    }
    .scene-wrap {
      position: relative;
      border-radius: 20px;
      overflow: hidden;
      background: #0a1322;
      border: 1px solid rgba(255, 255, 255, 0.05);
    }
    .scene {
      display: block;
      width: 100%;
      height: auto;
      max-height: 640px;
      user-select: none;
    }
    .banner {
      position: absolute;
      left: 12px;
      right: 12px;
      bottom: 12px;
      padding: 8px 12px;
      border-radius: 12px;
      font-size: 12px;
      font-weight: 600;
      background: rgba(10, 15, 28, 0.82);
      border: 1px solid var(--ef-border);
      backdrop-filter: blur(6px);
    }
    .strip {
      margin: 0 0 10px;
      padding: 9px 14px;
      border-radius: 12px;
      font-size: 12.5px;
      font-weight: 600;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
    }
    .stale-strip {
      color: var(--ef-warn);
      border-color: rgba(245, 185, 66, 0.45);
      background: rgba(245, 185, 66, 0.08);
    }
    .side {
      display: flex;
      flex-direction: column;
      gap: 10px;
      min-width: 0;
      container-type: inline-size;
    }
    /* K1 (F8): the calm-state tag used to float over the scene (top right, 92 px down), where it lay on the solar array at tablet widths and on the house at phone width. It now sits in the flow UNDER the
       picture, so it can never cover a node, a route or the house, at any width. */
    .idle-banner {
      position: static;
      margin: 8px 0 0;
      color: var(--ef-muted);
      font-weight: 500;
      backdrop-filter: none;
    }

    /* ---- scene palette (night default) ---- */
    .scene {
      --sky-a: #182845;
      --sky-b: #0a1322;
      --ground-top: #10322d;
      --ground-side: #07160f;
      --lawn: rgba(255, 255, 255, 0.03);
      --drive: #2a3346;
      --wall-l: #3b4356;
      --wall-r: #272e3d;
      --roof: #1a2130;
      --roof-back: #121826;
      --window: #ffd37a;
      --window-glow: 0.75;
      --pv: #163a74;
      --pv-line: rgba(140, 190, 255, 0.35);
      --canopy-1: #1f5a3c;
      --canopy-2: #184830;
      --canopy-3: #12392a;
      --lamp: 1;
      --star: 0.8;
      --moon: 1;
      --sun: 0;
      --cab: #d9dde6;
      --cab-r: #aab1c0;
      --cab-t: #eef1f6;
      --wire: rgba(170, 190, 220, 0.4);
    }
    .scene.dusk {
      --sky-a: #3a3558;
      --sky-b: #121a2e;
      --ground-top: #1c4635;
      --wall-l: #5a5f73;
      --wall-r: #3b4052;
      --window-glow: 0.5;
      --pv: #1b4a8f;
      --star: 0.25;
      --moon: 0.5;
      --sun: 0.55;
      --canopy-1: #2b6a46;
      --canopy-2: #205538;
      --canopy-3: #18432d;
    }
    .scene.day {
      --sky-a: #35598f;
      --sky-b: #16243f;
      --ground-top: #2f6b45;
      --ground-side: #16331f;
      --lawn: rgba(255, 255, 255, 0.05);
      --drive: #4a5569;
      --wall-l: #cdc7bb;
      --wall-r: #9b958b;
      --roof: #2d3443;
      --roof-back: #232a38;
      --window: #2f4b73;
      --window-glow: 0;
      --pv: #2460bb;
      --pv-line: rgba(200, 225, 255, 0.45);
      --canopy-1: #3f8c57;
      --canopy-2: #2f7246;
      --canopy-3: #245a37;
      --lamp: 0;
      --star: 0;
      --moon: 0;
      --sun: 1;
      --wire: rgba(210, 225, 245, 0.45);
    }
    .sky-a {
      stop-color: var(--sky-a);
    }
    .sky-b {
      stop-color: var(--sky-b);
    }
    .star {
      fill: #ffffff;
      opacity: var(--star);
    }
    .moon {
      fill: #e9f0ff;
      opacity: var(--moon);
    }
    .moon-halo {
      fill: #cfe0ff;
      opacity: calc(var(--moon) * 0.12);
      filter: url(#ef3d-blur-soft);
    }
    .sun-disc {
      fill: #ffe9a8;
      opacity: var(--sun);
    }
    .sun-halo {
      fill: #ffd56a;
      opacity: calc(var(--sun) * 0.22);
      filter: url(#ef3d-blur-soft);
    }
    .ground-top {
      fill: var(--ground-top);
    }
    .ground-side {
      fill: var(--ground-side);
    }
    .ground-side-r {
      filter: brightness(0.8);
    }
    .lawn-stripe {
      fill: var(--lawn);
    }
    .drive {
      fill: var(--drive);
      opacity: 0.9;
    }
    .drive.path {
      opacity: 0.55;
    }
    .tree-shadow {
      fill: rgba(0, 0, 0, 0.35);
    }
    .trunk {
      fill: #3b2a1e;
    }
    .canopy.c1 {
      fill: var(--canopy-1);
    }
    .canopy.c2 {
      fill: var(--canopy-2);
    }
    .canopy.c3 {
      fill: var(--canopy-3);
    }
    .lamp-post {
      stroke: #6a7388;
      stroke-width: 1.2;
    }
    .lamp-light {
      fill: #ffe6a0;
      opacity: calc(0.25 + var(--lamp) * 0.75);
    }
    .lamp-halo {
      fill: #ffd36a;
      opacity: calc(var(--lamp) * 0.28);
      filter: url(#ef3d-blur);
    }
    .contact-shadow {
      fill: rgba(0, 0, 0, 0.42);
      filter: url(#ef3d-blur);
    }
    .contact-shadow.soft {
      fill: rgba(0, 0, 0, 0.5);
    }
    .wall-l {
      fill: var(--wall-l);
    }
    .wall-r {
      fill: var(--wall-r);
    }
    .gable {
      filter: brightness(1.06);
    }
    .window {
      fill: var(--window);
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
      filter: drop-shadow(0 0 calc(var(--window-glow) * 6px) rgba(255, 200, 100, var(--window-glow)));
    }
    .window.small {
      opacity: 0.85;
    }
    .door {
      fill: #5a3d2b;
      stroke: rgba(0, 0, 0, 0.4);
      stroke-width: 0.6;
    }
    .garage-door {
      fill: rgba(255, 255, 255, 0.16);
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
    }
    .garage-line {
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
      fill: none;
    }
    .roof-front {
      fill: var(--roof);
    }
    .roof-back {
      fill: var(--roof-back);
    }
    .roof-flat {
      fill: var(--roof-back);
    }
    .roof-flat-top {
      fill: var(--roof);
    }
    .roof-lip {
      fill: #0f1420;
    }
    .fascia {
      fill: #0d111a;
    }
    .ridge {
      stroke: rgba(255, 255, 255, 0.18);
      stroke-width: 1;
      fill: none;
    }
    .pv {
      fill: var(--pv);
      stroke: rgba(190, 220, 255, 0.55);
      stroke-width: 0.7;
    }
    .pv-line {
      stroke: var(--pv-line);
      stroke-width: 0.5;
    }
    .inverter-face {
      fill: #c9ced8;
      stroke: rgba(0, 0, 0, 0.45);
      stroke-width: 0.6;
    }
    .inverter-vent {
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
      fill: none;
    }
    .inverter-led {
      fill: var(--ef-ok);
    }
    .inverter-led-halo {
      fill: var(--ef-ok);
      opacity: 0.35;
      filter: url(#ef3d-blur);
    }
    .cab-l {
      fill: var(--cab);
    }
    .cab-r {
      fill: var(--cab-r);
    }
    .cab-t {
      fill: var(--cab-t);
    }
    .cab-strip-bg {
      fill: #1b2230;
    }
    .cab-strip {
      fill: var(--ef-battery);
      filter: drop-shadow(0 0 4px rgba(53, 224, 138, 0.9));
    }
    .cab-label {
      font-size: 7.5px;
      font-weight: 800;
      letter-spacing: 0.12em;
      fill: #2b3140;
      text-anchor: middle;
    }
    .pylon-line {
      stroke: #7a879e;
      stroke-width: 1.6;
      stroke-linecap: round;
    }
    .pylon-line.thin {
      stroke-width: 0.8;
      opacity: 0.8;
    }
    .wire {
      stroke: var(--wire);
      stroke-width: 1;
      fill: none;
    }
    .pylon-tip {
      fill: #ff6b6b;
      opacity: 0.9;
    }
    .pylon.live .pylon-line {
      filter: drop-shadow(0 0 3px rgba(62, 166, 255, 0.6));
    }
    .pylon.unknown {
      opacity: 0.6;
    }

    /* ---- flows ---- */
    .flow-base {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      opacity: 0.22;
    }
    .flow-dots {
      fill: none;
      stroke: var(--flow-colour);
      stroke-width: 2.4;
      stroke-linecap: round;
      stroke-dasharray: 0.1 7;
      opacity: 0.55;
    }
    .flow-glow {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      opacity: 0;
      filter: url(#ef3d-blur);
    }
    .flow-packets {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      opacity: 0;
      filter: drop-shadow(0 0 3px var(--flow-colour));
    }
    .flow.moving .flow-packets {
      animation: ef3d-dash linear infinite;
    }
    .flow.moving.reversed .flow-packets {
      animation-direction: reverse;
    }
    .flow.idle .flow-base,
    .flow.idle .flow-dots {
      opacity: 0.14;
    }
    .flow.unknown .flow-base {
      stroke: #6b778d;
      stroke-dasharray: 3 5;
      opacity: 0.45;
    }
    .flow.unknown .flow-dots {
      display: none;
    }
    .scene.stale .flow-base,
    .scene.stale .flow-dots {
      opacity: 0.12;
    }
    /* Artwork routes: thin base, soft glow, crisp highlight, travelling particles. */
    .fine-base {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0.55;
    }
    .fine-glow {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      filter: url(#ef3d-blur);
    }
    .fine-highlight {
      fill: none;
      stroke: #ffffff;
      stroke-linecap: round;
      stroke-linejoin: round;
      mix-blend-mode: screen;
    }
    /* The whole centreline of a partly buried route: the particles' path, never painted. */
    .fine-track {
      fill: none;
      stroke: none;
    }
    .fine-base {
      opacity: 0.4;
    }
    .fine-riser {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      filter: drop-shadow(0 0 3px var(--flow-colour));
    }
    .flow.fine.idle .fine-base {
      opacity: 0.16;
    }
    .flow.fine.idle .fine-riser,
    .flow.fine.unknown .fine-riser {
      opacity: 0.2;
      filter: none;
    }
    .debug-entry {
      stroke: #00e5ff;
      stroke-width: 3;
    }
    .flow.fine.unknown .fine-base {
      stroke: #9aa6bd;
      stroke-dasharray: 4 6;
      opacity: 0.35;
    }
    .scene.stale .fine-base {
      opacity: 0.18;
    }
    .node-light-halo {
      fill: var(--flow-colour);
      opacity: 0.1;
      filter: url(#ef3d-blur-soft);
    }
    .node-light-core {
      fill: var(--flow-colour);
      opacity: 0.35;
    }
    .node-light.active .node-light-halo {
      opacity: 0.5;
    }
    .node-light.active .node-light-core {
      fill: #ffffff;
      opacity: 0.95;
      filter: drop-shadow(0 0 4px var(--flow-colour));
    }
    .gland-halo,
    .gland-core {
      opacity: 0;
    }
    .gland.active .gland-halo {
      fill: var(--flow-colour);
      opacity: 0.45;
      filter: url(#ef3d-blur);
    }
    .gland.active .gland-core {
      fill: #ffffff;
      opacity: 0.9;
    }
    /* Connectors: coloured dots on casing dots, so a card always reads as linked to its equipment; brighter while active. */
    .info-line {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0.72;
      stroke-dasharray: 0.01 calc(6px * var(--k, 1));
    }
    .info-under {
      fill: none;
      stroke: rgb(10, 20, 35);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0.42;
      stroke-dasharray: 0.01 calc(6px * var(--k, 1));
    }
    /* Casings and cores follow the plate's day/night crossfade instead of switching ahead of it (never the group
       opacity, which carries the pulse). */
    .info-under,
    .info-line {
      transition:
        stroke 900ms ease-in-out,
        opacity 900ms ease-in-out;
    }
    .info-link.active .info-under {
      opacity: 0.6;
    }
    /* Night plates: a light casing lifts the dots off the dark sky and the unlit garden. */
    .night-plate .info-under {
      stroke: rgb(225, 236, 255);
      opacity: 0.24;
    }
    .night-plate .info-link.active .info-under {
      opacity: 0.32;
    }
    .night-plate .info-line {
      opacity: 0.85;
    }
    /* The grid's blue would vanish into a blue day sky inside its casing: a pale core keeps the dots filled. */
    .scene:not(.night-plate) .info-grid .info-line {
      stroke: #d6ebff;
    }
    .info-glow {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0;
      filter: url(#ef3d-blur);
    }
    .info-link.active .info-line {
      opacity: 1;
    }
    .info-link.active .info-glow {
      opacity: 0.16;
    }
    /* Pulse links (scene.links "pulse", the default): the dotted connector above with no moving parts. While the flow
       carries power its dots and the card's border breathe together on --link-pulse (0..1, one slow sine shared by
       every card, written by the animator on just those elements); idle, unknown and stale links rest faint, grey and
       still, below the bottom of any active breath (core/motion.ts); still mode holds active links steady. */
    .pulse-link {
      opacity: ${LINK_IDLE_OPACITY};
    }
    .pulse-link:not(.active) .info-line {
      stroke: #8a93a6;
    }
    .pulse-link.active {
      opacity: calc(${LINK_ACTIVE_MIN} + ${1 - LINK_ACTIVE_MIN} * var(--link-pulse, 0.6));
    }
    .scene.still .pulse-link.active {
      opacity: 0.85;
    }
    .scene.links-pulse .pill.idle .pill-border {
      opacity: ${BORDER_IDLE_OPACITY};
    }
    .scene.links-pulse:not(.still):not(.stale) .pill.breathing .pill-border {
      opacity: calc(${BORDER_ACTIVE_MIN} + ${1 - BORDER_ACTIVE_MIN} * var(--link-pulse, 0.6));
      filter: drop-shadow(0 0 calc((1px + 5px * var(--link-pulse, 0.6)) * var(--k, 1)) var(--pill-colour));
    }
    /* The grid's blue border would vanish into a blue day sky: a pale stroke, like its link's pale core. */
    .scene.links-pulse:not(.night-plate) .pill.pill-grid:not(.unknown) .pill-border {
      stroke: #d6ebff;
    }
    .debug-obstacle {
      fill: rgba(255, 59, 107, 0.16);
      stroke: rgba(255, 59, 107, 0.85);
      stroke-width: calc(0.8px * var(--k, 1));
    }
    .debug-equipment {
      fill: none;
      stroke: #ffd400;
      stroke-width: calc(0.8px * var(--k, 1));
      stroke-dasharray: 3 3;
    }
    .debug-equipment-label {
      font-size: calc(6px * var(--k, 1));
      fill: #ffe77a;
      paint-order: stroke;
      stroke: rgba(0, 0, 0, 0.85);
      stroke-width: calc(1.4px * var(--k, 1));
    }
    .debug-node-dot {
      fill: var(--flow-colour);
      stroke: #000;
      stroke-width: calc(0.6px * var(--k, 1));
    }
    .debug-node-label {
      font-size: calc(7px * var(--k, 1));
      font-weight: 800;
      fill: #fff;
      paint-order: stroke;
      stroke: rgba(0, 0, 0, 0.9);
      stroke-width: calc(1.8px * var(--k, 1));
    }
    .debug-paving {
      fill: none;
      stroke: #ffffff;
      stroke-width: 2;
      stroke-dasharray: 6 5;
      opacity: 0.9;
    }
    .debug-buried {
      fill: none;
      stroke: var(--flow-colour);
      stroke-width: calc(1.2px * var(--k, 1));
      stroke-dasharray: calc(2px * var(--k, 1)) calc(3px * var(--k, 1));
      opacity: 0.95;
    }
    .debug-ring {
      fill: none;
      stroke: #ff3b6b;
      stroke-width: 2;
    }
    .debug-port {
      fill: #fff;
      stroke: #ff3b6b;
      stroke-width: 2;
    }
    .debug-zone {
      fill: none;
      stroke: #ff3b6b;
      stroke-dasharray: 8 6;
      stroke-width: 2;
    }
    .debug-label {
      font-size: calc(10px * var(--k, 1));
      font-weight: 700;
      fill: #fff;
      paint-order: stroke;
      stroke: rgba(0, 0, 0, 0.8);
      stroke-width: calc(2px * var(--k, 1));
    }
    .pulse-halo {
      fill: var(--pulse-colour);
      opacity: 0.22;
      filter: url(#ef3d-blur);
    }
    .pulse-glow {
      fill: var(--pulse-colour);
      opacity: 0.9;
    }
    .pulse-core {
      fill: #ffffff;
    }
    /* Artwork particles (power routes and connectors): a soft halo, a dark casing disc that keeps them readable on
       bright sky, walls and paving (hidden on night plates, where the glow carries them), the body and a white core. */
    .flow.fine .pulse-halo,
    .info-link .pulse-halo {
      opacity: 0.38;
    }
    .flow.fine .pulse-glow,
    .info-link .pulse-glow {
      opacity: 1;
      filter: drop-shadow(0 0 4px var(--pulse-colour));
    }
    .pulse-case {
      fill: rgb(6, 12, 24);
      opacity: 0.55;
    }
    .night-plate .pulse-case {
      display: none;
    }
    .chevron path {
      stroke: var(--pulse-colour);
    }
    .scene.still .pulse {
      display: none;
    }
    .junction {
      fill: #e7edf7;
    }
    .junction-halo {
      opacity: 0.35;
      filter: url(#ef3d-blur);
    }
    .junction.led-ok,
    .junction-halo.led-ok {
      fill: #e7edf7;
    }
    .junction.led-warn,
    .junction-halo.led-warn {
      fill: var(--ef-warn);
    }
    .junction.led-off,
    .junction-halo.led-off {
      fill: #6b778d;
      opacity: 0.6;
    }
    @keyframes ef3d-dash {
      to {
        stroke-dashoffset: var(--dash-travel, -30);
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .flow.moving .flow-packets {
        animation: none;
      }
      .pulse {
        display: none;
      }
    }

    /* ---- pills ---- */
    .pill {
      cursor: default;
    }
    .pill.clickable {
      cursor: pointer;
    }
    .pill-bg {
      fill: rgba(9, 14, 26, 0.84);
    }
    .pill-border {
      fill: none;
      stroke: var(--pill-colour);
      stroke-width: 1.4;
      opacity: 0.85;
      filter: drop-shadow(0 0 6px var(--pill-colour));
    }
    .pill.idle .pill-border,
    .pill.unknown .pill-border {
      opacity: 0.35;
      filter: none;
    }
    .pill.unknown .pill-border {
      stroke: #6b778d;
      stroke-dasharray: 4 3;
    }
    .pill.clickable:hover .pill-bg,
    .pill.clickable:focus-visible .pill-bg {
      fill: rgba(20, 28, 46, 0.92);
    }
    .pill:focus {
      outline: none;
    }
    .pill-icon-bg {
      fill: rgba(255, 255, 255, 0.06);
    }
    .pill-label {
      font-size: 11px;
      font-weight: 600;
      fill: #c8d2e6;
      letter-spacing: 0.01em;
    }
    .pill-value {
      font-size: 19px;
      font-weight: 800;
      fill: #ffffff;
      letter-spacing: -0.01em;
    }
    .pill.unknown .pill-value {
      fill: #8e9bb7;
    }
    .pill-sub {
      font-size: 10px;
      font-weight: 600;
      fill: var(--pill-colour);
    }
    .pill-extra {
      font-size: 10px;
      font-weight: 600;
      fill: #dfe7f7;
    }
    .scene.artwork .pill-extra {
      font-size: calc(10px * var(--k, 1));
    }
    .pill.tone-alert .pill-sub {
      fill: var(--ef-alert);
    }
    .pill.unknown .pill-sub,
    .pill.idle .pill-sub {
      fill: #8e9bb7;
    }
    .ring-track {
      fill: none;
      stroke: rgba(255, 255, 255, 0.1);
      stroke-width: 5;
    }
    .ring-fill {
      fill: none;
      stroke: var(--pill-colour);
      stroke-width: 5;
      stroke-linecap: round;
      filter: drop-shadow(0 0 4px var(--pill-colour));
    }
    .ring-value {
      font-size: 12px;
      font-weight: 800;
      fill: #fff;
      text-anchor: middle;
    }
    .ring-caption {
      font-size: 6.5px;
      font-weight: 700;
      fill: #8e9bb7;
      text-anchor: middle;
      letter-spacing: 0.1em;
    }

    /* ---- status grid ---- */
    .status {
      border-radius: 20px;
      background: var(--ef-surface);
      border: 1px solid var(--ef-border);
      padding: 12px;
    }
    .status-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 2px 4px 10px;
    }
    .status-title {
      font-weight: 700;
      font-size: 15px;
    }
    .status-age {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--ef-muted);
      font-size: 12px;
    }
    .status-age.stale {
      color: var(--ef-warn);
    }
    .tiles {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }
    .tile {
      display: grid;
      grid-template-columns: 30px minmax(0, 1fr) 12px;
      align-items: center;
      gap: 7px;
      text-align: left;
      border-radius: 14px;
      border: 1px solid var(--ef-border);
      background: rgba(255, 255, 255, 0.035);
      color: inherit;
      padding: 9px 6px 9px 8px;
      font: inherit;
      min-height: 72px;
      cursor: default;
    }
    /* Row three: Health (one column) and Solar Forecast (two columns), as in the reference. */
    .tiles .tile:nth-child(8) {
      grid-column: span 2;
    }
    /* Phones: two readable columns; three columns need about 150 px per tile. */
    @container (max-width: 459px) {
      .tiles {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .tiles .tile:nth-child(8) {
        grid-column: span 1;
      }
    }
    .tile.clickable {
      cursor: pointer;
    }
    .tile.clickable:hover,
    .tile.clickable:focus-visible {
      background: var(--ef-surface-2);
      border-color: rgba(255, 255, 255, 0.16);
      outline: none;
    }
    .tile-icon {
      width: 30px;
      height: 30px;
      border-radius: 50%;
      display: grid;
      place-items: center;
      background: rgba(255, 255, 255, 0.06);
      color: var(--ef-accent);
    }
    .tile-icon svg,
    .tile-chev,
    summary svg {
      width: 18px;
      height: 18px;
      fill: none;
      stroke: currentColor;
      stroke-width: 1.9;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .tile-chev {
      width: 12px;
      height: 12px;
      color: rgba(255, 255, 255, 0.4);
    }
    .tone-ok .tile-icon {
      color: var(--ef-ok);
    }
    .tone-warn .tile-icon {
      color: var(--ef-warn);
    }
    .tone-alert .tile-icon {
      color: var(--ef-alert);
      background: rgba(255, 107, 107, 0.14);
    }
    .tone-accent .tile-icon {
      color: #b8a4ff;
    }
    .tone-muted .tile-icon {
      color: var(--ef-muted);
    }
    .tile-text {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .tile-label {
      font-size: 11px;
      color: var(--ef-muted);
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .tile-value {
      font-size: 16px;
      font-weight: 800;
      letter-spacing: -0.01em;
      line-height: 1.2;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .tone-muted .tile-value {
      color: #c3cbdc;
    }
    .tone-alert .tile-value {
      color: var(--ef-alert);
    }
    .tone-warn .tile-value {
      color: var(--ef-warn);
    }
    .tile-sub {
      font-size: 10.5px;
      color: var(--ef-muted);
      margin-top: 2px;
      overflow: hidden;
      text-overflow: ellipsis;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }

    /* ---- always-visible strips (diagnostics, today) ---- */
    .strip-panel {
      border-radius: 16px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
      padding: 10px;
    }
    .strip-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      min-height: 24px;
      padding: 0 4px 8px;
    }
    .strip-title {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ef-muted);
      font-weight: 700;
    }
    .metrics {
      display: grid;
      gap: 6px;
    }
    /* Diagnostics: one instrument row of five, divided by hairlines (grid status never narrower than its value, so
       "Disconnected" always fits); below about 420 px two rows: grid status and voltage, then frequency and the two
       transformer temperatures. */
    .diag-metrics {
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(max-content, 1.2fr) minmax(0, 1fr) minmax(0, 1fr);
      gap: 0;
    }
    .diag-metrics .metric {
      align-items: center;
      text-align: center;
      border: none;
      background: none;
      padding: 3px 5px 4px;
    }
    .diag-metrics .metric + .metric {
      border-left: 1px solid var(--ef-border);
      border-radius: 0;
    }
    .diag-metrics .metric-label {
      white-space: normal;
      line-height: 1.15;
      min-height: 2.3em;
      display: flex;
      align-items: flex-end;
      justify-content: center;
    }
    .diag-metrics .metric-value {
      font-size: 13px;
      max-width: 100%;
    }
    @container (max-width: 419px) {
      .diag-metrics {
        grid-template-columns: repeat(6, minmax(0, 1fr));
        gap: 6px;
      }
      .diag-metrics .metric,
      .diag-metrics .metric + .metric {
        grid-column: span 2;
        border: 1px solid var(--ef-border);
        border-radius: 11px;
        background: rgba(255, 255, 255, 0.03);
      }
      .diag-metrics .metric:nth-child(1),
      .diag-metrics .metric:nth-child(3) {
        grid-column: span 3;
      }
      .diag-metrics .metric:nth-child(3) {
        order: -1;
      }
      .diag-metrics .metric-label {
        min-height: 0;
      }
    }
    /* Today: three pairs in columns (solar / home, import / export, charged / discharged). */
    .today-metrics {
      grid-template-columns: repeat(3, minmax(0, 1fr));
      grid-template-rows: auto auto;
      grid-auto-flow: column;
    }
    .metric {
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
      text-align: left;
      border-radius: 11px;
      border: 1px solid var(--ef-border);
      background: rgba(255, 255, 255, 0.03);
      color: inherit;
      font: inherit;
      padding: 7px 9px;
      cursor: default;
    }
    .metric.clickable {
      cursor: pointer;
    }
    .metric.clickable:hover,
    .metric.clickable:focus-visible,
    .share:not(:disabled):hover,
    .share:not(:disabled):focus-visible {
      background: var(--ef-surface-2);
      border-color: rgba(255, 255, 255, 0.16);
      outline: none;
    }
    .metric-label {
      font-size: 10.5px;
      color: var(--ef-muted);
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .metric-value {
      font-size: 14px;
      font-weight: 800;
      letter-spacing: -0.01em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      font-variant-numeric: tabular-nums;
    }
    .metric.tone-ok .metric-value {
      color: var(--ef-ok);
    }
    .metric.tone-alert .metric-value {
      color: var(--ef-alert);
    }
    .metric.tone-muted .metric-value {
      color: #c3cbdc;
    }
    /* Today's energies carry a fine accent in their flow colour. */
    .today-metrics .metric {
      padding-left: 13px;
      /* A label that wraps to two lines keeps its value on the same baseline as its row neighbours. */
      justify-content: space-between;
    }
    .today-metrics .metric-label {
      white-space: normal;
      line-height: 1.2;
    }
    .today-metrics .metric::before {
      content: "";
      position: absolute;
      left: 6px;
      top: 9px;
      bottom: 9px;
      width: 2px;
      border-radius: 2px;
      background: var(--accent, var(--ef-muted));
      opacity: 0.85;
    }
    .metric.solar {
      --accent: var(--ef-solar);
    }
    .metric.home {
      --accent: #22d3ee;
    }
    .metric.grid {
      --accent: var(--ef-grid);
    }
    .metric.battery {
      --accent: var(--ef-battery);
    }
    .share {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid rgba(247, 201, 72, 0.32);
      background: rgba(247, 201, 72, 0.07);
      color: inherit;
      font: inherit;
      border-radius: 999px;
      padding: 3px 10px;
      cursor: pointer;
    }
    .share:disabled {
      cursor: default;
    }
    .share-label {
      font-size: 11px;
      color: var(--ef-muted);
      font-weight: 600;
    }
    .share-value {
      font-size: 13px;
      font-weight: 800;
      color: var(--ef-solar);
      font-variant-numeric: tabular-nums;
    }
    .share-bar {
      width: 42px;
      height: 4px;
      border-radius: 4px;
      background: rgba(255, 255, 255, 0.1);
      overflow: hidden;
    }
    .share-bar span {
      display: block;
      height: 100%;
      border-radius: 4px;
      background: var(--ef-solar);
    }

    /* ---- details ---- */
    .details {
      border-radius: 16px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
    }
    summary {
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 14px;
      cursor: pointer;
      font-weight: 600;
      font-size: 13px;
      color: #c8d2e6;
    }
    summary::-webkit-details-marker {
      display: none;
    }
    summary svg {
      width: 16px;
      height: 16px;
      transform: rotate(90deg);
      transition: transform 0.2s ease;
    }
    .details[open] summary svg {
      transform: rotate(-90deg);
    }
    .details-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 10px 18px;
      padding: 0 14px 14px;
    }
    .group-title {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ef-muted);
      font-weight: 700;
      padding: 8px 0 4px;
    }
    .row {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      padding: 5px 0;
      border-bottom: 1px solid rgba(255, 255, 255, 0.05);
      font-size: 13px;
    }
    .row.clickable {
      cursor: pointer;
    }
    .row.clickable:hover .row-value {
      color: #fff;
    }
    .row-label {
      color: var(--ef-muted);
      text-transform: capitalize;
    }
    .row-value {
      text-align: right;
      font-weight: 600;
      display: flex;
      flex-direction: column;
      align-items: flex-end;
    }
    .row-note {
      font-size: 10.5px;
      color: var(--ef-muted);
      font-weight: 500;
    }
    .row-note.block {
      padding: 6px 0;
    }

    /* ---- stacked layout (features.layout: stacked, the default) ----
       The picture takes the whole card width; Today and System and diagnostics fold under it. No dead space: a one-line header, slim padding,
       sections that size to their content and sit two across from a 640 px card. The side layout above is untouched. */
    .card.stacked {
      padding: 0;
    }
    .pad {
      padding: 8px;
    }
    @container (max-width: 519px) {
      .pad {
        padding: 6px;
      }
    }
    .head.one-line {
      align-items: center;
      padding: 2px 4px 8px;
    }
    .stacked .brand {
      font-size: 18px;
      line-height: 1.2;
    }
    .stacked .scene {
      max-height: none;
    }
    .dock {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      align-items: start;
      gap: 8px;
      margin-top: 8px;
    }
    @container (min-width: 640px) {
      .dock {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .dock .fold[open] {
        grid-column: 1 / -1;
      }
    }
    .fold {
      container-type: inline-size;
      min-width: 0;
      border-radius: 16px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
    }
    .fold > summary {
      justify-content: flex-start;
      gap: 10px;
      padding: 10px 14px;
    }
    .fold[open] > summary svg {
      transform: rotate(-90deg);
    }
    .fold > summary svg {
      flex: none;
    }
    .fold-title {
      flex: none;
      font-size: 13px;
      font-weight: 700;
      color: #c8d2e6;
      white-space: nowrap;
    }
    /* L1 (19 Dec 2026): the words on a closed bar are never cut. The summary used to be a one-line, overflow-hidden flex box, and a flex box pushes
       its overflow to the START, so a long summary lost its first letters ("olar 10.8 kWh", "ttention - Grid disconnected") on a phone. It is now ordinary right
       aligned text that wraps onto a second line, with the tone dot in the text flow, and nothing is hidden. The title stays on one line and the chevron keeps its place. */
    .fold-sum {
      display: block;
      flex: 1 1 auto;
      min-width: 0;
      margin-left: auto;
      text-align: right;
      white-space: normal;
      overflow-wrap: anywhere;
      font-size: 12px;
      font-weight: 600;
      color: var(--ef-muted);
    }
    .fold-sum .dot {
      display: inline-block;
      vertical-align: middle;
      margin-right: 7px;
    }
    .fold-sum.tone-warn {
      color: var(--ef-warn);
    }
    .fold-sum.tone-alert {
      color: var(--ef-alert);
    }
    .tone-accent .dot {
      background: var(--ef-accent);
      color: var(--ef-accent);
    }
    .fold-body {
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 0 12px 12px;
    }
    .fold-tools {
      display: flex;
      justify-content: flex-end;
    }
    .fold-rows {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      column-gap: 24px;
    }
    @container (min-width: 560px) {
      .fold-rows {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .stacked .diag-metrics .metric-label {
        min-height: 0;
      }
    }
    /* A wide, opened Today fold: the six totals in one row. */
    @container (min-width: 760px) {
      .stacked .today-metrics {
        grid-template-columns: repeat(6, minmax(0, 1fr));
        grid-template-rows: auto;
        grid-auto-flow: row;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "ecco-flow-3d-card": EccoFlow3dCard;
  }
}

(window as unknown as { customCards?: unknown[] }).customCards = [
  ...((window as unknown as { customCards?: unknown[] }).customCards ?? []),
  {
    type: "ecco-flow-3d-card",
    name: "ECCO 3D Energy Flow",
    description: "Read-only isometric energy flow scene (solar, battery, grid, home) with animated power paths and the ECCO status grid.",
    preview: false,
  },
];

export type { HassEntity };
