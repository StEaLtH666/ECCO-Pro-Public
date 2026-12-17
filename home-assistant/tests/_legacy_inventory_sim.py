"""Test support for the legacy inventory package (home-assistant/packages/ecco_legacy_inventory.yaml): the time trust model of STATE-BASED
template entities (_time_trust_sim.TrustWorld, reused unchanged) plus what that package needs and the model did not have: `states` that can be
ITERATED (`for s in states`), with the state object fields a template reads (entity_id, state, domain, name, attributes, last_changed,
last_updated, last_reported).

As RECALLED from Home Assistant core (not verified against a live instance):
  - iterating `states` re-renders the template when ANY state changes (Home Assistant rate-limits that to once a minute; the model renders at
    once, which is stricter for a test and never looser);
  - a state object's `name` is the friendly_name attribute, else the object id with underscores as spaces; `domain` is the entity id's domain;
  - `last_reported` is the time of the newest write of the state (even an unchanged one); this model keeps it separately from last_updated
    (`report(eid)`), and it is never older than last_updated.

  - integration_entities('<integration>') returns the entity ids whose REGISTRY platform is that integration (the entity registry, not the state machine): the world keeps a
    platform per entity (`register(eid, platform)`, `unregister(eid)`); an entity with no registry entry (a YAML template, which has no unique id) is in no integration's list.

There is no service, no action and no write here: the model cannot call anything. No I/O, no network, no hardware.
"""
from __future__ import annotations

from datetime import datetime

import _ha_script_sim as S
import _time_trust_sim as TT


class _Attrs(dict):
    """A state object's attributes: a read-only mapping with .get()."""


class LegacyWorld(TT.TrustWorld):
    def __init__(self, package_text: str, **kw):
        self.reported: dict = {}
        self.platforms: dict = {}
        super().__init__(package_text, **kw)

    # --- the entity registry (platform per entity) --------------------------------------------------------------------
    def register(self, eid: str, platform: str = "esphome") -> None:
        self.platforms[eid] = platform
        self.force()

    def unregister(self, eid: str) -> None:
        self.platforms.pop(eid, None)
        self.force()

    # --- reporting (an unchanged write that still counts as "the device spoke") -------------------------------------
    def report(self, eid: str) -> None:
        """The device wrote the same state again: last_reported moves, last_changed and last_updated do not."""
        self.reported[eid] = self.w.t + self.w.clock_offset
        self.force()

    def _settle(self, kind: str, force_all: bool = False) -> None:
        if self.pending:
            self.pending = set(self.pending) | {"*"}          # an entity that iterates all states depends on every change
        super()._settle(kind, force_all)

    def _install_env(self) -> None:
        super()._install_env()
        tw, w = self, self.w

        def mk(eid: str):
            state, attrs = w.states[eid]
            changed = w.changed_at.get(eid, 0.0)
            updated = w.updated_at.get(eid, changed)
            reported = max(tw.reported.get(eid, updated), updated)
            clean = _Attrs({k: v for k, v in attrs.items() if k != "_model"})
            domain, _, obj = eid.partition(".")

            class _S:
                entity_id = eid
                state = str(w.states[eid][0])
                attributes = clean
                last_changed = datetime.fromtimestamp(changed, tw.zone)
                last_updated = datetime.fromtimestamp(updated, tw.zone)
                last_reported = datetime.fromtimestamp(reported, tw.zone)
            _S.domain = domain
            _S.object_id = obj
            _S.name = str(clean.get("friendly_name") or obj.replace("_", " "))
            return _S()

        class _All:
            def __call__(self, eid):
                tw._rec.add(eid)
                return w.state(eid)

            def __iter__(self):
                tw._rec.add("*")
                for eid in sorted(w.states):
                    yield mk(eid)

            def __getattr__(self, name):
                if name.startswith("_") or name in ("unsafe_callable", "alters_data"):
                    raise AttributeError(name)
                tw._rec.add("*")
                if "." in name:
                    return mk(name) if name in w.states else None

                class _Domain:
                    def __iter__(_s):
                        for eid in sorted(w.states):
                            if eid.startswith(name + "."):
                                yield mk(eid)
                return _Domain()

            __getitem__ = __getattr__

        w.env.globals["states"] = _All()
        w.env.globals["integration_entities"] = lambda name: sorted(e for e, p in tw.platforms.items() if p == name)
