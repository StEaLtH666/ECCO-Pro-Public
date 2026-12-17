// sensor.ecco_gentle_auto_inputs (pure): the Gentle package's own working figures as one positional text,
//   OK;src;tgt;soc;aim;end;left;lend;lo;hi;whneed;needw;needwe;capw;needa;capa;wpa;eff;rstep;house;done;over;dwell      (23 fields)
// or BAD;CODE;text (3 fields). The order is pinned by the package's tests, not by the contract (data map F-9), so the card accepts
// the text only with EXACTLY 23 fields and an OK first field; anything else is not read, and no figure comes from it.
// This card needs five of the fields: the target and the battery level (to say how many points are left), the battery energy still
// to add, the planner's efficiency, and the done flag.
import { readText } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";

export const AUTO_FIELDS = 23;
const DECIMAL_RE = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/;

export interface AutoInputs {
  ok: true;
  /** The target the plan carries, percent. */
  targetPct: number | null;
  /** The battery level now, percent. */
  levelPct: number | null;
  /** Battery energy still to add, kWh. */
  kwhToAdd: number | null;
  /** Grid-to-battery efficiency the planner assumes (0 to 1). */
  efficiency: number | null;
  /** True when the target is already reached. */
  done: boolean | null;
}
export type AutoInputsRead = AutoInputs | { ok: false; reason: string };

function num(s: string | undefined): number | null {
  if (s === undefined) return null;
  const t = s.trim();
  if (!DECIMAL_RE.test(t)) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

export function readAutoInputs(states: States, id: string | null | undefined): AutoInputsRead {
  if (!id) return { ok: false, reason: "The Gentle working figures are not set up on this dashboard." };
  const text = readText(states, id);
  if (text === null) return { ok: false, reason: "The Gentle working figures cannot be read." };
  const f = text.split(";");
  if (f[0] === "BAD") return { ok: false, reason: "The Gentle plan cannot work out its figures right now." };
  if (f.length !== AUTO_FIELDS || f[0] !== "OK") return { ok: false, reason: "The Gentle working figures are not in the expected form." };
  const wh = num(f[10]);
  const eff = num(f[17]);
  const done = f[20] === "1" ? true : f[20] === "0" ? false : null;
  return {
    ok: true,
    targetPct: num(f[2]),
    levelPct: num(f[3]),
    kwhToAdd: wh !== null && wh >= 0 ? wh / 1000 : null,
    efficiency: eff !== null && eff > 0 && eff <= 1 ? eff : null,
    done,
  };
}
