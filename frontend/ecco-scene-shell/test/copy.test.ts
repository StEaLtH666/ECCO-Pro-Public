// Text lint of copy.ts (UI_SPEC 6.4): ASCII, at most 200 characters, no exclamation marks, "80 %" with a space, none of the words
// that belong to Geek, nothing that advises END, Force, Accept or Start.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { COPY, fill } from "../src/copy.ts";

const strings: Array<[string, string]> = [];
(function walk(v: unknown, path: string): void {
  if (typeof v === "string") strings.push([path, v]);
  else if (v && typeof v === "object") for (const [k, x] of Object.entries(v)) walk(x, `${path}.${k}`);
})(COPY, "COPY");

const FORBIDDEN = /\b(register|Modbus|lease|snapshot|transaction|watchdog|SOC|PV|CT|F4|dead-man|SHADOW|failback|V1|Known-Good|Fallback|TOU|write-enable|Profile V2|END|Force|Accept)\b/i;

test("copy.ts is plain ASCII and every string is at most 200 characters", () => {
  const src = readFileSync(fileURLToPath(new URL("../src/copy.ts", import.meta.url)), "utf8");
  assert.ok(!/[^\x00-\x7f]/.test(src));
  assert.ok(strings.length > 60);
  for (const [p, s] of strings) {
    assert.ok(s.length <= 200, `${p} is ${s.length} characters`);
    assert.ok(!/[^\x20-\x7e]/.test(s), p);
  }
});

test("no exclamation marks, no '80%' without the space, no Geek words, no advice to END, Force, Accept or Start", () => {
  for (const [p, s] of strings) {
    assert.ok(!s.includes("!"), p);
    assert.doesNotMatch(s, /\d%/, `${p}: write "80 %"`);
    assert.doesNotMatch(s, FORBIDDEN, p);
    assert.doesNotMatch(s, /\b(press|tap|click|raise|increase)\b/i, `${p}: the shell advises nothing`);
    assert.doesNotMatch(s, /(^|[.;:] )(Start|Restart|End|Force|Accept|Arm|Press|Raise)\b/, `${p}: no imperative of a control`);
  }
});

test("the shared sentences are verbatim (UI_SPEC 5.1.4 and 5.4)", () => {
  assert.equal(COPY.advice.sentence, "Advice only: ECCO shows this and applies nothing.");
  assert.equal(COPY.protections.dongle.title + " " + COPY.protections.dongle.text, "The dongle protects itself. It refuses an unsafe start and keeps its own limits running.");
  assert.equal(COPY.protections.ceiling.title, "11 kW import limit, never raised.");
  assert.equal(COPY.protections.timer.text, "If Home Assistant is lost, the dongle stops grid charging after 5 minutes. This is not a guarantee that export stops.");
  assert.equal(COPY.protections.reserve.text, "inside ECCO. It is not a guaranteed emergency reserve.");
  assert.equal(COPY.pins.gridOutageSub, "Mains supply lost");
  assert.equal(COPY.pins.gridOutageValue, "GRID OUTAGE");
});

test("the copy never promises more than the dongle does (owner decision J)", () => {
  const all = strings.map(([, s]) => s).join(" ");
  assert.doesNotMatch(all, /guarantees|will always|always stops|even if the dongle|cannot fail/i);
  assert.doesNotMatch(COPY.protections.ceiling.title, /adjust|change|raise it|increase/i, "the 11 kW limit is never shown as adjustable");
});

test("fill() replaces only named placeholders and leaves nothing behind", () => {
  assert.equal(fill("Free Power is running, {min} min left.", { min: 40 }), "Free Power is running, 40 min left.");
  assert.equal(fill("a {x} b", {}), "a  b");
});
