"""rpn1 (the Energy Actions card's reserve panel: your reserve, the reserve ECCO's plan uses and what the inverter's floor registers read, with ONE guarded control that asks the reserve set
script to change your reserve; offline, nothing installed). FROZEN edits (PEX): the card's README.md (one added paragraph), src/config.ts (one optional setting, plan.reserve_panel), src/ecco-energy-actions-card.ts
(the panel's renderer, its page state and its one guarded sender, a call that is not exactly the reserve script call is dropped) and the rebuilt dist/ecco-energy-actions-card.js (the pairs run from the bundle the
chain declares before this entry, which is the live-equivalent bundle 2345384a (main @ 66421633), to the bundle the sources build; they were regenerated from the real diff when the
branch was merged into the v1 control branch, because the Gentle work had changed the bundle since epc4). ADDED: the panel's three sources under src/plan/ (reserveActions.ts, the one caller file and the one closed allow-list; reserveModel.ts, every wording and
decision; reservePanel.ts, the Lit view), the card's two new suites and two support files, and this module. They are declared so that the card-folder pins read them as not part of the pub0-era folder. ZERO chain-pinned
edit, ZERO firmware, Home Assistant package, deployment, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation. The panel adds no service call of its own beyond script.turn_on on the one
guarded reserve script: the plan call allow-list (planActions.ts) is untouched and refuses that call, the new allow-list refuses every plan call, the panel's controls are three clicks and one input, and with plan.reserve_panel
absent (or anything but true) the card renders byte for byte as before.

WHAT THE BUNDLE CHANGE IS (measured, not assumed; the evidence is in the pull request text; written when the entry stood on epc4, and the bundle it now starts from is described above). The bundle this entry started from was the one epc4 declares: the card sources of the live card (the D2 tree) plus the Gentle
plan-core files, whose constants the bundler keeps although the card never reads them. This entry adds the panel on top of that. With the two plan-core files the Gentle work changed put back to the live card's text, the
sources of this entry build exactly the live-equivalent bundle plus the panel; with them as they are the bundle also carries the Gentle constants (the same inert data epc4 declares).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as the single source of truth, as an exact (before, after) pair generated from the real diff and round-trip-checked (apply then
revert reproduces both texts byte for byte), and each reverter raises unless each of its edits is present exactly once. The post-export chain entry rpn1 (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES;
registry/tests/_pex.py) carries them; its fingerprint is sealed with _pex.sealed and must be sealed again if another entry merges before it (its parent is rrs1, the reserve set script, on which this change is stacked).

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'rpn1'

ADDED_FILES = frozenset({
    'frontend/ecco-energy-actions-card/src/plan/reserveActions.ts',
    'frontend/ecco-energy-actions-card/src/plan/reserveModel.ts',
    'frontend/ecco-energy-actions-card/src/plan/reservePanel.ts',
    'frontend/ecco-energy-actions-card/test/reservePanel.test.ts',
    'frontend/ecco-energy-actions-card/test/reservePanelMutants.test.ts',
    'frontend/ecco-energy-actions-card/test/support/reserveFixtures.ts',
    'frontend/ecco-energy-actions-card/test/support/reservePanelProbe.ts',
    'registry/tests/_rpn1_scope.py',
})

import hashlib


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


# ---- (PEX frozen edit) frontend/ecco-energy-actions-card/README.md --------------------
README_REL = 'frontend/ecco-energy-actions-card/README.md'
README_EDITS = (
    # 001
    ('off the card renders exactly as before.\n\n**Guarded manual Dump to Grid start.** ',
     'off the card renders exactly as before.\n\n**Reserve panel (opt-in; offline, nothing installed).** With `plan.reserve_panel: true` (and `show_plan: true`) the Plan section also shows your reserve, the\nreserve ECCO\'s plan uses, and what the inverter\'s floor registers read: the reserve floor read-back (MATCH, BELOW, ABOVE, PENDING or UNREADABLE, each in words, with\nits reason and its warning sensor). `plan.reserve` must be `input_number.ecco_minimum_reserve_soc`, the helper the reserve script writes. A register is not\nbehaviour: the panel never says that the inverter keeps your reserve, and while the registers read below it the panel says that your reserve is a setting inside\nECCO and the inverter has not been set to it. One number field and one button change your reserve. They call `script.turn_on` on the guarded reserve set script\n(`home-assistant/packages/ecco_reserve_control.yaml`) and on nothing else: `src/plan/reserveActions.ts` is the closed list, the card drops any other call, and the\nplan allow-list above refuses this one. A raise is one press. A lowering (below your reserve, or below the reserve the plan uses now) needs a second, separate Confirm\nafter the card says what changes; the first press sends nothing. The script checks again, writes only the reserve helper and leaves a result text; the card shows that\ntext verbatim, and says "Confirmed" only when your reserve reads the requested value afterwards. The control is switched off, with the reason, when the script, your\nreserve or its range, the script\'s result text, or the floor read-back (both sensors, and they must agree) cannot be read. Absent, `false` or any other value of\n`reserve_panel`: the card renders exactly as before (pinned by the golden renders and by a test that takes the panel\'s text out of the section).\n\n```yaml\nplan:\n  reserve: input_number.ecco_minimum_reserve_soc\n  reserve_panel: true                   # optional, default off\n```\n\n**Guarded manual Dump to Grid start.** '),
)


def pre_rpn1_readme(text: str) -> str:
    """frontend/ecco-energy-actions-card/README.md with exactly rpn1's edits undone (a frozen reverter of chain entry rpn1, PEX): its text as of the entry before."""
    return _revert(text, README_EDITS, README_REL)


pre_rpn1_readme.edits = README_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rpn1_readme(text: str) -> str:
    """Applies rpn1's edits to frontend/ecco-energy-actions-card/README.md as of the entry before (the round trip)."""
    return _apply(text, README_EDITS, README_REL)


# ---- (PEX frozen edit) frontend/ecco-energy-actions-card/src/config.ts --------------------
CONFIG_REL = 'frontend/ecco-energy-actions-card/src/config.ts'
CONFIG_EDITS = (
    # 001
    ('morrow" | "fresh" | "paused", string>>;\n}\n\nexport interface EccoEnergyActionsCar',
     'morrow" | "fresh" | "paused", string>>;\n  /**\n   * Default false. When exactly `true` (and `show_plan` is true) the plan section also shows the reserve panel: your reserve, the reserve ECCO\'s plan uses,\n   * what the inverter\'s floor registers read, and one control that asks the guarded reserve script to change your reserve. `reserve` above must then be\n   * the owner\'s reserve helper that script writes. The panel calls ONLY that script. Absent, false or any other value: the card renders exactly as before.\n   */\n  reserve_panel?: boolean;\n}\n\nexport interface EccoEnergyActionsCar'),
)


def pre_rpn1_config(text: str) -> str:
    """frontend/ecco-energy-actions-card/src/config.ts with exactly rpn1's edits undone (a frozen reverter of chain entry rpn1, PEX): its text as of the entry before."""
    return _revert(text, CONFIG_EDITS, CONFIG_REL)


pre_rpn1_config.edits = CONFIG_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rpn1_config(text: str) -> str:
    """Applies rpn1's edits to frontend/ecco-energy-actions-card/src/config.ts as of the entry before (the round trip)."""
    return _apply(text, CONFIG_EDITS, CONFIG_REL)


# ---- (PEX frozen edit) frontend/ecco-energy-actions-card/src/ecco-energy-actions-card.ts --------------------
SRC_REL = 'frontend/ecco-energy-actions-card/src/ecco-energy-actions-card.ts'
SRC_EDITS = (
    # 001
    ('iceCall } from "./plan/planActions.ts";\n\n// Minimal shape of the pieces of `hass',
     'iceCall } from "./plan/planActions.ts";\nimport { isReserveServiceCall } from "./plan/reserveActions.ts";\nimport type { ReserveServiceCall } from "./plan/reserveActions.ts";\nimport { newReserveCell, renderReservePanel } from "./plan/reservePanel.ts";\n\n// Minimal shape of the pieces of `hass'),
    # 002
    ('() private _track: Track | null = null;\n\n  private _confirmTimer?: ReturnType<ty',
     "() private _track: Track | null = null;\n\n  /** The reserve panel's page state (what was typed, the lowering text shown, the last request sent). Plain data; the panel asks for a redraw itself. */\n  private _reserveCell = newReserveCell();\n\n  private _confirmTimer?: ReturnType<ty"),
    # 003
    ('erPlan() {\n    return renderPlanSection(this._config, this.hass?.states, undefined, renderPlanControls((call) => this._callPlanService(call)));\n  }\n\n  /** The only way the plan sect',
     'erPlan() {\n    return renderPlanSection(\n      this._config,\n      this.hass?.states,\n      undefined,\n      renderPlanControls((call) => this._callPlanService(call)),\n      renderReservePanel((call) => this._callReserveService(call), () => this.requestUpdate(), this._reserveCell),\n    );\n  }\n\n  /** The only way the plan sect'),
    # 004
    ('?.dump_to_grid?.guarded_start)) return;\n    this._callService(call.domain, call.',
     '?.dump_to_grid?.guarded_start)) return;\n    this._callService(call.domain, call.service, call.data as Record<string, unknown>);\n  }\n\n  /** The only way the reserve panel (`plan.reserve_panel`) reaches Home Assistant: a call that is not exactly the one guarded reserve script call is dropped. */\n  private _callReserveService(call: ReserveServiceCall): void {\n    if (!isReserveServiceCall(call)) return;\n    this._callService(call.domain, call.'),
)


def pre_rpn1_entry(text: str) -> str:
    """frontend/ecco-energy-actions-card/src/ecco-energy-actions-card.ts with exactly rpn1's edits undone (a frozen reverter of chain entry rpn1, PEX): its text as of the entry before."""
    return _revert(text, SRC_EDITS, SRC_REL)


pre_rpn1_entry.edits = SRC_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rpn1_entry(text: str) -> str:
    """Applies rpn1's edits to frontend/ecco-energy-actions-card/src/ecco-energy-actions-card.ts as of the entry before (the round trip)."""
    return _apply(text, SRC_EDITS, SRC_REL)


# ---- (PEX frozen edit) frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js --------------------
DIST_REL = 'frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js'
DIST_EDITS = (
    # 001
    ('var Jr=Object.',
     'var ka=Object.'),
    # 002
    ('rty;var Qr=Object.',
     'rty;var Ra=Object.'),
    # 003
    ('tor;var I=(e,n,t,',
     'tor;var W=(e,n,t,'),
    # 004
    ('oid 0:r?Qr(n,t):n,i=e.length-1,o;i>=0;i--)(o=e[i])&&(a=(r?o(n,t,a):o(a))||a)',
     'oid 0:r?Ra(n,t):n,o=e.length-1,i;o>=0;o--)(i=e[o])&&(a=(r?i(n,t,a):i(a))||a)'),
    # 005
    ('n r&&a&&Jr(n,t,a),a};var ze=globalThis,Ye=ze.ShadowRoot&&(ze.ShadyCS',
     'n r&&a&&ka(n,t,a),a};var Je=globalThis,Qe=Je.ShadowRoot&&(Je.ShadyCS'),
    # 006
    ('void 0||ze.ShadyCS',
     'void 0||Je.ShadyCS'),
    # 007
    ('ototype,dt=Symbol(),on=new WeakMap,Pe=class{c',
     'ototype,bt=Symbol(),bn=new WeakMap,Ce=class{c'),
    # 008
    ('=!0,r!==dt)throw E',
     '=!0,r!==bt)throw E'),
    # 009
    ('is.t;if(Ye&&n===vo',
     'is.t;if(Qe&&n===vo'),
    # 010
    ('1;r&&(n=on.get(t))',
     '1;r&&(n=bn.get(t))'),
    # 011
    ('ext),r&&on.set(t,n',
     'ext),r&&bn.set(t,n'),
    # 012
    ('sText}},sn=e=>new Pe(typeof ',
     'sText}},vn=e=>new Ce(typeof '),
    # 013
    (',void 0,dt),ne=(e,...n',
     ',void 0,bt),J=(e,...n'),
    # 014
    ('ce((r,a,i)=>r+(o=>{if(o._$cssRe',
     'ce((r,a,o)=>r+(i=>{if(i._$cssRe'),
    # 015
    (')return o.cssText',
     ')return i.cssText'),
    # 016
    ('(typeof o=="numbe',
     '(typeof i=="numbe'),
    # 017
    (')return o;throw E',
     ')return i;throw E'),
    # 018
    ('sult: "+o+". Use ',
     'sult: "+i+". Use '),
    # 019
    ('})(a)+e[i+1],e[0]',
     '})(a)+e[o+1],e[0]'),
    # 020
    ('urn new Pe(t,e,dt)},ln=(e,n)=>{if(Ye)e.adopt',
     'urn new Ce(t,e,bt)},_n=(e,n)=>{if(Qe)e.adopt'),
    # 021
    ('yle"),a=ze.litNonc',
     'yle"),a=Je.litNonc'),
    # 022
    ('ld(r)}},ut=Ye?e=>e:e=',
     'ld(r)}},vt=Qe?e=>e:e='),
    # 023
    (';return sn(t)})(e)',
     ';return vn(t)})(e)'),
    # 024
    (';var{is:Zr,defineProperty:ea,getOwnP',
     ';var{is:Ma,defineProperty:Ta,getOwnP'),
    # 025
    ('criptor:ta,getOwnP',
     'criptor:Aa,getOwnP'),
    # 026
    ('tyNames:na,getOwnP',
     'tyNames:Pa,getOwnP'),
    # 027
    ('Symbols:ra,getPrototypeOf:aa}=Object,qe=globalThis,cn=qe.trustedTypes,ia=cn?cn.emptyScript:"",oa=qe.reactiv',
     'Symbols:Ca,getPrototypeOf:Da}=Object,Ze=globalThis,wn=Ze.trustedTypes,Na=wn?wn.emptyScript:"",Oa=Ze.reactiv'),
    # 028
    ('Support,Te=(e,n)=>e,Ae={toAttr',
     'Support,De=(e,n)=>e,Ne={toAttr'),
    # 029
    ('ean:e=e?ia:null;br',
     'ean:e=e?Na:null;br'),
    # 030
    ('urn t}},Xe=(e,n)=>!Zr(e,n),dn={attrib',
     'urn t}},et=(e,n)=>!Ma(e,n),xn={attrib'),
    # 031
    ('tring,converter:Ae,reflect:!1,useD',
     'tring,converter:Ne,reflect:!1,useD'),
    # 032
    ('Changed:Xe};Symbol',
     'Changed:et};Symbol'),
    # 033
    ('adata"),qe.litProp',
     'adata"),Ze.litProp'),
    # 034
    ('Map;var re=class e',
     'Map;var ae=class e'),
    # 035
    ('rty(n,t=dn){if(t.s',
     'rty(n,t=xn){if(t.s'),
    # 036
    ('void 0&&ea(this.pr',
     'void 0&&Ta(this.pr'),
    # 037
    ('t:a,set:i}=ta(this.pr',
     't:a,set:o}=Aa(this.pr'),
    # 038
    ('t]},set(o){this[t]=o}};retur',
     't]},set(i){this[t]=i}};retur'),
    # 039
    ('t:a,set(o){let s=',
     't:a,set(i){let s='),
    # 040
    ('l(this);i?.call(this,o),this.r',
     'l(this);o?.call(this,i),this.r'),
    # 041
    ('get(n)??dn}static ',
     'get(n)??xn}static '),
    # 042
    ('roperty(Te("elemen',
     'roperty(De("elemen'),
    # 043
    ('n;let n=aa(this);n',
     'n;let n=Da(this);n'),
    # 044
    ('roperty(Te("finali',
     'roperty(De("finali'),
    # 045
    ('roperty(Te("proper',
     'roperty(De("proper'),
    # 046
    ('s,r=[...na(t),...ra(t)];for',
     's,r=[...Pa(t),...Ca(t)];for'),
    # 047
    ('unshift(ut(a))}els',
     'unshift(vt(a))}els'),
    # 048
    ('&t.push(ut(n));ret',
     '&t.push(vt(n));ret'),
    # 049
    (';return ln(n,this.',
     ';return _n(n,this.'),
    # 050
    ('!0){let i=(r.conv',
     '!0){let o=(r.conv'),
    # 051
    ('nverter:Ae).toAttr',
     'nverter:Ne).toAttr'),
    # 052
    ('._$Em=n,i==null?t',
     '._$Em=n,o==null?t'),
    # 053
    ('ibute(a,i),this._',
     'ibute(a,o),this._'),
    # 054
    ('=a){let i=r.getPr',
     '=a){let o=r.getPr'),
    # 055
    ('ions(a),o=typeof i.convert',
     'ions(a),i=typeof o.convert'),
    # 056
    ('tribute:i.converter}:i.convert',
     'tribute:o.converter}:o.convert'),
    # 057
    ('=void 0?i.converter:Ae;this._$',
     '=void 0?o.converter:Ne;this._$'),
    # 058
    ('a;let s=o.fromAtt',
     'a;let s=i.fromAtt'),
    # 059
    ('ibute(t,i.type);t',
     'ibute(t,o.type);t'),
    # 060
    (',r,a=!1,i){if(n!=',
     ',r,a=!1,o){if(n!='),
    # 061
    (' 0){let o=this.co',
     ' 0){let i=this.co'),
    # 062
    ('===!1&&(i=this[n]),r??=o.getProp',
     '===!1&&(o=this[n]),r??=i.getProp'),
    # 063
    ('hanged??Xe)(i,t)||r.u',
     'hanged??et)(o,t)||r.u'),
    # 064
    ('eflect&&i===this.',
     'eflect&&o===this.'),
    # 065
    ('tribute(o._$Eu(n,',
     'tribute(i._$Eu(n,'),
    # 066
    ('wrapped:i},o){r&&!(t',
     'wrapped:o},i){r&&!(t'),
    # 067
    ('j.set(n,o??t??this[n]),i!==!0||o!==void ',
     'j.set(n,i??t??this[n]),o!==!0||i!==void '),
    # 068
    ('r(let[a,i]of this',
     'r(let[a,o]of this'),
    # 069
    ('this[a]=i;this._$',
     'this[a]=o;this._$'),
    # 070
    ('r(let[a,i]of r){l',
     'r(let[a,o]of r){l'),
    # 071
    ('wrapped:o}=i,s=this[a];o!==!0||t',
     'wrapped:i}=o,s=this[a];i!==!0||t'),
    # 072
    (',void 0,i,s)}}let',
     ',void 0,o,s)}}let'),
    # 073
    ('d(n){}};re.element',
     'd(n){}};ae.element'),
    # 074
    ('yles=[],re.shadowR',
     'yles=[],ae.shadowR'),
    # 075
    ('"open"},re[Te("elemen',
     '"open"},ae[De("elemen'),
    # 076
    ('new Map,re[Te("finali',
     'new Map,ae[De("finali'),
    # 077
    ('new Map,oa?.({Reac',
     'new Map,Oa?.({Reac'),
    # 078
    ('Element:re}),(qe.reactiv',
     'Element:ae}),(Ze.reactiv'),
    # 079
    ('2");var vt=globalThis,un=e=>e,Je=vt.trustedTypes,pn=Je?Je.createP',
     '2");var kt=globalThis,yn=e=>e,tt=kt.trustedTypes,Sn=tt?tt.createP'),
    # 080
    (':void 0,vn="$lit$",le=`lit$${',
     ':void 0,An="$lit$",ce=`lit$${'),
    # 081
    ('e(2)}$`,_n="?"+le,sa=`<${_n}>`,he=document,De=()=>he.createC',
     'e(2)}$`,Pn="?"+ce,Ia=`<${Pn}>`,ge=document,Ie=()=>ge.createC'),
    # 082
    ('ent(""),Ne=e=>e===',
     'ent(""),$e=e=>e==='),
    # 083
    ('nction",_t=Array.isArray,la=e=>_t(e)||typ',
     'nction",Rt=Array.isArray,$a=e=>Rt(e)||typ'),
    # 084
    ('nction",pt=`[ \t\n\\f\\r]`,Ce=/<(?:(!',
     'nction",_t=`[ \t\n\\f\\r]`,Oe=/<(?:(!'),
    # 085
    ('/?$))/g,mn=/-->/g,hn=/>/g,pe=RegExp(`>|${pt}(?:([^\\',
     '/?$))/g,En=/-->/g,kn=/>/g,he=RegExp(`>|${_t}(?:([^\\'),
    # 086
    ('=/]+)(${pt}*=${pt}*(?:[^ ',
     '=/]+)(${_t}*=${_t}*(?:[^ '),
    # 087
    (')`,"g"),fn=/\'/g,gn=/"/g,wn=/^(?:sc',
     ')`,"g"),Rn=/\'/g,Mn=/"/g,Cn=/^(?:sc'),
    # 088
    ('tle)$/i,wt=e=>(n,.',
     'tle)$/i,Mt=e=>(n,.'),
    # 089
    ('ues:t}),c=wt(1),_o=wt(2),wo=wt(3),fe=Symbol.',
     'ues:t}),d=Mt(1),ss=Mt(2),ls=Mt(3),be=Symbol.'),
    # 090
    ('thing"),bn=new WeakMap,me=he.createT',
     'thing"),Tn=new WeakMap,fe=ge.createT'),
    # 091
    ('eWalker(he,129);function xn(e,n){if(!_t(e)||!e.',
     'eWalker(ge,129);function Dn(e,n){if(!Rt(e)||!e.'),
    # 092
    (';return pn!==void 0?pn.createH',
     ';return Sn!==void 0?Sn.createH'),
    # 093
    ('):n}var ca=(e,n)=>',
     '):n}var La=(e,n)=>'),
    # 094
    (',r=[],a,i=n===2?"',
     ',r=[],a,o=n===2?"'),
    # 095
    ('th>":"",o=Ce;for(let',
     'th>":"",i=Oe;for(let'),
    # 096
    (' l=e[s],d,u,p=-1,',
     ' l=e[s],c,u,p=-1,'),
    # 097
    ('ength&&(o.lastIndex=v,u=o.exec(l)',
     'ength&&(i.lastIndex=v,u=i.exec(l)'),
    # 098
    ('ull);)v=o.lastIndex,o===Ce?u[1]==="!--"?o=mn:u[1]!==void 0?o=hn:u[2]!==void 0?(wn.test(u[',
     'ull);)v=i.lastIndex,i===Oe?u[1]==="!--"?i=En:u[1]!==void 0?i=kn:u[2]!==void 0?(Cn.test(u['),
    # 099
    ('],"g")),o=pe):u[3]!=',
     '],"g")),i=he):u[3]!='),
    # 100
    ('oid 0&&(o=pe):o===pe?u[0]===">"?(o=a??Ce,p=-1):u',
     'oid 0&&(i=he):i===he?u[0]===">"?(i=a??Oe,p=-1):u'),
    # 101
    ('p=-2:(p=o.lastInd',
     'p=-2:(p=i.lastInd'),
    # 102
    ('.length,d=u[1],o=u[3]===void 0?pe:u[3]===\'"\'?gn:fn):o===gn||o===fn?o=pe:o===mn||o===hn?o=Ce:(o=pe,a=void ',
     '.length,c=u[1],i=u[3]===void 0?he:u[3]===\'"\'?Mn:Rn):i===Mn||i===Rn?i=he:i===En||i===kn?i=Oe:(i=he,a=void '),
    # 103
    (');let b=o===pe&&e[s+1]',
     ');let b=i===he&&e[s+1]'),
    # 104
    ('?" ":"";i+=o===Ce?l+sa:p>=0?(r.push(d),l.slice(0,p)+vn+l.slice(p)+le+b):l+le+(p===-2',
     '?" ":"";o+=i===Oe?l+Ia:p>=0?(r.push(c),l.slice(0,p)+An+l.slice(p)+ce+b):l+ce+(p===-2'),
    # 105
    ('}return[xn(e,i+(e[t]||',
     '}return[Dn(e,o+(e[t]||'),
    # 106
    ('")),r]},Oe=class e',
     '")),r]},Le=class e'),
    # 107
    ('=[];let i=0,o=0,s=n.l',
     '=[];let o=0,i=0,s=n.l'),
    # 108
    ('.parts,[d,u]=ca(n,t);if',
     '.parts,[c,u]=La(n,t);if'),
    # 109
    ('Element(d,r),me.current',
     'Element(c,r),fe.current'),
    # 110
    ('for(;(a=me.nextNod',
     'for(;(a=fe.nextNod'),
    # 111
    ('ndsWith(vn)){let v=u[o++],b=a.',
     'ndsWith(An)){let v=u[i++],b=a.'),
    # 112
    (').split(le),g=/([.?@]',
     ').split(ce),h=/([.?@]'),
    # 113
    ('1,index:i,name:g[2],stri',
     '1,index:o,name:h[2],stri'),
    # 114
    (':b,ctor:g[1]==="."?ht:g[1]==="?"?ft:g[1]==="@"?gt:we}),a.rem',
     ':b,ctor:h[1]==="."?xt:h[1]==="?"?yt:h[1]==="@"?St:Se}),a.rem'),
    # 115
    ('rtsWith(le)&&(l.pu',
     'rtsWith(ce)&&(l.pu'),
    # 116
    ('6,index:i}),a.rem',
     '6,index:o}),a.rem'),
    # 117
    ('(p));if(wn.test(a.',
     '(p));if(Cn.test(a.'),
    # 118
    ('t.split(le),v=p.le',
     't.split(ce),v=p.le'),
    # 119
    ('Content=Je?Je.emptySc',
     'Content=tt?tt.emptySc'),
    # 120
    ('nd(p[b],De()),me.nextNod',
     'nd(p[b],Ie()),fe.nextNod'),
    # 121
    ('index:++i});a.app',
     'index:++o});a.app'),
    # 122
    ('nd(p[v],De())}}}el',
     'nd(p[v],Ie())}}}el'),
    # 123
    ('.data===_n)l.push(',
     '.data===Pn)l.push('),
    # 124
    ('2,index:i});else{',
     '2,index:o});else{'),
    # 125
    ('indexOf(le,p+1))!=',
     'indexOf(ce,p+1))!='),
    # 126
    ('7,index:i}),p+=le.length-1}i++}}stat',
     '7,index:o}),p+=ce.length-1}o++}}stat'),
    # 127
    ('){let r=he.createE',
     '){let r=ge.createE'),
    # 128
    ('unction _e(e,n,t=e',
     'unction ye(e,n,t=e'),
    # 129
    ('{if(n===fe)return ',
     '{if(n===be)return '),
    # 130
    (':t._$Cl,i=Ne(n)?void',
     ':t._$Cl,o=$e(n)?void'),
    # 131
    ('uctor!==i&&(a?._$',
     'uctor!==o&&(a?._$'),
    # 132
    ('O?.(!1),i===void ',
     'O?.(!1),o===void '),
    # 133
    (':(a=new i(e),a._$',
     ':(a=new o(e),a._$'),
    # 134
    ('d 0&&(n=_e(e,a._$A',
     'd 0&&(n=ye(e,a._$A'),
    # 135
    ('),n}var mt=class{c',
     '),n}var wt=class{c'),
    # 136
    ('nScope??he).import',
     'nScope??ge).import'),
    # 137
    ('e(t,!0);me.current',
     'e(t,!0);fe.current'),
    # 138
    ('e=a;let i=me.nextNode(),o=0,s=0,l',
     'e=a;let o=fe.nextNode(),i=0,s=0,l'),
    # 139
    (' 0;){if(o===l.index){let d;l.type===2?d=new Ie(i,i.nextSib',
     ' 0;){if(i===l.index){let c;l.type===2?c=new We(o,o.nextSib'),
    # 140
    ('ype===1?d=new l.ctor(i,l.name,',
     'ype===1?c=new l.ctor(o,l.name,'),
    # 141
    ('e===6&&(d=new bt(i,this,n)',
     'e===6&&(c=new Et(o,this,n)'),
    # 142
    ('AV.push(d),l=r[++s]}o!==l?.index&&(i=me.nextNode(),o++)}return me.currentNode=he,a}p(n){',
     'AV.push(c),l=r[++s]}i!==l?.index&&(o=fe.nextNode(),i++)}return fe.currentNode=ge,a}p(n){'),
    # 143
    ('),t++}},Ie=class e',
     '),t++}},We=class e'),
    # 144
    ('this){n=_e(this,n,t),Ne(n)?n===',
     'this){n=ye(this,n,t),$e(n)?n==='),
    # 145
    ('AH&&n!==fe&&this._',
     'AH&&n!==be&&this._'),
    # 146
    ('is.T(n):la(n)?this',
     'is.T(n):$a(n)?this'),
    # 147
    ('AH!==m&&Ne(this._$',
     'AH!==m&&$e(this._$'),
    # 148
    (':this.T(he.createT',
     ':this.T(ge.createT'),
    # 149
    ('&&(r.el=Oe.createElement(xn(r.h,r.h',
     '&&(r.el=Le.createElement(Dn(r.h,r.h'),
    # 150
    ('lse{let i=new mt(a,this),o=i.u(this.',
     'lse{let o=new wt(a,this),i=o.u(this.'),
    # 151
    ('ptions);i.p(t),this.T(o),this._$AH=i}}_$AC(n){let t=bn.get(n.s',
     'ptions);o.p(t),this.T(i),this._$AH=o}}_$AC(n){let t=Tn.get(n.s'),
    # 152
    ('void 0&&bn.set(n.s',
     'void 0&&Tn.set(n.s'),
    # 153
    ('s,t=new Oe(n)),t}k(n){_t(this._$',
     's,t=new Le(n)),t}k(n){Rt(this._$'),
    # 154
    ('for(let i of n)a=',
     'for(let o of n)a='),
    # 155
    ('(this.O(De()),this.O(De()),this',
     '(this.O(Ie()),this.O(Ie()),this'),
    # 156
    (',r._$AI(i),a++;a<',
     ',r._$AI(o),a++;a<'),
    # 157
    ('){let r=un(n).nextSibling;un(n).remo',
     '){let r=yn(n).nextSibling;yn(n).remo'),
    # 158
    ('.(n))}},we=class{g',
     '.(n))}},Se=class{g'),
    # 159
    ('n,t,r,a,i){this.t',
     'n,t,r,a,o){this.t'),
    # 160
    ('options=i,r.lengt',
     'options=o,r.lengt'),
    # 161
    (',a){let i=this.strings,o=!1;if(i===void 0)n=_e(this,n,t,0),o=!Ne(n)||n!=',
     ',a){let o=this.strings,i=!1;if(o===void 0)n=ye(this,n,t,0),i=!$e(n)||n!='),
    # 162
    ('AH&&n!==fe,o&&(this.',
     'AH&&n!==be,i&&(this.'),
    # 163
    ('t s=n,l,d;for(n=i[0],l=0;l<i.length-1;l++)d=_e(this,s[',
     't s=n,l,c;for(n=o[0],l=0;l<o.length-1;l++)c=ye(this,s['),
    # 164
    ('l],t,l),d===fe&&(d=this._$AH[l]),o||=!Ne(d)||d!==this._$AH[l],d===m?n=m',
     'l],t,l),c===be&&(c=this._$AH[l]),i||=!$e(c)||c!==this._$AH[l],c===m?n=m'),
    # 165
    ('m&&(n+=(d??"")+i[l+1]),t',
     'm&&(n+=(c??"")+o[l+1]),t'),
    # 166
    ('_$AH[l]=d}o&&!a&&th',
     '_$AH[l]=c}i&&!a&&th'),
    # 167
    ('??"")}},ht=class extends we{constru',
     '??"")}},xt=class extends Se{constru'),
    # 168
    ('d 0:n}},ft=class extends we{constru',
     'd 0:n}},yt=class extends Se{constru'),
    # 169
    ('!==m)}},gt=class extends we{constru',
     '!==m)}},St=class extends Se{constru'),
    # 170
    ('n,t,r,a,i){super(n,t,r,a,i),this.t',
     'n,t,r,a,o){super(n,t,r,a,o),this.t'),
    # 171
    ('){if((n=_e(this,n,',
     '){if((n=ye(this,n,'),
    # 172
    (')??m)===fe)return;',
     ')??m)===be)return;'),
    # 173
    ('passive,i=n!==m&&',
     'passive,o=n!==m&&'),
    # 174
    ('this,r),i&&this.e',
     'this,r),o&&this.e'),
    # 175
    ('nt(n)}},bt=class{c',
     'nt(n)}},Et=class{c'),
    # 176
    ('_$AI(n){_e(this,n)}};var da=vt.litHtml',
     '_$AI(n){ye(this,n)}};var Wa=kt.litHtml'),
    # 177
    ('Support;da?.(Oe,Ie),(vt.litHtml',
     'Support;Wa?.(Le,We),(kt.litHtml'),
    # 178
    ('3");var yn=(e,n,t)',
     '3");var Nn=(e,n,t)'),
    # 179
    (' 0){let i=t?.rend',
     ' 0){let o=t?.rend'),
    # 180
    ('$=a=new Ie(n.insertBefore(De(),i),i,void 0,',
     '$=a=new We(n.insertBefore(Ie(),o),o,void 0,'),
    # 181
    (',a};var xt=globalThis,ce=class extends re{constru',
     ',a};var Tt=globalThis,de=class extends ae{constru'),
    # 182
    ('is._$Do=yn(t,this.',
     'is._$Do=Nn(t,this.'),
    # 183
    ('{return fe}};ce._$litEl',
     '{return be}};de._$litEl'),
    # 184
    ('ent$=!0,ce.finalized=!0,xt.litElem',
     'ent$=!0,de.finalized=!0,Tt.litElem'),
    # 185
    ('Element:ce});var ua=xt.litElem',
     'Element:de});var Fa=Tt.litElem'),
    # 186
    ('Support;ua?.({LitElement:ce});(xt.litElem',
     'Support;Fa?.({LitElement:de});(Tt.litElem'),
    # 187
    ('2");var Sn=e=>(n,t',
     '2");var On=e=>(n,t'),
    # 188
    ('n)};var pa={attrib',
     'n)};var Ua={attrib'),
    # 189
    ('tring,converter:Ae,reflect:!1,hasChanged:Xe},ma=(e=pa,n,t)=>{let{kind',
     'tring,converter:Ne,reflect:!1,hasChanged:et},Va=(e=Ua,n,t)=>{let{kind'),
    # 190
    ('ta:a}=t,i=globalT',
     'ta:a}=t,o=globalT'),
    # 191
    ('t(a);if(i===void ',
     't(a);if(o===void '),
    # 192
    ('a.set(a,i=new Map',
     'a.set(a,o=new Map'),
    # 193
    ('ped=!0),i.set(t.n',
     'ped=!0),o.set(t.n'),
    # 194
    ('"){let{name:o}=t;return{s',
     '"){let{name:i}=t;return{s'),
    # 195
    ('questUpdate(o,l,e,!0,s)},',
     'questUpdate(i,l,e,!0,s)},'),
    # 196
    ('&this.C(o,void 0,',
     '&this.C(i,void 0,'),
    # 197
    ('"){let{name:o}=t;return f',
     '"){let{name:i}=t;return f'),
    # 198
    (' l=this[o];n.call',
     ' l=this[i];n.call'),
    # 199
    ('questUpdate(o,l,e,!0,s)}}',
     'questUpdate(i,l,e,!0,s)}}'),
    # 200
    (')};function Qe(e){return(n',
     ')};function nt(e){return(n'),
    # 201
    ('object"?ma(e,n,t):((r,a,i)=>{let o=a.hasOw',
     'object"?Va(e,n,t):((r,a,o)=>{let i=a.hasOw'),
    # 202
    ('roperty(i);return',
     'roperty(o);return'),
    # 203
    ('roperty(i,r),o?Object.',
     'roperty(o,r),i?Object.'),
    # 204
    ('iptor(a,i):void 0',
     'iptor(a,o):void 0'),
    # 205
    ('unction U(e){return Qe({...e,s',
     'unction V(e){return nt({...e,s'),
    # 206
    ('1})}var yt="Energy',
     '1})}var At="Energy'),
    # 207
    ('ns";var ha=/RECOVE',
     'ns";var Ga=/RECOVE'),
    # 208
    ('FUSED/i,fa=/DEFERRED/i,ga=/^(REST',
     'FUSED/i,Ha=/DEFERRED/i,Ba=/^(REST'),
    # 209
    ('unction et(e){let{',
     'unction at(e){let{'),
    # 210
    ('ble":a&&ha.test(a)',
     'ble":a&&Ga.test(a)'),
    # 211
    ('ion":a&&fa.test(a)',
     'ion":a&&Ha.test(a)'),
    # 212
    ('red":a&&ga.test(a)',
     'red":a&&Ba.test(a)'),
    # 213
    ('unction En(e){retu',
     'unction In(e){retu'),
    # 214
    ('d"}function St(e){return e',
     'd"}function Pt(e){return e'),
    # 215
    ('unction kn(e){retu',
     'unction $n(e){retu'),
    # 216
    ('ed"}var ba={unavai',
     'ed"}var Ka={unavai'),
    # 217
    ('unction Mn(e){return ba[e]}var va=/RECOVE',
     'unction Ln(e){return Ka[e]}var ja=/RECOVE'),
    # 218
    ('FUSED/i,_a=/DEFERRED/i,wa=/^(REST',
     'FUSED/i,za=/DEFERRED/i,Ya=/^(REST'),
    # 219
    ('unction tt(e){let{',
     'unction ot(e){let{'),
    # 220
    ('tusText:i}=e;retu',
     'tusText:o}=e;retu'),
    # 221
    ('ilable":i&&va.test(i)?"recov',
     'ilable":o&&ja.test(o)?"recov'),
    # 222
    ('ention":i&&_a.test(i)?"deferred":i&&wa.test(i)?"busy"',
     'ention":o&&za.test(o)?"deferred":o&&Ya.test(o)?"busy"'),
    # 223
    ('y"}function Rn(e){return e',
     'y"}function Wn(e){return e'),
    # 224
    ('d"}function nt(e){return e',
     'd"}function it(e){return e'),
    # 225
    ('unction Pn(e){retu',
     'unction Fn(e){retu'),
    # 226
    ('ed"}var xa={unavai',
     'ed"}var qa={unavai'),
    # 227
    ('unction ya(e){return xa[e]}function Et(e,n){re',
     'unction Xa(e){return qa[e]}function Ct(e,n){re'),
    # 228
    ('unction kt(e){retu',
     'unction Dt(e){retu'),
    # 229
    ('locked":ya(e)}var Sa=/target',
     'locked":Xa(e)}var Ja=/target'),
    # 230
    ('xport/i,Ea=/Stop S',
     'xport/i,Qa=/Stop S'),
    # 231
    ('unction Tn(e,n){if',
     'unction Un(e,n){if'),
    # 232
    ('let t=n?Sa.exec(n)',
     'let t=n?Ja.exec(n)'),
    # 233
    ('unction An(e,n){if',
     'unction Vn(e,n){if'),
    # 234
    ('let t=n?Ea.exec(n)',
     'let t=n?Qa.exec(n)'),
    # 235
    ('ull}var ka=/OPERAT',
     'ull}var Za=/OPERAT'),
    # 236
    ('unction Cn(e,n){re',
     'unction Gn(e,n){re'),
    # 237
    ('0&&!!e&&ka.test(e)}var Ma=/RECOVE',
     '0&&!!e&&Za.test(e)}var eo=/RECOVE'),
    # 238
    ('uired/i,Ra=/START ',
     'uired/i,to=/START '),
    # 239
    ('AILED/i,Pa=/OPERAT',
     'AILED/i,no=/OPERAT'),
    # 240
    ('UIRED/i,Ta=/press ',
     'UIRED/i,ro=/press '),
    # 241
    ('store/i,Aa=/\\bRECO',
     'store/i,ao=/\\bRECO'),
    # 242
    ('RED\\b/i,Ca=/snapsh',
     'RED\\b/i,oo=/snapsh'),
    # 243
    ('ained/i,Da=/RESTOR',
     'ained/i,io=/RESTOR'),
    # 244
    ('unction Dn(e){let ',
     'unction Hn(e){let '),
    # 245
    (';return Ma.test(n)',
     ';return eo.test(n)'),
    # 246
    (' own."}:Ra.test(n)',
     ' own."}:to.test(n)'),
    # 247
    ('tore."}:Pa.test(n)&&Ta.test(n)',
     'tore."}:no.test(n)&&ro.test(n)'),
    # 248
    ('n:null}:Aa.test(n)',
     'n:null}:ao.test(n)'),
    # 249
    ('n:null}:Ca.test(n)',
     'n:null}:oo.test(n)'),
    # 250
    ('n:null}:Da.test(n)',
     'n:null}:io.test(n)'),
    # 251
    ('."}}var Na=new Set',
     '."}}var so=new Set'),
    # 252
    ('unction Oa(e){retu',
     'unction lo(e){retu'),
    # 253
    ('==null&&Na.has(e)}',
     '==null&&so.has(e)}'),
    # 254
    ('unction $e(e,n){re',
     'unction Fe(e,n){re'),
    # 255
    ('rmed")&&Oa(n)}function Le(e,n){re',
     'rmed")&&lo(n)}function Ue(e,n){re'),
    # 256
    ('unction Mt(e,n){sw',
     'unction Nt(e,n){sw'),
    # 257
    ('.`}}var Nn=["recov',
     '.`}}var Bn=["recov'),
    # 258
    ('unction On(e){let n=Nn.indexOf',
     'unction Kn(e){let n=Bn.indexOf'),
    # 259
    ('urn n<0?Nn.length:',
     'urn n<0?Bn.length:'),
    # 260
    ('unction In(e,n){re',
     'unction jn(e,n){re'),
    # 261
    ('unction Rt(e,n){return On(n)<On(e)?"dum',
     'unction Ot(e,n){return Kn(n)<Kn(e)?"dum'),
    # 262
    ('unction $n(e){swit',
     'unction zn(e){swit'),
    # 263
    ('unction Ln(e){swit',
     'unction Yn(e){swit'),
    # 264
    ('l}}function Wn(e){return e',
     'l}}function qn(e){return e'),
    # 265
    ('unction Fn(e,n,t){',
     'unction Xn(e,n,t){'),
    # 266
    ('}`}function Pt(e){return e',
     '}`}function It(e){return e'),
    # 267
    ('unction Tt(e){retu',
     'unction $t(e){retu'),
    # 268
    ('unction At(e){retu',
     'unction Lt(e){retu'),
    # 269
    ('unction Ct(e){retu',
     'unction Wt(e){retu'),
    # 270
    ('unction Dt(e,n){re',
     'unction Ft(e,n){re'),
    # 271
    ('unction Nt(e){retu',
     'unction Ut(e){retu'),
    # 272
    ('unction Ot(e){retu',
     'unction Vt(e){retu'),
    # 273
    ('}}}function Un(e,n){return',
     '}}}function Jn(e,n){return'),
    # 274
    ('unction It(e,n){re',
     'unction Gt(e,n){re'),
    # 275
    ('unction Vn(e,n){re',
     'unction Qn(e,n){re'),
    # 276
    (',n)}var Ia=/^(\\d{4',
     ',n)}var co=/^(\\d{4'),
    # 277
    ('unction ge(e){if(!',
     'unction ve(e){if(!'),
    # 278
    ('l;let n=Ia.exec(e.',
     'l;let n=co.exec(e.'),
    # 279
    ('[,t,r,a,i,o,s]=n,l=',
     '[,t,r,a,o,i,s]=n,l='),
    # 280
    (',Number(i),Number(o),Number',
     ',Number(o),Number(i),Number'),
    # 281
    (':l}function Gn(e){let n=t=',
     ':l}function Zn(e){let n=t='),
    # 282
    (')}`}var $a=["Sun",',
     ')}`}var uo=["Sun",'),
    # 283
    (',"Sat"],La=["Jan",',
     ',"Sat"],po=["Jan",'),
    # 284
    ('unction $t(e){let n=$a[e.getDa',
     'unction Ht(e){let n=uo[e.getDa'),
    # 285
    ('ate(),r=La[e.getMo',
     'ate(),r=po[e.getMo'),
    # 286
    ('(2,"0"),i=e.getMi',
     '(2,"0"),o=e.getMi'),
    # 287
    (' ${a}:${i}`}function We(e,n){le',
     ' ${a}:${o}`}function Ve(e,n){le'),
    # 288
    ('r/3600),i=Math.fl',
     'r/3600),o=Math.fl'),
    # 289
    ('600/60),o=r%60;re',
     '600/60),i=r%60;re'),
    # 290
    ('${a}h ${i}m`:i>0?`${i}m ${o.toStrin',
     '${a}h ${o}m`:o>0?`${o}m ${i.toStrin'),
    # 291
    (')}s`:`${o}s`}function ae(e){retu',
     ')}s`:`${i}s`}function oe(e){retu'),
    # 292
    ('unction be(e){if(e',
     'unction _e(e){if(e'),
    # 293
    ('unction xe(e){retu',
     'unction Ee(e){retu'),
    # 294
    ('unction S(e){if(e',
     'unction E(e){if(e'),
    # 295
    ('unction y(e){retu',
     'unction S(e){retu'),
    # 296
    ('unction Fe(e){retu',
     'unction Ge(e){retu'),
    # 297
    ('==0}var Hn=Object.',
     '==0}var er=Object.'),
    # 298
    ('unction Bn(e){retu',
     'unction tr(e){retu'),
    # 299
    ('unction Ue(e,n,t){',
     'unction He(e,n,t){'),
    # 300
    ('unction Kn(e,n){fo',
     'unction nr(e,n){fo'),
    # 301
    ('n!1}var bs=Object.',
     'n!1}var ol=Object.'),
    # 302
    ('ive:1}),Lt=["MISMA',
     'ive:1}),Bt=["MISMA'),
    # 303
    ('IFIED"],h=Object.',
     'IFIED"],g=Object.'),
    # 304
    ('x:100}),Z={"charg',
     'x:100}),te={"charg'),
    # 305
    ('"%",min:h.chargeT',
     '"%",min:g.chargeT'),
    # 306
    ('Min,max:h.chargeT',
     'Min,max:g.chargeT'),
    # 307
    ('in",min:h.bufferMin,max:h.bufferM',
     'in",min:g.bufferMin,max:g.bufferM'),
    # 308
    ('"W",min:h.chargeP',
     '"W",min:g.chargeP'),
    # 309
    ('Min,max:h.chargeP',
     'Min,max:g.chargeP'),
    # 310
    ('"%",min:h.stopSocMin,max:h.stopSoc',
     '"%",min:g.stopSocMin,max:g.stopSoc'),
    # 311
    ('"W",min:h.exportP',
     '"W",min:g.exportP'),
    # 312
    ('Min,max:h.exportP',
     'Min,max:g.exportP'),
    # 313
    ('in",min:h.exportD',
     'in",min:g.exportD'),
    # 314
    ('Min,max:h.exportD',
     'Min,max:g.exportD'),
    # 315
    ('rced)",unit:"%",min:h.reserveMin,max:h.reserveMax,step:1,v',
     'rced)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,v'),
    # 316
    ('vice)",unit:"%",min:h.reserveMin,max:h.reserveMax,step:1,v',
     'vice)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,v'),
    # 317
    ('lan"]}},ye=Object.',
     'lan"]}},ke=Object.'),
    # 318
    ('ct.keys(Z));function Ve(e,n){if',
     'ct.keys(te));function Be(e,n){if'),
    # 319
    ('ty.call(Z,e))retu',
     'ty.call(te,e))retu'),
    # 320
    ('};let t=Z[e];if(t',
     '};let t=te[e];if(t'),
    # 321
    (')return Fe(n)?{ok:',
     ')return Ge(n)?{ok:'),
    # 322
    ('unction jn(e,n="ow',
     'unction rr(e,n="ow'),
    # 323
    ('et r of ye){let a=Ve(r,e[r])',
     'et r of ke){let a=Be(r,e[r])'),
    # 324
    ('unction Wa(e){retu',
     'unction mo(e){retu'),
    # 325
    ('unction L(e,n){re',
     'unction F(e,n){re'),
    # 326
    ('unction oe(e,n,t){',
     'unction se(e,n,t){'),
    # 327
    ('id 0?[]:Z[e].views.map(i=>({view:i,path:e,',
     'id 0?[]:te[e].views.map(o=>({view:o,path:e,'),
    # 328
    ('unction rt(e,n){if',
     'unction st(e,n){if'),
    # 329
    ('ty.call(Z,n.path))return L(e,"Unkn',
     'ty.call(te,n.path))return F(e,"Unkn'),
    # 330
    (');let t=Wa(e),r=t.',
     ');let t=mo(e),r=t.'),
    # 331
    ('sion)return L(e,"The sett',
     'sion)return F(e,"The sett'),
    # 332
    ('d and review.");let i=Ve(n.path,n.value);return i.ok?r.state==="EXECUTING"?L(e,"An apply is in p',
     'd and review.");let o=Be(n.path,n.value);return o.ok?r.state==="EXECUTING"?F(e,"An apply is in p'),
    # 333
    ('xternal?L(e,"The ',
     'xternal?F(e,"The '),
    # 334
    ('igence"?i.value==',
     'igence"?o.value=='),
    # 335
    ('={value:i.value,r',
     '={value:o.value,r'),
    # 336
    ('s:t,updates:oe(n.path,r,"p',
     's:t,updates:se(n.path,r,"p'),
    # 337
    ('sal")}):i.value==',
     'sal")}):o.value=='),
    # 338
    ('r.value=i.value,r',
     'r.value=o.value,r'),
    # 339
    ('erved===i.value?"',
     'erved===o.value?"'),
    # 340
    ('value===i.value&&',
     'value===o.value&&'),
    # 341
    ('tings:t,updates:oe(n.path,r,"value")}):L(e,i.error)}case"ado',
     'tings:t,updates:se(n.path,r,"value")}):F(e,o.error)}case"ado'),
    # 342
    ('l?r.state==="EXECUTING"?L(e,"An apply is in progr',
     'l?r.state==="EXECUTING"?F(e,"An apply is in progr'),
    # 343
    (':r.external?L(e,"Resolve ',
     ':r.external?F(e,"Resolve '),
    # 344
    ('tings:t,updates:oe(n.path,r,"value")}):L(e,"There is no ',
     'tings:t,updates:se(n.path,r,"value")}):F(e,"There is no '),
    # 345
    ('es:[]}):L(e,"Ther',
     'es:[]}):F(e,"Ther'),
    # 346
    ('"arm":return r.external?L(e,"Resolve the external',
     '"arm":return r.external?F(e,"Resolve the external'),
    # 347
    ('SMATCH"?L(e,"Only',
     'SMATCH"?F(e,"Only'),
    # 348
    ('),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"di',
     '),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"di'),
    # 349
    ('n r.state!=="ARMED"?L(e,"Only an armed se',
     'n r.state!=="ARMED"?F(e,"Only an armed se'),
    # 350
    ('),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"begin":return r.external?L(e,"Resolve the external nat',
     '),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"begin":return r.external?F(e,"Resolve the external nat'),
    # 351
    ('):r.state!=="ARMED"?L(e,"Only an armed se',
     '):r.state!=="ARMED"?F(e,"Only an armed se'),
    # 352
    ('),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"fa',
     '),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"fa'),
    # 353
    ('CUTING"?L(e,"Only',
     'CUTING"?F(e,"Only'),
    # 354
    ('),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"re',
     '),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"re'),
    # 355
    ('k":{let i=r.observed,o=n.obser',
     'k":{let o=r.observed,i=n.obser'),
    # 356
    (';return o!==null&',
     ';return i!==null&'),
    # 357
    ('sFinite(o)?L(e,"A re',
     'sFinite(i)?F(e,"A re'),
    # 358
    ('null."):o===i?{ok:!0,',
     'null."):i===o?{ok:!0,'),
    # 359
    ('bserved=o,o===null?',
     'bserved=i,i===null?'),
    # 360
    ('POSED"):o===r.val',
     'POSED"):i===r.val'),
    # 361
    ('MATCH"||i!==null&&i!==o)&&(r.ex',
     'MATCH"||o!==null&&o!==i)&&(r.ex'),
    # 362
    ('={value:o,revisio',
     '={value:i,revisio'),
    # 363
    ('s:t,updates:oe(n.path,r,r.',
     's:t,updates:se(n.path,r,r.'),
    # 364
    (')return L(e,"Ther',
     ')return F(e,"Ther'),
    # 365
    ('e"){let i=Ve(n.path,',
     'e"){let o=Be(n.path,'),
    # 366
    ('ue);if(!i.ok)return L(e,"The ',
     'ue);if(!o.ok)return F(e,"The '),
    # 367
    ('epts ("+i.error+"',
     'epts ("+o.error+"'),
    # 368
    (',settings:t,updates:oe(n.path,r,"value")}}',
     ',settings:t,updates:se(n.path,r,"value")}}'),
    # 369
    (':return L(e,"Unkn',
     ':return F(e,"Unkn'),
    # 370
    ('unction zn(e,n){let t=Lt.length-',
     'unction ar(e,n){let t=Bt.length-'),
    # 371
    ('h.min(t,Lt.indexOf',
     'h.min(t,Bt.indexOf'),
    # 372
    (';return Lt[t]??"MI',
     ';return Bt[t]??"MI'),
    # 373
    ('unction Se(e){if(!',
     'unction Re(e){if(!'),
    # 374
    ('ength!==h.slots)r',
     'ength!==g.slots)r'),
    # 375
    ('if(!t||!Fe(t.start',
     'if(!t||!Ge(t.start'),
    # 376
    ('t t=0;t<h.slots;t',
     't t=0;t<g.slots;t'),
    # 377
    ('e[(t+1)%h.slots].',
     'e[(t+1)%g.slots].'),
    # 378
    ('tartMin,i=K(r,a);if(i<h.minSlot',
     'tartMin,o=K(r,a);if(o<g.minSlot'),
    # 379
    ('es"};n+=i}return ',
     'es"};n+=o}return '),
    # 380
    ('0}}function Wt(e,n){return',
     '0}}function Kt(e,n){return'),
    # 381
    ('unction Yn(e,n){re',
     'unction or(e,n){re'),
    # 382
    ('((t,r)=>Wt(t,n[r]))}var Ge=1440/5,qn=e=>e.so',
     '((t,r)=>Kt(t,n[r]))}var Ke=1440/5,ir=e=>e.so'),
    # 383
    ('unction Fa(e){let ',
     'unction ho(e){let '),
    # 384
    ('t t=0;t<Ge;t++){le',
     't t=0;t<Ke;t++){le'),
    # 385
    ('for(let i=0;i<e.length;i++){let o=e[i],s=e[(i+1)%e.le',
     'for(let o=0;o<e.length;o++){let i=e[o],s=e[(o+1)%e.le'),
    # 386
    ('h];if(K(o.startMin,r)<K(o.startMi',
     'h];if(K(i.startMin,r)<K(i.startMi'),
    # 387
    ('Min)){a=o;break}}',
     'Min)){a=i;break}}'),
    # 388
    ('unction X(e,n,t,r',
     'unction Q(e,n,t,r'),
    # 389
    ('ine.map(i=>({...i}));retu',
     'ine.map(o=>({...o}));retu'),
    # 390
    ('Reports:Qn(a,a.map',
     'Reports:cr(a,a.map'),
    # 391
    ('unction Qn(e,n,t){',
     'unction cr(e,n,t){'),
    # 392
    (')=>{let i=t&&t.le',
     ')=>{let o=t&&t.le'),
    # 393
    ('a]:null,o=i===null?',
     'a]:null,i=o===null?'),
    # 394
    ('OPOSED":Wt(i,r)?"APP',
     'OPOSED":Kt(o,r)?"APP'),
    # 395
    ('bserved:i?{...i}:null,state:o}})}function Xn(e,n){le',
     'bserved:o?{...o}:null,state:i}})}function sr(e,n){le'),
    # 396
    (')=>{let i=e&&e.le',
     ')=>{let o=e&&e.le'),
    # 397
    ('a]:null,o=["start',
     'a]:null,i=["start'),
    # 398
    ('et s of o)(i===null||i[s]!==r[',
     'et s of i)(o===null||o[s]!==r['),
    # 399
    (':s,from:i===null?null:i[s],to:r',
     ':s,from:o===null?null:o[s],to:r'),
    # 400
    ('unction Ua(e){retu',
     'unction fo(e){retu'),
    # 401
    ('unction Va(e){if(e',
     'unction go(e){if(e'),
    # 402
    ('on";if(!Fe(e.start',
     'on";if(!Ge(e.start'),
    # 403
    ('tionMin<h.minSlot',
     'tionMin<g.minSlot'),
    # 404
    ('rgetSoc<h.stopSoc',
     'rgetSoc<g.stopSoc'),
    # 405
    ('rgetSoc>h.stopSoc',
     'rgetSoc>g.stopSoc'),
    # 406
    ('st be "+h.stopSocMin+"-"+h.stopSoc',
     'st be "+g.stopSocMin+"-"+g.stopSoc'),
    # 407
    ('.powerW<h.exportP',
     '.powerW<g.exportP'),
    # 408
    ('.powerW>h.exportP',
     '.powerW>g.exportP'),
    # 409
    ('tside "+h.exportP',
     'tside "+g.exportP'),
    # 410
    ('Min+"-"+h.exportP',
     'Min+"-"+g.exportP'),
    # 411
    ('rgetSoc<h.chargeT',
     'rgetSoc<g.chargeT'),
    # 412
    ('rgetSoc>h.chargeT',
     'rgetSoc>g.chargeT'),
    # 413
    ('tside "+h.chargeT',
     'tside "+g.chargeT'),
    # 414
    ('Min+"-"+h.chargeT',
     'Min+"-"+g.chargeT'),
    # 415
    ('.powerW<h.chargeP',
     '.powerW<g.chargeP'),
    # 416
    ('.powerW>h.chargeP',
     '.powerW>g.chargeP'),
    # 417
    ('tside "+h.chargeP',
     'tside "+g.chargeP'),
    # 418
    ('Min+"-"+h.chargeP',
     'Min+"-"+g.chargeP'),
    # 419
    ('unction Ga(e,n){le',
     'unction bo(e,n){le'),
    # 420
    ('gth;r++)Wt(e[r],n[',
     'gth;r++)Kt(e[r],n['),
    # 421
    (' t}function Zn(e){let n=e.day??Hn,t=Math.max(',
     ' t}function dr(e){let n=e.day??er,t=Math.max('),
    # 422
    ('wner)return X(e,"REFUSED"',
     'wner)return Q(e,"REFUSED"'),
    # 423
    (');let r=Se(e.basel',
     ');let r=Re(e.basel'),
    # 424
    ('r.ok)return X(e,"REFUSED"',
     'r.ok)return Q(e,"REFUSED"'),
    # 425
    ('){let f=Se(e.obser',
     '){let f=Re(e.obser'),
    # 426
    (')return X(e,"CONF',
     ')return Q(e,"CONF'),
    # 427
    ('ine;if(!Yn(e.obser',
     'ine;if(!or(e.obser'),
    # 428
    ('w)){let A=Xn(w,e.obs',
     'w)){let P=sr(w,e.obs'),
    # 429
    (';return X(e,"CONF',
     ';return Q(e,"CONF'),
    # 430
    ('")+" ("+A.length+',
     '")+" ("+P.length+'),
    # 431
    (' slot "+A[0].slot+" "+A[0].fiel',
     ' slot "+P[0].slot+" "+P[0].fiel'),
    # 432
    ('et a=[],i=e.inter',
     'et a=[],o=e.inter'),
    # 433
    ('et f of i){let w=Va(f);if(w)return X(e,"REFU',
     'et f of o){let w=go(f);if(w)return Q(e,"REFU'),
    # 434
    (':a})}if(i.filter(',
     ':a})}if(o.filter('),
    # 435
    ('ngth>1||i.filter(',
     'ngth>1||o.filter('),
    # 436
    ('th>1)return X(e,"REFUSED"',
     'th>1)return Q(e,"REFUSED"'),
    # 437
    ('a});let o=i.find(f=',
     'a});let i=o.find(f='),
    # 438
    ('rge"),s=i.find(f=',
     'rge"),s=o.find(f='),
    # 439
    ('rt");if(o&&s){let',
     'rt");if(i&&s){let'),
    # 440
    ('tionMin,o.startMin),w=K(o.startMin+o.duratio',
     'tionMin,i.startMin),w=K(i.startMin+i.duratio'),
    # 441
    ('n);if(K(o.startMi',
     'n);if(K(i.startMi'),
    # 442
    ('artMin)<o.duratio',
     'artMin)<i.duratio'),
    # 443
    ('tartMin,o.startMi',
     'tartMin,i.startMi'),
    # 444
    ('nMin)return X(e,"REFUSED"',
     'nMin)return Q(e,"REFUSED"'),
    # 445
    ('|w<t)return X(e,"REFUSED"',
     '|w<t)return Q(e,"REFUSED"'),
    # 446
    ('let l=!1;if(Bn(n)){for(let f of i){let w=ie(f',
     'let l=!1;if(tr(n)){for(let f of o){let w=ie(f'),
    # 447
    ('export"?Kn(f.start',
     'export"?nr(f.start'),
    # 448
    ('if(l)return X(e,"REFUSED"',
     'if(l)return Q(e,"REFUSED"'),
    # 449
    ('0})}let d=Fa(e.basel',
     '0})}let c=ho(e.basel'),
    # 450
    ('et f of i){let w=Ua(f);for(let A=0;A<f.durationMin;A+=5)d[(f.startMin+A)/5%Ge]={...w}',
     'et f of o){let w=fo(f);for(let P=0;P<f.durationMin;P+=5)c[(f.startMin+P)/5%Ke]={...w}'),
    # 451
    ('t f=0;f<Ge;f++){let w=d[(f+Ge-1)%Ge];qn(w)!==qn(d[f])&&u.',
     't f=0;f<Ke;f++){let w=c[(f+Ke-1)%Ke];ir(w)!==ir(c[f])&&u.'),
    # 452
    ('th;if(p>h.slots)return X(e,"INFE',
     'th;if(p>g.slots)return Q(e,"INFE'),
    # 453
    ('actly "+h.slots+"',
     'actly "+g.slots+"'),
    # 454
    ('tervals:Jn(i,n)});le',
     'tervals:lr(o,n)});le'),
    # 455
    ('length>=h.slots)b',
     'length>=g.slots)b'),
    # 456
    ('.length<h.slots;)',
     '.length<g.slots;)'),
    # 457
    ('for(let $=0;$<u.length;$++){let T=K(u[$],u[($+1)%u.le',
     'for(let O=0;O<u.length;O++){let A=K(u[O],u[(O+1)%u.le'),
    # 458
    (')||1440;T>w&&(w=T,f=$)}let A=ie(u[f]',
     ')||1440;A>w&&(w=A,f=O)}let P=ie(u[f]'),
    # 459
    (';u.push(A),u.sort(($,T)=>$-T)}let b=f=>d[f/5],g=u.map(f',
     ';u.push(P),u.sort((O,A)=>O-A)}let b=f=>c[f/5],h=u.map(f'),
    # 460
    ('urce}}),E=(f,w)=>{let A=K(f,w)|',
     'urce}}),y=(f,w)=>{let P=K(f,w)|'),
    # 461
    ('for(let $=0;$<A;$+=5){let T=b(ie(f+$)).from;if(T)return T==="char',
     'for(let O=0;O<P;O+=5){let A=b(ie(f+O)).from;if(A)return A==="char'),
    # 462
    ('t f=0;f<h.slots;f',
     't f=0;f<g.slots;f'),
    # 463
    ('){let w=g.map(($,T)=>g[(T+f)%h.slots]),A=Ga(w,e.baseline);A<R&&(R=A,_=f)}let x=g.map((f,',
     '){let w=h.map((O,A)=>h[(A+f)%g.slots]),P=bo(w,e.baseline);P<R&&(R=P,_=f)}let x=h.map((f,'),
    # 464
    (')=>({...g[(w+_)%h.slots]})),D=g.map((f,',
     ')=>({...h[(w+_)%g.slots]})),C=h.map((f,'),
    # 465
    (')=>{let A=(w+_)%h.slots;return E(g[A].startMin,g[(A+1)%h.slots].',
     ')=>{let P=(w+_)%g.slots;return y(h[P].startMin,h[(P+1)%g.slots].'),
    # 466
    ('tMin)}),P=Se(x);if(!P.ok)return X(e,"REFU',
     'tMin)}),k=Re(x);if(!k.ok)return Q(e,"REFU'),
    # 467
    ('iled ("+P.why+");',
     'iled ("+k.why+");'),
    # 468
    ('a});let W=Yn(x,e.bas',
     'a});let D=or(x,e.bas'),
    # 469
    ('Reports:Qn(x,D,e.obser',
     'Reports:cr(x,C,e.obser'),
    # 470
    ('allback:W,edits:Xn(e.obser',
     'allback:D,edits:sr(e.obser'),
    # 471
    ('tervals:Jn(i,n),refu',
     'tervals:lr(o,n),refu'),
    # 472
    ('1}}function Jn(e,n){return',
     '1}}function lr(e,n){return'),
    # 473
    ('psedMin:Ue(t.start',
     'psedMin:He(t.start'),
    # 474
    ('}))}var de=["hold_',
     '}))}var ue=["hold_'),
    # 475
    ('unction er(e,n,t,r){if(!de.include',
     'unction ur(e,n,t,r){if(!ue.include'),
    # 476
    ('N"};let i=r.maxEx',
     'N"};let o=r.maxEx'),
    # 477
    ('e];if(a>i)return{',
     'e];if(a>o)return{'),
    # 478
    (' most "+i+" minut',
     ' most "+o+" minut'),
    # 479
    ('P"};let o={kind:e',
     'P"};let i={kind:e'),
    # 480
    ('e(s)||s<h.reserveMin||s>h.reserve',
     'e(s)||s<g.reserveMin||s>g.reserve'),
    # 481
    ('t reserve must be "+h.reserveMin+"-"+h.reserveMax+" %.",co',
     't reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.",co'),
    # 482
    ('RANGE"};o.reserve',
     'RANGE"};i.reserve'),
    # 483
    ('verride:o}}var He={min_ex',
     'verride:i}}var je={min_ex'),
    # 484
    ('it:""}},ue=Object.',
     'it:""}},pe=Object.'),
    # 485
    ('battery:He.hold_ca',
     'battery:je.hold_ca'),
    # 486
    ('tonight:He.skip_ca',
     'tonight:je.skip_ca'),
    # 487
    ('wer_cut:He.cut_cap.max}),J=Object.',
     'wer_cut:je.cut_cap.max}),Z=Object.'),
    # 488
    (' cut"}),Ha=[{key:"',
     ' cut"}),vo=[{key:"'),
    # 489
    ('unction ee(e){if(t',
     'unction ne(e){if(t'),
    # 490
    (',a=n%60,i=[];return t>0&&i.push(t+',
     ',a=n%60,o=[];return t>0&&o.push(t+'),
    # 491
    (')),r>0&&i.push(r+',
     ')),r>0&&o.push(r+'),
    # 492
    ('"),a>0&&i.push(a+" min"),i.join(" ',
     '"),a>0&&o.push(a+" min"),o.join(" '),
    # 493
    ('unction tr(e,n){if',
     'unction pr(e,n){if'),
    # 494
    (');let t=He[e.bound',
     ');let t=je[e.bound'),
    # 495
    ('=="min"?ee(n):n+" ',
     '=="min"?ne(n):n+" '),
    # 496
    ('unction Ba(e,n,t){let r=He[e.bound',
     'unction _o(e,n,t){let r=je[e.bound'),
    # 497
    ('least "+tr(e,r.min',
     'least "+pr(e,r.min'),
    # 498
    (' most "+tr(e,r.max',
     ' most "+pr(e,r.max'),
    # 499
    ('unction Ft(e,n={})',
     'unction jt(e,n={})'),
    # 500
    ('et u of Ha){let p=Ba(u,e[u.k',
     'et u of vo){let p=_o(u,e[u.k'),
    # 501
    ('=p)}let i=a.minExpiryMin,o=(u,p,v)=>{i!==void ',
     '=p)}let o=a.minExpiryMin,i=(u,p,v)=>{o!==void '),
    # 502
    ('id 0&&p<i&&t.push',
     'id 0&&p<o&&t.push'),
    # 503
    ('mum.")};o("Hold b',
     'mum.")};i("Hold b'),
    # 504
    ('CapMin),o("Prepar',
     'CapMin),i("Prepar'),
    # 505
    ('CapMin),i!==void ',
     'CapMin),o!==void '),
    # 506
    ('pCapMin<i&&t.push',
     'pCapMin<o&&t.push'),
    # 507
    ('d 0&&(s<h.reserveMin||s>h.reserve',
     'd 0&&(s<g.reserveMin||s>g.reserve'),
    # 508
    ('t reserve must be "+h.reserveMin+"-"+h.reserveMax+" %.");l',
     't reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.");l'),
    # 509
    ('unction Ka(e){retu',
     'unction wo(e){retu'),
    # 510
    ('40}function nr(e,n,t){if(!',
     '40}function mr(e,n,t){if(!'),
    # 511
    ('."};if(!Ka(t))retu',
     '."};if(!wo(t))retu'),
    # 512
    ('?1440:r,i=Ue(e,a,t);return i>0?{ok:!',
     '?1440:r,o=He(e,a,t);return o>0?{ok:!'),
    # 513
    ('piryMin:i}:{ok:!1',
     'piryMin:o}:{ok:!1'),
    # 514
    ('unction ja(e,n){le',
     'unction xo(e,n){le'),
    # 515
    ('){let r=nr(n.nowWa',
     '){let r=mr(n.nowWa'),
    # 516
    ('ct}}var za=[30,60,',
     'ct}}var yo=[30,60,'),
    # 517
    ('unction rr(e,n,t){',
     'unction hr(e,n,t){'),
    # 518
    ('in:null,i=new Set',
     'in:null,o=new Set'),
    # 519
    ('et s of za)s>=n.mi',
     'et s of yo)s>=n.mi'),
    # 520
    ('&&s<=r&&i.add(s);',
     '&&s<=r&&o.add(s);'),
    # 521
    ('==null&&i.add(a),i.add(r);let o=[...i].filter',
     '==null&&o.add(a),o.add(r);let i=[...o].filter'),
    # 522
    ('s,label:ee(s),expi',
     's,label:ne(s),expi'),
    # 523
    ('){let s=nr(t.nowWa',
     '){let s=mr(t.nowWa'),
    # 524
    ('Min<=r&&o.push({i',
     'Min<=r&&i.push({i'),
    # 525
    ('}return o.sort((s',
     '}return i.sort((s'),
    # 526
    ('unction ar(e,n,t,r',
     'unction fr(e,n,t,r'),
    # 527
    ('D"};let i=r.config;if(!de.include',
     'D"};let o=r.config;if(!ue.include'),
    # 528
    ('WN"};if(i.cutRese',
     'WN"};if(o.cutRese'),
    # 529
    ('erve ("+i.cutRese',
     'erve ("+o.cutRese'),
    # 530
    ('T"}}let o=er(e,n,t,ja(i,a.clock));if(!o.ok)return o;let s=o.overrid',
     'T"}}let i=ur(e,n,t,xo(o,a.clock));if(!i.ok)return i;let s=i.overrid'),
    # 531
    ('esAtMin-o.overrid',
     'esAtMin-i.overrid'),
    # 532
    (')||!(s<=ue[e])?{ok',
     ')||!(s<=pe[e])?{ok'),
    # 533
    ('ng of "+ee(ue[e])+"."',
     'ng of "+ne(pe[e])+"."'),
    # 534
    ('ILING"}:o}var Ya=[{key:"',
     'ILING"}:i}var So=[{key:"'),
    # 535
    ('ple."}],ir=Object.freeze(Ya.map(e=>',
     'ple."}],gr=Object.freeze(So.map(e=>'),
    # 536
    (')));var qa=["HIGH"',
     ')));var Eo=["HIGH"'),
    # 537
    ('unction at(e){retu',
     'unction lt(e){retu'),
    # 538
    ('unction Ut(e,n){if',
     'unction zt(e,n){if'),
    # 539
    (')return at("No Int',
     ')return lt("No Int'),
    # 540
    ('t==null?at("Intell',
     't==null?lt("Intell'),
    # 541
    ('t)||t<0?at("Intell',
     't)||t<0?lt("Intell'),
    # 542
    ('!1}}var Xa=["charg',
     '!1}}var ko=["charg'),
    # 543
    ('unction or(e){let{',
     'unction br(e){let{'),
    # 544
    ('=e,a=[],i="UNKNOW',
     '=e,a=[],o="UNKNOW'),
    # 545
    ('tring"&&qa.include',
     'tring"&&Eo.include'),
    # 546
    ('ence)&&(i=n.confi',
     'ence)&&(o=n.confi'),
    # 547
    ('ce);let o={known:i!=="UNKN',
     'ce);let i={known:o!=="UNKN'),
    # 548
    ('",level:i,state:"',
     '",level:o,state:"'),
    # 549
    ('),state:zn(t,Xa),origin',
     '),state:ar(t,ko),origin'),
    # 550
    ('}else s=at(r&&r.st',
     '}else s=lt(r&&r.st'),
    # 551
    ('.");let d=t.field',
     '.");let c=t.field'),
    # 552
    ('0,value:d.value,state:d.state,o',
     '0,value:c.value,state:c.state,o'),
    # 553
    ('serve "+d.value+" % ("+d.source+", "+d.state+")."}),o.known?i!=="HIGH',
     'serve "+c.value+" % ("+c.source+", "+c.state+")."}),i.known?o!=="HIGH'),
    # 554
    ('ce is "+i+": ECCO',
     'ce is "+o+": ECCO'),
    # 555
    (',{importKwh:Ut(n,"expected',
     ',{importKwh:zt(n,"expected'),
    # 556
    ('),exportKwh:Ut(n,"expected',
     '),exportKwh:zt(n,"expected'),
    # 557
    ('olarKwh:Ut(n,"expe',
     'olarKwh:zt(n,"expe'),
    # 558
    ('fidence:o,why:a}}var Ja=60,Fs=Object.',
     'fidence:i,why:a}}var Ro=60,Ml=Object.'),
    # 559
    ('fferMin:h.bufferM',
     'fferMin:g.bufferM'),
    # 560
    ('fferMax:h.bufferM',
     'fferMax:g.bufferM'),
    # 561
    ('ax:15}),Qa="max_ch',
     'ax:15}),Mo="max_ch'),
    # 562
    ('ective",Us=Object.',
     'ective",Tl=Object.'),
    # 563
    ('e({name:Qa,kind:"S',
     'e({name:Mo,kind:"S'),
    # 564
    ('tativeW:h.chargeP',
     'tativeW:g.chargeP'),
    # 565
    ('"});var Vs=Object.',
     '"});var Al=Object.'),
    # 566
    ('ic)",stepW:100,minW:h.chargePowerMin,maxW:h.chargePowerMax,minD',
     'ic)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minD'),
    # 567
    (' it",stepW:100,minW:h.chargePowerMin,maxW:h.chargePowerMax,minD',
     ' it",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minD'),
    # 568
    ('nd)",stepW:100,minW:h.chargePowerMin,maxW:h.chargePowerMax,minD',
     'nd)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minD'),
    # 569
    ('ern",stepW:100,minW:h.chargePowerMin,maxW:h.chargePowerMax,minD',
     'ern",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minD'),
    # 570
    (')});var Za=Object.',
     ')});var To=Object.'),
    # 571
    ('{stepW:100,minW:h.chargePowerMin,',
     '{stepW:100,minW:g.chargePowerMin,'),
    # 572
    ('ardMaxW:h.chargeP',
     'ardMaxW:g.chargeP'),
    # 573
    ('seStepW:h.chargeP',
     'seStepW:g.chargeP'),
    # 574
    ('oot:1}),Gs=Object.',
     'oot:1}),Pl=Object.'),
    # 575
    ('t:1.1}),ei=Object.',
     't:1.1}),Ao=Object.'),
    # 576
    ('INED"}),sr={stepW:',
     'INED"}),vr={stepW:'),
    # 577
    ('unction ti(){let e',
     'unction Po(){let e'),
    # 578
    ('},n={...Za,...ei,targetS',
     '},n={...To,...Ao,targetS'),
    # 579
    ('fferMin:Ja,gridImp',
     'fferMin:Ro,gridImp'),
    # 580
    ('ct.keys(sr)){let r=sr[t];e[t]',
     'ct.keys(vr)){let r=vr[t];e[t]'),
    # 581
    ('(e)}var Hs=ti(),Bs=2*1440;var ni=Object.',
     '(e)}var Cl=Po(),Dl=2*1440;var Co=Object.'),
    # 582
    ('used"}),ri=6,ai=/^[+-]?',
     'used"}),Do=6,No=/^[+-]?'),
    # 583
    ('\\d+)?$/,ii=/^(\\d{2',
     '\\d+)?$/,Oo=/^(\\d{2'),
    # 584
    ('d{2})$/,oi=/^\\d{4}',
     'd{2})$/,Io=/^\\d{4}'),
    # 585
    ('unction B(e,n){if',
     'unction I(e,n){if'),
    # 586
    ('unction M(e,n){let t=B(e,n);if',
     'unction T(e,n){let t=I(e,n);if'),
    # 587
    ('m();if(!ai.test(r)',
     'm();if(!No.test(r)'),
    # 588
    ('=(e,n)=>B(e,n)===',
     '=(e,n)=>I(e,n)==='),
    # 589
    ('unction si(e){if(e',
     'unction $o(e){if(e'),
    # 590
    ('l;let n=ii.exec(e.',
     'l;let n=Oo.exec(e.'),
    # 591
    ('unction lr(e){if(e',
     'unction _r(e){if(e'),
    # 592
    ('l;let n=oi.exec(e.',
     'l;let n=Io.exec(e.'),
    # 593
    ('unction li(e,n){le',
     'unction Lo(e,n){le'),
    # 594
    ('unction ci(e){retu',
     'unction Wo(e){retu'),
    # 595
    ('unction Vt(e,n){le',
     'unction Yt(e,n){le'),
    # 596
    ('{}}function cr(e){return t',
     '{}}function wr(e){return t'),
    # 597
    ('unction di(e,n){let t=g=>({advi',
     'unction Fo(e,n){let t=h=>({advi'),
    # 598
    ('!1,note:g,chargeT',
     '!1,note:h,chargeT'),
    # 599
    ('ull}),r=B(e,n.sta',
     'ull}),r=I(e,n.sta'),
    # 600
    ('s.");if(B(e,n.fre',
     's.");if(I(e,n.fre'),
    # 601
    ('_target,i=Vt(e,a).advice,o=i&&typeof i=="objec',
     '_target,o=Yt(e,a).advice,i=o&&typeof o=="objec'),
    # 602
    ('isArray(i)?i:{},s=Vt(e,a).co',
     'isArray(o)?o:{},s=Yt(e,a).co'),
    # 603
    ('ce,l=[],d=M(e,a),u=o.binding',
     'ce,l=[],c=T(e,a),u=i.binding'),
    # 604
    ('straint;d!==null&',
     'straint;c!==null&'),
    # 605
    ('dvice "+d+" %"+(t',
     'dvice "+c+" %"+(t'),
    # 606
    ('")+"."),o.conserv',
     '")+"."),i.conserv'),
    # 607
    (');let p=cr(o.net_nee',
     ');let p=wr(i.net_nee'),
    # 608
    (');let v=Vt(e,a).bl',
     ');let v=Yt(e,a).bl'),
    # 609
    ('for(let g of v.sl',
     'for(let h of v.sl'),
    # 610
    ('4)){let E=g&&typeof g=="object"?g.text:nu',
     '4)){let y=h&&typeof h=="object"?h.text:nu'),
    # 611
    (';typeof E=="string"&&E.trim()&',
     ';typeof y=="string"&&y.trim()&'),
    # 612
    ('cked: "+E.trim())',
     'cked: "+y.trim())'),
    # 613
    ('portKwh:cr(o.grid_ch',
     'portKwh:wr(i.grid_ch'),
    # 614
    ('portKwh:M(e,n.exp',
     'portKwh:T(e,n.exp'),
    # 615
    ('olarKwh:M(e,n.pv_',
     'olarKwh:T(e,n.pv_'),
    # 616
    ('rgetPct:d}}function ui(e,n){le',
     'rgetPct:c}}function Uo(e,n){le'),
    # 617
    ('for(let i=1;i<=ri;i++){let o=li(n,i),s=si(B(e,o.time)),l=M(e,o.power),d=M(e,o.soc),u=B(e,o.charge)',
     'for(let o=1;o<=Do;o++){let i=Lo(n,o),s=$o(I(e,i.time)),l=T(e,i.power),c=T(e,i.soc),u=I(e,i.charge)'),
    # 618
    ('power"),d===null&',
     'power"),c===null&'),
    # 619
    ('"slot "+i+" "+p.j',
     '"slot "+o+" "+p.j'),
    # 620
    ('rgetSoc:d,source:',
     'rgetSoc:c,source:'),
    # 621
    ('};let a=Se(t);retu',
     '};let a=Re(t);retu'),
    # 622
    ('."}}var Ee=0,ke=100;function pi(e,n){if',
     '."}}var Me=0,Te=100;function qt(e,n){if'),
    # 623
    ('};let t=B(e,n);if',
     '};let t=I(e,n);if'),
    # 624
    ('};let r=M(e,n);re',
     '};let r=T(e,n);re'),
    # 625
    ('ed."}:r<Ee||r>ke?{known:',
     'ed."}:r<Me||r>Te?{known:'),
    # 626
    (' from "+Ee+" to "+ke+", so i',
     ' from "+Me+" to "+Te+", so i'),
    # 627
    ('unction se(e,n,t,r',
     'unction le(e,n,t,r'),
    # 628
    ('};let a=Ve(e,n);re',
     '};let a=Be(e,n);re'),
    # 629
    ('unction dr(e,n){le',
     'unction xr(e,n){le'),
    # 630
    ('chedule,i=e.dump_to_grid,o=i?.schedu',
     'chedule,o=e.dump_to_grid,i=o?.schedu'),
    # 631
    ('x,l={...ni,...t.ad',
     'x,l={...Co,...t.ad'),
    # 632
    ('ce??{}},d=di(n,l),u=s?ui(n,s):{t',
     'ce??{}},c=Fo(n,l),u=s?Uo(n,s):{t'),
    # 633
    ('.filter(k=>k.source=',
     '.filter(M=>M.source='),
    # 634
    ('0]:null,g={};for(let k of ye)g[k]={value',
     '0]:null,h={};for(let M of ke)h[M]={value'),
    # 635
    ('ll};let E=a?lr(B(n,a.sta',
     'll};let y=a?_r(I(n,a.sta'),
    # 636
    ('ull,_=a?M(n,a.dur',
     'ull,_=a?T(n,a.dur'),
    # 637
    ('ull,R=a?M(n,a.power):r?M(n,r.max',
     'ull,R=a?T(n,a.power):r?T(n,r.max'),
    # 638
    ('r):null;g["charge',
     'r):null;h["charge'),
    # 639
    ('owerW"]=se("charge',
     'owerW"]=le("charge'),
    # 640
    ('read."),g["charge',
     'read."),h["charge'),
    # 641
    ('rtMin"]=se("charge',
     'rtMin"]=le("charge'),
    # 642
    ('artMin",E,a?"The ',
     'artMin",y,a?"The '),
    # 643
    (' x=null;E!==null&',
     ' x=null;y!==null&'),
    # 644
    ('40&&(x=(E+_)%1440),g["charge',
     '40&&(x=(y+_)%1440),h["charge'),
    # 645
    ('ndMin"]=se("charge',
     'ndMin"]=le("charge'),
    # 646
    ('ndow."),g["charge',
     'ndow."),h["charge'),
    # 647
    ('etSoc"]=se("charge',
     'etSoc"]=le("charge'),
    # 648
    ('c:null),g["charge',
     'c:null),h["charge'),
    # 649
    ('ll};let D=i?z(n,i.active):!1,P=o?M(n,o.power):i?M(n,i.export_',
     'll};let C=o?z(n,o.active):!1,k=i?T(n,i.power):o?T(n,o.export_'),
    # 650
    ('r):null,W=o?M(n,o.stop_soc):i?M(n,i.stop_soc):null,f=i&&D?M(n,i.active_',
     'r):null,D=i?T(n,i.stop_soc):o?T(n,o.stop_soc):null,f=o&&C?T(n,o.active_'),
    # 651
    (':null,w=i&&D?M(n,i.active_',
     ':null,w=o&&C?T(n,o.active_'),
    # 652
    ('c):null,A=o?lr(B(n,o.start)):null,$=o?M(n,o.duration):i?M(n,i.duration):null;g["export',
     'c):null,P=i?_r(I(n,i.start)):null,O=i?T(n,i.duration):o?T(n,o.duration):null;h["export'),
    # 653
    ('owerW"]=se("export',
     'owerW"]=le("export'),
    # 654
    ('powerW",P,"The ex',
     'powerW",k,"The ex'),
    # 655
    ('ad.",f),g["export',
     'ad.",f),h["export'),
    # 656
    ('opSoc"]=se("export',
     'opSoc"]=le("export'),
    # 657
    ('topSoc",W,"The St',
     'topSoc",D,"The St'),
    # 658
    ('ad.",w),g["export',
     'ad.",w),h["export'),
    # 659
    ('rtMin"]=se("export',
     'rtMin"]=le("export'),
    # 660
    ('artMin",A,o?"The sc',
     'artMin",P,i?"The sc'),
    # 661
    ('time."),g["export',
     'time."),h["export'),
    # 662
    ('onMin"]=se("export',
     'onMin"]=le("export'),
    # 663
    ('ionMin",$,"The ex',
     'ionMin",O,"The ex'),
    # 664
    ('.");let T=pi(n,t.reserve);g["reserv',
     '.");let A=qt(n,t.reserve);h["reserv'),
    # 665
    ('upPct"]=T.known?se("reserv',
     'upPct"]=A.known?le("reserv'),
    # 666
    ('kupPct",T.value,T.reason)',
     'kupPct",A.value,A.reason)'),
    # 667
    (',reason:T.reason,',
     ',reason:A.reason,'),
    # 668
    ('d:null},g["reserv',
     'd:null},h["reserv'),
    # 669
    ('ll};let Me={};for(let k of ye)Me[k]=g[k].value!==null?g[k].value:Z[k].min;let Q=jn(Me,"owner"),Jt=a?z(n,a',
     'll};let Y={};for(let M of ke)Y[M]=h[M].value!==null?h[M].value:te[M].min;let ee=rr(Y,"owner"),cn=a?z(n,a'),
    # 670
    ('med):!1,lt=r?z(n,r',
     'med):!1,ft=r?z(n,r'),
    # 671
    ('ive):!1,Qt=o?z(n,o.armed):!1,Yr=["charg',
     'ive):!1,dn=i?z(n,i.armed):!1,ya=["charg'),
    # 672
    ('ndMin"],qr=["expor',
     'ndMin"],Sa=["expor'),
    # 673
    ('onMin"],ct=(k,N)=>{let F=rt(Q,{type:N,path:k});F.ok&&(Q=F.settings)},Zt=(k,N,F)=>{for(let O of k)g[O].value!',
     'onMin"],gt=(M,$)=>{let U=st(ee,{type:$,path:M});U.ok&&(ee=U.settings)},un=(M,$,U)=>{for(let L of M)h[L].value!'),
    # 674
    ('=null&&(F?(ct(O,"arm"),ct(O,"begin")):N&&ct(O,"arm"))};Zt(Yr,Jt,lt),Zt(qr,Qt,D);for(let k of ye){let N=g[k];if(N.value===null||N.observe',
     '=null&&(U?(gt(L,"arm"),gt(L,"begin")):$&&gt(L,"arm"))};un(ya,cn,ft),un(Sa,dn,C);for(let M of ke){let $=h[M];if($.value===null||$.observe'),
    # 675
    ('nue;let F=rt(Q,{type:"',
     'nue;let U=st(ee,{type:"'),
    # 676
    ('k",path:k,observed:N.observed});F.ok&&(Q=F.settings)}let en=null;if(d.chargeT',
     'k",path:M,observed:$.observed});U.ok&&(ee=U.settings)}let pn=null;if(c.chargeT'),
    # 677
    ('==null&&g["charge',
     '==null&&h["charge'),
    # 678
    ('==null&&d.chargeT',
     '==null&&c.chargeT'),
    # 679
    ('etPct!==g["charge',
     'etPct!==h["charge'),
    # 680
    ('ue){let k=rt(Q,{type:"',
     'ue){let M=st(ee,{type:"'),
    # 681
    ('",value:d.chargeT',
     '",value:c.chargeT'),
    # 682
    ('ence"});k.ok&&(Q=k.settings,en=Q.fields[',
     'ence"});M.ok&&(ee=M.settings,pn=ee.fields['),
    # 683
    ('ll)}let tn=ye.map(k=>{let N=g[k],F=Q.fields[k],O=Z[k];return k==="rese',
     'll)}let mn=ke.map(M=>{let $=h[M],U=ee.fields[M],L=te[M];return M==="rese'),
    # 684
    ('upPct"&&N.value===null&&T.known&&T.value!=',
     'upPct"&&$.value===null&&A.known&&A.value!='),
    # 685
    ('l?{path:k,label:O.label,unit:O.unit,kn',
     'l?{path:M,label:L.label,unit:L.unit,kn'),
    # 686
    ('0,value:T.value,state:F.state,source:F.source,',
     '0,value:A.value,state:U.state,source:U.source,'),
    # 687
    (' from "+O.min+" to "+O.max+" o',
     ' from "+L.min+" to "+L.max+" o'),
    # 688
    (' from "+Ee+" to "+ke+" %."}:{path:k,label:O.label,unit:O.unit,known:N.value!=',
     ' from "+Me+" to "+Te+" %."}:{path:M,label:L.label,unit:L.unit,known:$.value!='),
    # 689
    ('null,...N.value==',
     'null,...$.value=='),
    # 690
    ('{reason:N.reason}',
     '{reason:$.reason}'),
    # 691
    ('},value:F.value,state:F.state,source:F.source,',
     '},value:U.value,state:U.state,source:U.source,'),
    # 692
    ('bserved:F.observe',
     'bserved:U.observe'),
    # 693
    ('roposal:k==="char',
     'roposal:M==="char'),
    # 694
    ('getSoc"?en:null}}),je=[],nn=null;if(p){let k=[],N=te=>g[te].value;if(Jt||lt){let te=N("charge',
     'getSoc"?pn:null}}),Xe=[],hn=null;if(p){let M=[],$=re=>h[re].value;if(cn||ft){let re=$("charge'),
    # 695
    ('rtMin"),Re=N("charge',
     'rtMin"),Pe=$("charge'),
    # 696
    ('owerW"),ve=N("charge',
     'owerW"),xe=$("charge'),
    # 697
    ('etSoc");te===null|',
     'etSoc");re===null|'),
    # 698
    ('==null||Re===null||ve===null?je.push("T',
     '==null||Pe===null||xe===null?Xe.push("T'),
    # 699
    ('ble: "+(ve===null?',
     'ble: "+(xe===null?'),
    # 700
    ('ble.")):k.push({a',
     'ble.")):M.push({a'),
    # 701
    ('e",startMin:te,durationMin',
     'e",startMin:re,durationMin'),
    # 702
    ('rgetSoc:ve,powerW:Re})}if(Qt||D){let te=N("export',
     'rgetSoc:xe,powerW:Pe})}if(dn||C){let re=$("export'),
    # 703
    ('rtMin"),Re=N("export',
     'rtMin"),Pe=$("export'),
    # 704
    ('owerW"),ve=N("export',
     'owerW"),xe=$("export'),
    # 705
    ('opSoc"),an=N("export',
     'opSoc"),gn=$("export'),
    # 706
    ('onMin");te===null||Re===null||ve===null||an===null?je.push("T',
     'onMin");re===null||Pe===null||xe===null||gn===null?Xe.push("T'),
    # 707
    ('able."):k.push({a',
     'able."):M.push({a'),
    # 708
    ('tartMin:te,durationMin:an,targetSoc:ve,powerW:Re})}let F=null,O=s?ci(s):null;O&&(z(n,O.fpActive)||z(n,O.fpOp)||z(n,O.fpSnapshot))||lt||r&&(z(',
     'tartMin:re,durationMin:gn,targetSoc:xe,powerW:Pe})}let U=null,L=s?Wo(s):null;L&&(z(n,L.fpActive)||z(n,L.fpOp)||z(n,L.fpSnapshot))||ft||r&&(z('),
    # 709
    ('valid))?F="Free Power":(O&&(z(n,O.dgActive)||z(n,O.dgOp)||z(n,O.dgSnapshot))||D||i&&(z(n,i.operati',
     'valid))?U="Free Power":(L&&(z(n,L.dgActive)||z(n,L.dgOp)||z(n,L.dgSnapshot))||C||o&&(z(n,o.operati'),
    # 710
    ('s)||z(n,i.snapsho',
     's)||z(n,o.snapsho'),
    # 711
    ('id)))&&(F="Dump t',
     'id)))&&(U="Dump t'),
    # 712
    ('d");let rn=t.control_lock?B(n,t.con',
     'd");let fn=t.control_lock?I(n,t.con'),
    # 713
    ('ff":!1;!rn&&k.some(te=>te.action=',
     'ff":!1;!fn&&M.some(re=>re.action='),
    # 714
    ('port")&&je.push(t.',
     'port")&&Xe.push(t.'),
    # 715
    ('afe)."),nn=Zn({baseli',
     'afe)."),hn=dr({baseli'),
    # 716
    ('tervals:k,observe',
     'tervals:M,observe'),
    # 717
    ('onOwner:F,controlLocked:!rn})}let Xr=mi(or({advice:d.advice,',
     'onOwner:U,controlLocked:!fn})}let Ea=Vo(br({advice:c.advice,'),
    # 718
    ('ettings:Q}),tn,d);return',
     'ettings:ee}),mn,c);return'),
    # 719
    ('ettings:Q,fields:tn,tomorrow:Xr,tou:{re',
     'ettings:ee,fields:mn,tomorrow:Ea,tou:{re'),
    # 720
    ('compile:nn,notes:je},overri',
     'compile:hn,notes:Xe},overri'),
    # 721
    ('ailable:d.availab',
     'ailable:c.availab'),
    # 722
    ('iceNote:d.note,cu',
     'iceNote:c.note,cu'),
    # 723
    ('Reserve:T}}function mi(e,n,t){let r=d=>n.find',
     'Reserve:A}}function Vo(e,n,t){let r=c=>n.find'),
    # 724
    ('.path===d)?.known',
     '.path===c)?.known'),
    # 725
    ('=n.find(d=>d.path===',
     '=n.find(c=>c.path==='),
    # 726
    ('upPct"),i=a!==voi',
     'upPct"),o=a!==voi'),
    # 727
    ('=void 0,o=e.why.filter(d=>d.origin!',
     '=void 0,i=e.why.filter(c=>c.origin!'),
    # 728
    ('ngs"?!0:d.text.st',
     'ngs"?!0:c.text.st'),
    # 729
    ('etSoc"):d.text.st',
     'etSoc"):c.text.st'),
    # 730
    ('opSoc"):d.text.st',
     'opSoc"):c.text.st'),
    # 731
    ('!0).map(d=>d.origin=',
     '!0).map(c=>c.origin='),
    # 732
    ('tings"&&d.text.st',
     'tings"&&c.text.st'),
    # 733
    ('rve ")&&i?{...d,text:"B',
     'rve ")&&o?{...c,text:"B'),
    # 734
    ('ack)."}:d);r("cha',
     'ack)."}:c);r("cha'),
    # 735
    ('tSoc")||o.push({o',
     'tSoc")||i.push({o'),
    # 736
    ('pSoc")||o.push({o',
     'pSoc")||i.push({o'),
    # 737
    ('pPct")||o.push({o',
     'pPct")||i.push({o'),
    # 738
    (');let s=d=>!d.known&&',
     ');let s=c=>!c.known&&'),
    # 739
    ('ote?{...d,reason:t.note}:d,l=e.res',
     'ote?{...c,reason:t.note}:c,l=e.res'),
    # 740
    (':n.find(d=>d.path===',
     ':n.find(c=>c.path==='),
    # 741
    ('.known&&i?{...e.r',
     '.known&&o?{...e.r'),
    # 742
    ('..e,why:o,importK',
     '..e,why:i,importK'),
    # 743
    (':l}}var V={confir',
     ':l}}var G={confir'),
    # 744
    ('epoch"},hi=/^(\\d{2',
     'epoch"},Go=/^(\\d{2'),
    # 745
    ('2}))?$/,fi=/^(\\d{4',
     '2}))?$/,Ho=/^(\\d{4'),
    # 746
    ('unction gi(e){if(e',
     'unction Bo(e){if(e'),
    # 747
    ('l;let n=hi.exec(e.',
     'l;let n=Go.exec(e.'),
    # 748
    ('unction bi(e,n){let t=B(e,n);re',
     'unction Ko(e,n){let t=I(e,n);re'),
    # 749
    ('unction ur(e,n,t){let r=B(e,n);if',
     'unction yr(e,n,t){let r=I(e,n);if'),
    # 750
    ('};let a=fi.exec(r.',
     '};let a=Ho.exec(r.'),
    # 751
    ('."};let i=e[n]?.a',
     '."};let o=e[n]?.a'),
    # 752
    (' typeof i!="numbe',
     ' typeof o!="numbe'),
    # 753
    ('sFinite(i)?{ok:!1',
     'sFinite(o)?{ok:!1'),
    # 754
    ('h.round(i/60),tex',
     'h.round(o/60),tex'),
    # 755
    ('3]}}var pr=4102444800,vi="Held t',
     '3]}}var Sr=4102444800,jo="Held t'),
    # 756
    ('e two.",_i="A reco',
     'e two.",zo="A reco'),
    # 757
    ('es it.",wi="This r',
     'es it.",Yo="This r'),
    # 758
    ('unction xi(e){let ',
     'unction qo(e){let '),
    # 759
    ('146097),i=r-a*146097,o=Math.floor((i-Math.floor(i/1460)+M',
     '146097),o=r-a*146097,i=Math.floor((o-Math.floor(o/1460)+M'),
    # 760
    ('h.floor(i/36524)-',
     'h.floor(o/36524)-'),
    # 761
    ('h.floor(i/146096)',
     'h.floor(o/146096)'),
    # 762
    ('/365),s=i-(365*o+Math.floor(o/4)-Math.floor(o/100)),l',
     '/365),s=o-(365*i+Math.floor(i/4)-Math.floor(i/100)),l'),
    # 763
    ('2)/153),d=s-Math.',
     '2)/153),c=s-Math.'),
    # 764
    ('3:l-9,p=o+a*400+(',
     '3:l-9,p=i+a*400+('),
    # 765
    (')+"-"+v(d)+" "+v(',
     ')+"-"+v(c)+" "+v('),
    # 766
    ('unction yi(e,n,t){',
     'unction Xo(e,n,t){'),
    # 767
    ('};let r=M(e,n);if',
     '};let r=T(e,n);if'),
    # 768
    ('(r<0||r>pr)return{',
     '(r<0||r>Sr)return{'),
    # 769
    ('0 and "+pr+" secon',
     '0 and "+Sr+" secon'),
    # 770
    (':a,text:xi(a)+" UT',
     ':a,text:qo(a)+" UT'),
    # 771
    ('unction Si(e,n,t){',
     'unction Jo(e,n,t){'),
    # 772
    ('unction Ei(e,n,t){',
     'unction Qo(e,n,t){'),
    # 773
    (':a};let i=[];for(let o of de){let s=J[o],l=V[o+"_start"],d=V[o+"_expires"],u=V[o+"_expir',
     ':a};let o=[];for(let i of ue){let s=Z[i],l=G[i+"_start"],c=G[i+"_expires"],u=G[i+"_expir'),
    # 774
    ('och"],p=ur(e,d,s+" expiry"),v=yi(e,u,s);',
     'och"],p=yr(e,c,s+" expiry"),v=Xo(e,u,s);'),
    # 775
    ('nt"in v?i.push(s)',
     'nt"in v?o.push(s)'),
    # 776
    (');let b=Si(p,v,n),g=b.endFr',
     ');let b=Jo(p,v,n),h=b.endFr'),
    # 777
    ('xt:null,E=null;if',
     'xt:null,y=null;if'),
    # 778
    ('ndMin,R=ur(e,l,s+"',
     'ndMin,R=yr(e,l,s+"'),
    # 779
    ('se if(x>ue[o])t.push',
     'se if(x>pe[i])t.push'),
    # 780
    ('lse{let D={kind:o,started',
     'lse{let C={kind:i,started'),
    # 781
    ('tMin:_},P=!0;if(o==="prep',
     'tMin:_},k=!0;if(i==="prep'),
    # 782
    ('t"){let W=M(e,V.prepare',
     't"){let D=T(e,G.prepare'),
    # 783
    ('eserve);W===null|',
     'eserve);D===null|'),
    # 784
    ('Integer(W)||W<h.reserveMin||W>h.reserve',
     'Integer(D)||D<g.reserveMin||D>g.reserve'),
    # 785
    ('nside "+h.reserveMin+"-"+h.reserve',
     'nside "+g.reserveMin+"-"+g.reserve'),
    # 786
    ('sted."),P=!1):D.reservePct=W}P&&(E={override:D,label:s',
     'sted."),k=!1):C.reservePct=D}k&&(y={override:C,label:s'),
    # 787
    ('resText:g??"",rem',
     'resText:h??"",rem'),
    # 788
    ('"epoch"?vi:""})}}}E&&r.push(E),a.push({kind:o,label:s',
     '"epoch"?jo:""})}}}y&&r.push(y),a.push({kind:i,label:s'),
    # 789
    ('ll?null:g,note:E?E.note:b.',
     'll?null:h,note:y?y.note:b.'),
    # 790
    ('active"?wi:b.read=',
     'active"?Yo:b.read='),
    # 791
    ('adable"?_i:"",epoc',
     'adable"?zo:"",epoc'),
    # 792
    ('}return i.length>',
     '}return o.length>'),
    # 793
    ('rd of "+i.join(",',
     'rd of "+o.join(",'),
    # 794
    (', so "+(i.length=',
     ', so "+(o.length='),
    # 795
    ('unction ki(e){let n=M(e,V.revisio',
     'unction Zo(e){let n=T(e,G.revisio'),
    # 796
    ('"}}function Mi(e,n,t,r=nul',
     '"}}function ei(e,n,t,r=nul'),
    # 797
    ('.values(V),i=a.filter(g=>e[g]===void 0);if(i.length=',
     '.values(G),o=a.filter(h=>e[h]===void 0);if(o.length='),
    # 798
    ('ull;let o=bi(e,V.confirm',
     'ull;let i=Ko(e,G.confirm'),
    # 799
    ('nfirmed:o,minExpiryMin:M(e,V.min_exp',
     'nfirmed:i,minExpiryMin:T(e,G.min_exp'),
    # 800
    ('aultMin:M(e,V.hold_de',
     'aultMin:T(e,G.hold_de'),
    # 801
    ('dCapMin:M(e,V.hold_ca',
     'dCapMin:T(e,G.hold_ca'),
    # 802
    ('ntilMin:gi(B(e,V.skip_un',
     'ntilMin:Bo(I(e,G.skip_un'),
    # 803
    ('pCapMin:M(e,V.skip_ca',
     'pCapMin:T(e,G.skip_ca'),
    # 804
    ('aultMin:M(e,V.cut_def',
     'aultMin:T(e,G.cut_def'),
    # 805
    ('tCapMin:M(e,V.cut_cap',
     'tCapMin:T(e,G.cut_cap'),
    # 806
    ('ervePct:M(e,V.cut_res',
     'ervePct:T(e,G.cut_res'),
    # 807
    ('rve)},l=Ft(s,{curr',
     'rve)},l=jt(s,{curr'),
    # 808
    ('Pct:t}),d=Ft(s),u=[]',
     'Pct:t}),c=jt(s),u=[]'),
    # 809
    ('ords:v}=Ei(e,n,u),',
     'ords:v}=Qo(e,n,u),'),
    # 810
    ('.filter(g=>g.read!==',
     '.filter(h=>h.read!=='),
    # 811
    ('!p.some(E=>E.overrid',
     '!p.some(y=>y.overrid'),
    # 812
    ('.kind===g.kind));',
     '.kind===h.kind));'),
    # 813
    ('missing:i,confirmed:o,policy:',
     'missing:o,confirmed:i,policy:'),
    # 814
    ('tPolicy:d,socPct:',
     'tPolicy:c,socPct:'),
    # 815
    ('evision:ki(e),acti',
     'evision:Zo(e),acti'),
    # 816
    ('unction mr(e,n,t){let r=dr(e,n),a=',
     'unction Er(e,n,t){let r=xr(e,n),a='),
    # 817
    ('upPct"),i=e.plan?',
     'upPct"),o=e.plan?'),
    # 818
    ('ery_soc,o=i?M(n,i):null,s=Mi(n,t,a&&',
     'ery_soc,i=o?T(n,o):null,s=ei(n,t,a&&'),
    # 819
    ('ue:null,o);return',
     'ue:null,i);return'),
    # 820
    ('ll}}var Be=Object.',
     'll}}var ze=Object.'),
    # 821
    ('wn."}}),Ri="SHADOW',
     'wn."}}),ti="SHADOW'),
    # 822
    ('thing.",Pi="Quick ',
     'thing.",ni="Quick '),
    # 823
    ('t yet.",Ti="Quick ',
     't yet.",ri="Quick '),
    # 824
    ('ctive.",Ai="Status',
     'ctive.",ai="Status'),
    # 825
    ('ssion.",Ci="This l',
     'ssion.",oi="This l'),
    # 826
    ('unction Bt(e,n){re',
     'unction Qt(e,n){re'),
    # 827
    ('."}function Kt(e,n){return',
     '."}function Zt(e,n){return'),
    # 828
    ('ds in "+ee(e.endMi',
     'ds in "+ne(e.endMi'),
    # 829
    ('e)"}var Di={HIGH:"',
     'e)"}var ii={HIGH:"'),
    # 830
    ('dence"},Gt=e=>e.to',
     'dence"},Xt=e=>e.to'),
    # 831
    ('unction Ht(e){return Be[e]}function hr(e){retu',
     'unction Jt(e){return ze[e]}function kr(e){retu'),
    # 832
    (' %`}var Ni=e=>"time"in Z[e.path]',
     ' %`}var si=e=>"time"in te[e.path]'),
    # 833
    ('unction fr(e,n){return Ni(e)?j(n)',
     'unction Rr(e,n){return si(e)?j(n)'),
    # 834
    ('unction Oi(e){if(!',
     'unction li(e){if(!'),
    # 835
    ('.",chip:Be.UNKNOWN',
     '.",chip:ze.UNKNOWN'),
    # 836
    ('[],t=r=>fr(e,r);re',
     '[],t=r=>Rr(e,r);re'),
    # 837
    ('!0,text:fr(e,e.val',
     '!0,text:Rr(e,e.val'),
    # 838
    ('"",chip:Ht(e.state',
     '"",chip:Jt(e.state'),
    # 839
    ('unction Ii(e){let ',
     'unction ci(e){let '),
    # 840
    ('ull}var $i={"nativ',
     'ull}var di={"nativ'),
    # 841
    (' plan"},Li={OK:"Co',
     ' plan"},ui={OK:"Co'),
    # 842
    ('unction Wi(e){let ',
     'unction pi(e){let '),
    # 843
    (')=>{let d=t.slotR',
     ')=>{let c=t.slotR'),
    # 844
    ('SMATCH"?Ii(s):null',
     'SMATCH"?ci(s):null'),
    # 845
    (' to ${j(d.intende',
     ' to ${j(c.intende'),
    # 846
    ('tartMin,d.intende',
     'tartMin,c.intende'),
    # 847
    ('dedText:hr(s.inten',
     'dedText:kr(s.inten'),
    # 848
    ('bserved?hr(s.obser',
     'bserved?kr(s.obser'),
    # 849
    ('ginText:$i[s.origi',
     'ginText:di[s.origi'),
    # 850
    ('in,chip:Be[p],mism',
     'in,chip:ze[p],mism'),
    # 851
    ('.length,i=[...new',
     '.length,o=[...new'),
    # 852
    ('otes])],o;return ',
     'otes])],i;return '),
    # 853
    ('allback?o="No arm',
     'allback?i="No arm'),
    # 854
    ('==="OK"?o=`If the',
     '==="OK"?i=`If the'),
    # 855
    ('ASIBLE"?o="The pl',
     'ASIBLE"?i="The pl'),
    # 856
    ('NFLICT"?o="The in',
     'NFLICT"?i="The in'),
    # 857
    ('iewed.":o="The pl',
     'iewed.":i="The pl'),
    # 858
    ('eadline:o,statusText:Li[t.statu',
     'eadline:i,statusText:ui[t.statu'),
    # 859
    ('reasons:i,slots:r',
     'reasons:o,slots:r'),
    # 860
    (':a}}var Fi={hold_b',
     ':a}}var mi={hold_b'),
    # 861
    ('unction Ui(){let e',
     'unction hi(){let e'),
    # 862
    ('${r} %`:ee(r),n={m',
     '${r} %`:ne(r),n={m'),
    # 863
    (';return ir.map(t=>',
     ';return gr.map(t=>'),
    # 864
    ('unction gr(e){let n=t=>ee(t);retu',
     'unction Mr(e){let n=t=>ne(t);retu'),
    # 865
    (' you: ${J.hold_ba',
     ' you: ${Z.hold_ba'),
    # 866
    ('in)}; ${J.skip_to',
     'in)}; ${Z.skip_to'),
    # 867
    ('in)}; ${J.prepare',
     'in)}; ${Z.prepare'),
    # 868
    ('ed: ${n(ue.hold_ba',
     'ed: ${n(pe.hold_ba'),
    # 869
    (')}, ${n(ue.skip_to',
     ')}, ${n(pe.skip_to'),
    # 870
    (')}, ${n(ue.prepare',
     ')}, ${n(pe.prepare'),
    # 871
    ('unction Vi(e){retu',
     'unction fi(e){retu'),
    # 872
    ('.map(n=>J[n.kind]',
     '.map(n=>Z[n.kind]'),
    # 873
    ('unction Gi(e){let ',
     'unction gi(e){let '),
    # 874
    ('ive.map(i=>({kind:i.overrid',
     'ive.map(o=>({kind:o.overrid'),
    # 875
    ('d,label:i.label,u',
     'd,label:o.label,u'),
    # 876
    ('until ${i.expires',
     'until ${o.expires'),
    # 877
    ('ds in ${ee(i.remaini',
     'ds in ${ne(o.remaini'),
    # 878
    ('ectText:Fi[i.override.kind](i.overrid',
     'ectText:mi[o.override.kind](o.overrid'),
    # 879
    ('Reserve:i.overrid',
     'Reserve:o.overrid'),
    # 880
    ('&typeof i.overrid',
     '&typeof o.overrid'),
    # 881
    ('.socPct<i.overrid',
     '.socPct<o.overrid'),
    # 882
    ('ervePct?Bt(e.socPct,i.overrid',
     'ervePct?Qt(e.socPct,o.overrid'),
    # 883
    ('ll,note:i.note}))',
     'll,note:o.note}))'),
    # 884
    ('ne:n.ok?gr(n.confi',
     'ne:n.ok?Mr(n.confi'),
    # 885
    ('licy.ok?gr(e.start',
     'licy.ok?Mr(e.start'),
    # 886
    ('k||t?[]:Ui(),revis',
     'k||t?[]:hi(),revis'),
    # 887
    ('eld.map(i=>({kind:i.kind,label:i.label,text:Kt(i,e.nowMin),note:i.note}))',
     'eld.map(o=>({kind:o.kind,label:o.label,text:Zt(o,e.nowMin),note:o.note}))'),
    # 888
    ('s],note:Ai,recordsNote:Ci}}function vr(e){let ',
     's],note:ai,recordsNote:oi}}function Ar(e){let '),
    # 889
    ('rrow,r=(i,o,s,l)=>s',
     'rrow,r=(o,i,s,l)=>s'),
    # 890
    ('wn?{key:i,label:o,known:!',
     'wn?{key:o,label:i,known:!'),
    # 891
    ('"",chip:Ht(s.state)}:{key:i,label:o,known:!',
     '"",chip:Jt(s.state)}:{key:o,label:i,known:!'),
    # 892
    ('ote:"",chip:Be.UNKNOWN},a=',
     'ote:"",chip:ze.UNKNOWN},a='),
    # 893
    ('portKwh,Gt),r("exp',
     'portKwh,Xt),r("exp'),
    # 894
    ('portKwh,Gt),r("sol',
     'portKwh,Xt),r("sol'),
    # 895
    ('olarKwh,Gt),r("fin',
     'olarKwh,Xt),r("fin'),
    # 896
    ('nishMin,i=>j(i)),r("re',
     'nishMin,o=>j(o)),r("re'),
    # 897
    ('ervePct,i=>`${i} %`)];r',
     'ervePct,o=>`${o} %`)];r'),
    # 898
    ('!0,text:Di[t.confi',
     '!0,text:ii[t.confi'),
    # 899
    ('"",chip:Ht(t.confi',
     '"",chip:Jt(t.confi'),
    # 900
    ('ote:"",chip:Be.UNKNOWN}),{',
     'ote:"",chip:ze.UNKNOWN}),{'),
    # 901
    ('tusLine:Ri,adviceN',
     'tusLine:ti,adviceN'),
    # 902
    ('why.map(i=>({origin:i.origin,text:i.text}))',
     'why.map(o=>({origin:o.origin,text:o.text}))'),
    # 903
    ('lds.map(Oi),tou:Wi(e),over',
     'lds.map(li),tou:pi(e),over'),
    # 904
    ('gth===0?Ti:`Quick ',
     'gth===0?ri:`Quick '),
    # 905
    ('des.map(i=>J[i.kind]).',
     'des.map(o=>Z[o.kind]).'),
    # 906
    ('nly).`)+Vi(n):e.ov',
     'nly).`)+fi(n):e.ov'),
    # 907
    ('gth===0?Pi:`Quick ',
     'gth===0?ni:`Quick '),
    # 908
    ('des.map(i=>i.kind).j',
     'des.map(o=>o.kind).j'),
    # 909
    ('Block:n?Gi(n):null}}var br={import',
     'Block:n?gi(n):null}}var Tr={import'),
    # 910
    ('unction _r(e){let ',
     'unction Pr(e){let '),
    # 911
    ('.known&&br[s.key]!',
     '.known&&Tr[s.key]!'),
    # 912
    ('.map(s=>br[s.key]+',
     '.map(s=>Tr[s.key]+'),
    # 913
    ('eadline,i=null,o=!1;if(r',
     'eadline,o=null,i=!1;if(r'),
    # 914
    ('$/,"")),i=s.join(',
     '$/,"")),o=s.join('),
    # 915
    ('\\xB7 "),o=!r.poli',
     '\\xB7 "),i=!r.poli'),
    # 916
    (',limits:i,limitsAttention:o}}function jt(e){return c`<span c',
     ',limits:o,limitsAttention:i}}var H={mode:"input_select.ecco_gentle_mode",manual_current:"input_number.ecco_gentle_request_manual",target_soc:"input_number.ecco_gentle_manual_target_soc",finish_time:"input_datetime.ecco_gentle_manual_window_end",auto_request:"sensor.ecco_gentle_auto_request",status:"sensor.ecco_gentle_auto_status"},Cr=5,Dr=185,Nr=5,Or=["Manual","Auto"],dt=e=>typeof e=="number"&&Number.isInteger(e)&&e>=Cr&&e<=Dr&&e%Nr===0,tn=e=>typeof e=="number"&&Number.isInteger(e)&&e>=0&&e<=100,bi=/^([01][0-9]|2[0-3]):[0-5][0-9](?::00)?$/;function Ir(e){return e==="Manual"||e==="Auto"?{domain:"input_select",service:"select_option",data:{entity_id:H.mode,option:e}}:null}function $r(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return dt(n)?{domain:"input_number",service:"set_value",data:{entity_id:H.manual_current,value:n}}:null}function Lr(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return tn(n)?{domain:"input_number",service:"set_value",data:{entity_id:H.target_soc,value:n}}:null}function Wr(e){let n=e.trim();return bi.test(n)?{domain:"input_datetime",service:"set_datetime",data:{entity_id:H.finish_time,time:n.slice(0,5)+":00"}}:null}function Fr(e){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let n=e;if(Object.keys(e).sort().join(",")!=="data,domain,service"||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let t=n.data,r=Object.keys(n.data).sort().join(",");return n.domain==="input_select"&&n.service==="select_option"?r==="entity_id,option"&&t.entity_id===H.mode&&(t.option==="Manual"||t.option==="Auto"):n.domain==="input_number"&&n.service==="set_value"?r!=="entity_id,value"?!1:t.entity_id===H.manual_current&&dt(t.value)||t.entity_id===H.target_soc&&tn(t.value):n.domain==="input_datetime"&&n.service==="set_datetime"?r==="entity_id,time"&&t.entity_id===H.finish_time&&typeof t.time=="string"&&/^([01][0-9]|2[0-3]):[0-5][0-9]:00$/.test(t.time):!1}var vi="The Gentle charge status is not available.",ct=(e,n)=>{let t=e[n]?.state;return typeof t=="string"&&t!=="unknown"&&t!=="unavailable"&&t!==""?t:null};function en(e,n){let t=ct(e,n);if(t===null||!/^-?[0-9]+(?:\\.[0-9]+)?$/.test(t.trim()))return null;let r=Number(t);return Number.isFinite(r)?r:null}function Ur(e){for(let l of[H.mode,H.manual_current,H.target_soc,H.finish_time])if(e[l]===void 0)return null;let n=ct(e,H.mode),t=n==="Auto"?"Auto":"Manual",r=en(e,H.manual_current),a=en(e,H.auto_request),o=en(e,H.target_soc),i=ct(e,H.finish_time),s=ct(e,H.status);return{mode:t,modeReadable:n==="Auto"||n==="Manual",manualCurrent:r!==null&&dt(r)?r:null,autoCurrent:t==="Auto"&&a!==null&&dt(a)?a:null,targetSoc:o!==null&&tn(o)?o:null,finishTime:i!==null&&/^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(i)?i.slice(0,5):null,status:s!==null?s:vi}}function Vr(){let e=[];for(let n=Cr;n<=Dr;n+=Nr)e.push(n);return e}var B={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function nn(e,n,t){let r={kind:e};return n.untilLocal===!0?r.until_local=!0:typeof n.expiryMin=="number"&&(r.expiry_min=n.expiryMin),typeof t=="number"&&(r.expected_revision=t),{domain:"script",service:"turn_on",data:{entity_id:B.start_script,variables:r}}}function Gr(e,n){let t={kind:e};return typeof n=="number"&&(t.expected_revision=n),{domain:"script",service:"turn_on",data:{entity_id:B.cancel_script,variables:t}}}function Hr(e){return/^script\\.[a-z0-9_]+$/.test(e)?{domain:"script",service:"turn_on",data:{entity_id:e}}:null}function Br(e,n){if(typeof e!="object"||e===null)return!1;if(Fr(e))return!0;let t=e;if(t.domain!=="script"||t.service!=="turn_on"||typeof t.data!="object"||t.data===null)return!1;let r=t.data;if(Object.keys(t.data).some(i=>i!=="entity_id"&&i!=="variables"))return!1;let a=r.entity_id,o=typeof n=="string"&&n!==""&&a===n;return a!==B.start_script&&a!==B.cancel_script&&!o?!1:r.variables===void 0?!0:typeof r.variables!="object"||r.variables===null||o?!1:Object.keys(r.variables).every(i=>i==="kind"||i==="expiry_min"||i==="until_local"||i==="expected_revision")}var _i=["NOT_ACTIVE","REVISION_CONFLICT","REVISION_UNREADABLE","UNKNOWN_KIND"],wi=" Home Assistant keeps the hold, and any raised reserve, until a cancel is confirmed.";function Kr(e,n,t){let r=n.data.variables??{},a=ue.find(o=>o===r.kind);a!==void 0&&(n.data.entity_id===B.cancel_script?e[a]={revision:typeof r.expected_revision=="number"?r.expected_revision:null,answer:t}:n.data.entity_id===B.start_script&&delete e[a])}function xi(e,n,t,r,a,o){if(!t)return null;let i=t.revision;if(i!==null&&r!==null&&r>i+1)return null;let s=i!==null&&r!==null&&r>i,l=a!==t.answer,c=a==="CANCELLED "+e+".",u=a!==null&&_i.some(y=>a.startsWith("REFUSED "+y+" "));if(l&&!c&&!u)return null;if(!s&&!l)return{outcome:"pending",text:"Cancel sent for "+n+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(o===void 0)return{outcome:"pending",text:"Cancel sent for "+n+". The records cannot be read back because the current time is not known."};let p=o.read==="cleared",v=o.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+n+": "+v+(r!==null?" (plan revision "+r+")":"")+"."};if(p&&u)return{outcome:"confirmed",text:"Nothing to cancel for "+n+": "+(o.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+v+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let b=o.read==="active"?"a record still holds it until "+(o.endText??"an unknown time"):"a record cannot be read here",h=u&&!s?"Home Assistant did not carry it out. Its answer was: "+a+" "+b.charAt(0).toUpperCase()+b.slice(1):b;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+h+"."+wi}}var Ye={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function yi(e,n){let t=p=>e[p]!==void 0,r=t(B.start_script),a=t(B.cancel_script),o=t(G.confirmed),i=t(Ye.effective_reserve),s=t(Ye.export_hold),l=typeof n=="string"&&n!==""?n:null,c=l===null?"not_configured":t(l)?"installed":"missing",u=[];return r||u.push(B.start_script),a||u.push(B.cancel_script),o||u.push(G.confirmed),i||u.push(Ye.effective_reserve),s||u.push(Ye.export_hold),c==="missing"&&l!==null&&u.push(l),{startScript:r,cancelScript:a,confirmationSwitch:o,effectiveReserve:i,exportHold:s,guardedDump:c,missing:u}}var Si="Overrides ready.",Ei="Overrides only partly ready.",ki="Turn on the confirmation switch: override limits reviewed and confirmed.";function Ri(e,n,t,r){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+B.start_script+", "+B.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?B.cancel_script:B.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(n===!1)return{kind:"needs_confirmation",text:ki};if(n===null)return{kind:"confirmation_unreadable",text:"The confirmation switch (override limits reviewed and confirmed) cannot be read, so no override can be started."};if(!t.ok)return{kind:"limits_unusable",text:"The override limits are not usable: "+(t.reasons&&t.reasons[0]||"see the limits below.")};if(r!==null)return{kind:"revision_unreadable",text:r.replace(/\\.$/,"")+", so no override can be started."};let a=[];return e.effectiveReserve||a.push("the effective-reserve sensor"),e.exportHold||a.push("the export-hold sensor"),e.guardedDump==="missing"&&a.push("the guarded Dump to Grid start script"),a.length?{kind:"ready_with_gaps",text:Ei+" Not found: "+a.join(", ")+"."}:{kind:"ready",text:Si}}function rn(e){let n=Ye.effective_reserve;if(e[n]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(I(e,n)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let t=T(e,n);return t===null||t<Me||t>Te?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+Me+" to "+Te}:{known:!0,value:t,reason:""}}function Mi(e,n,t,r,a=null){let o=e!==null&&t!==null?t>Math.ceil(e):null,i=a!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:n,targetPct:t,targetReason:r,planPct:a!==null&&a.known?a.value:null,planReason:a!==null&&!a.known?a.reason:"",nowText:e!==null?i+" "+e+" %":i+" unknown ("+n+")",targetText:t!==null?"Power cut target "+t+" %":"Power cut target unknown ("+r+")",planText:a===null?null:a.known?"Plan reserve now "+a.value+" %":"Plan reserve now unknown ("+a.reason+")",canRaise:o}}function jr(e){let n=e.snap.helpers;if(!n)return null;let t=Math.floor(e.nowMs/6e4),r=n.revision.known?n.revision.value:null,a=[B.start_script,B.cancel_script].filter(_=>e.states[_]===void 0),o=e.snap.fields.find(_=>_.path==="reserve.backupPct"),i=o&&o.known?o.value:null,s=n.startPolicy.ok?n.startPolicy.config:null,l=yi(e.states,e.guardedStart),c=Ri(l,n.confirmed,n.startPolicy.ok?{ok:!0}:{ok:!1,reasons:n.startPolicy.reasons},n.revision.known?null:n.revision.reason),u=e.snap.currentReserve,p=rn(e.states),v=n.active.length>0||n.held.length>0||p.known&&(i===null||p.value!==i),b=Mi(i,u?u.reason:"The backup reserve cannot be read.",s?s.cutReservePct:null,"the override limits are not usable",v?p:null),h=I(e.states,B.last_result);return{kinds:ue.map(_=>{let R=n.active.find(w=>w.override.kind===_)??null,x=[],C=null;if(!s)C=n.startPolicy.ok?null:n.startPolicy.reasons[0]??"The override limits are not usable.";else{let w=hr(_,s,e.clock),P=w.length?w[0]:null,O=fr(_,t,P?P.expiryMin:null,n.startPolicy,{clock:e.clock,currentReservePct:i});if(!O.ok&&(O.code==="RESERVE_UNKNOWN"||O.code==="RESERVE_BELOW_CURRENT"))C=O.error;else if(_==="prepare_power_cut"&&b.canRaise===!1){let A=b.nowPct,Y=Math.ceil(A);C="The power cut target ("+b.targetPct+" %) is not above the reserve now ("+A+" %"+(Y===A?"":", which the plan uses as "+Y+" %")+"), so it cannot raise the reserve."}else w.length===0?C="No length fits the owner\'s limits.":x=w.map(A=>({id:A.id,label:A.label,isDefault:A.isDefault,call:A.untilMin!==null?nn(_,{untilLocal:!0},r):nn(_,{expiryMin:A.expiryMin},r)}))}let k=n.held.find(w=>w.kind===_)??null,D=R||null,f=_==="prepare_power_cut"&&D&&typeof D.override.reservePct=="number"&&n.socPct!==null&&n.socPct<D.override.reservePct?Qt(n.socPct,D.override.reservePct):null;return{kind:_,label:Z[_],active:R!==null,activeText:R?"Active until "+R.expiresText+" (ends in "+ne(R.remainingMin)+")":k?Zt(k,t):null,held:k!==null,note:(R?R.note:k?k.note:"")||null,readback:xi(_,Z[_],e.cancels?.[_],r,h,n.records.find(w=>w.kind===_)),choices:x,blockedReason:C,cancel:R||k?Gr(_,r):null,belowReserve:f,reserve:_==="prepare_power_cut"?b:null}}),install:l,readiness:c,lastResult:h,missingScripts:a}}var me={script:"script.ecco_reserve_set",result_text:"input_text.ecco_reserve_set_result",fields:["value","confirm"],refusal_codes:["NOT_A_NUMBER","OUT_OF_RANGE","NOT_WHOLE","HELPER_UNREADABLE","DEFAULTS_PENDING","RESERVE_UNREADABLE","CONFIRM_NEEDED"],failure_codes:["WRITE_NOT_CONFIRMED"],result_prefixes:["OK","REFUSED","FAILED","WRITING"],min:0,max:80},ut=me.script,pt=me.min,mt=me.max;function zr(e){return typeof e=="number"&&Number.isFinite(e)&&Number.isInteger(e)&&e>=pt&&e<=mt}function an(e,n){return!zr(e)||typeof n!="boolean"?null:{domain:"script",service:"turn_on",data:{entity_id:ut,variables:{value:e,confirm:n}}}}function Yr(e){if(typeof e!="object"||e===null)return!1;let n=e;if(n.domain!=="script"||n.service!=="turn_on"||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let t=n.data;if(Object.keys(n.data).some(o=>o!=="entity_id"&&o!=="variables")||t.entity_id!==ut||typeof t.variables!="object"||t.variables===null||Array.isArray(t.variables))return!1;let r=t.variables,a=Object.keys(t.variables);return a.length!==2||!a.includes("value")||!a.includes("confirm")?!1:zr(r.value)&&typeof r.confirm=="boolean"}var Ae={owner_reserve:"input_number.ecco_minimum_reserve_soc",first_run_flag:"input_boolean.ecco_defaults_initialized",floor_status:"sensor.ecco_reserve_floor_status",floor_below:"binary_sensor.ecco_reserve_floor_registers_below_reserve"},on=me.result_text,Ti=3e4,Ai=["MATCH","BELOW","ABOVE","PENDING","UNREADABLE"],qr="A register reading is not proof of how the battery behaves.";function Xr(e){return typeof e=="number"&&Number.isFinite(e)&&Number.isInteger(e)&&e>=0&&e<=100?e:null}function Jr(e,n){if(typeof e!="string")return null;let t=e.replace(/\\s+/g," ").trim();return t===""?null:t.slice(0,n)}function Pi(e){let n=Ae.floor_status,t=Ae.floor_below,r=y=>({available:!1,status:"UNAVAILABLE",floorPct:null,planPct:null,headline:y,reason:null,flagState:"unavailable",flagText:"The warning sensor was not read.",problem:y});if(e[n]===void 0)return r("The floor read-back was not found, so nothing can be said about the inverter\'s floor registers.");let a=I(e,n);if(a===null)return r("The floor read-back cannot be read (it is unavailable or unknown), so nothing can be said about the inverter\'s floor registers.");if(!Ai.includes(a))return r("The floor read-back reads a state this card does not know ("+a.slice(0,24)+"), so it is not used.");let o=a,i=e[n]?.attributes??{},s=Xr(i.floor_percent),l=Xr(i.effective_reserve_percent),c=Jr(i.reason,200),u;o==="MATCH"?u=(s!==null&&l!==null?"The inverter\'s floor registers read "+s+" %, the same as the reserve ECCO\'s plan uses ("+l+" %). ":"The inverter\'s floor registers read the same as the reserve ECCO\'s plan uses. ")+qr:o==="BELOW"?u=(s!==null&&l!==null?"The inverter\'s floor registers read "+s+" %, below the reserve ECCO\'s plan uses ("+l+" %). ":"The inverter\'s floor registers read below the reserve ECCO\'s plan uses. ")+"For now your reserve is a setting inside ECCO: it shapes ECCO\'s own plan and export starts, and the inverter has not been set to it.":o==="ABOVE"?u=(s!==null&&l!==null?"The inverter\'s floor registers read "+s+" %, above the reserve ECCO\'s plan uses ("+l+" %). ":"The inverter\'s floor registers read above the reserve ECCO\'s plan uses. ")+qr:o==="PENDING"?u="Waiting: the registers cannot be compared with the reserve right now (a lease, a restore, another write, an edit or a fresh configuration read is pending). Nothing is wrong.":u="The inverter\'s floor registers cannot be read, so nothing can be said about them.";let p=e[t]===void 0?null:I(e,t);if(p!=="on"&&p!=="off")return{available:!1,status:o,floorPct:s,planPct:l,headline:u,reason:c,flagState:"unavailable",flagText:"The warning sensor cannot be read.",problem:e[t]===void 0?"The floor read-back warning sensor was not found.":"The floor read-back warning sensor cannot be read."};let v=p,b=o==="BELOW"||o==="UNREADABLE",h=v==="on"?"Warning on: the registers read below the reserve, or cannot be read.":"Warning off. That is only what the registers say; it does not tell what the battery will do.";return v==="on"!==b?{available:!1,status:o,floorPct:s,planPct:l,headline:u,reason:c,flagState:v,flagText:h,problem:"The two floor read-back sensors disagree ("+o+", warning "+v+")."}:{available:!0,status:o,floorPct:s,planPct:l,headline:u,reason:c,flagState:v,flagText:h,problem:null}}var Ci={NOT_A_NUMBER:"Refused: the value was not one number. Nothing was written.",OUT_OF_RANGE:"Refused: the value is outside the allowed range. Nothing was written.",NOT_WHOLE:"Refused: the value must be a whole percent. Nothing was written.",HELPER_UNREADABLE:"Refused: your reserve (or its range) cannot be read, so a change cannot be judged. Nothing was written.",DEFAULTS_PENDING:"Refused: the first-run defaults are still pending, so a value written now would not last (the first-run seed would put its starting value over it at the next start). Nothing was written.",RESERVE_UNREADABLE:"Refused: the reserve ECCO\'s plan uses cannot be read, so a lowering cannot be judged. Nothing was written.",CONFIRM_NEEDED:"Not changed: Home Assistant asks you to confirm this change first. Nothing was written."},Di={WRITE_NOT_CONFIRMED:"Not confirmed: your reserve did not read back as requested after the write. Check it above. Nothing was retried."},Ni="Home Assistant reports the request went through.",Oi="Home Assistant reports that your reserve already was that value. Nothing was written.",Ii="Not finished: Home Assistant has not written its final answer. If this stays, the run did not finish and your reserve may or may not have changed.",$i="No answer yet.",qe="An answer this card does not know. It is shown as it is.";function Li(e){let n=on;if(e[n]===void 0)return{kind:"unavailable",code:null,text:null,lead:"The script\'s result text was not found, so its answers cannot be shown.",noChange:!1};let t=e[n]?.state;if(typeof t!="string"||t==="unavailable")return{kind:"unavailable",code:null,text:null,lead:"The script\'s result text cannot be read, so its answers cannot be shown.",noChange:!1};let r=Jr(t==="unknown"?"":t,255);if(r===null)return{kind:"none",code:null,text:null,lead:$i,noChange:!1};let a=me.result_prefixes,o=/^[A-Z]+/.exec(r)?.[0]??"";if(!a.includes(o))return{kind:"unknown",code:null,text:r,lead:qe,noChange:!1};if(o==="OK"){let l=/NO CHANGE/.test(r);return{kind:"ok",code:null,text:r,lead:l?Oi:Ni,noChange:l}}if(o==="WRITING")return{kind:"writing",code:null,text:r,lead:Ii,noChange:!1};let i=/^[A-Z]+ ([A-Z_]+)\\b/.exec(r)?.[1]??"";return o==="REFUSED"?me.refusal_codes.includes(i)?{kind:"refused",code:i,text:r,lead:Ci[i]??qe,noChange:!1}:{kind:"unknown",code:null,text:r,lead:qe,noChange:!1}:me.failure_codes.includes(i)?{kind:"failed",code:i,text:r,lead:Di[i]??qe,noChange:!1}:{kind:"unknown",code:null,text:r,lead:qe,noChange:!1}}var Wi=/^[+-]?\\d+(?:\\.\\d+)?$/;function Fi(e,n,t){let r=e.trim();if(r==="")return{ok:!1,code:"EMPTY",text:"Type a whole percent from "+n+" to "+t+"."};if(!Wi.test(r))return{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+n+" to "+t+"."};let a=Number(r);return Number.isFinite(a)?Number.isInteger(a)?a<n||a>t?{ok:!1,code:"OUT_OF_RANGE",text:"Your reserve must be from "+n+" to "+t+" percent."}:{ok:!0,value:a}:{ok:!1,code:"NOT_WHOLE",text:"Your reserve must be a whole percent."}:{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+n+" to "+t+"."}}function Qr(){return{draft:null,confirming:null,sent:null}}var Ui="Changing your reserve changes what ECCO\'s plan uses. It does not change the inverter.",Zr=Ui;function we(e){return e===null?"unknown":e+" %"}function Vi(e,n){let t=e[n]?.attributes??{},r=typeof t.min=="number"?t.min:null,a=typeof t.max=="number"?t.max:null;if(r===null||a===null||!Number.isFinite(r)||!Number.isFinite(a))return null;let o=Math.max(pt,Math.ceil(r)),i=Math.min(mt,Math.floor(a));return o<=i?{lo:o,hi:i}:null}function Gi(e,n,t){let r=n.known&&n.value!==null&&n.value>e?" A power-cut reserve is running, so the plan keeps using "+n.value+" % until it ends.":"";return t<e?"Lowering your reserve from "+e+" % to "+t+" % lets ECCO\'s own export starts, and what the TOU editor accepts, go down to "+t+" %. It does not change the inverter."+r:n.known&&n.value!==null&&t<n.value?"Your reserve "+e+" % to "+t+" % stays below the reserve ECCO\'s plan uses now ("+(n.value??"?")+" %), because a power-cut reserve is running. The plan keeps using "+(n.value??"?")+" % until it ends.":"Home Assistant asked for a confirmation before setting your reserve to "+t+" %. Nothing is written until you confirm. It does not change the inverter."}function Hi(e){return(e.status==="MATCH"||e.status==="BELOW"||e.status==="ABOVE")&&e.floorPct!==null?e.floorPct+" %":e.status==="PENDING"?"waiting":e.status==="UNREADABLE"?"cannot be read":"unknown"}function ea(e){let{states:n,ownerEntity:t,ui:r}=e,a=qt(n,t),o=rn(n),i=Pi(n),s=Li(n),l=n[on]===void 0?null:n[on]?.state??null,c=t===Ae.owner_reserve?Vi(n,Ae.owner_reserve):null,u=c?c.lo:pt,p=c?c.hi:mt,v="none",b=null,h=r.sent;if(h!==null&&(l===h.answerBefore?v=e.nowMs-h.atMs>Ti?"no_answer":"waiting":v="answered"),h!==null&&v==="answered"){let Y=a.known?a.value:null;s.kind==="ok"?b=Y===h.value?{outcome:"confirmed",text:"Confirmed: your reserve reads "+h.value+" %."}:{outcome:"not_confirmed",text:"NOT confirmed: Home Assistant reported OK, but your reserve reads "+we(Y)+" now, not "+h.value+" %."}:s.kind==="refused"?b={outcome:"refused",text:"Your reserve reads "+we(Y)+"."}:s.kind==="failed"?b={outcome:"not_confirmed",text:"Your reserve reads "+we(Y)+" now. Check it in Home Assistant\'s settings."}:s.kind==="writing"?b={outcome:"pending",text:"Your reserve reads "+we(Y)+" now; the request has not finished."}:b={outcome:"unknown",text:"Your reserve reads "+we(Y)+"."}}let y={phase:v,answerRaw:l,readback:b,sentText:h===null?null:"Sent: set your reserve to "+h.value+" %"+(h.confirm?" (confirmed).":".")},_=null;e.scriptPresent?t!==Ae.owner_reserve?_=t===void 0||t===""?"No reserve entity is configured (plan.reserve), so your reserve cannot be changed here.":"This card\'s reserve entity (plan.reserve) is not the helper the guarded reserve script writes, so your reserve cannot be changed here.":!a.known||a.value===null?_="Your reserve cannot be read ("+a.reason.replace(/\\.$/,"")+"), so it cannot be changed here.":c===null?_="The allowed range of your reserve cannot be read, so it cannot be changed here.":I(n,Ae.first_run_flag)!=="on"?_="The first-run defaults are still pending (the first-run flag does not read on), so a value written now would not last and the guarded reserve script would refuse it. Nothing is sent.":s.kind==="unavailable"?_="Your reserve cannot be changed here. "+s.lead:i.available?v==="waiting"&&(_="Waiting for Home Assistant to answer the last request."):_=(i.problem??"The floor read-back is not available.").replace(/\\.$/,"")+", so the control is off until it is.":_="The guarded reserve script was not found, so your reserve cannot be changed here.";let R=_===null,x=a.known&&a.value!==null?a.value:null,C=r.draft!==null?r.draft:x===null?"":String(x),k=Fi(C,u,p),D=null,f=null,w="none",P=null,O=null;if(!k.ok)D=r.draft===null?null:k.text;else if(x!==null){f=k.value;let Y=h!==null&&v==="answered"&&!h.confirm&&h.value===f&&s.kind==="refused"&&s.code==="CONFIRM_NEEDED";f===x?(w="no_change",D=r.draft===null?null:"This is already your reserve."):!o.known&&f<x?(w="blocked",D="The reserve ECCO\'s plan uses cannot be read ("+o.reason+"), so a lowering cannot be judged and is not offered."):Y||o.known&&o.value!==null&&(f<x||f<o.value)?(w="lower_confirm",P="Lower to "+f+" %",r.confirming!==null&&r.confirming.value===f&&(O={value:f,text:Gi(x,o,f),confirmText:"Confirm: set "+f+" %",keepText:"Keep "+x+" %"})):(w="set",P="Set to "+f+" %")}let A={enabled:R,disabledWhy:_,lo:u,hi:p,fieldText:C,value:f,problem:D,action:w,setText:P,confirm:O};return{standing:"Your reserve is a setting inside ECCO\'s plan. Ordinary use of the house can still take the battery below it, and it does nothing if Home Assistant is down. An independent reserve is planned for a later version.",ownerText:we(x),ownerKnown:x!==null,planText:we(o.known?o.value:null),planKnown:o.known,floorText:Hi(i),readback:i,result:s,request:y,edit:A}}function ta(e,n){return{draft:n,confirming:null,sent:e.sent}}function na(e,n,t){let r=n.edit;if(!r.enabled||r.value===null||n.request.phase==="waiting")return{ui:e,call:null};if(r.action==="lower_confirm")return{ui:{draft:e.draft,confirming:{value:r.value},sent:e.sent},call:null};if(r.action!=="set")return{ui:e,call:null};let a=an(r.value,!1);return a===null?{ui:e,call:null}:{ui:{draft:e.draft,confirming:null,sent:{value:r.value,confirm:!1,answerBefore:n.request.answerRaw,atMs:t}},call:a}}function ra(e,n,t){let r=n.edit;if(!r.enabled||r.value===null||r.action!=="lower_confirm"||n.request.phase==="waiting")return{ui:e,call:null};let a=e.confirming!==null&&e.confirming.value===r.value;if(!a)return{ui:e,call:null};let o=an(r.value,a);return o===null?{ui:e,call:null}:{ui:{draft:e.draft,confirming:null,sent:{value:r.value,confirm:a,answerBefore:n.request.answerRaw,atMs:t}},call:o}}function aa(e){return{draft:null,confirming:null,sent:e.sent}}var oa={MATCH:{label:"Registers match",icon:"mdi:equal"},BELOW:{label:"Registers below",icon:"mdi:arrow-down-bold-outline"},ABOVE:{label:"Registers above",icon:"mdi:arrow-up-bold-outline"},PENDING:{label:"Waiting",icon:"mdi:progress-clock"},UNREADABLE:{label:"Cannot be read",icon:"mdi:help-circle-outline"},UNAVAILABLE:{label:"Not available",icon:"mdi:help-circle-outline"}},hc=Object.values(oa).map(e=>e.label);function Bi(e,n){let t=e.edit,r=e.readback,a=e.request,o=e.result,i=oa[r.status]??{label:"Not available",icon:"mdi:help-circle-outline"};return d`\n      <div class="plan-block reserve-panel" data-block="reserve">\n        <h3 class="plan-heading">Your reserve</h3>\n        <p class="plan-reason reserve-effect" data-reserve-effect>${Zr}</p>\n        <p class="plan-reason reserve-standing" data-reserve-standing role="note">${e.standing}</p>\n        <dl class="plan-figures reserve-figures">\n          <div class="plan-figure ${e.ownerKnown?"":"is-unknown"}" data-figure="reserve-own">\n            <dt>Your reserve</dt>\n            <dd><span class="plan-figure-value">${e.ownerText}</span></dd>\n          </div>\n          <div class="plan-figure ${e.planKnown?"":"is-unknown"}" data-figure="reserve-plan">\n            <dt>Plan reserve now</dt>\n            <dd><span class="plan-figure-value">${e.planText}</span></dd>\n          </div>\n          <div class="plan-figure" data-figure="reserve-floor">\n            <dt>Inverter floor registers</dt>\n            <dd>\n              <span class="plan-figure-value">${e.floorText}</span>\n              <span class="plan-chip reserve-chip" data-chip=${r.status} title="What the registers read, compared with the reserve. A register is not behaviour."><ha-icon icon=${i.icon} aria-hidden="true"></ha-icon><span class="plan-chip-text">${i.label}</span></span>\n            </dd>\n          </div>\n        </dl>\n        <p class="plan-reason reserve-readback" data-readback=${r.status} role="status">${r.headline}</p>\n        <p class="plan-reason reserve-flag" data-readback-flag=${r.flagState}>${r.flagText}</p>\n        ${r.reason?d`<details class="plan-why"><summary>Why?</summary><p class="plan-reason" data-readback-reason>${r.reason}</p></details>`:m}\n        <div class="reserve-edit" data-reserve-edit=${t.enabled?"on":"off"}>\n          <div class="reserve-field">\n            <span class="plan-note">Set your reserve (whole percent, ${t.lo} to ${t.hi})</span>\n            <span class="reserve-row">\n              <input class="reserve-input" type="number" inputmode="numeric" min=${t.lo} max=${t.hi} step="1" .value=${t.fieldText} ?disabled=${!t.enabled}\n                aria-label=${"Your reserve in percent, "+t.lo+" to "+t.hi} data-reserve-input @input=${s=>n.type(s.target.value)} />\n              <button type="button" class="plan-control-btn reserve-btn" data-reserve-set ?disabled=${!t.enabled||t.setText===null} @click=${()=>n.set()}>${t.setText??"Set"}</button>\n            </span>\n          </div>\n          ${t.disabledWhy?d`<p class="plan-reason" data-reserve-disabled role="note">${t.disabledWhy}</p>`:m}\n          ${t.enabled&&t.problem?d`<p class="plan-reason" data-reserve-problem role="note">${t.problem}</p>`:m}\n          ${t.enabled&&t.confirm?d`<div class="reserve-confirm" data-reserve-confirm role="alert">\n                <p class="plan-reason reserve-confirm-text" data-reserve-confirm-text>${t.confirm.text}</p>\n                <div class="plan-control-buttons">\n                  <button type="button" class="plan-control-btn is-default reserve-btn" data-reserve-confirm-yes @click=${()=>n.confirm()}>${t.confirm.confirmText}</button>\n                  <button type="button" class="plan-control-btn reserve-btn" data-reserve-confirm-keep @click=${()=>n.keep()}>${t.confirm.keepText}</button>\n                </div>\n              </div>`:m}\n        </div>\n        ${a.sentText&&a.phase==="waiting"?d`<p class="plan-reason" data-reserve-request="waiting" role="status">${a.sentText} Waiting for Home Assistant\'s answer.</p>`:m}\n        ${a.sentText&&a.phase==="no_answer"?d`<p class="plan-reason reserve-warn" data-reserve-request="no_answer" role="status">${a.sentText} No answer after 30 seconds. Your reserve may or may not have changed: check the value above.</p>`:m}\n        ${a.sentText&&a.phase==="answered"&&a.readback?d`<p class="plan-reason reserve-answer" data-reserve-request="answered" data-readback-outcome=${a.readback.outcome} role="status">${a.sentText} ${o.lead} ${a.readback.text}</p>`:m}\n        ${o.text?d`<p class="plan-reason plan-result" data-reserve-result role="status">Last answer: ${o.text}</p>`:o.kind==="unavailable"?m:d`<p class="plan-reason" data-reserve-result-none>${o.lead}</p>`}\n      </div>\n    `}function ia(){return{ui:Qr()}}function sa(e,n,t){return({config:r,states:a,nowMs:o})=>{if(r?.plan?.reserve_panel!==!0)return m;let i=t.ui,s=ea({states:a,ownerEntity:r.plan.reserve,scriptPresent:a[ut]!==void 0,ui:i,nowMs:o}),l=c=>{t.ui=c.ui,c.call&&e(c.call),n()};return Bi(s,{type:c=>{t.ui===i&&(t.ui=ta(t.ui,c),n())},set:()=>{t.ui===i&&l(na(i,s,o))},confirm:()=>{t.ui===i&&l(ra(i,s,o))},keep:()=>{t.ui===i&&(t.ui=aa(t.ui),n())}})}}var la=J`\n  .reserve-panel {\n    margin-top: 12px;\n    min-width: 0;\n  }\n  .reserve-figures {\n    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));\n  }\n  .reserve-edit {\n    margin-top: 8px;\n    min-width: 0;\n  }\n  .reserve-field {\n    display: block;\n    min-width: 0;\n  }\n  .reserve-row {\n    display: flex;\n    flex-wrap: wrap;\n    align-items: center;\n    gap: 6px 8px;\n    margin-top: 4px;\n  }\n  .reserve-input {\n    box-sizing: border-box;\n    width: 96px;\n    min-height: 44px;\n    padding: 6px 10px;\n    border-radius: 12px;\n    border: 1px solid var(--eaa-border);\n    background: transparent;\n    color: inherit;\n    font: inherit;\n    font-weight: 600;\n  }\n  .reserve-input:focus-visible {\n    outline: 2px solid var(--eaa-accent);\n    outline-offset: 2px;\n  }\n  .reserve-input:disabled,\n  .reserve-btn:disabled {\n    opacity: 0.55;\n    cursor: not-allowed;\n  }\n  .reserve-btn {\n    min-height: 44px;\n  }\n  .reserve-confirm {\n    margin-top: 6px;\n    padding: 8px 10px;\n    border-radius: 12px;\n    border: 1px solid var(--eaa-warning);\n  }\n  .reserve-confirm-text,\n  .reserve-warn,\n  .reserve-flag[data-readback-flag="on"] {\n    color: var(--eaa-warning);\n  }\n  .reserve-answer[data-readback-outcome="confirmed"] {\n    color: var(--eaa-ok);\n  }\n  .reserve-answer[data-readback-outcome="not_confirmed"] {\n    color: var(--eaa-fault);\n  }\n  .reserve-chip[data-chip="MATCH"] {\n    color: var(--eaa-ok);\n  }\n  .reserve-chip[data-chip="BELOW"],\n  .reserve-chip[data-chip="ABOVE"],\n  .reserve-chip[data-chip="PENDING"] {\n    color: var(--eaa-warning);\n  }\n  .reserve-chip[data-chip="UNREADABLE"],\n  .reserve-chip[data-chip="UNAVAILABLE"] {\n    color: var(--eaa-text-muted);\n    border-style: dashed;\n  }\n`;function sn(e){return d`<span c'),
    # 917
    ('unction wr(e){return c`\n    <d',
     'unction da(e){return d`\n    <d'),
    # 918
    ('       ${e.note?c`<span class="pl',
     '       ${e.note?d`<span class="pl'),
    # 919
    ('}\n        ${jt(e.chip)}\n  ',
     '}\n        ${sn(e.chip)}\n  '),
    # 920
    ('known?m:c`<span c',
     'known?m:d`<span c'),
    # 921
    ('unction xr(e){return c`\n    <l',
     'unction ua(e){return d`\n    <l'),
    # 922
    ('an>\n      ${jt(e.chip)}\n  ',
     'an>\n      ${sn(e.chip)}\n  '),
    # 923
    ('.map(n=>c`<span c',
     '.map(n=>d`<span c'),
    # 924
    ('span>`):c`<span c',
     'span>`):d`<span c'),
    # 925
    ('unction Hi(e){return c`\n    <l',
     'unction Ki(e){return d`\n    <l'),
    # 926
    ('\n      ${e.note?c`<span class="pl',
     '\n      ${e.note?d`<span class="pl'),
    # 927
    ('Reserve?c`<span c',
     'Reserve?d`<span c'),
    # 928
    ('unction Bi(e){return c`\n    <l',
     'unction ji(e){return d`\n    <l'),
    # 929
    ('unction yr(e,n=!1){return c`\n    <d',
     'unction pa(e,n=!1){return d`\n    <d'),
    # 930
    ('rows.length?c`<ul class="',
     'rows.length?d`<ul class="'),
    # 931
    ('ows.map(Hi)}</ul>`',
     'ows.map(Ki)}</ul>`'),
    # 932
    ('held.length?c`<ul class="',
     'held.length?d`<ul class="'),
    # 933
    ('eld.map(Bi)}</ul>`',
     'eld.map(ji)}</ul>`'),
    # 934
    ('length)?c`<p clas',
     'length)?d`<p clas'),
    # 935
    (' ${e.reasons.length?c`<ul class="plan-rea',
     ' ${e.reasons.length?d`<ul class="plan-rea'),
    # 936
    ('sons.map(t=>c`<li>${t}</l',
     'sons.map(t=>d`<li>${t}</l'),
    # 937
    ('ings.length?c`<ul class="',
     'ings.length?d`<ul class="'),
    # 938
    ('ings.map(t=>c`<li>${t}</l',
     'ings.map(t=>d`<li>${t}</l'),
    # 939
    ('lems.length?c`<ul class="',
     'lems.length?d`<ul class="'),
    # 940
    ('lems.map(t=>c`<li>${t}</l',
     'lems.map(t=>d`<li>${t}</l'),
    # 941
    ('sing.length?c`<p class="p',
     'sing.length?d`<p class="p'),
    # 942
    ('osed.length?c`\n          ',
     'osed.length?d`\n          '),
    # 943
    ('osed.map(t=>c`<li>${t}</l',
     'osed.map(t=>d`<li>${t}</l'),
    # 944
    ('p>${n?m:c`\n      ',
     'p>${n?m:d`\n      '),
    # 945
    ('unction Sr(e){return c`\n    <l',
     'unction ma(e){return d`\n    <l'),
    # 946
    ('>\n        ${jt(e.chip)}\n  ',
     '>\n        ${sn(e.chip)}\n  '),
    # 947
    ('ismatch?c`<p clas',
     'ismatch?d`<p clas'),
    # 948
    ('unction Ki(e,n,t){',
     'unction zi(e,n,t){'),
    # 949
    ('.tou;return c`\n      <h2 ',
     '.tou;return d`\n      <h2 '),
    # 950
    ('         ${e.adviceNote?c`<p class="plan-reason p',
     '         ${e.adviceNote?d`<p class="plan-reason p'),
    # 951
    ('.map(a=>wr(a.key==',
     '.map(a=>da(a.key=='),
    # 952
    ('.map(a=>c`<li dat',
     '.map(a=>d`<li dat'),
    # 953
    ('s">${e.settings.map(xr)}</ul>\n          </',
     's">${e.settings.map(ua)}</ul>\n          </'),
    # 954
    ('deBlock?c`<detail',
     'deBlock?d`<detail'),
    # 955
    ('      ${yr(e.overr',
     '      ${pa(e.overr'),
    # 956
    ('h3 class="plan-heading">Six-slot TOU timeline${r.statusText?c` <span class="plan-note">${r.statusText}</span>`:m}</h3><sp',
     'h3 class="plan-heading">Six-slot TOU timeline${r.statusText?d` <span class="plan-note">${r.statusText}</span>`:m}</h3><sp'),
    # 957
    ('         ${r.reasons.length?c`<ul class="plan-reasons">${',
     '         ${r.reasons.length?d`<ul class="plan-reasons">${'),
    # 958
    ('.map(a=>c`<li>${a',
     '.map(a=>d`<li>${a'),
    # 959
    ('   ${r.slots.length?c`\n                <d',
     '   ${r.slots.length?d`\n                <d'),
    # 960
    ('.map(a=>c`<span c',
     '.map(a=>d`<span c'),
    # 961
    ('an-slots">${r.slots.map(Sr)}</ol>\n              `:',
     'an-slots">${r.slots.map(ma)}</ol>\n              `:'),
    # 962
    ('unction ji(e,n,t){',
     'unction ca(e,n,t){'),
    # 963
    ('tou,a=t?c`<span c',
     'tou,a=t?d`<span c'),
    # 964
    ('ols</span>`:c`<span class',
     'ols</span>`:d`<span class'),
    # 965
    ('an>`;return c`\n      <h2 ',
     'an>`;return d`\n      <h2 '),
    # 966
    ('\n        ${e.adviceNote?c`<p class="plan-reason p',
     '\n        ${e.adviceNote?d`<p class="plan-reason p'),
    # 967
    ('res.map(wr)}</dl>\n',
     'res.map(da)}</dl>\n'),
    # 968
    ('why.map(i=>c`<li dat',
     'why.map(o=>d`<li dat'),
    # 969
    ('rigin=${i.origin}>${i.text}</',
     'rigin=${o.origin}>${o.text}</'),
    # 970
    ('s">${e.settings.map(xr)}</ul>\n        </de',
     's">${e.settings.map(ua)}</ul>\n        </de'),
    # 971
    ('deBlock?yr(e.overr',
     'deBlock?pa(e.overr'),
    # 972
    ('h3 class="plan-heading">Six-slot TOU timeline${r.statusText?c` <span class="plan-note">${r.statusText}</span>`:m}</h3>\n  ',
     'h3 class="plan-heading">Six-slot TOU timeline${r.statusText?d` <span class="plan-note">${r.statusText}</span>`:m}</h3>\n  '),
    # 973
    ('\n        ${r.reasons.length?c`<ul class="plan-reasons">${',
     '\n        ${r.reasons.length?d`<ul class="plan-reasons">${'),
    # 974
    ('ons.map(i=>c`<li>${i}</li>`)',
     'ons.map(o=>d`<li>${o}</li>`)'),
    # 975
    ('   ${r.slots.length?c`\n              <div',
     '   ${r.slots.length?d`\n              <div'),
    # 976
    ('ots.map(i=>c`<span c',
     'ots.map(o=>d`<span c'),
    # 977
    ('n-seg ${i.mismatc',
     'n-seg ${o.mismatc'),
    # 978
    ('-grow:"+i.spanMin}>${i.index}<',
     '-grow:"+o.spanMin}>${o.index}<'),
    # 979
    ('an-slots">${r.slots.map(Sr)}</ol>\n            `:m}',
     'an-slots">${r.slots.map(ma)}</ol>\n            `:m}'),
    # 980
    ('unction zi(e,n=m){retu',
     'unction Yi(e,n=m,t=m){retu'),
    # 981
    ('n n!==m?c`\n    <s',
     'n n!==m?d`\n    <s'),
    # 982
    ('rols">${Ki(e,n,_r(e))}</section>\n  `:c`\n    <s',
     'rols">${zi(e,n,Pr(e))}${t}</section>\n  `:t!==m?d`\n    <section class="plan-section" aria-label="Plan, with guarded controls">${ca(e,m,!0)}${t}</section>\n  `:d`\n    <s'),
    # 983
    ('only">${ji(e,m,!1)',
     'only">${ca(e,m,!1)'),
    # 984
    ('unction Er(e,n,t,r){if(!e|',
     'unction ha(e,n,t,r,a){if(!e|'),
    # 985
    ('n m;let a=typeof ',
     'n m;let o=typeof '),
    # 986
    ('now(),i=mr(e,n??{}',
     'now(),i=Er(e,n??{}'),
    # 987
    ('h.floor(a/6e4)),o=vr(i),s=e.dump_',
     'h.floor(o/6e4)),s=Ar(i),l=e.dump_'),
    # 988
    (';return zi(o,r?r({sn',
     ';return Yi(s,r?r({sn'),
    # 989
    ('},nowMs:a,guarded',
     '},nowMs:o,guarded'),
    # 990
    (':typeof s=="string"?s:null}):m)}var kr=ne`\n  .pla',
     ':typeof l=="string"?l:null}):m,a?a({config:e,states:n??{},nowMs:o}):m)}var fa=J`\n  .pla'),
    # 991
    ('re;\n  }\n`;var G={mode:"input_select.ecco_gentle_mode",manual_current:"input_number.ecco_gentle_request_manual",target_soc:"input_number.ecco_gentle_manual_target_soc",finish_time:"input_datetime.ecco_gentle_manual_window_end",auto_request:"sensor.ecco_gentle_auto_request",status:"sensor.ecco_gentle_auto_status"},Mr=5,Rr=185,Pr=5,Tr=["Manual","Auto"],ot=e=>typeof e=="number"&&Number.isInteger(e)&&e>=Mr&&e<=Rr&&e%Pr===0,Yt=e=>typeof e=="number"&&Number.isInteger(e)&&e>=0&&e<=100,Yi=/^([01][0-9]|2[0-3]):[0-5][0-9](?::00)?$/;function Ar(e){return e==="Manual"||e==="Auto"?{domain:"input_select",service:"select_option",data:{entity_id:G.mode,option:e}}:null}function Cr(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return ot(n)?{domain:"input_number",service:"set_value",data:{entity_id:G.manual_current,value:n}}:null}function Dr(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return Yt(n)?{domain:"input_number",service:"set_value",data:{entity_id:G.target_soc,value:n}}:null}function Nr(e){let n=e.trim();return Yi.test(n)?{domain:"input_datetime",service:"set_datetime",data:{entity_id:G.finish_time,time:n.slice(0,5)+":00"}}:null}function Or(e){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let n=e;if(Object.keys(e).sort().join(",")!=="data,domain,service"||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let t=n.data,r=Object.keys(n.data).sort().join(",");return n.domain==="input_select"&&n.service==="select_option"?r==="entity_id,option"&&t.entity_id===G.mode&&(t.option==="Manual"||t.option==="Auto"):n.domain==="input_number"&&n.service==="set_value"?r!=="entity_id,value"?!1:t.entity_id===G.manual_current&&ot(t.value)||t.entity_id===G.target_soc&&Yt(t.value):n.domain==="input_datetime"&&n.service==="set_datetime"?r==="entity_id,time"&&t.entity_id===G.finish_time&&typeof t.time=="string"&&/^([01][0-9]|2[0-3]):[0-5][0-9]:00$/.test(t.time):!1}var qi="The Gentle charge status is not available.",it=(e,n)=>{let t=e[n]?.state;return typeof t=="string"&&t!=="unknown"&&t!=="unavailable"&&t!==""?t:null};function zt(e,n){let t=it(e,n);if(t===null||!/^-?[0-9]+(?:\\.[0-9]+)?$/.test(t.trim()))return null;let r=Number(t);return Number.isFinite(r)?r:null}function Ir(e){for(let l of[G.mode,G.manual_current,G.target_soc,G.finish_time])if(e[l]===void 0)return null;let n=it(e,G.mode),t=n==="Auto"?"Auto":"Manual",r=zt(e,G.manual_current),a=zt(e,G.auto_request),i=zt(e,G.target_soc),o=it(e,G.finish_time),s=it(e,G.status);return{mode:t,modeReadable:n==="Auto"||n==="Manual",manualCurrent:r!==null&&ot(r)?r:null,autoCurrent:t==="Auto"&&a!==null&&ot(a)?a:null,targetSoc:i!==null&&Yt(i)?i:null,finishTime:o!==null&&/^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(o)?o.slice(0,5):null,status:s!==null?s:qi}}function $r(){let e=[];for(let n=Mr;n<=Rr;n+=Pr)e.push(n);return e}var H={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function qt(e,n,t){let r={kind:e};return n.untilLocal===!0?r.until_local=!0:typeof n.expiryMin=="number"&&(r.expiry_min=n.expiryMin),typeof t=="number"&&(r.expected_revision=t),{domain:"script",service:"turn_on",data:{entity_id:H.start_script,variables:r}}}function Lr(e,n){let t={kind:e};return typeof n=="number"&&(t.expected_revision=n),{domain:"script",service:"turn_on",data:{entity_id:H.cancel_script,variables:t}}}function Wr(e){return/^script\\.[a-z0-9_]+$/.test(e)?{domain:"script",service:"turn_on",data:{entity_id:e}}:null}function Fr(e,n){if(typeof e!="object"||e===null)return!1;if(Or(e))return!0;let t=e;if(t.domain!=="script"||t.service!=="turn_on"||typeof t.data!="object"||t.data===null)return!1;let r=t.data;if(Object.keys(t.data).some(o=>o!=="entity_id"&&o!=="variables"))return!1;let a=r.entity_id,i=typeof n=="string"&&n!==""&&a===n;return a!==H.start_script&&a!==H.cancel_script&&!i?!1:r.variables===void 0?!0:typeof r.variables!="object"||r.variables===null||i?!1:Object.keys(r.variables).every(o=>o==="kind"||o==="expiry_min"||o==="until_local"||o==="expected_revision")}var Xi=["NOT_ACTIVE","REVISION_CONFLICT","REVISION_UNREADABLE","UNKNOWN_KIND"],Ji=" Home Assistant keeps the hold, and any raised reserve, until a cancel is confirmed.";function Ur(e,n,t){let r=n.data.variables??{},a=de.find(i=>i===r.kind);a!==void 0&&(n.data.entity_id===H.cancel_script?e[a]={revision:typeof r.expected_revision=="number"?r.expected_revision:null,answer:t}:n.data.entity_id===H.start_script&&delete e[a])}function Qi(e,n,t,r,a,i){if(!t)return null;let o=t.revision;if(o!==null&&r!==null&&r>o+1)return null;let s=o!==null&&r!==null&&r>o,l=a!==t.answer,d=a==="CANCELLED "+e+".",u=a!==null&&Xi.some(E=>a.startsWith("REFUSED "+E+" "));if(l&&!d&&!u)return null;if(!s&&!l)return{outcome:"pending",text:"Cancel sent for "+n+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(i===void 0)return{outcome:"pending",text:"Cancel sent for "+n+". The records cannot be read back because the current time is not known."};let p=i.read==="cleared",v=i.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+n+": "+v+(r!==null?" (plan revision "+r+")":"")+"."};if(p&&u)return{outcome:"confirmed",text:"Nothing to cancel for "+n+": "+(i.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+v+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let b=i.read==="active"?"a record still holds it until "+(i.endText??"an unknown time"):"a record cannot be read here",g=u&&!s?"Home Assistant did not carry it out. Its answer was: "+a+" "+b.charAt(0).toUpperCase()+b.slice(1):b;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+g+"."+Ji}}var Ke={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function Zi(e,n){let t=p=>e[p]!==void 0,r=t(H.start_script),a=t(H.cancel_script),i=t(V.confirmed),o=t(Ke.effective_reserve),s=t(Ke.export_hold),l=typeof n=="string"&&n!==""?n:null,d=l===null?"not_configured":t(l)?"installed":"missing",u=[];return r||u.push(H.start_script),a||u.push(H.cancel_script),i||u.push(V.confirmed),o||u.push(Ke.effective_reserve),s||u.push(Ke.export_hold),d==="missing"&&l!==null&&u.push(l),{startScript:r,cancelScript:a,confirmationSwitch:i,effectiveReserve:o,exportHold:s,guardedDump:d,missing:u}}var eo="Overrides ready.",to="Overrides only partly ready.",no="Turn on the confirmation switch: override limits reviewed and confirmed.";function ro(e,n,t,r){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+H.start_script+", "+H.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?H.cancel_script:H.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(n===!1)return{kind:"needs_confirmation",text:no};if(n===null)return{kind:"confirmation_unreadable",text:"The confirmation switch (override limits reviewed and confirmed) cannot be read, so no override can be started."};if(!t.ok)return{kind:"limits_unusable",text:"The override limits are not usable: "+(t.reasons&&t.reasons[0]||"see the limits below.")};if(r!==null)return{kind:"revision_unreadable",text:r.replace(/\\.$/,"")+", so no override can be started."};let a=[];return e.effectiveReserve||a.push("the effective-reserve sensor"),e.exportHold||a.push("the export-hold sensor"),e.guardedDump==="missing"&&a.push("the guarded Dump to Grid start script"),a.length?{kind:"ready_with_gaps",text:to+" Not found: "+a.join(", ")+"."}:{kind:"ready",text:eo}}function ao(e){let n=Ke.effective_reserve;if(e[n]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(B(e,n)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let t=M(e,n);return t===null||t<Ee||t>ke?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+Ee+" to "+ke}:{known:!0,value:t,reason:""}}function io(e,n,t,r,a=null){let i=e!==null&&t!==null?t>Math.ceil(e):null,o=a!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:n,targetPct:t,targetReason:r,planPct:a!==null&&a.known?a.value:null,planReason:a!==null&&!a.known?a.reason:"",nowText:e!==null?o+" "+e+" %":o+" unknown ("+n+")",targetText:t!==null?"Power cut target "+t+" %":"Power cut target unknown ("+r+")",planText:a===null?null:a.known?"Plan reserve now "+a.value+" %":"Plan reserve now unknown ("+a.reason+")",canRaise:i}}function Vr(e){let n=e.snap.helpers;if(!n)return null;let t=Math.floor(e.nowMs/6e4),r=n.revision.known?n.revision.value:null,a=[H.start_script,H.cancel_script].filter(_=>e.states[_]===void 0),i=e.snap.fields.find(_=>_.path==="reserve.backupPct"),o=i&&i.known?i.value:null,s=n.startPolicy.ok?n.startPolicy.config:null,l=Zi(e.states,e.guardedStart),d=ro(l,n.confirmed,n.startPolicy.ok?{ok:!0}:{ok:!1,reasons:n.startPolicy.reasons},n.revision.known?null:n.revision.reason),u=e.snap.currentReserve,p=ao(e.states),v=n.active.length>0||n.held.length>0||p.known&&(o===null||p.value!==o),b=io(o,u?u.reason:"The backup reserve cannot be read.",s?s.cutReservePct:null,"the override limits are not usable",v?p:null),g=B(e.states,H.last_result);return{kinds:de.map(_=>{let R=n.active.find(w=>w.override.kind===_)??null,x=[],D=null;if(!s)D=n.startPolicy.ok?null:n.startPolicy.reasons[0]??"The override limits are not usable.";else{let w=rr(_,s,e.clock),A=w.length?w[0]:null,$=ar(_,t,A?A.expiryMin:null,n.startPolicy,{clock:e.clock,currentReservePct:o});if(!$.ok&&($.code==="RESERVE_UNKNOWN"||$.code==="RESERVE_BELOW_CURRENT"))D=$.error;else if(_==="prepare_power_cut"&&b.canRaise===!1){let T=b.nowPct,Me=Math.ceil(T);D="The power cut target ("+b.targetPct+" %) is not above the reserve now ("+T+" %"+(Me===T?"":", which the plan uses as "+Me+" %")+"), so it cannot raise the reserve."}else w.length===0?D="No length fits the owner\'s limits.":x=w.map(T=>({id:T.id,label:T.label,isDefault:T.isDefault,call:T.untilMin!==null?qt(_,{untilLocal:!0},r):qt(_,{expiryMin:T.expiryMin},r)}))}let P=n.held.find(w=>w.kind===_)??null,W=R||null,f=_==="prepare_power_cut"&&W&&typeof W.override.reservePct=="number"&&n.socPct!==null&&n.socPct<W.override.reservePct?Bt(n.socPct,W.override.reservePct):null;return{kind:_,label:J[_],active:R!==null,activeText:R?"Active until "+R.expiresText+" (ends in "+ee(R.remainingMin)+")":P?Kt(P,t):null,held:P!==null,note:(R?R.note:P?P.note:"")||null,readback:Qi(_,J[_],e.cancels?.[_],r,g,n.records.find(w=>w.kind===_)),choices:x,blockedReason:D,cancel:R||P?Lr(_,r):null,belowReserve:f,reserve:_==="prepare_power_cut"?b:null}}),install:l,readiness:d,lastResult:g,missingScripts:a}}function oo(e,n){if',
     're;\n  }\n  ${la}\n`;function qi(e,n){if'),
    # 992
    (';let r=(d=>((Math.floor(d/6e4)-n(d))%1440+',
     ';let r=(c=>((Math.floor(c/6e4)-n(c))%1440+'),
    # 993
    (',a=n(e),i=a-n(e+8',
     ',a=n(e),o=a-n(e+8'),
    # 994
    ('4e5);if(i===0)ret',
     '4e5);if(o===0)ret'),
    # 995
    (':0}};if(i!==60&&i!==-60)r',
     ':0}};if(o!==60&&o!==-60)r'),
    # 996
    ('ull;let o=e,s=e+8',
     'ull;let i=e,s=e+8'),
    # 997
    (';for(;s-o>6e4;){let d=Math.floor((o+s)/2);n(d)===a?o=d:s=d}let l=(',
     ';for(;s-i>6e4;){let c=Math.floor((i+s)/2);n(c)===a?i=c:s=c}let l=('),
    # 998
    ('eltaMin:i}}}function Gr(e){return oo(e,n=>ne',
     'eltaMin:o}}}function ga(e){return qi(e,n=>ne'),
    # 999
    ('())}var Xt=e=>{let',
     '())}var ln=e=>{let'),
    # 1000
    ('unction Hr(e,n){le',
     'unction ba(e,n){le'),
    # 1001
    (';return c`\n    <d',
     ';return d`\n    <d'),
    # 1002
    ('      ${Tr.map(r=>c`<button',
     '      ${Or.map(r=>d`<button'),
    # 1003
    ('>{let a=Ar(r);a&&n',
     '>{let a=Ir(r);a&&n'),
    # 1004
    ('dable?m:c`<p clas',
     'dable?m:d`<p clas'),
    # 1005
    ('    ${t?c`<div cl',
     '    ${t?d`<div cl'),
    # 1006
    ('</div>`:c`<label ',
     '</div>`:d`<label '),
    # 1007
    ('>{let a=Cr(Xt(r));a&&',
     '>{let a=$r(ln(r));a&&'),
    # 1008
    ('===null?c`<option',
     '===null?d`<option'),
    # 1009
    ('      ${$r().map(r=>c`<option',
     '      ${Vr().map(r=>d`<option'),
    # 1010
    ('>{let a=Dr(Xt(r));a&&',
     '>{let a=Lr(ln(r));a&&'),
    # 1011
    ('>{let a=Nr(Xt(r));a&&',
     '>{let a=Wr(ln(r));a&&'),
    # 1012
    ('  `}var Br=ne`\n  .pla',
     '  `}var va=J`\n  .pla'),
    # 1013
    ('}\n`;var so={hold_b',
     '}\n`;var Xi={hold_b'),
    # 1014
    ('tery."},lo={hold_b',
     'tery."},Ji={hold_b'),
    # 1015
    ('rges."},co="Partia',
     'rges."},Qi="Partia'),
    # 1016
    ('unction uo(e,n){return c`\n    <d',
     'unction Zi(e,n){return d`\n    <d'),
    # 1017
    ('?e.held?c`<span c',
     '?e.held?d`<span c'),
    # 1018
    ('xt}</span>`:c`<span class',
     'xt}</span>`:d`<span class'),
    # 1019
    ('ffect>${lo[e.kind]',
     'ffect>${Ji[e.kind]'),
    # 1020
    ('reserve?c`<p clas',
     'reserve?d`<p clas'),
    # 1021
    ('!==null?c` &middo',
     '!==null?d` &middo'),
    # 1022
    ('{e.note?c`<p clas',
     '{e.note?d`<p clas'),
    # 1023
    ('Reserve?c`<p clas',
     'Reserve?d`<p clas'),
    # 1024
    ('dReason?c`<p clas',
     'dReason?d`<p clas'),
    # 1025
    ('.length?c`<span c',
     '.length?d`<span c'),
    # 1026
    ('.map(t=>c`<button',
     '.map(t=>d`<button'),
    # 1027
    ('.cancel?c`<button',
     '.cancel?d`<button'),
    # 1028
    ('ason">${so[e.kind]',
     'ason">${Xi[e.kind]'),
    # 1029
    ('{e.readback?c`<p class="p',
     '{e.readback?d`<p class="p'),
    # 1030
    ('unction po(e,n){return c`\n    <d',
     'unction es(e,n){return d`\n    <d'),
    # 1031
    ('artial"?c`<span c',
     'artial"?d`<span c'),
    # 1032
    ('note">${co}</p>\n  ',
     'note">${Qi}</p>\n  '),
    # 1033
    ('ipts.length?c`<p class="p',
     'ipts.length?d`<p class="p'),
    # 1034
    ('.map(t=>uo(t,n))}\n',
     '.map(t=>Zi(t,n))}\n'),
    # 1035
    ('tResult?c`<p clas',
     'tResult?d`<p clas'),
    # 1036
    ('  `}var Kr={};function jr(e){retu',
     '  `}var _a={};function wa(e){retu'),
    # 1037
    (')=>{let i=Vr({snap:n',
     ')=>{let o=jr({snap:n'),
    # 1038
    ('r,clock:Gr(r),cancels:Kr,guarded',
     'r,clock:ga(r),cancels:_a,guarded'),
    # 1039
    ('a});if(!i)return m;let o=po(i,l=>{Ur(Kr,l,i.lastRes',
     'a});if(!o)return m;let i=es(o,l=>{Kr(_a,l,o.lastRes'),
    # 1040
    ('(l)}),s=Ir(t);return s?c`${o}${Hr(s,e)}`:o}}var zr=ne`\n  ${Br}\n  .pla',
     '(l)}),s=Ur(t);return s?d`${i}${ba(s,e)}`:i}}var xa=J`\n  ${va}\n  .pla'),
    # 1041
    ('}\n`;var st=4e3,mo=1e3,C=class extends ce{constru',
     '}\n`;var ht=4e3,ts=1e3,N=class extends de{constru'),
    # 1042
    ('ack=null}static ',
     'ack=null;this._reserveCell=ia()}static '),
    # 1043
    ('",title:yt,free_po',
     '",title:At,free_po'),
    # 1044
    ('dingPower!==void 0&&S(this._entityState(t',
     'dingPower!==void 0&&E(this._entityState(t'),
    # 1045
    ('gDuration!==void 0&&S(this._entityState(t',
     'gDuration!==void 0&&E(this._entityState(t'),
    # 1046
    (' 0);let i=y(this._e',
     ' 0);let o=S(this._e'),
    # 1047
    ('ctive)),o=y(this._e',
     'ctive)),i=S(this._e'),
    # 1048
    ('ble)),s=y(this._e',
     'ble)),s=S(this._e'),
    # 1049
    ('status),d=et({active:i,armed:o,operati',
     'status),c=at({active:o,armed:i,operati'),
    # 1050
    ('State!==d&&this._',
     'State!==c&&this._'),
    # 1051
    ('alState=d}let r=t',
     'alState=c}let r=t'),
    # 1052
    ('dulePower!==void 0&&S(this._entityState(r',
     'dulePower!==void 0&&E(this._entityState(r'),
    # 1053
    ('eDuration!==void 0&&S(this._entityState(r',
     'eDuration!==void 0&&E(this._entityState(r'),
    # 1054
    ('DumpPower!==void 0&&S(this._entityState(a',
     'DumpPower!==void 0&&E(this._entityState(a'),
    # 1055
    ('mpStopSoc!==void 0&&S(this._entityState(a',
     'mpStopSoc!==void 0&&E(this._entityState(a'),
    # 1056
    ('pDuration!==void 0&&S(this._entityState(a',
     'pDuration!==void 0&&E(this._entityState(a'),
    # 1057
    (' 0);let i=a.schedule;i&&(this.',
     ' 0);let o=a.schedule;o&&(this.'),
    # 1058
    ('r!==void 0&&S(this._entityState(i.power))===t',
     'r!==void 0&&E(this._entityState(o.power))===t'),
    # 1059
    ('c!==void 0&&S(this._entityState(i.stop_soc))=',
     'c!==void 0&&E(this._entityState(o.stop_soc))='),
    # 1060
    ('n!==void 0&&S(this._entityState(i.duration))=',
     'n!==void 0&&E(this._entityState(o.duration))='),
    # 1061
    ('0));let o=y(this._e',
     '0));let i=S(this._e'),
    # 1062
    ('ive)),s=y(this._e',
     'ive)),s=S(this._e'),
    # 1063
    ('ble)),l=y(this._e',
     'ble)),l=S(this._e'),
    # 1064
    ('gress)),d=y(this._e',
     'gress)),c=S(this._e'),
    # 1065
    ('atus),p=tt({active:o,armed:s',
     'atus),p=ot({active:i,armed:s'),
    # 1066
    ('otValid:d,statusT',
     'otValid:c,statusT'),
    # 1067
    ('ss){let i=this._t',
     'ss){let o=this._t'),
    # 1068
    ('mmary();In(i.fp.state,i.dump.st',
     'mmary();jn(o.fp.state,o.dump.st'),
    # 1069
    ('._track=Rt(i.fp.state,i.dump.st',
     '._track=Ot(o.fp.state,o.dump.st'),
    # 1070
    ('.now()},mo):!t&&th',
     '.now()},ts):!t&&th'),
    # 1071
    ('er;return t?y(this._entit',
     'er;return t?S(this._entit'),
    # 1072
    ('nfig?.schedule;return t?y(this._entityState(t.arm',
     'nfig?.schedule;return t?S(this._entityState(t.arm'),
    # 1073
    ('id;return t?y(this._entit',
     'id;return t?S(this._entit'),
    # 1074
    ('grid?.schedule;return t?y(this._entityState(t.arm',
     'grid?.schedule;return t?S(this._entityState(t.arm'),
    # 1075
    ('wer;if(!t||!this.hass)return null;let r=y(this._entityState(t.active)),a=y(this._entityState(t.write_enable)),i=y(this._entityState(t.operation_in_progress)),o=this._entityState(t.status);return et({active:r,armed:a,operationInProgress:i,statusText:o})}_dumpVisualStateForInterlock(){let t=',
     'wer;if(!t||!this.hass)return null;let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=this._entityState(t.status);return at({active:r,armed:a,operationInProgress:o,statusText:i})}_dumpVisualStateForInterlock(){let t='),
    # 1076
    ('.hass)return null;let r=y(this._entityState(t.active)),a=y(this._entityState(t.write_enable)),i=y(this._entityState(t.operation_in_progress)),o=y(this._entityState(t.sna',
     '.hass)return null;let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.sna'),
    # 1077
    (';return tt({active',
     ';return ot({active'),
    # 1078
    ('ationInProgress:i,snapshotValid:o,statusText:s})}',
     'ationInProgress:o,snapshotValid:i,statusText:s})}'),
    # 1079
    (')return c``;let t',
     ')return d``;let t'),
    # 1080
    ('.title??yt;return ',
     '.title??At;return '),
    # 1081
    ('bbed(t):c`\n      ',
     'bbed(t):d`\n      '),
    # 1082
    ('ha-card>\n    `}_renderPlan(){return Er(this._config,this.hass?.states,void 0,jr(t=>this._callPlanService(t)))}_callPlanService(t){Fr(t,this._config?.dump_to_grid?.guarded_start)&&this._callService(t.domain,t.serv',
     'ha-card>\n    `}_renderPlan(){return ha(this._config,this.hass?.states,void 0,wa(t=>this._callPlanService(t)),sa(t=>this._callReserveService(t),()=>this.requestUpdate(),this._reserveCell))}_callPlanService(t){Br(t,this._config?.dump_to_grid?.guarded_start)&&this._callService(t.domain,t.service,t.data)}_callReserveService(t){Yr(t)&&this._callService(t.domain,t.serv'),
    # 1083
    ('){let r=Wr(t.guard',
     '){let r=Hr(t.guard'),
    # 1084
    ('void 0},i=this._c',
     'void 0},o=this._c'),
    # 1085
    ('f(t!==null&&i){let l=this',
     'f(t!==null&&o){let l=this'),
    # 1086
    ('chedule,d=l?Dt(t,Pt({armed:y(this._e',
     'chedule,c=l?Ft(t,It({armed:S(this._e'),
    # 1087
    ('})):t,u=$e(t,r)?"i',
     '})):t,u=Fe(t,r)?"i'),
    # 1088
    ('locked":d;a={stat',
     'locked":c;a={stat'),
    # 1089
    ('tyState(i.status)}}let o=this._c',
     'tyState(o.status)}}let i=this._c'),
    # 1090
    ('_grid,s=o&&this.h',
     '_grid,s=i&&this.h'),
    # 1091
    ('==null&&o){let l=o.schedule,d=Et(r,l?y(this._e',
     '==null&&i){let l=i.schedule,c=Ct(r,l?S(this._e'),
    # 1092
    ('null),u=$e(r,t)?"i',
     'null),u=Fe(r,t)?"i'),
    # 1093
    ('locked":d;s={stat',
     'locked":c;s={stat'),
    # 1094
    ('u,label:kt(u),stat',
     'u,label:Dt(u),stat'),
    # 1095
    ('entityState(o.status)}}re',
     'entityState(i.status)}}re'),
    # 1096
    ('_track??Rt(r.fp.st',
     '_track??Ot(r.fp.st'),
    # 1097
    ('.state),i=a==="fr',
     '.state),o=a==="fr'),
    # 1098
    ('_power",o=a==="fr',
     '_power",i=a==="fr'),
    # 1099
    (':r.fp,s=Ln($n(o.state))',
     ':r.fp,s=Yn(zn(i.state))'),
    # 1100
    ('ine";return c`\n      <ha-',
     'ine";return d`\n      <ha-'),
    # 1101
    ('    ${s?c`\n      ',
     '    ${s?d`\n      '),
    # 1102
    ('text">${Fn(Wn(i),o.label,o.statusT',
     'text">${Xn(qn(o),i.label,i.statusT'),
    # 1103
    ('ctTrack(i)}>Show<',
     'ctTrack(o)}>Show<'),
    # 1104
    ('gured on this card.");let r=y(this._entityState(t.active)),a=y(this._entityState(t.write_enable)),i=y(this._entityState(t.operation_in_progress)),o=y(this._entityState(t.snapsho',
     'gured on this card.");let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapsho'),
    # 1105
    ('atus),l=et({active',
     'atus),l=at({active'),
    # 1106
    ('ationInProgress:i,statusText:s});',
     'ationInProgress:o,statusText:s});'),
    # 1107
    ('.");let d=this._c',
     '.");let c=this._c'),
    # 1108
    ('.schedule,u=d?y(this._entityState(d.armed)):null,p=Pt({armed:u}),v=d?Dt(l,p):l,b=th',
     '.schedule,u=c?S(this._entityState(c.armed)):null,p=It({armed:u}),v=c?Ft(l,p):l,b=th'),
    # 1109
    ('rlock(),g=$e(l,b),E=g?"interl',
     'rlock(),h=Fe(l,b),y=h?"interl'),
    # 1110
    ('ed":v,_=g?Mt("Dump t',
     'ed":v,_=h?Nt("Dump t'),
    # 1111
    ('ity(t.duration),D=this._pendingPower??S(R?.state),P=this._pendingDuration??S(x?.state),W=this._iconFor(E),f=this._labelFor(E);return c`\n      <div cla',
     'ity(t.duration),C=this._pendingPower??E(R?.state),k=this._pendingDuration??E(x?.state),D=this._iconFor(y),f=this._labelFor(y);return d`\n      <div cla'),
    # 1112
    ('state-${E}">\n    ',
     'state-${y}">\n    '),
    # 1113
    (' icon=${W}></ha-i',
     ' icon=${D}></ha-i'),
    # 1114
    ('state-${E}">${f}<',
     'state-${y}">${f}<'),
    # 1115
    ('      ${d&&p==="a',
     '      ${c&&p==="a'),
    # 1116
    ('eduleBanner(d):m}\n          ${g?this._rende',
     'eduleBanner(c):m}\n          ${h?this._rende'),
    # 1117
    ('chedule:d,statusT',
     'chedule:c,statusT'),
    # 1118
    ('otValid:o,interlocked:g,stagedPowerW:D,stagedD',
     'otValid:i,interlocked:h,stagedPowerW:C,stagedD'),
    # 1119
    ('tionMin:P,stagedP',
     'tionMin:k,stagedP'),
    # 1120
    ('locked":Mn(t)}_ren',
     'locked":Ln(t)}_ren'),
    # 1121
    ('r(t){return c`\n      <div',
     'r(t){return d`\n      <div'),
    # 1122
    ('erUnavailable(t){return c`\n      <div class="tile',
     'erUnavailable(t){return d`\n      <div class="tile'),
    # 1123
    (' a=!!r.schedule,i=a?this._mode:"now";return c`\n      ${a?this',
     ' a=!!r.schedule,o=a?this._mode:"now";return d`\n      ${a?this'),
    # 1124
    ('or():m}\n      ${i==="later"&&r.sc',
     'or():m}\n      ${o==="later"&&r.sc'),
    # 1125
    ('mode==="now";return c`\n      <div class="',
     'mode==="now";return d`\n      <div class="'),
    # 1126
    ('){let a=t==="armed",i=Le(En(t),r.interlocked),o=Le(kn(t),r.interlocked);return c`\n      <p class="ti',
     '){let a=t==="armed",o=Ue(In(t),r.interlocked),i=Ue($n(t),r.interlocked);return d`\n      <p class="ti'),
    # 1127
    ('in:500,fallbackMax:8e3,fallbackStep:100,formatValue:ae,disabled:r.interlocked,onPreview:s=>this._pendingPo',
     'in:500,fallbackMax:8e3,fallbackStep:100,formatValue:oe,disabled:r.interlocked,onPreview:s=>this._pendingPo'),
    # 1128
    ('allbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:be,disabled:r.interlocked,onPreview:s=>this._pendingDurati',
     'allbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:_e,disabled:r.interlocked,onPreview:s=>this._pendingDurati'),
    # 1129
    (' ${a?"is-armed":""}"\n          ?disabled=${!o}\n          @click=${()=>this._toggleArm(r.f',
     ' ${a?"is-armed":""}"\n          ?disabled=${!i}\n          @click=${()=>this._toggleArm(r.f'),
    # 1130
    ('-button"\n          ?disabled=${!i}\n          @click=${()=>this._c',
     '-button"\n          ?disabled=${!o}\n          @click=${()=>this._c'),
    # 1131
    ('nderLaterPanel(t){let r=y(this._entityState(t.armed)),a=Ct(r),i=this._entityState(t.start),o=ge(i),s=this._entity(t.durat',
     'nderLaterPanel(t){let r=S(this._entityState(t.armed)),a=Wt(r),o=this._entityState(t.start),i=ve(o),s=this._entity(t.durat'),
    # 1132
    ('is._entity(t.power),d=this._entity(t.stat',
     'is._entity(t.power),c=this._entity(t.stat'),
    # 1133
    ('ngScheduleDuration??S(s?.state),v=this._p',
     'ngScheduleDuration??E(s?.state),v=this._p'),
    # 1134
    ('ePower??S(l?.state),b=d?.attrib',
     'ePower??E(l?.state),b=c?.attrib'),
    # 1135
    ('limit_w,g=typeof ',
     'limit_w,h=typeof '),
    # 1136
    ('mber"?b:S(typeof ',
     'mber"?b:E(typeof '),
    # 1137
    ('void 0),E=this._n',
     'void 0),y=this._n'),
    # 1138
    ('.attributes?.max,8e3),_=Vn(E,g),R=Tt(u),x=At(u),D=!a&&o!==null&&o.getTime()>this._nowMs;return c`\n      <p class="tile-d',
     '.attributes?.max,8e3),_=Qn(y,h),R=$t(u),x=Lt(u),C=!a&&i!==null&&i.getTime()>this._nowMs;return d`\n      <p class="tile-d'),
    # 1139
    ('el>\n        <input\n          type="datetime-local"\n          class="schedule-datetime-input"\n          .value=${o?this._toDatetimeLocalValue(o):""}\n          min=${this._toDatetimeLocalValue(new Date(this._nowMs))}\n          ?disabled=${a}\n          @change=${P=>this._handleScheduleStartChange(t.start,P.target.value)}\n        />\n      </div>\n\n      ${this._renderNumberControl({label:"Scheduled Power",icon:"mdi:fl',
     'el>\n        <input\n          type="datetime-local"\n          class="schedule-datetime-input"\n          .value=${i?this._toDatetimeLocalValue(i):""}\n          min=${this._toDatetimeLocalValue(new Date(this._nowMs))}\n          ?disabled=${a}\n          @change=${k=>this._handleScheduleStartChange(t.start,k.target.value)}\n        />\n      </div>\n\n      ${this._renderNumberControl({label:"Scheduled Power",icon:"mdi:fl'),
    # 1140
    ('e:_,formatValue:ae,disabled:a||!l,onPreview:P=>this._pendingS',
     'e:_,formatValue:oe,disabled:a||!l,onPreview:k=>this._pendingS'),
    # 1141
    ('lePower=P,onCommit:P=>this._',
     'lePower=k,onCommit:k=>this._'),
    # 1142
    ('"power",P,t.power',
     '"power",k,t.power'),
    # 1143
    ('p:1,formatValue:be,disabled:a||!s,onPreview:P=>this._pendingS',
     'p:1,formatValue:_e,disabled:a||!s,onPreview:k=>this._pendingS'),
    # 1144
    ('uration=P,onCommit:P=>this._',
     'uration=k,onCommit:k=>this._'),
    # 1145
    ('ration",P,t.durat',
     'ration",k,t.durat'),
    # 1146
    ('\n\n      ${u?c`<p class="f',
     '\n\n      ${u?d`<p class="f'),
    # 1147
    ('e-arm-toggle"\n          ?disabled=${a||!D}\n          @click=${()=>this._callServiceObj(Nt(t.armed))}\n        >\n          <ha-icon',
     'e-arm-toggle"\n          ?disabled=${a||!C}\n          @click=${()=>this._callServiceObj(Ut(t.armed))}\n        >\n          <ha-icon'),
    # 1148
    (' r=this._entityState(t.start),a=ge(r),i=S(this._entityState(t.duration)),o=S(this._entityState(t.power)),s=a?We(a.getTime(),this._nowMs):null;return c`\n      <div class="schedule-ban',
     ' r=this._entityState(t.start),a=ve(r),o=E(this._entityState(t.duration)),i=E(this._entityState(t.power)),s=a?Ve(a.getTime(),this._nowMs):null;return d`\n      <div class="schedule-ban'),
    # 1149
    ('    ${a?$t(a):"--"} • ${ae(o)} • ${be(i)}\n     ',
     '    ${a?Ht(a):"--"} • ${oe(i)} • ${_e(o)}\n     '),
    # 1150
    ('     class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Ot(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_to',
     '     class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Vt(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_to'),
    # 1151
    ('viceObj(Un(t,Gn(a)))}_c',
     'viceObj(Jn(t,Zn(a)))}_c'),
    # 1152
    ('his._pendingScheduleDuration=r,this._callServiceObj(It(a,r))}_renderActiveBody(t){let r=this._entityState(t.fp.ends_at),a=ge(r),i=a?We(a.getTime(),this._nowMs):null;return c`\n      <div class="active-hero">\n        <div class="active-hero-time">${i??"--:--"}</div>\n        <div class="active-hero-lab',
     'his._pendingScheduleDuration=r,this._callServiceObj(Gt(a,r))}_renderActiveBody(t){let r=this._entityState(t.fp.ends_at),a=ve(r),o=a?Ve(a.getTime(),this._nowMs):null;return d`\n      <div class="active-hero">\n        <div class="active-hero-time">${o??"--:--"}</div>\n        <div class="active-hero-lab'),
    # 1153
    ('      ${ae(t.stage',
     '      ${oe(t.stage'),
    # 1154
    ('Now",!1,St("active',
     'Now",!1,Pt("active'),
    # 1155
    ('usyBody(t,r){return c`\n      <div class="',
     'usyBody(t,r){return d`\n      <div class="'),
    # 1156
    ('redBody(t,r){return c`\n      <div class="',
     'redBody(t,r){return d`\n      <div class="'),
    # 1157
    ('){let r=Dn({status',
     '){let r=Hn({status'),
    # 1158
    ('id});return c`\n      <div',
     'id});return d`\n      <div'),
    # 1159
    ('condary,St("recove',
     'condary,Pt("recove'),
    # 1160
    ('ail(t,r){return c`\n      <div\n   ',
     'ail(t,r){return d`\n      <div\n   '),
    # 1161
    (')||!t?m:c`\n      ',
     ')||!t?m:d`\n      '),
    # 1162
    ('ydown=${o=>{(o.key==="Enter"||o.key===" ")&&(o.prevent',
     'ydown=${i=>{(i.key==="Enter"||i.key===" ")&&(i.prevent'),
    # 1163
    ('erDiagnosticsDetails(t){let r=[],a=(i,o)=>{let s=S(this._entityState(o));s!==null&&r.push({label:i,value:s.toString()})};return a("Sta',
     'erDiagnosticsDetails(t){let r=[],a=(o,i)=>{let s=E(this._entityState(i));s!==null&&r.push({label:o,value:s.toString()})};return a("Sta'),
    # 1164
    ('stored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:c`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(i=>c`<span class="diagnostic-chip">${i.label}: ${i.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndRestor',
     'stored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:d`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(o=>d`<span class="diagnostic-chip">${o.label}: ${o.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndRestor'),
    # 1165
    ('n(t,r,a,i){let o=this._c',
     'n(t,r,a,o){let i=this._c'),
    # 1166
    ('tore;return c`\n      <but',
     'tore;return d`\n      <but'),
    # 1167
    ('":""} ${o?"confir',
     '":""} ${i?"confir'),
    # 1168
    ('disabled=${!i}\n        @c',
     'disabled=${!o}\n        @c'),
    # 1169
    ('ackup-restore"></ha-icon>\n        ${o?"Tap again to End & Restore":r}\n        ${o?c`<span class="confirm-progress" style="animation-duration:${st}ms"></span>`:m}\n      </button>\n   ',
     'ackup-restore"></ha-icon>\n        ${i?"Tap again to End & Restore":r}\n        ${i?d`<span class="confirm-progress" style="animation-duration:${ht}ms"></span>`:m}\n      </button>\n   '),
    # 1170
    ('ore=!1},st);return',
     'ore=!1},ht);return'),
    # 1171
    ('ump=!1},st);return',
     'ump=!1},ht);return'),
    # 1172
    ('){let a=S(t);if(a',
     '){let a=E(t);if(a'),
    # 1173
    ('ackMin),i=t.maxOv',
     'ackMin),o=t.maxOv'),
    # 1174
    ('ackMax),o=this._n',
     'ackMax),i=this._n'),
    # 1175
    ('.entity,d=i>a?Math.',
     '.entity,c=o>a?Math.'),
    # 1176
    ('(100,(s-a)/(i-a)*100)):0;return c`\n      <div',
     '(100,(s-a)/(o-a)*100)):0;return d`\n      <div'),
    # 1177
    ('-fill:${d}%"\n    ',
     '-fill:${c}%"\n    '),
    # 1178
    ('  max=${i}\n      ',
     '  max=${o}\n      '),
    # 1179
    (' step=${o}\n      ',
     ' step=${i}\n      '),
    # 1180
    ('mpToGridLockedShell();let r=y(this._entityState(t.active)),a=y(this._entityState(t.write_enable)),i=y(this._entityState(t.operation_in_progress)),o=y(this._entityState(t.snapsho',
     'mpToGridLockedShell();let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapsho'),
    # 1181
    ('atus),l=tt({active',
     'atus),l=ot({active'),
    # 1182
    ('ationInProgress:i,snapshotValid:o,statusText:s});',
     'ationInProgress:o,snapshotValid:i,statusText:s});'),
    # 1183
    ('.");let d=t.schedule,u=d?y(this._e',
     '.");let c=t.schedule,u=c?S(this._e'),
    # 1184
    ('tyState(d.armed)):null,p=Et(l,u),v=',
     'tyState(c.armed)):null,p=Ct(l,u),v='),
    # 1185
    ('ock(),b=$e(l,v),g=b?"inte',
     'ock(),b=Fe(l,v),h=b?"inte'),
    # 1186
    ('cked":p,E=b?Mt("Free P',
     'cked":p,y=b?Nt("Free P'),
    # 1187
    ('ity(t.duration),D=this._pendingDu',
     'ity(t.duration),C=this._pendingDu'),
    # 1188
    ('pPower??S(_?.state),P=this._p',
     'pPower??E(_?.state),k=this._p'),
    # 1189
    ('topSoc??S(R?.state),W=this._p',
     'topSoc??E(R?.state),D=this._p'),
    # 1190
    ('mpDuration??S(x?.state),f',
     'mpDuration??E(x?.state),f'),
    # 1191
    ('IconFor(g),w=kt(g);return c`\n      ',
     'IconFor(h),w=Dt(h);return d`\n      '),
    # 1192
    ('state-${g}">\n    ',
     'state-${h}">\n    '),
    # 1193
    ('state-${g}">${w}<',
     'state-${h}">${w}<'),
    # 1194
    ('      ${d&&u===!0',
     '      ${c&&u===!0'),
    # 1195
    ('pScheduleBanner(d):m}\n          $',
     'pScheduleBanner(c):m}\n          $'),
    # 1196
    ('kBanner(E):m}\n\n  ',
     'kBanner(y):m}\n\n  '),
    # 1197
    ('s,snapshotValid:o,interlocked:b,s',
     's,snapshotValid:i,interlocked:b,s'),
    # 1198
    ('dPowerW:D,stagedStopSoc:P,stagedD',
     'dPowerW:C,stagedStopSoc:k,stagedD'),
    # 1199
    ('tionMin:W,stagedP',
     'tionMin:D,stagedP'),
    # 1200
    ('ll(){return c`\n      <div',
     'll(){return d`\n      <div'),
    # 1201
    ('mpUnavailable(t){return c`\n      <div class="tile',
     'mpUnavailable(t){return d`\n      <div class="tile'),
    # 1202
    ('t a=r.dump.schedule,i=a?this._dumpMode:"now";return c`\n      ${a?this._re',
     't a=r.dump.schedule,o=a?this._dumpMode:"now";return d`\n      ${a?this._re'),
    # 1203
    ('or():m}\n      ${i==="later"&&a?th',
     'or():m}\n      ${o==="later"&&a?th'),
    # 1204
    ('Mode==="now";return c`\n      <div class="',
     'Mode==="now";return d`\n      <div class="'),
    # 1205
    ('){let a=t==="armed",i=Le(Rn(t),r.interlocked),o=Le(Pn(t),r.interlocked);return c`\n      <p class="ti',
     '){let a=t==="armed",o=Ue(Wn(t),r.interlocked),i=Ue(Fn(t),r.interlocked);return d`\n      <p class="ti'),
    # 1206
    ('in:500,fallbackMax:8e3,fallbackStep:100,formatValue:ae,disabled:r.interlocked,onPreview:s=>this._pendingDu',
     'in:500,fallbackMax:8e3,fallbackStep:100,formatValue:oe,disabled:r.interlocked,onPreview:s=>this._pendingDu'),
    # 1207
    ('formatValue:xe,disabled:r.',
     'formatValue:Ee,disabled:r.'),
    # 1208
    ('allbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:be,disabled:r.interlocked,onPreview:s=>this._pendingDumpDu',
     'allbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:_e,disabled:r.interlocked,onPreview:s=>this._pendingDumpDu'),
    # 1209
    (' ${a?"is-armed":""}"\n          ?disabled=${!o}\n          @click=${()=>this._toggleArm(r.d',
     ' ${a?"is-armed":""}"\n          ?disabled=${!i}\n          @click=${()=>this._toggleArm(r.d'),
    # 1210
    ('-button"\n          ?disabled=${!i}\n          @click=${()=>this._p',
     '-button"\n          ?disabled=${!o}\n          @click=${()=>this._p'),
    # 1211
    ('DumpLaterPanel(t){let r=y(this._entityState(t.armed)),a=Ct(r),i=this._entityState(t.start),o=ge(i),s=this._entity(t.durat',
     'DumpLaterPanel(t){let r=S(this._entityState(t.armed)),a=Wt(r),o=this._entityState(t.start),i=ve(o),s=this._entity(t.durat'),
    # 1212
    ('is._entity(t.power),d=this._entity(t.stop',
     'is._entity(t.power),c=this._entity(t.stop'),
    # 1213
    ('mpScheduleDuration??S(s?.state),v=this._p',
     'mpScheduleDuration??E(s?.state),v=this._p'),
    # 1214
    ('pSchedulePower??S(l?.state),b=thi',
     'pSchedulePower??E(l?.state),b=thi'),
    # 1215
    ('topSoc??S(d?.state),g=Tt(u)||!!u',
     'topSoc??E(c?.state),h=$t(u)||!!u'),
    # 1216
    ('FAILED/i.test(u.trim()),E=At(u),_=!!l&&!!s&&!!d&&r!==null,R=_&&!a&&o!==null&&o.getTime()>this._nowMs;return c`\n      <p class="tile-d',
     'FAILED/i.test(u.trim()),y=Lt(u),_=!!l&&!!s&&!!c&&r!==null,R=_&&!a&&i!==null&&i.getTime()>this._nowMs;return d`\n      <p class="tile-d'),
    # 1217
    ('art</label>\n        <input\n          type="datetime-local"\n          class="schedule-datetime-input"\n          .value=${o?this._toDatetimeLocalValue(o):""}\n          min=${this._toDatetimeLocalValue(new Date(this._nowMs))}\n          ?disabled=${a}\n          @change=${x=',
     'art</label>\n        <input\n          type="datetime-local"\n          class="schedule-datetime-input"\n          .value=${i?this._toDatetimeLocalValue(i):""}\n          min=${this._toDatetimeLocalValue(new Date(this._nowMs))}\n          ?disabled=${a}\n          @change=${x='),
    # 1218
    ('100,formatValue:ae,disabled:a||!l,',
     '100,formatValue:oe,disabled:a||!l,'),
    # 1219
    (',entity:d,value:b',
     ',entity:c,value:b'),
    # 1220
    ('atValue:xe,disabled:a||!d,onPrevi',
     'atValue:Ee,disabled:a||!c,onPrevi'),
    # 1221
    (',fallbackStep:1,formatValue:be,disabled:a||!s,onPreview:x=',
     ',fallbackStep:1,formatValue:_e,disabled:a||!s,onPreview:x='),
    # 1222
    ('  ${_?m:c`<p clas',
     '  ${_?m:d`<p clas'),
    # 1223
    ('}\n      ${u?c`<p class="f',
     '}\n      ${u?d`<p class="f'),
    # 1224
    ('-note ${g||E?"is-war',
     '-note ${h||y?"is-war'),
    # 1225
    ('!R}\n          @click=${()=>this._callServiceObj(Nt(t.armed))}\n        >\n          <ha-icon icon="m',
     '!R}\n          @click=${()=>this._callServiceObj(Ut(t.armed))}\n        >\n          <ha-icon icon="m'),
    # 1226
    ('nderDumpScheduleBanner(t){let r=ge(this._entityState(t.start)),a=S(this._entityState(t.duration)),i=S(this._entityState(t.power)),o=S(this._entityState(t.stop_soc)),s=r?We(r.getTime(),this._nowMs):null;return c`\n      <div class="schedule-ban',
     'nderDumpScheduleBanner(t){let r=ve(this._entityState(t.start)),a=E(this._entityState(t.duration)),o=E(this._entityState(t.power)),i=E(this._entityState(t.stop_soc)),s=r?Ve(r.getTime(),this._nowMs):null;return d`\n      <div class="schedule-ban'),
    # 1227
    ('    ${r?$t(r):"--"} • ${ae(i)} • sto',
     '    ${r?Ht(r):"--"} • ${oe(o)} • sto'),
    # 1228
    ('      ${xe(o)} • ${be(a)}\n   ',
     '      ${Ee(i)} • ${_e(a)}\n   '),
    # 1229
    ('     class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Ot(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_co',
     '     class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Vt(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_co'),
    # 1230
    ('_callServiceObj(It(a,r))}_renderDu',
     '_callServiceObj(Gt(a,r))}_renderDu'),
    # 1231
    ('vailable"?m:c`<p class="f',
     'vailable"?m:d`<p class="f'),
    # 1232
    ('nderDumpActiveBody(t){let r=this._entityState(t.dump.ends_at),a=ge(r),i=a?We(a.getTime(),this._nowMs):null,o=S(this._entityState(t.dump.battery_soc)),s=Tn(S(this._entityState(t.dump.active_export_power)),t.statusText),l=An(S(this._entityState(t.dump.active_stop_soc)),t.statusText);return c`\n      <div class="active-hero">\n        <div class="active-hero-time">${i??"--:--"}</div>\n        <div class="active-hero-label">time rem',
     'nderDumpActiveBody(t){let r=this._entityState(t.dump.ends_at),a=ve(r),o=a?Ve(a.getTime(),this._nowMs):null,i=E(this._entityState(t.dump.battery_soc)),s=Un(E(this._entityState(t.dump.active_export_power)),t.statusText),l=Vn(E(this._entityState(t.dump.active_stop_soc)),t.statusText);return d`\n      <div class="active-hero">\n        <div class="active-hero-time">${o??"--:--"}</div>\n        <div class="active-hero-label">time rem'),
    # 1233
    ('arget ${ae(s)} exp',
     'arget ${oe(s)} exp'),
    # 1234
    ('tery: ${xe(o)} • stops at ${xe(l)}\n   ',
     'tery: ${Ee(i)} • stops at ${Ee(l)}\n   '),
    # 1235
    ('re Now",nt("active',
     're Now",it("active'),
    # 1236
    ('y(t){return c`\n      ${th',
     'y(t){return d`\n      ${th'),
    # 1237
    ('re Now",nt("deferr',
     're Now",it("deferr'),
    # 1238
    ('accept&&Cn(t.statu',
     'accept&&Gn(t.statu'),
    # 1239
    ('lid);return c`\n      <div',
     'lid);return d`\n      <div'),
    # 1240
    ('re Now",nt("recove',
     're Now",it("recove'),
    # 1241
    ('yPanel(t){let r=y(this._entitySta',
     'yPanel(t){let r=S(this._entitySta'),
    # 1242
    ('ate);return c`\n      <div',
     'ate);return d`\n      <div'),
    # 1243
    ('ilable"?c`<p clas',
     'ilable"?d`<p clas'),
    # 1244
    ('mpDiagnosticsDetails(t){let r=[],a=(i,o)=>{let s=S(this._entityState(o));s!==null&&r.push({label:i,value:s.toString()})};return a("Sta',
     'mpDiagnosticsDetails(t){let r=[],a=(o,i)=>{let s=E(this._entityState(i));s!==null&&r.push({label:o,value:s.toString()})};return a("Sta'),
    # 1245
    ('stored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:c`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(i=>c`<span class="diagnostic-chip">${i.label}: ${i.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndDumpBu',
     'stored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:d`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(o=>d`<span class="diagnostic-chip">${o.label}: ${o.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndDumpBu'),
    # 1246
    (',a){let i=this._c',
     ',a){let o=this._c'),
    # 1247
    ('Dump;return c`\n      <but',
     'Dump;return d`\n      <but'),
    # 1248
    ('utton ${i?"confir',
     'utton ${o?"confir'),
    # 1249
    ('ackup-restore"></ha-icon>\n        ${i?"Tap again to End & Restore":r}\n        ${i?c`<span class="confirm-progress" style="animation-duration:${st}ms"></span>`:m}\n      </button>\n    `}};C.styles=[kr,zr,ne`\n    :host {\n      /* Container que',
     'ackup-restore"></ha-icon>\n        ${o?"Tap again to End & Restore":r}\n        ${o?d`<span class="confirm-progress" style="animation-duration:${ht}ms"></span>`:m}\n      </button>\n    `}};N.styles=[fa,xa,J`\n    :host {\n      /* Container que'),
    # 1250
    (' }\n  `],I([Qe({attrib',
     ' }\n  `],W([nt({attrib'),
    # 1251
    ('e:!1})],C.prototy',
     'e:!1})],N.prototy'),
    # 1252
    ('ass",2),I([U()],C.prototy',
     'ass",2),W([V()],N.prototy'),
    # 1253
    ('fig",2),I([U()],C.prototy',
     'fig",2),W([V()],N.prototy'),
    # 1254
    ('ngPower",2),I([U()],C.prototype,"',
     'ngPower",2),W([V()],N.prototype,"'),
    # 1255
    ('ingDuration",2),I([U()],C.prototype,"_pen',
     'ingDuration",2),W([V()],N.prototype,"_pen'),
    # 1256
    ('ngSchedulePower",2),I([U()],C.prototype,"_pending',
     'ngSchedulePower",2),W([V()],N.prototype,"_pending'),
    # 1257
    ('uleDuration",2),I([U()],C.prototype,"_con',
     'uleDuration",2),W([V()],N.prototype,"_con'),
    # 1258
    ('ore",2),I([U()],C.prototy',
     'ore",2),W([V()],N.prototy'),
    # 1259
    ('mpPower",2),I([U()],C.prototype,"',
     'mpPower",2),W([V()],N.prototype,"'),
    # 1260
    ('DumpStopSoc",2),I([U()],C.prototype,"_pen',
     'DumpStopSoc",2),W([V()],N.prototype,"_pen'),
    # 1261
    ('umpDuration",2),I([U()],C.prototype,"_con',
     'umpDuration",2),W([V()],N.prototype,"_con'),
    # 1262
    ('ump",2),I([U()],C.prototy',
     'ump",2),W([V()],N.prototy'),
    # 1263
    ('umpMode",2),I([U()],C.prototype,"',
     'umpMode",2),W([V()],N.prototype,"'),
    # 1264
    ('mpSchedulePower",2),I([U()],C.prototype,"_pending',
     'mpSchedulePower",2),W([V()],N.prototype,"_pending'),
    # 1265
    ('duleStopSoc",2),I([U()],C.prototype,"_pen',
     'duleStopSoc",2),W([V()],N.prototype,"_pen'),
    # 1266
    ('uleDuration",2),I([U()],C.prototype,"_nowMs",2),I([U()],C.prototype,"_mode",2),I([U()],C.prototype,"_track",2),C=I([Sn("ecco-energy-ac',
     'uleDuration",2),W([V()],N.prototype,"_nowMs",2),W([V()],N.prototype,"_mode",2),W([V()],N.prototype,"_track",2),N=W([On("ecco-energy-ac'),
    # 1267
    ('card")],C);window',
     'card")],N);window'),
    # 1268
    (';export{C as Ecco',
     ';export{N as Ecco'),
)


def pre_rpn1_bundle(text: str) -> str:
    """frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js with exactly rpn1's edits undone (a frozen reverter of chain entry rpn1, PEX): its text as of the entry before."""
    return _revert(text, DIST_EDITS, DIST_REL)


pre_rpn1_bundle.edits = DIST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rpn1_bundle(text: str) -> str:
    """Applies rpn1's edits to frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js as of the entry before (the round trip)."""
    return _apply(text, DIST_EDITS, DIST_REL)


# The frozen files this entry edits, each with its reverter (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    README_REL: pre_rpn1_readme,
    CONFIG_REL: pre_rpn1_config,
    SRC_REL: pre_rpn1_entry,
    DIST_REL: pre_rpn1_bundle,
}
