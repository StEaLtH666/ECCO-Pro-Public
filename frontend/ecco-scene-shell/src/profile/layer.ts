// Layering of routing overrides: the profile's numbers first, the YAML `scene.routing` on top (the page's own configuration wins).
// The result is one RoutingOverride that goes through the Real House card's own mergeRouting (via v4Layout), so every range rule
// and every malformed-entry rule of that function applies to both layers.

import type { RoutingOverride } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";

const isObject = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);

/** Sections keyed by name whose entries are partial objects: merged key by key, then field by field. */
const NESTED = ["anchors", "cards", "cardsCompact", "info"] as const;
/** Sections keyed by name whose entries are replaced whole. */
const FLAT = ["perspective", "power", "buried", "bend", "nodes", "underside"] as const;
/** Sections replaced as a whole when the top layer names them. */
const WHOLE = ["compactFrom", "traces", "obstacles", "equipment"] as const;

export function layerRouting(base: RoutingOverride | undefined, top: RoutingOverride | undefined): RoutingOverride | undefined {
  if (!isObject(base)) return isObject(top) ? top : undefined;
  if (!isObject(top)) return base;
  const out: Record<string, unknown> = { ...base };
  const b = base as Record<string, unknown>;
  const t = top as Record<string, unknown>;
  for (const k of NESTED) {
    if (t[k] === undefined) continue;
    if (!isObject(t[k]) || !isObject(b[k])) {
      out[k] = t[k];
      continue;
    }
    const merged: Record<string, unknown> = { ...(b[k] as Record<string, unknown>) };
    for (const [name, v] of Object.entries(t[k] as Record<string, unknown>)) if (name !== "__proto__") merged[name] =isObject(v) && isObject(merged[name]) ? { ...(merged[name] as Record<string, unknown>), ...v } : v;
    out[k] = merged;
  }
  for (const k of FLAT) {
    if (t[k] === undefined) continue;
    out[k] = isObject(t[k]) && isObject(b[k]) ? { ...(b[k] as Record<string, unknown>), ...(t[k] as Record<string, unknown>) } : t[k];
  }
  for (const k of WHOLE) if (t[k] !== undefined) out[k] = t[k];
  for (const k of Object.keys(t)) if (!(NESTED as readonly string[]).includes(k) && !(FLAT as readonly string[]).includes(k) && !(WHOLE as readonly string[]).includes(k)) out[k] = t[k];
  return out as RoutingOverride;
}
