"""scenarios.scriptlib: the context of the script suites (lane H2). SIMULATED evidence only."""
from __future__ import annotations

import time

from .lab import Lab

STAMP = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d"


class Sx:
    """A script-suite run: the lab, the recorder, and the clean start of one case."""

    def __init__(self, lab: Lab, rec):
        self.lab, self.rec = lab, rec
        if lab.tap is None:
            lab.start_tap(["ecco_alert", "script_started"])

    def reset_world(self, scenario: str = "normal_night") -> None:
        lab = self.lab
        lab.scenario(scenario)
        for nid in list(lab.persistent()):
            if nid.startswith(("ecco_", "invalid")) and nid != "invalid_config":
                lab.try_call("persistent_notification", "dismiss", {"notification_id": nid})
        lab.clear_logs()

    def last_press(self, key: str | None = None) -> list[dict]:
        out = [e for e in self.lab.commands(300) if e.get("kind") == "press"]
        return [e for e in out if key is None or (e.get("data") or {}).get("key") == key]

    def commands(self, kinds=("press", "number", "switch", "select")) -> list[dict]:
        return [e for e in self.lab.commands(500) if e.get("kind") in kinds or str(e.get("kind", "")).startswith("service:")]
