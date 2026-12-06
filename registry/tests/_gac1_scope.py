"""gac1 (Gentle charge, automatic controller: an Auto / Manual selector, the adaptive kernel as fail-closed template sensors, and the Energy Actions card's Gentle charging block;
offline, nothing installed, nothing armed). ADDED: the card's two new sources (src/plan/gentleAuto.ts, src/plan/gentleControls.ts), the card's new suite (test/planGentle.test.ts),
the package's new suite (home-assistant/tests/test_ecco_gentle_auto_controller.py) and this module. FROZEN edit: the card's rebuilt dist bundle, the ONLY frozen file this entry
edits (944 exact pairs, from the bundle gha1 declares to the bundle the sources build now; esbuild 0.28.1, `node build.mjs`, LF).

WHAT gac1 IS. The offline implementation of the automatic Gentle charge request: (1) in home-assistant/packages/ecco_gentle_charge.yaml (a gha1 added file, not chain-pinned) one
input_select Auto / Manual (default Manual), the request-source seam sensor, the household peak statistics sensor and four read-only template sensors (inputs, desired power in watts,
automatic request in register amps in steps of 5 A, a plain status sentence); no new automation, script, switch or writer: the plan hand-over stays the only path to the dongle;
(2) in the card's plan section one Gentle charging block (the Auto / Manual selector, the current, the target level, the finish time and the status sentence), whose only calls are four
settings-helper writes from the closed list in gentleAuto.ts (planActions.ts delegates to it; the script allow-list is unchanged).

WHY THE BUNDLE IS DECLARED. The two new card modules and the edits of planActions.ts, controls.ts and controlsModel.ts are not frozen, so they need no reverter (the card's own
suites pin them). The bundle is a frozen file: the new modules change it, and so do the minifier's single-letter names that the added code shifts. The pairs below are the changed
regions widened with context until their text occurs exactly once and the apply and revert round trips hold; they declare no behaviour beyond the sources. The main card source,
config.ts and the README are untouched. The new bundle checkpoint is stated in _scope_chain.py.

ZERO firmware, registry data, Intelligence, ecco_core, deployment manifest or VERSION.yaml byte; ZERO Modbus operation: the entry adds no writer, no dongle number write and no
inverter register write.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'gac1'

ADDED_FILES = frozenset({
    'frontend/ecco-energy-actions-card/src/plan/gentleAuto.ts',
    'frontend/ecco-energy-actions-card/src/plan/gentleControls.ts',
    'frontend/ecco-energy-actions-card/test/planGentle.test.ts',
    'home-assistant/tests/test_ecco_gentle_auto_controller.py',
    'registry/tests/_gac1_scope.py',
})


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


# ---- (PEX frozen edit) the rebuilt bundle -------------------------------------------------------------------------------------------------------
# The pairs run from the bundle gha1 declares (sha256 456ef2f161726abe44336d9af61a96fce9ca10ddb7f0b1aeaaef8304a2a83417) to the bundle the sources build now (sha256 2345384a1563bef1858eee0ad314f10e73260bf701176737cbe156f6d130456a).
DIST_REL = 'frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js'
DIST_BASE_SHA = '456ef2f161726abe44336d9af61a96fce9ca10ddb7f0b1aeaaef8304a2a83417'
DIST_NEW_SHA = '2345384a1563bef1858eee0ad314f10e73260bf701176737cbe156f6d130456a'
DIST_EDITS = (
    # 001
    ('var Dr=Objec',
     'var Jr=Objec'),
    # 002
    ('y;var Or=Objec',
     'y;var Qr=Objec'),
    # 003
    ('d 0:r?Or(n,t):',
     'd 0:r?Qr(n,t):'),
    # 004
    ('r&&a&&Dr(n,t,a',
     'r&&a&&Jr(n,t,a'),
    # 005
    ('};var je=globalThis,ze=je.Shado',
     '};var ze=globalThis,Ye=ze.Shado'),
    # 006
    ('oot&&(je.Shady',
     'oot&&(ze.Shady'),
    # 007
    ('id 0||je.Shady',
     'id 0||ze.Shady'),
    # 008
    ('otype,st=Symbol(),Zt=new W',
     'otype,dt=Symbol(),on=new W'),
    # 009
    ('akMap,Re=class',
     'akMap,Pe=class'),
    # 010
    ('0,r!==st)throw',
     '0,r!==dt)throw'),
    # 011
    ('.t;if(ze&&n===',
     '.t;if(Ye&&n==='),
    # 012
    ('r&&(n=Zt.get(t',
     'r&&(n=on.get(t'),
    # 013
    ('t),r&&Zt.set(t',
     't),r&&on.set(t'),
    # 014
    ('ext}},en=e=>new Re(typeo',
     'ext}},sn=e=>new Pe(typeo'),
    # 015
    ('oid 0,st),de=(e,..',
     'oid 0,dt),ne=(e,..'),
    # 016
    ('n new Re(t,e,st)},tn=(e,n)=>{if(ze)e.adoptedStyleSheets=n.map(t=>t insta',
     'n new Pe(t,e,dt)},ln=(e,n)=>{if(Ye)e.adoptedStyleSheets=n.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of n){let r=document.createElement("style"),a=ze.litNonce;a!==void 0&&r.setAttribute("nonce",a),r.textContent=t.cssText,e.appendChild(r)}},ut=Ye?e=>e:e=>e insta'),
    # 017
    ('Sheet?t:t.styleSheet);else for(let t of n){let r=document.createElement("style"),a=je.litNonce;a!==void 0&&r.setAttribute("nonce",a),r.textContent=t.cssText,e.appendChild(r)}},lt=ze?e=>e:e=>e instanceof CSSStyleSheet?(n=>{let t="";for(let r of n.cssRules)t+=r.cssText;return en(t)})(e):e;var{is:Nr,defineProperty:Ir,getOwnPropertyDescriptor:$r,getOwnPropertyNames:Lr,getOwnPropertySymbols:Wr,getPrototypeOf:Fr}=Object,Ye=globalThis,nn=Ye.trustedTypes,Ur=nn?nn.emptyScript:"",Vr=Ye.reactiveElementPolyfillSupport,Pe=(e,n)=>e,Te={toAttribute(e,n){switch(n){case Boolean:e=e?Ur:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,n){let t=e;switch(n){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},qe=(e,n)=>!Nr(e,n),rn={attribute:!0,type:String,converter:Te,reflect:!1,useDefault:!1,hasChanged:qe};Symbol.metadata??=Symbol("metadata"),Ye.litPropertyMetadata??=new WeakMap;var te=class',
     'Sheet?(n=>{let t="";for(let r of n.cssRules)t+=r.cssText;return sn(t)})(e):e;var{is:Zr,defineProperty:ea,getOwnPropertyDescriptor:ta,getOwnPropertyNames:na,getOwnPropertySymbols:ra,getPrototypeOf:aa}=Object,qe=globalThis,cn=qe.trustedTypes,ia=cn?cn.emptyScript:"",oa=qe.reactiveElementPolyfillSupport,Te=(e,n)=>e,Ae={toAttribute(e,n){switch(n){case Boolean:e=e?ia:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,n){let t=e;switch(n){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},Xe=(e,n)=>!Zr(e,n),dn={attribute:!0,type:String,converter:Ae,reflect:!1,useDefault:!1,hasChanged:Xe};Symbol.metadata??=Symbol("metadata"),qe.litPropertyMetadata??=new WeakMap;var re=class'),
    # 018
    ('y(n,t=rn){if(t',
     'y(n,t=dn){if(t'),
    # 019
    ('id 0&&Ir(this.',
     'id 0&&ea(this.'),
    # 020
    ('et:i}=$r(this.',
     'et:i}=ta(this.'),
    # 021
    ('t(n)??rn}stati',
     't(n)??dn}stati'),
    # 022
    ('perty(Pe("elem',
     'perty(Te("elem'),
    # 023
    ('let n=Fr(this)',
     'let n=aa(this)'),
    # 024
    ('perty(Pe("fina',
     'perty(Te("fina'),
    # 025
    ('perty(Pe("prop',
     'perty(Te("prop'),
    # 026
    ('r=[...Lr(t),...Wr(t)];f',
     'r=[...na(t),...ra(t)];f'),
    # 027
    ('shift(lt(a))}e',
     'shift(ut(a))}e'),
    # 028
    ('.push(lt(n));r',
     '.push(ut(n));r'),
    # 029
    ('eturn tn(n,thi',
     'eturn ln(n,thi'),
    # 030
    ('erter:Te).toAt',
     'erter:Ae).toAt'),
    # 031
    ('erter:Te;this.',
     'erter:Ae;this.'),
    # 032
    ('nged??qe)(i,t)',
     'nged??Xe)(i,t)'),
    # 033
    ('n){}};te.eleme',
     'n){}};re.eleme'),
    # 034
    ('es=[],te.shado',
     'es=[],re.shado'),
    # 035
    ('pen"},te[Pe("elem',
     'pen"},re[Te("elem'),
    # 036
    ('w Map,te[Pe("fina',
     'w Map,re[Te("fina'),
    # 037
    ('w Map,Vr?.({Re',
     'w Map,oa?.({Re'),
    # 038
    ('ement:te}),(Ye.react',
     'ement:re}),(qe.react'),
    # 039
    (');var ft=globalThis,an=e=>e,Xe=ft.trust',
     ');var vt=globalThis,un=e=>e,Je=vt.trust'),
    # 040
    ('Types,on=Xe?Xe.creat',
     'Types,pn=Je?Je.creat'),
    # 041
    ('oid 0,pn="$lit$",oe=`lit$',
     'oid 0,vn="$lit$",le=`lit$'),
    # 042
    ('2)}$`,mn="?"+oe,Hr=`<${mn}>`,me=document,Ce=()=>me.creat',
     '2)}$`,_n="?"+le,sa=`<${_n}>`,he=document,De=()=>he.creat'),
    # 043
    ('t(""),De=e=>e=',
     't(""),Ne=e=>e='),
    # 044
    ('tion",gt=Array',
     'tion",_t=Array'),
    # 045
    ('Array,Gr=e=>gt(e)||t',
     'Array,la=e=>_t(e)||t'),
    # 046
    ('tion",ct=`[ \t\n',
     'tion",pt=`[ \t\n'),
    # 047
    ('f\\r]`,Ae=/<(?:',
     'f\\r]`,Ce=/<(?:'),
    # 048
    ('$))/g,sn=/-->/g,ln=/>/g,ue=RegEx',
     '$))/g,mn=/-->/g,hn=/>/g,pe=RegEx'),
    # 049
    ('(`>|${ct}(?:([',
     '(`>|${pt}(?:(['),
    # 050
    (']+)(${ct}*=${ct}*(?:[',
     ']+)(${pt}*=${pt}*(?:['),
    # 051
    (',"g"),cn=/\'/g,dn=/"/g,hn=/^(?:',
     ',"g"),fn=/\'/g,gn=/"/g,wn=/^(?:'),
    # 052
    ('e)$/i,bt=e=>(n',
     'e)$/i,wt=e=>(n'),
    # 053
    ('s:t}),u=bt(1),Ji=bt(2),Qi=bt(3),he=Symbo',
     's:t}),c=wt(1),_o=wt(2),wo=wt(3),fe=Symbo'),
    # 054
    ('ing"),un=new W',
     'ing"),bn=new W'),
    # 055
    ('akMap,pe=me.creat',
     'akMap,me=he.creat'),
    # 056
    ('alker(me,129);',
     'alker(he,129);'),
    # 057
    ('ction fn(e,n){if(!gt(e)||!',
     'ction xn(e,n){if(!_t(e)||!'),
    # 058
    ('eturn on!==void 0?on.creat',
     'eturn pn!==void 0?pn.creat'),
    # 059
    ('n}var Br=(e,n)',
     'n}var ca=(e,n)'),
    # 060
    (':"",o=Ae;for(l',
     ':"",o=Ce;for(l'),
    # 061
    ('=e[s],c,d,p=-1,',
     '=e[s],d,u,p=-1,'),
    # 062
    ('dex=v,d=o.exec(l),d!==nul',
     'dex=v,u=o.exec(l),u!==nul'),
    # 063
    ('x,o===Ae?d[1]===',
     'x,o===Ce?u[1]==='),
    # 064
    ('--"?o=sn:d[1]!==',
     '--"?o=mn:u[1]!=='),
    # 065
    ('d 0?o=ln:d[2]!==',
     'd 0?o=hn:u[2]!=='),
    # 066
    ('id 0?(hn.test(d[2])&&',
     'id 0?(wn.test(u[2])&&'),
    # 067
    ('("</"+d[2],"g")),o=ue):d[3]!==',
     '("</"+u[2],"g")),o=pe):u[3]!=='),
    # 068
    ('0&&(o=ue):o===ue?d[0]===',
     '0&&(o=pe):o===pe?u[0]==='),
    # 069
    ('(o=a??Ae,p=-1):d[1]===',
     '(o=a??Ce,p=-1):u[1]==='),
    # 070
    ('Index-d[2].length,c=d[1],o=d[3]===',
     'Index-u[2].length,d=u[1],o=u[3]==='),
    # 071
    ('oid 0?ue:d[3]===\'"\'?dn:cn):o===dn||o===cn?o=ue:o===sn||o===ln?o=Ae:(o=ue,a=voi',
     'oid 0?pe:u[3]===\'"\'?gn:fn):o===gn||o===fn?o=pe:o===mn||o===hn?o=Ce:(o=pe,a=voi'),
    # 072
    ('b=o===ue&&e[s+',
     'b=o===pe&&e[s+'),
    # 073
    ('+=o===Ae?l+Hr:p>=0?',
     '+=o===Ce?l+sa:p>=0?'),
    # 074
    ('.push(c),l.sl',
     '.push(d),l.sl'),
    # 075
    ('(0,p)+pn+l.slice(p)+oe+b):l+oe+(p===',
     '(0,p)+vn+l.slice(p)+le+b):l+le+(p==='),
    # 076
    ('eturn[fn(e,i+(',
     'eturn[xn(e,i+('),
    # 077
    ('arts,[c,d]=Br(n,t);',
     'arts,[d,u]=ca(n,t);'),
    # 078
    ('ement(c,r),pe.curre',
     'ement(d,r),me.curre'),
    # 079
    ('r(;(a=pe.nextN',
     'r(;(a=me.nextN'),
    # 080
    ('sWith(pn)){let v=d[o++],',
     'sWith(vn)){let v=u[o++],'),
    # 081
    ('split(oe),g=/(',
     'split(le),g=/('),
    # 082
    ('=="."?ut:g[1]==="?"?pt:g[1]==="@"?mt:_e}),a.r',
     '=="."?ht:g[1]==="?"?ft:g[1]==="@"?gt:we}),a.r'),
    # 083
    ('sWith(oe)&&(l.',
     'sWith(le)&&(l.'),
    # 084
    ('));if(hn.test(',
     '));if(wn.test('),
    # 085
    ('split(oe),v=p.',
     'split(le),v=p.'),
    # 086
    ('ntent=Xe?Xe.empty',
     'ntent=Je?Je.empty'),
    # 087
    ('(p[b],Ce()),pe.nextN',
     '(p[b],De()),me.nextN'),
    # 088
    ('(p[v],Ce())}}}',
     '(p[v],De())}}}'),
    # 089
    ('ata===mn)l.pus',
     'ata===_n)l.pus'),
    # 090
    ('dexOf(oe,p+1))',
     'dexOf(le,p+1))'),
    # 091
    ('}),p+=oe.lengt',
     '}),p+=le.lengt'),
    # 092
    ('let r=me.creat',
     'let r=he.creat'),
    # 093
    ('ction ve(e,n,t',
     'ction _e(e,n,t'),
    # 094
    ('f(n===he)retur',
     'f(n===fe)retur'),
    # 095
    ('$Cl,i=De(n)?vo',
     '$Cl,i=Ne(n)?vo'),
    # 096
    ('0&&(n=ve(e,a._',
     '0&&(n=_e(e,a._'),
    # 097
    ('n}var dt=class',
     'n}var mt=class'),
    # 098
    ('cope??me).importNode(t,!0);pe.curre',
     'cope??he).importNode(t,!0);me.curre'),
    # 099
    ('let i=pe.nextN',
     'let i=me.nextN'),
    # 100
    ('){let c;l.type===2?c=new Ne(i,i.n',
     '){let d;l.type===2?d=new Ie(i,i.n'),
    # 101
    ('e===1?c=new l',
     'e===1?d=new l'),
    # 102
    ('==6&&(c=new ht(i,thi',
     '==6&&(d=new bt(i,thi'),
    # 103
    ('.push(c),l=r[',
     '.push(d),l=r['),
    # 104
    ('x&&(i=pe.nextN',
     'x&&(i=me.nextN'),
    # 105
    ('eturn pe.curre',
     'eturn me.curre'),
    # 106
    ('tNode=me,a}p(n',
     'tNode=he,a}p(n'),
    # 107
    ('t++}},Ne=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(n,t,r,a){this.type=2,this._$AH=m,this._$AN=void 0,this._$AA=n,this._$AB=t,this._$AM=r,this.options=a,this._$Cv=a?.isConnected??!0}get parentNode(){let n=this._$AA.parentNode,t=this._$AM;return t!==void 0&&n?.nodeType===11&&(n=t.parentNode),n}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(n,t=this){n=ve(this,n,t),De(n)?n=',
     't++}},Ie=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(n,t,r,a){this.type=2,this._$AH=m,this._$AN=void 0,this._$AA=n,this._$AB=t,this._$AM=r,this.options=a,this._$Cv=a?.isConnected??!0}get parentNode(){let n=this._$AA.parentNode,t=this._$AM;return t!==void 0&&n?.nodeType===11&&(n=t.parentNode),n}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(n,t=this){n=_e(this,n,t),Ne(n)?n='),
    # 108
    ('&&n!==he&&this._(n):n._$litType$!==void 0?this.$(n):n.nodeType!==void 0?this.T(n):Gr(n)?this.k(n):this._(n)}O(n){return this._$AA.parentNode.insertBefore(n,this._$AB)}T(n){this._$AH!==n&&(this._$AR(),this._$AH=this.O(n))}_(n){this._$AH!==m&&De(this._$AH)?this._$AA.nextSibling.data=n:this.T(me.createTextNode(n)),this._$AH=n}$(n){let{values:t,_$litType$:r}=n,a=typeof r=="number"?this._$AC(n):(r.el===void 0&&(r.el=Oe.cre',
     '&&n!==fe&&this._(n):n._$litType$!==void 0?this.$(n):n.nodeType!==void 0?this.T(n):la(n)?this.k(n):this._(n)}O(n){return this._$AA.parentNode.insertBefore(n,this._$AB)}T(n){this._$AH!==n&&(this._$AR(),this._$AH=this.O(n))}_(n){this._$AH!==m&&Ne(this._$AH)?this._$AA.nextSibling.data=n:this.T(he.createTextNode(n)),this._$AH=n}$(n){let{values:t,_$litType$:r}=n,a=typeof r=="number"?this._$AC(n):(r.el===void 0&&(r.el=Oe.cre'),
    # 109
    ('ement(fn(r.h,r',
     'ement(xn(r.h,r'),
    # 110
    ('i=new dt(a,thi',
     'i=new mt(a,thi'),
    # 111
    ('let t=un.get(n',
     'let t=bn.get(n'),
    # 112
    ('id 0&&un.set(n',
     'id 0&&bn.set(n'),
    # 113
    ('}k(n){gt(this.',
     '}k(n){_t(this.'),
    # 114
    ('his.O(Ce()),this.O(Ce()),th',
     'his.O(De()),this.O(De()),th'),
    # 115
    ('let r=an(n).ne',
     'let r=un(n).ne'),
    # 116
    ('bling;an(n).re',
     'bling;un(n).re'),
    # 117
    ('n))}},_e=class',
     'n))}},we=class'),
    # 118
    ('d 0)n=ve(this,',
     'd 0)n=_e(this,'),
    # 119
    ('0),o=!De(n)||n',
     '0),o=!Ne(n)||n'),
    # 120
    ('&&n!==he,o&&(t',
     '&&n!==fe,o&&(t'),
    # 121
    ('s=n,l,c;for(n',
     's=n,l,d;for(n'),
    # 122
    ('1;l++)c=ve(this,',
     '1;l++)d=_e(this,'),
    # 123
    (',t,l),c===he&&(c=this.',
     ',t,l),d===fe&&(d=this.'),
    # 124
    (',o||=!De(c)||c!==thi',
     ',o||=!Ne(d)||d!==thi'),
    # 125
    ('AH[l],c===m?n',
     'AH[l],d===m?n'),
    # 126
    ('&(n+=(c??"")+',
     '&(n+=(d??"")+'),
    # 127
    ('AH[l]=c}o&&!a',
     'AH[l]=d}o&&!a'),
    # 128
    ('me,n??"")}},ut=class extends _e{constructor',
     'me,n??"")}},ht=class extends we{constructor'),
    # 129
    ('0:n}},pt=class',
     '0:n}},ft=class'),
    # 130
    ('tends _e{constructor(){super(...arguments),this.type=4}j(n){this.element.toggleAttribute(this.name,!!n&&n!==m)}},mt=class extends _e{constructor(n,t,r,a,i){super(n,t,r,a,i),this.type=5}_$AI(n,t=this){if((n=ve(this,n,t,0)??m)===he)retur',
     'tends we{constructor(){super(...arguments),this.type=4}j(n){this.element.toggleAttribute(this.name,!!n&&n!==m)}},gt=class extends we{constructor(n,t,r,a,i){super(n,t,r,a,i),this.type=5}_$AI(n,t=this){if((n=_e(this,n,t,0)??m)===fe)retur'),
    # 131
    ('(n)}},ht=class',
     '(n)}},bt=class'),
    # 132
    ('AI(n){ve(this,',
     'AI(n){_e(this,'),
    # 133
    ('};var Kr=ft.litHt',
     '};var da=vt.litHt'),
    # 134
    ('pport;Kr?.(Oe,Ne),(ft.litHt',
     'pport;da?.(Oe,Ie),(vt.litHt'),
    # 135
    (');var gn=(e,n,',
     ');var yn=(e,n,'),
    # 136
    ('a=new Ne(n.ins',
     'a=new Ie(n.ins'),
    # 137
    ('efore(Ce(),i),',
     'efore(De(),i),'),
    # 138
    ('};var vt=globalThis,se=class',
     '};var xt=globalThis,ce=class'),
    # 139
    ('tends te{const',
     'tends re{const'),
    # 140
    ('._$Do=gn(t,thi',
     '._$Do=yn(t,thi'),
    # 141
    ('eturn he}};se._$lit',
     'eturn fe}};ce._$lit'),
    # 142
    ('t$=!0,se.final',
     't$=!0,ce.final'),
    # 143
    ('ed=!0,vt.litEl',
     'ed=!0,xt.litEl'),
    # 144
    ('ement:se});var jr=vt.litEl',
     'ement:ce});var ua=xt.litEl'),
    # 145
    ('pport;jr?.({Li',
     'pport;ua?.({Li'),
    # 146
    ('ement:se});(vt.litEl',
     'ement:ce});(xt.litEl'),
    # 147
    (');var bn=e=>(n',
     ');var Sn=e=>(n'),
    # 148
    ('};var zr={attr',
     '};var pa={attr'),
    # 149
    ('0,type:String,converter:Te,reflect:!1,hasChanged:qe},Yr=(e=zr,n,t)=>{let{kind:r,metad',
     '0,type:String,converter:Ae,reflect:!1,hasChanged:Xe},ma=(e=pa,n,t)=>{let{kind:r,metad'),
    # 150
    ('ction Je(e){re',
     'ction Qe(e){re'),
    # 151
    ('ject"?Yr(e,n,t',
     'ject"?ma(e,n,t'),
    # 152
    ('eturn Je({...e',
     'eturn Qe({...e'),
    # 153
    (')}var _t="Ener',
     ')}var yt="Ener'),
    # 154
    ('";var qr=/RECO',
     '";var ha=/RECO'),
    # 155
    ('SED/i,Xr=/DEFE',
     'SED/i,fa=/DEFE'),
    # 156
    ('RED/i,Jr=/^(RE',
     'RED/i,ga=/^(RE'),
    # 157
    ('TION VERIFY)/i;function Ze(e){let{active:n,armed:t',
     'TION VERIFY)/i;function et(e){let{active:n,armed:t'),
    # 158
    ('e":a&&qr.test(',
     'e":a&&ha.test('),
    # 159
    ('n":a&&Xr.test(',
     'n":a&&fa.test('),
    # 160
    ('d":a&&Jr.test(',
     'd":a&&ga.test('),
    # 161
    ('ction vn(e){re',
     'ction En(e){re'),
    # 162
    ('ction wt(e){re',
     'ction St(e){re'),
    # 163
    ('ction _n(e){re',
     'ction kn(e){re'),
    # 164
    ('"}var Qr={unav',
     '"}var ba={unav'),
    # 165
    ('ction wn(e){return Qr[e]}var Zr=/RECO',
     'ction Mn(e){return ba[e]}var va=/RECO'),
    # 166
    ('SED/i,ea=/DEFE',
     'SED/i,_a=/DEFE'),
    # 167
    ('RED/i,ta=/^(RE',
     'RED/i,wa=/^(RE'),
    # 168
    ('NG|STARTING)/i;function et(e){let{active:n,armed:t',
     'NG|STARTING)/i;function tt(e){let{active:n,armed:t'),
    # 169
    ('e":i&&Zr.test(',
     'e":i&&va.test('),
    # 170
    ('n":i&&ea.test(',
     'n":i&&_a.test('),
    # 171
    ('d":i&&ta.test(',
     'd":i&&wa.test('),
    # 172
    ('ction xn(e){re',
     'ction Rn(e){re'),
    # 173
    ('ction tt(e){re',
     'ction nt(e){re'),
    # 174
    ('ction yn(e){re',
     'ction Pn(e){re'),
    # 175
    ('"}var na={unav',
     '"}var xa={unav'),
    # 176
    ('"};function ra(e){return na[e]}function xt(e,n){return',
     '"};function ya(e){return xa[e]}function Et(e,n){return'),
    # 177
    (':e}function yt(e){return e',
     ':e}function kt(e){return e'),
    # 178
    ('cked":ra(e)}var aa=/targ',
     'cked":ya(e)}var Sa=/targ'),
    # 179
    ('ort/i,ia=/Stop',
     'ort/i,Ea=/Stop'),
    # 180
    ('/i;function Sn(e,n){if(e!=',
     '/i;function Tn(e,n){if(e!='),
    # 181
    ('t t=n?aa.exec(',
     't t=n?Sa.exec('),
    # 182
    ('ction En(e,n){',
     'ction An(e,n){'),
    # 183
    ('t t=n?ia.exec(',
     't t=n?Ea.exec('),
    # 184
    ('l}var oa=/OPER',
     'l}var ka=/OPER'),
    # 185
    ('ction kn(e,n){',
     'ction Cn(e,n){'),
    # 186
    ('&!!e&&oa.test(',
     '&!!e&&ka.test('),
    # 187
    (')}var sa=/RECO',
     ')}var Ma=/RECO'),
    # 188
    ('red/i,la=/STAR',
     'red/i,Ra=/STAR'),
    # 189
    ('LED/i,ca=/OPER',
     'LED/i,Pa=/OPER'),
    # 190
    ('RED/i,da=/pres',
     'RED/i,Ta=/pres'),
    # 191
    ('ore/i,ua=/\\bRE',
     'ore/i,Aa=/\\bRE'),
    # 192
    ('D\\b/i,pa=/snap',
     'D\\b/i,Ca=/snap'),
    # 193
    ('ned/i,ma=/REST',
     'ned/i,Da=/REST'),
    # 194
    ('ction Mn(e){le',
     'ction Dn(e){le'),
    # 195
    ('eturn sa.test(',
     'eturn Ma.test('),
    # 196
    ('wn."}:la.test(',
     'wn."}:Ra.test('),
    # 197
    ('re."}:ca.test(n)&&da.test(',
     're."}:Pa.test(n)&&Ta.test('),
    # 198
    ('null}:ua.test(',
     'null}:Aa.test('),
    # 199
    ('null}:pa.test(',
     'null}:Ca.test('),
    # 200
    ('null}:ma.test(',
     'null}:Da.test('),
    # 201
    ('}}var ha=new S',
     '}}var Na=new S'),
    # 202
    ('ction fa(e){re',
     'ction Oa(e){re'),
    # 203
    ('n e!==null&&ha.has(e)}function Ie(e,n){return',
     'n e!==null&&Na.has(e)}function $e(e,n){return'),
    # 204
    ('=="armed")&&fa(n)}function $e(e,n){return',
     '=="armed")&&Oa(n)}function Le(e,n){return'),
    # 205
    ('ction St(e,n){',
     'ction Mt(e,n){'),
    # 206
    ('}}var Rn=["rec',
     '}}var Nn=["rec'),
    # 207
    ('ction Pn(e){let n=Rn.index',
     'ction On(e){let n=Nn.index'),
    # 208
    ('n n<0?Rn.lengt',
     'n n<0?Nn.lengt'),
    # 209
    (':n}function Tn(e,n){return',
     ':n}function In(e,n){return'),
    # 210
    ('e"}function Et(e,n){return Pn(n)<Pn(e)?"dump_to',
     'e"}function Rt(e,n){return On(n)<On(e)?"dump_to'),
    # 211
    ('ction An(e){sw',
     'ction $n(e){sw'),
    # 212
    ('ction Cn(e){sw',
     'ction Ln(e){sw'),
    # 213
    ('l}}function Dn(e){return e',
     'l}}function Wn(e){return e'),
    # 214
    ('ction On(e,n,t',
     'ction Fn(e,n,t'),
    # 215
    ('}`}function kt(e){return e',
     '}`}function Pt(e){return e'),
    # 216
    ('ction Mt(e){re',
     'ction Tt(e){re'),
    # 217
    ('))}function Rt(e){return!!',
     '))}function At(e){return!!'),
    # 218
    ('))}function Pt(e){return e',
     '))}function Ct(e){return e'),
    # 219
    ('!0}function Tt(e,n){return',
     '!0}function Dt(e,n){return'),
    # 220
    (':e}function At(e){return{d',
     ':e}function Nt(e){return{d'),
    # 221
    ('}}}function Ct(e){return{d',
     '}}}function Ot(e){return{d'),
    # 222
    ('ction Nn(e,n){',
     'ction Un(e,n){'),
    # 223
    ('}}}function Dt(e,n){return',
     '}}}function It(e,n){return'),
    # 224
    ('}}}function In(e,n){return',
     '}}}function Vn(e,n){return'),
    # 225
    (')}var ga=/^(\\d',
     ')}var Ia=/^(\\d'),
    # 226
    ('$/;function fe(e){if(!e)re',
     '$/;function ge(e){if(!e)re'),
    # 227
    ('let n=ga.exec(',
     'let n=Ia.exec('),
    # 228
    ('ction $n(e){le',
     'ction Gn(e){le'),
    # 229
    ('`}var ba=["Sun',
     '`}var $a=["Sun'),
    # 230
    ('Sat"],va=["Jan',
     'Sat"],La=["Jan'),
    # 231
    ('ction Ot(e){let n=ba[e.get',
     'ction $t(e){let n=$a[e.get'),
    # 232
    ('e(),r=va[e.get',
     'e(),r=La[e.get'),
    # 233
    ('}`}function Le(e,n){let t=',
     '}`}function We(e,n){let t='),
    # 234
    ('ction ne(e){re',
     'ction ae(e){re'),
    # 235
    ('W`}function ge(e){if(e==nu',
     'W`}function be(e){if(e==nu'),
    # 236
    ('ction we(e){re',
     'ction xe(e){re'),
    # 237
    ('ction re(e){re',
     'ction ie(e){re'),
    # 238
    ('ction B(e,n){',
     'ction K(e,n){'),
    # 239
    ('eturn re(n-e)}',
     'eturn ie(n-e)}'),
    # 240
    ('ction K(e){let n=re(e),t=',
     'ction j(e){let n=ie(e),t='),
    # 241
    ('ction We(e){re',
     'ction Fe(e){re'),
    # 242
    ('0}var Ln=Objec',
     '0}var Hn=Objec'),
    # 243
    ('});function Wn(e){return e',
     '});function Bn(e){return e'),
    # 244
    ('ction Fe(e,n,t',
     'ction Ue(e,n,t'),
    # 245
    ('let r=B(e,t.c',
     'let r=K(e,t.c'),
    # 246
    (':n}function Fn(e,n){for(le',
     ':n}function Kn(e,n){for(le'),
    # 247
    ('=5)if(re(e+t)<',
     '=5)if(ie(e+t)<'),
    # 248
    ('1}var Xo=Objec',
     '1}var bs=Objec'),
    # 249
    ('e:1}),Nt=["MIS',
     'e:1}),Lt=["MIS'),
    # 250
    ('100}),Q={"cha',
     '100}),Z={"cha'),
    # 251
    ('n"]}},xe=Objec',
     'n"]}},ye=Objec'),
    # 252
    ('.keys(Q));function Ue(e,n){',
     '.keys(Z));function Ve(e,n){'),
    # 253
    ('.call(Q,e))re',
     '.call(Z,e))re'),
    # 254
    ('let t=Q[e];if',
     'let t=Z[e];if'),
    # 255
    ('eturn We(n)?{o',
     'eturn Fe(n)?{o'),
    # 256
    ('ction Un(e,n="',
     'ction jn(e,n="'),
    # 257
    (' r of xe){let a=Ue(r,e[r',
     ' r of ye){let a=Ve(r,e[r'),
    # 258
    ('ction _a(e){re',
     'ction Wa(e){re'),
    # 259
    ('ction ae(e,n,t',
     'ction oe(e,n,t'),
    # 260
    (' 0?[]:Q[e].vi',
     ' 0?[]:Z[e].vi'),
    # 261
    ('ction nt(e,n){',
     'ction rt(e,n){'),
    # 262
    ('.call(Q,n.pat',
     '.call(Z,n.pat'),
    # 263
    ('let t=_a(e),r=',
     'let t=Wa(e),r='),
    # 264
    ('ew.");let i=Ue(n.path,n.va',
     'ew.");let i=Ve(n.path,n.va'),
    # 265
    ('s:t,updates:ae(n.path,r,"p',
     's:t,updates:oe(n.path,r,"p'),
    # 266
    ('ue&&(r.proposal=null),{ok:!0,settings:t,updates:ae(n.path,r,"value")}):L(e,i.error)}case"adopt-pro',
     'ue&&(r.proposal=null),{ok:!0,settings:t,updates:oe(n.path,r,"value")}):L(e,i.error)}case"adopt-pro'),
    # 267
    ('_VERIFIED":"PROPOSED",{ok:!0,settings:t,updates:ae(n.path,r,"value")}):L(e,"There is no Intelligen',
     '_VERIFIED":"PROPOSED",{ok:!0,settings:t,updates:oe(n.path,r,"value")}):L(e,"There is no Intelligen'),
    # 268
    (':(r.state="ARMED",a(),{ok:!0,settings:t,updates:ae(n.path,r,"value")});case"disarm":return r.state',
     ':(r.state="ARMED",a(),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"disarm":return r.state'),
    # 269
    ('.state="PROPOSED",a(),{ok:!0,settings:t,updates:ae(n.path,r,"value")});case"begin":return r.extern',
     '.state="PROPOSED",a(),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"begin":return r.extern'),
    # 270
    ('state="EXECUTING",a(),{ok:!0,settings:t,updates:ae(n.path,r,"value")});case"fail":return r.state!=',
     'state="EXECUTING",a(),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"fail":return r.state!='),
    # 271
    ('.state="MISMATCH",a(),{ok:!0,settings:t,updates:ae(n.path,r,"value")});case"readback":{let i=r.obs',
     '.state="MISMATCH",a(),{ok:!0,settings:t,updates:oe(n.path,r,"value")});case"readback":{let i=r.obs'),
    # 272
    ('s:t,updates:ae(n.path,r,r.',
     's:t,updates:oe(n.path,r,r.'),
    # 273
    ('ive"){let i=Ue(n.path,r.ex',
     'ive"){let i=Ve(n.path,r.ex'),
    # 274
    ('k:!0,settings:t,updates:ae(n.path,r,"value")}}defa',
     'k:!0,settings:t,updates:oe(n.path,r,"value")}}defa'),
    # 275
    ('ction Vn(e,n){let t=Nt.lengt',
     'ction zn(e,n){let t=Lt.lengt'),
    # 276
    ('min(t,Nt.index',
     'min(t,Lt.index'),
    # 277
    ('eturn Nt[t]??"',
     'eturn Lt[t]??"'),
    # 278
    ('ction ye(e){if',
     'ction Se(e){if'),
    # 279
    ('(!t||!We(t.sta',
     '(!t||!Fe(t.sta'),
    # 280
    ('Min,i=B(r,a);',
     'Min,i=K(r,a);'),
    # 281
    ('0}}function It(e,n){return',
     '0}}function Wt(e,n){return'),
    # 282
    ('ction Hn(e,n){',
     'ction Yn(e,n){'),
    # 283
    ('t,r)=>It(t,n[r',
     't,r)=>Wt(t,n[r'),
    # 284
    (')}var Ve=1440/5,Gn=e=>e.',
     ')}var Ge=1440/5,qn=e=>e.'),
    # 285
    ('ction wa(e){le',
     'ction Fa(e){le'),
    # 286
    ('t=0;t<Ve;t++){',
     't=0;t<Ge;t++){'),
    # 287
    ('h];if(B(o.sta',
     'h];if(K(o.sta'),
    # 288
    ('in,r)<B(o.sta',
     'in,r)<K(o.sta'),
    # 289
    ('ction q(e,n,t',
     'ction X(e,n,t'),
    # 290
    ('ports:jn(a,a.m',
     'ports:Qn(a,a.m'),
    # 291
    ('r}}function jn(e,n,t){retu',
     'r}}function Qn(e,n,t){retu'),
    # 292
    ('OSED":It(i,r)?',
     'OSED":Wt(i,r)?'),
    # 293
    ('ction Bn(e,n){',
     'ction Xn(e,n){'),
    # 294
    ('ction xa(e){re',
     'ction Ua(e){re'),
    # 295
    ('ction ya(e){if',
     'ction Va(e){if'),
    # 296
    ('";if(!We(e.sta',
     '";if(!Fe(e.sta'),
    # 297
    ('ll}function Sa(e,n){let t=',
     'll}function Ga(e,n){let t='),
    # 298
    ('h;r++)It(e[r],',
     'h;r++)Wt(e[r],'),
    # 299
    ('ction zn(e){le',
     'ction Zn(e){le'),
    # 300
    ('.day??Ln,t=Mat',
     '.day??Hn,t=Mat'),
    # 301
    ('wner)return q(e,"REFUSED"',
     'wner)return X(e,"REFUSED"'),
    # 302
    ('let r=ye(e.bas',
     'let r=Se(e.bas'),
    # 303
    ('r.ok)return q(e,"REFUSED"',
     'r.ok)return X(e,"REFUSED"'),
    # 304
    ('let f=ye(e.obs',
     'let f=Se(e.obs'),
    # 305
    ('f.ok)return q(e,"CONFLICT',
     'f.ok)return X(e,"CONFLICT'),
    # 306
    ('e;if(!Hn(e.obs',
     'e;if(!Yn(e.obs'),
    # 307
    ('let A=Bn(w,e.o',
     'let A=Xn(w,e.o'),
    # 308
    ('ved);return q(e,"CONFLICT',
     'ved);return X(e,"CONFLICT'),
    # 309
    ('of i){let w=ya(f);if(w)return q(e,"REFUSED"',
     'of i){let w=Va(f);if(w)return X(e,"REFUSED"'),
    # 310
    ('th>1)return q(e,"REFUSED"',
     'th>1)return X(e,"REFUSED"'),
    # 311
    ('let f=B(s.sta',
     'let f=K(s.sta'),
    # 312
    ('in),w=B(o.sta',
     'in),w=K(o.sta'),
    # 313
    ('n);if(B(o.sta',
     'n);if(K(o.sta'),
    # 314
    ('nMin||B(s.sta',
     'nMin||K(s.sta'),
    # 315
    ('nMin)return q(e,"REFUSED"',
     'nMin)return X(e,"REFUSED"'),
    # 316
    ('|w<t)return q(e,"REFUSED"',
     '|w<t)return X(e,"REFUSED"'),
    # 317
    ('!1;if(Wn(n)){f',
     '!1;if(Bn(n)){f'),
    # 318
    ('let w=re(f.sta',
     'let w=ie(f.sta'),
    # 319
    ('port"?Fn(f.sta',
     'port"?Kn(f.sta'),
    # 320
    ('if(l)return q(e,"REFUSED"',
     'if(l)return X(e,"REFUSED"'),
    # 321
    (')}let c=wa(e.bas',
     ')}let d=Fa(e.bas'),
    # 322
    ('let w=xa(f);fo',
     'let w=Ua(f);fo'),
    # 323
    (';A+=5)c[(f.st',
     ';A+=5)d[(f.st'),
    # 324
    ('+A)/5%Ve]={...',
     '+A)/5%Ge]={...'),
    # 325
    ('}}let d=[];fo',
     '}}let u=[];fo'),
    # 326
    ('f=0;f<Ve;f++){let w=c[(f+Ve-1)%Ve];Gn(w)!==Gn(c[f])&&d.push(f*5)}d.lengt',
     'f=0;f<Ge;f++){let w=d[(f+Ge-1)%Ge];qn(w)!==qn(d[f])&&u.push(f*5)}u.lengt'),
    # 327
    ('===0&&d.push(',
     '===0&&u.push('),
    # 328
    ('let p=d.lengt',
     'let p=u.lengt'),
    # 329
    ('eturn q(e,"IN',
     'eturn X(e,"IN'),
    # 330
    (' at "+d.map(f=>K(f)).j',
     ' at "+u.map(f=>j(f)).j'),
    # 331
    ('rvals:Kn(i,n)}',
     'rvals:Jn(i,n)}'),
    # 332
    ('w Set(d);for(',
     'w Set(u);for('),
    # 333
    ('e){if(d.lengt',
     'e){if(u.lengt'),
    # 334
    ('in)||(d.push(',
     'in)||(u.push('),
    # 335
    (')}for(d.sort(',
     ')}for(u.sort('),
    # 336
    ('>f-w);d.lengt',
     '>f-w);u.lengt'),
    # 337
    ('$=0;$<d.lengt',
     '$=0;$<u.lengt'),
    # 338
    ('let T=B(d[$],d[($+1)%d.lengt',
     'let T=K(u[$],u[($+1)%u.lengt'),
    # 339
    ('let A=re(d[f]+Ma',
     'let A=ie(u[f]+Ma'),
    # 340
    ('5)*5);d.push(A),d.sort(',
     '5)*5);u.push(A),u.sort('),
    # 341
    (' b=f=>c[f/5],g=d.map(f',
     ' b=f=>d[f/5],g=u.map(f'),
    # 342
    ('let A=B(f,w)|',
     'let A=K(f,w)|'),
    # 343
    ('t T=b(re(f+$))',
     't T=b(ie(f+$))'),
    # 344
    ('s]),A=Sa(w,e.b',
     's]),A=Ga(w,e.b'),
    # 345
    (')}),P=ye(x);if',
     ')}),P=Se(x);if'),
    # 346
    ('P.ok)return q(e,"REFUSED"',
     'P.ok)return X(e,"REFUSED"'),
    # 347
    ('let W=Hn(x,e.b',
     'let W=Yn(x,e.b'),
    # 348
    ('ports:jn(x,D,e',
     'ports:Qn(x,D,e'),
    # 349
    ('edits:Bn(e.obs',
     'edits:Xn(e.obs'),
    # 350
    ('rvals:Kn(i,n),',
     'rvals:Jn(i,n),'),
    # 351
    ('1}}function Kn(e,n){return',
     '1}}function Jn(e,n){return'),
    # 352
    ('edMin:Fe(t.sta',
     'edMin:Ue(t.sta'),
    # 353
    (')}var le=["hol',
     ')}var de=["hol'),
    # 354
    ('ction Yn(e,n,t',
     'ction er(e,n,t'),
    # 355
    ('){if(!le.inclu',
     '){if(!de.inclu'),
    # 356
    (':""}},ce=Objec',
     ':""}},ue=Objec'),
    # 357
    ('max}),X=Objec',
     'max}),J=Objec'),
    # 358
    ('ut"}),Ea=[{key',
     'ut"}),Ha=[{key'),
    # 359
    ('ction Z(e){if',
     'ction ee(e){if'),
    # 360
    ('ction qn(e,n){',
     'ction tr(e,n){'),
    # 361
    ('eturn K(n);le',
     'eturn j(n);le'),
    # 362
    ('"min"?Z(n):n+',
     '"min"?ee(n):n+'),
    # 363
    ('ction ka(e,n,t',
     'ction Ba(e,n,t'),
    # 364
    ('ast "+qn(e,r.m',
     'ast "+tr(e,r.m'),
    # 365
    ('ost "+qn(e,r.m',
     'ost "+tr(e,r.m'),
    # 366
    ('ction $t(e,n={',
     'ction Ft(e,n={'),
    # 367
    ('r(let d of Ea){let p=ka(d,e[d.key],',
     'r(let u of Ha){let p=Ba(u,e[u.key],'),
    # 368
    ('l&&(a[d.key]=',
     'l&&(a[u.key]='),
    # 369
    ('in,o=(d,p,v)=',
     'in,o=(u,p,v)='),
    # 370
    ('p<i&&t.push(d+" default i',
     'p<i&&t.push(u+" default i'),
    # 371
    ('p>v&&t.push(d+" default i',
     'p>v&&t.push(u+" default i'),
    # 372
    ('){let d=[];re',
     '){let u=[];re'),
    # 373
    ('==!0&&d.push(',
     '==!0&&u.push('),
    # 374
    ('ength>d.length&&d.push(',
     'ength>u.length&&u.push('),
    # 375
    ('codes:d}}retu',
     'codes:u}}retu'),
    # 376
    ('ction Ma(e){re',
     'ction Ka(e){re'),
    # 377
    ('ction Xn(e,n,t',
     'ction nr(e,n,t'),
    # 378
    ('};if(!Ma(t))re',
     '};if(!Ka(t))re'),
    # 379
    ('let r=B(e,n),',
     'let r=K(e,n),'),
    # 380
    ('0:r,i=Fe(e,a,t',
     '0:r,i=Ue(e,a,t'),
    # 381
    ('"}}function Ra(e,n){let t=',
     '"}}function ja(e,n){let t='),
    # 382
    ('let r=Xn(n.now',
     'let r=nr(n.now'),
    # 383
    ('}}var Pa=[30,6',
     '}}var za=[30,6'),
    # 384
    ('ction Jn(e,n,t',
     'ction rr(e,n,t'),
    # 385
    (' s of Pa)s>=n.',
     ' s of za)s>=n.'),
    # 386
    ('label:Z(s),ex',
     'label:ee(s),ex'),
    # 387
    ('let s=Xn(t.now',
     'let s=nr(t.now'),
    # 388
    ('til "+K(n.ski',
     'til "+j(n.ski'),
    # 389
    ('))}function Qn(e,n,t,r,a){',
     '))}function ar(e,n,t,r,a){'),
    # 390
    ('g;if(!le.inclu',
     'g;if(!de.inclu'),
    # 391
    ('let o=Yn(e,n,t,Ra(i,a.c',
     'let o=er(e,n,t,ja(i,a.c'),
    # 392
    ('|!(s<=ce[e])?{',
     '|!(s<=ue[e])?{'),
    # 393
    (' of "+Z(ce[e])+"',
     ' of "+ee(ue[e])+"'),
    # 394
    ('o}var Ta=[{key',
     'o}var Ya=[{key'),
    # 395
    ('e."}],Zn=Objec',
     'e."}],ir=Objec'),
    # 396
    ('reeze(Ta.map(e',
     'reeze(Ya.map(e'),
    # 397
    (');var Aa=["HIG',
     ');var qa=["HIG'),
    # 398
    ('ction rt(e){re',
     'ction at(e){re'),
    # 399
    ('ction Lt(e,n){',
     'ction Ut(e,n){'),
    # 400
    ('eturn rt("No I',
     'eturn at("No I'),
    # 401
    ('=null?rt("Inte',
     '=null?at("Inte'),
    # 402
    ('||t<0?rt("Inte',
     '||t<0?at("Inte'),
    # 403
    ('}}var Ca=["cha',
     '}}var Xa=["cha'),
    # 404
    ('ction er(e){le',
     'ction or(e){le'),
    # 405
    ('ing"&&Aa.inclu',
     'ing"&&qa.inclu'),
    # 406
    ('value:re(b+r.f',
     'value:ie(b+r.f'),
    # 407
    ('state:Vn(t,Ca),orig',
     'state:zn(t,Xa),orig'),
    # 408
    ('lse s=rt(r&&r.',
     'lse s=at(r&&r.'),
    # 409
    (');let c=t.fie',
     ');let d=t.fie'),
    # 410
    ('Pct"],d={known:!0,value:c.value,state:c.state',
     'Pct"],u={known:!0,value:d.value,state:d.state'),
    # 411
    ('rve "+c.value',
     'rve "+d.value'),
    # 412
    (' % ("+c.sourc',
     ' % ("+d.sourc'),
    # 413
    ('+", "+c.state',
     '+", "+d.state'),
    # 414
    (',{importKwh:Lt(n,"expected',
     ',{importKwh:Ut(n,"expected'),
    # 415
    ('),exportKwh:Lt(n,"expected',
     '),exportKwh:Ut(n,"expected'),
    # 416
    ('arKwh:Lt(n,"ex',
     'arKwh:Ut(n,"ex'),
    # 417
    ('vePct:d,confi',
     'vePct:u,confi'),
    # 418
    ('}}var Da=60,vs=Objec',
     '}}var Ja=60,Fs=Objec'),
    # 419
    (':15}),Oa="max_',
     ':15}),Qa="max_'),
    # 420
    ('tive",_s=Objec',
     'tive",Us=Objec'),
    # 421
    ('{name:Oa,kind:',
     '{name:Qa,kind:'),
    # 422
    (');var ws=Objec',
     ');var Vs=Objec'),
    # 423
    (');var Na=Objec',
     ');var Za=Objec'),
    # 424
    ('t:1}),xs=Objec',
     't:1}),Gs=Objec'),
    # 425
    ('1.1}),Ia=Objec',
     '1.1}),ei=Objec'),
    # 426
    ('ED"}),tr={step',
     'ED"}),sr={step'),
    # 427
    ('ction $a(){let',
     'ction ti(){let'),
    # 428
    ('n={...Na,...Ia,targe',
     'n={...Za,...ei,targe'),
    # 429
    ('erMin:Da,gridI',
     'erMin:Ja,gridI'),
    # 430
    ('.keys(tr)){let r=tr[t];e[',
     '.keys(sr)){let r=sr[t];e['),
    # 431
    (')}var ys=$a(),Ss=2*1440;var La=Objec',
     ')}var Hs=ti(),Bs=2*1440;var ni=Objec'),
    # 432
    ('ed"}),Wa=6,Fa=/^[+-',
     'ed"}),ri=6,ai=/^[+-'),
    # 433
    ('+)?$/,Ua=/^(\\d',
     '+)?$/,ii=/^(\\d'),
    # 434
    ('2})$/,Va=/^\\d{',
     '2})$/,oi=/^\\d{'),
    # 435
    ('ction G(e,n){',
     'ction B(e,n){'),
    # 436
    ('(e,n){let t=G(e,n);if(t==',
     '(e,n){let t=B(e,n);if(t=='),
    # 437
    (');if(!Fa.test(',
     ');if(!ai.test('),
    # 438
    ('l}var j=(e,n)=>G(e,n)=',
     'l}var z=(e,n)=>B(e,n)='),
    # 439
    ('ction Ha(e){if',
     'ction si(e){if'),
    # 440
    ('let n=Ua.exec(',
     'let n=ii.exec('),
    # 441
    ('ction nr(e){if',
     'ction lr(e){if'),
    # 442
    ('let n=Va.exec(',
     'let n=oi.exec('),
    # 443
    ('+r}function Ga(e,n){let t=',
     '+r}function li(e,n){let t='),
    # 444
    ('ction Ba(e){re',
     'ction ci(e){re'),
    # 445
    ('`}}function Wt(e,n){let t=',
     '`}}function Vt(e,n){let t='),
    # 446
    ('ction rr(e){re',
     'ction cr(e){re'),
    # 447
    ('ction Ka(e,n){',
     'ction di(e,n){'),
    # 448
    ('l}),r=G(e,n.s',
     'l}),r=B(e,n.s'),
    # 449
    ('");if(j(e,n.p',
     '");if(z(e,n.p'),
    # 450
    ('");if(G(e,n.f',
     '");if(B(e,n.f'),
    # 451
    ('get,i=Wt(e,a).',
     'get,i=Vt(e,a).'),
    # 452
    (':{},s=Wt(e,a).',
     ':{},s=Vt(e,a).'),
    # 453
    (',l=[],c=M(e,a),d=o.binding_constraint;c!==nul',
     ',l=[],d=M(e,a),u=o.binding_constraint;d!==nul'),
    # 454
    ('advice "+c+" %"+(typeof d=="string"?" (limited by "+d.toLow',
     'advice "+d+" %"+(typeof u=="string"?" (limited by "+u.toLow'),
    # 455
    ('let p=rr(o.net',
     'let p=cr(o.net'),
    # 456
    ('let v=Wt(e,a).',
     'let v=Vt(e,a).'),
    # 457
    ('rtKwh:rr(o.gri',
     'rtKwh:cr(o.gri'),
    # 458
    ('etPct:c}}function ja(e,n){',
     'etPct:d}}function ui(e,n){'),
    # 459
    ('=1;i<=Wa;i++){let o=Ga(n,i),s=Ha(G(e,o.t',
     '=1;i<=ri;i++){let o=li(n,i),s=si(B(e,o.t'),
    # 460
    ('ower),c=M(e,o.soc),d=G(e,o.c',
     'ower),d=M(e,o.soc),u=B(e,o.c'),
    # 461
    ('wer"),c===nul',
     'wer"),d===nul'),
    # 462
    ('SOC"),d!=="Grid"&&d!=="No',
     'SOC"),u!=="Grid"&&u!=="No'),
    # 463
    ('etSoc:c,source:d})}if(',
     'etSoc:d,source:u})}if('),
    # 464
    ('let a=ye(t);re',
     'let a=Se(t);re'),
    # 465
    ('}}var Se=0,Ee=100;function za(e,n){if(!n)return{known:!1,value:null,reason:"No backup reserve entity is configured (plan.reserve)."};if(e[n]===void 0)return{known:!1,value:null,reason:"The backup reserve entity was not found, so the reserve now is not known."};let t=G(e,n);if(t===null)return{known:!1,value:null,reason:"The backup reserve cannot be read."};let r=M(e,n);return r===null?{known:!1,value:null,reason:"The backup reserve ("+t.trim().slice(0,24)+") is not a number, so it is not used."}:r<Se||r>Ee?{know',
     '}}var Ee=0,ke=100;function pi(e,n){if(!n)return{known:!1,value:null,reason:"No backup reserve entity is configured (plan.reserve)."};if(e[n]===void 0)return{known:!1,value:null,reason:"The backup reserve entity was not found, so the reserve now is not known."};let t=B(e,n);if(t===null)return{known:!1,value:null,reason:"The backup reserve cannot be read."};let r=M(e,n);return r===null?{known:!1,value:null,reason:"The backup reserve ("+t.trim().slice(0,24)+") is not a number, so it is not used."}:r<Ee||r>ke?{know'),
    # 466
    ('e from "+Se+" to "+Ee+", so i',
     'e from "+Ee+" to "+ke+", so i'),
    # 467
    ('ction ie(e,n,t',
     'ction se(e,n,t'),
    # 468
    ('let a=Ue(e,n);',
     'let a=Ve(e,n);'),
    # 469
    ('ction ar(e,n){',
     'ction dr(e,n){'),
    # 470
    ('l={...La,...t.',
     'l={...ni,...t.'),
    # 471
    ('??{}},c=Ka(n,l),d=s?ja(n,s):',
     '??{}},d=di(n,l),u=s?ui(n,s):'),
    # 472
    ('."},p=d.table',
     '."},p=u.table'),
    # 473
    (' k of xe)g[k]=',
     ' k of ye)g[k]='),
    # 474
    ('t E=a?nr(G(n,a.s',
     't E=a?lr(B(n,a.s'),
    # 475
    ('erW"]=ie("char',
     'erW"]=se("char'),
    # 476
    ('wStartMin"]=ie("charge.win',
     'wStartMin"]=se("charge.win'),
    # 477
    ('dowEndMin"]=ie("charge.win',
     'dowEndMin"]=se("charge.win'),
    # 478
    ('Soc"]=ie("char',
     'Soc"]=se("char'),
    # 479
    ('t D=i?j(n,i.a',
     't D=i?z(n,i.a'),
    # 480
    ('l,A=o?nr(G(n,o.s',
     'l,A=o?lr(B(n,o.s'),
    # 481
    ('erW"]=ie("expo',
     'erW"]=se("expo'),
    # 482
    ('Soc"]=ie("expo',
     'Soc"]=se("expo'),
    # 483
    ('.startMin"]=ie("export.sta',
     '.startMin"]=se("export.sta'),
    # 484
    ('rationMin"]=ie("export.dur',
     'rationMin"]=se("export.dur'),
    # 485
    ('let T=za(n,t.r',
     'let T=pi(n,t.r'),
    # 486
    ('known?ie("rese',
     'known?se("rese'),
    # 487
    ('};let ke={};fo',
     '};let Me={};fo'),
    # 488
    (' k of xe)ke[k]=g[',
     ' k of ye)Me[k]=g['),
    # 489
    ('value:Q[k].min;let J=Un(ke,"owner"),Kt=a?j(n,a.a',
     'value:Z[k].min;let Q=jn(Me,"owner"),Jt=a?z(n,a.a'),
    # 490
    ('d):!1,it=r?j(n,r.a',
     'd):!1,lt=r?z(n,r.a'),
    # 491
    ('e):!1,jt=o?j(n,o.a',
     'e):!1,Qt=o?z(n,o.a'),
    # 492
    ('d):!1,Tr=["cha',
     'd):!1,Yr=["cha'),
    # 493
    ('Min"],Ar=["exp',
     'Min"],qr=["exp'),
    # 494
    ('Min"],ot=(k,O)=>{let F=nt(J,{type:O,path:k});F.ok&&(J=F.settings)},zt=(k,O,F)=>{for(let N of k)g[N].value!==null&&(F?(ot(N,"arm"),ot(N,"begin")):O&&ot(N,"arm"))};zt(Tr,Kt,it),zt(Ar,jt,D);for(let k of xe){let O=g[k];if(O.value',
     'Min"],ct=(k,N)=>{let F=rt(Q,{type:N,path:k});F.ok&&(Q=F.settings)},Zt=(k,N,F)=>{for(let O of k)g[O].value!==null&&(F?(ct(O,"arm"),ct(O,"begin")):N&&ct(O,"arm"))};Zt(Yr,Jt,lt),Zt(qr,Qt,D);for(let k of ye){let N=g[k];if(N.value'),
    # 495
    ('null||O.obser',
     'null||N.obser'),
    # 496
    ('tinue;let F=nt(J,{type:"read',
     'tinue;let F=rt(Q,{type:"read'),
    # 497
    ('erved:O.obser',
     'erved:N.obser'),
    # 498
    ('ed});F.ok&&(J=F.settings)}let Yt=null;if(c.chargeTarge',
     'ed});F.ok&&(Q=F.settings)}let en=null;if(d.chargeTarge'),
    # 499
    ('null&&c.charg',
     'null&&d.charg'),
    # 500
    ('let k=nt(J,{type',
     'let k=rt(Q,{type'),
    # 501
    ('value:c.charg',
     'value:d.charg'),
    # 502
    ('.ok&&(J=k.settings,Yt=J.field',
     '.ok&&(Q=k.settings,en=Q.field'),
    # 503
    (')}let qt=xe.map(k',
     ')}let tn=ye.map(k'),
    # 504
    ('>{let O=g[k],F=J.fields[k],N=Q[k];re',
     '>{let N=g[k],F=Q.fields[k],O=Z[k];re'),
    # 505
    ('Pct"&&O.value===null&&T.known&&T.value!==null?{path:k,label:N.label,unit:N.unit,',
     'Pct"&&N.value===null&&T.known&&T.value!==null?{path:k,label:O.label,unit:O.unit,'),
    # 506
    ('rom "+N.min+" to "+N.max+"',
     'rom "+O.min+" to "+O.max+"'),
    # 507
    ('e from "+Se+" to "+Ee+" %."}:{',
     'e from "+Ee+" to "+ke+" %."}:{'),
    # 508
    ('label:N.label,unit:N.unit,known:O.value!==null,...O.value===null?{reason:O.reason}:{},value:F.value,state:F.state,source:F.source,observed:F.observed,proposal:k==="charge.targetSoc"?Yt:null}}),Ke=[],Xt=null;',
     'label:O.label,unit:O.unit,known:N.value!==null,...N.value===null?{reason:N.reason}:{},value:F.value,state:F.state,source:F.source,observed:F.observed,proposal:k==="charge.targetSoc"?en:null}}),je=[],nn=null;'),
    # 509
    (' k=[],O=ee=>g[ee].value;if(Kt||it){let ee=O("char',
     ' k=[],N=te=>g[te].value;if(Jt||lt){let te=N("char'),
    # 510
    ('Min"),Me=O("char',
     'Min"),Re=N("char'),
    # 511
    ('erW"),be=O("char',
     'erW"),ve=N("char'),
    # 512
    ('Soc");ee===nul',
     'Soc");te===nul'),
    # 513
    ('null||Me===null||be===null?Ke.push("The armed charge could not be placed in the table: "+(be===null?"its target SOC is unknown.":"its start, duration or power is unreadable.")):k.push({action:"charge",startMin:ee,durat',
     'null||Re===null||ve===null?je.push("The armed charge could not be placed in the table: "+(ve===null?"its target SOC is unknown.":"its start, duration or power is unreadable.")):k.push({action:"charge",startMin:te,durat'),
    # 514
    ('etSoc:be,powerW:Me})}if(jt||D){let ee=O("expo',
     'etSoc:ve,powerW:Re})}if(Qt||D){let te=N("expo'),
    # 515
    ('Min"),Me=O("expo',
     'Min"),Re=N("expo'),
    # 516
    ('erW"),be=O("expo',
     'erW"),ve=N("expo'),
    # 517
    ('Soc"),Qt=O("expo',
     'Soc"),an=N("expo'),
    # 518
    ('Min");ee===null||Me===null||be===null||Qt===null?Ke.push(',
     'Min");te===null||Re===null||ve===null||an===null?je.push('),
    # 519
    ('t",startMin:ee,durationMin:Qt,targetSoc:be,powerW:Me})}let F=null,N=s?Ba(s):null;N&&(j(n,N.fpActive)||j(n,N.fpOp)||j(n,N.fpSnapshot))||it||r&&(j(n,r.operati',
     't",startMin:te,durationMin:an,targetSoc:ve,powerW:Re})}let F=null,O=s?ci(s):null;O&&(z(n,O.fpActive)||z(n,O.fpOp)||z(n,O.fpSnapshot))||lt||r&&(z(n,r.operati'),
    # 520
    ('ess)||j(n,r.s',
     'ess)||z(n,r.s'),
    # 521
    ('wer":(N&&(j(n,N.dgActive)||j(n,N.dgOp)||j(n,N.dgSna',
     'wer":(O&&(z(n,O.dgActive)||z(n,O.dgOp)||z(n,O.dgSna'),
    # 522
    ('||i&&(j(n,i.o',
     '||i&&(z(n,i.o'),
    # 523
    ('ess)||j(n,i.s',
     'ess)||z(n,i.s'),
    # 524
    (');let Jt=t.con',
     ');let rn=t.con'),
    # 525
    ('_lock?G(n,t.c',
     '_lock?B(n,t.c'),
    # 526
    ('":!1;!Jt&&k.some(ee=>ee.actio',
     '":!1;!rn&&k.some(te=>te.actio'),
    # 527
    ('rt")&&Ke.push(',
     'rt")&&je.push('),
    # 528
    ('e)."),Xt=zn({base',
     'e)."),nn=Zn({base'),
    # 529
    ('cked:!Jt})}let Cr=Ya(er({advice:c.advic',
     'cked:!rn})}let Xr=mi(or({advice:d.advic'),
    # 530
    ('tings:J}),qt,c);retu',
     'tings:Q}),tn,d);retu'),
    # 531
    ('tings:J,fields:qt,tomorrow:Cr,tou:{',
     'tings:Q,fields:tn,tomorrow:Xr,tou:{'),
    # 532
    ('eason:d.reaso',
     'eason:u.reaso'),
    # 533
    ('mpile:Xt,notes:Ke},over',
     'mpile:nn,notes:je},over'),
    # 534
    ('lable:c.avail',
     'lable:d.avail'),
    # 535
    ('eNote:c.note,',
     'eNote:d.note,'),
    # 536
    ('ction Ya(e,n,t',
     'ction mi(e,n,t'),
    # 537
    ('let r=c=>n.find',
     'let r=d=>n.find(u=>u.path===d)?.known===!0,a=n.find'),
    # 538
    ('ath===c)?.known===!0,a=n.find(c=>c.path==="reserve.backupPct"),i=a!==void 0&&a.known&&a.note!==void 0,o=e.why.filter(c=>c.origin!=="settings"?!0:c.text.startsWith("Charge target ")?r("charge.targetSoc"):c.text.startsWith("Export stops at ")?r("export.stopSoc"):c.text.startsWith("Backup reserve ")?r("reserve.backupPct"):!0).map(c=>c.origin==="settings"&&c.text.startsWith("Backup reserve ")&&i?{...c,text:',
     'ath==="reserve.backupPct"),i=a!==void 0&&a.known&&a.note!==void 0,o=e.why.filter(d=>d.origin!=="settings"?!0:d.text.startsWith("Charge target ")?r("charge.targetSoc"):d.text.startsWith("Export stops at ")?r("export.stopSoc"):d.text.startsWith("Backup reserve ")?r("reserve.backupPct"):!0).map(d=>d.origin==="settings"&&d.text.startsWith("Backup reserve ")&&i?{...d,text:'),
    # 539
    ('k)."}:c);r("c',
     'k)."}:d);r("c'),
    # 540
    ('let s=c=>!c.known',
     'let s=d=>!d.known'),
    # 541
    ('e?{...c,reaso',
     'e?{...d,reaso'),
    # 542
    ('note}:c,l=e.r',
     'note}:d,l=e.r'),
    # 543
    ('ason:n.find(c=>c.path==="res',
     'ason:n.find(d=>d.path==="res'),
    # 544
    ('och"},qa=/^(\\d',
     'och"},hi=/^(\\d'),
    # 545
    ('))?$/,Xa=/^(\\d',
     '))?$/,fi=/^(\\d'),
    # 546
    ('ction Ja(e){if',
     'ction gi(e){if'),
    # 547
    ('let n=qa.exec(',
     'let n=hi.exec('),
    # 548
    ('ction Qa(e,n){let t=G(e,n);',
     'ction bi(e,n){let t=B(e,n);'),
    # 549
    ('ction ir(e,n,t',
     'ction ur(e,n,t'),
    # 550
    ('let r=G(e,n);',
     'let r=B(e,n);'),
    # 551
    ('let a=Xa.exec(',
     'let a=fi.exec('),
    # 552
    ('}}var or=4102444800,Za="Held',
     '}}var pr=4102444800,vi="Held'),
    # 553
    ('two.",ei="A re',
     'two.",_i="A re'),
    # 554
    (' it.",ti="This',
     ' it.",wi="This'),
    # 555
    ('ction ni(e){le',
     'ction xi(e){le'),
    # 556
    ('/153),c=s-Mat',
     '/153),d=s-Mat'),
    # 557
    ('/5)+1,d=l<10?',
     '/5)+1,u=l<10?'),
    # 558
    ('*400+(d<=2?1:',
     '*400+(u<=2?1:'),
    # 559
    ('"-"+v(d)+"-"+v(c)+" "+',
     '"-"+v(u)+"-"+v(d)+" "+'),
    # 560
    ('ction ri(e,n,t',
     'ction yi(e,n,t'),
    # 561
    ('<0||r>or)retur',
     '<0||r>pr)retur'),
    # 562
    ('and "+or+" sec',
     'and "+pr+" sec'),
    # 563
    (',text:ni(a)+" ',
     ',text:xi(a)+" '),
    # 564
    ('ction ai(e,n,t',
     'ction Si(e,n,t'),
    # 565
    ('ction ii(e,n,t',
     'ction Ei(e,n,t'),
    # 566
    (' o of le){let s=X[o],l=',
     ' o of de){let s=J[o],l='),
    # 567
    ('art"],c=V[o+"',
     'art"],d=V[o+"'),
    # 568
    ('res"],d=V[o+"',
     'res"],u=V[o+"'),
    # 569
    ('h"],p=ir(e,c,s+" e',
     'h"],p=ur(e,d,s+" e'),
    # 570
    ('y"),v=ri(e,d,s);p.',
     'y"),v=yi(e,u,s);p.'),
    # 571
    ('let b=ai(p,v,n',
     'let b=Si(p,v,n'),
    # 572
    ('Min,R=ir(e,l,s',
     'Min,R=ur(e,l,s'),
    # 573
    (' if(x>ce[o])t.',
     ' if(x>ue[o])t.'),
    # 574
    ('poch"?Za:""})}',
     'poch"?vi:""})}'),
    # 575
    ('tive"?ti:b.rea',
     'tive"?wi:b.rea'),
    # 576
    ('able"?ei:"",ep',
     'able"?_i:"",ep'),
    # 577
    ('ction oi(e){le',
     'ction ki(e){le'),
    # 578
    ('"}}function si(e,n,t,r=nul',
     '"}}function Mi(e,n,t,r=nul'),
    # 579
    ('let o=Qa(e,V.c',
     'let o=bi(e,V.c'),
    # 580
    ('ilMin:Ja(G(e,V.s',
     'ilMin:gi(B(e,V.s'),
    # 581
    ('e)},l=$t(s,{cu',
     'e)},l=Ft(s,{cu'),
    # 582
    ('t:t}),c=$t(s),d=[],{r',
     't:t}),d=Ft(s),u=[],{r'),
    # 583
    ('ds:v}=ii(e,n,d),b=v.',
     'ds:v}=Ei(e,n,u),b=v.'),
    # 584
    ('olicy:c,socPc',
     'olicy:d,socPc'),
    # 585
    ('ision:oi(e),ac',
     'ision:ki(e),ac'),
    # 586
    ('blems:d,nowMi',
     'blems:u,nowMi'),
    # 587
    ('ction sr(e,n,t',
     'ction mr(e,n,t'),
    # 588
    ('let r=ar(e,n),',
     'let r=dr(e,n),'),
    # 589
    ('ull,s=si(n,t,a',
     'ull,s=Mi(n,t,a'),
    # 590
    ('}}var Ge=Objec',
     '}}var Be=Objec'),
    # 591
    ('."}}),li="SHAD',
     '."}}),Ri="SHAD'),
    # 592
    ('ing.",ci="Quic',
     'ing.",Pi="Quic'),
    # 593
    ('yet.",di="Quic',
     'yet.",Ti="Quic'),
    # 594
    ('ive.",ui="Stat',
     'ive.",Ai="Stat'),
    # 595
    ('ion.",pi="This',
     'ion.",Ci="This'),
    # 596
    ('.";function Vt(e,n){return',
     '.";function Bt(e,n){return'),
    # 597
    ('ction Ht(e,n){',
     'ction Kt(e,n){'),
    # 598
    (' in "+Z(e.end',
     ' in "+ee(e.end'),
    # 599
    ('"}var mi={HIGH',
     '"}var Di={HIGH'),
    # 600
    ('nce"},Ft=e=>e.',
     'nce"},Gt=e=>e.'),
    # 601
    ('h";function Ut(e){return Ge[e]}function lr(e){return`${K(e.startMin)',
     'h";function Ht(e){return Be[e]}function hr(e){return`${j(e.startMin)'),
    # 602
    ('`}var hi=e=>"t',
     '`}var Ni=e=>"t'),
    # 603
    ('me"in Q[e.pat',
     'me"in Z[e.pat'),
    # 604
    ('ction cr(e,n){',
     'ction fr(e,n){'),
    # 605
    ('eturn hi(e)?K(n):e.',
     'eturn Ni(e)?j(n):e.'),
    # 606
    ('ction fi(e){if',
     'ction Oi(e){if'),
    # 607
    ('able.",chip:Ge.UNKNOWN,rem',
     'able.",chip:Be.UNKNOWN,rem'),
    # 608
    (',t=r=>cr(e,r);',
     ',t=r=>fr(e,r);'),
    # 609
    (',text:cr(e,e.v',
     ',text:fr(e,e.v'),
    # 610
    (',chip:Ut(e.sta',
     ',chip:Ht(e.sta'),
    # 611
    ('ction gi(e){le',
     'ction Ii(e){le'),
    # 612
    ('art ${K(n.sta',
     'art ${j(n.sta'),
    # 613
    ('ed, ${K(t.sta',
     'ed, ${j(t.sta'),
    # 614
    ('l}var bi={"nat',
     'l}var $i={"nat'),
    # 615
    ('lan"},vi={OK:"',
     'lan"},Li={OK:"'),
    # 616
    ('ction _i(e){le',
     'ction Wi(e){le'),
    # 617
    ('>{let c=t.slo',
     '>{let d=t.slo'),
    # 618
    ('ngth],d=s.sta',
     'ngth],u=s.sta'),
    # 619
    ('ATCH"?gi(s):nu',
     'ATCH"?Ii(s):nu'),
    # 620
    ('xt:`${K(s.in',
     'xt:`${j(s.intended.startMin)} to ${j(d.intended.startMin)}`,spanMin:K(s.in'),
    # 621
    ('artMin)} to ${K(c.intended.startMin)}`,spanMin:B(s.intended.startMin,c.inten',
     'artMin,d.inten'),
    # 622
    ('dText:lr(s.int',
     'dText:hr(s.int'),
    # 623
    ('erved?lr(s.obs',
     'erved?hr(s.obs'),
    # 624
    ('nText:bi[s.ori',
     'nText:$i[s.ori'),
    # 625
    (',chip:Ge[p],mi',
     ',chip:Be[p],mi'),
    # 626
    ('match:d}}),a=',
     'match:u}}),a='),
    # 627
    ('sText:vi[t.sta',
     'sText:Li[t.sta'),
    # 628
    ('}}var wi={hold',
     '}}var Fi={hold'),
    # 629
    ('ction xi(){let',
     'ction Ui(){let'),
    # 630
    ('lMin"?K(r):t=',
     'lMin"?j(r):t='),
    # 631
    ('r} %`:Z(r),n=',
     'r} %`:ee(r),n='),
    # 632
    ('eturn Zn.map(t',
     'eturn ir.map(t'),
    # 633
    ('ction dr(e){le',
     'ction gr(e){le'),
    # 634
    (' n=t=>Z(t);re',
     ' n=t=>ee(t);re'),
    # 635
    ('ou: ${X.hold_',
     'ou: ${J.hold_'),
    # 636
    (')}; ${X.skip_',
     ')}; ${J.skip_'),
    # 637
    ('til ${K(e.ski',
     'til ${j(e.ski'),
    # 638
    (')}; ${X.prepa',
     ')}; ${J.prepa'),
    # 639
    (': ${n(ce.hold_',
     ': ${n(ue.hold_'),
    # 640
    (', ${n(ce.skip_',
     ', ${n(ue.skip_'),
    # 641
    (', ${n(ce.prepa',
     ', ${n(ue.prepa'),
    # 642
    ('ction yi(e){re',
     'ction Vi(e){re'),
    # 643
    ('ap(n=>X[n.kin',
     'ap(n=>J[n.kin'),
    # 644
    ('ction Si(e){le',
     'ction Gi(e){le'),
    # 645
    (' in ${Z(i.rem',
     ' in ${ee(i.rem'),
    # 646
    ('tText:wi[i.ove',
     'tText:Fi[i.ove'),
    # 647
    ('vePct?Vt(e.soc',
     'vePct?Bt(e.soc'),
    # 648
    (':n.ok?dr(n.con',
     ':n.ok?gr(n.con'),
    # 649
    ('cy.ok?dr(e.sta',
     'cy.ok?gr(e.sta'),
    # 650
    ('|t?[]:xi(),rev',
     '|t?[]:Ui(),rev'),
    # 651
    (',text:Ht(i,e.n',
     ',text:Kt(i,e.n'),
    # 652
    (',note:ui,recor',
     ',note:Ai,recor'),
    # 653
    ('sNote:pi}}function pr(e){le',
     'sNote:Ci}}function vr(e){le'),
    # 654
    (',chip:Ut(s.sta',
     ',chip:Ht(s.sta'),
    # 655
    ('ote:"",chip:Ge.UNKNOWN},a=',
     'ote:"",chip:Be.UNKNOWN},a='),
    # 656
    ('rtKwh,Ft),r("e',
     'rtKwh,Gt),r("e'),
    # 657
    ('rtKwh,Ft),r("s',
     'rtKwh,Gt),r("s'),
    # 658
    ('arKwh,Ft),r("f',
     'arKwh,Gt),r("f'),
    # 659
    ('in,i=>K(i)),r',
     'in,i=>j(i)),r'),
    # 660
    (',text:mi[t.con',
     ',text:Di[t.con'),
    # 661
    (',chip:Ut(t.con',
     ',chip:Ht(t.con'),
    # 662
    ('ote:"",chip:Ge.UNKNOWN}),{',
     'ote:"",chip:Be.UNKNOWN}),{'),
    # 663
    ('sLine:li,advic',
     'sLine:Ri,advic'),
    # 664
    ('s.map(fi),tou:_i(e),ov',
     's.map(Oi),tou:Wi(e),ov'),
    # 665
    ('h===0?di:`Quic',
     'h===0?Ti:`Quic'),
    # 666
    ('ap(i=>X[i.kin',
     'ap(i=>J[i.kin'),
    # 667
    ('y).`)+yi(n):e.',
     'y).`)+Vi(n):e.'),
    # 668
    ('h===0?ci:`Quic',
     'h===0?Pi:`Quic'),
    # 669
    ('ock:n?Si(n):nu',
     'ock:n?Gi(n):nu'),
    # 670
    ('}}var ur={impo',
     '}}var br={impo'),
    # 671
    ('ction mr(e){le',
     'ction _r(e){le'),
    # 672
    ('nown&&ur[s.key',
     'nown&&br[s.key'),
    # 673
    ('ap(s=>ur[s.key',
     'ap(s=>br[s.key'),
    # 674
    ('ction Gt(e){return u`<span',
     'ction jt(e){return c`<span'),
    # 675
    ('ction hr(e){return u`\n    ',
     'ction wr(e){return c`\n    '),
    # 676
    ('/span>\n        ${e.note?u`<span class="plan-note"',
     '/span>\n        ${e.note?c`<span class="plan-note"'),
    # 677
    ('}\n        ${Gt(e.chip)}\n  ',
     '}\n        ${jt(e.chip)}\n  '),
    # 678
    ('own?m:u`<span',
     'own?m:c`<span'),
    # 679
    ('ction fr(e){return u`\n    ',
     'ction xr(e){return c`\n    '),
    # 680
    ('an>\n      ${Gt(e.chip)}\n  ',
     'an>\n      ${jt(e.chip)}\n  '),
    # 681
    ('ap(n=>u`<span',
     'ap(n=>c`<span'),
    # 682
    ('an>`):u`<span',
     'an>`):c`<span'),
    # 683
    ('ction Ei(e){return u`\n    ',
     'ction Hi(e){return c`\n    '),
    # 684
    ('}</span>\n      ${e.note?u`<span class="plan-reaso',
     '}</span>\n      ${e.note?c`<span class="plan-reaso'),
    # 685
    ('serve?u`<span',
     'serve?c`<span'),
    # 686
    ('ction ki(e){return u`\n    ',
     'ction Bi(e){return c`\n    '),
    # 687
    (' `}function gr(e,n=!1){return u`\n    <div c',
     ' `}function yr(e,n=!1){return c`\n    <div c'),
    # 688
    ('rows.length?u`<ul class="',
     'rows.length?c`<ul class="'),
    # 689
    ('s.map(Ei)}</ul',
     's.map(Hi)}</ul'),
    # 690
    ('held.length?u`<ul class="',
     'held.length?c`<ul class="'),
    # 691
    ('d.map(ki)}</ul',
     'd.map(Bi)}</ul'),
    # 692
    ('ngth)?u`<p cl',
     'ngth)?c`<p cl'),
    # 693
    ('     ${e.reasons.length?u`<ul class="plan-reasons',
     '     ${e.reasons.length?c`<ul class="plan-reasons'),
    # 694
    ('sons.map(t=>u`<li>${t}</l',
     'sons.map(t=>c`<li>${t}</l'),
    # 695
    ('ings.length?u`<ul class="',
     'ings.length?c`<ul class="'),
    # 696
    ('ings.map(t=>u`<li>${t}</l',
     'ings.map(t=>c`<li>${t}</l'),
    # 697
    ('lems.length?u`<ul class="',
     'lems.length?c`<ul class="'),
    # 698
    ('lems.map(t=>u`<li>${t}</l',
     'lems.map(t=>c`<li>${t}</l'),
    # 699
    ('sing.length?u`<p class="p',
     'sing.length?c`<p class="p'),
    # 700
    ('osed.length?u`\n           ',
     'osed.length?c`\n           '),
    # 701
    ('osed.map(t=>u`<li>${t}</l',
     'osed.map(t=>c`<li>${t}</l'),
    # 702
    ('${n?m:u`\n    ',
     '${n?m:c`\n    '),
    # 703
    ('ction br(e){return u`\n    ',
     'ction Sr(e){return c`\n    '),
    # 704
    ('>\n        ${Gt(e.chip)}\n  ',
     '>\n        ${jt(e.chip)}\n  '),
    # 705
    ('match?u`<p cl',
     'match?c`<p cl'),
    # 706
    (' `}function Mi(e,n,t){let ',
     ' `}function Ki(e,n,t){let '),
    # 707
    ('.tou;return u`\n      <h2 ',
     '.tou;return c`\n      <h2 '),
    # 708
    ('         ${e.adviceNote?u`<p class="plan-reason p',
     '         ${e.adviceNote?c`<p class="plan-reason p'),
    # 709
    ('ap(a=>hr(a.key',
     'ap(a=>wr(a.key'),
    # 710
    ('ap(a=>u`<li d',
     'ap(a=>c`<li d'),
    # 711
    ('tings">${e.settings.map(fr)}</ul>\n          </deta',
     'tings">${e.settings.map(xr)}</ul>\n          </deta'),
    # 712
    ('Block?u`<deta',
     'Block?c`<deta'),
    # 713
    ('    ${gr(e.ove',
     '    ${yr(e.ove'),
    # 714
    ('ata-fold="tou">\n          <summary><h3 class="plan-heading">Six-slot TOU timeline${r.statusText?u` <span class="plan-note">${r.statusText}</span>`:m}</h3><span class="plan-fold-line" data-summa',
     'ata-fold="tou">\n          <summary><h3 class="plan-heading">Six-slot TOU timeline${r.statusText?c` <span class="plan-note">${r.statusText}</span>`:m}</h3><span class="plan-fold-line" data-summa'),
    # 715
    ('>${r.headline}</p>\n          ${r.reasons.length?u`<ul class="plan-reasons">${r.reasons.map(a=>u`<li>${a}</li>`)}</ul>`:m}\n          ${r.slots.length?u`\n                <div class="plan-bar" aria-hid',
     '>${r.headline}</p>\n          ${r.reasons.length?c`<ul class="plan-reasons">${r.reasons.map(a=>c`<li>${a}</li>`)}</ul>`:m}\n          ${r.slots.length?c`\n                <div class="plan-bar" aria-hid'),
    # 716
    ('ap(a=>u`<span',
     'ap(a=>c`<span'),
    # 717
    ('an-slots">${r.slots.map(br)}</ol>\n              `:',
     'an-slots">${r.slots.map(Sr)}</ol>\n              `:'),
    # 718
    ('ction Ri(e,n,t',
     'ction ji(e,n,t'),
    # 719
    ('u,a=t?u`<span',
     'u,a=t?c`<span'),
    # 720
    ('ols</span>`:u`<span class',
     'ols</span>`:c`<span class'),
    # 721
    ('an>`;return u`\n      <h2 ',
     'an>`;return c`\n      <h2 '),
    # 722
    ('\n        ${e.adviceNote?u`<p class="plan-reason p',
     '\n        ${e.adviceNote?c`<p class="plan-reason p'),
    # 723
    ('s.map(hr)}</dl',
     's.map(wr)}</dl'),
    # 724
    ('ap(i=>u`<li d',
     'ap(i=>c`<li d'),
    # 725
    ('tings">${e.settings.map(fr)}</ul>\n        </detail',
     'tings">${e.settings.map(xr)}</ul>\n        </detail'),
    # 726
    ('Block?gr(e.ove',
     'Block?yr(e.ove'),
    # 727
    ('n-block" data-block="tou">\n        <h3 class="plan-heading">Six-slot TOU timeline${r.statusText?u` <span class="plan-note">${r.statusText}</span>`:m}</h3>\n        <p class="plan-tou-headline">${r.headline}</p>\n        ${r.reasons.length?u`<ul class="plan-reasons">${r.reasons.map(i=>u`<li>${i}</li>`)}</ul>`:m}\n        ${r.slots.length?u`\n              <div class="plan-bar" aria-hidden="true">\n                ${r.slots.map(i=>u`<span class="plan-seg ${i.mismatch?"is-mismatch":""}" style=${"flex-grow:"+i.spanMin}>${i.index',
     'n-block" data-block="tou">\n        <h3 class="plan-heading">Six-slot TOU timeline${r.statusText?c` <span class="plan-note">${r.statusText}</span>`:m}</h3>\n        <p class="plan-tou-headline">${r.headline}</p>\n        ${r.reasons.length?c`<ul class="plan-reasons">${r.reasons.map(i=>c`<li>${i}</li>`)}</ul>`:m}\n        ${r.slots.length?c`\n              <div class="plan-bar" aria-hidden="true">\n                ${r.slots.map(i=>c`<span class="plan-seg ${i.mismatch?"is-mismatch":""}" style=${"flex-grow:"+i.spanMin}>${i.index'),
    # 728
    ('an-slots">${r.slots.map(br)}</ol>\n            `:m}',
     'an-slots">${r.slots.map(Sr)}</ol>\n            `:m}'),
    # 729
    ('ction Pi(e,n=m',
     'ction zi(e,n=m'),
    # 730
    ('n!==m?u`\n    ',
     'n!==m?c`\n    '),
    # 731
    ('ls">${Mi(e,n,mr(e))}<',
     'ls">${Ki(e,n,_r(e))}<'),
    # 732
    ('>\n  `:u`\n    ',
     '>\n  `:c`\n    '),
    # 733
    ('ly">${Ri(e,m,!',
     'ly">${ji(e,m,!'),
    # 734
    ('ction vr(e,n,t',
     'ction Er(e,n,t'),
    # 735
    ('w(),i=sr(e,n??',
     'w(),i=mr(e,n??'),
    # 736
    ('4)),o=pr(i),s=',
     '4)),o=vr(i),s='),
    # 737
    ('eturn Pi(o,r?r',
     'eturn zi(o,r?r'),
    # 738
    (')}var _r=de`\n  .pl',
     ')}var kr=ne`\n  .pl'),
    # 739
    ('`;var H={las',
     '`;var G={mode:"input_select.ecco_gentle_mode",manual_current:"input_number.ecco_gentle_request_manual",target_soc:"input_number.ecco_gentle_manual_target_soc",finish_time:"input_datetime.ecco_gentle_manual_window_end",auto_request:"sensor.ecco_gentle_auto_request",status:"sensor.ecco_gentle_auto_status"},Mr=5,Rr=185,Pr=5,Tr=["Manual","Auto"],ot=e=>typeof e=="number"&&Number.isInteger(e)&&e>=Mr&&e<=Rr&&e%Pr===0,Yt=e=>typeof e=="number"&&Number.isInteger(e)&&e>=0&&e<=100,Yi=/^([01][0-9]|2[0-3]):[0-5][0-9](?::00)?$/;function Ar(e){return e==="Manual"||e==="Auto"?{domain:"input_select",service:"select_option",data:{entity_id:G.mode,option:e}}:null}function Cr(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return ot(n)?{domain:"input_number",service:"set_value",data:{entity_id:G.manual_current,value:n}}:null}function Dr(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return Yt(n)?{domain:"input_number",service:"set_value",data:{entity_id:G.target_soc,value:n}}:null}function Nr(e){let n=e.trim();return Yi.test(n)?{domain:"input_datetime",service:"set_datetime",data:{entity_id:G.finish_time,time:n.slice(0,5)+":00"}}:null}function Or(e){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let n=e;if(Object.keys(e).sort().join(",")!=="data,domain,service"||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let t=n.data,r=Object.keys(n.data).sort().join(",");return n.domain==="input_select"&&n.service==="select_option"?r==="entity_id,option"&&t.entity_id===G.mode&&(t.option==="Manual"||t.option==="Auto"):n.domain==="input_number"&&n.service==="set_value"?r!=="entity_id,value"?!1:t.entity_id===G.manual_current&&ot(t.value)||t.entity_id===G.target_soc&&Yt(t.value):n.domain==="input_datetime"&&n.service==="set_datetime"?r==="entity_id,time"&&t.entity_id===G.finish_time&&typeof t.time=="string"&&/^([01][0-9]|2[0-3]):[0-5][0-9]:00$/.test(t.time):!1}var qi="The Gentle charge status is not available.",it=(e,n)=>{let t=e[n]?.state;return typeof t=="string"&&t!=="unknown"&&t!=="unavailable"&&t!==""?t:null};function zt(e,n){let t=it(e,n);if(t===null||!/^-?[0-9]+(?:\\.[0-9]+)?$/.test(t.trim()))return null;let r=Number(t);return Number.isFinite(r)?r:null}function Ir(e){for(let l of[G.mode,G.manual_current,G.target_soc,G.finish_time])if(e[l]===void 0)return null;let n=it(e,G.mode),t=n==="Auto"?"Auto":"Manual",r=zt(e,G.manual_current),a=zt(e,G.auto_request),i=zt(e,G.target_soc),o=it(e,G.finish_time),s=it(e,G.status);return{mode:t,modeReadable:n==="Auto"||n==="Manual",manualCurrent:r!==null&&ot(r)?r:null,autoCurrent:t==="Auto"&&a!==null&&ot(a)?a:null,targetSoc:i!==null&&Yt(i)?i:null,finishTime:o!==null&&/^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(o)?o.slice(0,5):null,status:s!==null?s:qi}}function $r(){let e=[];for(let n=Mr;n<=Rr;n+=Pr)e.push(n);return e}var H={las'),
    # 740
    ('ction Bt(e,n,t',
     'ction qt(e,n,t'),
    # 741
    ('ction wr(e,n){',
     'ction Lr(e,n){'),
    # 742
    ('}}}function xr(e){return/^',
     '}}}function Wr(e){return/^'),
    # 743
    ('ction yr(e,n){',
     'ction Fr(e,n){'),
    # 744
    ('ll)return!1;let t=e;if(t',
     'll)return!1;if(Or(e))return!0;let t=e;if(t'),
    # 745
    (')}var Ti=["NOT',
     ')}var Xi=["NOT'),
    # 746
    ('IND"],Ai=" Hom',
     'IND"],Ji=" Hom'),
    # 747
    ('ction Sr(e,n,t',
     'ction Ur(e,n,t'),
    # 748
    ('?{},a=le.find(',
     '?{},a=de.find('),
    # 749
    ('ction Ci(e,n,t',
     'ction Qi(e,n,t'),
    # 750
    ('nswer,c=a==="',
     'nswer,d=a==="'),
    # 751
    ('e+".",d=a!==null&&Ti.some(E=>a.startsWith("REFUSED "+E+" "));if(l&&!c&&!d)return null;if(!s&&!l)return{outcome:"pending",text',
     'e+".",u=a!==null&&Xi.some(E=>a.startsWith("REFUSED "+E+" "));if(l&&!d&&!u)return null;if(!s&&!l)return{outcome:"pending",text:"Cancel sent for "+n+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(i===void 0)return{outcome:"pending",text:"Cancel sent for "+n+". The records cannot be read back because the current time is not known."};let p=i.read==="cleared",v=i.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+n+": "+v+(r!==null?" (plan revision "+r+")":"")+"."};if(p&&u)return{outcome:"confirmed",text:"Nothing to cancel for "+n+": "+(i.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+v+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let b=i.read==="active"?"a record still holds it until "+(i.endText??"an unknown time"):"a record cannot be read here",g=u&&!s?"Home Assistant did not carry it out. Its answer was: "+a+" "+b.charAt(0).toUpperCase()+b.slice(1):b;return{outcome:"not_confirmed",text'),
    # 752
    ('ancel sent for "+n+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(i===void 0)return{outcome:"pending",text:"Cancel sent for "+n+". The records cannot be read back because the current time is not known."};let p=i.read==="cleared",v=i.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+n+": "+v+(r!==null?" (plan revision "+r+")":"")+"."};if(p&&d)return{outcome:"confirmed",text:"Nothing to cancel for "+n+": "+(i.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+v+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let b=i.read==="active"?"a record still holds it until "+(i.endText??"an unknown time"):"a record cannot be read here",g=d&&!s?"Home Assistant did not carry it out. Its answer was: "+a+" "+b.charAt(0).toUpperCase()+b.slice(1):b;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+g+"."+Ai}}var Be={effe',
     'ancel NOT confirmed for "+n+": "+g+"."+Ji}}var Ke={effe'),
    # 753
    ('ction Di(e,n){',
     'ction Zi(e,n){'),
    # 754
    ('),o=t(Be.effec',
     '),o=t(Ke.effec'),
    # 755
    ('),s=t(Be.expor',
     '),s=t(Ke.expor'),
    # 756
    (':null,c=l===n',
     ':null,d=l===n'),
    # 757
    ('":"missing",d=[];return r||d.push(H.start_script),a||d.push(H.cancel_script),i||d.push(V.confirmed),o||d.push(Be.effective_reserve),s||d.push(Be.export_hold),c==="missing"&&l!==null&&d.push(l),{startScript:r,cancelScript:a,confirmationSwitch:i,effectiveReserve:o,exportHold:s,guardedDump:c,missing:d}}var Oi="Overrides ready.",Ni="Overrides only partly ready.",Ii="Turn on the confirmation switch: override limits reviewed and confirmed.";function $i(e,n,t,r){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+H.start_script+", "+H.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?H.cancel_script:H.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(n===!1)return{kind:"needs_confirmation",text:Ii};if(n===nul',
     '":"missing",u=[];return r||u.push(H.start_script),a||u.push(H.cancel_script),i||u.push(V.confirmed),o||u.push(Ke.effective_reserve),s||u.push(Ke.export_hold),d==="missing"&&l!==null&&u.push(l),{startScript:r,cancelScript:a,confirmationSwitch:i,effectiveReserve:o,exportHold:s,guardedDump:d,missing:u}}var eo="Overrides ready.",to="Overrides only partly ready.",no="Turn on the confirmation switch: override limits reviewed and confirmed.";function ro(e,n,t,r){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+H.start_script+", "+H.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?H.cancel_script:H.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(n===!1)return{kind:"needs_confirmation",text:no};if(n===nul'),
    # 758
    (',text:Ni+" Not',
     ',text:to+" Not'),
    # 759
    (',text:Oi}}function Li(e){let n=Be.effec',
     ',text:eo}}function ao(e){let n=Ke.effec'),
    # 760
    ('"};if(G(e,n)=',
     '"};if(B(e,n)='),
    # 761
    ('ll||t<Se||t>Ee?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+Se+" to "+Ee}:{known:!0,value:t,reason:""}}function Wi(e,n,t,r,a=null){let i=e!==null&&t!==null?t>Math.ceil(e):null,o=a!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:n,targetPct:t,targetReason:r,planPct:a!==null&&a.known?a.value:null,planReason:a!==null&&!a.known?a.reason:"",nowText:e!==null?o+" "+e+" %":o+" unknown ("+n+")",targetText:t!==null?"Power cut target "+t+" %":"Power cut target unknown ("+r+")",planText:a===null?null:a.known?"Plan reserve now "+a.value+" %":"Plan reserve now unknown ("+a.reason+")",canRaise:i}}function Er(e){le',
     'll||t<Ee||t>ke?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+Ee+" to "+ke}:{known:!0,value:t,reason:""}}function io(e,n,t,r,a=null){let i=e!==null&&t!==null?t>Math.ceil(e):null,o=a!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:n,targetPct:t,targetReason:r,planPct:a!==null&&a.known?a.value:null,planReason:a!==null&&!a.known?a.reason:"",nowText:e!==null?o+" "+e+" %":o+" unknown ("+n+")",targetText:t!==null?"Power cut target "+t+" %":"Power cut target unknown ("+r+")",planText:a===null?null:a.known?"Plan reserve now "+a.value+" %":"Plan reserve now unknown ("+a.reason+")",canRaise:i}}function Vr(e){le'),
    # 762
    ('ull,l=Di(e.sta',
     'ull,l=Zi(e.sta'),
    # 763
    ('tart),c=$i(l,n.c',
     'tart),d=ro(l,n.c'),
    # 764
    ('ason),d=e.sna',
     'ason),u=e.sna'),
    # 765
    ('rve,p=Li(e.sta',
     'rve,p=ao(e.sta'),
    # 766
    ('=o),b=Wi(o,d?d.reaso',
     '=o),b=io(o,u?u.reaso'),
    # 767
    ('ll),g=G(e.sta',
     'll),g=B(e.sta'),
    # 768
    ('kinds:le.map(_',
     'kinds:de.map(_'),
    # 769
    ('let w=Jn(_,s,e',
     'let w=rr(_,s,e'),
    # 770
    ('ull,$=Qn(_,t,A',
     'ull,$=ar(_,t,A'),
    # 771
    ('owPct,ke=Math.',
     'owPct,Me=Math.'),
    # 772
    ('" %"+(ke===T?"',
     '" %"+(Me===T?"'),
    # 773
    (' as "+ke+" %")',
     ' as "+Me+" %")'),
    # 774
    ('=null?Bt(_,{un',
     '=null?qt(_,{un'),
    # 775
    ('0},r):Bt(_,{ex',
     '0},r):qt(_,{ex'),
    # 776
    ('vePct?Vt(n.soc',
     'vePct?Bt(n.soc'),
    # 777
    ('label:X[_],ac',
     'label:J[_],ac'),
    # 778
    (' in "+Z(R.rem',
     ' in "+ee(R.rem'),
    # 779
    ('")":P?Ht(P,t):',
     '")":P?Kt(P,t):'),
    # 780
    ('dback:Ci(_,X[_],e.',
     'dback:Qi(_,J[_],e.'),
    # 781
    (':R||P?wr(_,r):',
     ':R||P?Lr(_,r):'),
    # 782
    ('iness:c,lastR',
     'iness:d,lastR'),
    # 783
    ('ction Fi(e,n){',
     'ction oo(e,n){'),
    # 784
    ('et r=(c=>((Ma',
     'et r=(d=>((Ma'),
    # 785
    ('floor(c/6e4)-n(c))%144',
     'floor(d/6e4)-n(d))%144'),
    # 786
    ('){let c=Math.',
     '){let d=Math.'),
    # 787
    ('/2);n(c)===a?o=c:s=c}let l',
     '/2);n(d)===a?o=d:s=d}let l'),
    # 788
    ('ction kr(e){return Fi(e,n=>',
     'ction Gr(e){return oo(e,n=>'),
    # 789
    (')}var Ui={hold',
     ')}var Xt=e=>{let n=e?.target;return typeof n?.value=="string"?n.value:""};function Hr(e,n){let t=e.mode==="Auto";return c`\n    <div class="plan-controls plan-gentle" data-block="gentle">\n      <div class="plan-controls-head">\n        <h3 class="plan-heading">Gentle charging</h3>\n      </div>\n      <div class="plan-control" data-gentle-row="mode">\n        <span class="plan-setting-label">Mode</span>\n        <div class="plan-control-buttons">\n          ${Tr.map(r=>c`<button type="button" class="plan-control-btn ${e.mode===r?"is-default":""}" data-gentle-mode=${r}\n              aria-pressed=${e.mode===r?"true":"false"} aria-label=${"Gentle charging mode: "+r}\n              @click=${()=>{let a=Ar(r);a&&n(a)}}>${r}</button>`)}\n        </div>\n        ${e.modeReadable?m:c`<p class="plan-reason" data-gentle-mode-note>The mode cannot be read, so ECCO treats it as Manual.</p>`}\n      </div>\n      <div class="plan-control plan-gentle-fields" data-gentle-row="fields">\n        ${t?c`<div class="plan-gentle-field" data-gentle-field="current">\n              <span class="plan-setting-label">Current</span>\n              <span class="plan-setting-value" data-gentle-auto-current>${e.autoCurrent!==null?e.autoCurrent+" A, chosen by ECCO (read only)":"waiting for measurements"}</span>\n            </div>`:c`<label class="plan-gentle-field" data-gentle-field="current">\n              <span class="plan-setting-label">Current</span>\n              <select class="plan-gentle-input" data-gentle-input="current" aria-label="Gentle charging current in amps"\n                @change=${r=>{let a=Cr(Xt(r));a&&n(a)}}>\n                ${e.manualCurrent===null?c`<option value="" selected disabled>not set</option>`:m}\n                ${$r().map(r=>c`<option value=${String(r)} ?selected=${r===e.manualCurrent}>${r} A</option>`)}\n              </select>\n            </label>`}\n        <label class="plan-gentle-field" data-gentle-field="target">\n          <span class="plan-setting-label">Target battery level</span>\n          <input class="plan-gentle-input" type="number" inputmode="numeric" min="0" max="100" step="1" data-gentle-input="target"\n            aria-label="Gentle charging target battery level in percent (0 means not set)" .value=${e.targetSoc===null?"":String(e.targetSoc)}\n            @change=${r=>{let a=Dr(Xt(r));a&&n(a)}} />\n          <span class="plan-note">% (0 means not set)</span>\n        </label>\n        <label class="plan-gentle-field" data-gentle-field="finish">\n          <span class="plan-setting-label">Finish by</span>\n          <input class="plan-gentle-input" type="time" data-gentle-input="finish" aria-label="Gentle charging finish time" .value=${e.finishTime??""}\n            @change=${r=>{let a=Nr(Xt(r));a&&n(a)}} />\n        </label>\n      </div>\n      <p class="plan-reason plan-gentle-status" data-gentle-status role="status">${e.status}</p>\n      <p class="plan-reason" data-gentle-note>These settings only choose what the guarded Gentle charge start asks for. They do not start a charge. The target and the finish time are used when the inverter schedule has no grid charge window running now.</p>\n    </div>\n  `}var Br=ne`\n  .plan-gentle {\n    border-top: 1px solid var(--eaa-border);\n    padding-top: 6px;\n  }\n  .plan-gentle-fields {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 8px 16px;\n    align-items: flex-end;\n  }\n  .plan-gentle-field {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 2px 8px;\n    align-items: center;\n    min-width: 0;\n  }\n  .plan-gentle-input {\n    min-height: 40px;\n    min-width: 72px;\n    padding: 4px 8px;\n    border-radius: 8px;\n    border: 1px solid var(--eaa-border);\n    background: transparent;\n    color: inherit;\n    font: inherit;\n  }\n  .plan-gentle-input:focus-visible {\n    outline: 2px solid var(--eaa-accent);\n    outline-offset: 2px;\n  }\n  .plan-gentle-status {\n    font-weight: 600;\n    color: inherit;\n  }\n`;var so={hold'),
    # 790
    ('ry."},Vi={hold',
     'ry."},lo={hold'),
    # 791
    ('es."},Hi="Part',
     'es."},co="Part'),
    # 792
    ('.";function Gi(e,n){return u`\n    <div c',
     '.";function uo(e,n){return c`\n    <div c'),
    # 793
    ('.held?u`<span',
     '.held?c`<span'),
    # 794
    ('xt}</span>`:u`<span class',
     'xt}</span>`:c`<span class'),
    # 795
    ('ect>${Vi[e.kin',
     'ect>${lo[e.kin'),
    # 796
    ('${e.reserve?u`<p class="p',
     '${e.reserve?c`<p class="p'),
    # 797
    ('=null?u` &mid',
     '=null?c` &mid'),
    # 798
    ('.note?u`<p cl',
     '.note?c`<p cl'),
    # 799
    ('elowReserve?u`<p class="p',
     'elowReserve?c`<p class="p'),
    # 800
    ('eason?u`<p cl',
     'eason?c`<p cl'),
    # 801
    ('ength?u`<span',
     'ength?c`<span'),
    # 802
    ('ap(t=>u`<butt',
     'ap(t=>c`<butt'),
    # 803
    ('ancel?u`<butt',
     'ancel?c`<butt'),
    # 804
    ('on">${Ui[e.kin',
     'on">${so[e.kin'),
    # 805
    ('dback?u`<p cl',
     'dback?c`<p cl'),
    # 806
    (' `}function Bi(e,n){return u`\n    <div c',
     ' `}function po(e,n){return c`\n    <div c'),
    # 807
    ('tial"?u`<span',
     'tial"?c`<span'),
    # 808
    ('te">${Hi}</p>\n',
     'te">${co}</p>\n'),
    # 809
    ('ipts.length?u`<p class="p',
     'ipts.length?c`<p class="p'),
    # 810
    ('ap(t=>Gi(t,n))',
     'ap(t=>uo(t,n))'),
    # 811
    ('esult?u`<p cl',
     'esult?c`<p cl'),
    # 812
    ('`}var Mr={};fu',
     '`}var Kr={};fu'),
    # 813
    ('ction Rr(e){re',
     'ction jr(e){re'),
    # 814
    ('let i=Er({snap',
     'let i=Vr({snap'),
    # 815
    ('clock:kr(r),cancels:Mr,guard',
     'clock:Gr(r),cancels:Kr,guard'),
    # 816
    ('t:a});return i?Bi(i,o=>{Sr(Mr,o,i.las',
     't:a});if(!i)return m;let o=po(i,l=>{Ur(Kr,l,i.las'),
    # 817
    ('lt),e(o)}):m}}var Pr=de`\n  .pl',
     'lt),e(l)}),s=Ir(t);return s?c`${o}${Hr(s,e)}`:o}}var zr=ne`\n  ${Br}\n  .pl'),
    # 818
    ('`;var at=4e3,Ki=1e3,C',
     '`;var st=4e3,mo=1e3,C'),
    # 819
    ('tends se{const',
     'tends ce{const'),
    # 820
    ('title:_t,free_',
     'title:yt,free_'),
    # 821
    ('atus),c=Ze({acti',
     'atus),d=et({acti'),
    # 822
    ('ate!==c&&this',
     'ate!==d&&this'),
    # 823
    ('State=c}let r',
     'State=d}let r'),
    # 824
    ('ess)),c=y(thi',
     'ess)),d=y(thi'),
    # 825
    ('tate(a.snapshot_valid)),d=this._entityState(a.status),p=et({active:o,armed:s,operationInProgress:l,snapshotValid:c,statusText:d});this._lastDumpVisualState!==void 0&&this._lastDumpVisualState!==p&&this._confirmEndDump&&(this._confirmEndDump=!1,this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer)),this._lastDumpVisualState=p}if(this._config?.layout',
     'tate(a.snapshot_valid)),u=this._entityState(a.status),p=tt({active:o,armed:s,operationInProgress:l,snapshotValid:d,statusText:u});this._lastDumpVisualState!==void 0&&this._lastDumpVisualState!==p&&this._confirmEndDump&&(this._confirmEndDump=!1,this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer)),this._lastDumpVisualState=p}if(this._config?.layout'),
    # 826
    ('ary();Tn(i.fp.',
     'ary();In(i.fp.'),
    # 827
    ('track=Et(i.fp.',
     'track=Rt(i.fp.'),
    # 828
    ('ow()},Ki):!t&&',
     'ow()},mo):!t&&'),
    # 829
    ('progress)),o=this._entityState(t.status);return Ze({active:r,armed:a,operationInProgress:i,statusT',
     'progress)),o=this._entityState(t.status);return et({active:r,armed:a,operationInProgress:i,statusT'),
    # 830
    ('ot_valid)),s=this._entityState(t.status);return et({active:r,armed:a,operationInProgress:i,snapsho',
     'ot_valid)),s=this._entityState(t.status);return tt({active:r,armed:a,operationInProgress:i,snapsho'),
    # 831
    ('eturn u``;let',
     'eturn c``;let'),
    # 832
    ('itle??_t;retur',
     'itle??yt;retur'),
    # 833
    ('ed(t):u`\n    ',
     'ed(t):c`\n    '),
    # 834
    ('eturn vr(this.',
     'eturn Er(this.'),
    # 835
    ('oid 0,Rr(t=>th',
     'oid 0,jr(t=>th'),
    # 836
    ('ce(t){yr(t,thi',
     'ce(t){Fr(t,thi'),
    # 837
    ('let r=xr(t.gua',
     'let r=Wr(t.gua'),
    # 838
    ('edule,c=l?Tt(t,kt({arme',
     'edule,d=l?Dt(t,Pt({arme'),
    # 839
    ('})):t,d=Ie(t,r)?"interlocked":c;a={state:d,pill:d,label',
     '})):t,u=$e(t,r)?"interlocked":d;a={state:u,pill:u,label'),
    # 840
    ('elFor(d),stat',
     'elFor(u),stat'),
    # 841
    ('edule,c=xt(r,l?y',
     'edule,d=Et(r,l?y'),
    # 842
    ('null),d=Ie(r,t)?"interlocked":c;s={state:d,pill:d,label:yt(d),stat',
     'null),u=$e(r,t)?"interlocked":d;s={state:u,pill:u,label:kt(u),stat'),
    # 843
    ('rack??Et(r.fp.',
     'rack??Rt(r.fp.'),
    # 844
    ('.fp,s=Cn(An(o.sta',
     '.fp,s=Ln($n(o.sta'),
    # 845
    ('ine";return u`\n      <ha-',
     'ine";return c`\n      <ha-'),
    # 846
    ('  ${s?u`\n    ',
     '  ${s?c`\n    '),
    # 847
    ('xt">${On(Dn(i),o.',
     'xt">${Fn(Wn(i),o.'),
    # 848
    ('napshot_valid)),s=this._entityState(t.status),l=Ze({active:r,armed:a,operationInProgress:i,statusT',
     'napshot_valid)),s=this._entityState(t.status),l=et({active:r,armed:a,operationInProgress:i,statusT'),
    # 849
    (');let c=this.',
     ');let d=this.'),
    # 850
    ('g?.schedule,d=c?y(this._entityState(c.armed)):null,p=kt({armed:d}),v=c?Tt(l,p):l,b=this._dumpVisualStateForInterlock(),g=Ie(l,b),E=g?"interlocked":v,_=g?St("Dump to Grid",b):void 0,R=this._entity(t.max_charge_power),x=this._entity(t.duration),D=this._pendingPower??S(R?.state),P=this._pendingDuration??S(x?.state),W=this._iconFor(E),f=this._labelFor(E);return u`\n      <div',
     'g?.schedule,u=d?y(this._entityState(d.armed)):null,p=Pt({armed:u}),v=d?Dt(l,p):l,b=this._dumpVisualStateForInterlock(),g=$e(l,b),E=g?"interlocked":v,_=g?Mt("Dump to Grid",b):void 0,R=this._entity(t.max_charge_power),x=this._entity(t.duration),D=this._pendingPower??S(R?.state),P=this._pendingDuration??S(x?.state),W=this._iconFor(E),f=this._labelFor(E);return c`\n      <div'),
    # 851
    ('    ${c&&p===',
     '    ${d&&p==='),
    # 852
    ('s._renderScheduleBanner(c):m}\n          ${g?this.',
     's._renderScheduleBanner(d):m}\n          ${g?this.'),
    # 853
    ('edule:c,statu',
     'edule:d,statu'),
    # 854
    ('cked":wn(t)}_r',
     'cked":Mn(t)}_r'),
    # 855
    ('r(t){return u`\n      <div',
     'r(t){return c`\n      <div'),
    # 856
    ('erUnavailable(t){return u`\n      <div class="tile',
     'erUnavailable(t){return c`\n      <div class="tile'),
    # 857
    ('this._mode:"now";return u`\n      ${a?this._render',
     'this._mode:"now";return c`\n      ${a?this._render'),
    # 858
    ('is._mode==="now";return u`\n      <div class="mode',
     'is._mode==="now";return c`\n      <div class="mode'),
    # 859
    (',r){let a=t==="armed",i=$e(vn(t),r.interlocked),o=$e(_n(t),r.interlocked);return u`\n      <p class="tile-d',
     ',r){let a=t==="armed",i=Le(En(t),r.interlocked),o=Le(kn(t),r.interlocked);return c`\n      <p class="tile-d'),
    # 860
    ('edPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:ne,disabled:r.interlocked,onPreview:s=>this._pendingPower=s,onCommit:s=>this._commitNumber("power"',
     'edPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:ae,disabled:r.interlocked,onPreview:s=>this._pendingPower=s,onCommit:s=>this._commitNumber("power"'),
    # 861
    ('rationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:ge,disabled:r.interlocked,onPreview:s=>this._pendingDuration=s,onCommit:s=>this._commitNumber("dur',
     'rationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:be,disabled:r.interlocked,onPreview:s=>this._pendingDuration=s,onCommit:s=>this._commitNumber("dur'),
    # 862
    ('rPanel(t){let r=y(this._entityState(t.armed)),a=Pt(r),i=this._entityState(t.start),o=fe(i),s=this._entity(t.duration),l=this._entity(t.power),c=this._entity(t.status),d=this._entityState(t.last_result),p=this._pendingScheduleDuration??S(s?.state),v=this._pendingSchedulePower??S(l?.state),b=c?.attributes?.effective_power_limit_w,g=typeof b',
     'rPanel(t){let r=y(this._entityState(t.armed)),a=Ct(r),i=this._entityState(t.start),o=ge(i),s=this._entity(t.duration),l=this._entity(t.power),d=this._entity(t.status),u=this._entityState(t.last_result),p=this._pendingScheduleDuration??S(s?.state),v=this._pendingSchedulePower??S(l?.state),b=d?.attributes?.effective_power_limit_w,g=typeof b'),
    # 863
    ('),E=this._numericAttr(l?.attributes?.max,8e3),_=In(E,g),R=Mt(d),x=Rt(d),D=!a&&o!==null&&o.getTime()>this._nowMs;return u`\n      <p class="tile-description">Stage a futu',
     '),E=this._numericAttr(l?.attributes?.max,8e3),_=Vn(E,g),R=Tt(u),x=At(u),D=!a&&o!==null&&o.getTime()>this._nowMs;return c`\n      <p class="tile-description">Stage a futu'),
    # 864
    ('xOverride:_,formatValue:ne,disabled:a||!l,onPrevie',
     'xOverride:_,formatValue:ae,disabled:a||!l,onPrevie'),
    # 865
    ('in:1,fallbackMax:240,fallbackStep:1,formatValue:ge,disabled:a||!s,onPreview:P=>this._pendingSchedu',
     'in:1,fallbackMax:240,fallbackStep:1,formatValue:be,disabled:a||!s,onPreview:P=>this._pendingSchedu'),
    # 866
    (')}\n\n      ${d?u`<p class="f',
     ')}\n\n      ${u?c`<p class="f'),
    # 867
    ('||x?"is-warning":""}">${d}</p>`:m}\n\n      <div cl',
     '||x?"is-warning":""}">${u}</p>`:m}\n\n      <div cl'),
    # 868
    ('!D}\n          @click=${()=>this._callServiceObj(At(t.armed))}\n        >\n          <ha-icon icon="m',
     '!D}\n          @click=${()=>this._callServiceObj(Nt(t.armed))}\n        >\n          <ha-icon icon="m'),
    # 869
    ('rt),a=fe(r),i=',
     'rt),a=ge(r),i='),
    # 870
    ('.duration)),o=S(this._entityState(t.power)),s=a?Le(a.getTime(),this._nowMs):null;return u`\n      <div class="schedule-banner">\n        <h',
     '.duration)),o=S(this._entityState(t.power)),s=a?We(a.getTime(),this._nowMs):null;return c`\n      <div class="schedule-banner">\n        <h'),
    # 871
    ('  ${a?Ot(a):"-',
     '  ${a?$t(a):"-'),
    # 872
    ('} \u2022 ${ne(o)} \u2022 ${ge(i)}\n ',
     '} \u2022 ${ae(o)} \u2022 ${be(i)}\n '),
    # 873
    ('e="button"\n          class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Ct(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_toDatetimeLocalVal',
     'e="button"\n          class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Ot(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_toDatetimeLocalVal'),
    # 874
    ('ceObj(Nn(t,$n(a)))}',
     'ceObj(Un(t,Gn(a)))}'),
    # 875
    ('=r,this._callServiceObj(Dt(a,r))}_renderActiveBody',
     '=r,this._callServiceObj(It(a,r))}_renderActiveBody'),
    # 876
    ('tyState(t.fp.ends_at),a=fe(r),i=a?Le(a.getTime(),this._nowMs):null;return u`\n      <div class="activ',
     'tyState(t.fp.ends_at),a=ge(r),i=a?We(a.getTime(),this._nowMs):null;return c`\n      <div class="activ'),
    # 877
    ('    ${ne(t.sta',
     '    ${ae(t.sta'),
    # 878
    ('w",!1,wt("acti',
     'w",!1,St("acti'),
    # 879
    ('derBusyBody(t,r){return u`\n      <div class="tran',
     'derBusyBody(t,r){return c`\n      <div class="tran'),
    # 880
    ('eferredBody(t,r){return u`\n      <div class="tran',
     'eferredBody(t,r){return c`\n      <div class="tran'),
    # 881
    ('let r=Mn({stat',
     'let r=Dn({stat'),
    # 882
    ('id});return u`\n      <div',
     'id});return c`\n      <div'),
    # 883
    ('ndary,wt("reco',
     'ndary,St("reco'),
    # 884
    ('itionDetail(t,r){return u`\n      <div\n        cla',
     'itionDetail(t,r){return c`\n      <div\n        cla'),
    # 885
    ('|!t?m:u`\n    ',
     '|!t?m:c`\n    '),
    # 886
    ('oString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:u`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(i=>u`<span class="diagnostic-chip">${i.label}: ${i.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndRestoreButton(t,r,a,i){let o=this._confirmEndRestore;return u`\n      <button\n        class="end-restore-button ${a?"secondary":""} ${o?"confirming":""}"\n        ?disabled=${!i}\n        @click=${()=>this._handleEndRestoreC',
     'oString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:c`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(i=>c`<span class="diagnostic-chip">${i.label}: ${i.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndRestoreButton(t,r,a,i){let o=this._confirmEndRestore;return c`\n      <button\n        class="end-restore-button ${a?"secondary":""} ${o?"confirming":""}"\n        ?disabled=${!i}\n        @click=${()=>this._handleEndRestoreC'),
    # 887
    ('  ${o?u`<span',
     '  ${o?c`<span'),
    # 888
    ('="confirm-progress" style="animation-duration:${at}ms"></span>`:m}\n      </button>\n    `}_handleEn',
     '="confirm-progress" style="animation-duration:${st}ms"></span>`:m}\n      </button>\n    `}_handleEn'),
    # 889
    ('e=!1},at);retu',
     'e=!1},st);retu'),
    # 890
    ('p=!1},at);retu',
     'p=!1},st);retu'),
    # 891
    ('ntity,c=i>a?M',
     'ntity,d=i>a?M'),
    # 892
    (')):0;return u`\n      <div',
     ')):0;return c`\n      <div'),
    # 893
    ('ill:${c}%"\n  ',
     'ill:${d}%"\n  '),
    # 894
    ('   @input=${d=>{let p=Number(d.target.valu',
     '   @input=${u=>{let p=Number(u.target.valu'),
    # 895
    ('  @change=${d=>{let p=Number(d.target.valu',
     '  @change=${u=>{let p=Number(u.target.valu'),
    # 896
    ('napshot_valid)),s=this._entityState(t.status),l=et({active:r,armed:a,operationInProgress:i,snapsho',
     'napshot_valid)),s=this._entityState(t.status),l=tt({active:r,armed:a,operationInProgress:i,snapsho'),
    # 897
    (');let c=t.schedule,d=c?y(this._entityState(c.armed)):null,p=xt(l,d),v=this._freePowerVisualStateForInterlock(),b=Ie(l,v),g=b?"interlocked":p,E=b?St("Free Power",v):void 0,_=this._entity(t.export_power),R=this._entity(t.stop_soc),x=this._entity(t.duration),D=this._pendingDumpPower??S(_?.state),P=this._pendingDumpStopSoc??S(R?.state),W=this._pendingDumpDuration??S(x?.state),f=this._dumpIconFor(g),w=yt(g);return u`\n    ',
     ');let d=t.schedule,u=d?y(this._entityState(d.armed)):null,p=Et(l,u),v=this._freePowerVisualStateForInterlock(),b=$e(l,v),g=b?"interlocked":p,E=b?Mt("Free Power",v):void 0,_=this._entity(t.export_power),R=this._entity(t.stop_soc),x=this._entity(t.duration),D=this._pendingDumpPower??S(_?.state),P=this._pendingDumpStopSoc??S(R?.state),W=this._pendingDumpDuration??S(x?.state),f=this._dumpIconFor(g),w=kt(g);return c`\n    '),
    # 898
    ('    ${c&&d===!0?',
     '    ${d&&u===!0?'),
    # 899
    ('enderDumpScheduleBanner(c):m}\n          ${b?this.',
     'enderDumpScheduleBanner(d):m}\n          ${b?this.'),
    # 900
    ('ll(){return u`\n      <div',
     'll(){return c`\n      <div'),
    # 901
    ('mpUnavailable(t){return u`\n      <div class="tile',
     'mpUnavailable(t){return c`\n      <div class="tile'),
    # 902
    ('._dumpMode:"now";return u`\n      ${a?this._render',
     '._dumpMode:"now";return c`\n      ${a?this._render'),
    # 903
    ('dumpMode==="now";return u`\n      <div class="mode',
     'dumpMode==="now";return c`\n      <div class="mode'),
    # 904
    (',r){let a=t==="armed",i=$e(xn(t),r.interlocked),o=$e(yn(t),r.interlocked);return u`\n      <p class="tile-d',
     ',r){let a=t==="armed",i=Le(Rn(t),r.interlocked),o=Le(Pn(t),r.interlocked);return c`\n      <p class="tile-d'),
    # 905
    ('edPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:ne,disabled:r.interlocked,onPreview:s=>this._pendingDumpPower=s,onCommit:s=>this._commitDumpNumber',
     'edPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:ae,disabled:r.interlocked,onPreview:s=>this._pendingDumpPower=s,onCommit:s=>this._commitDumpNumber'),
    # 906
    ('formatValue:we,disabled:r.',
     'formatValue:xe,disabled:r.'),
    # 907
    ('rationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:ge,disabled:r.interlocked,onPreview:s=>this._pendingDumpDuration=s,onCommit:s=>this._commitDumpNum',
     'rationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:be,disabled:r.interlocked,onPreview:s=>this._pendingDumpDuration=s,onCommit:s=>this._commitDumpNum'),
    # 908
    ('rPanel(t){let r=y(this._entityState(t.armed)),a=Pt(r),i=this._entityState(t.start),o=fe(i),s=this._entity(t.duration),l=this._entity(t.power),c=this._entity(t.stop_soc),d=this._entityState(t.last_result),p=this._pendingDumpScheduleDuration??S(s?.state),v=this._pendingDumpSchedulePower??S(l?.state),b=this._pendingDumpScheduleStopSoc??S(c?.state),g=Mt(d)||!!d&&/^FAILED/i.test(d.trim()),E=Rt(d),_=!!l&&!!s&&!!c&&r!==null,R=_&&!a&&o!==null&&o.getTime()>this._nowMs;return u`\n      <p class="tile-description">Stage a futu',
     'rPanel(t){let r=y(this._entityState(t.armed)),a=Ct(r),i=this._entityState(t.start),o=ge(i),s=this._entity(t.duration),l=this._entity(t.power),d=this._entity(t.stop_soc),u=this._entityState(t.last_result),p=this._pendingDumpScheduleDuration??S(s?.state),v=this._pendingDumpSchedulePower??S(l?.state),b=this._pendingDumpScheduleStopSoc??S(d?.state),g=Tt(u)||!!u&&/^FAILED/i.test(u.trim()),E=At(u),_=!!l&&!!s&&!!d&&r!==null,R=_&&!a&&o!==null&&o.getTime()>this._nowMs;return c`\n      <p class="tile-description">Stage a futu'),
    # 909
    ('ackStep:100,formatValue:ne,disabled:a||!l,onPrevie',
     'ackStep:100,formatValue:ae,disabled:a||!l,onPrevie'),
    # 910
    ('ntity:c,value',
     'ntity:d,value'),
    # 911
    ('formatValue:we,disabled:a||!c,onPreview:x',
     'formatValue:xe,disabled:a||!d,onPreview:x'),
    # 912
    ('in:1,fallbackMax:240,fallbackStep:1,formatValue:ge,disabled:a||!s,onPreview:x=>this._pendingDumpSc',
     'in:1,fallbackMax:240,fallbackStep:1,formatValue:be,disabled:a||!s,onPreview:x=>this._pendingDumpSc'),
    # 913
    ('${_?m:u`<p cl',
     '${_?m:c`<p cl'),
    # 914
    ('>`}\n      ${d?u`<p class="f',
     '>`}\n      ${u?c`<p class="f'),
    # 915
    ('||E?"is-warning":""}">${d}</p>`:m}\n\n      <div cl',
     '||E?"is-warning":""}">${u}</p>`:m}\n\n      <div cl'),
    # 916
    ('!R}\n          @click=${()=>this._callServiceObj(At(t.armed))}\n        >\n          <ha-icon icon="m',
     '!R}\n          @click=${()=>this._callServiceObj(Nt(t.armed))}\n        >\n          <ha-icon icon="m'),
    # 917
    ('let r=fe(this.',
     'let r=ge(this.'),
    # 918
    ('.power)),o=S(this._entityState(t.stop_soc)),s=r?Le(r.getTime(),this._nowMs):null;return u`\n      <div class="schedule-banner">\n        <h',
     '.power)),o=S(this._entityState(t.stop_soc)),s=r?We(r.getTime(),this._nowMs):null;return c`\n      <div class="schedule-banner">\n        <h'),
    # 919
    ('  ${r?Ot(r):"-',
     '  ${r?$t(r):"-'),
    # 920
    ('} \u2022 ${ne(i)} \u2022',
     '} \u2022 ${ae(i)} \u2022'),
    # 921
    ('    ${we(o)} \u2022 ${ge(a)}\n ',
     '    ${xe(o)} \u2022 ${be(a)}\n '),
    # 922
    ('e="button"\n          class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Ct(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_commitDumpSchedule',
     'e="button"\n          class="schedule-cancel-button"\n          @click=${()=>this._callServiceObj(Ot(t.cancel))}\n        >\n          Cancel\n        </button>\n      </div>\n    `}_commitDumpSchedule'),
    # 923
    ('=r,this._callServiceObj(Dt(a,r))}_renderDumpLastEn',
     '=r,this._callServiceObj(It(a,r))}_renderDumpLastEn'),
    # 924
    ('le"?m:u`<p cl',
     'le"?m:c`<p cl'),
    # 925
    ('State(t.dump.ends_at),a=fe(r),i=a?Le(a.getTime(),this._nowMs',
     'State(t.dump.ends_at),a=ge(r),i=a?We(a.getTime(),this._nowMs'),
    # 926
    ('c)),s=Sn(S(thi',
     'c)),s=Tn(S(thi'),
    # 927
    ('xt),l=En(S(thi',
     'xt),l=An(S(thi'),
    # 928
    ('ext);return u`\n      <div ',
     'ext);return c`\n      <div '),
    # 929
    ('get ${ne(s)} e',
     'get ${ae(s)} e'),
    # 930
    ('ry: ${we(o)} \u2022',
     'ry: ${xe(o)} \u2022'),
    # 931
    (' at ${we(l)}\n ',
     ' at ${xe(l)}\n '),
    # 932
    (' Now",tt("acti',
     ' Now",nt("acti'),
    # 933
    ('y(t){return u`\n      ${th',
     'y(t){return c`\n      ${th'),
    # 934
    (' Now",tt("defe',
     ' Now",nt("defe'),
    # 935
    ('cept&&kn(t.sta',
     'cept&&Cn(t.sta'),
    # 936
    ('lid);return u`\n      <div',
     'lid);return c`\n      <div'),
    # 937
    (' Now",tt("reco',
     ' Now",nt("reco'),
    # 938
    ('ate);return u`\n      <div',
     'ate);return c`\n      <div'),
    # 939
    ('able"?u`<p cl',
     'able"?c`<p cl'),
    # 940
    ('oString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:u`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(i=>u`<span class="diagnostic-chip">${i.label}: ${i.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndDumpButton(t,r,a){let i=this._confirmEndDump;return u`\n      <button\n        class="end-restore-button ${i?"confirming":""}"\n        ?disabled=${!a}\n        @click=${()=>this._handleEndDumpClick(t)}\n      >\n      ',
     'oString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:c`\n      <details class="diagnostics-details">\n        <summary>Details</summary>\n        <div class="diagnostics-row">\n          ${r.map(i=>c`<span class="diagnostic-chip">${i.label}: ${i.value}</span>`)}\n        </div>\n      </details>\n    `}_renderEndDumpButton(t,r,a){let i=this._confirmEndDump;return c`\n      <button\n        class="end-restore-button ${i?"confirming":""}"\n        ?disabled=${!a}\n        @click=${()=>this._handleEndDumpClick(t)}\n      >\n      '),
    # 941
    ('  ${i?u`<span',
     '  ${i?c`<span'),
    # 942
    ('="confirm-progress" style="animation-duration:${at}ms"></span>`:m}\n      </button>\n    `}};C.styles=[_r,Pr,de`\n    :host {\n      /* Container query, not a vi',
     '="confirm-progress" style="animation-duration:${st}ms"></span>`:m}\n      </button>\n    `}};C.styles=[kr,zr,ne`\n    :host {\n      /* Container query, not a vi'),
    # 943
    ('`],I([Je({attr',
     '`],I([Qe({attr'),
    # 944
    (',C=I([bn("ecco',
     ',C=I([Sn("ecco'),
)


def pre_gac1_bundle(text: str) -> str:
    """frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js with exactly gac1's edits undone (a frozen reverter of chain entry gac1, PEX): its text as of the entry before."""
    return _revert(text, DIST_EDITS, DIST_REL)


pre_gac1_bundle.edits = DIST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_gac1_bundle(text: str) -> str:
    """Applies gac1's edits to frontend/ecco-energy-actions-card/dist/ecco-energy-actions-card.js as of the entry before (the round trip)."""
    return _apply(text, DIST_EDITS, DIST_REL)


# Every frozen file gac1 edits, with its reverter (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    DIST_REL: pre_gac1_bundle,
}
