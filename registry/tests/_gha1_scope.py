"""gha1 (Gentle charge, Home Assistant side: plan hand-over, guarded start, alerts; Phase 2 step B; offline, nothing installed, nothing armed). ADDED: the package, its suite and the two integration suites (firmware contract, plan acceptance).
CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). FROZEN edits: the FB-B3 esphome-caller list of registry/tests/test_fallback_recovery_dashboard.py
(acs0 amended the same suite earlier: acs0's own round trip therefore reads it as of acs0, in test_ecco_tou_target_soc_edit.py) and, from owner decision 8 of 3 Dec 2026
(Skip tonight must clearly prevent a Gentle charge start for that night; it need not cancel the inverter's own time-of-use charging), the Energy Actions card README
(one changed paragraph) and the card's rebuilt dist bundle (16 changed texts and 156 minifier renames). The card's source files that wording touches (controls.ts,
present.ts, plan-core's overrides.ts and overridePolicy.ts and their tests) are epc1 / epc2 added files or lie outside every pinned set, so they need no reverter.
ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus
operation; the package writes no inverter register and no dongle number: its only device-side calls are the dongle's plan action, the dongle's own Gentle write-enable
switch, the dongle's own START button, helper writes and persistent notifications (the suite pins this); it never presses END.

Same technique as the earlier post-export scope modules: the verbatim manifest edit is held HERE as an exact (before, after) pair, round-trip-checked, and the reverter raises
unless the edit is present exactly once. The post-export chain entry `gha1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES; registry/tests/_pex.py) carries it; its
fingerprint is sealed with _pex.sealed and must be sealed again if another entry merges first.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'gha1'

ADDED_FILES = frozenset({
    'home-assistant/packages/ecco_gentle_charge.yaml',
    'home-assistant/tests/test_ecco_gentle_charge_package.py',
    'home-assistant/tests/test_ecco_gentle_firmware_contract.py',
    'home-assistant/tests/test_ecco_gentle_plan_acceptance.py',
    'registry/tests/_gha1_scope.py',
})


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    n = text.count(find)
    if n != 1:
        raise AssertionError(f"{ID} scope: {what} must be {state} exactly once, found {n}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def _revert(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in reversed(list(enumerate(edits))):
        out = _swap(out, after, before, f"{what} edit {k}", "present")
    for k, (before, _after) in enumerate(edits):
        n = out.count(before)
        if n != 1:
            raise AssertionError(f"{ID} scope: {what} anchor {k} must be unique once the edits are removed, found {n}x")
    return out


def _apply(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in enumerate(edits):
        if after in out:
            raise AssertionError(f"{ID} scope: {what} edit {k} is already present")
        out = _swap(out, before, after, f"{what} anchor {k}", "found")
    return out


# ---- (chain-pinned edit) deployment/ha-manifest.yaml -------------------------------------------------------------
MANIFEST_REL = 'deployment/ha-manifest.yaml'
MANIFEST_EDITS = (
    (_blk(r"""


dashboard:
"""),
     _blk(r"""


  # Gentle charge, Home Assistant side - gha1 (Phase 2 step B; NOT installed, NOT live-proven; source / simulator only). The plan hand-over, the guarded start,
  # the alerts and the helpers for the dongle's register-230 executor. Install ONLY after the Gentle firmware flash is proven on the bench and by the owner: every
  # dongle entity it reads is absent until then and an absent entity reads UNKNOWN, so before the flash it refuses to start anything, sends nothing and raises no
  # alert. It writes no inverter register and no dongle number: it sends the plan, arms the dongle's own Gentle write enable and presses the dongle's own START
  # (never END). It reads ecco_plan_helpers.yaml's override sensor (install in the SAME deployment as, or after, it) and the live TOU entities. Install with the
  # ONE full Home Assistant restart. No scheduler: the lease is armed and started by hand.
  - source: home-assistant/packages/ecco_gentle_charge.yaml
    destination: /config/packages/ecco_gentle_charge.yaml
    method: ssh_file_copy
    restart_required: true

dashboard:
""")),
)


def pre_gha1_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly gha1's edit undone (a reverter of chain entry gha1, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_gha1_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_gha1_manifest(text: str) -> str:
    """Applies gha1's edit to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned file this entry edits, with its reverter (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_gha1_manifest,
}

# ---- (PEX frozen edit) registry/tests/test_fallback_recovery_dashboard.py: the FB-B3 list of packages that call an esphome action ------------------
# That pin said "exactly two packages call an esphome action" (the supervision heartbeat and the fallback operator actions package). The Gentle charge package
# legitimately calls ONE more: the plan action gentle_charge_set_plan. The pin now names exactly three and also requires that the new package carries no fallback token,
# so the point of the pin (no fallback logic reaches a device action outside the two declared packages) is unchanged.
RECOVERY_DASHBOARD_TEST_REL = "registry/tests/test_fallback_recovery_dashboard.py"
RECOVERY_DASHBOARD_TEST_EDITS = (
    (_blk(r"""
    check("FB-B3: exactly two packages call an esphome action: the supervision heartbeat (unchanged) and the operator actions package",
          packages_calling_esphome == sorted([HB_PKG, ACTIONS_PKG]), str(packages_calling_esphome))
"""),
     _blk(r"""
    GENTLE_PKG = "home-assistant/packages/ecco_gentle_charge.yaml"   # gha1: the Gentle charge package's ONE esphome call is the plan action; it carries no fallback logic
    check("FB-B3: exactly three packages call an esphome action: the supervision heartbeat (unchanged), the operator actions package and (gha1) the Gentle charge package, "
          "which carries no fallback token",
          packages_calling_esphome == sorted([HB_PKG, ACTIONS_PKG, GENTLE_PKG])
          and not re.search(r"fallback_profile|ecco_fallback|failback_shadow", holders[GENTLE_PKG], re.I), str(packages_calling_esphome))
""")),
)


def pre_gha1_recovery_dashboard_test(text: str) -> str:
    """registry/tests/test_fallback_recovery_dashboard.py with gha1's edit undone (a frozen reverter of chain entry gha1, PEX): its text as of the entry before."""
    return _revert(text, RECOVERY_DASHBOARD_TEST_EDITS, RECOVERY_DASHBOARD_TEST_REL)


pre_gha1_recovery_dashboard_test.edits = RECOVERY_DASHBOARD_TEST_EDITS   # the PEX contract: exact (before, after) pairs


def add_gha1_recovery_dashboard_test(text: str) -> str:
    """Applies gha1's edit to registry/tests/test_fallback_recovery_dashboard.py as of the entry before (the round trip)."""
    return _apply(text, RECOVERY_DASHBOARD_TEST_EDITS, RECOVERY_DASHBOARD_TEST_REL)


# ---- (PEX frozen edit) the card README (owner decision 8: Skip tonight and the guarded Gentle charge start) ----------------------------------------
# 3 Dec 2026: the Quick overrides paragraph now says that the overrides hold back ECCO's own guarded Gentle charge start as well as the export starts, that Skip
# tonight is refused by the guarded Gentle start with the reason SKIP_TONIGHT, and that Skip tonight holds back a START only. The pair runs from the README as ecf1
# declares it (the entries between ecf1 and gha1 edit no card README) to the README after this change; its checkpoint is stated in _scope_chain.py.
README_REL = 'frontend/ecco-energy-actions-card/README.md'
README_EDITS = (
    (_blk(r"""
override holds back ECCO's own scheduled and guarded export starts; it does not stop the battery charging or discharging and it does not
stop the dongle's own Start button. Prepare for power cut also sets the reserve ECCO's plan uses (the larger of your own reserve and the
"""),
     _blk(r"""
override holds back ECCO's own scheduled and guarded export starts and ECCO's own guarded Gentle charge start; it does not stop the battery charging or discharging and it does not
stop the dongle's own Start button. The Gentle charge start is the guarded start script of `home-assistant/packages/ecco_gentle_charge.yaml` (offline, not installed
yet): it refuses while any override is active, Skip tonight included (reason `SKIP_TONIGHT`: it presses nothing and says that tonight's Gentle charge was not started).
Skip tonight holds back a START only: it does not stop an export or a Gentle charge that is already running and it does not change the inverter's own
time-of-use charging. Prepare for power cut also sets the reserve ECCO's plan uses (the larger of your own reserve and the
""")),
)


def pre_gha1_readme(text: str) -> str:
    """frontend/ecco-energy-actions-card/README.md with exactly gha1's edit undone (a frozen reverter of chain entry gha1, PEX): its text as of the entry before."""
    return _revert(text, README_EDITS, README_REL)


pre_gha1_readme.edits = README_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_gha1_readme(text: str) -> str:
    """Applies gha1's edit to frontend/ecco-energy-actions-card/README.md as of the entry before (the round trip)."""
    return _apply(text, README_EDITS, README_REL)



# ---- (PEX frozen edit) the rebuilt bundle (owner decision 8) ---------------------------------------------------------------------------------
# 3 Dec 2026: the card's wording for Skip tonight (src/plan/controls.ts and src/plan/present.ts) changed, and so did the minifier's single-letter names that the changed
# strings shift. The pairs run from the bundle epc4 declares (sha256 8aa9e136...) to the bundle the sources build now (esbuild 0.28.1, `node build.mjs`, LF); a pair is a
# changed region widened with context until its text occurs exactly once and the apply and revert round trips hold. Of the 172 pairs, 16 change text (the override
# wording of controls.ts and present.ts, including the fold "What quick overrides do", and the Skip tonight rationale of plan-core's overridePolicy.ts) and 156 are the minifier's renames of short names that the
# longer strings shift. The card's behaviour, its closed list of service calls and the three declared ids are unchanged. The new bundle checkpoint is stated in
# _scope_chain.py.
DIST_REL = 'frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js'
DIST_EDITS = (
    # 001
    ('r Nr=',
     'r Or='),
    # 002
    ('?Nr',
     '?Or'),
    # 003
    ('akMap,Pe=clas',
     'akMap,Re=clas'),
    # 004
    ('new Pe(ty',
     'new Re(ty'),
    # 005
    ('new Pe(t,',
     'new Re(t,'),
    # 006
    (':Or',
     ':Nr'),
    # 007
    ('pport,Re=(e,n',
     'pport,Pe=(e,n'),
    # 008
    ('!Or',
     '!Nr'),
    # 009
    ('rty(Re("e',
     'rty(Pe("e'),
    # 010
    ('rty(Re("f',
     'rty(Pe("f'),
    # 011
    ('rty(Re("p',
     'rty(Pe("p'),
    # 012
    (',te[Re("e',
     ',te[Pe("e'),
    # 013
    (',te[Re("f',
     ',te[Pe("f'),
    # 014
    ('),r]},Ne=clas',
     '),r]},Oe=clas'),
    # 015
    ('ew Oe(i',
     'ew Ne(i'),
    # 016
    ('t++}},Oe=clas',
     't++}},Ne=clas'),
    # 017
    ('=Ne',
     '=Oe'),
    # 018
    ('t=new Ne(n)),',
     't=new Oe(n)),'),
    # 019
    ('(Ne',
     '(Oe'),
    # 020
    ('e,Oe)',
     'e,Ne)'),
    # 021
    ('a=new Oe(n.in',
     'a=new Ne(n.in'),
    # 022
    ('}}var Pn=["re',
     '}}var Rn=["re'),
    # 023
    ('on Rn(e',
     'on Pn(e'),
    # 024
    ('=Pn',
     '=Rn'),
    # 025
    ('?Pn',
     '?Rn'),
    # 026
    ('rn Rn(n',
     'rn Pn(n'),
    # 027
    ('<Rn',
     '<Pn'),
    # 028
    ('ction Nn(e,n,',
     'ction On(e,n,'),
    # 029
    ('))}function Pt(e){return!',
     '))}function Rt(e){return!'),
    # 030
    ('))}function Rt(e){return ',
     '))}function Pt(e){return '),
    # 031
    ('ction On(e,n)',
     'ction Nn(e,n)'),
    # 032
    ('ction Nt(e){l',
     'ction Ot(e){l'),
    # 033
    ('),Ot=',
     '),Nt='),
    # 034
    ('=Ot',
     '=Nt'),
    # 035
    ('t,Ot.',
     't,Nt.'),
    # 036
    ('eturn Ot[t]??',
     'eturn Nt[t]??'),
    # 037
    ('0,P=1',
     '0,R=1'),
    # 038
    ('<P&',
     '<R&'),
    # 039
    ('(P=',
     '(R='),
    # 040
    ('),R=y',
     '),P=y'),
    # 041
    (');if(!R.ok)re',
     ');if(!P.ok)re'),
    # 042
    ('ed ("+R.why+"',
     'ed ("+P.why+"'),
    # 043
    ('ction Pa(e,n)',
     'ction Ra(e,n)'),
    # 044
    ('r Ra=',
     'r Pa='),
    # 045
    ('f Ra)',
     'f Pa)'),
    # 046
    (',Pa',
     ',Ra'),
    # 047
    ('nd the overnight ch',
     'nd Gentle ch'),
    # 048
    ('ge, ',
     "ge start (the inverter's own charging is unchanged), "),
    # 049
    (',Na',
     ',Oa'),
    # 050
    (':Na',
     ':Oa'),
    # 051
    (' Oa',
     ' Na'),
    # 052
    ('.Oa',
     '.Na'),
    # 053
    ('l,P=a',
     'l,R=a'),
    # 054
    ('rge.powerW",P,"The charge',
     'rge.powerW",R,"The charge'),
    # 055
    ('1,R=o',
     '1,P=o'),
    # 056
    ('ort.powerW",R,"The export',
     'ort.powerW",P,"The export'),
    # 057
    (',N)',
     ',O)'),
    # 058
    (':N,',
     ':O,'),
    # 059
    (',N,',
     ',O,'),
    # 060
    (' O ',
     ' N '),
    # 061
    ('[O]',
     '[N]'),
    # 062
    ('(ot(O,"ar',
     '(ot(N,"ar'),
    # 063
    ('ot(O,"b',
     'ot(N,"b'),
    # 064
    (':N&',
     ':O&'),
    # 065
    ('&ot(O,"ar',
     '&ot(N,"ar'),
    # 066
    ('){let N=g[k];',
     '){let O=g[k];'),
    # 067
    ('(N.',
     '(O.'),
    # 068
    ('|N.',
     '|O.'),
    # 069
    ('d:N.o',
     'd:O.o'),
    # 070
    ('>{let N=g[k],',
     '>{let O=g[k],'),
    # 071
    ('],O=Q',
     '],N=Q'),
    # 072
    ('&N.',
     '&O.'),
    # 073
    ('path:k,label:O.label,unit:O.unit,known:!',
     'path:k,label:N.label,unit:N.unit,known:!'),
    # 074
    (' "+O.mi',
     ' "+N.mi'),
    # 075
    (' "+O.ma',
     ' "+N.ma'),
    # 076
    ('O.label,unit:O.unit,known:N',
     'N.label,unit:N.unit,known:O'),
    # 077
    ('.N.',
     '.O.'),
    # 078
    ('n:N.r',
     'n:O.r'),
    # 079
    (' k=[],N=ee=>g',
     ' k=[],O=ee=>g'),
    # 080
    ('ee=N("c',
     'ee=O("c'),
    # 081
    ('Me=N("c',
     'Me=O("c'),
    # 082
    ('be=N("c',
     'be=O("c'),
    # 083
    ('ee=N("e',
     'ee=O("e'),
    # 084
    ('Me=N("e',
     'Me=O("e'),
    # 085
    ('be=N("e',
     'be=O("e'),
    # 086
    ('t=N("',
     't=O("'),
    # 087
    ('l,O=s',
     'l,N=s'),
    # 088
    (';O&',
     ';N&'),
    # 089
    ('j(n,O.fpA',
     'j(n,N.fpA'),
    # 090
    ('j(n,O.fpO',
     'j(n,N.fpO'),
    # 091
    ('j(n,O.fpS',
     'j(n,N.fpS'),
    # 092
    ('(O&',
     '(N&'),
    # 093
    ('j(n,O.dgA',
     'j(n,N.dgA'),
    # 094
    ('j(n,O.dgO',
     'j(n,N.dgO'),
    # 095
    ('j(n,O.dgS',
     'j(n,N.dgS'),
    # 096
    ('n,P=i',
     'n,R=i'),
    # 097
    (');if(!P.ok)t.',
     ');if(!R.ok)t.'),
    # 098
    ('h(P.r',
     'h(R.r'),
    # 099
    ('-P.',
     '-R.'),
    # 100
    (':P.',
     ':R.'),
    # 101
    ('},R=!',
     '},P=!'),
    # 102
    ('),R=!',
     '),P=!'),
    # 103
    ('}R&',
     '}P&'),
    # 104
    ('t starts or raise ',
     't starts and its guarded Gentle charge start, or raise '),
    # 105
    ('ort starts or raises',
     'ort starts and its guarded Gentle charge start, or raises'),
    # 106
    ('starts are held;',
     'starts and its guarded Gentle charge start are held;'),
    # 107
    (' starts tonight ',
     ' starts and its guarded Gentle charge start tonight '),
    # 108
    ('eld; charging c',
     "eld; the inverter's own time-of-use charging and any export or charge already running c"),
    # 109
    ('nues.",',
     'nue.",'),
    # 110
    ('ort starts are held.',
     'ort starts and its guarded Gentle charge start are held.'),
    # 111
    ('ction Pi(e,n,',
     'ction Ri(e,n,'),
    # 112
    ('ction Ri(e,n=',
     'ction Pi(e,n='),
    # 113
    ('{Pi',
     '{Ri'),
    # 114
    ('rn Ri(o',
     'rn Pi(o'),
    # 115
    (' Ni',
     ' Oi'),
    # 116
    (',Oi',
     ',Ni'),
    # 117
    (',text:Oi+" No',
     ',text:Ni+" No'),
    # 118
    (',text:Ni}}fun',
     ',text:Oi}}fun'),
    # 119
    ('>{let P=n.act',
     '>{let R=n.act'),
    # 120
    (')}let R=n.hel',
     ')}let P=n.hel'),
    # 121
    ('=P|',
     '=R|'),
    # 122
    ('ctive:P!==nul',
     'ctive:R!==nul'),
    # 123
    ('eText:P?"Acti',
     'eText:R?"Acti'),
    # 124
    ('til "+P.expir',
     'til "+R.expir'),
    # 125
    ('Z(P.r',
     'Z(R.r'),
    # 126
    ('":R?H',
     '":P?H'),
    # 127
    ('(R,',
     '(P,'),
    # 128
    (',held:R!==nul',
     ',held:P!==nul'),
    # 129
    ('note:(P?P.note:',
     'note:(R?R.note:'),
    # 130
    ('.note:R?R.note:',
     '.note:P?P.note:'),
    # 131
    (':P|',
     ':R|'),
    # 132
    ('|R?',
     '|P?'),
    # 133
    ('d export starts. It does not s',
     "d export starts and ECCO's own guarded Gentle charge start. It does not s"),
    # 134
    ('ght. I',
     "ght and ECCO's own guarded Gentle charge start tonight. It does not stop an export or a Gentle charge that is already running, and it does not change the inverter's own time-of-use charging. I"),
    # 135
    ('n export starts. It does not c',
     "n export starts and ECCO's own guarded Gentle charge start. It does not c"),
    # 136
    ('rts.",',
     'rts and its Gentle charge start.",'),
    # 137
    ('s tonight."',
     's and its Gentle charge start tonight. The inverter\'s own charging is not changed."'),
    # 138
    ('rts. N',
     'rts and its Gentle charge start. N'),
    # 139
    ('n Pr(',
     'n Rr('),
    # 140
    ('r Rr=',
     'r Pr='),
    # 141
    ('oid 0,Pr(t=>t',
     'oid 0,Rr(t=>t'),
    # 142
    ('{Nn',
     '{On'),
    # 143
    ('0,P=t',
     '0,R=t'),
    # 144
    ('P?.state),R',
     'R?.state),P'),
    # 145
    ('n:R,s',
     'n:P,s'),
    # 146
    ('rEntity:P,stagedD',
     'rEntity:R,stagedD'),
    # 147
    ('rLaterPanel(t){let r=y(this._entityState(t.armed)),a=Rt(r),i=this._entityState(t.start),o=fe(i),s=this._ent',
     'rLaterPanel(t){let r=y(this._entityState(t.armed)),a=Pt(r),i=this._entityState(t.start),o=fe(i),s=this._ent'),
    # 148
    ('),P=M',
     '),R=M'),
    # 149
    ('x=Pt(',
     'x=Rt('),
    # 150
    ('{R=',
     '{P='),
    # 151
    (',R.',
     ',P.'),
    # 152
    ('l,onPreview:R=>this._pend',
     'l,onPreview:P=>this._pend'),
    # 153
    ('r=R,onCommit:R=>',
     'r=P,onCommit:P=>'),
    # 154
    ('r",R,t.',
     'r",P,t.'),
    # 155
    ('s,onPreview:R=>this._pend',
     's,onPreview:P=>this._pend'),
    # 156
    ('n=R,onCommit:R=>',
     'n=P,onCommit:P=>'),
    # 157
    ('n",R,t.',
     'n",P,t.'),
    # 158
    ('{P|',
     '{R|'),
    # 159
    ('a?Nt(',
     'a?Ot('),
    # 160
    ('(On',
     '(Nn'),
    # 161
    ('ower),P=this.',
     'ower),R=this.'),
    # 162
    ('_?.state),R=this._pen',
     '_?.state),P=this._pen'),
    # 163
    ('c??S(P?.sta',
     'c??S(R?.sta'),
    # 164
    ('c:R,s',
     'c:P,s'),
    # 165
    ('cEntity:P,stagedD',
     'cEntity:R,stagedD'),
    # 166
    ('pLaterPanel(t){let r=y(this._entityState(t.armed)),a=Rt(r),i=this._entityState(t.start),o=fe(i),s=this._ent',
     'pLaterPanel(t){let r=y(this._entityState(t.armed)),a=Pt(r),i=this._entityState(t.start),o=fe(i),s=this._ent'),
    # 167
    ('E=Pt(',
     'E=Rt('),
    # 168
    ('l,P=_',
     'l,R=_'),
    # 169
    ('!P}',
     '!R}'),
    # 170
    ('r?Nt(',
     'r?Ot('),
    # 171
    ('s=[_r,Rr,de`\n',
     's=[_r,Pr,de`\n'),
    # 172
    ('export starts and, for Prepare',
     "export starts and its guarded Gentle charge start and, for Prepare"),
)


def pre_gha1_bundle(text: str) -> str:
    """frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js with exactly gha1's edits undone (a frozen reverter of chain entry gha1, PEX): its text as of the entry before."""
    return _revert(text, DIST_EDITS, DIST_REL)


pre_gha1_bundle.edits = DIST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_gha1_bundle(text: str) -> str:
    """Applies gha1's edits to frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js as of the entry before (the round trip)."""
    return _apply(text, DIST_EDITS, DIST_REL)


# Every frozen file gha1 edits, with its reverter (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    RECOVERY_DASHBOARD_TEST_REL: pre_gha1_recovery_dashboard_test,
    README_REL: pre_gha1_readme,
    DIST_REL: pre_gha1_bundle,
}
