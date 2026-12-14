import { test } from "node:test";
import assert from "node:assert/strict";
import { CONFIRM_WINDOW_MS, createConfirm } from "../src/confirm.ts";
import type { Scheduler } from "../src/confirm.ts";

function fakeScheduler() {
  let t = 1_000;
  let nextId = 1;
  const timers = new Map<number, { at: number; fn: () => void }>();
  const s: Scheduler & { advance(ms: number, fireTimers?: boolean): void; pending(): number } = {
    now: () => t,
    setTimeout(fn, ms) {
      const id = nextId++;
      timers.set(id, { at: t + ms, fn });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id as number);
    },
    advance(ms, fireTimers = true) {
      t += ms;
      if (!fireTimers) return;
      for (const [id, x] of [...timers]) {
        if (x.at <= t) {
          timers.delete(id);
          x.fn();
        }
      }
    },
    pending: () => timers.size,
  };
  return s;
}

test("the window is the legacy 4 seconds", () => {
  assert.equal(CONFIRM_WINDOW_MS, 4000);
  assert.equal(createConfirm().timeoutMs, 4000);
});

test("the first tap arms, a second tap inside the window confirms and closes it", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  assert.equal(c.confirming, false);
  assert.equal(c.press(), "armed");
  assert.equal(c.confirming, true);
  s.advance(3999);
  assert.equal(c.confirming, true);
  assert.equal(c.press(), "confirmed");
  assert.equal(c.confirming, false);
  assert.equal(s.pending(), 0, "the timer is cleared");
});

test("the window times out by itself and tells the card to redraw", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  let redraws = 0;
  c.onChange = () => void (redraws += 1);
  c.press();
  s.advance(4001);
  assert.equal(c.confirming, false);
  assert.equal(redraws, 1);
  assert.equal(c.press(), "armed", "a tap after the window starts a new one, it never confirms the old one");
});

test("a delayed timer (a background tab) cannot turn a stale first tap into a confirmed one: the clock is checked too", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  c.press();
  s.advance(60_000, false); // the timer never fired
  assert.equal(c.confirming, false);
  assert.equal(c.press(), "armed");
});

test("a change of the visual state drops a pending confirmation, the same state does not", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  let redraws = 0;
  c.onChange = () => void (redraws += 1);
  c.observe("active");
  c.press();
  c.observe("active");
  assert.equal(c.confirming, true);
  c.observe("busy");
  assert.equal(c.confirming, false);
  assert.equal(redraws, 1);
  assert.equal(c.press(), "armed");
});

test("the first observation never drops anything, and reset and dispose clear the timer", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  c.press();
  c.observe("active");
  assert.equal(c.confirming, true);
  c.reset();
  assert.equal(c.confirming, false);
  assert.equal(s.pending(), 0);
  c.press();
  c.dispose();
  assert.equal(c.confirming, false);
  assert.equal(s.pending(), 0);
});
