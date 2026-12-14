"""The scenario table of the isolated Home Assistant rig: load the JSON the Node side generates, resolve one scenario to its full set of states, and plan the
change from what is in Home Assistant now (pure: no Home Assistant import). Entity ids use the repository placeholder device slug only."""
from __future__ import annotations

import json
from pathlib import Path

FORMAT = 'ecco-ui-rig-scenarios/1'
DEFAULT_PATH = Path(__file__).parent / 'data' / 'scenarios.json'


def load_store(path: Path | str = DEFAULT_PATH) -> dict:
    with open(path, encoding='utf-8') as f:
        store = json.load(f)
    if store.get('format') != FORMAT:
        raise ValueError(f"unexpected scenario file format {store.get('format')!r}")
    return store


def scenario_ids(store: dict) -> list[str]:
    return list(store['scenarios'].keys())


def resolve(store: dict, scenario_id: str) -> dict[str, dict]:
    """entity id -> {state, attributes} for the scenario: the base states, then the scenario's own set, minus its removals."""
    sc = store['scenarios'][scenario_id]
    states = {k: dict(v) for k, v in store['base_states'].items()}
    for k, v in sc['set'].items():
        states[k] = dict(v)
    for k in sc['remove']:
        states.pop(k, None)
    return states


def plan_apply(current_ids, target: dict[str, dict]) -> dict:
    """What to do to move Home Assistant from the entities the sim holds now (`current_ids`) to `target`: set every target state, remove the rest."""
    current = set(current_ids)
    return {
        'set': [(k, str(v['state']), dict(v.get('attributes') or {})) for k, v in sorted(target.items())],
        'remove': sorted(current - set(target)),
    }


def select_options(store: dict) -> list[str]:
    """The options of input_select.ecco_sim_scenario."""
    return scenario_ids(store)


def age_timestamp(entry: dict, now_ms: int | float):
    """The last-updated time (epoch seconds) a state gets in a scenario: the scenario moment minus the entity's ageS; None when the entry carries no age."""
    age = entry.get('ageS')
    if age is None:
        return None
    return now_ms / 1000.0 - float(age)


def load_filled(path: Path | str) -> dict:
    """The generic fill of ids that a dashboard names and the scenario table does not supply (iso/fill_ids.py writes it); an absent file is an empty fill."""
    p = Path(path)
    if not p.exists():
        return {}
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def merge_filled(target: dict, filled: dict) -> dict:
    """The scenario's states plus the generic fill; a state the scenario supplies is never replaced by a filler."""
    out = {k: v for k, v in target.items()}
    for k, v in filled.items():
        out.setdefault(k, v)
    return out
