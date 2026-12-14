"""The dongle's own refusal texts (UI_SPEC 5.1.5) and the facts that make a start refuse. SYNTHETIC: the sim answers a call with the text of the reason a real
dongle would give, so the refusal copy of the cards is exercised in the isolated Home Assistant. Pure Python."""
from __future__ import annotations

UNKNOWN_TEXT = 'Not started: refused, retry later. Tell the owner if it persists.'

# code -> (name, plain words)
REFUSALS = {
    90: ('R_START_RECOVERY_REQUIRED', 'Not started: a recovery is open. Clear it on the Geek dashboard first.'),
    91: ('R_F4_LATCHED', 'Not changed: a recovery is open.'),
    92: ('R_START_SKIP_TONIGHT', 'Not started: Skip tonight is on.'),
    93: ('R_START_OVERRIDE_ACTIVE', 'Not started: Hold battery or Prepare for power cut is on.'),
    94: ('R_START_PROFILE_NOT_VALID', 'Not started: there is no valid saved profile. Review and save it on the Geek dashboard.'),
    95: ('R_START_PROFILE_MISMATCH', 'Not started: the inverter no longer matches the saved profile (Gentle only).'),
    96: ('R_START_SUPERVISION_NOT_STABLE', 'Not started: the Home Assistant link is not steady yet.'),
    97: ('R_START_CT_UNTRUSTED', 'Not started: the grid measurement is not trusted.'),
    98: ('R_START_NO_HEADROOM', 'Not started: there is not enough spare grid import room right now.'),
    99: ('R_RAISE_NO_HEADROOM', 'Held: not enough spare import room to raise the current safely. Nothing was changed.'),
    123: ('R_DUMP_START_CLOCK_MARGIN', 'Not started: a cheap-rate charging slot starts within 5 minutes.'),
    124: ('R_START_OTHER_LATCH', 'Not started: another operation is waiting to be put back.'),
}
BY_NAME = {v[0]: k for k, v in REFUSALS.items()}


def text_for(code) -> str:
    """The words for a numeric code or an R_ name; anything else is the honest fallback."""
    if isinstance(code, str):
        code = BY_NAME.get(code)
    return REFUSALS[code][1] if code in REFUSALS else UNKNOWN_TEXT


def refusal_code_for(states: dict, kind: str):
    """The code the dongle would answer a START of `kind` ('gentle', 'free_power', 'dump') with, from the states of the running scenario; None = it would start.
    `states` maps entity id to its state string. The order is the order of the checks of the contract: the recovery first."""
    def s(suffix_or_id):
        for k, v in states.items():
            if k == suffix_or_id or k.endswith('_' + suffix_or_id):
                return v
        return None
    if s('binary_sensor.ecco_recovery_latch') in ('on', 'unavailable', 'unknown', None):
        return 90
    tokens = [t.strip().upper() for t in str(s('ecco_start_inhibit') or 'NONE').replace(';', ',').split(',') if t.strip()]
    if 'SKIP_TONIGHT' in tokens:
        return 92
    if 'HOLD_BATTERY' in tokens or 'PREPARE_POWER_CUT' in tokens:
        return 93
    blockers = str(s('sensor.ecco_readiness_gentle_blockers') or 'NONE').upper()
    if 'PROFILE_NOT_VALID' in blockers:
        return 94
    if 'LIVE_NOT_MATCH' in blockers and kind == 'gentle':
        return 95
    if 'SUPERVISION_UNSTABLE' in blockers or str(s('ecco_supervision_state') or '') in ('LOST', 'SUSPECT'):
        return 96
    if 'IMPORT_DATA_UNTRUSTED' in blockers or s('ecco_import_data_trusted') == 'off':
        return 97
    # another lease already open
    for k in ('gentle_charge_active', 'free_power_active', 'dump_to_grid_active'):
        if s(k) == 'on' and not (kind == 'gentle' and k == 'gentle_charge_active') and not (kind == 'free_power' and k == 'free_power_active') and not (kind == 'dump' and k == 'dump_to_grid_active'):
            return 124
    return None
