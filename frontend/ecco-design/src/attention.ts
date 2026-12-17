// attention(states, cfg): the ONE shared rule for "what needs the owner" (UI_SPEC 4.4). The strip, the master cards, the controls
// card, the strategy docks, the navigation tiles and the Geek folds all call it, so they agree: a state may grow or promote a card,
// never push the strip down or hide it (rule R8). It READS entities and returns data; it calls nothing and writes nothing.
//
// Safety rules it keeps (each has a test):
//   - unknown is never off: the recovery latch must read exactly "on" or "off"; anything else (unavailable, unknown, missing, not
//     configured, a stray word) is a STOP item, as in the strip.
//   - an input that cannot be read GROWS the strip (a note naming the key); it is never silence (review finding UI-02).
//   - a button that was never pressed reads `unknown` and is not unavailable (UI-01): attention() reads no button state at all.
//   - explanation may fold, safety state may not: only items with `opens: false` (a normal running session on the strip) stay calm.
//   - texts are Production words (no register, lease, snapshot, SOC, F4 ...) and pass productionViolations(); the Geek scopes reuse them.
//
// Scopes follow the table of UI_SPEC 4.4: strip, gentle (the Why box), charging and exporting (the master cards), controls,
// strategy, health (the System health tile), geek_record and geek_profile (the Geek folds).
import type { States } from "./types.ts";
import { readEntity, readNumber, readOn, readTokens } from "./read.ts";
import type { Reading } from "./read.ts";
import { clean } from "./text.ts";
import { DEFAULT_HEALTH_IDS, healthWord } from "./health.ts";
import type { HealthIds } from "./health.ts";

export type AttentionScope = "strip" | "gentle" | "charging" | "exporting" | "controls" | "strategy" | "health" | "geek_record" | "geek_profile";
export const ATTENTION_SCOPES: readonly AttentionScope[] = ["strip", "gentle", "charging", "exporting", "controls", "strategy", "health", "geek_record", "geek_profile"];

/** info: working normally; note: worth reading; look: needs a look; stop: ECCO has stopped or may not have stopped. */
export type Severity = "info" | "note" | "look" | "stop";
export const SEVERITY_ORDER: readonly Severity[] = ["info", "note", "look", "stop"];

export interface AttentionItem {
  code: string;
  scope: AttentionScope;
  severity: Severity;
  /** One plain Production sentence. */
  text: string;
  /** True when the card in this scope opens (or moves up) by itself because of this item. */
  opens: boolean;
}

/** The entity ids attention() reads, by role. Every key is optional: an absent key is simply not evaluated (the latch is the exception). */
export interface AttentionIds {
  // the strip's own keys
  recovery_latch?: string;
  f4_state?: string;
  deadman_armed?: string;
  alert_active?: string;
  gentle_active?: string;
  free_power_active?: string;
  dump_active?: string;
  readiness?: string;
  readiness_blockers?: string;
  start_inhibit?: string;
  plan_export_hold?: string;
  planned_stop_owed?: string;
  baseline_tick_overdue?: string;
  // the master cards (the read models of the control state package, and the recovery state of each function)
  charge_control_state?: string;
  export_control_state?: string;
  free_power_recovery_state?: string;
  dump_recovery_state?: string;
  // the controls card
  reserve_floor_status?: string;
  plan_effective_reserve?: string;
  reserve_setting?: string;
  // strategy and the Geek folds
  intel_status?: string;
  fallback_status?: string;
  held_back?: string;
}

/** Inputs that come from another lane's own model, not from one entity. All optional; an absent value never opens anything. */
export interface AttentionContext {
  /** The Gentle hero state word (lane A's ladder): one of GENTLE_WHY_OPEN opens the Why box. */
  gentleState?: string | null;
  strategy?: { confidence?: string | null; intelligenceOk?: boolean | null; adviceDiffers?: boolean | null } | null;
  profile?: { candidateReady?: boolean | null; neverReviewed?: boolean | null } | null;
}

export interface AttentionConfig {
  ids: AttentionIds;
  /** The health ids, or true for DEFAULT_HEALTH_IDS. Absent: no health scope. */
  health?: HealthIds | true | null;
  ctx?: AttentionContext | null;
}

export interface AttentionResult {
  /** Every item, in a stable order (scope order, then rule order). */
  items: AttentionItem[];
  byScope: Record<AttentionScope, AttentionItem[]>;
  /** True per scope when any item of that scope opens its card. */
  open: Record<AttentionScope, boolean>;
  /** Some item is severity "stop" (recovery waiting or unreadable, or the stop could not be confirmed). */
  stopped: boolean;
  worst: Severity;
  /** The keys of configured inputs that could not be read, in a stable order. */
  unreadable: string[];
}

/** The Gentle hero states that open the Why box (UI_SPEC 4.4). */
export const GENTLE_WHY_OPEN: readonly string[] = ["held", "reduced", "blocked", "degraded", "start_inhibited", "stopped", "fault"];

// Readiness blockers that mean a safety or data-trust condition (review UI-02): they are a "look", not a quiet note.
const SAFETY_BLOCKERS: readonly string[] = [
  "RECOVERY_LATCH",
  "DONGLE_UNAVAILABLE",
  "FIRMWARE_NOT_R1",
  "SUPERVISION_UNSTABLE",
  "URM_NOT_READY",
  "PROFILE_NOT_VALID",
  "LIVE_NOT_MATCH",
  "IMPORT_DATA_UNTRUSTED",
];

const HELD_BY_WORDS: Readonly<Record<string, string>> = {
  hold_battery: "Hold battery",
  skip_tonight: "Skip tonight",
  prepare_power_cut: "Prepare for power cut",
};

const sevRank = (s: Severity): number => SEVERITY_ORDER.indexOf(s);

export function attention(states: States, cfg: AttentionConfig): AttentionResult {
  const ids = cfg.ids;
  const ctx = cfg.ctx ?? {};
  const items: AttentionItem[] = [];
  const unreadable: string[] = [];
  const add = (scope: AttentionScope, code: string, severity: Severity, text: string, opens = true): void => {
    items.push({ code, scope, severity, text: clean(text), opens });
  };
  const unread = (key: string, label: string, scopes: AttentionScope[] = ["strip"]): void => {
    if (!unreadable.includes(key)) unreadable.push(key);
    for (const s of scopes) add(s, `INPUT_UNREADABLE_${key.toUpperCase()}`, "note", `${label} cannot be read right now.`);
  };
  const read = (key: keyof AttentionIds): Reading => readEntity(states, ids[key]);
  const configured = (r: Reading): boolean => r.status !== "unconfigured";

  // ---- the latch: fail closed -------------------------------------------------------------------------------------------------
  const latch = read("recovery_latch");
  const latchOn = latch.status === "ok" && latch.state === "on";
  const latchOff = latch.status === "ok" && latch.state === "off";
  if (latchOn) {
    add("strip", "LATCH_ON", "stop", "ECCO has stopped charging and is waiting for a recovery to finish.");
    add("gentle", "GENTLE_STOPPED", "stop", "ECCO has stopped charging and is waiting for a recovery to finish.");
    add("geek_record", "RECORD_LATCH_ON", "stop", "A recovery is waiting to be cleared.");
  } else if (!latchOff) {
    if (!unreadable.includes("recovery_latch")) unreadable.push("recovery_latch");
    add("strip", "LATCH_UNREADABLE", "stop", "ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.");
    add("gentle", "GENTLE_STOPPED", "stop", "ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.");
    add("geek_record", "RECORD_LATCH_UNREADABLE", "stop", "The recovery state cannot be read.");
  }

  // ---- the stop (F4) progress ---------------------------------------------------------------------------------------------------
  const f4 = read("f4_state");
  if (configured(f4)) {
    if (f4.status !== "ok") unread("f4_state", "The stop progress");
    else {
      const w = (f4.state as string).toUpperCase();
      if (w === "UNCONFIRMED") {
        add("strip", "STOP_UNCONFIRMED", "stop", "Grid charging may NOT have stopped. ECCO is retrying.");
        add("gentle", "GENTLE_STOPPED", "stop", "Grid charging may NOT have stopped. ECCO is retrying.");
      } else if (w === "PENDING") {
        add("strip", "STOP_PENDING", "look", "Stopping grid charging. Confirming it has stopped.");
      }
    }
  }

  // ---- the 5-minute safety timer, the alert, the owed stop, the overdue tick ----------------------------------------------------
  const flag = (key: keyof AttentionIds, label: string, whenOn: { code: string; severity: Severity; text: string } | null): void => {
    const r = read(key);
    if (!configured(r)) return;
    const on = readOn(states, ids[key]);
    if (on === null) unread(key, label);
    else if (on && whenOn) add("strip", whenOn.code, whenOn.severity, whenOn.text);
  };
  flag("deadman_armed", "The 5-minute safety timer", { code: "TIMER_ARMED", severity: "note", text: "The 5-minute safety timer is armed." });
  flag("alert_active", "The ECCO alert", { code: "ALERT_ACTIVE", severity: "look", text: "An ECCO alert is active." });
  flag("planned_stop_owed", "The planned stop", { code: "STOP_OWED", severity: "note", text: "A planned stop is owed back to the saved profile." });
  flag("baseline_tick_overdue", "The cheap-rate tick check", { code: "TICK_OVERDUE", severity: "look", text: "A cheap-rate charge tick is overdue and has not been put back." });
  for (const [key, label] of [
    ["gentle_active", "The Gentle charging flag"],
    ["free_power_active", "The Free Power flag"],
    ["dump_active", "The Dump to Grid flag"],
  ] as const) {
    const r = read(key);
    if (!configured(r)) continue;
    const on = readOn(states, ids[key]);
    if (on === null) unread(key, label);
  }

  // ---- readiness and start inhibits (strip and gentle) -----------------------------------------------------------------------------
  const readiness = read("readiness");
  const blockersRead = read("readiness_blockers");
  if (configured(readiness) || configured(blockersRead)) {
    const state = readiness.status === "ok" ? (readiness.state as string).toUpperCase() : null;
    const tokens = configured(blockersRead) ? readTokens(states, ids.readiness_blockers) : [];
    if (configured(readiness) && state === null) unread("readiness", "Gentle readiness");
    if (configured(blockersRead) && tokens === null) unread("readiness_blockers", "The readiness reasons");
    const blocked = state === "NOT_READY" || (tokens !== null && tokens.length > 0);
    if (blocked) {
      const list = tokens ?? [];
      const hard = list.some((t) => SAFETY_BLOCKERS.includes(t.toUpperCase()));
      const text = hard ? "Gentle charging is not ready: a safety or measurement condition needs a look." : "Gentle charging is not ready yet.";
      add("strip", "READINESS_BLOCKED", hard ? "look" : "note", text);
      add("gentle", "GENTLE_BLOCKED", hard ? "look" : "note", text);
    }
  }
  const inhibit = read("start_inhibit");
  if (configured(inhibit)) {
    const tokens = readTokens(states, ids.start_inhibit);
    if (tokens === null) unread("start_inhibit", "The start inhibit list");
    else if (tokens.length) {
      add("strip", "START_INHIBITED", "note", "A start inhibit is on, so a new charge will not start.");
      add("gentle", "GENTLE_START_INHIBITED", "note", "A start inhibit is on, so a new charge will not start.");
    }
  }

  // ---- overrides: the plan hold ----------------------------------------------------------------------------------------------------
  const hold = read("plan_export_hold");
  let heldNames = "";
  if (configured(hold)) {
    if (hold.status !== "ok") unread("plan_export_hold", "The override state", ["strip", "controls"]);
    else if (hold.state !== "clear") {
      const by = hold.attrs.held_by;
      const parts = (Array.isArray(by) ? by.map(String) : String(by ?? "").split(/[,;]/)).map((x) => x.trim().toLowerCase()).filter(Boolean);
      const names = parts.map((p) => HELD_BY_WORDS[p] ?? "an override");
      heldNames = names.length ? [...new Set(names)].join(", ") : "an override";
      const text = `Override on: ${heldNames}.`;
      add("strip", "OVERRIDE_ON", "note", text);
      add("controls", "OVERRIDE_RUNNING", "note", text);
      add("exporting", "EXPORT_HELD", "note", `Held: ${heldNames}.`);
      add("gentle", "GENTLE_HELD", "note", `Held: ${heldNames}.`);
    }
  }

  // ---- the master cards -------------------------------------------------------------------------------------------------------------
  const master = (scope: "charging" | "exporting", key: "charge_control_state" | "export_control_state", name: string): void => {
    const r = read(key);
    if (!configured(r)) return;
    if (r.status !== "ok") {
      add(scope, `${scope.toUpperCase()}_STATE_UNREADABLE`, "note", `${name} state cannot be read right now.`);
      return;
    }
    switch ((r.state as string).toUpperCase()) {
      case "IDLE":
      case "ASSISTED":
        return;
      case "RUNNING":
        add(scope, `${scope.toUpperCase()}_RUNNING`, "info", `${name} is running.`);
        return;
      case "ARMED":
        add(scope, `${scope.toUpperCase()}_STARTING`, "note", `${name} is starting.`);
        return;
      case "PLANNED":
        add(scope, `${scope.toUpperCase()}_SCHEDULED`, "note", `${name} is scheduled.`);
        return;
      case "ENDING":
        add(scope, `${scope.toUpperCase()}_ENDING`, "note", `${name} is ending and putting the inverter settings back.`);
        return;
      case "FAULT":
        add(scope, `${scope.toUpperCase()}_FAILED`, "look", `${name} needs you.`);
        add("geek_record", `${scope.toUpperCase()}_UNRESOLVED_FAULT`, "look", `${name} has an unresolved fault.`);
        return;
      default: // UNKNOWN, or a word this rule does not know: never read as idle
        add(scope, `${scope.toUpperCase()}_STATE_UNREADABLE`, "note", `${name} state cannot be read right now.`);
    }
  };
  master("charging", "charge_control_state", "Free Power");
  master("exporting", "export_control_state", "Dump to Grid");
  const recovery = (scope: "charging" | "exporting", key: "free_power_recovery_state" | "dump_recovery_state", name: string): void => {
    const r = read(key);
    if (!configured(r)) return;
    if (r.status !== "ok") {
      add(scope, `${scope.toUpperCase()}_RECOVERY_UNREADABLE`, "note", `The ${name} recovery state cannot be read right now.`);
      return;
    }
    const v = r.state as string;
    if (v === "NONE" || v.startsWith("ACCEPTED")) return;
    add(scope, `${scope.toUpperCase()}_RECOVERY_OPEN`, "look", `A ${name} recovery is not settled.`);
    add("geek_record", `${scope.toUpperCase()}_RECOVERY_OPEN`, "look", `A ${name} recovery is not settled.`);
  };
  recovery("charging", "free_power_recovery_state", "Free Power");
  recovery("exporting", "dump_recovery_state", "Dump to Grid");

  // ---- the controls card -----------------------------------------------------------------------------------------------------------
  const floor = read("reserve_floor_status");
  if (configured(floor)) {
    if (floor.status !== "ok") add("controls", "FLOOR_UNREADABLE", "note", "The inverter's own floor cannot be read right now.");
    else {
      const w = (floor.state as string).toUpperCase();
      if (w === "BELOW") add("controls", "FLOOR_BELOW", "note", "The inverter's own floor is below your reserve, so your reserve is a planning limit only.");
      else if (w === "UNREADABLE") add("controls", "FLOOR_UNREADABLE", "note", "The inverter's own floor cannot be read right now.");
      else if (!["MATCH", "ABOVE", "PENDING"].includes(w)) add("controls", "FLOOR_UNREADABLE", "note", "The inverter's own floor cannot be read right now.");
    }
  }
  if (ids.plan_effective_reserve && ids.reserve_setting) {
    const plan = readNumber(states, ids.plan_effective_reserve);
    const mine = readNumber(states, ids.reserve_setting);
    if (plan === null || mine === null) add("controls", "RESERVE_UNREADABLE", "note", "Your reserve or the plan reserve cannot be read right now.");
    else if (Math.abs(plan - mine) > 0.05) add("controls", "RESERVE_DIFFERS", "note", "The plan reserve is different from yours while an override is on.");
  }

  // ---- strategy -----------------------------------------------------------------------------------------------------------------------
  const strategy = ctx.strategy ?? null;
  if (strategy) {
    if (typeof strategy.confidence === "string" && strategy.confidence.trim().toLowerCase() === "low") {
      add("strategy", "CONFIDENCE_LOW", "note", "Confidence is low.");
    }
    if (strategy.intelligenceOk === false) add("strategy", "INTELLIGENCE_NOT_OK", "note", "Advice is out of date or unavailable.");
    if (strategy.adviceDiffers === true) add("strategy", "ADVICE_DIFFERS", "note", "Advice differs from what is applied.");
  }
  const intel = read("intel_status");
  if (configured(intel)) {
    if (intel.status !== "ok") add("strategy", "INTELLIGENCE_NOT_OK", "note", "Advice is out of date or unavailable.");
    else if ((intel.state as string).toUpperCase() !== "OK") add("strategy", "INTELLIGENCE_NOT_OK", "note", "Advice is out of date or unavailable.");
  }

  // ---- gentle: the hero state from lane A's ladder -----------------------------------------------------------------------------------
  if (typeof ctx.gentleState === "string" && GENTLE_WHY_OPEN.includes(ctx.gentleState)) {
    add("gentle", `GENTLE_${ctx.gentleState.toUpperCase()}`, "note", "The reason is shown below.");
  }

  // ---- health tile -----------------------------------------------------------------------------------------------------------------------
  if (cfg.health) {
    const h = healthWord(states, cfg.health === true ? DEFAULT_HEALTH_IDS : cfg.health);
    for (const i of h.needLook) add("health", `HEALTH_BAD_${i.key.toUpperCase()}`, "look", `${i.label}: ${i.reason}`);
    for (const i of h.missing) add("health", `HEALTH_MISSING_${i.key.toUpperCase()}`, "note", `${i.label}: ${i.reason}`);
  }

  // ---- Geek folds ----------------------------------------------------------------------------------------------------------------------------
  const held = read("held_back");
  if (configured(held)) {
    const tokens = readTokens(states, ids.held_back);
    if (tokens === null) add("geek_record", "HELD_BACK_UNREADABLE", "note", "The held-back items cannot be read right now.");
    else if (tokens.length) add("geek_record", "HELD_BACK", "note", "Some items are held back.");
  }
  const fb = read("fallback_status");
  if (configured(fb)) {
    if (fb.status !== "ok") add("geek_profile", "PROFILE_UNREADABLE", "note", "The saved profile state cannot be read right now.");
    else {
      switch (fb.state) {
        case "Ready":
          break;
        case "Drifted":
          add("geek_profile", "PROFILE_DRIFT", "look", "The inverter no longer matches the saved profile.");
          break;
        case "Invalidated":
          add("geek_profile", "PROFILE_INVALID", "look", "The saved profile is not valid.");
          break;
        case "Not Captured":
          add("geek_profile", "PROFILE_NEVER_SAVED", "note", "No saved profile has been reviewed yet.");
          break;
        case "Blocked":
          add("geek_profile", "PROFILE_BLOCKED", "look", "The saved profile is blocked.");
          break;
        default:
          add("geek_profile", "PROFILE_CHECK", "note", "The saved profile needs a look.");
      }
    }
  }
  if (ctx.profile?.candidateReady === true) add("geek_profile", "PROFILE_CANDIDATE_READY", "note", "A new saved profile is ready to review.");
  if (ctx.profile?.neverReviewed === true) add("geek_profile", "PROFILE_NEVER_REVIEWED", "note", "The saved profile has never been reviewed.");

  // ---- assemble --------------------------------------------------------------------------------------------------------------------------------
  const ordered = ATTENTION_SCOPES.flatMap((s) => items.filter((i) => i.scope === s));
  const byScope = Object.fromEntries(ATTENTION_SCOPES.map((s) => [s, ordered.filter((i) => i.scope === s)])) as Record<AttentionScope, AttentionItem[]>;
  const open = Object.fromEntries(ATTENTION_SCOPES.map((s) => [s, byScope[s].some((i) => i.opens && i.severity !== "info")])) as Record<AttentionScope, boolean>;
  // a running session is the open master (UI_SPEC 4.4): the one info item that opens
  for (const s of ["charging", "exporting"] as const) if (byScope[s].some((i) => i.code.endsWith("_RUNNING"))) open[s] = true;
  let worst: Severity = "info";
  for (const i of ordered) if (sevRank(i.severity) > sevRank(worst)) worst = i.severity;
  return { items: ordered, byScope, open, stopped: ordered.some((i) => i.severity === "stop"), worst, unreadable };
}

/** Convenience for a view: the first item of a scope that needs a look, else the first that opens, else null. */
export function leadItem(result: AttentionResult, scope: AttentionScope): AttentionItem | null {
  const list = result.byScope[scope];
  const stop = list.find((i) => i.severity === "stop") ?? list.find((i) => i.severity === "look");
  return stop ?? list.find((i) => i.opens && i.severity !== "info") ?? null;
}

