// The reserve panel (Lit): your reserve, the reserve ECCO's plan uses, what the inverter's floor registers read, and ONE edit control that asks the guarded
// reserve script to change your reserve. Shown only when the card is configured with `plan.reserve_panel: true` (and `show_plan: true`); otherwise this
// file adds nothing to the card. Every value reaches the DOM through a Lit text binding, never innerHTML.
//
// What it can do: four handlers, no more (type in the number field, Set, Confirm, Keep). Each hands at most ONE prebuilt call (reserveActions.ts:
// `script.turn_on` on the guarded reserve script) to the callback the card gives; the card sends it only if it is exactly that call. Nothing here names a
// service, a helper to write, an inverter, a dongle or a TOU entity, and nothing reads or touches `hass`. A lowering needs the separate Confirm press.
// See reserveModel.ts for every wording and every decision; this file only draws it.
import { css, html, nothing } from "lit";
import type { TemplateResult } from "lit";
import type { StatesLike } from "./adapter.ts";
import { EFFECT_LINE, buildReserveVM, emptyReserveUi, pressConfirm, pressKeep, pressSet, typeDraft } from "./reserveModel.ts";
import type { Pressed, ReserveUi, ReserveVM } from "./reserveModel.ts";
import { RESERVE_SCRIPT_ID } from "./reserveActions.ts";
import type { ReserveServiceCall } from "./reserveActions.ts";
import type { EccoEnergyActionsCardConfig } from "../config";

interface Actions {
  type: (text: string) => void;
  set: () => void;
  confirm: () => void;
  keep: () => void;
}

// A short label and an icon for each state of the read-back: text AND icon, so nothing relies on colour alone. None of them says that the inverter
// holds or enforces anything.
const CHIP: Record<string, { label: string; icon: string }> = {
  MATCH: { label: "Registers match", icon: "mdi:equal" },
  BELOW: { label: "Registers below", icon: "mdi:arrow-down-bold-outline" },
  ABOVE: { label: "Registers above", icon: "mdi:arrow-up-bold-outline" },
  PENDING: { label: "Waiting", icon: "mdi:progress-clock" },
  UNREADABLE: { label: "Cannot be read", icon: "mdi:help-circle-outline" },
  UNAVAILABLE: { label: "Not available", icon: "mdi:help-circle-outline" },
};
export const RESERVE_CHIP_LABELS: readonly string[] = Object.values(CHIP).map((c) => c.label);

export function reserveView(vm: ReserveVM, a: Actions): TemplateResult {
  const e = vm.edit;
  const r = vm.readback;
  const req = vm.request;
  const res = vm.result;
  const chip = CHIP[r.status] ?? { label: "Not available", icon: "mdi:help-circle-outline" };
  return html`
      <div class="plan-block reserve-panel" data-block="reserve">
        <h3 class="plan-heading">Your reserve</h3>
        <p class="plan-reason reserve-effect" data-reserve-effect>${EFFECT_LINE}</p>
        <p class="plan-reason reserve-standing" data-reserve-standing role="note">${vm.standing}</p>
        <dl class="plan-figures reserve-figures">
          <div class="plan-figure ${vm.ownerKnown ? "" : "is-unknown"}" data-figure="reserve-own">
            <dt>Your reserve</dt>
            <dd><span class="plan-figure-value">${vm.ownerText}</span></dd>
          </div>
          <div class="plan-figure ${vm.planKnown ? "" : "is-unknown"}" data-figure="reserve-plan">
            <dt>Plan reserve now</dt>
            <dd><span class="plan-figure-value">${vm.planText}</span></dd>
          </div>
          <div class="plan-figure" data-figure="reserve-floor">
            <dt>Inverter floor registers</dt>
            <dd>
              <span class="plan-figure-value">${vm.floorText}</span>
              <span class="plan-chip reserve-chip" data-chip=${r.status} title="What the registers read, compared with the reserve. A register is not behaviour."><ha-icon icon=${chip.icon} aria-hidden="true"></ha-icon><span class="plan-chip-text">${chip.label}</span></span>
            </dd>
          </div>
        </dl>
        <p class="plan-reason reserve-readback" data-readback=${r.status} role="status">${r.headline}</p>
        <p class="plan-reason reserve-flag" data-readback-flag=${r.flagState}>${r.flagText}</p>
        ${r.reason ? html`<details class="plan-why"><summary>Why?</summary><p class="plan-reason" data-readback-reason>${r.reason}</p></details>` : nothing}
        <div class="reserve-edit" data-reserve-edit=${e.enabled ? "on" : "off"}>
          <div class="reserve-field">
            <span class="plan-note">Set your reserve (whole percent, ${e.lo} to ${e.hi})</span>
            <span class="reserve-row">
              <input class="reserve-input" type="number" inputmode="numeric" min=${e.lo} max=${e.hi} step="1" .value=${e.fieldText} ?disabled=${!e.enabled}
                aria-label=${"Your reserve in percent, " + e.lo + " to " + e.hi} data-reserve-input @input=${(ev: Event) => a.type((ev.target as HTMLInputElement).value)} />
              <button type="button" class="plan-control-btn reserve-btn" data-reserve-set ?disabled=${!e.enabled || e.setText === null} @click=${() => a.set()}>${e.setText ?? "Set"}</button>
            </span>
          </div>
          ${e.disabledWhy ? html`<p class="plan-reason" data-reserve-disabled role="note">${e.disabledWhy}</p>` : nothing}
          ${e.enabled && e.problem ? html`<p class="plan-reason" data-reserve-problem role="note">${e.problem}</p>` : nothing}
          ${e.enabled && e.confirm
            ? html`<div class="reserve-confirm" data-reserve-confirm role="alert">
                <p class="plan-reason reserve-confirm-text" data-reserve-confirm-text>${e.confirm.text}</p>
                <div class="plan-control-buttons">
                  <button type="button" class="plan-control-btn is-default reserve-btn" data-reserve-confirm-yes @click=${() => a.confirm()}>${e.confirm.confirmText}</button>
                  <button type="button" class="plan-control-btn reserve-btn" data-reserve-confirm-keep @click=${() => a.keep()}>${e.confirm.keepText}</button>
                </div>
              </div>`
            : nothing}
        </div>
        ${req.sentText && req.phase === "waiting" ? html`<p class="plan-reason" data-reserve-request="waiting" role="status">${req.sentText} Waiting for Home Assistant's answer.</p>` : nothing}
        ${req.sentText && req.phase === "no_answer" ? html`<p class="plan-reason reserve-warn" data-reserve-request="no_answer" role="status">${req.sentText} No answer after 30 seconds. Your reserve may or may not have changed: check the value above.</p>` : nothing}
        ${req.sentText && req.phase === "answered" && req.readback
          ? html`<p class="plan-reason reserve-answer" data-reserve-request="answered" data-readback-outcome=${req.readback.outcome} role="status">${req.sentText} ${res.lead} ${req.readback.text}</p>`
          : nothing}
        ${res.text ? html`<p class="plan-reason plan-result" data-reserve-result role="status">Last answer: ${res.text}</p>` : res.kind === "unavailable" ? nothing : html`<p class="plan-reason" data-reserve-result-none>${res.lead}</p>`}
      </div>
    `;
}

/** What the panel remembers: one cell for each card on a page (the card holds it, so two cards never share it); a reload forgets it. */
export interface ReserveCell {
  ui: ReserveUi;
}
export function newReserveCell(): ReserveCell {
  return { ui: emptyReserveUi() };
}

export type ReserveRenderer = (ctx: { config: EccoEnergyActionsCardConfig | undefined; states: StatesLike; nowMs: number }) => TemplateResult | typeof nothing;

/**
 * The renderer the card hands to the plan section. `nothing` unless the config has `plan.reserve_panel: true`. `send` receives the one call a press
 * builds (the card checks it against reserveActions.ts again and sends it); `refresh` asks the card to draw again after a press changes what the panel
 * remembers. A handler acts only on the page state it was drawn with: a press that comes after the state moved on does nothing.
 */
export function renderReservePanel(send: (call: ReserveServiceCall) => void, refresh: () => void, cell: ReserveCell): ReserveRenderer {
  return ({ config, states, nowMs }) => {
    if (config?.plan?.reserve_panel !== true) return nothing;
    const drawn = cell.ui;
    const vm = buildReserveVM({ states, ownerEntity: config.plan.reserve, scriptPresent: states[RESERVE_SCRIPT_ID] !== undefined, ui: drawn, nowMs });
    const apply = (p: Pressed): void => {
      cell.ui = p.ui;
      if (p.call) send(p.call);
      refresh();
    };
    return reserveView(vm, {
      type: (text) => {
        if (cell.ui !== drawn) return;
        cell.ui = typeDraft(cell.ui, text);
        refresh();
      },
      set: () => {
        if (cell.ui === drawn) apply(pressSet(drawn, vm, nowMs));
      },
      confirm: () => {
        if (cell.ui === drawn) apply(pressConfirm(drawn, vm, nowMs));
      },
      keep: () => {
        if (cell.ui !== drawn) return;
        cell.ui = pressKeep(cell.ui);
        refresh();
      },
    });
  };
}

export const reserveStyles = css`
  .reserve-panel {
    margin-top: 12px;
    min-width: 0;
  }
  .reserve-figures {
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  }
  .reserve-edit {
    margin-top: 8px;
    min-width: 0;
  }
  .reserve-field {
    display: block;
    min-width: 0;
  }
  .reserve-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 8px;
    margin-top: 4px;
  }
  .reserve-input {
    box-sizing: border-box;
    width: 96px;
    min-height: 44px;
    padding: 6px 10px;
    border-radius: 12px;
    border: 1px solid var(--eaa-border);
    background: transparent;
    color: inherit;
    font: inherit;
    font-weight: 600;
  }
  .reserve-input:focus-visible {
    outline: 2px solid var(--eaa-accent);
    outline-offset: 2px;
  }
  .reserve-input:disabled,
  .reserve-btn:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }
  .reserve-btn {
    min-height: 44px;
  }
  .reserve-confirm {
    margin-top: 6px;
    padding: 8px 10px;
    border-radius: 12px;
    border: 1px solid var(--eaa-warning);
  }
  .reserve-confirm-text,
  .reserve-warn,
  .reserve-flag[data-readback-flag="on"] {
    color: var(--eaa-warning);
  }
  .reserve-answer[data-readback-outcome="confirmed"] {
    color: var(--eaa-ok);
  }
  .reserve-answer[data-readback-outcome="not_confirmed"] {
    color: var(--eaa-fault);
  }
  .reserve-chip[data-chip="MATCH"] {
    color: var(--eaa-ok);
  }
  .reserve-chip[data-chip="BELOW"],
  .reserve-chip[data-chip="ABOVE"],
  .reserve-chip[data-chip="PENDING"] {
    color: var(--eaa-warning);
  }
  .reserve-chip[data-chip="UNREADABLE"],
  .reserve-chip[data-chip="UNAVAILABLE"] {
    color: var(--eaa-text-muted);
    border-style: dashed;
  }
`;
