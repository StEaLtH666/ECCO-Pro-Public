// Perf level (UI_SPEC 2.5). `data-ecco-perf` is auto (default), low or full from the card config `perf:`.
//   auto resolves to LOW when any of these holds: matchMedia("(prefers-reduced-transparency: reduce)") matches,
//   navigator.deviceMemory <= 2, navigator.hardwareConcurrency <= 4, or the first two frames after load each took longer than 50 ms.
//   Once low, it stays low for the session (PerfSession).
// Low means (in the stylesheets, not here): no backdrop-filter, docks and pins on the opaque --ecco-dock-solid, the 46 px blur layer
// replaced by a pre-blurred copy, route packets static, breathing borders still. Nothing safety-relevant changes.
//
// Everything here is pure or takes its environment as an argument, so it is tested without a browser; the shell supplies the real
// window and requestAnimationFrame. The wall tablet and the Pixel WebView are unmeasured: owner-device acceptance (8.7).

export type PerfSetting = "auto" | "low" | "full";
export type PerfLevel = "low" | "full";

export const PERF_SETTINGS: readonly PerfSetting[] = ["auto", "low", "full"];
export const SLOW_FRAME_MS = 50;
export const LOW_DEVICE_MEMORY_GB = 2;
export const LOW_HARDWARE_THREADS = 4;

export interface PerfEnv {
  /** matchMedia("(prefers-reduced-transparency: reduce)").matches */
  reducedTransparency?: boolean | null;
  /** navigator.deviceMemory (gigabytes, absent in some browsers) */
  deviceMemory?: number | null;
  /** navigator.hardwareConcurrency */
  hardwareConcurrency?: number | null;
  /** Durations in ms of the first frames after load (the shell measures two). */
  frameMs?: readonly number[] | null;
}

/** An unknown or misspelt setting is "auto", never an error and never "full" by accident. */
export function normalisePerf(v: unknown): PerfSetting {
  return v === "low" || v === "full" ? v : "auto";
}

/** The reasons `auto` resolves to low, in a fixed order (empty when none). Used by resolvePerf and shown in Geek diagnostics. */
export function lowReasons(env: PerfEnv): string[] {
  const out: string[] = [];
  if (env.reducedTransparency === true) out.push("reduced-transparency");
  if (typeof env.deviceMemory === "number" && Number.isFinite(env.deviceMemory) && env.deviceMemory <= LOW_DEVICE_MEMORY_GB) out.push("device-memory");
  if (typeof env.hardwareConcurrency === "number" && Number.isFinite(env.hardwareConcurrency) && env.hardwareConcurrency <= LOW_HARDWARE_THREADS) {
    out.push("hardware-threads");
  }
  const f = env.frameMs;
  if (f && f.length >= 2 && f.slice(0, 2).every((ms) => typeof ms === "number" && Number.isFinite(ms) && ms > SLOW_FRAME_MS)) out.push("slow-frames");
  return out;
}

/** low or full. `low` and `full` are the owner's explicit choice and win; `auto` is low when any lowReasons() applies. */
export function resolvePerf(setting: unknown, env: PerfEnv = {}): PerfLevel {
  const s = normalisePerf(setting);
  if (s === "low" || s === "full") return s;
  return lowReasons(env).length ? "low" : "full";
}

/** Once an auto session has gone low it stays low (a device that struggled once is not asked to try again until reload). */
export class PerfSession {
  #latchedLow = false;

  resolve(setting: unknown, env: PerfEnv = {}): PerfLevel {
    const s = normalisePerf(setting);
    if (s !== "auto") {
      this.#latchedLow = false;
      return s;
    }
    const level = resolvePerf("auto", env);
    if (level === "low") this.#latchedLow = true;
    return this.#latchedLow ? "low" : "full";
  }

  get isLow(): boolean {
    return this.#latchedLow;
  }
}

/** The window-like object the environment reader needs (a structural subset, so a test passes a plain object). */
export interface PerfWindowLike {
  matchMedia?: (q: string) => { matches: boolean };
  navigator?: { deviceMemory?: number; hardwareConcurrency?: number };
}

/** Read the three static signals from a window. A missing API reads as "no signal", never as low. */
export function readPerfEnv(win: PerfWindowLike | null | undefined): PerfEnv {
  const env: PerfEnv = {};
  if (!win) return env;
  try {
    if (typeof win.matchMedia === "function") env.reducedTransparency = !!win.matchMedia("(prefers-reduced-transparency: reduce)").matches;
  } catch {
    // an unsupported media feature throws in some engines: no signal
  }
  const nav = win.navigator;
  if (nav) {
    if (typeof nav.deviceMemory === "number") env.deviceMemory = nav.deviceMemory;
    if (typeof nav.hardwareConcurrency === "number") env.hardwareConcurrency = nav.hardwareConcurrency;
  }
  return env;
}

/**
 * Measure the first `count` frame durations with an injected requestAnimationFrame (the shell passes the real one) and report them
 * once. The first duration runs from the call to the first frame, the next from frame to frame. A page in a background tab may get
 * no frames: the caller keeps its resolved level until the callback fires and never treats silence as slow.
 */
export function measureFrames(
  raf: (cb: (t: number) => void) => unknown,
  now: () => number,
  done: (frameMs: number[]) => void,
  count = 2,
): void {
  const out: number[] = [];
  let last = now();
  const step = (t: number): void => {
    const at = typeof t === "number" && Number.isFinite(t) ? t : now();
    out.push(Math.max(0, at - last));
    last = at;
    if (out.length >= count) done(out);
    else raf(step);
  };
  raf(step);
}
