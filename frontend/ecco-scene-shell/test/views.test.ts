// The rendered markup (templates serialised without a DOM): what each mode shows, what it must never show, and each safety
// sentence at most once per view (UI_SPEC 6.4).
import { test } from "node:test";
import assert from "node:assert/strict";
import { MODES, type ShellMode } from "../src/config.ts";
import { buildShellModel } from "../src/model/shellModel.ts";
import { composeShell, sceneViewOf } from "../src/view/compose.ts";
import { sceneView } from "../src/view/scene.ts";
import { placeholderDock } from "../src/view/sections.ts";
import { NIGHT_MS, NODES, STRIP, baseConfig, calmStates, renderToString, textOf } from "./helpers.ts";
import { nothing } from "lit";

const GAUGE = { level: 57, target: 80, predicted: 76, caption: "23 points to go", ariaLabel: "Charging, 57 percent of 80 percent, about 03:22" };
const VECTOR_VIEW = { url: null, previousUrl: null, vector: true, status: "none" as const };

function view(mode: ShellMode, over: Parameters<typeof calmStates>[0] = {}, opts: { w?: number; plate?: typeof VECTOR_VIEW | { url: string; previousUrl: string | null; vector: boolean; status: "ready" }; docks?: unknown[] } = {}) {
  const c = baseConfig({ mode, docks: opts.docks ?? [] });
  const m = buildShellModel({ config: c, states: calmStates(over), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: opts.w ?? 1440, measured: { stage: { w: 900, h: 640 } }, gauge: mode === "gentle" ? GAUGE : null });
  const scene = sceneView(sceneViewOf(m, c, opts.plate ?? VECTOR_VIEW, () => {}));
  const slots = c.docks.map(() => nothing);
  const html = renderToString(composeShell({ m, c, perf: "full", style: "", scene, slots, go: () => {} }));
  return { html, text: textOf(html), m, c };
}
const aria = (html: string): string => [...html.matchAll(/aria-label="([^"]*)"/g)].map((x) => x[1]).join(" ");
const visible = (v: { html: string; text: string }): string => `${v.text} ${aria(v.html)}`;
const count = (s: string, re: RegExp): number => (s.match(re) ?? []).length;

test("the shell has no controls: no button, no input, no select, no form (navigation links only)", () => {
  for (const mode of MODES) {
    const v = view(mode);
    assert.equal(count(v.html, /<(button|input|select|textarea|form)\b/g), 0, mode);
    for (const a of v.html.matchAll(/<a\b[^>]*>/g)) assert.match(a[0], /href="[A-Za-z0-9_./-]+"/, "every link has a plain dashboard href");
  }
});

test("Production wording: no STOP button, no recovery or register words, no entity id, no advice to END, Force, Accept or Start (UI_SPEC 5.3, 6.4)", () => {
  for (const mode of MODES) for (const over of [{}, { [STRIP.recovery_latch]: "on" }, { [NODES.grid_outage]: "off" }, { [NODES.grid_power]: "unavailable" }]) {
    const t = visible(view(mode, over));
    assert.equal(count(t, /STOP GRID CHARGING/g), 0, "the one STOP GRID CHARGING is the strip's");
    assert.doesNotMatch(t, /\b(register|Modbus|lease|snapshot|transaction|watchdog|SOC|PV|CT|F4|dead-man|SHADOW|failback|V1|Known-Good|Fallback|TOU|write-enable|Profile V2|Force|Accept|ARM|RESTORE)\b/i, `${mode} jargon`);
    assert.doesNotMatch(t, /\bEND\b/, "END is never an instruction");
    assert.doesNotMatch(t, /\b(sensor|binary_sensor|input_boolean|input_number|button|switch|script|number)\.[a-z0-9_]+/);
    assert.ok(!t.includes("ecco_"), "no ecco_ id");
    assert.ok(!/[^\x09\x0a\x0d\x20-\x7e]/.test(view(mode, over).html), "plain ASCII");
  }
});

test("each safety sentence appears at most once per view", () => {
  for (const mode of MODES) {
    const t = visible(view(mode));
    assert.ok(count(t, /not a guaranteed emergency reserve/g) <= 1, `${mode} reserve`);
    assert.ok(count(t, /never raised/g) <= 1, `${mode} ceiling`);
    assert.ok(count(t, /after 5 minutes/g) <= 1, `${mode} timer`);
    assert.ok(count(t, /Advice only:/g) <= 1, `${mode} advice`);
    assert.ok(count(t, /not a guarantee that export stops/g) <= 1, `${mode} export`);
  }
});

test("Home: the scene, the Today dock, the three protections and the four navigation tiles", () => {
  const v = view("home");
  assert.match(v.html, /class="ecco-scene ecco-a-battery"/);
  assert.equal(count(v.html, /data-pin="/g), 4);
  assert.ok(v.text.includes("Today so far") && v.text.includes("Solar forecast 3.8 kWh") && v.text.includes("Tariff now: Cheap, 7.5p per kWh"));
  assert.deepEqual([...v.html.matchAll(/data-protect="(\w+)"/g)].map((x) => x[1]), ["dongle", "ceiling", "timer"]);
  assert.deepEqual([...v.html.matchAll(/data-nav="(\w+)"/g)].map((x) => x[1]), ["masters", "strategy", "history", "health"]);
  assert.equal(count(v.html, /class="ecco-nav-tile /g), 4);
  assert.ok(v.text.includes("Tonight at home") && v.text.includes("Sun 13 Dec, 02:10"));
  assert.match(v.html, /ecco-title-chip__brand"><b>E<\/b>CCO/);
});

test("Gentle: the gauge on the scene, protections dongle, timer and reserve, no navigation tiles, no Today dock", () => {
  const v = view("gentle");
  assert.match(v.html, /class="ecco-gauge ecco-a-gentle ecco-scene__over ecco-scene__gauge"/);
  assert.ok(v.text.includes("57") && v.text.includes("23 points to go"));
  assert.deepEqual([...v.html.matchAll(/data-protect="(\w+)"/g)].map((x) => x[1]), ["dongle", "timer", "reserve"]);
  assert.equal(count(v.html, /data-nav=/g), 0);
  assert.ok(!v.text.includes("Today so far"));
  const phone = view("gentle", {}, { w: 390 });
  assert.equal(count(phone.html, /ecco-scene__gauge/g), 0, "below 640 px the gauge is drawn by the dock, not on the scene");
});

test("Charge and export: a band with battery and grid pins and the three protections", () => {
  const v = view("masters");
  assert.match(v.html, /data-layout="band"/);
  assert.deepEqual([...v.html.matchAll(/data-pin="(\w+)"/g)].map((x) => x[1]).sort(), ["battery", "grid"]);
  assert.deepEqual([...v.html.matchAll(/data-protect="(\w+)"/g)].map((x) => x[1]), ["dongle", "ceiling", "timer"]);
});

test("Intelligence: the advice bar once, the forecast pin, no protections; Power flow: nothing but the scene band", () => {
  const s = view("strategy");
  assert.equal(count(s.html, /class="ecco-advice-bar/g), 1);
  assert.ok(s.text.includes("Advice only: ECCO shows this and applies nothing."));
  assert.equal(count(s.html, /data-protect=/g), 0);
  assert.deepEqual([...s.html.matchAll(/data-pin="(\w+)"/g)].map((x) => x[1]), ["forecast"]);
  const h = view("history");
  assert.equal(count(h.html, /data-pin=/g), 0);
  assert.equal(count(h.html, /ecco-advice-bar|data-protect=|data-nav=/g), 0);
});

test("stopped: data-stopped on the shell, the alert veil on the scene, dead routes; calm: none of those", () => {
  const hard = view("home", { [STRIP.recovery_latch]: "on" });
  assert.match(hard.html, /class="ecco-shell ecco-scope"[^>]*data-stopped=""/);
  assert.match(hard.html, /ecco-scene__veil--alert/);
  assert.equal(count(hard.html, /data-state="dead"/g), 5);
  assert.equal(count(hard.html, /ecco-route--pk/g), 0);
  const calm = view("home");
  assert.doesNotMatch(calm.html, /data-stopped/);
  assert.doesNotMatch(calm.html, /ecco-scene__veil--alert/);
  assert.ok(count(calm.html, /ecco-route--pk/g) >= 3, "grid, battery and house move");
});

test("the rim light is information only: the protections row, navigation and pins are all still drawn when stopped", () => {
  const hard = view("home", { [STRIP.recovery_latch]: "on" });
  assert.equal(count(hard.html, /data-protect=/g), 3);
  assert.equal(count(hard.html, /data-nav=/g), 4);
  assert.equal(count(hard.html, /data-pin=/g), 4);
});

test("route direction in the markup: a charging battery runs reversed, an importing grid forward", () => {
  const v = view("home");
  const bat = /data-route="battery"[^>]*>(.*?)<\/g>/.exec(v.html)![1]!;
  assert.match(bat, /animation-direction:reverse/);
  const grid = /data-route="grid"[^>]*>(.*?)<\/g>/.exec(v.html)![1]!;
  assert.match(grid, /animation-direction:normal/);
});

test("with no plate the scene is DRAWN (the designed vector garden); with a plate it is an image layer and the drawn scene is absent", () => {
  const vec = view("home");
  assert.match(vec.html, /data-scene="vector"/);
  assert.match(vec.html, /class="ecco-scene__vector"><svg viewBox="0 0 1448 1086"/);
  assert.equal(count(vec.html, /<img/g), 0);
  const plate = view("home", {}, { plate: { url: "/local/example-scenes/a.png", previousUrl: "/local/example-scenes/b.png", vector: false, status: "ready" } });
  assert.match(plate.html, /data-scene="plate"/);
  assert.equal(count(plate.html, /<img/g), 2, "the new plate and the crossfade underlay");
  assert.match(plate.html, /ecco-scene__img--cur"[^>]*data-entering=""/);
  assert.equal(count(plate.html, /ecco-scene__vector/g), 0);
  const first = view("home", {}, { plate: { url: "/local/example-scenes/a.png", previousUrl: null, vector: false, status: "ready" } });
  assert.doesNotMatch(first.html, /data-entering/, "the first plate has no fade");
});

test("every icon the markup references exists in the sprite", () => {
  for (const mode of MODES) {
    const v = view(mode);
    const used = new Set([...v.html.matchAll(/<use href="#(i-[a-z]+)"/g)].map((x) => x[1]));
    const defined = new Set([...v.html.matchAll(/<symbol id="(i-[a-z]+)"/g)].map((x) => x[1]));
    for (const u of used) assert.ok(defined.has(u!), `${mode} ${u}`);
    if (mode !== "history") assert.ok(used.size > 0, `${mode} draws icons`);
  }
});

test("a pin carries an accessible name; the scene is a labelled group, its pictures are hidden from assistive technology", () => {
  const v = view("home");
  for (const m of v.html.matchAll(/data-pin="(\w+)" role="group" aria-label="([^"]+)"/g)) assert.ok(m[2]!.length > 5);
  assert.equal(count(v.html, /data-pin="/g), count(v.html, /data-pin="\w+" role="group" aria-label=/g));
  assert.match(v.html, /class="ecco-scene ecco-a-battery"[^>]*role="group" aria-label="The house and garden, drawn view"/);
  assert.match(v.html, /class="ecco-scene__routes"[^>]*aria-hidden="true"/);
});

test("a hosted child that is missing shows the placeholder naming the tag, never a blank", () => {
  const t = renderToString(placeholderDock("ecco-charging-card", "not-installed"));
  assert.match(textOf(t), /This card is not installed: ecco-charging-card/);
  assert.match(textOf(renderToString(placeholderDock("ecco-charging-card", "not-built"))), /This card could not be built: ecco-charging-card/);
  const c = baseConfig({ mode: "home", docks: [{ type: "custom:ecco-charging-card", view: "tonight" }, { type: "custom:ecco-strategy-card", view: "tomorrow-dock" }] });
  const m = buildShellModel({ config: c, states: calmStates(), nowMs: NIGHT_MS, shellW: 1440 });
  const html = renderToString(composeShell({ m, c, perf: "full", style: "", scene: sceneView(sceneViewOf(m, c, VECTOR_VIEW, () => {})), slots: [placeholderDock("ecco-charging-card", "not-installed"), nothing], go: () => {} }));
  assert.equal(count(html, /class="ecco-shell__dockslot" data-dock="\d"/g), 2);
  assert.match(html, /data-dock="0"><section class="ecco-dock ecco-t-neutral ecco-shell__placeholder"/);
});

test("the lip: every dock sits inside the .ecco-lip wrapper; in the side layout it is the whole dock column", () => {
  for (const mode of MODES) {
    const v = view(mode, {}, { docks: [{ type: "custom:ecco-charging-card" }] });
    assert.equal(count(v.html, /class="ecco-lip"/g), 1);
    const lip = v.html.indexOf('class="ecco-lip"');
    assert.ok(v.html.indexOf('class="ecco-shell__dockslot"') > lip || v.html.indexOf("ecco-shell__dockslot") > lip);
  }
});

test("UI3 (render-rig findings): the Battery pin's level ring has its own accessible name, and the pin unit rule keeps the unit at 12 px or more", async () => {
  const v = view("home");
  assert.match(v.html, /class="ecco-ring ecco-ring--sm ecco-a-battery" role="img" aria-label="Battery level \d+ %"/);
  const { SHELL_EXTRA_CSS } = await import("../src/shell-extras.css.ts");
  assert.match(SHELL_EXTRA_CSS, /\.ecco-pin__value \.ecco-unit \{\s*font-size: max\(12px, 0\.62em\);/);
  assert.match(SHELL_EXTRA_CSS, /\.ecco-gauge__tick \{\s*stroke: var\(--ecco-text-2\);/);
});

// ---- focus, dimmed routes, the Christmas drawn scene and the fade over the drawn scene (L2-C1, L2-C2, L1-C3) --------------------------
function focused(mode: ShellMode, focus: string | undefined, over: Parameters<typeof calmStates>[0] = {}, plate: Parameters<typeof sceneViewOf>[2] = VECTOR_VIEW, nowMs = NIGHT_MS, extra: Record<string, unknown> = {}) {
  const c = baseConfig({ mode, ...(focus ? { focus } : {}), ...extra });
  const m = buildShellModel({ config: c, states: calmStates(over), nowMs, timeZone: "Europe/London", shellW: 1440, measured: { stage: { w: 900, h: 640 } } });
  const scene = sceneView(sceneViewOf(m, c, plate, () => {}));
  const html = renderToString(composeShell({ m, c, perf: "full", style: "", scene, slots: [], go: () => {} }));
  return { html, m };
}

test("the scene says which focus it shows (data-focus on the shell and on the scene); a page with none says none", () => {
  const v = focused("history", "panorama");
  assert.match(v.html, /data-focus="panorama"/);
  assert.equal(count(v.html, /data-focus="panorama"/g), 2, "the shell and the scene");
  assert.equal(count(focused("history", undefined).html, /data-focus="none"/g), 2);
  assert.match(focused("gentle", "battery").html, /data-crop="garden"/);
  assert.match(focused("masters", "grid").html, /data-crop="corridor"/);
});

test("routes outside the focus carry data-dim (and are still drawn); the subject of the page does not", () => {
  const v = focused("gentle", "battery");
  for (const key of ["solarMain", "solarGarage", "home"]) assert.match(v.html, new RegExp(`data-route="${key}" data-state="\\w+" data-dim=""`), key);
  for (const key of ["battery", "grid"]) assert.doesNotMatch(v.html, new RegExp(`data-route="${key}" data-state="\\w+" data-dim`), key);
  assert.equal(count(v.html, /data-route="/g), 5);
  assert.equal(count(focused("gentle", undefined).html, /data-dim/g), 0);
  assert.equal(count(focused("history", "panorama").html, /data-dim/g), 0);
});

test("the drawn scene is dressed for Christmas on a date inside the window, and only then", () => {
  const dec = focused("masters", undefined, {});
  assert.match(dec.html, /stroke-dasharray="0\.1 15"/, "13 Dec: warm bulbs along the roof lines");
  assert.ok(dec.html.includes("#ffd966"), "the star of the tree");
  const june = focused("masters", undefined, {}, VECTOR_VIEW, Date.UTC(2026, 5, 15, 11, 0));
  assert.doesNotMatch(june.html, /stroke-dasharray="0\.1 15"/);
  assert.doesNotMatch(june.html, /#ffd966/);
  const jan4 = focused("masters", undefined, {}, VECTOR_VIEW, Date.UTC(2027, 0, 4, 11, 0));
  assert.doesNotMatch(jan4.html, /#ffd966/, "4 Jan: the decorations are gone");
  const jan3 = focused("masters", undefined, {}, VECTOR_VIEW, Date.UTC(2027, 0, 3, 11, 0));
  assert.ok(jan3.html.includes("#ffd966"), "3 Jan: still Christmas");
});

test("no text is added by the Christmas layer: the visible words of a view are the same inside and outside the window", () => {
  const strip = (t: string): string => t.replace(/\s*\b(Sun|Mon|Tue|Wed|Thu|Fri|Sat) \d+ \w{3}, \d\d:\d\d\b/, "");
  const a = focused("masters", undefined, {}, VECTOR_VIEW, Date.UTC(2026, 5, 15, 2, 10));
  const b = focused("masters", undefined, {});
  assert.equal(strip(textOf(a.html)), strip(textOf(b.html)));
});

test("a plate that fades in over the drawn scene keeps the drawn scene underneath and marks the plate as entering", () => {
  const entering = { url: "/signed/example-a", previousUrl: null, vector: false, status: "ready" as const, enteringFromVector: true };
  const v = focused("home", undefined, {}, entering);
  assert.match(v.html, /data-scene="plate"/);
  assert.match(v.html, /class="ecco-scene__vector"/, "the drawn scene is still under the plate");
  assert.match(v.html, /ecco-scene__img--cur" data-entering=""/);
  const settled = focused("home", undefined, {}, { url: "/signed/example-a", previousUrl: null, vector: false, status: "ready" as const });
  assert.doesNotMatch(settled.html, /class="ecco-scene__vector"/, "after the fade the plate stands alone");
  assert.doesNotMatch(settled.html, /data-entering/);
});
