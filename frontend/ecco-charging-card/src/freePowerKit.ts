// The Free Power slot of the master view, plugged in by the session kit (UI_SPEC 3.3.3 and 3.3.6; phase 2, lane UI3). The card holds NO
// Free Power logic: the state model, the guarded calls, the two-tap End and restore, the staged numbers and the refusal words all come
// from `ecco-session-kit`, which re-hosts the Energy Actions card's own classifiers. This file is only the adapter between the card's
// slot contract (slot.ts) and the kit's SessionController, so the kit's panel draws in the master body.
//
// Every call the panel can make is built by the kit and judged by the kit's own `isSessionCall` twice: once by the controller before it
// asks the card to send, and once by the card's allow-list (`isCall`), which allows a slot call only in the master and full views.
import { nothing } from "lit";
import { SessionController } from "../../ecco-session-kit/src/controller.ts";
import { isSessionCall } from "../../ecco-session-kit/src/calls.ts";
import { freePowerDeck } from "../../ecco-session-kit/src/deck.ts";
import { freePowerPanel } from "../../ecco-session-kit/src/view/freePowerPanel.ts";
import type { SessionCall, SessionConfig, SessionExtraIds } from "../../ecco-session-kit/src/types.ts";
import type { SessionVM } from "../../ecco-session-kit/src/vm.ts";
import type { FreePowerSlot, SlotContext, SlotStatus } from "./slot.ts";

/** What the slot reads from the card's configuration (the Energy Actions card's own blocks, emitted once by the dashboard generator). */
interface KitConfig {
  free_power?: SessionConfig["free_power"];
  schedule?: SessionConfig["schedule"];
  /** `gates` (UI5): the start conditions of the Ready badge; configured by the dashboard builder, never defaulted (a site without them is judged exactly as before). */
  sources?: { start_inhibit?: string; request_ack?: string; gentle?: SessionExtraIds["gentle"]; gates?: SessionExtraIds["gates"] };
}

const kitConfig = (ctx: SlotContext): KitConfig => ctx.config as unknown as KitConfig;
const sessionConfig = (ctx: SlotContext): SessionConfig => {
  const c = kitConfig(ctx);
  return { ...(c.free_power ? { free_power: c.free_power } : {}), ...(c.schedule ? { schedule: c.schedule } : {}) };
};

/** The states in which the master opens by itself (UI_SPEC 4.4: armed, scheduled, running, starting, ending, failed, held). */
const OPEN_STATES: readonly string[] = ["planned", "running", "held", "needs_you", "stopped", "unknown"];

/** The two states in which the kit's panel draws nothing at all (no control, no word): the card says them in words instead (`status`), and the empty box is not drawn. */
const PANEL_EMPTY_STATES: readonly string[] = ["needs_you", "unknown"];

/**
 * Is Free Power doing something or has it failed (scheduled, running, starting, ending, waiting for the inverter, ended for safety, failed, unreadable)? A Free Power that is idle and only has
 * its start held (a start condition is not met) is not: its panel says why, and it must not take the head from Gentle Charging (its Ready would turn into Held on every held start).
 */
function engaged(vm: SessionVM): boolean {
  if (vm.state === "held") return vm.visual === "busy" || vm.visual === "deferred";
  return vm.state !== "idle";
}

export class FreePowerKitSlot implements FreePowerSlot {
  private ctl: SessionController | null = null;
  private last: SlotContext | null = null;
  private cfgRef: unknown = null;
  private host: { requestUpdate(): void } = { requestUpdate: () => undefined };

  /** The card tells the slot how to ask for a repaint (a confirmation window closing, a staged number settling). */
  bind(host: { requestUpdate(): void }): void {
    this.host = host;
  }

  dispose(): void {
    this.ctl?.dispose();
    this.ctl = null;
  }

  private controller(ctx: SlotContext): SessionController {
    this.last = ctx;
    if (this.ctl && this.cfgRef === ctx.config) return this.ctl;
    this.ctl?.dispose();
    this.cfgRef = ctx.config;
    this.ctl = new SessionController({
      kind: "free_power",
      config: () => (this.last ? sessionConfig(this.last) : {}),
      extra: () => {
        const s = this.last ? kitConfig(this.last).sources : undefined;
        return {
          ...(s?.start_inhibit ? { start_inhibit: s.start_inhibit } : {}),
          ...(s?.request_ack ? { request_ack: s.request_ack } : {}),
          ...(s?.gentle ? { gentle: s.gentle } : {}),
          ...(s?.gates ? { gates: s.gates } : {}),
        };
      },
      host: {
        states: () => this.last?.states ?? {},
        call: (domain, service, data) => {
          this.last?.send({ domain, service, data });
        },
        now: () => this.last?.nowMs ?? Date.now(),
        requestUpdate: () => this.host.requestUpdate(),
        timeZone: () => this.last?.tz,
      },
    });
    return this.ctl;
  }

  /**
   * The panel, or nothing when the card is not configured for Free Power (the master then shows only its Gentle content). A failed or unreadable session draws nothing either: the kit's
   * panel is an empty box there (no control, no word; End and restore is offered for a running session only), so the card's own words stand in its place and the box is not drawn.
   */
  render(ctx: SlotContext): unknown {
    if (!sessionConfig(ctx).free_power) return nothing;
    const ctl = this.controller(ctx);
    const vm = ctl.vm();
    if (vm === null) return nothing;
    if (PANEL_EMPTY_STATES.includes(vm.state)) return nothing;
    return freePowerPanel(vm, ctl.io());
  }

  /**
   * The session in words, for the master head and the states the panel draws nothing for: the kit's own deck (`freePowerDeck`) over its own view model. The power in the running
   * sentence is the MEASURED charging power the card passes in (`ctx.measuredW`), never the staged number: a power that cannot be read, or whose telemetry is old, prints "--". This reads
   * only; it makes no call.
   */
  status(ctx: SlotContext): SlotStatus | null {
    if (!sessionConfig(ctx).free_power) return null;
    const vm = this.controller(ctx).vm();
    if (vm === null) return null;
    const deck = freePowerDeck(vm, { measuredW: ctx.measuredW ?? null, timeZone: ctx.tz });
    return { state: vm.state, headline: deck.headline, detail: deck.detail, engaged: engaged(vm) };
  }

  /** The kit's own allow-list, against the configured ids. A call the kit did not build for these ids is not allowed. */
  isCall(call: unknown): boolean {
    if (!this.last) return false;
    return isSessionCall(call as SessionCall, sessionConfig(this.last));
  }

  /**
   * UI5 (owner item 7): can Free Power really start now? The master head says Ready only when it can. null when the card is not configured for Free Power (the Gentle state alone
   * decides). `why` is the first reason in plain words when it cannot.
   */
  startability(ctx: SlotContext): { ready: boolean; why: string | null } | null {
    if (!sessionConfig(ctx).free_power) return null;
    const vm = this.controller(ctx).vm();
    if (vm === null) return { ready: false, why: null };
    return { ready: vm.startable, why: vm.startable ? null : vm.startOffWhy ?? vm.holdReasons[0] ?? null };
  }

  wantsOpen(ctx: SlotContext): boolean {
    if (!sessionConfig(ctx).free_power) return false;
    const vm = this.controller(ctx).vm();
    return vm !== null && (OPEN_STATES.includes(vm.state) || vm.schedule.banner === true);
  }
}
