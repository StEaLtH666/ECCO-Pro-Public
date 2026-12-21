// ECCO Intelligence, read through the Intelligence card's own pure core (pure: no DOM, no clock but the injected one).
//
// The guards are NOT re-written here: deriveModel of ecco-intelligence-card applies, unchanged, the contract check (version, mode
// SHADOW, applies_nothing), the null rule (no figure under STARTING, PAUSED, STALE or SELF_TEST_FAILED), the validity rule
// (valid_until against the card's clock), the same-publish rule (an item figure only with the status's own generated_at) and the
// watchdog. This module only reshapes its answer into what the strategy model needs, and keeps what a figure's absence means.
//
// The Intelligence entity ids are the contract's own, held as defaults in that card (data map F-5): they are never configured and
// never written in YAML.
import { DEFAULT_ENTITIES, deriveModel } from "../../../ecco-intelligence-card/ecco-intelligence-card.js";
import type { States } from "../../../ecco-design/src/types.ts";

export const ITEM_KEYS = ["charge_target", "overnight_demand", "export_event", "dump_to_grid", "predicted_day_load", "pv_tomorrow", "predicted_morning_soc"] as const;
export type ItemKey = (typeof ITEM_KEYS)[number];

export type Level = "HIGH" | "MEDIUM" | "LOW" | "INSUFFICIENT";
const LEVELS: readonly string[] = ["HIGH", "MEDIUM", "LOW", "INSUFFICIENT"];

export interface Blocker {
  code: string;
  text: string;
}

export interface IntelItem {
  key: ItemKey;
  recognised: boolean;
  /** OK, BLOCKED, INSUFFICIENT_DATA, NO_ADVICE or WITHHELD; null when the entity is missing or not the contract's. */
  status: string | null;
  /** The figure; null whenever the null rule or a guard withholds it. */
  value: number | null;
  confidence: Level | null;
  reasons: string[];
  blockers: Blocker[];
  /** The OK recommendation summary (the entity's `advice` attribute); null unless a figure is allowed. */
  advice: Record<string, unknown> | null;
  /** The Intelligence card's own one-word note for a missing figure ("Updating", "Not available", "No advice", ...). */
  note: string;
  /** The forecast's own range [p10, p90] in the item's unit (the morning level, solar), when it is published and valid; null otherwise. */
  band: [number, number] | null;
  /** When this item's figure stops being valid (the item's valid_until), or null. */
  validMs: number | null;
}

export interface IntelRead {
  kind: "not_publishing" | "not_recognised" | "null" | "live";
  /** The status entity's state (OK, NO_ADVICE, BLOCKED, INSUFFICIENT_DATA, STARTING, STALE, PAUSED, SELF_TEST_FAILED), or null. */
  status: string | null;
  /** Why a live result's figures are withheld: expired, clock_ahead, watchdog_off, or "" when they are not. */
  withheld: string;
  pause: "on" | "off" | "missing" | "unknown";
  watchdog: "on" | "off" | "missing" | "unknown";
  generatedMs: number | null;
  validMs: number | null;
  /** OK, DEGRADED, BLOCKED or UNKNOWN. */
  dataQuality: string;
  numbersAllowed: boolean;
  blockers: Blocker[];
  reasons: string[];
  items: Record<ItemKey, IntelItem>;
  /** The time of the last good result, shown only as "last good result at HH:MM, not current". */
  lastGoodMs: number | null;
  integrationVersion: string | null;
}

const isObj = (v: unknown): v is Record<string, unknown> => v !== null && typeof v === "object" && !Array.isArray(v);
const asLevel = (v: unknown): Level | null => (typeof v === "string" && LEVELS.includes(v.toUpperCase()) ? (v.toUpperCase() as Level) : null);
const textList = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string" && x.length > 0) : []);
const blockerList = (v: unknown): Blocker[] =>
  Array.isArray(v) ? v.filter((b) => isObj(b) && typeof b.code === "string" && b.code.length > 0).map((b) => ({ code: String((b as Record<string, unknown>).code), text: typeof (b as Record<string, unknown>).text === "string" ? String((b as Record<string, unknown>).text) : "" })) : [];

function emptyItem(key: ItemKey): IntelItem {
  return { key, recognised: false, status: null, value: null, confidence: null, reasons: [], blockers: [], advice: null, note: "", band: null, validMs: null };
}

function emptyItems(): Record<ItemKey, IntelItem> {
  return Object.fromEntries(ITEM_KEYS.map((k) => [k, emptyItem(k)])) as Record<ItemKey, IntelItem>;
}

/** Read ECCO Intelligence from hass.states at the card's clock. Never throws; anything unreadable is an honest "not publishing" or "not recognised". */
export function readIntel(states: States, nowMs: number): IntelRead {
  const vm = deriveModel(states, DEFAULT_ENTITIES, nowMs) as Record<string, unknown> & {
    items?: Array<Record<string, unknown>>;
    lastGood?: { genMs?: number } | null;
  };
  const kind = (vm.kind as string) || "not_publishing";
  const base: IntelRead = {
    kind: kind === "live" || kind === "null" || kind === "not_recognised" ? kind : "not_publishing",
    status: typeof vm.status === "string" ? vm.status : null,
    withheld: typeof vm.withheld === "string" ? vm.withheld : "",
    pause: (vm.paused as IntelRead["pause"]) ?? "missing",
    watchdog: (vm.watchdog as IntelRead["watchdog"]) ?? "missing",
    generatedMs: typeof vm.genMs === "number" ? vm.genMs : null,
    validMs: typeof vm.validMs === "number" ? vm.validMs : null,
    dataQuality: typeof vm.dataQuality === "string" ? vm.dataQuality : "UNKNOWN",
    numbersAllowed: vm.numbersAllowed === true,
    blockers: blockerList(vm.blockers),
    reasons: textList(vm.reasons),
    items: emptyItems(),
    lastGoodMs: vm.lastGood && typeof vm.lastGood.genMs === "number" ? vm.lastGood.genMs : null,
    integrationVersion: typeof vm.integrationVersion === "string" ? vm.integrationVersion : null,
  };
  for (const raw of vm.items ?? []) {
    const key = raw.key as ItemKey;
    if (!(ITEM_KEYS as readonly string[]).includes(key)) continue;
    const adv = raw.advice;
    base.items[key] = {
      key,
      recognised: raw.recognised === true,
      status: typeof raw.status === "string" ? raw.status : null,
      value: typeof raw.value === "number" && Number.isFinite(raw.value) ? raw.value : null,
      confidence: asLevel(raw.confidence),
      reasons: textList(raw.reasons),
      blockers: blockerList(raw.blockers),
      advice: isObj(adv) ? adv : null,
      note: typeof raw.note === "string" ? raw.note : "",
      band: Array.isArray(raw.band) && raw.band.length === 2 && typeof raw.band[0] === "number" && typeof raw.band[1] === "number" && Number.isFinite(raw.band[0]) && Number.isFinite(raw.band[1]) && raw.band[0] <= raw.band[1] ? [raw.band[0], raw.band[1]] : null,
      validMs: typeof raw.validMs === "number" && Number.isFinite(raw.validMs) ? raw.validMs : null,
    };
  }
  return base;
}

/**
 * The same read without any advice figure: every item keeps its status, confidence, reasons and blockers (the "why" of a state that has no advice),
 * but no value and no advice summary. Used whenever the day is not in the planned state, so a paused, stale, blocked or idle day can never print
 * an advice figure, even if a figure is still readable on an entity (for example while the pause switch is on and the last result has not expired).
 */
export function stripFigures(r: IntelRead): IntelRead {
  const items = Object.fromEntries(Object.entries(r.items).map(([k, i]) => [k, { ...i, value: null, advice: null, band: null, validMs: null }])) as Record<ItemKey, IntelItem>;
  return { ...r, items, numbersAllowed: false };
}

/** A finite number of an advice summary key, or null. */
export function adviceNumber(item: IntelItem, key: string): number | null {
  const v = item.advice ? item.advice[key] : undefined;
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

/** A text of an advice summary key, or null. */
export function adviceText(item: IntelItem, key: string): string | null {
  const v = item.advice ? item.advice[key] : undefined;
  return typeof v === "string" && v.length > 0 ? v : null;
}
