// The Exporting card without Lit: configuration in, a template out. The Lit element (ecco-exporting-card.ts) only wires `hass`, the timers and the
// theme attributes to this class, so everything the card DOES (which state it is in, which controls it offers, which calls it sends, when it opens)
// is tested in node with a fake host.
import { toNumber } from "../../ecco-energy-actions-card/src/utils/format.ts";
import { PLAN_CONTROL_IDS } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { SessionController } from "../../ecco-session-kit/src/controller.ts";
import type { ControllerHost } from "../../ecco-session-kit/src/controller.ts";
import type { Scheduler } from "../../ecco-session-kit/src/confirm.ts";
import type { SessionVM } from "../../ecco-session-kit/src/vm.ts";
import type { TemplateResult } from "lit";
import { configIds, normaliseConfig } from "./config.ts";
import type { ExportingConfig } from "./config.ts";
import { SCRIPT_REFUSALS } from "./copy.ts";
import { buildExportView } from "./model/exportVm.ts";
import type { ExportView } from "./model/exportVm.ts";
import { EFFECTIVE_RESERVE_ID, EXPORT_HOLD_ID, reserveView, startPrecheck } from "./model/reserve.ts";
import { exportingCard, notConfigured } from "./view/exporting.ts";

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
    const s = cfg.sources ?? {};
    this.ctl = new SessionController({
      kind: "dump",
      config: () => ({ dump_to_grid: cfg.dump_to_grid, free_power: cfg.free_power }),
      extra: () => ({ start_inhibit: s.start_inhibit, request_ack: s.request_ack, plan_export_hold: EXPORT_HOLD_ID, gentle: cfg.gentle }),
      host: this.host,
      options: (states, now) => {
        // the guarded start script refuses a stop level below the reserve, or one of them unreadable: the card says so first
        const ctl = this.ctl;
        const stopId = cfg.dump_to_grid.stop_soc;
        const stop = ctl ? ctl.staged.value("stop_soc", toNumber(states[stopId]?.state), now) : toNumber(states[stopId]?.state);
        return { startBlock: startPrecheck(reserveView(states).pct, stop) };
      },
      scriptRefusal: (code) => SCRIPT_REFUSALS[code] ?? null,
      scriptResultId: () => PLAN_CONTROL_IDS.last_result,
      scheduler: this.scheduler,
    });
  }

  /** Every entity the card reads (for the render gate). */
  ids(): string[] {
    return this.config ? configIds(this.config, [EFFECTIVE_RESERVE_ID, EXPORT_HOLD_ID, PLAN_CONTROL_IDS.last_result]) : [];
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

  template(): TemplateResult {
    const cfg = this.config;
    const c = this.compute();
    if (!cfg || !this.ctl || !c) return notConfigured();
    return exportingCard({ cfg, view: c.view, vm: c.vm, io: this.ctl.io(), open: c.open, onToggle: () => this.toggle() });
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

