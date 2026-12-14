"""How the simulator answers a service call of a card (UI_SPEC 7.2, "Writes"): the call is accepted or refused with the dongle's own words, and the entities it
would change are patched. Pure Python: `states` maps entity id to its state string; the result tells the Home Assistant glue what to set. Nothing leaves the machine."""
from __future__ import annotations

from .refusals import REFUSALS, refusal_code_for, text_for

DEV = 'ecco_clock_dongle'


def _find(states: dict, suffix: str):
    for k in states:
        if k.endswith(suffix):
            return k
    return None


def _ok(patch: dict | None = None, note: str = '') -> dict:
    return {'ok': True, 'code': None, 'name': None, 'text': note, 'patch': patch or {}}


def _refuse(code: int, patch: dict | None = None) -> dict:
    name, text = REFUSALS[code]
    return {'ok': False, 'code': code, 'name': name, 'text': text, 'patch': patch or {}}


def answer_call(domain: str, service: str, data: dict | None, states: dict) -> dict:
    """The sim's answer to hass.callService(domain, service, data). `data` carries entity_id (a string or a list) and the service fields."""
    data = data or {}
    eid = data.get('entity_id')
    if isinstance(eid, list):
        eid = eid[0] if eid else None
    # STOP GRID CHARGING (F4): a press of the dongle's own button always works; it stops grid charging and leaves a recovery waiting
    if domain == 'button' and service == 'press' and eid and eid.endswith('_stop_grid_charging'):
        patch = {f'sensor.{DEV}_ecco_f4_state': 'VERIFIED', f'binary_sensor.{DEV}_gentle_charge_active': 'off', f'binary_sensor.{DEV}_free_power_active': 'off',
                 f'binary_sensor.{DEV}_dump_to_grid_active': 'off', 'binary_sensor.ecco_recovery_latch': 'on',
                 'sensor.ecco_recovery_banner': 'Grid charging was stopped. Recovery is waiting for an owner decision.'}
        return _ok(patch, 'stop sent')
    if domain == 'button' and service == 'press':
        return _ok({}, 'pressed')
    if domain == 'script':
        name = service if service != 'turn_on' else (eid or '').split('.', 1)[-1]
        if name == 'ecco_dump_to_grid_start_guarded':
            code = refusal_code_for(states, 'dump')
            if code is not None:
                return _refuse(code, {f'sensor.{DEV}_dump_to_grid_status': f'REJECTED: {REFUSALS[code][0]}'})
            return _ok({f'binary_sensor.{DEV}_dump_to_grid_active': 'on', f'sensor.{DEV}_dump_to_grid_status': 'Running'}, 'started')
        if name in ('ecco_free_power_cancel_schedule', 'ecco_dump_to_grid_cancel_schedule', 'ecco_plan_override_cancel'):
            patch = {'input_boolean.ecco_free_power_schedule_armed': 'off'} if 'free_power' in name else {}
            if name == 'ecco_dump_to_grid_cancel_schedule':
                patch = {'input_boolean.ecco_dump_to_grid_schedule_armed': 'off'}
            if name == 'ecco_plan_override_cancel':
                patch = {f'sensor.{DEV}_ecco_start_inhibit': 'NONE', 'sensor.ecco_plan_export_hold': 'clear'}
            return _ok(patch, 'cancelled')
        if name == 'ecco_plan_override_start':
            kind = str(data.get('kind') or data.get('override') or 'HOLD_BATTERY').upper()
            return _ok({f'sensor.{DEV}_ecco_start_inhibit': kind, 'sensor.ecco_plan_export_hold': 'held'}, 'override started')
        if name == 'ecco_reserve_set':
            v = data.get('reserve', data.get('value'))
            return _ok({'input_number.ecco_minimum_reserve_soc': str(v)} if v is not None else {}, 'reserve set')
        return _ok({}, 'script ran')
    # a helper write: apply the value to the entity it names
    if domain in ('input_number', 'number') and service == 'set_value' and eid:
        return _ok({eid: str(data.get('value'))})
    if domain == 'input_select' and service == 'select_option' and eid:
        return _ok({eid: str(data.get('option'))})
    if domain in ('input_boolean', 'switch') and service in ('turn_on', 'turn_off') and eid:
        return _ok({eid: 'on' if service == 'turn_on' else 'off'})
    if domain == 'input_datetime' and service == 'set_datetime' and eid:
        return _ok({eid: str(data.get('datetime') or data.get('time') or data.get('date') or '')})
    if domain == 'input_text' and service == 'set_value' and eid:
        return _ok({eid: str(data.get('value'))})
    return _ok({}, 'no effect in the sim')


__all__ = ['answer_call', 'text_for']
