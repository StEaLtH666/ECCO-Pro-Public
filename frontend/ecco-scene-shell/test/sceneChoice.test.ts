import { test } from "node:test";
import assert from "node:assert/strict";
import { SCENE_FILES, SCENE_KEYS } from "../../ecco-flow-3d-card/src/core/scenes.ts";
import { FAMILIES, FAMILY_OF, chooseScene, moonPhase, plateRef } from "../src/model/sceneChoice.ts";
import { calmStates, NIGHT_MS } from "./helpers.ts";

const sun = (state: string, attrs: Record<string, unknown> = {}) => ({ "sun.sun": { state, attributes: attrs }, ...({} as object) });

test("the scene follows the date, sun.sun and the weather through the Real House card's own selectScene", () => {
  const night = chooseScene({ ...calmStates(), "sun.sun": { state: "below_horizon", attributes: { elevation: -30, rising: false } } }, { sun: "sun.sun" }, NIGHT_MS, "Europe/London");
  assert.equal(night.key, "christmas_night", "13 December is inside the Christmas window of the pack's rules");
  assert.equal(night.night, true);
  const june = Date.UTC(2026, 5, 15, 11, 0);
  const day = chooseScene({ "sun.sun": { state: "above_horizon", attributes: { elevation: 55, rising: true } }, "weather.forecast_home": { state: "sunny" } }, { sun: "sun.sun", weather: "weather.forecast_home" }, june, "Europe/London");
  assert.equal(day.key, "bright_summer_day");
  assert.equal(day.night, false);
  const rain = chooseScene({ "sun.sun": { state: "above_horizon" }, "weather.forecast_home": { state: "rainy" } }, { sun: "sun.sun", weather: "weather.forecast_home" }, june, "Europe/London");
  assert.equal(rain.key, "rainy_day");
  void sun;
});

test("no sun entity: the hour decides night; scene.force pins a scene key (tests, screenshots)", () => {
  const june = Date.UTC(2026, 5, 15, 23, 0);
  assert.equal(chooseScene({}, {}, june, "Europe/London").night, true);
  assert.equal(chooseScene({}, { force: "golden_hour" }, june, "Europe/London").key, "golden_hour");
  assert.notEqual(chooseScene({}, { force: "not_a_scene" }, june, "Europe/London").key, "not_a_scene");
});

test("the date is read in the Home Assistant time zone (BST: 23:30 UTC is already the next day)", () => {
  const lateJune = Date.UTC(2026, 5, 30, 23, 30);
  const a = chooseScene({}, {}, lateJune, "Europe/London");
  const b = chooseScene({}, {}, lateJune, "UTC");
  assert.equal(a.night, true);
  assert.equal(b.night, true);
});

test("the moon phase is only used when a sun entity is configured (otherwise a fixed disc)", () => {
  assert.equal(chooseScene({}, {}, NIGHT_MS, "UTC").moonPhase, null);
  const p = chooseScene({}, { sun: "sun.sun" }, NIGHT_MS, "UTC").moonPhase;
  assert.ok(p !== null && p >= 0 && p < 1);
});

test("moonPhase: new moon at the reference instant, full about half a synodic month later, within a day", () => {
  const ref = Date.UTC(2000, 0, 6, 18, 14);
  assert.ok(moonPhase(ref) < 0.001 || moonPhase(ref) > 0.999);
  assert.ok(Math.abs(moonPhase(ref + 14.765 * 86400000) - 0.5) < 0.005);
  // 24 December 2026 01:28 UTC is a full moon; 9 December 2026 23:52 UTC is a new moon
  assert.ok(Math.abs(moonPhase(Date.UTC(2026, 11, 24, 1, 28)) - 0.5) < 0.04);
  const nm = moonPhase(Date.UTC(2026, 11, 9, 23, 52));
  assert.ok(Math.min(nm, 1 - nm) < 0.04);
  for (const t of [0, 1e12, 2e12, -1e12]) assert.ok(moonPhase(t) >= 0 && moonPhase(t) < 1);
});

test("every scene key belongs to one of the five plate families", () => {
  assert.deepEqual([...new Set(Object.values(FAMILY_OF))].sort(), [...FAMILIES].sort());
  for (const k of SCENE_KEYS) assert.ok(FAMILY_OF[k], k);
  assert.equal(FAMILY_OF.golden_hour, "day");
  assert.equal(FAMILY_OF.storm_night, "night");
  assert.equal(FAMILY_OF.christmas_night, "christmas");
});

test("no plate configured gives no plate reference (the drawn scene is used)", () => {
  assert.equal(plateRef("clear_night", {}), null);
  assert.equal(plateRef("clear_night", { routing: {} }), null);
});

test("pack: the public V4 pack names by default; a scene key entry wins over a family entry; absolute paths are used as given", () => {
  assert.deepEqual(plateRef("clear_night", { pack: "/local/example-scenes" }), { kind: "pack", url: `/local/example-scenes/${SCENE_FILES.clear_night}`, key: "clear_night" });
  assert.equal((plateRef("storm_night", { pack: "/local/example-scenes/", plates: { night: "family-night.webp" } }) as { url: string }).url, "/local/example-scenes/family-night.webp");
  assert.equal((plateRef("storm_night", { pack: "/local/example-scenes/", plates: { night: "family-night.webp", storm_night: "storm.webp" } }) as { url: string }).url, "/local/example-scenes/storm.webp");
  assert.equal((plateRef("clear_night", { pack: "/local/example-scenes/", plates: { clear_night: "/local/elsewhere/n.webp" } }) as { url: string }).url, "/local/elsewhere/n.webp");
});

test("media: ids by scene key or family; a media id wins over a pack; a scene with no media id falls through to the pack", () => {
  const media = { night: "media-source://media_source/local/example-night", christmas_night: "media-source://media_source/local/example-xmas" };
  assert.deepEqual(plateRef("clear_night", { media }), { kind: "media", id: media.night, key: "clear_night" });
  assert.equal((plateRef("christmas_night", { media }) as { id: string }).id, media.christmas_night);
  assert.equal(plateRef("rainy_day", { media }), null);
  assert.equal(plateRef("rainy_day", { media, pack: "/local/example-scenes/" })!.kind, "pack");
  assert.equal(plateRef("clear_night", { media, pack: "/local/example-scenes/" })!.kind, "media");
});

// ---- Christmas by DATE (owner decision D1, 19 Dec 2026): 1 December to 3 January, whatever the weather, storm weather first -------
const SUNUP = { "sun.sun": { state: "above_horizon", attributes: { elevation: 30, rising: true } } };
const SUNDOWN = { "sun.sun": { state: "below_horizon", attributes: { elevation: -30, rising: false } } };
const wx = (w: string) => ({ "weather.forecast_home": { state: w } });
const SC = { sun: "sun.sun", weather: "weather.forecast_home" };
const at = (y: number, mo: number, d: number, h: number, mi = 0) => Date.UTC(y, mo - 1, d, h, mi);
const key = (ms: number, sunStates: object, weather: string, tz = "Europe/London") => chooseScene({ ...sunStates, ...wx(weather) } as never, SC, ms, tz);

test("Christmas by date: 30 Nov is not Christmas; 1 Dec is (day and night); 3 Jan is; 4 Jan is not", () => {
  assert.notEqual(key(at(2026, 11, 30, 12), SUNUP, "sunny").key, "christmas_day", "30 Nov, midday");
  assert.notEqual(key(at(2026, 11, 30, 23, 59), SUNDOWN, "sunny").key, "christmas_night", "30 Nov, 23:59");
  assert.equal(key(at(2026, 12, 1, 0, 0), SUNDOWN, "sunny").key, "christmas_night", "1 Dec, 00:00");
  assert.equal(key(at(2026, 12, 1, 12), SUNUP, "sunny").key, "christmas_day", "1 Dec, midday");
  assert.equal(key(at(2027, 1, 3, 12), SUNUP, "sunny").key, "christmas_day", "3 Jan, midday");
  assert.equal(key(at(2027, 1, 3, 23, 59), SUNDOWN, "sunny").key, "christmas_night", "3 Jan, 23:59");
  assert.notEqual(key(at(2027, 1, 4, 0, 0), SUNDOWN, "sunny").key, "christmas_night", "4 Jan, 00:00");
  assert.notEqual(key(at(2027, 1, 4, 12), SUNUP, "sunny").key, "christmas_day", "4 Jan, midday");
  assert.equal(chooseScene({}, {}, at(2026, 11, 30, 12), "Europe/London").season, null);
  assert.equal(chooseScene({}, {}, at(2026, 12, 1, 12), "Europe/London").season, "christmas");
  assert.equal(chooseScene({}, {}, at(2027, 1, 4, 12), "Europe/London").season, null);
});

test("Christmas by date: the weather does not matter (no snow needed), the sun decides day or night", () => {
  for (const w of ["sunny", "cloudy", "rainy", "snowy", "fog", "partlycloudy", "clear-night", "pouring"]) {
    assert.equal(key(at(2026, 12, 19, 8), SUNUP, w).key, "christmas_day", `day, ${w}`);
    assert.equal(key(at(2026, 12, 19, 20), SUNDOWN, w).key, "christmas_night", `night, ${w}`);
  }
  const day = key(at(2026, 12, 19, 8), SUNUP, "sunny");
  assert.deepEqual([day.night, day.season], [false, "christmas"]);
  const night = key(at(2026, 12, 19, 20), SUNDOWN, "sunny");
  assert.deepEqual([night.night, night.season], [true, "christmas"]);
});

test("Christmas by date: storm weather still wins (no Christmas scene in a thunderstorm), and the ordinary rules decide", () => {
  for (const w of ["lightning", "lightning-rainy", "exceptional"]) {
    const n = key(at(2026, 12, 19, 20), SUNDOWN, w);
    assert.equal(n.key, "storm_night", `${w} at night: the pack's storm scene`);
    assert.equal(n.season, null);
    const d = key(at(2026, 12, 19, 12), SUNUP, w);
    assert.equal(d.season, null, `${w} by day: no decoration`);
    assert.notEqual(d.key, "christmas_day");
  }
  assert.equal(key(at(2026, 12, 19, 20), SUNDOWN, "Lightning").key, "storm_night", "the condition is case-insensitive");
});

test("Christmas by date: the date is the Home Assistant date (31 Dec 23:30 UTC is already 1 Jan in Tokyo; 3 Jan 20:00 UTC is already 4 Jan there)", () => {
  assert.equal(key(at(2026, 11, 30, 20), SUNDOWN, "sunny", "Asia/Tokyo").key, "christmas_night", "30 Nov 20:00 UTC is 1 Dec 05:00 in Tokyo");
  assert.notEqual(key(at(2026, 11, 30, 20), SUNDOWN, "sunny", "Europe/London").key, "christmas_night");
  assert.notEqual(key(at(2027, 1, 3, 20), SUNDOWN, "sunny", "Asia/Tokyo").key, "christmas_night", "3 Jan 20:00 UTC is 4 Jan 05:00 in Tokyo");
});

test("the Christmas keys are one family for plates: media by key wins, then the christmas family; day and night differ", () => {
  const media = { christmas: "media-source://media_source/local/example-xmas", christmas_day: "media-source://media_source/local/example-xmas-day" };
  assert.equal((plateRef("christmas_day", { media }) as { id: string }).id, media.christmas_day);
  assert.equal((plateRef("christmas_night", { media }) as { id: string }).id, media.christmas);
});

test("a private key with no plate configured never invents a file name: a pack without a matching entry gives no plate", () => {
  assert.equal(plateRef("plate_x", { pack: "/local/example-scenes/" }), null);
  assert.equal((plateRef("plate_x", { pack: "/local/example-scenes/", plates: { plate_x: "x.webp" } }) as { url: string }).url, "/local/example-scenes/x.webp");
});
