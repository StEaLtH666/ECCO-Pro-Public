"""Generic fill for the entity ids that the dashboards name and the scenario table does not supply. SYNTHETIC / ISOLATED. Pure Python (standard library only).

The scenario table (ecco_sim) holds the ids of the data map of the NEW dashboards; the release candidate's dashboards name many more (an Entities row per dongle flag, helper, button).
In a real Home Assistant an unknown id renders as "Entity not available", which changes what is drawn. This tool lists every entity id a dashboard file names (a plain text scan, no YAML
parser needed), drops the ones the scenario table already supplies and the service names, and gives the rest a harmless default state by domain, marked ecco_sim_filled.

usage: fill_ids.py <scenarios.json> <out.json> <dashboard.yaml> [<dashboard.yaml> ...]
"""
import json
import re
import sys

DOMAINS = ('sensor', 'binary_sensor', 'button', 'switch', 'number', 'input_number', 'input_boolean', 'input_select', 'input_datetime', 'input_text', 'script', 'automation', 'select', 'text',
           'light', 'climate', 'update', 'person', 'event', 'timer', 'counter', 'datetime', 'time')
PAT = re.compile(r'(?<![A-Za-z0-9_.])((?:' + '|'.join(DOMAINS) + r')\.[a-z0-9_]+)(?![A-Za-z0-9_{])')
SERVICES = {'script.turn_on', 'button.press', 'input_number.set_value', 'input_select.select_option', 'input_boolean.turn_on', 'input_boolean.turn_off', 'switch.turn_on', 'switch.turn_off', 'number.set_value',
            'input_datetime.set_datetime', 'input_text.set_value', 'automation.trigger', 'automation.turn_on', 'automation.turn_off', 'select.select_option', 'text.set_value'}
# placeholder device slug only: a name that carries any other prefix before _ecco_clock_dongle is refused (the real site prefix never belongs here)


def default_for(eid: str) -> dict:
    domain, name = eid.split('.', 1)
    attrs = {'friendly_name': name.replace('_', ' ').capitalize(), 'ecco_sim_filled': True}
    if domain == 'sensor':
        return {'state': '0', 'attributes': attrs}
    if domain == 'binary_sensor':
        return {'state': 'off', 'attributes': attrs}
    if domain in ('switch', 'input_boolean', 'light'):
        return {'state': 'off', 'attributes': attrs}
    if domain in ('script',):
        return {'state': 'off', 'attributes': {**attrs, 'mode': 'single', 'current': 0}}
    if domain == 'automation':
        return {'state': 'on', 'attributes': {**attrs, 'mode': 'single', 'current': 0}}
    if domain == 'button':
        return {'state': 'unknown', 'attributes': attrs}
    if domain in ('number', 'input_number'):
        return {'state': '0', 'attributes': {**attrs, 'min': 0, 'max': 100, 'step': 1, 'mode': 'slider'}}
    if domain in ('input_select', 'select'):
        return {'state': 'a', 'attributes': {**attrs, 'options': ['a', 'b']}}
    if domain == 'input_datetime':
        return {'state': '2026-12-12 00:00:00', 'attributes': {**attrs, 'has_date': True, 'has_time': True, 'year': 2026, 'month': 12, 'day': 12, 'hour': 0, 'minute': 0, 'second': 0, 'timestamp': 1797033600.0}}
    if domain in ('input_text', 'text'):
        return {'state': '', 'attributes': {**attrs, 'min': 0, 'max': 100, 'mode': 'text'}}
    return {'state': 'unknown', 'attributes': attrs}


def named_ids(text: str) -> set[str]:
    return {i for i in PAT.findall(text) if i not in SERVICES}


def fill(known: set[str], texts: list[str]) -> dict:
    out = {}
    for text in texts:
        for eid in sorted(named_ids(text)):
            if eid in known or eid in out:
                continue
            if eid.endswith('_') or '__' in eid:                  # a template fragment such as ..._slot_{{ n }}: not an entity id
                continue
            if '_ecco_clock_dongle' in eid.split('.', 1)[1]:      # a prefix before the device slug: not the placeholder form, never filled
                continue
            out[eid] = default_for(eid)
    return out


def main(argv: list[str]) -> int:
    store = json.load(open(argv[0], encoding='utf-8'))
    known = set(store['base_states'])
    for sc in store['scenarios'].values():
        known |= set(sc['set'])
    texts = [open(p, encoding='utf-8').read() for p in argv[2:]]
    out = fill(known, texts)
    json.dump(out, open(argv[1], 'w', encoding='ascii'), indent=0, sort_keys=True)
    print(f'{len(out)} ids filled generically ({len(known)} supplied by the scenario table)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
