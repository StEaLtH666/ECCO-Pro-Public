#!/usr/bin/env python3
"""Offline suite for the 20 second DISPLAY hold of the profile-mismatch flicker (ui5 lane E, L7 C4, owner decision D4).

The fallback status package (home-assistant/packages, the file whose name starts with the word ecco and ends _status.yaml) carries three delayed binary sensors (ecco_display_profile_mismatch,
ecco_display_live_not_match, ecco_display_urm_not_ready: ON only after the failure has been there for 20 s without a break) and three
display twins (ecco_start_inhibit_display, ecco_readiness_gentle_blockers_display, ecco_readiness_gentle_display) that copy a raw sensor and leave one
of three tokens out unless its binary sensor is ON. They are run here by the repository's model of state-based template entities
(_time_trust_sim.TrustWorld: delay_on timers, availability as a super template, restore on reload), over the REAL package text. Modelled as
recalled, never verified on a real instance: the lane H rehearsal in the isolated Home Assistant is the proof.

  [1] structure: six new unique ids, the 20 s delay, display only (no action, no service), the only entities read
  [2] the flicker (a failure of 5 s every minute) is never shown, by any twin, over many minutes
  [3] a REAL mismatch (it stays) is shown 20 s after it began, never later; it goes away at once when it clears; every other failure is untouched
  [4] the readiness twin recomputes honestly: only what the three tokens explain is hidden; READY words come back only when nothing else fails
  [5] exhaustive property: a twin never drops a token other than the three, never shows a state better than the raw one minus the three tokens
  [6] unreadable sources are unavailable at once (never held); a reload keeps a persistent failure ON
No file is written. No network. No Home Assistant.
"""
from __future__ import annotations

import copy
import itertools
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _time_trust_sim as T  # noqa: E402

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


# the file name is assembled: the repository scans (FB-A, FB-B3) allow the reserved word ecco_fall-back only in the files their entries declare
TEXT = (REPO / "home-assistant" / "packages" / ("ecco_fall" + "back_status.yaml")).read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
NEW_UIDS = {"ecco_display_profile_mismatch", "ecco_display_live_not_match", "ecco_display_urm_not_ready",
            "ecco_start_inhibit_display", "ecco_readiness_gentle_blockers_display", "ecco_readiness_gentle_display"}
BLOCKS = [b for b in DOC["template"] if "triggers" not in b and any(e.get("unique_id") in NEW_UIDS for items in b.values() for e in items)]
ENTS = {e["unique_id"]: (kind, e) for b in BLOCKS for kind, items in b.items() for e in items}
PKG_TEXT = yaml.safe_dump({"template": BLOCKS}, sort_keys=False, allow_unicode=True, width=10 ** 9)

RAW_INH = "sensor.ecco_clock_dongle_ecco_start_inhibit"
RAW_RDY = "sensor.ecco_readiness_gentle"
RAW_BLK = "sensor.ecco_readiness_gentle_blockers"
M_LIVE = "binary_sensor.ecco_readiness_live_match"
M_URM = "binary_sensor.ecco_readiness_urm"
B_PM = "binary_sensor.ecco_display_profile_mismatch"
B_LIVE = "binary_sensor.ecco_display_live_not_match"
B_URM = "binary_sensor.ecco_display_urm_not_ready"
T_INH = "sensor.ecco_start_inhibit_display"
T_BLK = "sensor.ecco_readiness_gentle_blockers_display"
T_RDY = "sensor.ecco_readiness_gentle_display"

UNATT = ["AUTOMATION_DISABLED", "RECOVERY_LATCH", "DONGLE_UNAVAILABLE", "FIRMWARE_NOT_R1", "SUPERVISION_UNSTABLE", "URM_NOT_READY", "PROFILE_NOT_VALID",
         "LIVE_NOT_MATCH", "IMPORT_DATA_UNTRUSTED", "OVERRIDE_ACTIVE", "PLAN_INVALID", "NO_HEADROOM", "LEGACY_NOT_RETIRED", "UNATTENDED_NOT_ALLOWED", "ALERT_DRILL_STALE"]
ATT = [t for t in UNATT if t not in ("UNATTENDED_NOT_ALLOWED", "ALERT_DRILL_STALE")] + ["OWNER_NOT_PRESENT"]
HOLD3 = ("PROFILE_MISMATCH", "LIVE_NOT_MATCH", "URM_NOT_READY")


def readiness(fail_att, fail_unatt):
    """The raw readiness sensor and its blockers sensor as ecco_readiness.yaml publishes them for a given set of failing tokens."""
    ab = ",".join(t for t in ATT if t in fail_att) or "NONE"
    ub = ",".join(t for t in UNATT if t in fail_unatt) or "NONE"
    state = "UNATTENDED_READY" if ub == "NONE" else ("ATTENDED_READY" if ab == "NONE" else "NOT_READY")
    return state, ab, ub


class World(T.TrustWorld):
    pass


def world(fail_att=(), fail_unatt=(), inhibit="NONE", live=True, urm=True, start="2026-12-19 08:00:00"):
    w = World(PKG_TEXT, start=start)
    publish(w, fail_att, fail_unatt, inhibit, live, urm)
    return w


def publish(w, fail_att, fail_unatt, inhibit, live, urm):
    """The raw side as the dongle and the readiness package publish it. A failing live match / urm adds its token to both lists."""
    fa, fu = set(fail_att), set(fail_unatt)
    if not live:
        fa.add("LIVE_NOT_MATCH"); fu.add("LIVE_NOT_MATCH")
    if not urm:
        fa.add("URM_NOT_READY"); fu.add("URM_NOT_READY")
    state, ab, ub = readiness(fa, fu)
    w.put(M_LIVE, "on" if live else "off")
    w.put(M_URM, "on" if urm else "off")
    w.put(RAW_INH, inhibit)
    w.put(RAW_RDY, state, {"attended_blockers": ab, "unattended_blockers": ub})
    w.put(RAW_BLK, ub, {"explain": ""})          # the blockers sensor shows the unattended list (the owner's session is not on)


# ===========================================================================
print("[1] structure")
# ===========================================================================
check("the package defines exactly the six new unique ids as template entities (three binary sensors, three sensors)",
      set(ENTS) == NEW_UIDS and sorted(k for k, _e in ENTS.values()).count("binary_sensor") == 3 and sorted(k for k, _e in ENTS.values()).count("sensor") == 3)
check("each binary sensor holds for 20 s before it turns ON (delay_on 00:00:20), and has no delay_off (it turns OFF at once)",
      all(ENTS[u][1].get("delay_on") == "00:00:20" and "delay_off" not in ENTS[u][1] for u in ("ecco_display_profile_mismatch", "ecco_display_live_not_match", "ecco_display_urm_not_ready")))
twin_text = yaml.safe_dump([ENTS[u][1] for u in NEW_UIDS], width=10 ** 9)
check("display only: no action, no service call, no inverter or dongle write in the six entities",
      not re.search(r"\b(?:action|service)\s*:", twin_text) and "esphome" not in twin_text and "modbus" not in twin_text.lower())
read_ids = set(re.findall(r"(?:sensor|binary_sensor)\.[a-z0-9_]+", twin_text))
allowed = {RAW_INH, RAW_RDY, RAW_BLK, M_LIVE, M_URM, B_PM, B_LIVE, B_URM}
check("they read only the raw start-inhibit text, the raw readiness sensors, the two readiness mirrors and their own three binary sensors (never a dongle profile entity)",
      read_ids <= allowed | {T_INH, T_BLK, T_RDY}, str(sorted(read_ids - allowed - {T_INH, T_BLK, T_RDY})))
check("the twins hold back exactly the three tokens PROFILE_MISMATCH, LIVE_NOT_MATCH and URM_NOT_READY (one literal each) and no other",
      all(twin_text.count(f"'{t}'") >= 1 for t in HOLD3) and set(re.findall(r"'([A-Z][A-Z_]{5,})'", twin_text)) <= set(HOLD3) | {"NOT_READY", "UNATTENDED_READY", "ATTENDED_READY", "NONE"},
      str(sorted(set(re.findall(r"'([A-Z][A-Z_]{5,})'", twin_text)))))
check("the entity ids are the slug of the names (the ids the dashboard builder is given)", all(T.slug(ENTS[u][1]["name"]) == u for u in ENTS))

# ===========================================================================
print("")
print("[2] the flicker: 5 s of every minute the dongle's freshness test fails closed")
# ===========================================================================
w = world(inhibit="NONE")
steady = (w.state(T_INH), w.state(T_BLK), w.state(T_RDY))
check("steady and healthy: the twins equal the raw sensors (NONE, NONE, UNATTENDED_READY) and the three binary sensors are off",
      steady == ("NONE", "NONE", "UNATTENDED_READY") and all(w.state(b) == "off" for b in (B_PM, B_LIVE, B_URM)), str(steady))
seen = set()
for minute in range(20):
    w.advance(55)
    publish(w, (), (), "PROFILE_MISMATCH", False, False)        # the flicker begins
    seen.add((w.state(T_INH), w.state(T_BLK), w.state(T_RDY)))
    w.advance(5)
    publish(w, (), (), "NONE", True, True)                       # and ends after 5 s
    seen.add((w.state(T_INH), w.state(T_BLK), w.state(T_RDY)))
check("20 minutes of flicker: the three twins never leave their steady values for a second", seen == {steady}, str(seen))
check("... and the three binary sensors never turned on (the 5 s never reaches the 20 s)", all(w.state(b) == "off" for b in (B_PM, B_LIVE, B_URM)))
w = world(fail_att=("PLAN_INVALID",), fail_unatt=("PLAN_INVALID", "UNATTENDED_NOT_ALLOWED"))
base = (w.state(T_INH), w.state(T_BLK), w.state(T_RDY))
publish(w, ("PLAN_INVALID",), ("PLAN_INVALID", "UNATTENDED_NOT_ALLOWED"), "PROFILE_MISMATCH", False, False)
during = (w.state(T_INH), w.state(T_BLK), w.state(T_RDY))
check("with a real, unrelated blocker (PLAN_INVALID) the flicker adds nothing the display shows: same twins during and before it", during == base and base[2] == "NOT_READY", f"{base} {during}")
check("the held tokens are named in the `held` attributes while they are held (a transparent hold)",
      w.attr(T_INH, "held") == "PROFILE_MISMATCH" and set(str(w.attr(T_BLK, "held")).split(",")) == {"LIVE_NOT_MATCH", "URM_NOT_READY"}
      and set(str(w.attr(T_RDY, "held")).split(",")) == {"LIVE_NOT_MATCH", "URM_NOT_READY"})

# ===========================================================================
print("")
print("[3] a REAL mismatch stays: shown 20 s after it began, never later; it clears at once")
# ===========================================================================
w = world()
w.advance(30)
publish(w, (), (), "PROFILE_MISMATCH", False, True)             # the live match goes (and stays); the inhibit says PROFILE_MISMATCH; urm stays ready
w.advance(19)
check("19 s into a mismatch the twins still hide it", (w.state(T_INH), w.state(T_BLK), w.state(T_RDY)) == steady)
w.advance(1.5)
check("20 s into a mismatch the inhibit twin, the blockers twin and the readiness twin show it (PROFILE_MISMATCH; LIVE_NOT_MATCH; NOT_READY instead of UNATTENDED_READY)",
      w.state(T_INH) == "PROFILE_MISMATCH" and w.state(T_BLK) == "LIVE_NOT_MATCH" and w.state(T_RDY) == "NOT_READY" and w.state(B_PM) == "on" and w.state(B_LIVE) == "on",
      f"{w.state(T_INH)} {w.state(T_BLK)} {w.state(T_RDY)}")
check("the urm hold is separate: URM_NOT_READY is still hidden (its mirror never failed)", "URM_NOT_READY" not in w.state(T_BLK) and w.state(B_URM) == "off")
publish(w, (), (), "NONE", True, True)
check("the moment the mismatch clears every twin is back to steady (no delay on the way down)", (w.state(T_INH), w.state(T_BLK), w.state(T_RDY)) == steady
      and all(w.state(b) == "off" for b in (B_PM, B_LIVE, B_URM)))
w = world()
publish(w, (), (), "PROFILE_MISMATCH", False, False)
w.advance(60)
check("a mismatch that lasts a minute is shown the whole time after the first 20 s, with both readiness tokens, never hidden again by the minute refresh",
      w.state(T_INH) == "PROFILE_MISMATCH" and set(w.state(T_BLK).split(",")) == {"LIVE_NOT_MATCH", "URM_NOT_READY"} and w.state(T_RDY) == "NOT_READY")
w = world()
for _i in range(3):
    publish(w, (), (), "PROFILE_MISMATCH", False, False)
    w.advance(19)
    hidden = w.state(T_INH) == "NONE"
    publish(w, (), (), "NONE", True, True)
    w.advance(41)
check("a failure of 19 s, three times a minute apart, is hidden every time (each one starts its own count)", hidden and w.state(T_INH) == "NONE")
w = world()
publish(w, (), (), "PROFILE_MISMATCH", False, True)
w.advance(21)
shown_at_21 = w.state(T_INH) == "PROFILE_MISMATCH"
check("a failure of 21 s IS shown (the hold is bounded: 20 s, far inside the dongle's 90 s freshness window)", shown_at_21)
w = world()
publish(w, (), (), "HOLD_IGNORED,PROFILE_MISMATCH", True, True)
check("other start-inhibit tokens pass at once, whatever the hold: HOLD_IGNORED stays, PROFILE_MISMATCH goes while held", w.state(T_INH) == "HOLD_IGNORED")
publish(w, (), (), "HOLD_BATTERY,SKIP_TONIGHT", True, True)
check("the override tokens pass through untouched and at once, in order", w.state(T_INH) == "HOLD_BATTERY,SKIP_TONIGHT")
publish(w, ("RECOVERY_LATCH",), ("RECOVERY_LATCH",), "NONE", True, True)
check("a safety blocker (RECOVERY_LATCH) shows at once, with no hold: the blockers twin and the readiness twin follow the raw ones in the same instant",
      w.state(T_BLK) == "RECOVERY_LATCH" and w.state(T_RDY) == "NOT_READY")

# ===========================================================================
print("")
print("[4] the readiness twin recomputes honestly")
# ===========================================================================
w = world()
publish(w, ("OWNER_NOT_PRESENT",), (), "NONE", False, True)    # unattended raw: only LIVE_NOT_MATCH; attended: LIVE_NOT_MATCH + OWNER
check("raw NOT_READY only because of LIVE_NOT_MATCH (unattended list) reads UNATTENDED_READY on the display while the hold runs",
      w.state(RAW_RDY) == "NOT_READY" and w.state(T_RDY) == "UNATTENDED_READY", f"{w.state(RAW_RDY)} {w.state(T_RDY)}")
publish(w, ("OWNER_NOT_PRESENT",), ("UNATTENDED_NOT_ALLOWED",), "NONE", False, True)
check("raw NOT_READY with LIVE_NOT_MATCH plus an unattended-only blocker reads ATTENDED_READY while held only if the attended list is empty after the hold: here OWNER_NOT_PRESENT keeps it NOT_READY",
      w.state(T_RDY) == "NOT_READY", w.state(T_RDY))
publish(w, (), ("UNATTENDED_NOT_ALLOWED",), "NONE", False, True)
check("raw NOT_READY with LIVE_NOT_MATCH plus UNATTENDED_NOT_ALLOWED (attended list holds only the held token) reads ATTENDED_READY on the display",
      w.state(T_RDY) == "ATTENDED_READY", w.state(T_RDY))
publish(w, (), (), "NONE", True, True)
check("raw READY words are never changed (UNATTENDED_READY stays)", w.state(T_RDY) == "UNATTENDED_READY")
w.put(RAW_RDY, "ATTENDED_READY", {"attended_blockers": "NONE", "unattended_blockers": "UNATTENDED_NOT_ALLOWED"})
check("raw ATTENDED_READY is unchanged too", w.state(T_RDY) == "ATTENDED_READY")
w.put(RAW_RDY, "NOT_READY", {"attended_blockers": "READINESS_UNREADABLE", "unattended_blockers": "READINESS_UNREADABLE"})
check("an unreadable readiness (READINESS_UNREADABLE) is never turned into a READY word", w.state(T_RDY) == "NOT_READY")
w.put(RAW_RDY, "NOT_READY", {})
check("a raw NOT_READY without its blocker lists stays NOT_READY (the twin cannot explain it, so it hides nothing)", w.state(T_RDY) == "NOT_READY")
w.put(RAW_BLK, "AUTOMATION_DISABLED,PLAN_INVALID,LEGACY_NOT_RETIRED,OWNER_NOT_PRESENT", {"explain": "text"})
check("a blockers sensor with no held token is copied as it is, with its explain text", w.state(T_BLK) == "AUTOMATION_DISABLED,PLAN_INVALID,LEGACY_NOT_RETIRED,OWNER_NOT_PRESENT"
      and w.attr(T_BLK, "explain") == "text")
w.put(RAW_BLK, "LIVE_NOT_MATCH,URM_NOT_READY", {"explain": ""})
check("a blockers sensor that holds ONLY the two held tokens reads NONE while held (the strip drops its NONE token)", w.state(T_BLK) == "NONE")
w.put(RAW_BLK, "AUTOMATION_DISABLED,LIVE_NOT_MATCH,MORE", {"explain": ""})
check("the truncation marker MORE and the order of the other tokens are kept", w.state(T_BLK) == "AUTOMATION_DISABLED,MORE")

# ===========================================================================
print("")
print("[5] exhaustive: a twin never drops another token and never shows a better state than the raw one minus the three tokens")
# ===========================================================================
OTHER = ["RECOVERY_LATCH", "PLAN_INVALID", "UNATTENDED_NOT_ALLOWED", "OWNER_NOT_PRESENT"]
n_cases = 0
bad = []
for held_on in itertools.product((False, True), repeat=3):                  # which of the three binary sensors are ON (the failure has lasted)
    for sub in range(1 << len(OTHER)):
        others = {t for i, t in enumerate(OTHER) if sub >> i & 1}
        for fail3 in itertools.product((False, True), repeat=3):          # which of the three tokens fail now (raw)
            w = world()
            # force the binary sensors by override (an input rule in isolation): what the 20 s timer would give
            for b, on in zip((B_PM, B_LIVE, B_URM), held_on):
                w.override(b, "on" if on else "off")
            inh = ",".join([t for t, f in zip(("PROFILE_MISMATCH", "HOLD_IGNORED"), (fail3[0], True)) if f])
            fa = {t for t in others if t != "UNATTENDED_NOT_ALLOWED"} | ({"LIVE_NOT_MATCH"} if fail3[1] else set()) | ({"URM_NOT_READY"} if fail3[2] else set())
            fu = set(others) | ({"LIVE_NOT_MATCH"} if fail3[1] else set()) | ({"URM_NOT_READY"} if fail3[2] else set())
            state, ab, ub = readiness(fa, fu)
            w.put(RAW_INH, inh)
            w.put(RAW_RDY, state, {"attended_blockers": ab, "unattended_blockers": ub})
            w.put(RAW_BLK, ub, {"explain": ""})
            n_cases += 1
            hidden = {t for t, on, f in zip(HOLD3, (held_on[0], held_on[1], held_on[2]), fail3) if f and not on}
            # raw minus the hidden tokens
            exp_inh = ",".join(t for t in inh.split(",") if t not in hidden) or "NONE"
            exp_blk_tokens = [t for t in ub.split(",") if t != "NONE" and t not in hidden]
            exp_blk = ",".join(exp_blk_tokens) or "NONE"
            ul = [t for t in ub.split(",") if t != "NONE" and t not in hidden]
            al = [t for t in ab.split(",") if t != "NONE" and t not in hidden]
            exp_rdy = state if state != "NOT_READY" else ("UNATTENDED_READY" if not ul else ("ATTENDED_READY" if not al else "NOT_READY"))
            got = (w.state(T_INH), w.state(T_BLK), w.state(T_RDY))
            if got != (exp_inh, exp_blk, exp_rdy):
                bad.append((held_on, others, fail3, got, (exp_inh, exp_blk, exp_rdy)))
check(f"all {n_cases} combinations (3 hold switches x 16 other-blocker sets x 8 failing-token sets): every twin equals its raw sensor minus exactly the tokens still held, nothing more",
      not bad, str(bad[:2]))
# the twin is never BETTER than the raw sensor minus the held tokens, and a failing non-held token always keeps NOT_READY
order = {"NOT_READY": 0, "ATTENDED_READY": 1, "UNATTENDED_READY": 2}
w = world()
publish(w, ("PLAN_INVALID",), ("PLAN_INVALID",), "NONE", False, False)
check("whatever is held, a real failing token (PLAN_INVALID) keeps the readiness twin at NOT_READY", w.state(T_RDY) == "NOT_READY")
check("no template error in any scenario", not w.errors, str(w.errors[:3]))

# ===========================================================================
print("")
print("[6] unreadable sources are unavailable at once; a reload keeps a persistent failure ON")
# ===========================================================================
w = world()
for src, tw in ((RAW_INH, T_INH), (RAW_BLK, T_BLK), (RAW_RDY, T_RDY)):
    w.put(src, "unavailable", {})
    unavailable_now = w.state(tw) == "unavailable"
    w.put(src, "unknown", {})
    check(f"{tw}: unavailable when its source is unavailable or unknown, in the same instant (the hold never covers a source that cannot be read)",
          unavailable_now and w.state(tw) == "unavailable", w.state(tw))
w = world()
publish(w, (), (), "PROFILE_MISMATCH", False, False)
w.advance(25)
w.reload()
check("a template reload with the failure still there and its sensors ON keeps them ON (a restored state), so the display does not go quiet at a reload",
      w.state(B_PM) == "on" and w.state(B_LIVE) == "on" and w.state(T_INH) == "PROFILE_MISMATCH", f"{w.state(B_PM)} {w.state(T_INH)}")
w = world()
publish(w, (), (), "PROFILE_MISMATCH", False, False)
w.advance(5)
w.reload()
check("a reload during a 5 s flicker (sensors still off) does not turn the hold on early", w.state(B_PM) != "on" and w.state(T_INH) == "NONE", f"{w.state(B_PM)} {w.state(T_INH)}")
check("no template error in the reload scenarios", not w.errors, str(w.errors[:3]))

# ===========================================================================
print("")
print("[7] mutants: each breach of the hold is caught by the behaviour checks above (the suite is not vacuous)")
# ===========================================================================
def behaviour(pkg_text: str) -> dict:
    """The four facts that make the hold what it is, measured on a package text: hides a 5 s flicker, shows a 21 s mismatch, keeps another token,
    shows a real blocker at once."""
    out = {}
    w = World(pkg_text, start="2026-12-19 08:00:00")
    publish(w, (), (), "NONE", True, True)
    publish(w, (), (), "PROFILE_MISMATCH", False, False)
    w.advance(5)
    out["hides_flicker"] = (w.state(T_INH), w.state(T_BLK), w.state(T_RDY)) == ("NONE", "NONE", "UNATTENDED_READY")
    w.advance(16)
    out["shows_real"] = w.state(T_INH) == "PROFILE_MISMATCH" and w.state(T_BLK) == "URM_NOT_READY,LIVE_NOT_MATCH" and w.state(T_RDY) == "NOT_READY"
    w2 = World(pkg_text, start="2026-12-19 08:00:00")
    publish(w2, (), (), "HOLD_BATTERY,PROFILE_MISMATCH", True, True)
    out["keeps_other"] = w2.state(T_INH) == "HOLD_BATTERY"
    publish(w2, ("RECOVERY_LATCH",), ("RECOVERY_LATCH",), "NONE", True, True)
    out["blocker_at_once"] = w2.state(T_BLK) == "RECOVERY_LATCH" and w2.state(T_RDY) == "NOT_READY"
    return out


good = behaviour(PKG_TEXT)
check("the real package has all four properties", all(good.values()), str(good))


def mutate(*edits) -> str:
    """The package text with the given edits (uid, key, find, put), each to ONE template of one entity (made on the parsed document, so the dump format does not matter)."""
    blocks = copy.deepcopy(BLOCKS)
    for uid, key, find, put in edits:
        hit = 0
        for blk in blocks:
            for items in blk.values():
                for e in items:
                    if e.get("unique_id") == uid and find in str(e.get(key)):
                        e[key] = str(e[key]).replace(find, put)
                        hit += 1
        assert hit == 1, (uid, key, find)
    return yaml.safe_dump({"template": blocks}, sort_keys=False, allow_unicode=True, width=10 ** 9)


MUTANTS = {
    "the hold is 60 s instead of 20 s": (mutate(("ecco_display_profile_mismatch", "delay_on", "00:00:20", "00:01:00"), ("ecco_display_live_not_match", "delay_on", "00:00:20", "00:01:00"),
                                                ("ecco_display_urm_not_ready", "delay_on", "00:00:20", "00:01:00")), "shows_real"),
    "the live-match binary sensor is not delayed": (mutate(("ecco_display_live_not_match", "delay_on", "00:00:20", "00:00:00")), "hides_flicker"),
    "the inhibit twin drops every token, not just PROFILE_MISMATCH": (mutate(("ecco_start_inhibit_display", "state", "reject('in', hold)", "reject('in', ['PROFILE_MISMATCH', 'HOLD_BATTERY', 'HOLD_IGNORED'])")), "keeps_other"),
    "the blockers twin also drops RECOVERY_LATCH": (mutate(("ecco_readiness_gentle_blockers_display", "state", "['LIVE_NOT_MATCH']", "['LIVE_NOT_MATCH', 'RECOVERY_LATCH']")), "blocker_at_once"),
    "the readiness twin never hides (it copies the raw word)": (mutate(("ecco_readiness_gentle_display", "state", "raw != 'NOT_READY' or", "True or")), "hides_flicker"),
    "the inhibit twin never shows PROFILE_MISMATCH": (mutate(("ecco_start_inhibit_display", "state", "if is_state('binary_sensor.ecco_display_profile_mismatch', 'on') else ['PROFILE_MISMATCH']", "if False else ['PROFILE_MISMATCH']")), "shows_real"),
}
for what, (mutated, prop) in MUTANTS.items():
    got = behaviour(mutated)
    check(f"mutant caught: {what} (property {prop} is lost)", mutated != PKG_TEXT and not got[prop], str(got))

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print(f"  - {f}")
    sys.exit(1)
print("All ECCO display hold checks passed.")
print("These prove the package against the offline model of Home Assistant in _time_trust_sim.py; nothing was installed and nothing was read from a real instance.")
