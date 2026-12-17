// The Free Power panel (UI_SPEC 3.3.6): the controls of the master Charging card. New markup on the v0.2 components, driven only by the
// session view model and the PanelIO; it draws no recovery control (Production shows the state line and a pointer, never Arm Recovery,
// Force Restore Original, Accept Current State or Retry End and Restore).
//
//   idle, scheduled, stopped   Now or Later (when the schedule helpers exist), the fields, Arm and Start now
//   held, needs you, unknown   the held notice (or nothing); a Disarm while armed; no staging fields, no Start
//   running                    End and restore settings (tap again to confirm)
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { CAPTIONS, FREE_POWER_DECK, LABELS } from "../copy.ts";
import { durText, fill, kwText } from "../format.ts";
import type { PanelIO } from "../controller.ts";
import type { SessionVM } from "../vm.ts";
import { armStartRow, attemptNotice, durationField, endRow, heldNotice, laterPanel, modeSeg, scheduleBanner, sliderField } from "./parts.ts";

const bannerLine = (vm: SessionVM): string => fill(FREE_POWER_DECK.plannedHeadline, { when: vm.schedule.startText, kw: kwText(vm.schedule.powerW), dur: durText(vm.schedule.durationMin) });

export function freePowerPanel(vm: SessionVM, io: PanelIO): TemplateResult {
  if (vm.state === "running") return html`<div class="ecco-panel-stack" data-panel="free-power" data-state="running">${endRow(vm, io)}</div>`;
  if (vm.state === "needs_you" || vm.state === "unknown") return html`<div class="ecco-panel-stack" data-panel="free-power" data-state=${vm.state}></div>`;
  if (vm.state === "held") {
    return html`
      <div class="ecco-panel-stack" data-panel="free-power" data-state="held">
        ${heldNotice(vm)} ${scheduleBanner(vm, io, bannerLine)} ${attemptNotice(io)}
        ${vm.armed ? armStartRow(vm, io, { arm: LABELS.armFreePower }) : nothing}
      </div>
    `;
  }
  const hasSchedule = vm.schedule.configured;
  const later = hasSchedule && io.mode === "later";
  const [power, duration] = vm.fields;
  const nowPanel = html`
    <div class="ecco-panel-stack" data-panel="now">
      ${power ? sliderField({ field: power, label: LABELS.maxChargePower, format: kwText, tag: LABELS.setByYou, io }) : nothing}
      ${duration ? durationField(duration, LABELS.duration, durText, io) : nothing}
      ${armStartRow(vm, io, { arm: LABELS.armFreePower })}
    </div>
  `;
  const labels: Record<string, string> = { schedule_power: LABELS.scheduledPower, schedule_duration: LABELS.scheduledDuration };
  const laterFields = vm.schedule.fields.map((f) =>
    f.key === "schedule_duration"
      ? durationField(f, labels[f.key] ?? LABELS.duration, durText, io)
      : sliderField({ field: f, label: labels[f.key] ?? "", format: kwText, tag: LABELS.setByYou, io }),
  );
  return html`
    <div class="ecco-panel-stack" data-panel="free-power" data-state=${vm.state}>
      ${scheduleBanner(vm, io, bannerLine)} ${attemptNotice(io)}
      ${hasSchedule ? modeSeg(io) : nothing}
      ${later ? laterPanel(vm, io, { blurb: CAPTIONS.scheduleFreePower, fields: laterFields }) : nowPanel}
      <p class="ecco-panel-note">${CAPTIONS.settingsSaved}</p>
    </div>
  `;
}
