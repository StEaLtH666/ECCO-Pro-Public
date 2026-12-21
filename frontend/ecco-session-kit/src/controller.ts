// The controller of one master card's session panel (no Lit, no DOM): the page state and the handlers that the legacy Energy Actions card
// keeps in its element (`_mode`/`_dumpMode`, `_confirmEndRestore` and its timer, the `_pending*` numbers, `_toggleArm`, `_commitNumber`,
// `_handleEndRestoreClick`, `_pressDumpStart`, `_handleScheduleStartChange`, `_commitScheduleNumber`), re-hosted so that a card is only a
// thin Lit wrapper and the whole behaviour is tested in node with a fake `call`.
//
// EVERY call the controller emits is built by calls.ts and judged by `isSessionCall` against the configured ids first; a call that fails
// the check is dropped and counted (`dropped`), never sent.
import { armCall, endCall, isSessionCall, scheduleArm, scheduleCancel, scheduleSetNumber, scheduleSetStart, setNumberCall, startCall } from "./calls.ts";
import { createConfirm } from "./confirm.ts";
import type { ConfirmWindow, Scheduler } from "./confirm.ts";
import { entityState, readGentleFlags, readStartGates, siblingVisualState } from "./read.ts";
import { AttemptTracker } from "./refusal.ts";
import type { AttemptResult } from "./refusal.ts";
import { stagedValues } from "./staged.ts";
import type { StagedKey, StagedValues } from "./staged.ts";
import { fromDatetimeLocal, readPlanHold, readStartInhibit, sessionVM } from "./vm.ts";
import type { SessionOptions, SessionVM } from "./vm.ts";
import type { SessionCall, SessionConfig, SessionExtraIds, SessionKind, StatesLike } from "./types.ts";

export type Mode = "now" | "later";

/** What the view needs from the controller: values to draw and handlers to attach. Nothing here builds a call. */
export interface PanelIO {
  mode: Mode;
  /** True while a first tap on End and restore waits for its second. */
  confirming: boolean;
  /** The dongle's (or the guarded script's) answer to the Start this page sent. */
  attempt: AttemptResult;
  setMode(mode: Mode): void;
  arm(): void;
  start(): void;
  /** The End and restore tap: the first arms the window, the second inside it sends. */
  tapEnd(): void;
  /** A slider is being dragged: show it now, send nothing. */
  preview(key: StagedKey, value: number): void;
  /** A slider was released: stage it and write it. */
  commit(key: StagedKey, value: number): void;
  /** The datetime-local input changed (raw "YYYY-MM-DDTHH:MM"). */
  setScheduleStart(raw: string): void;
  armSchedule(): void;
  cancelSchedule(): void;
}

export interface ControllerHost {
  states(): StatesLike;
  /** Send one service call. The controller has already judged it. */
  call(domain: string, service: string, data: Record<string, unknown>): void;
  now(): number;
  requestUpdate(): void;
  /** hass.config.time_zone; absent reads the browser's zone like the legacy card. */
  timeZone?(): string | undefined;
}

export interface ControllerInit {
  kind: SessionKind;
  config(): SessionConfig;
  extra?(): SessionExtraIds | undefined;
  host: ControllerHost;
  /** Per-card options computed from the states (the Exporting card's plan hold and its reserve pre-check). */
  options?(states: StatesLike, nowMs: number): Partial<SessionOptions>;
  /** A sentence for a refusal code of the card's guarded script (Dump to Grid start). */
  scriptRefusal?(code: string): string | null;
  /** The id of the guarded script's last-result text, read for its refusal after a Start. */
  scriptResultId?(): string | undefined;
  scheduler?: Scheduler;
}

export class SessionController {
  readonly kind: SessionKind;
  readonly confirm: ConfirmWindow;
  readonly staged: StagedValues;
  readonly attempt: AttemptTracker;
  mode: Mode = "now";
  /** Calls refused by the allow-list (a bug in a view would show here, never on the wire). */
  dropped = 0;
  private readonly init: ControllerInit;

  constructor(init: ControllerInit) {
    this.init = init;
    this.kind = init.kind;
    this.confirm = createConfirm(undefined, init.scheduler);
    this.confirm.onChange = () => init.host.requestUpdate();
    this.staged = stagedValues();
    this.attempt = new AttemptTracker(init.kind, init.scriptRefusal);
  }

  dispose(): void {
    this.confirm.dispose();
  }

  /** The one way out: judge the call against the configured ids, then send. */
  send(call: SessionCall | null): boolean {
    if (call === null) return false;
    if (!isSessionCall(call, this.init.config())) {
      this.dropped += 1;
      return false;
    }
    this.init.host.call(call.domain, call.service, { ...call.data });
    return true;
  }

  private reads(states: StatesLike): { ack: string | null; script: string | null } {
    const extra = this.init.extra?.();
    return { ack: entityState(states, extra?.request_ack) ?? null, script: entityState(states, this.init.scriptResultId?.()) ?? null };
  }

  /** The view model now. Also reconciles the staged numbers with their entities and drops stale page state (the legacy willUpdate). */
  vm(): SessionVM | null {
    const cfg = this.init.config();
    const block = this.kind === "dump" ? cfg.dump_to_grid : cfg.free_power;
    if (!block) return null;
    const states = this.init.host.states();
    const now = this.init.host.now();
    const extra = this.init.extra?.();
    this.reconcile(states, now);
    const own: SessionOptions = {
      timeZone: this.init.host.timeZone?.(),
      staged: this.staged,
      gentle: readGentleFlags(extra?.gentle, states),
      startInhibit: readStartInhibit(states, extra?.start_inhibit),
      planHold: this.kind === "dump" ? readPlanHold(states, extra?.plan_export_hold) : undefined,
      gates: readStartGates(extra?.gates, states),
    };
    const vm = sessionVM(this.kind, block, this.kind === "free_power" ? cfg.schedule : undefined, states, siblingVisualState(this.kind, cfg, states), now, { ...own, ...this.init.options?.(states, now) });
    this.confirm.observe(vm.visual);
    // The dongle's answer to a Start stays on screen while the feature is idle or armed again (a refusal consumes the arm, so the card goes
    // armed -> ready at the very moment the refusal arrives). It is dropped once the feature is doing anything else.
    if (this.attempt.pending && vm.visual !== "ready" && vm.visual !== "armed") this.attempt.reset();
    return vm;
  }

  private reconcile(states: StatesLike, now: number): void {
    const cfg = this.init.config();
    const raw = (id: string | undefined): string | undefined => (id ? states[id]?.state : undefined);
    const fp = cfg.free_power;
    const dump = cfg.dump_to_grid;
    const sched = this.kind === "dump" ? dump?.schedule : cfg.schedule;
    if (this.kind === "free_power") {
      this.staged.reconcileAll({ power: raw(fp?.max_charge_power), duration: raw(fp?.duration) }, now);
    } else {
      this.staged.reconcileAll({ power: raw(dump?.export_power), stop_soc: raw(dump?.stop_soc), duration: raw(dump?.duration) }, now);
    }
    if (sched) {
      this.staged.reconcileAll({ schedule_power: raw(sched.power), schedule_duration: raw(sched.duration), schedule_stop_soc: raw((sched as { stop_soc?: string }).stop_soc) }, now);
    }
  }

  /** The handlers and the values the view draws. */
  io(): PanelIO {
    const host = this.init.host;
    const cfg = (): SessionConfig => this.init.config();
    const states = host.states();
    const { ack, script } = this.reads(states);
    const ctl = this;
    return {
      mode: this.mode,
      confirming: this.confirm.confirming,
      attempt: this.attempt.result(ack, script, host.now()),
      setMode(mode: Mode) {
        ctl.mode = mode;
        ctl.confirm.reset();
        host.requestUpdate();
      },
      arm() {
        const vm = ctl.vm();
        const block = ctl.kind === "dump" ? cfg().dump_to_grid : cfg().free_power;
        if (!vm || !block || !vm.canArm) return;
        ctl.attempt.reset();
        ctl.send(armCall(block.write_enable, vm.armed));
      },
      start() {
        const vm = ctl.vm();
        if (!vm || !vm.canStart) return;
        const r = ctl.reads(host.states());
        ctl.attempt.begin(r.ack, r.script, host.now());
        ctl.send(startCall(ctl.kind, cfg()));
        host.requestUpdate();
      },
      tapEnd() {
        const vm = ctl.vm();
        if (!vm || !vm.canEnd) return;
        if (ctl.confirm.press() === "confirmed") ctl.send(endCall(ctl.kind, cfg()));
        host.requestUpdate();
      },
      preview(key: StagedKey, value: number) {
        if (Number.isFinite(value)) {
          ctl.staged.set(key, value, host.now());
          host.requestUpdate();
        }
      },
      commit(key: StagedKey, value: number) {
        if (!Number.isFinite(value)) return;
        const c = cfg();
        const fp = c.free_power;
        const dump = c.dump_to_grid;
        const sched = ctl.kind === "dump" ? dump?.schedule : c.schedule;
        let call: SessionCall | null = null;
        if (key === "power") call = setNumberCall((ctl.kind === "dump" ? dump?.export_power : fp?.max_charge_power) ?? "", value);
        else if (key === "duration") call = setNumberCall((ctl.kind === "dump" ? dump?.duration : fp?.duration) ?? "", value);
        else if (key === "stop_soc") call = ctl.kind === "dump" ? setNumberCall(dump?.stop_soc ?? "", value) : null;
        else if (key === "schedule_power") call = sched ? scheduleSetNumber(sched.power, value) : null;
        else if (key === "schedule_duration") call = sched ? scheduleSetNumber(sched.duration, value) : null;
        else if (key === "schedule_stop_soc") call = ctl.kind === "dump" && dump?.schedule ? scheduleSetNumber(dump.schedule.stop_soc, value) : null;
        if (call === null) return;
        ctl.staged.set(key, value, host.now());
        ctl.send(call);
        host.requestUpdate();
      },
      setScheduleStart(raw: string) {
        const stamp = fromDatetimeLocal(raw);
        const c = cfg();
        const sched = ctl.kind === "dump" ? c.dump_to_grid?.schedule : c.schedule;
        if (stamp === null || !sched) return;
        ctl.send(scheduleSetStart(sched.start, stamp));
      },
      armSchedule() {
        const vm = ctl.vm();
        const c = cfg();
        const sched = ctl.kind === "dump" ? c.dump_to_grid?.schedule : c.schedule;
        if (!vm || !sched || !vm.schedule.canArm) return;
        ctl.send(scheduleArm(sched.armed));
      },
      cancelSchedule() {
        const c = cfg();
        const sched = ctl.kind === "dump" ? c.dump_to_grid?.schedule : c.schedule;
        if (!sched) return;
        ctl.send(scheduleCancel(sched.cancel));
      },
    };
  }
}
