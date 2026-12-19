// The plate loader (private build only; with no plate configured the drawn scene is used and this controller stays "none").
// A state machine over injected effects (resolve a media id, preload an image, a clock), so every rule is testable:
//   - a new plate is preloaded OFF the page; the previous plate stays on screen until it has loaded (then a crossfade);
//   - a signed media URL lives 24 h: it is re-resolved every 12 h and on an image error;
//   - a failure keeps the previous plate; with nothing to keep, the drawn scene takes over; retries back off (1, 5, 15 minutes);
//   - a plate that arrives while the drawn scene is showing (the first one, or one that comes back after an error, or one a late
//     profile asks for) fades in OVER the drawn scene (`enteringFromVector`) instead of cutting to it; plates never carry a value
//     (decoration only, UI_SPEC R12).
// No plate, URL or media id is stored anywhere but in this object's memory.

import type { PlateRef } from "./sceneChoice.ts";

export const RESOLVE_INTERVAL_MS = 12 * 3600 * 1000;
export const RETRY_BACKOFF_MS: readonly number[] = [60_000, 300_000, 900_000];

export interface PlateEnv {
  now(): number;
  /** Resolves a media-source id to a fetchable URL (websocket media_source/resolve_media); rejects on failure. */
  resolveMedia(id: string): Promise<string>;
  /** Loads an image off the page; true when it decoded. */
  preload(url: string): Promise<boolean>;
}

export interface ShownPlate {
  ref: PlateRef;
  url: string;
  resolvedAt: number;
}

export type PlateStatus = "none" | "loading" | "ready" | "fallback";

export interface PlateView {
  url: string | null;
  previousUrl: string | null;
  /** True while the drawn scene must be shown (no plate configured, none loaded, or the shown one broke). */
  vector: boolean;
  status: PlateStatus;
  /** Present (true) only while a plate that replaced the drawn scene is fading in: the drawn scene stays underneath until the fade ends. */
  enteringFromVector?: boolean;
}

const sameRef = (a: PlateRef | null, b: PlateRef | null): boolean => !!a && !!b && a.kind === b.kind && (a.kind === "pack" ? a.url === (b as typeof a).url : a.id === (b as typeof a).id);

export class PlateController {
  private env: PlateEnv;
  shown: ShownPlate | null = null;
  previous: ShownPlate | null = null;
  status: PlateStatus = "none";
  failures = 0;
  nextTryAt = 0;
  lastError: string | null = null;
  /** The shown plate replaced the drawn scene and is still fading in. */
  private entering = false;
  /** The ref that last failed (a retry of the same ref waits for nextTryAt; a different ref is tried at once). */
  private failedRef: PlateRef | null = null;
  private token = 0;

  constructor(env: PlateEnv) {
    this.env = env;
  }

  view(): PlateView {
    return { url: this.shown?.url ?? null, previousUrl: this.previous?.url ?? null, vector: this.shown === null, status: this.status, ...(this.entering && this.shown ? { enteringFromVector: true } : {}) };
  }

  private fail(ref: PlateRef, why: string): void {
    this.failures += 1;
    this.failedRef = ref;
    this.lastError = why;
    this.nextTryAt = this.env.now() + RETRY_BACKOFF_MS[Math.min(this.failures - 1, RETRY_BACKOFF_MS.length - 1)]!;
    this.status = this.shown ? "ready" : "fallback";
  }

  private async urlFor(ref: PlateRef): Promise<string> {
    return ref.kind === "pack" ? ref.url : this.env.resolveMedia(ref.id);
  }

  /** The scene wants this plate (null: none configured). Returns true when what is shown changed. */
  async want(ref: PlateRef | null): Promise<boolean> {
    if (ref === null) {
      const changed = this.shown !== null || this.previous !== null;
      this.shown = null;
      this.previous = null;
      this.entering = false;
      this.status = "none";
      this.token += 1;
      return changed;
    }
    if (this.shown && sameRef(this.shown.ref, ref)) return false;
    if (sameRef(this.failedRef, ref) && this.env.now() < this.nextTryAt) return false;
    const my = ++this.token;
    this.status = this.shown ? "ready" : "loading";
    let url: string;
    try {
      url = await this.urlFor(ref);
    } catch (e) {
      if (my === this.token) this.fail(ref, `resolve failed: ${(e as Error)?.message ?? "error"}`);
      return false;
    }
    const ok = await this.env.preload(url).catch(() => false);
    if (my !== this.token) return false;
    if (!ok) {
      this.fail(ref, "image did not load");
      return false;
    }
    this.previous = this.shown;
    this.entering = this.previous === null;
    this.shown = { ref, url, resolvedAt: this.env.now() };
    this.failures = 0;
    this.failedRef = null;
    this.lastError = null;
    this.status = "ready";
    return true;
  }

  /** The crossfade is over: the underlay can go. */
  endCrossfade(): boolean {
    const had = this.previous !== null || this.entering;
    this.previous = null;
    this.entering = false;
    return had;
  }

  /** Re-resolves a media plate when it is 12 h old. Returns true when the shown URL changed. */
  async refreshIfDue(): Promise<boolean> {
    const s = this.shown;
    if (!s || s.ref.kind !== "media") return false;
    if (this.env.now() - s.resolvedAt < RESOLVE_INTERVAL_MS) return false;
    if (sameRef(this.failedRef, s.ref) && this.env.now() < this.nextTryAt) return false;
    return this.reresolve(s, "refresh");
  }

  private async reresolve(s: ShownPlate, _why: string): Promise<boolean> {
    const my = ++this.token;
    let url: string;
    try {
      url = await this.urlFor(s.ref);
    } catch (e) {
      if (my === this.token) this.fail(s.ref, `resolve failed: ${(e as Error)?.message ?? "error"}`);
      return false;
    }
    const ok = await this.env.preload(url).catch(() => false);
    if (my !== this.token) return false;
    if (!ok) {
      this.fail(s.ref, "image did not load");
      return false;
    }
    if (this.shown === null) this.entering = true;
    this.shown = { ref: s.ref, url, resolvedAt: this.env.now() };
    this.failures = 0;
    this.failedRef = null;
    this.lastError = null;
    this.status = "ready";
    return true;
  }

  /**
   * The browser reported an image error for `url`. The underlay is simply dropped. The shown plate: a media plate is re-resolved
   * at once (the signed URL probably expired); until it loads again the drawn scene shows. A pack plate cannot be re-resolved: the
   * drawn scene shows and the same plate is retried after the back-off.
   */
  async reportError(url: string): Promise<boolean> {
    if (this.previous && this.previous.url === url) {
      this.previous = null;
      return true;
    }
    const s = this.shown;
    if (!s || s.url !== url) return false;
    this.shown = null;
    this.previous = null;
    this.entering = false;
    this.status = "fallback";
    if (s.ref.kind === "media" && !(sameRef(this.failedRef, s.ref) && this.env.now() < this.nextTryAt)) {
      const ok = await this.reresolve(s, "error");
      return ok || true;
    }
    this.fail(s.ref, "image error");
    this.status = "fallback";
    return true;
  }
}
