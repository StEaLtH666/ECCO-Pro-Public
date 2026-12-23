// The five views of the card (Lit): tonight, gentle, master, settings, full. Pure view over a ViewCtx: the model decides what is shown, the
// element owns the state (the open flags, the staged sheet) and the sending of calls. Nothing here reads an entity or builds a call that
// the model did not build; every handler goes through ctx.on, and the element checks every call against the allow-list.
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { foldTpl } from "../../../ecco-design/src/phonefold.ts";
import type { FoldHead } from "../../../ecco-design/src/phonefold.ts";
import { GENTLE_MODES, gentleCurrentCall, gentleCurrentOptions, gentleFinishCall, gentleModeCall, gentleTargetCall } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import type { GentleServiceCall, GentleVM } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import type { CardConfig } from "../config.ts";
import { COPY } from "../copy.ts";
import type { CardModel } from "../model/card.ts";
import { freePowerPowerNote, masterHead, safeSentence } from "../model/gentleHero.ts";
import type { MasterHead } from "../model/gentleHero.ts";
import type { FreePowerSlot, SlotStatus } from "../slot.ts";
import { SETTINGS_ROWS, chipsTpl, costTpl, gaugeTpl, iconTpl, inUseTpl, meterTpl, metricTpl, pillTpl, railTpl, ringTpl, spriteTpl, toneClass, whyTpl } from "./parts.ts";

export interface SheetState {
  open: boolean;
  target: string;
  finish: string;
  error: string | null;
}

export interface ViewHandlers {
  navigate(path: string): void;
  openSheet(): void;
  closeSheet(): void;
  setSheetTarget(v: string): void;
  setSheetFinish(v: string): void;
  saveSheet(): void;
  skip(): void;
  toggleMaster(): void;
  /** One helper write of the settings view. */
  setting(call: GentleServiceCall | null): void;
  /** UI5: show the inverter's slot editor (scroll to it on this page, else open the settings page). Never a write. */
  schedule(): void;
}

export interface ViewCtx {
  cfg: CardConfig;
  model: CardModel;
  sheet: SheetState;
  masterOpen: boolean;
  on: ViewHandlers;
  slot: FreePowerSlot | null;
  /** The slot's own rendering, made by the element (it holds hass); null without a slot. */
  slotContent: unknown;
  /** UI5: can Free Power really start now (the slot's own answer)? null: no slot, or it cannot say. The master head says Ready only when this or Gentle Charging can start. */
  slotReady?: boolean | null;
  /** The Free Power session in words (the slot's own `status`): the master head and the body say a running, scheduled or failed session from this. null: no slot, or it cannot say. */
  slotStatus?: SlotStatus | null;
  /** The card's width class from its container: the gauge size. */
  gaugeSize: number;
  /** True while the scene shell draws the gauge on the plate (data-scene-gauge="on"): the dock then draws none and the number stays in the title. */
  sceneGauge?: boolean;
  /** HA7: the WHY panel folded on a phone (the heading with its status line, the panel under it only while open or held). Absent or null: the panel is drawn exactly as it always was. */
  fold?: { head: FoldHead; onToggle: () => void } | null;
}

// ---- frames ---------------------------------------------------------------------------------------------------------------------------

function frame(ctx: ViewCtx, accent: string, live: boolean, kind: string, inner: TemplateResult): TemplateResult {
  const hero = ctx.model.hero;
  if (ctx.cfg.surface !== "flat") {
    return html`<section class="ecco-dock ecco-scope ${accent} ${live ? "ecco-dock--live" : ""}" data-view=${kind} data-state=${hero.state}>${spriteTpl()}${inner}</section>`;
  }
  return html`<ha-card class="ecco-card ecco-scope ${accent}" data-view=${kind} data-state=${hero.state}>${spriteTpl()}${inner}</ha-card>`;
}

const accentOf = (ctx: ViewCtx): string => (ctx.model.hero.tone === "alert" ? "ecco-t-alert" : "ecco-a-gentle");

function head(ctx: ViewCtx, eyebrow: string, title: string): TemplateResult {
  const hero = ctx.model.hero;
  return html`<header class="ecco-dock__head">
    <span class="ecco-icon-badge ecco-icon-badge--tint">${iconTpl(hero.state === "stopped" || hero.state === "fault" ? "alert" : "moon")}</span>
    <div class="ecco-dock__titles"><span class="ecco-eyebrow">${eyebrow}</span><h3 class="ecco-dock__title" data-headline>${title}</h3></div>
    ${pillTpl(hero)}
  </header>`;
}

function link(ctx: ViewCtx, label: string, path: string | null, kind: string): TemplateResult | typeof nothing {
  if (!path) return nothing; // no path in the configuration: no dead button
  return html`<a class="ecco-btn ecco-btn--tonal" href=${path} data-link=${kind} @click=${(e: Event) => {
    e.preventDefault();
    ctx.on.navigate(path);
  }}>${label}</a>`;
}

// ---- the parts the Gentle screen shares with the full view -------------------------------------------------------------------------------

function detailTpl(ctx: ViewCtx): TemplateResult {
  const hero = ctx.model.hero;
  return html`
    ${hero.detail ? html`<p class="ecco-dock__text" data-detail style="margin:0 0 8px">${hero.detail}</p>` : nothing}
    ${hero.note ? html`<div class="ecco-held" data-note>${iconTpl("info")}<span>${hero.note}</span></div>` : nothing}
    ${hero.refusal ? html`<div class="ecco-refuse" data-refusal>${iconTpl("alert")}<span>${hero.refusal}</span></div>` : nothing}
  `;
}

function sheetTpl(ctx: ViewCtx): TemplateResult | typeof nothing {
  if (!ctx.sheet.open) return nothing;
  const s = ctx.sheet;
  return html`<div class="ecco-timebox" data-sheet>
    <label class="ecco-field"><span class="ecco-field__k">${COPY.controls.manualTarget}</span>
      <input class="ecco-input" type="number" min="0" max="100" step="1" inputmode="numeric" data-sheet-target .value=${s.target} @input=${(e: Event) => ctx.on.setSheetTarget((e.target as HTMLInputElement).value)} />
    </label>
    <label class="ecco-field"><span class="ecco-field__k">${COPY.controls.manualFinish}</span>
      <input class="ecco-input" type="time" data-sheet-finish .value=${s.finish} @input=${(e: Event) => ctx.on.setSheetFinish((e.target as HTMLInputElement).value)} />
    </label>
    <p class="ecco-ctl__note" data-sheet-note>${COPY.controls.manualSheetNote}</p>
    <p class="ecco-ctl__note" data-sheet-edits>${ctx.model.change.words}</p>
    ${s.error ? html`<div class="ecco-refuse" data-sheet-error>${iconTpl("alert")}<span>${s.error}</span></div>` : nothing}
    <div class="ecco-ctl"><button class="ecco-btn ecco-btn--primary" type="button" data-sheet-save @click=${() => ctx.on.saveSheet()}>${COPY.controls.save}</button>
      <button class="ecco-btn" type="button" data-sheet-cancel @click=${() => ctx.on.closeSheet()}>${COPY.controls.cancelEdit}</button></div>
  </div>`;
}

function controlsTpl(ctx: ViewCtx, withPointer: boolean): TemplateResult {
  const m = ctx.model;
  const change = m.change;
  const skip = m.skip;
  const settingsPath = ctx.cfg.settings_path;
  const showChange = ["planned", "planned_not_ready", "skipped", "held_off", "no_plan", "off", "target_reached", "window_over"].includes(m.hero.state);
  return html`<div class="ecco-ctl" data-controls>
    ${showChange
      ? change.kind === "edit"
        ? html`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="edit" aria-expanded=${ctx.sheet.open ? "true" : "false"} @click=${() => (ctx.sheet.open ? ctx.on.closeSheet() : ctx.on.openSheet())}>${change.label}</button>`
        : settingsPath
          ? html`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="navigate" @click=${() => ctx.on.navigate(settingsPath)}>${change.label}</button>`
          : html`<p class="ecco-ctl__note" data-change-target="text">${change.label}</p>`
      : nothing}
    ${skip.offered ? html`<button class="ecco-btn" type="button" data-skip=${skip.mode} ?disabled=${skip.mode === "blocked"} @click=${() => ctx.on.skip()}>${skip.label}</button>` : nothing}
    ${skip.reason ? html`<p class="ecco-ctl__note" data-skip-reason>${skip.reason}</p>` : nothing}
    ${skip.offered && skip.mode !== "blocked" && m.hero.state !== "skipped" ? html`<p class="ecco-ctl__note" data-skip-note>${COPY.controls.skipNote}</p>` : nothing}
    ${withPointer ? html`<p class="ecco-ctl__note" data-pointer>${COPY.controls.stopPointer} ${COPY.controls.settingsNote}</p>` : nothing}
  </div>
  ${sheetTpl(ctx)}`;
}

/** The planned-state controls of the Home dock: Change target as a link (the edit sheet lives on the Gentle screen) and Skip tonight. */
function tonightControls(ctx: ViewCtx): TemplateResult | typeof nothing {
  const m = ctx.model;
  const state = m.hero.state;
  const showChange = ["planned", "planned_not_ready", "skipped", "held_off", "no_plan", "off"].includes(state);
  const path = m.change.kind === "edit" ? ctx.cfg.gentle_path : ctx.cfg.settings_path;
  const skip = m.skip;
  if (!showChange && !skip.offered) return nothing;
  return html`<div class="ecco-ctl" data-controls>
    ${showChange && path ? html`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="navigate" @click=${() => ctx.on.navigate(path)}>${m.change.label}</button>` : nothing}
    ${skip.offered ? html`<button class="ecco-btn" type="button" data-skip=${skip.mode} ?disabled=${skip.mode === "blocked"} @click=${() => ctx.on.skip()}>${skip.label}</button>` : nothing}
    ${skip.reason ? html`<p class="ecco-ctl__note" data-skip-reason>${skip.reason}</p>` : nothing}
  </div>`;
}

/**
 * HA7: the same body with the WHY panel and the cost block behind one phone heading. Only those two parts move into the fold: the running charge (the gauge, the figures, the chips, the window rail),
 * the strip's note and every control stay where they were. The unfolded body below is left exactly as it was (a card that is not a phone card never reaches this function).
 */
function gentleBodyFolded(ctx: ViewCtx, fold: NonNullable<ViewCtx["fold"]>): TemplateResult {
  const hero = ctx.model.hero;
  const gaugeHere = ctx.cfg.gauge === "dock" && ctx.sceneGauge !== true;
  return html`
    ${detailTpl(ctx)}
    <div class="gentle-top" data-gentle-top>
      ${gaugeHere ? gaugeTpl(hero.gauge, ctx.gaugeSize, hero.headline) : nothing}
      <div class="ecco-metrics ecco-metrics--3 gentle-figures" data-figures>
        ${metricTpl(hero.figures.power, "power")}${metricTpl(hero.figures.finish, "finish")}${metricTpl(hero.figures.target, "target")}
      </div>
    </div>
    ${chipsTpl(hero.chips)}
    ${hero.rail ? railTpl(hero.rail, true) : nothing}
    ${foldTpl(html, nothing, fold.head, html`${inUseTpl(hero.inUse)}${hero.why.visible ? whyTpl(hero.why) : nothing}${hero.cost ? costTpl(hero.cost) : nothing}`, fold.onToggle)}
    ${meterTpl(hero.meter)}
    ${controlsTpl(ctx, true)}
  `;
}

/** The Gentle hero without its frame: gauge, three large figures, chips, rail, why box, meter, controls. */
function gentleBody(ctx: ViewCtx): TemplateResult {
  if (ctx.fold) return gentleBodyFolded(ctx, ctx.fold);
  const hero = ctx.model.hero;
  const gaugeHere = ctx.cfg.gauge === "dock" && ctx.sceneGauge !== true;
  return html`
    ${detailTpl(ctx)}
    <div class="gentle-top" data-gentle-top>
      ${gaugeHere ? gaugeTpl(hero.gauge, ctx.gaugeSize, hero.headline) : nothing}
      <div class="ecco-metrics ecco-metrics--3 gentle-figures" data-figures>
        ${metricTpl(hero.figures.power, "power")}${metricTpl(hero.figures.finish, "finish")}${metricTpl(hero.figures.target, "target")}
      </div>
    </div>
    ${chipsTpl(hero.chips)}
    ${hero.rail ? railTpl(hero.rail, true) : nothing}
    ${inUseTpl(hero.inUse)}
    ${hero.why.visible ? whyTpl(hero.why) : nothing}
    ${hero.cost ? costTpl(hero.cost) : nothing}
    ${meterTpl(hero.meter)}
    ${controlsTpl(ctx, true)}
  `;
}

// ---- views ----------------------------------------------------------------------------------------------------------------------------

export function gentleView(ctx: ViewCtx): TemplateResult {
  const hero = ctx.model.hero;
  return frame(ctx, accentOf(ctx), hero.live, "gentle", html`${head(ctx, COPY.eyebrowGentle, hero.headline)}${gentleBody(ctx)}`);
}

/** The Home dock says tonight's plan or the running charge in its figure, rail and why: the detail sentence would only repeat them. */
const SAYS_IT_ALL: readonly string[] = ["planned", "charging", "reduced"];

export function tonightView(ctx: ViewCtx): TemplateResult {
  const hero = ctx.model.hero;
  const t = hero.tonight;
  const why = [hero.why.layer1, hero.why.layer2[0]].filter(Boolean).slice(0, 2).join(" ");
  return frame(
    ctx,
    accentOf(ctx),
    hero.live,
    "tonight",
    html`${head(ctx, COPY.eyebrowTonight, hero.tonightHeadline)}
      ${hero.note ? html`<div class="ecco-held" data-note>${iconTpl("info")}<span>${hero.note}</span></div>` : nothing}
      <div class="tonight-row" data-tonight-row>
        ${ringTpl(hero.gauge)}
        <div class="tonight-fig ${t.na ? "ecco-metric--na" : ""}" data-tonight-fig aria-label=${`${t.label}: ${t.text}`}>
          <span class="ecco-metric__label">${t.label}</span>
          <span class="ecco-metric__value tonight-value">${t.estimate ? html`<span class="ecco-value" data-state="estimate"><span class="ecco-value__n">${t.text.replace(/^~/, "")}</span></span>` : t.text}</span>
          <span class="ecco-metric__sub">${t.sub}</span>
          ${t.estimate ? html`<span class="ecco-kind">${COPY.kind.estimate}</span>` : nothing}
        </div>
      </div>
      ${hero.rail ? railTpl(hero.rail, false, false) : nothing}
      ${hero.detail && !SAYS_IT_ALL.includes(hero.state) ? html`<p class="ecco-dock__text" data-detail style="margin:0 0 8px">${hero.detail}</p>` : nothing}
      ${hero.why.visible && why ? html`<p class="ecco-dock__text" data-why-short style="margin:0 0 8px">${why}</p>` : nothing}
      ${chipsTpl(hero.chips.filter((c) => !c.text.startsWith("Window ")))}
      ${tonightControls(ctx)}
      ${link(ctx, COPY.controls.openGentle, ctx.cfg.gentle_path, "open-gentle")}`,
  );
}

/**
 * The Free Power session in words, under the Gentle line: what the kit's panel draws nothing for (a failed or unreadable session) and what its panel does not say (the settings go
 * back at the end). When Free Power speaks in the head its headline is already there, so only the detail follows; when Gentle Charging keeps the head (a recovery of its own, say) the
 * headline is the first line here, so that a failed Free Power is never only in a closed head. A held session says why in the panel's own notice, so nothing is added for it, except
 * when Free Power's own flag is on (`stillOn`): its settings may still be in force and charging may go on, which the notice does not say. Nothing here is a control: the panel's own
 * buttons stay where they were.
 */
function freePowerBlock(ctx: ViewCtx, head: MasterHead): TemplateResult | typeof nothing {
  const st = ctx.slotStatus;
  if (!st || !st.engaged || (st.state === "held" && !st.stillOn)) return nothing;
  const note = head.source === "free_power" ? null : freePowerPowerNote(st, ctx.model.inputs.chargeW);
  const lines = [...(head.source === "free_power" ? [] : [st.headline]), ...st.detail, ...(note ? [note] : [])];
  if (lines.length === 0) return nothing;
  return html`<div class="ecco-field" data-fp-status data-fp-state=${st.state}><div class="ecco-field__row"><span class="ecco-field__k">${COPY.master.freePowerSlot}</span></div>
      ${lines.map((l) => html`<span class="ecco-field__v" style="font-size:var(--ecco-fs-sm)" data-fp-line>${l}</span>`)}</div>`;
}

function masterBody(ctx: ViewCtx, head: MasterHead): TemplateResult {
  const hero = ctx.model.hero;
  return html`<div class="ecco-field" data-gentle-row><div class="ecco-field__row"><span class="ecco-field__k">${COPY.eyebrowGentle}</span></div>
      <span class="ecco-field__v" style="font-size:var(--ecco-fs-sm)" data-summary>${hero.master.sub}</span></div>
    ${freePowerBlock(ctx, head)}
    <div class="ecco-master__slot" data-slot="free-power" data-slot-state=${ctx.slot ? "provided" : "empty"}>${ctx.slot ? ctx.slotContent : nothing}</div>
    ${hero.refusal ? html`<div class="ecco-refuse" data-refusal>${iconTpl("alert")}<span>${hero.refusal}</span></div>` : nothing}`;
}

/**
 * The word of the master head's pill (UI5, owner item 7). The hero says Ready only when Gentle Charging really would start tonight; when Free Power can really start, the Free Power
 * panel's own answer upgrades a Standby or Not ready to Ready. Held, Running and Needs you are never changed, and a Free Power that cannot start never turns a Ready into anything.
 */
export function masterPillWord(ctx: ViewCtx): string {
  const pill = ctx.model.hero.master.pill;
  if (ctx.slotReady === true && (pill === COPY.master.pillStandby || pill === COPY.master.pillNotReady)) return COPY.master.pillReady;
  return pill;
}

/**
 * What the master head shows (headline, line, pill): Gentle Charging as ever, or the Free Power session when it is running, scheduled or failed and deserves the head more (see
 * `masterHead`). When Gentle keeps the head its pill word goes through the Ready rule above, exactly as before; a Free Power head carries its own pill word (Running, Needs you,
 * Unavailable, ...), which no Ready rule may change. Reads only the model and the slot's status.
 */
export function masterHeadOf(ctx: ViewCtx): MasterHead {
  const head = masterHead(ctx.model.hero, ctx.slotStatus ?? null, ctx.model.inputs.chargeW);
  return head.source === "gentle" ? { ...head, pill: masterPillWord(ctx) } : head;
}

export function masterView(ctx: ViewCtx): TemplateResult {
  const hero = ctx.model.hero;
  const head = masterHeadOf(ctx);
  const open = ctx.masterOpen;
  const tone = head.tone === "alert" || head.tone === "warn" ? toneClass(head.tone) : head.live ? "ecco-a-gentle ecco-pill--live" : "ecco-a-free";
  const inner = html`<div class="ecco-master__head">
      <span class="ecco-icon-badge ecco-master__b">${iconTpl(head.source === "free_power" && head.tone === "alert" ? "alert" : "leaf")}</span>
      <p class="ecco-master__title">${COPY.master.title}</p>
      <div class="ecco-master__main"><p class="ecco-master__headline" data-headline>${head.headline}</p>${head.sub ? html`<p class="ecco-master__sub" data-sub>${head.sub}</p>` : nothing}</div>
      <div class="ecco-master__ctl"><span class="ecco-pill ecco-pill--sm ${tone}" data-head=${head.source} data-pill=${head.state}>${head.live ? html`<span class="ecco-pill__dot"></span>` : nothing}${head.pill}</span><button class="ecco-master__x" type="button" aria-expanded=${open ? "true" : "false"} aria-label=${open ? COPY.master.close : COPY.master.open} data-master-toggle @click=${() => ctx.on.toggleMaster()}>${iconTpl("chevron")}</button></div>
    </div>
    ${open ? html`<div class="ecco-master__body" data-master-body>${masterBody(ctx, head)}</div>` : nothing}`;
  const cls = "ecco-a-free ecco-master";
  if (ctx.cfg.surface !== "flat") return html`<section class="ecco-dock ecco-scope ${cls}" data-view="master" data-state=${hero.state} ?data-open=${open}>${spriteTpl()}${inner}</section>`;
  return html`<ha-card class="ecco-card ecco-scope ${cls}" data-view="master" data-state=${hero.state} ?data-open=${open}>${spriteTpl()}${inner}</ha-card>`;
}

export function fullView(ctx: ViewCtx): TemplateResult {
  const hero = ctx.model.hero;
  const mh = masterHeadOf(ctx);
  return frame(
    ctx,
    accentOf(ctx),
    hero.live,
    "full",
    html`${head(ctx, COPY.eyebrowGentle, hero.headline)}${gentleBody(ctx)}
      <div class="ecco-master__body" data-master-body style="border-top:1px solid var(--ecco-hairline);margin-top:12px;padding-top:12px">
        <p class="ecco-master__headline" data-master-headline>${mh.headline}</p>
        ${mh.sub && mh.source === "free_power" ? html`<p class="ecco-master__sub" data-master-sub>${mh.sub}</p>` : nothing}
        ${masterBody(ctx, mh)}
      </div>`,
  );
}

// ---- settings -------------------------------------------------------------------------------------------------------------------------

const valueOf = (e?: Event): string => {
  const t = e?.target as { value?: unknown } | null | undefined;
  return typeof t?.value === "string" ? t.value : "";
};

/** The Gentle controls that are IN USE whatever the inverter's slots say: the mode and the manual current (the left column of the Settings view on a wide card). */
function controlsBlock(ctx: ViewCtx, vm: GentleVM): TemplateResult {
  const auto = vm.mode === "Auto";
  return html`
    <div class="ecco-field" data-setting="mode">
      <div class="ecco-field__row"><span class="ecco-field__k">${COPY.settings.mode}</span></div>
      <div class="ecco-seg" role="radiogroup" aria-label=${COPY.settings.mode}>
        ${GENTLE_MODES.map((m) => html`<button type="button" class="ecco-seg__opt" role="radio" aria-checked=${vm.mode === m ? "true" : "false"} data-mode=${m} @click=${() => ctx.on.setting(gentleModeCall(m))}>${m === "Auto" ? COPY.settings.modeAuto : COPY.settings.modeManual}</button>`)}
      </div>
      <span class="ecco-ctl__note">${COPY.settings.modeHint}</span>
      ${vm.modeReadable ? nothing : html`<span class="ecco-ctl__note" data-mode-note>${COPY.settings.modeUnreadable}</span>`}
    </div>
    <div class="ecco-field" data-setting="current">
      <div class="ecco-field__row"><span class="ecco-field__k">${COPY.settings.current}</span>
        ${auto
          ? html`<span class="ecco-field__v" data-auto-current>${vm.autoCurrent !== null ? `${vm.autoCurrent} A, ${COPY.settings.currentAuto}` : COPY.settings.currentWaiting}</span>`
          : html`<select class="ecco-input" data-input="current" aria-label=${COPY.settings.current} @change=${(e: Event) => ctx.on.setting(gentleCurrentCall(valueOf(e)))}>
              ${vm.manualCurrent === null ? html`<option value="" selected disabled>${COPY.settings.currentNotSet}</option>` : nothing}
              ${gentleCurrentOptions().map((a) => html`<option value=${String(a)} ?selected=${a === vm.manualCurrent}>${a} A</option>`)}
            </select>`}
      </div>
      <span class="ecco-ctl__note">${COPY.settings.currentRange}</span>
    </div>`;
}

/**
 * Your manual settings, folded (UI5, owner item 5, decision D7): "Your manual settings (not in use)" while an inverter slot applies, "(in use)" only when no slot does and ECCO
 * uses them. The fold names the pair in one line ("Target not set. Finish by 07:00 (not used until a target is set).") and says why other pages show something else. The two
 * controls are the same two helper writes as ever; a target of 0 is kept as 0 and read "not set".
 */
function manualBlock(ctx: ViewCtx, vm: GentleVM): TemplateResult {
  const m = ctx.model.hero.inUse.manual;
  return html`<details class="ecco-details ecco-manual" data-manual-fold data-manual-in-use=${m.inUse ? "1" : "0"} ?open=${m.inUse}>
    <summary data-manual-title>${m.title}</summary>
    <div class="ecco-details__body">
      <p class="ecco-ctl__note" data-manual-summary style="margin:0 0 var(--ecco-s-3)">${m.summary}</p>
      <div class="ecco-field" data-setting="target">
        <div class="ecco-field__row"><span class="ecco-field__k">${COPY.settings.target}</span>
          <input class="ecco-input" type="number" min="0" max="100" step="1" inputmode="numeric" data-input="target" aria-label=${COPY.settings.target} .value=${vm.targetSoc === null ? "" : String(vm.targetSoc)} @change=${(e: Event) => ctx.on.setting(gentleTargetCall(valueOf(e)))} />
        </div>
        <span class="ecco-ctl__note">${COPY.settings.targetHint}</span>
      </div>
      <div class="ecco-field" data-setting="finish">
        <div class="ecco-field__row"><span class="ecco-field__k">${COPY.settings.finish}</span>
          <input class="ecco-input" type="time" data-input="finish" aria-label=${COPY.settings.finish} .value=${vm.finishTime ?? ""} @change=${(e: Event) => ctx.on.setting(gentleFinishCall(valueOf(e)))} />
        </div>
        <span class="ecco-ctl__note">${COPY.settings.finishHint}${m.finishNote ? ` ${m.finishNote}` : ""}</span>
      </div>
      <p class="ecco-ctl__note" data-manual-note>${m.note}</p>
      ${m.whyDifferent ? html`<p class="ecco-ctl__note" data-manual-why>${m.whyDifferent}</p>` : nothing}
    </div>
  </details>`;
}

/** The first half of the Settings view (K1 fix round, `settings_part: now`): what is in use now, and the button to the slot editor. */
function settingsNowBody(ctx: ViewCtx): TemplateResult {
  const inUse = ctx.model.hero.inUse;
  return html`
    ${inUseTpl(inUse, SETTINGS_ROWS)}
    <div class="ecco-ctl" data-schedule-row>
      <button class="ecco-btn ecco-btn--tonal" type="button" data-schedule-link @click=${() => ctx.on.schedule()}>${COPY.settings.seeSchedule}</button>
      <p class="ecco-ctl__note" data-schedule-note>${COPY.settings.scheduleNote}</p>
    </div>`;
}

/** The second half (`settings_part: controls`): the mode and current, your manual settings, the status and the rule. Alone in its own card it carries the eyebrow as its title. */
function settingsControlsBody(ctx: ViewCtx, vm: GentleVM, titled: boolean): TemplateResult {
  return html`
    <div class="settings-grid" data-settings-grid>
      <div class="settings-col" data-settings-col="gentle">${titled ? nothing : html`<b class="ecco-eyebrow">${COPY.settings.gentleControls}</b>`}${controlsBlock(ctx, vm)}</div>
      <div class="settings-col" data-settings-col="manual">${manualBlock(ctx, vm)}</div>
    </div>
    <p class="ecco-ctl__note" data-settings-status role="status">${COPY.settings.status}: ${safeSentence(vm.status) ?? COPY.statusFallback}</p>
    <p class="ecco-ctl__note" data-settings-rule>${COPY.settings.rule} ${COPY.settings.neverStarts}</p>`;
}

function settingsBody(ctx: ViewCtx, vm: GentleVM): TemplateResult {
  return html`${settingsNowBody(ctx)}${settingsControlsBody(ctx, vm, false)}`;
}

export function settingsView(ctx: ViewCtx): TemplateResult {
  const vm = ctx.model.settings;
  const part = ctx.cfg.settings_part ?? "all";
  const title = part === "controls" ? COPY.settings.gentleControls : COPY.settings.title;
  const body = !vm ? html`<p class="ecco-ctl__note" data-settings-missing>${COPY.statusFallback}</p>` : part === "now" ? settingsNowBody(ctx) : part === "controls" ? settingsControlsBody(ctx, vm, true) : settingsBody(ctx, vm);
  const inner = html`<header class="ecco-dock__head"><span class="ecco-icon-badge ecco-icon-badge--tint">${iconTpl("sliders")}</span>
      <div class="ecco-dock__titles"><span class="ecco-eyebrow">${COPY.eyebrowGentle}</span><h3 class="ecco-dock__title" data-headline>${title}</h3></div></header>
    ${body}`;
  return frame(ctx, "ecco-a-gentle", false, "settings", inner);
}
