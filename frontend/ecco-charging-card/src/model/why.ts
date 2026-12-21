// The "Why" box: the plain-language explanation (UI_SPEC 3.3.4 "Why box", data map A11). Three layers; layer 1 is always present and layers
// 2 and 3 are OMITTED when their source is unreadable, never filled with a guess.
//
//   1  the Gentle package's own sentence, verbatim, after the wording swaps (or a fixed line when it cannot be read)
//   2  reasons built from the automatic-law inputs: why this current, the window and the aim time, the house figure used
//   3  while the target follows Intelligence: the binding constraint and the reason codes, each as one short clause (codes are never printed)
// Plus the assumptions line (the constants are assumed, not measured at every current) and, for a 100 % target, the taper note.
//
// Pure. The explanation may fold; safety state may not (UI_SPEC 5.4): `open` is the attention rule (the box opens by itself when the state
// needs a look), and layer 1 stays visible even when the rest is folded.
import { fmtKw } from "../../../ecco-design/src/honest.ts";
import { BINDING_WORDS, COPY, F, REASON_CLAUSES } from "../copy.ts";
import type { AutoInputs, AutoInputsOk } from "./autoInputs.ts";
import { etaCurrent } from "./gentleEta.ts";
import type { EtaResult } from "./gentleEta.ts";
import type { GentleInputs } from "./inputs.ts";
import { hm } from "./time.ts";
import type { WindowInfo } from "./window.ts";

export interface WhyModel {
  /** Layer 1: always present. */
  layer1: string;
  layer2: string[];
  layer3: string[];
  /** The assumptions line (and the taper note), or null. Lives in the drill-down. */
  assumptions: string | null;
  /** The drill-down opens by itself (the attention rule). */
  open: boolean;
  /** There is something to put in the drill-down. */
  hasMore: boolean;
  /** The box is drawn. False where the package's sentence ("Ready: will charge ...") would contradict the state: stopped, fault, stopping, not ready, skipped, off. */
  visible: boolean;
  /** UI5: the one sentence of why this current (ECCO's reason in Auto, "You set 185 A" in Manual, "ECCO is not choosing a rate" while Gentle Charging is off), or null. It is shown in "In use now" in every state. */
  rate: string | null;
}

export interface WhyInput {
  inp: GentleInputs;
  /** The automatic-law inputs when OK and the telemetry is fresh, else null. */
  ai: AutoInputsOk | null;
  aiRaw: AutoInputs;
  state: string;
  sentence: string | null;
  target: number | null;
  win: WindowInfo;
  openByAttention: boolean;
  eta: EtaResult | null;
}

const EXPLAINED = ["planned", "charging", "reduced", "held", "charging_no_charge"];

export function buildWhy(w: WhyInput): WhyModel {
  const { inp, ai } = w;
  const layer1 = w.sentence ?? (inp.autoStatus === null ? COPY.why.unavailable : COPY.why.onGeek);
  const layer2: string[] = [];
  const layer3: string[] = [];
  const explain = EXPLAINED.includes(w.state);

  // UI5 (owner item 5): why THIS current, by who chose it. In Manual the owner chose it ("You set 185 A. ECCO does not change it."), never ECCO; with Gentle Charging off ECCO chooses nothing.
  const current = etaCurrent(inp.leaseActive, inp.commandedA, inp.requestA);
  let rate: string | null = null;
  if (inp.automation === false) rate = F.rateOff(inp.gridChargeA);
  else if (inp.mode === "Manual" && current !== null) rate = F.askingManual(current);

  if (explain && ai) {
    const aim = hm(ai.aimS * 1000, inp.tz);
    const i = current;
    if (i !== null) {
      // the three reasons are ECCO's own and are said only in Auto; the mode word of the package is never guessed (an unreadable mode is not Auto)
      if (inp.mode === "Auto") layer2.push(ai.needa > ai.capa ? F.askingLimited(i) : ai.needa <= ai.lo ? F.askingGentlest(i) : F.askingLowest(i, aim));
      else if (inp.mode === "Manual") layer2.push(F.askingManual(i));
    }
    if (rate === null && layer2.length > 0 && inp.mode === "Auto") rate = layer2[0] as string;
    if (w.win.known && w.win.startMs !== null && w.win.endMs !== null) {
      layer2.push(F.windowAim(`${hm(w.win.startMs, inp.tz)} to ${hm(w.win.endMs, inp.tz)}`, aim));
    }
    const house = fmtKw(ai.house);
    if (house.hasValue) layer2.push(F.houseAllowance(house.unit === "kW" ? house.n : (ai.house / 1000).toFixed(1)));
  }

  if (explain && (inp.targetBasis === "INTENT_ACCEPTED" || inp.targetBasis === "INTENT_CLAMPED") && inp.intel.usable) {
    const binding = inp.intel.binding ? BINDING_WORDS[inp.intel.binding] : undefined;
    if (binding) layer3.push(F.intelLimited(binding));
    let unknown = false;
    for (const code of inp.intel.reasonCodes.slice(0, 3)) {
      const clause = REASON_CLAUSES[code];
      if (clause) layer3.push(F.intelClause(clause));
      else unknown = true;
    }
    if (unknown) layer3.push(COPY.why.unknownReason);
  }

  const parts: string[] = [];
  if (explain && ai) parts.push(F.assumptions(ai.wpa, ai.eff));
  if (explain && w.target === 100) parts.push(COPY.why.fullNote);
  const assumptions = parts.length ? parts.join(" ") : null;
  const hasMore = layer2.length > 0 || layer3.length > 0 || assumptions !== null;
  return { layer1, layer2, layer3, assumptions, open: w.openByAttention && hasMore, hasMore, visible: true, rate };
}
