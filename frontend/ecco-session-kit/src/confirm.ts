// The two-tap End and restore (the legacy card's `_handleEndRestoreClick`, `_confirmEndRestore`, `_confirmTimer` and the reset in its
// willUpdate), as a small object a card owns. The first tap arms a window of `timeoutMs` (4 s); a second tap inside it confirms; the window
// is dropped when it times out, when the session's visual state changes (a confirmation that carried over to a different state would apply
// to a different action than the one the owner saw, review P2.10) and when the card says so (a tab change).
//
// Two things the legacy card did not do: the second tap also checks the CLOCK, so a timer that a background tab delayed can never turn a
// stale first tap into a confirmed one; and the clock and the timer are injected, so the window is tested without waiting.

export interface Scheduler {
  now(): number;
  setTimeout(fn: () => void, ms: number): unknown;
  clearTimeout(id: unknown): void;
}

export const realScheduler: Scheduler = {
  now: () => Date.now(),
  setTimeout: (fn, ms) => globalThis.setTimeout(fn, ms),
  clearTimeout: (id) => globalThis.clearTimeout(id as ReturnType<typeof setTimeout>),
};

/** The window the legacy card used (CONFIRM_WINDOW_MS). */
export const CONFIRM_WINDOW_MS = 4000;

export type PressResult = "armed" | "confirmed";

export class ConfirmWindow {
  readonly timeoutMs: number;
  private readonly sched: Scheduler;
  private armedAt: number | null = null;
  private timer: unknown = undefined;
  private lastState: string | undefined = undefined;
  /** Called whenever `confirming` changes by itself (the window timed out, or a state change dropped it): the card redraws. */
  onChange: (() => void) | undefined = undefined;

  constructor(timeoutMs: number = CONFIRM_WINDOW_MS, scheduler: Scheduler = realScheduler) {
    this.timeoutMs = timeoutMs;
    this.sched = scheduler;
  }

  /** True while a first tap is waiting for its second, inside the window. */
  get confirming(): boolean {
    return this.armedAt !== null && this.sched.now() - this.armedAt <= this.timeoutMs;
  }

  /** A tap. The first arms the window and returns "armed"; a second tap inside the window returns "confirmed" and closes it. */
  press(): PressResult {
    if (this.confirming) {
      this.reset(false);
      return "confirmed";
    }
    this.clearTimer();
    this.armedAt = this.sched.now();
    this.timer = this.sched.setTimeout(() => {
      this.timer = undefined;
      this.armedAt = null;
      this.onChange?.();
    }, this.timeoutMs);
    return "armed";
  }

  /** Drop the window (a tab change, a disconnect). `notify` tells the card to redraw when something was showing. */
  reset(notify = true): void {
    const was = this.armedAt !== null;
    this.clearTimer();
    this.armedAt = null;
    if (was && notify) this.onChange?.();
  }

  /** Tell the window which visual state the session is in now. A change since the last call drops a pending confirmation. */
  observe(state: string): void {
    if (this.lastState !== undefined && this.lastState !== state && this.armedAt !== null) this.reset(true);
    this.lastState = state;
  }

  dispose(): void {
    this.clearTimer();
    this.armedAt = null;
    this.onChange = undefined;
  }

  private clearTimer(): void {
    if (this.timer !== undefined) this.sched.clearTimeout(this.timer);
    this.timer = undefined;
  }
}

/** `createConfirm(timeoutMs = 4000)`: the two-tap End and restore. */
export function createConfirm(timeoutMs: number = CONFIRM_WINDOW_MS, scheduler: Scheduler = realScheduler): ConfirmWindow {
  return new ConfirmWindow(timeoutMs, scheduler);
}
