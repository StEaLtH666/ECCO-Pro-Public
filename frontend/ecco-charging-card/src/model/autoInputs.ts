// sensor.ecco_gentle_auto_inputs: the 23 positional fields of the automatic law (data map 3.5; home-assistant/packages/ecco_gentle_charge.yaml).
//
//   OK;src;tgt;soc;aim;end;left;lend;lo;hi;whneed;needw;needwe;capw;needa;capa;wpa;eff;rstep;house;done;over;dwell      or      BAD;CODE;text
//
// The order is pinned by the package's tests, not by the contract (data map F-9): a change of the order would silently shift every figure. So
// the card accepts the text ONLY when it has exactly 23 fields and field 0 is OK, and every number inside is a strict plain decimal in a
// plausible range. Anything else is BAD, and a BAD text never produces a number (the card falls back to the package sentence).
//
// Pure: no DOM, no clock.

export interface AutoInputsOk {
  ok: true;
  /** Where the window and the target came from: the inverter table, or the manual pair. */
  src: "tou" | "manual";
  /** Target battery level sent in the plan, percent (the effective target). */
  tgt: number;
  /** Battery level now, percent (raw dongle reading). */
  soc: number;
  /** Epoch seconds: the window end minus the aim buffer. */
  aimS: number;
  /** Epoch seconds: the window end (while a lease is open: the dongle's latched end). */
  endS: number;
  /** Seconds to the aim (inside the last minute: seconds to the window end). */
  leftS: number;
  /** Seconds to the window end. */
  lendS: number;
  /** Lowest and highest allowed request current, A. */
  lo: number;
  hi: number;
  /** Battery Wh still to add. */
  whneed: number;
  needw: number;
  needwe: number;
  capw: number;
  /** Needed register amps (rounded up to 5 A) and the cap in amps (rounded down to 5 A). */
  needa: number;
  capa: number;
  /** Watts per amp (53.5, an assumed constant below 120 A) and the grid-to-battery efficiency (0.90, assumed). */
  wpa: number;
  eff: number;
  rstep: number;
  /** The household watts used (the larger of now and the 15-minute peak). */
  house: number;
  done: boolean;
  over: boolean;
  dwell: number;
}

export interface AutoInputsBad {
  ok: false;
  /** The package's code (WINDOW_UNDERIVABLE, TARGET_INVALID, ...), or UNREADABLE (no text) or FORMAT (not 23 fields, a bad number). */
  code: string;
  text: string;
}

export type AutoInputs = AutoInputsOk | AutoInputsBad;

export const AUTO_INPUT_FIELDS = 23;

const DECIMAL_RE = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/;

const num = (s: string | undefined): number | null => {
  if (s === undefined) return null;
  const t = s.trim();
  if (!DECIMAL_RE.test(t)) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
};

const bad = (code: string, text: string): AutoInputsBad => ({ ok: false, code, text });

/** The codes of BAD that mean "no window or no target": the card then uses the six inverter slots to show tonight (data map 4.1 row 17). */
export const NO_PLAN_CODES: readonly string[] = ["WINDOW_UNDERIVABLE", "TARGET_INVALID"];

/** Parse the state text. `raw` is the state, or null when the entity cannot be read. */
export function parseAutoInputs(raw: string | null | undefined): AutoInputs {
  if (typeof raw !== "string" || raw.trim() === "") return bad("UNREADABLE", "the automatic-law inputs cannot be read");
  const f = raw.split(";");
  if (f[0] === "BAD") return bad((f[1] ?? "").trim() || "BAD", f.slice(2).join(";").trim());
  if (f[0] !== "OK") return bad("FORMAT", "the automatic-law inputs are not in the expected form");
  if (f.length !== AUTO_INPUT_FIELDS) return bad("FORMAT", `the automatic-law inputs have ${f.length} fields, not ${AUTO_INPUT_FIELDS}`);
  const src = f[1];
  if (src !== "tou" && src !== "manual") return bad("FORMAT", "the source of the window is not known");
  const n: number[] = [];
  for (let i = 2; i < AUTO_INPUT_FIELDS; i += 1) {
    const v = num(f[i]);
    if (v === null) return bad("FORMAT", `field ${i} of the automatic-law inputs is not a number`);
    n[i] = v;
  }
  const g = (i: number): number => n[i] as number;
  const done = g(20);
  const over = g(21);
  const sane =
    g(2) >= 0 && g(2) <= 100 &&
    g(3) >= 0 && g(3) <= 100 &&
    g(4) > 0 && g(5) > 0 &&
    g(7) >= 0 &&
    g(8) >= 0 && g(9) >= g(8) &&
    g(10) >= 0 &&
    g(16) > 0 && g(16) < 1000 &&
    g(17) > 0 && g(17) <= 1 &&
    (done === 0 || done === 1) && (over === 0 || over === 1);
  if (!sane) return bad("FORMAT", "a number in the automatic-law inputs is outside its range");
  return {
    ok: true,
    src,
    tgt: g(2),
    soc: g(3),
    aimS: g(4),
    endS: g(5),
    leftS: g(6),
    lendS: g(7),
    lo: g(8),
    hi: g(9),
    whneed: g(10),
    needw: g(11),
    needwe: g(12),
    capw: g(13),
    needa: g(14),
    capa: g(15),
    wpa: g(16),
    eff: g(17),
    rstep: g(18),
    house: g(19),
    done: done === 1,
    over: over === 1,
    dwell: g(22),
  };
}
