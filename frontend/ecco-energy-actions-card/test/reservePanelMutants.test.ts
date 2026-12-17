import { test } from "node:test";
import assert from "node:assert/strict";
import { loadFreshCard, loadMutantCard } from "./support/mutantCard.ts";
import { reservePanelProblems } from "./support/reservePanelProbe.ts";

// Source mutants of the reserve panel: each removes or reverses ONE safety-relevant line and the same end-to-end checks that the real card passes
// (test/support/reservePanelProbe.ts) must then find a problem. A mutant that survives would be a check that cannot fail.

const MUTANTS: { name: string; file: string; find: string; put: string }[] = [
  { name: "a lowering asks for no confirmation (the first press sends)", file: "plan/reserveModel.ts",
    find: " else if (serverAsked || (plan.known && plan.value !== null && (value < ownerNow || value < plan.value))) {", put: " else if (serverAsked) {" },
  { name: "a raise that stays below the plan reserve asks for nothing", file: "plan/reserveModel.ts",
    find: "(value < ownerNow || value < plan.value)", put: "(value < ownerNow)" },
  { name: "the first press of a raise carries the confirmation", file: "plan/reserveModel.ts",
    find: "const call = reserveSetCall(e.value, false);", put: "const call = reserveSetCall(e.value, true);" },
  { name: "the Confirm press carries no confirmation", file: "plan/reserveModel.ts",
    find: "const call = reserveSetCall(e.value, confirmed);", put: "const call = reserveSetCall(e.value, false);" },
  { name: "the first press of a lowering never shows the lowering text", file: "plan/reserveModel.ts",
    find: "if (e.action === \"lower_confirm\") return { ui: { draft: ui.draft, confirming: { value: e.value }, sent: ui.sent }, call: null };", put: "" },
  { name: "the call carries a variable the script does not take", file: "plan/reserveActions.ts",
    find: "variables: { value, confirm: confirmed }", put: "variables: { value, confirm: confirmed, extra: 1 }" },
  { name: "the allow-list accepts another script", file: "plan/reserveActions.ts",
    find: "if (d.entity_id !== RESERVE_SCRIPT_ID) return false;", put: "" },
  { name: "the allow-list accepts a call without its confirm variable", file: "plan/reserveActions.ts",
    find: "if (keys.length !== 2 || !keys.includes(\"value\") || !keys.includes(\"confirm\")) return false;", put: "if (!keys.includes(\"value\")) return false;" },
  { name: "the allow-list accepts a value outside 0 to 80 or not whole", file: "plan/reserveActions.ts",
    find: "return isReserveValue(v.value) && typeof v.confirm === \"boolean\";", put: "return typeof v.confirm === \"boolean\";" },
  { name: "the card sends without checking its allow-list", file: "ecco-energy-actions-card.ts",
    find: "    if (!isReserveServiceCall(call)) return;\n", put: "" },
  { name: "the plan path also carries the reserve call", file: "ecco-energy-actions-card.ts",
    find: "if (!isPlanServiceCall(call, this._config?.dump_to_grid?.guarded_start)) return;", put: "if (!isPlanServiceCall(call, this._config?.dump_to_grid?.guarded_start) && !isReserveServiceCall(call)) return;" },
  { name: "the panel is shown without the opt-in", file: "plan/reservePanel.ts",
    find: "if (config?.plan?.reserve_panel !== true) return nothing;", put: "if (false) return nothing;" },
  { name: "the script is taken to exist when it is not found", file: "plan/reservePanel.ts",
    find: "scriptPresent: states[RESERVE_SCRIPT_ID] !== undefined,", put: "scriptPresent: true," },
  { name: "a press acts on a drawing the page has moved on from", file: "plan/reservePanel.ts",
    find: "if (cell.ui === drawn) apply(pressSet(drawn, vm, nowMs));", put: "apply(pressSet(drawn, vm, nowMs));" },
  { name: "an unavailable read-back does not turn the control off", file: "plan/reserveModel.ts",
    find: "else if (!readback.available) disabledWhy = ", put: "else if (false) disabledWhy = " },
  { name: "the first-run flag is not looked at", file: "plan/reserveModel.ts",
    find: 'else if (stateText(states, RESERVE_PANEL_IDS.first_run_flag) !== "on") {', put: "else if (false) {" },
  { name: "an unreadable result text does not turn the control off", file: "plan/reserveModel.ts",
    find: "else if (result.kind === \"unavailable\") disabledWhy =", put: "else if (false) disabledWhy =" },
  { name: "a lowering is offered while the plan reserve cannot be read", file: "plan/reserveModel.ts",
    find: "} else if (!plan.known && value < ownerNow) {", put: "} else if (false) {" },
  { name: "a value above the range is not noticed", file: "plan/reserveModel.ts",
    find: "if (n < lo || n > hi) return", put: "if (false) return" },
  { name: "a value that is not whole is not noticed", file: "plan/reserveModel.ts",
    find: "if (!Number.isInteger(n)) return", put: "if (false) return" },
  { name: "the request is never read as waiting", file: "plan/reserveModel.ts",
    find: "phase = inp.nowMs - sent.atMs > ANSWER_WAIT_MS ? \"no_answer\" : \"waiting\";", put: "phase = \"answered\";" },
  { name: "an OK is called confirmed without reading the helper", file: "plan/reserveModel.ts",
    find: "readbackOfRequest = now === sent.value", put: "readbackOfRequest = true" },
  { name: "the standing line is not drawn", file: "plan/reservePanel.ts",
    find: "        <p class=\"plan-reason reserve-standing\" data-reserve-standing role=\"note\">${vm.standing}</p>\n", put: "" },
  { name: "the standing line is drawn only while the read-back is available", file: "plan/reservePanel.ts",
    find: "<p class=\"plan-reason reserve-standing\" data-reserve-standing role=\"note\">${vm.standing}</p>",
    put: "${r.available ? html`<p class=\"plan-reason reserve-standing\" data-reserve-standing role=\"note\">${vm.standing}</p>` : nothing}" },
  { name: "the standing line forgets Home Assistant", file: "plan/reserveModel.ts",
    find: ", and it does nothing if Home Assistant is down. An independent", put: ". An independent" },
  { name: "the standing line forgets the later independent reserve", file: "plan/reserveModel.ts",
    find: " An independent reserve is planned for a later version.\",", put: "\"," },
  { name: "the standing line says the reserve is held", file: "plan/reserveModel.ts",
    find: "standing: \"Your reserve is a setting inside ECCO's plan.", put: "standing: \"Your reserve is held inside ECCO's plan." },
  { name: "the BELOW read-back says the reserve is held", file: "plan/reserveModel.ts",
    find: "\"For now your reserve is a setting inside ECCO:", put: "\"For now your reserve is held in ECCO:" },
];

test("the real card passes the reserve panel checks (the control for the mutants)", async () => {
  const Card = await loadFreshCard();
  assert.deepEqual(reservePanelProblems(Card), []);
});

for (const m of MUTANTS) {
  test("mutant caught: " + m.name, async () => {
    const Card = await loadMutantCard(m.file, m.find, m.put);
    const problems = reservePanelProblems(Card);
    assert.ok(problems.length > 0, "the checks passed on the mutant: " + m.name);
  });
}
