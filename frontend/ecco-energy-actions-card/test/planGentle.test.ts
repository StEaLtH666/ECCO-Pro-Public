import { test, before } from "node:test";
import assert from "node:assert/strict";
import { transform } from "esbuild";
import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { GENTLE_IDS, GENTLE_STATUS_FALLBACK, buildGentleVM, gentleCurrentCall, gentleCurrentOptions, gentleFinishCall, gentleModeCall, gentleTargetCall, isGentleServiceCall } from "../src/plan/gentleAuto.ts";
import { isPlanServiceCall } from "../src/plan/planActions.ts";
import { renderPlanSection } from "../src/plan/view.ts";
import { renderPlanControls } from "../src/plan/controls.ts";
import { flatten, loadCardClass } from "./support/loadCard.ts";
import { NOW_MS, helperStates } from "./support/overrideFixtures.ts";
import { planConfig, planStates } from "./support/planFixtures.ts";
import { handlersOf, scriptStates } from "./support/controlsProbe.ts";

// The Gentle charging block of the plan section (Auto/Manual selector, current, target level, finish time, status sentence). What is proved here:
// the closed list of four helper writes (and that nothing else gets through the card's one checked method), the view model's reading of the
// package's entities, what each control sends, that Auto makes the current read only, that the block is absent without the package, and the
// source mutants of the list. The package's own behaviour is proved by home-assistant/tests/test_ecco_gentle_auto_controller.py.

const root = resolve(import.meta.dirname, "..");
const src = (f: string): string => readFileSync(join(root, "src", f), "utf8");
const BLOCK_COMMENT = /\/\*[\s\S]*?\*\//g;
const LINE_COMMENT = /^\s*\/\/.*$/gm;
const code = (f: string): string => src(f).replace(BLOCK_COMMENT, "").replace(LINE_COMMENT, "");
const noStrings = (f: string): string => code(f).replace(/"(?:[^"\\\n]|\\.)*"/g, '""');

let Card: Awaited<ReturnType<typeof loadCardClass>>;
before(async () => {
  Card = await loadCardClass();
});

const cfg = (): never => planConfig() as never;
type Patch = Record<string, unknown>;
const gentleStates = (patch: Patch = {}): Record<string, unknown> => ({
  [GENTLE_IDS.mode]: { state: "Manual" },
  [GENTLE_IDS.manual_current]: { state: "120.0" },
  [GENTLE_IDS.target_soc]: { state: "80.0" },
  [GENTLE_IDS.finish_time]: { state: "07:00:00" },
  [GENTLE_IDS.auto_request]: { state: "unavailable" },
  [GENTLE_IDS.status]: { state: "Ready: will charge at 120 A (Manual), which is enough to reach 80% by 07:00." },
  ...patch,
});
const withGentle = (patch: Patch = {}): Record<string, unknown> => ({ ...helperStates(scriptStates(planStates())), ...gentleStates(patch) });
const render = (states: Record<string, unknown>, sent: unknown[] = []) => renderPlanSection(cfg(), states as never, NOW_MS, renderPlanControls((c) => sent.push(c)));
type Fn = (e?: unknown) => void;
const ev = (value: string) => ({ target: { value } });
const byAttr = (tpl: unknown, attr: string) => handlersOf(tpl).filter((h) => h.attr === attr).map((h) => h.fn as unknown as Fn);

// ---- the closed list -------------------------------------------------------------------------------------------------------------------

test("the builders: 37 current values, 5 A to 185 A in steps of 5 A, and nothing else", () => {
  const options = gentleCurrentOptions();
  assert.equal(options.length, 37);
  assert.deepEqual([options[0], options[1], options[36]], [5, 10, 185]);
  for (const a of options) assert.deepEqual(gentleCurrentCall(a)?.data, { entity_id: GENTLE_IDS.manual_current, value: a }, String(a));
  for (const bad of [0, 4, 6, 7, 119, 121, 187, 190, 200, -5, 5.5, 120.5, NaN, Infinity, "", " ", "abc", "1e2", "-5", "120.5", "0120x", "1200", "five"]) assert.equal(gentleCurrentCall(bad), null, String(bad));
  assert.deepEqual(gentleCurrentCall(" 150 ")?.data, { entity_id: GENTLE_IDS.manual_current, value: 150 }, "a form field's text is trimmed");
  assert.deepEqual(gentleModeCall("Auto"), { domain: "input_select", service: "select_option", data: { entity_id: GENTLE_IDS.mode, option: "Auto" } });
  assert.deepEqual(gentleModeCall("Manual")?.data, { entity_id: GENTLE_IDS.mode, option: "Manual" });
  for (const bad of ["", "auto", "AUTO", "Automatic", "Off", " Auto", "Manual "]) assert.equal(gentleModeCall(bad), null, JSON.stringify(bad));
  assert.deepEqual(gentleTargetCall("80"), { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: 80 } });
  for (const ok of [0, 1, 100, "0", "100"]) assert.ok(gentleTargetCall(ok), String(ok));
  for (const bad of [-1, 101, 50.5, NaN, "", "-1", "101", "50.5", "abc", "1e1"]) assert.equal(gentleTargetCall(bad), null, String(bad));
  assert.deepEqual(gentleFinishCall("07:00"), { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: "07:00:00" } });
  assert.equal(gentleFinishCall("23:59:00")?.data["time"], "23:59:00");
  assert.equal(gentleFinishCall("00:00")?.data["time"], "00:00:00");
  for (const bad of ["", "7:00", "24:00", "07:60", "07:00:30", "07-00", "0700", "07:00 PM", "2026-12-06 07:00:00", "x"]) assert.equal(gentleFinishCall(bad), null, JSON.stringify(bad));
});

test("the allow-list takes exactly what the builders build, through the card's one checked method, and nothing else", () => {
  const built = [gentleModeCall("Auto"), gentleModeCall("Manual"), gentleCurrentCall(5), gentleCurrentCall(185), gentleTargetCall(0), gentleTargetCall(100), gentleFinishCall("07:00")];
  for (const c of built) {
    assert.ok(c);
    assert.ok(isGentleServiceCall(c) && isPlanServiceCall(c, null), JSON.stringify(c));
  }
  const cur = { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.manual_current, value: 120 } };
  assert.ok(isGentleServiceCall(cur));
  const variants: unknown[] = [
    null, undefined, 5, "input_number.set_value", [], {}, [cur],
    { ...cur, domain: "number" }, { ...cur, domain: "input_text" }, { ...cur, domain: "input_boolean", service: "turn_on" }, { ...cur, domain: "switch", service: "turn_on" },
    { ...cur, domain: "button", service: "press" }, { ...cur, domain: "script", service: "turn_on" }, { ...cur, service: "set_datetime" }, { ...cur, service: "increment" },
    { ...cur, extra: 1 },
    { ...cur, data: { ...cur.data, extra: 1 } }, { ...cur, data: { value: 120 } }, { ...cur, data: { entity_id: GENTLE_IDS.manual_current } },
    { ...cur, data: { entity_id: [GENTLE_IDS.manual_current], value: 120 } }, { ...cur, data: [cur.data] }, { ...cur, data: null },
    { ...cur, data: { entity_id: GENTLE_IDS.manual_current, value: "120" } }, { ...cur, data: { entity_id: GENTLE_IDS.manual_current, value: 4 } },
    { ...cur, data: { entity_id: GENTLE_IDS.manual_current, value: 125.5 } }, { ...cur, data: { entity_id: GENTLE_IDS.manual_current, value: 190 } },
    { ...cur, data: { entity_id: GENTLE_IDS.manual_current, value: NaN } }, { ...cur, data: { entity_id: GENTLE_IDS.manual_current, value: Infinity } },
    // the other Gentle helpers, the arm, the writer acknowledgement, the import ceiling and the mode helper's neighbours are NOT writable from the card
    { ...cur, data: { entity_id: "input_number.ecco_gentle_floor", value: 120 } },
    { ...cur, data: { entity_id: "input_number.ecco_gentle_import_ceiling", value: 11000 } },
    { ...cur, data: { entity_id: "input_number.ecco_gentle_normal_current", value: 185 } },
    { ...cur, data: { entity_id: "input_number.ecco_gentle_aim_buffer", value: 60 } },
    { ...cur, data: { entity_id: "input_number.ecco_plan_policy_hold_cap", value: 120 } },
    { domain: "input_boolean", service: "turn_on", data: { entity_id: "input_boolean.ecco_gentle_arm" } },
    { domain: "input_boolean", service: "turn_off", data: { entity_id: "input_boolean.ecco_gentle_legacy_writer_ack" } },
    { domain: "input_select", service: "select_option", data: { entity_id: "input_select.other", option: "Auto" } },
    { domain: "input_select", service: "select_option", data: { entity_id: GENTLE_IDS.mode, option: "Off" } },
    { domain: "input_select", service: "select_option", data: { entity_id: GENTLE_IDS.mode, option: "Auto", extra: true } },
    { domain: "input_select", service: "select_first", data: { entity_id: GENTLE_IDS.mode } },
    { domain: "input_select", service: "set_options", data: { entity_id: GENTLE_IDS.mode, options: ["Auto"] } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: "24:00:00" } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: "07:00:00", date: "2026-12-07" } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, datetime: "2026-12-07 07:00:00" } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: "input_datetime.ecco_plan_policy_skip_until", time: "07:00:00" } },
    { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: 101 } },
    { domain: "number", service: "set_value", data: { entity_id: "number.ecco_clock_dongle_ecco_grid_charge_current", value: 120 } },
  ];
  for (const v of variants) {
    assert.equal(isGentleServiceCall(v), false, "gentle: " + JSON.stringify(v));
    assert.equal(isPlanServiceCall(v, null), false, "plan: " + JSON.stringify(v));
    assert.equal(isPlanServiceCall(v, "script.g"), false, "plan with a guarded start: " + JSON.stringify(v));
  }
});

// ---- the view model -----------------------------------------------------------------------------------------------------------------

test("the view model reads the package's entities and says nothing it cannot read", () => {
  assert.equal(buildGentleVM({}), null, "no package, no block");
  for (const id of [GENTLE_IDS.mode, GENTLE_IDS.manual_current, GENTLE_IDS.target_soc, GENTLE_IDS.finish_time]) {
    const s = gentleStates() as Record<string, never>;
    delete s[id];
    assert.equal(buildGentleVM(s), null, "missing " + id);
  }
  const manual = buildGentleVM(gentleStates() as never);
  assert.deepEqual(manual, { mode: "Manual", modeReadable: true, manualCurrent: 120, autoCurrent: null, targetSoc: 80, finishTime: "07:00", status: "Ready: will charge at 120 A (Manual), which is enough to reach 80% by 07:00." });
  const auto = buildGentleVM(gentleStates({ [GENTLE_IDS.mode]: { state: "Auto" }, [GENTLE_IDS.auto_request]: { state: "135" } }) as never);
  assert.equal(auto?.mode, "Auto");
  assert.equal(auto?.autoCurrent, 135);
  assert.equal(buildGentleVM(gentleStates({ [GENTLE_IDS.mode]: { state: "Auto" }, [GENTLE_IDS.auto_request]: { state: "unavailable" } }) as never)?.autoCurrent, null, "no request: waiting");
  assert.equal(buildGentleVM(gentleStates({ [GENTLE_IDS.mode]: { state: "Manual" }, [GENTLE_IDS.auto_request]: { state: "135" } }) as never)?.autoCurrent, null, "an automatic request is not shown in Manual");
  for (const junk of ["unknown", "unavailable", "", "Off", "auto"]) {
    const vm = buildGentleVM(gentleStates({ [GENTLE_IDS.mode]: { state: junk } }) as never);
    assert.deepEqual([vm?.mode, vm?.modeReadable], ["Manual", false], junk);
  }
  for (const junk of ["unknown", "unavailable", "", "abc", "122", "0", "190", "-5", "1e2", "NaN"]) assert.equal(buildGentleVM(gentleStates({ [GENTLE_IDS.manual_current]: { state: junk } }) as never)?.manualCurrent, null, "manual " + junk);
  for (const junk of ["unknown", "", "101", "-1", "x", "NaN"]) assert.equal(buildGentleVM(gentleStates({ [GENTLE_IDS.target_soc]: { state: junk } }) as never)?.targetSoc, null, "target " + junk);
  assert.equal(buildGentleVM(gentleStates({ [GENTLE_IDS.target_soc]: { state: "0.0" } }) as never)?.targetSoc, 0, "0 is 'not set', a reading");
  for (const junk of ["unknown", "", "25:00:00", "7:00", "x"]) assert.equal(buildGentleVM(gentleStates({ [GENTLE_IDS.finish_time]: { state: junk } }) as never)?.finishTime, null, "finish " + junk);
  for (const junk of ["unknown", "unavailable", ""]) assert.equal(buildGentleVM(gentleStates({ [GENTLE_IDS.status]: { state: junk } }) as never)?.status, GENTLE_STATUS_FALLBACK, "status " + junk);
  assert.equal(buildGentleVM((() => { const s = gentleStates() as Record<string, never>; delete s[GENTLE_IDS.status]; return s; })() as never)?.status, GENTLE_STATUS_FALLBACK, "no status sensor");
});

// ---- the block ------------------------------------------------------------------------------------------------------------------------

test("without the Gentle helpers the section is exactly what it was (no block, no handler beyond the overrides)", () => {
  const plain = render(helperStates(scriptStates(planStates())));
  const text = flatten(plain);
  assert.ok(!text.includes('data-block="gentle"') && !text.includes("Gentle charging"));
  assert.ok(handlersOf(plain).every((h) => h.attr === "@click"));
  const withBlock = flatten(render(withGentle()));
  assert.ok(withBlock.includes('data-block="gentle"') && withBlock.includes("Gentle charging"));
  // the Gentle entities without the plan helpers: the section is the read-only one and no Gentle control appears
  const noPlan = { ...planStates(), ...gentleStates() };
  assert.equal(handlersOf(render(noPlan)).length, 0);
});

test("Manual: the mode buttons, a 37-value current, the target and the finish time, each sending exactly one checked call; Auto: the current is read only", () => {
  const sent: unknown[] = [];
  const tpl = render(withGentle(), sent);
  const text = flatten(tpl);
  for (const must of ["data-gentle-mode=Manual", "data-gentle-mode=Auto", 'data-gentle-input="current"', 'data-gentle-input="target"', 'data-gentle-input="finish"', "data-gentle-status", "Target battery level", "Finish by"]) assert.ok(text.includes(must), must);
  assert.ok(text.includes("Ready: will charge at 120 A (Manual)"), "the package's sentence is shown");
  assert.equal((text.match(/<option /g) ?? []).length, 37, "37 current values and no placeholder while the helper reads a valid value");
  assert.ok(!text.includes("data-gentle-auto-current"));
  const clicks = byAttr(tpl, "@click");
  const changes = byAttr(tpl, "@change");
  assert.ok(clicks.length >= 6 && changes.length === 3, "overrides' clicks plus the two mode buttons, and three change handlers");
  // the last two clicks are the mode buttons (Manual, Auto); the Gentle handlers are the ones that send input_select calls
  const before = sent.length;
  for (const f of clicks) f();
  const modeCalls = sent.slice(before).filter((c) => (c as { domain: string }).domain === "input_select");
  assert.deepEqual(modeCalls, [gentleModeCall("Manual"), gentleModeCall("Auto")]);
  sent.length = 0;
  const [curF, tgtF, finF] = changes as [Fn, Fn, Fn];
  curF(ev("150"));
  tgtF(ev("90"));
  finF(ev("06:30"));
  assert.deepEqual(sent, [gentleCurrentCall(150), gentleTargetCall(90), gentleFinishCall("06:30")]);
  assert.ok(sent.every((c) => isPlanServiceCall(c, null)));
  sent.length = 0;
  for (const f of [curF, tgtF, finF]) for (const bad of [undefined, ev(""), ev("abc"), ev("999"), { target: null }, { target: { value: 5 } }]) f(bad);
  curF(ev("122"));
  tgtF(ev("101"));
  finF(ev("25:00"));
  assert.deepEqual(sent, [], "an invalid value sends nothing");

  const sentAuto: unknown[] = [];
  const auto = render(withGentle({ [GENTLE_IDS.mode]: { state: "Auto" }, [GENTLE_IDS.auto_request]: { state: "135" }, [GENTLE_IDS.status]: { state: "Charging at 135 A (Auto), on track to reach 80% by 06:40." } }), sentAuto);
  const autoText = flatten(auto);
  assert.ok(autoText.includes("data-gentle-auto-current") && autoText.includes("135 A, chosen by ECCO (read only)"));
  assert.ok(!autoText.includes('data-gentle-input="current"') && !autoText.includes("<option "), "no manual current control in Auto");
  assert.equal(byAttr(auto, "@change").length, 2, "only the target and the finish time remain editable");
  assert.ok(autoText.includes("Charging at 135 A (Auto)"));
  assert.ok(flatten(render(withGentle({ [GENTLE_IDS.mode]: { state: "Auto" } }))).includes("waiting for measurements"), "Auto without a request says so");
  assert.ok(flatten(render(withGentle({ [GENTLE_IDS.mode]: { state: "unavailable" } }))).includes("The mode cannot be read, so ECCO treats it as Manual."));
  assert.ok(flatten(render(withGentle({ [GENTLE_IDS.manual_current]: { state: "unknown" } }))).includes("not set</option>"), "an unreadable manual current is not shown as a value");
});

test("a hostile status sentence is shown as text only", () => {
  const evil = "<img src=x onerror=alert(1)> Charging";
  const tpl = render(withGentle({ [GENTLE_IDS.status]: { state: evil } }));
  const statics = (v: unknown): string => {
    if (Array.isArray(v)) return v.map(statics).join("");
    const o = v as { strings?: readonly string[]; values?: unknown[] } | null;
    return o && o.strings && o.values ? o.strings.join("") + o.values.map(statics).join("") : "";
  };
  assert.ok(flatten(tpl).includes(evil), "shown");
  assert.ok(!statics(tpl).includes("onerror"), "never part of the markup");
});

test("through the real card: the four writes reach Home Assistant as helper services, and a forged call does not", () => {
  const calls: unknown[][] = [];
  const mk = (states: Record<string, unknown>) => {
    const card = new Card() as unknown as { render(): unknown; setConfig(c: unknown): void; hass?: unknown; _renderPlan(): unknown; _callPlanService(c: unknown): void };
    card.setConfig(planConfig());
    card.hass = { states, callService: (...a: unknown[]) => { calls.push(a); return Promise.resolve(); } };
    return card;
  };
  const realNow = Date.now;
  Date.now = () => NOW_MS;
  try {
    const card = mk(withGentle());
    const tpl = card._renderPlan();
    const changes = byAttr(tpl, "@change") as [Fn, Fn, Fn];
    changes[0](ev("95"));
    changes[1](ev("70"));
    changes[2](ev("05:45"));
    for (const f of byAttr(tpl, "@click")) f();
    const gentle = calls.filter((c) => String(c[0]).startsWith("input_"));
    assert.deepEqual(gentle.slice(0, 3), [
      ["input_number", "set_value", { entity_id: "input_number.ecco_gentle_request_manual", value: 95 }],
      ["input_number", "set_value", { entity_id: "input_number.ecco_gentle_manual_target_soc", value: 70 }],
      ["input_datetime", "set_datetime", { entity_id: "input_datetime.ecco_gentle_manual_window_end", time: "05:45:00" }],
    ]);
    assert.deepEqual(gentle.slice(3), [
      ["input_select", "select_option", { entity_id: "input_select.ecco_gentle_mode", option: "Manual" }],
      ["input_select", "select_option", { entity_id: "input_select.ecco_gentle_mode", option: "Auto" }],
    ]);
    calls.length = 0;
    for (const forged of [
      { domain: "input_number", service: "set_value", data: { entity_id: "input_number.ecco_gentle_floor", value: 5 } },
      { domain: "input_number", service: "set_value", data: { entity_id: "input_number.ecco_gentle_request_manual", value: 7 } },
      { domain: "input_boolean", service: "turn_on", data: { entity_id: "input_boolean.ecco_gentle_arm" } },
      { domain: "switch", service: "turn_on", data: { entity_id: "switch.ecco_clock_dongle_gentle_write_enable" } },
      { domain: "number", service: "set_value", data: { entity_id: "number.ecco_clock_dongle_ecco_grid_charge_current", value: 120 } },
      { domain: "button", service: "press", data: { entity_id: "button.start_dump_to_grid_now" } },
    ]) card._callPlanService(forged);
    assert.deepEqual(calls, []);
  } finally {
    Date.now = realNow;
  }
});

test("property sweep: whatever the Gentle entities hold and whatever a field says, the block never throws and sends only calls on the list", () => {
  let seed = 4711;
  const rnd = (): number => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
  const junk = ["unknown", "unavailable", "", "Auto", "Manual", "auto", "-5", "0", "4", "5", "120", "185", "187", "99999", "1e999", "NaN", "50.5", "<b>", "07:00:00", "24:00:00", "x"];
  const typed = ["", "abc", "0", "5", "7", "100", "101", "120", "122", "185", "190", "-1", "1e2", "07:00", "7:00", "25:00", "<img src=x onerror=alert(1)>"];
  for (let i = 0; i < 300; i++) {
    const patch: Patch = {};
    for (const id of Object.values(GENTLE_IDS)) if (rnd() < 0.5) patch[id] = { state: junk[Math.floor(rnd() * junk.length)] as string };
    const sent: unknown[] = [];
    const tpl = render(withGentle(patch), sent);
    for (const h of handlersOf(tpl)) (h.fn as unknown as Fn)(ev(typed[Math.floor(rnd() * typed.length)] as string));
    assert.ok(sent.every((c) => isPlanServiceCall(c, null)), "iteration " + i);
  }
});

// ---- static proofs --------------------------------------------------------------------------------------------------------------------

test("static: the Gentle view binds four kinds of event to checked builders and names no service, script, button, switch or inverter entity", () => {
  const view = noStrings("plan/gentleControls.ts");
  assert.equal([...view.matchAll(/@click=/g)].length, 1, "one click binding (the mode buttons, mapped)");
  assert.equal([...view.matchAll(/@change=/g)].length, 3, "three change bindings: current, target, finish");
  assert.equal([...view.matchAll(/<button/g)].length, 1);
  assert.equal([...view.matchAll(/<select/g)].length, 1);
  assert.equal([...view.matchAll(/<input/g)].length, 2);
  for (const call of ["gentleModeCall", "gentleCurrentCall", "gentleTargetCall", "gentleFinishCall"]) assert.equal([...view.matchAll(new RegExp("\\b" + call + "\\(", "g"))].length, 1, call + " is used once");
  for (const bad of [/callService/, /\bhass\b/, /\bDate\b/, /localStorage/, /sessionStorage/, /\bfetch\s*\(/, /\bdocument\s*[.[]/, /\bwindow\s*[.[]/, /innerHTML/, /unsafeHTML/, /\bsetInterval\b/, /\bsetTimeout\b/, /\bMath\.random\b/, /\basync\b|\bawait\b|\bPromise\b/]) assert.ok(!bad.test(view), "gentleControls.ts must not contain " + bad);
  assert.ok(!/"(?:button|switch|number|select|script|sensor|input_[a-z]+|esphome)\./.test(code("plan/gentleControls.ts")), "gentleControls.ts names no entity");
  const model = code("plan/gentleAuto.ts");
  assert.deepEqual([...new Set([...model.matchAll(/domain: "([a-z_]+)"/g)].map((m) => m[1]))].sort(), ["input_datetime", "input_number", "input_select"]);
  assert.deepEqual([...new Set([...model.matchAll(/service: "([a-z_]+)"/g)].map((m) => m[1]))].sort(), ["select_option", "set_datetime", "set_value"]);
  assert.ok(!/"(?:button|switch|number|script|esphome)\./.test(model), "no script, button, switch or inverter entity");
  assert.ok(!/input_boolean/.test(model), "no switch of any kind (the arm is not writable from the card)");
  const planFiles = readdirSync(join(root, "src", "plan")).sort();
  for (const f of ["gentleAuto.ts", "gentleControls.ts"]) assert.ok(planFiles.includes(f), f);
});

// ---- mutants of the closed list -------------------------------------------------------------------------------------------------------

async function loadModelMutant(find: string, put: string, times = 1): Promise<typeof import("../src/plan/gentleAuto.ts")> {
  const text = src("plan/gentleAuto.ts");
  const n = text.split(find).length - 1;
  assert.equal(n, times, "mutant anchor " + JSON.stringify(find.slice(0, 60)) + " found " + n + "x");
  const out = await transform(text.split(find).join(put), { loader: "ts", format: "esm", target: "node24" });
  return (await import("data:text/javascript;base64," + Buffer.from(out.code).toString("base64"))) as never;
}

const MODEL_MUTANTS: { label: string; find: string; put: string; times?: number }[] = [
  { label: "the list accepts any input_number entity", find: "(d.entity_id === GENTLE_IDS.manual_current && validCurrent(d.value)) || (d.entity_id === GENTLE_IDS.target_soc && validTarget(d.value))", put: "(typeof d.entity_id === \"string\" && d.entity_id.startsWith(\"input_number.\"))" },
  { label: "the list takes any current value", find: "(d.entity_id === GENTLE_IDS.manual_current && validCurrent(d.value))", put: "(d.entity_id === GENTLE_IDS.manual_current)" },
  { label: "the list takes any target value", find: "(d.entity_id === GENTLE_IDS.target_soc && validTarget(d.value))", put: "(d.entity_id === GENTLE_IDS.target_soc)" },
  { label: "the list takes any selector option", find: "&& (d.option === \"Manual\" || d.option === \"Auto\")", put: "" },
  { label: "the list takes any selector entity", find: "keys === \"entity_id,option\" && d.entity_id === GENTLE_IDS.mode &&", put: "keys === \"entity_id,option\" &&" },
  { label: "the list takes any finish time entity", find: "d.entity_id === GENTLE_IDS.finish_time && typeof d.time", put: "typeof d.time" },
  { label: "the list takes extra data", find: "return keys === \"entity_id,option\" &&", put: "return keys.startsWith(\"entity_id\") &&" },
  { label: "the list takes extra top-level keys", find: "if (Object.keys(call).sort().join(\",\") !== \"data,domain,service\") return false;", put: "" },
  { label: "the current is not held to the 5 A step", find: "v >= GENTLE_CURRENT_MIN && v <= GENTLE_CURRENT_MAX && v % GENTLE_CURRENT_STEP === 0", put: "v >= GENTLE_CURRENT_MIN && v <= GENTLE_CURRENT_MAX" },
  { label: "the current floor drops to 0 A", find: "export const GENTLE_CURRENT_MIN = 5;", put: "export const GENTLE_CURRENT_MIN = 0;" },
  { label: "the current ceiling rises past 185 A", find: "export const GENTLE_CURRENT_MAX = 185;", put: "export const GENTLE_CURRENT_MAX = 400;" },
  { label: "the target may exceed 100 percent", find: "v >= 0 && v <= 100;", put: "v >= 0 && v <= 1000;" },
  { label: "the finish time takes any text", find: "return TIME_RE.test(t) ?", put: "return t !== \"\" ?" },
  { label: "the mode builder takes any option", find: "return option === \"Manual\" || option === \"Auto\" ?", put: "return option !== \"\" ?" },
  { label: "an automatic request is shown in Manual", find: "autoCurrent: mode === \"Auto\" && auto", put: "autoCurrent: auto" },
  { label: "an unreadable mode is not reported", find: "modeReadable: rawMode === \"Auto\" || rawMode === \"Manual\",", put: "modeReadable: true," },
  { label: "an invalid manual current is shown as a value", find: "manualCurrent: cur !== null && validCurrent(cur) ? cur : null,", put: "manualCurrent: cur," },
];

// What the mutants are run against: the same behaviour checks as the tests above, on the module under test.
function modelProblems(m: typeof import("../src/plan/gentleAuto.ts")): string[] {
  const bad: string[] = [];
  const ok = (cond: boolean, what: string): void => {
    if (!cond) bad.push(what);
  };
  const built = [m.gentleModeCall("Auto"), m.gentleCurrentCall(120), m.gentleTargetCall(80), m.gentleFinishCall("07:00")];
  ok(built.every((c) => c !== null && m.isGentleServiceCall(c)), "a built call is not on the list");
  const cur = { domain: "input_number", service: "set_value", data: { entity_id: m.GENTLE_IDS.manual_current, value: 120 } };
  for (const [what, v] of Object.entries({
    other_entity: { ...cur, data: { entity_id: "input_number.ecco_gentle_floor", value: 120 } },
    other_number: { ...cur, data: { entity_id: "input_number.zzz", value: 120 } },
    step: { ...cur, data: { entity_id: m.GENTLE_IDS.manual_current, value: 121 } },
    low: { ...cur, data: { entity_id: m.GENTLE_IDS.manual_current, value: 0 } },
    high: { ...cur, data: { entity_id: m.GENTLE_IDS.manual_current, value: 190 } },
    big: { ...cur, data: { entity_id: m.GENTLE_IDS.manual_current, value: 400 } },
    target_high: { ...cur, data: { entity_id: m.GENTLE_IDS.target_soc, value: 101 } },
    target_huge: { ...cur, data: { entity_id: m.GENTLE_IDS.target_soc, value: 500 } },
    extra: { ...cur, data: { ...cur.data, extra: 1 } },
    top: { ...cur, extra: 1 },
    option: { domain: "input_select", service: "select_option", data: { entity_id: m.GENTLE_IDS.mode, option: "Off" } },
    selector: { domain: "input_select", service: "select_option", data: { entity_id: "input_select.other", option: "Auto" } },
    extra_select: { domain: "input_select", service: "select_option", data: { entity_id: m.GENTLE_IDS.mode, option: "Auto", extra: 1 } },
    finish_entity: { domain: "input_datetime", service: "set_datetime", data: { entity_id: "input_datetime.other", time: "07:00:00" } },
    finish_bad: { domain: "input_datetime", service: "set_datetime", data: { entity_id: m.GENTLE_IDS.finish_time, time: "99:00:00" } },
  })) ok(!m.isGentleServiceCall(v), "the list takes " + what);
  ok(m.gentleCurrentCall(121) === null && m.gentleCurrentCall(0) === null && m.gentleCurrentCall(190) === null && m.gentleCurrentCall(400) === null && m.gentleCurrentCall(185) !== null && m.gentleCurrentCall(5) !== null, "the current builder's range");
  ok(m.gentleTargetCall(101) === null && m.gentleTargetCall(500) === null && m.gentleTargetCall(100) !== null, "the target builder's range");
  ok(m.gentleFinishCall("junk") === null && m.gentleFinishCall("07:00") !== null, "the finish builder");
  ok(m.gentleModeCall("Off") === null && m.gentleModeCall("Auto") !== null, "the mode builder");
  const states = (extra: Record<string, { state: string }>) => ({
    [m.GENTLE_IDS.mode]: { state: "Manual" }, [m.GENTLE_IDS.manual_current]: { state: "120" }, [m.GENTLE_IDS.target_soc]: { state: "80" }, [m.GENTLE_IDS.finish_time]: { state: "07:00:00" },
    [m.GENTLE_IDS.auto_request]: { state: "135" }, ...extra,
  });
  ok(m.buildGentleVM(states({}))?.autoCurrent === null, "an automatic request is shown in Manual");
  ok(m.buildGentleVM(states({ [m.GENTLE_IDS.mode]: { state: "Auto" } }))?.autoCurrent === 135, "the automatic request is not shown in Auto");
  ok(m.buildGentleVM(states({ [m.GENTLE_IDS.mode]: { state: "unknown" } }))?.modeReadable === false, "an unreadable mode is not reported");
  ok(m.buildGentleVM(states({ [m.GENTLE_IDS.manual_current]: { state: "122" } }))?.manualCurrent === null, "an invalid manual current is shown as a value");
  return bad;
}

test("mutants of the Gentle list and model: each is caught", async () => {
  assert.deepEqual(modelProblems(await import("../src/plan/gentleAuto.ts")), [], "the real module passes its own checks");
  assert.ok(MODEL_MUTANTS.length >= 15);
  const survived: string[] = [];
  for (const mu of MODEL_MUTANTS) {
    const Mut = await loadModelMutant(mu.find, mu.put, mu.times ?? 1);
    if (modelProblems(Mut).length === 0) survived.push(mu.label);
  }
  assert.deepEqual(survived, []);
});

test("an equivalent rewrite of the status fallback survives (the checks look at behaviour, not at words)", async () => {
  const Eq = await loadModelMutant("The Gentle charge status is not available.", "The Gentle charging status cannot be read.");
  assert.deepEqual(modelProblems(Eq), []);
});

void gentleCurrentOptions;
