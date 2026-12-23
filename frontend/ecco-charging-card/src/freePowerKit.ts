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
import { freePowerDeck, heldPieces } from "../../ecco-session-kit/src/deck.ts";
import type { DeckText } from "../../ecco-session-kit/src/deck.ts";
import { kwText } from "../../ecco-session-kit/src/format.ts";
import { readFreePowerInputs } from "../../ecco-session-kit/src/read.ts";
import { freePowerPanel } from "../../ecco-session-kit/src/view/freePowerPanel.ts";
import type { SessionCall, SessionConfig, SessionExtraIds } from "../../ecco-session-kit/src/types.ts";
import type { SessionVM } from "../../ecco-session-kit/src/vm.ts";
import { COPY, T } from "./copy.ts";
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

/** Is the session held because the inverter is busy with it or its restore waits (as against a start that is merely held)? */
const inverterHold = (vm: SessionVM): boolean => vm.state === "held" && (vm.visual === "busy" || vm.visual === "deferred");

/**
 * A dated schedule is armed but its start is held (skip tonight, a failed start condition, an interlock). Nothing runs, yet the owner has a Free Power armed that may not start, so the
 * head may say so (at a low weight). An unarmed idle Free Power whose start is held has no such schedule and is not this.
 */
const armedHold = (vm: SessionVM): boolean => vm.state === "held" && !inverterHold(vm) && vm.schedule.banner === true;

/**
 * Is Free Power doing something or has it failed (scheduled, running, starting, ending, waiting for the inverter, ended for safety, failed, unreadable, armed with a held start)? A Free Power
 * that is idle and only has its start held (a start condition is not met, no schedule armed) is not: its panel says why, and it must not take the head from Gentle Charging (its Ready would
 * turn into Held on every held start).
 */
function engaged(vm: SessionVM): boolean {
  if (vm.state === "held") return inverterHold(vm) || armedHold(vm);
  return vm.state !== "idle";
}

/**
 * The words of a session whose own active flag is ON while the kit cannot show it as running (its restore waits for the inverter, the inverter is busy with it, another reading cannot be
 * read), and of the other held ones the kit's deck names badly. The kit's held and unreadable sentences say "Nothing is charging" and "Nothing will start", which is false while the flag is on
 * (the settings may still be in force and grid charging may go on): these say that Free Power is still on, with the MEASURED charging power or a dash, and never a requested number. Free Power
 * is named in every one of them. null: the kit's own deck sentence stands.
 *
 * `active` is the flag as read: true (on), false (off) or null (the flag itself cannot be read, for example when the dongle link drops during a session). With the flag unreadable it is NOT
 * known whether a session is running, so the card says exactly that and points at STOP GRID CHARGING; it must not say "Nothing will start". With the flag read as off and only another reading
 * missing (the arm switch, the operation flag), the kit's own sentence stands (the session is not running by its own flag).
 */
function heldWords(vm: SessionVM, active: boolean | null, measuredW: number | null): DeckText | null {
  const m = COPY.master;
  const kw = kwText(measuredW);
  const on = active === true;
  if (vm.state === "unknown") {
    if (active === null) return { headline: m.fpUnknownIfOn, detail: [m.fpUnknownIfOn1, m.fpUnreadableOn2] };
    return on ? { headline: T.fpOnUnreadable(kw), detail: [m.fpUnreadableOn1, m.fpUnreadableOn2] } : null;
  }
  if (vm.state !== "held") return null;
  if (vm.visual === "deferred") return on ? { headline: T.fpStillOnDeferred(kw), detail: [m.fpDeferredOn] } : { headline: m.fpEnding, detail: [m.fpDeferredOff] };
  if (vm.visual === "busy") return on ? { headline: T.fpOnBusy(kw), detail: [m.fpBusyOn] } : { headline: m.fpStarting, detail: [] };
  if (armedHold(vm)) return { headline: T.fpArmedHeld(vm.schedule.startText, heldPieces(vm).reason), detail: [] };
  return null;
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
   * sentence is the MEASURED charging power the card passes in (`ctx.measuredW`), never the staged number: a power that cannot be read, or whose telemetry is old, prints "--". Where the
   * kit's held and unreadable sentences would be untrue (Free Power's own flag is on, so its settings may still be in force), or do not name Free Power, the card's own words stand in
   * (`heldWords`). This reads only; it makes no call.
   */
  status(ctx: SlotContext): SlotStatus | null {
    const fp = sessionConfig(ctx).free_power;
    if (!fp) return null;
    const vm = this.controller(ctx).vm();
    if (vm === null) return null;
    const measuredW = ctx.measuredW ?? null;
    const deck = freePowerDeck(vm, { measuredW, timeZone: ctx.tz });
    // Free Power's own flag, read as the kit reads it: "on" while the kit cannot show a running session is the case the deck words get wrong
    const active = readFreePowerInputs(fp, ctx.states).active;
    const flag = active === true;
    const stillOn = flag && (vm.state === "held" || vm.state === "unknown");
    const words = heldWords(vm, active, measuredW);
    const detail = words ? (words.detail.length > 0 ? words.detail : deck.detail) : deck.detail;
    return { state: vm.state, headline: words?.headline ?? deck.headline, detail, engaged: engaged(vm), stillOn, armedHold: armedHold(vm) };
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
