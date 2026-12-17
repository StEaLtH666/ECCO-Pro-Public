// The Phone Fold card's pure part (HA7, the owner's final dashboard decision of 16 Dec 2026): its configuration, the rule that holds the panel open, and its one-line status. No DOM, no clock
// of its own (the card passes the time in), no storage.
//
// The panel is the weather card and the forecast dampening tile of the Intelligence view. On a phone (the card's own width under 600 px) they sit behind one heading with the dampening figure in
// force as the status line; they are HELD OPEN, whatever the person tapped and whatever the width, while the forecast cannot be trusted. Held open when ANY of these is true (a whitelist: only a
// readable, current weather entity and a readable dampening factor fold):
//   weather        the weather entity is missing, unavailable, unknown or has no state
//   weather-stale  the weather entity's last update is older than `stale_hours` (the weather card's own limit, 3 h) or has no usable time
//   dampening      the dampening factor is missing, unavailable, unknown, not a number, or outside 0 to 1 (the package publishes a factor from 0.00 to 1.00)
//   tile           (HA8, review VH3-04) an entity that a hosted card shows for what it says is missing, unavailable or unknown: the other rows of the hosted `entities` card (on the Production
//                  dashboard the latest-finish and dump-window intent sensors; the dampening row is covered by its own reason). They come from the hosted cards' own configuration (`tiles` in
//                  `normaliseConfig`), never from a second list. "NONE" is a normal state of the dump-window sensor and is NOT unreadable.
// WHAT THE RULE CANNOT SEE (stated plainly, review VH3-04): the weather card draws a forecast-error line (and its loading line) from a websocket subscription it makes itself, and it makes none while the
// panel is folded (nothing is made). No entity or `hass` value tells this card that the forecast could not be loaded, so a forecast that cannot be loaded while the weather entity is fresh and the
// dampening factor and the tile entities are readable can sit folded behind the calm status. The panel is NOT open "whenever the card could say something"; it is open whenever this card can know
// that something is wrong.

export const TAG = "ecco-phone-fold-card";
export const VERSION = "0.1.0";
/** The weather card's own limit for the weather entity (its `stale.weather_hours` default). */
export const DEFAULT_STALE_HOURS = 3;
export const HOUR_MS = 3_600_000;

export const TITLE_DEFAULT = "Weather and forecast dampening";
export const CONTENTS_DEFAULT = "The daily weather forecast and the forecast dampening in use";
export const WORDS = {
  dampening: "Forecast dampening in use",
  weatherUnread: "Open: the weather forecast cannot be read",
  weatherStale: "Open: the weather forecast is out of date",
  dampeningUnread: "Open: the forecast dampening cannot be read",
  tileUnread: "Open: a forecast value cannot be read",
  notInstalled: "A card in this panel is not installed.",
  notBuilt: "A card in this panel could not be built.",
} as const;

export interface HostedCard {
  type: string;
  [key: string]: unknown;
}

export interface Config {
  title: string;
  contents: string;
  weather: string;
  dampening: string;
  staleHours: number;
  theme: "auto" | "light" | "dark";
  cards: HostedCard[];
  /** HA8 (VH3-04): the other entities the hosted cards show for what they say, read from their own configuration (the weather and dampening entities have their own reasons and are not repeated). */
  tiles: string[];
}

/** What Home Assistant's own card wrapper reads: not forwarded to a hosted card (a strict card refuses a key it does not know). */
export const WRAPPER_OPTIONS: readonly string[] = ["visibility", "grid_options", "layout_options", "view_layout"];
const KNOWN = new Set(["type", "title", "contents", "weather", "dampening", "stale_hours", "theme", "cards", "card_mod", ...WRAPPER_OPTIONS]);
const ID = /^[a-z0-9_]+\.[a-z0-9_]+$/;
const isObj = (v: unknown): v is Record<string, unknown> => v !== null && typeof v === "object" && !Array.isArray(v);
const plain = (s: unknown, max: number): s is string => typeof s === "string" && s.length <= max && /^[\x20-\x7e]+$/.test(s);

/** Validate a Lovelace configuration; throws (Home Assistant shows the message) on anything malformed or unknown: a mistake never hides a card silently. */
export function normaliseConfig(raw: unknown): Config {
  if (!isObj(raw)) throw new Error(`${TAG}: the configuration must be a mapping`);
  for (const k of Object.keys(raw)) if (!KNOWN.has(k)) throw new Error(`${TAG}: unknown option '${k}'`);
  const title = raw.title === undefined ? TITLE_DEFAULT : raw.title;
  if (!plain(title, 80)) throw new Error(`${TAG}: title must be plain text of at most 80 characters`);
  const contents = raw.contents === undefined ? CONTENTS_DEFAULT : raw.contents;
  if (!plain(contents, 200)) throw new Error(`${TAG}: contents must be plain text of at most 200 characters`);
  if (typeof raw.weather !== "string" || !ID.test(raw.weather)) throw new Error(`${TAG}: weather must be the weather entity id`);
  if (typeof raw.dampening !== "string" || !ID.test(raw.dampening)) throw new Error(`${TAG}: dampening must be the dampening factor's entity id`);
  const staleHours = raw.stale_hours === undefined ? DEFAULT_STALE_HOURS : raw.stale_hours;
  if (typeof staleHours !== "number" || !Number.isFinite(staleHours) || staleHours <= 0 || staleHours > 168) throw new Error(`${TAG}: stale_hours must be 0 to 168 hours`);
  const theme = raw.theme === undefined ? "auto" : raw.theme;
  if (theme !== "auto" && theme !== "light" && theme !== "dark") throw new Error(`${TAG}: theme must be auto, light or dark`);
  const cards = raw.cards;
  if (!Array.isArray(cards) || cards.length < 1 || cards.length > 6) throw new Error(`${TAG}: cards must list one to six cards`);
  for (const c of cards) if (!isObj(c) || typeof c.type !== "string" || c.type === "") throw new Error(`${TAG}: every card needs a type`);
  return { title, contents, weather: raw.weather, dampening: raw.dampening, staleHours, theme, cards: cards as HostedCard[], tiles: hostedEntities(cards as HostedCard[], [raw.weather, raw.dampening]) };
}

/** The most entities one panel watches (a sane bound: the dashboard names two). */
export const MAX_TILES = 24;

/**
 * The entity ids the hosted cards show for what they say, from their own configuration (HA8, VH3-04): `entity` of a single-entity card and every `entities` row that is a bare id or a mapping with an
 * `entity`, in the order written, without repeats and without the ids in `skip`. A row that is not an entity (a section, a divider, a link) names nothing; an `entities` MAPPING (the weather card's
 * overrides) is not a list of rows and is not scanned. Nothing here reads a state.
 */
export function hostedEntities(cards: readonly HostedCard[], skip: readonly string[]): string[] {
  const out: string[] = [];
  const add = (v: unknown): void => {
    if (typeof v === "string" && ID.test(v) && !skip.includes(v) && !out.includes(v) && out.length < MAX_TILES) out.push(v);
  };
  for (const c of cards) {
    add(c.entity);
    if (Array.isArray(c.entities)) for (const row of c.entities) add(isObj(row) ? row.entity : row);
  }
  return out;
}

/** A hosted card's configuration without the keys of Home Assistant's own wrapper (card_mod stays). */
export function childConfig(cfg: HostedCard): HostedCard {
  const out: HostedCard = { type: cfg.type };
  for (const [k, v] of Object.entries(cfg)) if (k !== "type" && !WRAPPER_OPTIONS.includes(k)) out[k] = v;
  return out;
}

export interface StateLike {
  state?: unknown;
  last_updated?: unknown;
  last_changed?: unknown;
}
export type StatesLike = Record<string, StateLike | undefined>;

const UNREADABLE = new Set(["", "unknown", "unavailable", "none", "null", "nan"]);
const text = (e: StateLike | undefined): string | null => (e && typeof e.state === "string" && !UNREADABLE.has(e.state.trim().toLowerCase()) ? e.state.trim() : null);
const stamp = (e: StateLike | undefined): number | null => {
  const v = e ? (typeof e.last_updated === "string" ? e.last_updated : typeof e.last_changed === "string" ? e.last_changed : null) : null;
  const t = v === null ? Number.NaN : Date.parse(v);
  return Number.isFinite(t) ? t : null;
};

/** A tile entity is unreadable when it is missing, has no text state, or says empty, unknown or unavailable. "none" and "NONE" are readable: the dump-window sensor says NONE when no window is advised. */
const TILE_UNREADABLE = new Set(["", "unknown", "unavailable"]);
const tileText = (e: StateLike | undefined): string | null => (e && typeof e.state === "string" && !TILE_UNREADABLE.has(e.state.trim().toLowerCase()) ? e.state.trim() : null);

export interface Fold {
  /** True while the panel must stay open. */
  forced: boolean;
  /** The reason codes (empty when the panel may fold). */
  reasons: string[];
  /** The one-line live status: the dampening factor in force, or why the panel is held open. */
  status: string;
}

export function forecastFold(states: StatesLike, cfg: Pick<Config, "weather" | "dampening" | "staleHours"> & { tiles?: readonly string[] }, nowMs: number): Fold {
  const r: string[] = [];
  const w = states[cfg.weather];
  if (text(w) === null) r.push("weather");
  else {
    const at = stamp(w);
    if (at === null || nowMs - at > cfg.staleHours * HOUR_MS) r.push("weather-stale");
  }
  const d = text(states[cfg.dampening]);
  const n = d === null ? Number.NaN : Number(d);
  if (d === null || !Number.isFinite(n) || n < 0 || n > 1) r.push("dampening");
  if ((cfg.tiles ?? []).some((id) => tileText(states[id]) === null)) r.push("tile");
  const status = r.includes("weather") ? WORDS.weatherUnread : r.includes("weather-stale") ? WORDS.weatherStale : r.includes("dampening") ? WORDS.dampeningUnread : r.includes("tile") ? WORDS.tileUnread : `${WORDS.dampening}: ${n.toFixed(2)}`;
  return { forced: r.length > 0, reasons: r, status };
}
