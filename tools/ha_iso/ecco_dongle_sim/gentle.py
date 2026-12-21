"""The Gentle charge lease of the simulated dongle: plan hand-over (SV-004), START, the lease, the plan evaluation. A port of the observable parts of the firmware's
gentle_charge_set_plan action and gentle_charge_start script, driven by registry/gentle_charge_model.py (plan_check, start_check, check_request).

THE ORDER OF EVENTS (the firmware, [CODE]):
  1. gentle_charge_set_plan only STORES a plan (after plan_check) and acknowledges it (feat=GENTLE_PLAN). It opens nothing and writes nothing.
  2. START (the button, after the arm gentle_charge_write_enable, within the 60 s arm window) runs start_check and the R1 start check; accepted: the lease is ACTIVE and HOLDS the
     original current ("ACTIVE - VERIFIED OK; holding <A> A", nothing is written to the inverter); refused: "REJECTED - <reason>" and, for the R1 inhibits, the acknowledgement
     feat=GENTLE_START.
  3. each later plan hand-over on an ACTIVE lease is evaluated by check_request (slew, dwell, change budget, floor, ceiling, taper ...); an accepted request is written to register 230.
[ASSUMED]: the first request after START is not held by the dwell timer; the reg210 value (185 A); the exact last-reason text.
"""
from __future__ import annotations

from ._models import F, G, GM, K, S, U

ARM_WINDOW_S = 60          # [CODE ecco_gentle_arm_window_ms: "60000"]


def rc_name(code: int) -> str:
    """[CODE r1_reason_name] NONE, the R1 names for the R1 range, R_<n> for the older Gentle codes."""
    if code == 0:
        return "NONE"
    if K.kReasonFirstR1 <= code <= K.kReasonMaxR1:
        return K.reason_name_r1(code)
    return f"R_{code}"


class GentleMixin:
    def gentle_reset(self) -> None:
        self.plan = None                  # the stored plan: seq, target, aim, window_end, ceiling_a, floor_a, request, import_w, t
        self.gentle_arm_since = None
        self.lease_state_note = ""

    # -- the plan ---------------------------------------------------------------------------------------------------------------
    def plan_age_s(self) -> int:
        return GM.kNever if self.plan is None else int(self.clock() - self.plan["t"])

    def set_plan(self, d: dict) -> dict:
        try:
            seq, target = int(d["plan_seq"]), int(d["target_soc"])
            aim, wend = int(d["aim_epoch"]), int(d["window_end_epoch"])
            ceil_a, floor_a, req_a = int(d["ceiling_a"]), int(d["floor_a"]), int(d["request_current_a"])
            imp_w = int(d.get("import_ceiling_w", 0))
        except (KeyError, ValueError, TypeError):
            return self._plan_ack(0, False, GM.R_PLAN_BAD_LIMITS, {"ok": False, "why": "invalid plan"})
        tt = bool(self.ntp_synced and self.clock_trusted)
        reason = GM.R_ACCEPT
        if seq < 0:
            reason = GM.R_PLAN_SEQ
        elif target < 0 or target > 255:
            reason = GM.R_PLAN_BAD_TARGET
        elif aim < 0 or wend < 0:
            reason = GM.R_PLAN_BAD_TIME
        elif min(ceil_a, floor_a, req_a) < 0 or max(ceil_a, floor_a, req_a) > 65535:
            reason = GM.R_PLAN_BAD_LIMITS
        elif imp_w < 0:
            reason = GM.R_PLAN_BAD_IMPORT
        elif U.urm_latch(self.urm):
            reason = G.R_F4_LATCHED                         # [CODE round 2, WS-10 / contract FW-021] a terminated lease takes no plan input: refused while the recovery latch is set
        if reason == GM.R_ACCEPT:
            p = GM.PlanIn(target_soc=target, aim_epoch=aim, window_end_epoch=wend, ceiling_a=ceil_a, floor_a=floor_a, request_a=req_a, seq=seq, import_ceiling_w=imp_w,
                          time_trusted=tt, now_epoch=self.epoch() if tt else 0, last_seq=self.plan["seq"] if self.plan else 0,
                          latched_window_end=self.lease["window_end"] if self.lease else 0)
            reason = GM.plan_check(p)
        if reason != GM.R_ACCEPT:
            if reason == G.R_F4_LATCHED:        # [CODE round 2] the ack names R_F4_LATCHED; the note carries R_NOT_ACTIVE with the latch text
                self.gentle_last_reason = (f"{GM.reason_name(GM.R_NOT_ACTIVE)}: plan refused (R_F4_LATCHED): the recovery latch is set; the previous plan stays in force and keeps ageing")
            else:
                self.gentle_last_reason = f"{GM.reason_name(reason)}: plan refused; the previous plan stays in force and keeps ageing"
            return self._plan_ack(seq, False, reason, {"ok": False, "rc": rc_name(reason), "why": GM.reason_name(reason) if reason < 90 else rc_name(reason)})
        self.plan = {"seq": seq, "target": target, "aim": aim, "window_end": wend, "ceiling_a": ceil_a, "floor_a": floor_a, "request": req_a, "import_w": imp_w, "t": self.clock()}
        out = {"ok": True, "stored": True}
        self._plan_ack(seq, True, GM.R_ACCEPT, out)
        if self.lease is not None and not self.lease_end_pending:
            out["evaluation"] = self.lease_evaluate_plan()
        return out

    def _plan_ack(self, seq: int, accepted: bool, reason: int, out: dict) -> dict:
        self.ack_text = f"seq={max(seq, 0)};feat=GENTLE_PLAN;res={'ACCEPTED' if accepted else 'REFUSED'};rc={rc_name(0 if accepted else reason)};up={self.up_ms() // 1000}"
        self.counters["gate_allowed" if accepted else "gate_held"] += 0     # the plan ack is not a gate decision
        return out

    # -- START -------------------------------------------------------------------------------------------------------------------
    def gentle_arm_ok(self) -> bool:
        if self.get("gentle_charge_write_enable") != "on":
            return False
        return self.gentle_arm_since is not None and self.clock() - self.gentle_arm_since <= ARM_WINDOW_S

    def gentle_start(self) -> dict:
        armed = self.gentle_arm_ok()
        if self.get("gentle_charge_write_enable") == "on":
            self.set("gentle_charge_write_enable", "off")         # [CODE] the arm is consumed by the press, accepted or not
        self.gentle_arm_since = None
        busy = self.legacy_open() or self.rtc_correction or not self.bus_free
        if not armed or busy:
            reason = GM.R_START_NOT_ARMED if not armed else GM.R_BUS_BUSY
            tail = " - turn on Gentle Charge Write Enable first" if not armed else " - another inverter operation or write is active"
            self.gentle_note(f"REJECTED - {GM.reason_name(reason)}{tail}")
            self.gentle_last_reason = f"{GM.reason_name(reason)}: START refused"
            self._publish()
            return {"ok": False, "rc": rc_name(reason), "effect": "refused"}
        warn = self.get("ecco_inverter_warning") == "00000000"
        fault = self.get("ecco_inverter_fault") == "0000000000000000"
        volts = self.get("ecco_battery_voltage")
        tele = bool(self.telemetry_online and self.config_online and self.get("ecco_battery_soc") is not None and volts is not None and 40.0 <= float(volts) <= 65.0)
        other = self.fp_active or self.dump_active or self.fp["snap"] is not None or self.dp["snap"] is not None or self.rtc_correction
        owed = self.lease is not None or self.lease_end_pending
        s = GM.StartIn(armed=True, other_lease_or_owed=bool(other), gentle_restore_owed=bool(owed), time_trusted=bool(self.ntp_synced and self.clock_trusted), telemetry_fresh=tele,
                       grid_connected=self.grid_connected, inverter_fault=not (warn and fault), reg210_fresh=not self.fault["read_fail"], reg230_fresh=not self.fault["read_fail"],
                       reg230_a=self.live.r230, plan_valid=bool(self.plan is not None and not GM.plan_lost(self.plan_age_s())))
        verdict = GM.start_check(s)
        if verdict == GM.R_ACCEPT:
            si = self.start_inputs_for_start(bool(other))
            # round 2 (FW2, HA-05 firmware half): the native slot charge that already runs is inside the import estimate and is NOT new import (this START writes nothing); the largest fitting
            # current must reach the lease's own minimum current (r1_gentle_start_safe_a)
            si.safe_start_a = self.gentle_start_safe_a(self.live.r230, self.get("ecco_battery_output_power"), self.get("ecco_pv_power"), self.get("gentle_charge_minimum_current"))
            tokens, reason = S.start_decide(si)
            if reason:
                self.ack_text = f"seq={self.plan['seq'] if self.plan else 0};feat=GENTLE_START;res=REFUSED;rc={K.reason_name_r1(reason)};up={self.up_ms() // 1000}"
                self.gentle_note(f"REJECTED - {K.reason_name_r1(reason)}")
                self.gentle_last_reason = f"START refused by a firmware inhibit ({K.reason_name_r1(reason)}); nothing written"
                self.counters["gate_held"] += 1
                self._publish()
                return {"ok": False, "rc": K.reason_name_r1(reason), "tokens": S.start_tokens_text(tokens, 120), "effect": "refused"}
        else:
            self.gentle_note(f"REJECTED - {GM.reason_name(verdict)}")
            self.gentle_last_reason = f"{GM.reason_name(verdict)}: START refused; nothing written"
            self._publish()
            return {"ok": False, "rc": rc_name(verdict), "effect": "refused"}
        self.lease_open_from_plan()
        self.ack_text = f"seq={self.plan['seq']};feat=GENTLE_START;res=ACCEPTED;rc=NONE;up={self.up_ms() // 1000}"       # [ASSUMED] the accepted START is acknowledged too
        self.counters["gate_allowed"] += 1
        self._publish()
        return {"ok": True, "opened": True, "reg230": self.live.r230, "effect": "lease opened"}

    def start_inputs_for_start(self, other: bool):
        si = self.start_inputs()
        si.other_lease = other
        return si

    def lease_open_from_plan(self) -> None:
        pl = self.plan
        self.original_a = self.live.r230
        self.lease = {"kind": "GENTLE", "request_a": self.live.r230, "opened_ms": self.up_ms(), "target_soc": pl["target"], "window_end": pl["window_end"],
                      "ceiling_w": GM.import_ceiling_latch(pl["import_w"]) if pl["import_w"] else 0, "plan_seq": pl["seq"], "last_eval_seq": 0, "changes": 0, "forced_dec": 0,
                      "ordinary": 0, "last_write_t": None}
        if self.lease["ceiling_w"]:
            self.lease["ceiling_w"] = min(self.lease["ceiling_w"], K.bounded_cap_w(self.supply_cap_w))  # [DOC] the live cap of the supply limit bounds the latch (the factory 63 A cap is 11 kW); 0 = none = the default
        self.lease_end_pending = False
        self.native_a = self.live.r230
        self.target_stop_done = False
        self.target_seen_ms = None
        self.gentle_last_reason = f"{GM.reason_name(GM.R_ACCEPT)}: lease started; nothing written to the inverter"

    def set_supply_cap_w(self, cap_w: int) -> None:
        """A scenario changes the live cap of the supply limit (the firmware: the number's set_action, or the boot validation): an open lease's latched ceiling is LOWERED to the new cap at once and never
        raised by a later raise of the cap (the glue's `if (latch > cap) latch = bounded cap` and the 1 s standing clamp). The simulator models the factory 63 A cap (11,000 W) by default."""
        self.supply_cap_w = cap_w
        if self.lease and self.lease["ceiling_w"] and self.lease["ceiling_w"] > K.bounded_cap_w(cap_w):
            self.lease["ceiling_w"] = K.bounded_cap_w(cap_w)

    def lease_open_scripted(self, request_a: int, target_soc: int, window_h: float) -> None:
        """The scenario flag `lease`: a lease that is already running at request_a (a plan stored, START done earlier). [ASSUMED] scripted past."""
        now = self.epoch()
        self.plan = {"seq": 1, "target": target_soc, "aim": now + int(window_h * 1800), "window_end": now + int(window_h * 3600), "ceiling_a": 185, "floor_a": 120,
                     "request": request_a, "import_w": K.kImportCeilingDefaultW, "t": self.clock()}
        self.live.r230 = 185
        self.lease_open_from_plan()
        self.live.r230 = min(request_a, 185)
        self.lease["last_eval_seq"] = 1
        self.native_a = self.live.r230

    # -- the plan evaluation on an ACTIVE lease ---------------------------------------------------------------------------------
    def lease_evaluate_plan(self) -> dict:
        L, pl = self.lease, self.plan
        tt = bool(self.ntp_synced and self.clock_trusted)
        since = GM.kDwellS if L["last_write_t"] is None else int(self.clock() - L["last_write_t"])
        max_a = int(self.get("gentle_charge_maximum_current") or 185)
        floor_staged = int(self.get("gentle_charge_minimum_current") or 0)
        r = GM.RequestIn(lease_state=GM.LS_ACTIVE, src=GM.SRC_PLAN, request_a=pl["request"], orig_a=self.original_a, v_a=self.live.r230, max_a=max_a, floor_a=floor_staged,
                         plan_ceiling_a=pl["ceiling_a"], plan_floor_a=pl["floor_a"], reg210_fresh=not self.fault["read_fail"], reg210_a=185, time_trusted=tt,
                         soc_fresh=self.telemetry_online, bus_ok=bool(self.bus_free and not self.legacy_open()), plan_age_s=0, plan_seq=pl["seq"], last_eval_seq=L["last_eval_seq"],
                         since_last_write_s=since, ordinary_writes=L["ordinary"], forced_writes=L["forced_dec"], now_epoch=self.epoch(), aim_epoch=pl["aim"], soc=int(self.soc),
                         target_soc=L["target_soc"])
        o = GM.check_request(r)
        L["last_eval_seq"] = pl["seq"] if o.reason not in (GM.R_BUS_BUSY, GM.R_NOT_ACTIVE) else L["last_eval_seq"]
        self.gentle_last_reason = f"{GM.reason_name(o.reason)}: plan request {pl['request']} A evaluated"
        if o.reason == GM.R_ACCEPT:
            if pl["request"] > self.live.r230:                                   # a raise goes through the safe-release gate [CODE gate_decide]
                g = G.gate_decide(self.gate_in(kind=G.RK_RAISE_230, live_a=self.live.r230, target_a=pl["request"], ct_fresh=self.ct_fresh, bus_quiet=self.bus_free, ownership_ok=True,
                                               import_latest_w=self.latest_w, import_mean30_w=self.mean30_w, ceiling_latched_w=L["ceiling_w"], f4_pending=F.f4_pending(self.urm.f4),
                                               latch_set=U.urm_latch(self.urm), grid_active=True))
                self.gate_decision, self.gate_reason = g.decision, g.reason
                if g.decision not in (G.GD_ALLOW, G.GD_SIZED):
                    self.counters["gate_held"] += 1
                    self.gentle_last_reason = f"{K.reason_name_r1(g.reason) if g.reason else 'GATE'}: raise to {pl['request']} A held by the safe-release gate"
                    return {"reason": GM.reason_name(o.reason), "written": False, "gate": K.GATE_DECISION[g.decision], "rc": rc_name(g.reason)}
                self.counters["gate_allowed"] += 1
                new = g.allowed_a
                G.watch_on_raise(self.watch, self.up_ms())
            else:
                new = pl["request"]
            self.live.r230 = new
            self.note_write()                                                    # [CODE the Gentle writer reports r1_note_write]
            L["last_write_t"] = self.clock()
            L["changes"] += 1
            L["ordinary" if not o.forced else "forced_dec"] += 1
            return {"reason": GM.reason_name(o.reason), "written": True, "reg230": new}
        return {"reason": GM.reason_name(o.reason), "written": False}
