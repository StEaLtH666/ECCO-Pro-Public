// The Exporting card without Lit: configuration in, a template out. The Lit element (ecco-exporting-card.ts) only wires `hass`, the timers and the
// theme attributes to this class, so everything the card DOES (which state it is in, which controls it offers, which calls it sends, when it opens)
// is tested in node with a fake host.
import { afterTap, foldMode } from "../../ecco-design/src/phonefold.ts";
import { toNumber } from "../../ecco-energy-actions-card/src/utils/format.ts";
import { PLAN_CONTROL_IDS } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { SessionController } from "../../ecco-session-kit/src/controller.ts";
import type { ControllerHost } from "../../ecco-session-kit/src/controller.ts";
import type { Scheduler } from "../../ecco-session-kit/src/confirm.ts";
import type { SessionVM } from "../../ecco-session-kit/src/vm.ts";
import type { TemplateResult } from "lit";
import { configIds, gateIdsOf, normaliseConfig } from "./config.ts";
import { SLOT_COUNT, touSlotIds } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import { slotBlock } from "./model/slotMargin.ts";
import { askedPowerW, limitsGiven, limitsHold, readLimits } from "./model/limits.ts";
import type { ExportingConfig } from "./config.ts";
import { FOLD, SCRIPT_REFUSALS } from "./copy.ts";
import { exportFold } from "./model/fold.ts";
import { buildExportView } from "./model/exportVm.ts";
import type { ExportView } from "./model/exportVm.ts";
import { EFFECTIVE_RESERVE_ID, EXPORT_HOLD_ID, reserveView, startPrecheck } from "./model/reserve.ts";
import { exportingCard, notConfigured } from "./view/exporting.ts";
import type { ExportingProps } from "./view/exporting.ts";

export interface Computed {
  vm: SessionVM;
  view: ExportView;
  open: boolean;
}

export class ExportingCore {
  readonly host: ControllerHost;
  config: ExportingConfig | null = null;
  ctl: SessionController | null = null;
  /** What the owner tapped on the expander (null: follow the card's own rule). */
  userOpen: boolean | null = null;
  /** HA7: the card's own width in CSS px, or null when it is not known (the element sets this; a test replaces it). Under 600 px, with `phone_fold: true`, the export controls fold. */
  widthPx: () => number | null = () => null;
  /** HA7: the person's tap on the fold heading, for this page view only (no storage, no entity, no helper, no call). */
  foldUser: boolean | null = null;
  private readonly scheduler: Scheduler | undefined;

  constructor(host: ControllerHost, scheduler?: Scheduler) {
    this.host = host;
    this.scheduler = scheduler;
  }

  setConfig(raw: unknown): void {
    const cfg = normaliseConfig(raw);
    this.ctl?.dispose();
    this.config = cfg;
    this.userOpen = null;
    this.foldUser = null;
    const s = cfg.sources ?? {};
    this.ctl = new SessionController({
      kind: "dump",
      config: () => ({ dump_to_grid: cfg.dump_to_grid, free_power: cfg.free_power }),
      extra: () => ({ start_inhibit: s.start_inhibit, request_ack: s.request_ack, plan_export_hold: EXPORT_HOLD_ID, gentle: cfg.gentle, gates: gateIdsOf(cfg) }),
      host: this.host,
      options: (states, now) => {
        // the guarded start script refuses a stop level below the reserve, or one of them unreadable: the card says so first
        const ctl = this.ctl;
        const stopId = cfg.dump_to_grid.stop_soc;
        const stop = ctl ? ctl.staged.value("stop_soc", toNumber(states[stopId]?.state), now) : toNumber(states[stopId]?.state);
        const pre = startPrecheck(reserveView(states).pct, stop);
        if (pre !== null) return { startBlock: pre };
        // the export limits (only the sources the card was given): not readable, not set, invalid, or the asked power above the permitted export, the proven level, the cap or the ceiling.
        // The card only holds Start back: the dongle and the Home Assistant gate stay the real limits.
        if (limitsGiven(s)) {
          const powerId = cfg.dump_to_grid.export_power;
          const asked = askedPowerW(ctl?.staged.get("power", now), toNumber(states[powerId]?.state));
          const held = limitsHold(readLimits(states, s), asked, "start");
          if (held !== null) return { startBlock: held };
        }
        // UI5: the dongle also refuses an export that would run into a charging slot of the inverter (the card needs the dongle's name to read the six slots)
        const durId = cfg.dump_to_grid.duration;
        const dur = ctl ? ctl.staged.value("duration", toNumber(states[durId]?.state), now) : toNumber(states[durId]?.state);
        return { startBlock: slotBlock(states, cfg.device, now, this.host.timeZone?.(), dur) };
      },
      // the same limits judge Arm schedule: a scheduled power above what the cap, the proven level or the permitted export allow is held back before the second tap, and the schedule gate's own
      // answer (unreadable, a recovery open, the power above its cap) holds it too
      scheduleBlock: (states, now) => {
        if (!limitsGiven(s)) return null;
        const sched = cfg.dump_to_grid.schedule;
        if (!sched) return null;
        const ctl = this.ctl;
        const asked = askedPowerW(ctl?.staged.get("schedule_power", now), toNumber(states[sched.power]?.state));
        return limitsHold(readLimits(states, s), asked, "schedule");
      },
      scriptRefusal: (code) => SCRIPT_REFUSALS[code] ?? null,
      scriptResultId: () => PLAN_CONTROL_IDS.last_result,
      scheduler: this.scheduler,
    });
  }

  /** Every entity the card reads (for the render gate). */
  ids(): string[] {
    if (!this.config) return [];
    const slots: string[] = [];
    if (this.config.device) {
      for (let n = 1; n <= SLOT_COUNT; n += 1) {
        const s = touSlotIds(this.config.device, n);
        slots.push(s.time, s.charge);
      }
    }
    return configIds(this.config, [EFFECTIVE_RESERVE_ID, EXPORT_HOLD_ID, PLAN_CONTROL_IDS.last_result, ...slots]);
  }

  compute(): Computed | null {
    if (!this.config || !this.ctl) return null;
    const vm = this.ctl.vm();
    if (vm === null) return null;
    const view = buildExportView(this.config, this.host.states(), vm);
    const pinned = this.config.open === true ? true : this.config.open === false ? false : null;
    // the dongle's answer to the Start this page sent stays in sight: a refusal consumes the arm, so the card would otherwise close on it
    const answer = this.ctl.io().attempt.phase;
    const attemptShown = answer === "refused" || answer === "waiting" || answer === "no_answer";
    const open = view.forcedOpen ? true : pinned ?? this.userOpen ?? (view.autoOpen || attemptShown);
    return { vm, view, open };
  }

  toggle(): void {
    const c = this.compute();
    if (!c || c.view.forcedOpen) return;
    this.userOpen = !c.open;
    this.host.requestUpdate();
  }

  /** HA7: the export controls folded on a phone, or null (drawn exactly as before: not opted in, not a phone, or the card is closed and has no body). */
  fold(c: Computed): ExportingProps["fold"] {
    const cfg = this.config;
    if (!cfg || !this.ctl || cfg.phone_fold !== true || !c.open) return null;
    const f = exportFold(c.view, c.vm, this.ctl.io());
    const mode = foldMode({ enabled: true, widthPx: this.widthPx(), forced: f.forced, userOpen: this.foldUser });
    if (mode === "plain") return null;
    return {
      head: { id: "export", mode, title: FOLD.title, hint: FOLD.hint, status: f.status },
      onToggle: () => {
        this.foldUser = afterTap(this.foldUser, mode);
        this.host.requestUpdate();
      },
    };
  }

  template(): TemplateResult {
    const cfg = this.config;
    const c = this.compute();
    if (!cfg || !this.ctl || !c) return notConfigured();
    return exportingCard({ cfg, view: c.view, vm: c.vm, io: this.ctl.io(), open: c.open, onToggle: () => this.toggle(), fold: this.fold(c) });
  }

  /** True while a live second counter is on screen or a confirmation is waiting: the element ticks once a second then, and only then. */
  needsTick(): boolean {
    const c = this.compute();
    return !!c && (c.vm.state === "running" || c.vm.state === "planned" || c.vm.schedule.banner);
  }

  dispose(): void {
    this.ctl?.dispose();
  }
}

