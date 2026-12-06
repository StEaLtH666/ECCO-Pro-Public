// The Gentle charging block of the plan section (Lit): the Auto/Manual selector, the current, the target battery level, the finish time and
// the plain sentence that says what ECCO is doing. Shown only when the Gentle helper entities exist (the package is installed), appended to
// the guarded controls; with none of them the section is exactly what it was.
// Every control hands ONE prebuilt helper write (gentleAuto.ts) to the callback the card gives; the card checks it against the allow-list again
// before it sends it. Nothing here starts a charge, presses a button or writes an inverter entity. Every value reaches the DOM through a Lit
// binding, never innerHTML. Pure view: the view model (gentleAuto.ts) decides what is shown.
import { css, html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { GENTLE_MODES, gentleCurrentCall, gentleCurrentOptions, gentleFinishCall, gentleModeCall, gentleTargetCall } from "./gentleAuto.ts";
import type { GentleServiceCall, GentleVM } from "./gentleAuto.ts";

type Send = (call: GentleServiceCall) => void;

const valueOf = (e?: Event): string => {
  const t = e?.target as { value?: unknown } | null | undefined;
  return typeof t?.value === "string" ? t.value : "";
};

export function gentleView(vm: GentleVM, send: Send): TemplateResult {
  const auto = vm.mode === "Auto";
  return html`
    <div class="plan-controls plan-gentle" data-block="gentle">
      <div class="plan-controls-head">
        <h3 class="plan-heading">Gentle charging</h3>
      </div>
      <div class="plan-control" data-gentle-row="mode">
        <span class="plan-setting-label">Mode</span>
        <div class="plan-control-buttons">
          ${GENTLE_MODES.map(
            (m) => html`<button type="button" class="plan-control-btn ${vm.mode === m ? "is-default" : ""}" data-gentle-mode=${m}
              aria-pressed=${vm.mode === m ? "true" : "false"} aria-label=${"Gentle charging mode: " + m}
              @click=${() => {
                const c = gentleModeCall(m);
                if (c) send(c);
              }}>${m}</button>`,
          )}
        </div>
        ${vm.modeReadable ? nothing : html`<p class="plan-reason" data-gentle-mode-note>The mode cannot be read, so ECCO treats it as Manual.</p>`}
      </div>
      <div class="plan-control plan-gentle-fields" data-gentle-row="fields">
        ${auto
          ? html`<div class="plan-gentle-field" data-gentle-field="current">
              <span class="plan-setting-label">Current</span>
              <span class="plan-setting-value" data-gentle-auto-current>${vm.autoCurrent !== null ? vm.autoCurrent + " A, chosen by ECCO (read only)" : "waiting for measurements"}</span>
            </div>`
          : html`<label class="plan-gentle-field" data-gentle-field="current">
              <span class="plan-setting-label">Current</span>
              <select class="plan-gentle-input" data-gentle-input="current" aria-label="Gentle charging current in amps"
                @change=${(e: Event) => {
                  const c = gentleCurrentCall(valueOf(e));
                  if (c) send(c);
                }}>
                ${vm.manualCurrent === null ? html`<option value="" selected disabled>not set</option>` : nothing}
                ${gentleCurrentOptions().map((a) => html`<option value=${String(a)} ?selected=${a === vm.manualCurrent}>${a} A</option>`)}
              </select>
            </label>`}
        <label class="plan-gentle-field" data-gentle-field="target">
          <span class="plan-setting-label">Target battery level</span>
          <input class="plan-gentle-input" type="number" inputmode="numeric" min="0" max="100" step="1" data-gentle-input="target"
            aria-label="Gentle charging target battery level in percent (0 means not set)" .value=${vm.targetSoc === null ? "" : String(vm.targetSoc)}
            @change=${(e: Event) => {
              const c = gentleTargetCall(valueOf(e));
              if (c) send(c);
            }} />
          <span class="plan-note">% (0 means not set)</span>
        </label>
        <label class="plan-gentle-field" data-gentle-field="finish">
          <span class="plan-setting-label">Finish by</span>
          <input class="plan-gentle-input" type="time" data-gentle-input="finish" aria-label="Gentle charging finish time" .value=${vm.finishTime ?? ""}
            @change=${(e: Event) => {
              const c = gentleFinishCall(valueOf(e));
              if (c) send(c);
            }} />
        </label>
      </div>
      <p class="plan-reason plan-gentle-status" data-gentle-status role="status">${vm.status}</p>
      <p class="plan-reason" data-gentle-note>These settings only choose what the guarded Gentle charge start asks for. They do not start a charge. The target and the finish time are used when the inverter schedule has no grid charge window running now.</p>
    </div>
  `;
}

export const gentleStyles = css`
  .plan-gentle {
    border-top: 1px solid var(--eaa-border);
    padding-top: 6px;
  }
  .plan-gentle-fields {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 16px;
    align-items: flex-end;
  }
  .plan-gentle-field {
    display: flex;
    flex-wrap: wrap;
    gap: 2px 8px;
    align-items: center;
    min-width: 0;
  }
  .plan-gentle-input {
    min-height: 40px;
    min-width: 72px;
    padding: 4px 8px;
    border-radius: 8px;
    border: 1px solid var(--eaa-border);
    background: transparent;
    color: inherit;
    font: inherit;
  }
  .plan-gentle-input:focus-visible {
    outline: 2px solid var(--eaa-accent);
    outline-offset: 2px;
  }
  .plan-gentle-status {
    font-weight: 600;
    color: inherit;
  }
`;
