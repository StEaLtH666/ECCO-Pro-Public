import { test } from "node:test";
import assert from "node:assert/strict";
import { PlateController, RESOLVE_INTERVAL_MS, RETRY_BACKOFF_MS, type PlateEnv } from "../src/model/plate.ts";
import type { PlateRef } from "../src/model/sceneChoice.ts";

function fake() {
  const st = { now: 1_000_000, resolves: [] as string[], preloads: [] as string[], failPreload: new Set<string>(), failResolve: false, n: 0 };
  const env: PlateEnv = {
    now: () => st.now,
    resolveMedia: async (id) => {
      st.resolves.push(id);
      if (st.failResolve) throw new Error("boom");
      st.n += 1;
      return `/signed/${id.split("example-").pop()}?sig=${st.n}`;
    },
    preload: async (url) => {
      st.preloads.push(url);
      return !st.failPreload.has(url);
    },
  };
  return { st, env };
}
const media = (n: string): PlateRef => ({ kind: "media", id: `media-source://media_source/local/example-${n}`, key: "clear_night" });
const pack = (n: string): PlateRef => ({ kind: "pack", url: `/local/example-scenes/${n}.png`, key: "clear_night" });

test("no plate configured: nothing is loaded and the drawn scene shows", async () => {
  const { env } = fake();
  const c = new PlateController(env);
  assert.equal(await c.want(null), false);
  assert.deepEqual(c.view(), { url: null, previousUrl: null, vector: true, status: "none" });
});

test("a pack plate is preloaded, then shown; the first plate has no crossfade underlay", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  assert.equal(await c.want(pack("a")), true);
  assert.equal(c.view().url, "/local/example-scenes/a.png");
  assert.equal(c.view().previousUrl, null);
  assert.equal(c.view().vector, false);
  assert.deepEqual(st.resolves, []);
  assert.equal(await c.want(pack("a")), false, "the same plate is not loaded again");
});

test("a media plate is resolved first; the previous plate stays on screen until the new one has loaded, then it is the underlay", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  await c.want(media("a"));
  const first = c.view().url!;
  // the next plate will fail to preload: the previous one stays
  st.failPreload.add("/signed/b?sig=2");
  assert.equal(await c.want(media("b")), false);
  assert.equal(c.view().url, first);
  assert.equal(c.view().vector, false);
  assert.equal(c.status, "ready");
  // later (after the back-off) it loads: a crossfade
  st.now += RETRY_BACKOFF_MS[0]! + 1;
  st.failPreload.clear();
  assert.equal(await c.want(media("b")), true);
  assert.equal(c.view().previousUrl, first);
  assert.ok(c.view().url!.includes("/signed/b"));
  assert.equal(c.endCrossfade(), true);
  assert.equal(c.view().previousUrl, null);
});

test("a failure with no previous plate falls back to the drawn scene; the retry waits for the back-off (1, 5, 15 minutes, then 15)", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  st.failPreload.add("/local/example-scenes/a.png");
  assert.equal(await c.want(pack("a")), false);
  assert.equal(c.view().vector, true);
  assert.equal(c.status, "fallback");
  const preloads = st.preloads.length;
  assert.equal(await c.want(pack("a")), false, "inside the back-off");
  assert.equal(st.preloads.length, preloads, "no retry yet");
  for (const wait of [RETRY_BACKOFF_MS[0]!, RETRY_BACKOFF_MS[1]!, RETRY_BACKOFF_MS[2]!, RETRY_BACKOFF_MS[2]!]) {
    st.now = c.nextTryAt + 1;
    const before = st.preloads.length;
    await c.want(pack("a"));
    assert.equal(st.preloads.length, before + 1, "retried once the back-off is over");
    assert.ok(c.nextTryAt - st.now <= RETRY_BACKOFF_MS[2]! + 1);
    void wait;
  }
  st.failPreload.clear();
  st.now = c.nextTryAt + 1;
  assert.equal(await c.want(pack("a")), true);
  assert.equal(c.view().vector, false);
  assert.equal(c.failures, 0);
});

test("a different plate is tried at once even inside another plate's back-off", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  st.failPreload.add("/local/example-scenes/a.png");
  await c.want(pack("a"));
  assert.equal(await c.want(pack("b")), true);
});

test("a media plate is re-resolved after 12 h (the signed URL lives 24 h), keeping the picture until the new URL loads", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  await c.want(media("a"));
  const url1 = c.view().url!;
  assert.equal(RESOLVE_INTERVAL_MS, 12 * 3600 * 1000);
  st.now += RESOLVE_INTERVAL_MS - 1;
  assert.equal(await c.refreshIfDue(), false);
  st.now += 2;
  st.failPreload.add("/signed/a?sig=2");
  assert.equal(await c.refreshIfDue(), false, "the new URL did not load: the old one stays");
  assert.equal(c.view().url, url1);
  st.now = c.nextTryAt + 1;
  st.failPreload.clear();
  assert.equal(await c.refreshIfDue(), true);
  assert.notEqual(c.view().url, url1);
  assert.equal(c.view().previousUrl, null, "a silent swap: same picture, new URL");
});

test("a pack plate never expires (nothing to re-resolve)", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  await c.want(pack("a"));
  st.now += 30 * RESOLVE_INTERVAL_MS;
  assert.equal(await c.refreshIfDue(), false);
});

test("an image error on the shown media plate: the drawn scene at once, a re-resolve, then the plate returns", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  await c.want(media("a"));
  const url1 = c.view().url!;
  assert.equal(await c.reportError(url1), true);
  assert.equal(c.view().url !== url1, true);
  assert.equal(c.view().vector, false, "re-resolved and loaded again");
  assert.equal(st.resolves.length, 2);
});

test("an image error and a failing re-resolve: the drawn scene stays, the retry backs off", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  await c.want(media("a"));
  const url1 = c.view().url!;
  st.failResolve = true;
  await c.reportError(url1);
  assert.equal(c.view().vector, true);
  assert.equal(c.status, "fallback");
  const resolves = st.resolves.length;
  await c.want(media("a"));
  assert.equal(st.resolves.length, resolves, "inside the back-off");
  st.failResolve = false;
  st.now = c.nextTryAt + 1;
  assert.equal(await c.want(media("a")), true);
  assert.equal(c.view().vector, false);
});

test("an image error on a pack plate cannot be re-resolved: drawn scene, retried after the back-off", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  await c.want(pack("a"));
  await c.reportError("/local/example-scenes/a.png");
  assert.equal(c.view().vector, true);
  st.now = c.nextTryAt + 1;
  assert.equal(await c.want(pack("a")), true);
  assert.equal(c.view().vector, false);
});

test("an error on the crossfade underlay just drops it; an error for an unknown URL is ignored", async () => {
  const { env } = fake();
  const c = new PlateController(env);
  await c.want(pack("a"));
  await c.want(pack("b"));
  assert.equal(c.view().previousUrl, "/local/example-scenes/a.png");
  assert.equal(await c.reportError("/local/example-scenes/a.png"), true);
  assert.equal(c.view().previousUrl, null);
  assert.equal(await c.reportError("/nope.png"), false);
});

test("a newer request wins over a slow older one (no stale plate is shown)", async () => {
  const { st } = fake();
  let release: (() => void) | null = null;
  const env: PlateEnv = {
    now: () => st.now,
    resolveMedia: async (id) => id,
    preload: (url) => (url.endsWith("slow") ? new Promise<boolean>((r) => { release = () => r(true); }) : Promise.resolve(true)),
  };
  const c = new PlateController(env);
  const slow = c.want({ kind: "pack", url: "/local/example-scenes/slow", key: "clear_night" });
  await new Promise((r) => setTimeout(r, 5));
  await c.want(pack("fast"));
  release!();
  assert.equal(await slow, false);
  assert.equal(c.view().url, "/local/example-scenes/fast.png");
});

test("want(null) after a plate was shown clears it (the plate setting was removed)", async () => {
  const { env } = fake();
  const c = new PlateController(env);
  await c.want(pack("a"));
  assert.equal(await c.want(null), true);
  assert.equal(c.view().vector, true);
});

test("a plate that arrives while the drawn scene shows fades in OVER the drawn scene (no hard cut), and the drawn scene goes when the fade ends", async () => {
  const { env } = fake();
  const c = new PlateController(env);
  assert.equal("enteringFromVector" in c.view(), false, "nothing yet");
  await c.want(pack("a"));
  assert.equal(c.view().url, "/local/example-scenes/a.png");
  assert.equal(c.view().previousUrl, null);
  assert.equal(c.view().enteringFromVector, true);
  assert.equal(c.endCrossfade(), true);
  assert.equal("enteringFromVector" in c.view(), false, "after the fade the plate stands alone");
  assert.equal(c.endCrossfade(), false);
});

test("a second plate crossfades from the first plate, not from the drawn scene", async () => {
  const { env } = fake();
  const c = new PlateController(env);
  await c.want(pack("a"));
  c.endCrossfade();
  await c.want(pack("b"));
  assert.equal(c.view().previousUrl, "/local/example-scenes/a.png");
  assert.equal("enteringFromVector" in c.view(), false);
});

test("a media plate that comes back after an error fades in over the drawn scene again", async () => {
  const { env, st } = fake();
  const c = new PlateController(env);
  await c.want(media("a"));
  c.endCrossfade();
  const url = c.view().url!;
  const back = c.reportError(url);
  await back;
  assert.equal(c.view().vector, false, "re-resolved at once");
  assert.equal(c.view().enteringFromVector, true);
  void st;
});

test("with nothing wanted the flag is gone", async () => {
  const { env } = fake();
  const c = new PlateController(env);
  await c.want(pack("a"));
  await c.want(null);
  assert.deepEqual(c.view(), { url: null, previousUrl: null, vector: true, status: "none" });
});
