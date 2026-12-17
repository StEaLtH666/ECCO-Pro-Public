// Test support for the reserve panel: the one set of end-to-end checks that both the real card and every source mutant of the panel are run against.
// Nothing here sends anything: the card's hass records each call. The card instance holds the panel's page state, so every `mk()` starts clean.
import { handlersOf } from "./controlsProbe.ts";
import type { Handler } from "./controlsProbe.ts";
import { flatten } from "./loadCard.ts";
import { NOW_MS } from "./overrideFixtures.ts";
import { EFFECTIVE_ID, OWNER_ID, RESULT_ID, SCRIPT_ID, STANDING, STATUS_ID, TEXT, panelConfig, reserveStates } from "./reserveFixtures.ts";
import type { ReserveOpts } from "./reserveFixtures.ts";
import type { States } from "./fixtures.ts";

type Ctor = new () => { render(): unknown; setConfig(c: unknown): void; hass?: unknown; [k: string]: unknown };

const BLOCK = 'data-block="reserve"';
export const BANNED =/\b(held|hold|holds|holding|enforce|enforced|enforces|enforcing|enforcement|guarantee|guaranteed|guarantees|protected|protects|protecting)\b/i;

export const reserveCall = (value: number, confirm: boolean) => ({ domain: "script", service: "turn_on", data: { entity_id: SCRIPT_ID, variables: { value, confirm } } });

/** Every problem the reserve panel's end-to-end checks find in a card class (empty = all passed). */
export function reservePanelProblems(Card: Ctor): string[] {
  const bad: string[] = [];
  const realNow = Date.now;
  Date.now = () => NOW_MS;
  const mk = (states: States, config: Record<string, unknown> = {}, plan: Record<string, unknown> = {}) => {
    const calls: unknown[][] = [];
    const card = new Card();
    card.setConfig(panelConfig(config, plan));
    card.hass = { states, callService: (...a: unknown[]) => { calls.push(a); return Promise.resolve(); } };
    const view = () => (card as unknown as { _renderPlan(): unknown })._renderPlan();
    const text = () => flatten(view());
    const hs = (): Handler[] => handlersOf(view());
    const type = (v: string) => {
      const h = hs().find((x) => x.attr === "@input");
      if (h) (h.fn as unknown as (e: unknown) => void)({ target: { value: v } });
    };
    const clicks = (): Handler[] => hs().filter((x) => x.attr === "@click");
    return { card, calls, view, text, hs, type, clicks };
  };
  const sentCalls = (calls: unknown[][]) => calls.map((c) => ({ domain: c[0], service: c[1], data: c[2] }));
  try {
    // 1. the option off (absent, false, the string "true", 1): no panel and no handler, and nothing else in the section changes
    for (const [label, plan] of [["absent", { reserve_panel: undefined }], ["false", { reserve_panel: false }], ["a string", { reserve_panel: "true" }], ["a number", { reserve_panel: 1 }]] as const) {
      const a = mk(reserveStates(), {}, plan as Record<string, unknown>);
      if (a.text().includes(BLOCK) || a.hs().length) bad.push("the panel appears with the option " + label);
    }
    // 2. on, with today's house: the panel shows the figures and the read-back in words; one field and one button
    {
      const a = mk(reserveStates());
      const t = a.text();
      if (!t.includes(BLOCK)) bad.push("the panel does not appear with the option on");
      if (a.hs().length !== 2 || a.hs()[0]?.attr !== "@input" || a.hs()[1]?.attr !== "@click") bad.push("the panel does not have exactly one field and one button: " + a.hs().map((h) => h.attr).join(","));
      if (!t.includes("data-readback=BELOW") || !t.includes("read 0 %, below the reserve ECCO's plan uses (5 %)")) bad.push("the BELOW read-back is not said in words with its figures");
      const own = t.slice(t.indexOf(BLOCK));
      if (own.length < 400 || BANNED.test(own)) bad.push("the panel says held, enforced or protected: " + (BANNED.exec(own)?.[0] ?? "(or is empty)"));
    }
    // 3. a raise sends exactly one call and no confirmation; a second press while the answer is awaited sends nothing
    {
      const a = mk(reserveStates());
      a.type("10");
      if (!a.text().includes("Set to 10 %")) bad.push("the Set button does not name the value");
      a.clicks()[0]?.fn();
      const sent = sentCalls(a.calls);
      if (sent.length !== 1 || JSON.stringify(sent[0]) !== JSON.stringify(reserveCall(10, false))) bad.push("a raise did not send exactly the one call without a confirmation: " + JSON.stringify(sent));
      a.clicks()[0]?.fn();
      if (a.calls.length !== 1) bad.push("a second press while waiting for the answer sent another call");
      if (!a.text().includes('data-reserve-request="waiting"')) bad.push("the panel does not say it is waiting for the answer");
    }
    // 4. a lowering: the first press sends NOTHING and shows the lowering text; only the separate Confirm sends, with the confirmation; Keep sends nothing
    {
      const a = mk(reserveStates());
      a.type("3");
      a.clicks()[0]?.fn();
      if (a.calls.length !== 0) bad.push("the first press of a lowering sent a call");
      const t = a.text();
      if (!t.includes("data-reserve-confirm-text") || !t.includes("Lowering your reserve from 5 % to 3 %")) bad.push("the lowering text is not shown after the first press");
      const cl = a.clicks();
      if (cl.length !== 3) bad.push("the confirm step does not offer Set, Confirm and Keep: " + cl.length);
      cl[2]?.fn();
      if (a.calls.length !== 0 || a.text().includes("data-reserve-confirm-text")) bad.push("Keep sent a call or left the lowering text up");
      a.type("3");
      a.clicks()[0]?.fn();
      a.clicks()[1]?.fn();
      const sent = sentCalls(a.calls);
      if (sent.length !== 1 || JSON.stringify(sent[0]) !== JSON.stringify(reserveCall(3, true))) bad.push("Confirm did not send exactly the one call with the confirmation: " + JSON.stringify(sent));
      // typing a different value drops a lowering text that was shown for an earlier one
      const b = mk(reserveStates());
      b.type("3");
      b.clicks()[0]?.fn();
      b.type("2");
      if (b.text().includes("data-reserve-confirm-text")) bad.push("a lowering text stays up after another value is typed");
      if (b.clicks().length !== 1) bad.push("a Confirm is offered for a value it was not shown for");
    }
    // 5. a raise that stays below the reserve the plan uses (a power-cut reserve runs) also asks first
    {
      const a = mk(reserveStates({ effective: 80, status: "BELOW", floor: 0, reason: "x" }));
      a.type("20");
      a.clicks()[0]?.fn();
      if (a.calls.length !== 0 || !a.text().includes("stays below the reserve ECCO's plan uses now (80 %)")) bad.push("a raise below the plan reserve does not ask first");
    }
    // 6. what the card will not send: not a whole percent in range, no change, an unreadable plan reserve for a lowering
    for (const v of ["", "abc", "5.5", "-1", "81", "1e1", "5"]) {
      const a = mk(reserveStates());
      a.type(v);
      a.clicks()[0]?.fn();
      if (a.calls.length) bad.push("a call was sent for the typed value " + JSON.stringify(v));
      if (v === "81" && !a.text().includes("must be from 0 to 80 percent")) bad.push("a value above the range is not said to be out of range");
      if (v === "5.5" && !a.text().includes("must be a whole percent")) bad.push("a value that is not whole is not said so");
      if (v === "abc" && !a.text().includes("That is not a number")) bad.push("a value that is not a number is not said so");
    }
    {
      // a press of a drawing the page has moved on from does nothing
      const a = mk(reserveStates());
      a.type("10");
      const old = a.clicks()[0];
      a.type("11");
      old?.fn();
      if (a.calls.length) bad.push("a handler of an earlier drawing sent a call");
    }
    {
      const a = mk(reserveStates({ effective: null }));
      a.type("3");
      a.clicks()[0]?.fn();
      if (a.calls.length || a.text().includes("data-reserve-confirm-text")) bad.push("a lowering is offered while the plan reserve cannot be read");
      const b = mk(reserveStates({ effective: "unavailable" }));
      b.type("10");
      b.clicks()[0]?.fn();
      if (b.calls.length !== 1) bad.push("a raise is refused only because the plan reserve cannot be read");
    }
    // 7. fail closed: each of these turns the control off, says why, and a press sends nothing
    const off: [string, ReserveOpts, Record<string, unknown>?][] = [
      ["the script is missing", { script: false }],
      ["the owner's reserve cannot be read", { owner: "unavailable" }],
      ["the helper's range is missing", { min: null }],
      ["the first-run flag is off", { firstRun: "off" }],
      ["the first-run flag is missing", { firstRun: null }],
      ["the first-run flag is unavailable", { firstRun: "unavailable" }],
      ["the helper's maximum is missing", { max: null }],
      ["the result text is missing", { result: null }],
      ["the result text is unavailable", { result: "unavailable" }],
      ["the read-back is missing", { status: null }],
      ["the read-back is unavailable", { status: "unavailable" }],
      ["the read-back is unknown", { status: "unknown" }],
      ["the read-back reads a state the card does not know", { status: "HOLDING" }],
      ["the warning sensor is missing", { flag: null }],
      ["the warning sensor is unavailable", { flag: "unavailable" }],
      ["the two read-back sensors disagree (BELOW, warning off)", { status: "BELOW", flag: "off" }],
      ["the two read-back sensors disagree (MATCH, warning on)", { status: "MATCH", floor: 5, flag: "on" }],
    ];
    for (const [why, opts] of off) {
      const a = mk(reserveStates(opts));
      a.type("10");
      a.clicks()[0]?.fn();
      const t = a.text();
      if (a.calls.length) bad.push("a call was sent while " + why);
      if (!t.includes("data-reserve-edit=off") || !t.includes("data-reserve-disabled")) bad.push("the control is not turned off, with a reason, while " + why);
    }
    {
      const a = mk(reserveStates(), {}, { reserve: "input_number.something_else" });
      a.type("10");
      a.clicks()[0]?.fn();
      if (a.calls.length || !a.text().includes("data-reserve-edit=off")) bad.push("a call was sent while the card's reserve entity is not the one the script writes");
    }
    // 8. the answer: a changed text is read against the helper; an OK that the helper does not show is NOT confirmed; no answer is said after a while
    {
      const states = reserveStates();
      const a = mk(states);
      a.type("10");
      a.clicks()[0]?.fn();
      (states as Record<string, unknown>)[RESULT_ID] = { state: TEXT.ok(10, 5) };
      const notYet = a.text();
      if (!notYet.includes("data-readback-outcome=not_confirmed") || !notYet.includes("NOT confirmed")) bad.push("an OK that the helper does not show is not called NOT confirmed");
      (states as Record<string, unknown>)[OWNER_ID] = { state: "10", attributes: { min: 0, max: 80 } };
      const done = a.text();
      if (!done.includes("data-readback-outcome=confirmed") || !done.includes("Confirmed: your reserve reads 10 %.")) bad.push("an OK that the helper shows is not called confirmed");
      if (!done.includes("Last answer: " + TEXT.ok(10, 5))) bad.push("the script's answer is not shown verbatim");
      const b = mk(reserveStates());
      b.type("10");
      b.clicks()[0]?.fn();
      Date.now = () => NOW_MS + 31_000;
      const quiet = b.text();
      if (!quiet.includes('data-reserve-request="no_answer"')) bad.push("no answer after 30 seconds is not said");
      if (quiet.includes("data-reserve-edit=off")) bad.push("the control stays off after no answer came");
      Date.now = () => NOW_MS;
    }
    // 9. the allow-lists: the card drops every call that is not exactly the one reserve call, and the plan path does not carry it
    {
      const a = mk(reserveStates());
      const sendR = (call: unknown) => (a.card as unknown as { _callReserveService(c: unknown): void })._callReserveService(call);
      const sendP = (call: unknown) => (a.card as unknown as { _callPlanService(c: unknown): void })._callPlanService(call);
      const forged: unknown[] = [
        { domain: "button", service: "press", data: { entity_id: "button.x" } },
        { domain: "script", service: "turn_on", data: { entity_id: "script.something_else", variables: { value: 5, confirm: false } } },
        { domain: "script", service: "turn_on", data: { entity_id: SCRIPT_ID, variables: { value: 5, confirm: false, extra: 1 } } },
        { domain: "script", service: "turn_on", data: { entity_id: SCRIPT_ID, variables: { value: 5 } } },
        { domain: "script", service: "turn_on", data: { entity_id: SCRIPT_ID, variables: { value: 81, confirm: false } } },
        { domain: "script", service: "turn_on", data: { entity_id: SCRIPT_ID, variables: { value: 5.5, confirm: false } } },
        { domain: "script", service: "turn_on", data: { entity_id: SCRIPT_ID, variables: { value: 5, confirm: "true" } } },
        { domain: "script", service: "turn_on", data: { entity_id: SCRIPT_ID, extra: 1, variables: { value: 5, confirm: false } } },
        { domain: "script", service: "turn_off", data: { entity_id: SCRIPT_ID, variables: { value: 5, confirm: false } } },
        { domain: "input_number", service: "set_value", data: { entity_id: OWNER_ID, value: 3 } },
        { domain: "number", service: "set_value", data: { entity_id: "number.x", value: 3 } },
      ];
      forged.forEach(sendR);
      if (a.calls.length) bad.push("a forged call was sent by the reserve path: " + JSON.stringify(a.calls[0]));
      sendP(reserveCall(5, false));
      if (a.calls.length) bad.push("the plan path carried the reserve call");
      sendR(reserveCall(5, false));
      if (a.calls.length !== 1) bad.push("the allowed reserve call was dropped");
    }
    // 10. the standing line (owner decision of 14 Dec 2026): in EVERY state of the panel, exactly once, word for word, and with its marker
    {
      const every: [string, ReserveOpts][] = [
        ["the registers match", { status: "MATCH", floor: 5 }],
        ["the registers read below", {}],
        ["the registers read above", { status: "ABOVE", floor: 10 }],
        ["the comparison is pending", { status: "PENDING", floor: null }],
        ["the registers cannot be read", { status: "UNREADABLE", floor: null }],
        ["the read-back is missing", { status: null }],
        ["the script is missing", { script: false }],
        ["your reserve cannot be read", { owner: "unavailable" }],
        ["the plan reserve cannot be read", { effective: null }],
        ["the warning sensor is missing", { flag: null }],
        ["the result text is missing", { result: null }],
      ];
      for (const [why, opts] of every) {
        const t = mk(reserveStates(opts)).text();
        const own = t.slice(t.indexOf(BLOCK));
        if (own.split(STANDING).length - 1 !== 1) bad.push("the standing line is not drawn exactly once, word for word, while " + why);
        if (!own.includes("data-reserve-standing")) bad.push("the standing line has no marker while " + why);
      }
      // it is drawn before the figures and the control, so it is read first
      const t = mk(reserveStates()).text();
      if (!(t.indexOf("data-reserve-standing") > 0 && t.indexOf("data-reserve-standing") < t.indexOf("data-figure=\"reserve-own\""))) bad.push("the standing line is not drawn above the figures");
    }
  } catch (e) {
    bad.push("threw " + (e instanceof Error ? e.message : String(e)).slice(0, 160));
  } finally {
    Date.now = realNow;
  }
  void EFFECTIVE_ID;
  void STATUS_ID;
  return bad;
}
