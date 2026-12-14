// The Dump to Grid panel (UI_SPEC 3.4.1): the controls of the master Exporting card. Same shape as the Free Power panel, plus the stop
// level (a slider with the read-only reserve mark) and nothing that writes the reserve. The Exporting card hands in two things the kit does
// not own: the reserve mark (its figure and words) and a slot that is drawn right under the stop-level slider (the amber "the reserve is
// not a guaranteed emergency reserve" panel).
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { CAPTIONS, LABELS } from "../copy.ts";
import { durText, kwText, pctText } from "../format.ts";
import type { PanelIO } from "../controller.ts";
import type { SessionVM } from "../vm.ts";
import { armStartRow, attemptNotice, durationField, endRow, heldNotice, laterPanel, modeSeg, scheduleBanner, sliderField, trackPct } from "./parts.ts";

export interface DumpPanelSlots {
  /** The planning reserve in percent (null when it cannot be read: no mark is drawn), and the words printed under the track. */
  reserve?: { pct: number | null; text: string | null; plainText?: string | null } | null;
  /** Drawn right under the stop-level slider. */
  afterStop?: TemplateResult | typeof nothing;
  /** The sentence of a schedule banner (the card owns the Dump wording). */
  bannerLine: (vm: SessionVM) => string;
}

export function dumpPanel(vm: SessionVM, io: PanelIO, slots: DumpPanelSlots): TemplateResult {
  if (vm.state === "running") return html`<div class="ecco-panel-stack" data-panel="dump" data-state="running">${endRow(vm, io)}</div>`;
  if (vm.state === "needs_you" || vm.state === "unknown") return html`<div class="ecco-panel-stack" data-panel="dump" data-state=${vm.state}></div>`;
  if (vm.state === "held") {
    return html`
      <div class="ecco-panel-stack" data-panel="dump" data-state="held">
        ${heldNotice(vm)} ${scheduleBanner(vm, io, slots.bannerLine)} ${attemptNotice(io)}
        ${vm.armed ? armStartRow(vm, io, { arm: LABELS.armDump }) : nothing}
      </div>
    `;
  }
  const hasSchedule = vm.schedule.configured;
  const later = hasSchedule && io.mode === "later";
  const power = vm.fields.find((f) => f.key === "power");
  const stop = vm.fields.find((f) => f.key === "stop_soc");
  const duration = vm.fields.find((f) => f.key === "duration");
  const reserve = slots.reserve ?? null;
  const markFor = (min: number, max: number): { pct: number; text: string } | null =>
    reserve && reserve.pct !== null && reserve.pct >= min && reserve.pct <= max ? { pct: trackPct(reserve.pct, min, max), text: reserve.text ?? "" } : null;

  /** No mark to point at (the reserve cannot be read, or lies outside the slider): say so in words instead of drawing nothing. */
  const noMarkNote = (min: number, max: number): string | null => (markFor(min, max) === null && reserve?.plainText ? reserve.plainText : null);

  const nowPanel = html`
    <div class="ecco-panel-stack" data-panel="now">
      ${power ? sliderField({ field: power, label: LABELS.exportPower, format: kwText, tag: LABELS.setByYou, io }) : nothing}
      ${stop ? sliderField({ field: stop, label: LABELS.stopLevel, format: pctText, tag: LABELS.setByYou, mark: markFor(stop.min, stop.max), note: noMarkNote(stop.min, stop.max), io }) : nothing}
      ${slots.afterStop ?? nothing}
      ${duration ? durationField(duration, LABELS.duration, durText, io) : nothing}
      ${armStartRow(vm, io, { arm: LABELS.armDump })}
    </div>
  `;
  const labels: Record<string, string> = { schedule_power: LABELS.scheduledExportPower, schedule_stop_soc: LABELS.scheduledStopLevel, schedule_duration: LABELS.scheduledDuration };
  const laterFields = vm.schedule.fields.map((f) => {
    const label = labels[f.key] ?? "";
    if (f.key === "schedule_duration") return durationField(f, label, durText, io);
    if (f.key === "schedule_stop_soc") return sliderField({ field: f, label, format: pctText, tag: LABELS.setByYou, mark: markFor(f.min, f.max), note: noMarkNote(f.min, f.max), io });
    return sliderField({ field: f, label, format: kwText, tag: LABELS.setByYou, io });
  });
  return html`
    <div class="ecco-panel-stack" data-panel="dump" data-state=${vm.state}>
      ${scheduleBanner(vm, io, slots.bannerLine)} ${attemptNotice(io)}
      ${hasSchedule ? modeSeg(io) : nothing}
      ${later ? laterPanel(vm, io, { blurb: CAPTIONS.scheduleDump, fields: laterFields }) : nowPanel}
      <p class="ecco-panel-note">${CAPTIONS.settingsSaved}</p>
    </div>
  `;
}
