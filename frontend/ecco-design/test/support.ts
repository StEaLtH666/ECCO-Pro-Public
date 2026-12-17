// Test helpers: build a states map from plain strings, with optional attributes. Nothing here touches the clock, the disk or the network.
import type { States } from "../src/types.ts";

export type Spec = string | { state: string; attributes?: Record<string, unknown> };

/** states({ "sensor.x": "on", "sensor.y": { state: "held", attributes: { held_by: "hold_battery" } } }) */
export function states(spec: Record<string, Spec>): States {
  const out: States = {};
  for (const [id, v] of Object.entries(spec)) out[id] = typeof v === "string" ? { state: v } : { state: v.state, attributes: v.attributes ?? {} };
  return out;
}

/** A copy of `base` with some ids replaced (a string or spec) or removed (null). */
export function patch(base: States, change: Record<string, Spec | null>): States {
  const out: States = { ...base };
  for (const [id, v] of Object.entries(change)) {
    if (v === null) delete out[id];
    else out[id] = typeof v === "string" ? { state: v } : { state: v.state, attributes: v.attributes ?? {} };
  }
  return out;
}
