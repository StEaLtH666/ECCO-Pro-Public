// HA7 (the owner's final dashboard decision of 16 Dec 2026): the Gentle WHY panel folds on a phone. What is proved here, and what each test would have done on the tree before this change:
//   - the option is opt-in and validated (before: `phone_fold` was ignored, nothing could fold);
//   - a card that is not a phone card, or not opted in, is drawn EXACTLY as before, in every state and every view (before and after are the same code path: the markup is equal);
//   - at 390 px a calm card shows one heading button with the package's own sentence as its one-line status, and the WHY body and the cost are not drawn; the running charge stays;
//   - every reason the panel must stay open (one test per reason code, a seeded-defect twin each, and a hand-made mutant list that removes each condition in turn) holds it open at 390 px;
//   - the person's tap is kept for the page view, never beats a forced-open state, and survives the width crossing 600 px (a rotation).
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { GENTLE_WHY_OPEN } from "../../ecco-design/src/attention.ts";
import { PHONE_FOLD_BELOW_PX } from "../../ecco-design/src/phonefold.ts";
import { validateConfig } from "../src/config.ts";
import { HERO_STATES } from "../src/model/gentleHero.ts";
import type { HeroModel, HeroState } from "../src/model/gentleHero.ts";
import { buildCardModel } from "../src/model/card.ts";
import { CALM_SENTENCES, FOLDABLE_STATES, isCalmSentence, whyFold } from "../src/model/whyFold.ts";
import type { WhyFold } from "../src/model/whyFold.ts";
import { COPY } from "../src/copy.ts";
import { costTpl, inUseTpl, whyTpl } from "../src/view/parts.ts";
import { DEV, IDS, NOW, TZ, asStates, base, charging, config, helpers } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { STATE_FIXTURES } from "./support/states.ts";
import { ROOT, flatten, handlerFor, loadCardClass, textOf } from "./support/loadCard.ts";
import type { CardClass, CardInstance } from "./support/loadCard.ts";

let Card: CardClass;
before(async () => {
  Card = await loadCardClass();
});

const VIEWS = ["tonight", "gentle", "master", "settings", "full"] as const;

function mount(states: States, cfg: Record<string, unknown> = {}, width: number | null = 390): { card: CardInstance; markup: () => string; tpl: () => unknown; setWidth: (w: number | null) => void } {
  const card = new Card();
  card.now = () => NOW;
  let w = width;
  (card as unknown as { widthPx: () => number | null }).widthPx = () => w;
  card.setConfig({ type: "custom:ecco-charging-card", view: "gentle", device: DEV, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc }, ...cfg });
  card.hass = { states, config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  return { card, markup: () => flatten(card.render()), tpl: () => card.render(), setWidth: (x) => { w = x; } };
}

const model = (s: States) => buildCardModel(config(), asStates(s), NOW, TZ);
const stateFixture = (name: HeroState): States => (STATE_FIXTURES.find((x) => x[0] === name) as readonly [HeroState, () => States])[1]();
const FOLD = { phone_fold: true } as const;

// ---- the option -----------------------------------------------------------------------------------------------------------------------------------

test("phone_fold is opt-in: absent or false leaves no key, true is kept, anything else is refused", () => {
  const c = (extra: Record<string, unknown>) => validateConfig({ type: "custom:ecco-charging-card", view: "gentle", device: DEV, ...extra });
  assert.equal("phone_fold" in (c({}).config ?? {}), false);
  assert.equal("phone_fold" in (c({ phone_fold: false }).config ?? {}), false);
  assert.equal(c({ phone_fold: true }).config?.phone_fold, true);
  for (const bad of ["yes", 1, null, "true", {}]) {
    const r = c({ phone_fold: bad });
    assert.equal(r.ok, false, String(bad));
    assert.ok(r.errors.some((e) => /phone_fold must be true or false/.test(e)));
  }
});

// ---- the card measures itself: its own width, on a page that is itself under 600 px --------------------------------------------------------------------

test("the element's own measurement: a 358 px card on a 390 px page is a phone; a 450 px dock on a 768 or 1280 px page, or on a 600 px page, is NOT (the rig found the Exporting dock narrow on a wide page)", () => {
  const states = helpers(charging()); // the calm charging card of the R2 test
  const measured = (own: number | undefined, pageW: number | undefined): { folded: boolean } => {
    // the real measurement path: no override of widthPx; the card reads clientWidth and its owner document's window width
    const card = new Card();
    card.now = () => NOW;
    card.setConfig({ type: "custom:ecco-charging-card", view: "gentle", device: DEV, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc }, ...FOLD });
    card.hass = { states, config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
    const el = card as unknown as { clientWidth?: number; ownerDocument?: unknown; _measure: () => void };
    el.clientWidth = own;
    el.ownerDocument = pageW === undefined ? undefined : { defaultView: { innerWidth: pageW } };
    el._measure();
    return { folded: /data-pfold-toggle/.test(flatten(card.render())) };
  };
  assert.equal(measured(358, 390).folded, true, "a phone");
  for (const [own, page] of [[450, 768], [450, 1280], [499, 600], [358, 1920]] as const) assert.equal(measured(own, page).folded, false, `${own} px on a ${page} px page`);
  assert.equal(measured(358, undefined).folded, true, "no page information: the card's own width decides");
  assert.equal(measured(undefined, 390).folded, false, "an unmeasured card is not a phone");
});

// ---- R1: not a phone, or not opted in: exactly as before ----------------------------------------------------------------------------------------

test("R1: at 600, 768 and 1280 px, or with the width unknown, an opted-in card draws EXACTLY what a card without the option draws (every state, every view)", () => {
  for (const [state, make] of STATE_FIXTURES) {
    for (const view of VIEWS) {
      const s = helpers(make());
      const plain = mount(s, { view }, null).markup();
      for (const w of [PHONE_FOLD_BELOW_PX, 768, 820, 1280, 1920, null]) {
        assert.equal(mount(helpers(make()), { view, ...FOLD }, w).markup(), plain, `${state} ${view} at ${w}`);
      }
      assert.doesNotMatch(plain, /ecco-pfold|data-pfold/, `${state} ${view}: no fold chrome in the plain markup`);
    }
  }
});

test("R1: at 390 px a card that is NOT opted in is also drawn as before (the fold is per card instance)", () => {
  for (const [state, make] of STATE_FIXTURES) {
    const off = mount(helpers(make()), {}, 390).markup();
    assert.equal(off, mount(helpers(make()), {}, 1280).markup(), state);
    assert.doesNotMatch(off, /ecco-pfold/, state);
  }
});

test("R1: the views that carry no WHY panel are never folded, even opted in at 390 px (tonight, master, settings)", () => {
  for (const view of ["tonight", "master", "settings"] as const) {
    for (const [state, make] of STATE_FIXTURES) {
      assert.equal(mount(helpers(make()), { view, ...FOLD }, 390).markup(), mount(helpers(make()), { view }, 390).markup(), `${view} ${state}`);
    }
  }
});

// ---- R2: the folded form -----------------------------------------------------------------------------------------------------------------------

test("R2: a calm card at 390 px is ONE heading button with the package's own sentence as its one-line status; the WHY body and the cost are not drawn; the running charge stays", () => {
  for (const state of FOLDABLE_STATES) {
    const m = mount(helpers(stateFixture(state)), FOLD, 390);
    const html = m.markup();
    const hero = (m.card.cardModel as unknown as { hero: HeroModel }).hero;
    assert.equal(hero.state, state);
    assert.match(html, /data-pfold-mode="folded"/, state);
    assert.match(html, /<button type="button" class="ecco-pfold__btn" id="ecco-pfold-why-head" aria-expanded="false" aria-controls="ecco-pfold-why-body" aria-disabled="false" data-pfold-toggle>/, state);
    assert.equal((html.match(/data-pfold-toggle/g) ?? []).length, 1, "one heading button");
    assert.match(html, new RegExp(`data-pfold-status title="[^"]*">${hero.why.layer1.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}</span>`), `${state}: the status line is the reason headline`);
    assert.ok(textOf(html).includes(COPY.whyFold.title) && textOf(html).includes(COPY.whyFold.hint));
    assert.match(html, /id="ecco-pfold-why-body" role="region" aria-labelledby="ecco-pfold-why-head" hidden><\/div>/, `${state}: the body is hidden and empty`);
    assert.doesNotMatch(html, /data-why\b|data-why-1|data-why-more|data-fig="cost"|Cost of tonight|data-inuse/, `${state}: the WHY body, the cost and the in-use block are not drawn while folded`);
    assert.match(html, /data-gentle-top/, "the running charge (gauge and figures) is still there");
    assert.match(html, /data-figures/);
    assert.match(html, /data-meter=/);
    assert.match(html, /data-controls/);
    assert.match(html, /data-headline/, "the state and its headline stay");
  }
});

test("R2: the person's tap opens it (heading, body, the status line goes), a second tap folds it; the choice is kept for the page view only", () => {
  const m = mount(helpers(charging()), FOLD, 390);
  assert.match(m.markup(), /data-pfold-mode="folded"/);
  const tap = (): void => {
    const h = handlerFor(m.tpl(), "data-pfold-toggle");
    assert.ok(h, "the heading button has a click handler");
    (h as { fn: () => void }).fn();
  };
  tap();
  let html = m.markup();
  assert.match(html, /data-pfold-mode="open"/);
  assert.match(html, /aria-expanded="true"/);
  assert.match(html, /data-why-1/, "the WHY body is drawn once opened");
  assert.doesNotMatch(html, /data-pfold-status/, "the status line is not repeated once the panel is open");
  assert.match(html, /Cost of tonight/);
  tap();
  html = m.markup();
  assert.match(html, /data-pfold-mode="folded"/);
  assert.doesNotMatch(html, /data-why-1/);
  // nothing is stored anywhere: the card holds one boolean and the source names no storage, cookie, helper or service for it
  const src = readFileSync(join(ROOT, "src", "ecco-charging-card.ts"), "utf8");
  assert.doesNotMatch(src.replace(/\/\/.*$/gm, ""), /localStorage|sessionStorage|document\.cookie|indexedDB/);
});

test("R2: the width crossing 600 px (a rotation) keeps the person's choice: open at 390, plain at 768, open again at 390", () => {
  const m = mount(helpers(charging()), FOLD, 390);
  (handlerFor(m.tpl(), "data-pfold-toggle") as { fn: () => void }).fn();
  assert.match(m.markup(), /data-pfold-mode="open"/);
  m.setWidth(768);
  const wide = m.markup();
  assert.doesNotMatch(wide, /ecco-pfold/);
  assert.equal(wide, mount(helpers(charging()), {}, 768).markup(), "at 768 px exactly the card without the option");
  m.setWidth(390);
  assert.match(m.markup(), /data-pfold-mode="open"/, "the choice survived the rotation");
  m.setWidth(599);
  assert.match(m.markup(), /data-pfold-mode="open"/, "599 px is still a phone");
  m.setWidth(600);
  assert.doesNotMatch(m.markup(), /ecco-pfold/, "600 px is not");
});

// ---- R3: held open ------------------------------------------------------------------------------------------------------------------------------

/** A calm model to mutate one field of at a time. */
function calm(): { hero: HeroModel; inp: ReturnType<typeof model>["inputs"] } {
  const m = model(helpers(charging()));
  return { hero: m.hero, inp: m.inputs };
}

const NON_CALM_SENTENCES = [
  "Charging is paused and stays paused until the charge session ends.",
  "Charging is stopped because the house import limit cannot be held; it stays stopped for the rest of this charge session and passes to recovery when the charge session ends.",
  "The house import is above the ceiling at the lowest current (5 A) and the charge could not be paused. Reduce the house load.",
  "The charge could not be paused at the lowest current (5 A); the dongle does not report the house import above the ceiling.",
  "Resuming charging after a pause at 40 A.",
  "No charge target or finish time is set.",
  "Waiting for measurements (nothing will increase).",
  "The charge session is open at 60 A (Auto); no battery charge is measured and no forecast is possible because an input cannot be read.",
  "Charging at 60 A (Auto); no forecast because an input cannot be read.",
  "Ready: will charge at 60 A (Auto); the forecast and the allowed range cannot be checked because an input cannot be read.",
  "Ready: the manual current cannot be read (Manual).",
  "Reduced to 40 A because the house is using more power.",
  "Not enough time: needs about 120 A but the import limit allows 60 A, will reach about 70 % by 05:30.",
  "The charge session is open at 60 A (Auto), but no battery charge is measured (-120 W).",
  "Charging at 60 A (Auto); at this rate it will reach about 70 % by 05:30, not 80 %.",
  "Ready: will charge at 60 A (Manual), which is not enough to reach 80 % by 05:30; about 90 A are needed.",
  "The manual current 40 A is outside the allowed 5 to 185 A; the plan is refused (Manual).",
  "The stop of the grid charge source could not be written, verified or read. Check the Grid ticks on the inverter display.",
  "Idle (Gentle automation is off).",
  "FOREIGN value found: register left over from another writer.",
  "",
];

/** Every held case: [reason code, mutate(hero, inputs)]. */
type Case = readonly [string, (c: { hero: HeroModel; inp: ReturnType<typeof model>["inputs"] }) => void];
const HELD_CASES: Case[] = [
  ...HERO_STATES.filter((s) => !FOLDABLE_STATES.includes(s)).map((s): Case => ["state", (c) => { c.hero = { ...c.hero, state: s }; }]),
  ["floor", (c) => { c.hero = { ...c.hero, floor: true }; }],
  ...[2, 3, 4].map((v): Case => ["severity", (c) => { c.hero = { ...c.hero, severity: v as 2 | 3 | 4 }; }]),
  ...(["warn", "alert"] as const).map((t): Case => ["tone", (c) => { c.hero = { ...c.hero, tone: t }; }]),
  ...GENTLE_WHY_OPEN.map((w): Case => ["attention", (c) => { c.hero = { ...c.hero, attentionWord: w }; }]),
  ["note", (c) => { c.hero = { ...c.hero, note: "A note." }; }],
  ["refusal", (c) => { c.hero = { ...c.hero, refusal: "Not started." }; }],
  ["sentence-unreadable", (c) => { c.hero = { ...c.hero, sentence: null }; }],
  ...NON_CALM_SENTENCES.map((s): Case => ["sentence-unknown", (c) => { c.hero = { ...c.hero, sentence: s }; }]),
  ["telemetry-stale", (c) => { c.inp = { ...c.inp, telemetry: { ...c.inp.telemetry, fresh: false } }; }],
  ["inputs-unreadable", (c) => { c.inp = { ...c.inp, autoInputs: { ok: false, code: "BAD" } as never }; }],
  ...([null, true] as const).flatMap((v): Case[] => [
    ["latch", (c) => { c.inp = { ...c.inp, latch: v }; }],
    ["operator", (c) => { c.inp = { ...c.inp, operatorNeeded: v }; }],
    ["owner-stop", (c) => { c.inp = { ...c.inp, stopNeedsOwner: v }; }],
    ["alert", (c) => { c.inp = { ...c.inp, alertActive: v }; }],
    ["stop-owed", (c) => { c.inp = { ...c.inp, plannedStopOwed: v }; }],
    ["tick-overdue", (c) => { c.inp = { ...c.inp, baselineOverdue: v }; }],
  ]),
  ...([null, false] as const).flatMap((v): Case[] => [
    ["import-untrusted", (c) => { c.inp = { ...c.inp, importTrusted: v }; }],
    ["link", (c) => { c.inp = { ...c.inp, inverterLinkOk: v }; }],
  ]),
];

/** Every held case must be forced and name its reason; the calm baseline must not be. Throws on the first failure (so a mutant of the function under test is caught). */
function assertRule(fn: (h: HeroModel, i: ReturnType<typeof model>["inputs"]) => WhyFold): void {
  const c0 = calm();
  const ok = fn(c0.hero, c0.inp);
  assert.deepEqual(ok, { forced: false, reasons: [] }, "the calm baseline folds");
  for (const [code, mutate] of HELD_CASES) {
    const c = calm();
    mutate(c);
    const r = fn(c.hero, c.inp);
    assert.equal(r.forced, true, `${code}: must hold the panel open`);
    assert.ok(r.reasons.includes(code), `${code}: named in ${JSON.stringify(r.reasons)}`);
  }
}

test("R3(c): every reason holds the WHY panel open and is named (one case per reason class; states, flags, sentences, stale and untrusted inputs)", () => {
  assertRule(whyFold);
  const codes = new Set(HELD_CASES.map((c) => c[0]));
  assert.deepEqual([...codes].sort(), ["alert", "attention", "floor", "import-untrusted", "inputs-unreadable", "latch", "link", "note", "operator", "owner-stop", "refusal", "sentence-unknown", "sentence-unreadable", "severity", "state", "stop-owed", "telemetry-stale", "tick-overdue", "tone"]);
});

test("R3(c): the four calm states fold, and only they; an unknown hero state is held (the whitelist, not a blacklist)", () => {
  assert.deepEqual([...FOLDABLE_STATES], ["planned", "charging", "target_reached", "window_over"]);
  const c = calm();
  assert.equal(whyFold({ ...c.hero, state: "not-a-state" as HeroState }, c.inp).forced, true);
  for (const s of FOLDABLE_STATES) assert.equal(whyFold({ ...c.hero, state: s }, c.inp).reasons.includes("state"), false, s);
});

test("R3(c): the calm sentences are exactly the package's 'as planned' forms; a shortfall, a limit, a pause, a step-down, a missing input and a stranger are not calm", () => {
  const calmForms = [
    "Ready: will charge to 80 % by 05:30, about 60 A (Auto).", "Ready: will charge to 100 % by 07:05 (Manual).", "Ready: will charge at 40 A (Manual), which is enough to reach 80 % by 05:30.",
    "Charging at 60 A (Auto), on track to reach 80 % by 03:22.", "Charging at 5 A (Manual), on track to reach 8 % by 00:05.", "Target reached (80 %).", "The charging window is over.",
    "The charging window is not open yet; it opens at 23:12 tomorrow (finish 05:30).", "The charging window is not open yet; it opens at 23:12 (finish 05:30).",
  ];
  for (const s of calmForms) assert.equal(isCalmSentence(s), true, s);
  for (const s of NON_CALM_SENTENCES) assert.equal(isCalmSentence(s), false, s);
  assert.equal(isCalmSentence(null), false);
  assert.equal(CALM_SENTENCES.length, 6);
  // the card's own fixtures: the planned and charging nights are calm, so they fold; a charging night that falls short does not
  assert.equal(whyFold(model(helpers(base())).hero, model(helpers(base())).inputs).forced, false);
  const short = model(helpers(charging({ [IDS.auto_status]: "Charging at 60 A (Auto); at this rate it will reach about 70% by 05:30, not 80%." })));
  assert.deepEqual(whyFold(short.hero, short.inputs).reasons, ["sentence-unknown"]);
});

test("R3(c) at 390 px, rendered: every protective state that draws the WHY panel keeps it open (reduced, held, ending, no charge measured) and a calm state with a stranger sentence too", () => {
  const held: Array<[string, States]> = [
    ["reduced", stateFixture("reduced")], ["held", stateFixture("held")], ["ending", stateFixture("ending")], ["charging_no_charge", stateFixture("charging_no_charge")],
    ["unknown sentence", charging({ [IDS.auto_status]: "A reason class this card has never seen." })],
    ["unreadable sentence", charging({ [IDS.auto_status]: "unavailable" })],
    ["stale telemetry", charging({ [IDS.telemetry_online]: "off" })],
    ["import untrusted", charging({ [IDS.import_trusted]: "off" })],
  ];
  for (const [name, states] of held) {
    const m = mount(helpers(states), FOLD, 390);
    const html = m.markup();
    const hero = (m.card.cardModel as unknown as { hero: HeroModel }).hero;
    if (!hero.why.visible) {
      assert.doesNotMatch(html, /ecco-pfold/, `${name}: no panel is drawn in this state, so there is nothing to fold`);
      continue;
    }
    assert.match(html, /data-pfold-mode="held"/, name);
    assert.match(html, /aria-expanded="true" aria-controls="ecco-pfold-why-body" aria-disabled="true"/, name);
    assert.match(html, /data-why-1/, `${name}: the WHY body is drawn`);
    assert.doesNotMatch(html, /id="ecco-pfold-why-body"[^>]*\bhidden>/, `${name}: the body is not hidden`);
    assert.ok(textOf(html).includes(COPY.whyFold.held), `${name}: the heading says why it stays open`);
  }
});

test("R3: a held panel ignores the tap, and an earlier tap never closes it; when the hold ends the person's earlier choice returns", () => {
  const calmStates = (): States => helpers(charging());
  const heldStates = (): States => helpers(stateFixture("reduced"));
  const m = mount(calmStates(), FOLD, 390);
  // the person closed it (never opened): folded; then the charge is reduced: held; the tap does nothing; calm again: folded
  assert.match(m.markup(), /data-pfold-mode="folded"/);
  m.card.hass = { states: heldStates(), config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  assert.match(m.markup(), /data-pfold-mode="held"/);
  const tapHeld = handlerFor(m.tpl(), "data-pfold-toggle") as { fn: () => void };
  tapHeld.fn();
  assert.match(m.markup(), /data-pfold-mode="held"/, "a tap on a held panel does nothing");
  m.card.hass = { states: calmStates(), config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  assert.match(m.markup(), /data-pfold-mode="folded"/, "the tap that was ignored while held left no choice behind");
  // opened by the person, then held, then calm: open again
  (handlerFor(m.tpl(), "data-pfold-toggle") as { fn: () => void }).fn();
  assert.match(m.markup(), /data-pfold-mode="open"/);
  m.card.hass = { states: heldStates(), config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  assert.match(m.markup(), /data-pfold-mode="held"/);
  m.card.hass = { states: calmStates(), config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  assert.match(m.markup(), /data-pfold-mode="open"/);
});

// ---- R4: nothing that carries a health, alarm, fault, warning, latch or alert state is inside the fold ---------------------------------------------

const HEALTH_NAME_PARTS = ["inverter_system_state", "inverter_warning", "inverter_fault", "alarm", "fault", "warning", "alert", "health", "latch", "recovery", "rtc_stall", "ntp_synced", "telemetry_online", "configuration_online", "read_failures", "grid_connected", "deadman", "supervision", "stop_owed", "problem", "error"];

test("R4: over every state fixture at 390 px, the fold hides only the WHY text and the cost, and only in a calm state: no control, no entity id, no health, alarm, fault, warning, latch or alert wording is inside it", () => {
  for (const [state, make] of STATE_FIXTURES) {
    const m = model(helpers(make()));
    const html = mount(helpers(make()), FOLD, 390).markup();
    const folded = /data-pfold-mode="folded"/.test(html);
    // a state that is not calm is never folded
    if (!FOLDABLE_STATES.includes(state)) assert.equal(folded, false, `${state} is never folded`);
    // the controls (Change target, Skip tonight, the pointer) and the figures are outside the fold in every state
    assert.match(html, /data-controls/, `${state}: controls`);
    if (!folded) continue;
    const w = whyFold(m.hero, m.inputs);
    assert.equal(w.forced, false, `${state}: folded only when nothing holds it open`);
    assert.ok(m.hero.note === null && m.hero.refusal === null && m.hero.attentionWord === null && m.hero.tone !== "warn" && m.hero.tone !== "alert", state);
    // exactly what the fold keeps back: the in-use block, the WHY panel and the cost block (the same templates, rendered here), found in the opened panel and nowhere else
    const hidden = (m.hero.inUse.visible ? flatten(inUseTpl(m.hero.inUse)) : "") + flatten(whyTpl(m.hero.why)) + (m.hero.cost ? flatten(costTpl(m.hero.cost)) : "");
    assert.ok(hidden.length > 100, `${state}: the fold keeps something back`);
    assert.ok(!html.includes(flatten(whyTpl(m.hero.why))), `${state}: the WHY panel is not in the folded markup`);
    const open = mount(helpers(make()), FOLD, 390);
    (handlerFor(open.tpl(), "data-pfold-toggle") as { fn: () => void }).fn();
    assert.ok(open.markup().includes(hidden), `${state}: and it is in the opened one, whole`);
    assert.doesNotMatch(hidden, /<button|<input|<select|<a |data-skip|data-change-target|data-controls|@click/, `${state}: no control inside the fold`);
    for (const part of HEALTH_NAME_PARTS) assert.ok(!hidden.includes(part), `${state}: ${part} in the fold`);
    assert.doesNotMatch(hidden, /\b(sensor|binary_sensor|input_[a-z]+|switch|script|button)\.[a-z0-9_]{3,}/, `${state}: an entity id in the fold`);
    assert.doesNotMatch(textOf(hidden), /\b(fault|alarm|warning|latch|alert|stopped|refus\w*|recovery|failed|cannot)\b/i, `${state}: no fault wording in the fold`);
  }
});

// ---- the hand-made mutant list: removing a forced-open condition makes the rule test fail --------------------------------------------------------

test("MUTANTS: removing any one forced-open condition of whyFold makes the held-case test fail (the control run, unmutated, passes)", async () => {
  const dir = mkdtempSync(join(tmpdir(), "ecco-whyfold-mut-"));
  const src = readFileSync(join(ROOT, "src", "model", "whyFold.ts"), "utf8");
  const codes = [...src.matchAll(/r\.push\("([a-z-]+)"\)/g)].map((m) => m[1] as string);
  assert.ok(codes.length >= 19, `the rule has its reason codes (${codes.length})`);
  const load = async (name: string, text: string): Promise<(h: HeroModel, i: ReturnType<typeof model>["inputs"]) => WhyFold> => {
    const f = join(dir, `${name}.ts`);
    writeFileSync(f, text);
    return ((await import(pathToFileURL(f).href)) as { whyFold: (h: HeroModel, i: ReturnType<typeof model>["inputs"]) => WhyFold }).whyFold;
  };
  assertRule(await load("control", src));
  const survivors: string[] = [];
  for (const code of new Set(codes)) {
    const mutated = src.replaceAll(`r.push("${code}")`, "void 0");
    assert.notEqual(mutated, src, code);
    const fn = await load(`mut_${code}`, mutated);
    let caught = false;
    try {
      assertRule(fn);
    } catch {
      caught = true;
    }
    if (!caught) survivors.push(code);
  }
  assert.deepEqual(survivors, [], "every condition is needed by some case");
  // the extra mutants: the foldable-state whitelist widened, and the calm-sentence list widened to anything
  for (const [name, from, to] of [
    ["widen-states", 'export const FOLDABLE_STATES: readonly HeroState[] = ["planned", "charging", "target_reached", "window_over"];', 'export const FOLDABLE_STATES: readonly HeroState[] = ["planned", "charging", "target_reached", "window_over", "reduced"];'],
    ["any-sentence", "return s !== null && CALM_SENTENCES.some((re) => re.test(s));", "return s !== null;"],
    ["hold-ignored", 'if (!FOLDABLE_STATES.includes(hero.state)) r.push("state");', 'if (hero.state === "fault") r.push("state");'],
  ] as const) {
    assert.ok(src.includes(from), name);
    const fn = await load(`mut_${name}`, src.replace(from, to));
    assert.throws(() => assertRule(fn), undefined, `${name} must be caught`);
  }
});

// ---- HA8 (review VH3-06): what stays OUTSIDE the fold -----------------------------------------------------------------------------------------------

/** The inner markup of the fold body in `html`, found by balancing the divs from its opening tag; "" when there is no body. */
function bodyOf(html: string): string {
  const open = html.indexOf('class="ecco-pfold__body"');
  if (open < 0) return "";
  const start = html.indexOf(">", open) + 1;
  let depth = 1;
  const re = /<(\/?)div\b[^>]*>/g;
  re.lastIndex = start;
  for (let m = re.exec(html); m; m = re.exec(html)) {
    depth += m[1] ? -1 : 1;
    if (depth === 0) return html.slice(start, m.index);
  }
  return html.slice(start);
}

test("HA8 VH3-06: the chips, the window rail, the detail line, the figures, the controls and the headline are never inside the fold body (folded, opened or held), in every state that has a WHY panel", () => {
  const OUTSIDE = ["data-chips", "data-rail", "data-detail", "data-figures", "data-controls", "data-headline"] as const;
  const seen: Record<string, number> = { "data-chips": 0, "data-rail": 0, "data-detail": 0 };
  let states = 0;
  for (const [state, make] of STATE_FIXTURES) {
    const plain = mount(helpers(make()), {}, 390).markup();
    const m = mount(helpers(make()), FOLD, 390);
    const first = m.markup();
    if (!/data-pfold-toggle/.test(first)) continue; // a state that draws no WHY panel has no fold
    states++;
    const drawn = (html: string): string[] => OUTSIDE.filter((a) => html.includes(a));
    const expected = drawn(plain);
    // folded or held, as the card decides
    assert.deepEqual(drawn(first), expected, `${state}: everything that the plain card draws outside the WHY panel is still drawn (${/data-pfold-mode="held"/.test(first) ? "held" : "folded"})`);
    for (const a of OUTSIDE) assert.ok(!bodyOf(first).includes(a), `${state}: ${a} is inside the fold body`);
    for (const a of ["data-chips", "data-rail", "data-detail"]) if (expected.includes(a)) seen[a] = (seen[a] ?? 0) + 1;
    // opened by the person (only a folded card can be)
    if (/data-pfold-mode="folded"/.test(first)) {
      (handlerFor(m.tpl(), "data-pfold-toggle") as { fn: () => void }).fn();
      const open = m.markup();
      assert.match(open, /data-pfold-mode="open"/, state);
      assert.ok(bodyOf(open).includes("data-why"), `${state}: the WHY panel is inside the body once opened`);
      assert.deepEqual(drawn(open), expected, `${state}: opened, the same parts are drawn`);
      for (const a of OUTSIDE) assert.ok(!bodyOf(open).includes(a), `${state}: ${a} is inside the opened fold body`);
    }
  }
  assert.ok(states >= 8, `${states} states with a fold were checked`);
  for (const [a, n] of Object.entries(seen)) assert.ok(n >= 1, `${a} was present in at least one checked state (the test is not vacuous)`);
});

test("HA8 VH3-06: the test's own helper finds the body and would see a part moved into it", () => {
  const html = '<div class="x"><div class="ecco-pfold__body" id="b"><div data-why>a</div><span data-chips></span></div><p data-rail></p></div>';
  assert.equal(bodyOf(html), '<div data-why>a</div><span data-chips></span>');
  assert.ok(bodyOf(html).includes("data-chips") && !bodyOf(html).includes("data-rail"));
  assert.equal(bodyOf("<div>no fold</div>"), "");
});
