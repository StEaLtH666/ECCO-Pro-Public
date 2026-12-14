var ka=Object.defineProperty;var Ra=Object.getOwnPropertyDescriptor;var W=(e,n,t,r)=>{for(var a=r>1?void 0:r?Ra(n,t):n,o=e.length-1,i;o>=0;o--)(i=e[o])&&(a=(r?i(n,t,a):i(a))||a);return r&&a&&ka(n,t,a),a};var Je=globalThis,Qe=Je.ShadowRoot&&(Je.ShadyCSS===void 0||Je.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,bt=Symbol(),bn=new WeakMap,Ce=class{constructor(n,t,r){if(this._$cssResult$=!0,r!==bt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=n,this.t=t}get styleSheet(){let n=this.o,t=this.t;if(Qe&&n===void 0){let r=t!==void 0&&t.length===1;r&&(n=bn.get(t)),n===void 0&&((this.o=n=new CSSStyleSheet).replaceSync(this.cssText),r&&bn.set(t,n))}return n}toString(){return this.cssText}},vn=e=>new Ce(typeof e=="string"?e:e+"",void 0,bt),J=(e,...n)=>{let t=e.length===1?e[0]:n.reduce((r,a,o)=>r+(i=>{if(i._$cssResult$===!0)return i.cssText;if(typeof i=="number")return i;throw Error("Value passed to 'css' function must be a 'css' function result: "+i+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(a)+e[o+1],e[0]);return new Ce(t,e,bt)},_n=(e,n)=>{if(Qe)e.adoptedStyleSheets=n.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of n){let r=document.createElement("style"),a=Je.litNonce;a!==void 0&&r.setAttribute("nonce",a),r.textContent=t.cssText,e.appendChild(r)}},vt=Qe?e=>e:e=>e instanceof CSSStyleSheet?(n=>{let t="";for(let r of n.cssRules)t+=r.cssText;return vn(t)})(e):e;var{is:Ma,defineProperty:Ta,getOwnPropertyDescriptor:Aa,getOwnPropertyNames:Pa,getOwnPropertySymbols:Ca,getPrototypeOf:Da}=Object,Ze=globalThis,wn=Ze.trustedTypes,Na=wn?wn.emptyScript:"",Oa=Ze.reactiveElementPolyfillSupport,De=(e,n)=>e,Ne={toAttribute(e,n){switch(n){case Boolean:e=e?Na:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,n){let t=e;switch(n){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},et=(e,n)=>!Ma(e,n),xn={attribute:!0,type:String,converter:Ne,reflect:!1,useDefault:!1,hasChanged:et};Symbol.metadata??=Symbol("metadata"),Ze.litPropertyMetadata??=new WeakMap;var ae=class extends HTMLElement{static addInitializer(n){this._$Ei(),(this.l??=[]).push(n)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(n,t=xn){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(n)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(n,t),!t.noAccessor){let r=Symbol(),a=this.getPropertyDescriptor(n,r,t);a!==void 0&&Ta(this.prototype,n,a)}}static getPropertyDescriptor(n,t,r){let{get:a,set:o}=Aa(this.prototype,n)??{get(){return this[t]},set(i){this[t]=i}};return{get:a,set(i){let s=a?.call(this);o?.call(this,i),this.requestUpdate(n,s,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(n){return this.elementProperties.get(n)??xn}static _$Ei(){if(this.hasOwnProperty(De("elementProperties")))return;let n=Da(this);n.finalize(),n.l!==void 0&&(this.l=[...n.l]),this.elementProperties=new Map(n.elementProperties)}static finalize(){if(this.hasOwnProperty(De("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(De("properties"))){let t=this.properties,r=[...Pa(t),...Ca(t)];for(let a of r)this.createProperty(a,t[a])}let n=this[Symbol.metadata];if(n!==null){let t=litPropertyMetadata.get(n);if(t!==void 0)for(let[r,a]of t)this.elementProperties.set(r,a)}this._$Eh=new Map;for(let[t,r]of this.elementProperties){let a=this._$Eu(t,r);a!==void 0&&this._$Eh.set(a,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(n){let t=[];if(Array.isArray(n)){let r=new Set(n.flat(1/0).reverse());for(let a of r)t.unshift(vt(a))}else n!==void 0&&t.push(vt(n));return t}static _$Eu(n,t){let r=t.attribute;return r===!1?void 0:typeof r=="string"?r:typeof n=="string"?n.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(n=>this.enableUpdating=n),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(n=>n(this))}addController(n){(this._$EO??=new Set).add(n),this.renderRoot!==void 0&&this.isConnected&&n.hostConnected?.()}removeController(n){this._$EO?.delete(n)}_$E_(){let n=new Map,t=this.constructor.elementProperties;for(let r of t.keys())this.hasOwnProperty(r)&&(n.set(r,this[r]),delete this[r]);n.size>0&&(this._$Ep=n)}createRenderRoot(){let n=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return _n(n,this.constructor.elementStyles),n}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(n=>n.hostConnected?.())}enableUpdating(n){}disconnectedCallback(){this._$EO?.forEach(n=>n.hostDisconnected?.())}attributeChangedCallback(n,t,r){this._$AK(n,r)}_$ET(n,t){let r=this.constructor.elementProperties.get(n),a=this.constructor._$Eu(n,r);if(a!==void 0&&r.reflect===!0){let o=(r.converter?.toAttribute!==void 0?r.converter:Ne).toAttribute(t,r.type);this._$Em=n,o==null?this.removeAttribute(a):this.setAttribute(a,o),this._$Em=null}}_$AK(n,t){let r=this.constructor,a=r._$Eh.get(n);if(a!==void 0&&this._$Em!==a){let o=r.getPropertyOptions(a),i=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:Ne;this._$Em=a;let s=i.fromAttribute(t,o.type);this[a]=s??this._$Ej?.get(a)??s,this._$Em=null}}requestUpdate(n,t,r,a=!1,o){if(n!==void 0){let i=this.constructor;if(a===!1&&(o=this[n]),r??=i.getPropertyOptions(n),!((r.hasChanged??et)(o,t)||r.useDefault&&r.reflect&&o===this._$Ej?.get(n)&&!this.hasAttribute(i._$Eu(n,r))))return;this.C(n,t,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(n,t,{useDefault:r,reflect:a,wrapped:o},i){r&&!(this._$Ej??=new Map).has(n)&&(this._$Ej.set(n,i??t??this[n]),o!==!0||i!==void 0)||(this._$AL.has(n)||(this.hasUpdated||r||(t=void 0),this._$AL.set(n,t)),a===!0&&this._$Em!==n&&(this._$Eq??=new Set).add(n))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let n=this.scheduleUpdate();return n!=null&&await n,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[a,o]of this._$Ep)this[a]=o;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[a,o]of r){let{wrapped:i}=o,s=this[a];i!==!0||this._$AL.has(a)||s===void 0||this.C(a,void 0,o,s)}}let n=!1,t=this._$AL;try{n=this.shouldUpdate(t),n?(this.willUpdate(t),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(t)):this._$EM()}catch(r){throw n=!1,this._$EM(),r}n&&this._$AE(t)}willUpdate(n){}_$AE(n){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(n)),this.updated(n)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(n){return!0}update(n){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(n){}firstUpdated(n){}};ae.elementStyles=[],ae.shadowRootOptions={mode:"open"},ae[De("elementProperties")]=new Map,ae[De("finalized")]=new Map,Oa?.({ReactiveElement:ae}),(Ze.reactiveElementVersions??=[]).push("2.1.2");var kt=globalThis,yn=e=>e,tt=kt.trustedTypes,Sn=tt?tt.createPolicy("lit-html",{createHTML:e=>e}):void 0,An="$lit$",ce=`lit$${Math.random().toFixed(9).slice(2)}$`,Pn="?"+ce,Ia=`<${Pn}>`,ge=document,Ie=()=>ge.createComment(""),$e=e=>e===null||typeof e!="object"&&typeof e!="function",Rt=Array.isArray,$a=e=>Rt(e)||typeof e?.[Symbol.iterator]=="function",_t=`[ 	
\f\r]`,Oe=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,En=/-->/g,kn=/>/g,he=RegExp(`>|${_t}(?:([^\\s"'>=/]+)(${_t}*=${_t}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Rn=/'/g,Mn=/"/g,Cn=/^(?:script|style|textarea|title)$/i,Mt=e=>(n,...t)=>({_$litType$:e,strings:n,values:t}),d=Mt(1),ss=Mt(2),ls=Mt(3),be=Symbol.for("lit-noChange"),m=Symbol.for("lit-nothing"),Tn=new WeakMap,fe=ge.createTreeWalker(ge,129);function Dn(e,n){if(!Rt(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return Sn!==void 0?Sn.createHTML(n):n}var La=(e,n)=>{let t=e.length-1,r=[],a,o=n===2?"<svg>":n===3?"<math>":"",i=Oe;for(let s=0;s<t;s++){let l=e[s],c,u,p=-1,v=0;for(;v<l.length&&(i.lastIndex=v,u=i.exec(l),u!==null);)v=i.lastIndex,i===Oe?u[1]==="!--"?i=En:u[1]!==void 0?i=kn:u[2]!==void 0?(Cn.test(u[2])&&(a=RegExp("</"+u[2],"g")),i=he):u[3]!==void 0&&(i=he):i===he?u[0]===">"?(i=a??Oe,p=-1):u[1]===void 0?p=-2:(p=i.lastIndex-u[2].length,c=u[1],i=u[3]===void 0?he:u[3]==='"'?Mn:Rn):i===Mn||i===Rn?i=he:i===En||i===kn?i=Oe:(i=he,a=void 0);let b=i===he&&e[s+1].startsWith("/>")?" ":"";o+=i===Oe?l+Ia:p>=0?(r.push(c),l.slice(0,p)+An+l.slice(p)+ce+b):l+ce+(p===-2?s:b)}return[Dn(e,o+(e[t]||"<?>")+(n===2?"</svg>":n===3?"</math>":"")),r]},Le=class e{constructor({strings:n,_$litType$:t},r){let a;this.parts=[];let o=0,i=0,s=n.length-1,l=this.parts,[c,u]=La(n,t);if(this.el=e.createElement(c,r),fe.currentNode=this.el.content,t===2||t===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(a=fe.nextNode())!==null&&l.length<s;){if(a.nodeType===1){if(a.hasAttributes())for(let p of a.getAttributeNames())if(p.endsWith(An)){let v=u[i++],b=a.getAttribute(p).split(ce),h=/([.?@])?(.*)/.exec(v);l.push({type:1,index:o,name:h[2],strings:b,ctor:h[1]==="."?xt:h[1]==="?"?yt:h[1]==="@"?St:Se}),a.removeAttribute(p)}else p.startsWith(ce)&&(l.push({type:6,index:o}),a.removeAttribute(p));if(Cn.test(a.tagName)){let p=a.textContent.split(ce),v=p.length-1;if(v>0){a.textContent=tt?tt.emptyScript:"";for(let b=0;b<v;b++)a.append(p[b],Ie()),fe.nextNode(),l.push({type:2,index:++o});a.append(p[v],Ie())}}}else if(a.nodeType===8)if(a.data===Pn)l.push({type:2,index:o});else{let p=-1;for(;(p=a.data.indexOf(ce,p+1))!==-1;)l.push({type:7,index:o}),p+=ce.length-1}o++}}static createElement(n,t){let r=ge.createElement("template");return r.innerHTML=n,r}};function ye(e,n,t=e,r){if(n===be)return n;let a=r!==void 0?t._$Co?.[r]:t._$Cl,o=$e(n)?void 0:n._$litDirective$;return a?.constructor!==o&&(a?._$AO?.(!1),o===void 0?a=void 0:(a=new o(e),a._$AT(e,t,r)),r!==void 0?(t._$Co??=[])[r]=a:t._$Cl=a),a!==void 0&&(n=ye(e,a._$AS(e,n.values),a,r)),n}var wt=class{constructor(n,t){this._$AV=[],this._$AN=void 0,this._$AD=n,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(n){let{el:{content:t},parts:r}=this._$AD,a=(n?.creationScope??ge).importNode(t,!0);fe.currentNode=a;let o=fe.nextNode(),i=0,s=0,l=r[0];for(;l!==void 0;){if(i===l.index){let c;l.type===2?c=new We(o,o.nextSibling,this,n):l.type===1?c=new l.ctor(o,l.name,l.strings,this,n):l.type===6&&(c=new Et(o,this,n)),this._$AV.push(c),l=r[++s]}i!==l?.index&&(o=fe.nextNode(),i++)}return fe.currentNode=ge,a}p(n){let t=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(n,r,t),t+=r.strings.length-2):r._$AI(n[t])),t++}},We=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(n,t,r,a){this.type=2,this._$AH=m,this._$AN=void 0,this._$AA=n,this._$AB=t,this._$AM=r,this.options=a,this._$Cv=a?.isConnected??!0}get parentNode(){let n=this._$AA.parentNode,t=this._$AM;return t!==void 0&&n?.nodeType===11&&(n=t.parentNode),n}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(n,t=this){n=ye(this,n,t),$e(n)?n===m||n==null||n===""?(this._$AH!==m&&this._$AR(),this._$AH=m):n!==this._$AH&&n!==be&&this._(n):n._$litType$!==void 0?this.$(n):n.nodeType!==void 0?this.T(n):$a(n)?this.k(n):this._(n)}O(n){return this._$AA.parentNode.insertBefore(n,this._$AB)}T(n){this._$AH!==n&&(this._$AR(),this._$AH=this.O(n))}_(n){this._$AH!==m&&$e(this._$AH)?this._$AA.nextSibling.data=n:this.T(ge.createTextNode(n)),this._$AH=n}$(n){let{values:t,_$litType$:r}=n,a=typeof r=="number"?this._$AC(n):(r.el===void 0&&(r.el=Le.createElement(Dn(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===a)this._$AH.p(t);else{let o=new wt(a,this),i=o.u(this.options);o.p(t),this.T(i),this._$AH=o}}_$AC(n){let t=Tn.get(n.strings);return t===void 0&&Tn.set(n.strings,t=new Le(n)),t}k(n){Rt(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,r,a=0;for(let o of n)a===t.length?t.push(r=new e(this.O(Ie()),this.O(Ie()),this,this.options)):r=t[a],r._$AI(o),a++;a<t.length&&(this._$AR(r&&r._$AB.nextSibling,a),t.length=a)}_$AR(n=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);n!==this._$AB;){let r=yn(n).nextSibling;yn(n).remove(),n=r}}setConnected(n){this._$AM===void 0&&(this._$Cv=n,this._$AP?.(n))}},Se=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(n,t,r,a,o){this.type=1,this._$AH=m,this._$AN=void 0,this.element=n,this.name=t,this._$AM=a,this.options=o,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=m}_$AI(n,t=this,r,a){let o=this.strings,i=!1;if(o===void 0)n=ye(this,n,t,0),i=!$e(n)||n!==this._$AH&&n!==be,i&&(this._$AH=n);else{let s=n,l,c;for(n=o[0],l=0;l<o.length-1;l++)c=ye(this,s[r+l],t,l),c===be&&(c=this._$AH[l]),i||=!$e(c)||c!==this._$AH[l],c===m?n=m:n!==m&&(n+=(c??"")+o[l+1]),this._$AH[l]=c}i&&!a&&this.j(n)}j(n){n===m?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,n??"")}},xt=class extends Se{constructor(){super(...arguments),this.type=3}j(n){this.element[this.name]=n===m?void 0:n}},yt=class extends Se{constructor(){super(...arguments),this.type=4}j(n){this.element.toggleAttribute(this.name,!!n&&n!==m)}},St=class extends Se{constructor(n,t,r,a,o){super(n,t,r,a,o),this.type=5}_$AI(n,t=this){if((n=ye(this,n,t,0)??m)===be)return;let r=this._$AH,a=n===m&&r!==m||n.capture!==r.capture||n.once!==r.once||n.passive!==r.passive,o=n!==m&&(r===m||a);a&&this.element.removeEventListener(this.name,this,r),o&&this.element.addEventListener(this.name,this,n),this._$AH=n}handleEvent(n){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,n):this._$AH.handleEvent(n)}},Et=class{constructor(n,t,r){this.element=n,this.type=6,this._$AN=void 0,this._$AM=t,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(n){ye(this,n)}};var Wa=kt.litHtmlPolyfillSupport;Wa?.(Le,We),(kt.litHtmlVersions??=[]).push("3.3.3");var Nn=(e,n,t)=>{let r=t?.renderBefore??n,a=r._$litPart$;if(a===void 0){let o=t?.renderBefore??null;r._$litPart$=a=new We(n.insertBefore(Ie(),o),o,void 0,t??{})}return a._$AI(e),a};var Tt=globalThis,de=class extends ae{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let n=super.createRenderRoot();return this.renderOptions.renderBefore??=n.firstChild,n}update(n){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(n),this._$Do=Nn(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return be}};de._$litElement$=!0,de.finalized=!0,Tt.litElementHydrateSupport?.({LitElement:de});var Fa=Tt.litElementPolyfillSupport;Fa?.({LitElement:de});(Tt.litElementVersions??=[]).push("4.2.2");var On=e=>(n,t)=>{t!==void 0?t.addInitializer(()=>{customElements.define(e,n)}):customElements.define(e,n)};var Ua={attribute:!0,type:String,converter:Ne,reflect:!1,hasChanged:et},Va=(e=Ua,n,t)=>{let{kind:r,metadata:a}=t,o=globalThis.litPropertyMetadata.get(a);if(o===void 0&&globalThis.litPropertyMetadata.set(a,o=new Map),r==="setter"&&((e=Object.create(e)).wrapped=!0),o.set(t.name,e),r==="accessor"){let{name:i}=t;return{set(s){let l=n.get.call(this);n.set.call(this,s),this.requestUpdate(i,l,e,!0,s)},init(s){return s!==void 0&&this.C(i,void 0,e,s),s}}}if(r==="setter"){let{name:i}=t;return function(s){let l=this[i];n.call(this,s),this.requestUpdate(i,l,e,!0,s)}}throw Error("Unsupported decorator location: "+r)};function nt(e){return(n,t)=>typeof t=="object"?Va(e,n,t):((r,a,o)=>{let i=a.hasOwnProperty(o);return a.constructor.createProperty(o,r),i?Object.getOwnPropertyDescriptor(a,o):void 0})(e,n,t)}function V(e){return nt({...e,state:!0,attribute:!1})}var At="Energy Actions";var Ga=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,Ha=/DEFERRED/i,Ba=/^(RESTORING|STARTING|ACTIVATION VERIFY)/i;function at(e){let{active:n,armed:t,operationInProgress:r,statusText:a}=e;return n===null||t===null||r===null?"unavailable":a&&Ga.test(a)?"recovery_attention":a&&Ha.test(a)?"deferred":a&&Ba.test(a)?"busy":n?"active":r?"busy":t?"armed":"ready"}function In(e){return e==="armed"}function Pt(e){return e!=="busy"&&e!=="unavailable"}function $n(e){return e==="ready"||e==="armed"}var Ka={unavailable:"Unavailable",recovery_attention:"Attention Needed",deferred:"Waiting For Inverter",busy:"Working",active:"Active",armed:"Armed",ready:"Ready"};function Ln(e){return Ka[e]}var ja=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|ACCEPT REFUSED|Recovery Arm first|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,za=/DEFERRED/i,Ya=/^(RESTORING|STARTING)/i;function ot(e){let{active:n,armed:t,operationInProgress:r,snapshotValid:a,statusText:o}=e;return n===null||t===null||r===null||a===null?"unavailable":o&&ja.test(o)?"recovery_attention":o&&za.test(o)?"deferred":o&&Ya.test(o)?"busy":n?"active":r?"busy":a?"deferred":t?"armed":"ready"}function Wn(e){return e==="armed"}function it(e){return e!=="busy"&&e!=="unavailable"}function Fn(e){return e==="ready"||e==="armed"}var qa={unavailable:"Unavailable",recovery_attention:"Attention Needed",deferred:"Waiting For Inverter",busy:"Working",active:"Active",armed:"Armed",ready:"Ready"};function Xa(e){return qa[e]}function Ct(e,n){return e==="ready"&&n===!0?"scheduled":e}function Dt(e){return e==="scheduled"?"Scheduled":e==="interlocked"?"Interlocked":Xa(e)}var Ja=/target (\d+)\s*W export/i,Qa=/Stop SOC (\d+)\s*%/i;function Un(e,n){if(e!==null&&Number.isFinite(e))return e;let t=n?Ja.exec(n):null;return t?Number(t[1]):null}function Vn(e,n){if(e!==null&&Number.isFinite(e))return e;let t=n?Qa.exec(n):null;return t?Number(t[1]):null}var Za=/OPERATOR DECISION REQUIRED|ACCEPT REFUSED|Recovery Arm first/i;function Gn(e,n){return n===!0&&!!e&&Za.test(e)}var eo=/RECOVERY BLOCKED|inverter writes? (?:are |is )?locked|deliberate recovery required/i,to=/START FAILED|ACTIVATION (?:VERIFY|WRITE) FAILED/i,no=/OPERATOR DECISION REQUIRED/i,ro=/press End Free Power|retry(?:ing)? restore/i,ao=/\bRECOVERY REQUIRED\b/i,oo=/snapshot retained/i,io=/RESTORE BLOCKED/i;function Hn(e){let n=e.statusText??"",t=e.snapshotValid;return eo.test(n)?{actionable:!1,actionLabel:null,secondary:!1,explanation:"Deliberate recovery is required - this will not clear on its own."}:to.test(n)&&t===!1?{actionable:!1,actionLabel:null,secondary:!1,explanation:"No saved snapshot is held - there is nothing to restore."}:no.test(n)&&ro.test(n)&&t===!0?{actionable:!0,actionLabel:"Retry End & Restore",secondary:!1,explanation:null}:ao.test(n)&&t===!0?{actionable:!0,actionLabel:"Restore Saved Settings",secondary:!1,explanation:null}:oo.test(n)&&t===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!0,explanation:null}:io.test(n)?t===!0?{actionable:!0,actionLabel:"Attempt Restore",secondary:!0,explanation:"Operator decision required - live inverter state matches neither the saved snapshot nor Free Power's intended state. Restoring is not guaranteed to resolve the mismatch."}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Operator decision required, and no confirmed snapshot is held to restore - review the inverter's live state directly."}:t===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!1,explanation:null}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Unable to confirm a saved snapshot is held - review the firmware status directly before acting."}}var so=new Set(["active","busy","recovery_attention","deferred"]);function lo(e){return e!==null&&so.has(e)}function Fe(e,n){return(e==="ready"||e==="armed")&&lo(n)}function Ue(e,n){return e&&!n}function Nt(e,n){switch(n){case"busy":return`${e} is restoring inverter state.`;case"recovery_attention":case"deferred":return`${e} requires recovery before this can be used.`;default:return`${e} currently owns inverter control.`}}var Bn=["recovery_attention","deferred","busy","active","armed","scheduled","interlocked","ready","unavailable"];function Kn(e){let n=Bn.indexOf(e);return n<0?Bn.length:n}function jn(e,n){return e!=="unavailable"||n!=="unavailable"}function Ot(e,n){return Kn(n)<Kn(e)?"dump_to_grid":"free_power"}function zn(e){switch(e){case"recovery_attention":return"fault";case"busy":case"deferred":return"warning";case"active":return"info";default:return"none"}}function Yn(e){switch(e){case"fault":return"fault";case"warning":return"warning";case"info":return"accent";default:return null}}function qn(e){return e==="dump_to_grid"?"Dump to Grid":"Free Power"}function Xn(e,n,t){let r=t?.trim()??"";return r?`${e}: ${n} - ${r}`:`${e}: ${n}`}function It(e){return e.armed===!0?"armed":"hidden"}function $t(e){return!!e&&/^REJECTED/i.test(e.trim())}function Lt(e){return!!e&&/^BLOCKED/i.test(e.trim())}function Wt(e){return e===!0}function Ft(e,n){return e==="ready"&&n==="armed"?"scheduled":e}function Ut(e){return{domain:"input_boolean",service:"turn_on",data:{entity_id:e}}}function Vt(e){return{domain:"script",service:"turn_on",data:{entity_id:e}}}function Jn(e,n){return{domain:"input_datetime",service:"set_datetime",data:{entity_id:e,datetime:n}}}function Gt(e,n){return{domain:"input_number",service:"set_value",data:{entity_id:e,value:n}}}function Qn(e,n){return n===null||!Number.isFinite(n)||n<=0?e:Math.min(e,n)}var co=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function ve(e){if(!e)return null;let n=co.exec(e.trim());if(!n)return null;let[,t,r,a,o,i,s]=n,l=new Date(Number(t),Number(r)-1,Number(a),Number(o),Number(i),Number(s));return Number.isNaN(l.getTime())?null:l}function Zn(e){let n=t=>t.toString().padStart(2,"0");return`${e.getFullYear()}-${n(e.getMonth()+1)}-${n(e.getDate())} ${n(e.getHours())}:${n(e.getMinutes())}:${n(e.getSeconds())}`}var uo=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],po=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function Ht(e){let n=uo[e.getDay()],t=e.getDate(),r=po[e.getMonth()],a=e.getHours().toString().padStart(2,"0"),o=e.getMinutes().toString().padStart(2,"0");return`${n} ${t} ${r} \u2022 ${a}:${o}`}function Ve(e,n){let t=e-n;if(t<=0)return null;let r=Math.floor(t/1e3),a=Math.floor(r/3600),o=Math.floor(r%3600/60),i=r%60;return a>0?`${a}h ${o}m`:o>0?`${o}m ${i.toString().padStart(2,"0")}s`:`${i}s`}function oe(e){return e==null||Number.isNaN(e)?"--":Math.abs(e)>=1e3?`${(e/1e3).toFixed(2)} kW`:`${e.toFixed(0)} W`}function _e(e){if(e==null||Number.isNaN(e))return"--";let n=Math.round(e);if(n<60)return`${n} min`;let t=Math.floor(n/60),r=n%60;return r===0?`${t}h`:`${t}h ${r}m`}function Ee(e){return e==null||Number.isNaN(e)?"--":`${Math.round(e)}%`}function E(e){if(e==null||e==="unknown"||e==="unavailable"||e==="")return null;let n=Number(e);return Number.isFinite(n)?n:null}function S(e){return e==null||e==="unknown"||e==="unavailable"||e===""?null:e==="on"}function ie(e){return(Math.round(e)%1440+1440)%1440}function K(e,n){return ie(n-e)}function j(e){let n=ie(e),t=r=>(r<10?"0":"")+r;return t(Math.floor(n/60))+":"+t(n%60)}function Ge(e){return Number.isInteger(e)&&e>=0&&e<1440&&e%5===0}var er=Object.freeze({changeAtMin:0,deltaMin:0});function tr(e){return e.deltaMin!==0}function He(e,n,t){if(t.deltaMin===0||n<=0)return n;let r=K(e,t.changeAtMin);return r>0&&r<n?n-t.deltaMin:n}function nr(e,n){for(let t=0;t<=n;t+=5)if(ie(e+t)<180)return!0;return!1}var ol=Object.freeze({owner:3,intelligence:2,native:1}),Bt=["MISMATCH","PROPOSED","ARMED","EXECUTING","APPLIED_VERIFIED"],g=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),te={"charge.targetSoc":{label:"Charge target",unit:"%",min:g.chargeTargetMin,max:g.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:g.bufferMin,max:g.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:g.chargePowerMin,max:g.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:g.stopSocMin,max:g.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:g.exportPowerMin,max:g.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:g.exportDurationMin,max:g.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},ke=Object.freeze(Object.keys(te));function Be(e,n){if(!Object.prototype.hasOwnProperty.call(te,e))return{ok:!1,error:"Unknown setting."};let t=te[e];if(typeof n!="number"||!Number.isFinite(n))return{ok:!1,error:t.label+" needs a number."};if(t.time)return Ge(n)?{ok:!0,value:n}:{ok:!1,error:t.label+" must be a time on the 5-minute grid."};if(n<t.min)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC below "+t.min+" % is not available and is refused, not clamped."}:{ok:!1,error:t.label+" must be at least "+t.min+(t.unit?" "+t.unit:"")+"."};if(n>t.max)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC above "+t.max+" % is not available and is refused, not clamped."}:{ok:!1,error:t.label+" can be at most "+t.max+(t.unit?" "+t.unit:"")+"."};let r=(n-t.min)/t.step;return Math.abs(r-Math.round(r))>1e-9?{ok:!1,error:t.label+" moves in steps of "+t.step+(t.unit?" "+t.unit:"")+"."}:{ok:!0,value:n}}function rr(e,n="owner"){let t={};for(let r of ke){let a=Be(r,e[r]);if(!a.ok)throw new Error(r+": "+a.error);t[r]={value:a.value,source:n,revision:1,state:"PROPOSED",observed:null,proposal:null,external:null}}return{revision:1,fields:t}}function mo(e){return JSON.parse(JSON.stringify(e))}function F(e,n){return{ok:!1,settings:e,error:n,updates:[]}}function se(e,n,t){let r=t==="proposal"?n.proposal?.value:t==="external"?n.external?.value:n.value;return r===void 0?[]:te[e].views.map(o=>({view:o,path:e,kind:t,value:r,state:n.state,preview:n.state!=="APPLIED_VERIFIED"}))}function st(e,n){if(!Object.prototype.hasOwnProperty.call(te,n.path))return F(e,"Unknown setting.");let t=mo(e),r=t.fields[n.path],a=()=>++t.revision;switch(n.type){case"edit":{if(n.expectedRevision!==void 0&&n.expectedRevision!==e.revision)return F(e,"The settings changed (revision "+e.revision+") since this edit was prepared; reload and review.");let o=Be(n.path,n.value);return o.ok?r.state==="EXECUTING"?F(e,"An apply is in progress for this setting; it cannot be edited until it ends."):r.external?F(e,"The native side was changed outside ECCO; resolve that first (adopt it or keep the intended value)."):n.source==="intelligence"?o.value===r.value?{ok:!0,settings:e,updates:[]}:(r.proposal={value:o.value,revision:a()},{ok:!0,settings:t,updates:se(n.path,r,"proposal")}):o.value===r.value&&r.source==="owner"?{ok:!0,settings:e,updates:[]}:(r.value=o.value,r.source="owner",r.revision=a(),r.state=r.observed===o.value?"APPLIED_VERIFIED":"PROPOSED",r.proposal&&r.proposal.value===o.value&&(r.proposal=null),{ok:!0,settings:t,updates:se(n.path,r,"value")}):F(e,o.error)}case"adopt-proposal":return r.proposal?r.state==="EXECUTING"?F(e,"An apply is in progress for this setting."):r.external?F(e,"Resolve the external native change first."):(r.value=r.proposal.value,r.source="intelligence",r.proposal=null,r.revision=a(),r.state=r.observed===r.value?"APPLIED_VERIFIED":"PROPOSED",{ok:!0,settings:t,updates:se(n.path,r,"value")}):F(e,"There is no Intelligence proposal to adopt.");case"dismiss-proposal":return r.proposal?(r.proposal=null,a(),{ok:!0,settings:t,updates:[]}):F(e,"There is no Intelligence proposal to dismiss.");case"arm":return r.external?F(e,"Resolve the external native change before arming."):r.state!=="PROPOSED"&&r.state!=="MISMATCH"?F(e,"Only a proposed or mismatched setting can be armed (it is "+r.state+")."):(r.state="ARMED",a(),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"disarm":return r.state!=="ARMED"?F(e,"Only an armed setting can be disarmed."):(r.state="PROPOSED",a(),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"begin":return r.external?F(e,"Resolve the external native change before executing."):r.state!=="ARMED"?F(e,"Only an armed setting can start executing."):(r.state="EXECUTING",a(),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"fail":return r.state!=="EXECUTING"?F(e,"Only an executing setting can fail."):(r.state="MISMATCH",a(),{ok:!0,settings:t,updates:se(n.path,r,"value")});case"readback":{let o=r.observed,i=n.observed;return i!==null&&!Number.isFinite(i)?F(e,"A read-back must be a finite number or null."):i===o?{ok:!0,settings:e,updates:[]}:(r.observed=i,i===null?r.state==="APPLIED_VERIFIED"&&(r.state="PROPOSED"):i===r.value?(r.state="APPLIED_VERIFIED",r.external=null):r.state==="EXECUTING"?r.state="MISMATCH":(r.state==="APPLIED_VERIFIED"||r.state==="MISMATCH"||o!==null&&o!==i)&&(r.external={value:i,revision:t.revision+1},r.state==="APPLIED_VERIFIED"&&(r.state="MISMATCH")),a(),{ok:!0,settings:t,updates:se(n.path,r,r.external?"external":"value")})}case"resolve-external":{if(!r.external)return F(e,"There is no external change to resolve.");if(n.choice==="adopt-native"){let o=Be(n.path,r.external.value);if(!o.ok)return F(e,"The native value is outside what ECCO accepts ("+o.error+") and cannot be adopted; keep the intended value.");r.value=r.external.value,r.source="native",r.observed=r.external.value,r.state="APPLIED_VERIFIED"}else r.state="PROPOSED";return r.external=null,r.revision=a(),{ok:!0,settings:t,updates:se(n.path,r,"value")}}default:return F(e,"Unknown action.")}}function ar(e,n){let t=Bt.length-1;for(let r of n)t=Math.min(t,Bt.indexOf(e.fields[r].state));return Bt[t]??"MISMATCH"}function Re(e){if(!Array.isArray(e)||e.length!==g.slots)return{ok:!1,why:"the table does not have six slots"};for(let t of e){if(!t||!Ge(t.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(t.source!=="Grid"&&t.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(t.powerW)||!Number.isFinite(t.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let n=0;for(let t=0;t<g.slots;t++){let r=e[t].startMin,a=e[(t+1)%g.slots].startMin,o=K(r,a);if(o<g.minSlotMin)return{ok:!1,why:"slot "+(t+1)+" is shorter than 5 minutes"};n+=o}return n!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}function Kt(e,n){return e.startMin===n.startMin&&e.powerW===n.powerW&&e.targetSoc===n.targetSoc&&e.source===n.source}function or(e,n){return e.length===n.length&&e.every((t,r)=>Kt(t,n[r]))}var Ke=1440/5,ir=e=>e.source+"|"+e.powerW+"|"+e.targetSoc;function ho(e){let n=[];for(let t=0;t<Ke;t++){let r=t*5,a=e[0];for(let o=0;o<e.length;o++){let i=e[o],s=e[(o+1)%e.length];if(K(i.startMin,r)<K(i.startMin,s.startMin)){a=i;break}}n.push({powerW:a.powerW,targetSoc:a.targetSoc,source:a.source,from:null})}return n}function Q(e,n,t,r={}){let a=e.baseline.map(o=>({...o}));return{status:n,reasons:t,slots:a,slotReports:cr(a,a.map(()=>"native-fallback"),e.observed??null),fallback:!0,edits:[],intervals:[],refused:[],slotsNeeded:0,deferredToAfterClockChange:!1,...r}}function cr(e,n,t){return e.map((r,a)=>{let o=t&&t.length===e.length?t[a]:null,i=o===null?"PROPOSED":Kt(o,r)?"APPLIED_VERIFIED":"MISMATCH";return{index:a+1,intended:{...r},origin:n[a],observed:o?{...o}:null,state:i}})}function sr(e,n){let t=[];return n.forEach((r,a)=>{let o=e&&e.length===n.length?e[a]:null,i=["startMin","powerW","targetSoc","source"];for(let s of i)(o===null||o[s]!==r[s])&&t.push({slot:a+1,field:s,from:o===null?null:o[s],to:r[s]})}),t}function fo(e){return{powerW:e.powerW,targetSoc:e.targetSoc,source:e.action==="charge"?"Grid":"None",from:e.action}}function go(e){if(e.action!=="charge"&&e.action!=="export")return"unknown action";if(!Ge(e.startMin))return e.action+" start is not on the 5-minute grid";if(!Number.isInteger(e.durationMin)||e.durationMin<g.minSlotMin||e.durationMin%5!==0)return e.action+" duration must be a multiple of 5 minutes, at least 5";if(e.durationMin>=1440)return e.action+" cannot cover the whole day";if(e.action==="export"){if(!Number.isInteger(e.targetSoc)||e.targetSoc<g.stopSocMin||e.targetSoc>g.stopSocMax)return"export Stop SOC must be "+g.stopSocMin+"-"+g.stopSocMax+" %";if(e.powerW<g.exportPowerMin||e.powerW>g.exportPowerMax)return"export power is outside "+g.exportPowerMin+"-"+g.exportPowerMax+" W"}else{if(!Number.isFinite(e.targetSoc)||e.targetSoc<g.chargeTargetMin||e.targetSoc>g.chargeTargetMax)return"charge target SOC is outside "+g.chargeTargetMin+"-"+g.chargeTargetMax+" %";if(e.powerW<g.chargePowerMin||e.powerW>g.chargePowerMax)return"charge power is outside "+g.chargePowerMin+"-"+g.chargePowerMax+" W"}return null}function bo(e,n){let t=0;for(let r=0;r<e.length;r++)Kt(e[r],n[r])||t++;return t}function dr(e){let n=e.day??er,t=Math.max(5,e.handoverGapMin??5);if(e.transactionOwner)return Q(e,"REFUSED",["Single writer: "+e.transactionOwner+" owns the inverter right now; nothing is compiled until it ends and its restore is verified."]);let r=Re(e.baseline);if(!r.ok)return Q(e,"REFUSED",["The native baseline is not a valid six-slot day: "+r.why+"."]);if(e.observed){let f=Re(e.observed);if(!f.ok)return Q(e,"CONFLICT",["The observed inverter table is not a valid six-slot day: "+f.why+"; reconcile before planning."]);let w=e.lastApplied??e.baseline;if(!or(e.observed,w)){let P=sr(w,e.observed);return Q(e,"CONFLICT",["The inverter table differs from "+(e.lastApplied?"what ECCO last applied":"the owner's baseline")+" ("+P.length+" field(s), first: slot "+P[0].slot+" "+P[0].field+"). It looks edited outside ECCO; review and adopt it or restore before anything is compiled."])}}let a=[],o=e.intervals.filter(f=>f.action==="export"&&e.controlLocked!==!1?(a.push({action:"export",reason:"Control is locked (grid-loss lock): every export start is refused."}),!1):!0);for(let f of o){let w=go(f);if(w)return Q(e,"REFUSED",["Invalid derived interval: "+w+"."],{refused:a})}if(o.filter(f=>f.action==="charge").length>1||o.filter(f=>f.action==="export").length>1)return Q(e,"REFUSED",["Only one charge and one export interval can be derived per cycle."],{refused:a});let i=o.find(f=>f.action==="charge"),s=o.find(f=>f.action==="export");if(i&&s){let f=K(s.startMin+s.durationMin,i.startMin),w=K(i.startMin+i.durationMin,s.startMin);if(K(i.startMin,s.startMin)<i.durationMin||K(s.startMin,i.startMin)<s.durationMin)return Q(e,"REFUSED",["The export would overlap the charge window; the firmware refuses an export that touches a charge slot."],{refused:a});if(f<t||w<t)return Q(e,"REFUSED",["Fewer than "+t+" minutes between the export and the charge window; time is needed to restore and verify."],{refused:a})}let l=!1;if(tr(n)){for(let f of o){let w=ie(f.startMin+f.durationMin);(f.action==="export"?nr(f.startMin,f.durationMin):f.startMin<180||w<180)&&(l=!0)}if(l)return Q(e,"REFUSED",["Clock-change night: derived changes that start, end or run between 00:00 and 03:00 wait until the night is over; the native table keeps running unchanged."],{refused:a,deferredToAfterClockChange:!0})}let c=ho(e.baseline);for(let f of o){let w=fo(f);for(let P=0;P<f.durationMin;P+=5)c[(f.startMin+P)/5%Ke]={...w}}let u=[];for(let f=0;f<Ke;f++){let w=c[(f+Ke-1)%Ke];ir(w)!==ir(c[f])&&u.push(f*5)}u.length===0&&u.push(e.baseline[0].startMin);let p=u.length;if(p>g.slots)return Q(e,"INFEASIBLE",["Six native slots are not enough: this plan needs "+p+" distinct slots (changes at "+u.map(f=>j(f)).join(", ")+") and the inverter has exactly "+g.slots+". Nothing is truncated; the native table stays as it is."],{refused:a,slotsNeeded:p,intervals:lr(o,n)});let v=new Set(u);for(let f of e.baseline){if(u.length>=g.slots)break;v.has(f.startMin)||(u.push(f.startMin),v.add(f.startMin))}for(u.sort((f,w)=>f-w);u.length<g.slots;){let f=-1,w=0;for(let O=0;O<u.length;O++){let A=K(u[O],u[(O+1)%u.length])||1440;A>w&&(w=A,f=O)}let P=ie(u[f]+Math.floor(w/2/5)*5);u.push(P),u.sort((O,A)=>O-A)}let b=f=>c[f/5],h=u.map(f=>{let w=b(f);return{startMin:f,powerW:w.powerW,targetSoc:w.targetSoc,source:w.source}}),y=(f,w)=>{let P=K(f,w)||1440;for(let O=0;O<P;O+=5){let A=b(ie(f+O)).from;if(A)return A==="charge"?"derived:charge":"derived:export"}return"native-fallback"},_=0,R=1/0;for(let f=0;f<g.slots;f++){let w=h.map((O,A)=>h[(A+f)%g.slots]),P=bo(w,e.baseline);P<R&&(R=P,_=f)}let x=h.map((f,w)=>({...h[(w+_)%g.slots]})),C=h.map((f,w)=>{let P=(w+_)%g.slots;return y(h[P].startMin,h[(P+1)%g.slots].startMin)}),k=Re(x);if(!k.ok)return Q(e,"REFUSED",["Internal check failed ("+k.why+"); the native table stays as it is."],{refused:a});let D=or(x,e.baseline);return{status:"OK",reasons:a.map(f=>f.reason),slots:x,slotReports:cr(x,C,e.observed??null),fallback:D,edits:sr(e.observed??e.baseline,x),intervals:lr(o,n),refused:a,slotsNeeded:p,deferredToAfterClockChange:!1}}function lr(e,n){return e.map(t=>({action:t.action,startMin:t.startMin,wallMin:t.durationMin,elapsedMin:He(t.startMin,t.durationMin,n)}))}var ue=["hold_battery","skip_tonight","prepare_power_cut"];function ur(e,n,t,r){if(!ue.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(!Number.isFinite(n))return{ok:!1,error:"The current time is unknown; an override cannot be started without it.",code:"TIME_UNKNOWN"};let a=t??r.defaultExpiryMin[e];if(typeof a!="number"||!Number.isFinite(a))return{ok:!1,error:"An override needs an expiry; there is no open-ended override.",code:"EXPIRY_MISSING"};if(a<r.minExpiryMin)return{ok:!1,error:"The expiry must be at least "+r.minExpiryMin+" minutes.",code:"EXPIRY_BELOW_MIN"};let o=r.maxExpiryMin[e];if(a>o)return{ok:!1,error:"The expiry can be at most "+o+" minutes for this override.",code:"EXPIRY_ABOVE_CAP"};let i={kind:e,startedAtMin:n,expiresAtMin:n+a};if(e==="prepare_power_cut"){let s=r.powerCutReservePct;if(!Number.isFinite(s)||s<g.reserveMin||s>g.reserveMax)return{ok:!1,error:"The power-cut reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.",code:"POWER_CUT_RESERVE_RANGE"};i.reservePct=s}return{ok:!0,override:i}}var je={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},pe=Object.freeze({hold_battery:je.hold_cap.max,skip_tonight:je.skip_cap.max,prepare_power_cut:je.cut_cap.max}),Z=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"}),vo=[{key:"minExpiryMin",bound:"min_expiry",label:"Shortest allowed override"},{key:"holdDefaultMin",bound:"hold_default",label:"Hold battery default"},{key:"holdCapMin",bound:"hold_cap",label:"Hold battery maximum"},{key:"skipUntilMin",bound:"skip_until",label:"Skip tonight ends at"},{key:"skipCapMin",bound:"skip_cap",label:"Skip tonight maximum"},{key:"cutDefaultMin",bound:"cut_default",label:"Prepare for power cut default"},{key:"cutCapMin",bound:"cut_cap",label:"Prepare for power cut maximum"},{key:"cutReservePct",bound:"cut_reserve",label:"Power-cut reserve"}];function ne(e){if(typeof e!="number"||!Number.isFinite(e)||e<0)return"unknown";let n=Math.round(e);if(n<60)return n+" min";let t=Math.floor(n/1440),r=Math.floor((n-t*1440)/60),a=n%60,o=[];return t>0&&o.push(t+(t===1?" day":" days")),r>0&&o.push(r+" h"),a>0&&o.push(a+" min"),o.join(" ")}function pr(e,n){if(e.bound==="skip_until")return j(n);let t=je[e.bound];return t.unit==="min"?ne(n):n+" "+t.unit}function _o(e,n,t){let r=je[e.bound];return typeof n!="number"||!Number.isFinite(n)?(t.push(e.label+" is not set or cannot be read."),null):Number.isInteger(n)?n<r.min?(t.push(e.label+" must be at least "+pr(e,r.min)+"."),null):n>r.max?(t.push(e.label+" can be at most "+pr(e,r.max)+"."),null):(n-r.min)%r.step!==0?(t.push(e.label+" moves in steps of "+r.step+(r.unit==="%"?" %":" min")+"."),null):n:(t.push(e.label+" must be a whole number."),null)}function jt(e,n={}){if(e==null||typeof e!="object")return{ok:!1,reasons:["No override limits are configured, so no override can be started."],codes:["POLICY_UNCONFIRMED"]};let t=[],r=[];e.confirmed!==!0&&t.push("The owner has not confirmed the override limits (the switch is off or cannot be read), so no override can be started.");let a={};for(let u of vo){let p=_o(u,e[u.key],t);p!==null&&(a[u.key]=p)}let o=a.minExpiryMin,i=(u,p,v)=>{o!==void 0&&p!==void 0&&p<o&&t.push(u+" default is shorter than the shortest allowed override."),p!==void 0&&v!==void 0&&p>v&&t.push(u+" default is longer than its maximum.")};i("Hold battery",a.holdDefaultMin,a.holdCapMin),i("Prepare for power cut",a.cutDefaultMin,a.cutCapMin),o!==void 0&&a.skipCapMin!==void 0&&a.skipCapMin<o&&t.push("Skip tonight maximum is shorter than the shortest allowed override.");let s=a.cutReservePct;s!==void 0&&(s<g.reserveMin||s>g.reserveMax)&&t.push("The power-cut reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.");let l=n.currentReservePct;if(typeof l=="number"&&Number.isFinite(l)?s!==void 0&&s<l&&t.push("The power-cut reserve ("+s+" %) is below the current backup reserve ("+l+" %); it would not raise anything."):r.push("The current backup reserve is not known, so the power-cut reserve cannot be compared with it here. An override can only raise a reserve."),t.length>0){let u=[];return e.confirmed!==!0&&u.push("POLICY_UNCONFIRMED"),t.length>u.length&&u.push("POLICY_INVALID"),{ok:!1,reasons:t,codes:u}}return{ok:!0,config:Object.freeze({minExpiryMin:a.minExpiryMin,holdDefaultMin:a.holdDefaultMin,holdCapMin:a.holdCapMin,skipUntilMin:a.skipUntilMin,skipCapMin:a.skipCapMin,cutDefaultMin:a.cutDefaultMin,cutCapMin:a.cutCapMin,cutReservePct:a.cutReservePct}),warnings:r}}function wo(e){return!!e&&(e.deltaMin===0||e.deltaMin===60||e.deltaMin===-60)&&Number.isInteger(e.changeAtMin)&&e.changeAtMin>=0&&e.changeAtMin<1440}function mr(e,n,t){if(!Number.isInteger(e)||e<0||e>=1440)return{ok:!1,error:"The local time is unknown."};if(!Number.isInteger(n)||n<0||n>=1440)return{ok:!1,error:"The end time is not a time of day."};if(!wo(t))return{ok:!1,error:"The clock-change information is not valid."};let r=K(e,n),a=r===0?1440:r,o=He(e,a,t);return o>0?{ok:!0,wallMin:a,expiryMin:o}:{ok:!1,error:"The end time is not in the future."}}function xo(e,n){let t=NaN;if(n){let r=mr(n.nowWallMin,e.skipUntilMin,n.day);r.ok&&(t=r.expiryMin)}return{minExpiryMin:e.minExpiryMin,defaultExpiryMin:{hold_battery:e.holdDefaultMin,skip_tonight:t,prepare_power_cut:e.cutDefaultMin},maxExpiryMin:{hold_battery:e.holdCapMin,skip_tonight:e.skipCapMin,prepare_power_cut:e.cutCapMin},powerCutReservePct:e.cutReservePct}}var yo=[30,60,120,240,480,720,1440,2880,4320,10080];function hr(e,n,t){let r=e==="hold_battery"?n.holdCapMin:e==="skip_tonight"?n.skipCapMin:n.cutCapMin,a=e==="hold_battery"?n.holdDefaultMin:e==="prepare_power_cut"?n.cutDefaultMin:null,o=new Set;for(let s of yo)s>=n.minExpiryMin&&s<=r&&o.add(s);a!==null&&o.add(a),o.add(r);let i=[...o].filter(s=>s>=n.minExpiryMin&&s<=r).map(s=>({id:"d"+s,label:ne(s),expiryMin:s,untilMin:null,isDefault:a===s}));if((e==="hold_battery"||e==="skip_tonight")&&t){let s=mr(t.nowWallMin,n.skipUntilMin,t.day);s.ok&&s.expiryMin>=n.minExpiryMin&&s.expiryMin<=r&&i.push({id:"until",label:"until "+j(n.skipUntilMin),expiryMin:s.expiryMin,untilMin:n.skipUntilMin,isDefault:e==="skip_tonight"})}return i.sort((s,l)=>s.expiryMin-l.expiryMin||s.id.localeCompare(l.id))}function fr(e,n,t,r,a){if(!r||r.ok!==!0||!r.config)return{ok:!1,error:"The override limits are not valid, so no override can be started."+(r&&r.ok===!1&&r.reasons.length?" "+r.reasons.join(" "):""),code:r&&r.ok===!1&&r.codes&&r.codes[0]||"POLICY_INVALID"};let o=r.config;if(!ue.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(t!=null&&(typeof t!="number"||!Number.isInteger(t)))return{ok:!1,error:"The expiry must be a whole number of minutes.",code:"EXPIRY_NOT_WHOLE"};if(e==="prepare_power_cut"){let l=a.currentReservePct;if(typeof l!="number"||!Number.isFinite(l))return{ok:!1,error:"The current backup reserve is not known, so it cannot be shown that the power-cut reserve raises it.",code:"RESERVE_UNKNOWN"};if(o.cutReservePct<l)return{ok:!1,error:"The power-cut reserve ("+o.cutReservePct+" %) is below the current backup reserve ("+l+" %); an override never lowers a reserve.",code:"RESERVE_BELOW_CURRENT"}}let i=ur(e,n,t,xo(o,a.clock));if(!i.ok)return i;let s=i.override.expiresAtMin-i.override.startedAtMin;return!(s>0)||!(s<=pe[e])?{ok:!1,error:"The expiry is beyond the hard ceiling of "+ne(pe[e])+".",code:"EXPIRY_ABOVE_CEILING"}:i}var So=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],gr=Object.freeze(So.map(e=>Object.freeze({...e})));var Eo=["HIGH","MEDIUM","LOW","INSUFFICIENT"];function lt(e){return{known:!1,reason:e,state:"PROPOSED"}}function zt(e,n){if(!e)return lt("No Intelligence advice is available.");let t=e[n];return t==null?lt("Intelligence did not provide this."):typeof t!="number"||!Number.isFinite(t)||t<0?lt("Intelligence provided a value that is not a valid amount."):{known:!0,value:t,state:"PROPOSED",origin:"intelligence",simulated:!1}}var ko=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"];function br(e){let{advice:n,settings:t,chargePlan:r}=e,a=[],o="UNKNOWN";n&&typeof n.confidence=="string"&&Eo.includes(n.confidence)&&(o=n.confidence);let i={known:o!=="UNKNOWN",level:o,state:"PROPOSED"},s,l=n?.chargeFinishMin;if(typeof l=="number"&&Number.isFinite(l)&&l>=0&&l<1440)s={known:!0,value:Math.round(l),state:"PROPOSED",origin:"intelligence",simulated:!1};else if(r&&(r.status==="OK"||r.status==="BUFFER_TOO_SMALL")&&r.finishNominalMin!==null){let b=t.fields["charge.windowStartMin"].value;s={known:!0,value:ie(b+r.finishNominalMin),state:ar(t,ko),origin:"planner",simulated:!0},r.status==="BUFFER_TOO_SMALL"&&a.push({origin:"planner",text:"Buffer too small: the stress case overruns the charge window (simulated, not measured)."})}else s=lt(r&&r.status==="NOTHING_TO_CHARGE"?"No overnight charge is expected to be needed.":"No finish time is available from advice or the planner.");let c=t.fields["reserve.backupPct"],u={known:!0,value:c.value,state:c.state,origin:"settings",simulated:!1};if(n&&Array.isArray(n.why))for(let b of n.why.slice(0,8))typeof b=="string"&&b.trim()&&a.push({origin:"advice",text:b.trim().slice(0,200)});let p=t.fields["charge.targetSoc"];a.push({origin:"settings",text:"Charge target "+p.value+" % ("+p.source+", revision "+p.revision+", "+p.state+")."});let v=t.fields["export.stopSoc"];return a.push({origin:"settings",text:"Export stops at "+v.value+" % ("+v.source+", revision "+v.revision+", "+v.state+")."}),a.push({origin:"settings",text:"Backup reserve "+c.value+" % ("+c.source+", "+c.state+")."}),i.known?o!=="HIGH"&&a.push({origin:"advice",text:"Confidence is "+o+": ECCO holds rather than acts on this forecast."}):a.push({origin:"advice",text:"Confidence is unknown, so nothing here is presented as a firm forecast."}),{importKwh:zt(n,"expectedImportKwh"),exportKwh:zt(n,"expectedExportKwh"),solarKwh:zt(n,"expectedSolarKwh"),chargeFinishMin:s,reservePct:u,confidence:i,why:a}}var Ro=60,Ml=Object.freeze({targetMin:10,targetMax:100,bufferMin:g.bufferMin,bufferMax:g.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),Mo="max_charge_power_effective",Tl=Object.freeze({name:Mo,kind:"SETPOINT_BOUND",authoritativeW:g.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var Al=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var To=Object.freeze({stepW:100,minW:g.chargePowerMin,hardMaxW:g.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:g.chargePowerMax,setpointOvershoot:1}),Pl=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),Ao=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),vr={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function Po(){let e={},n={...To,...Ao,targetSocPct:"owner setting",bufferMin:Ro,gridImportLimitW:"owner setting or unknown"};for(let t of Object.keys(vr)){let r=vr[t];e[t]=Object.freeze({kind:r[0],value:n[t],replacedBy:r[1]})}return Object.freeze(e)}var Cl=Po(),Dl=2*1440;var Co=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),Do=6,No=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,Oo=/^(\d{2}):(\d{2})$/,Io=/^\d{4}-\d{2}-\d{2} (\d{2}):(\d{2}):\d{2}$/;function I(e,n){if(!n)return null;let t=e[n]?.state;return typeof t!="string"||t===""||t==="unavailable"||t==="unknown"?null:t}function T(e,n){let t=I(e,n);if(t===null)return null;let r=t.trim();if(!No.test(r))return null;let a=Number(r);return Number.isFinite(a)?a:null}var z=(e,n)=>I(e,n)==="on";function $o(e){if(e===null)return null;let n=Oo.exec(e.trim());if(!n)return null;let t=Number(n[1]),r=Number(n[2]);return t>23||r>59?null:t*60+r}function _r(e){if(e===null)return null;let n=Io.exec(e.trim());if(!n)return null;let t=Number(n[1]),r=Number(n[2]);return t>23||r>59?null:t*60+r}function Lo(e,n){let t=`sensor.${e}_ecco_timezone${n}_`;return{time:`${t}time`,power:`${t}power`,soc:`${t}soc`,charge:`${t}charge`}}function Wo(e){return{fpActive:`binary_sensor.${e}_free_power_active`,fpOp:`binary_sensor.${e}_free_power_operation_in_progress`,fpSnapshot:`binary_sensor.${e}_free_power_snapshot_valid`,dgActive:`binary_sensor.${e}_dump_to_grid_active`,dgOp:`binary_sensor.${e}_dump_to_grid_operation_in_progress`,dgSnapshot:`binary_sensor.${e}_dump_to_grid_snapshot_valid`}}function Yt(e,n){let t=e[n]?.attributes;return t&&typeof t=="object"?t:{}}function wr(e){return typeof e=="number"&&Number.isFinite(e)?e:null}function Fo(e,n){let t=h=>({advice:null,available:!1,note:h,chargeTargetPct:null}),r=I(e,n.status);if(r===null)return t("The Intelligence advice is not available (its status cannot be read).");if(z(e,n.paused))return t("Intelligence is paused by the owner; it publishes no advice.");if(r!=="OK")return t("Intelligence status is "+r+"; it publishes no figures.");if(I(e,n.fresh)!=="on")return t("The Intelligence advice is not fresh; it is not shown as a forecast.");let a=n.charge_target,o=Yt(e,a).advice,i=o&&typeof o=="object"&&!Array.isArray(o)?o:{},s=Yt(e,a).confidence,l=[],c=T(e,a),u=i.binding_constraint;c!==null&&l.push("Charge target advice "+c+" %"+(typeof u=="string"?" (limited by "+u.toLowerCase().replace(/_/g," ")+")":"")+"."),i.conservative_fallback===!0&&l.push("Not enough demand evidence yet, so Intelligence advises keeping the battery well charged.");let p=wr(i.net_need_kwh);p!==null&&l.push("Net overnight need after solar credit: "+p.toFixed(1)+" kWh.");let v=Yt(e,a).blockers;if(Array.isArray(v))for(let h of v.slice(0,4)){let y=h&&typeof h=="object"?h.text:null;typeof y=="string"&&y.trim()&&l.push("Blocked: "+y.trim())}return l.push("Import is the grid energy Intelligence plans for the overnight charge; it does not include daytime import."),{advice:{expectedImportKwh:wr(i.grid_charge_kwh),expectedExportKwh:T(e,n.export_event),expectedSolarKwh:T(e,n.pv_tomorrow),chargeFinishMin:null,confidence:typeof s=="string"?s:null,why:l},available:!0,note:null,chargeTargetPct:c}}function Uo(e,n){let t=[],r=[];for(let o=1;o<=Do;o++){let i=Lo(n,o),s=$o(I(e,i.time)),l=T(e,i.power),c=T(e,i.soc),u=I(e,i.charge),p=[];s===null&&p.push("start time"),l===null&&p.push("power"),c===null&&p.push("target SOC"),u!=="Grid"&&u!=="None"&&p.push("charge source"),p.length?r.push("slot "+o+" "+p.join(", ")):t.push({startMin:s,powerW:l,targetSoc:c,source:u})}if(r.length)return{table:null,reason:"The six TOU slots cannot all be read ("+r.join("; ")+"), so no comparison is possible."};let a=Re(t);return a.ok?{table:t,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+a.why+"), so no comparison is made."}}var Me=0,Te=100;function qt(e,n){if(!n)return{known:!1,value:null,reason:"No backup reserve entity is configured (plan.reserve)."};if(e[n]===void 0)return{known:!1,value:null,reason:"The backup reserve entity was not found, so the reserve now is not known."};let t=I(e,n);if(t===null)return{known:!1,value:null,reason:"The backup reserve cannot be read."};let r=T(e,n);return r===null?{known:!1,value:null,reason:"The backup reserve ("+t.trim().slice(0,24)+") is not a number, so it is not used."}:r<Me||r>Te?{known:!1,value:null,reason:"The backup reserve reads "+r+", which is not a percentage from "+Me+" to "+Te+", so it is not used."}:{known:!0,value:r,reason:""}}function le(e,n,t,r=null){if(n===null)return{value:null,reason:t,observed:null};let a=Be(e,n);return a.ok?{value:a.value,reason:"",observed:r}:{value:null,reason:"The value "+n+" is outside what ECCO accepts ("+a.error+")",observed:null}}function xr(e,n){let t=e.plan??{},r=e.free_power,a=e.schedule,o=e.dump_to_grid,i=o?.schedule,s=t.entity_prefix,l={...Co,...t.advice??{}},c=Fo(n,l),u=s?Uo(n,s):{table:null,reason:"No TOU slot prefix is configured (plan.entity_prefix), so the six slots are not read."},p=u.table,v=p?p.filter(M=>M.source==="Grid"):[],b=v.length===1?v[0]:null,h={};for(let M of ke)h[M]={value:null,reason:"This card has no entity for it.",observed:null};let y=a?_r(I(n,a.start)):null,_=a?T(n,a.duration):null,R=a?T(n,a.power):r?T(n,r.max_charge_power):null;h["charge.powerW"]=le("charge.powerW",R,"The charge power cannot be read."),h["charge.windowStartMin"]=le("charge.windowStartMin",y,a?"The scheduled charge start cannot be read.":"No schedule is configured, so there is no charge window.");let x=null;y!==null&&_!==null&&Number.isInteger(_)&&_>0&&_<1440&&(x=(y+_)%1440),h["charge.windowEndMin"]=le("charge.windowEndMin",x,a?"The scheduled charge end cannot be worked out (start or duration unreadable, or not on the 5-minute grid).":"No schedule is configured, so there is no charge window."),h["charge.targetSoc"]=le("charge.targetSoc",b?b.targetSoc:null,"The charge target is not stated: the inverter table has no single grid-charge slot to read it from.",b?b.targetSoc:null),h["charge.bufferMin"]={value:null,reason:"No finish-before-window-end buffer is set by any entity this card reads.",observed:null};let C=o?z(n,o.active):!1,k=i?T(n,i.power):o?T(n,o.export_power):null,D=i?T(n,i.stop_soc):o?T(n,o.stop_soc):null,f=o&&C?T(n,o.active_export_power):null,w=o&&C?T(n,o.active_stop_soc):null,P=i?_r(I(n,i.start)):null,O=i?T(n,i.duration):o?T(n,o.duration):null;h["export.powerW"]=le("export.powerW",k,"The export power cannot be read.",f),h["export.stopSoc"]=le("export.stopSoc",D,"The Stop SOC cannot be read.",w),h["export.startMin"]=le("export.startMin",P,i?"The scheduled export start cannot be read.":"No export schedule is configured, so there is no export start time."),h["export.durationMin"]=le("export.durationMin",O,"The export duration cannot be read.");let A=qt(n,t.reserve);h["reserve.backupPct"]=A.known?le("reserve.backupPct",A.value,A.reason):{value:null,reason:A.reason,observed:null},h["reserve.planningPct"]={value:null,reason:"Intelligence's planning reserve is not read by this card.",observed:null};let Y={};for(let M of ke)Y[M]=h[M].value!==null?h[M].value:te[M].min;let ee=rr(Y,"owner"),cn=a?z(n,a.armed):!1,ft=r?z(n,r.active):!1,dn=i?z(n,i.armed):!1,ya=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"],Sa=["export.stopSoc","export.powerW","export.startMin","export.durationMin"],gt=(M,$)=>{let U=st(ee,{type:$,path:M});U.ok&&(ee=U.settings)},un=(M,$,U)=>{for(let L of M)h[L].value!==null&&(U?(gt(L,"arm"),gt(L,"begin")):$&&gt(L,"arm"))};un(ya,cn,ft),un(Sa,dn,C);for(let M of ke){let $=h[M];if($.value===null||$.observed===null)continue;let U=st(ee,{type:"readback",path:M,observed:$.observed});U.ok&&(ee=U.settings)}let pn=null;if(c.chargeTargetPct!==null&&h["charge.targetSoc"].value!==null&&c.chargeTargetPct!==h["charge.targetSoc"].value){let M=st(ee,{type:"edit",path:"charge.targetSoc",value:c.chargeTargetPct,source:"intelligence"});M.ok&&(ee=M.settings,pn=ee.fields["charge.targetSoc"].proposal?.value??null)}let mn=ke.map(M=>{let $=h[M],U=ee.fields[M],L=te[M];return M==="reserve.backupPct"&&$.value===null&&A.known&&A.value!==null?{path:M,label:L.label,unit:L.unit,known:!0,value:A.value,state:U.state,source:U.source,observed:null,proposal:null,note:"Read from your backup reserve helper. The plan's own settings model holds whole percents from "+L.min+" to "+L.max+" only, so it keeps no figure for this value; the installed overrides accept any reserve from "+Me+" to "+Te+" %."}:{path:M,label:L.label,unit:L.unit,known:$.value!==null,...$.value===null?{reason:$.reason}:{},value:U.value,state:U.state,source:U.source,observed:U.observed,proposal:M==="charge.targetSoc"?pn:null}}),Xe=[],hn=null;if(p){let M=[],$=re=>h[re].value;if(cn||ft){let re=$("charge.windowStartMin"),Pe=$("charge.powerW"),xe=$("charge.targetSoc");re===null||_===null||Pe===null||xe===null?Xe.push("The armed charge could not be placed in the table: "+(xe===null?"its target SOC is unknown.":"its start, duration or power is unreadable.")):M.push({action:"charge",startMin:re,durationMin:_,targetSoc:xe,powerW:Pe})}if(dn||C){let re=$("export.startMin"),Pe=$("export.powerW"),xe=$("export.stopSoc"),gn=$("export.durationMin");re===null||Pe===null||xe===null||gn===null?Xe.push("The armed export could not be placed in the table: a start, duration, power or Stop SOC is unreadable."):M.push({action:"export",startMin:re,durationMin:gn,targetSoc:xe,powerW:Pe})}let U=null,L=s?Wo(s):null;L&&(z(n,L.fpActive)||z(n,L.fpOp)||z(n,L.fpSnapshot))||ft||r&&(z(n,r.operation_in_progress)||z(n,r.snapshot_valid))?U="Free Power":(L&&(z(n,L.dgActive)||z(n,L.dgOp)||z(n,L.dgSnapshot))||C||o&&(z(n,o.operation_in_progress)||z(n,o.snapshot_valid)))&&(U="Dump to Grid");let fn=t.control_lock?I(n,t.control_lock)==="off":!1;!fn&&M.some(re=>re.action==="export")&&Xe.push(t.control_lock?"Control is locked or its state is unreadable, so the export is not placed in the table (fail-safe).":"No grid-loss lock state is configured (plan.control_lock), so an export is not placed in the table (fail-safe)."),hn=dr({baseline:p,intervals:M,observed:p,lastApplied:null,transactionOwner:U,controlLocked:!fn})}let Ea=Vo(br({advice:c.advice,settings:ee}),mn,c);return{settings:ee,fields:mn,tomorrow:Ea,tou:{readable:p!==null,reason:u.reason,observed:p,compile:hn,notes:Xe},overrides:[],adviceAvailable:c.available,adviceNote:c.note,currentReserve:A}}function Vo(e,n,t){let r=c=>n.find(u=>u.path===c)?.known===!0,a=n.find(c=>c.path==="reserve.backupPct"),o=a!==void 0&&a.known&&a.note!==void 0,i=e.why.filter(c=>c.origin!=="settings"?!0:c.text.startsWith("Charge target ")?r("charge.targetSoc"):c.text.startsWith("Export stops at ")?r("export.stopSoc"):c.text.startsWith("Backup reserve ")?r("reserve.backupPct"):!0).map(c=>c.origin==="settings"&&c.text.startsWith("Backup reserve ")&&o?{...c,text:"Backup reserve "+a.value+" % (owner's helper, no read-back)."}:c);r("charge.targetSoc")||i.push({origin:"settings",text:"Charge target: unknown (no single grid-charge slot to read it from)."}),r("export.stopSoc")||i.push({origin:"settings",text:"Export Stop SOC: unknown (not readable)."}),r("reserve.backupPct")||i.push({origin:"settings",text:"Backup reserve: unknown (no entity configured or readable)."});let s=c=>!c.known&&t.note?{...c,reason:t.note}:c,l=e.reservePct.known&&!r("reserve.backupPct")?{known:!1,reason:n.find(c=>c.path==="reserve.backupPct")?.reason??"Unknown.",state:"PROPOSED"}:e.reservePct.known&&o?{...e.reservePct,value:a.value}:e.reservePct;return{...e,why:i,importKwh:s(e.importKwh),exportKwh:s(e.exportKwh),solarKwh:s(e.solarKwh),chargeFinishMin:s(e.chargeFinishMin),reservePct:l}}var G={confirmed:"input_boolean.ecco_plan_overrides_enabled",revision:"input_number.ecco_plan_revision",min_expiry:"input_number.ecco_plan_policy_min_expiry",hold_default:"input_number.ecco_plan_policy_hold_default",hold_cap:"input_number.ecco_plan_policy_hold_cap",skip_until:"input_datetime.ecco_plan_policy_skip_until",skip_cap:"input_number.ecco_plan_policy_skip_cap",cut_default:"input_number.ecco_plan_policy_cut_default",cut_cap:"input_number.ecco_plan_policy_cut_cap",cut_reserve:"input_number.ecco_plan_policy_cut_reserve",hold_battery_start:"input_datetime.ecco_plan_override_hold_battery_start",hold_battery_expires:"input_datetime.ecco_plan_override_hold_battery_expires",skip_tonight_start:"input_datetime.ecco_plan_override_skip_tonight_start",skip_tonight_expires:"input_datetime.ecco_plan_override_skip_tonight_expires",prepare_power_cut_start:"input_datetime.ecco_plan_override_prepare_power_cut_start",prepare_power_cut_expires:"input_datetime.ecco_plan_override_prepare_power_cut_expires",prepare_power_cut_reserve:"input_number.ecco_plan_override_prepare_power_cut_reserve",hold_battery_expires_epoch:"input_number.ecco_plan_override_hold_battery_expires_epoch",skip_tonight_expires_epoch:"input_number.ecco_plan_override_skip_tonight_expires_epoch",prepare_power_cut_expires_epoch:"input_number.ecco_plan_override_prepare_power_cut_expires_epoch"},Go=/^(\d{2}):(\d{2})(?::(\d{2}))?$/,Ho=/^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):\d{2}$/;function Bo(e){if(e===null)return null;let n=Go.exec(e.trim());if(!n)return null;let t=Number(n[1]),r=Number(n[2]),a=n[3]===void 0?0:Number(n[3]);return t>23||r>59||a>59?null:t*60+r+a/60}function Ko(e,n){let t=I(e,n);return t==="on"?!0:t==="off"?!1:null}function yr(e,n,t){let r=I(e,n);if(r===null)return{ok:!1,reason:t+" cannot be read."};let a=Ho.exec(r.trim());if(!a)return{ok:!1,reason:t+" is not a date and time."};let o=e[n]?.attributes?.timestamp;return typeof o!="number"||!Number.isFinite(o)?{ok:!1,reason:t+" has no timestamp, so its moment cannot be placed."}:{ok:!0,min:Math.round(o/60),text:a[1]+" "+a[2]+":"+a[3]}}var Sr=4102444800,jo="Held through the absolute epoch record: the date-and-time record does not show it running (it reads earlier, has ended or cannot be read). Home Assistant follows the later of the two.",zo="A record of this override cannot be read here, so it is not shown as ended. Home Assistant keeps the hold, and any raised reserve, until a cancel settles it.",Yo="This record is not trusted here (see the problem listed), but Home Assistant keeps the hold, and any raised reserve, while it runs. A cancel ends it.";function qo(e){let n=Math.floor(e/1440),t=e-n*1440,r=n+719468,a=Math.floor(r/146097),o=r-a*146097,i=Math.floor((o-Math.floor(o/1460)+Math.floor(o/36524)-Math.floor(o/146096))/365),s=o-(365*i+Math.floor(i/4)-Math.floor(i/100)),l=Math.floor((5*s+2)/153),c=s-Math.floor((153*l+2)/5)+1,u=l<10?l+3:l-9,p=i+a*400+(u<=2?1:0),v=b=>(b<10?"0":"")+b;return p+"-"+v(u)+"-"+v(c)+" "+v(Math.floor(t/60))+":"+v(t%60)}function Xo(e,n,t){if(e[n]===void 0)return{ok:!1,absent:!0,reason:t+" absolute expiry record is not installed."};let r=T(e,n);if(r===null)return{ok:!1,reason:t+" absolute expiry record cannot be read."};if(r<0||r>Sr)return{ok:!1,reason:t+" absolute expiry record is not a time between 0 and "+Sr+" seconds."};let a=Math.ceil(r/60);return{ok:!0,min:a,text:qo(a)+" UTC"}}function Jo(e,n,t){if(e.ok&&n.ok){let r=n.min>e.min,a=r?n.min:e.min;return{read:a>t?"active":"cleared",endMin:a,endFrom:r?"epoch":"datetime"}}return e.ok&&!n.ok&&"absent"in n?{read:e.min>t?"active":"cleared",endMin:e.min,endFrom:"datetime"}:e.ok&&e.min>t?{read:"active",endMin:e.min,endFrom:"datetime"}:n.ok&&n.min>t?{read:"active",endMin:n.min,endFrom:"epoch"}:{read:"unreadable",endMin:null,endFrom:null}}function Qo(e,n,t){let r=[],a=[];if(n===null)return t.push("The current time is not known, so stored override records cannot be judged."),{rows:r,records:a};let o=[];for(let i of ue){let s=Z[i],l=G[i+"_start"],c=G[i+"_expires"],u=G[i+"_expires_epoch"],p=yr(e,c,s+" expiry"),v=Xo(e,u,s);p.ok||t.push(p.reason),v.ok||("absent"in v?o.push(s):t.push(v.reason));let b=Jo(p,v,n),h=b.endFrom==="epoch"&&v.ok?v.text:p.ok?p.text:null,y=null;if(b.read==="active"&&b.endMin!==null){let _=b.endMin,R=yr(e,l,s+" start");if(!R.ok)t.push(R.reason+" The record is not trusted.");else{let x=_-R.min;if(!(x>0))t.push(s+" starts at or after its expiry. The record is not trusted.");else if(x>pe[i])t.push(s+" lasts longer than its hard ceiling. The record is not trusted.");else{let C={kind:i,startedAtMin:R.min,expiresAtMin:_},k=!0;if(i==="prepare_power_cut"){let D=T(e,G.prepare_power_cut_reserve);D===null||!Number.isInteger(D)||D<g.reserveMin||D>g.reserveMax?(t.push(s+" has no readable reserve inside "+g.reserveMin+"-"+g.reserveMax+" %. The record is not trusted."),k=!1):C.reservePct=D}k&&(y={override:C,label:s,expiresText:h??"",remainingMin:Math.max(1,_-n),note:b.endFrom==="epoch"?jo:""})}}}y&&r.push(y),a.push({kind:i,label:s,read:b.read,endMin:b.endMin,endText:b.endMin===null?null:h,note:y?y.note:b.read==="active"?Yo:b.read==="unreadable"?zo:"",epochMissing:!v.ok&&"absent"in v})}return o.length>0&&t.push("The absolute expiry record of "+o.join(", ")+" is not installed (an older helper package), so "+(o.length===1?"it is":"they are")+" judged by the date-and-time record only."),{rows:r,records:a}}function Zo(e){let n=T(e,G.revision);return n===null?{known:!1,value:null,reason:"The stored plan revision cannot be read."}:!Number.isInteger(n)||n<0?{known:!1,value:null,reason:"The stored plan revision is not a whole number."}:{known:!0,value:n,reason:""}}function ei(e,n,t,r=null){let a=Object.values(G),o=a.filter(h=>e[h]===void 0);if(o.length===a.length)return null;let i=Ko(e,G.confirmed),s={confirmed:i,minExpiryMin:T(e,G.min_expiry),holdDefaultMin:T(e,G.hold_default),holdCapMin:T(e,G.hold_cap),skipUntilMin:Bo(I(e,G.skip_until)),skipCapMin:T(e,G.skip_cap),cutDefaultMin:T(e,G.cut_default),cutCapMin:T(e,G.cut_cap),cutReservePct:T(e,G.cut_reserve)},l=jt(s,{currentReservePct:t}),c=jt(s),u=[],{rows:p,records:v}=Qo(e,n,u),b=v.filter(h=>h.read!=="cleared"&&!p.some(y=>y.override.kind===h.kind));return{missing:o,confirmed:i,policy:l,startPolicy:c,socPct:r,revision:Zo(e),active:p,records:v,held:b,problems:u,nowMin:n}}function Er(e,n,t){let r=xr(e,n),a=r.fields.find(l=>l.path==="reserve.backupPct"),o=e.plan?.battery_soc??e.dump_to_grid?.battery_soc,i=o?T(n,o):null,s=ei(n,t,a&&a.known?a.value:null,i);return s?{...r,overrides:s.active.map(l=>l.override),helpers:s}:{...r,helpers:null}}var ze=Object.freeze({PROPOSED:{kind:"PROPOSED",label:"Proposed",icon:"mdi:lightbulb-outline",meaning:"Proposed: shown for review, not armed and not applied."},ARMED:{kind:"ARMED",label:"Armed",icon:"mdi:shield-check-outline",meaning:"Armed: scheduled and waiting to start, not yet running."},EXECUTING:{kind:"EXECUTING",label:"Executing",icon:"mdi:progress-clock",meaning:"Executing: a session is running now and no read-back has confirmed this value yet."},APPLIED_VERIFIED:{kind:"APPLIED_VERIFIED",label:"Applied and verified",icon:"mdi:check-circle-outline",meaning:"Applied and verified: a read-back from the system equals this value."},MISMATCH:{kind:"MISMATCH",label:"Mismatch",icon:"mdi:alert-circle-outline",meaning:"Mismatch: what the system reports differs from the intended value."},UNKNOWN:{kind:"UNKNOWN",label:"Unknown",icon:"mdi:help-circle-outline",meaning:"Unknown: this cannot be read, so no value is shown."}}),ti="SHADOW / advice only. Nothing shown here is applied by this view: it displays what Home Assistant, the inverter and Intelligence report, and it writes nothing.",ni="Quick overrides: none active. Shown as status only; starting one needs a plan helper that does not exist yet.",ri="Quick overrides: none active.",ai="Status only: nothing in this view starts, cancels or enforces an override. An override can only hold back ECCO's own export starts and its guarded Gentle charge start, or raise the reserve ECCO's plan uses; it never writes the inverter's table, does not change the inverter's own reserve and never stops a running session.",oi="This list only shows the records Home Assistant holds: nothing in it starts, cancels or enforces an override. Start and Cancel are under Quick overrides. An override only holds back ECCO's own export starts and its guarded Gentle charge start, or raises the reserve ECCO's plan uses, and never stops a running session.";function Qt(e,n){return"The battery is at "+Math.round(e)+" percent, below the "+Math.round(n)+" percent reserve. Nothing is charging. Use Charge Battery if you want it filled."}function Zt(e,n){return e.endMin!==null&&e.endText!==null&&n!==null&&e.endMin>n?"Held by Home Assistant until "+e.endText+" (ends in "+ne(e.endMin-n)+")":"Held by Home Assistant (a record cannot be read here)"}var ii={HIGH:"High",MEDIUM:"Medium",LOW:"Low",INSUFFICIENT:"Insufficient evidence"},Xt=e=>e.toFixed(1)+" kWh";function Jt(e){return ze[e]}function kr(e){return`${j(e.startMin)} ${e.source==="Grid"?"charge from grid":"no grid charge"}, ${e.powerW} W, to ${e.targetSoc} %`}var si=e=>"time"in te[e.path];function Rr(e,n){return si(e)?j(n):e.unit?`${n} ${e.unit}`:String(n)}function li(e){if(!e.known)return{path:e.path,label:e.label,known:!1,text:"Unknown",reason:e.reason??"Not readable.",chip:ze.UNKNOWN,remarks:[]};let n=[],t=r=>Rr(e,r);return e.observed!==null&&e.observed!==e.value&&n.push(`The system reports ${t(e.observed)}, not ${t(e.value)}.`),e.proposal!==null&&n.push(`Intelligence suggests ${t(e.proposal)} (not adopted; nothing here changes it).`),e.state==="PROPOSED"&&e.observed===null&&n.push("No read-back is available for this value."),e.note&&n.push(e.note),{path:e.path,label:e.label,known:!0,text:Rr(e,e.value),reason:"",chip:Jt(e.state),remarks:n}}function ci(e){let n=e.intended,t=e.observed;if(!t)return null;let r=[];return n.startMin!==t.startMin&&r.push(`start ${j(n.startMin)} intended, ${j(t.startMin)} on the inverter`),n.source!==t.source&&r.push(`charge source ${n.source} intended, ${t.source} on the inverter`),n.powerW!==t.powerW&&r.push(`power ${n.powerW} W intended, ${t.powerW} W on the inverter`),n.targetSoc!==t.targetSoc&&r.push(`target ${n.targetSoc} % intended, ${t.targetSoc} % on the inverter`),r.length?`Slot ${e.index} differs from the inverter: ${r.join("; ")}. It is not applied there, and this view does not apply it.`:null}var di={"native-fallback":"Native (unchanged)","derived:charge":"Derived from the charge plan","derived:export":"Derived from the export plan"},ui={OK:"Compiled",INFEASIBLE:"Does not fit six slots",CONFLICT:"Conflict with a manual change",REFUSED:"Not compiled"};function pi(e){let n=e.tou;if(!n.readable||!n.compile)return{readable:!1,headline:n.reason??"The six slots cannot be read.",statusText:null,reasons:[...n.notes],slots:[],mismatchCount:0};let t=n.compile,r=t.slotReports.map((s,l)=>{let c=t.slotReports[(l+1)%t.slotReports.length],u=s.state==="MISMATCH"?ci(s):null,p=s.state==="APPLIED_VERIFIED"?"APPLIED_VERIFIED":s.state==="MISMATCH"?"MISMATCH":"PROPOSED";return{index:s.index,rangeText:`${j(s.intended.startMin)} to ${j(c.intended.startMin)}`,spanMin:K(s.intended.startMin,c.intended.startMin)||1440,intendedText:kr(s.intended),inverterText:s.observed?kr(s.observed):null,originText:di[s.origin]??s.origin,chip:ze[p],mismatch:u}}),a=r.filter(s=>s.mismatch!==null).length,o=[...new Set([...t.reasons,...n.notes])],i;return t.status==="OK"&&t.fallback?i="No armed charge or export changes the table: the six slots are as the inverter reports them.":t.status==="OK"?i=`If the armed plan were compiled, ${a} of the six slots would differ from what the inverter reports.`:t.status==="INFEASIBLE"?i="The plan does not fit the inverter's six slots. Nothing is truncated; the native table stays as it is.":t.status==="CONFLICT"?i="The inverter's table looks changed outside ECCO. Nothing is planned until that is reviewed.":i="The plan is not compiled; the native table stays as it is.",{readable:!0,headline:i,statusText:ui[t.status]??t.status,reasons:o,slots:r,mismatchCount:a}}var mi={hold_battery:()=>"Intended: ECCO's own scheduled and guarded export starts and its guarded Gentle charge start are held; charging and the inverter table are untouched.",skip_tonight:()=>"Intended: ECCO's own export starts and its guarded Gentle charge start tonight are held; the inverter's own time-of-use charging and any export or charge already running continue.",prepare_power_cut:e=>`Intended: the reserve ECCO's plan uses is ${e??"?"} % or more, and ECCO's own export starts and its guarded Gentle charge start are held. The inverter's own reserve is not changed.`};function hi(){let e=(t,r)=>t==="skipUntilMin"?j(r):t==="cutReservePct"?`${r} %`:ne(r),n={minExpiryMin:"Shortest allowed override",holdDefaultMin:"Hold battery default",holdCapMin:"Hold battery maximum",skipUntilMin:"Skip tonight ends at",skipCapMin:"Skip tonight maximum",cutDefaultMin:"Prepare for power cut default",cutCapMin:"Prepare for power cut maximum",cutReservePct:"Power-cut reserve"};return gr.map(t=>`${n[t.key]??t.key}: ${e(t.key,t.value)}. ${t.why}`)}function Mr(e){let n=t=>ne(t);return`Limits set by you: ${Z.hold_battery} default ${n(e.holdDefaultMin)}, up to ${n(e.holdCapMin)}; ${Z.skip_tonight} until ${j(e.skipUntilMin)}, up to ${n(e.skipCapMin)}; ${Z.prepare_power_cut} default ${n(e.cutDefaultMin)}, up to ${n(e.cutCapMin)}, reserve ${e.cutReservePct} %. Hard ceilings no setting can exceed: ${n(pe.hold_battery)}, ${n(pe.skip_tonight)}, ${n(pe.prepare_power_cut)}.`}function fi(e){return e.held.length>0?" Home Assistant also holds, or cannot read the record of: "+e.held.map(n=>Z[n.kind]).join(", ")+" (see below).":""}function gi(e){let n=e.policy,t=!n.ok&&e.startPolicy.ok,r=e.active.map(o=>({kind:o.override.kind,label:o.label,untilText:`until ${o.expiresText}`,countdownText:`ends in ${ne(o.remainingMin)}`,effectText:mi[o.override.kind](o.override.reservePct),belowReserve:o.override.kind==="prepare_power_cut"&&typeof o.override.reservePct=="number"&&e.socPct!==null&&e.socPct<o.override.reservePct?Qt(e.socPct,o.override.reservePct):null,note:o.note})),a=e.revision.known?e.revision.value===0?"Plan revision: none recorded yet.":`Plan revision ${e.revision.value} (stored in the plan helper).`:`Plan revision: unknown (${e.revision.reason})`;return{policyOk:n.ok||t,policyLine:n.ok?Mr(n.config):e.startPolicy.ok?Mr(e.startPolicy.config)+" The power-cut reserve is not above the reserve now, so Prepare for power cut is not offered.":"The override limits are not usable, so no override can be started. Nothing falls back to proposed values.",reasons:n.ok||t?[]:[...n.reasons],warnings:n.ok?[...n.warnings]:[],missing:[...e.missing],proposed:n.ok||t?[]:hi(),revisionText:a,rows:r,held:e.held.map(o=>({kind:o.kind,label:o.label,text:Zt(o,e.nowMin),note:o.note})),problems:[...e.problems],note:ai,recordsNote:oi}}function Ar(e){let n=e.helpers??null,t=e.tomorrow,r=(o,i,s,l)=>s.known?{key:o,label:i,known:!0,text:l(s.value),reason:"",note:s.simulated?"simulated, not measured":"",chip:Jt(s.state)}:{key:o,label:i,known:!1,text:"Unknown",reason:s.reason,note:"",chip:ze.UNKNOWN},a=[r("import","Expected import",t.importKwh,Xt),r("export","Expected export",t.exportKwh,Xt),r("solar","Expected solar",t.solarKwh,Xt),r("finish","Charge finishes",t.chargeFinishMin,o=>j(o)),r("reserve","Reserve",t.reservePct,o=>`${o} %`)];return a.push(t.confidence.known?{key:"confidence",label:"Confidence",known:!0,text:ii[t.confidence.level]??t.confidence.level,reason:"",note:"",chip:Jt(t.confidence.state)}:{key:"confidence",label:"Confidence",known:!1,text:"Unknown",reason:"Intelligence did not state how sure it is.",note:"",chip:ze.UNKNOWN}),{statusLine:ti,adviceNote:e.adviceNote,figures:a,why:t.why.map(o=>({origin:o.origin,text:o.text})),settings:e.fields.map(li),tou:pi(e),overridesLine:n?(e.overrides.length===0?ri:`Quick overrides active: ${e.overrides.map(o=>Z[o.kind]).join(", ")} (status only).`)+fi(n):e.overrides.length===0?ni:`Quick overrides active: ${e.overrides.map(o=>o.kind).join(", ")} (status only).`,overrideBlock:n?gi(n):null}}var Tr={import:"Import",export:"Export",solar:"Solar",reserve:"Your reserve"};function Pr(e){let n=e.figures.filter(s=>s.known&&Tr[s.key]!==void 0).map(s=>Tr[s.key]+" "+s.text),t=n.length>0?n.join(" \xB7 "):e.adviceNote??"No figures yet.",r=e.overrideBlock,a=e.tou.headline,o=null,i=!1;if(r){let s=[r.policyOk?"Limits in force":"Limits not usable"];r.problems.length>0&&s.push(r.problems.length+(r.problems.length===1?" record problem":" record problems")),r.missing.length>0&&s.push(r.missing.length+" helper"+(r.missing.length===1?"":"s")+" not found"),s.push(r.revisionText.replace(/ \(stored in the plan helper\)\.$/,".").replace(/\.$/,"")),o=s.join(" \xB7 "),i=!r.policyOk||r.problems.length>0||r.missing.length>0}return{tomorrow:t,tou:a,limits:o,limitsAttention:i}}var H={mode:"input_select.ecco_gentle_mode",manual_current:"input_number.ecco_gentle_request_manual",target_soc:"input_number.ecco_gentle_manual_target_soc",finish_time:"input_datetime.ecco_gentle_manual_window_end",auto_request:"sensor.ecco_gentle_auto_request",status:"sensor.ecco_gentle_auto_status"},Cr=5,Dr=185,Nr=5,Or=["Manual","Auto"],dt=e=>typeof e=="number"&&Number.isInteger(e)&&e>=Cr&&e<=Dr&&e%Nr===0,tn=e=>typeof e=="number"&&Number.isInteger(e)&&e>=0&&e<=100,bi=/^([01][0-9]|2[0-3]):[0-5][0-9](?::00)?$/;function Ir(e){return e==="Manual"||e==="Auto"?{domain:"input_select",service:"select_option",data:{entity_id:H.mode,option:e}}:null}function $r(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return dt(n)?{domain:"input_number",service:"set_value",data:{entity_id:H.manual_current,value:n}}:null}function Lr(e){let n=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return tn(n)?{domain:"input_number",service:"set_value",data:{entity_id:H.target_soc,value:n}}:null}function Wr(e){let n=e.trim();return bi.test(n)?{domain:"input_datetime",service:"set_datetime",data:{entity_id:H.finish_time,time:n.slice(0,5)+":00"}}:null}function Fr(e){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let n=e;if(Object.keys(e).sort().join(",")!=="data,domain,service"||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let t=n.data,r=Object.keys(n.data).sort().join(",");return n.domain==="input_select"&&n.service==="select_option"?r==="entity_id,option"&&t.entity_id===H.mode&&(t.option==="Manual"||t.option==="Auto"):n.domain==="input_number"&&n.service==="set_value"?r!=="entity_id,value"?!1:t.entity_id===H.manual_current&&dt(t.value)||t.entity_id===H.target_soc&&tn(t.value):n.domain==="input_datetime"&&n.service==="set_datetime"?r==="entity_id,time"&&t.entity_id===H.finish_time&&typeof t.time=="string"&&/^([01][0-9]|2[0-3]):[0-5][0-9]:00$/.test(t.time):!1}var vi="The Gentle charge status is not available.",ct=(e,n)=>{let t=e[n]?.state;return typeof t=="string"&&t!=="unknown"&&t!=="unavailable"&&t!==""?t:null};function en(e,n){let t=ct(e,n);if(t===null||!/^-?[0-9]+(?:\.[0-9]+)?$/.test(t.trim()))return null;let r=Number(t);return Number.isFinite(r)?r:null}function Ur(e){for(let l of[H.mode,H.manual_current,H.target_soc,H.finish_time])if(e[l]===void 0)return null;let n=ct(e,H.mode),t=n==="Auto"?"Auto":"Manual",r=en(e,H.manual_current),a=en(e,H.auto_request),o=en(e,H.target_soc),i=ct(e,H.finish_time),s=ct(e,H.status);return{mode:t,modeReadable:n==="Auto"||n==="Manual",manualCurrent:r!==null&&dt(r)?r:null,autoCurrent:t==="Auto"&&a!==null&&dt(a)?a:null,targetSoc:o!==null&&tn(o)?o:null,finishTime:i!==null&&/^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(i)?i.slice(0,5):null,status:s!==null?s:vi}}function Vr(){let e=[];for(let n=Cr;n<=Dr;n+=Nr)e.push(n);return e}var B={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function nn(e,n,t){let r={kind:e};return n.untilLocal===!0?r.until_local=!0:typeof n.expiryMin=="number"&&(r.expiry_min=n.expiryMin),typeof t=="number"&&(r.expected_revision=t),{domain:"script",service:"turn_on",data:{entity_id:B.start_script,variables:r}}}function Gr(e,n){let t={kind:e};return typeof n=="number"&&(t.expected_revision=n),{domain:"script",service:"turn_on",data:{entity_id:B.cancel_script,variables:t}}}function Hr(e){return/^script\.[a-z0-9_]+$/.test(e)?{domain:"script",service:"turn_on",data:{entity_id:e}}:null}function Br(e,n){if(typeof e!="object"||e===null)return!1;if(Fr(e))return!0;let t=e;if(t.domain!=="script"||t.service!=="turn_on"||typeof t.data!="object"||t.data===null)return!1;let r=t.data;if(Object.keys(t.data).some(i=>i!=="entity_id"&&i!=="variables"))return!1;let a=r.entity_id,o=typeof n=="string"&&n!==""&&a===n;return a!==B.start_script&&a!==B.cancel_script&&!o?!1:r.variables===void 0?!0:typeof r.variables!="object"||r.variables===null||o?!1:Object.keys(r.variables).every(i=>i==="kind"||i==="expiry_min"||i==="until_local"||i==="expected_revision")}var _i=["NOT_ACTIVE","REVISION_CONFLICT","REVISION_UNREADABLE","UNKNOWN_KIND"],wi=" Home Assistant keeps the hold, and any raised reserve, until a cancel is confirmed.";function Kr(e,n,t){let r=n.data.variables??{},a=ue.find(o=>o===r.kind);a!==void 0&&(n.data.entity_id===B.cancel_script?e[a]={revision:typeof r.expected_revision=="number"?r.expected_revision:null,answer:t}:n.data.entity_id===B.start_script&&delete e[a])}function xi(e,n,t,r,a,o){if(!t)return null;let i=t.revision;if(i!==null&&r!==null&&r>i+1)return null;let s=i!==null&&r!==null&&r>i,l=a!==t.answer,c=a==="CANCELLED "+e+".",u=a!==null&&_i.some(y=>a.startsWith("REFUSED "+y+" "));if(l&&!c&&!u)return null;if(!s&&!l)return{outcome:"pending",text:"Cancel sent for "+n+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(o===void 0)return{outcome:"pending",text:"Cancel sent for "+n+". The records cannot be read back because the current time is not known."};let p=o.read==="cleared",v=o.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+n+": "+v+(r!==null?" (plan revision "+r+")":"")+"."};if(p&&u)return{outcome:"confirmed",text:"Nothing to cancel for "+n+": "+(o.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+v+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let b=o.read==="active"?"a record still holds it until "+(o.endText??"an unknown time"):"a record cannot be read here",h=u&&!s?"Home Assistant did not carry it out. Its answer was: "+a+" "+b.charAt(0).toUpperCase()+b.slice(1):b;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+h+"."+wi}}var Ye={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function yi(e,n){let t=p=>e[p]!==void 0,r=t(B.start_script),a=t(B.cancel_script),o=t(G.confirmed),i=t(Ye.effective_reserve),s=t(Ye.export_hold),l=typeof n=="string"&&n!==""?n:null,c=l===null?"not_configured":t(l)?"installed":"missing",u=[];return r||u.push(B.start_script),a||u.push(B.cancel_script),o||u.push(G.confirmed),i||u.push(Ye.effective_reserve),s||u.push(Ye.export_hold),c==="missing"&&l!==null&&u.push(l),{startScript:r,cancelScript:a,confirmationSwitch:o,effectiveReserve:i,exportHold:s,guardedDump:c,missing:u}}var Si="Overrides ready.",Ei="Overrides only partly ready.",ki="Turn on the confirmation switch: override limits reviewed and confirmed.";function Ri(e,n,t,r){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+B.start_script+", "+B.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?B.cancel_script:B.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(n===!1)return{kind:"needs_confirmation",text:ki};if(n===null)return{kind:"confirmation_unreadable",text:"The confirmation switch (override limits reviewed and confirmed) cannot be read, so no override can be started."};if(!t.ok)return{kind:"limits_unusable",text:"The override limits are not usable: "+(t.reasons&&t.reasons[0]||"see the limits below.")};if(r!==null)return{kind:"revision_unreadable",text:r.replace(/\.$/,"")+", so no override can be started."};let a=[];return e.effectiveReserve||a.push("the effective-reserve sensor"),e.exportHold||a.push("the export-hold sensor"),e.guardedDump==="missing"&&a.push("the guarded Dump to Grid start script"),a.length?{kind:"ready_with_gaps",text:Ei+" Not found: "+a.join(", ")+"."}:{kind:"ready",text:Si}}function rn(e){let n=Ye.effective_reserve;if(e[n]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(I(e,n)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let t=T(e,n);return t===null||t<Me||t>Te?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+Me+" to "+Te}:{known:!0,value:t,reason:""}}function Mi(e,n,t,r,a=null){let o=e!==null&&t!==null?t>Math.ceil(e):null,i=a!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:n,targetPct:t,targetReason:r,planPct:a!==null&&a.known?a.value:null,planReason:a!==null&&!a.known?a.reason:"",nowText:e!==null?i+" "+e+" %":i+" unknown ("+n+")",targetText:t!==null?"Power cut target "+t+" %":"Power cut target unknown ("+r+")",planText:a===null?null:a.known?"Plan reserve now "+a.value+" %":"Plan reserve now unknown ("+a.reason+")",canRaise:o}}function jr(e){let n=e.snap.helpers;if(!n)return null;let t=Math.floor(e.nowMs/6e4),r=n.revision.known?n.revision.value:null,a=[B.start_script,B.cancel_script].filter(_=>e.states[_]===void 0),o=e.snap.fields.find(_=>_.path==="reserve.backupPct"),i=o&&o.known?o.value:null,s=n.startPolicy.ok?n.startPolicy.config:null,l=yi(e.states,e.guardedStart),c=Ri(l,n.confirmed,n.startPolicy.ok?{ok:!0}:{ok:!1,reasons:n.startPolicy.reasons},n.revision.known?null:n.revision.reason),u=e.snap.currentReserve,p=rn(e.states),v=n.active.length>0||n.held.length>0||p.known&&(i===null||p.value!==i),b=Mi(i,u?u.reason:"The backup reserve cannot be read.",s?s.cutReservePct:null,"the override limits are not usable",v?p:null),h=I(e.states,B.last_result);return{kinds:ue.map(_=>{let R=n.active.find(w=>w.override.kind===_)??null,x=[],C=null;if(!s)C=n.startPolicy.ok?null:n.startPolicy.reasons[0]??"The override limits are not usable.";else{let w=hr(_,s,e.clock),P=w.length?w[0]:null,O=fr(_,t,P?P.expiryMin:null,n.startPolicy,{clock:e.clock,currentReservePct:i});if(!O.ok&&(O.code==="RESERVE_UNKNOWN"||O.code==="RESERVE_BELOW_CURRENT"))C=O.error;else if(_==="prepare_power_cut"&&b.canRaise===!1){let A=b.nowPct,Y=Math.ceil(A);C="The power cut target ("+b.targetPct+" %) is not above the reserve now ("+A+" %"+(Y===A?"":", which the plan uses as "+Y+" %")+"), so it cannot raise the reserve."}else w.length===0?C="No length fits the owner's limits.":x=w.map(A=>({id:A.id,label:A.label,isDefault:A.isDefault,call:A.untilMin!==null?nn(_,{untilLocal:!0},r):nn(_,{expiryMin:A.expiryMin},r)}))}let k=n.held.find(w=>w.kind===_)??null,D=R||null,f=_==="prepare_power_cut"&&D&&typeof D.override.reservePct=="number"&&n.socPct!==null&&n.socPct<D.override.reservePct?Qt(n.socPct,D.override.reservePct):null;return{kind:_,label:Z[_],active:R!==null,activeText:R?"Active until "+R.expiresText+" (ends in "+ne(R.remainingMin)+")":k?Zt(k,t):null,held:k!==null,note:(R?R.note:k?k.note:"")||null,readback:xi(_,Z[_],e.cancels?.[_],r,h,n.records.find(w=>w.kind===_)),choices:x,blockedReason:C,cancel:R||k?Gr(_,r):null,belowReserve:f,reserve:_==="prepare_power_cut"?b:null}}),install:l,readiness:c,lastResult:h,missingScripts:a}}var me={script:"script.ecco_reserve_set",result_text:"input_text.ecco_reserve_set_result",fields:["value","confirm"],refusal_codes:["NOT_A_NUMBER","OUT_OF_RANGE","NOT_WHOLE","HELPER_UNREADABLE","DEFAULTS_PENDING","RESERVE_UNREADABLE","CONFIRM_NEEDED"],failure_codes:["WRITE_NOT_CONFIRMED"],result_prefixes:["OK","REFUSED","FAILED","WRITING"],min:0,max:80},ut=me.script,pt=me.min,mt=me.max;function zr(e){return typeof e=="number"&&Number.isFinite(e)&&Number.isInteger(e)&&e>=pt&&e<=mt}function an(e,n){return!zr(e)||typeof n!="boolean"?null:{domain:"script",service:"turn_on",data:{entity_id:ut,variables:{value:e,confirm:n}}}}function Yr(e){if(typeof e!="object"||e===null)return!1;let n=e;if(n.domain!=="script"||n.service!=="turn_on"||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let t=n.data;if(Object.keys(n.data).some(o=>o!=="entity_id"&&o!=="variables")||t.entity_id!==ut||typeof t.variables!="object"||t.variables===null||Array.isArray(t.variables))return!1;let r=t.variables,a=Object.keys(t.variables);return a.length!==2||!a.includes("value")||!a.includes("confirm")?!1:zr(r.value)&&typeof r.confirm=="boolean"}var Ae={owner_reserve:"input_number.ecco_minimum_reserve_soc",first_run_flag:"input_boolean.ecco_defaults_initialized",floor_status:"sensor.ecco_reserve_floor_status",floor_below:"binary_sensor.ecco_reserve_floor_registers_below_reserve"},on=me.result_text,Ti=3e4,Ai=["MATCH","BELOW","ABOVE","PENDING","UNREADABLE"],qr="A register reading is not proof of how the battery behaves.";function Xr(e){return typeof e=="number"&&Number.isFinite(e)&&Number.isInteger(e)&&e>=0&&e<=100?e:null}function Jr(e,n){if(typeof e!="string")return null;let t=e.replace(/\s+/g," ").trim();return t===""?null:t.slice(0,n)}function Pi(e){let n=Ae.floor_status,t=Ae.floor_below,r=y=>({available:!1,status:"UNAVAILABLE",floorPct:null,planPct:null,headline:y,reason:null,flagState:"unavailable",flagText:"The warning sensor was not read.",problem:y});if(e[n]===void 0)return r("The floor read-back was not found, so nothing can be said about the inverter's floor registers.");let a=I(e,n);if(a===null)return r("The floor read-back cannot be read (it is unavailable or unknown), so nothing can be said about the inverter's floor registers.");if(!Ai.includes(a))return r("The floor read-back reads a state this card does not know ("+a.slice(0,24)+"), so it is not used.");let o=a,i=e[n]?.attributes??{},s=Xr(i.floor_percent),l=Xr(i.effective_reserve_percent),c=Jr(i.reason,200),u;o==="MATCH"?u=(s!==null&&l!==null?"The inverter's floor registers read "+s+" %, the same as the reserve ECCO's plan uses ("+l+" %). ":"The inverter's floor registers read the same as the reserve ECCO's plan uses. ")+qr:o==="BELOW"?u=(s!==null&&l!==null?"The inverter's floor registers read "+s+" %, below the reserve ECCO's plan uses ("+l+" %). ":"The inverter's floor registers read below the reserve ECCO's plan uses. ")+"For now your reserve is a setting inside ECCO: it shapes ECCO's own plan and export starts, and the inverter has not been set to it.":o==="ABOVE"?u=(s!==null&&l!==null?"The inverter's floor registers read "+s+" %, above the reserve ECCO's plan uses ("+l+" %). ":"The inverter's floor registers read above the reserve ECCO's plan uses. ")+qr:o==="PENDING"?u="Waiting: the registers cannot be compared with the reserve right now (a lease, a restore, another write, an edit or a fresh configuration read is pending). Nothing is wrong.":u="The inverter's floor registers cannot be read, so nothing can be said about them.";let p=e[t]===void 0?null:I(e,t);if(p!=="on"&&p!=="off")return{available:!1,status:o,floorPct:s,planPct:l,headline:u,reason:c,flagState:"unavailable",flagText:"The warning sensor cannot be read.",problem:e[t]===void 0?"The floor read-back warning sensor was not found.":"The floor read-back warning sensor cannot be read."};let v=p,b=o==="BELOW"||o==="UNREADABLE",h=v==="on"?"Warning on: the registers read below the reserve, or cannot be read.":"Warning off. That is only what the registers say; it does not tell what the battery will do.";return v==="on"!==b?{available:!1,status:o,floorPct:s,planPct:l,headline:u,reason:c,flagState:v,flagText:h,problem:"The two floor read-back sensors disagree ("+o+", warning "+v+")."}:{available:!0,status:o,floorPct:s,planPct:l,headline:u,reason:c,flagState:v,flagText:h,problem:null}}var Ci={NOT_A_NUMBER:"Refused: the value was not one number. Nothing was written.",OUT_OF_RANGE:"Refused: the value is outside the allowed range. Nothing was written.",NOT_WHOLE:"Refused: the value must be a whole percent. Nothing was written.",HELPER_UNREADABLE:"Refused: your reserve (or its range) cannot be read, so a change cannot be judged. Nothing was written.",DEFAULTS_PENDING:"Refused: the first-run defaults are still pending, so a value written now would not last (the first-run seed would put its starting value over it at the next start). Nothing was written.",RESERVE_UNREADABLE:"Refused: the reserve ECCO's plan uses cannot be read, so a lowering cannot be judged. Nothing was written.",CONFIRM_NEEDED:"Not changed: Home Assistant asks you to confirm this change first. Nothing was written."},Di={WRITE_NOT_CONFIRMED:"Not confirmed: your reserve did not read back as requested after the write. Check it above. Nothing was retried."},Ni="Home Assistant reports the request went through.",Oi="Home Assistant reports that your reserve already was that value. Nothing was written.",Ii="Not finished: Home Assistant has not written its final answer. If this stays, the run did not finish and your reserve may or may not have changed.",$i="No answer yet.",qe="An answer this card does not know. It is shown as it is.";function Li(e){let n=on;if(e[n]===void 0)return{kind:"unavailable",code:null,text:null,lead:"The script's result text was not found, so its answers cannot be shown.",noChange:!1};let t=e[n]?.state;if(typeof t!="string"||t==="unavailable")return{kind:"unavailable",code:null,text:null,lead:"The script's result text cannot be read, so its answers cannot be shown.",noChange:!1};let r=Jr(t==="unknown"?"":t,255);if(r===null)return{kind:"none",code:null,text:null,lead:$i,noChange:!1};let a=me.result_prefixes,o=/^[A-Z]+/.exec(r)?.[0]??"";if(!a.includes(o))return{kind:"unknown",code:null,text:r,lead:qe,noChange:!1};if(o==="OK"){let l=/NO CHANGE/.test(r);return{kind:"ok",code:null,text:r,lead:l?Oi:Ni,noChange:l}}if(o==="WRITING")return{kind:"writing",code:null,text:r,lead:Ii,noChange:!1};let i=/^[A-Z]+ ([A-Z_]+)\b/.exec(r)?.[1]??"";return o==="REFUSED"?me.refusal_codes.includes(i)?{kind:"refused",code:i,text:r,lead:Ci[i]??qe,noChange:!1}:{kind:"unknown",code:null,text:r,lead:qe,noChange:!1}:me.failure_codes.includes(i)?{kind:"failed",code:i,text:r,lead:Di[i]??qe,noChange:!1}:{kind:"unknown",code:null,text:r,lead:qe,noChange:!1}}var Wi=/^[+-]?\d+(?:\.\d+)?$/;function Fi(e,n,t){let r=e.trim();if(r==="")return{ok:!1,code:"EMPTY",text:"Type a whole percent from "+n+" to "+t+"."};if(!Wi.test(r))return{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+n+" to "+t+"."};let a=Number(r);return Number.isFinite(a)?Number.isInteger(a)?a<n||a>t?{ok:!1,code:"OUT_OF_RANGE",text:"Your reserve must be from "+n+" to "+t+" percent."}:{ok:!0,value:a}:{ok:!1,code:"NOT_WHOLE",text:"Your reserve must be a whole percent."}:{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+n+" to "+t+"."}}function Qr(){return{draft:null,confirming:null,sent:null}}var Ui="Changing your reserve changes what ECCO's plan uses. It does not change the inverter.",Zr=Ui;function we(e){return e===null?"unknown":e+" %"}function Vi(e,n){let t=e[n]?.attributes??{},r=typeof t.min=="number"?t.min:null,a=typeof t.max=="number"?t.max:null;if(r===null||a===null||!Number.isFinite(r)||!Number.isFinite(a))return null;let o=Math.max(pt,Math.ceil(r)),i=Math.min(mt,Math.floor(a));return o<=i?{lo:o,hi:i}:null}function Gi(e,n,t){let r=n.known&&n.value!==null&&n.value>e?" A power-cut reserve is running, so the plan keeps using "+n.value+" % until it ends.":"";return t<e?"Lowering your reserve from "+e+" % to "+t+" % lets ECCO's own export starts, and what the TOU editor accepts, go down to "+t+" %. It does not change the inverter."+r:n.known&&n.value!==null&&t<n.value?"Your reserve "+e+" % to "+t+" % stays below the reserve ECCO's plan uses now ("+(n.value??"?")+" %), because a power-cut reserve is running. The plan keeps using "+(n.value??"?")+" % until it ends.":"Home Assistant asked for a confirmation before setting your reserve to "+t+" %. Nothing is written until you confirm. It does not change the inverter."}function Hi(e){return(e.status==="MATCH"||e.status==="BELOW"||e.status==="ABOVE")&&e.floorPct!==null?e.floorPct+" %":e.status==="PENDING"?"waiting":e.status==="UNREADABLE"?"cannot be read":"unknown"}function ea(e){let{states:n,ownerEntity:t,ui:r}=e,a=qt(n,t),o=rn(n),i=Pi(n),s=Li(n),l=n[on]===void 0?null:n[on]?.state??null,c=t===Ae.owner_reserve?Vi(n,Ae.owner_reserve):null,u=c?c.lo:pt,p=c?c.hi:mt,v="none",b=null,h=r.sent;if(h!==null&&(l===h.answerBefore?v=e.nowMs-h.atMs>Ti?"no_answer":"waiting":v="answered"),h!==null&&v==="answered"){let Y=a.known?a.value:null;s.kind==="ok"?b=Y===h.value?{outcome:"confirmed",text:"Confirmed: your reserve reads "+h.value+" %."}:{outcome:"not_confirmed",text:"NOT confirmed: Home Assistant reported OK, but your reserve reads "+we(Y)+" now, not "+h.value+" %."}:s.kind==="refused"?b={outcome:"refused",text:"Your reserve reads "+we(Y)+"."}:s.kind==="failed"?b={outcome:"not_confirmed",text:"Your reserve reads "+we(Y)+" now. Check it in Home Assistant's settings."}:s.kind==="writing"?b={outcome:"pending",text:"Your reserve reads "+we(Y)+" now; the request has not finished."}:b={outcome:"unknown",text:"Your reserve reads "+we(Y)+"."}}let y={phase:v,answerRaw:l,readback:b,sentText:h===null?null:"Sent: set your reserve to "+h.value+" %"+(h.confirm?" (confirmed).":".")},_=null;e.scriptPresent?t!==Ae.owner_reserve?_=t===void 0||t===""?"No reserve entity is configured (plan.reserve), so your reserve cannot be changed here.":"This card's reserve entity (plan.reserve) is not the helper the guarded reserve script writes, so your reserve cannot be changed here.":!a.known||a.value===null?_="Your reserve cannot be read ("+a.reason.replace(/\.$/,"")+"), so it cannot be changed here.":c===null?_="The allowed range of your reserve cannot be read, so it cannot be changed here.":I(n,Ae.first_run_flag)!=="on"?_="The first-run defaults are still pending (the first-run flag does not read on), so a value written now would not last and the guarded reserve script would refuse it. Nothing is sent.":s.kind==="unavailable"?_="Your reserve cannot be changed here. "+s.lead:i.available?v==="waiting"&&(_="Waiting for Home Assistant to answer the last request."):_=(i.problem??"The floor read-back is not available.").replace(/\.$/,"")+", so the control is off until it is.":_="The guarded reserve script was not found, so your reserve cannot be changed here.";let R=_===null,x=a.known&&a.value!==null?a.value:null,C=r.draft!==null?r.draft:x===null?"":String(x),k=Fi(C,u,p),D=null,f=null,w="none",P=null,O=null;if(!k.ok)D=r.draft===null?null:k.text;else if(x!==null){f=k.value;let Y=h!==null&&v==="answered"&&!h.confirm&&h.value===f&&s.kind==="refused"&&s.code==="CONFIRM_NEEDED";f===x?(w="no_change",D=r.draft===null?null:"This is already your reserve."):!o.known&&f<x?(w="blocked",D="The reserve ECCO's plan uses cannot be read ("+o.reason+"), so a lowering cannot be judged and is not offered."):Y||o.known&&o.value!==null&&(f<x||f<o.value)?(w="lower_confirm",P="Lower to "+f+" %",r.confirming!==null&&r.confirming.value===f&&(O={value:f,text:Gi(x,o,f),confirmText:"Confirm: set "+f+" %",keepText:"Keep "+x+" %"})):(w="set",P="Set to "+f+" %")}let A={enabled:R,disabledWhy:_,lo:u,hi:p,fieldText:C,value:f,problem:D,action:w,setText:P,confirm:O};return{standing:"Your reserve is a setting inside ECCO's plan. Ordinary use of the house can still take the battery below it, and it does nothing if Home Assistant is down. An independent reserve is planned for a later version.",ownerText:we(x),ownerKnown:x!==null,planText:we(o.known?o.value:null),planKnown:o.known,floorText:Hi(i),readback:i,result:s,request:y,edit:A}}function ta(e,n){return{draft:n,confirming:null,sent:e.sent}}function na(e,n,t){let r=n.edit;if(!r.enabled||r.value===null||n.request.phase==="waiting")return{ui:e,call:null};if(r.action==="lower_confirm")return{ui:{draft:e.draft,confirming:{value:r.value},sent:e.sent},call:null};if(r.action!=="set")return{ui:e,call:null};let a=an(r.value,!1);return a===null?{ui:e,call:null}:{ui:{draft:e.draft,confirming:null,sent:{value:r.value,confirm:!1,answerBefore:n.request.answerRaw,atMs:t}},call:a}}function ra(e,n,t){let r=n.edit;if(!r.enabled||r.value===null||r.action!=="lower_confirm"||n.request.phase==="waiting")return{ui:e,call:null};let a=e.confirming!==null&&e.confirming.value===r.value;if(!a)return{ui:e,call:null};let o=an(r.value,a);return o===null?{ui:e,call:null}:{ui:{draft:e.draft,confirming:null,sent:{value:r.value,confirm:a,answerBefore:n.request.answerRaw,atMs:t}},call:o}}function aa(e){return{draft:null,confirming:null,sent:e.sent}}var oa={MATCH:{label:"Registers match",icon:"mdi:equal"},BELOW:{label:"Registers below",icon:"mdi:arrow-down-bold-outline"},ABOVE:{label:"Registers above",icon:"mdi:arrow-up-bold-outline"},PENDING:{label:"Waiting",icon:"mdi:progress-clock"},UNREADABLE:{label:"Cannot be read",icon:"mdi:help-circle-outline"},UNAVAILABLE:{label:"Not available",icon:"mdi:help-circle-outline"}},hc=Object.values(oa).map(e=>e.label);function Bi(e,n){let t=e.edit,r=e.readback,a=e.request,o=e.result,i=oa[r.status]??{label:"Not available",icon:"mdi:help-circle-outline"};return d`
      <div class="plan-block reserve-panel" data-block="reserve">
        <h3 class="plan-heading">Your reserve</h3>
        <p class="plan-reason reserve-effect" data-reserve-effect>${Zr}</p>
        <p class="plan-reason reserve-standing" data-reserve-standing role="note">${e.standing}</p>
        <dl class="plan-figures reserve-figures">
          <div class="plan-figure ${e.ownerKnown?"":"is-unknown"}" data-figure="reserve-own">
            <dt>Your reserve</dt>
            <dd><span class="plan-figure-value">${e.ownerText}</span></dd>
          </div>
          <div class="plan-figure ${e.planKnown?"":"is-unknown"}" data-figure="reserve-plan">
            <dt>Plan reserve now</dt>
            <dd><span class="plan-figure-value">${e.planText}</span></dd>
          </div>
          <div class="plan-figure" data-figure="reserve-floor">
            <dt>Inverter floor registers</dt>
            <dd>
              <span class="plan-figure-value">${e.floorText}</span>
              <span class="plan-chip reserve-chip" data-chip=${r.status} title="What the registers read, compared with the reserve. A register is not behaviour."><ha-icon icon=${i.icon} aria-hidden="true"></ha-icon><span class="plan-chip-text">${i.label}</span></span>
            </dd>
          </div>
        </dl>
        <p class="plan-reason reserve-readback" data-readback=${r.status} role="status">${r.headline}</p>
        <p class="plan-reason reserve-flag" data-readback-flag=${r.flagState}>${r.flagText}</p>
        ${r.reason?d`<details class="plan-why"><summary>Why?</summary><p class="plan-reason" data-readback-reason>${r.reason}</p></details>`:m}
        <div class="reserve-edit" data-reserve-edit=${t.enabled?"on":"off"}>
          <div class="reserve-field">
            <span class="plan-note">Set your reserve (whole percent, ${t.lo} to ${t.hi})</span>
            <span class="reserve-row">
              <input class="reserve-input" type="number" inputmode="numeric" min=${t.lo} max=${t.hi} step="1" .value=${t.fieldText} ?disabled=${!t.enabled}
                aria-label=${"Your reserve in percent, "+t.lo+" to "+t.hi} data-reserve-input @input=${s=>n.type(s.target.value)} />
              <button type="button" class="plan-control-btn reserve-btn" data-reserve-set ?disabled=${!t.enabled||t.setText===null} @click=${()=>n.set()}>${t.setText??"Set"}</button>
            </span>
          </div>
          ${t.disabledWhy?d`<p class="plan-reason" data-reserve-disabled role="note">${t.disabledWhy}</p>`:m}
          ${t.enabled&&t.problem?d`<p class="plan-reason" data-reserve-problem role="note">${t.problem}</p>`:m}
          ${t.enabled&&t.confirm?d`<div class="reserve-confirm" data-reserve-confirm role="alert">
                <p class="plan-reason reserve-confirm-text" data-reserve-confirm-text>${t.confirm.text}</p>
                <div class="plan-control-buttons">
                  <button type="button" class="plan-control-btn is-default reserve-btn" data-reserve-confirm-yes @click=${()=>n.confirm()}>${t.confirm.confirmText}</button>
                  <button type="button" class="plan-control-btn reserve-btn" data-reserve-confirm-keep @click=${()=>n.keep()}>${t.confirm.keepText}</button>
                </div>
              </div>`:m}
        </div>
        ${a.sentText&&a.phase==="waiting"?d`<p class="plan-reason" data-reserve-request="waiting" role="status">${a.sentText} Waiting for Home Assistant's answer.</p>`:m}
        ${a.sentText&&a.phase==="no_answer"?d`<p class="plan-reason reserve-warn" data-reserve-request="no_answer" role="status">${a.sentText} No answer after 30 seconds. Your reserve may or may not have changed: check the value above.</p>`:m}
        ${a.sentText&&a.phase==="answered"&&a.readback?d`<p class="plan-reason reserve-answer" data-reserve-request="answered" data-readback-outcome=${a.readback.outcome} role="status">${a.sentText} ${o.lead} ${a.readback.text}</p>`:m}
        ${o.text?d`<p class="plan-reason plan-result" data-reserve-result role="status">Last answer: ${o.text}</p>`:o.kind==="unavailable"?m:d`<p class="plan-reason" data-reserve-result-none>${o.lead}</p>`}
      </div>
    `}function ia(){return{ui:Qr()}}function sa(e,n,t){return({config:r,states:a,nowMs:o})=>{if(r?.plan?.reserve_panel!==!0)return m;let i=t.ui,s=ea({states:a,ownerEntity:r.plan.reserve,scriptPresent:a[ut]!==void 0,ui:i,nowMs:o}),l=c=>{t.ui=c.ui,c.call&&e(c.call),n()};return Bi(s,{type:c=>{t.ui===i&&(t.ui=ta(t.ui,c),n())},set:()=>{t.ui===i&&l(na(i,s,o))},confirm:()=>{t.ui===i&&l(ra(i,s,o))},keep:()=>{t.ui===i&&(t.ui=aa(t.ui),n())}})}}var la=J`
  .reserve-panel {
    margin-top: 12px;
    min-width: 0;
  }
  .reserve-figures {
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  }
  .reserve-edit {
    margin-top: 8px;
    min-width: 0;
  }
  .reserve-field {
    display: block;
    min-width: 0;
  }
  .reserve-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 8px;
    margin-top: 4px;
  }
  .reserve-input {
    box-sizing: border-box;
    width: 96px;
    min-height: 44px;
    padding: 6px 10px;
    border-radius: 12px;
    border: 1px solid var(--eaa-border);
    background: transparent;
    color: inherit;
    font: inherit;
    font-weight: 600;
  }
  .reserve-input:focus-visible {
    outline: 2px solid var(--eaa-accent);
    outline-offset: 2px;
  }
  .reserve-input:disabled,
  .reserve-btn:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }
  .reserve-btn {
    min-height: 44px;
  }
  .reserve-confirm {
    margin-top: 6px;
    padding: 8px 10px;
    border-radius: 12px;
    border: 1px solid var(--eaa-warning);
  }
  .reserve-confirm-text,
  .reserve-warn,
  .reserve-flag[data-readback-flag="on"] {
    color: var(--eaa-warning);
  }
  .reserve-answer[data-readback-outcome="confirmed"] {
    color: var(--eaa-ok);
  }
  .reserve-answer[data-readback-outcome="not_confirmed"] {
    color: var(--eaa-fault);
  }
  .reserve-chip[data-chip="MATCH"] {
    color: var(--eaa-ok);
  }
  .reserve-chip[data-chip="BELOW"],
  .reserve-chip[data-chip="ABOVE"],
  .reserve-chip[data-chip="PENDING"] {
    color: var(--eaa-warning);
  }
  .reserve-chip[data-chip="UNREADABLE"],
  .reserve-chip[data-chip="UNAVAILABLE"] {
    color: var(--eaa-text-muted);
    border-style: dashed;
  }
`;function sn(e){return d`<span class="plan-chip chip-${e.kind.toLowerCase()}" title=${e.meaning}><ha-icon icon=${e.icon} aria-hidden="true"></ha-icon><span class="plan-chip-text">${e.label}</span></span>`}function da(e){return d`
    <div class="plan-figure ${e.known?"":"is-unknown"}" data-figure=${e.key}>
      <dt>${e.label}</dt>
      <dd>
        <span class="plan-figure-value">${e.text}</span>
        ${e.note?d`<span class="plan-note">${e.note}</span>`:m}
        ${sn(e.chip)}
        ${e.known?m:d`<span class="plan-reason">${e.reason}</span>`}
      </dd>
    </div>
  `}function ua(e){return d`
    <li class="plan-setting ${e.known?"":"is-unknown"}" data-setting=${e.path}>
      <span class="plan-setting-label">${e.label}</span>
      <span class="plan-setting-value">${e.text}</span>
      ${sn(e.chip)}
      ${e.known?e.remarks.map(n=>d`<span class="plan-reason">${n}</span>`):d`<span class="plan-reason">${e.reason}</span>`}
    </li>
  `}function Ki(e){return d`
    <li class="plan-setting" data-override=${e.kind}>
      <span class="plan-setting-label">${e.label}</span>
      <span class="plan-setting-value">${e.untilText}</span>
      <span class="plan-note">${e.countdownText}</span>
      <span class="plan-reason">${e.effectText}</span>
      ${e.note?d`<span class="plan-reason" data-override-note>${e.note}</span>`:m}
      ${e.belowReserve?d`<span class="plan-reason plan-below-reserve" data-below-reserve role="note">${e.belowReserve}</span>`:m}
    </li>
  `}function ji(e){return d`
    <li class="plan-setting" data-override-held=${e.kind}>
      <span class="plan-setting-label">${e.label}</span>
      <span class="plan-setting-value">${e.text}</span>
      <span class="plan-reason">${e.note}</span>
    </li>
  `}function pa(e,n=!1){return d`
    <div class="plan-override-block" data-block="overrides">
      ${e.rows.length?d`<ul class="plan-settings">${e.rows.map(Ki)}</ul>`:m}${e.held.length?d`<ul class="plan-settings" data-override-held-list>${e.held.map(ji)}</ul>`:m}${n&&(e.rows.length||e.held.length)?d`<p class="plan-reason" data-records-note>${e.recordsNote}</p>`:m}
      <p class="plan-reason" data-override-policy=${e.policyOk?"ok":"unusable"}>${e.policyLine}</p>
      ${e.reasons.length?d`<ul class="plan-reasons">${e.reasons.map(t=>d`<li>${t}</li>`)}</ul>`:m}
      ${e.warnings.length?d`<ul class="plan-reasons">${e.warnings.map(t=>d`<li>${t}</li>`)}</ul>`:m}
      ${e.problems.length?d`<ul class="plan-reasons" data-override-problems>${e.problems.map(t=>d`<li>${t}</li>`)}</ul>`:m}
      ${e.missing.length?d`<p class="plan-reason">Plan helper entities not found: ${e.missing.join(", ")}.</p>`:m}
      ${e.proposed.length?d`
            <details class="plan-why">
              <summary>Proposed values (not in use)</summary>
              <ul>${e.proposed.map(t=>d`<li>${t}</li>`)}</ul>
            </details>
          `:m}
      <p class="plan-reason">${e.revisionText}</p>${n?m:d`
      <p class="plan-reason">${e.note}</p>`}
    </div>
  `}function ma(e){return d`
    <li class="plan-slot ${e.mismatch?"is-mismatch":""}" data-slot=${e.index}>
      <div class="plan-slot-head">
        <span class="plan-slot-name">Slot ${e.index}</span>
        <span class="plan-slot-range">${e.rangeText}</span>
        ${sn(e.chip)}
      </div>
      <div class="plan-slot-line"><span class="plan-slot-key">Intended</span> ${e.intendedText} <span class="plan-note">${e.originText}</span></div>
      <div class="plan-slot-line"><span class="plan-slot-key">Inverter</span> ${e.inverterText??"not read"}</div>
      ${e.mismatch?d`<p class="plan-mismatch" role="note"><ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon><span>${e.mismatch}</span></p>`:m}
    </li>
  `}function zi(e,n,t){let r=e.tou;return d`
      <h2 class="plan-title">Plan <span class="plan-badge"><ha-icon icon="mdi:shield-check-outline" aria-hidden="true"></ha-icon>Guarded controls</span></h2>
      <p class="plan-statusline" role="status"><ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon><span>${e.statusLine}</span></p>

      <div class="plan-block" data-block="tomorrow">
        <details class="plan-why plan-fold" data-fold="tomorrow">
          <summary><h3 class="plan-heading">Tomorrow's Plan</h3><span class="plan-fold-line" data-summary="tomorrow">${t.tomorrow}</span></summary>
          ${e.adviceNote?d`<p class="plan-reason plan-advice-note">${e.adviceNote}</p>`:m}
          <dl class="plan-figures">${e.figures.map(a=>da(a.key==="reserve"?{...a,label:"Your reserve"}:a))}</dl>
          <details class="plan-why">
            <summary>Why?</summary>
            <ul>${e.why.map(a=>d`<li data-origin=${a.origin}>${a.text}</li>`)}</ul>
          </details>
          <details class="plan-why plan-settings-details">
            <summary>Planned settings</summary>
            <ul class="plan-settings">${e.settings.map(ua)}</ul>
          </details>
        </details>
        <p class="plan-overrides">${e.overridesLine}</p>${e.overrideBlock?d`<details class="plan-why plan-fold ${t.limitsAttention?"needs-attention":""}" data-fold="limits">
              <summary><span class="plan-fold-title">Override limits and records</span><span class="plan-fold-line" data-summary="limits">${t.limits}</span></summary>
              ${pa(e.overrideBlock,!0)}
            </details>`:m}${n}
      </div>

      <div class="plan-block" data-block="tou">
        <details class="plan-why plan-fold" data-fold="tou">
          <summary><h3 class="plan-heading">Six-slot TOU timeline${r.statusText?d` <span class="plan-note">${r.statusText}</span>`:m}</h3><span class="plan-fold-line" data-summary="tou">${t.tou}</span></summary>
          <p class="plan-tou-headline">${r.headline}</p>
          ${r.reasons.length?d`<ul class="plan-reasons">${r.reasons.map(a=>d`<li>${a}</li>`)}</ul>`:m}
          ${r.slots.length?d`
                <div class="plan-bar" aria-hidden="true">
                  ${r.slots.map(a=>d`<span class="plan-seg ${a.mismatch?"is-mismatch":""}" style=${"flex-grow:"+a.spanMin}>${a.index}</span>`)}
                </div>
                <ol class="plan-slots">${r.slots.map(ma)}</ol>
              `:m}
        </details>
      </div>
    `}function ca(e,n,t){let r=e.tou,a=t?d`<span class="plan-badge"><ha-icon icon="mdi:shield-check-outline" aria-hidden="true"></ha-icon>Guarded controls</span>`:d`<span class="plan-badge"><ha-icon icon="mdi:eye-outline" aria-hidden="true"></ha-icon>Read only</span>`;return d`
      <h2 class="plan-title">Plan ${a}</h2>
      <p class="plan-statusline" role="status"><ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon><span>${e.statusLine}</span></p>

      <div class="plan-block" data-block="tomorrow">
        <h3 class="plan-heading">Tomorrow's Plan</h3>
        ${e.adviceNote?d`<p class="plan-reason plan-advice-note">${e.adviceNote}</p>`:m}
        <dl class="plan-figures">${e.figures.map(da)}</dl>
        <details class="plan-why">
          <summary>Why?</summary>
          <ul>${e.why.map(o=>d`<li data-origin=${o.origin}>${o.text}</li>`)}</ul>
        </details>
        <details class="plan-why plan-settings-details">
          <summary>Planned settings</summary>
          <ul class="plan-settings">${e.settings.map(ua)}</ul>
        </details>
        <p class="plan-overrides">${e.overridesLine}</p>${e.overrideBlock?pa(e.overrideBlock):m}${n}
      </div>

      <div class="plan-block" data-block="tou">
        <h3 class="plan-heading">Six-slot TOU timeline${r.statusText?d` <span class="plan-note">${r.statusText}</span>`:m}</h3>
        <p class="plan-tou-headline">${r.headline}</p>
        ${r.reasons.length?d`<ul class="plan-reasons">${r.reasons.map(o=>d`<li>${o}</li>`)}</ul>`:m}
        ${r.slots.length?d`
              <div class="plan-bar" aria-hidden="true">
                ${r.slots.map(o=>d`<span class="plan-seg ${o.mismatch?"is-mismatch":""}" style=${"flex-grow:"+o.spanMin}>${o.index}</span>`)}
              </div>
              <ol class="plan-slots">${r.slots.map(ma)}</ol>
            `:m}
      </div>
    `}function Yi(e,n=m,t=m){return n!==m?d`
    <section class="plan-section plan-compact" aria-label="Plan, with guarded controls">${zi(e,n,Pr(e))}${t}</section>
  `:t!==m?d`
    <section class="plan-section" aria-label="Plan, with guarded controls">${ca(e,m,!0)}${t}</section>
  `:d`
    <section class="plan-section" aria-label="Plan, read only">${ca(e,m,!1)}</section>
  `}function ha(e,n,t,r,a){if(!e||e.show_plan!==!0)return m;let o=typeof t=="number"&&Number.isFinite(t)?t:Date.now(),i=Er(e,n??{},Math.floor(o/6e4)),s=Ar(i),l=e.dump_to_grid?.guarded_start;return Yi(s,r?r({snap:i,states:n??{},nowMs:o,guardedStart:typeof l=="string"?l:null}):m,a?a({config:e,states:n??{},nowMs:o}):m)}var fa=J`
  .plan-section {
    margin-top: 18px;
    padding: 14px;
    border-radius: 16px;
    background: var(--eaa-surface);
    border: 1px solid var(--eaa-border);
    min-width: 0;
  }
  .plan-title {
    margin: 0 0 8px;
    font-size: 16px;
    font-weight: 700;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .plan-badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding: 2px 8px;
    border-radius: 999px;
    border: 1px solid var(--eaa-border);
    color: var(--eaa-text-muted);
  }
  .plan-badge ha-icon,
  .plan-statusline ha-icon,
  .plan-mismatch ha-icon {
    --mdc-icon-size: 16px;
    flex: 0 0 auto;
  }
  .plan-statusline {
    display: flex;
    gap: 8px;
    align-items: flex-start;
    margin: 0 0 12px;
    font-size: 13px;
    color: var(--eaa-text-muted);
    overflow-wrap: anywhere;
  }
  .plan-block {
    margin-top: 12px;
    min-width: 0;
  }
  .plan-heading {
    margin: 0 0 6px;
    font-size: 14px;
    font-weight: 700;
  }
  .plan-figures {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 10px;
    margin: 0;
  }
  .plan-figure {
    min-width: 0;
    padding: 8px 10px;
    border-radius: 12px;
    border: 1px solid var(--eaa-border);
  }
  .plan-figure dt {
    font-size: 12px;
    color: var(--eaa-text-muted);
  }
  .plan-figure dd {
    margin: 2px 0 0;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 8px;
    align-items: center;
    min-width: 0;
  }
  .plan-figure-value {
    font-size: 18px;
    font-weight: 700;
  }
  .plan-figure.is-unknown .plan-figure-value {
    font-size: 15px;
    font-style: italic;
    color: var(--eaa-text-muted);
  }
  .plan-note {
    font-size: 11px;
    color: var(--eaa-text-muted);
  }
  .plan-reason {
    flex-basis: 100%;
    font-size: 12px;
    color: var(--eaa-text-muted);
    overflow-wrap: anywhere;
  }
  .plan-chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    border: 1px solid currentColor;
    white-space: nowrap;
  }
  .plan-chip ha-icon {
    --mdc-icon-size: 14px;
  }
  .chip-proposed { color: var(--eaa-schedule); }
  .chip-armed { color: var(--eaa-armed); }
  .chip-executing { color: var(--eaa-accent); }
  .chip-applied_verified { color: var(--eaa-ok); }
  .chip-mismatch { color: var(--eaa-fault); }
  .chip-unknown { color: var(--eaa-text-muted); border-style: dashed; }
  .plan-why {
    margin-top: 10px;
    font-size: 13px;
  }
  .plan-why summary {
    cursor: pointer;
    min-height: 36px;
    display: flex;
    align-items: center;
    font-weight: 600;
  }
  .plan-why ul,
  .plan-reasons,
  .plan-slots,
  .plan-settings {
    margin: 4px 0 0;
    padding-left: 18px;
  }
  .plan-why li,
  .plan-reasons li {
    overflow-wrap: anywhere;
    margin-bottom: 4px;
  }
  .plan-settings,
  .plan-slots {
    list-style: none;
    padding-left: 0;
  }
  .plan-setting {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 8px;
    align-items: center;
    padding: 6px 0;
    border-top: 1px solid var(--eaa-border);
  }
  .plan-setting-label {
    flex: 1 1 160px;
    min-width: 0;
  }
  .plan-setting-value {
    font-weight: 600;
  }
  .plan-setting.is-unknown .plan-setting-value {
    font-style: italic;
    color: var(--eaa-text-muted);
  }
  .plan-overrides {
    margin: 10px 0 0;
    font-size: 12px;
    color: var(--eaa-text-muted);
  }
  /* The compact guarded view: folded regions with an always-visible one-line summary. */
  .plan-compact .plan-block {
    margin-top: 6px;
  }
  .plan-compact .plan-statusline {
    margin: 0 0 6px;
    font-size: 12px;
  }
  .plan-fold {
    margin-top: 6px;
    border-top: 1px solid var(--eaa-border);
  }
  .plan-fold > summary {
    flex-wrap: wrap;
    gap: 2px 10px;
    min-height: 36px;
  }
  .plan-fold > summary .plan-heading,
  .plan-fold > summary .plan-fold-title {
    margin: 0;
    font-size: 14px;
    font-weight: 700;
  }
  .plan-fold > summary::before {
    content: "";
    flex: 0 0 auto;
    align-self: center;
    border-left: 6px solid var(--eaa-text-muted);
    border-top: 4px solid transparent;
    border-bottom: 4px solid transparent;
    margin-right: 2px;
  }
  .plan-fold[open] > summary::before {
    transform: rotate(90deg);
  }
  .plan-fold-line {
    flex: 1 1 200px;
    min-width: 0;
    font-size: 12px;
    font-weight: 400;
    color: var(--eaa-text-muted);
    overflow-wrap: anywhere;
  }
  .plan-fold.needs-attention > summary .plan-fold-line {
    color: var(--eaa-warning);
  }
  .plan-tou-headline {
    margin: 0 0 6px;
    font-size: 13px;
    overflow-wrap: anywhere;
  }
  .plan-reasons {
    font-size: 12px;
    color: var(--eaa-warning);
  }
  .plan-bar {
    display: flex;
    gap: 2px;
    margin: 8px 0;
    height: 24px;
  }
  .plan-seg {
    flex-basis: 0;
    min-width: 18px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: 700;
    border-radius: 6px;
    background: color-mix(in srgb, var(--eaa-accent) 22%, transparent);
    border: 1px solid var(--eaa-border);
  }
  .plan-seg.is-mismatch {
    background: color-mix(in srgb, var(--eaa-fault) 28%, transparent);
    border-style: dashed;
  }
  .plan-slot {
    padding: 8px 10px;
    margin-bottom: 8px;
    border-radius: 12px;
    border: 1px solid var(--eaa-border);
    font-size: 13px;
    min-width: 0;
  }
  .plan-slot.is-mismatch {
    border-color: var(--eaa-fault);
    border-style: dashed;
  }
  .plan-slot-head {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 8px;
    align-items: center;
  }
  .plan-slot-name {
    font-weight: 700;
  }
  .plan-slot-key {
    display: inline-block;
    min-width: 64px;
    color: var(--eaa-text-muted);
  }
  .plan-slot-line {
    margin-top: 2px;
    overflow-wrap: anywhere;
  }
  .plan-mismatch {
    display: flex;
    gap: 6px;
    align-items: flex-start;
    margin: 6px 0 0;
    font-size: 12px;
    color: var(--eaa-fault);
    overflow-wrap: anywhere;
  }
  ${la}
`;function qi(e,n){if(typeof e!="number"||!Number.isFinite(e))return null;let r=(c=>((Math.floor(c/6e4)-n(c))%1440+1440)%1440)(e),a=n(e),o=a-n(e+864e5);if(o===0)return{nowWallMin:r,day:{changeAtMin:0,deltaMin:0}};if(o!==60&&o!==-60)return null;let i=e,s=e+864e5;for(;s-i>6e4;){let c=Math.floor((i+s)/2);n(c)===a?i=c:s=c}let l=((Math.floor(s/6e4)-a)%1440+1440)%1440;return{nowWallMin:r,day:{changeAtMin:l,deltaMin:o}}}function ga(e){return qi(e,n=>new Date(n).getTimezoneOffset())}var ln=e=>{let n=e?.target;return typeof n?.value=="string"?n.value:""};function ba(e,n){let t=e.mode==="Auto";return d`
    <div class="plan-controls plan-gentle" data-block="gentle">
      <div class="plan-controls-head">
        <h3 class="plan-heading">Gentle charging</h3>
      </div>
      <div class="plan-control" data-gentle-row="mode">
        <span class="plan-setting-label">Mode</span>
        <div class="plan-control-buttons">
          ${Or.map(r=>d`<button type="button" class="plan-control-btn ${e.mode===r?"is-default":""}" data-gentle-mode=${r}
              aria-pressed=${e.mode===r?"true":"false"} aria-label=${"Gentle charging mode: "+r}
              @click=${()=>{let a=Ir(r);a&&n(a)}}>${r}</button>`)}
        </div>
        ${e.modeReadable?m:d`<p class="plan-reason" data-gentle-mode-note>The mode cannot be read, so ECCO treats it as Manual.</p>`}
      </div>
      <div class="plan-control plan-gentle-fields" data-gentle-row="fields">
        ${t?d`<div class="plan-gentle-field" data-gentle-field="current">
              <span class="plan-setting-label">Current</span>
              <span class="plan-setting-value" data-gentle-auto-current>${e.autoCurrent!==null?e.autoCurrent+" A, chosen by ECCO (read only)":"waiting for measurements"}</span>
            </div>`:d`<label class="plan-gentle-field" data-gentle-field="current">
              <span class="plan-setting-label">Current</span>
              <select class="plan-gentle-input" data-gentle-input="current" aria-label="Gentle charging current in amps"
                @change=${r=>{let a=$r(ln(r));a&&n(a)}}>
                ${e.manualCurrent===null?d`<option value="" selected disabled>not set</option>`:m}
                ${Vr().map(r=>d`<option value=${String(r)} ?selected=${r===e.manualCurrent}>${r} A</option>`)}
              </select>
            </label>`}
        <label class="plan-gentle-field" data-gentle-field="target">
          <span class="plan-setting-label">Target battery level</span>
          <input class="plan-gentle-input" type="number" inputmode="numeric" min="0" max="100" step="1" data-gentle-input="target"
            aria-label="Gentle charging target battery level in percent (0 means not set)" .value=${e.targetSoc===null?"":String(e.targetSoc)}
            @change=${r=>{let a=Lr(ln(r));a&&n(a)}} />
          <span class="plan-note">% (0 means not set)</span>
        </label>
        <label class="plan-gentle-field" data-gentle-field="finish">
          <span class="plan-setting-label">Finish by</span>
          <input class="plan-gentle-input" type="time" data-gentle-input="finish" aria-label="Gentle charging finish time" .value=${e.finishTime??""}
            @change=${r=>{let a=Wr(ln(r));a&&n(a)}} />
        </label>
      </div>
      <p class="plan-reason plan-gentle-status" data-gentle-status role="status">${e.status}</p>
      <p class="plan-reason" data-gentle-note>These settings only choose what the guarded Gentle charge start asks for. They do not start a charge. The target and the finish time are used when the inverter schedule has no grid charge window running now.</p>
    </div>
  `}var va=J`
  .plan-gentle {
    border-top: 1px solid var(--eaa-border);
    padding-top: 6px;
  }
  .plan-gentle-fields {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 16px;
    align-items: flex-end;
  }
  .plan-gentle-field {
    display: flex;
    flex-wrap: wrap;
    gap: 2px 8px;
    align-items: center;
    min-width: 0;
  }
  .plan-gentle-input {
    min-height: 40px;
    min-width: 72px;
    padding: 4px 8px;
    border-radius: 8px;
    border: 1px solid var(--eaa-border);
    background: transparent;
    color: inherit;
    font: inherit;
  }
  .plan-gentle-input:focus-visible {
    outline: 2px solid var(--eaa-accent);
    outline-offset: 2px;
  }
  .plan-gentle-status {
    font-weight: 600;
    color: inherit;
  }
`;var Xi={hold_battery:"Holds back ECCO's own scheduled and guarded export starts and ECCO's own guarded Gentle charge start. It does not stop the battery charging or discharging, and it does not stop the dongle's own Start button.",skip_tonight:"Holds back ECCO's own scheduled and guarded export starts tonight and ECCO's own guarded Gentle charge start tonight. It does not stop an export or a Gentle charge that is already running, and it does not change the inverter's own time-of-use charging. It does not stop the battery charging or discharging, and it does not stop the dongle's own Start button.",prepare_power_cut:"Sets the reserve ECCO's plan uses to the larger of your own reserve and the power-cut reserve, and holds back ECCO's own export starts and ECCO's own guarded Gentle charge start. It does not change the inverter's own reserve and does not stop the house using the battery. It does not charge the battery."},Ji={hold_battery:"Holds back ECCO's own export starts and its Gentle charge start.",skip_tonight:"Holds back ECCO's own export starts and its Gentle charge start tonight. The inverter's own charging is not changed.",prepare_power_cut:"Raises the reserve ECCO's plan uses and holds back its export starts and its Gentle charge start. Never charges."},Qi="Partial protection only: the dongle's own Start button (the Dump to Grid or Free Power start entity) can still be pressed from Home Assistant or by an assistant. These overrides and the reserve protect ECCO's own starts and this card, not an administrator, an assistant or a press of the dongle's own button, and their helpers are plain helpers that an administrator or assistant can write. Binding the Start button needs a firmware gate (a flash, approved separately).";function Zi(e,n){return d`
    <div class="plan-control" data-control=${e.kind}>
      <div class="plan-control-head">
        <span class="plan-setting-label">${e.label}</span>
        ${e.activeText?e.held?d`<span class="plan-setting-value" data-control-held>${e.activeText}</span>`:d`<span class="plan-setting-value" data-control-active>${e.activeText}</span>`:m}
      </div>
      <p class="plan-reason plan-effect" data-effect>${Ji[e.kind]??""}</p>
      ${e.reserve?d`<p class="plan-reason plan-reserve-line" data-reserve-line><span data-reserve-now>${e.reserve.nowText}</span>${e.reserve.planText!==null?d` &middot; <span data-reserve-plan>${e.reserve.planText}</span>`:m} &middot; <span data-reserve-target>${e.reserve.targetText}</span></p>`:m}
      ${e.note?d`<p class="plan-reason" data-control-note role="note">${e.note}</p>`:m}
      ${e.belowReserve?d`<p class="plan-reason plan-below-reserve" data-below-reserve role="note">${e.belowReserve}</p>`:m}
      ${e.blockedReason?d`<p class="plan-reason" data-control-blocked>${e.blockedReason}</p>`:m}
      <div class="plan-control-buttons">
        ${e.choices.length?d`<span class="plan-note">${e.active?"Start again for":"Start for"}</span>`:m}
        ${e.choices.map(t=>d`<button type="button" class="plan-control-btn ${t.isDefault?"is-default":""}" data-choice=${t.id}
            aria-label=${e.label+": start for "+t.label} @click=${()=>n(t.call)}>${t.label}</button>`)}
        ${e.cancel?d`<button type="button" class="plan-control-btn is-cancel" data-cancel aria-label=${"Cancel "+e.label} @click=${()=>n(e.cancel)}>Cancel</button>`:m}
      </div>
      <details class="plan-why plan-fold plan-kind-more" data-fold="kind-more">
        <summary>What ${e.label} does</summary>
        <p class="plan-reason">${Xi[e.kind]??""}</p>
      </details>
      ${e.readback?d`<p class="plan-reason plan-readback" data-readback=${e.readback.outcome} role="status">${e.readback.text}</p>`:m}
    </div>
  `}function es(e,n){return d`
    <div class="plan-controls" data-block="controls">
      <div class="plan-controls-head">
        <h3 class="plan-heading">Quick overrides</h3>
        ${e.readiness.kind!=="not_installed"&&e.readiness.kind!=="partial"?d`<span class="plan-readiness" data-readiness=${e.readiness.kind} role="status">${e.readiness.text}</span>`:m}
      </div>
      <details class="plan-why plan-fold plan-intro" data-fold="overrides-intro">
        <summary>What quick overrides do</summary>
        <p class="plan-reason">They hold back ECCO's own export starts and its guarded Gentle charge start and, for Prepare for power cut, set the reserve ECCO's plan uses. They do not change the inverter's own reserve or any inverter setting, do not stop the house using the battery and never charge it. Home Assistant checks every one against your limits again and may refuse it.</p>
      </details>
      <p class="plan-reason plan-limitation" data-plan-limitation role="note">${Qi}</p>
      ${e.missingScripts.length?d`<p class="plan-reason" data-controls-missing data-readiness=${e.readiness.kind}>${e.readiness.kind==="partial"?e.readiness.text:"The guarded scripts were not found ("+e.missingScripts.join(", ")+"), so the overrides are not installed here and no override can be started or cancelled."}</p>`:e.kinds.map(t=>Zi(t,n))}
      ${e.lastResult?d`<p class="plan-reason plan-result" data-plan-result role="status">Last answer: ${e.lastResult}</p>`:m}
    </div>
  `}var _a={};function wa(e){return({snap:n,states:t,nowMs:r,guardedStart:a})=>{let o=jr({snap:n,states:t,nowMs:r,clock:ga(r),cancels:_a,guardedStart:a});if(!o)return m;let i=es(o,l=>{Kr(_a,l,o.lastResult),e(l)}),s=Ur(t);return s?d`${i}${ba(s,e)}`:i}}var xa=J`
  ${va}
  .plan-controls {
    margin-top: 8px;
    min-width: 0;
  }
  .plan-controls-head {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 2px 10px;
  }
  .plan-controls-head .plan-heading {
    margin: 0;
  }
  .plan-readiness {
    font-size: 12px;
    font-weight: 600;
    color: var(--eaa-ok);
  }
  .plan-readiness[data-readiness="needs_confirmation"],
  .plan-readiness[data-readiness="confirmation_unreadable"],
  .plan-readiness[data-readiness="limits_unusable"],
  .plan-readiness[data-readiness="ready_with_gaps"],
  .plan-readiness[data-readiness="revision_unreadable"] {
    color: var(--eaa-warning);
  }
  .plan-effect,
  .plan-reserve-line {
    margin: 2px 0 0;
  }
  .plan-reserve-line {
    font-weight: 600;
    color: inherit;
  }
  .plan-kind-more,
  .plan-intro {
    margin-top: 2px;
    border-top: 0;
  }
  .plan-kind-more > summary,
  .plan-intro > summary {
    min-height: 28px;
    font-size: 12px;
    font-weight: 600;
    color: var(--eaa-text-muted);
  }
  .plan-control {
    padding: 6px 0;
    border-top: 1px solid var(--eaa-border);
    min-width: 0;
  }
  .plan-control-head {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 8px;
    align-items: center;
  }
  .plan-control-buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 8px;
    align-items: center;
    margin-top: 4px;
  }
  .plan-control-btn {
    min-height: 40px;
    min-width: 44px;
    padding: 6px 14px;
    border-radius: 999px;
    border: 1px solid var(--eaa-border);
    background: transparent;
    color: inherit;
    font: inherit;
    font-weight: 600;
    cursor: pointer;
  }
  .plan-control-btn.is-default {
    border-color: var(--eaa-accent);
  }
  .plan-control-btn.is-cancel {
    border-color: var(--eaa-fault);
    color: var(--eaa-fault);
  }
  .plan-control-btn:focus-visible {
    outline: 2px solid var(--eaa-accent);
    outline-offset: 2px;
  }
  .plan-below-reserve,
  .plan-limitation {
    color: var(--eaa-warning);
  }
  .plan-result {
    margin-top: 8px;
  }
  .plan-readback[data-readback="confirmed"] {
    color: var(--eaa-ok);
  }
  .plan-readback[data-readback="not_confirmed"] {
    color: var(--eaa-fault);
  }
`;var ht=4e3,ts=1e3,N=class extends de{constructor(){super(...arguments);this._confirmEndRestore=!1;this._confirmEndDump=!1;this._dumpMode="now";this._nowMs=Date.now();this._mode="now";this._track=null;this._reserveCell=ia()}static getStubConfig(){return{type:"custom:ecco-energy-actions-card",title:At,free_power:{active:"binary_sensor.free_power_active",operation_in_progress:"binary_sensor.free_power_operation_in_progress",snapshot_valid:"binary_sensor.free_power_snapshot_valid",status:"sensor.free_power_status",ends_at:"sensor.free_power_ends_at",failures:"sensor.free_power_failures_since_boot",start_attempts:"sensor.free_power_start_attempts_since_boot",start_successes:"sensor.free_power_start_successes_since_boot",restore_successes:"sensor.free_power_restore_successes_since_boot",write_enable:"switch.free_power_write_enable",max_charge_power:"number.free_power_max_charge_power",duration:"number.free_power_duration",start:"button.start_free_power_charge_now",end_restore:"button.end_free_power_restore_now"},schedule:{armed:"input_boolean.ecco_free_power_schedule_armed",start:"input_datetime.ecco_free_power_schedule_start",duration:"input_number.ecco_free_power_schedule_duration",power:"input_number.ecco_free_power_schedule_power",last_result:"input_text.ecco_free_power_schedule_last_result",status:"sensor.ecco_free_power_schedule_status",cancel:"script.ecco_free_power_cancel_schedule"},dump_to_grid:{active:"binary_sensor.dump_to_grid_active",operation_in_progress:"binary_sensor.dump_to_grid_operation_in_progress",snapshot_valid:"binary_sensor.dump_to_grid_snapshot_valid",status:"sensor.dump_to_grid_status",ends_at:"sensor.dump_to_grid_ends_at",battery_soc:"sensor.ecco_battery_soc",failures:"sensor.dump_to_grid_failures_since_boot",start_attempts:"sensor.dump_to_grid_start_attempts_since_boot",start_successes:"sensor.dump_to_grid_start_successes_since_boot",restore_successes:"sensor.dump_to_grid_restore_successes_since_boot",write_enable:"switch.dump_to_grid_write_enable",export_power:"number.dump_to_grid_export_power",stop_soc:"number.dump_to_grid_stop_soc",duration:"number.dump_to_grid_duration",start:"button.start_dump_to_grid_now",end_restore:"button.end_dump_to_grid_restore_now",active_export_power:"sensor.dump_to_grid_active_export_power",active_stop_soc:"sensor.dump_to_grid_active_stop_soc",last_end_reason:"sensor.dump_to_grid_last_end_reason",recovery_arm:"switch.dump_to_grid_recovery_arm",recovery_force_restore:"button.dump_to_grid_force_restore_original",recovery_accept:"button.dump_to_grid_accept_current_state",recovery_state:"sensor.dump_to_grid_recovery_state",schedule:{armed:"input_boolean.ecco_dump_to_grid_schedule_armed",start:"input_datetime.ecco_dump_to_grid_schedule_start",duration:"input_number.ecco_dump_to_grid_schedule_duration",power:"input_number.ecco_dump_to_grid_schedule_power",stop_soc:"input_number.ecco_dump_to_grid_schedule_stop_soc",last_result:"input_text.ecco_dump_to_grid_schedule_last_result",status:"sensor.ecco_dump_to_grid_schedule_status",cancel:"script.ecco_dump_to_grid_cancel_schedule"}}}}setConfig(t){if(!t||typeof t!="object")throw new Error("ecco-energy-actions-card: invalid configuration");if(!t.free_power)throw new Error("ecco-energy-actions-card: `free_power:` entity mapping is required");this._config=t}getCardSize(){return this._config?.schedule||this._config?.dump_to_grid?.schedule?6:4}disconnectedCallback(){super.disconnectedCallback(),this._stopTicking(),this._confirmTimer&&clearTimeout(this._confirmTimer),this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer)}shouldUpdate(t){return!!this._config}willUpdate(){let t=this._config?.free_power;if(t){this._pendingPower!==void 0&&E(this._entityState(t.max_charge_power))===this._pendingPower&&(this._pendingPower=void 0),this._pendingDuration!==void 0&&E(this._entityState(t.duration))===this._pendingDuration&&(this._pendingDuration=void 0);let o=S(this._entityState(t.active)),i=S(this._entityState(t.write_enable)),s=S(this._entityState(t.operation_in_progress)),l=this._entityState(t.status),c=at({active:o,armed:i,operationInProgress:s,statusText:l});this._lastVisualState!==void 0&&this._lastVisualState!==c&&this._confirmEndRestore&&(this._confirmEndRestore=!1,this._confirmTimer&&clearTimeout(this._confirmTimer)),this._lastVisualState=c}let r=this._config?.schedule;r&&(this._pendingSchedulePower!==void 0&&E(this._entityState(r.power))===this._pendingSchedulePower&&(this._pendingSchedulePower=void 0),this._pendingScheduleDuration!==void 0&&E(this._entityState(r.duration))===this._pendingScheduleDuration&&(this._pendingScheduleDuration=void 0));let a=this._config?.dump_to_grid;if(a){this._pendingDumpPower!==void 0&&E(this._entityState(a.export_power))===this._pendingDumpPower&&(this._pendingDumpPower=void 0),this._pendingDumpStopSoc!==void 0&&E(this._entityState(a.stop_soc))===this._pendingDumpStopSoc&&(this._pendingDumpStopSoc=void 0),this._pendingDumpDuration!==void 0&&E(this._entityState(a.duration))===this._pendingDumpDuration&&(this._pendingDumpDuration=void 0);let o=a.schedule;o&&(this._pendingDumpSchedulePower!==void 0&&E(this._entityState(o.power))===this._pendingDumpSchedulePower&&(this._pendingDumpSchedulePower=void 0),this._pendingDumpScheduleStopSoc!==void 0&&E(this._entityState(o.stop_soc))===this._pendingDumpScheduleStopSoc&&(this._pendingDumpScheduleStopSoc=void 0),this._pendingDumpScheduleDuration!==void 0&&E(this._entityState(o.duration))===this._pendingDumpScheduleDuration&&(this._pendingDumpScheduleDuration=void 0));let i=S(this._entityState(a.active)),s=S(this._entityState(a.write_enable)),l=S(this._entityState(a.operation_in_progress)),c=S(this._entityState(a.snapshot_valid)),u=this._entityState(a.status),p=ot({active:i,armed:s,operationInProgress:l,snapshotValid:c,statusText:u});this._lastDumpVisualState!==void 0&&this._lastDumpVisualState!==p&&this._confirmEndDump&&(this._confirmEndDump=!1,this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer)),this._lastDumpVisualState=p}if(this._config?.layout==="tabbed"&&this._track===null&&this.hass){let o=this._trackSummary();jn(o.fp.state,o.dump.state)&&(this._track=Ot(o.fp.state,o.dump.state))}}updated(){let t=this._active()||this._scheduleArmed()||this._dumpActive()||this._dumpScheduleArmed();t&&!this._tickTimer?this._tickTimer=setInterval(()=>{this._nowMs=Date.now()},ts):!t&&this._tickTimer&&this._stopTicking()}_stopTicking(){this._tickTimer&&(clearInterval(this._tickTimer),this._tickTimer=void 0)}_active(){let t=this._config?.free_power;return t?S(this._entityState(t.active))===!0:!1}_scheduleArmed(){let t=this._config?.schedule;return t?S(this._entityState(t.armed))===!0:!1}_dumpActive(){let t=this._config?.dump_to_grid;return t?S(this._entityState(t.active))===!0:!1}_dumpScheduleArmed(){let t=this._config?.dump_to_grid?.schedule;return t?S(this._entityState(t.armed))===!0:!1}_freePowerVisualStateForInterlock(){let t=this._config?.free_power;if(!t||!this.hass)return null;let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=this._entityState(t.status);return at({active:r,armed:a,operationInProgress:o,statusText:i})}_dumpVisualStateForInterlock(){let t=this._config?.dump_to_grid;if(!t||!this.hass)return null;let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapshot_valid)),s=this._entityState(t.status);return ot({active:r,armed:a,operationInProgress:o,snapshotValid:i,statusText:s})}_entityState(t){if(!(!t||!this.hass))return this.hass.states[t]?.state}_entity(t){if(!(!t||!this.hass))return this.hass.states[t]}_moreInfo(t){t&&this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:t},bubbles:!0,composed:!0}))}_callService(t,r,a){this.hass?.callService&&this.hass.callService(t,r,a)}_callServiceObj(t){this._callService(t.domain,t.service,t.data)}render(){if(!this._config)return d``;let t=this._config.title??At;return this._config.layout==="tabbed"?this._renderTabbed(t):d`
      <ha-card>
        <h1 class="card-title">${t}</h1>
        <div class="actions-grid">
          ${this._renderFreePowerTile()}
          ${this._renderDumpToGridTile()}
        </div>${this._renderPlan()}
      </ha-card>
    `}_renderPlan(){return ha(this._config,this.hass?.states,void 0,wa(t=>this._callPlanService(t)),sa(t=>this._callReserveService(t),()=>this.requestUpdate(),this._reserveCell))}_callPlanService(t){Br(t,this._config?.dump_to_grid?.guarded_start)&&this._callService(t.domain,t.service,t.data)}_callReserveService(t){Yr(t)&&this._callService(t.domain,t.service,t.data)}_pressDumpStart(t){if(t.guarded_start!==void 0&&t.guarded_start!==""){let r=Hr(t.guarded_start);r&&this._callPlanService(r);return}this._callService("button","press",{entity_id:t.start})}_trackSummary(){let t=this._freePowerVisualStateForInterlock(),r=this._dumpVisualStateForInterlock(),a={state:"unavailable",pill:"unavailable",label:"Unavailable",statusText:void 0},o=this._config?.free_power;if(t!==null&&o){let l=this._config?.schedule,c=l?Ft(t,It({armed:S(this._entityState(l.armed))})):t,u=Fe(t,r)?"interlocked":c;a={state:u,pill:u,label:this._labelFor(u),statusText:this._entityState(o.status)}}let i=this._config?.dump_to_grid,s=i&&this.hass?{state:"unavailable",pill:"unavailable",label:"Unavailable",statusText:void 0}:{state:"unavailable",pill:"locked",label:"Coming Soon",statusText:void 0};if(r!==null&&i){let l=i.schedule,c=Ct(r,l?S(this._entityState(l.armed)):null),u=Fe(r,t)?"interlocked":c;s={state:u,pill:u,label:Dt(u),statusText:this._entityState(i.status)}}return{fp:a,dump:s}}_selectTrack(t){this._confirmTimer&&clearTimeout(this._confirmTimer),this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer),this._confirmEndRestore=!1,this._confirmEndDump=!1,this._track=t}_renderTabbed(t){let r=this._trackSummary(),a=this._track??Ot(r.fp.state,r.dump.state),o=a==="free_power"?"dump_to_grid":"free_power",i=a==="free_power"?r.dump:r.fp,s=Yn(zn(i.state)),l=s==="fault"?"mdi:alert-circle-outline":s==="warning"?"mdi:alert-outline":"mdi:information-outline";return d`
      <ha-card>
        <div class="tabbed-header">
          <h1 class="card-title">${t}</h1>
          <div class="track-strip">
            <span class="state-pill state-${r.fp.pill}">Free Power · ${r.fp.label}</span>
            <span class="state-pill state-${r.dump.pill}">Dump to Grid · ${r.dump.label}</span>
          </div>
        </div>
        <div class="mode-selector track-selector" role="tablist">
          <button
            type="button"
            role="tab"
            class="mode-tab track-tab ${a==="free_power"?"is-active":""}"
            aria-selected=${a==="free_power"}
            @click=${()=>this._selectTrack("free_power")}
          >
            <ha-icon icon="mdi:flash"></ha-icon> Free Power
          </button>
          <button
            type="button"
            role="tab"
            class="mode-tab track-tab ${a==="dump_to_grid"?"is-active":""}"
            aria-selected=${a==="dump_to_grid"}
            @click=${()=>this._selectTrack("dump_to_grid")}
          >
            <ha-icon icon="mdi:transmission-tower-export"></ha-icon> Dump to Grid
          </button>
        </div>
        ${s?d`
              <div class="track-alert track-alert-${s}" role="status">
                <ha-icon icon=${l}></ha-icon>
                <div class="track-alert-text">${Xn(qn(o),i.label,i.statusText)}</div>
                <button type="button" class="track-alert-show" @click=${()=>this._selectTrack(o)}>Show</button>
              </div>
            `:m}
        <div class="actions-grid is-tabbed">
          ${a==="free_power"?this._renderFreePowerTile():this._renderDumpToGridTile()}
        </div>${this._renderPlan()}
      </ha-card>
    `}_renderFreePowerTile(){let t=this._config?.free_power;if(!t||!this.hass)return this._renderFreePowerUnavailable("Free Power is not configured on this card.");let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapshot_valid)),s=this._entityState(t.status),l=at({active:r,armed:a,operationInProgress:o,statusText:s});if(l==="unavailable")return this._renderFreePowerUnavailable("Free Power entities are unavailable right now.");let c=this._config?.schedule,u=c?S(this._entityState(c.armed)):null,p=It({armed:u}),v=c?Ft(l,p):l,b=this._dumpVisualStateForInterlock(),h=Fe(l,b),y=h?"interlocked":v,_=h?Nt("Dump to Grid",b):void 0,R=this._entity(t.max_charge_power),x=this._entity(t.duration),C=this._pendingPower??E(R?.state),k=this._pendingDuration??E(x?.state),D=this._iconFor(y),f=this._labelFor(y);return d`
      <div class="tile free-power-tile state-${y}">
        <div class="tile-header">
          <div class="tile-heading">
            <ha-icon class="tile-icon" icon=${D}></ha-icon>
            <span class="tile-name">Free Power</span>
          </div>
          <span class="state-pill state-${y}">${f}</span>
        </div>

        <div class="free-power-body">
          ${c&&p==="armed"?this._renderScheduleBanner(c):m}
          ${h?this._renderInterlockBanner(_):m}

          ${this._renderFreePowerBody(l,{fp:t,schedule:c,statusText:s,snapshotValid:i,interlocked:h,stagedPowerW:C,stagedDurationMin:k,stagedPowerEntity:R,stagedDurationEntity:x})}
        </div>
      </div>
    `}_iconFor(t){if(t==="scheduled")return"mdi:calendar-clock";if(t==="interlocked")return"mdi:lock-outline";switch(t){case"active":return"mdi:flash";case"armed":return"mdi:shield-flash-outline";case"busy":return"mdi:autorenew";case"deferred":return"mdi:timer-sand";case"recovery_attention":return"mdi:alert-circle-outline";case"unavailable":return"mdi:flash-off-outline";default:return"mdi:flash-outline"}}_labelFor(t){return t==="scheduled"?"Scheduled":t==="interlocked"?"Interlocked":Ln(t)}_renderInterlockBanner(t){return d`
      <div class="interlock-banner">
        <ha-icon icon="mdi:lock-outline"></ha-icon>
        <div class="interlock-banner-text">${t}</div>
      </div>
    `}_renderFreePowerUnavailable(t){return d`
      <div class="tile free-power-tile state-unavailable">
        <div class="tile-header">
          <div class="tile-heading">
            <ha-icon class="tile-icon" icon="mdi:flash-off-outline"></ha-icon>
            <span class="tile-name">Free Power</span>
          </div>
          <span class="state-pill state-unavailable">Unavailable</span>
        </div>
        <p class="tile-description">${t}</p>
      </div>
    `}_renderFreePowerBody(t,r){switch(t){case"active":return this._renderActiveBody(r);case"busy":return this._renderBusyBody(r.statusText,r.fp.status);case"deferred":return this._renderDeferredBody(r.statusText,r.fp.status);case"recovery_attention":return this._renderAttentionBody(r);default:return this._renderReadyOrArmedBody(t,r)}}_renderReadyOrArmedBody(t,r){let a=!!r.schedule,o=a?this._mode:"now";return d`
      ${a?this._renderModeSelector():m}
      ${o==="later"&&r.schedule?this._renderLaterPanel(r.schedule):this._renderNowPanel(t,r)}
    `}_renderModeSelector(){let t=this._mode==="now";return d`
      <div class="mode-selector" role="tablist">
        <button
          type="button"
          role="tab"
          class="mode-tab ${t?"is-active":""}"
          aria-selected=${t}
          @click=${()=>this._mode="now"}
        >
          <ha-icon icon="mdi:flash"></ha-icon> Now
        </button>
        <button
          type="button"
          role="tab"
          class="mode-tab ${t?"":"is-active"}"
          aria-selected=${!t}
          @click=${()=>this._mode="later"}
        >
          <ha-icon icon="mdi:calendar-clock"></ha-icon> Later
        </button>
      </div>
    `}_renderNowPanel(t,r){let a=t==="armed",o=Ue(In(t),r.interlocked),i=Ue($n(t),r.interlocked);return d`
      <p class="tile-description">Charge the battery from free/zero-cost grid energy.</p>

      ${this._renderNumberControl({label:"Max Charge Power",icon:"mdi:flash",entity:r.stagedPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:oe,disabled:r.interlocked,onPreview:s=>this._pendingPower=s,onCommit:s=>this._commitNumber("power",s,r.fp.max_charge_power)})}
      ${this._renderNumberControl({label:"Duration",icon:"mdi:timer-outline",entity:r.stagedDurationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:_e,disabled:r.interlocked,onPreview:s=>this._pendingDuration=s,onCommit:s=>this._commitNumber("duration",s,r.fp.duration)})}

      <div class="readiness-row">
        <ha-icon icon=${a?"mdi:shield-check":"mdi:shield-outline"}></ha-icon>
        <span>${a?"Armed - ready to start":"Safe - no inverter change made by staging values"}</span>
      </div>
      ${this._renderStatusLine(r.statusText,r.fp.status)}

      <div class="action-row">
        <button
          class="arm-toggle ${a?"is-armed":""}"
          ?disabled=${!i}
          @click=${()=>this._toggleArm(r.fp.write_enable,a)}
        >
          <ha-icon icon=${a?"mdi:shield-key":"mdi:shield-key-outline"}></ha-icon>
          ${a?"Disarm":"Arm Free Power"}
        </button>
        <button
          class="start-button"
          ?disabled=${!o}
          @click=${()=>this._callService("button","press",{entity_id:r.fp.start})}
        >
          <ha-icon icon="mdi:play-circle-outline"></ha-icon>
          Start Now
        </button>
      </div>
      <p class="arm-caption">Arm is single-use - it's consumed the moment you press Start, or if the attempt is rejected.</p>
    `}_renderLaterPanel(t){let r=S(this._entityState(t.armed)),a=Wt(r),o=this._entityState(t.start),i=ve(o),s=this._entity(t.duration),l=this._entity(t.power),c=this._entity(t.status),u=this._entityState(t.last_result),p=this._pendingScheduleDuration??E(s?.state),v=this._pendingSchedulePower??E(l?.state),b=c?.attributes?.effective_power_limit_w,h=typeof b=="number"?b:E(typeof b=="string"?b:void 0),y=this._numericAttr(l?.attributes?.max,8e3),_=Qn(y,h),R=$t(u),x=Lt(u),C=!a&&i!==null&&i.getTime()>this._nowMs;return d`
      <p class="tile-description">Stage a future Free Power session - Home Assistant arms and starts it automatically.</p>

      <div class="schedule-field">
        <label class="schedule-field-label"><ha-icon icon="mdi:calendar-clock"></ha-icon> Start</label>
        <input
          type="datetime-local"
          class="schedule-datetime-input"
          .value=${i?this._toDatetimeLocalValue(i):""}
          min=${this._toDatetimeLocalValue(new Date(this._nowMs))}
          ?disabled=${a}
          @change=${k=>this._handleScheduleStartChange(t.start,k.target.value)}
        />
      </div>

      ${this._renderNumberControl({label:"Scheduled Power",icon:"mdi:flash",entity:l,value:v,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,maxOverride:_,formatValue:oe,disabled:a||!l,onPreview:k=>this._pendingSchedulePower=k,onCommit:k=>this._commitScheduleNumber("power",k,t.power)})}
      ${this._renderNumberControl({label:"Scheduled Duration",icon:"mdi:timer-outline",entity:s,value:p,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:_e,disabled:a||!s,onPreview:k=>this._pendingScheduleDuration=k,onCommit:k=>this._commitScheduleNumber("duration",k,t.duration)})}

      ${u?d`<p class="firmware-note ${R||x?"is-warning":""}">${u}</p>`:m}

      <div class="action-row">
        <button
          class="schedule-arm-toggle"
          ?disabled=${a||!C}
          @click=${()=>this._callServiceObj(Ut(t.armed))}
        >
          <ha-icon icon="mdi:calendar-arrow-right"></ha-icon>
          Arm Schedule
        </button>
      </div>
      <p class="arm-caption">
        ${a?"Fields are locked while this schedule is armed - cancel it above to edit, then re-arm.":"Arm Schedule never touches the manual Free Power write-enable switch - Home Assistant arms and starts the inverter automatically when the time comes."}
      </p>
    `}_renderScheduleBanner(t){let r=this._entityState(t.start),a=ve(r),o=E(this._entityState(t.duration)),i=E(this._entityState(t.power)),s=a?Ve(a.getTime(),this._nowMs):null;return d`
      <div class="schedule-banner">
        <ha-icon icon="mdi:calendar-clock"></ha-icon>
        <div class="schedule-banner-text">
          <div class="schedule-banner-line">
            ${a?Ht(a):"--"} • ${oe(i)} • ${_e(o)}
          </div>
          <div class="schedule-banner-countdown">${s?`Starts in ${s}`:"Starting..."}</div>
        </div>
        <button
          type="button"
          class="schedule-cancel-button"
          @click=${()=>this._callServiceObj(Vt(t.cancel))}
        >
          Cancel
        </button>
      </div>
    `}_toDatetimeLocalValue(t){let r=a=>a.toString().padStart(2,"0");return`${t.getFullYear()}-${r(t.getMonth()+1)}-${r(t.getDate())}T${r(t.getHours())}:${r(t.getMinutes())}`}_handleScheduleStartChange(t,r){if(!r)return;let a=new Date(r);Number.isNaN(a.getTime())||this._callServiceObj(Jn(t,Zn(a)))}_commitScheduleNumber(t,r,a){t==="power"?this._pendingSchedulePower=r:this._pendingScheduleDuration=r,this._callServiceObj(Gt(a,r))}_renderActiveBody(t){let r=this._entityState(t.fp.ends_at),a=ve(r),o=a?Ve(a.getTime(),this._nowMs):null;return d`
      <div class="active-hero">
        <div class="active-hero-time">${o??"--:--"}</div>
        <div class="active-hero-label">time remaining</div>
      </div>
      <div class="active-secondary-line">
        ${oe(t.stagedPowerW)} target • ends ${a?this._formatClock(a):r??"--"}
      </div>

      <div class="readiness-row">
        <ha-icon icon=${t.snapshotValid?"mdi:content-save-check-outline":"mdi:content-save-alert-outline"}></ha-icon>
        <span>${t.snapshotValid?"Original settings snapshot saved":"No snapshot recorded - check status"}</span>
      </div>

      ${this._renderStatusLine(t.statusText,t.fp.status,{alwaysShow:!0})}
      ${this._renderDiagnosticsDetails(t.fp)}
      ${this._renderEndRestoreButton(t.fp.end_restore,"End & Restore Now",!1,Pt("active"))}
    `}_renderBusyBody(t,r){return d`
      <div class="transition-panel">
        <ha-icon class="spin" icon="mdi:autorenew"></ha-icon>
        <div class="transition-text">
          <div class="transition-headline">Working...</div>
          ${this._renderTransitionDetail(t??"Free Power is mid-transaction.",r)}
        </div>
      </div>
      <p class="transition-hint">Controls are disabled while a transaction is in flight - this clears on its own.</p>
    `}_renderDeferredBody(t,r){return d`
      <div class="transition-panel deferred">
        <ha-icon icon="mdi:timer-sand"></ha-icon>
        <div class="transition-text">
          <div class="transition-headline">Waiting for inverter bus</div>
          ${this._renderTransitionDetail(t??"Modbus bus busy - the watchdog will retry.",r)}
        </div>
      </div>
      <p class="transition-hint">This is expected occasionally - the watchdog retries automatically. No action needed.</p>
    `}_renderAttentionBody(t){let r=Hn({statusText:t.statusText,snapshotValid:t.snapshotValid});return d`
      <div class="attention-panel">
        <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
        <div class="transition-text">
          <div class="transition-headline">Attention needed</div>
          ${this._renderTransitionDetail(t.statusText??"Free Power requires operator attention.",t.fp.status)}
        </div>
      </div>
      <p class="transition-hint">
        ${r.explanation??"No automatic retry. Starting a new Free Power session is disabled until this clears."}
      </p>
      ${r.actionable?this._renderEndRestoreButton(t.fp.end_restore,r.actionLabel??"End & Restore Now",r.secondary,Pt("recovery_attention")):m}
    `}_renderTransitionDetail(t,r){return d`
      <div
        class="transition-detail clickable"
        tabindex="0"
        role="button"
        @click=${()=>this._moreInfo(r)}
        @keydown=${a=>{(a.key==="Enter"||a.key===" ")&&(a.preventDefault(),this._moreInfo(r))}}
      >
        ${t}
      </div>
    `}_renderStatusLine(t,r,a){return!(a?.alwaysShow||!!t&&t!=="Inactive")||!t?m:d`
      <p
        class="firmware-note clickable"
        tabindex="0"
        role="button"
        @click=${()=>this._moreInfo(r)}
        @keydown=${i=>{(i.key==="Enter"||i.key===" ")&&(i.preventDefault(),this._moreInfo(r))}}
      >
        ${t}
      </p>
    `}_renderDiagnosticsDetails(t){let r=[],a=(o,i)=>{let s=E(this._entityState(i));s!==null&&r.push({label:o,value:s.toString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:d`
      <details class="diagnostics-details">
        <summary>Details</summary>
        <div class="diagnostics-row">
          ${r.map(o=>d`<span class="diagnostic-chip">${o.label}: ${o.value}</span>`)}
        </div>
      </details>
    `}_renderEndRestoreButton(t,r,a,o){let i=this._confirmEndRestore;return d`
      <button
        class="end-restore-button ${a?"secondary":""} ${i?"confirming":""}"
        ?disabled=${!o}
        @click=${()=>this._handleEndRestoreClick(t)}
      >
        <ha-icon icon="mdi:backup-restore"></ha-icon>
        ${i?"Tap again to End & Restore":r}
        ${i?d`<span class="confirm-progress" style="animation-duration:${ht}ms"></span>`:m}
      </button>
    `}_handleEndRestoreClick(t){if(!this._confirmEndRestore){this._confirmEndRestore=!0,this._confirmTimer=setTimeout(()=>{this._confirmEndRestore=!1},ht);return}this._confirmTimer&&clearTimeout(this._confirmTimer),this._confirmEndRestore=!1,this._callService("button","press",{entity_id:t})}_toggleArm(t,r){this._callService("switch",r?"turn_off":"turn_on",{entity_id:t})}_commitNumber(t,r,a){t==="power"?this._pendingPower=r:this._pendingDuration=r,this._callService("number","set_value",{entity_id:a,value:r})}_commitDumpNumber(t,r,a){t==="power"?this._pendingDumpPower=r:t==="stop_soc"?this._pendingDumpStopSoc=r:this._pendingDumpDuration=r,this._callService("number","set_value",{entity_id:a,value:r})}_handleEndDumpClick(t){if(!this._confirmEndDump){this._confirmEndDump=!0,this._confirmDumpTimer=setTimeout(()=>{this._confirmEndDump=!1},ht);return}this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer),this._confirmEndDump=!1,this._callService("button","press",{entity_id:t})}_numericAttr(t,r){if(typeof t=="number"&&Number.isFinite(t))return t;if(typeof t=="string"){let a=E(t);if(a!==null)return a}return r}_formatClock(t){let r=t.getHours().toString().padStart(2,"0"),a=t.getMinutes().toString().padStart(2,"0");return`${r}:${a}`}_renderNumberControl(t){let r=t.entity?.attributes??{},a=this._numericAttr(r.min,t.fallbackMin),o=t.maxOverride??this._numericAttr(r.max,t.fallbackMax),i=this._numericAttr(r.step,t.fallbackStep),s=t.value??a,l=t.disabled??!t.entity,c=o>a?Math.max(0,Math.min(100,(s-a)/(o-a)*100)):0;return d`
      <div class="number-control">
        <div class="number-control-label">
          <ha-icon icon=${t.icon}></ha-icon>
          <span>${t.label}</span>
          <span class="number-control-value">${t.formatValue(s)}</span>
        </div>
        <input
          type="range"
          class="number-control-slider"
          style="--eaa-slider-fill:${c}%"
          min=${a}
          max=${o}
          step=${i}
          .value=${String(s)}
          ?disabled=${l}
          @input=${u=>{let p=Number(u.target.value);Number.isFinite(p)&&t.onPreview(p)}}
          @change=${u=>{let p=Number(u.target.value);Number.isFinite(p)&&t.onCommit(p)}}
        />
      </div>
    `}_renderDumpToGridTile(){let t=this._config?.dump_to_grid;if(!t||!this.hass)return this._renderDumpToGridLockedShell();let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapshot_valid)),s=this._entityState(t.status),l=ot({active:r,armed:a,operationInProgress:o,snapshotValid:i,statusText:s});if(l==="unavailable")return this._renderDumpUnavailable("Dump to Grid entities are unavailable right now.");let c=t.schedule,u=c?S(this._entityState(c.armed)):null,p=Ct(l,u),v=this._freePowerVisualStateForInterlock(),b=Fe(l,v),h=b?"interlocked":p,y=b?Nt("Free Power",v):void 0,_=this._entity(t.export_power),R=this._entity(t.stop_soc),x=this._entity(t.duration),C=this._pendingDumpPower??E(_?.state),k=this._pendingDumpStopSoc??E(R?.state),D=this._pendingDumpDuration??E(x?.state),f=this._dumpIconFor(h),w=Dt(h);return d`
      <div class="tile dump-to-grid-tile state-${h}">
        <div class="tile-header">
          <div class="tile-heading">
            <ha-icon class="tile-icon" icon=${f}></ha-icon>
            <span class="tile-name">Dump to Grid</span>
          </div>
          <span class="state-pill state-${h}">${w}</span>
        </div>

        <div class="dump-to-grid-body">
          ${c&&u===!0?this._renderDumpScheduleBanner(c):m}
          ${b?this._renderInterlockBanner(y):m}

          ${this._renderDumpBody(l,{dump:t,statusText:s,snapshotValid:i,interlocked:b,stagedPowerW:C,stagedStopSoc:k,stagedDurationMin:D,stagedPowerEntity:_,stagedStopSocEntity:R,stagedDurationEntity:x})}
        </div>
      </div>
    `}_renderDumpToGridLockedShell(){return d`
      <div class="tile dump-to-grid-tile locked">
        <div class="tile-header">
          <div class="tile-heading">
            <ha-icon class="tile-icon" icon="mdi:transmission-tower-export"></ha-icon>
            <span class="tile-name">Dump to Grid</span>
          </div>
          <span class="state-pill state-locked"><ha-icon icon="mdi:lock-outline"></ha-icon> Coming Soon</span>
        </div>
        <p class="tile-description">Export stored battery energy to the grid.</p>

        <div class="locked-preview">
          <div class="locked-row"><span>Export Power</span><span>--</span></div>
          <div class="locked-row"><span>Minimum SOC</span><span>--</span></div>
          <div class="locked-row"><span>Duration</span><span>--</span></div>
        </div>

        <p class="tile-footnote">
          Configure <code>dump_to_grid:</code> on this card to enable Manual Dump to Grid V1.
        </p>
      </div>
    `}_dumpIconFor(t){switch(t){case"scheduled":return"mdi:calendar-clock";case"interlocked":return"mdi:lock-outline";case"active":return"mdi:transmission-tower-export";case"armed":return"mdi:shield-flash-outline";case"busy":return"mdi:autorenew";case"deferred":return"mdi:timer-sand";case"recovery_attention":return"mdi:alert-circle-outline";case"unavailable":return"mdi:transmission-tower-off";default:return"mdi:transmission-tower-export"}}_renderDumpUnavailable(t){return d`
      <div class="tile dump-to-grid-tile state-unavailable">
        <div class="tile-header">
          <div class="tile-heading">
            <ha-icon class="tile-icon" icon="mdi:transmission-tower-off"></ha-icon>
            <span class="tile-name">Dump to Grid</span>
          </div>
          <span class="state-pill state-unavailable">Unavailable</span>
        </div>
        <p class="tile-description">${t}</p>
      </div>
    `}_renderDumpBody(t,r){switch(t){case"active":return this._renderDumpActiveBody(r);case"busy":return this._renderBusyBody(r.statusText??"Dump to Grid is mid-transaction.",r.dump.status);case"deferred":return this._renderDumpDeferredBody(r);case"recovery_attention":return this._renderDumpAttentionBody(r);default:return this._renderDumpReadyOrArmedBody(t,r)}}_renderDumpReadyOrArmedBody(t,r){let a=r.dump.schedule,o=a?this._dumpMode:"now";return d`
      ${a?this._renderDumpModeSelector():m}
      ${o==="later"&&a?this._renderDumpLaterPanel(a):this._renderDumpNowPanel(t,r)}
      ${this._renderDumpLastEndReason(r.dump)}
    `}_renderDumpModeSelector(){let t=this._dumpMode==="now";return d`
      <div class="mode-selector" role="tablist">
        <button
          type="button"
          role="tab"
          class="mode-tab ${t?"is-active":""}"
          aria-selected=${t}
          @click=${()=>this._dumpMode="now"}
        >
          <ha-icon icon="mdi:flash"></ha-icon> Now
        </button>
        <button
          type="button"
          role="tab"
          class="mode-tab ${t?"":"is-active"}"
          aria-selected=${!t}
          @click=${()=>this._dumpMode="later"}
        >
          <ha-icon icon="mdi:calendar-clock"></ha-icon> Later
        </button>
      </div>
    `}_renderDumpNowPanel(t,r){let a=t==="armed",o=Ue(Wn(t),r.interlocked),i=Ue(Fn(t),r.interlocked);return d`
      <p class="tile-description">Export stored battery energy to the grid down to a chosen floor.</p>

      ${this._renderNumberControl({label:"Export Power",icon:"mdi:transmission-tower-export",entity:r.stagedPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:oe,disabled:r.interlocked,onPreview:s=>this._pendingDumpPower=s,onCommit:s=>this._commitDumpNumber("power",s,r.dump.export_power)})}
      ${this._renderNumberControl({label:"Stop SOC",icon:"mdi:battery-arrow-down",entity:r.stagedStopSocEntity,value:r.stagedStopSoc,fallbackMin:10,fallbackMax:90,fallbackStep:1,formatValue:Ee,disabled:r.interlocked,onPreview:s=>this._pendingDumpStopSoc=s,onCommit:s=>this._commitDumpNumber("stop_soc",s,r.dump.stop_soc)})}
      ${this._renderNumberControl({label:"Duration",icon:"mdi:timer-outline",entity:r.stagedDurationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:_e,disabled:r.interlocked,onPreview:s=>this._pendingDumpDuration=s,onCommit:s=>this._commitDumpNumber("duration",s,r.dump.duration)})}

      <div class="readiness-row">
        <ha-icon icon=${a?"mdi:shield-check":"mdi:shield-outline"}></ha-icon>
        <span>${a?"Armed - ready to start":"Safe - no inverter change made by staging values"}</span>
      </div>
      ${this._renderStatusLine(r.statusText,r.dump.status)}

      <div class="action-row">
        <button
          class="arm-toggle ${a?"is-armed":""}"
          ?disabled=${!i}
          @click=${()=>this._toggleArm(r.dump.write_enable,a)}
        >
          <ha-icon icon=${a?"mdi:shield-key":"mdi:shield-key-outline"}></ha-icon>
          ${a?"Disarm":"Arm Dump to Grid"}
        </button>
        <button
          class="start-button"
          ?disabled=${!o}
          @click=${()=>this._pressDumpStart(r.dump)}
        >
          <ha-icon icon="mdi:play-circle-outline"></ha-icon>
          Start Now
        </button>
      </div>
      <p class="arm-caption">Arm is single-use - it's consumed the moment you press Start, or if the attempt is rejected.</p>
    `}_renderDumpLaterPanel(t){let r=S(this._entityState(t.armed)),a=Wt(r),o=this._entityState(t.start),i=ve(o),s=this._entity(t.duration),l=this._entity(t.power),c=this._entity(t.stop_soc),u=this._entityState(t.last_result),p=this._pendingDumpScheduleDuration??E(s?.state),v=this._pendingDumpSchedulePower??E(l?.state),b=this._pendingDumpScheduleStopSoc??E(c?.state),h=$t(u)||!!u&&/^FAILED/i.test(u.trim()),y=Lt(u),_=!!l&&!!s&&!!c&&r!==null,R=_&&!a&&i!==null&&i.getTime()>this._nowMs;return d`
      <p class="tile-description">Stage a future Dump to Grid session - Home Assistant arms and starts it automatically.</p>

      <div class="schedule-field">
        <label class="schedule-field-label"><ha-icon icon="mdi:calendar-clock"></ha-icon> Start</label>
        <input
          type="datetime-local"
          class="schedule-datetime-input"
          .value=${i?this._toDatetimeLocalValue(i):""}
          min=${this._toDatetimeLocalValue(new Date(this._nowMs))}
          ?disabled=${a}
          @change=${x=>this._handleScheduleStartChange(t.start,x.target.value)}
        />
      </div>

      ${this._renderNumberControl({label:"Scheduled Export Power",icon:"mdi:transmission-tower-export",entity:l,value:v,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:oe,disabled:a||!l,onPreview:x=>this._pendingDumpSchedulePower=x,onCommit:x=>this._commitDumpScheduleNumber("power",x,t.power)})}
      ${this._renderNumberControl({label:"Scheduled Stop SOC",icon:"mdi:battery-arrow-down",entity:c,value:b,fallbackMin:10,fallbackMax:90,fallbackStep:1,formatValue:Ee,disabled:a||!c,onPreview:x=>this._pendingDumpScheduleStopSoc=x,onCommit:x=>this._commitDumpScheduleNumber("stop_soc",x,t.stop_soc)})}
      ${this._renderNumberControl({label:"Scheduled Duration",icon:"mdi:timer-outline",entity:s,value:p,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:_e,disabled:a||!s,onPreview:x=>this._pendingDumpScheduleDuration=x,onCommit:x=>this._commitDumpScheduleNumber("duration",x,t.duration)})}

      ${_?m:d`<p class="firmware-note is-warning">
            Scheduled Dump to Grid helpers are unavailable - is ecco_dump_to_grid_schedule.yaml installed?
          </p>`}
      ${u?d`<p class="firmware-note ${h||y?"is-warning":""}">${u}</p>`:m}

      <div class="action-row">
        <button
          class="schedule-arm-toggle"
          ?disabled=${!R}
          @click=${()=>this._callServiceObj(Ut(t.armed))}
        >
          <ha-icon icon="mdi:calendar-arrow-right"></ha-icon>
          Arm Schedule
        </button>
      </div>
      <p class="arm-caption">
        ${a?"Fields are locked while this schedule is armed - cancel it above to edit, then re-arm.":"Arm Schedule never touches the Dump to Grid write-enable switch. At the start time Home Assistant stages these values, arms and presses Start; the firmware re-checks Stop SOC, charging TOU slots and Free Power itself. Arming is refused if it overlaps an armed Free Power schedule or a charging TOU slot."}
      </p>
    `}_renderDumpScheduleBanner(t){let r=ve(this._entityState(t.start)),a=E(this._entityState(t.duration)),o=E(this._entityState(t.power)),i=E(this._entityState(t.stop_soc)),s=r?Ve(r.getTime(),this._nowMs):null;return d`
      <div class="schedule-banner">
        <ha-icon icon="mdi:calendar-clock"></ha-icon>
        <div class="schedule-banner-text">
          <div class="schedule-banner-line">
            ${r?Ht(r):"--"} • ${oe(o)} • stop
            ${Ee(i)} • ${_e(a)}
          </div>
          <div class="schedule-banner-countdown">${s?`Starts in ${s}`:"Starting..."}</div>
        </div>
        <button
          type="button"
          class="schedule-cancel-button"
          @click=${()=>this._callServiceObj(Vt(t.cancel))}
        >
          Cancel
        </button>
      </div>
    `}_commitDumpScheduleNumber(t,r,a){t==="power"?this._pendingDumpSchedulePower=r:t==="stop_soc"?this._pendingDumpScheduleStopSoc=r:this._pendingDumpScheduleDuration=r,this._callServiceObj(Gt(a,r))}_renderDumpLastEndReason(t){let r=this._entityState(t.last_end_reason);return!r||r==="unknown"||r==="unavailable"?m:d`<p class="firmware-note">Last lease ended: ${r}</p>`}_renderDumpActiveBody(t){let r=this._entityState(t.dump.ends_at),a=ve(r),o=a?Ve(a.getTime(),this._nowMs):null,i=E(this._entityState(t.dump.battery_soc)),s=Un(E(this._entityState(t.dump.active_export_power)),t.statusText),l=Vn(E(this._entityState(t.dump.active_stop_soc)),t.statusText);return d`
      <div class="active-hero">
        <div class="active-hero-time">${o??"--:--"}</div>
        <div class="active-hero-label">time remaining</div>
      </div>
      <div class="active-secondary-line">
        Target ${oe(s)} export • ends ${a?this._formatClock(a):r??"--"}
      </div>
      <div class="active-secondary-line">
        Battery: ${Ee(i)} • stops at ${Ee(l)}
      </div>

      <div class="readiness-row">
        <ha-icon icon=${t.snapshotValid?"mdi:content-save-check-outline":"mdi:content-save-alert-outline"}></ha-icon>
        <span>${t.snapshotValid?"Original settings snapshot saved":"No snapshot recorded - check status"}</span>
      </div>

      ${this._renderStatusLine(t.statusText,t.dump.status,{alwaysShow:!0})}
      ${this._renderDumpDiagnosticsDetails(t.dump)}
      ${this._renderEndDumpButton(t.dump.end_restore,"End & Restore Now",it("active"))}
    `}_renderDumpDeferredBody(t){return d`
      ${this._renderDeferredBody(t.statusText,t.dump.status)}
      ${t.snapshotValid===!0?this._renderEndDumpButton(t.dump.end_restore,"End & Restore Now",it("deferred")):m}
    `}_renderDumpAttentionBody(t){let a=!!t.dump.recovery_arm&&!!t.dump.recovery_force_restore&&!!t.dump.recovery_accept&&Gn(t.statusText,t.snapshotValid);return d`
      <div class="attention-panel">
        <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
        <div class="transition-text">
          <div class="transition-headline">Attention needed</div>
          ${this._renderTransitionDetail(t.statusText??"Dump to Grid requires operator attention.",t.dump.status)}
        </div>
      </div>
      <p class="transition-hint">
        ${a?"Automatic restore is stopped until you decide. Arm recovery, then Force Restore Original (writes only the saved original settings) or Accept Current State (writes nothing; refused while the inverter still shows Dump export).":"If the status above says the watchdog will retry, ECCO keeps retrying the restore automatically. Only OPERATOR DECISION REQUIRED stops automatic retries."}
      </p>
      ${a?this._renderDumpRecoveryPanel(t.dump):m}
      ${this._renderEndDumpButton(t.dump.end_restore,"End & Restore Now",it("recovery_attention"))}
    `}_renderDumpRecoveryPanel(t){let r=S(this._entityState(t.recovery_arm))===!0,a=this._entityState(t.recovery_state);return d`
      <div class="dump-recovery-panel">
        ${a&&a!=="unknown"&&a!=="unavailable"?d`<p class="firmware-note">${a}</p>`:m}
        <div class="action-row">
          <button
            class="arm-toggle ${r?"is-armed":""}"
            @click=${()=>this._toggleArm(t.recovery_arm,r)}
          >
            <ha-icon icon=${r?"mdi:shield-key":"mdi:shield-key-outline"}></ha-icon>
            ${r?"Disarm Recovery":"Arm Recovery"}
          </button>
        </div>
        <div class="action-row">
          <button
            class="start-button"
            ?disabled=${!r}
            @click=${()=>this._callService("button","press",{entity_id:t.recovery_force_restore})}
          >
            <ha-icon icon="mdi:backup-restore"></ha-icon>
            Force Restore Original
          </button>
          <button
            class="arm-toggle"
            ?disabled=${!r}
            @click=${()=>this._callService("button","press",{entity_id:t.recovery_accept})}
          >
            <ha-icon icon="mdi:check-circle-outline"></ha-icon>
            Accept Current State
          </button>
        </div>
      </div>
    `}_renderDumpDiagnosticsDetails(t){let r=[],a=(o,i)=>{let s=E(this._entityState(i));s!==null&&r.push({label:o,value:s.toString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:d`
      <details class="diagnostics-details">
        <summary>Details</summary>
        <div class="diagnostics-row">
          ${r.map(o=>d`<span class="diagnostic-chip">${o.label}: ${o.value}</span>`)}
        </div>
      </details>
    `}_renderEndDumpButton(t,r,a){let o=this._confirmEndDump;return d`
      <button
        class="end-restore-button ${o?"confirming":""}"
        ?disabled=${!a}
        @click=${()=>this._handleEndDumpClick(t)}
      >
        <ha-icon icon="mdi:backup-restore"></ha-icon>
        ${o?"Tap again to End & Restore":r}
        ${o?d`<span class="confirm-progress" style="animation-duration:${ht}ms"></span>`:m}
      </button>
    `}};N.styles=[fa,xa,J`
    :host {
      /* Container query, not a viewport media query: this card is often
         docked in a narrow dashboard column on an otherwise-wide desktop
         browser (a sidebar/split-view layout), which a viewport-width
         media query would never see as "narrow" - the responsive rules
         below need to react to the CARD's own rendered width instead. */
      container-type: inline-size;

      --eaa-bg: var(--ecco-card-background, #141c2d);
      --eaa-surface: color-mix(in srgb, var(--eaa-bg) 82%, white 6%);
      --eaa-border: color-mix(in srgb, var(--eaa-bg) 70%, white 12%);
      --eaa-text: var(--primary-text-color, #eef2f7);
      --eaa-text-muted: var(--secondary-text-color, #9aa7b8);
      --eaa-accent: var(--primary-color, #4fd1ff);
      --eaa-ok: #38d996;
      --eaa-warning: #f4b942;
      --eaa-fault: #ff5c6c;
      --eaa-armed: #ffbd3d;
      --eaa-schedule: #c07cff;
      --eaa-glow: color-mix(in srgb, var(--eaa-accent) 45%, transparent);

      display: block;
    }

    ha-card {
      background: linear-gradient(160deg, var(--eaa-bg), color-mix(in srgb, var(--eaa-bg) 88%, black 8%));
      color: var(--eaa-text);
      border-radius: 20px;
      padding: 18px 18px 20px;
      overflow: hidden;
    }

    .card-title {
      margin: 0 0 14px;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0.01em;
      color: var(--eaa-text);
    }

    .actions-grid {
      display: grid;
      /* 2026-09-26 sibling card polish: Free Power and Dump to Grid are
         equal first-class siblings, not a main feature plus a secondary
         column - both tracks get the same flexible 1fr share, each with the
         same 280px floor Dump to Grid alone used to have, so neither tile's
         controls (NOW/LATER selector, sliders, Arm/Start, banners) get
         squeezed. No max-width on the grid itself: a real wide dashboard
         card should use its full width - see .free-power-body/
         .dump-to-grid-body below for where the actual controls are capped
         instead, so sliders/buttons never stretch edge-to-edge even though
         each tile's own card border now does. */
      grid-template-columns: minmax(280px, 1fr) minmax(280px, 1fr);
      gap: 16px;
      /* 2026-09-26 equal-height polish: stretch (the grid default, made
         explicit here) rather than "start" - Dump to Grid's extra Stop SOC
         row and status/last-lease line make it naturally taller than Free
         Power, and the two should still finish on the same line rather than
         Free Power ending early with a visible gap beneath it. Only has an
         effect while both tiles share one grid row (the two-column desktop/
         tablet layout above) - the single-column stack below has exactly
         one tile per row, so this is a no-op there and each stacked card
         keeps its own natural content height (see .tile's comment below). */
      align-items: stretch;
    }

    @container (max-width: 620px) {
      .actions-grid {
        grid-template-columns: 1fr;
      }
    }

    /* Caps and centres the actual staging/control area within each tile -
       the tile's own border/background still spans the full flexible grid
       column (so the tile reads as deliberately sized, not glued to one
       side with empty space beside it), but the sliders, buttons and text
       inside stay a comfortable, non-absurd width. Centring (not
       left-alignment) is what keeps the extra space either side of the
       controls, once a tile is wider than this, from reading as a leftover
       void - has no effect at all once the tile itself is narrower than
       this, which is the common case on tablet/mobile and needs no
       separate breakpoint. Both tiles share the same cap so they read as
       the same product family.
       Also a flex column (2026-09-26 equal-height polish) so it can grow to
       fill whatever extra height .actions-grid's stretch gives the shorter
       tile - see .action-row's margin-top: auto below for where that spare
       height actually goes. */
    .free-power-body,
    .dump-to-grid-body {
      max-width: 680px;
      margin: 0 auto;
      flex: 1 1 auto;
      display: flex;
      flex-direction: column;
    }

    .tile {
      border-radius: 16px;
      background: var(--eaa-surface);
      border: 1px solid var(--eaa-border);
      padding: 14px 16px 16px;
      box-sizing: border-box;
      /* Flex column (2026-09-26 equal-height polish) purely so
         .free-power-body/.dump-to-grid-body above can flex:1 to fill
         whatever height .actions-grid's align-items: stretch gives this
         tile - visually identical to plain block stacking otherwise. */
      display: flex;
      flex-direction: column;
      transition:
        border-color 0.28s ease,
        background 0.28s ease,
        box-shadow 0.28s ease;
    }

    .tile-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 6px;
    }

    .tile-heading {
      display: flex;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }

    .tile-icon {
      --mdc-icon-size: 20px;
      color: var(--eaa-text-muted);
    }

    .tile-name {
      font-size: 15px;
      font-weight: 700;
      letter-spacing: 0.01em;
      /* Never truncated (e.g. "Dump to Grid" -> "Dump...") - if the header
         row gets tight, the pill wraps to its own line before the name
         would ever be squeezed (see .tile-header's flex-wrap above). */
      white-space: normal;
    }

    .tile-description {
      margin: 2px 0 12px;
      font-size: 12.5px;
      color: var(--eaa-text-muted);
      line-height: 1.4;
    }

    .state-pill {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 10.5px;
      font-weight: 800;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      padding: 4px 9px;
      border-radius: 999px;
      background: color-mix(in srgb, var(--eaa-text-muted) 20%, transparent);
      color: var(--eaa-text-muted);
      white-space: nowrap;
    }
    .state-pill ha-icon {
      --mdc-icon-size: 12px;
    }
    .state-pill.state-ready {
      background: color-mix(in srgb, var(--eaa-accent) 20%, transparent);
      color: var(--eaa-accent);
    }
    .state-pill.state-armed {
      background: color-mix(in srgb, var(--eaa-armed) 24%, transparent);
      color: var(--eaa-armed);
    }
    .state-pill.state-scheduled {
      background: color-mix(in srgb, var(--eaa-schedule) 24%, transparent);
      color: var(--eaa-schedule);
    }
    .state-pill.state-active {
      background: color-mix(in srgb, var(--eaa-ok) 24%, transparent);
      color: var(--eaa-ok);
    }
    .state-pill.state-busy,
    .state-pill.state-deferred {
      background: color-mix(in srgb, var(--eaa-warning) 20%, transparent);
      color: var(--eaa-warning);
    }
    .state-pill.state-recovery_attention {
      background: color-mix(in srgb, var(--eaa-fault) 24%, transparent);
      color: var(--eaa-fault);
    }
    .state-pill.state-locked {
      background: color-mix(in srgb, var(--eaa-text-muted) 16%, transparent);
      color: var(--eaa-text-muted);
    }
    .state-pill.state-interlocked {
      background: color-mix(in srgb, var(--eaa-text-muted) 20%, transparent);
      color: var(--eaa-text-muted);
    }

    /* ---- Free Power tile state tints ---- */
    .free-power-tile.state-ready {
      border-color: var(--eaa-border);
    }
    .free-power-tile.state-armed {
      border-color: color-mix(in srgb, var(--eaa-armed) 55%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-armed) 8%, var(--eaa-surface));
      box-shadow: 0 0 20px -8px color-mix(in srgb, var(--eaa-armed) 55%, transparent);
    }
    .free-power-tile.state-scheduled {
      border-color: color-mix(in srgb, var(--eaa-schedule) 45%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-schedule) 7%, var(--eaa-surface));
      box-shadow: 0 0 18px -8px color-mix(in srgb, var(--eaa-schedule) 45%, transparent);
    }
    .free-power-tile.state-active {
      border-color: color-mix(in srgb, var(--eaa-ok) 60%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-ok) 9%, var(--eaa-surface));
      box-shadow: 0 0 24px -6px color-mix(in srgb, var(--eaa-ok) 50%, transparent);
      animation: eaa-active-glow 3.4s ease-in-out infinite;
    }
    .free-power-tile.state-busy,
    .free-power-tile.state-deferred {
      border-color: color-mix(in srgb, var(--eaa-warning) 45%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-warning) 6%, var(--eaa-surface));
    }
    .free-power-tile.state-recovery_attention {
      border-color: color-mix(in srgb, var(--eaa-fault) 55%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-fault) 8%, var(--eaa-surface));
      box-shadow: 0 0 18px -6px color-mix(in srgb, var(--eaa-fault) 45%, transparent);
    }
    .free-power-tile.state-unavailable {
      opacity: 0.6;
    }
    /* Subdued, no glow/animation - a deliberately quieter tint than
       recovery_attention/busy (this feature is not at fault, its sibling
       currently owns the inverter, see interlock.ts). */
    .free-power-tile.state-interlocked {
      border-color: var(--eaa-border);
      background: color-mix(in srgb, var(--eaa-text-muted) 5%, var(--eaa-surface));
      opacity: 0.82;
    }

    /* ---- Dump to Grid tile state tints - same tokens as Free Power above ---- */
    .dump-to-grid-tile.state-ready {
      border-color: var(--eaa-border);
    }
    .dump-to-grid-tile.state-armed {
      border-color: color-mix(in srgb, var(--eaa-armed) 55%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-armed) 8%, var(--eaa-surface));
      box-shadow: 0 0 20px -8px color-mix(in srgb, var(--eaa-armed) 55%, transparent);
    }
    .dump-to-grid-tile.state-active {
      border-color: color-mix(in srgb, var(--eaa-ok) 60%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-ok) 9%, var(--eaa-surface));
      box-shadow: 0 0 24px -6px color-mix(in srgb, var(--eaa-ok) 50%, transparent);
      animation: eaa-active-glow 3.4s ease-in-out infinite;
    }
    .dump-to-grid-tile.state-scheduled {
      border-color: color-mix(in srgb, var(--eaa-schedule) 45%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-schedule) 7%, var(--eaa-surface));
      box-shadow: 0 0 18px -8px color-mix(in srgb, var(--eaa-schedule) 45%, transparent);
    }
    .dump-recovery-panel {
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 10px;
      border-radius: 12px;
      border: 1px dashed color-mix(in srgb, var(--eaa-fault) 45%, var(--eaa-border));
    }
    .dump-to-grid-tile.state-busy,
    .dump-to-grid-tile.state-deferred {
      border-color: color-mix(in srgb, var(--eaa-warning) 45%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-warning) 6%, var(--eaa-surface));
    }
    .dump-to-grid-tile.state-recovery_attention {
      border-color: color-mix(in srgb, var(--eaa-fault) 55%, var(--eaa-border));
      background: color-mix(in srgb, var(--eaa-fault) 8%, var(--eaa-surface));
      box-shadow: 0 0 18px -6px color-mix(in srgb, var(--eaa-fault) 45%, transparent);
    }
    /* Subdued, no glow/animation - same rationale as
       .free-power-tile.state-interlocked above. */
    .dump-to-grid-tile.state-interlocked {
      border-color: var(--eaa-border);
      background: color-mix(in srgb, var(--eaa-text-muted) 5%, var(--eaa-surface));
      opacity: 0.82;
    }
    .dump-to-grid-tile.state-unavailable {
      opacity: 0.6;
    }

    @keyframes eaa-active-glow {
      0%,
      100% {
        box-shadow: 0 0 18px -8px color-mix(in srgb, var(--eaa-ok) 45%, transparent);
      }
      50% {
        box-shadow: 0 0 26px -4px color-mix(in srgb, var(--eaa-ok) 62%, transparent);
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .free-power-tile.state-active,
      .dump-to-grid-tile.state-active {
        animation: none;
      }
      .spin {
        animation: none !important;
      }
      .confirm-progress {
        display: none;
      }
    }

    /* ---- NOW / LATER mode selector ---- */
    .mode-selector {
      display: flex;
      gap: 4px;
      padding: 3px;
      margin-bottom: 12px;
      border-radius: 10px;
      background: color-mix(in srgb, var(--eaa-bg) 60%, transparent);
      border: 1px solid var(--eaa-border);
    }
    .mode-tab {
      flex: 1 1 auto;
      border: none;
      background: transparent;
      color: var(--eaa-text-muted);
      padding: 7px 10px;
      font-size: 12px;
      font-weight: 700;
    }
    .mode-tab ha-icon {
      --mdc-icon-size: 15px;
    }
    .mode-tab.is-active {
      background: var(--eaa-surface);
      color: var(--eaa-text);
      box-shadow: 0 1px 4px rgba(0, 0, 0, 0.25);
    }

    /* ---- Schedule banner (shown in both Now and Later views while armed) ---- */
    .schedule-banner {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 9px 12px;
      border-radius: 12px;
      background: color-mix(in srgb, var(--eaa-schedule) 14%, var(--eaa-surface));
      border: 1px solid color-mix(in srgb, var(--eaa-schedule) 45%, var(--eaa-border));
      margin-bottom: 12px;
    }
    .schedule-banner ha-icon {
      --mdc-icon-size: 19px;
      color: var(--eaa-schedule);
      flex-shrink: 0;
    }
    .schedule-banner-text {
      min-width: 0;
      flex: 1 1 auto;
    }
    .schedule-banner-line {
      font-size: 12px;
      font-weight: 700;
      color: var(--eaa-text);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .schedule-banner-countdown {
      font-size: 11px;
      color: var(--eaa-schedule);
      font-variant-numeric: tabular-nums;
    }
    .schedule-cancel-button {
      flex: 0 0 auto;
      padding: 7px 12px;
      font-size: 11px;
      min-height: 36px;
      border-color: color-mix(in srgb, var(--eaa-fault) 45%, var(--eaa-border));
      color: var(--eaa-fault);
      background: transparent;
    }

    /* ---- Interlock banner - deliberately muted/neutral, not warning-
       coloured like the schedule banner above: this feature isn't at
       fault, its sibling currently owns the inverter (see interlock.ts). */
    .interlock-banner {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 9px 12px;
      border-radius: 12px;
      background: color-mix(in srgb, var(--eaa-text-muted) 12%, var(--eaa-surface));
      border: 1px dashed color-mix(in srgb, var(--eaa-text-muted) 40%, var(--eaa-border));
      margin-bottom: 12px;
    }
    .interlock-banner ha-icon {
      --mdc-icon-size: 19px;
      color: var(--eaa-text-muted);
      flex-shrink: 0;
    }
    .interlock-banner-text {
      min-width: 0;
      flex: 1 1 auto;
      font-size: 12px;
      font-weight: 600;
      color: var(--eaa-text-muted);
      line-height: 1.4;
    }

    /* ---- Schedule (LATER) fields ---- */
    .schedule-field {
      margin-bottom: 12px;
    }
    .schedule-field-label {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11.5px;
      font-weight: 700;
      color: var(--eaa-text-muted);
      margin-bottom: 5px;
    }
    .schedule-field-label ha-icon {
      --mdc-icon-size: 14px;
    }
    .schedule-datetime-input {
      width: 100%;
      box-sizing: border-box;
      font: inherit;
      font-size: 13px;
      color: var(--eaa-text);
      background: color-mix(in srgb, var(--eaa-bg) 55%, transparent);
      border: 1px solid var(--eaa-border);
      border-radius: 8px;
      padding: 9px 10px;
      min-height: 40px;
      color-scheme: dark;
    }
    .schedule-datetime-input:disabled {
      opacity: 0.5;
    }
    .schedule-arm-toggle {
      border-color: color-mix(in srgb, var(--eaa-schedule) 55%, var(--eaa-border));
      color: var(--eaa-schedule);
      background: color-mix(in srgb, var(--eaa-schedule) 10%, var(--eaa-surface));
    }
    .schedule-arm-toggle:not(:disabled):hover {
      background: color-mix(in srgb, var(--eaa-schedule) 18%, var(--eaa-surface));
    }

    .arm-caption {
      font-size: 10.5px;
      color: var(--eaa-text-muted);
      line-height: 1.4;
      margin: 8px 0 0;
      opacity: 0.85;
    }

    /* ---- Number controls ---- */
    .number-control {
      margin-bottom: 12px;
    }
    .number-control-label {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11.5px;
      font-weight: 700;
      color: var(--eaa-text-muted);
      margin-bottom: 5px;
    }
    .number-control-label ha-icon {
      --mdc-icon-size: 14px;
    }
    .number-control-value {
      margin-left: auto;
      font-size: 13px;
      font-weight: 700;
      color: var(--eaa-text);
      font-variant-numeric: tabular-nums;
    }
    .number-control-slider {
      width: 100%;
      appearance: none;
      -webkit-appearance: none;
      height: 6px;
      border-radius: 999px;
      background: linear-gradient(
        to right,
        var(--eaa-accent) 0%,
        var(--eaa-accent) var(--eaa-slider-fill, 0%),
        color-mix(in srgb, var(--eaa-text-muted) 28%, transparent) var(--eaa-slider-fill, 0%)
      );
      outline: none;
      cursor: pointer;
    }
    .number-control-slider::-webkit-slider-thumb {
      appearance: none;
      -webkit-appearance: none;
      width: 20px;
      height: 20px;
      border-radius: 50%;
      background: var(--eaa-accent);
      border: 2px solid var(--eaa-bg);
      box-shadow: 0 0 0 1px color-mix(in srgb, var(--eaa-accent) 60%, transparent);
    }
    .number-control-slider::-moz-range-thumb {
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: var(--eaa-accent);
      border: 2px solid var(--eaa-bg);
    }
    .number-control-slider:disabled {
      opacity: 0.4;
      cursor: not-allowed;
    }
    .number-control-slider:focus-visible {
      box-shadow: 0 0 0 3px color-mix(in srgb, var(--eaa-accent) 40%, transparent);
    }

    .readiness-row {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11.5px;
      color: var(--eaa-text-muted);
      margin: 6px 0 10px;
    }
    .readiness-row ha-icon {
      --mdc-icon-size: 15px;
    }

    .firmware-note {
      /* Deliberately quiet - a plain status line, not a boxed/input-like
         control. The literal firmware text stays fully readable and
         tappable; it just no longer competes visually with the actual
         controls above it. .is-warning (below) is the one exception - a
         schedule REJECTED/BLOCKED outcome earns the extra weight. */
      font-size: 10.5px;
      color: var(--eaa-text-muted);
      opacity: 0.9;
      margin: 0 0 10px;
      line-height: 1.4;
      word-break: break-word;
    }
    .firmware-note.is-warning {
      background: color-mix(in srgb, var(--eaa-warning) 16%, transparent);
      color: color-mix(in srgb, var(--eaa-warning) 70%, var(--eaa-text));
      border-radius: 8px;
      padding: 6px 9px;
      opacity: 1;
    }
    .firmware-note.clickable,
    .transition-detail.clickable {
      cursor: pointer;
    }
    .firmware-note.clickable:hover {
      color: var(--eaa-text);
      opacity: 1;
    }
    .firmware-note:focus-visible,
    .transition-detail:focus-visible {
      outline: 2px solid var(--eaa-accent);
      outline-offset: 1px;
    }

    .action-row {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      /* 2026-09-26 equal-height polish: an auto top margin inside the now-
         flex-column .free-power-body/.dump-to-grid-body absorbs whatever
         spare height align-items: stretch gave the shorter tile, so the
         Arm/Start row (and the footer text right after it) settles at the
         bottom of the card instead of leaving a gap beneath it - every
         control above keeps its normal spacing untouched. Resolves to 0
         (today's exact layout) whenever there's no spare height to absorb -
         the taller tile, and every tile once stacked single-column. */
      margin-top: auto;
    }

    button {
      font: inherit;
      border: 1px solid var(--eaa-border);
      background: var(--eaa-surface);
      color: var(--eaa-text);
      border-radius: 10px;
      padding: 10px 14px;
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      font-size: 12.5px;
      font-weight: 700;
      cursor: pointer;
      transition:
        background 0.18s ease,
        border-color 0.18s ease,
        opacity 0.18s ease,
        transform 0.1s ease;
      flex: 1 1 auto;
    }
    button ha-icon {
      --mdc-icon-size: 16px;
    }
    button:disabled {
      opacity: 0.38;
      cursor: not-allowed;
    }
    button:not(:disabled):active {
      transform: scale(0.98);
    }
    button:focus-visible {
      outline: 2px solid var(--eaa-accent);
      outline-offset: 1px;
    }

    .arm-toggle {
      border-color: color-mix(in srgb, var(--eaa-armed) 45%, var(--eaa-border));
      color: var(--eaa-armed);
    }
    .arm-toggle.is-armed {
      background: color-mix(in srgb, var(--eaa-armed) 18%, var(--eaa-surface));
      border-color: color-mix(in srgb, var(--eaa-armed) 70%, var(--eaa-border));
    }

    .start-button {
      border-color: color-mix(in srgb, var(--eaa-ok) 55%, var(--eaa-border));
      color: var(--eaa-ok);
      background: color-mix(in srgb, var(--eaa-ok) 10%, var(--eaa-surface));
    }
    .start-button:not(:disabled):hover {
      background: color-mix(in srgb, var(--eaa-ok) 18%, var(--eaa-surface));
    }

    .end-restore-button {
      position: relative;
      overflow: hidden;
      width: 100%;
      border-color: color-mix(in srgb, var(--eaa-fault) 45%, var(--eaa-border));
      color: var(--eaa-fault);
      margin-top: 4px;
    }
    .end-restore-button.secondary {
      border-color: var(--eaa-border);
      color: var(--eaa-text-muted);
      background: transparent;
      font-weight: 600;
    }
    .end-restore-button.confirming {
      background: color-mix(in srgb, var(--eaa-fault) 22%, var(--eaa-surface));
      border-color: var(--eaa-fault);
    }
    .confirm-progress {
      position: absolute;
      left: 0;
      bottom: 0;
      height: 3px;
      background: currentColor;
      animation-name: eaa-confirm-shrink;
      animation-timing-function: linear;
      animation-fill-mode: forwards;
    }
    @keyframes eaa-confirm-shrink {
      from {
        width: 100%;
      }
      to {
        width: 0%;
      }
    }

    /* ---- Active hero ---- */
    .active-hero {
      text-align: center;
      padding: 6px 0 2px;
    }
    .active-hero-time {
      font-size: 34px;
      font-weight: 800;
      color: var(--eaa-ok);
      font-variant-numeric: tabular-nums;
      line-height: 1.1;
    }
    .active-hero-label {
      font-size: 10.5px;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--eaa-text-muted);
      margin-top: 2px;
    }
    .active-secondary-line {
      text-align: center;
      font-size: 12.5px;
      color: var(--eaa-text-muted);
      margin: 8px 0 12px;
    }

    .diagnostics-details {
      margin: 0 0 10px;
    }
    .diagnostics-details summary {
      cursor: pointer;
      font-size: 11px;
      font-weight: 700;
      color: var(--eaa-text-muted);
      list-style: none;
      user-select: none;
    }
    .diagnostics-details summary::-webkit-details-marker {
      display: none;
    }
    .diagnostics-details summary::before {
      content: "▸ ";
    }
    .diagnostics-details[open] summary::before {
      content: "▾ ";
    }
    .diagnostics-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 6px;
    }
    .diagnostic-chip {
      font-size: 9.5px;
      color: var(--eaa-text-muted);
      background: color-mix(in srgb, var(--eaa-text-muted) 12%, transparent);
      border-radius: 999px;
      padding: 3px 8px;
    }

    /* ---- Transition / attention panels ---- */
    .transition-panel,
    .attention-panel {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      padding: 10px 12px;
      border-radius: 12px;
      background: color-mix(in srgb, var(--eaa-warning) 10%, transparent);
      margin-bottom: 8px;
    }
    .attention-panel {
      background: color-mix(in srgb, var(--eaa-fault) 12%, transparent);
    }
    .transition-panel ha-icon,
    .attention-panel ha-icon {
      --mdc-icon-size: 22px;
      color: var(--eaa-warning);
      flex-shrink: 0;
      margin-top: 1px;
    }
    .attention-panel ha-icon {
      color: var(--eaa-fault);
    }
    .transition-panel.deferred ha-icon {
      color: var(--eaa-warning);
    }
    .transition-text {
      min-width: 0;
    }
    .transition-headline {
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 2px;
    }
    .transition-detail {
      font-size: 11.5px;
      color: var(--eaa-text-muted);
      line-height: 1.4;
      word-break: break-word;
    }
    .transition-hint {
      font-size: 11px;
      color: var(--eaa-text-muted);
      margin: 0 0 10px;
      line-height: 1.4;
    }

    .spin {
      animation: eaa-spin 1.6s linear infinite;
    }
    @keyframes eaa-spin {
      from {
        transform: rotate(0deg);
      }
      to {
        transform: rotate(360deg);
      }
    }

    /* ---- Dump to Grid (locked) tile ---- */
    .dump-to-grid-tile.locked {
      background: color-mix(in srgb, var(--eaa-bg) 92%, transparent);
      position: relative;
    }
    /* Scoped to .locked only - the dimmed icon is a "not available yet" cue
       for the static preview shell and must NOT bleed into the real
       interactive tile once dump_to_grid: is configured (V1). */
    .dump-to-grid-tile.locked .tile-icon {
      opacity: 0.6;
    }
    .locked-preview {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-bottom: 10px;
      opacity: 0.55;
      pointer-events: none;
      user-select: none;
    }
    .locked-row {
      display: flex;
      justify-content: space-between;
      font-size: 12px;
      color: var(--eaa-text-muted);
      background: color-mix(in srgb, var(--eaa-text-muted) 8%, transparent);
      border-radius: 8px;
      padding: 7px 10px;
    }
    .tile-footnote {
      font-size: 10.5px;
      color: var(--eaa-text-muted);
      line-height: 1.4;
      margin: 0;
      opacity: 0.85;
    }

    /* Mobile: Dump to Grid collapses to a compact locked row - header +
       description + footnote only, dropping the dimmed preview rows. */
    /* Covers both the cramped-second-column case just above the 620px
       stacking point, and a typical stacked phone width below it - in
       both cases Dump to Grid has too little room to justify the three
       dimmed preview rows. */
    @container (max-width: 700px) {
      .dump-to-grid-tile .locked-preview {
        display: none;
      }
      .dump-to-grid-tile {
        padding: 12px 14px 14px;
      }
    }

    /* ---- layout: tabbed (OVW1) - one track visible at a time. The track
       tabs reuse the NOW/LATER selector's look, the header chips reuse the
       state-pill tones, and the cross-track alert banner mirrors the
       schedule banner's shape in the hidden track's own tone. ---- */
    .tabbed-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px 12px;
      margin-bottom: 12px;
    }
    .tabbed-header .card-title {
      margin: 0;
    }
    .track-strip {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
    .track-selector {
      border-radius: 12px;
      margin-bottom: 10px;
    }
    .track-tab {
      min-height: 44px;
      border-radius: 9px;
      font-size: 13px;
      font-weight: 800;
    }
    .track-tab ha-icon {
      --mdc-icon-size: 17px;
    }
    .track-alert {
      --eaa-alert: var(--eaa-accent);
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 9px 12px;
      border-radius: 12px;
      background: color-mix(in srgb, var(--eaa-alert) 14%, var(--eaa-surface));
      border: 1px solid color-mix(in srgb, var(--eaa-alert) 45%, var(--eaa-border));
      margin-bottom: 12px;
      font-size: 12px;
      font-weight: 700;
      line-height: 1.4;
    }
    .track-alert-warning {
      --eaa-alert: var(--eaa-warning);
    }
    .track-alert-fault {
      --eaa-alert: var(--eaa-fault);
    }
    .track-alert ha-icon {
      --mdc-icon-size: 19px;
      color: var(--eaa-alert);
      flex-shrink: 0;
    }
    .track-alert-text {
      min-width: 0;
      flex: 1 1 auto;
      word-break: break-word;
    }
    .track-alert-show {
      flex: 0 0 auto;
      min-height: 36px;
      padding: 7px 12px;
      font-size: 11px;
      background: transparent;
      color: var(--eaa-alert);
      border-color: color-mix(in srgb, var(--eaa-alert) 45%, var(--eaa-border));
    }
    .actions-grid.is-tabbed {
      /* minmax(0, 1fr), not 1fr: a bare 1fr track is min-content-sized and lets a long nowrap line (the armed
         schedule banner) push the single tile wider than the card on a phone. Scoped to the tabbed layout. */
      grid-template-columns: minmax(0, 1fr);
    }
    @container (max-width: 620px) {
      .tabbed-header {
        flex-direction: column;
        align-items: flex-start;
      }
      .track-tab {
        padding: 7px 8px;
        font-size: 12px;
      }
    }
  `],W([nt({attribute:!1})],N.prototype,"hass",2),W([V()],N.prototype,"_config",2),W([V()],N.prototype,"_pendingPower",2),W([V()],N.prototype,"_pendingDuration",2),W([V()],N.prototype,"_pendingSchedulePower",2),W([V()],N.prototype,"_pendingScheduleDuration",2),W([V()],N.prototype,"_confirmEndRestore",2),W([V()],N.prototype,"_pendingDumpPower",2),W([V()],N.prototype,"_pendingDumpStopSoc",2),W([V()],N.prototype,"_pendingDumpDuration",2),W([V()],N.prototype,"_confirmEndDump",2),W([V()],N.prototype,"_dumpMode",2),W([V()],N.prototype,"_pendingDumpSchedulePower",2),W([V()],N.prototype,"_pendingDumpScheduleStopSoc",2),W([V()],N.prototype,"_pendingDumpScheduleDuration",2),W([V()],N.prototype,"_nowMs",2),W([V()],N.prototype,"_mode",2),W([V()],N.prototype,"_track",2),N=W([On("ecco-energy-actions-card")],N);window.customCards=[...window.customCards??[],{type:"ecco-energy-actions-card",name:"ECCO Energy Actions Card",description:"Free Power as a real product feature (staged controls, two-step arm/start safety, live firmware states, Now/Later scheduling) plus a locked Dump to Grid preview.",preview:!1}];export{N as EccoEnergyActionsCard};
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
@lit/reactive-element/decorators/custom-element.js:
@lit/reactive-element/decorators/property.js:
@lit/reactive-element/decorators/state.js:
@lit/reactive-element/decorators/event-options.js:
@lit/reactive-element/decorators/base.js:
@lit/reactive-element/decorators/query.js:
@lit/reactive-element/decorators/query-all.js:
@lit/reactive-element/decorators/query-async.js:
@lit/reactive-element/decorators/query-assigned-nodes.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/query-assigned-elements.js:
  (**
   * @license
   * Copyright 2021 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
