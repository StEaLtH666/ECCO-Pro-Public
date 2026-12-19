// The scene profile contract (L2-C1): validation, the registry, the choice between a private and the generic profile, and what a
// profile may and may not change. Every name, id and number here is synthetic ("plate-a", "example-..."): no private plate name,
// media id or routing number of the owner appears in this repository.
import { test } from "node:test";
import assert from "node:assert/strict";
import { V4_ROUTING } from "../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import { parseConfig } from "../src/config.ts";
import { buildShellModel } from "../src/model/shellModel.ts";
import { chooseScene, effectiveScene, plateRef } from "../src/model/sceneChoice.ts";
import { GENERIC_PROFILE, genericSelect, seasonOf } from "../src/profile/generic.ts";
import { layerRouting } from "../src/profile/layer.ts";
import { PROFILE_EVENT, REGISTRY_KEY, registryOf, resolveProfile, validateProfile } from "../src/profile/registry.ts";
import { PROFILE_VERSION, type SceneProfile } from "../src/profile/types.ts";
import { isAllowedWs } from "../src/guard.ts";
import { NIGHT_MS, baseConfig, calmStates } from "./helpers.ts";

const MEDIA = {
  plate_a: "media-source://media_source/local/example-plate-a",
  plate_b: "media-source://media_source/local/example-plate-b",
};

/** A valid synthetic private profile. Its rule picks one of two synthetic scene keys. */
const raw = (over: Record<string, unknown> = {}): Record<string, unknown> => ({
  version: PROFILE_VERSION,
  name: "example-house",
  isDefault: true,
  media: { ...MEDIA },
  select: (i: { sunUp: boolean | null }) => (i.sunUp === false ? "plate_b" : "plate_a"),
  night: (k: string) => k === "plate_b",
  ...over,
});

const states = (sun: "above_horizon" | "below_horizon") => ({ ...calmStates(), "sun.sun": { state: sun, attributes: {} } });
const SUNCFG = { sun: "sun.sun" };

test("the registry contract: a plain object on window.eccoSceneProfiles keyed by name, an event name to ask for a re-render", () => {
  assert.equal(REGISTRY_KEY, "eccoSceneProfiles");
  assert.equal(PROFILE_EVENT, "ecco-scene-profile");
  assert.equal(registryOf({ eccoSceneProfiles: { a: 1 } })!.a, 1);
  for (const bad of [null, undefined, "x", [], {}, { eccoSceneProfiles: [] }, { eccoSceneProfiles: "x" }, { eccoSceneProfiles: null }]) assert.equal(registryOf(bad as never), null);
});

test("a valid profile is accepted and its data is COPIED (a later change of the registered object has no effect)", () => {
  const source = raw({ routing: { anchors: { battery_cabinet: { x: 200, y: 600 } } }, focus: { solar: { x0: 0, y0: 100, x1: 1448, y1: 400 } }, hide: ["solarGarage"] });
  const v = validateProfile(source);
  assert.equal(v.ok, true, v.errors.join("; "));
  const p = v.profile!;
  assert.equal(p.name, "example-house");
  assert.equal(p.isDefault, true);
  assert.deepEqual(p.hide, ["solarGarage"]);
  (source.media as Record<string, string>).plate_a = "media-source://media_source/local/example-changed";
  (source.routing as { anchors: { battery_cabinet: { x: number } } }).anchors.battery_cabinet.x = 1;
  assert.equal(p.media!.plate_a, MEDIA.plate_a);
  assert.equal((p.routing!.anchors!.battery_cabinet as { x: number }).x, 200);
});

test("validation is strict: unknown keys, wrong version, reserved or malformed names, bad media ids, bad regions and bad hide lists are refused", () => {
  const bad: Array<[string, unknown]> = [
    ["not an object", null],
    ["an array", []],
    ["unknown key", raw({ pack: "/local/x/" })],
    ["wrong version", raw({ version: 2 })],
    ["no version", raw({ version: undefined })],
    ["reserved name generic", raw({ name: "generic" })],
    ["reserved name auto", raw({ name: "auto" })],
    ["capital in the name", raw({ name: "Example" })],
    ["name too long", raw({ name: "a".repeat(33) })],
    ["select not a function", raw({ select: "pick" })],
    ["night not a function", raw({ night: true })],
    ["isDefault not boolean", raw({ isDefault: "yes" })],
    ["media id is a URL", raw({ media: { plate_a: `${"https:"}//example.invalid/a.webp` } })],
    ["media id is a path", raw({ media: { plate_a: "/media/a.webp" } })],
    ["media key with capitals", raw({ media: { PlateA: MEDIA.plate_a } })],
    ["media not an object", raw({ media: [MEDIA.plate_a] })],
    ["unknown routing key", raw({ routing: { secrets: {} } })],
    ["routing not an object", raw({ routing: "x" })],
    ["compactFrom not a number", raw({ routing: { compactFrom: "x" } })],
    ["unknown focus", raw({ focus: { moon: { x0: 0, y0: 0, x1: 100, y1: 100 } } })],
    ["full is not a profile focus", raw({ focus: { full: { x0: 0, y0: 0, x1: 100, y1: 100 } } })],
    ["region outside the plate", raw({ focus: { solar: { x0: 0, y0: 0, x1: 5000, y1: 100 } } })],
    ["region too small", raw({ focus: { solar: { x0: 0, y0: 0, x1: 10, y1: 10 } } })],
    ["region reversed", raw({ focus: { solar: { x0: 500, y0: 0, x1: 100, y1: 300 } } })],
    ["region not numbers", raw({ focus: { solar: { x0: "0", y0: 0, x1: 100, y1: 100 } } })],
    ["hide names the grid route", raw({ hide: ["grid"] })],
    ["hide not a list", raw({ hide: "solarGarage" })],
  ];
  for (const [what, value] of bad) {
    const v = validateProfile(value);
    assert.equal(v.ok, false, what);
    assert.equal(v.profile, null, what);
    assert.ok(v.errors.length > 0, what);
  }
});

test("a profile with a cyclic or oversized routing block is refused, never thrown", () => {
  const cyc: Record<string, unknown> = {};
  cyc.anchors = cyc;
  assert.equal(validateProfile(raw({ routing: cyc })).ok, false);
  const big = { traces: Array.from({ length: 3000 }, (_v, i) => ({ label: `trace ${i}`, points: [{ x: i, y: i }, { x: i + 1, y: i + 1 }] })) };
  assert.equal(validateProfile(raw({ routing: big })).ok, false);
});

test("scene.profile: auto | generic | a registered name; anything else is a configuration error", () => {
  for (const ok of ["auto", "generic", "example-house", "a", "my_house2"]) assert.equal(parseConfig({ scene: { profile: ok } }).ok, true, ok);
  for (const bad of ["Auto", "1house", "has space", "x".repeat(33), "", 3, null, ["auto"], "../x"]) assert.equal(parseConfig({ scene: { profile: bad } }).ok, false, String(bad));
  assert.equal(parseConfig({ scene: {} }).config!.scene.profile, undefined);
});

test("resolve: generic forces the built-in profile whatever is registered", () => {
  const reg = { "example-house": raw() };
  const r = resolveProfile("generic", reg);
  assert.equal(r.profile, GENERIC_PROFILE);
  assert.equal(r.source, "generic");
});

test("resolve: auto uses the registered profile that names itself the default, else the generic profile", () => {
  assert.equal(resolveProfile("auto", { "example-house": raw() }).source, "private");
  assert.equal(resolveProfile(undefined, { "example-house": raw() }).profile.name, "example-house");
  assert.equal(resolveProfile("auto", { "example-house": raw({ isDefault: undefined }) }).source, "generic");
  const none = resolveProfile("auto", null);
  assert.equal(none.source, "generic");
  assert.equal(none.note, "no-private-profile");
  assert.equal(resolveProfile("auto", {}).profile, GENERIC_PROFILE);
});

test("resolve: auto skips an invalid registered profile and takes the next valid default (first by name)", () => {
  const reg = { "a-broken": raw({ name: "a-broken", version: 9 }), "b-house": raw({ name: "b-house" }), "c-house": raw({ name: "c-house" }) };
  assert.equal(resolveProfile("auto", reg).profile.name, "b-house");
});

test("resolve: a named profile that is missing or invalid falls back to the generic profile and says why (diagnostics only)", () => {
  const reg = { "example-house": raw(), "example-bad": raw({ name: "example-bad", version: 7 }) };
  assert.equal(resolveProfile("example-house", reg).source, "private");
  const missing = resolveProfile("example-other", reg);
  assert.deepEqual([missing.source, missing.note], ["generic", "named-missing"]);
  const invalid = resolveProfile("example-bad", reg);
  assert.deepEqual([invalid.source, invalid.note], ["generic", "named-invalid"]);
  assert.equal(resolveProfile("constructor", reg).note, "named-missing", "an inherited property is not a registered profile");
  assert.equal(resolveProfile("toString", {}).note, "named-missing");
});

test("resolve: a registry key that differs from the profile's name is invalid (one name, one profile)", () => {
  assert.equal(resolveProfile("example-house", { "example-house": raw({ name: "example-other" }) }).source, "generic");
});

test("late registration: the same registry object that is empty at first yields the private profile once it is filled", () => {
  const reg: Record<string, unknown> = {};
  assert.equal(resolveProfile("auto", reg).source, "generic");
  reg["example-house"] = raw();
  assert.equal(resolveProfile("auto", reg).source, "private");
  delete reg["example-house"];
  assert.equal(resolveProfile("auto", reg).source, "generic", "a lost profile fails safe to the generic scene");
});

test("the plate rule of a profile picks the scene and the plate; the night function says whether the drawn scene is a night scene", () => {
  const p = validateProfile(raw()).profile!;
  const day = chooseScene(states("above_horizon"), SUNCFG, NIGHT_MS, "UTC", p);
  assert.deepEqual([day.key, day.night], ["plate_a", false]);
  const night = chooseScene(states("below_horizon"), SUNCFG, NIGHT_MS, "UTC", p);
  assert.deepEqual([night.key, night.night], ["plate_b", true]);
  assert.deepEqual(plateRef(night.key, effectiveScene({}, p)), { kind: "media", id: MEDIA.plate_b, key: "plate_b" });
});

test("a plate rule that throws or returns a malformed key is replaced by the generic rule (a picture is never worth a broken page)", () => {
  for (const select of [() => { throw new Error("boom"); }, () => "Not A Key", () => 42, () => ""]) {
    const p = validateProfile(raw({ select })).profile!;
    const c = chooseScene(states("below_horizon"), SUNCFG, NIGHT_MS, "UTC", p);
    assert.equal(c.key, genericSelect({ month: 12, day: 13, sunUp: false, elevation: null, rising: null, weather: undefined, hour: 2 }));
  }
  const p = validateProfile(raw({ night: () => { throw new Error("boom"); } })).profile!;
  assert.equal(chooseScene(states("below_horizon"), SUNCFG, NIGHT_MS, "UTC", p).night, true, "the sun decides when the night function fails");
});

test("with no night function a private scene is night when the sun is down", () => {
  const p = validateProfile(raw({ night: undefined })).profile!;
  assert.equal(chooseScene(states("below_horizon"), SUNCFG, NIGHT_MS, "UTC", p).night, true);
  assert.equal(chooseScene(states("above_horizon"), SUNCFG, NIGHT_MS, "UTC", p).night, false);
});

test("YAML wins: an explicit scene.pack or scene.media is used and the profile's media are not", () => {
  const p = validateProfile(raw()).profile!;
  assert.deepEqual(effectiveScene({}, p).media, MEDIA);
  const yaml = { media: { plate_a: "media-source://media_source/local/example-yaml" } };
  assert.deepEqual(effectiveScene(yaml, p).media, yaml.media);
  assert.equal(effectiveScene({ pack: "/local/example-scenes/" }, p).media, undefined);
  assert.equal(effectiveScene({}, GENERIC_PROFILE).media, undefined);
});

test("scene.force pins a scene key; a private key is allowed when the profile's media carry it", () => {
  const p = validateProfile(raw()).profile!;
  assert.equal(chooseScene(states("above_horizon"), { ...SUNCFG, force: "plate_b" }, NIGHT_MS, "UTC", p).key, "plate_b");
  assert.notEqual(chooseScene(states("above_horizon"), { ...SUNCFG, force: "plate_z" }, NIGHT_MS, "UTC", p).key, "plate_z");
});

test("the model: a private profile's media become the plate and the ONLY ids the shell's websocket message may name", () => {
  const p = resolveProfile("auto", { "example-house": raw() });
  const m = buildShellModel({ config: baseConfig({ mode: "home", scene: SUNCFG }), states: states("below_horizon"), nowMs: NIGHT_MS, timeZone: "UTC", shellW: 1200, profile: p });
  assert.deepEqual(m.plateRef, { kind: "media", id: MEDIA.plate_b, key: "plate_b" });
  assert.deepEqual(m.mediaIds.sort(), Object.values(MEDIA).sort());
  assert.equal(isAllowedWs({ type: "media_source/resolve_media", media_content_id: MEDIA.plate_b }, m.mediaIds), true);
  assert.equal(isAllowedWs({ type: "media_source/resolve_media", media_content_id: "media-source://media_source/local/example-other" }, m.mediaIds), false);
  const generic = buildShellModel({ config: baseConfig({ mode: "home", scene: SUNCFG }), states: states("below_horizon"), nowMs: NIGHT_MS, timeZone: "UTC", shellW: 1200 });
  assert.equal(generic.plateRef, null, "no profile, no plate: the drawn scene");
  assert.deepEqual(generic.mediaIds, []);
  assert.equal(generic.profile.source, "generic");
});

test("the model: the profile's routing numbers move the anchors, and the YAML scene.routing wins over them", () => {
  const p = resolveProfile("auto", { "example-house": raw({ routing: { anchors: { battery_cabinet: { x: 222, y: 444 } } } }) });
  const base = { config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "UTC", shellW: 1200 };
  assert.deepEqual(buildShellModel({ ...base, profile: p }).routing.anchors.battery_cabinet, { x: 222, y: 444, label: V4_ROUTING.anchors.battery_cabinet.label });
  const yaml = buildShellModel({ ...base, config: baseConfig({ mode: "home", scene: { routing: { anchors: { battery_cabinet: { x: 333 } } } } }), profile: p });
  assert.equal(yaml.routing.anchors.battery_cabinet.x, 333, "the page's own configuration wins");
  assert.equal(yaml.routing.anchors.battery_cabinet.y, 444, "the profile still supplies what the YAML does not name");
  assert.deepEqual(buildShellModel(base).routing.anchors.battery_cabinet, V4_ROUTING.anchors.battery_cabinet, "no profile: the V4 numbers");
});

test("the model: a profile's hide list removes the routes of an array the house does not have; the others stay", () => {
  const p = resolveProfile("auto", { "example-house": raw({ hide: ["solarGarage"] }) });
  const m = buildShellModel({ config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "UTC", shellW: 1200, profile: p });
  assert.deepEqual(m.routes.map((r) => r.key), ["solarMain", "battery", "grid", "home"]);
  assert.equal(buildShellModel({ config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "UTC", shellW: 1200 }).routes.length, 5);
});

test("the model: a profile's region replaces the computed region of a focus", () => {
  const own = { x0: 0, y0: 600, x1: 1448, y1: 900 };
  const p = resolveProfile("auto", { "example-house": raw({ focus: { solar: own } }) });
  const m = buildShellModel({ config: baseConfig({ mode: "strategy", focus: "solar" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "UTC", shellW: 1440, profile: p });
  const rowsTop = -m.transform.pt / m.transform.s;
  assert.ok(rowsTop <= 600 && rowsTop + m.stage.h / m.transform.s >= 900, "the band is placed on the profile's rows");
});

test("diagnostics name a private profile, or a named one that could not be used; the generic default says nothing extra", () => {
  const cfg = (profile?: string) => baseConfig({ mode: "home", diagnostics: true, strip_entities: undefined, ...(profile ? { scene: { profile } } : {}) });
  const build = (profile: string | undefined, reg: Record<string, unknown>) => buildShellModel({ config: cfg(profile), states: calmStates(), nowMs: NIGHT_MS, timeZone: "UTC", shellW: 1200, profile: resolveProfile(profile, reg) }).diagnostics;
  assert.ok(build(undefined, { "example-house": raw() }).includes("Scene profile: private"));
  assert.ok(build("example-none", {}).includes("Scene profile: generic (the named profile is not registered)"));
  assert.ok(build("example-bad", { "example-bad": raw({ name: "example-bad", version: 3 }) }).includes("Scene profile: generic (the named profile is not valid)"));
  assert.equal(build(undefined, {}).some((d) => d.startsWith("Scene profile")), false);
});

test("layerRouting: the top layer wins per key, the base supplies the rest, lists and whole sections are replaced, __proto__ is ignored", () => {
  const base = { anchors: { battery_cabinet: { x: 1, y: 2 }, house: { x: 5, y: 6 } }, power: { battery: [{ x: 0, y: 0 }, { x: 1, y: 1 }] }, compactFrom: 3 };
  const top = { anchors: { battery_cabinet: { x: 9 } }, power: { grid: [{ x: 2, y: 2 }, { x: 3, y: 3 }] } };
  const out = layerRouting(base, top) as typeof base & { power: Record<string, unknown> };
  assert.deepEqual(out.anchors.battery_cabinet, { x: 9, y: 2 });
  assert.deepEqual(out.anchors.house, { x: 5, y: 6 });
  assert.deepEqual(Object.keys(out.power).sort(), ["battery", "grid"]);
  assert.equal(out.compactFrom, 3);
  assert.equal(layerRouting(undefined, top), top);
  assert.equal(layerRouting(base, undefined), base);
  assert.equal(layerRouting(undefined, undefined), undefined);
  const evil = JSON.parse('{"anchors":{"__proto__":{"polluted":true}}}');
  layerRouting(base, evil);
  assert.equal(({} as { polluted?: boolean }).polluted, undefined);
});

test("the generic profile is the built-in default: no plate, no routing, the V4 rules with Christmas by date", () => {
  assert.equal(GENERIC_PROFILE.name, "generic");
  assert.equal(GENERIC_PROFILE.version, PROFILE_VERSION);
  const p: SceneProfile = GENERIC_PROFILE;
  assert.equal(p.media, undefined);
  assert.equal(p.routing, undefined);
  assert.equal(seasonOf("christmas_day"), "christmas");
  assert.equal(seasonOf("christmas_night"), "christmas");
  assert.equal(seasonOf("christmas_eve"), "christmas", "a private profile's Christmas keys dress the drawn scene too");
  assert.equal(seasonOf("clear_night"), null);
});
