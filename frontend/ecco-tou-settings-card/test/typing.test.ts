// HA8 (the TOU typing exception recorded in the HA7 handover under NEEDS COORDINATOR 4): typing a value into the editor's input.
// What was found in real headless Chrome with the card's own bundle (reproduced on the bb0a4f34 bundle too, so it is neither the fold nor a stand-in artefact): the first keystroke that changes
// the gate of the panel (a value that becomes valid or invalid) makes the card rewrite the panel while the field has the focus. The browser then (1) takes the focus away, so the NEXT
// keystroke goes nowhere (typing "9" then "3" leaves "9", and on a phone the keyboard closes), and (2) fires `change` on the removed field from inside the rewrite, which made the card start a
// second rewrite and threw one NotFoundError per such keystroke. This file models both browser behaviours in the test shim (FakeRegion with enableBrowser()) and proves the fix:
// the focus and the selection are handed to the new field while the person types, a `change` from inside a rewrite starts no second rewrite, and a commit by tapping elsewhere never steals the focus.
// Each test below fails on the tree before this change (90e0c797).
import assert from "node:assert/strict";
import { describe, it } from "node:test";

import type { StatesLike } from "../src/types.ts";
import { FakeField, FakeRoot, installDomShim, makeEl } from "./dom-shim.ts";
import { NOW, baseStates, reviewed, withState } from "./fixtures.ts";

installDomShim();
const mod = await import("../src/ecco-tou-settings-card.ts");
const { EccoTouSettingsCard, CARD_TAG } = mod;
type Card = InstanceType<typeof EccoTouSettingsCard>;

const calm = (): StatesLike => withState(baseStates(), "input_boolean.ecco_cfg_edit_write_seen", "off");

function mount(states: StatesLike) {
  const card: Card = new EccoTouSettingsCard();
  card.now = () => NOW;
  card.setConfig({ type: `custom:${CARD_TAG}` });
  const root = (card as unknown as { shadowRoot: FakeRoot }).shadowRoot;
  card.hass = { states, callService: () => Promise.resolve(undefined) };
  return { card, root, set: (s: StatesLike) => { card.hass = { states: s, callService: () => Promise.resolve(undefined) }; } };
}

/** The editor open on slot 3 target SOC (value 20 in the box), the browser-like model on. */
function editing() {
  const m = mount(calm());
  m.root.dispatch("click", makeEl("button", { "data-action": "edit", "data-slot": "3", "data-setting": "target_soc" }));
  m.root.enableBrowser();
  const panel = m.root.regions.get("panel");
  assert.ok(panel, "the panel region exists");
  const field = (action = "value"): FakeField => {
    const f = panel.fields.find((x) => x.attrs.get("data-action") === action);
    assert.ok(f, `a ${action} field is drawn`);
    return f;
  };
  /** The person types `text` into the field that has the focus: its value and caret change, the browser fires `input`. */
  const type = (text: string): void => {
    const f = m.root.activeElement;
    assert.ok(f, "a field has the focus when the person types");
    f.value = text;
    f.selectionStart = f.selectionEnd = text.length;
    f.dirty = true;
    m.root.dispatch("input", f);
  };
  return { ...m, panel, field, type };
}

describe("typing into the editor's value field", () => {
  it("the first keystroke that makes the value valid rewrites the panel, and the focus and the caret go to the new field: nothing is thrown", () => {
    const t = editing();
    assert.match(t.panel.innerHTML, /data-action="review"[^>]*disabled/, "Review is disabled while the box holds the current value (no change)");
    const old = t.field();
    old.focus();
    const writes = t.panel.writes;
    assert.doesNotThrow(() => t.type("9"), "was: NotFoundError from the second rewrite that the change event started inside the first");
    assert.equal(t.panel.writes, writes + 1, "exactly one rewrite");
    const now = t.field();
    assert.notEqual(now, old, "the field was replaced");
    assert.equal(t.root.activeElement, now, "was: no field has the focus, so the next keystroke goes nowhere");
    assert.equal(now.value, "9", "the typed text is restored from the card's state");
    assert.deepEqual([now.selectionStart, now.selectionEnd], [1, 1], "the caret is where the person left it");
    assert.doesNotMatch(t.panel.innerHTML, /data-action="review"[^>]*disabled/, "Review is enabled: the gate changed, which is why the panel was rewritten");
  });

  it("the second digit lands in the new field: \"93\" is typed in two keystrokes and both stay", () => {
    const t = editing();
    t.field().focus();
    t.type("9");
    const writes = t.panel.writes;
    t.type("93");
    assert.equal(t.root.activeElement, t.field());
    assert.equal(t.field().value, "93");
    assert.equal(t.panel.writes, writes, "the second digit does not change the gate: no rewrite, the caret is never disturbed");
    assert.equal((t.card as unknown as { _draft: { value: string } })._draft.value, "93");
  });

  it("a value that turns invalid again (out of range) rewrites once more and the focus and a caret in the middle of the text are restored", () => {
    const t = editing();
    t.field().focus();
    t.type("9");
    const f = t.field();
    f.value = "935"; // the person put the caret between the 3 and the 5 and typed
    f.selectionStart = f.selectionEnd = 2;
    f.dirty = true;
    t.root.dispatch("input", f);
    assert.equal(t.root.activeElement, t.field());
    assert.deepEqual([t.field().selectionStart, t.field().selectionEnd], [2, 2]);
    assert.match(t.panel.innerHTML, /Target SOC must be/);
  });

  it("a change from inside a rewrite starts no second rewrite (the browser fires it when it removes a field with an unsaved change)", () => {
    const t = editing();
    t.field().focus();
    let dispatched = 0;
    const real = t.root.dispatch.bind(t.root);
    t.root.dispatch = (type: string, target: unknown): void => { if (type === "change") dispatched++; real(type, target); };
    t.type("9");
    assert.equal(dispatched, 1, "the browser model did fire `change` on the removed field");
    assert.equal(t.panel.rewriting, false, "no rewrite left open");
    assert.equal((t.card as unknown as { _draft: { value: string } })._draft.value, "9", "the change handler still read the typed value");
  });

  it("a commit by tapping elsewhere (a `change` that is not a keystroke) rewrites as before and never takes the focus back", () => {
    const t = editing();
    t.field().focus();
    t.type("9");
    const f = t.field();
    f.dirty = true;
    assert.equal(t.root.activeElement, f, "at `change` the browser still reports the field as focused: the focus is about to move elsewhere");
    t.root.dispatch("change", f);
    assert.equal(t.root.activeElement, null, "the commit rewrote the panel and the focus was NOT taken back from where the person tapped");
  });

  it("a keystroke while the focus is not in a text field of the panel (a button, nothing) hands the focus to nobody", () => {
    const t = editing();
    t.field().focus();
    t.type("9");
    const f = t.field();
    t.root.activeElement = null;
    f.value = "935";
    f.dirty = true;
    t.root.dispatch("input", f);
    assert.match(t.panel.innerHTML, /Target SOC must be/, "the gate changed and the panel was rewritten");
    assert.equal(t.root.activeElement, null);
  });
});

describe("typing the confirmation phrase of a reviewed plan", () => {
  it("the keystroke that completes the phrase turns Apply on: the rewrite keeps the focus in the phrase field", () => {
    const m = mount(calm());
    m.root.dispatch("click", makeEl("button", { "data-action": "edit", "data-slot": "3", "data-setting": "target_soc" }));
    (m.card as unknown as { _draft: unknown })._draft = { slot: 3, setting: "target_soc", value: "90" }; // the draft the Review of this card was made from
    m.set(reviewed(calm(), 3, "target_soc", "90", "20", "4321", 30)); // the editor's answer: a live plan for exactly that draft
    m.root.enableBrowser();
    const panel = m.root.regions.get("panel");
    assert.ok(panel);
    const phrase = panel.fields.find((x) => x.attrs.get("data-action") === "phrase");
    assert.ok(phrase, "the phrase field is drawn for a plan reviewed in this card");
    phrase.focus();
    const full = "SET SLOT 3 TARGET SOC 90 REVIEW 4321";
    const half = full.slice(0, 10);
    phrase.value = half;
    phrase.selectionStart = phrase.selectionEnd = half.length;
    phrase.dirty = true;
    const writes = panel.writes;
    m.root.dispatch("input", phrase);
    assert.equal(panel.writes, writes, "a partial phrase does not change the gate: no rewrite");
    assert.equal(m.root.activeElement, phrase);
    const typed = m.root.activeElement;
    assert.ok(typed);
    typed.value = full;
    typed.selectionStart = typed.selectionEnd = full.length;
    typed.dirty = true;
    assert.doesNotThrow(() => m.root.dispatch("input", typed));
    const now = panel.fields.find((x) => x.attrs.get("data-action") === "phrase");
    assert.ok(now);
    assert.equal(m.root.activeElement, now, "the focus is on the new phrase field");
    assert.equal(now.value, full);
    assert.doesNotMatch(panel.innerHTML, /data-action="apply"[^>]*disabled/, "Apply is enabled once the phrase matches");
  });
});

describe("what the fix does not do", () => {
  it("nothing outside the panel's text fields is ever focused, and the card adds no listener or call", async () => {
    const { readFileSync } = await import("node:fs");
    const { dirname, join } = await import("node:path");
    const { fileURLToPath } = await import("node:url");
    const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "..", "src", "ecco-tou-settings-card.ts"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'`])\/\/.*$/gm, "$1");
    assert.equal((src.match(/\.focus\(/g) ?? []).length, 1, "one focus call, in _refocus");
    assert.equal((src.match(/addEventListener\(\s*"/g) ?? []).length, 3, "still input, change and click");
    assert.equal((src.match(/\.querySelector\(/g) ?? []).length, 1, "still one querySelector call site");
    assert.match(src, /action === "value" \|\| action === "phrase" \|\| action === "ack-phrase"/);
  });
});
