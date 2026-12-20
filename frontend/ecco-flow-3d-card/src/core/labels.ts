// L1 (19 Dec 2026): readable row names for the health and attention entities of the System section. The rows used to be built from the entity id,
// which read "Rtc" and "Ecco Dump Limits Attention". Known ids come from a small table; any other id gets a clean fallback (domain and ecco_ /
// ecco_health_ prefix dropped, a trailing "attention" word dropped, sentence case). The VALUE words (Degraded, Needs attention, ...) are not touched here.

/** The names of the health sensors and attention flags the product dashboard configures, keyed by the object id (the part after the domain). */
export const HEALTH_LABELS: Readonly<Record<string, string>> = {
  ecco_health_communications: "Communications",
  ecco_health_inverter_telemetry: "Inverter readings",
  ecco_health_runtime_configuration: "Running settings",
  ecco_health_configuration: "Settings",
  ecco_health_manual_write_system: "Manual controls",
  ecco_health_rtc: "Inverter clock",
  ecco_health_free_power: "Free Power",
  ecco_health_start_failures: "Start failures",
  ecco_health_supervision: "Supervision",
  ecco_health_fallback: "Saved profile",
  ecco_dump_limits_attention: "Dump to Grid limits",
};

/** Whole words of a derived name that production copy never shows, with the plain words used instead. */
const PLAIN_WORDS: Readonly<Record<string, string>> = {
  fallback: "saved profile",
  soc: "battery level",
  tou: "schedule",
};

function sentenceCase(text: string): string {
  const t = text.trim();
  return t === "" ? t : t.charAt(0).toUpperCase() + t.slice(1);
}

/** The row name of a health sensor or attention flag entity id. Never empty: an id that reduces to nothing is shown as its own object id. */
export function healthRowLabel(entityId: string): string {
  const objectId = entityId.replace(/^.*?\./, "");
  const known = HEALTH_LABELS[objectId];
  if (known) return known;
  const words = objectId
    .replace(/^ecco_health_/, "")
    .replace(/^ecco_/, "")
    .replace(/_attention$/, "")
    .split("_")
    .filter((w) => w !== "")
    .map((w) => PLAIN_WORDS[w] ?? w);
  const text = sentenceCase(words.join(" "));
  return text === "" ? sentenceCase(objectId.replace(/_/g, " ")) : text;
}
