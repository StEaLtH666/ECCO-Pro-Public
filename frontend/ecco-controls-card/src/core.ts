// The Controls card without Lit: configuration in, a template out, and the five things an owner can do (start an override, cancel one, type a
// reserve, press Set, press Confirm or Keep). The Lit element only wires `hass`, the timers and the theme attributes to this class, so every call the
// card can send is tested in node with a fake host.
//
// EVERY call goes through `isAllowedCall` first (calls.ts): the override start for Hold battery and Prepare for power cut, the override cancel, and the
// one guarded reserve script. A call that fails it is dropped and counted. A lowering of the reserve builds NO call at all on the first press: the
// model (reserveModel.ts `pressSet`) shows the lowering words and waits for a separate Confirm.
import { BACKEND_SENSOR_IDS, noteCall } from "../../ecco-energy-actions-card/src/plan/controlsModel.ts";
import type { CancelLedger } from "../../ecco-energy-actions-card/src/plan/controlsModel.ts";
import { stateText } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import { HELPER_IDS } from "../../ecco-energy-actions-card/src/plan/helpers.ts";
import { PLAN_CONTROL_IDS } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { RESERVE_SCRIPT_ID } from "../../ecco-energy-actions-card/src/plan/reserveActions.ts";
import { RESERVE_PANEL_IDS, RESERVE_RESULT_ID, emptyReserveUi, pressConfirm, pressKeep, pressSet, typeDraft } from "../../ecco-energy-actions-card/src/plan/reserveModel.ts";
import type { ReserveUi } from "../../ecco-energy-actions-card/src/plan/reserveModel.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import type { TemplateResult } from "lit";
import { isAllowedCall } from "./calls.ts";
import { DEFAULT_SYNC_AGE, DEFAULT_SYNC_STATE, normaliseConfig } from "./config.ts";
import type { ControlsConfig } from "./config.ts";
import { buildOverridesPanel } from "./model/overrides.ts";
import type { OverridesPanel } from "./model/overrides.ts";
import { buildReservePanel } from "./model/reserve.ts";
import type { ReservePanel } from "./model/reserve.ts";
import { controlsCard } from "./view/controls.ts";

export interface ControlsHost {
  states(): StatesLike;
  call(domain: string, service: string, data: Record<string, unknown>): void;
  now(): number;
  requestUpdate(): void;
  timeZone?(): string | undefined;
}

/** The fixed ids of the plan backend the two models read (the Energy Actions card's own constants), plus the sync package's two. */
export const FIXED_IDS: readonly string[] = [
  ...Object.values(HELPER_IDS),
  ...Object.values(PLAN_CONTROL_IDS),
  ...Object.values(BACKEND_SENSOR_IDS),
  ...Object.values(RESERVE_PANEL_IDS),
  RESERVE_RESULT_ID,
  RESERVE_SCRIPT_ID,
  DEFAULT_SYNC_STATE,
  DEFAULT_SYNC_AGE,
];

export interface Computed {
  overrides: OverridesPanel;
  reserve: ReservePanel;
}

export class ControlsCore {
  readonly host: ControlsHost;
  config: ControlsConfig | null = null;
  /** Calls the allow-list refused (a bug in a view would show here, never on the wire). */
  dropped = 0;
  /** The Cancel clicks of this page, so the next states can be read back against them. */
  readonly cancels: CancelLedger = {};
  /** The reserve panel's page state: what was typed, the lowering shown, the last request. A reload forgets it. */
  reserveUi: ReserveUi = emptyReserveUi();
  /** What the override script's last answer read when this page last sent one; undefined until then. */
  answerBefore: string | null | undefined = undefined;
  openOverrides = false;
  openReserve = false;

  constructor(host: ControlsHost) {
    this.host = host;
  }

  setConfig(raw: unknown): void {
    this.config = normaliseConfig(raw);
    this.reserveUi = emptyReserveUi();
    this.answerBefore = undefined;
  }

  /** The two panels' models now. */
  compute(): Computed | null {
    const cfg = this.config;
    if (!cfg) return null;
    const states = this.host.states();
    const nowMs = this.host.now();
    const timeZone = this.host.timeZone?.();
    return {
      overrides: buildOverridesPanel({ cfg, states, nowMs, timeZone, cancels: this.cancels, answerBefore: this.answerBefore }),
      reserve: buildReservePanel(cfg, states, nowMs, this.reserveUi),
    };
  }

  /** The only way out: judge the call, then send. */
  send(call: unknown): boolean {
    if (!isAllowedCall(call)) {
      this.dropped += 1;
      return false;
    }
    const c = call as { domain: string; service: string; data: Record<string, unknown> };
    this.host.call(c.domain, c.service, JSON.parse(JSON.stringify(c.data)) as Record<string, unknown>);
    return true;
  }

  private lastAnswer(): string | null {
    return stateText(this.host.states(), PLAN_CONTROL_IDS.last_result);
  }

  // ---- overrides ----

  /** Start `kind` with one of the choices the model offers NOW (a stale button that is no longer offered does nothing). */
  startOverride(kind: string, choiceId: string): void {
    const c = this.compute();
    const choice = c?.overrides.kinds.find((k) => k.kind === kind)?.choices.find((x) => x.id === choiceId);
    if (!c || !choice) return;
    this.answerBefore = this.host.states()[PLAN_CONTROL_IDS.last_result]?.state ?? null;
    noteCall(this.cancels, choice.call, this.lastAnswer());
    this.send(choice.call);
    this.host.requestUpdate();
  }

  /** Cancel `kind` with the call the model carries now (the safe direction: offered for an override that is on or held). */
  cancelOverride(kind: string): void {
    const c = this.compute();
    const call = c?.overrides.kinds.find((k) => k.kind === kind)?.cancel;
    if (!c || !call) return;
    this.answerBefore = this.host.states()[PLAN_CONTROL_IDS.last_result]?.state ?? null;
    noteCall(this.cancels, call, this.lastAnswer());
    this.send(call);
    this.host.requestUpdate();
  }

  // ---- your reserve (the model judges every press against the CURRENT states) ----

  typeReserve(text: string): void {
    this.reserveUi = typeDraft(this.reserveUi, text);
    this.host.requestUpdate();
  }

  setReserve(): void {
    const c = this.compute();
    if (!c) return;
    const p = pressSet(this.reserveUi, c.reserve.vm, this.host.now());
    this.reserveUi = p.ui;
    if (p.call) this.send(p.call);
    this.host.requestUpdate();
  }

  confirmReserve(): void {
    const c = this.compute();
    if (!c) return;
    const p = pressConfirm(this.reserveUi, c.reserve.vm, this.host.now());
    this.reserveUi = p.ui;
    if (p.call) this.send(p.call);
    this.host.requestUpdate();
  }

  keepReserve(): void {
    this.reserveUi = pressKeep(this.reserveUi);
    this.host.requestUpdate();
  }

  /** True while an override is on (its time left changes by the minute): the element ticks every 30 seconds then, and only then. */
  needsTick(): boolean {
    const c = this.compute();
    return !!c && c.overrides.running > 0;
  }

  toggle(panel: "overrides" | "reserve", open: boolean): void {
    if (panel === "overrides") this.openOverrides = open;
    else this.openReserve = open;
  }

  template(): TemplateResult | null {
    const cfg = this.config;
    const c = this.compute();
    if (!cfg || !c) return null;
    return controlsCard({
      cfg,
      overrides: c.overrides,
      reserve: c.reserve,
      openOverrides: this.openOverrides,
      openReserve: this.openReserve || c.reserve.autoOpen,
      onToggle: (panel, open) => this.toggle(panel, open),
      on: {
        start: (k, id) => this.startOverride(k, id),
        cancel: (k) => this.cancelOverride(k),
        typeReserve: (t) => this.typeReserve(t),
        setReserve: () => this.setReserve(),
        confirmReserve: () => this.confirmReserve(),
        keepReserve: () => this.keepReserve(),
      },
    });
  }

  /** Every entity the card reads, for the render gate. */
  ids(): string[] {
    const cfg = this.config;
    if (!cfg) return [];
    const ids = new Set<string>(FIXED_IDS);
    const add = (o: unknown): void => {
      if (typeof o === "string") ids.add(o);
      else if (typeof o === "object" && o !== null) for (const v of Object.values(o)) add(v);
    };
    add(cfg.plan);
    add(cfg.sources);
    return [...ids].filter((id) => /^[a-z_]+\.[a-z0-9_]+$/.test(id));
  }
}
