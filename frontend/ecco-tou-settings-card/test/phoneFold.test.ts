// HA7 (the owner's final dashboard decision of 16 Dec 2026): the guarded time-slot editor folds on a phone. What is proved here, and what each test would have done on the tree before this change:
//   - the option is opt-in and validated (before: `phone_fold` was an unknown option and the card refused it);
//   - a card that is not a phone card, or not opted in, draws EXACTLY what it drew before: the default shell is byte for byte the old one and every region is equal at 600 px and above;
//   - at 390 px a calm card keeps its header, badges and status line and puts the six slots and the editor behind ONE heading button whose status line says whether all six slots are as saved;
//     nothing of the slots or the editor is in the DOM while folded;
//   - every reason the editor must stay open (an unsaved edit, a reviewed plan, a typed phrase, a write in flight, a refusal, a failure, the write-seen latch, a warning of its own, a slot that
//     is unavailable or stale) holds it open at 390 px, whatever the person tapped before, and a tap on a held card does nothing;
//   - the person's tap is kept for the page view, and the width crossing 600 px (a rotation) keeps an unsaved edit and the open state;
//   - a hand-made mutant list: removing any one reason makes the rule test fail.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

import { PHONE_FOLD_BELOW_PX } from "../../ecco-design/src/phonefold.ts";
import { FOLD_APPLIED, FOLD_CALM, FOLD_HINT, FOLD_LOOK, FOLD_TITLE, FOLD_UNSAVED, touFold } from "../src/fold.ts";
import type { TouFold } from "../src/fold.ts";
import { ACK_PHRASE, H_IN_FLIGHT, H_LOCK, H_RESULT, H_WRITE_SEEN, SCRIPT_REVIEW, context, dongleIds, editorView, londonMinutes, normalizeConfig, slotIds, slotView } from "../src/model.ts";
import { renderShell } from "../src/render.ts";
import type { PanelInput } from "../src/render.ts";
import type { Draft, StatesLike } from "../src/types.ts";
import { FakeRoot, installDomShim, makeEl } from "./dom-shim.ts";
import { NOW, PREFIX, applied, baseStates, reviewed, withEntity, withState } from "./fixtures.ts";

const SRC = join(dirname(fileURLToPath(import.meta.url)), "..", "src");
installDomShim();
const mod = await import("../src/ecco-tou-settings-card.ts");
const { EccoTouSettingsCard, CARD_TAG } = mod;
type Card = InstanceType<typeof EccoTouSettingsCard>;

const D = dongleIds(PREFIX);
const S3 = slotIds(PREFIX, 3);
/** The calm world of the idle healthy fixture, with the write-seen marker OFF (the fixture's own idle world leaves it ON, as a site does after an Apply). */
const calm = (): StatesLike => withState(baseStates(), H_WRITE_SEEN, "off");

interface Call { domain: string; service: string; data: unknown }
function hassWith(states: StatesLike, calls: Call[] = [], reject = false, callable = true): unknown {
  return {
    states,
    ...(callable ? { callService: (domain: string, service: string, data: unknown) => { calls.push({ domain, service, data }); return reject ? Promise.reject(new Error("refused by the test")) : Promise.resolve(undefined); } } : {}),
  };
}

function mount(states: StatesLike, cfg: Record<string, unknown> = { phone_fold: true }, width: number | null = 390, opts: { calls?: Call[]; reject?: boolean; callable?: boolean } = {}) {
  const card: Card = new EccoTouSettingsCard();
  card.now = () => NOW;
  card.setConfig({ type: `custom:${CARD_TAG}`, ...cfg });
  const root = (card as unknown as { shadowRoot: FakeRoot }).shadowRoot;
  const calls = opts.calls ?? [];
  const set = (s: StatesLike): void => { card.hass = hassWith(s, calls, opts.reject ?? false, opts.callable ?? true); };
  set(states);
  // the card reads its OWN width (clientWidth) when it is connected and when the resize observer fires; a node test has no observer, so it makes the same call the observer makes
  const setWidth = (x: number | null): void => {
    (card as unknown as { clientWidth: number }).clientWidth = x ?? 0;
    card.connectedCallback();
  };
  setWidth(width);
  return { card, root, calls, set, setWidth, tap: () => root.dispatch("click", makeEl("button", { "data-pfold-toggle": "" })) };
}
const fold = (m: ReturnType<typeof mount>): string => m.root.region("fold");
const bodyAttrs = (m: ReturnType<typeof mount>): Map<string, string> => (m.root.regions.get("foldbody") as unknown as { attrs: Map<string, string> }).attrs;
const modeOf = (m: ReturnType<typeof mount>): string | null => bodyAttrs(m).get("data-pfold-mode") ?? null;

function inputFor(states: StatesLike, over: Partial<PanelInput> = {}): PanelInput {
  const config = normalizeConfig({ type: `custom:${CARD_TAG}` });
  const now = new Date(NOW);
  const ctx = context(states, config, NOW, now);
  const slots = [1, 2, 3, 4, 5, 6].map((n) => slotView(states, config, n, NOW, londonMinutes(NOW), ctx));
  const editor = editorView(states, config, NOW, now, ctx, slots);
  return { config, states, editor, slots, ctx, draft: null, typed: "", ackTyped: "", sent: null, canCall: true, startInfo: false, lastError: null, nowMs: NOW, powerLabel: "Power", touEnabled: "on", configAgeText: "", ...over };
}

describe("the option", () => {
  it("phone_fold is opt-in: absent or false leaves no key, true is kept, anything else is refused", () => {
    assert.equal("phone_fold" in normalizeConfig({}), false);
    assert.equal("phone_fold" in normalizeConfig({ phone_fold: false }), false);
    assert.equal(normalizeConfig({ phone_fold: true }).phone_fold, true);
    for (const bad of ["yes", 1, null, "true", {}]) assert.throws(() => normalizeConfig({ phone_fold: bad }), /phone_fold must be true or false/, String(bad));
    assert.throws(() => normalizeConfig({ phone_fol: true }), /unknown option/);
  });

  it("the default shell is byte for byte the shell the card always had; an opted-in shell adds exactly the two fold regions", () => {
    const OLD = (title: string, styles: string, footer: string): string => `<style>${styles}</style>
<ha-card>
<div class="card">
<div class="hdr"><div class="title">${title}</div><div data-region="badges"></div></div>
<div data-region="status" aria-live="polite"></div>
<div data-region="slots"></div>
<div data-region="panel"></div>
<p class="small foot">${footer}</p>
</div>
</ha-card>`;
    assert.equal(renderShell("T", "S", "F"), OLD("T", "S", "F"));
    assert.equal(renderShell("T", "S", "F", false), OLD("T", "S", "F"));
    const folded = renderShell("T", "S", "F", true);
    assert.equal(folded.replace('<div data-region="fold"></div>\n<div data-region="foldbody">\n', "").replace('</div>\n</div>\n<p class="small foot">', '</div>\n<p class="small foot">'), OLD("T", "S", "F").replace('<div data-region="panel"></div>\n<p', '<div data-region="panel"></div>\n<p'));
    assert.ok(folded.includes('<div data-region="fold"></div>') && folded.includes('<div data-region="foldbody">'));
  });
});

describe("R1: not a phone, or not opted in: exactly as before", () => {
  const worlds: Array<[string, StatesLike]> = [
    ["calm", calm()], ["calm with the latch on", baseStates()], ["reviewed", reviewed(calm(), 3, "target_soc", "90", "20")], ["applied", applied(calm())], ["locked", withState(calm(), H_LOCK, "on")],
    ["busy", withState(calm(), H_IN_FLIGHT, "on")], ["unavailable", withEntity(calm(), H_RESULT, undefined)], ["a slot unavailable", withState(calm(), S3.soc, "unavailable")],
  ];
  it("at 600, 768, 1280 px and with the width unknown, an opted-in card's regions equal those of a card without the option, in every world", () => {
    for (const [name, s] of worlds) {
      const plain = mount(s, {}, null);
      for (const w of [PHONE_FOLD_BELOW_PX, 768, 820, 1280, 1920, null]) {
        const m = mount(s, { phone_fold: true }, w);
        for (const region of ["badges", "status", "slots", "panel"]) assert.equal(m.root.region(region), plain.root.region(region), `${name}: ${region} at ${w}`);
        assert.equal(fold(m), "", `${name}: no heading at ${w}`);
        assert.deepEqual([...bodyAttrs(m).keys()], [], `${name}: the wrapper carries no attribute at ${w}`);
      }
      assert.equal(plain.root.regions.has("fold"), false, "a card without the option has no fold region at all");
    }
  });

  it("at 390 px a card that is NOT opted in is drawn as before, whatever the world", () => {
    for (const [name, s] of worlds) {
      const a = mount(s, {}, 390);
      const b = mount(s, {}, 1280);
      for (const region of ["badges", "status", "slots", "panel"]) assert.equal(a.root.region(region), b.root.region(region), `${name}: ${region}`);
    }
  });
});

describe("the card measures itself: its own width, on a page that is itself under 600 px", () => {
  it("a card in a narrow column of a wide page (768 or 1280 px) is not a phone; the same card on a 390 px page is", () => {
    const m = mount(calm(), { phone_fold: true }, 390);
    assert.equal(modeOf(m), "folded", "a phone");
    const el = m.card as unknown as { clientWidth: number; ownerDocument?: unknown };
    for (const [own, page] of [[450, 768], [450, 1280], [499, 600]] as const) {
      el.ownerDocument = { defaultView: { innerWidth: page } };
      m.setWidth(own);
      assert.equal(modeOf(m), null, `${own} px card on a ${page} px page: plain, no fold chrome`);
      assert.equal(fold(m), "");
    }
    el.ownerDocument = { defaultView: { innerWidth: 390 } };
    m.setWidth(358);
    assert.equal(modeOf(m), "folded", "back on a phone page");
    el.ownerDocument = undefined;
    m.setWidth(450);
    assert.equal(modeOf(m), "folded", "no page information: the card's own width decides");
  });
});

describe("R2: the folded form", () => {
  it("a calm card at 390 px: ONE heading button with the status line, the slots and the editor not in the DOM, the header and the status line stay", () => {
    const m = mount(calm());
    assert.equal(modeOf(m), "folded");
    const head = fold(m);
    assert.equal((head.match(/<button/g) ?? []).length, 1, "one heading button");
    assert.match(head, /<button type="button" class="ecco-pfold__btn" id="ecco-pfold-tou-head" aria-expanded="false" aria-controls="ecco-pfold-tou-body" aria-disabled="false" data-pfold-toggle>/);
    assert.ok(head.includes(FOLD_TITLE) && head.includes(FOLD_HINT));
    assert.match(head, new RegExp(`data-pfold-status title="${FOLD_CALM}">${FOLD_CALM}</span>`));
    const a = bodyAttrs(m);
    assert.equal(a.get("id"), "ecco-pfold-tou-body");
    assert.equal(a.get("role"), "region");
    assert.equal(a.get("aria-labelledby"), "ecco-pfold-tou-head");
    assert.equal(a.get("hidden"), "", "hidden");
    assert.equal(m.root.region("slots"), "", "no slot is drawn");
    assert.equal(m.root.region("panel"), "", "no editor is drawn");
    assert.ok(m.root.region("status").includes("Ready to review an edit"), "the card's own status line stays");
    assert.ok(m.root.region("badges").includes("TOU master on"), "and so do the badges");
    assert.equal(m.root.region("slots").includes("data-action=\"edit\""), false);
  });

  it("the person's tap opens it (the slots and the editor come back, the status line goes), a second tap folds it again; the tap sends nothing", () => {
    const m = mount(calm());
    m.tap();
    assert.equal(modeOf(m), "open");
    assert.match(fold(m), /aria-expanded="true"/);
    assert.ok(!fold(m).includes("data-pfold-status"), "no status line once opened");
    assert.equal((m.root.region("slots").match(/data-action="edit"/g) ?? []).length, 18, "all six slots with their pens");
    assert.equal(bodyAttrs(m).has("hidden"), false);
    m.tap();
    assert.equal(modeOf(m), "folded");
    assert.equal(m.root.region("slots"), "");
    assert.equal(m.calls.length, 0, "no service call");
    const src = readFileSync(join(SRC, "ecco-tou-settings-card.ts"), "utf8").replace(/\/\/.*$/gm, "");
    assert.doesNotMatch(src, /localStorage|sessionStorage|document\.cookie|indexedDB/);
  });

  it("the status line says whether all six slots are as saved or an edit is not saved", () => {
    assert.equal(touFold(inputFor(calm())).status, FOLD_CALM);
    assert.equal(touFold(inputFor(calm(), { draft: { slot: 3, setting: "target_soc", value: "90" } })).status, FOLD_UNSAVED);
    assert.equal(touFold(inputFor(reviewed(calm(), 3, "target_soc", "90", "20"))).status, FOLD_UNSAVED);
    assert.equal(touFold(inputFor(applied(calm(), 60))).status, FOLD_APPLIED, "a fresh applied outcome (HA8: from 30 minutes on it is settled and the editor folds, see settled.test.ts)");
    assert.equal(touFold(inputFor(withState(calm(), D.supervisionStable, "off"))).status, FOLD_LOOK);
  });
});

describe("R3(b): held open", () => {
  const draft: Draft = { slot: 3, setting: "target_soc", value: "90" };
  const CASES: Array<[string, string, () => PanelInput]> = [
    ["editor", "unavailable (a required entity is missing)", () => inputFor(withEntity(calm(), H_RESULT, undefined))],
    ["editor", "locked", () => inputFor(withState(calm(), H_LOCK, "on"))],
    ["editor", "applying (in flight)", () => inputFor(withState(calm(), H_IN_FLIGHT, "on"))],
    ["editor", "a plan reviewed and waiting for its confirmation", () => inputFor(reviewed(calm(), 3, "target_soc", "90", "20"))],
    ["editor", "a fresh applied outcome on show (under 30 minutes: HA8 settled test)", () => inputFor(applied(calm(), 60))],
    ["editor", "a refusal on show", () => inputFor(withState(calm(), H_RESULT, "REFUSED - slot 3 is owned by another writer"))],
    ["editor", "a failure on show", () => inputFor(withState(calm(), H_RESULT, "FAILED - slot 3 target SOC: firmware readback disagrees"))],
    ["editor", "an uncertain outcome on show", () => inputFor(withState(calm(), H_RESULT, "UNCERTAIN - slot 3: the outcome could not be proven"))],
    ["draft", "an edit started and not saved", () => inputFor(calm(), { draft })],
    ["typed", "a confirmation phrase typed", () => inputFor(calm(), { typed: "SET SLOT 3" })],
    ["typed", "an acknowledgement phrase typed", () => inputFor(calm(), { ackTyped: ACK_PHRASE.slice(0, 4) })],
    ["sent", "a Review sent and not answered", () => inputFor(calm(), { sent: { kind: "review", ageSeconds: 2 } })],
    ["error", "the last service call did not complete", () => inputFor(calm(), { lastError: "the service refused" })],
    ["write-seen", "the write-seen latch on", () => inputFor(withState(calm(), H_WRITE_SEEN, "on"))],
    ["write-seen", "the write-seen latch unavailable", () => inputFor(withState(calm(), H_WRITE_SEEN, "unavailable"))],
    ["write-seen", "the write-seen latch unknown", () => inputFor(withState(calm(), H_WRITE_SEEN, "unknown"))],
    ["blocker", "supervision not stable", () => inputFor(withState(calm(), D.supervisionStable, "off"))],
    ["blocker", "the dongle is offline", () => inputFor(withState(calm(), D.telemetryOnline, "off"))],
    ["blocker", "Free Power owns the slots", () => inputFor(withState(calm(), D.fpActive, "on"))],
    ["blocker", "a write arm is on", () => inputFor(withState(calm(), D.writeEnable, "on"))],
    ["result", "the editor's result text is not recognised", () => inputFor(withState(calm(), H_RESULT, "WHAT IS THIS"))],
    ["read-only", "no service interface", () => inputFor(calm(), { canCall: false })],
    ["slot", "a slot value is unavailable", () => inputFor(withState(calm(), S3.soc, "unavailable"))],
    ["slot", "a slot value has no usable timestamp", () => inputFor(withEntity(calm(), S3.soc, { state: "100" }))],
  ];

  /** Every case must be forced and name its code; the calm world must not be forced. Throws on the first failure (so a mutant of the rule is caught). */
  function assertRule(rule: (i: PanelInput) => TouFold): void {
    const ok = rule(inputFor(calm()));
    assert.deepEqual({ forced: ok.forced, reasons: ok.reasons }, { forced: false, reasons: [] }, "the calm world folds");
    for (const [code, what, make] of CASES) {
      const r = rule(make());
      assert.equal(r.forced, true, `${what}: must hold the editor open`);
      assert.ok(r.reasons.includes(code), `${what}: ${code} in ${JSON.stringify(r.reasons)}`);
    }
  }

  it("every reason, one case at a time, holds the editor open and is named", () => {
    assertRule(touFold);
    assert.deepEqual([...new Set(CASES.map((c) => c[0]))].sort(), ["blocker", "draft", "editor", "error", "read-only", "result", "sent", "slot", "typed", "write-seen"]);
  });

  it("rendered at 390 px, each of those worlds draws the editor open under a held heading, and a tap on it does nothing", () => {
    const worlds: Array<[string, StatesLike]> = [
      ["locked", withState(calm(), H_LOCK, "on")], ["busy", withState(calm(), H_IN_FLIGHT, "on")], ["reviewed", reviewed(calm(), 3, "target_soc", "90", "20")],
      ["applied (fresh)", applied(calm(), 60)], ["refused", withState(calm(), H_RESULT, "REFUSED - slot 3 is owned by another writer")], ["the latch on", baseStates()],
      ["supervision", withState(calm(), D.supervisionStable, "off")], ["a slot unavailable", withState(calm(), S3.soc, "unavailable")], ["unavailable", withEntity(calm(), H_RESULT, undefined)],
    ];
    for (const [name, s] of worlds) {
      const m = mount(s);
      assert.equal(modeOf(m), "held", name);
      assert.match(fold(m), /aria-expanded="true" aria-controls="ecco-pfold-tou-body" aria-disabled="true"/, name);
      assert.equal(bodyAttrs(m).has("hidden"), false, `${name}: the body is not hidden`);
      assert.ok(m.root.region("slots").includes("<ul class=\"slots\">"), `${name}: the slots are drawn`);
      const before = [fold(m), m.root.region("slots"), m.root.region("panel")];
      m.tap();
      assert.deepEqual([fold(m), m.root.region("slots"), m.root.region("panel")], before, `${name}: a tap on a held card does nothing`);
    }
    // the same worlds at 768 px: no heading, and the same editor as a card without the option
    for (const [name, s] of worlds) {
      const wide = mount(s, { phone_fold: true }, 768);
      const none = mount(s, {}, 768);
      assert.equal(fold(wide), "", name);
      assert.equal(wide.root.region("panel"), none.root.region("panel"), name);
    }
  });

  it("an earlier tap never closes a held card; when the hold ends the person's earlier choice returns", () => {
    const m = mount(calm());
    assert.equal(modeOf(m), "folded");
    m.set(withState(calm(), H_LOCK, "on"));
    assert.equal(modeOf(m), "held");
    m.tap();
    m.set(calm());
    assert.equal(modeOf(m), "folded", "the ignored tap left no choice behind");
    m.tap();
    assert.equal(modeOf(m), "open");
    m.set(withState(calm(), H_LOCK, "on"));
    assert.equal(modeOf(m), "held");
    m.set(calm());
    assert.equal(modeOf(m), "open", "opened by the person, held, calm again: open");
  });

  it("an unsaved edit survives the width crossing 600 px (a rotation) and so does the open state: the draft stays in the card and the editor region is not rewritten (the typed text stays in its input)", () => {
    const m = mount(calm());
    const draftOf = (): Draft | null => (m.card as unknown as { _draft: Draft | null })._draft;
    m.tap(); // open the fold to reach a pen
    assert.equal(modeOf(m), "open");
    m.root.dispatch("click", makeEl("button", { "data-action": "edit", "data-slot": "3", "data-setting": "target_soc" }));
    assert.equal(modeOf(m), "held", "an edit in progress holds the editor open");
    assert.ok(m.root.region("panel").includes('data-action="value"'), "the editor row is drawn");
    const typed = makeEl("input", { "data-action": "value" });
    typed.value = "93";
    m.root.dispatch("input", typed);
    assert.deepEqual(draftOf(), { slot: 3, setting: "target_soc", value: "93" });
    const panelWrites = m.root.writesOf("panel");
    const slotWrites = m.root.writesOf("slots");
    m.setWidth(768); // rotated to landscape
    assert.equal(modeOf(m), null, "plain at 768 px");
    assert.equal(fold(m), "");
    assert.deepEqual(draftOf(), { slot: 3, setting: "target_soc", value: "93" }, "the unsaved edit is still in the card");
    assert.equal(m.root.writesOf("panel"), panelWrites, "the editor region was not rewritten: the input keeps its typed text");
    assert.equal(m.root.writesOf("slots"), slotWrites);
    m.setWidth(390);
    assert.equal(modeOf(m), "held");
    assert.deepEqual(draftOf(), { slot: 3, setting: "target_soc", value: "93" }, "and after the rotation back");
    assert.equal(m.root.writesOf("panel"), panelWrites);
    m.root.dispatch("click", makeEl("button", { "data-action": "cancel" }));
    assert.equal(draftOf(), null);
    assert.equal(modeOf(m), "open", "cancelled: back to the person's open choice");
    m.setWidth(599);
    assert.equal(modeOf(m), "open");
    m.setWidth(600);
    assert.equal(modeOf(m), null);
  });

  it("a Review that was sent holds the card until its answer arrives (a write in flight)", () => {
    const calls: Call[] = [];
    const m = mount(calm(), { phone_fold: true }, 390, { calls });
    m.tap();
    m.root.dispatch("click", makeEl("button", { "data-action": "edit", "data-slot": "3", "data-setting": "target_soc" }));
    const typed = makeEl("input", { "data-action": "value" });
    typed.value = "90";
    m.root.dispatch("input", typed);
    m.root.dispatch("click", makeEl("button", { "data-action": "review" }));
    assert.equal(calls.length, 1, "one Review call");
    assert.equal((calls[0]?.data as { entity_id: string }).entity_id, SCRIPT_REVIEW);
    assert.equal(modeOf(m), "held");
  });

  it("a call that did not complete holds the card open with its error", async () => {
    const m = mount(calm(), { phone_fold: true }, 390, { reject: true });
    m.tap();
    m.root.dispatch("click", makeEl("button", { "data-action": "edit", "data-slot": "3", "data-setting": "target_soc" }));
    const typed = makeEl("input", { "data-action": "value" });
    typed.value = "90";
    m.root.dispatch("input", typed);
    m.root.dispatch("click", makeEl("button", { "data-action": "review" }));
    await new Promise<void>((r) => queueMicrotask(r));
    await new Promise<void>((r) => queueMicrotask(r));
    assert.equal(modeOf(m), "held");
    assert.ok(m.root.region("panel").includes("did not complete") || m.root.region("panel").includes("refused by the test"), "the error is on show");
  });

  it("a card with no service interface (read-only) is held open and says so", () => {
    const m = mount(calm(), { phone_fold: true }, 390, { callable: false });
    assert.equal(modeOf(m), "held");
    assert.ok(m.root.region("status").includes("Read-only view"));
  });
});

describe("R4: nothing that carries a warning of its own is inside the fold", () => {
  it("whenever the card is folded, the status line and the badges are outside it, and the slots and editor it would hide are the calm ones: no stale or missing value, no panel, no refusal", () => {
    const calmOpen = mount(calm());
    calmOpen.tap();
    const slots = calmOpen.root.region("slots");
    assert.doesNotMatch(slots, /f-stale|f-missing|class="warn"|class="err"/, "no freshness warning in what the fold hides");
    assert.equal(calmOpen.root.region("panel"), "", "an idle editor draws no panel");
    // every world that is NOT calm is not folded (checked at the rule, drawn above); here the folded world is the calm one only
    for (const s of [baseStates(), withState(calm(), S3.soc, "unavailable"), reviewed(calm(), 3, "target_soc", "90", "20"), applied(calm(), 60)]) {
      assert.notEqual(modeOf(mount(s)), "folded");
    }
    const unavailableSlot = mount(withState(calm(), S3.soc, "unavailable"));
    assert.ok(unavailableSlot.root.region("slots").includes("value unavailable"), "the unavailable value's own warning is on screen, not folded");
  });
});

describe("MUTANTS: removing any one reason of the rule makes the held-case test fail", () => {
  it("every reason of fold.ts is needed by a case", async () => {
    const dir = mkdtempSync(join(tmpdir(), "ecco-toufold-mut-"));
    const src = readFileSync(join(SRC, "fold.ts"), "utf8");
    const modelUrl = pathToFileURL(join(SRC, "model.ts")).href;
    const load = async (name: string, text: string): Promise<(i: PanelInput) => TouFold> => {
      const f = join(dir, `${name}.ts`);
      writeFileSync(f, text.replace('from "./model.ts"', `from "${modelUrl}"`));
      return ((await import(pathToFileURL(f).href)) as { touFold: (i: PanelInput) => TouFold }).touFold;
    };
    const CASE_CODES = new Set(["blocker", "draft", "editor", "error", "read-only", "result", "sent", "slot", "typed", "write-seen"]);
    const codes = [...src.matchAll(/r\.push\("([a-z-]+)"\)/g)].map((m) => m[1] as string);
    assert.deepEqual([...new Set(codes)].sort(), [...CASE_CODES].sort(), "the cases cover exactly the reasons the rule can give");
    const calmInput = inputFor(calm());
    const must = (rule: (i: PanelInput) => TouFold, code: string, make: () => PanelInput): boolean => {
      try {
        const r = rule(make());
        return r.forced && r.reasons.includes(code);
      } catch {
        return false;
      }
    };
    const probes: Array<[string, () => PanelInput]> = [
      ["editor", () => inputFor(withState(calm(), H_LOCK, "on"))], ["draft", () => inputFor(calm(), { draft: { slot: 3, setting: "target_soc", value: "90" } })],
      ["typed", () => inputFor(calm(), { typed: "x" })], ["sent", () => inputFor(calm(), { sent: { kind: "review", ageSeconds: 1 } })], ["error", () => inputFor(calm(), { lastError: "x" })],
      ["write-seen", () => inputFor(withState(calm(), H_WRITE_SEEN, "on"))], ["blocker", () => inputFor(withState(calm(), D.supervisionStable, "off"))],
      ["result", () => inputFor(withState(calm(), H_RESULT, "WHAT IS THIS"))], ["read-only", () => inputFor(calm(), { canCall: false })], ["slot", () => inputFor(withState(calm(), S3.soc, "unavailable"))],
    ];
    assert.equal(calmInput.canCall, true);
    const control = await load("control", src);
    for (const [code, make] of probes) assert.equal(must(control, code, make), true, `control ${code}`);
    const survivors: string[] = [];
    for (const [code, make] of probes) {
      const mutated = await load(`mut_${code}`, src.replace(`r.push("${code}")`, "void 0"));
      if (must(mutated, code, make)) survivors.push(code);
    }
    assert.deepEqual(survivors, [], "no condition survives its own removal");
    // the status wording of a calm card is the one the heading shows
    assert.equal(touFold(inputFor(calm())).status, FOLD_CALM);
  });
});
