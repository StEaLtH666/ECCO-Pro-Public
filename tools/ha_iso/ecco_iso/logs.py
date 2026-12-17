"""Home Assistant log parsing and classification (pure text; no Home Assistant import, testable on Windows).

classify() puts every WARNING / ERROR / CRITICAL record into exactly one class:
  OURS          the message names an ECCO entity, script, automation, package file or custom component (a finding about our files);
  HARNESS       raised by the dongle simulator or the harness itself (a finding about the test tool);
  HA_NOISE      Home Assistant's own housekeeping noise that does not depend on our files (recorded so it can be ignored knowingly);
  ENVIRONMENT   a consequence of the isolated environment (no network, no hardware, no bluetooth, WSL);
  UNCLASSIFIED  none of the rules matched: a reviewer must look (the report lists these first).
The rule table is data (RULES); add a row, never special-case in code. Each result carries the rule id so a verdict is auditable.
"""
from __future__ import annotations

import re
from collections import Counter, OrderedDict

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
LINE_RE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)?(?:[+-]\d\d:\d\d)?) (DEBUG|INFO|WARNING|ERROR|CRITICAL) \(([^)]*)\) \[([^\]]*)\] (.*)$")
LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

# (rule id, class, regex over "<logger> <message>")  first match wins. Order: specific before generic.
RULES: list[tuple[str, str, str]] = [
    ("H-CUSTOM", "HARNESS", r"We found a custom integration \w+ which has not been tested by Home Assistant"),
    ("H-NETENTRY", "HARNESS", r"Ignored unload request for config entry .* in (marketplace|radio_browser|google_translate|shopping_list|analytics)"),     # the harness removes the default network entries after the first start
    ("H-SIM", "HARNESS", r"ecco_dongle_sim|ecco_ext_stubs|ecco_iso"),
    ("H-SKIPPIP", "HARNESS", r"Skipping pip installation of required modules"),
    ("E-FFMPEG", "ENVIRONMENT", r"haffmpeg|FFmpeg|ffmpeg"),
    ("E-JPEG", "ENVIRONMENT", r"libturbojpeg"),
    ("E-ASSIST", "ENVIRONMENT", r"assist_pipeline|assist_satellite|pymicro_vad|pyspeex"),
    ("N-ZLIB", "HA_NOISE", r"zlib_ng and isal"),
    ("O-STATECLASS", "OURS", r"is using state class .* which is impossible considering device class"),
    ("O-DISABLED-AUTOMATION", "OURS", r"Automation with alias .* (failed to setup \w+|could not be validated) and has been disabled"),
    ("O-DISABLED-SCRIPT", "OURS", r"Script with alias .* (failed to setup \w+|could not be validated) and has been disabled|script\.ecco_\w+ .*(failed|disabled)|Invalid config for .?script"),
    ("O-INVALID-CONFIG", "OURS", r"Invalid config for .*(packages/ecco_|ecco_)|Setup failed for .*Invalid config|packages/ecco_"),
    ("O-TEMPLATE", "OURS", r"(Template variable (error|warning)|TemplateError|UndefinedError|Error (while )?(processing|rendering) template).*(ecco_|ECCO)"),
    ("O-ECCO-ID", "OURS", r"\b(sensor|binary_sensor|number|select|switch|button|text|input_\w+|timer|script|automation|counter)\.ecco_"),
    ("O-ECCO-WORD", "OURS", r"\bECCO\b|\becco_\w+"),
    ("E-GUARD", "ENVIRONMENT", r"ecco isolation guard|isolation guard"),
    ("E-NETWORK", "ENVIRONMENT", r"Cannot connect to host|Temporary failure in name resolution|Name or service not known|Network is unreachable|Connection refused"),
    ("E-HARDWARE", "ENVIRONMENT", r"bluetooth|usb|dbus|no such device|/dev/"),
    ("E-WSL", "ENVIRONMENT", r"WSL|Microsoft|inotify"),
    ("N-SLOW-SETUP", "HA_NOISE", r"Setup of .* is taking over \d+ seconds|Waiting on integrations to complete setup|Waiting for integrations to complete setup"),
    ("N-BLOCKING-CALL", "HA_NOISE", r"Detected blocking call to .* inside the event loop by (?!custom integration)"),
    ("N-CUSTOM-BLOCKING", "HARNESS", r"Detected blocking call to .* by custom integration '(ecco_dongle_sim|ecco_ext_stubs)'"),
    ("N-CUSTOM-NOVERSION", "HA_NOISE", r"We found a custom integration .* which has not been tested"),
    ("N-DEPRECATED", "HA_NOISE", r"deprecated|DeprecationWarning|will stop working in Home Assistant"),
    ("N-ONBOARD", "HA_NOISE", r"onboarding|Onboarding"),
    ("N-FRONTEND", "HA_NOISE", r"homeassistant\.components\.frontend|homeassistant\.components\.http\.(ban|auth)|Login attempt|Invalid authentication"),
    ("N-RECORDER", "HA_NOISE", r"homeassistant\.components\.recorder"),
    ("N-STATISTICS-PLAT", "HA_NOISE", r"homeassistant\.components\.statistics"),
    ("N-SHUTDOWN", "HA_NOISE", r"Stopping|Shutting down|Timed out waiting for|Task was destroyed|unclosed"),
]
_RULES = [(rid, cls, re.compile(rx, re.I if rid in ("E-HARDWARE", "N-ONBOARD") else 0)) for rid, cls, rx in RULES]


def parse_log(text: str) -> list[dict]:
    """Records of a Home Assistant log. Continuation lines (tracebacks) are appended to the record before them."""
    recs: list[dict] = []
    for ln in ANSI_RE.sub("", text).splitlines():
        m = LINE_RE.match(ln)
        if m:
            recs.append({"ts": m.group(1), "level": m.group(2), "thread": m.group(3), "logger": m.group(4), "msg": m.group(5), "extra": []})
        elif recs:
            recs[-1]["extra"].append(ln)
    return recs


_NORM = [
    (re.compile(r"\b[0-9a-f]{12,64}\b"), "<hex>"),
    (re.compile(r"\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(\.\d+)?([+-]\d\d:\d\d|Z)?\b"), "<ts>"),
    (re.compile(r"\b\d+(\.\d+)?\b"), "<n>"),
    (re.compile(r"ecco_iso_<n>|ecco_iso_<hex>|ecco_iso_\w+"), "<webhook>"),
]


_EID = re.compile(r"\b(?:sensor|binary_sensor|number|select|switch|button|text|input_\w+|timer|script|automation|counter)\.[a-z0-9_]+")


def normalise(msg: str, group_entities: bool = False) -> str:
    out = _EID.sub("<entity>", msg) if group_entities else msg
    for rx, rep in _NORM:
        out = rx.sub(rep, out)
    return out[:300]


def classify(rec: dict) -> tuple[str, str]:
    hay = rec["logger"] + " " + rec["msg"]
    for rid, cls, rx in _RULES:
        if rx.search(hay):
            return cls, rid
    return "UNCLASSIFIED", "-"


def summarise(recs: list[dict], min_level: str = "WARNING") -> dict:
    """Counts and a deduplicated list (normalised message) of the WARNING/ERROR/CRITICAL records with class and rule."""
    lo = LEVELS.index(min_level)
    by: "OrderedDict[tuple, dict]" = OrderedDict()
    counts: Counter = Counter()
    for r in recs:
        if LEVELS.index(r["level"]) < lo:
            continue
        cls, rid = classify(r)
        key = (r["level"], cls, rid, r["logger"], normalise(r["msg"], True))
        e = by.get(key)
        if e is None:
            e = by[key] = {"level": r["level"], "class": cls, "rule": rid, "logger": r["logger"], "msg": r["msg"][:400], "count": 0,
                           "first": r["ts"], "last": r["ts"], "trace": r["extra"][:6], "entities": []}
        e["count"] += 1
        for eid in _EID.findall(r["msg"]):
            if eid not in e["entities"] and len(e["entities"]) < 40:
                e["entities"].append(eid)
        e["last"] = r["ts"]
        counts[(r["level"], cls)] += 1
    return {"counts": {f"{lv}/{c}": n for (lv, c), n in sorted(counts.items())}, "distinct": list(by.values()),
            "total": sum(counts.values())}


DISABLED_RE = re.compile(r"(Automation|Script) with alias '([^']*)' (?:failed to setup (\w+)|could not be validated) and has been disabled: (.*)")
INVALID_RE = re.compile(r"Invalid config for '?(\w+)'? from integration '?(\w+)'? at (\S+), line (\d+): (.*)")
INVALID2_RE = re.compile(r"Invalid config for '?([\w.]+)'?.*?(packages/[\w./]+)?[,:]? ?(.*)")
TEMPLATE_ERR_RE = re.compile(r"(Template variable (?:error|warning)|TemplateError|UndefinedError|Error while processing template|Error rendering template)")


def disabled_items(recs: list[dict]) -> list[dict]:
    out = []
    for r in recs:
        m = DISABLED_RE.search(r["msg"])
        if m:
            out.append({"kind": m.group(1), "alias": m.group(2), "part": m.group(3) or "validation", "reason": m.group(4)[:300], "ts": r["ts"]})
    return out


def invalid_config_records(recs: list[dict]) -> list[dict]:
    out = []
    for r in recs:
        if "Invalid config" in r["msg"] or "Setup failed for" in r["msg"] or "Integration" in r["msg"] and "not found" in r["msg"]:
            out.append({"level": r["level"], "logger": r["logger"], "msg": r["msg"][:500], "ts": r["ts"]})
    return out


def template_errors(recs: list[dict]) -> list[dict]:
    out = []
    for r in recs:
        if r["level"] in ("WARNING", "ERROR", "CRITICAL") and TEMPLATE_ERR_RE.search(r["msg"] + " " + " ".join(r["extra"][:3])):
            out.append({"level": r["level"], "logger": r["logger"], "msg": r["msg"][:500], "ts": r["ts"], "class": classify(r)[0]})
    return out


def redact(text: str, extra_secrets: list[str] | None = None) -> str:
    """Remove test webhook ids and any given secret strings from text that is going to a report."""
    text = re.sub(r"ecco_iso_[0-9a-f]{32}", "<test-webhook-id>", text)
    for s in extra_secrets or []:
        if s:
            text = text.replace(s, "<redacted>")
    return text
