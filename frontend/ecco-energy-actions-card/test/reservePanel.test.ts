import { test, before } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { isPlanServiceCall } from "../src/plan/planActions.ts";
import { RESERVE_PANEL_CONTRACT, isReserveServiceCall, isReserveValue, reserveSetCall } from "../src/plan/reserveActions.ts";
import { ANSWER_WAIT_MS, FLOOR_STATUSES, buildReserveVM, emptyReserveUi, pressConfirm, pressKeep, pressSet, readDraft, readFloorReadback, readResult, typeDraft } from "../src/plan/reserveModel.ts";
import type { ReserveUi } from "../src/plan/reserveModel.ts";
import { RESERVE_CHIP_LABELS, newReserveCell, renderReservePanel } from "../src/plan/reservePanel.ts";
import type { ReserveCell } from "../src/plan/reservePanel.ts";
import { renderPlanSection } from "../src/plan/view.ts";
import { renderPlanControls } from "../src/plan/controls.ts";
import { flatten, loadCardClass } from "./support/loadCard.ts";
import { handlersOf, scriptStates } from "./support/controlsProbe.ts";
import { NOW_MS, helperStates } from "./support/overrideFixtures.ts";
import { BANNED, reserveCall, reservePanelProblems } from "./support/reservePanelProbe.ts";
import { EFFECTIVE_ID, FLAG_ID, OWNER_ID, RESULT_ID, SCRIPT_ID, STANDING, STATUS_ID, TEXT, panelConfig, reserveStates } from "./support/reserveFixtures.ts";

// The reserve panel (PR on top of the reserve set script): what it shows, when its control is offered, what it can send and what it never can.
// The panel calls ONE guarded script, whose own suite proves the script; what is proved here is that the card says nothing else, never claims a
// register is behaviour, fails closed, and asks for a separate Confirm before any lowering.

const root = resolve(import.meta.dirname, "..");
const BLOCK_COMMENT = /\/\*[\s\S]*?\*\//g;
const LINE_COMMENT = /^\s*\/\/.*$/gm;
const src = (f: string): string => readFileSync(join(root, "src", f), "utf8");
const code = (f: string): string => src(f).replace(BLOCK_COMMENT, "").replace(LINE_COMMENT, "");

let Card: Awaited<ReturnType<typeof loadCardClass>>;
before(async () => {
  Card = await loadCardClass();
});

/** The panel on its own, with the handlers it drew and the calls it sent. */
function panel(states: Record<string, unknown>, opts: { cell?: ReserveCell; nowMs?: number; config?: Record<string, unknown> } = {}) {
  const cell = opts.cell ?? newReserveCell();
  const sent: unknown[] = [];
  let refreshed = 0;
  const render = renderReservePanel((c) => sent.push(c), () => { refreshed += 1; }, cell);
  const draw = () => render({ config: (opts.config ?? panelConfig()) as never, states: states as never, nowMs: opts.nowMs ?? NOW_MS });
  const text = () => flatten(draw());
  const type = (v: string) => {
    const h = handlersOf(draw()).find((x) => x.attr === "@input");
    assert.ok(h, "the field has an input handler");
    (h.fn as unknown as (e: unknown) => void)({ target: { value: v } });
  };
  const click = (n: number) => {
    const hs = handlersOf(draw()).filter((x) => x.attr === "@click");
    assert.ok(hs[n], "click handler " + n + " exists (" + hs.length + " drawn)");
    hs[n]?.fn();
  };
  return { cell, sent, text, type, click, draw, refreshed: () => refreshed };
}

// ---- the one call ---------------------------------------------------------------------------------------------------------------------------

test("the contract: two fields, a whole percent from 0 to 80, the closed list of refusals and the one failure", () => {
  assert.deepEqual([...RESERVE_PANEL_CONTRACT.fields], ["value", "confirm"]);
  assert.equal(RESERVE_PANEL_CONTRACT.min, 0);
  assert.equal(RESERVE_PANEL_CONTRACT.max, 80);
  assert.equal(RESERVE_PANEL_CONTRACT.script, SCRIPT_ID);
  assert.equal(RESERVE_PANEL_CONTRACT.result_text, RESULT_ID);
  assert.deepEqual([...RESERVE_PANEL_CONTRACT.refusal_codes], ["NOT_A_NUMBER", "OUT_OF_RANGE", "NOT_WHOLE", "HELPER_UNREADABLE", "DEFAULTS_PENDING", "RESERVE_UNREADABLE", "CONFIRM_NEEDED"]);
  assert.deepEqual([...RESERVE_PANEL_CONTRACT.failure_codes], ["WRITE_NOT_CONFIRMED"]);
  assert.deepEqual([...RESERVE_PANEL_CONTRACT.result_prefixes], ["OK", "REFUSED", "FAILED", "WRITING"]);
});

test("the call builder: script.turn_on on the one script with exactly value and confirm; anything the script would refuse for its form builds nothing", () => {
  assert.deepEqual(reserveSetCall(10, false), reserveCall(10, false));
  assert.deepEqual(reserveSetCall(0, true), reserveCall(0, true));
  assert.deepEqual(reserveSetCall(80, false), reserveCall(80, false));
  for (const bad of [5.5, -1, 81, NaN, Infinity, "5", null, undefined, true, [5], {}]) assert.equal(reserveSetCall(bad, false), null, String(bad));
  assert.equal(reserveSetCall(5, "yes" as never), null);
  assert.equal(reserveSetCall(5, 1 as never), null);
  assert.equal(isReserveValue(0) && isReserveValue(80) && !isReserveValue(81) && !isReserveValue(-1) && !isReserveValue(2.5), true);
});

test("the allow-list accepts exactly that call; the plan allow-list refuses it, and this one refuses every plan call", () => {
  assert.equal(isReserveServiceCall(reserveCall(5, false)), true);
  assert.equal(isReserveServiceCall(reserveCall(5, true)), true);
  const ok = reserveCall(5, false);
  const variants: unknown[] = [
    null, undefined, 5, "script.turn_on", [], {},
    { ...ok, domain: "button" }, { ...ok, service: "turn_off" }, { ...ok, service: "toggle" }, { ...ok, service: "press" },
    { ...ok, data: { ...ok.data, entity_id: "script.ecco_plan_override_start" } },
    { ...ok, data: { ...ok.data, entity_id: "input_number.ecco_minimum_reserve_soc" } },
    { ...ok, data: { ...ok.data, entity_id: [SCRIPT_ID] } },
    { ...ok, data: { ...ok.data, extra: 1 } },
    { ...ok, data: { entity_id: SCRIPT_ID } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: 5 } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { confirm: false } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: 5, confirm: false, kind: "hold_battery" } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: 5, confirm: "true" } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: 5, confirm: 1 } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: "5", confirm: false } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: 5.5, confirm: false } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: 81, confirm: false } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: { value: -1, confirm: false } } },
    { ...ok, data: { entity_id: SCRIPT_ID, variables: [5, false] } },
    { ...ok, data: [SCRIPT_ID] },
  ];
  for (const v of variants) assert.equal(isReserveServiceCall(v), false, JSON.stringify(v));
  assert.equal(isPlanServiceCall(reserveCall(5, false), null), false, "the plan allow-list does not carry the reserve call");
  assert.equal(isPlanServiceCall(reserveCall(5, false), SCRIPT_ID), false, "not even when the guarded start is configured with the reserve script");
  for (const plan of [
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_start", variables: { kind: "hold_battery", expiry_min: 60 } } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_cancel", variables: { kind: "hold_battery" } } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_dump_to_grid_start_guarded" } },
  ]) assert.equal(isReserveServiceCall(plan), false, JSON.stringify(plan));
});

// ---- the read-back, in words --------------------------------------------------------------------------------------------------------------

test("every state of the read-back is said in words with its figures, and none of them says held or enforced", () => {
  const cases: [string, number | null, string][] = [
    ["MATCH", 5, "read 5 %, the same as the reserve ECCO's plan uses (5 %)"],
    ["BELOW", 0, "read 0 %, below the reserve ECCO's plan uses (5 %)"],
    ["ABOVE", 10, "read 10 %, above the reserve ECCO's plan uses (5 %)"],
    ["PENDING", null, "Waiting: the registers cannot be compared"],
    ["UNREADABLE", null, "cannot be read, so nothing can be said about them"],
  ];
  for (const [status, floor, words] of cases) {
    const states = reserveStates({ status, floor, reason: "because of a reason" });
    const t = panel(states).text();
    assert.ok(t.includes("data-readback=" + status), status + " marked");
    assert.ok(t.includes(words), status + ": " + words);
    const own = t.slice(t.indexOf('data-block="reserve"'));
    assert.ok(!BANNED.test(own), status + " says " + (BANNED.exec(own)?.[0] ?? ""));
    if (status === "MATCH" || status === "ABOVE") assert.ok(t.includes("A register reading is not proof of how the battery behaves."), status + " says a register is not behaviour");
    if (status === "BELOW") assert.ok(t.includes("the inverter has not been set to it"), "BELOW says the reserve is an ECCO setting for now");
    assert.ok(t.includes("because of a reason"), status + " shows the sensor's own reason");
  }
  assert.deepEqual([...FLOOR_STATUSES], ["MATCH", "BELOW", "ABOVE", "PENDING", "UNREADABLE"]);
});

test("the standing line (owner decision of 14 Dec 2026): in every status, word for word, saying what your reserve is and is not in this version", () => {
  const statuses: [string, Record<string, unknown>][] = [
    ["MATCH", reserveStates({ status: "MATCH", floor: 5 })],
    ["BELOW", reserveStates()],
    ["ABOVE", reserveStates({ status: "ABOVE", floor: 10 })],
    ["PENDING", reserveStates({ status: "PENDING", floor: null })],
    ["UNREADABLE", reserveStates({ status: "UNREADABLE", floor: null })],
    ["no read-back", reserveStates({ status: null })],
    ["no script", reserveStates({ script: false })],
    ["your reserve unreadable", reserveStates({ owner: "unavailable", effective: null })],
  ];
  for (const [name, states] of statuses) {
    const t = panel(states).text();
    assert.equal(t.split(STANDING).length - 1, 1, name + ": the sentence is drawn exactly once, word for word");
    assert.ok(t.includes("data-reserve-standing"), name + ": marked");
    const vm = buildReserveVM({ states: states as never, ownerEntity: OWNER_ID, scriptPresent: states[SCRIPT_ID] !== undefined, ui: emptyReserveUi(), nowMs: NOW_MS });
    assert.equal(vm.standing, STANDING, name + ": the model carries it, whatever it can read");
  }
  // what it says, in the owner's own terms
  assert.ok(STANDING.includes("is a setting inside ECCO's plan"), "a setting inside ECCO's plan");
  assert.ok(STANDING.includes("Ordinary use of the house can still take the battery below it"), "ordinary house use can still take the battery below it");
  assert.ok(STANDING.includes("it does nothing if Home Assistant is down"), "nothing happens if Home Assistant is down");
  assert.ok(STANDING.includes("An independent reserve is planned for a later version"), "an independent reserve is planned");
  // and it never claims the opposite: none of the words the panel must not use
  assert.ok(!BANNED.test(STANDING), "the standing line says " + (BANNED.exec(STANDING)?.[0] ?? ""));
  // the existing lines stay: the effect line and, for BELOW, the statement that the inverter has not been set to it
  const below = panel(reserveStates()).text();
  assert.ok(below.includes("Changing your reserve changes what ECCO's plan uses. It does not change the inverter."), "the effect line stays");
  assert.ok(below.includes("the inverter has not been set to it"), "the BELOW sentence stays");
  // with the panel off the card says none of it
  assert.ok(!panel(reserveStates(), { config: panelConfig({}, { reserve_panel: false }) }).text().includes("data-reserve-standing"));
});

test("the figures: your reserve, the plan reserve now and the inverter's floor registers, each with the honest word when it is unknown", () => {
  const t = panel(reserveStates()).text();
  assert.ok(t.includes('data-figure="reserve-own"') && t.includes(">5 %<"), "your reserve 5 %");
  assert.ok(t.includes('data-figure="reserve-plan"'), "plan reserve");
  assert.ok(t.includes('data-figure="reserve-floor"') && t.includes(">0 %<"), "floor 0 %");
  const unknown = panel(reserveStates({ effective: null, owner: "unavailable", status: "UNREADABLE" })).text();
  assert.ok(unknown.includes(">unknown<") && unknown.includes("cannot be read"), "unknown figures say unknown");
  assert.ok(!/NaN|undefined|null/.test(unknown), "no placeholder leaks");
});

test("a read-back that is not there says so and never invents a state; the warning sensor is read as what it says, no more", () => {
  for (const [opts, words] of [
    [{ status: null }, "The floor read-back was not found"],
    [{ status: "unavailable" }, "The floor read-back cannot be read"],
    [{ status: "unknown" }, "The floor read-back cannot be read"],
    [{ status: "HOLDING" }, "a state this card does not know (HOLDING)"],
    [{ flag: null }, "warning sensor was not found"],
    [{ flag: "unavailable" }, "warning sensor cannot be read"],
    [{ status: "BELOW", flag: "off" }, "The two floor read-back sensors disagree (BELOW, warning off)"],
    [{ status: "MATCH", floor: 5, flag: "on" }, "The two floor read-back sensors disagree (MATCH, warning on)"],
  ] as const) {
    const r = readFloorReadback(reserveStates(opts as never) as never);
    assert.equal(r.available, false, JSON.stringify(opts));
    assert.ok((r.problem ?? "").includes(words), JSON.stringify(opts) + " -> " + r.problem);
  }
  const on = readFloorReadback(reserveStates() as never);
  assert.equal(on.available, true);
  assert.ok(on.flagText.startsWith("Warning on"));
  const off = readFloorReadback(reserveStates({ status: "MATCH", floor: 5 }) as never);
  assert.ok(off.flagText.includes("it does not tell what the battery will do"), "Warning off is not read as proof");
  for (const l of RESERVE_CHIP_LABELS) assert.ok(!BANNED.test(l), l);
});

// ---- when the control is offered ------------------------------------------------------------------------------------------------------------

test("fail closed: each missing or unreadable input turns the control off, says why, and a press sends nothing", () => {
  const cases: [string, Record<string, unknown>, string][] = [
    ["script", reserveStates({ script: false }), "The guarded reserve script was not found"],
    ["owner unreadable", reserveStates({ owner: "unavailable" }), "Your reserve cannot be read"],
    ["owner missing", reserveStates({ owner: null }), "Your reserve cannot be read"],
    ["range", reserveStates({ min: null, max: null }), "allowed range of your reserve cannot be read"],
    ["first-run flag off", reserveStates({ firstRun: "off" }), "first-run defaults are still pending"],
    ["first-run flag unknown", reserveStates({ firstRun: "unknown" }), "first-run defaults are still pending"],
    ["first-run flag unavailable", reserveStates({ firstRun: "unavailable" }), "first-run defaults are still pending"],
    ["first-run flag missing", reserveStates({ firstRun: null }), "first-run defaults are still pending"],
    ["first-run flag junk", reserveStates({ firstRun: "ON " }), "first-run defaults are still pending"],
    ["result text missing", reserveStates({ result: null }), "result text was not found"],
    ["result text unavailable", reserveStates({ result: "unavailable" }), "result text cannot be read"],
    ["read-back missing", reserveStates({ status: null }), "floor read-back was not found"],
    ["warning sensor missing", reserveStates({ flag: null }), "warning sensor was not found"],
    ["sensors disagree", reserveStates({ status: "BELOW", flag: "off" }), "disagree"],
  ];
  for (const [name, states, why] of cases) {
    const p = panel(states);
    p.type("10");
    p.click(0);
    const t = p.text();
    assert.equal(p.sent.length, 0, name + ": nothing sent");
    assert.ok(t.includes("data-reserve-edit=off"), name + ": off");
    assert.ok(t.includes(why), name + ": " + why);
    const vm = buildReserveVM({ states: states as never, ownerEntity: OWNER_ID, scriptPresent: states[SCRIPT_ID] !== undefined, ui: emptyReserveUi(), nowMs: NOW_MS });
    assert.equal(vm.edit.enabled, false, name + ": the model turns the control off");
    assert.ok(/data-reserve-set \?disabled= @click/.test(t), name + ": the button carries the disabled binding (a boolean prints as nothing in the flattened text)");
  }
  const onlyEntity = panel(reserveStates(), { config: panelConfig({}, { reserve: "input_number.other" }) });
  onlyEntity.type("10");
  onlyEntity.click(0);
  assert.equal(onlyEntity.sent.length, 0);
  assert.ok(onlyEntity.text().includes("is not the helper the guarded reserve script writes"));
  const none = panel(reserveStates(), { config: panelConfig({}, { reserve: undefined }) });
  assert.ok(none.text().includes("No reserve entity is configured"));
  // PENDING and UNREADABLE are verdicts the read-back gives, not a missing read-back: the control stays offered
  for (const status of ["PENDING", "UNREADABLE", "MATCH", "ABOVE", "BELOW"]) {
    const p = panel(reserveStates({ status, floor: status === "MATCH" ? 5 : 0 }));
    assert.ok(p.text().includes("data-reserve-edit=on"), status + ": on");
  }
});

test("the typed value: only a whole percent inside the helper's range builds anything; the reason is said in words", () => {
  const range = { lo: 0, hi: 80 };
  assert.deepEqual(readDraft("12", range.lo, range.hi), { ok: true, value: 12 });
  assert.deepEqual(readDraft(" 0 ", range.lo, range.hi), { ok: true, value: 0 });
  for (const [v, code] of [["", "EMPTY"], ["abc", "NOT_A_NUMBER"], ["1e1", "NOT_A_NUMBER"], ["--5", "NOT_A_NUMBER"], ["5.5", "NOT_WHOLE"], ["-1", "OUT_OF_RANGE"], ["81", "OUT_OF_RANGE"]] as const) {
    const r = readDraft(v, range.lo, range.hi);
    assert.equal(r.ok, false, v);
    assert.equal((r as { code: string }).code, code, v);
  }
  assert.equal(readDraft("9", 10, 70).ok, false, "the helper's own narrower range counts");
  const narrow = panel(reserveStates({ min: 10, max: 70 }));
  narrow.type("9");
  assert.ok(narrow.text().includes("from 10 to 70 percent"));
  narrow.click(0);
  assert.equal(narrow.sent.length, 0);
  const same = panel(reserveStates());
  same.type("5");
  assert.ok(same.text().includes("This is already your reserve."));
  same.click(0);
  assert.equal(same.sent.length, 0);
});

// ---- raising, lowering, the Confirm ----------------------------------------------------------------------------------------------------------

test("a raise is one press: one call, no confirmation; the control waits for the answer and a second press sends nothing", () => {
  const p = panel(reserveStates());
  p.type("10");
  assert.ok(p.text().includes("Set to 10 %"));
  p.click(0);
  assert.deepEqual(p.sent, [reserveCall(10, false)]);
  assert.ok(p.refreshed() >= 2, "the card was asked to draw again");
  const t = p.text();
  assert.ok(t.includes("data-reserve-edit=off") && t.includes("Waiting for Home Assistant to answer the last request."));
  p.click(0);
  assert.equal(p.sent.length, 1);
});

test("a lowering needs the separate Confirm: the first press sends nothing and shows what changes; Confirm sends once with the confirmation; Keep sends nothing", () => {
  const p = panel(reserveStates());
  p.type("3");
  assert.ok(p.text().includes("Lower to 3 %"));
  p.click(0);
  assert.equal(p.sent.length, 0, "the first press builds no call");
  const t = p.text();
  assert.ok(t.includes("Lowering your reserve from 5 % to 3 %"), "the lowering text");
  assert.ok(t.includes("It does not change the inverter."), "and what it does not change");
  assert.ok(t.includes("Confirm: set 3 %") && t.includes("Keep 5 %"));
  p.click(1);
  assert.deepEqual(p.sent, [reserveCall(3, true)], "exactly one call, carrying the confirmation the person just gave");
  const k = panel(reserveStates());
  k.type("3");
  k.click(0);
  k.click(2);
  assert.equal(k.sent.length, 0);
  assert.ok(!k.text().includes("data-reserve-confirm-text"), "Keep removes the text");
  assert.ok(k.text().includes(">5<") || k.text().includes(".value=5"), "the field shows your reserve again");
});

test("a Confirm cannot be sent for a value it was not shown for, from a stale drawing, or without the first press", () => {
  const p = panel(reserveStates());
  p.type("3");
  p.click(0);
  p.type("2");
  assert.ok(!p.text().includes("data-reserve-confirm-text"), "a new value drops the old lowering text");
  assert.equal(handlersOf(p.draw()).filter((h) => h.attr === "@click").length, 1, "and offers no Confirm for it");
  // a direct call of the model with no first press: no call
  const vm = buildReserveVM({ states: reserveStates() as never, ownerEntity: OWNER_ID, scriptPresent: true, ui: typeDraft(emptyReserveUi(), "3"), nowMs: NOW_MS });
  assert.equal(pressConfirm(typeDraft(emptyReserveUi(), "3"), vm, NOW_MS).call, null);
  assert.equal(pressSet(typeDraft(emptyReserveUi(), "3"), vm, NOW_MS).call, null, "a lowering's first press never builds a call");
  // a stale drawing: draw, change the page state, press the old handler
  const s = panel(reserveStates());
  s.type("10");
  const old = handlersOf(s.draw()).filter((h) => h.attr === "@click")[0];
  s.type("11");
  old?.fn();
  assert.equal(s.sent.length, 0, "a handler of an earlier drawing does nothing");
});

test("a raise that stays below the reserve the plan uses (a power-cut reserve runs) asks first, and says the plan keeps its figure", () => {
  const p = panel(reserveStates({ effective: 80 }));
  p.type("20");
  p.click(0);
  assert.equal(p.sent.length, 0);
  assert.ok(p.text().includes("stays below the reserve ECCO's plan uses now (80 %)"));
  p.click(1);
  assert.deepEqual(p.sent, [reserveCall(20, true)]);
  // a raise to or above the plan's reserve does not ask
  const q = panel(reserveStates({ effective: 80 }));
  q.type("80");
  q.click(0);
  assert.deepEqual(q.sent, [reserveCall(80, false)]);
  // lowering while a power-cut reserve runs says so
  const r = panel(reserveStates({ owner: 30, effective: 80 }));
  r.type("20");
  r.click(0);
  assert.ok(r.text().includes("A power-cut reserve is running, so the plan keeps using 80 % until it ends."));
});

test("an unreadable plan reserve: a lowering is not offered at all (the script refuses it too), a raise still goes", () => {
  for (const effective of [null, "unavailable", "unknown", "abc"] as const) {
    const a = panel(reserveStates({ effective }));
    a.type("3");
    a.click(0);
    assert.equal(a.sent.length, 0, String(effective));
    assert.ok(a.text().includes("a lowering cannot be judged and is not offered"));
    const b = panel(reserveStates({ effective }));
    b.type("10");
    b.click(0);
    assert.deepEqual(b.sent, [reserveCall(10, false)], String(effective));
  }
});

test("when the script itself asks to confirm a value the card thought needed none, the next press shows the lowering text instead of guessing", () => {
  const states = reserveStates();
  const p = panel(states);
  p.type("10");
  p.click(0);
  (states as Record<string, unknown>)[RESULT_ID] = { state: TEXT.CONFIRM_NEEDED(5, 10) };
  const t = p.text();
  assert.ok(t.includes("data-readback-outcome=refused") && t.includes("asks you to confirm this change first"));
  assert.ok(t.includes("Lower to 10 %"), "the button now asks for the confirmation step");
  p.click(0);
  assert.equal(p.sent.length, 1, "the first press after the question builds no call");
  assert.ok(p.text().includes("data-reserve-confirm-text"));
  p.click(1);
  assert.deepEqual(p.sent, [reserveCall(10, false), reserveCall(10, true)]);
});

// ---- the script's answer ------------------------------------------------------------------------------------------------------------------

test("every text the script can leave is read: OK and NO CHANGE, each refusal code, the failure, WRITING, empty, unavailable and one the card does not know", () => {
  const rows: [string, string, string, string | null][] = [
    ["ok", TEXT.ok(10, 5), "ok", null],
    ["no change", TEXT.noChange(5), "ok", null],
    ["NOT_A_NUMBER", TEXT.NOT_A_NUMBER, "refused", "NOT_A_NUMBER"],
    ["OUT_OF_RANGE", TEXT.OUT_OF_RANGE, "refused", "OUT_OF_RANGE"],
    ["NOT_WHOLE", TEXT.NOT_WHOLE, "refused", "NOT_WHOLE"],
    ["HELPER_UNREADABLE", TEXT.HELPER_UNREADABLE, "refused", "HELPER_UNREADABLE"],
    ["DEFAULTS_PENDING", TEXT.DEFAULTS_PENDING, "refused", "DEFAULTS_PENDING"],
    ["RESERVE_UNREADABLE", TEXT.RESERVE_UNREADABLE, "refused", "RESERVE_UNREADABLE"],
    ["CONFIRM_NEEDED", TEXT.CONFIRM_NEEDED(5, 3), "refused", "CONFIRM_NEEDED"],
    ["WRITE_NOT_CONFIRMED", TEXT.WRITE_NOT_CONFIRMED(10), "failed", "WRITE_NOT_CONFIRMED"],
    ["WRITING", TEXT.writing(10), "writing", null],
    ["empty", "", "none", null],
    ["unknown state", "unknown", "none", null],
    ["a code the card does not know", `REFUSED SOMETHING_NEW ${"2026-11-29 14:05:00"} - x`, "unknown", null],
    ["text of no known kind", "reserve set to 5", "unknown", null],
  ];
  for (const [name, text, kind, code] of rows) {
    const r = readResult(reserveStates({ result: text }) as never);
    assert.equal(r.kind, kind, name);
    assert.equal(r.code, code, name);
    assert.ok(r.lead.length > 10, name + ": a lead sentence");
    assert.ok(!BANNED.test(r.lead), name + ": " + r.lead);
    if (kind !== "none") assert.equal(r.text, text.replace(/\s+/g, " ").trim(), name + ": the script's own text, verbatim");
  }
  assert.equal(readResult(reserveStates({ result: "unavailable" }) as never).kind, "unavailable");
  assert.equal(readResult(reserveStates({ result: null }) as never).kind, "unavailable");
  assert.ok(readResult(reserveStates({ result: TEXT.OUT_OF_RANGE }) as never).lead.startsWith("Refused"));
});

test("an answer is read as the answer to this page's request only when the text CHANGED, and is read back against the helper, never taken on trust", () => {
  const states = reserveStates();
  const p = panel(states);
  p.type("10");
  p.click(0);
  assert.ok(p.text().includes('data-reserve-request="waiting"'));
  // the same old text is not an answer
  assert.ok(!p.text().includes("data-reserve-request=\"answered\""));
  (states as Record<string, unknown>)[RESULT_ID] = { state: TEXT.ok(10, 5) };
  let t = p.text();
  assert.ok(t.includes("data-readback-outcome=not_confirmed") && t.includes("NOT confirmed: Home Assistant reported OK, but your reserve reads 5 % now, not 10 %."));
  assert.ok(t.includes("Last answer: " + TEXT.ok(10, 5)));
  (states as Record<string, unknown>)[OWNER_ID] = { state: "10", attributes: { min: 0, max: 80 } };
  t = p.text();
  assert.ok(t.includes("data-readback-outcome=confirmed") && t.includes("Confirmed: your reserve reads 10 %."));
  // a refusal is not called a success, and a failure says the helper is the thing to check
  (states as Record<string, unknown>)[RESULT_ID] = { state: TEXT.WRITE_NOT_CONFIRMED(10) };
  t = p.text();
  assert.ok(t.includes("data-readback-outcome=not_confirmed") && t.includes("Check it in Home Assistant's settings."));
  (states as Record<string, unknown>)[RESULT_ID] = { state: TEXT.writing(10) };
  assert.ok(p.text().includes("data-readback-outcome=pending"));
  for (const [text, words] of [
    [TEXT.OUT_OF_RANGE, "Refused: the value is outside the allowed range. Nothing was written."],
    [TEXT.NOT_WHOLE, "Refused: the value must be a whole percent."],
    [TEXT.HELPER_UNREADABLE, "your reserve (or its range) cannot be read"],
    [TEXT.DEFAULTS_PENDING, "first-run defaults are still pending"],
    [TEXT.RESERVE_UNREADABLE, "a lowering cannot be judged"],
  ] as const) {
    (states as Record<string, unknown>)[RESULT_ID] = { state: text };
    const u = p.text();
    assert.ok(u.includes("data-readback-outcome=refused") && u.includes(words), words);
  }
});

test("no answer after the wait is said, and the control comes back", () => {
  const states = reserveStates();
  const cell = newReserveCell();
  const first = panel(states, { cell });
  first.type("10");
  first.click(0);
  const later = panel(states, { cell, nowMs: NOW_MS + ANSWER_WAIT_MS + 1 });
  const t = later.text();
  assert.ok(t.includes('data-reserve-request="no_answer"') && t.includes("No answer after 30 seconds"));
  assert.ok(t.includes("data-reserve-edit=on"));
  const soon = panel(states, { cell, nowMs: NOW_MS + ANSWER_WAIT_MS - 1 });
  assert.ok(soon.text().includes('data-reserve-request="waiting"'));
});

// ---- the opt-in and the section --------------------------------------------------------------------------------------------------------------

test("the panel exists only with plan.reserve_panel exactly true: any other value leaves the plan section byte for byte as it was", () => {
  const states = reserveStates();
  const without = flatten(renderPlanSection(panelConfig({}, { reserve_panel: undefined }) as never, states as never, NOW_MS, renderPlanControls(() => undefined)));
  const noRenderer = flatten(renderPlanSection(panelConfig({}, { reserve_panel: undefined }) as never, states as never, NOW_MS, renderPlanControls(() => undefined), undefined));
  assert.equal(without, noRenderer);
  assert.ok(!without.includes('data-block="reserve"'));
  for (const v of [false, "true", 1, null, {}, []]) {
    const cfg = panelConfig({}, { reserve_panel: v });
    const t = flatten(renderPlanSection(cfg as never, states as never, NOW_MS, renderPlanControls(() => undefined), renderReservePanel(() => undefined, () => undefined, newReserveCell())));
    assert.equal(t, without, "reserve_panel " + JSON.stringify(v));
  }
  const on = flatten(renderPlanSection(panelConfig() as never, states as never, NOW_MS, renderPlanControls(() => undefined), renderReservePanel(() => undefined, () => undefined, newReserveCell())));
  assert.ok(on.includes('data-block="reserve"') && on.length > without.length);
  // with the guarded controls present (the compact view) the section is the same text once the panel's own text is taken out
  const full = helperStates(scriptStates(reserveStates()));
  const cell = newReserveCell();
  const sectionOn = flatten(renderPlanSection(panelConfig() as never, full as never, NOW_MS, renderPlanControls(() => undefined), renderReservePanel(() => undefined, () => undefined, cell)));
  const sectionOff = flatten(renderPlanSection(panelConfig({}, { reserve_panel: undefined }) as never, full as never, NOW_MS, renderPlanControls(() => undefined)));
  const own = flatten(renderReservePanel(() => undefined, () => undefined, cell)({ config: panelConfig() as never, states: full as never, nowMs: NOW_MS }));
  assert.ok(own.length > 600 && sectionOn.includes(own), "the panel's text stands in the section");
  assert.equal(sectionOn.replace(own, ""), sectionOff, "the section outside the panel is untouched");
  assert.ok(sectionOn.includes('aria-label="Plan, with guarded controls"') && sectionOff.includes('aria-label="Plan, with guarded controls"'));
  // show_plan off: nothing at all
  assert.equal(flatten(renderPlanSection({ ...panelConfig(), show_plan: false } as never, states as never, NOW_MS, undefined, renderReservePanel(() => undefined, () => undefined, newReserveCell()))), "");
});

test("the panel is part of the guarded view whether or not the plan helpers exist, and the read-only label is kept only without it", () => {
  const states = reserveStates();
  const bare = flatten(renderPlanSection(panelConfig({}, { reserve_panel: undefined }) as never, states as never, NOW_MS, undefined, undefined));
  assert.ok(bare.includes('aria-label="Plan, read only"'));
  const withPanel = flatten(renderPlanSection(panelConfig() as never, states as never, NOW_MS, undefined, renderReservePanel(() => undefined, () => undefined, newReserveCell())));
  assert.ok(withPanel.includes('aria-label="Plan, with guarded controls"') && withPanel.includes('data-block="reserve"') && !withPanel.includes("Read only"));
});

// ---- the real card, end to end ----------------------------------------------------------------------------------------------------------------

test("the panel passes every end-to-end check of the real card", () => {
  assert.deepEqual(reservePanelProblems(Card as never), []);
});

test("the real card sends the reserve call and the plan path does not carry it; two cards do not share their page state", () => {
  const states = reserveStates();
  const mk = () => {
    const calls: unknown[][] = [];
    const card = new Card();
    card.setConfig(panelConfig());
    card.hass = { states, callService: (...a: unknown[]) => { calls.push(a); return Promise.resolve(); } };
    return { card, calls, view: () => (card as unknown as { _renderPlan(): unknown })._renderPlan() };
  };
  const a = mk();
  const b = mk();
  const typeInto = (c: ReturnType<typeof mk>, v: string) => (handlersOf(c.view()).find((h) => h.attr === "@input")?.fn as unknown as (e: unknown) => void)({ target: { value: v } });
  typeInto(a, "12");
  assert.ok(flatten(a.view()).includes("Set to 12 %"));
  assert.ok(!flatten(b.view()).includes("Set to 12 %"), "the other card keeps its own page state");
  handlersOf(a.view()).filter((h) => h.attr === "@click")[0]?.fn();
  assert.deepEqual(a.calls, [["script", "turn_on", reserveCall(12, false).data]]);
  assert.equal(b.calls.length, 0);
});

// ---- the sources ----------------------------------------------------------------------------------------------------------------------------------

function listSrc(dir: string): string[] {
  const out: string[] = [];
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...listSrc(p));
    else if (/\.ts$/.test(name)) out.push(p);
  }
  return out;
}

test("sources: only reserveActions.ts names the guarded script; no panel file calls a service, reads hass, builds an id from pieces or says confirm true", () => {
  const files = listSrc(join(root, "src"));
  assert.ok(files.length > 15);
  for (const f of files) {
    const text = readFileSync(f, "utf8");
    const named = /reserve_set(?![A-Za-z0-9_])/.test(text);
    assert.equal(named, f.endsWith("reserveActions.ts"), f + (named ? " names the script" : " does not"));
    assert.ok(!/ecco_reserve_?(?:['"`]|\$\{)/.test(text), f + " builds an id from pieces");
  }
  const actions = src("plan/reserveActions.ts");
  assert.ok(!/["']?confirm["']?\s*[:=]\s*(?:true\b|True\b|!0|1\b|["'](?:true|True)["'])/.test(actions), "no literal confirm true in the one caller file");
  for (const f of ["plan/reserveModel.ts", "plan/reservePanel.ts", "plan/reserveActions.ts"]) {
    const c = code(f);
    assert.ok(!/callService|\bhass\b|\bfetch\s*\(|innerHTML|localStorage|\bDate\b|Math\.random|\bdocument\b|\bwindow\b/.test(c), f + " touches the service layer, the clock or the page");
    assert.ok(!/button\.press|"press"|"switch"|set_value|"esphome"|\bdomain:\s*"(?!script")/.test(c) && !(f !== "plan/reservePanel.ts" && /"button"/.test(c)), f + " names another service or domain");
  }
  const panelCode = code("plan/reservePanel.ts");
  assert.equal((panelCode.match(/@click=/g) ?? []).length, 3, "three click handlers: Set, Confirm, Keep");
  assert.equal((panelCode.match(/@input=/g) ?? []).length, 1, "one input handler");
  assert.equal((panelCode.match(/@[a-z-]+=/g) ?? []).length, 4, "no other handler");
  // the plan section files keep their rules: the view draws only, controls.ts keeps its two handlers, the plan allow-list is untouched
  assert.ok(!/@[a-z-]+=/.test(code("plan/view.ts")), "view.ts adds no handler");
  assert.equal((code("plan/controls.ts").match(/@click=/g) ?? []).length, 2);
  assert.ok(!/reserve/i.test(code("plan/planActions.ts")), "planActions.ts knows nothing of the reserve script");
});

test("sources: none of the panel's words says held, enforced or protected (every string of the model and the view)", () => {
  for (const f of ["plan/reserveModel.ts", "plan/reservePanel.ts"]) {
    const strings = [...code(f).matchAll(/"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\]|\\.)*)`/g)].map((m) => m[1] ?? m[2] ?? "");
    for (const s of strings) assert.ok(!BANNED.test(s), f + ": " + s.slice(0, 80));
  }
});

test("the page state: typing, pressing and keeping are pure and leave the old state alone", () => {
  const a: ReserveUi = emptyReserveUi();
  const b = typeDraft(a, "7");
  assert.equal(a.draft, null);
  assert.equal(b.draft, "7");
  assert.deepEqual(pressKeep({ draft: "3", confirming: { value: 3 }, sent: null }), { draft: null, confirming: null, sent: null });
  const vm = buildReserveVM({ states: reserveStates() as never, ownerEntity: OWNER_ID, scriptPresent: true, ui: b, nowMs: NOW_MS });
  assert.equal(vm.edit.action, "set");
  assert.equal(vm.edit.value, 7);
  void EFFECTIVE_ID;
  void FLAG_ID;
  void STATUS_ID;
});
