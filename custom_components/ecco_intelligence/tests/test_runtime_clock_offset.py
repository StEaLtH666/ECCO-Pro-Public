#!/usr/bin/env python3
"""The clock-offset two-read confirmation in the runtime (intelligence/quality.py's two-read rule wired through runtime/sources.build_sources,
runtime/engine_link and the coordinator): the rule itself is pinned by intelligence/tests/test_intel_clock_offset.py.

  [1] build_sources with a tracker: in bound, a first beyond-bound read held (the last in-bound value and time are published), a
      confirming second read stands, a return into the bound resets; without a tracker every reading stands as before
  [2] what the quality layer then sees: the held reading is judged like any config-poll reading, a confirmed one blocks as before
  [3] the engine job: the tracker is optional, the diagnostics carry the verdict word, the diagnostics job passes none
  [4] source notes and the vocabulary are untouched; nothing else is read or written
"""

from __future__ import annotations

import ast
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(1, str(Path(__file__).resolve().parent))

import _harness as H  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


from custom_components.ecco_intelligence.runtime import engine_link, sources  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from intelligence import quality as _q  # noqa: E402

co = SimpleNamespace(HOLD_MAX_S=_q.CLOCK_HOLD_MAX_S, IN_BOUND=_q.CO_IN_BOUND, UNCONFIRMED_HELD=_q.CO_UNCONFIRMED_HELD,
                     UNCONFIRMED_NO_HOLD=_q.CO_UNCONFIRMED_NO_HOLD, CONFIRMED_OUT=_q.CO_CONFIRMED_OUT, VERDICTS=_q.CLOCK_OFFSET_VERDICTS)
from intelligence import site_decisions as sd  # noqa: E402
from intelligence.advisory_contract import CycleInputs, SiteFacts  # noqa: E402
from intelligence.quality import DQ_PROPOSED, assess_inputs  # noqa: E402

UTC = timezone.utc
T0 = datetime(2030, 1, 15, 21, 0, tzinfo=UTC)
KEY = "inverter.clock_offset_s"
OFFSET_ENTITY = H.READING_MAP[KEY]["entity"]
EMAP = sources.parse_entity_map(H.site_profile())


class _S:
    def __init__(self) -> None:
        self._states: dict = {}

    def seed(self, entity_id, state, attributes=None, *, changed_at=None, reported_at=None):
        ch = changed_at
        self._states[entity_id] = {"state": state, "attributes": dict(attributes or {}), "last_changed": ch, "last_updated": ch,
                                   "last_reported": reported_at or ch}


def states_at(now: datetime, offset: str) -> dict:
    s = _S()
    H.seed_fresh_states(s, now)
    out = {}
    for k, v in s._states.items():
        v = dict(v)
        for f in ("last_changed", "last_updated", "last_reported"):
            if v[f] is None:
                v[f] = now - timedelta(hours=1)
        out[k] = v
    out[OFFSET_ENTITY] = dict(out[OFFSET_ENTITY], state=offset)
    return out


def build(now: datetime, offset: str, tracker, cfg_age_s: float = 30.0):
    return sources.build_sources(now, states_at(now, offset), EMAP, now - timedelta(seconds=20), now - timedelta(minutes=50),
                                 config_liveness_at=now - timedelta(seconds=cfg_age_s), clock_offset=tracker)


def reading(src):
    return next(r for r in src.site_readings if r.key == KEY)


# ---------------------------------------------------------------- [1] build_sources with a tracker
print("[1] build_sources with a tracker")
tr = engine_link.new_clock_offset_tracker()
check("the tracker's bound is the quality layer's own beyond-bound limit", tr.bound_s == float(DQ_PROPOSED.clock_offset_block_s) == 30.0)
s1 = build(T0, "4", tr)
check("an in-bound reading is published as read", reading(s1).value == 4.0 and s1.clock_offset == co.IN_BOUND)
t1 = T0 + timedelta(seconds=60)
s2 = build(t1, "120", tr)
check("a first beyond-bound read is replaced by the last in-bound value (UNCONFIRMED_HELD)", reading(s2).value == 4.0 and s2.clock_offset == co.UNCONFIRMED_HELD)
check("... published with the TIME of that in-bound reading, not the new one", reading(s2).observed_at == reading(s1).observed_at and reading(s2).observed_at < reading(build(t1, "5", engine_link.new_clock_offset_tracker())).observed_at)
t2 = T0 + timedelta(seconds=120)
s3 = build(t2, "118", tr)
check("a second beyond-bound read a minute later is CONFIRMED_OUT and stands as read", reading(s3).value == 118.0 and s3.clock_offset == co.CONFIRMED_OUT)
s4 = build(T0 + timedelta(seconds=180), "3", tr)
check("a return into the bound resets: published as read", reading(s4).value == 3.0 and s4.clock_offset == co.IN_BOUND)
s5 = build(T0 + timedelta(seconds=240), "-95", tr)
check("a new beyond-bound read starts a new run and is held again", reading(s5).value == 3.0 and s5.clock_offset == co.UNCONFIRMED_HELD)
plain = build(t1, "120", None)
check("without a tracker every reading stands as read (the old behaviour) and the verdict is None", reading(plain).value == 120.0 and plain.clock_offset is None)
first = build(T0, "120", engine_link.new_clock_offset_tracker())
check("a beyond-bound first read with nothing to hold stands (fail closed)", reading(first).value == 120.0 and first.clock_offset == co.UNCONFIRMED_NO_HOLD)
tr2 = engine_link.new_clock_offset_tracker()
build(T0, "4", tr2)
late = build(T0 + timedelta(seconds=co.HOLD_MAX_S + 1), "120", tr2)
check("an in-bound reading older than the hold limit is not held", reading(late).value == 120.0 and late.clock_offset == co.UNCONFIRMED_NO_HOLD)
tr3 = engine_link.new_clock_offset_tracker()
build(T0, "4", tr3)
same = build(T0 + timedelta(seconds=60), "unavailable", tr3)
check("an unreadable offset is no reading: not published, the memory is kept, the verdict stays None",
      all(r.key != KEY for r in same.site_readings) and same.clock_offset is None and tr3.memory.good is not None)
after = build(T0 + timedelta(seconds=120), "120", tr3)
check("... and the held value is still available afterwards", reading(after).value == 4.0 and after.clock_offset == co.UNCONFIRMED_HELD)
other = [r for r in s2.site_readings if r.key != KEY]
check("only the clock offset is touched: every other reading of the held cycle equals the plain build's", sorted((r.key, str(r.value)) for r in other)
      == sorted((r.key, str(r.value)) for r in plain.site_readings if r.key != KEY))
check("the signals (snapshot) are identical with and without a tracker", build(t1, "120", engine_link.new_clock_offset_tracker()).snapshot.signals() == plain.snapshot.signals())

# ---------------------------------------------------------------- [2] what the quality layer sees
print("[2] the quality layer")
DS = sd.DecisionSet.from_mapping(H.owner_decisions(), source="site_local")


def ages_for(src, now):
    inp = CycleInputs(now=now, snapshot=src.snapshot, site_readings=src.site_readings, decisions=DS, site_facts=SiteFacts(6.0, 51.5, -0.1))
    return assess_inputs(inp)


qh = ages_for(s2, t1)
check("the held reading is judged like any configuration-poll reading: fresh by the liveness times, its value in bound",
      qh.ages[KEY].fresh is True and qh.ages[KEY].value == 4.0, str(qh.ages.get(KEY)))
qp = ages_for(plain, t1)
check("without the hold the same cycle sees the beyond-bound value (the old behaviour)", qp.ages[KEY].value == 120.0)
qc = ages_for(s3, t2)
check("a confirmed offset reaches the quality layer as read", qc.ages[KEY].value == 118.0)
codes_held = {f.code for f in qh.findings}
codes_plain = {f.code for f in qp.findings}
check("INVERTER_CLOCK_OFFSET (the WARN beyond the bound) is raised for the plain cycle and not for the held one",
      ("INVERTER_CLOCK_OFFSET" in codes_plain) and ("INVERTER_CLOCK_OFFSET" not in codes_held), f"plain {sorted(codes_plain)[:6]} held {sorted(codes_held)[:6]}")
check("... and for the confirmed cycle again", "INVERTER_CLOCK_OFFSET" in {f.code for f in qc.findings})

# ---------------------------------------------------------------- [3] the engine job
print("[3] the engine job")
check("the job's tracker is optional and defaults to None", engine_link.EngineJob.__dataclass_fields__["clock_offset"].default is None)
check("SourceResult's verdict defaults to None (every existing constructor still works)", sources.SourceResult.__dataclass_fields__["clock_offset"].default is None)
import inspect  # noqa: E402
src_link = inspect.getsource(engine_link.compute)
check("compute() passes the job's tracker to build_sources and shows the verdict word in the diagnostics", "clock_offset=job.clock_offset" in src_link and '"clock_offset": src.clock_offset' in src_link)
coord = (Path(__file__).resolve().parents[1] / "coordinator.py").read_text(encoding="utf-8")
check("the coordinator keeps one tracker and hands it to the cycle's job", "self._clock_offset = engine_link.new_clock_offset_tracker()" in coord and "clock_offset=self._clock_offset)" in coord)
check("the diagnostics job copy carries NO tracker (the download never moves the memory)", "history_reuse=None, previous=None, clock_offset=None)" in coord)
ghost = (Path(__file__).resolve().parents[1] / "runtime" / "ghost_link.py").read_text(encoding="utf-8")
check("the Ghost's own build_sources call passes no tracker", "clock_offset" not in ghost)

# ---------------------------------------------------------------- [4] vocabulary untouched
print("[4] the note vocabulary and the boundaries")
check("no new source-note code: the verdict word is not a note", "CLOCK_OFFSET_HELD" not in sources.SOURCE_NOTE_CODES and not any(KEY == n[0] and n[1] in co.VERDICTS for n in s2.notes))
check("held and confirmed cycles make no note about the offset", all(n[0] != KEY for n in s2.notes + s3.notes))
mods = [(n.names[0].name if isinstance(n, ast.Import) else (n.module or "")).split(".")[0]
        for n in ast.walk(ast.parse((Path(sources.__file__)).read_text(encoding="utf-8"))) if isinstance(n, (ast.Import, ast.ImportFrom))]
check("sources.py imports no network, process, database or Home Assistant module", not set(mods) & {"socket", "http", "urllib", "subprocess", "sqlite3", "requests", "homeassistant", "os"}, str(mods))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the runtime clock-offset suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all runtime clock-offset checks passed")
