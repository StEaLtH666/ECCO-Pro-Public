"""suite_scripts_r2: sections added in round 2 of lane H2 (the final integrated head, dev/v1-rc 419a49e). SIMULATED evidence only.

fallback   the fallback profile wrappers beyond SAVE and INVALIDATE (REPLACE CORRUPT, the generation high water) against the simulated dongle's SAVE gate
           (oracle: firmware/include/ecco_fallback_save.h G7 and save_requires_replace_phrase; the header of ecco_fallback_profile_actions.yaml)
fpreduce   the guarded Free Power start with a request that does not fit the import headroom: the firmware lane's reduce-to-headroom (FW2, owner direction 5) seen through the
           real script integration (oracle: FIXES_fw2.md golden vectors, reproduced by tests/test_dongle_fw2.py)
"""
from __future__ import annotations

import json
import time

from .lab import dz
from .scriptlib import Sx


def _review_arm(x: Sx) -> str:
    """Review the current configuration, then arm the fallback profile arm (a human does both on the card); returns the candidate id."""
    lab = x.lab
    lab.call("button", "press", {"entity_id": dz("button", "ecco_fallback_profile_review_current_configuration")})
    time.sleep(1.8)
    lab.call("switch", "turn_on", {"entity_id": dz("switch", "ecco_recovery_arm")})
    time.sleep(1.2)
    return lab.state(dz("sensor", "ecco_fallback_profile_review_id")) or ""


def s_fallback(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("10 the fallback profile wrappers beyond SAVE and INVALIDATE: REPLACE CORRUPT and the generation high water (oracle: ecco_fallback_save.h G7, the header of ecco_fallback_profile_actions.yaml)")
    RES = dz("sensor", "ecco_fallback_profile_last_action_result")
    STATE = dz("sensor", "ecco_fallback_profile_state")
    HW = "sensor.ecco_fallback_generation_high_water"

    def gen() -> int:
        v = (lab.state(dz("sensor", "ecco_fallback_profile_version")) or "").split("g=")
        return int(v[1]) if len(v) > 1 and v[1].isdigit() else 0

    # 1 a damaged profile: the plain SAVE phrase is refused, the REPLACE CORRUPT wrapper replaces it
    x.reset_world()
    time.sleep(1.5)
    g_before = int(float(lab.state(HW) or 0))
    lab.engine(profile_state="CORRUPT")
    time.sleep(2.5)
    rec.check("fb.corrupt.state", "the simulated dongle reports the stored profile CORRUPT", lab.state(STATE) == "CORRUPT", lab.state(STATE))
    rid = _review_arm(x)
    lab.clear_logs()
    lab.run_script("ecco_fallback_profile_save")
    time.sleep(0.5)
    txt = lab.state(RES) or ""
    rec.check("fb.corrupt.plain", "a CORRUPT profile: the plain Save wrapper is refused 'confirmation phrase mismatch' and the refusal names the REPLACE CORRUPT phrase",
              txt.startswith("SAVE REFUSED - confirmation phrase mismatch") and "REPLACE CORRUPT" in txt and lab.state(STATE) == "CORRUPT", txt[:140], "oracle: ecco_fallback_save.h G7")
    cs = [e for e in lab.commands(300) if str(e.get("kind")) == "service:fallback_profile_execute"]
    rec.check("fb.corrupt.plain.call", "the Save wrapper called fallback_profile_execute ONCE with action SAVE and the phrase 'SAVE <review id>'", len(cs) == 1 and (cs[0].get("data") or {}).get("confirmation") == f"SAVE {rid}", [e.get("data") for e in cs][:2], "oracle: header")
    lab.clear_logs()
    lab.run_script("ecco_fallback_profile_replace_corrupt")
    time.sleep(0.5)
    txt = lab.state(RES) or ""
    cs = [e for e in lab.commands(300) if str(e.get("kind")) == "service:fallback_profile_execute"]
    rec.check("fb.corrupt.replace", "the Replace Damaged Profile wrapper sends SAVE with 'SAVE <id> REPLACE CORRUPT': the damaged profile is replaced, a new generation is committed, the arm is consumed",
              txt.startswith("SAVED - generation") and lab.state(STATE) == "VALID" and gen() == g_before + 1 and lab.state(dz("switch", "ecco_recovery_arm")) == "off" and len(cs) == 1 and (cs[0].get("data") or {}).get("confirmation") == f"SAVE {rid} REPLACE CORRUPT",
              (txt[:80], lab.state(STATE), g_before, gen()), "oracle: ecco_fallback_save.h G7")
    # 2 a healthy profile: the REPLACE CORRUPT phrase is not accepted
    x.reset_world()
    rid = _review_arm(x)
    lab.run_script("ecco_fallback_profile_replace_corrupt")
    time.sleep(0.5)
    txt = lab.state(RES) or ""
    rec.check("fb.valid.replace", "a VALID profile: the Replace Damaged Profile wrapper is refused 'confirmation phrase mismatch' (the plain phrase is expected) and nothing is saved",
              txt.startswith("SAVE REFUSED - confirmation phrase mismatch") and f"(expected 'SAVE {rid}')" in txt and lab.state(STATE) == "VALID", txt[:140], "oracle: ecco_fallback_save.h G7")
    lab.call("switch", "turn_off", {"entity_id": dz("switch", "ecco_recovery_arm")})
    # 3 no review, no save
    x.reset_world()
    lab.run_script("ecco_fallback_profile_save")
    time.sleep(0.5)
    rec.check("fb.noreview", "Save with no review in force is refused (no saveable candidate or the arm is not on); nothing is saved", (lab.state(RES) or "").startswith("SAVE REFUSED - "), (lab.state(RES) or "")[:120], "oracle: ecco_fallback_save.h G2/G3")
    # 4 invalidate: with the arm on the valid profile is marked, a second call finds nothing to invalidate
    x.reset_world()
    lab.call("switch", "turn_on", {"entity_id": dz("switch", "ecco_recovery_arm")})
    time.sleep(1.0)
    lab.run_script("ecco_fallback_profile_invalidate")
    time.sleep(0.5)
    rec.check("fb.invalidate", "the Invalidate wrapper marks the VALID profile INVALIDATED and consumes the arm", (lab.state(RES) or "").startswith("INVALIDATED") and lab.wait_state(STATE, "INVALIDATED", 6.0) and lab.state(dz("binary_sensor", "ecco_fallback_profile_valid")) == "off",
              (lab.state(RES), lab.state(STATE)), "oracle: header")
    lab.call("switch", "turn_on", {"entity_id": dz("switch", "ecco_recovery_arm")})
    time.sleep(1.0)
    lab.run_script("ecco_fallback_profile_invalidate")
    time.sleep(0.5)
    rec.check("fb.invalidate.again", "an Invalidate when no valid saved profile remains is refused", (lab.state(RES) or "").startswith("INVALIDATE REFUSED - "), (lab.state(RES) or "")[:120], "oracle: header")
    lab.call("switch", "turn_off", {"entity_id": dz("switch", "ecco_recovery_arm")})
    # 5 the generation high water: it rises with the device generation, never falls by itself, falls only through the operator script
    x.reset_world()
    time.sleep(2.0)
    hw0 = int(float(lab.state(HW) or 0))
    g_now = gen()
    rid = _review_arm(x)
    lab.run_script("ecco_fallback_profile_save")
    time.sleep(1.0)
    hw1 = int(float(lab.state(HW) or 0))
    rec.check("fb.hw.rise", "after a Save the generation high water has risen to the new generation (detection only)", hw1 == gen() and gen() == g_now + 1 and hw1 >= hw0, (hw0, hw1, gen()), "oracle: ecco_fallback_status.yaml")
    lab.sim("load_scenario", name="profile_missing")
    time.sleep(3.0)
    hw2 = int(float(lab.state(HW) or 0))
    sc = lab.state("sensor.ecco_fallback_status_code") or ""
    rec.note(f"after the profile went missing (rolled back): state {lab.state(STATE)}, high water {hw2}, ecco_fallback_status_code {sc[:120]!r}")
    rec.check("fb.hw.stays", "when the stored profile disappears the high water does NOT fall by itself", hw2 == hw1 and hw1 > 0, (hw1, hw2), "oracle: ecco_fallback_status.yaml")
    lab.run_script("ecco_fallback_reset_high_water")
    time.sleep(1.5)
    hw3 = int(float(lab.state(HW) or -1))
    rec.check("fb.hw.reset", "the operator reset script re-baselines the high water to the device's own generation (0 with no profile)", hw3 == 0, (hw2, hw3), "oracle: ecco_fallback_status.yaml")
    x.reset_world()


def s_fpreduce(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("11 script.ecco_free_power_start_guarded when the request does not fit the import headroom: the firmware REDUCES it (FW2, owner direction 5; round 4 FW4-04 / FW4-05: the larger of slot power and AC draw, 1,000 W more room for a reduced grant; oracle FIXES_fw4.md, CONTRACT_TEXT_PATCH_fw4.md section 2)")
    from . import suite_scripts_more as more

    LAST = "input_text.ecco_plan_last_result"
    ACTIVE = dz("binary_sensor", "free_power_active")
    STAT = dz("sensor", "free_power_status")
    LIM = "sensor.ecco_config_maximum_grid_charge_power"
    rows = []
    # the vectors are for the simulated dongle's battery voltage of 52.4 V (the HA script reads it); changed deliberately from the FW2 ones (2501 W: 7900 W, 9000 W: 1500 W) by FW4-04 / FW4-05, computed with the same rule as
    # tools/ha_iso/tests/test_dongle_fw4.py (est + max(P, AC(round(P / 52.4))) + 500 W + 1,000 W <= 11,000 W: FW5-05, every grant keeps the room of a reduced grant; these vectors are reduced or refused ones and did not change)
    for house, ask, want_w in ((450, 3000, 3000), (2501, 8000, 6800), (5000, 8000, 4400), (9000, 8000, 0), (9800, 3000, 0)):
        more._plan_world(x, more.BASE_POLICY, 5)
        lab.engine(house_w=house)
        time.sleep(4.0)
        lab.clear_logs()
        r = lab.run_script("ecco_free_power_start_guarded", {"power_w": ask, "duration_minutes": 30})
        time.sleep(1.5)
        res = lab.state(LAST) or ""
        lab.wait_for(lambda: lab.state(ACTIVE) == "on", 12)
        on = lab.state(ACTIVE) == "on"
        st = lab.state(STAT) or ""
        pressed = len(x.last_press("start_free_power_charge_now"))
        rows.append((house, ask, res[:70], st[:120], on, pressed))
        if want_w == 0:
            rec.check(f"fpr.{house}", f"house {house} W, {ask} W asked: no room even for 1,000 W: refused by the firmware (R_START_NO_HEADROOM) or by the HA gate, nothing active", not on, (res[:90], st[:90]), "oracle: FIXES_fw4.md (a) 8431 W refused at 51.2 V: the floor of 1,000 W needs room for the 1,000 W allowance")
        elif want_w == ask:
            rec.check(f"fpr.{house}", f"house {house} W, {ask} W asked: started as asked, the status does not say REDUCED", on and "REDUCED" not in st, (res[:90], st[:120]), "oracle: FIXES_fw4.md (a) as asked up to the headroom")
        else:
            rec.check(f"fpr.{house}", f"house {house} W, {ask} W asked: started REDUCED to {want_w} W of {ask} W (the status says so; the HA gate may refuse first)",
                      (on and f"REDUCED to {want_w}W (requested {ask}W)" in st) or (not on and bool(res)), (res[:90], st[:140]), "oracle: FIXES_fw4.md (a) golden vectors (battery 52.4 V of the simulated dongle)")
        lab.try_call("button", "press", {"entity_id": "button.ecco_clock_dongle_end_free_power_restore_now"})
        time.sleep(5.0)
    rec.note("rows (house W, asked W, HA result, dongle status, active, presses): " + json.dumps(rows))
    more._plan_world(x, more.BASE_POLICY, 5)
    lab.engine(house_w=450)
    x.reset_world()


def _editor_apply(x: Sx, slot: int, setting: str, value, timeout: float = 420.0) -> dict:
    """The real owner flow of the TOU editor: acknowledge any old lock, review (writes nothing), then Apply with the exact confirmation phrase the review printed. Returns what happened."""
    lab = x.lab
    LASTR = "input_text.ecco_cfg_edit_last_result"
    lab.run_script("ecco_cfg_acknowledge_edit_review", {"confirmation": "I HAVE CHECKED THE TOU SLOTS"})
    lab.clear_logs()
    lab.run_script("ecco_cfg_review_tou_slot_setting", {"slot": slot, "setting": setting, "value": value})
    rv = lab.state(LASTR) or ""
    out = {"review": rv, "result": "", "fw": "", "applied": False, "secs": 0.0, "cmds": []}
    if "confirm with: " not in rv:
        return out
    phrase = rv.split("confirm with: ", 1)[1]
    t0 = time.time()
    lab.turn_on_script("ecco_cfg_apply_tou_slot_setting", {"confirmation": phrase})
    lab.wait_state("script.ecco_cfg_apply_tou_slot_setting", "off", timeout)
    out["secs"] = round(time.time() - t0, 1)
    out["result"] = lab.state(LASTR) or ""
    out["fw"] = lab.state(dz("sensor", "manual_configuration_last_result")) or ""
    out["cmds"] = [e for e in lab.commands(300) if e.get("kind") in ("number", "select", "press", "switch")]
    return out


def s_editor(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("12 the TOU editor end to end through the real script integration: review, confirmation phrase, apply; and the firmware's new guard (FW2, WS-02) on a running Grid slot (oracle: the package header; FIXES_fw2.md (b))")
    x.reset_world()
    lab.engine(time_pub_s=60, house_w=450)          # the firmware's own 60 s clock period: the editor looks for a quiet Modbus window clear of the inverter clock read
    time.sleep(5.0)
    soc = lambda n: lab.state(dz("sensor", f"ecco_timezone{n}_soc"))      # noqa: E731
    applies = lambda o: [c for c in o["cmds"] if c.get("kind") == "press" and str((c.get("data") or {}).get("key", "")).startswith("apply_manual_slot_")]      # noqa: E731
    # 1 a slot that does not run now: free (slot 3 at the night clock)
    o = _editor_apply(x, 3, "target_soc", 20)
    rec.check("ed.review", "a valid review of slot 3 target SOC 5 -> 20 writes nothing and prints the confirmation phrase", o["review"].startswith("REVIEWED - slot 3 target SOC (register 270) 5 % -> 20 %; confirm with: SET SLOT 3 TARGET SOC 20 REVIEW "), o["review"][:120], "oracle: the package header")
    rec.check("ed.apply", "the apply stages one value, arms, presses Apply ONCE and ends APPLIED AND VERIFIED (firmware readback and an independent later read agree); the arm ends off", o["result"].startswith("APPLIED AND VERIFIED - slot 3 target SOC 5 % -> 20 %") and soc(3) == "20" and len(applies(o)) == 1
              and lab.state(dz("switch", "manual_configuration_write_enable")) == "off", (o["result"][:100], soc(3), len(applies(o))), "oracle: the package header")
    rec.note(f"the apply took {o['secs']} s (waits for a fresh read, an inverter clock read and two telemetry completions)")
    # 2 the running Grid slot (slot 1 runs at 02:30 with the Grid bit): a LOWERING is free
    o = _editor_apply(x, 1, "target_soc", 60)
    rec.check("ed.lower", "a LOWERING of the running Grid slot's target (100 -> 60) is applied (free)", o["result"].startswith("APPLIED AND VERIFIED - slot 1 target SOC 100 % -> 60 %") and soc(1) == "60", (o["result"][:110], soc(1)), "oracle: FIXES_fw2.md (b)")
    # 3 a RAISE of the running Grid slot at a 4 kW house import: the firmware refuses, nothing is written, the editor says so
    lab.engine(house_w=4000)
    time.sleep(4.0)
    o = _editor_apply(x, 1, "target_soc", 100)
    rec.check("ed.guard.fw", "the simulated dongle refuses the raise of the running Grid slot's target at 4,000 W with the firmware's guard text (WS-02)", o["fw"].startswith("REJECTED - raises grid charging on a running slot (no import headroom); nothing written."), o["fw"][:140], "oracle: r1_editor_hold_text")
    rec.check("ed.guard.nowrite", "nothing was written: the live target stays 60, the apply was pressed ONCE, the arm is off", soc(1) == "60" and len(applies(o)) == 1 and lab.state(dz("switch", "manual_configuration_write_enable")) == "off", (soc(1), len(applies(o))), "oracle: FIXES_fw2.md (b)")
    rec.check("ed.guard.ha", "the editor reports the refusal as FAILED with the firmware text and 'nothing written' and does NOT lock further edits", o["result"].startswith("FAILED - the firmware refused the Apply (REJECTED - raises grid charging on a running slot") and "nothing written" in o["result"]
              and lab.state("input_boolean.ecco_cfg_edit_review_required") == "off", (o["result"][:200], lab.state("input_boolean.ecco_cfg_edit_review_required")), "oracle: the package header")
    cut = "guarded start" not in o["result"]   # part F, ED-01: the firmware text is at most 119 characters now, so the editor keeps all of it
    rec.note(f"MEASURED text the owner reads: {o['result'][:250]!r}")
    if cut:
        rec.defect("H2-ED-01", "MINOR", "COMMISSION", "The TOU editor copies only the first 120 characters of the firmware's refusal into its own result (fw_result[:120] in ecco_tou_target_soc_edit.yaml), and the new guard text of the firmware (r1_editor_hold_text, up to 200 characters) is longer: the owner reads '... nothing written. Edit it when' and never sees the useful half 'it is not running, or use the guarded Gentle or Free Power start'. Nothing unsafe: the refusal, the reason and 'nothing written' are in the first half. A longer cut does not fit the 255 character helper together with the editor's own words; a design choice of the package owner.",
                   "scripts suite section editor, check ed.guard.ha (MEASURED text above)")
    # 4 the same raise at a house import that fits: allowed, applied, and the 10 minute post-raise watch starts
    lab.engine(house_w=450)
    time.sleep(4.0)
    o = _editor_apply(x, 1, "target_soc", 100)
    watch = lab.state(dz("binary_sensor", "ecco_post_raise_watch"))
    rec.check("ed.allowed", "the same raise at a 450 W house import is allowed and applied (the safe-release gate passes it)", o["result"].startswith("APPLIED AND VERIFIED - slot 1 target SOC 60 % -> 100 %") and soc(1) == "100", (o["result"][:110], soc(1)), "oracle: FIXES_fw2.md (b)")
    rec.check("ed.watch", "an allowed raise on a running Grid slot starts the 10 minute post-raise watch (r1_editor_commit)", watch == "on", watch, "oracle: FIXES_fw2.md (b)")
    x.reset_world()
