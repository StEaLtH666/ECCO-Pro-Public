// The phone fold helper (HA7, the owner's final dashboard decision of 16 Dec 2026): the one constant, the one decision, the one markup (as a string and as a template) and the one look.
// Each test below FAILS on the tree before this helper existed (the module is new), and each rule has a seeded-defect twin that proves the check can fail.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { PHONE_FOLD_BELOW_PX, PHONE_FOLD_CSS, PHONE_FOLD_HEAD_PX, afterTap, bodyId, foldHtml, foldMode, foldTpl, foldWidth, headId, isPhoneWidth, measureFoldWidth, showsStatus, writeHead } from "../src/phonefold.ts";
import type { FoldDecision, FoldHead, FoldMode } from "../src/phonefold.ts";

const TOKENS_CSS = readFileSync(new URL("../src/tokens.css", import.meta.url), "utf8");
const decision = (patch: Partial<FoldDecision> = {}): FoldDecision => ({ enabled: true, widthPx: 390, forced: false, userOpen: null, ...patch });
const head = (patch: Partial<FoldHead> = {}): FoldHead => ({ id: "why", mode: "folded", title: "Why this charge", hint: "The reason in plain words", status: "Ready: will charge to 80 %", ...patch });

test("ONE constant: a card narrower than 600 px (its own width) is a phone; 600, 768 and 1280 are not; an unknown width is never a phone", () => {
  assert.equal(PHONE_FOLD_BELOW_PX, 600);
  for (const w of [1, 320, 360, 390, 412, 599, 599.9]) assert.equal(isPhoneWidth(w), true, String(w));
  for (const w of [600, 600.1, 640, 768, 820, 1280, 1600, 1920]) assert.equal(isPhoneWidth(w), false, String(w));
  for (const w of [0, -1, Number.NaN, Number.POSITIVE_INFINITY, null, undefined, "390", {}, [390], true]) assert.equal(isPhoneWidth(w), false, `unusable width ${String(w)}`);
});

test("the decision: plain unless opted in AND a phone; held beats everything the person tapped; open only after a tap; folded otherwise", () => {
  assert.equal(foldMode(decision()), "folded");
  assert.equal(foldMode(decision({ userOpen: true })), "open");
  assert.equal(foldMode(decision({ userOpen: false })), "folded");
  assert.equal(foldMode(decision({ forced: true })), "held");
  assert.equal(foldMode(decision({ forced: true, userOpen: false })), "held", "a forced panel is never closed by an earlier tap");
  assert.equal(foldMode(decision({ forced: true, userOpen: true })), "held");
  // not a phone, or not opted in, or the width is unknown: drawn as it always was, FORCED OR NOT
  for (const widthPx of [600, 768, 1280, null, undefined, 0]) for (const forced of [false, true]) for (const userOpen of [null, true, false]) assert.equal(foldMode(decision({ widthPx, forced, userOpen })), "plain", `${widthPx} ${forced} ${userOpen}`);
  for (const forced of [false, true]) assert.equal(foldMode(decision({ enabled: false, forced })), "plain", "not opted in: plain at 390 px");
  assert.equal(foldMode({ ...decision(), enabled: "yes" as unknown as boolean }), "plain", "only the boolean true opts in");
});

test("the width flipping across 600 px (a rotation) changes the mode and nothing else: the tap and the forced rule are inputs, never state of the helper", () => {
  const seq = [390, 768, 390, 599, 600, 599].map((w) => foldMode(decision({ widthPx: w, userOpen: true })));
  assert.deepEqual(seq, ["open", "plain", "open", "open", "plain", "open"]);
  const held = [390, 768, 390].map((w) => foldMode(decision({ widthPx: w, forced: true })));
  assert.deepEqual(held, ["held", "plain", "held"]);
});

test("a tap: folded opens, open folds, a held or plain panel ignores it (the choice is the caller's one boolean)", () => {
  assert.equal(afterTap(null, "folded"), true);
  assert.equal(afterTap(false, "folded"), true);
  assert.equal(afterTap(true, "open"), false);
  for (const u of [null, true, false] as const) {
    assert.equal(afterTap(u, "held"), u);
    assert.equal(afterTap(u, "plain"), u);
  }
});

const MODES = ["folded", "open", "held"] as const;

test("the string markup: one heading BUTTON with aria-expanded and aria-controls, a labelled region, hidden and EMPTY while folded", () => {
  const body = "<p data-x>THE BODY</p>";
  for (const mode of MODES) {
    const m = foldHtml(head({ mode }), body);
    assert.match(m, /<button type="button" class="ecco-pfold__btn"/);
    assert.equal((m.match(/<button/g) ?? []).length, 1, "one heading button");
    assert.ok(m.includes(`id="${headId("why")}"`) && m.includes(`aria-controls="${bodyId("why")}"`) && m.includes(`id="${bodyId("why")}"`) && m.includes(`aria-labelledby="${headId("why")}"`));
    assert.ok(m.includes('role="region"'));
    assert.equal(m.includes('aria-expanded="false"'), mode === "folded", mode);
    assert.equal(m.includes('aria-expanded="true"'), mode !== "folded", mode);
    assert.equal(m.includes('aria-disabled="true"'), mode === "held", mode);
    assert.equal(m.includes("THE BODY"), mode !== "folded", `${mode}: the body is drawn unless folded`);
    assert.equal(/ hidden>/.test(m), mode === "folded", `${mode}: hidden only while folded`);
    assert.ok(m.includes("Why this charge") && m.includes("The reason in plain words"), "the heading's plain words and what is inside");
  }
  const folded = foldHtml(head({ mode: "folded" }), body);
  assert.match(folded, /id="ecco-pfold-why-body" role="region" aria-labelledby="ecco-pfold-why-head" hidden><\/div>/, "a folded body is empty");
});

test("the one-line live status: shown while folded and while held (where it says why), not once the person opened the panel; escaped; one line", () => {
  assert.equal(showsStatus("folded"), true);
  assert.equal(showsStatus("held"), true);
  assert.equal(showsStatus("open"), false);
  assert.match(foldHtml(head({ mode: "folded", status: "All six slots are as saved" }), ""), /data-pfold-status[^>]*>All six slots are as saved<\/span>/);
  assert.match(foldHtml(head({ mode: "held", status: "Held open: an edit is not saved" }), "x"), /data-pfold-status[^>]*>Held open: an edit is not saved<\/span>/);
  assert.ok(!foldHtml(head({ mode: "open", status: "never shown" }), "x").includes("never shown"));
  assert.ok(!foldHtml(head({ mode: "folded", status: "   " }), "").includes("data-pfold-status"), "an empty status draws no empty line");
  const evil = foldHtml(head({ mode: "folded", title: "<b>T</b>", hint: 'h"1', status: "<img src=x onerror=1>\n  two\tlines" }), "");
  assert.ok(!evil.includes("<b>") && !evil.includes("<img") && evil.includes("&lt;b&gt;T&lt;/b&gt;") && evil.includes("h&quot;1"), "every value is escaped");
  assert.ok(evil.includes("&lt;img src=x onerror=1&gt; two lines"), "a status is one line: blanks collapse");
});

// ---- the template form: the card passes its own tag (a fake one here); the markup must equal the string form ----------------------------------------------
const NOTHING = Symbol("nothing");
interface Tpl {
  strings: readonly string[];
  values: unknown[];
}
const tag = (strings: TemplateStringsArray, ...values: unknown[]): Tpl => ({ strings: [...strings], values });
function flat(v: unknown): string {
  if (v === NOTHING || v === null || v === undefined || v === false) return "";
  if (typeof v === "string" || typeof v === "number") return String(v);
  if (Array.isArray(v)) return v.map(flat).join("");
  const t = v as Tpl;
  let out = "";
  t.strings.forEach((s, i) => {
    if (i >= t.values.length) return void (out += s);
    const val = t.values[i];
    const bool = /\s\?([\w-]+)=$/.exec(s);
    if (bool) out += s.slice(0, bool.index) + (val ? ` ${bool[1]}` : "");
    else if (/\s@[\w-]+=$/.test(s)) out += s.replace(/\s@[\w-]+=$/, "");
    else if (/=$/.test(s)) out += `${s}"${flat(val)}"`;
    else out += s + flat(val);
  });
  return out;
}
const squash = (s: string): string => s.replace(/>\s+</g, "><").replace(/\s+/g, " ").trim();

test("the template form is the same markup as the string form, in every mode (one look), and binds the tap to the heading button only", () => {
  let taps = 0;
  for (const mode of MODES) for (const status of ["Ready: will charge to 80 %", ""]) {
    const h = head({ mode, status });
    const t = foldTpl(tag, NOTHING, h, "<p>BODY</p>", () => (taps += 1));
    assert.equal(squash(flat(t)), squash(foldHtml(h, "<p>BODY</p>")), `${mode} / ${JSON.stringify(status)}`);
  }
  // the one handler is bound to the button (the click)
  const t = foldTpl(tag, NOTHING, head(), "x", () => (taps += 1));
  const handlers = t.values.filter((v) => typeof v === "function");
  assert.equal(handlers.length, 1);
  (handlers[0] as () => void)();
  assert.equal(taps, 1);
  assert.ok(t.strings.some((s) => /data-pfold-toggle @click=$/.test(s)), "bound on the toggle button");
});

test("the look: a 56 px heading (never below 52), a visible focus ring, tokens only (no raw colour, no Home Assistant variable) and every token it reads is defined", () => {
  assert.equal(PHONE_FOLD_HEAD_PX, 56);
  assert.match(PHONE_FOLD_CSS, /\.ecco-pfold__btn \{[^}]*min-height: 56px/);
  assert.match(PHONE_FOLD_CSS, /\.ecco-pfold__btn:focus-visible \{ outline: 3px solid var\(--ecco-focus\)/);
  assert.match(PHONE_FOLD_CSS, /\.ecco-pfold__status \{[^}]*white-space: nowrap[^}]*text-overflow: ellipsis/, "the status is ONE line");
  assert.match(PHONE_FOLD_CSS, /\.ecco-pfold__body\[hidden\] \{ display: none; \}/);
  assert.doesNotMatch(PHONE_FOLD_CSS, /#[0-9a-fA-F]{3,8}\b|rgb\(|rgba\(|hsl\(/, "no raw colour");
  assert.doesNotMatch(PHONE_FOLD_CSS, /--primary-color|--primary-text-color|--secondary-text-color|--card-background-color|--divider-color|--ha-card/, "no Home Assistant variable");
  const read = [...PHONE_FOLD_CSS.matchAll(/var\((--ecco-[a-z0-9-]+)/g)].map((m) => m[1] as string);
  assert.deepEqual([...new Set(read)].sort(), ["--ecco-border-strong", "--ecco-focus", "--ecco-r-field", "--ecco-text", "--ecco-text-2", "--ecco-tile"]);
  const defined = (n: string): boolean => new RegExp(`${n}\\s*:`).test(TOKENS_CSS);
  for (const n of new Set(read)) assert.ok(defined(n), `${n} is a token of tokens.css`);
  assert.ok(PHONE_FOLD_CSS.includes("prefers-reduced-motion"));
  assert.equal([...PHONE_FOLD_CSS].every((c) => c === "\n" || (c >= " " && c <= "~")), true, "plain ASCII");
});

test("seeded defects: a check that cannot fail is not accepted", () => {
  // a fold whose body stays drawn while folded would pass the 'empty' check only if the check were blind: prove it sees it
  const leaky = foldHtml(head({ mode: "open" }), "SECRET").replace('aria-expanded="true"', 'aria-expanded="false"');
  assert.ok(leaky.includes("SECRET") && leaky.includes('aria-expanded="false"'), "the seeded defect is a body shown under a closed heading");
  assert.doesNotMatch(leaky, /hidden><\/div>/, "and the folded-and-empty pattern rejects it");
  assert.equal(isPhoneWidth(600), false, "600 is the first width that is not a phone (an off-by-one would fail here)");
  const modes: FoldMode[] = [foldMode(decision({ widthPx: 599 })), foldMode(decision({ widthPx: 600 }))];
  assert.deepEqual(modes, ["folded", "plain"]);
});

test("writeHead keeps the keyboard on the heading button across the rewrite (the button is replaced when the status or aria-expanded changes); it moves nothing when the button had no focus", () => {
  const log: string[] = [];
  const mk = (tag: string) => ({ tag, focus: () => void log.push(`focus ${tag}`) });
  const root = { activeElement: null as unknown };
  const region = {
    _html: "",
    root,
    get innerHTML(): string { return this._html; },
    set innerHTML(v: string) { this._html = v; this.firstElementChild = { firstElementChild: mk(v) }; },
    firstElementChild: { firstElementChild: mk("old") } as { firstElementChild?: { focus?: (o?: unknown) => void } | null } | null,
    getRootNode() { return root; },
  };
  const old = region.firstElementChild?.firstElementChild;
  // 1. the old button has the focus: the new one gets it
  root.activeElement = old;
  writeHead(region, "<new/>");
  assert.deepEqual(log, ["focus <new/>"]);
  assert.equal(region.innerHTML, "<new/>");
  // 2. something else has the focus (or nothing): no focus call
  log.length = 0;
  root.activeElement = { other: true };
  writeHead(region, "<newer/>");
  root.activeElement = null;
  writeHead(region, "<newest/>");
  assert.deepEqual(log, []);
  // 3. a region without the DOM members (a test object) is just written
  const bare = { innerHTML: "" };
  writeHead(bare, "<x/>");
  assert.equal(bare.innerHTML, "<x/>");
  // seeded defect: a plain rewrite would have dropped the focus (the check above sees the difference)
  root.activeElement = region.firstElementChild?.firstElementChild;
  log.length = 0;
  region.innerHTML = "<plain/>";
  assert.deepEqual(log, [], "a plain innerHTML write calls no focus: that is the defect writeHead exists to prevent");
});

// ---- a narrow card on a wide page is not a phone (found by the rig on the real Production dashboard: the Exporting card sits in the scene shell's dock, 400 to 500 px wide at a 768 and a 1280 px page) ----
test("foldWidth: the card's own width decides on a page under 600 px; on a wide page nothing is a phone, however narrow the dock", () => {
  // a phone: the card is a little narrower than the page
  assert.equal(foldWidth(358, 390), 358);
  assert.equal(foldWidth(358, 599), 358);
  // a dock of the scene shell on a tablet or a desktop page: narrow card, wide page -> not a phone (the width returned is not under 600)
  for (const [own, page] of [[450, 768], [420, 1280], [499, 600], [358, 600], [300, 1920]] as const) {
    const w = foldWidth(own, page);
    assert.equal(isPhoneWidth(w), false, `${own} px card on a ${page} px page`);
    assert.equal(foldMode(decision({ widthPx: w })), "plain");
    assert.equal(foldMode(decision({ widthPx: w, forced: true })), "plain", "a held panel is plain too on a wide page: the owner's desktop layouts stay as they were");
  }
  // an unknown page width leaves the card's own width to decide (a card that cannot see its page)
  for (const page of [null, undefined, 0, -1, Number.NaN, Number.POSITIVE_INFINITY]) assert.equal(foldWidth(358, page as number | null), 358, String(page));
  // an unknown own width is unknown whatever the page says
  for (const own of [null, undefined, 0, -5, Number.NaN]) for (const page of [390, 1280, null]) assert.equal(foldWidth(own as number | null, page), null, `${String(own)}/${String(page)}`);
});

test("measureFoldWidth: reads the element's own width and, through its owner document, the page's window width; nothing else", () => {
  const el = (clientWidth: unknown, innerWidth: unknown, hasView = true) => ({ clientWidth, ownerDocument: hasView ? { defaultView: { innerWidth } } : { defaultView: null } }) as unknown as Parameters<typeof measureFoldWidth>[0];
  assert.equal(measureFoldWidth(el(358, 390)), 358, "a phone");
  assert.equal(isPhoneWidth(measureFoldWidth(el(450, 1280))), false, "a dock on a desktop page");
  assert.equal(isPhoneWidth(measureFoldWidth(el(450, 768))), false, "a dock on a tablet page");
  assert.equal(measureFoldWidth(el(358, undefined)), 358, "a window without a width");
  assert.equal(measureFoldWidth(el(358, 0, false)), 358, "no window at all (a detached element)");
  assert.equal(measureFoldWidth({ clientWidth: 358 }), 358, "no owner document (a test object)");
  assert.equal(measureFoldWidth({}), null, "nothing to measure");
  assert.equal(measureFoldWidth({ clientWidth: 0, ownerDocument: { defaultView: { innerWidth: 390 } } }), null, "an element that is not laid out yet is not a phone");
  assert.equal(measureFoldWidth({ clientWidth: "358" as unknown as number }), null, "a width that is not a number is unknown");
});

test("seeded defects of the page rule: ignoring the page makes the dock case a phone (the check can fail); trusting the page alone makes an unlaid-out card a phone", () => {
  const ignoringPage = (own: number | null, _page: number | null): number | null => own;
  assert.equal(isPhoneWidth(ignoringPage(450, 1280)), true, "the defect: a 450 px dock on a 1280 px page would be folded; foldWidth says false (above)");
  const pageOnly = (_own: number | null, page: number | null): number | null => page;
  assert.equal(isPhoneWidth(pageOnly(null, 390)), true, "the defect: an unmeasured card on a phone page would be folded; foldWidth says null");
  assert.equal(foldWidth(null, 390), null);
});
