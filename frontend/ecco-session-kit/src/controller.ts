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
import { STAGED_TTL_MS, stagedValues } from "./staged.ts";
import type { StagedKey, StagedValues } from "./staged.ts";
import { PANEL } from "./copy.ts";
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
  /**
   * The Arm schedule tap. The FIRST tap sends nothing: it opens a window and the panel says back what will be armed (start, power, length and stop level). A SECOND tap inside
   * the window, with every one of those values unchanged, sends the arm. Any change of a value, a state change or a time-out drops the first tap. (The legacy card armed on the
   * first tap: the one declared difference of the schedule in test/parity.test.ts.)
   */
  armSchedule(): void;
  /** True while a first tap on Arm schedule waits for its second. */
  armScheduleConfirming: boolean;
  /** Why Arm schedule is held right now (a value to be armed cannot be read, or the card's own hold), in plain words, or null. */
  scheduleHold: string | null;
  /** Cancel is one tap and is never held back. */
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
  /**
   * A reason this card holds the schedule's Arm (the Exporting card's export limits), in plain words with no full stop, or null for none. Judged on every view and again at each
   * tap. It can only hold an arm back, never allow one the kit would refuse.
   */
  scheduleBlock?(states: StatesLike, nowMs: number): string | null;
}

export class SessionController {
  readonly kind: SessionKind;
  readonly confirm: ConfirmWindow;
  /** The second tap of Arm schedule (the same 4 second window as End and restore). */
  readonly armConfirm: ConfirmWindow;
  readonly staged: StagedValues;
  readonly attempt: AttemptTracker;
  mode: Mode = "now";
  /** Calls refused by the allow-list (a bug in a view would show here, never on the wire). */
  dropped = 0;
  private readonly init: ControllerInit;
  /** Why Arm schedule is held as of the last view model (see `scheduleHold` of the PanelIO). */
  private scheduleHoldNow: string | null = null;
  /** The start time the owner chose and Home Assistant has not echoed yet (a start time is not staged like the sliders): Arm schedule waits for the echo or the staged time limit. */
  private pendingStart: { stamp: string; atMs: number } | null = null;

  constructor(init: ControllerInit) {
    this.init = init;
    this.kind = init.kind;
    this.confirm = createConfirm(undefined, init.scheduler);
    this.confirm.onChange = () => init.host.requestUpdate();
    this.armConfirm = createConfirm(undefined, init.scheduler);
    this.armConfirm.onChange = () => init.host.requestUpdate();
    this.staged = stagedValues();
    this.attempt = new AttemptTracker(init.kind, init.scriptRefusal);
  }

  dispose(): void {
    this.confirm.dispose();
    this.armConfirm.dispose();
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
    // A first tap on Arm schedule is only good for the exact values it was shown: any change of one (or of the state, or of a hold) drops it.
    this.scheduleHoldNow = this.scheduleHoldFor(vm, states, now);
    this.armConfirm.observe(this.armSignature(vm, this.scheduleHoldNow));
    // The dongle's answer to a Start stays on screen while the feature is idle or armed again (a refusal consumes the arm, so the card goes
    // armed -> ready at the very moment the refusal arrives). It is dropped once the feature is doing anything else.
    if (this.attempt.pending && vm.visual !== "ready" && vm.visual !== "armed") this.attempt.reset();
    return vm;
  }

  /** Why the schedule cannot be armed even though the kit would allow it: a value that would be armed cannot be read, or the card's own hold. null for none. Only ever stricter. */
  private scheduleHoldFor(vm: SessionVM, states: StatesLike, now: number): string | null {
    const s = vm.schedule;
    if (!s.configured || !s.canArm) return null;
    if (s.startMs === null || s.powerW === null || s.durationMin === null || (this.kind === "dump" && s.stopSoc === null)) return PANEL.scheduleValueUnreadable;
    // A value the owner just chose is still on its way to Home Assistant: the line under the button reads the helpers, so what it says would not be what gets armed. Wait for the echo
    // (or the staged time limit: the kit never keeps a number the system does not hold).
    if (s.fields.some((f) => f.value !== f.entityValue) || this.startSaving(states, now)) return PANEL.scheduleChangeSaving;
    return this.init.scheduleBlock?.(states, now) ?? null;
  }

  /** True while a start time that was sent has not been echoed by the start helper (and the time limit has not passed). Drops the record once it has. */
  private startSaving(states: StatesLike, now: number): boolean {
    const p = this.pendingStart;
    if (p === null) return false;
    const c = this.init.config();
    const sched = this.kind === "dump" ? c.dump_to_grid?.schedule : c.schedule;
    const held = sched ? entityState(states, sched.start) : undefined;
    if (now - p.atMs > STAGED_TTL_MS || (held !== undefined && sameStamp(held, p.stamp))) {
      this.pendingStart = null;
      return false;
    }
    return true;
  }

  /** Everything the second tap must find unchanged: what the helpers hold, what the sliders show, the state, whether it can be armed and any hold. */
  private armSignature(vm: SessionVM, hold: string | null): string {
    const s = vm.schedule;
    return JSON.stringify([vm.kind, vm.state, vm.display, s.configured, s.armedRaw, s.locked, s.canArm, s.startMs, s.powerW, s.durationMin, s.stopSoc, s.fields.map((f) => [f.key, f.value, f.entityValue]), hold]);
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
      armScheduleConfirming: this.armConfirm.confirming,
      scheduleHold: this.scheduleHoldNow,
      attempt: this.attempt.result(ack, script, host.now()),
      setMode(mode: Mode) {
        ctl.mode = mode;
        ctl.confirm.reset();
        ctl.armConfirm.reset();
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
        if (ctl.send(scheduleSetStart(sched.start, stamp))) ctl.pendingStart = { stamp, atMs: host.now() };
        host.requestUpdate();
      },
      armSchedule() {
        // vm() judges the page now: it drops a first tap whose values changed since it was made, so the press below can only confirm what was shown.
        const vm = ctl.vm();
        const c = cfg();
        const sched = ctl.kind === "dump" ? c.dump_to_grid?.schedule : c.schedule;
        if (!vm || !sched || !vm.schedule.canArm || ctl.scheduleHoldNow !== null) {
          ctl.armConfirm.reset();
          return;
        }
        if (ctl.armConfirm.press() === "confirmed") ctl.send(scheduleArm(sched.armed));
        host.requestUpdate();
      },
      cancelSchedule() {
        // never slowed, never held: one tap sends the cancel (and drops a first tap on Arm schedule that may be waiting)
        ctl.armConfirm.reset();
        const c = cfg();
        const sched = ctl.kind === "dump" ? c.dump_to_grid?.schedule : c.schedule;
        if (!sched) return;
        ctl.send(scheduleCancel(sched.cancel));
      },
    };
  }
}

/** Two start times as the helper writes them ("2026-12-13 12:00:00") or the picker ("2026-12-13T12:00"): the same minute and second, whichever way each is written. */
function sameStamp(a: string, b: string): boolean {
  const norm = (t: string): string | null => {
    const m = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/.exec(t.trim());
    return m ? `${m[1]} ${m[2]}:${m[3]}:${m[4] ?? "00"}` : null;
  };
  const x = norm(a);
  return x !== null && x === norm(b);
}
