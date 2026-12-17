"""Test support for the intent package (home-assistant/packages/ecco_intent.yaml): a small, honest model of Home Assistant's template
rendering, enough to render the package's template sensors from a dict of entity states.

WHAT IS MODELLED (as recalled from Home Assistant, NOT verified against a real instance here): states(), state_attr(), now(),
as_timestamp(value, default), timestamp_custom(value, format, local), the regex_match filter, the native-type parsing of a rendered
result (ast.literal_eval of the text, a text that is no literal stays text), and an `availability` template (false: the entity reads
unavailable and has no attributes). Jinja2 itself is the real library; its float, int, round, min, max, map, reject, join, format
filters and the number, mapping, string, sequence, boolean, sameas tests are what the package relies on.

WHAT IS NOT MODELLED: dependency tracking, the per-minute render of a template that reads now(), restore, reload, the recorder. The
differential test renders each scenario once at a chosen instant. There is no network and no write of any kind.
"""
from __future__ import annotations

import ast
import re
from datetime import datetime, timezone
from pathlib import Path

import jinja2
import yaml

UNREADABLE = ("unknown", "unavailable")


def slug(name: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", name.lower())).strip("_")


def native(text: str):
    """Home Assistant's native result parsing: the text is parsed as a Python literal when it is one, else it stays text."""
    s = text.strip()
    if s == "":
        return ""
    try:
        return ast.literal_eval(s)
    except (ValueError, SyntaxError):
        return s


def _parse_iso(value):
    if isinstance(value, datetime):
        return value
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)(Z|[+-]\d{2}:?\d{2})?", str(value))
    if m is None:
        raise ValueError("not a date")
    off = m.group(3) or "+00:00"
    off = "+00:00" if off == "Z" else (off if ":" in off else off[:3] + ":" + off[3:])
    return datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}{off}")


class Sim:
    """One virtual Home Assistant: `states` maps entity id to {"state": text, "attributes": {...}}; `now_ts` is the clock."""

    def __init__(self, package_path: Path):
        self.pkg = yaml.safe_load(Path(package_path).read_text(encoding="utf-8"))
        self.entities = {}
        for e in self.pkg["template"][0]["sensor"]:
            self.entities[f"sensor.{slug(e['name'])}"] = e
        self.states: dict = {}
        self.now_ts = 0.0
        self.env = jinja2.Environment(undefined=jinja2.Undefined, keep_trailing_newline=False)
        self.env.globals.update(states=self._states, state_attr=self._state_attr, now=self._now, as_timestamp=self._as_ts)
        self.env.filters.update(timestamp_custom=self._ts_custom, regex_match=self._regex_match, as_timestamp=self._as_ts)
        self.errors: list[str] = []

    # --- Home Assistant template functions ---------------------------------------------------------------------------------
    def _states(self, eid):
        s = self.states.get(eid)
        return "unknown" if s is None or s.get("state") is None else s["state"]

    def _state_attr(self, eid, name):
        s = self.states.get(eid)
        if s is None:
            return None
        return (s.get("attributes") or {}).get(name)

    def _now(self):
        return datetime.fromtimestamp(self.now_ts, tz=timezone.utc)

    def _as_ts(self, value, *default):
        try:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
            return _parse_iso(value).timestamp()
        except (ValueError, TypeError):
            if default:
                return default[0]
            raise

    def _ts_custom(self, value, fmt="%Y-%m-%d %H:%M:%S", local=True, *default):
        # the package only uses local=False (UTC): the model refuses anything else rather than guess a time zone
        assert local is False, "the package must format in UTC (local=false)"
        return datetime.fromtimestamp(float(value), tz=timezone.utc).strftime(fmt)

    def _regex_match(self, value, find="", ignorecase=False):
        return bool(re.match(find, str(value), re.I if ignorecase else 0))

    # --- rendering ---------------------------------------------------------------------------------------------------------
    def render(self, text: str):
        try:
            return native(self.env.from_string(text).render())
        except Exception as exc:  # noqa: BLE001  (a render error is a finding: the suite requires `errors` to stay empty)
            self.errors.append(f"{type(exc).__name__}: {exc}")
            return None

    def core(self):
        """Render the core entity's `v` and put it on the state machine (as Home Assistant's state write would)."""
        e = self.entities["sensor.ecco_intent_core"]
        v = self.render(e["attributes"]["v"])
        self.states["sensor.ecco_intent_core"] = {"state": "ok", "attributes": {"v": v}}
        return v

    def entity(self, eid: str):
        """{state, attributes} of one derived entity after the core was rendered; availability false -> state None, attributes None."""
        e = self.entities[eid]
        avail = self.render(e["availability"]) if "availability" in e else True
        if avail is not True:
            return {"state": None, "attributes": None}
        state = self.render(e["state"])
        attrs = {k: self.render(t) for k, t in (e.get("attributes") or {}).items()}
        return {"state": state, "attributes": attrs}

    def all(self):
        v = self.core()
        out = {eid: self.entity(eid) for eid in self.entities if eid != "sensor.ecco_intent_core"}
        return v, out
