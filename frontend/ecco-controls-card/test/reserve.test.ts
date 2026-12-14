// The Your reserve panel's model: the Energy Actions card's reserve model judges, this card words it. These tests drive EVERY reason the model can give
// for switching the control off through the plain-words mapping (none may fall through), check that a lowering needs the separate Confirm, and that no
// register word, chip or amber warning of the old panel is printed on Production.
import { test } from "node:test";
import assert from "node:assert/strict";
import { productionViolations } from "../../ecco-design/src/wording.ts";
import { emptyReserveUi, pressConfirm, pressKeep, pressSet, typeDraft } from "../../ecco-energy-actions-card/src/plan/reserveModel.ts";
import type { ReserveUi } from "../../ecco-energy-actions-card/src/plan/reserveModel.ts";
import * as copy from "../src/copy.ts";
import { buildReservePanel, confirmWords, offReason } from "../src/model/reserve.ts";
import { CFG, NOW_MS, OWNER_ID, RESULT_ID, TEXT, calm, withStates } from "./support/fixtures.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";

const ui0: ReserveUi = emptyReserveUi();
const panel = (s: StatesLike, ui: ReserveUi = ui0, cfg = CFG) => buildReservePanel(cfg, s, NOW_MS, ui);

test("calm: your reserve 5 %, the plan uses 5 %, the control is on, no register word anywhere", () => {
  const p = panel(calm());
  assert.equal(p.summary, "5 % (planning limit).");
  assert.deepEqual([p.ownerText, p.planText, p.enabled, p.offWhy, p.notes], ["5 %", "5 %", true, null, []]);
  assert.equal(p.fieldAria, "Your reserve in percent, 0 to 80");
  assert.equal(p.fieldLabel, "Set your reserve (whole percent, 0 to 80)");
  assert.equal(p.fieldText, "5");
  assert.equal(p.setText, null, "nothing to set while the field shows the reserve it already is");
  assert.equal(p.autoOpen, false);
  assert.equal(p.shown, true);
  assert.equal(panel(calm(), ui0, { ...CFG, reserve_panel: false }).shown, false);
});

test("a raise sets at once (no confirm), a lowering shows its words and builds NO call until the separate Confirm", () => {
  const s = calm();
  let ui = typeDraft(ui0, "20");
  let p = panel(s, ui);
  assert.equal(p.setText, "Set to 20 %");
  const raise = pressSet(ui, p.vm, NOW_MS);
  assert.deepEqual(raise.call, { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_reserve_set", variables: { value: 20, confirm: false } } });

  ui = typeDraft(ui0, "2");
  p = panel(s, ui);
  assert.equal(p.setText, "Lower to 2 %");
  assert.equal(p.action, "lower_confirm");
  const first = pressSet(ui, p.vm, NOW_MS);
  assert.equal(first.call, null, "the first press of a lowering sends nothing");
  p = panel(s, first.ui);
  assert.deepEqual(p.confirm && [p.confirm.yes, p.confirm.keep], ["Confirm: set 2 %", "Keep 5 %"]);
  assert.equal(p.confirm!.text, "Lowering your reserve from 5 % to 2 % lets ECCO plan and start exports down to 2 %. It does not change the inverter.");
  assert.equal(p.autoOpen, true, "the confirm opens the panel");
  const second = pressConfirm(first.ui, p.vm, NOW_MS);
  assert.deepEqual(second.call, { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_reserve_set", variables: { value: 2, confirm: true } } });
  // a different value needs its own Confirm; Keep drops everything
  const retyped = typeDraft(first.ui, "1");
  assert.equal(pressConfirm(retyped, panel(s, retyped).vm, NOW_MS).call, null);
  const kept = pressKeep(first.ui);
  assert.equal(kept.draft, null);
  assert.equal(panel(s, kept).confirm, null);
});

test("the lowering words in the three cases, never mentioning the editor of the inverter table", () => {
  assert.equal(confirmWords(10, null, 5), "Lowering your reserve from 10 % to 5 % lets ECCO plan and start exports down to 5 %. It does not change the inverter.");
  assert.equal(confirmWords(10, 80, 5), "Lowering your reserve from 10 % to 5 % lets ECCO plan and start exports down to 5 %. It does not change the inverter. A power-cut reserve is running, so the plan keeps using 80 % until it ends.");
  assert.equal(confirmWords(5, 5, 5), "Home Assistant asked for a confirmation before setting your reserve to 5 %. Nothing is changed until you confirm.");
  assert.equal(confirmWords(5, 80, 60), "Your reserve 5 % to 60 % stays below the reserve ECCO's plan uses now (80 %), because a power-cut reserve is running.");
  for (const t of [confirmWords(10, null, 5), confirmWords(10, 80, 5), confirmWords(5, 5, 5), confirmWords(5, 80, 60)]) assert.deepEqual(productionViolations(t), [], t);
});

test("every reason the model gives for switching the control off maps to a plain sentence, and the control is off exactly then", () => {
  const cases: [string, StatesLike, keyof typeof copy.RESERVE_OFF][] = [
    ["no script", (() => { const s = calm(); delete s["script.ecco_reserve_set"]; return s; })(), "notSetUp"],
    ["owner unreadable", withStates(calm(), [[OWNER_ID, "unavailable", { min: 0, max: 80 }]]), "ownerUnreadable"],
    ["owner missing", (() => { const s = calm(); delete s[OWNER_ID]; return s; })(), "ownerUnreadable"],
    ["range unreadable", withStates(calm(), [[OWNER_ID, "5", {}]]), "rangeUnreadable"],
    ["first run", withStates(calm(), [["input_boolean.ecco_defaults_initialized", "off"]]), "firstRun"],
    ["result unreadable", withStates(calm(), [[RESULT_ID, "unavailable"]]), "resultUnavailable"],
    ["result missing", (() => { const s = calm(); delete s[RESULT_ID]; return s; })(), "resultUnavailable"],
    ["floor missing", (() => { const s = calm(); delete s["sensor.ecco_reserve_floor_status"]; return s; })(), "floorUnreadable"],
    ["floor unknown word", withStates(calm(), [["sensor.ecco_reserve_floor_status", "WHAT"]]), "floorUnreadable"],
    ["floor unavailable", withStates(calm(), [["sensor.ecco_reserve_floor_status", "unavailable"]]), "floorUnreadable"],
    ["flag missing", (() => { const s = calm(); delete s["binary_sensor.ecco_reserve_floor_registers_below_reserve"]; return s; })(), "floorUnreadable"],
    ["flag disagrees", withStates(calm(), [["binary_sensor.ecco_reserve_floor_registers_below_reserve", "on"]]), "floorUnreadable"],
  ];
  for (const [name, s, want] of cases) {
    const p = panel(s);
    assert.equal(p.enabled, false, name);
    assert.equal(p.offWhy, copy.RESERVE_OFF[want], name);
    assert.notEqual(p.offWhy, copy.RESERVE_OFF["other"], `${name}: the model's reason fell through to the generic sentence`);
    assert.deepEqual(productionViolations(p.offWhy as string), [], name);
  }
  // the reserve entity is not the helper the script writes
  const other = panel(calm(), ui0, { ...CFG, plan: { ...CFG.plan, reserve: "input_number.something_else" } });
  assert.equal(other.enabled, false);
  assert.equal(other.offWhy, copy.RESERVE_OFF["notSetUp"]);
  // waiting for the answer to the last request
  const s = calm();
  const typed = typeDraft(ui0, "20");
  const sent = pressSet(typed, panel(s, typed).vm, NOW_MS);
  const waiting = panel(s, sent.ui);
  assert.equal(waiting.enabled, false);
  assert.equal(waiting.offWhy, copy.RESERVE_OFF["waiting"]);
  assert.equal(waiting.request, "Sent: set your reserve to 20 %. Waiting for Home Assistant's answer.");
  assert.equal(waiting.autoOpen, true);
  // unknown reasons are never invented: a reason the table does not know is the generic sentence, and null stays null
  assert.equal(offReason("some new reason"), copy.RESERVE_OFF["other"]);
  assert.equal(offReason(null), null);
});

test("the answer to a request is read back against the helper, in words; a stale answer is never claimed", () => {
  const typed = typeDraft(ui0, "20");
  const before = calm();
  const sent = pressSet(typed, panel(before, typed).vm, NOW_MS);
  const ok = withStates(before, [[RESULT_ID, TEXT.ok(20, 5)], [OWNER_ID, "20", { min: 0, max: 80 }], ["sensor.ecco_plan_effective_reserve", "20"]]);
  assert.equal(panel(ok, sent.ui).request, "Sent: set your reserve to 20 %. Confirmed: your reserve reads 20 %.");
  const notConfirmed = withStates(before, [[RESULT_ID, TEXT.ok(20, 5)]]);
  assert.match(panel(notConfirmed, sent.ui).request as string, /NOT confirmed: Home Assistant reported OK, but your reserve reads 5 % now, not 20 %\./);
  for (const [code, text] of [["OUT_OF_RANGE", TEXT.OUT_OF_RANGE], ["NOT_WHOLE", TEXT.NOT_WHOLE], ["HELPER_UNREADABLE", TEXT.HELPER_UNREADABLE], ["DEFAULTS_PENDING", TEXT.DEFAULTS_PENDING], ["RESERVE_UNREADABLE", TEXT.RESERVE_UNREADABLE], ["NOT_A_NUMBER", TEXT.NOT_A_NUMBER]] as const) {
    const r = panel(withStates(before, [[RESULT_ID, text]]), sent.ui).request as string;
    assert.ok(r.includes(copy.RESERVE_ANSWERS[code] as string), `${code}: ${r}`);
    assert.deepEqual(productionViolations(r), [], r);
  }
  const failed = panel(withStates(before, [[RESULT_ID, TEXT.WRITE_NOT_CONFIRMED(20)]]), sent.ui).request as string;
  assert.ok(failed.includes("Not confirmed: your reserve did not read back as requested after the change."));
  const noChange = panel(withStates(before, [[RESULT_ID, TEXT.noChange(20)]]), sent.ui).request as string;
  assert.ok(noChange.includes("Home Assistant reports that your reserve already was that value."));
  const writing = panel(withStates(before, [[RESULT_ID, TEXT.writing(20)]]), sent.ui).request as string;
  assert.ok(writing.includes("the request has not finished"), writing);
  // 30 seconds without an answer
  const late = buildReservePanel(CFG, before, NOW_MS + 31_000, sent.ui).request as string;
  assert.equal(late, "Sent: set your reserve to 20 %. No answer after 30 seconds. Your reserve may or may not have changed: check the value above.");
  // nothing sent from this page: no claim about an old answer
  assert.equal(panel(withStates(before, [[RESULT_ID, TEXT.ok(20, 5)]])).request, null);
  for (const key of Object.keys(copy.RESERVE_ANSWERS)) assert.deepEqual(productionViolations(copy.RESERVE_ANSWERS[key] as string), [], key);
});

test("the notes: the inverter's own floor below your reserve, or the plan using another figure, in the owner's words; the register chips are gone", () => {
  const below = panel(withStates(calm(), [["sensor.ecco_reserve_floor_status", "BELOW", { floor_percent: 0, effective_reserve_percent: 5 }], ["binary_sensor.ecco_reserve_floor_registers_below_reserve", "on"]]));
  assert.deepEqual(below.notes, ["The inverter's own floor is below your reserve, so your reserve is a planning limit only."]);
  assert.equal(below.autoOpen, true);
  assert.equal(below.enabled, true, "the floor being below is information, not a block");
  const differs = panel(withStates(calm(), [["sensor.ecco_plan_effective_reserve", "80"]]));
  assert.deepEqual(differs.notes, ["The plan reserve is different from yours while an override is on."]);
  assert.equal(differs.planText, "80 %");
  const unreadable = panel(withStates(calm(), [["sensor.ecco_reserve_floor_status", "UNREADABLE", { floor_percent: 0, effective_reserve_percent: 5 }], ["binary_sensor.ecco_reserve_floor_registers_below_reserve", "on"]]));
  assert.deepEqual(unreadable.notes, ["The inverter's own floor cannot be read right now."]);
  // nothing the old panel printed about registers
  for (const p of [below, differs, unreadable, panel(calm())]) {
    const all = JSON.stringify([p.summary, p.ownerText, p.planText, p.offWhy, p.notes, p.problem, p.request, p.fieldLabel, p.fieldAria, p.setText, p.confirm]);
    assert.doesNotMatch(all, /register|Registers|Warning on|Warning off|chip/i);
  }
});

test("a typed value that cannot be set says why, in plain words", () => {
  const s = calm();
  for (const [typed, want] of [["", "Type a whole percent from 0 to 80."], ["abc", "That is not a number. Type a whole percent from 0 to 80."], ["2.5", "Your reserve must be a whole percent."], ["99", "Your reserve must be from 0 to 80 percent."], ["5", "This is already your reserve."]] as const) {
    const p = panel(s, typeDraft(ui0, typed));
    assert.equal(p.problem, want, typed);
    assert.equal(p.setText, null, typed);
    assert.deepEqual(productionViolations(p.problem as string), [], typed);
  }
  // a lowering that cannot be judged because the plan's reserve is unreadable is not offered
  const blind = panel(withStates(calm(), [["sensor.ecco_plan_effective_reserve", "unavailable"]]), typeDraft(ui0, "2"));
  assert.equal(blind.action, "blocked");
  assert.equal(blind.problem, "A lowering needs the reserve ECCO's plan uses, and that cannot be read right now.");
  assert.equal(blind.setText, null);
});

test("an unreadable reserve is -- (never 0) and says so", () => {
  const p = panel(withStates(calm(), [[OWNER_ID, "unavailable", { min: 0, max: 80 }]]));
  assert.deepEqual([p.owner, p.ownerText, p.summary], [null, "--", "Cannot be read right now."]);
  assert.equal(p.fieldText, "");
});
