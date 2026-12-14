// "No private path, plate name, entity slug or IP address in any committed file" (UI_SPEC 8.6). Scans every text file of the package
// (sources, tests, examples, README and tools; not node_modules, not the built bundle).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join, relative } from "node:path";

const root = fileURLToPath(new URL("..", import.meta.url));
function walk(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    if (name === "node_modules" || name === "dist" || name === "package-lock.json") continue;
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p, out);
    else if (/\.(ts|mjs|js|json|md|yaml|yml|css|html|txt)$/.test(name)) out.push(p);
  }
  return out;
}
const files = walk(root);

// the owner's private plate names are assembled here so this file does not contain them
const PRIVATE_PLATES = [["01", "clear", "day"], ["02", "overcast"], ["06", "clear", "night"], ["09", "winter", "snow"], ["10", "christmas", "dusk"]].map((p) => p.join("_"));

test("the package has files to scan", () => assert.ok(files.length > 30, `${files.length} files`));

test("no private plate name, no real plate or media id, no URL, no IP address, no credential word", () => {
  for (const f of files) {
    const text = readFileSync(f, "utf8");
    const rel = relative(root, f);
    if (rel.endsWith("noPrivate.test.ts")) continue; // this file holds the patterns themselves
    for (const name of PRIVATE_PLATES) assert.ok(!text.includes(name), `${rel} names a private plate (${name})`);
    assert.doesNotMatch(text, /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/, `${rel}: an IP address`);
    const urls = [...text.matchAll(/https?:\/\/[^\s"'`)]+/g)].map((m) => m[0]).filter((u) => !u.startsWith("http://www.w3.org/2000/svg"));
    assert.deepEqual(urls, [], `${rel}: a URL`);
    assert.doesNotMatch(text, /\b(password|passwd|secret|api[_-]?key|bearer|authsig|long[_-]?lived)\b/i, `${rel}: a credential word`);
    for (const m of text.matchAll(/media-source:\/\/[A-Za-z0-9_./~+%-]+/g)) assert.match(m[0], /example|test-plate|\bplate-[ab]\b/, `${rel}: ${m[0]} is not an obviously synthetic media id`);
    assert.doesNotMatch(text, /[A-Za-z]:[\\/]+(Users|ECCO)\b/, `${rel}: a private local path`);
  }
});

test("entity ids only in the repository form: a device prefix before _ecco_ is the placeholder ecco_clock_dongle", () => {
  for (const f of files) {
    const text = readFileSync(f, "utf8");
    for (const m of text.matchAll(/\b(?:sensor|binary_sensor|button|switch|number|text_sensor|select|input_boolean|input_number|input_datetime|input_text)\.([a-z0-9_]+?)_ecco_[a-z0-9_]+/g)) {
      assert.equal(m[1], "ecco_clock_dongle", `${relative(root, f)}: ${m[0]}`);
    }
  }
});
