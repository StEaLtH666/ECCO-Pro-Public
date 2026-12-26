// Rendering tests: escaping, disabled controls with their reasons, the panel per editor state, and the masked (change-key) form.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";

import { context, dongleIds, editorView, londonMinutes, slotIds, slotView } from "../src/model.ts";
import type { Context } from "../src/model.ts";
import { SOC_MIN, validateDraft } from "../src/model.ts";
import { esc, renderBadges, renderPanel, renderShell, renderSlots, renderStatus } from "../src/render.ts";
import type { PanelInput } from "../src/render.ts";
import { COMPACT_MIN_PX, COMPACT_TARGET_PX, STYLES, TOUCH_TARGET_PX } from "../src/styles.ts";
import type { Draft, SlotView, StatesLike } from "../src/types.ts";
import { ALL_SLOT_IDS, APPLIED_TEXT, NOW, PREFIX, RESERVE_ID, SHUTDOWN_ID, applied, baseStates, config, frontendLike, reviewed, wall, withEntity, withState } from "./fixtures.ts";

const CFG = config();
const D = dongleIds(PREFIX);

function input(states: StatesLike, over: Partial<PanelInput> = {}, nowMs = NOW): PanelInput {
  const cfg = over.config ?? CFG;
  const now = new Date(nowMs);
  const ctx: Context = context(states, cfg, nowMs, now);
  const slots: SlotView[] = [];
  for (let n = 1; n <= 6; n++) slots.push(slotView(states, cfg, n, nowMs, londonMinutes(nowMs), ctx));
  const editor = editorView(states, cfg, nowMs, now, ctx, slots);
  return {
    config: cfg, states, editor, slots, ctx, draft: null, typed: "", ackTyped: "", sent: null, canCall: true, startInfo: false,
    lastError: null, nowMs, powerLabel: "Discharge limit", touEnabled: "on", configAgeText: "Values read 20 s ago", ...over,
  };
}

function buttons(html: string): { attrs: string }[] {
  return [...html.matchAll(/<button\b([^>]*)>/g)].map((m) => ({ attrs: m[1] ?? "" }));
}

function enabledActions(html: string): string[] {
  return buttons(html)
    .filter((b) => !/\bdisabled\b/.test(b.attrs))
    .map((b) => /data-action="([a-z-]+)"/.exec(b.attrs)?.[1] ?? "?");
}

describe("escaping and shell", () => {
  it("escapes every special character", () => {
    assert.equal(esc(`<a href="x">'&`), "&lt;a href=&quot;x&quot;&gt;&#39;&amp;");
    assert.equal(esc(null), "");
  });

  it("the shell has the four regions and the footer, and every button declares type=button", () => {
    const shell = renderShell("T", STYLES, "foot");
    for (const r of ["badges", "status", "slots", "panel"]) assert.ok(shell.includes(`data-region="${r}"`), r);
    assert.ok(shell.includes("foot"));
    const all = [renderSlots(input(baseStates())), renderPanel(input(reviewed(baseStates(), 3, "target_soc", "90", "20"), { draft: { slot: 3, setting: "target_soc", value: "90" } })),
      renderPanel(input(withState(baseStates(), "input_boolean.ecco_cfg_edit_review_required", "on"))), renderPanel(input(applied(baseStates())))].join("");
    for (const b of buttons(all)) assert.match(b.attrs, /type="button"/);
    assert.ok(STYLES.includes(`min-height:${TOUCH_TARGET_PX}px`));
    assert.equal(TOUCH_TARGET_PX, 44);
  });
});

describe("status line and badges", () => {
  it("says ready, or the first blocker, or read-only", () => {
    assert.match(renderStatus(input(baseStates())), /Ready to review an edit/);
    const locked = renderStatus(input(withState(baseStates(), "input_boolean.ecco_cfg_edit_review_required", "on")));
    assert.match(locked, /Edits locked/);
    assert.match(locked, /class="status lock"/);
    assert.match(renderStatus(input(withState(baseStates(), D.fpActive, "on"))), /Owned by Free Power/);
    assert.match(renderStatus(input(baseStates(), { canCall: false })), /Read-only view/);
    assert.match(renderStatus(input(withState(baseStates(), "input_text.ecco_cfg_edit_last_result", "SOMETHING ELSE ENTIRELY"))), /not one this card recognises/, "N3: the status line names the result problem instead of 'Ready'");
    assert.match(renderStatus(input(applied(baseStates(), 100))), /Next Apply advised in 3:20/);
    assert.match(renderStatus(input(reviewed(baseStates(), 3, "target_soc", "90", "20", "4321", 30))), /Plan reviewed; expires in 9:30/);
    assert.match(renderBadges(input(baseStates())), /TOU master on/);
    assert.match(renderBadges(input(baseStates())), /Saved profile and shadow: Safety view/);
  });
});

describe("UI5 L8-C2 / L8-C5: the compact six-slot table and the pins that keep it honest", () => {
  it("every slot keeps all three pens (18), at every state of the compact layout: the table markup is one, only the styles differ", () => {
    const html = renderSlots(input(baseStates()));
    assert.equal((html.match(/data-action="edit"/g) ?? []).length, 18);
    for (const slot of [1, 2, 3, 4, 5, 6]) for (const setting of ["power", "target_soc", "charge_source"]) {
      assert.ok(html.includes(`data-slot="${slot}" data-setting="${setting}"`), `slot ${slot} ${setting}`);
    }
    assert.equal((html.match(/<div class="mf">/g) ?? []).length, 6, "Mode and Freshness share one wrapper per row");
    assert.match(html, /<span class="mf"><span>Mode<\/span><span>Freshness<\/span><\/span>/, "the header names the merged column");
  });

  it("the one header lock button asks the same question as the row ones (it is the same action)", () => {
    const head = /<li class="slot hdrrow">[\s\S]*?<\/li>/.exec(renderSlots(input(baseStates())))?.[0] ?? "";
    assert.match(head, /<button type="button" class="lockicon lockhead" data-action="start-info" aria-label="Why start times cannot be edited here"/);
    assert.equal((head.match(/<button/g) ?? []).length, 1);
    assert.ok(renderSlots(input(baseStates(), { startInfo: true })).includes("wraps midnight"));
  });

  it("a saved 0 percent shows as 0 %, never as an empty cell, a dash or a minimum; 100 and 5 show as they are", () => {
    let s = baseStates();
    s = withState(s, slotIds(PREFIX, 3).soc, "0", 20_000, { unit_of_measurement: "%" });
    s = withState(s, slotIds(PREFIX, 4).soc, "100", 20_000, { unit_of_measurement: "%" });
    s = withState(s, slotIds(PREFIX, 5).soc, "5", 20_000, { unit_of_measurement: "%" });
    const rows = renderSlots(input(s)).split('<li class="slot');
    assert.match(rows[4] ?? "", /<span class="v">0 %<\/span>/);
    assert.match(rows[5] ?? "", /<span class="v">100 %<\/span>/);
    assert.match(rows[6] ?? "", /<span class="v">5 %<\/span>/);
    // and the pen of the 0 % slot is enabled: 0 is a value the owner may keep or change
    assert.ok(!/data-slot="3" data-setting="target_soc"[^>]*disabled/.test(rows[4] ?? "") && /data-slot="3" data-setting="target_soc"/.test(rows[4] ?? ""));
  });

  it("the card has no emergency stop of its own and no minimum above 0: the stop lives in the Settings status strip, the card only edits through the three editor scripts", () => {
    const html = [renderSlots(input(baseStates())), renderStatus(input(baseStates())), renderBadges(input(baseStates()))].join("");
    assert.doesNotMatch(html, /STOP|emergency/i);
    assert.doesNotMatch(html, /data-action="(stop|end|press)"/);
    assert.equal(SOC_MIN, 0);
    assert.doesNotMatch(readFileSync(new URL("../src/model.ts", import.meta.url), "utf8"), /SOC_MIN\s*=\s*[1-9]/);
    assert.match(validateDraft({ slot: 3, setting: "target_soc", value: "0" }, input(baseStates()).slots[2] as SlotView, input(baseStates()).ctx).reason, /^(|No change.*)$/);
  });

  it("the compact styles are for a mouse on a wide card only: 900 px, a fine pointer; every control keeps its 44 px target in every layout (the rig's tap target judge)", () => {
    assert.equal(COMPACT_MIN_PX, 900);
    assert.equal(COMPACT_TARGET_PX, TOUCH_TARGET_PX);
    assert.equal(TOUCH_TARGET_PX, 44);
    assert.match(STYLES, /@media \(pointer:fine\) and \(hover:hover\)\{\n@container \(min-width:900px\)\{/);
    const compact = /@media \(pointer:fine\) and \(hover:hover\)\{\n@container \(min-width:900px\)\{([\s\S]*?)\n\}\n\}/.exec(STYLES)?.[1] ?? "";
    assert.match(compact, /\.pen\{min-height:44px;min-width:44px\}/);
    assert.match(compact, /\.lockhead\{display:inline-block;min-height:44px;min-width:44px/, "the header lock button is a 44 px target too");
    assert.doesNotMatch(compact, /(min-height|min-width|height|width):(?:[0-9]|[12][0-9]|3[0-9]|4[0-3])px/, "no control smaller than 44 px in the compact layout");
    // the freshness text keeps readable body contrast in either theme: the tone is the border and the word, never the text colour
    const fresh = STYLES.split("\n").filter((l) => /^\.(fresh|f-live|f-stale)/.test(l)).join("\n");
    assert.match(fresh, /\.fresh\{[^}]*color:var\(--primary-text-color,inherit\)/);
    assert.doesNotMatch(fresh, /\.f-(live|stale|missing)[^{]*\{color:/);
    assert.match(compact, /\.slot:not\(\.hdrrow\) \.lockicon\{display:none\}/);
    assert.match(compact, /\.mf\{display:flex;flex-direction:column/);
    assert.match(compact, /grid-template-columns:3\.2em 7\.5em repeat\(3,minmax\(6\.5em,1fr\)\) minmax\(12em,1\.5fr\)/, "six columns: Mode and Freshness are one");
    // the base rules (a phone, a touch screen, a tablet below 900 px) keep the 44 px targets and the per-row lock button
    const base = STYLES.slice(0, STYLES.indexOf("@media (pointer:fine)"));
    assert.match(base, new RegExp(`\\.pen\\{min-height:${TOUCH_TARGET_PX}px;min-width:${TOUCH_TARGET_PX}px`));
    assert.match(base, /\.mf\{display:contents\}/);
    assert.match(base, /\.lockhead\{display:none\}/);
    // a stale or missing label is never hidden by the compact layout
    assert.doesNotMatch(compact, /\.f-stale|\.f-missing|\.fresh\{[^}]*display:none/);
  });
});

describe("the slot table", () => {
  it("renders six rows, the active slot, the start-time lock and a pen per editable field", () => {
    const html = renderSlots(input(baseStates()));
    assert.equal((html.match(/<li class="slot/g) ?? []).length, 7, "six slots plus the wide-layout header row");
    assert.equal((html.match(/data-action="edit"/g) ?? []).length, 18);
    assert.equal((html.match(/data-action="start-info"/g) ?? []).length, 7, "UI5 L8-C2: a lock button in every row (the phone and tablet layouts) and the one in the header (the compact layout)");
    assert.ok(html.includes('<span class="badge ok">now</span>'));
    assert.ok(html.includes("00:25 &ndash; 00:30"), "slot 6 wraps to slot 1's start");
    assert.equal((html.match(/live 20 s; poll current/g) ?? []).length, 6);
    assert.ok(!html.includes("not editable here. This site"), "the explanation shows on request only");
    assert.ok(renderSlots(input(baseStates(), { startInfo: true })).includes("wraps midnight"));
    assert.ok(html.includes("Discharge limit"));
    assert.ok(!/<button[^>]*data-action="edit"[^>]*disabled/.test(html), "idle, healthy: every pen enabled");
  });

  it("disables pens with the reason in the title, and all of them when read-only or blocked", () => {
    let html = renderSlots(input(withState(baseStates(), "sensor.ecco_clock_dongle_ecco_timezone3_power", "2550", 20_000)));
    const pen3 = /<button[^>]*data-slot="3" data-setting="power"[^>]*>/.exec(html)?.[0] ?? "";
    assert.match(pen3, /disabled aria-disabled="true" title="[^"]*not a multiple of 100 W/);
    html = renderSlots(input(baseStates(), { canCall: false }));
    assert.equal((html.match(/data-action="edit"[^>]*disabled/g) ?? []).length, 18);
    assert.match(html, /Read-only view/);
    html = renderSlots(input(withState(baseStates(), D.dgActive, "on")));
    assert.equal((html.match(/data-action="edit"[^>]*disabled/g) ?? []).length, 18);
    assert.match(html, /class="slot owned"|class="slot active owned"/);
  });

  it("B1: an unchanged slot under a current poll is labelled 'unchanged ...; poll current' and stays editable; stale when the poll is not current", () => {
    let html = renderSlots(input(frontendLike(baseStates(), ALL_SLOT_IDS, 3 * 3_600_000)));
    assert.equal((html.match(/unchanged 3 h; poll current/g) ?? []).length, 6);
    assert.equal((html.match(/data-action="edit"[^>]*disabled/g) ?? []).length, 0);
    html = renderSlots(input(withState(frontendLike(baseStates(), ALL_SLOT_IDS, 3 * 3_600_000), D.configUpdate, wall(400_000), 400_000)));
    assert.equal((html.match(/stale 3 h; poll not current/g) ?? []).length, 6);
    assert.equal((html.match(/data-action="edit"[^>]*disabled/g) ?? []).length, 18);
  });

  it("N2 / O-5: every freshness label says only what its branch checked: the value's own age, and the poll from its own flag", () => {
    const narrow = config({ max_age_configuration_s: 60 });
    let s = baseStates();
    for (const id of Object.values(slotIds(PREFIX, 3))) s = withState(s, id, (s[id] as { state: string }).state, 200_000);
    let html = renderSlots(input(s, { config: narrow }));
    const row = (h: string): string => h.split('<li class="slot')[4] ?? "";
    assert.match(row(html), /reported 3 min; poll current/);
    assert.ok(!/stale/.test(row(html)));
    assert.ok(!/data-action="edit"[^>]*disabled/.test(row(html)), "editable, and said so");
    // the same row under a stale poll: "reported" stays true, the poll claim flips, and it is not editable
    html = renderSlots(input(withState(s, D.configUpdate, wall(400_000), 400_000), { config: narrow }));
    assert.match(row(html), /reported 3 min; poll not current/);
    assert.ok(/data-action="edit"[^>]*disabled/.test(row(html)));
    // a value with no timestamp: "unverified", with the poll's own state
    s = withEntity(baseStates(), slotIds(PREFIX, 3).mode, { state: "General" });
    assert.match(row(renderSlots(input(s))), /timestamp unverified; poll current/);
    assert.match(row(renderSlots(input(withState(s, D.configUpdate, wall(400_000), 400_000)))), /timestamp unverified; poll not current/);
    // a missing value under a current poll is "value unavailable; poll current", never a poll complaint
    assert.match(row(renderSlots(input(withState(baseStates(), slotIds(PREFIX, 3).soc, "unavailable")))), /value unavailable; poll current/);
    // a wide label window never makes a stale row "live": 400 s old values read "stale", editable only by the poll
    const wide = config({ max_age_configuration_s: 86400 });
    let old = baseStates();
    for (const id of Object.values(slotIds(PREFIX, 3))) old = withState(old, id, (old[id] as { state: string }).state, 400_000);
    assert.match(row(renderSlots(input(old, { config: wide }))), /unchanged 7 min; poll current/);
    assert.ok(!/>live /.test(row(renderSlots(input(old, { config: wide })))));
    assert.match(row(renderSlots(input(withState(old, D.configUpdate, wall(400_000), 400_000), { config: wide }))), /stale 7 min; poll not current/);
  });

  it("escapes entity text", () => {
    const html = renderSlots(input(withState(baseStates(), "sensor.ecco_clock_dongle_ecco_timezone2_charge", '<img src=x onerror="alert(1)">', 20_000)));
    assert.ok(!html.includes("<img"));
    assert.ok(html.includes("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;"));
  });
});

describe("the panel per state", () => {
  it("IDLE without a draft renders nothing; with a draft, the editor whose Review is enabled only for a valid change", () => {
    assert.equal(renderPanel(input(baseStates())), "");
    const d: Draft = { slot: 3, setting: "target_soc", value: "20" };
    let html = renderPanel(input(baseStates(), { draft: d }));
    assert.match(html, /Edit slot 3 target SOC/);
    assert.deepEqual(enabledActions(html), ["step", "step", "cancel"], "no change: Review disabled");
    assert.match(html, /No change/);
    html = renderPanel(input(baseStates(), { draft: { ...d, value: "90" } }));
    assert.deepEqual(enabledActions(html), ["step", "step", "review", "cancel"]);
    assert.match(html, /20 % &rarr; 90 %/);
    assert.match(html, /register 270/);
    assert.match(html, /Rewritten unchanged: start 12:00, end 16:35, power 8000 W, charge source None, mode General/);
    // SmartDeye is unplugged and retired: the apply note tells the owner to keep off the inverter's own panel and names no other tool
    assert.match(html, /Do not use the inverter&#39;s own panel until the edit is finished\./);
    assert.ok(!/SmartDeye/i.test(html), "the retired tool is not named");
    html = renderPanel(input(baseStates(), { draft: { slot: 3, setting: "charge_source", value: "Grid" } }));
    assert.match(html, /data-action="set-value" data-value="Grid" aria-pressed="true"/);
    assert.match(html, /Dump to Grid whose window overlaps it refuse at start/);
    html = renderPanel(input(baseStates(), { draft: { ...d, value: "90" }, sent: { kind: "review", ageSeconds: 3 } }));
    assert.match(html, /Review sent 3 s ago/);
    assert.ok(!enabledActions(html).includes("review"));
    html = renderPanel(input(baseStates(), { draft: { ...d, value: "90" }, canCall: false }));
    assert.ok(!enabledActions(html).includes("review"));
  });

  it("tsr1: a target SOC draft of 0 % is a valid, displayed, reviewable change; the range line is 0-100 %; -1 and 101 are refused with that range", () => {
    const d: Draft = { slot: 3, setting: "target_soc", value: "0" };
    let html = renderPanel(input(baseStates(), { draft: d }));
    assert.deepEqual(enabledActions(html), ["step", "step", "review", "cancel"]);
    assert.match(html, /20 % &rarr; 0 %/);
    assert.match(html, /<span class="small">0-100 %<\/span>/);
    assert.ok(!/20-100|Enter a whole number|Target SOC must be/.test(html));
    for (const bad of ["-1", "101"]) {
      html = renderPanel(input(baseStates(), { draft: { ...d, value: bad } }));
      assert.ok(!enabledActions(html).includes("review"), bad);
      assert.match(html, /Target SOC must be 0-100 % \(whole numbers\)/);
    }
    // the reserve and the shutdown SOC are not read: with both missing the same panel renders
    const bare = withEntity(withEntity(baseStates(), RESERVE_ID, undefined), SHUTDOWN_ID, undefined);
    assert.equal(renderPanel(input(bare, { draft: d })), renderPanel(input(baseStates(), { draft: d })));
    // a live 0 % slot is shown as 0 %, not as a missing value
    assert.match(renderSlots(input(withState(baseStates(), slotIds(PREFIX, 3).soc, "0", 20_000))), /0 %/);
  });

  it("REVIEWED: Apply is enabled only for this card's own plan, the exact phrase and no spacing wait", () => {
    const states = reviewed(baseStates(), 3, "target_soc", "90", "20", "4321", 30);
    const mine: Draft = { slot: 3, setting: "target_soc", value: "90" };
    let html = renderPanel(input(states, { draft: mine }));
    assert.match(html, /Confirm and apply/);
    assert.match(html, /SET SLOT 3 TARGET SOC 90 REVIEW 4321/);
    assert.match(html, /expires in about <strong>10 min<\/strong>/);
    assert.deepEqual(enabledActions(html), ["cancel"]);
    html = renderPanel(input(states, { draft: mine, typed: "SET SLOT 3 TARGET SOC 90 REVIEW 4321" }));
    assert.deepEqual(enabledActions(html), ["apply", "cancel"]);
    html = renderPanel(input(states, { draft: mine, typed: "set slot 3 target soc 90 review 4321" }));
    assert.deepEqual(enabledActions(html), ["cancel"]);
    html = renderPanel(input(states, { draft: { slot: 3, setting: "target_soc", value: "80" }, typed: "SET SLOT 3 TARGET SOC 90 REVIEW 4321" }));
    assert.deepEqual(enabledActions(html), ["cancel"]);
    assert.match(html, /not reviewed in this card/);
    assert.ok(!html.includes('data-action="phrase"'), "no phrase box for a plan that is not this card's");
    html = renderPanel(input(states, { draft: null, typed: "SET SLOT 3 TARGET SOC 90 REVIEW 4321" }));
    assert.deepEqual(enabledActions(html), ["cancel"]);
    const spaced = applied(states, 100);
    html = renderPanel(input(reviewed(spaced, 3, "target_soc", "90", "20", "4321", 30), { draft: mine, typed: "SET SLOT 3 TARGET SOC 90 REVIEW 4321" }));
    assert.deepEqual(enabledActions(html), ["cancel"]);
    assert.match(html, /Provisional spacing: wait about 4 min/);
    html = renderPanel(input(states, { draft: mine, typed: "SET SLOT 3 TARGET SOC 90 REVIEW 4321", canCall: false }));
    assert.deepEqual(enabledActions(html), ["cancel"]);
  });

  it("BUSY: the progress strip and no control", () => {
    const states = withState(withState(withState(baseStates(), "script.ecco_cfg_apply_tou_slot_setting", "on"), "input_boolean.ecco_cfg_edit_in_flight", "on"), "input_text.ecco_cfg_edit_last_result", "IN PROGRESS - slot 3 target SOC 20 % -> 90 %: waiting for a fresh configuration read");
    const html = renderPanel(input(states, { draft: { slot: 3, setting: "target_soc", value: "90" } }));
    assert.match(html, /Applying/);
    assert.equal(buttons(html).length, 0);
    assert.equal((html.match(/<li class="seen"/g) ?? []).length, 1);
    assert.match(html, /Success is reported only when the editor itself writes APPLIED AND VERIFIED/);
  });

  it("LOCKED: the verbatim text, the recovery steps and an Acknowledge that needs the exact phrase", () => {
    const states = withState(withState(baseStates(), "input_boolean.ecco_cfg_edit_review_required", "on"), "input_text.ecco_cfg_edit_last_result", "UNCERTAIN - firmware: VERIFY FAILED; later read: incomplete");
    let html = renderPanel(input(states));
    assert.match(html, /manual review needed/);
    assert.match(html, /UNCERTAIN - firmware: VERIFY FAILED/);
    assert.match(html, /Do not retry/);
    assert.deepEqual(enabledActions(html), []);
    html = renderPanel(input(states, { ackTyped: "I HAVE CHECKED THE TOU SLOTS" }));
    assert.deepEqual(enabledActions(html), ["ack"]);
    html = renderPanel(input(states, { ackTyped: "i have checked the tou slots" }));
    assert.deepEqual(enabledActions(html), []);
    // P2: the tail of the Apply (in flight or the script still on) holds Acknowledge even with the exact phrase
    html = renderPanel(input(withState(states, "input_boolean.ecco_cfg_edit_in_flight", "on"), { ackTyped: "I HAVE CHECKED THE TOU SLOTS" }));
    assert.deepEqual(enabledActions(html), []);
    assert.match(html, /still being judged/);
  });

  it("P5: an expired or code-mismatched REVIEWED plan in OUTCOME is titled as expired, not as unrecognised", () => {
    const html = renderPanel(input(reviewed(baseStates(), 3, "target_soc", "90", "20", "4321", 660)));
    assert.match(html, /Review expired or not current: review again/);
    assert.ok(!/not recognised/.test(html));
  });

  it("P1: Apply is held when the reviewed slot itself becomes ineligible after the Review", () => {
    const states = withState(reviewed(baseStates(), 3, "target_soc", "90", "20", "4321", 30), slotIds(PREFIX, 3).flags, "unavailable", 20_000);
    const html = renderPanel(input(states, { draft: { slot: 3, setting: "target_soc", value: "90" }, typed: "SET SLOT 3 TARGET SOC 90 REVIEW 4321" }));
    assert.deepEqual(enabledActions(html), ["cancel"]);
    assert.match(html, /Slot 3: The slot&#39;s raw flags are unreadable/);
  });

  it("OUTCOME: applied with Undo, failed / refused verbatim, uncertain, and unknown fails closed", () => {
    let html = renderPanel(input(applied(baseStates())));
    assert.match(html, /Applied and verified/);
    assert.match(html, /Undo: review slot 3 target SOC back to 20 %/);
    assert.deepEqual(enabledActions(html), ["undo"]);
    assert.match(html, new RegExp(esc(APPLIED_TEXT).slice(0, 40)));
    html = renderPanel(input(withState(applied(baseStates()), "sensor.ecco_clock_dongle_ecco_timezone3_soc", "20", 20_000)));
    assert.match(html, /Undo is not offered/);
    assert.deepEqual(enabledActions(html), []);
    html = renderPanel(input(withState(baseStates(), "input_text.ecco_cfg_edit_last_result", "FAILED - the firmware refused the Apply (REJECTED - bus busy); nothing written (counter and later reads agree)")));
    assert.match(html, /did not complete: nothing written/);
    assert.match(html, /REJECTED - bus busy/);
    html = renderPanel(input(withState(baseStates(), "input_text.ecco_cfg_edit_last_result", "REVIEW REFUSED - supervision not stable or a failback episode is open; nothing written")));
    assert.match(html, /Refused: nothing written/);
    assert.match(html, /supervision not stable or a failback episode is open/);
    assert.match(html, /supervised dongle reboot clears it/, "the shadow-latch explanation rides on the Review's own refusal");
    html = renderPanel(input(withState(baseStates(), "input_text.ecco_cfg_edit_last_result", "some new text the card has never seen"), { draft: { slot: 3, setting: "target_soc", value: "90" } }));
    assert.match(html, /not one this card recognises/);
    assert.deepEqual(enabledActions(html), [], "unknown result: no editor, no button");
    html = renderPanel(input(applied(baseStates()), { draft: { slot: 3, setting: "power", value: "7900" } }));
    assert.deepEqual(enabledActions(html), ["undo", "step", "step", "review", "cancel"], "an outcome and a new draft can show together");
  });

  it("the masked form hides typed text and reduces the numeric draft to its validity, so typing does not rewrite the panel", () => {
    const states = reviewed(baseStates(), 3, "target_soc", "90", "20", "4321", 30);
    const mine: Draft = { slot: 3, setting: "target_soc", value: "90" };
    const a = renderPanel(input(states, { draft: mine, typed: "SET SLOT 3 TAR" }), true);
    const b = renderPanel(input(states, { draft: mine, typed: "SET SLOT 3 TARGET SOC 9" }), true);
    assert.equal(a, b);
    assert.ok(!a.includes("SET SLOT 3 TAR\""));
    const c = renderPanel(input(states, { draft: mine, typed: "SET SLOT 3 TARGET SOC 90 REVIEW 4321" }), true);
    assert.notEqual(a, c, "the gate flip is a change");
    const e1 = renderPanel(input(baseStates(), { draft: { ...mine, value: "101" } }), true);
    const e2 = renderPanel(input(baseStates(), { draft: { ...mine, value: "-1" } }), true);
    assert.equal(e1, e2, "two invalid values with the same reason (tsr1: the range is 0-100 %, so 9 and 1 are valid now)");
    assert.equal(renderPanel(input(baseStates(), { draft: { ...mine, value: "9" } }), true), renderPanel(input(baseStates(), { draft: { ...mine, value: "0" } }), true), "valid values share one key, 0 included");
    const e3 = renderPanel(input(baseStates(), { draft: { ...mine, value: "90" } }), true);
    assert.notEqual(e1, e3);
    assert.ok(renderPanel(input(states, { draft: mine, typed: "SET" }), false).includes('value="SET"'), "the unmasked form carries the typed text");
  });
});
