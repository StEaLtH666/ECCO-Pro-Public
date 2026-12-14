import { test } from "node:test";
import assert from "node:assert/strict";
import { MAX_EXPIRES_S, isAllowedCall, isAllowedWs } from "../src/guard.ts";

const IDS = ["media-source://media_source/local/example-a"];

test("the shell calls no Home Assistant service, whatever it is asked", () => {
  for (const call of [{ domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_stop_grid_charging" } }, { domain: "script", service: "turn_on" }, null, undefined, "x"]) assert.equal(isAllowedCall(call), false);
});

test("the one websocket message: media_source/resolve_media of a configured id, optional bounded expiry", () => {
  assert.equal(isAllowedWs({ type: "media_source/resolve_media", media_content_id: IDS[0] }, IDS), true);
  assert.equal(isAllowedWs({ type: "media_source/resolve_media", media_content_id: IDS[0], expires: 3600 }, IDS), true);
  assert.equal(isAllowedWs({ type: "media_source/resolve_media", media_content_id: IDS[0], expires: MAX_EXPIRES_S }, IDS), true);
});

test("hand-built bad messages are dropped", () => {
  const bad: unknown[] = [
    { type: "media_source/resolve_media", media_content_id: "media-source://media_source/local/example-other" },
    { type: "media_source/resolve_media" },
    { type: "call_service", domain: "button", service: "press", service_data: {} },
    { type: "media_source/resolve_media", media_content_id: IDS[0], extra: 1 },
    { type: "media_source/resolve_media", media_content_id: IDS[0], expires: 0 },
    { type: "media_source/resolve_media", media_content_id: IDS[0], expires: MAX_EXPIRES_S + 1 },
    { type: "media_source/resolve_media", media_content_id: IDS[0], expires: "3600" },
    { type: "subscribe_events" },
    { type: "recorder/statistics_during_period" },
    null,
    undefined,
    "media_source/resolve_media",
    [],
  ];
  for (const m of bad) assert.equal(isAllowedWs(m, IDS), false, JSON.stringify(m));
  assert.equal(isAllowedWs({ type: "media_source/resolve_media", media_content_id: IDS[0] }, []), false, "no configured id, no call");
});
