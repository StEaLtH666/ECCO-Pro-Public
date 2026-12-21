var Ri=Object.defineProperty;var jn=t=>{throw TypeError(t)};var Ai=(t,e,n)=>e in t?Ri(t,e,{enumerable:!0,configurable:!0,writable:!0,value:n}):t[e]=n;var g=(t,e,n)=>Ai(t,typeof e!="symbol"?e+"":e,n),Yn=(t,e,n)=>e.has(t)||jn("Cannot "+n);var Ht=(t,e,n)=>(Yn(t,e,"read from private field"),n?n.call(t):e.get(t)),Xn=(t,e,n)=>e.has(t)?jn("Cannot add the same private member more than once"):e instanceof WeakSet?e.add(t):e.set(t,n),Vt=(t,e,n,o)=>(Yn(t,e,"write to private field"),o?o.call(t,n):e.set(t,n),n);var dt=globalThis,ut=dt.ShadowRoot&&(dt.ShadyCSS===void 0||dt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,Gt=Symbol(),qn=new WeakMap,$e=class{constructor(e,n,o){if(this._$cssResult$=!0,o!==Gt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=n}get styleSheet(){let e=this.o,n=this.t;if(ut&&e===void 0){let o=n!==void 0&&n.length===1;o&&(e=qn.get(n)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),o&&qn.set(n,e))}return e}toString(){return this.cssText}},Re=t=>new $e(typeof t=="string"?t:t+"",void 0,Gt),Fe=(t,...e)=>{let n=t.length===1?t[0]:e.reduce((o,r,a)=>o+(i=>{if(i._$cssResult$===!0)return i.cssText;if(typeof i=="number")return i;throw Error("Value passed to 'css' function must be a 'css' function result: "+i+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(r)+t[a+1],t[0]);return new $e(n,t,Gt)},Jn=(t,e)=>{if(ut)t.adoptedStyleSheets=e.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of e){let o=document.createElement("style"),r=dt.litNonce;r!==void 0&&o.setAttribute("nonce",r),o.textContent=n.cssText,t.appendChild(o)}},Bt=ut?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let n="";for(let o of e.cssRules)n+=o.cssText;return Re(n)})(t):t;var{is:Mi,defineProperty:Ti,getOwnPropertyDescriptor:Ci,getOwnPropertyNames:Oi,getOwnPropertySymbols:Ni,getPrototypeOf:Pi}=Object,pt=globalThis,Qn=pt.trustedTypes,Ii=Qn?Qn.emptyScript:"",Di=pt.reactiveElementPolyfillSupport,We=(t,e)=>t,Kt={toAttribute(t,e){switch(e){case Boolean:t=t?Ii:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let n=t;switch(e){case Boolean:n=t!==null;break;case Number:n=t===null?null:Number(t);break;case Object:case Array:try{n=JSON.parse(t)}catch{n=null}}return n}},eo=(t,e)=>!Mi(t,e),Zn={attribute:!0,type:String,converter:Kt,reflect:!1,useDefault:!1,hasChanged:eo};Symbol.metadata??=Symbol("metadata"),pt.litPropertyMetadata??=new WeakMap;var oe=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,n=Zn){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(e,n),!n.noAccessor){let o=Symbol(),r=this.getPropertyDescriptor(e,o,n);r!==void 0&&Ti(this.prototype,e,r)}}static getPropertyDescriptor(e,n,o){let{get:r,set:a}=Ci(this.prototype,e)??{get(){return this[n]},set(i){this[n]=i}};return{get:r,set(i){let c=r?.call(this);a?.call(this,i),this.requestUpdate(e,c,o)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??Zn}static _$Ei(){if(this.hasOwnProperty(We("elementProperties")))return;let e=Pi(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(We("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(We("properties"))){let n=this.properties,o=[...Oi(n),...Ni(n)];for(let r of o)this.createProperty(r,n[r])}let e=this[Symbol.metadata];if(e!==null){let n=litPropertyMetadata.get(e);if(n!==void 0)for(let[o,r]of n)this.elementProperties.set(o,r)}this._$Eh=new Map;for(let[n,o]of this.elementProperties){let r=this._$Eu(n,o);r!==void 0&&this._$Eh.set(r,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let n=[];if(Array.isArray(e)){let o=new Set(e.flat(1/0).reverse());for(let r of o)n.unshift(Bt(r))}else e!==void 0&&n.push(Bt(e));return n}static _$Eu(e,n){let o=n.attribute;return o===!1?void 0:typeof o=="string"?o:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,n=this.constructor.elementProperties;for(let o of n.keys())this.hasOwnProperty(o)&&(e.set(o,this[o]),delete this[o]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Jn(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,n,o){this._$AK(e,o)}_$ET(e,n){let o=this.constructor.elementProperties.get(e),r=this.constructor._$Eu(e,o);if(r!==void 0&&o.reflect===!0){let a=(o.converter?.toAttribute!==void 0?o.converter:Kt).toAttribute(n,o.type);this._$Em=e,a==null?this.removeAttribute(r):this.setAttribute(r,a),this._$Em=null}}_$AK(e,n){let o=this.constructor,r=o._$Eh.get(e);if(r!==void 0&&this._$Em!==r){let a=o.getPropertyOptions(r),i=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:Kt;this._$Em=r;let c=i.fromAttribute(n,a.type);this[r]=c??this._$Ej?.get(r)??c,this._$Em=null}}requestUpdate(e,n,o,r=!1,a){if(e!==void 0){let i=this.constructor;if(r===!1&&(a=this[e]),o??=i.getPropertyOptions(e),!((o.hasChanged??eo)(a,n)||o.useDefault&&o.reflect&&a===this._$Ej?.get(e)&&!this.hasAttribute(i._$Eu(e,o))))return;this.C(e,n,o)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,n,{useDefault:o,reflect:r,wrapped:a},i){o&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,i??n??this[e]),a!==!0||i!==void 0)||(this._$AL.has(e)||(this.hasUpdated||o||(n=void 0),this._$AL.set(e,n)),r===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,a]of this._$Ep)this[r]=a;this._$Ep=void 0}let o=this.constructor.elementProperties;if(o.size>0)for(let[r,a]of o){let{wrapped:i}=a,c=this[r];i!==!0||this._$AL.has(r)||c===void 0||this.C(r,void 0,a,c)}}let e=!1,n=this._$AL;try{e=this.shouldUpdate(n),e?(this.willUpdate(n),this._$EO?.forEach(o=>o.hostUpdate?.()),this.update(n)):this._$EM()}catch(o){throw e=!1,this._$EM(),o}e&&this._$AE(n)}willUpdate(e){}_$AE(e){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(e){}firstUpdated(e){}};oe.elementStyles=[],oe.shadowRootOptions={mode:"open"},oe[We("elementProperties")]=new Map,oe[We("finalized")]=new Map,Di?.({ReactiveElement:oe}),(pt.reactiveElementVersions??=[]).push("2.1.2");var Qt=globalThis,to=t=>t,ft=Qt.trustedTypes,no=ft?ft.createPolicy("lit-html",{createHTML:t=>t}):void 0,co="$lit$",de=`lit$${Math.random().toFixed(9).slice(2)}$`,lo="?"+de,Li=`<${lo}>`,_e=document,He=()=>_e.createComment(""),Ve=t=>t===null||typeof t!="object"&&typeof t!="function",Zt=Array.isArray,$i=t=>Zt(t)||typeof t?.[Symbol.iterator]=="function",zt=`[ 	
\f\r]`,Ue=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,oo=/-->/g,ro=/>/g,be=RegExp(`>|${zt}(?:([^\\s"'>=/]+)(${zt}*=${zt}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),io=/'/g,ao=/"/g,uo=/^(?:script|style|textarea|title)$/i,en=t=>(e,...n)=>({_$litType$:t,strings:e,values:n}),m=en(1),Vs=en(2),Gs=en(3),re=Symbol.for("lit-noChange"),f=Symbol.for("lit-nothing"),so=new WeakMap,ve=_e.createTreeWalker(_e,129);function po(t,e){if(!Zt(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return no!==void 0?no.createHTML(e):e}var Fi=(t,e)=>{let n=t.length-1,o=[],r,a=e===2?"<svg>":e===3?"<math>":"",i=Ue;for(let c=0;c<n;c++){let s=t[c],l,u,p=-1,x=0;for(;x<s.length&&(i.lastIndex=x,u=i.exec(s),u!==null);)x=i.lastIndex,i===Ue?u[1]==="!--"?i=oo:u[1]!==void 0?i=ro:u[2]!==void 0?(uo.test(u[2])&&(r=RegExp("</"+u[2],"g")),i=be):u[3]!==void 0&&(i=be):i===be?u[0]===">"?(i=r??Ue,p=-1):u[1]===void 0?p=-2:(p=i.lastIndex-u[2].length,l=u[1],i=u[3]===void 0?be:u[3]==='"'?ao:io):i===ao||i===io?i=be:i===oo||i===ro?i=Ue:(i=be,r=void 0);let _=i===be&&t[c+1].startsWith("/>")?" ":"";a+=i===Ue?s+Li:p>=0?(o.push(l),s.slice(0,p)+co+s.slice(p)+de+_):s+de+(p===-2?c:_)}return[po(t,a+(t[n]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),o]},Ge=class t{constructor({strings:e,_$litType$:n},o){let r;this.parts=[];let a=0,i=0,c=e.length-1,s=this.parts,[l,u]=Fi(e,n);if(this.el=t.createElement(l,o),ve.currentNode=this.el.content,n===2||n===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(r=ve.nextNode())!==null&&s.length<c;){if(r.nodeType===1){if(r.hasAttributes())for(let p of r.getAttributeNames())if(p.endsWith(co)){let x=u[i++],_=r.getAttribute(p).split(de),h=/([.?@])?(.*)/.exec(x);s.push({type:1,index:a,name:h[2],strings:_,ctor:h[1]==="."?Yt:h[1]==="?"?Xt:h[1]==="@"?qt:Me}),r.removeAttribute(p)}else p.startsWith(de)&&(s.push({type:6,index:a}),r.removeAttribute(p));if(uo.test(r.tagName)){let p=r.textContent.split(de),x=p.length-1;if(x>0){r.textContent=ft?ft.emptyScript:"";for(let _=0;_<x;_++)r.append(p[_],He()),ve.nextNode(),s.push({type:2,index:++a});r.append(p[x],He())}}}else if(r.nodeType===8)if(r.data===lo)s.push({type:2,index:a});else{let p=-1;for(;(p=r.data.indexOf(de,p+1))!==-1;)s.push({type:7,index:a}),p+=de.length-1}a++}}static createElement(e,n){let o=_e.createElement("template");return o.innerHTML=e,o}};function Ae(t,e,n=t,o){if(e===re)return e;let r=o!==void 0?n._$Co?.[o]:n._$Cl,a=Ve(e)?void 0:e._$litDirective$;return r?.constructor!==a&&(r?._$AO?.(!1),a===void 0?r=void 0:(r=new a(t),r._$AT(t,n,o)),o!==void 0?(n._$Co??=[])[o]=r:n._$Cl=r),r!==void 0&&(e=Ae(t,r._$AS(t,e.values),r,o)),e}var jt=class{constructor(e,n){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:n},parts:o}=this._$AD,r=(e?.creationScope??_e).importNode(n,!0);ve.currentNode=r;let a=ve.nextNode(),i=0,c=0,s=o[0];for(;s!==void 0;){if(i===s.index){let l;s.type===2?l=new Be(a,a.nextSibling,this,e):s.type===1?l=new s.ctor(a,s.name,s.strings,this,e):s.type===6&&(l=new Jt(a,this,e)),this._$AV.push(l),s=o[++c]}i!==s?.index&&(a=ve.nextNode(),i++)}return ve.currentNode=_e,r}p(e){let n=0;for(let o of this._$AV)o!==void 0&&(o.strings!==void 0?(o._$AI(e,o,n),n+=o.strings.length-2):o._$AI(e[n])),n++}},Be=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,n,o,r){this.type=2,this._$AH=f,this._$AN=void 0,this._$AA=e,this._$AB=n,this._$AM=o,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,n=this._$AM;return n!==void 0&&e?.nodeType===11&&(e=n.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,n=this){e=Ae(this,e,n),Ve(e)?e===f||e==null||e===""?(this._$AH!==f&&this._$AR(),this._$AH=f):e!==this._$AH&&e!==re&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):$i(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==f&&Ve(this._$AH)?this._$AA.nextSibling.data=e:this.T(_e.createTextNode(e)),this._$AH=e}$(e){let{values:n,_$litType$:o}=e,r=typeof o=="number"?this._$AC(e):(o.el===void 0&&(o.el=Ge.createElement(po(o.h,o.h[0]),this.options)),o);if(this._$AH?._$AD===r)this._$AH.p(n);else{let a=new jt(r,this),i=a.u(this.options);a.p(n),this.T(i),this._$AH=a}}_$AC(e){let n=so.get(e.strings);return n===void 0&&so.set(e.strings,n=new Ge(e)),n}k(e){Zt(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,o,r=0;for(let a of e)r===n.length?n.push(o=new t(this.O(He()),this.O(He()),this,this.options)):o=n[r],o._$AI(a),r++;r<n.length&&(this._$AR(o&&o._$AB.nextSibling,r),n.length=r)}_$AR(e=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);e!==this._$AB;){let o=to(e).nextSibling;to(e).remove(),e=o}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},Me=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,n,o,r,a){this.type=1,this._$AH=f,this._$AN=void 0,this.element=e,this.name=n,this._$AM=r,this.options=a,o.length>2||o[0]!==""||o[1]!==""?(this._$AH=Array(o.length-1).fill(new String),this.strings=o):this._$AH=f}_$AI(e,n=this,o,r){let a=this.strings,i=!1;if(a===void 0)e=Ae(this,e,n,0),i=!Ve(e)||e!==this._$AH&&e!==re,i&&(this._$AH=e);else{let c=e,s,l;for(e=a[0],s=0;s<a.length-1;s++)l=Ae(this,c[o+s],n,s),l===re&&(l=this._$AH[s]),i||=!Ve(l)||l!==this._$AH[s],l===f?e=f:e!==f&&(e+=(l??"")+a[s+1]),this._$AH[s]=l}i&&!r&&this.j(e)}j(e){e===f?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},Yt=class extends Me{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===f?void 0:e}},Xt=class extends Me{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==f)}},qt=class extends Me{constructor(e,n,o,r,a){super(e,n,o,r,a),this.type=5}_$AI(e,n=this){if((e=Ae(this,e,n,0)??f)===re)return;let o=this._$AH,r=e===f&&o!==f||e.capture!==o.capture||e.once!==o.once||e.passive!==o.passive,a=e!==f&&(o===f||r);r&&this.element.removeEventListener(this.name,this,o),a&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},Jt=class{constructor(e,n,o){this.element=e,this.type=6,this._$AN=void 0,this._$AM=n,this.options=o}get _$AU(){return this._$AM._$AU}_$AI(e){Ae(this,e)}};var Wi=Qt.litHtmlPolyfillSupport;Wi?.(Ge,Be),(Qt.litHtmlVersions??=[]).push("3.3.3");var fo=(t,e,n)=>{let o=n?.renderBefore??e,r=o._$litPart$;if(r===void 0){let a=n?.renderBefore??null;o._$litPart$=r=new Be(e.insertBefore(He(),a),a,void 0,n??{})}return r._$AI(t),r};var tn=globalThis,ue=class extends oe{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=fo(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return re}};ue._$litElement$=!0,ue.finalized=!0,tn.litElementHydrateSupport?.({LitElement:ue});var Ui=tn.litElementPolyfillSupport;Ui?.({LitElement:ue});(tn.litElementVersions??=[]).push("4.2.2");var mo=`:host,
:root {
  --ecco-s-1: 4px;
  --ecco-s-2: 8px;
  --ecco-s-3: 12px;
  --ecco-s-4: 16px;
  --ecco-s-5: 20px;
  --ecco-s-6: 24px;
  --ecco-s-8: 32px;
  --ecco-s-10: 40px;
  --ecco-s-12: 48px;
  --ecco-r-card: var(--ecco-theme-radius-card, 24px);
  --ecco-r-panel: 20px;
  --ecco-r-sub: 16px;
  --ecco-r-tile: 14px;
  --ecco-r-field: 12px;
  --ecco-r-bar: 6px;
  --ecco-r-chip: 999px;
  --ecco-tap: 44px;
  --ecco-tap-lg: 56px;
  --ecco-icon: 22px;
  --ecco-icon-sm: 16px;
  --ecco-icon-lg: 28px;
  --ecco-badge: 36px;
  --ecco-stroke: 1.9;
  --ecco-font: var(--ecco-theme-font, var(--ha-font-family-body, var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif)));
  --ecco-font-mono: ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, "Liberation Mono", monospace;
  --ecco-fs-eyebrow: 11px;
  --ecco-fs-caption: 12px;
  --ecco-fs-sm: 13px;
  --ecco-fs-base: 14px;
  --ecco-fs-md: 16px;
  --ecco-fs-lg: 19px;
  --ecco-fs-xl: 24px;
  --ecco-fs-2xl: 32px;
  --ecco-fs-display: clamp(40px, 7cqi + 16px, 68px);
  --ecco-fw-body: 500;
  --ecco-fw-label: 600;
  --ecco-fw-strong: 700;
  --ecco-fw-num: 800;
  --ecco-fw-brand: 900;
  --ecco-ls-tight: -0.02em;
  --ecco-ls-num: -0.01em;
  --ecco-ls-eyebrow: 0.08em;
  --ecco-ls-wordmark: 0.34em;
  --ecco-lh-tight: 1.1;
  --ecco-lh-snug: 1.25;
  --ecco-lh-body: 1.4;
  --ecco-lh-loose: 1.55;
  --ecco-dur-fast: 160ms;
  --ecco-dur: 280ms;
  --ecco-dur-slow: 600ms;
  --ecco-dur-fade: 900ms;
  --ecco-breathe: 4.5s;
  --ecco-ease: cubic-bezier(0.2, 0.7, 0.2, 1);
  --ecco-ease-inout: cubic-bezier(0.45, 0, 0.25, 1);
  --ecco-glass-blur: 6px;
}
:host,
:root,
[data-ecco-theme="dark"] {
  color-scheme: dark;
  --ecco-bg-top: #14213a;
  --ecco-bg-mid: #0a1220;
  --ecco-bg-low: #0d1626;
  --ecco-panel: rgba(255, 255, 255, 0.045);
  --ecco-panel-2: rgba(255, 255, 255, 0.07);
  --ecco-tile: rgba(255, 255, 255, 0.035);
  --ecco-border: rgba(255, 255, 255, 0.09);
  --ecco-border-strong: rgba(255, 255, 255, 0.16);
  --ecco-hairline: rgba(255, 255, 255, 0.05);
  --ecco-track: rgba(255, 255, 255, 0.1);
  --ecco-glass: rgba(9, 14, 26, 0.84);
  --ecco-scrim: rgba(3, 7, 16, 0.62);
  --ecco-sheen: rgba(255, 255, 255, 0.07);
  --ecco-text: #e9eefb;
  --ecco-text-2: #9aa7c2;
  --ecco-text-3: #6b7894;
  --ecco-on-solid: #07101d;
  --ecco-focus: #7fe3ff;
  --ecco-shadow-card: 0 18px 50px rgba(0, 0, 0, 0.45);
  --ecco-shadow-raised: 0 8px 24px rgba(0, 0, 0, 0.35);
  --ecco-shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.55);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  --ecco-tint: 22%;
  --ecco-tint-soft: 14%;
  --ecco-line-mix: 45%;
  --ecco-glow-mix: 42%;
  --ecco-solar: #f7c948;
  --ecco-solar-ink: #ffd96b;
  --ecco-battery: #35e08a;
  --ecco-battery-ink: #62eaa6;
  --ecco-house: #22d3ee;
  --ecco-house-ink: #5de2f5;
  --ecco-import: #3ea6ff;
  --ecco-import-ink: #7cc0ff;
  --ecco-export: #f472b6;
  --ecco-export-ink: #f79bc9;
  --ecco-gentle: #b8a4ff;
  --ecco-gentle-ink: #cdbfff;
  --ecco-free: #5eead4;
  --ecco-free-ink: #8ff2e1;
  --ecco-dump: #ff8a3d;
  --ecco-dump-ink: #ffa66b;
  --ecco-accent: var(--ecco-theme-accent, #5aa9ff);
  --ecco-accent-ink: #8cc2ff;
  --ecco-accent-2: #7a6bff;
  --ecco-ok: #35e08a;
  --ecco-ok-ink: #62eaa6;
  --ecco-info: var(--ecco-theme-accent, #5aa9ff);
  --ecco-info-ink: #8cc2ff;
  --ecco-warn: #f5b942;
  --ecco-warn-ink: #ffcf70;
  --ecco-alert: #ff6b6b;
  --ecco-alert-ink: #ff9a9a;
  --ecco-alert-solid: #ff5c6c;
  --ecco-neutral: #8e9bb7;
  --ecco-neutral-ink: #aab6cf;
  --ecco-state-live: #6fdca0;
  --ecco-state-stale: #f2bd5c;
  --ecco-state-unavailable: #ff9d94;
  --ecco-state-unknown: #b4bfce;
  --ecco-state-simulated: #c9b0ff;
  --ecco-state-unverified: #f2bd5c;
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  color-scheme: light;
  --ecco-bg-top: #ffffff;
  --ecco-bg-mid: #edf2fa;
  --ecco-bg-low: #e2eaf5;
  --ecco-panel: rgba(255, 255, 255, 0.78);
  --ecco-panel-2: rgba(255, 255, 255, 0.96);
  --ecco-tile: rgba(255, 255, 255, 0.62);
  --ecco-border: rgba(16, 38, 78, 0.13);
  --ecco-border-strong: rgba(16, 38, 78, 0.26);
  --ecco-hairline: rgba(16, 38, 78, 0.08);
  --ecco-track: rgba(16, 38, 78, 0.1);
  --ecco-glass: rgba(255, 255, 255, 0.9);
  --ecco-scrim: rgba(13, 26, 51, 0.38);
  --ecco-sheen: rgba(255, 255, 255, 0.85);
  --ecco-text: #0d1a33;
  --ecco-text-2: #475877;
  --ecco-text-3: #7a88a6;
  --ecco-on-solid: #ffffff;
  --ecco-focus: #0b57d0;
  --ecco-shadow-card: 0 14px 40px rgba(25, 50, 100, 0.14);
  --ecco-shadow-raised: 0 6px 18px rgba(25, 50, 100, 0.12);
  --ecco-shadow-pop: 0 12px 32px rgba(25, 50, 100, 0.2);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.9);
  --ecco-tint: 14%;
  --ecco-tint-soft: 11%;
  --ecco-line-mix: 55%;
  --ecco-glow-mix: 30%;
  --ecco-solar: #b58000;
  --ecco-solar-ink: #7a5200;
  --ecco-battery: #0f9a53;
  --ecco-battery-ink: #0a7340;
  --ecco-house: #0891b2;
  --ecco-house-ink: #0e6f8a;
  --ecco-import: #2477e0;
  --ecco-import-ink: #1a5fb8;
  --ecco-export: #db2777;
  --ecco-export-ink: #b0195f;
  --ecco-gentle: #7c5cf0;
  --ecco-gentle-ink: #5b3fd0;
  --ecco-free: #0d9488;
  --ecco-free-ink: #0d6b64;
  --ecco-dump: #c2410c;
  --ecco-dump-ink: #9a3412;
  --ecco-accent: var(--ecco-theme-accent, #1a66e6);
  --ecco-accent-ink: #1a5fb8;
  --ecco-accent-2: #5b3fd0;
  --ecco-ok: #0f9a53;
  --ecco-ok-ink: #0a7340;
  --ecco-info: var(--ecco-theme-accent, #1a66e6);
  --ecco-info-ink: #1a5fb8;
  --ecco-warn: #b58000;
  --ecco-warn-ink: #8a4b00;
  --ecco-alert: #d92d3a;
  --ecco-alert-ink: #b3261e;
  --ecco-alert-solid: #d92d3a;
  --ecco-neutral: #5b6c8a;
  --ecco-neutral-ink: #475877;
  --ecco-state-live: #13693b;
  --ecco-state-stale: #8a4b00;
  --ecco-state-unavailable: #a8201a;
  --ecco-state-unknown: #515c6b;
  --ecco-state-simulated: #5b32a8;
  --ecco-state-unverified: #7a4d00;
}
:host,
:root,
[data-ecco-theme] {
  --ecco-solar-soft: color-mix(in srgb, var(--ecco-solar) var(--ecco-tint-soft), transparent);
  --ecco-solar-line: color-mix(in srgb, var(--ecco-solar) var(--ecco-line-mix), transparent);
  --ecco-solar-glow: color-mix(in srgb, var(--ecco-solar) var(--ecco-glow-mix), transparent);
  --ecco-battery-soft: color-mix(in srgb, var(--ecco-battery) var(--ecco-tint-soft), transparent);
  --ecco-battery-line: color-mix(in srgb, var(--ecco-battery) var(--ecco-line-mix), transparent);
  --ecco-battery-glow: color-mix(in srgb, var(--ecco-battery) var(--ecco-glow-mix), transparent);
  --ecco-house-soft: color-mix(in srgb, var(--ecco-house) var(--ecco-tint-soft), transparent);
  --ecco-house-line: color-mix(in srgb, var(--ecco-house) var(--ecco-line-mix), transparent);
  --ecco-house-glow: color-mix(in srgb, var(--ecco-house) var(--ecco-glow-mix), transparent);
  --ecco-import-soft: color-mix(in srgb, var(--ecco-import) var(--ecco-tint-soft), transparent);
  --ecco-import-line: color-mix(in srgb, var(--ecco-import) var(--ecco-line-mix), transparent);
  --ecco-import-glow: color-mix(in srgb, var(--ecco-import) var(--ecco-glow-mix), transparent);
  --ecco-export-soft: color-mix(in srgb, var(--ecco-export) var(--ecco-tint-soft), transparent);
  --ecco-export-line: color-mix(in srgb, var(--ecco-export) var(--ecco-line-mix), transparent);
  --ecco-export-glow: color-mix(in srgb, var(--ecco-export) var(--ecco-glow-mix), transparent);
  --ecco-gentle-soft: color-mix(in srgb, var(--ecco-gentle) var(--ecco-tint-soft), transparent);
  --ecco-gentle-line: color-mix(in srgb, var(--ecco-gentle) var(--ecco-line-mix), transparent);
  --ecco-gentle-glow: color-mix(in srgb, var(--ecco-gentle) var(--ecco-glow-mix), transparent);
  --ecco-free-soft: color-mix(in srgb, var(--ecco-free) var(--ecco-tint-soft), transparent);
  --ecco-free-line: color-mix(in srgb, var(--ecco-free) var(--ecco-line-mix), transparent);
  --ecco-free-glow: color-mix(in srgb, var(--ecco-free) var(--ecco-glow-mix), transparent);
  --ecco-dump-soft: color-mix(in srgb, var(--ecco-dump) var(--ecco-tint-soft), transparent);
  --ecco-dump-line: color-mix(in srgb, var(--ecco-dump) var(--ecco-line-mix), transparent);
  --ecco-dump-glow: color-mix(in srgb, var(--ecco-dump) var(--ecco-glow-mix), transparent);
  --ecco-accent-soft: color-mix(in srgb, var(--ecco-accent) var(--ecco-tint-soft), transparent);
  --ecco-accent-line: color-mix(in srgb, var(--ecco-accent) var(--ecco-line-mix), transparent);
  --ecco-accent-glow: color-mix(in srgb, var(--ecco-accent) var(--ecco-glow-mix), transparent);
  --ecco-ok-soft: color-mix(in srgb, var(--ecco-ok) var(--ecco-tint-soft), transparent);
  --ecco-ok-line: color-mix(in srgb, var(--ecco-ok) var(--ecco-line-mix), transparent);
  --ecco-ok-glow: color-mix(in srgb, var(--ecco-ok) var(--ecco-glow-mix), transparent);
  --ecco-info-soft: color-mix(in srgb, var(--ecco-info) var(--ecco-tint-soft), transparent);
  --ecco-info-line: color-mix(in srgb, var(--ecco-info) var(--ecco-line-mix), transparent);
  --ecco-info-glow: color-mix(in srgb, var(--ecco-info) var(--ecco-glow-mix), transparent);
  --ecco-warn-soft: color-mix(in srgb, var(--ecco-warn) var(--ecco-tint-soft), transparent);
  --ecco-warn-line: color-mix(in srgb, var(--ecco-warn) var(--ecco-line-mix), transparent);
  --ecco-warn-glow: color-mix(in srgb, var(--ecco-warn) var(--ecco-glow-mix), transparent);
  --ecco-alert-soft: color-mix(in srgb, var(--ecco-alert) var(--ecco-tint-soft), transparent);
  --ecco-alert-line: color-mix(in srgb, var(--ecco-alert) var(--ecco-line-mix), transparent);
  --ecco-alert-glow: color-mix(in srgb, var(--ecco-alert) var(--ecco-glow-mix), transparent);
  --ecco-neutral-soft: color-mix(in srgb, var(--ecco-neutral) var(--ecco-tint-soft), transparent);
  --ecco-neutral-line: color-mix(in srgb, var(--ecco-neutral) var(--ecco-line-mix), transparent);
  --ecco-neutral-glow: color-mix(in srgb, var(--ecco-neutral) var(--ecco-glow-mix), transparent);
  --ecco-gradient-accent: linear-gradient(135deg, var(--ecco-accent), var(--ecco-accent-2));
  --ecco-page: radial-gradient(120% 90% at 20% 0%, var(--ecco-bg-top) 0%, var(--ecco-bg-mid) 48%, var(--ecco-bg-low) 100%);
  --ecco-a: var(--ecco-accent);
  --ecco-a-ink: var(--ecco-accent-ink);
  --ecco-a-soft: var(--ecco-accent-soft);
  --ecco-a-line: var(--ecco-accent-line);
  --ecco-a-glow: var(--ecco-accent-glow);
}
:host,
:root,
[data-ecco-theme] {
  --ecco-scene-lamp: 255, 178, 86;
  --ecco-scene-shadow: 5, 10, 22;
  --ecco-scene-bg: #050a14;
  --ecco-lip: 52px;
  --ecco-lip-narrow: 44px;
  --ecco-blur-dock: 16px;
  --ecco-blur-chrome: 46px;
  --ecco-wall-k: 1;
  --ecco-feature-fill: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
}
:host,
:root,
[data-ecco-theme="dark"] {
  --ecco-dock-fill-1: rgba(20, 30, 58, 0.92);
  --ecco-dock-fill-2: rgba(9, 14, 27, 0.90);
  --ecco-dock-solid: #0f1830;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 8%;
  --ecco-dock-border: rgba(255, 255, 255, 0.14);
  --ecco-dock-text-2: #b4c0d8;
  --ecco-pin-fill: rgba(9, 14, 26, 0.84);
  --ecco-chip-glass: rgba(9, 14, 26, 0.74);
  --ecco-strip-fill-1: rgba(26, 38, 70, 0.80);
  --ecco-strip-fill-2: rgba(9, 14, 27, 0.78);
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  --ecco-dock-fill-1: rgba(255, 255, 255, 0.94);
  --ecco-dock-fill-2: rgba(244, 248, 255, 0.92);
  --ecco-dock-solid: #ffffff;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 0%;
  --ecco-dock-border: rgba(16, 38, 78, 0.16);
  --ecco-dock-text-2: #475877;
  --ecco-pin-fill: rgba(255, 255, 255, 0.9);
  --ecco-chip-glass: rgba(255, 255, 255, 0.82);
  --ecco-strip-fill-1: rgba(255, 255, 255, 0.92);
  --ecco-strip-fill-2: rgba(244, 248, 255, 0.9);
}
`,ho=`.ecco-scope {
  box-sizing: border-box;
  color: var(--ecco-text);
  font-family: var(--ecco-font);
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-body);
  line-height: var(--ecco-lh-body);
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
}
.ecco-scope *,
.ecco-scope *::before,
.ecco-scope *::after {
  box-sizing: inherit;
}
.ecco-scope button,
.ecco-scope input,
.ecco-scope select {
  font: inherit;
  color: inherit;
}
.ecco-scope :focus-visible {
  outline: 3px solid var(--ecco-focus);
  outline-offset: 2px;
}
.ecco-scope :focus:not(:focus-visible) {
  outline: none;
}
.ecco-card {
  position: relative;
  display: block;
  container-type: inline-size;
  padding: var(--ecco-s-4);
  overflow: hidden;
  color: var(--ecco-text);
  background: var(--ecco-page);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-card);
  box-shadow: var(--ecco-shadow-card);
}
.ecco-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-1) var(--ecco-s-1) var(--ecco-s-3);
}
.ecco-wordmark {
  margin-bottom: 2px;
  font-size: 15px;
  font-weight: var(--ecco-fw-brand);
  letter-spacing: var(--ecco-ls-wordmark);
  color: var(--ecco-text);
}
.ecco-wordmark__e {
  color: var(--ecco-ok);
}
.ecco-sr {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: 0;
}
.ecco-mono {
  font-family: var(--ecco-font-mono);
  font-size: 0.92em;
  letter-spacing: 0;
  overflow-wrap: anywhere;
}
.ecco-a-solar { --ecco-a: var(--ecco-solar); --ecco-a-ink: var(--ecco-solar-ink); --ecco-a-soft: var(--ecco-solar-soft); --ecco-a-line: var(--ecco-solar-line); --ecco-a-glow: var(--ecco-solar-glow); }
.ecco-a-battery { --ecco-a: var(--ecco-battery); --ecco-a-ink: var(--ecco-battery-ink); --ecco-a-soft: var(--ecco-battery-soft); --ecco-a-line: var(--ecco-battery-line); --ecco-a-glow: var(--ecco-battery-glow); }
.ecco-a-house { --ecco-a: var(--ecco-house); --ecco-a-ink: var(--ecco-house-ink); --ecco-a-soft: var(--ecco-house-soft); --ecco-a-line: var(--ecco-house-line); --ecco-a-glow: var(--ecco-house-glow); }
.ecco-a-import { --ecco-a: var(--ecco-import); --ecco-a-ink: var(--ecco-import-ink); --ecco-a-soft: var(--ecco-import-soft); --ecco-a-line: var(--ecco-import-line); --ecco-a-glow: var(--ecco-import-glow); }
.ecco-a-export { --ecco-a: var(--ecco-export); --ecco-a-ink: var(--ecco-export-ink); --ecco-a-soft: var(--ecco-export-soft); --ecco-a-line: var(--ecco-export-line); --ecco-a-glow: var(--ecco-export-glow); }
.ecco-a-gentle { --ecco-a: var(--ecco-gentle); --ecco-a-ink: var(--ecco-gentle-ink); --ecco-a-soft: var(--ecco-gentle-soft); --ecco-a-line: var(--ecco-gentle-line); --ecco-a-glow: var(--ecco-gentle-glow); }
.ecco-a-free { --ecco-a: var(--ecco-free); --ecco-a-ink: var(--ecco-free-ink); --ecco-a-soft: var(--ecco-free-soft); --ecco-a-line: var(--ecco-free-line); --ecco-a-glow: var(--ecco-free-glow); }
.ecco-a-dump { --ecco-a: var(--ecco-dump); --ecco-a-ink: var(--ecco-dump-ink); --ecco-a-soft: var(--ecco-dump-soft); --ecco-a-line: var(--ecco-dump-line); --ecco-a-glow: var(--ecco-dump-glow); }
.ecco-a-accent { --ecco-a: var(--ecco-accent); --ecco-a-ink: var(--ecco-accent-ink); --ecco-a-soft: var(--ecco-accent-soft); --ecco-a-line: var(--ecco-accent-line); --ecco-a-glow: var(--ecco-accent-glow); }
.ecco-t-ok { --ecco-a: var(--ecco-ok); --ecco-a-ink: var(--ecco-ok-ink); --ecco-a-soft: var(--ecco-ok-soft); --ecco-a-line: var(--ecco-ok-line); --ecco-a-glow: var(--ecco-ok-glow); }
.ecco-t-info { --ecco-a: var(--ecco-info); --ecco-a-ink: var(--ecco-info-ink); --ecco-a-soft: var(--ecco-info-soft); --ecco-a-line: var(--ecco-info-line); --ecco-a-glow: var(--ecco-info-glow); }
.ecco-t-warn { --ecco-a: var(--ecco-warn); --ecco-a-ink: var(--ecco-warn-ink); --ecco-a-soft: var(--ecco-warn-soft); --ecco-a-line: var(--ecco-warn-line); --ecco-a-glow: var(--ecco-warn-glow); }
.ecco-t-alert { --ecco-a: var(--ecco-alert); --ecco-a-ink: var(--ecco-alert-ink); --ecco-a-soft: var(--ecco-alert-soft); --ecco-a-line: var(--ecco-alert-line); --ecco-a-glow: var(--ecco-alert-glow); }
.ecco-t-neutral { --ecco-a: var(--ecco-neutral); --ecco-a-ink: var(--ecco-neutral-ink); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); --ecco-a-glow: var(--ecco-neutral-glow); }
.ecco-eyebrow {
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  line-height: var(--ecco-lh-snug);
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-title {
  margin: 0;
  font-size: var(--ecco-fs-xl);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-tight);
  line-height: var(--ecco-lh-tight);
  color: var(--ecco-text);
}
.ecco-title--sm {
  font-size: var(--ecco-fs-lg);
}
.ecco-subtitle {
  margin: 3px 0 0;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-text {
  margin: 0;
  font-size: var(--ecco-fs-base);
  line-height: var(--ecco-lh-loose);
  color: var(--ecco-text);
}
.ecco-caption {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  line-height: 1.35;
  color: var(--ecco-text-2);
}
.ecco-muted {
  color: var(--ecco-text-2);
}
.ecco-ink {
  color: var(--ecco-a-ink);
}
.ecco-num {
  font-variant-numeric: tabular-nums;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1;
}
.ecco-num--md {
  font-size: var(--ecco-fs-md);
}
.ecco-num--lg {
  font-size: var(--ecco-fs-2xl);
  letter-spacing: var(--ecco-ls-tight);
}
.ecco-num--display {
  font-size: var(--ecco-fs-display);
  letter-spacing: -0.03em;
}
.ecco-unit {
  margin-left: 0.2em;
  font-size: 0.48em;
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0;
  color: var(--ecco-text-2);
}
.ecco-stack {
  display: flex;
  flex-direction: column;
  gap: var(--ecco-gap, var(--ecco-s-3));
  min-width: 0;
}
.ecco-row {
  display: flex;
  align-items: center;
  gap: var(--ecco-gap, var(--ecco-s-3));
  min-width: 0;
}
.ecco-row--wrap {
  flex-wrap: wrap;
}
.ecco-row--between {
  justify-content: space-between;
}
.ecco-grow {
  flex: 1 1 0;
  min-width: 0;
}
.ecco-grid {
  display: grid;
  gap: var(--ecco-gap, var(--ecco-s-3));
  grid-template-columns: repeat(auto-fit, minmax(var(--ecco-min, 220px), 1fr));
}
.ecco-icon {
  flex: none;
  width: var(--ecco-icon);
  height: var(--ecco-icon);
  fill: none;
  stroke: currentColor;
  stroke-width: var(--ecco-stroke);
  stroke-linecap: round;
  stroke-linejoin: round;
}
.ecco-icon--sm {
  width: var(--ecco-icon-sm);
  height: var(--ecco-icon-sm);
}
.ecco-icon--lg {
  width: var(--ecco-icon-lg);
  height: var(--ecco-icon-lg);
}
.ecco-icon-badge {
  flex: none;
  display: grid;
  place-items: center;
  width: var(--ecco-badge);
  height: var(--ecco-badge);
  border-radius: 50%;
  color: var(--ecco-a-ink);
  background: var(--ecco-panel-2);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-icon-badge--lg {
  width: 48px;
  height: 48px;
}
.ecco-icon-badge--tint {
  background: var(--ecco-a-soft);
  box-shadow: inset 0 0 0 1px var(--ecco-a-line);
}
.ecco-icon-badge--glow {
  background: var(--ecco-a-soft);
  box-shadow: inset 0 0 0 1px var(--ecco-a-line), 0 0 16px -2px var(--ecco-a-glow);
}
.ecco-panel {
  position: relative;
  padding: var(--ecco-s-3);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-panel);
  box-shadow: var(--ecco-edge);
}
.ecco-panel--sub {
  border-radius: var(--ecco-r-sub);
}
.ecco-panel--raised {
  background: var(--ecco-panel-2);
  box-shadow: var(--ecco-edge), var(--ecco-shadow-raised);
}
.ecco-panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: 28px;
  padding: 0 var(--ecco-s-1) var(--ecco-s-2);
}
.ecco-glass {
  background: var(--ecco-glass);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-tile);
  -webkit-backdrop-filter: blur(var(--ecco-glass-blur));
  backdrop-filter: blur(var(--ecco-glass-blur));
}
.ecco-tiles {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
@container (min-width: 620px) {
  .ecco-tiles {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@container (min-width: 1000px) {
  .ecco-tiles {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.ecco-tile {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  min-height: 72px;
  padding: 10px 12px;
  text-align: left;
  color: inherit;
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-tile);
}
.ecco-tile__body {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.ecco-tile__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.25;
  color: var(--ecco-text-2);
}
.ecco-tile__value {
  font-size: 17px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text);
  overflow-wrap: anywhere;
}
.ecco-tile__value .ecco-unit {
  font-size: 0.72em;
}
.ecco-tile__sub {
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
}
.ecco-tile__chev {
  flex: none;
  width: 14px;
  height: 14px;
  fill: none;
  stroke: var(--ecco-text-3);
  stroke-width: 2.2;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.ecco-tile--bar {
  padding-left: 16px;
}
.ecco-tile--bar::before {
  content: "";
  position: absolute;
  left: 6px;
  top: 10px;
  bottom: 10px;
  width: 2px;
  border-radius: 2px;
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-tile--compact {
  min-height: 56px;
  padding: 8px 10px;
}
.ecco-tile--action {
  cursor: pointer;
  min-height: max(72px, var(--ecco-tap));
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease, transform var(--ecco-dur-fast) ease;
}
.ecco-tile--action:hover {
  background: var(--ecco-panel-2);
  border-color: var(--ecco-border-strong);
}
.ecco-tile--action:active {
  transform: translateY(1px);
}
.ecco-tile--tone {
  background: var(--ecco-a-soft);
  border-color: var(--ecco-a-line);
}
.ecco-hero {
  position: relative;
  isolation: isolate;
  display: grid;
  gap: var(--ecco-s-4);
  padding: clamp(14px, 4cqi, 24px);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-a-line);
  background:
    radial-gradient(120% 100% at 12% 0%, color-mix(in srgb, var(--ecco-a) var(--ecco-tint), transparent) 0%, transparent 62%),
    linear-gradient(160deg, var(--ecco-panel-2), var(--ecco-panel));
  box-shadow: var(--ecco-edge), 0 0 36px -14px var(--ecco-a-glow);
}
.ecco-hero[data-active]::after {
  content: "";
  position: absolute;
  inset: -1px;
  z-index: -1;
  border-radius: inherit;
  border: 1.5px solid var(--ecco-a);
  opacity: 0.42;
  filter: drop-shadow(0 0 6px var(--ecco-a-glow));
  pointer-events: none;
  animation: ecco-breathe var(--ecco-breathe) ease-in-out infinite;
  animation-delay: var(--ecco-phase, 0s);
}
.ecco-hero__head {
  display: flex;
  align-items: center;
  gap: var(--ecco-s-3);
  flex-wrap: wrap;
}
.ecco-hero__titles {
  flex: 1 1 180px;
  min-width: 0;
}
.ecco-hero__body {
  display: grid;
  gap: var(--ecco-s-4);
  align-items: center;
}
@container (min-width: 520px) {
  .ecco-hero__body {
    grid-template-columns: minmax(0, auto) minmax(0, 1fr);
    gap: var(--ecco-s-6);
  }
}
.ecco-hero__figure {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}
.ecco-hero__figure .ecco-num--display {
  text-shadow: 0 0 28px var(--ecco-a-glow);
}
.ecco-why {
  display: flex;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-3) var(--ecco-s-4);
  border-radius: var(--ecco-r-tile);
  border-left: 3px solid var(--ecco-a);
  background: var(--ecco-a-soft);
}
.ecco-why__icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-a-ink);
}
.ecco-why__text {
  margin: 0;
  font-size: var(--ecco-fs-base);
  line-height: var(--ecco-lh-loose);
}
.ecco-ring {
  position: relative;
  flex: none;
  width: var(--ecco-ring-size, 72px);
  height: var(--ecco-ring-size, 72px);
}
.ecco-ring--sm { --ecco-ring-size: 44px; }
.ecco-ring--lg { --ecco-ring-size: 120px; }
.ecco-ring--xl { --ecco-ring-size: 168px; }
.ecco-ring > svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
  transform: rotate(-90deg);
}
.ecco-ring__track {
  fill: none;
  stroke: var(--ecco-track);
  stroke-width: var(--ecco-ring-w, 5);
}
.ecco-ring__fill {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5);
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-p, 0) 100;
  filter: drop-shadow(0 0 4px var(--ecco-a-glow));
  transition: stroke-dasharray var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-ring__pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5);
  stroke-linecap: butt;
  stroke-dasharray: 0 var(--ecco-p, 0) max(0, calc(var(--ecco-pred, 0) - var(--ecco-p, 0))) 100;
  opacity: 0.38;
}
.ecco-ring__label {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  gap: 1px;
  text-align: center;
}
.ecco-ring__value {
  font-size: calc(var(--ecco-ring-size, 72px) * 0.25);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1;
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text);
}
.ecco-ring__cap {
  font-size: max(11px, calc(var(--ecco-ring-size, 72px) * 0.09));
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-ring--sm .ecco-ring__cap {
  display: none;
}
.ecco-ring--sm .ecco-ring__value {
  font-size: 12px;
}
.ecco-progress {
  position: relative;
  padding: 24px 0 28px;
}
.ecco-progress--bare {
  padding: 0;
}
.ecco-progress__bar {
  position: relative;
  height: var(--ecco-bar-h, 12px);
  overflow: hidden;
  border-radius: var(--ecco-r-bar);
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-progress--sm {
  --ecco-bar-h: 8px;
}
.ecco-progress--lg {
  --ecco-bar-h: 16px;
}
.ecco-progress__fill {
  position: absolute;
  inset: 0 auto 0 0;
  width: calc(var(--ecco-v, 0) * 1%);
  border-radius: inherit;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 70%, transparent), var(--ecco-a));
  box-shadow: 0 0 12px var(--ecco-a-glow);
  transition: width var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-progress__fill::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: linear-gradient(100deg, transparent 30%, rgba(255, 255, 255, 0.35) 50%, transparent 70%);
  background-size: 220% 100%;
  opacity: 0;
}
.ecco-progress[data-active] .ecco-progress__fill::after {
  opacity: 1;
  animation: ecco-sheen 3.2s linear infinite;
}
.ecco-progress__pred {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--ecco-v, 0) * 1%);
  width: calc((var(--ecco-pred, 0) - var(--ecco-v, 0)) * 1%);
  background: repeating-linear-gradient(135deg, var(--ecco-a-line) 0 4px, transparent 4px 8px);
}
.ecco-marker {
  position: absolute;
  left: calc(var(--ecco-at, 0) * 1%);
  width: 0;
}
.ecco-marker__label {
  position: absolute;
  left: 0;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-marker--start .ecco-marker__label { transform: translateX(-8px); }
.ecco-marker--end .ecco-marker__label { transform: translateX(calc(-100% + 8px)); }
.ecco-marker--target {
  top: 20px;
  height: calc(var(--ecco-bar-h, 12px) + 8px);
}
.ecco-marker--target::before {
  content: "";
  position: absolute;
  left: -1px;
  top: 0;
  bottom: 0;
  width: 3px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 8px var(--ecco-a-glow);
}
.ecco-marker--target .ecco-marker__label {
  bottom: calc(100% + 4px);
  color: var(--ecco-text);
}
.ecco-marker--pred {
  top: calc(24px + var(--ecco-bar-h, 12px) / 2);
}
.ecco-marker--pred::before {
  content: "";
  position: absolute;
  left: -7px;
  top: -7px;
  width: 14px;
  height: 14px;
  transform: rotate(45deg);
  border-radius: 3px;
  background: var(--ecco-bg-top);
  border: 2px solid var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a-glow);
}
.ecco-marker--pred .ecco-marker__label {
  top: calc(var(--ecco-bar-h, 12px) / 2 + 12px);
  color: var(--ecco-a-ink);
}
.ecco-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 30px;
  padding: 4px 14px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  line-height: 1.2;
  white-space: nowrap;
}
.ecco-pill__dot {
  position: relative;
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a);
}
.ecco-pill--live .ecco-pill__dot::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-pill--sm {
  min-height: 24px;
  padding: 2px 10px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.ecco-pill--solid {
  background: var(--ecco-a);
  border-color: transparent;
  color: var(--ecco-on-solid);
}
.ecco-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.ecco-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 28px;
  padding: 3px 12px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.25;
}
.ecco-chip--tone {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
}
.ecco-chip--btn {
  min-height: var(--ecco-tap);
  min-width: var(--ecco-tap);
  padding: 0 16px;
  cursor: pointer;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-chip--btn[aria-pressed="true"],
.ecco-chip--btn[aria-checked="true"] {
  border-color: var(--ecco-a);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
  box-shadow: 0 0 14px -4px var(--ecco-a-glow);
}
.ecco-tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--ecco-a-soft);
  border: 1px solid var(--ecco-a-line);
  color: var(--ecco-a-ink);
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.06em;
  line-height: 1.4;
  text-transform: uppercase;
  vertical-align: middle;
}
.ecco-value {
  display: inline-flex;
  align-items: baseline;
  gap: 0.15em;
  font-variant-numeric: tabular-nums;
}
.ecco-value[data-state="estimate"] .ecco-value__n {
  border-bottom: 2px dotted var(--ecco-text-2);
}
.ecco-value[data-state="estimate"] .ecco-value__n::before {
  content: "~";
  margin-right: 0.05em;
  color: var(--ecco-text-2);
}
.ecco-value[data-state="stale"] {
  opacity: 0.72;
  color: var(--ecco-state-stale);
}
.ecco-value[data-state="unknown"],
.ecco-value[data-state="unavailable"] {
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0;
}
.ecco-value[data-state="unknown"] {
  color: var(--ecco-state-unknown);
}
.ecco-value[data-state="unavailable"] {
  color: var(--ecco-state-unavailable);
}
.ecco-value[data-state="simulated"] {
  color: var(--ecco-state-simulated);
}
.ecco-value[data-state="simulated"] .ecco-value__n {
  border-bottom: 2px dashed var(--ecco-state-simulated);
}
.ecco-tag[data-state="estimate"] { --ecco-a-ink: var(--ecco-text-2); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); }
.ecco-tag[data-state="stale"] { --ecco-a-ink: var(--ecco-state-stale); --ecco-a-soft: var(--ecco-warn-soft); --ecco-a-line: var(--ecco-warn-line); }
.ecco-tag[data-state="unknown"] { --ecco-a-ink: var(--ecco-state-unknown); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); }
.ecco-tag[data-state="unavailable"] { --ecco-a-ink: var(--ecco-state-unavailable); --ecco-a-soft: var(--ecco-alert-soft); --ecco-a-line: var(--ecco-alert-line); }
.ecco-tag[data-state="simulated"] { --ecco-a-ink: var(--ecco-state-simulated); --ecco-a-soft: var(--ecco-gentle-soft); --ecco-a-line: var(--ecco-gentle-line); border-style: dashed; }
.ecco-timeline {
  display: grid;
  gap: 6px;
}
.ecco-timeline__axis {
  position: relative;
  height: 16px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text-2);
  font-variant-numeric: tabular-nums;
}
.ecco-timeline__tick {
  position: absolute;
  left: calc(var(--ecco-at, 0) * 1%);
  transform: translateX(-50%);
}
.ecco-timeline__tick--first { transform: none; }
.ecco-timeline__tick--last { transform: translateX(-100%); }
.ecco-timeline__lanes {
  position: relative;
  display: grid;
  gap: 10px;
}
.ecco-timeline__lane {
  display: grid;
  gap: 4px;
}
.ecco-timeline__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text-2);
}
.ecco-timeline__track {
  position: relative;
  height: 28px;
  border-radius: 9px;
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-hairline);
  background-image: linear-gradient(90deg, var(--ecco-hairline) 1px, transparent 1px);
  background-size: 25% 100%;
}
.ecco-timeline__seg {
  position: absolute;
  top: 3px;
  bottom: 3px;
  left: calc(var(--ecco-from, 0) * 1%);
  width: calc((var(--ecco-to, 0) - var(--ecco-from, 0)) * 1%);
  min-width: 6px;
  border-radius: 7px;
  border: 1px solid var(--ecco-a);
  background: linear-gradient(180deg, color-mix(in srgb, var(--ecco-a) 55%, transparent), color-mix(in srgb, var(--ecco-a) 30%, transparent));
  box-shadow: 0 0 12px -2px var(--ecco-a-glow);
}
.ecco-timeline__seg--planned {
  border-style: dashed;
  background: repeating-linear-gradient(135deg, var(--ecco-a-soft) 0 5px, transparent 5px 10px);
  box-shadow: none;
}
.ecco-timeline--now .ecco-timeline__track::after {
  content: "";
  position: absolute;
  top: -3px;
  bottom: -3px;
  left: calc(var(--ecco-now, 0) * 1%);
  width: 2px;
  margin-left: -1px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 10px var(--ecco-accent-glow);
  pointer-events: none;
}
.ecco-timeline--now .ecco-timeline__axis::after {
  content: "now";
  position: absolute;
  top: -1px;
  left: calc(var(--ecco-now, 0) * 1%);
  transform: translateX(-50%);
  padding: 1px 7px;
  border-radius: var(--ecco-r-chip);
  background: var(--ecco-text);
  color: var(--ecco-bg-mid);
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.06em;
  line-height: 1.3;
  text-transform: uppercase;
}
.ecco-steps {
  display: grid;
  margin: 0;
  padding: 0;
  list-style: none;
}
.ecco-step {
  position: relative;
  display: grid;
  grid-template-columns: 48px 14px minmax(0, 1fr) auto;
  column-gap: 10px;
  align-items: start;
  padding: 9px 0;
}
.ecco-step:not(:last-child)::before {
  content: "";
  position: absolute;
  left: calc(48px + 10px + 7px);
  top: 26px;
  bottom: -9px;
  width: 2px;
  margin-left: -1px;
  background: var(--ecco-border-strong);
}
.ecco-step__time {
  padding-top: 1px;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text-2);
}
.ecco-step__dot {
  position: relative;
  width: 14px;
  height: 14px;
  margin-top: 3px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a-glow);
}
.ecco-step--planned .ecco-step__dot {
  background: var(--ecco-bg-top);
  border: 2px dashed var(--ecco-a);
  box-shadow: none;
}
.ecco-step--now .ecco-step__dot::after {
  content: "";
  position: absolute;
  inset: -5px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-step__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-strong);
  line-height: 1.3;
}
.ecco-step__detail {
  margin-top: 2px;
  font-size: var(--ecco-fs-caption);
  line-height: 1.35;
  color: var(--ecco-text-2);
}
.ecco-step__est .ecco-unit,
.ecco-kv__v .ecco-unit,
.ecco-chip .ecco-unit {
  font-size: 0.85em;
}
.ecco-step__est {
  white-space: nowrap;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
  color: var(--ecco-a-ink);
}
.ecco-conf {
  display: inline-flex;
  align-items: flex-end;
  gap: 8px;
  min-height: 24px;
}
.ecco-conf__bars {
  display: inline-flex;
  align-items: flex-end;
  gap: 3px;
  height: 20px;
}
.ecco-conf__bars i {
  display: block;
  width: 5px;
  border-radius: 2px;
  background: var(--ecco-track);
}
.ecco-conf__bars i:nth-child(1) { height: 7px; }
.ecco-conf__bars i:nth-child(2) { height: 10px; }
.ecco-conf__bars i:nth-child(3) { height: 13px; }
.ecco-conf__bars i:nth-child(4) { height: 16px; }
.ecco-conf__bars i:nth-child(5) { height: 20px; }
.ecco-conf[data-n="1"] i:nth-child(-n + 1),
.ecco-conf[data-n="2"] i:nth-child(-n + 2),
.ecco-conf[data-n="3"] i:nth-child(-n + 3),
.ecco-conf[data-n="4"] i:nth-child(-n + 4),
.ecco-conf[data-n="5"] i:nth-child(-n + 5) {
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-conf[data-n="0"] i {
  background: transparent;
  border: 1px dashed var(--ecco-text-3);
}
.ecco-conf__label {
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  color: var(--ecco-text);
}
.ecco-conf[data-n="0"] .ecco-conf__label {
  color: var(--ecco-state-unknown);
}
.ecco-banner {
  position: relative;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  min-height: var(--ecco-tap);
  padding: 10px 14px;
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-text);
}
.ecco-banner__icon {
  position: relative;
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  color: var(--ecco-a-ink);
}
.ecco-banner__body {
  min-width: 0;
}
.ecco-banner__eyebrow {
  margin-bottom: 2px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
}
.ecco-banner__title {
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  line-height: 1.25;
  overflow-wrap: anywhere;
}
.ecco-banner__text {
  margin-top: 2px;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-banner__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--ecco-s-2);
  justify-content: flex-end;
}
@container (max-width: 520px) {
  .ecco-banner {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .ecco-banner__actions {
    grid-column: 1 / -1;
    justify-content: stretch;
  }
  .ecco-banner__actions > * {
    flex: 1 1 auto;
  }
}
.ecco-banner--calm {
  min-height: 40px;
  padding: 6px 12px;
  background: var(--ecco-tile);
  border-color: var(--ecco-border);
}
.ecco-banner--calm .ecco-banner__icon {
  width: 22px;
  height: 22px;
}
.ecco-banner--calm .ecco-banner__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-strong);
}
.ecco-banner--note {
  border-left-width: 4px;
  border-left-color: var(--ecco-a);
}
.ecco-banner--loud {
  padding: 14px 16px;
  border-width: 2px;
  border-color: var(--ecco-a);
  border-left-width: 8px;
  background:
    linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 24%, transparent), var(--ecco-a-soft) 70%),
    var(--ecco-panel);
  box-shadow: 0 0 0 1px var(--ecco-a-soft), 0 0 30px -6px var(--ecco-a-glow);
}
.ecco-banner--loud .ecco-banner__icon {
  width: 36px;
  height: 36px;
  background: var(--ecco-a);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 18px var(--ecco-a-glow);
}
.ecco-banner--loud .ecco-banner__icon::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 1.4s ease-out infinite;
  pointer-events: none;
}
.ecco-banner--loud .ecco-banner__title {
  font-size: var(--ecco-fs-lg);
}
.ecco-banner--loud .ecco-banner__text {
  font-size: var(--ecco-fs-base);
  color: var(--ecco-text);
}
.ecco-banner--sticky {
  position: sticky;
  top: 0;
  z-index: 5;
}
.ecco-emergency {
  display: grid;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-3) var(--ecco-s-4);
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-alert-line);
  background: var(--ecco-alert-soft);
}
@container (min-width: 520px) {
  .ecco-emergency {
    grid-template-columns: minmax(0, 1fr) minmax(220px, 280px);
    align-items: center;
  }
}
.ecco-emergency__why {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-btn {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-width: var(--ecco-tap);
  min-height: var(--ecco-tap);
  padding: 0 var(--ecco-s-5);
  border-radius: var(--ecco-r-tile);
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-panel-2);
  color: var(--ecco-text);
  font-size: 15px;
  font-weight: var(--ecco-fw-strong);
  line-height: 1.2;
  text-align: center;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease, box-shadow var(--ecco-dur) ease, transform var(--ecco-dur-fast) ease;
}
.ecco-btn:hover {
  border-color: var(--ecco-a-line);
  background: color-mix(in srgb, var(--ecco-a) 10%, var(--ecco-panel-2));
}
.ecco-btn:active {
  transform: translateY(1px);
}
.ecco-btn[disabled],
.ecco-btn[aria-disabled="true"] {
  opacity: 0.5;
  cursor: not-allowed;
  box-shadow: none;
  transform: none;
}
.ecco-btn--primary {
  border-color: transparent;
  background: var(--ecco-gradient-accent);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 20px -4px var(--ecco-accent-glow);
}
.ecco-btn--primary:hover {
  border-color: transparent;
  background: var(--ecco-gradient-accent);
  filter: brightness(1.08);
}
.ecco-btn--primary[disabled],
.ecco-btn--primary[aria-disabled="true"],
.ecco-btn--feature[disabled],
.ecco-btn--feature[aria-disabled="true"] {
  border: 1px dashed var(--ecco-border-strong);
  background: var(--ecco-tile);
  color: var(--ecco-text-2);
  opacity: 1;
  filter: none;
  box-shadow: none;
}
.ecco-btn--tonal {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
}
.ecco-btn--ghost {
  border-color: transparent;
  background: transparent;
  color: var(--ecco-a-ink);
}
.ecco-btn--danger {
  border-color: var(--ecco-alert-line);
  background: var(--ecco-alert-soft);
  color: var(--ecco-alert-ink);
}
.ecco-btn--lg {
  min-height: var(--ecco-tap-lg);
}
.ecco-btn--block {
  display: flex;
  width: 100%;
}
.ecco-btn--emergency {
  min-height: var(--ecco-tap-lg);
  width: 100%;
  border-color: var(--ecco-alert-solid);
  background: var(--ecco-alert-solid);
  color: var(--ecco-on-solid);
  font-size: 16px;
  font-weight: var(--ecco-fw-brand);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  box-shadow: 0 0 22px var(--ecco-alert-glow);
}
.ecco-btn--emergency:hover {
  border-color: var(--ecco-alert-solid);
  background: var(--ecco-alert-solid);
  filter: brightness(1.08);
}
.ecco-btn[aria-busy="true"] {
  cursor: progress;
  opacity: 0.8;
}
.ecco-seg {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  gap: 4px;
  padding: 4px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-seg__opt {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: var(--ecco-tap);
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ecco-text-2);
  font-size: 14px;
  font-weight: var(--ecco-fw-strong);
  cursor: pointer;
  transition: background var(--ecco-dur) ease, color var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-seg__opt:hover {
  color: var(--ecco-text);
}
.ecco-seg__opt[aria-checked="true"],
.ecco-seg__opt[aria-pressed="true"] {
  border-color: var(--ecco-a-line);
  background: var(--ecco-panel-2);
  color: var(--ecco-text);
  box-shadow: var(--ecco-edge), 0 0 14px -4px var(--ecco-a-glow);
}
.ecco-switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: var(--ecco-tap);
}
.ecco-switch {
  appearance: none;
  -webkit-appearance: none;
  position: relative;
  flex: none;
  width: 52px;
  height: 32px;
  padding: 0;
  border-radius: 16px;
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-track);
  cursor: pointer;
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-switch::before {
  content: "";
  position: absolute;
  inset: -6px -4px;
}
.ecco-switch::after {
  content: "";
  position: absolute;
  top: 3px;
  left: 3px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
  transition: transform var(--ecco-dur) var(--ecco-ease), background var(--ecco-dur) ease;
}
.ecco-switch[aria-checked="true"] {
  border-color: var(--ecco-a);
  background: color-mix(in srgb, var(--ecco-a) 55%, var(--ecco-track));
  box-shadow: 0 0 14px -3px var(--ecco-a-glow);
}
.ecco-switch[aria-checked="true"]::after {
  transform: translateX(20px);
}
.ecco-slider {
  --ecco-fill: 50%;
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: var(--ecco-tap);
  margin: 0;
  padding: 0;
  background: transparent;
  cursor: pointer;
}
.ecco-slider::-webkit-slider-runnable-track {
  height: 8px;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--ecco-a) var(--ecco-fill), var(--ecco-track) var(--ecco-fill));
}
.ecco-slider::-moz-range-track {
  height: 8px;
  border-radius: 4px;
  background: var(--ecco-track);
}
.ecco-slider::-moz-range-progress {
  height: 8px;
  border-radius: 4px;
  background: var(--ecco-a);
}
.ecco-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 28px;
  height: 28px;
  margin-top: -10px;
  border-radius: 50%;
  border: 3px solid var(--ecco-a);
  background: var(--ecco-bg-top);
  box-shadow: 0 0 14px var(--ecco-a-glow);
}
.ecco-slider::-moz-range-thumb {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 3px solid var(--ecco-a);
  background: var(--ecco-bg-top);
  box-shadow: 0 0 14px var(--ecco-a-glow);
}
.ecco-details {
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-panel);
}
.ecco-details > summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: var(--ecco-tap);
  padding: 10px 14px;
  list-style: none;
  cursor: pointer;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text);
}
.ecco-details > summary::-webkit-details-marker {
  display: none;
}
.ecco-details > summary .ecco-icon {
  transform: rotate(90deg);
  transition: transform var(--ecco-dur) ease;
}
.ecco-details[open] > summary .ecco-icon {
  transform: rotate(-90deg);
}
.ecco-details__body {
  padding: 0 14px 14px;
}
.ecco-kv {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  padding: 7px 0;
  border-bottom: 1px solid var(--ecco-hairline);
  font-size: var(--ecco-fs-sm);
}
.ecco-kv:last-child {
  border-bottom: 0;
}
.ecco-kv__k {
  min-width: 0;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-kv__v {
  flex: none;
  max-width: 60%;
  font-weight: var(--ecco-fw-strong);
  font-variant-numeric: tabular-nums;
  text-align: right;
  overflow-wrap: anywhere;
}
.ecco-flowline {
  position: relative;
  height: var(--ecco-flow-h, 26px);
}
.ecco-flow {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.ecco-flow__base {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 3;
  stroke-linecap: round;
  opacity: 0.29;
}
.ecco-flow__packets {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 3;
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-dash-on, 7) calc(15 - var(--ecco-dash-on, 7));
  opacity: 0.92;
  filter: drop-shadow(0 0 3px var(--ecco-a-glow));
  animation: ecco-dash var(--ecco-flow-dur, 1.4s) linear infinite;
}
.ecco-flowline[data-dir="rev"] .ecco-flow__packets {
  animation-direction: reverse;
}
.ecco-flowline--idle .ecco-flow__base {
  opacity: 0.12;
}
.ecco-flowline--idle .ecco-flow__packets {
  animation-play-state: paused;
  opacity: 0;
}
.ecco-flowline__arrow {
  position: absolute;
  top: 50%;
  right: -2px;
  width: 14px;
  height: 14px;
  margin-top: -7px;
  fill: var(--ecco-a);
  opacity: 0;
}
.ecco-flowline[data-dir="rev"] .ecco-flowline__arrow {
  right: auto;
  left: -2px;
  transform: scaleX(-1);
}
.ecco-node {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px 8px 8px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-glass);
  border: 1.4px solid var(--ecco-a);
  box-shadow: 0 0 12px -2px var(--ecco-a-glow);
  color: var(--ecco-text);
}
.ecco-node--idle {
  border-color: var(--ecco-a-line);
  box-shadow: none;
}
.ecco-split {
  display: flex;
  gap: 3px;
  height: 14px;
}
.ecco-split > span {
  flex: var(--ecco-share, 1) 1 0;
  min-width: 4px;
  border-radius: 4px;
  background: var(--ecco-a);
  box-shadow: 0 0 10px -2px var(--ecco-a-glow);
}
.ecco-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-text-2);
}
.ecco-legend li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.ecco-legend i {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  background: var(--ecco-a);
}
.ecco-skeleton {
  display: block;
  min-height: 1em;
  border-radius: 8px;
  background: linear-gradient(100deg, var(--ecco-tile) 30%, var(--ecco-panel-2) 50%, var(--ecco-tile) 70%);
  background-size: 220% 100%;
  animation: ecco-sheen 1.8s linear infinite;
}
:host([data-ecco-mode="geek"]) .ecco-tile,
[data-ecco-mode="geek"] .ecco-tile {
  min-height: 56px;
  padding: 8px 10px;
}
:host([data-ecco-mode="geek"]) .ecco-tile__value,
[data-ecco-mode="geek"] .ecco-tile__value {
  font-size: 15px;
}
:host([data-ecco-mode="geek"]) .ecco-kv,
[data-ecco-mode="geek"] .ecco-kv {
  padding: 4px 0;
  font-size: var(--ecco-fs-caption);
}
:host([data-ecco-mode="geek"]) .ecco-kv__k,
[data-ecco-mode="geek"] .ecco-kv__k {
  font-family: var(--ecco-font-mono);
}
:host([data-ecco-mode="geek"]) .ecco-hero,
[data-ecco-mode="geek"] .ecco-hero {
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-4);
}
@keyframes ecco-breathe {
  0%, 100% { opacity: 0.42; }
  50% { opacity: 1; }
}
@keyframes ecco-orb {
  0% { transform: scale(0.85); opacity: 0.7; }
  100% { transform: scale(1.8); opacity: 0; }
}
@keyframes ecco-dash {
  to { stroke-dashoffset: -30; }
}
@keyframes ecco-sheen {
  from { background-position: 120% 0; }
  to { background-position: -120% 0; }
}
@property --ecco-n {
  syntax: "<integer>";
  inherits: false;
  initial-value: 0;
}
.ecco-count {
  --ecco-n: 0;
  transition: --ecco-n var(--ecco-dur-slow) var(--ecco-ease);
  counter-reset: ecco-n var(--ecco-n);
}
.ecco-count::after {
  content: counter(ecco-n);
}
@media (prefers-reduced-motion: reduce) {
  .ecco-hero[data-active]::after,
  .ecco-pill--live .ecco-pill__dot::after,
  .ecco-step--now .ecco-step__dot::after,
  .ecco-banner--loud .ecco-banner__icon::after,
  .ecco-progress[data-active] .ecco-progress__fill::after,
  .ecco-skeleton,
  .ecco-flow__packets {
    animation: none;
  }
  .ecco-hero[data-active]::after { opacity: 0.8; }
  .ecco-pill--live .ecco-pill__dot::after,
  .ecco-step--now .ecco-step__dot::after,
  .ecco-banner--loud .ecco-banner__icon::after,
  .ecco-progress[data-active] .ecco-progress__fill::after { opacity: 0; }
  .ecco-flow__packets { stroke-dasharray: none; opacity: 0.55; }
  .ecco-flowline__arrow { opacity: 0.95; }
  .ecco-flowline--idle .ecco-flowline__arrow { opacity: 0.12; }
  .ecco-ring__fill,
  .ecco-progress__fill,
  .ecco-switch::after,
  .ecco-count {
    transition: none;
  }
}
:host([data-ecco-motion="off"]) .ecco-hero[data-active]::after,
:host([data-ecco-motion="off"]) .ecco-pill--live .ecco-pill__dot::after,
:host([data-ecco-motion="off"]) .ecco-step--now .ecco-step__dot::after,
:host([data-ecco-motion="off"]) .ecco-banner--loud .ecco-banner__icon::after,
:host([data-ecco-motion="off"]) .ecco-progress[data-active] .ecco-progress__fill::after,
:host([data-ecco-motion="off"]) .ecco-skeleton,
:host([data-ecco-motion="off"]) .ecco-flow__packets,
[data-ecco-motion="off"] .ecco-hero[data-active]::after,
[data-ecco-motion="off"] .ecco-pill--live .ecco-pill__dot::after,
[data-ecco-motion="off"] .ecco-step--now .ecco-step__dot::after,
[data-ecco-motion="off"] .ecco-banner--loud .ecco-banner__icon::after,
[data-ecco-motion="off"] .ecco-progress[data-active] .ecco-progress__fill::after,
[data-ecco-motion="off"] .ecco-skeleton,
[data-ecco-motion="off"] .ecco-flow__packets {
  animation: none;
}
:host([data-ecco-motion="off"]) .ecco-hero[data-active]::after,
[data-ecco-motion="off"] .ecco-hero[data-active]::after { opacity: 0.8; }
:host([data-ecco-motion="off"]) .ecco-pill--live .ecco-pill__dot::after,
:host([data-ecco-motion="off"]) .ecco-step--now .ecco-step__dot::after,
:host([data-ecco-motion="off"]) .ecco-banner--loud .ecco-banner__icon::after,
:host([data-ecco-motion="off"]) .ecco-progress[data-active] .ecco-progress__fill::after,
[data-ecco-motion="off"] .ecco-pill--live .ecco-pill__dot::after,
[data-ecco-motion="off"] .ecco-step--now .ecco-step__dot::after,
[data-ecco-motion="off"] .ecco-banner--loud .ecco-banner__icon::after,
[data-ecco-motion="off"] .ecco-progress[data-active] .ecco-progress__fill::after { opacity: 0; }
:host([data-ecco-motion="off"]) .ecco-flow__packets,
[data-ecco-motion="off"] .ecco-flow__packets { stroke-dasharray: none; opacity: 0.55; }
:host([data-ecco-motion="off"]) .ecco-flowline__arrow,
[data-ecco-motion="off"] .ecco-flowline__arrow { opacity: 0.95; }
:host([data-ecco-motion="off"]) .ecco-flowline--idle .ecco-flowline__arrow,
[data-ecco-motion="off"] .ecco-flowline--idle .ecco-flowline__arrow { opacity: 0.12; }
:host([data-ecco-motion="off"]) .ecco-ring__fill,
:host([data-ecco-motion="off"]) .ecco-progress__fill,
:host([data-ecco-motion="off"]) .ecco-switch::after,
:host([data-ecco-motion="off"]) .ecco-count,
[data-ecco-motion="off"] .ecco-ring__fill,
[data-ecco-motion="off"] .ecco-progress__fill,
[data-ecco-motion="off"] .ecco-switch::after,
[data-ecco-motion="off"] .ecco-count {
  transition: none;
}
.ecco-dock,
.ecco-scene-chrome {
  --ecco-text-2: var(--ecco-dock-text-2);
}
.ecco-dock {
  position: relative;
  container-type: inline-size;
  box-sizing: border-box;
  min-width: 0;
  padding: var(--ecco-s-4);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-dock-border);
  background: linear-gradient(165deg, var(--ecco-dock-fill-1), var(--ecco-dock-fill-2));
  -webkit-backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  box-shadow: var(--ecco-edge), 0 20px 44px -18px rgba(0, 0, 0, 0.65);
  color: var(--ecco-text);
}
.ecco-dock::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
  background: radial-gradient(110% 80% at 0% 0%, color-mix(in srgb, var(--ecco-a) var(--ecco-dock-tint), transparent) 0%, transparent 62%);
}
.ecco-dock::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
  background: linear-gradient(0deg, color-mix(in srgb, rgb(var(--ecco-scene-lamp)) var(--ecco-dock-leak), transparent) 0%, transparent 34%);
}
.ecco-dock > * {
  position: relative;
  z-index: 1;
}
.ecco-dock--live {
  border-color: var(--ecco-a-line);
  box-shadow: var(--ecco-edge), 0 20px 44px -18px rgba(0, 0, 0, 0.65), 0 0 40px -16px var(--ecco-a-glow);
}
.ecco-dock__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--ecco-s-3);
  margin-bottom: var(--ecco-s-3);
  min-width: 0;
}
.ecco-dock__titles {
  flex: 1 1 auto;
  min-width: 0;
}
.ecco-dock__title {
  margin: 0;
  font-size: 17px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.01em;
  line-height: 1.2;
}
.ecco-lip {
  position: relative;
  z-index: 3;
  margin-top: calc(var(--ecco-lip) * -1);
}
@container (max-width: 639px) {
  .ecco-lip {
    margin-top: calc(var(--ecco-lip-narrow) * -1);
  }
}
.ecco-strip {
  position: relative;
  container-type: inline-size;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) minmax(0, 330px);
  align-items: center;
  gap: 8px 18px;
  padding: 12px 14px;
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-a-line);
  background: linear-gradient(165deg, var(--ecco-panel-2), var(--ecco-panel)), var(--ecco-page);
  box-shadow: var(--ecco-edge), 0 0 40px -18px var(--ecco-a-glow);
  color: var(--ecco-text);
  font-family: var(--ecco-font);
}
.ecco-strip[data-surface="scene"] {
  background: linear-gradient(165deg, var(--ecco-strip-fill-1), var(--ecco-strip-fill-2));
  -webkit-backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
}
.ecco-strip--calm {
  grid-template-columns: auto minmax(0, 1fr);
  min-height: 64px;
  padding: 10px 14px;
}
.ecco-strip--loud {
  border-width: 2px;
  border-color: var(--ecco-a);
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 22%, var(--ecco-bg-mid)), var(--ecco-bg-mid) 70%);
  box-shadow: 0 0 0 1px var(--ecco-a-soft), 0 0 46px -10px var(--ecco-a-glow);
}
.ecco-strip--loud::before {
  content: "";
  position: absolute;
  left: -2px;
  top: -2px;
  bottom: -2px;
  width: 9px;
  border-radius: 20px 0 0 20px;
  background: var(--ecco-a);
  box-shadow: 0 0 22px var(--ecco-a-glow);
}
.ecco-strip__body {
  display: grid;
  gap: 3px;
  min-width: 0;
}
.ecco-strip__level {
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-a-ink);
  line-height: 1.2;
}
.ecco-strip__title {
  margin: 0;
  font-size: var(--ecco-fs-lg);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.015em;
  line-height: 1.2;
  overflow-wrap: anywhere;
}
.ecco-strip__text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-strip--loud .ecco-strip__title {
  font-size: 21px;
}
.ecco-strip--loud .ecco-strip__text {
  font-size: var(--ecco-fs-base);
  color: var(--ecco-text);
}
.ecco-strip__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}
.ecco-orb {
  position: relative;
  flex: none;
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  color: var(--ecco-on-solid);
  background: radial-gradient(circle at 34% 28%, color-mix(in srgb, var(--ecco-a) 55%, #ffffff) 0%, var(--ecco-a) 52%, color-mix(in srgb, var(--ecco-a) 62%, #000000) 100%);
  box-shadow: 0 0 0 4px var(--ecco-a-soft), 0 0 24px var(--ecco-a-glow);
}
.ecco-orb::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-strip--calm .ecco-orb::after {
  animation-duration: 4.2s;
}
.ecco-strip--loud .ecco-orb::after {
  animation-duration: 1.2s;
}
.ecco-strip .ecco-emergency {
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
  padding: 10px;
  border-radius: var(--ecco-r-sub);
  min-width: 0;
}
.ecco-emergency__label {
  margin: 0;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-alert-ink);
}
@container (max-width: 639px) {
  .ecco-strip,
  .ecco-strip--calm {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .ecco-strip .ecco-emergency,
  .ecco-strip__chips {
    grid-column: 1 / -1;
  }
}
.ecco-metric {
  position: relative;
  display: grid;
  gap: 3px;
  align-content: start;
  min-width: 0;
  padding: 10px 12px 10px 14px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-metric::before {
  content: "";
  position: absolute;
  left: 5px;
  top: 11px;
  bottom: 11px;
  width: 2px;
  border-radius: 2px;
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-metric__top {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 2px 8px;
  min-width: 0;
}
.ecco-metric__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.2;
  color: var(--ecco-text-2);
}
.ecco-kind {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.2;
  color: var(--ecco-text-2);
  font-style: italic;
}
.ecco-metric__value {
  font-size: 24px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.ecco-metric__value .ecco-unit {
  font-size: 0.6em;
}
.ecco-metric__sub {
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
}
.ecco-metric--lg .ecco-metric__value {
  font-size: clamp(30px, 7cqi, 44px);
  letter-spacing: -0.03em;
}
.ecco-metric--na .ecco-metric__value {
  font-size: clamp(20px, 6.2cqi, 30px);
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
  color: var(--ecco-state-unknown);
}
.ecco-metrics {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
@container (min-width: 440px) {
  .ecco-metrics--3 {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
.ecco-gauge {
  position: relative;
  flex: none;
  width: var(--ecco-gauge-size, 220px);
  height: var(--ecco-gauge-size, 220px);
}
.ecco-gauge > svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.ecco-gauge__track {
  fill: none;
  stroke: var(--ecco-track);
  stroke-width: 9;
  stroke-linecap: round;
}
.ecco-gauge__fill {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 9;
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-p, 0) 100;
  filter: drop-shadow(0 0 5px var(--ecco-a-glow));
  transition: stroke-dasharray var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-gauge__pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 9;
  stroke-linecap: butt;
  stroke-dasharray: 1.3 1.5;
  opacity: 0.85;
}
.ecco-gauge__tick {
  stroke: var(--ecco-text-3);
  stroke-width: 1.4;
  stroke-linecap: round;
  opacity: 0.7;
}
.ecco-gauge__tick[data-major] {
  stroke-width: 2.2;
  opacity: 1;
}
.ecco-gauge__tick[data-lit] {
  stroke: var(--ecco-a);
  opacity: 1;
}
.ecco-gauge__flag-line {
  stroke: var(--ecco-text);
  stroke-width: 2.6;
  stroke-linecap: round;
}
.ecco-gauge__flag-box {
  fill: var(--ecco-text);
}
.ecco-gauge__flag-text {
  fill: var(--ecco-on-solid);
  font-size: 12px;
  font-weight: var(--ecco-fw-num);
  text-anchor: middle;
  dominant-baseline: central;
}
.ecco-gauge__label {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  gap: 2px;
  text-align: center;
}
.ecco-gauge__value {
  font-size: calc(var(--ecco-gauge-size, 220px) * 0.26);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.03em;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-gauge__cap {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
}
.ecco-ring--target svg .tick {
  stroke: var(--ecco-text);
  stroke-width: 2.6;
  stroke-linecap: round;
}
.ecco-ring--target svg .pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5.5);
  stroke-dasharray: 1.3 1.5;
  opacity: 0.9;
}
.ecco-win {
  position: relative;
  padding: 26px 0 36px;
  --a: 8;
  --b: 92;
  --n: 36;
  --p: 56;
  --d: 92;
}
.ecco-win__track {
  position: relative;
  height: 14px;
  border-radius: 8px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-win__open {
  position: absolute;
  top: -4px;
  bottom: -4px;
  left: calc(var(--a) * 1%);
  width: calc((var(--b) - var(--a)) * 1%);
  border-radius: 11px;
  border: 1.5px dashed var(--ecco-gentle-line);
  pointer-events: none;
}
.ecco-win__done {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--a) * 1%);
  width: calc((var(--n) - var(--a)) * 1%);
  border-radius: 8px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-gentle) 55%, transparent), var(--ecco-gentle));
  box-shadow: 0 0 14px var(--ecco-gentle-glow);
}
.ecco-win__pred {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--n) * 1%);
  width: calc((var(--p) - var(--n)) * 1%);
  border-radius: 0 8px 8px 0;
  background: repeating-linear-gradient(135deg, var(--ecco-gentle-line) 0 4px, transparent 4px 8px);
}
.ecco-win__mk {
  position: absolute;
  top: 0;
  height: 14px;
  width: 0;
  left: calc(var(--at) * 1%);
}
.ecco-win__now::before {
  content: "";
  position: absolute;
  left: -1.5px;
  top: -8px;
  width: 3px;
  height: 30px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 10px var(--ecco-gentle-glow);
}
.ecco-win__est::before {
  content: "";
  position: absolute;
  left: -7px;
  top: 0;
  width: 14px;
  height: 14px;
  transform: rotate(45deg);
  border-radius: 3px;
  background: var(--ecco-bg-top);
  border: 2px solid var(--ecco-gentle);
  box-shadow: 0 0 10px var(--ecco-gentle-glow);
}
.ecco-win__dead::before {
  content: "";
  position: absolute;
  left: -1px;
  top: -10px;
  width: 2px;
  height: 34px;
  background: var(--ecco-text-2);
}
.ecco-win__dead::after {
  content: "";
  position: absolute;
  left: 1px;
  top: -10px;
  width: 12px;
  height: 9px;
  background: var(--ecco-text-2);
  clip-path: polygon(0 0, 100% 50%, 0 100%);
}
.ecco-win__lab {
  position: absolute;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-win__lab--above { bottom: calc(100% + 10px); }
.ecco-win__lab--below { top: calc(100% + 11px); }
.ecco-win__lab--r { transform: translateX(-100%); }
.ecco-win__lab--l { transform: none; }
.ecco-win__now .ecco-win__lab {
  bottom: calc(100% + 12px);
  padding: 3px 7px;
  border-radius: var(--ecco-r-chip);
  background: var(--ecco-border-strong);
  color: var(--ecco-text);
}
.ecco-win__est .ecco-win__lab { color: var(--ecco-gentle-ink); }
.ecco-win__dead .ecco-win__lab { color: var(--ecco-text-2); }
.ecco-win__edge {
  position: absolute;
  top: calc(100% + 11px);
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-win__ticks {
  position: absolute;
  left: 0;
  right: 0;
  top: 20px;
  height: 8px;
  pointer-events: none;
}
.ecco-win__ticks i {
  position: absolute;
  top: 0;
  width: 1px;
  height: 7px;
  background: var(--ecco-text-3);
  opacity: 0.8;
  left: calc(var(--at) * 1%);
}
.ecco-meter {
  display: grid;
  gap: 6px;
}
.ecco-meter__row {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 2px 12px;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-meter__row b {
  color: var(--ecco-text);
  font-size: var(--ecco-fs-lg);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-meter__bar {
  position: relative;
  height: 10px;
  border-radius: 6px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
  overflow: visible;
}
.ecco-meter__fill {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: calc(var(--ecco-v, 0) * 1%);
  max-width: 100%;
  border-radius: 6px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-import) 55%, transparent), var(--ecco-import));
}
.ecco-meter__limit {
  position: absolute;
  right: -1px;
  top: -5px;
  bottom: -5px;
  width: 3px;
  border-radius: 2px;
  background: var(--ecco-alert);
  box-shadow: 0 0 8px var(--ecco-alert-glow);
}
.ecco-protect {
  display: grid;
  gap: 0 28px;
  grid-template-columns: minmax(0, 1fr);
}
.ecco-protect__item {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr);
  gap: 10px;
  align-items: start;
  padding: 8px 0;
  border-bottom: 1px solid var(--ecco-hairline);
}
.ecco-protect__item:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}
.ecco-protect__item:first-child {
  padding-top: 0;
}
.ecco-protect__item .ecco-icon-badge {
  --ecco-badge: 30px;
}
.ecco-protect__text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-protect__text b {
  color: var(--ecco-text);
  font-weight: var(--ecco-fw-strong);
}
@container (min-width: 640px) {
  .ecco-protect {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ecco-protect__item {
    border-bottom: 0;
    padding: 0 0 8px;
  }
}
@container (min-width: 1000px) {
  .ecco-protect {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  .ecco-protect__item {
    padding: 0;
  }
}
.ecco-nav-tiles {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: minmax(0, 1fr);
}
@container (min-width: 480px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@container (min-width: 880px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.ecco-nav-tile {
  appearance: none;
  -webkit-appearance: none;
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) 14px;
  gap: 10px;
  align-items: center;
  min-height: 64px;
  padding: 10px 12px;
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  text-align: left;
  font: inherit;
  cursor: pointer;
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.ecco-nav-tile:hover {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
}
.ecco-nav-tile__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-num);
  line-height: 1.2;
}
.ecco-nav-tile__line {
  display: block;
  margin-top: 2px;
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-nav-tile > .ecco-icon:last-child {
  color: var(--ecco-text-2);
}
.ecco-master {
  padding: 0;
  overflow: hidden;
}
.ecco-master__head {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  grid-template-areas: "b t c" "b m c";
  column-gap: 12px;
  align-items: center;
  padding: 14px 14px 14px 16px;
  min-height: 76px;
}
.ecco-master__b { grid-area: b; }
.ecco-master__title {
  grid-area: t;
  align-self: end;
  margin: 0;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
  line-height: 1.2;
}
.ecco-master__main { grid-area: m; align-self: start; min-width: 0; }
.ecco-master__ctl { grid-area: c; display: flex; align-items: center; gap: var(--ecco-s-2); }
.ecco-master__headline {
  margin: 2px 0 0;
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.01em;
  line-height: 1.25;
}
.ecco-master__sub {
  margin: 2px 0 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-master__x {
  appearance: none;
  -webkit-appearance: none;
  display: grid;
  place-items: center;
  width: var(--ecco-tap);
  height: var(--ecco-tap);
  padding: 0;
  border-radius: var(--ecco-r-field);
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  cursor: pointer;
}
.ecco-master__x .ecco-icon {
  transition: transform var(--ecco-dur) ease;
  transform: rotate(90deg);
}
.ecco-master[data-open] .ecco-master__x .ecco-icon {
  transform: rotate(-90deg);
}
.ecco-master__body {
  display: grid;
  gap: var(--ecco-s-4);
  padding: 4px 16px 16px;
  border-top: 1px solid var(--ecco-hairline);
}
.ecco-master__body > :first-child {
  margin-top: var(--ecco-s-3);
}
@container (max-width: 639px) {
  .ecco-master__head {
    grid-template-areas: "b t c" "m m m";
    row-gap: var(--ecco-s-2);
  }
  .ecco-master__title { align-self: center; }
}
.ecco-field {
  display: grid;
  gap: 4px;
}
.ecco-field__row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}
.ecco-field__k {
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
}
.ecco-field__v {
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-field__v .ecco-unit {
  font-size: 0.8em;
}
.ecco-slider-wrap {
  position: relative;
}
.ecco-slider__mark {
  position: absolute;
  left: calc(var(--ecco-mark, 0) * 1%);
  top: 50%;
  width: 3px;
  height: 22px;
  margin-top: -11px;
  border-radius: 2px;
  background: var(--ecco-warn);
  box-shadow: 0 0 8px var(--ecco-warn-glow);
  pointer-events: none;
}
.ecco-bar {
  position: relative;
  height: 12px;
  border-radius: 6px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
  overflow: hidden;
}
.ecco-bar > i {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: calc(var(--v, 0) * 1%);
  border-radius: 6px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 55%, transparent), var(--ecco-a));
  box-shadow: 0 0 12px var(--ecco-a-glow);
}
.ecco-timebox {
  display: grid;
  gap: var(--ecco-s-2);
  padding: var(--ecco-s-3);
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-held {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-warn-soft);
  border: 1px solid var(--ecco-warn-line);
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-held > .ecco-icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-warn-ink);
}
.ecco-refuse {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-alert-soft);
  border: 1px solid var(--ecco-alert-line);
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-refuse > .ecco-icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-alert-ink);
}
.ecco-ctl {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.ecco-ctl > .ecco-btn {
  width: 100%;
  padding: 0 10px;
}
.ecco-ctl__note {
  grid-column: 1 / -1;
  margin: 0;
  font-size: var(--ecco-fs-caption);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-strat {
  display: grid;
  gap: var(--ecco-s-4);
  align-content: start;
}
.ecco-strat__date {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
}
.ecco-strat__h {
  margin: 2px 0 0;
  font-size: 21px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.02em;
  line-height: 1.2;
}
.ecco-strat__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
}
.ecco-advice-bar {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: var(--ecco-s-3);
  align-items: center;
  padding: 10px 14px;
  border-radius: var(--ecco-r-sub);
  background: color-mix(in srgb, var(--ecco-gentle) 12%, var(--ecco-dock-solid));
  border: 1px solid var(--ecco-gentle-line);
}
.ecco-advice-bar p {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-lanes .ecco-timeline__track {
  height: 26px;
}
.ecco-lane-empty {
  position: absolute;
  inset: 0;
  z-index: 0;
  display: flex;
  align-items: center;
  padding-left: 10px;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-text-2);
}
.ecco-sec {
  display: grid;
  gap: var(--ecco-s-2);
}
.ecco-sec__h {
  margin: 0;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-whylist {
  margin: 0;
  padding: 0 0 0 18px;
  display: grid;
  gap: 6px;
  font-size: var(--ecco-fs-sm);
  line-height: 1.45;
  color: var(--ecco-text-2);
}
.ecco-whylist b {
  color: var(--ecco-text);
  font-weight: var(--ecco-fw-strong);
}
.ecco-chart {
  display: grid;
  gap: var(--ecco-s-3);
}
.ecco-chart__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--ecco-s-3);
}
.ecco-chart__titles {
  flex: 1 1 200px;
  min-width: 0;
}
.ecco-nav {
  display: inline-flex;
  gap: var(--ecco-s-2);
}
.ecco-nav > .ecco-btn {
  min-width: var(--ecco-tap);
  padding: 0;
}
.ecco-periods {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 4px;
  padding: 4px;
  border-radius: var(--ecco-r-sub);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-periods .ecco-seg__opt {
  padding: 0 6px;
  font-size: var(--ecco-fs-sm);
  white-space: nowrap;
}
@container (min-width: 640px) {
  .ecco-periods {
    grid-auto-flow: column;
    grid-auto-columns: 1fr;
    grid-template-columns: none;
  }
}
.ecco-svgbox {
  position: relative;
  border-radius: var(--ecco-r-sub);
  background: linear-gradient(180deg, var(--ecco-tile), transparent);
  border: 1px solid var(--ecco-border);
  overflow: hidden;
}
.ecco-svgbox > svg {
  display: block;
  width: 100%;
  height: auto;
}
.ecco-live {
  display: flex;
  flex-wrap: wrap;
  gap: var(--ecco-s-2);
}
.ecco-livechip {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: var(--ecco-tap);
  padding: 4px 14px 4px 10px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-text);
  font: inherit;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-label);
  cursor: pointer;
}
.ecco-livechip i {
  flex: none;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a);
}
.ecco-livechip i[data-dash] {
  width: 14px;
  height: 0;
  border-radius: 2px;
  border-top: 2.5px dashed var(--ecco-a);
  background: none;
  box-shadow: none;
}
.ecco-livechip b {
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-livechip[aria-pressed="false"] {
  opacity: 0.55;
  background: transparent;
  border-style: dashed;
}
.ecco-ptip {
  position: absolute;
  z-index: 2;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-dock-fill-2);
  border: 1px solid var(--ecco-border-strong);
  box-shadow: var(--ecco-shadow-pop);
  font-size: var(--ecco-fs-caption);
  line-height: 1.5;
  color: var(--ecco-text);
  pointer-events: none;
}
.ecco-ptip div {
  display: flex;
  justify-content: space-between;
  gap: 14px;
}
.ecco-ptip b {
  font-variant-numeric: tabular-nums;
}
.ecco-ptip i {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
}
.ecco-ov-window {
  fill: var(--ecco-gentle-soft);
  stroke: var(--ecco-gentle-line);
  stroke-dasharray: 5 4;
}
.ecco-ov-rest {
  fill: var(--ecco-gentle-line);
  opacity: 0.55;
}
.ecco-ov-solar {
  fill: none;
  stroke: var(--ecco-solar);
  stroke-width: 2;
  stroke-dasharray: 4 5;
  opacity: 0.8;
}
.ecco-ov-soc {
  fill: none;
  stroke: var(--ecco-text);
  stroke-width: 2;
  stroke-dasharray: 7 5;
}
.ecco-ov-target {
  fill: var(--ecco-bg-top);
  stroke: var(--ecco-gentle);
  stroke-width: 2.5;
}
.ecco-btn--feature {
  border-color: transparent;
  background: var(--ecco-feature-fill);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 18px -6px var(--ecco-a-glow);
}
.ecco-btn--feature:hover {
  border-color: transparent;
  background: var(--ecco-feature-fill);
  filter: brightness(1.08);
}
.ecco-dock .ecco-btn[disabled],
.ecco-dock .ecco-btn[aria-disabled="true"] {
  color: var(--ecco-dock-text-2);
}
:host([data-ecco-density="wall"]) .ecco-metric__value,
[data-ecco-density="wall"] .ecco-metric__value {
  font-size: calc(32px * var(--ecco-wall-k));
}
:host([data-ecco-density="wall"]) .ecco-metric__label,
:host([data-ecco-density="wall"]) .ecco-metric__sub,
:host([data-ecco-density="wall"]) .ecco-kind,
[data-ecco-density="wall"] .ecco-metric__label,
[data-ecco-density="wall"] .ecco-metric__sub,
[data-ecco-density="wall"] .ecco-kind {
  font-size: 14px;
}
:host([data-ecco-perf="low"]) .ecco-dock,
:host([data-ecco-perf="low"]) .ecco-strip[data-surface="scene"],
:host([data-ecco-perf="low"]) .ecco-ptip,
[data-ecco-perf="low"] .ecco-dock,
[data-ecco-perf="low"] .ecco-strip[data-surface="scene"],
[data-ecco-perf="low"] .ecco-ptip {
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
  background: var(--ecco-dock-solid);
}
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .ecco-dock,
  .ecco-strip[data-surface="scene"],
  .ecco-ptip {
    background: var(--ecco-dock-solid);
  }
}
@media (prefers-reduced-transparency: reduce) {
  .ecco-dock,
  .ecco-strip[data-surface="scene"],
  .ecco-ptip {
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
    background: var(--ecco-dock-solid);
  }
}
@media (prefers-reduced-motion: reduce) {
  .ecco-orb::after { animation: none; opacity: 0; }
  .ecco-gauge__fill,
  .ecco-master__x .ecco-icon { transition: none; }
}
:host([data-ecco-motion="off"]) .ecco-orb::after,
[data-ecco-motion="off"] .ecco-orb::after { animation: none; opacity: 0; }
:host([data-ecco-motion="off"]) .ecco-gauge__fill,
:host([data-ecco-motion="off"]) .ecco-master__x .ecco-icon,
[data-ecco-motion="off"] .ecco-gauge__fill,
[data-ecco-motion="off"] .ecco-master__x .ecco-icon { transition: none; }
`;function Hi(t,e){return e.map(n=>n&&t?t[n]:void 0)}function Vi(t,e){if(!t||!e||t.length!==e.length)return!1;for(let n=0;n<t.length;n+=1)if(!Object.is(t[n],e[n]))return!1;return!0}var mt=class{constructor(e=[]){g(this,"ids");g(this,"last",null);this.ids=e}setIds(e){this.ids=e,this.last=null}update(e,n=[]){let o=[...Hi(e,this.ids),...n];return Vi(this.last,o)?!1:(this.last=o,!0)}reset(){this.last=null}};function go(t){return t==="low"||t==="full"?t:"auto"}function Gi(t){let e=[];t.reducedTransparency===!0&&e.push("reduced-transparency"),typeof t.deviceMemory=="number"&&Number.isFinite(t.deviceMemory)&&t.deviceMemory<=2&&e.push("device-memory"),typeof t.hardwareConcurrency=="number"&&Number.isFinite(t.hardwareConcurrency)&&t.hardwareConcurrency<=4&&e.push("hardware-threads");let n=t.frameMs;return n&&n.length>=2&&n.slice(0,2).every(o=>typeof o=="number"&&Number.isFinite(o)&&o>50)&&e.push("slow-frames"),e}function Bi(t,e={}){let n=go(t);return n==="low"||n==="full"?n:Gi(e).length?"low":"full"}var xe,ht=class{constructor(){Xn(this,xe,!1)}resolve(e,n={}){let o=go(e);return o!=="auto"?(Vt(this,xe,!1),o):(Bi("auto",n)==="low"&&Vt(this,xe,!0),Ht(this,xe)?"low":"full")}get isLow(){return Ht(this,xe)}};xe=new WeakMap;function bo(t){let e={};if(!t)return e;try{typeof t.matchMedia=="function"&&(e.reducedTransparency=!!t.matchMedia("(prefers-reduced-transparency: reduce)").matches)}catch{}let n=t.navigator;return n&&(typeof n.deviceMemory=="number"&&(e.deviceMemory=n.deviceMemory),typeof n.hardwareConcurrency=="number"&&(e.hardwareConcurrency=n.hardwareConcurrency)),e}var vo=t=>/^[\x20-\x7e]*$/.test(t);function Te(t,e=200){let n=String(t??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>e?`${n.slice(0,Math.max(0,e-3))}...`:n}var wo=600,Ki=56;function zi(t){return typeof t=="number"&&Number.isFinite(t)&&t>0&&t<wo}function ji(t,e){let n=typeof t=="number"&&Number.isFinite(t)&&t>0?t:null;if(n===null)return null;let o=typeof e=="number"&&Number.isFinite(e)&&e>0?e:null;return o!==null&&o>=wo?Math.max(n,o):n}function yo(t){let e=typeof t.clientWidth=="number"?t.clientWidth:null,n=t.ownerDocument?.defaultView??null,o=n!==null&&typeof n.innerWidth=="number"?n.innerWidth:null;return ji(e,o)}function Ke(t){return t.enabled!==!0||!zi(t.widthPx)?"plain":t.forced?"held":t.userOpen===!0?"open":"folded"}function ko(t,e){return e==="folded"?!0:e==="open"?!1:t}var _o=t=>`ecco-pfold-${t}-head`,xo=t=>`ecco-pfold-${t}-body`,Yi=t=>t!=="open",nn=t=>String(t).replace(/\s+/g," ").trim();function Eo(t,e,n,o,r){let a=n.mode==="folded",i=Yi(n.mode)?nn(n.status):"";return t`<div class="ecco-pfold" data-pfold=${n.id} data-pfold-mode=${n.mode}>
    <div class="ecco-pfold__head"><button type="button" class="ecco-pfold__btn" id=${_o(n.id)} aria-expanded=${a?"false":"true"} aria-controls=${xo(n.id)} aria-disabled=${n.mode==="held"?"true":"false"} data-pfold-toggle @click=${r}><span class="ecco-pfold__text"><span class="ecco-pfold__title">${nn(n.title)}</span><span class="ecco-pfold__hint">${nn(n.hint)}</span>${i===""?e:t`<span class="ecco-pfold__status" data-pfold-status title=${i}>${i}</span>`}</span><span class="ecco-pfold__chev" aria-hidden="true"></span></button></div>
    <div class="ecco-pfold__body" id=${xo(n.id)} role="region" aria-labelledby=${_o(n.id)} ?hidden=${a}>${a?e:o}</div></div>`}var So=`
.ecco-pfold { display: block; min-width: 0; }
.ecco-pfold__head { margin: 0; }
.ecco-pfold__btn { display: flex; align-items: center; gap: 12px; box-sizing: border-box; width: 100%; min-height: ${Ki}px; margin: 0; padding: 8px 14px; text-align: left; font: inherit; color: var(--ecco-text); background: var(--ecco-tile); border: 1px solid var(--ecco-border-strong); border-radius: var(--ecco-r-field); cursor: pointer; -webkit-tap-highlight-color: transparent; }
.ecco-pfold__btn:focus-visible { outline: 3px solid var(--ecco-focus); outline-offset: 2px; }
.ecco-pfold__btn[aria-disabled="true"] { cursor: default; }
.ecco-pfold__text { display: grid; gap: 2px; flex: 1 1 auto; min-width: 0; }
.ecco-pfold__title { font-size: 16px; font-weight: 600; line-height: 1.25; overflow-wrap: anywhere; }
.ecco-pfold__hint { font-size: 13px; line-height: 1.3; color: var(--ecco-text-2); overflow-wrap: anywhere; }
.ecco-pfold__status { display: block; min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; font-size: 13px; font-weight: 600; line-height: 1.3; color: var(--ecco-text); }
.ecco-pfold__chev { flex: none; width: 9px; height: 9px; margin: 0 4px 3px 0; border-right: 2px solid currentColor; border-bottom: 2px solid currentColor; transform: rotate(45deg); transition: transform 160ms ease; }
.ecco-pfold__btn[aria-expanded="true"] .ecco-pfold__chev { margin: 3px 4px 0 0; transform: rotate(-135deg); }
.ecco-pfold__btn[aria-disabled="true"] .ecco-pfold__chev { display: none; }
.ecco-pfold__body { margin-top: 12px; min-width: 0; }
.ecco-pfold__body[hidden] { display: none; }
@media (prefers-reduced-motion: reduce) { .ecco-pfold__chev { transition: none; } }
`;function Ro(t){return t==="scene"||t==="dock"?t:"flat"}function Xi(t){return t==="light"||t==="dark"?t:"auto"}function qi(t,e,n){if(Ro(n!==void 0?n:e?.surface)!=="flat")return"dark";let r=Xi(e?.theme!==void 0?e.theme:e?.ecco_theme);return r==="light"||r==="dark"?r:t?.themes?.darkMode===!1?"light":"dark"}function ze(t,e,n){n===null?t.getAttribute(e)!==null&&t.removeAttribute(e):t.getAttribute(e)!==n&&t.setAttribute(e,n)}function Ao(t,e,n,o){let r=Ro(o!==void 0?o:n?.surface),a=qi(e,n,r);return ze(t,"data-ecco-theme",a),ze(t,"data-surface",r),ze(t,"data-ecco-motion",n?.motion==="off"?"off":null),a}var Ji=1600;function Qi(t,e){return t===!0?"wall":t===!1?"normal":typeof e=="number"&&Number.isFinite(e)&&e>=Ji?"wall":"normal"}function Mo(t,e,n){if(e!==!0&&e!==!1&&t.getAttribute("data-surface")==="dock")return t.getAttribute("data-ecco-density")==="wall"?"wall":"normal";let o=Qi(e,n);return ze(t,"data-ecco-density",o==="wall"?"wall":null),o}function To(t,e){ze(t,"data-ecco-perf",e==="low"?"low":"full")}var Co={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},Oo=t=>(...e)=>({_$litDirective$:t,values:e}),gt=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,n,o){this._$Ct=e,this._$AM=n,this._$Ci=o}_$AS(e,n){return this.update(e,n)}update(e,n){return this.render(...n)}};var je=class extends gt{constructor(e){if(super(e),this.it=f,e.type!==Co.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(e){if(e===f||e==null)return this._t=void 0,this.it=e;if(e===re)return e;if(typeof e!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(e===this.it)return this._t;this.it=e;let n=[e];return n.raw=n,this._t={_$litType$:this.constructor.resultType,strings:n,values:[]}}};je.directiveName="unsafeHTML",je.resultType=1;var bt=Oo(je);var on={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",shield:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3z",shieldcheck:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",bolt:"M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",calendar:"M5 5.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1zM4 10h16M8 3.5v4M16 3.5v4",info:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5.5M12 7.6v.01",check:"M5 12.5l4.5 4.5L19 7.5",stop:"M8.3 3h7.4L21 8.3v7.4L15.7 21H8.3L3 15.7V8.3L8.3 3zM9.5 9.5h5v5h-5z",gauge:"M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",sparkle:"M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",chart:"M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",lock:"M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3M12 14.5v2.5",undo:"M9 6L4 11l5 5M4 11h9a6 6 0 0 1 6 6v1",bell:"M6 17v-6a6 6 0 0 1 12 0v6l1.5 2h-15L6 17zM10 21h4",eye:"M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",arrowin:"M12 4v12M7 11l5 5 5-5M5 20h14",arrowout:"M12 20V8M7 13l5-5 5 5M5 4h14",close:"M6 6l12 12M18 6L6 18",cloud:"M7.5 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.3 1.7 3.6 3.6 0 0 1-.6 7.26H7.5z",sliders:"M4 7h8M16 7h4M4 17h4M12 17h8M14 4.5v5M10 14.5v5",play:"M8 5.5v13l11-6.5L8 5.5z",pause:"M8.5 5.5v13M15.5 5.5v13",menu:"M4 7h16M4 12h16M4 17h16",plus:"M12 5v14M5 12h14",minus:"M5 12h14",back:"M19 12H6M11 6l-6 6 6 6"},vc=Object.freeze(Object.keys(on)),No=t=>typeof t=="string"&&Object.prototype.hasOwnProperty.call(on,t),Po=t=>`i-${t}`;function Io(t){let e=new Set,n="";for(let o of t){if(!No(o))throw new RangeError(`unknown icon name: ${String(o)}`);e.has(o)||(e.add(o),n+=`<symbol id="${Po(o)}" viewBox="0 0 24 24"><path d="${on[o]}"/></symbol>`)}return`<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">${n}</svg>`}function Do(t,e={}){if(!No(t))throw new RangeError(`unknown icon name: ${String(t)}`);return`<svg class="${["ecco-icon",e.size?`ecco-icon--${e.size}`:"",e.cls&&/^[A-Za-z0-9_ -]+$/.test(e.cls)?e.cls:""].filter(Boolean).join(" ")}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#${Po(t)}"/></svg>`}var Zi=[{from:/\bGrid ticks of the TOU slots\b/gi,to:"Grid tick of each time slot"},{from:/\b(?:the\s+)?lease is (?:active|open)\b/gi,to:"a charge session is open"},{from:/\blease ends\b/gi,to:"the charge ends"},{from:/\bregister 230\b/gi,to:"charge current"},{from:/\bdurable records?\b/gi,to:"saved inverter settings"},{from:/\bsnapshots?\b/gi,to:"saved inverter settings"},{from:/\bimport ceiling\b/gi,to:"house import limit"},{from:/\brecovery latch\b/gi,to:"recovery waiting to be cleared"},{from:/\bdead-?man\b/gi,to:"5-minute safety timer"},{from:/\bSHADOW\b/g,to:"advice only"}],ea=t=>t&&t.charAt(0).toUpperCase()+t.slice(1);function Xe(t){let e=String(t);for(let n of Zi)e=e.replace(n.from,(o,r,a)=>r===0||/[.!?:]\s*$/.test(a.slice(0,r))?ea(n.to):n.to);return e.replace(/(\d)[ \t]?%/g,"$1 %")}var H=(...t)=>t.join(""),ta=[H("Partial protection"," only"),H("can still"," be pressed"),H("firmware gate (a"," flash"),H("Fallback"," V1"),H("in ","V1"),H("Known","-Good"),H("OPEN THE SAFETY"," TAB"),H("Observe"," only"),H("Backup"," reserve"),H("failback"," shadow"),H("Stage"," A")];function na(t){let e=String(t),n=e.toLowerCase(),o=[];for(let r of ta)(r===H("Backup"," reserve")||r===H("failback"," shadow")?n.includes(r.toLowerCase()):e.includes(r))&&o.push(r);return o}var oa=["registers?","modbus","leases?","snapshots?","transactions?","watchdog","soc","pv","ct","f4","dead-?man","failback","v1","known-good","fallback","tou","write-enable","profile v2"],ra=["SHADOW","END","Force","Accept"],ia="sensor|binary_sensor|button|switch|input_boolean|input_number|input_select|input_text|input_datetime|input_button|script|automation|number|select|text|datetime|light|climate|weather|sun|person|update|event|time|date|counter|timer|scene|media_player|calendar|fan|cover|lock|siren|vacuum|water_heater",aa=new RegExp(`\\b(?:${ia})\\.[a-z0-9_]{3,}\\b`,"g"),sa=new RegExp(`\\b(?:${oa.join("|")})\\b`,"gi"),ca=new RegExp(`\\b(?:${ra.join("|")})\\b`,"g"),la=/\b(?:press|tap|click|hit|use|try|choose|select|run)\s+(?:END|Force|Accept|Start)\b|(?<!\b(?:not|never|cannot|can't|no room to|room to|nothing to)\s)\b(?:raise|increase|turn up)\s+(?:the\s+)?(?:current|limit|import limit|reserve)\b/gi;function Ye(t,e,n,o){n.lastIndex=0;for(let r of o.matchAll(n))t.push({rule:e,match:r[0]})}function qe(t){let e=String(t),n=[];vo(e)||n.push({rule:"not-ascii",match:e.replace(/[\x20-\x7e]/g,"")}),e.length>200&&n.push({rule:"too-long",match:`${e.length} characters`}),e.includes("!")&&n.push({rule:"exclamation",match:"!"}),Ye(n,"percent-spacing",/\d%/g,e),Ye(n,"forbidden-word",sa,e),Ye(n,"forbidden-word",ca,e),Ye(n,"entity-id",aa,e),e.includes("ecco_")&&n.push({rule:"ecco-substring",match:"ecco_"});for(let o of na(e))n.push({rule:"outdated-phrase",match:o});return Ye(n,"advises-action",la,e),n}var an={free_power:"Free Power",dump:"Dump to Grid"},R={armFreePower:"Arm Free Power",armDump:"Arm Dump to Grid",disarm:"Disarm",startNow:"Start now",endRestore:"End and restore settings",confirmTap:"Tap again to confirm.",cancel:"Cancel",cancelScheduled:"Cancel the scheduled session",armSchedule:"Arm schedule",now:"Now",later:"Later",startField:"Start",setByYou:"set by you",duration:"Duration",maxChargePower:"Max charge power",exportPower:"Export power",stopLevel:"Stop at battery level",scheduledPower:"Scheduled power",scheduledExportPower:"Scheduled export power",scheduledStopLevel:"Scheduled stop level",scheduledDuration:"Scheduled duration",armedTag:"Armed",scheduledTag:"Scheduled"};var ie={armedLine:"Armed. Ready to start.",startTwoSteps:"Start takes two steps: Arm, then Start now. The arm works once. The dongle checks again and can still refuse.",settingsSaved:"Your original settings are saved when it starts and put back when it ends.",scheduleFreePower:"Schedule a Free Power session. Home Assistant starts it at the time you set.",scheduleDump:"At the start time Home Assistant starts the export. The dongle checks the stop level and the cheap-rate slots again, and refuses a clash with Free Power or a charging slot.",scheduleLocked:"Fields are locked while this schedule is armed. Cancel it above to change them, then arm it again.",scheduleHelpersMissing:"Scheduling is not available.",settingsBack:"Settings go back when it is safe.",noEndLevel:"It runs until the timer ends; there is no stop at a battery level.",startsIn:"Starts in {t}.",timeLeft:"{t} left",noTimer:"--"},Lo={RECOVERY_LATCH:"a recovery is open",SKIP_TONIGHT:"Skip tonight is on",HOLD_BATTERY:"Hold battery is on",PREPARE_POWER_CUT:"Prepare for power cut is on",PROFILE_NOT_VALID:"there is no valid saved profile",SUPERVISION_NOT_STABLE:"the Home Assistant link is not steady yet",DEADMAN_SUSPECT:"the Home Assistant link is not steady",CT_UNTRUSTED:"the grid measurement is not trusted",OTHER_LEASE:"another operation is running"},$o=["PROFILE_MISMATCH"],vt="a start condition is not met",_t="the start conditions cannot be checked right now",sn="an override is on",Fo="the overrides cannot be read, so ECCO will not start an export",Wo={hold_battery:"Hold battery is on",skip_tonight:"Skip tonight is on",prepare_power_cut:"Prepare for power cut is on"},z={telemetryOff:"the dongle is not sending readings",telemetryUnreadable:"the dongle's readings cannot be read",configurationOff:"the inverter settings are not being read back",configurationUnreadable:"the inverter settings readback cannot be read",timeOff:"the clock is not trusted yet",timeUnreadable:"the clock check cannot be read",rtcRunning:"the inverter clock is being corrected",rtcUnreadable:"the clock correction state cannot be read",manualWriteRunning:"a manual inverter write is in progress",manualWriteUnreadable:"the manual write state cannot be read",gateClosed:"the start conditions are not met"},Uo={TIME_LEASES:"the clock is not trusted yet",TIME_SCHEDULES:"the Home Assistant clock is not trusted yet",TELEMETRY_OFFLINE:"the dongle is not sending readings",CONFIGURATION_OFFLINE:"the inverter settings are not being read back",TELEMETRY_STALE:"the last reading from the dongle is too old",RECOVERY_LATCH:"a recovery is open",FREE_POWER_ACTIVE:"Free Power is running or waiting to be put back",FREE_POWER_OPERATION:"Free Power is starting or being put back",FREE_POWER_SNAPSHOT:"Free Power is waiting to be put back",DUMP_ACTIVE:"Dump to Grid is running or waiting to be put back",DUMP_OPERATION:"Dump to Grid is starting or being put back",DUMP_SNAPSHOT:"Dump to Grid is waiting to be put back",MANUAL_WRITE:"a manual inverter write is in progress",OVERRIDE_ACTIVE:"Hold battery, Skip tonight or Prepare for power cut is on",OVERRIDE_UNREADABLE:"the overrides cannot be read",RESERVE_UNKNOWN:"your reserve cannot be read",RESERVE_INVALID:"your reserve cannot be read",REVISION_UNREADABLE:"the plan records cannot be read",IMPORT_CEILING_UNREADABLE:"the grid import limit cannot be read",IMPORT_CEILING_INVALID:"the grid import limit is not usable",IMPORT_UNREADABLE:"the grid import reading cannot be read",REQUEST_UNREADABLE:"the charge request cannot be read",IMPORT_HEADROOM:"there is not enough spare grid import room"},cn={unreadable:"the stop level cannot be read",belowReserve:"the stop level is below your reserve"},ln={gentle:"Gentle Charging holds the inverter.",gentleUnreadable:"ECCO cannot tell who holds the inverter. Nothing new will start."},xt={R_START_RECOVERY_REQUIRED:"Not started: a recovery is open. Clear it on the Geek dashboard first.",R_START_SKIP_TONIGHT:"Not started: Skip tonight is on.",R_START_OVERRIDE_ACTIVE:"Not started: Hold battery or Prepare for power cut is on.",R_START_PROFILE_NOT_VALID:"Not started: there is no valid saved profile. Review and save it on the Geek dashboard.",R_START_PROFILE_MISMATCH:"Not started: the inverter no longer matches the saved profile (Gentle only).",R_START_SUPERVISION_NOT_STABLE:"Not started: the Home Assistant link is not steady yet.",R_START_CT_UNTRUSTED:"Not started: the grid measurement is not trusted.",R_START_NO_HEADROOM:"Not started: there is not enough spare grid import room right now.",R_START_OTHER_LATCH:"Not started: another operation is waiting to be put back.",R_DUMP_START_CLOCK_MARGIN:"Not started: a cheap-rate charging slot starts within 5 minutes.",R_RAISE_NO_HEADROOM:"Held: not enough spare import room to raise the current safely. Nothing was changed.",R_F4_LATCHED:"Not changed: a recovery is open."},dn="Not started: refused, retry later. Tell the owner if it persists.",Ho="Start sent. Waiting for the dongle to answer.",Vo="No answer after 30 seconds. Check the state above before trying again.";var Je={stopLevel:"stop level reached",time:"time reached",you:"you ended it",safety:"stopped for safety"},F={nowSeg:"Start now or later",scheduleHeading:"Schedule",notReported:"not reported",heldBy:"Held",startOff:"Start is off: {why}.",armFirst:"Arm first, then Start now.",durationChips:"Common lengths",lastAnswer:"Last answer: {t}",scheduleNotArmed:"Not armed: {t}",scheduleArmed:"Schedule armed.",scheduleCancelled:"Schedule cancelled.",scheduleStarted:"Started.",scheduleGeneric:"Home Assistant did not carry this out. Nothing was changed.",scheduleFailed:"Failed to start. Nothing was changed.",noValue:"--",valueNotAvailable:"not available",scheduleStartsIn:"Starts in {t}",scheduleStarting:"Starting...",runningHeading:"Running",endedLine:"Last session ended: {why}."};var da="no reading available";function un(t,e,n,o,r){return{n:t,unit:e,state:n,reason:o,text:r,hasValue:n==="known"||n==="estimate"||n==="stale"}}var Go=(t,e)=>e?`${t} ${e}`:t;function ae(t,e=""){return un(t,e,"known","",Go(t,e))}function Qe(t,e={}){let n=Te(t,180)||da,o=e.dashes?"--":"Not available";return un(o,"",e.state==="unknown"?"unknown":"unavailable",n,`${o}: ${n}`)}function pn(t){return t.hasValue?un(t.n,t.unit,"estimate","",`about ${Go(t.n,t.unit)}`):t}var wt=t=>typeof t=="number"&&Number.isFinite(t);function Bo(t,e={}){if(!wt(t))return Qe(e.reason??"no power reading",e);let n=e.abs?Math.abs(t):t;if(Math.round(Math.abs(n))>=1e3){let r=(n/1e3).toFixed(1);return ae(r==="-0.0"?"0.0":r,"kW")}let o=Math.round(n);return ae(String(Object.is(o,-0)?0:o),"W")}function Ko(t,e={}){let n=e.min??0,o=e.max??100;if(!wt(t))return Qe(e.reason??"no percentage reading",e);if(t<n||t>o)return Qe(e.reason??"the reading is out of range",e);let r=e.digits??0,a=t.toFixed(r);return ae(a==="-0"||/^-0\.0+$/.test(a)?a.slice(1):a,"%")}function zo(t,e={}){if(!wt(t)||t<0)return Qe(e.reason??"no duration available",e);let n=Math.round(t);if(n<60)return ae(String(n),"min");let o=Math.floor(n/60),r=n%60;return ae(r===0?`${o} h`:`${o} h ${r} min`)}function jo(t,e={}){return!wt(t)||t<0?Qe(e.reason??"no price available",e):ae(`GBP ${t.toFixed(2)}`)}var fn=t=>t.hasValue?t.unit?`${t.n} ${t.unit}`:t.n:"--",j=t=>fn(Bo(t,{dashes:!0})),V=t=>fn(Ko(t,{dashes:!0})),pe=t=>fn(zo(t,{dashes:!0}));function A(t,e){return t.replace(/\{([a-z]+)\}/g,(n,o)=>{let r=e[o];return r==null||r===""?"--":r})}var we={busy:"the inverter is busy",deferred:"waiting for the inverter",interlock:"another operation holds the inverter",busyLine:"Waiting for the inverter (busy). ECCO retries by itself.",more:"and {n} more"};function yt(t){if(t.visual==="busy")return{reason:we.busy,extra:[we.busyLine]};if(t.visual==="deferred")return{reason:we.deferred,extra:[we.busyLine]};if(t.interlocked)return{reason:we.interlock,extra:t.interlockText?[t.interlockText]:[]};let[e,...n]=t.holdReasons,o=n.length?` (${A(we.more,{n:String(n.length)})})`:"";return{reason:`${e??we.deferred}${o}`,extra:n.length?[`${n.map(r=>r.charAt(0).toUpperCase()+r.slice(1)).join(". ")}.`]:[]}}var Yo=["lock","clock","calendar","alert","check","bolt","arrowout","undo","info","play","shield"],Z=t=>m`${bt(Do(t))}`,Xo=Fe`
  .ecco-panel-stack {
    display: grid;
    gap: var(--ecco-s-4);
  }
  .ecco-chips-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--ecco-s-2);
  }
  .ecco-panel-input {
    box-sizing: border-box;
    width: 100%;
    min-height: var(--ecco-tap);
    padding: 0 var(--ecco-s-3);
    border-radius: var(--ecco-r-field);
    border: 1px solid var(--ecco-border-strong);
    background: var(--ecco-tile);
    color: var(--ecco-text);
    font: inherit;
  }
  .ecco-panel-input:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
  .ecco-panel-note {
    margin: 0;
    font-size: var(--ecco-fs-sm);
    line-height: 1.4;
    color: var(--ecco-text-2);
  }
  /* the shared token --ecco-feature-fill resolves --ecco-a where the token is declared (the host), so a feature accent set lower down never reaches it:
     the enabled feature button is therefore filled here, from the accent of the card it is in (reported to the design owner) */
  .ecco-btn--feature:not([disabled]):not([aria-disabled="true"]),
  .ecco-btn--feature:not([disabled]):not([aria-disabled="true"]):hover {
    background: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
  }
  .ecco-panel-note--warn {
    color: var(--ecco-warn-ink);
  }
  .ecco-panel-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--ecco-s-2) var(--ecco-s-3);
  }
  .ecco-panel-row > .ecco-btn {
    flex: 1 1 160px;
  }
  .ecco-panel-banner {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    flex-wrap: wrap;
  }
  .ecco-panel-banner__text {
    flex: 1 1 200px;
    min-width: 0;
  }
  .ecco-panel-banner__line {
    margin: 0;
    font-weight: var(--ecco-fw-strong);
  }
`;function ua(t){let e=(t??"").trim();if(e===""||e==="unknown"||e==="unavailable")return null;let n=/^[A-Za-z]+/.exec(e)?.[0]?.toUpperCase()??"",o=Xe(e.replace(/^[A-Za-z ]+?\s*-\s*/,"").trim()),r=o!==""&&o!==e&&qe(o).length===0;switch(n){case"ARMED":return F.scheduleArmed;case"CANCELLED":return F.scheduleCancelled;case"STARTED":return F.scheduleStarted;case"REJECTED":case"BLOCKED":return r?A(F.scheduleNotArmed,{t:o}):F.scheduleGeneric;case"FAILED":return F.scheduleFailed;default:{let a=Xe(e);return qe(a).length===0&&/[a-z]/.test(a)?a:null}}}function qo(t){let e=t.mode==="now";return m`
    <div class="ecco-seg" role="radiogroup" aria-label=${F.nowSeg}>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-now" aria-checked=${e?"true":"false"} @click=${()=>t.setMode("now")}>${R.now}</button>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-later" aria-checked=${e?"false":"true"} @click=${()=>t.setMode("later")}>${R.later}</button>
    </div>
  `}var Jo=(t,e,n)=>n>e?Math.max(0,Math.min(100,(t-e)/(n-e)*100)):0,Qo=Jo;function Ce(t){let e=t.field,n=e.value!==null,o=t.format(e.value),r=n?Jo(e.value,e.min,e.max):0,a=e.key;return m`
    <div class="ecco-field" data-field=${a}>
      <div class="ecco-field__row">
        <span class="ecco-field__k">${t.label}${t.tag?m` <span class="ecco-kind">${t.tag}</span>`:f}</span>
        <span class="ecco-field__v" data-value>${o}</span>
      </div>
      <div class="ecco-slider-wrap">
        <input
          type="range"
          class="ecco-slider"
          style=${`--ecco-fill:${r.toFixed(1)}%`}
          min=${String(e.min)}
          max=${String(e.max)}
          step=${String(e.step)}
          .value=${String(n?e.value:e.min)}
          ?disabled=${e.disabled||!n}
          aria-label=${`${t.label}, ${o}`}
          @input=${i=>t.io.preview(a,Number(i.target.value))}
          @change=${i=>t.io.commit(a,Number(i.target.value))}
        />
        ${t.mark?m`<i class="ecco-slider__mark" style=${`--ecco-mark:${t.mark.pct.toFixed(1)}`} aria-hidden="true"></i>`:f}
      </div>
      ${t.mark?m`<p class="ecco-panel-note" data-mark>${t.mark.text}</p>`:t.note?m`<p class="ecco-panel-note" data-mark-note>${t.note}</p>`:f}
    </div>
  `}var pa=[30,60,120,180];function mn(t,e,n,o){let r=pa.filter(a=>a>=t.min&&a<=t.max&&Math.abs((a-t.min)/t.step-Math.round((a-t.min)/t.step))<1e-9);return m`
    <div class="ecco-field" data-field-chips=${t.key}>
      ${Ce({field:t,label:e,format:n,tag:R.setByYou,io:o})}
      ${r.length?m`<div class="ecco-chips-row" role="group" aria-label=${F.durationChips}>
            ${r.map(a=>m`<button type="button" class="ecco-chip ecco-chip--btn" data-minutes=${String(a)} aria-pressed=${t.value===a?"true":"false"} ?disabled=${t.disabled} @click=${()=>o.commit(t.key,a)}>${n(a)}</button>`)}
          </div>`:f}
    </div>
  `}function Zo(t){if(t.state!=="held")return f;let e=yt(t);return m`
    <div class="ecco-held" role="status" data-notice="held">
      ${Z("lock")}
      <div><p class="ecco-panel-banner__line">${F.heldBy}: ${e.reason}.</p>${e.extra.map(n=>m`<p class="ecco-panel-note">${n}</p>`)}</div>
    </div>
  `}function hn(t){let e=t.attempt;return e.phase==="refused"?m`<div class="ecco-refuse" role="status" data-notice="refused">${Z("alert")}<p class="ecco-panel-banner__line">${e.text}</p></div>`:e.phase==="waiting"?m`<p class="ecco-panel-note" role="status" data-notice="waiting">${Ho}</p>`:e.phase==="no_answer"?m`<p class="ecco-panel-note" role="status" data-notice="no-answer">${Vo}</p>`:f}function gn(t,e,n){let o=t.schedule;if(!o.banner)return f;let r=m`<button type="button" class="ecco-btn ecco-btn--tonal" data-act="cancel-schedule" aria-label=${R.cancelScheduled} @click=${()=>e.cancelSchedule()}>${R.cancel}</button>`;return t.state==="planned"?m`<div class="ecco-panel-row" data-notice="schedule">${r}</div>`:m`
    <div class="ecco-timebox" data-notice="schedule">
      <div class="ecco-panel-banner">
        ${Z("calendar")}
        <div class="ecco-panel-banner__text">
          <p class="ecco-panel-banner__line">${n(t)}</p>
          <p class="ecco-panel-note">${o.startsIn?A(F.scheduleStartsIn,{t:o.startsIn}):F.scheduleStarting}</p>
        </div>
        ${r}
      </div>
    </div>
  `}function bn(t,e,n){let o=!t.canStart&&t.startOffWhy&&(t.armed||t.interlocked||t.holdReasons.length>0)?A(F.startOff,{why:t.startOffWhy}):null;return m`
    <div class="ecco-panel-stack">
      ${t.armed?m`<p class="ecco-panel-note" data-armed>${ie.armedLine}</p>`:f}
      <div class="ecco-panel-row">
        <button type="button" class="ecco-btn ecco-btn--tonal" data-act="arm" ?disabled=${!t.canArm} aria-pressed=${t.armed?"true":"false"} @click=${()=>e.arm()}>${t.armed?R.disarm:n.arm}</button>
        <button type="button" class="ecco-btn ecco-btn--feature" data-act="start" ?disabled=${!t.canStart} @click=${()=>e.start()}>${Z("play")}${R.startNow}</button>
      </div>
      ${o?m`<p class="ecco-panel-note" data-start-off>${o}</p>`:f}
      <p class="ecco-panel-note">${ie.startTwoSteps}</p>
    </div>
  `}function er(t,e){return t.state!=="running"?f:m`
    <div class="ecco-panel-stack" data-section="end">
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="end" ?disabled=${!t.canEnd} aria-live="polite" @click=${()=>e.tapEnd()}>
        ${Z("undo")}${e.confirming?R.confirmTap:R.endRestore}
      </button>
      <p class="ecco-panel-note">${ie.settingsBack}</p>
    </div>
  `}function fa(t){let e=ua(t.schedule.lastResult);return e?m`<p class="ecco-panel-note ${t.schedule.rejected||t.schedule.blocked?"ecco-panel-note--warn":""}" role="status" data-result>${A(F.lastAnswer,{t:e})}</p>`:f}function tr(t,e,n){let o=t.schedule;return m`
    <div class="ecco-panel-stack" data-panel="later">
      <p class="ecco-panel-note">${n.blurb}</p>
      <div class="ecco-field">
        <label class="ecco-field__k" for="ecco-schedule-start">${R.startField}</label>
        <input
          id="ecco-schedule-start"
          type="datetime-local"
          class="ecco-panel-input"
          data-field="schedule_start"
          .value=${o.datetimeLocal}
          min=${o.minDatetimeLocal}
          ?disabled=${o.locked}
          @change=${r=>e.setScheduleStart(r.target.value)}
        />
      </div>
      ${n.fields}
      ${o.helpersAvailable?f:m`<p class="ecco-panel-note" data-notice="no-helpers">${ie.scheduleHelpersMissing}</p>`}
      ${fa(t)}
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="arm-schedule" ?disabled=${o.locked||!o.canArm} @click=${()=>e.armSchedule()}>${Z("calendar")}${R.armSchedule}</button>
      ${o.locked?m`<p class="ecco-panel-note">${ie.scheduleLocked}</p>`:f}
    </div>
  `}var I="ecco-exporting-card",ma=["active","operation_in_progress","snapshot_valid","status","ends_at","battery_soc","write_enable","export_power","stop_soc","duration","start","end_restore"],nr=t=>typeof t=="string"&&/^[a-z_]+\.[a-z0-9_]+$/.test(t);function or(t){if(typeof t!="object"||t===null||Array.isArray(t))throw new Error(`${I}: invalid configuration`);let e=t,n=e.dump_to_grid;if(typeof n!="object"||n===null||Array.isArray(n))throw new Error(`${I}: \`dump_to_grid:\` entity mapping is required`);let o=n;for(let l of ma)if(!nr(o[l]))throw new Error(`${I}: dump_to_grid.${String(l)} must be an entity id`);if(o.guarded_start!==void 0&&o.guarded_start!==""&&!(typeof o.guarded_start=="string"&&/^script\.[a-z0-9_]+$/.test(o.guarded_start)))throw new Error(`${I}: dump_to_grid.guarded_start must be a script id`);let r=e.sources;if(r!==void 0&&(typeof r!="object"||r===null||Array.isArray(r)))throw new Error(`${I}: sources must be a mapping`);for(let[l,u]of Object.entries(r??{}))if(u!==void 0&&!nr(u))throw new Error(`${I}: sources.${l} must be an entity id`);let a=e.surface;if(a!==void 0&&a!=="flat"&&a!=="dock"&&a!=="scene")throw new Error(`${I}: surface must be flat, dock or scene`);let i=e.open;if(i!==void 0&&i!=="auto"&&typeof i!="boolean")throw new Error(`${I}: open must be auto, true or false`);let c=e.phone_fold;if(c!==void 0&&typeof c!="boolean")throw new Error(`${I}: phone_fold must be true or false`);let s=e.device;if(s!==void 0&&!(typeof s=="string"&&/^[a-z][a-z0-9_]*$/.test(s)))throw new Error(`${I}: device must be lower case words joined by underscores`);return{...e,type:String(e.type??`custom:${I}`)}}function rr(t){let e=t.sources??{};return{...e.telemetry_online?{telemetry_online:e.telemetry_online}:{},...e.configuration_online?{configuration_online:e.configuration_online}:{},...e.time_trusted?{time_trusted:e.time_trusted}:{},...e.rtc_correction?{rtc_correction:e.rtc_correction}:{},...e.manual_write?{manual_write:e.manual_write}:{},...e.start_gate?{start_gate:e.start_gate}:{}}}function ir(t,e){let n=new Set(e),o=r=>{if(typeof r=="string")n.add(r);else if(typeof r=="object"&&r!==null)for(let a of Object.values(r))o(a)};return o(t.dump_to_grid),o(t.free_power),o(t.gentle),o(t.sources),[...n].filter(r=>/^[a-z_]+\.[a-z0-9_]+$/.test(r))}var ar={type:`custom:${I}`,surface:"flat",dump_to_grid:{active:"binary_sensor.dump_to_grid_active",operation_in_progress:"binary_sensor.dump_to_grid_operation_in_progress",snapshot_valid:"binary_sensor.dump_to_grid_snapshot_valid",status:"sensor.dump_to_grid_status",ends_at:"sensor.dump_to_grid_ends_at",battery_soc:"sensor.ecco_battery_soc",write_enable:"switch.dump_to_grid_write_enable",export_power:"number.dump_to_grid_export_power",stop_soc:"number.dump_to_grid_stop_soc",duration:"number.dump_to_grid_duration",start:"button.start_dump_to_grid_now",end_restore:"button.end_dump_to_grid_restore_now",guarded_start:"script.ecco_dump_to_grid_start_guarded"}};function P(t){if(t==null||t==="unknown"||t==="unavailable"||t==="")return null;let e=Number(t);return Number.isFinite(e)?e:null}function G(t){return t==null||t==="unknown"||t==="unavailable"||t===""?null:t==="on"}var kt={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function sr(t){return/^script\.[a-z0-9_]+$/.test(t)?{domain:"script",service:"turn_on",data:{entity_id:t}}:null}function vn(t){return t.armed===!0?"armed":"hidden"}function cr(t){return!!t&&/^REJECTED/i.test(t.trim())}function lr(t){return!!t&&/^BLOCKED/i.test(t.trim())}function dr(t){return t===!0}function ur(t,e){return t==="ready"&&e==="armed"?"scheduled":t}function pr(t){return{domain:"input_boolean",service:"turn_on",data:{entity_id:t}}}function fr(t){return{domain:"script",service:"turn_on",data:{entity_id:t}}}function mr(t,e){return{domain:"input_datetime",service:"set_datetime",data:{entity_id:t,datetime:e}}}function hr(t,e){return{domain:"input_number",service:"set_value",data:{entity_id:t,value:e}}}function gr(t,e){return e===null||!Number.isFinite(e)||e<=0?t:Math.min(t,e)}var ha=3e4,ga=1440,ba=10,va=90,_n=(t,e,n)=>({domain:t,service:e,data:n});function br(t,e){return _n("switch",e?"turn_off":"turn_on",{entity_id:t})}function vr(t){return _n("button","press",{entity_id:t})}function Et(t,e){return _n("number","set_value",{entity_id:t,value:e})}function St(t,e){if(t==="free_power")return e.free_power?vr(e.free_power.start):null;let n=e.dump_to_grid?.guarded_start;return typeof n=="string"&&n!==""?sr(n):null}function _r(t,e){let n=t==="free_power"?e.free_power?.end_restore:e.dump_to_grid?.end_restore;return n?vr(n):null}var xr=t=>pr(t),wr=t=>fr(t),yr=(t,e)=>mr(t,e),Rt=(t,e)=>hr(t,e);function ee(t,e){return typeof e!="number"||!Number.isFinite(e)||!Number.isInteger(e)?!1:t==="power"?e>=0&&e<=ha:t==="duration"?e>=1&&e<=ga:e>=ba&&e<=va}var fe=(t,e)=>{let n=Object.keys(t);return n.length===e.length&&e.every(o=>n.includes(o))},T=(t,e,n)=>typeof t=="string"&&typeof e=="string"&&e!==""&&t===e&&t.startsWith(n+"."),_a=/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/;function kr(t,e){if(typeof t!="object"||t===null||Array.isArray(t))return!1;let n=t;if(!fe(n,["domain","service","data"])||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let o=n.data,r=e.free_power,a=e.dump_to_grid,i=e.schedule,c=a?.schedule;switch(`${String(n.domain)}.${String(n.service)}`){case"switch.turn_on":case"switch.turn_off":return fe(o,["entity_id"])&&(T(o.entity_id,r?.write_enable,"switch")||T(o.entity_id,a?.write_enable,"switch"));case"button.press":{if(!fe(o,["entity_id"]))return!1;let l=o.entity_id;return T(l,r?.start,"button")||T(l,r?.end_restore,"button")||T(l,a?.end_restore,"button")}case"script.turn_on":{if(!fe(o,["entity_id"]))return!1;let l=o.entity_id,u=a?.guarded_start;return typeof u=="string"&&/^script\.[a-z0-9_]+$/.test(u)&&T(l,u,"script")||T(l,i?.cancel,"script")||T(l,c?.cancel,"script")}case"number.set_value":{if(!fe(o,["entity_id","value"]))return!1;let l=o.entity_id,u=o.value;return T(l,r?.max_charge_power,"number")&&ee("power",u)||T(l,r?.duration,"number")&&ee("duration",u)||T(l,a?.export_power,"number")&&ee("power",u)||T(l,a?.stop_soc,"number")&&ee("stop_soc",u)||T(l,a?.duration,"number")&&ee("duration",u)}case"input_boolean.turn_on":return fe(o,["entity_id"])&&(T(o.entity_id,i?.armed,"input_boolean")||T(o.entity_id,c?.armed,"input_boolean"));case"input_datetime.set_datetime":{if(!fe(o,["entity_id","datetime"]))return!1;let l=o.datetime;return typeof l=="string"&&_a.test(l)&&(T(o.entity_id,i?.start,"input_datetime")||T(o.entity_id,c?.start,"input_datetime"))}case"input_number.set_value":{if(!fe(o,["entity_id","value"]))return!1;let l=o.entity_id,u=o.value;return T(l,i?.power,"input_number")&&ee("power",u)||T(l,i?.duration,"input_number")&&ee("duration",u)||T(l,c?.power,"input_number")&&ee("power",u)||T(l,c?.stop_soc,"input_number")&&ee("stop_soc",u)||T(l,c?.duration,"input_number")&&ee("duration",u)}default:return!1}}var Er={now:()=>Date.now(),setTimeout:(t,e)=>globalThis.setTimeout(t,e),clearTimeout:t=>globalThis.clearTimeout(t)},Sr=4e3,xn=class{constructor(e=Sr,n=Er){g(this,"timeoutMs");g(this,"sched");g(this,"armedAt",null);g(this,"timer");g(this,"lastState");g(this,"onChange");this.timeoutMs=e,this.sched=n}get confirming(){return this.armedAt!==null&&this.sched.now()-this.armedAt<=this.timeoutMs}press(){return this.confirming?(this.reset(!1),"confirmed"):(this.clearTimer(),this.armedAt=this.sched.now(),this.timer=this.sched.setTimeout(()=>{this.timer=void 0,this.armedAt=null,this.onChange?.()},this.timeoutMs),"armed")}reset(e=!0){let n=this.armedAt!==null;this.clearTimer(),this.armedAt=null,n&&e&&this.onChange?.()}observe(e){this.lastState!==void 0&&this.lastState!==e&&this.armedAt!==null&&this.reset(!0),this.lastState=e}dispose(){this.clearTimer(),this.armedAt=null,this.onChange=void 0}clearTimer(){this.timer!==void 0&&this.sched.clearTimeout(this.timer),this.timer=void 0}};function Rr(t=Sr,e=Er){return new xn(t,e)}var xa=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|ACCEPT REFUSED|Recovery Arm first|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,wa=/DEFERRED/i,ya=/^(RESTORING|STARTING)/i;function At(t){let{active:e,armed:n,operationInProgress:o,snapshotValid:r,statusText:a}=t;return e===null||n===null||o===null||r===null?"unavailable":a&&xa.test(a)?"recovery_attention":a&&wa.test(a)?"deferred":a&&ya.test(a)?"busy":e?"active":o?"busy":r?"deferred":n?"armed":"ready"}function Ar(t){return t==="armed"}function Mr(t){return t!=="busy"&&t!=="unavailable"}function Tr(t){return t==="ready"||t==="armed"}function Cr(t,e){return t==="ready"&&e===!0?"scheduled":t}var ka=/target (\d+)\s*W export/i,Ea=/Stop SOC (\d+)\s*%/i;function Or(t,e){if(t!==null&&Number.isFinite(t))return t;let n=e?ka.exec(e):null;return n?Number(n[1]):null}function Nr(t,e){if(t!==null&&Number.isFinite(t))return t;let n=e?Ea.exec(e):null;return n?Number(n[1]):null}var Sa=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,Ra=/DEFERRED/i,Aa=/^(RESTORING|STARTING|ACTIVATION VERIFY)/i;function Mt(t){let{active:e,armed:n,operationInProgress:o,statusText:r}=t;return e===null||n===null||o===null?"unavailable":r&&Sa.test(r)?"recovery_attention":r&&Ra.test(r)?"deferred":r&&Aa.test(r)?"busy":e?"active":o?"busy":n?"armed":"ready"}function Pr(t){return t==="armed"}function Ir(t){return t!=="busy"&&t!=="unavailable"}function Dr(t){return t==="ready"||t==="armed"}function y(t,e){if(e)return t[e]?.state}function Ze(t,e){if(typeof t=="number"&&Number.isFinite(t))return t;if(typeof t=="string"){let n=P(t);if(n!==null)return n}return e}function wn(t,e){return{active:G(y(e,t.active)),armed:G(y(e,t.write_enable)),operationInProgress:G(y(e,t.operation_in_progress)),statusText:y(e,t.status)}}function yn(t,e){return{active:G(y(e,t.active)),armed:G(y(e,t.write_enable)),operationInProgress:G(y(e,t.operation_in_progress)),snapshotValid:G(y(e,t.snapshot_valid)),statusText:y(e,t.status)}}function Ma(t,e,n){return t==="free_power"?e.free_power?Mt(wn(e.free_power,n)):null:e.dump_to_grid?At(yn(e.dump_to_grid,n)):null}function $r(t,e,n){return Ma(t==="free_power"?"dump":"free_power",e,n)}function Fr(t,e){if(!t||!t.active&&!t.snapshot_valid&&!t.operation_in_progress)return null;let n=o=>o?G(y(e,o)):!1;return{active:n(t.active),snapshotValid:n(t.snapshot_valid),operationInProgress:n(t.operation_in_progress)}}var Lr=(t,e)=>G(y(t,e)),Ta={[["STOP","SOC","UNREADABLE"].join("_")]:cn.unreadable,[["STOP","SOC","BELOW","RESERVE"].join("_")]:cn.belowReserve},Ca=t=>Uo[t]??Ta[t]??vt;function Wr(t,e){let n=[],o=a=>{n.includes(a)||n.push(a)};if(!t)return{reasons:n};let r=(a,i,c,s)=>{if(!a)return;let l=Lr(e,a);l===null?o(s):l!==i&&o(c)};if(r(t.telemetry_online,!0,z.telemetryOff,z.telemetryUnreadable),r(t.configuration_online,!0,z.configurationOff,z.configurationUnreadable),r(t.time_trusted,!0,z.timeOff,z.timeUnreadable),r(t.rtc_correction,!1,z.rtcRunning,z.rtcUnreadable),r(t.manual_write,!1,z.manualWriteRunning,z.manualWriteUnreadable),t.start_gate){let a=Lr(e,t.start_gate);if(a===null)o(_t);else if(a===!1){let i=e[t.start_gate]?.attributes?.blocked_by,s=(Array.isArray(i)?i.map(String):typeof i=="string"?i.split(/[,;]/):[]).map(l=>l.trim().toUpperCase()).filter(Boolean).map(Ca);s.length===0&&o(z.gateClosed);for(let l of s)o(l)}}return{reasons:n}}var Tt=t=>t!==null&&(t.active===!0||t.snapshotValid===!0||t.operationInProgress===!0),Ur=t=>t!==null&&!Tt(t)&&(t.active===null||t.snapshotValid===null||t.operationInProgress===null);var il=Object.freeze(Object.keys(xt)),Oa={free_power:"FREE_POWER",dump:"DUMP"};function Na(t){if(typeof t!="string")return null;let e=t.trim().split(";"),n={};for(let r of e){let a=r.indexOf("=");if(a<=0)return null;n[r.slice(0,a).trim()]=r.slice(a+1).trim()}if(!n.feat||!n.res||n.rc===void 0)return null;let o=r=>r!==void 0&&/^\d+$/.test(r)?Number(r):null;return{seq:o(n.seq),feat:n.feat,res:n.res,rc:n.rc,up:o(n.up)}}function Pa(t){return typeof t=="string"&&Object.prototype.hasOwnProperty.call(xt,t)?xt[t]:dn}var Ia={phase:"none",code:null,text:null,source:null},Da=3e4;function La(t){if(typeof t!="string")return null;let e=/^REFUSED ([A-Z][A-Z0-9_]*)\b/.exec(t.trim());return e?e[1]:null}var Ct=class{constructor(e,n){g(this,"before",null);g(this,"kind");g(this,"scriptText");this.kind=e,this.scriptText=n}begin(e,n,o){this.before={ack:e??null,script:n??null,atMs:o}}reset(){this.before=null}get pending(){return this.before!==null}result(e,n,o){let r=this.before;if(r===null)return Ia;let a=e??null,i=n??null;if(i!==null&&i!==r.script){let c=La(i);if(c!==null)return{phase:"refused",code:c,text:this.scriptText?.(c)??dn,source:"script"}}if(a!==null&&a!==r.ack){let c=Na(a);if(c!==null&&c.feat===Oa[this.kind]){if(c.res==="REFUSED")return{phase:"refused",code:c.rc,text:Pa(c.rc),source:"dongle"};if(c.res==="ACCEPTED")return{phase:"accepted",code:null,text:null,source:"dongle"}}}return o-r.atMs>Da?{phase:"no_answer",code:null,text:null,source:null}:{phase:"waiting",code:null,text:null,source:null}}};var Hr=15e3,kn=class{constructor(e=Hr){g(this,"ttlMs");g(this,"map",new Map);this.ttlMs=e}set(e,n,o){typeof n=="number"&&Number.isFinite(n)&&this.map.set(e,{value:n,atMs:o})}get(e,n){let o=this.map.get(e);if(o!==void 0){if(n-o.atMs>this.ttlMs){this.map.delete(e);return}return o.value}}value(e,n,o){let r=this.get(e,o);return r!==void 0?r:n}reconcile(e,n,o){let r=this.get(e,o);return r!==void 0&&P(n)===r?(this.map.delete(e),!0):!1}reconcileAll(e,n){for(let o of Object.keys(e))this.reconcile(o,e[o],n)}get size(){return this.map.size}clear(){this.map.clear()}};function Vr(t=Hr){return new kn(t)}var $a=new Set(["active","busy","recovery_attention","deferred"]);function Fa(t){return t!==null&&$a.has(t)}function Gr(t,e){return(t==="ready"||t==="armed")&&Fa(e)}function En(t,e){return t&&!e}function Br(t,e){switch(e){case"busy":return`${t} is restoring inverter state.`;case"recovery_attention":case"deferred":return`${t} requires recovery before this can be used.`;default:return`${t} currently owns inverter control.`}}var Wa=/RECOVERY BLOCKED|inverter writes? (?:are |is )?locked|deliberate recovery required/i,Ua=/START FAILED|ACTIVATION (?:VERIFY|WRITE) FAILED/i,Ha=/OPERATOR DECISION REQUIRED/i,Va=/press End Free Power|retry(?:ing)? restore/i,Ga=/\bRECOVERY REQUIRED\b/i,Ba=/snapshot retained/i,Ka=/RESTORE BLOCKED/i;function Kr(t){let e=t.statusText??"",n=t.snapshotValid;return Wa.test(e)?{actionable:!1,actionLabel:null,secondary:!1,explanation:"Deliberate recovery is required - this will not clear on its own."}:Ua.test(e)&&n===!1?{actionable:!1,actionLabel:null,secondary:!1,explanation:"No saved snapshot is held - there is nothing to restore."}:Ha.test(e)&&Va.test(e)&&n===!0?{actionable:!0,actionLabel:"Retry End & Restore",secondary:!1,explanation:null}:Ga.test(e)&&n===!0?{actionable:!0,actionLabel:"Restore Saved Settings",secondary:!1,explanation:null}:Ba.test(e)&&n===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!0,explanation:null}:Ka.test(e)?n===!0?{actionable:!0,actionLabel:"Attempt Restore",secondary:!0,explanation:"Operator decision required - live inverter state matches neither the saved snapshot nor Free Power's intended state. Restoring is not guaranteed to resolve the mismatch."}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Operator decision required, and no confirmed snapshot is held to restore - review the inverter's live state directly."}:n===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!1,explanation:null}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Unable to confirm a saved snapshot is held - review the firmware status directly before acting."}}var za=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function zr(t){if(!t)return null;let e=za.exec(t.trim());if(!e)return null;let[,n,o,r,a,i,c]=e,s=new Date(Number(n),Number(o)-1,Number(r),Number(a),Number(i),Number(c));return Number.isNaN(s.getTime())?null:s}function Sn(t,e){let n=t-e;if(n<=0)return null;let o=Math.floor(n/1e3),r=Math.floor(o/3600),a=Math.floor(o%3600/60),i=o%60;return r>0?`${r}h ${a}m`:a>0?`${a}m ${i.toString().padStart(2,"0")}s`:`${i}s`}var ja=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;function et(t,e){if(!e)return{id:null,status:"unconfigured",state:null,attrs:{}};let n=t[e],o=n?.state,r=n&&n.attributes&&typeof n.attributes=="object"?n.attributes:{};return typeof o!="string"?{id:e,status:"missing",state:null,attrs:r}:o===""?{id:e,status:"empty",state:null,attrs:r}:o==="unavailable"?{id:e,status:"unavailable",state:null,attrs:r}:o==="unknown"?{id:e,status:"unknown",state:null,attrs:r}:{id:e,status:"ok",state:o,attrs:r}}function Rn(t,e){let n=et(t,e);return n.status==="ok"?n.state:null}function me(t,e){let n=Rn(t,e)?.trim();if(n===void 0||!ja.test(n))return null;let o=Number(n);return Number.isFinite(o)?o:null}function tt(t,e){let n=Rn(t,e);return n==="on"?!0:n==="off"?!1:null}function Oe(t,e){let n=Rn(t,e);return n===null?null:n.split(/[,;]/).map(o=>o.trim()).filter(o=>o!==""&&o.toUpperCase()!=="NONE")}var Ya=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/,Xa=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],qa=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function se(t,e){if(typeof t!="number"||!Number.isFinite(t))return null;try{let n=new Intl.DateTimeFormat("en-GB",{timeZone:e,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"}),o={};for(let u of n.formatToParts(new Date(t)))u.type!=="literal"&&(o[u.type]=Number(u.value));let{year:r,month:a,day:i,hour:c,minute:s,second:l}=o;return[r,a,i,c,s,l].some(u=>u===void 0||!Number.isFinite(u))?null:{y:r,mo:a,d:i,h:c,mi:s,s:l}}catch{return null}}var Ot=t=>Date.UTC(t.y,t.mo-1,t.d,t.h,t.mi,t.s);function An(t,e){if(typeof t!="string")return null;if(!e){let p=zr(t);return p===null?null:p.getTime()}let n=Ya.exec(t.trim());if(!n)return null;let o={y:Number(n[1]),mo:Number(n[2]),d:Number(n[3]),h:Number(n[4]),mi:Number(n[5]),s:Number(n[6])};if(o.mo<1||o.mo>12||o.d<1||o.d>31||o.h>23||o.mi>59||o.s>59)return null;let r=Ot(o);if(!Number.isFinite(r))return null;let a=se(r-12*36e5,e),i=se(r+12*36e5,e);if(a===null||i===null)return null;let c=Ot(a)-(r-12*36e5),s=Ot(i)-(r+12*36e5),l=p=>{let x=se(p,e);return x!==null&&Ot(x)===r},u=[r-c,r-s].filter(l);return u.length?Math.min(...u):r-c}var Ne=t=>String(t).padStart(2,"0");function jr(t,e){if(typeof t!="number"||!Number.isFinite(t))return null;if(!e){let o=new Date(t);return`${Ne(o.getHours())}:${Ne(o.getMinutes())}`}let n=se(t,e);return n===null?null:`${Ne(n.h)}:${Ne(n.mi)}`}function Yr(t,e){if(typeof t!="number"||!Number.isFinite(t))return null;let n;if(e)n=se(t,e);else{let r=new Date(t);n={y:r.getFullYear(),mo:r.getMonth()+1,d:r.getDate(),h:r.getHours(),mi:r.getMinutes(),s:0}}return n===null?null:`${Xa[new Date(Date.UTC(n.y,n.mo-1,n.d)).getUTCDay()]} ${n.d} ${qa[n.mo-1]} ${Ne(n.h)}:${Ne(n.mi)}`}function qr(t,e){if(e)return Oe(t,e)}function Jr(t,e){if(!e)return{status:"unconfigured",by:[]};let n=t[e]?.state;if(typeof n!="string"||n===""||n==="unknown"||n==="unavailable")return{status:"unreadable",by:[]};if(n==="clear")return{status:"clear",by:[]};let o=t[e]?.attributes?.held_by,r=(Array.isArray(o)?o.map(String):String(o??"").split(/[,;]/)).map(i=>i.trim().toLowerCase()).filter(Boolean),a=[...new Set(r.map(i=>Wo[i]??sn))];return{status:"held",by:a.length?a:[sn]}}function Ja(t){if(typeof t!="string")return{kind:"none",words:null};let e=t.trim();return e===""||e==="unknown"||e==="unavailable"?{kind:"none",words:null}:/STOP SOC REACHED/i.test(e)?{kind:"normal",words:Je.stopLevel}:/DURATION EXPIRED/i.test(e)?{kind:"normal",words:Je.time}:/manual End/i.test(e)?{kind:"normal",words:Je.you}:/TELEMETRY LOST|CONFIG READBACK STALE|CONFIG DRIFT|POWER RUNAWAY|NET GRID EXPORT|ESP RESTARTED|WRITE LOCK STUCK|failing closed/i.test(e)?{kind:"safety",words:Je.safety}:{kind:"unknown",words:null}}var Xr=["RECOVERY_LATCH","SKIP_TONIGHT","HOLD_BATTERY","PREPARE_POWER_CUT","PROFILE_NOT_VALID","SUPERVISION_NOT_STABLE","DEADMAN_SUSPECT","CT_UNTRUSTED","OTHER_LEASE"];function Qa(t){if(t===void 0)return[];if(t===null)return[_t];let e=t.map(r=>r.toUpperCase()).filter(r=>!$o.includes(r)),n=Xr.filter(r=>e.includes(r)).map(r=>Lo[r]),o=e.some(r=>!Xr.includes(r))?[vt]:[];return[...n,...o]}function Za(t){return!t||t.status==="unconfigured"||t.status==="clear"?[]:t.status==="unreadable"?[Fo]:t.by}function es(t,e,n,o){return t==="unavailable"?"unknown":t==="recovery_attention"?"needs_you":t==="active"?"running":t==="busy"||t==="deferred"||e==="interlocked"||n?"held":e==="scheduled"?"planned":t==="ready"&&o==="safety"?"stopped":"idle"}function he(t,e,n,o){let r=(t.entityId?e[t.entityId]?.attributes:void 0)??{},a=P(y(e,t.entityId)),i=Ze(r.min,t.fallbackMin),c=t.maxOverride??Ze(r.max,t.fallbackMax),s=Ze(r.step,t.fallbackStep);return{key:t.key,entityId:t.entityId??null,value:n?n.value(t.key,a,o):a,entityValue:a,min:i,max:c,step:s,disabled:t.disabled||!t.entityId||e[t.entityId]===void 0}}var q=t=>String(t).padStart(2,"0");function ts(t){let e=/^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?$/.exec((t??"").trim());return e?`${e[1]}T${e[2]}:${e[3]}`:""}function Qr(t){let e=/^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec((t??"").trim());if(!e)return null;let n=Number(e[2]),o=Number(e[3]),r=e[4]===void 0?0:Number(e[4]);return n>23||o>59||r>59?null:`${e[1]} ${q(n)}:${q(o)}:${q(r)}`}function ns(t,e){if(!e){let o=new Date(t);return`${o.getFullYear()}-${q(o.getMonth()+1)}-${q(o.getDate())}T${q(o.getHours())}:${q(o.getMinutes())}`}let n=se(t,e);return n===null?"":`${n.y}-${q(n.mo)}-${q(n.d)}T${q(n.h)}:${q(n.mi)}`}function os(t,e,n,o,r,a){if(!e)return{configured:!1,armedRaw:null,banner:!1,locked:!1,startMs:null,startText:null,startsIn:null,powerW:null,durationMin:null,stopSoc:null,fields:[],lastResult:void 0,rejected:!1,blocked:!1,helpersAvailable:!1,canArm:!1,datetimeLocal:"",minDatetimeLocal:""};let i=G(y(n,e.armed)),c=vn({armed:i})==="armed",s=dr(i),l=y(n,e.start),u=An(l,a),p=y(n,e.last_result),x=n[e.power],_=t==="dump"?e:void 0,h;if(t==="free_power"){let M=n[e.status]?.attributes?.effective_power_limit_w,E=typeof M=="number"?M:P(typeof M=="string"?M:void 0);h=gr(Ze(x?.attributes?.max,8e3),E)}let k=[he({key:"schedule_power",entityId:e.power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,maxOverride:h,disabled:s},n,o,r)];_&&k.push(he({key:"schedule_stop_soc",entityId:_.stop_soc,fallbackMin:10,fallbackMax:90,fallbackStep:1,disabled:s},n,o,r)),k.push(he({key:"schedule_duration",entityId:e.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:s},n,o,r));let N=t==="dump"?!!x&&!!n[e.duration]&&!!(_&&n[_.stop_soc])&&i!==null:!0,$=u!==null&&u>r;return{configured:!0,armedRaw:i,banner:c,locked:s,startMs:u,startText:Yr(u,a),startsIn:u!==null?Sn(u,r):null,powerW:P(y(n,e.power)),durationMin:P(y(n,e.duration)),stopSoc:_?P(y(n,_.stop_soc)):null,fields:k,lastResult:p,rejected:cr(p)||t==="dump"&&!!p&&/^FAILED/i.test(p.trim()),blocked:lr(p),helpersAvailable:N,canArm:N&&!s&&$,datetimeLocal:ts(l),minDatetimeLocal:ns(r,a)}}function Zr(t,e,n,o,r,a,i={}){let c=i.timeZone,s=t==="dump"?e:void 0,l=t==="free_power"?e:void 0,u=n??s?.schedule,p=s?At(yn(s,o)):Mt(wn(l,o)),x=os(t,u,o,i.staged,a,c),_=p;u&&(_=s?Cr(p,x.armedRaw):ur(p,vn({armed:x.armedRaw})));let h=t==="free_power"?an.dump:an.free_power,k=Gr(p,r),N=p==="ready"||p==="armed",$=i.gentle??null,M=N&&(Tt($)||Ur($)),E=k||M,J=k?Br(h,r):M?Tt($)?ln.gentle:ln.gentleUnreadable:null,Q=E?"interlocked":_,L=[];if(N&&!E)for(let Se of[...Qa(i.startInhibit),...s?Za(i.planHold):[],...i.gates?.reasons??[]])L.includes(Se)||L.push(Se);let W=L.length>0,B=s?St("dump",{dump_to_grid:s})!==null:!0,ge=s?Ar(p):Pr(p),U=s?Tr(p):Dr(p),X=s?Mr(p):Ir(p),K=i.startBlock??null,Ee=En(ge,E)&&!W&&B&&K===null,ne=En(U,E)&&(p==="armed"||!W&&B),d=p==="active"&&X,v=E?J:W?L[0]:B?K:"the guarded start is not set up",w=N&&!E&&!W&&B&&K===null,C=y(o,e.ends_at),O=An(C,c),st=O!==null?Sn(O,a):null,le=[];l?(le.push(he({key:"power",entityId:l.max_charge_power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,disabled:E},o,i.staged,a)),le.push(he({key:"duration",entityId:l.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:E},o,i.staged,a))):s&&(le.push(he({key:"power",entityId:s.export_power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,disabled:E},o,i.staged,a)),le.push(he({key:"stop_soc",entityId:s.stop_soc,fallbackMin:10,fallbackMax:90,fallbackStep:1,disabled:E},o,i.staged,a)),le.push(he({key:"duration",entityId:s.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:E},o,i.staged,a)));let Si=s?y(o,s.last_end_reason):void 0,Gn=i.lastEnd??Si,Ut=Ja(Gn),ct=y(o,e.status),Bn=G(y(o,e.snapshot_valid)),Kn=es(p,Q,W,Ut.kind),lt=null,zn=null;if(p==="recovery_attention"){lt=Kr({statusText:ct,snapshotValid:Bn});let Se=lt.explanation?Xe(lt.explanation):null;zn=Se!==null&&qe(Se).length===0?Se:null}return{kind:t,visual:p,display:Q,state:Kn,copyKey:`${t}:${Kn}`,armed:p==="armed",interlocked:E,interlockText:J,holdReasons:L,startOffWhy:v,canStart:Ee,startable:w,canArm:ne,canEnd:d,statusText:ct,snapshotValid:Bn,endsAtText:C,endsAtMs:O,countdown:st,endsClock:jr(O,c),fields:le,schedule:x,latchedPowerW:s?Or(P(y(o,s.active_export_power)),ct):null,latchedStopSoc:s?Nr(P(y(o,s.active_stop_soc)),ct):null,batterySoc:s?P(y(o,s.battery_soc)):null,lastEnd:{text:Gn??void 0,kind:Ut.kind,words:Ut.words},failureLine:zn,recovery:lt}}var Nt=class{constructor(e){g(this,"kind");g(this,"confirm");g(this,"staged");g(this,"attempt");g(this,"mode","now");g(this,"dropped",0);g(this,"init");this.init=e,this.kind=e.kind,this.confirm=Rr(void 0,e.scheduler),this.confirm.onChange=()=>e.host.requestUpdate(),this.staged=Vr(),this.attempt=new Ct(e.kind,e.scriptRefusal)}dispose(){this.confirm.dispose()}send(e){return e===null?!1:kr(e,this.init.config())?(this.init.host.call(e.domain,e.service,{...e.data}),!0):(this.dropped+=1,!1)}reads(e){let n=this.init.extra?.();return{ack:y(e,n?.request_ack)??null,script:y(e,this.init.scriptResultId?.())??null}}vm(){let e=this.init.config(),n=this.kind==="dump"?e.dump_to_grid:e.free_power;if(!n)return null;let o=this.init.host.states(),r=this.init.host.now(),a=this.init.extra?.();this.reconcile(o,r);let i={timeZone:this.init.host.timeZone?.(),staged:this.staged,gentle:Fr(a?.gentle,o),startInhibit:qr(o,a?.start_inhibit),planHold:this.kind==="dump"?Jr(o,a?.plan_export_hold):void 0,gates:Wr(a?.gates,o)},c=Zr(this.kind,n,this.kind==="free_power"?e.schedule:void 0,o,$r(this.kind,e,o),r,{...i,...this.init.options?.(o,r)});return this.confirm.observe(c.visual),this.attempt.pending&&c.visual!=="ready"&&c.visual!=="armed"&&this.attempt.reset(),c}reconcile(e,n){let o=this.init.config(),r=s=>s?e[s]?.state:void 0,a=o.free_power,i=o.dump_to_grid,c=this.kind==="dump"?i?.schedule:o.schedule;this.kind==="free_power"?this.staged.reconcileAll({power:r(a?.max_charge_power),duration:r(a?.duration)},n):this.staged.reconcileAll({power:r(i?.export_power),stop_soc:r(i?.stop_soc),duration:r(i?.duration)},n),c&&this.staged.reconcileAll({schedule_power:r(c.power),schedule_duration:r(c.duration),schedule_stop_soc:r(c.stop_soc)},n)}io(){let e=this.init.host,n=()=>this.init.config(),o=e.states(),{ack:r,script:a}=this.reads(o),i=this;return{mode:this.mode,confirming:this.confirm.confirming,attempt:this.attempt.result(r,a,e.now()),setMode(c){i.mode=c,i.confirm.reset(),e.requestUpdate()},arm(){let c=i.vm(),s=i.kind==="dump"?n().dump_to_grid:n().free_power;!c||!s||!c.canArm||(i.attempt.reset(),i.send(br(s.write_enable,c.armed)))},start(){let c=i.vm();if(!c||!c.canStart)return;let s=i.reads(e.states());i.attempt.begin(s.ack,s.script,e.now()),i.send(St(i.kind,n())),e.requestUpdate()},tapEnd(){let c=i.vm();!c||!c.canEnd||(i.confirm.press()==="confirmed"&&i.send(_r(i.kind,n())),e.requestUpdate())},preview(c,s){Number.isFinite(s)&&(i.staged.set(c,s,e.now()),e.requestUpdate())},commit(c,s){if(!Number.isFinite(s))return;let l=n(),u=l.free_power,p=l.dump_to_grid,x=i.kind==="dump"?p?.schedule:l.schedule,_=null;c==="power"?_=Et((i.kind==="dump"?p?.export_power:u?.max_charge_power)??"",s):c==="duration"?_=Et((i.kind==="dump"?p?.duration:u?.duration)??"",s):c==="stop_soc"?_=i.kind==="dump"?Et(p?.stop_soc??"",s):null:c==="schedule_power"?_=x?Rt(x.power,s):null:c==="schedule_duration"?_=x?Rt(x.duration,s):null:c==="schedule_stop_soc"&&(_=i.kind==="dump"&&p?.schedule?Rt(p.schedule.stop_soc,s):null),_!==null&&(i.staged.set(c,s,e.now()),i.send(_),e.requestUpdate())},setScheduleStart(c){let s=Qr(c),l=n(),u=i.kind==="dump"?l.dump_to_grid?.schedule:l.schedule;s===null||!u||i.send(yr(u.start,s))},armSchedule(){let c=i.vm(),s=n(),l=i.kind==="dump"?s.dump_to_grid?.schedule:s.schedule;!c||!l||!c.schedule.canArm||i.send(xr(l.armed))},cancelSchedule(){let c=n(),s=i.kind==="dump"?c.dump_to_grid?.schedule:c.schedule;s&&i.send(wr(s.cancel))}}}};function Mn(t){return(Math.round(t)%1440+1440)%1440}function nt(t,e){return Mn(e-t)}function Tn(t){return Number.isInteger(t)&&t>=0&&t<1440&&t%5===0}var rs=Object.freeze({changeAtMin:0,deltaMin:0});var Vl=Object.freeze({owner:3,intelligence:2,native:1});var b=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),Cn={"charge.targetSoc":{label:"Charge target",unit:"%",min:b.chargeTargetMin,max:b.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:b.bufferMin,max:b.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:b.chargePowerMin,max:b.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:b.stopSocMin,max:b.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:b.exportPowerMin,max:b.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:b.exportDurationMin,max:b.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:b.reserveMin,max:b.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:b.reserveMin,max:b.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},is=Object.freeze(Object.keys(Cn));function Nn(t){if(!Array.isArray(t)||t.length!==b.slots)return{ok:!1,why:"the table does not have six slots"};for(let n of t){if(!n||!Tn(n.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(n.source!=="Grid"&&n.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(n.powerW)||!Number.isFinite(n.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let e=0;for(let n=0;n<b.slots;n++){let o=t[n].startMin,r=t[(n+1)%b.slots].startMin,a=nt(o,r);if(a<b.minSlotMin)return{ok:!1,why:"slot "+(n+1)+" is shorter than 5 minutes"};e+=a}return e!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}var Yl=1440/5;var Pn={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},oi=Object.freeze({hold_battery:Pn.hold_cap.max,skip_tonight:Pn.skip_cap.max,prepare_power_cut:Pn.cut_cap.max}),In=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"});var ss=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],cs=Object.freeze(ss.map(t=>Object.freeze({...t})));var ls=60,hd=Object.freeze({targetMin:10,targetMax:100,bufferMin:b.bufferMin,bufferMax:b.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),ds="max_charge_power_effective",gd=Object.freeze({name:ds,kind:"SETPOINT_BOUND",authoritativeW:b.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var bd=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:b.chargePowerMin,maxW:b.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:b.chargePowerMin,maxW:b.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:b.chargePowerMin,maxW:b.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:b.chargePowerMin,maxW:b.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var us=Object.freeze({stepW:100,minW:b.chargePowerMin,hardMaxW:b.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:b.chargePowerMax,setpointOvershoot:1}),vd=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),ps=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),ri={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function fs(){let t={},e={...us,...ps,targetSocPct:"owner setting",bufferMin:ls,gridImportLimitW:"owner setting or unknown"};for(let n of Object.keys(ri)){let o=ri[n];t[n]=Object.freeze({kind:o[0],value:e[n],replacedBy:o[1]})}return Object.freeze(t)}var _d=fs(),xd=2*1440;var Fd=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),rt=6,ms=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,hs=/^(\d{2}):(\d{2})$/;function Pe(t,e){if(!e)return null;let n=t[e]?.state;return typeof n!="string"||n===""||n==="unavailable"||n==="unknown"?null:n}function ot(t,e){let n=Pe(t,e);if(n===null)return null;let o=n.trim();if(!ms.test(o))return null;let r=Number(o);return Number.isFinite(r)?r:null}function gs(t){if(t===null)return null;let e=hs.exec(t.trim());if(!e)return null;let n=Number(e[1]),o=Number(e[2]);return n>23||o>59?null:n*60+o}function Dn(t,e){let n=`sensor.${t}_ecco_timezone${e}_`;return{time:`${n}time`,power:`${n}power`,soc:`${n}soc`,charge:`${n}charge`}}function ii(t,e){let n=[],o=[];for(let a=1;a<=rt;a++){let i=Dn(e,a),c=gs(Pe(t,i.time)),s=ot(t,i.power),l=ot(t,i.soc),u=Pe(t,i.charge),p=[];c===null&&p.push("start time"),s===null&&p.push("power"),l===null&&p.push("target SOC"),u!=="Grid"&&u!=="None"&&p.push("charge source"),p.length?o.push("slot "+a+" "+p.join(", ")):n.push({startMin:c,powerW:s,targetSoc:l,source:u})}if(o.length)return{table:null,reason:"The six TOU slots cannot all be read ("+o.join("; ")+"), so no comparison is possible."};let r=Nn(n);return r.ok?{table:n,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+r.why+"), so no comparison is made."}}var Ln=0,$n=100;var Fn={title:"Exporting",open:"Open Exporting",close:"Close Exporting",notConfigured:"Dump to Grid is not set up on this card."},it={idle:"Ready",idleNotReady:"Not ready",armed:"Armed",planned:"Scheduled",running:"Running",held:"Held",stopped:"Ended",needs_you:"Needs you",unknown:"Unavailable"},S={idleHeadline:"Nothing is exporting.",idleDetail:"Dump to Grid exports stored battery energy to the grid, down to the level you choose.",idleReserve:"Your reserve is a planning limit, not a guaranteed emergency reserve.",idleLastEnded:"Last export ended: {why}.",plannedHeadline:"Export starts {when}: {kw} down to {stop}, up to {dur}.",plannedDetail:"Starts in {t}.",plannedStarting:"Starting now.",runningHeadline:"Exporting {kw}. Battery {level}, stops at {stop}. {left} left.",runningHeadlineNoTarget:"Exporting. Battery {level}, stops at {stop}. {left} left.",runningHeadlineNoLeft:"Exporting {kw}. Battery {level}, stops at {stop}.",runningHeadlineNoTargetNoLeft:"Exporting. Battery {level}, stops at {stop}.",runningDetail:"Your original settings are saved and will be put back at the end.",runningActual:"Actual export {kw} (meter reading).",runningTargetMissing:"The export target is not reported.",heldHeadline:"Held: {reason}.",heldDetail:"Nothing will export.",stoppedHeadline:"Export ended: {why}.",stoppedDetail:"Your settings are back as they were.",needsYouHeadline:"Export needs you. Your settings may not be back to normal and ECCO will not retry by itself.",needsYouDetail:"New exports are blocked. If anything is still exporting, use the inverter display. Recovery: Geek dashboard, Recovery.",unknownHeadline:"Dump to Grid cannot be read right now. Nothing will start.",unknownDetail:"Values show --, never 0."},D={batteryNow:"Battery level now",stopLevel:"Stop level",exportPower:"Export power",timeLeft:"Time left",actualExport:"Actual export",meterReading:"meter reading",energyToStop:"Energy to the stop level",worth:"Worth",worthNote:"at today's rate",notAvailable:"Not available",noEnergy:"No figure: a reading is missing.",noRate:"No rate is available, so no money figure.",lastEnded:"Last export ended",barAria:"Battery level {level} %, the export stops at {stop} %",barAriaReserve:", your reserve is {res} %"},ye={line:"Your reserve is a planning limit inside ECCO. It is not a guaranteed emergency reserve: the house can still use the battery below it, and it does nothing if Home Assistant fails.",mark:"The amber mark on the slider is your reserve ({n} %).",unreadable:"Your reserve cannot be read right now.",plain:"Your reserve is {n} %.",heading:"Your reserve"},ke={reserveUnreadable:"your reserve cannot be read",stopUnreadable:"the stop level cannot be read",stopBelowReserve:"the stop level is below your reserve ({n} %)",slotClash:"a cheap-rate charging slot would start during the export or within 5 minutes after it",slotsUnreadable:"the inverter's time slots or the duration cannot be read"},ai={detail:"Not ready to start: {why}."},si={START_BUTTON_UNAVAILABLE:"Not started: the dongle is not answering, so nothing was pressed.",OVERRIDE_ACTIVE:"Not started: Hold battery, Skip tonight or Prepare for power cut is on.",OVERRIDE_UNREADABLE:"Not started: the overrides cannot be read, so ECCO will not start an export.",RESERVE_INVALID:"Not started: your reserve cannot be read.",RESERVE_UNKNOWN:"Not started: your reserve cannot be read.",STOP_SOC_UNREADABLE:"Not started: the stop level cannot be read.",STOP_SOC_BELOW_RESERVE:"Not started: the stop level is below your reserve."},Y={title:"Export controls",hint:"Power, stop level, duration and the Start button",state:{idle:"No export is running",planned:"An export is scheduled",running:"An export is running",held:"An export is on hold",stopped:"The last export ended early",needs_you:"An export needs you",unknown:"The export state cannot be read"},armed:"Armed, waiting for Start",answer:"Waiting for the dongle's answer to Start",refused:"The last Start was refused",look:"The export needs a look",setting:"A setting is being sent"},Pt={group:"Exporting: Dump to Grid",expand:"Show the controls",collapse:"Hide the controls"};var bs=5;function vs(t,e,n,o){let r=t.length;for(let a=0;a<=o+bs;a+=1){let i=(n+a)%1440;for(let c=0;c<r;c+=1){let s=t[c],l=t[(c+1)%r],u=!1;if(l>s?u=i>=s&&i<l:l<s&&(u=i>=s||i<l),u&&e[c]===!0)return c+1}}return null}function _s(t,e,n,o,r){let a=ii(t,e),i=se(n,o);if(!a.table||a.table.length!==rt||i===null||r===null||!Number.isFinite(r)||r<0)return{clash:null,unreadable:!0};let c=a.table.map(l=>l.startMin),s=a.table.map(l=>l.source==="Grid");return{clash:vs(c,s,i.h*60+i.mi,Math.round(r)),unreadable:!1}}function ci(t,e,n,o,r){if(!e||!o)return null;let a=_s(t,e,n,o,r);return a.unreadable?ke.slotsUnreadable:a.clash!==null?ke.slotClash:null}var xs=Y.state;function li(t,e,n){let o=[];return t.state!=="idle"&&o.push("state"),t.forcedOpen&&o.push("session"),t.attentionOpen&&o.push("attention"),e.armed&&o.push("armed"),n.attempt.phase!=="none"&&o.push("answer"),n.confirming&&o.push("confirming"),(e.interlocked||e.holdReasons.length>0)&&o.push("hold"),[...e.fields,...e.schedule.fields].some(r=>r.value!==r.entityValue)&&o.push("setting"),{forced:o.length>0,reasons:o,status:ws(t,e,n)}}function ws(t,e,n){return t.state!=="idle"?xs[t.state]??Y.look:n.attempt.phase==="refused"?Y.refused:n.attempt.phase!=="none"?Y.answer:e.armed?Y.armed:[...e.fields,...e.schedule.fields].some(o=>o.value!==o.entityValue)?Y.setting:t.attentionOpen?Y.look:Y.state.idle}var Wn=Object.freeze({communications:"sensor.ecco_health_communications",runtime_configuration:"sensor.ecco_health_runtime_configuration",telemetry_online:"binary_sensor.ecco_clock_dongle_telemetry_online",configuration_online:"binary_sensor.ecco_clock_dongle_configuration_online",ntp_synced:"binary_sensor.ecco_clock_dongle_ntp_synced",raw_cache_valid:"binary_sensor.ecco_clock_dongle_manual_configuration_raw_cache_valid",inverter_state:"sensor.ecco_clock_dongle_ecco_inverter_system_state",inverter_warning:"sensor.ecco_clock_dongle_ecco_inverter_warning",inverter_fault:"sensor.ecco_clock_dongle_ecco_inverter_fault",manual_write:"binary_sensor.ecco_clock_dongle_manual_write_in_progress",rtc_correction:"binary_sensor.ecco_clock_dongle_rtc_correction_in_progress",free_operation:"binary_sensor.ecco_clock_dongle_free_power_operation_in_progress",free_active:"binary_sensor.ecco_clock_dongle_free_power_active",free_snapshot:"binary_sensor.ecco_clock_dongle_free_power_snapshot_valid",dump_operation:"binary_sensor.ecco_clock_dongle_dump_to_grid_operation_in_progress",dump_active:"binary_sensor.ecco_clock_dongle_dump_to_grid_active",dump_snapshot:"binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid",free_recovery:"sensor.ecco_clock_dongle_free_power_recovery_state",dump_recovery:"sensor.ecco_clock_dongle_dump_to_grid_recovery_state",supervision:"sensor.ecco_supervision_status",start_failures:"sensor.ecco_health_start_failures",fallback:["sensor.ecco","fallback_status"].join("_")}),De={link:"Dongle link",configuration:"Configuration",clock:"Clock",inverter:"Inverter",sessions:"Charge sessions",recovery:"Recovery",supervision:"Supervision",profile:"Saved profile"},ys=(t,e)=>{let n=et(t,e);return n.status==="missing"||n.status==="unconfigured"?null:t[n.id]?.state??null},It=t=>t===null||["unknown","unavailable","none",""].includes(t.toLowerCase()),di=t=>t==="NONE"||t.startsWith("ACCEPTED");function Ie(t,e){let n=e.find(r=>r.status==="bad");if(n)return{key:t,label:De[t],status:"bad",reason:n.reason};let o=e.find(r=>r.status==="missing");return o?{key:t,label:De[t],status:"missing",reason:o.reason}:{key:t,label:De[t],status:"ok",reason:""}}function te(t,e,n,o,r=!1){return It(t)?{status:"missing",reason:o}:(r?t.toLowerCase()===e.toLowerCase():t===e)?{status:"ok",reason:""}:{status:"bad",reason:n}}function ui(t,e=Wn){let n=d=>ys(t,e[d]),o=n("communications"),r=[];r.push(Ie("link",[te(o,"HEALTHY","The dongle link is not healthy.","The dongle link cannot be read."),te(n("telemetry_online"),"on","The dongle is not sending readings.","The dongle readings cannot be checked."),te(n("configuration_online"),"on","The inverter settings are not being read.","The inverter settings read cannot be checked."),te(n("raw_cache_valid"),"on","The saved settings copy is not valid.","The saved settings copy cannot be checked.")])),r.push(Ie("configuration",[te(n("runtime_configuration"),"HEALTHY","The configuration needs checking.","The configuration cannot be read.")])),r.push(Ie("clock",[te(n("ntp_synced"),"on","The dongle clock is not in step.","The dongle clock cannot be checked.")]));let a=n("inverter_warning"),i=n("inverter_fault");r.push(Ie("inverter",[te(n("inverter_state"),"normal","The inverter is not in its normal state.","The inverter state cannot be read.",!0),te(a,"00000000","The inverter reports a warning.","The inverter warnings cannot be read."),te(i,"0000000000000000","The inverter reports a fault.","The inverter faults cannot be read.")]));let c=[n("manual_write"),n("rtc_correction"),n("free_operation"),n("free_active"),n("dump_operation"),n("dump_active")],s=c.some(d=>d==="on"),l=n("start_failures"),u=t[e.start_failures??""]?.attributes?.reason_codes,p=Array.isArray(u)?u.join(","):String(u??""),x=l==="WARNING"&&(p.includes("FREE_POWER_START_FAILED")||p.includes("DUMP_TO_GRID_START_FAILED"));r.push(Ie("sessions",[...c.map(d=>te(d==="on"?"off":d,"off","A charge session flag reads an unexpected value.","A charge session flag cannot be read.")),x?{status:"bad",reason:"A charge start failed recently."}:{status:"ok",reason:""}]));let _=n("free_snapshot"),h=n("dump_snapshot"),k=n("free_recovery"),N=n("dump_recovery"),$=d=>d===null||["unknown","unavailable",""].includes(d.toLowerCase()),M=n("free_active")==="on",E=n("dump_active")==="on",J=n("free_operation")==="on",Q=n("dump_operation")==="on",L=[];L.push(It(_)?{status:"missing",reason:"The recovery state cannot be read."}:_==="on"&&!M&&!J?{status:"bad",reason:"A recovery is waiting to be cleared."}:{status:"ok",reason:""}),L.push(It(h)?{status:"missing",reason:"The recovery state cannot be read."}:h==="on"&&!E&&!Q?{status:"bad",reason:"A recovery is waiting to be cleared."}:{status:"ok",reason:""}),L.push($(k)?{status:"missing",reason:"The recovery state cannot be read."}:di(k)?{status:"ok",reason:""}:{status:"bad",reason:"A recovery is not settled."}),L.push($(N)?{status:"missing",reason:"The recovery state cannot be read."}:di(N)?{status:"ok",reason:""}:{status:"bad",reason:"A recovery is not settled."}),r.push(Ie("recovery",L));let W=n("supervision");r.push(W==="Lost"?{key:"supervision",label:De.supervision,status:"bad",reason:"Supervision of the dongle is lost."}:{key:"supervision",label:De.supervision,status:"ok",reason:""});let B=n("fallback"),ge=B===null||It(B)?"cannot be read":B==="Ready"?"":"needs a look on the Geek dashboard";r.push({key:"profile",label:De.profile,status:ge?"info":"ok",reason:ge?`The saved profile ${ge}.`:""});let U=r.filter(d=>d.status==="bad"),X=r.filter(d=>d.status==="missing"),K=U.length?"attention":X.length?"partial":"nominal",Ee=U[0]??X[0]??null,ne;if(K==="nominal")ne="All systems healthy.";else{let d=[];U.length&&d.push(`${U.length} ${U.length===1?"needs":"need"} a look: ${U[0].label}.`),X.length&&d.push("Some readings are missing."),ne=d.join(" ")}return{level:K,word:K==="nominal"?"Healthy":K==="attention"?"Needs a look":"Partial",busy:s,items:r,needLook:U,missing:X,first:Ee,text:Te(ne)}}var Un=["strip","gentle","charging","exporting","controls","strategy","health","geek_record","geek_profile"],ks=["info","note","look","stop"],Es=["held","reduced","blocked","degraded","start_inhibited","stopped","fault"],Ss=["RECOVERY_LATCH","DONGLE_UNAVAILABLE","FIRMWARE_NOT_R1","SUPERVISION_UNSTABLE","URM_NOT_READY","PROFILE_NOT_VALID","LIVE_NOT_MATCH","IMPORT_DATA_UNTRUSTED"],Rs={hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"},pi=t=>ks.indexOf(t);function fi(t,e){let n=e.ids,o=e.ctx??{},r=[],a=[],i=(d,v,w,C,O=!0)=>{r.push({code:v,scope:d,severity:w,text:Te(C),opens:O})},c=(d,v,w=["strip"])=>{a.includes(d)||a.push(d);for(let C of w)i(C,`INPUT_UNREADABLE_${d.toUpperCase()}`,"note",`${v} cannot be read right now.`)},s=d=>et(t,n[d]),l=d=>d.status!=="unconfigured",u=s("recovery_latch"),p=u.status==="ok"&&u.state==="on",x=u.status==="ok"&&u.state==="off";p?(i("strip","LATCH_ON","stop","ECCO has stopped charging and is waiting for a recovery to finish."),i("gentle","GENTLE_STOPPED","stop","ECCO has stopped charging and is waiting for a recovery to finish."),i("geek_record","RECORD_LATCH_ON","stop","A recovery is waiting to be cleared.")):x||(a.includes("recovery_latch")||a.push("recovery_latch"),i("strip","LATCH_UNREADABLE","stop","ECCO cannot read its recovery state, so it treats ECCO as stopped until it can."),i("gentle","GENTLE_STOPPED","stop","ECCO cannot read its recovery state, so it treats ECCO as stopped until it can."),i("geek_record","RECORD_LATCH_UNREADABLE","stop","The recovery state cannot be read."));let _=s("f4_state");if(l(_))if(_.status!=="ok")c("f4_state","The stop progress");else{let d=_.state.toUpperCase();d==="UNCONFIRMED"?(i("strip","STOP_UNCONFIRMED","stop","Grid charging may NOT have stopped. ECCO is retrying."),i("gentle","GENTLE_STOPPED","stop","Grid charging may NOT have stopped. ECCO is retrying.")):d==="PENDING"&&i("strip","STOP_PENDING","look","Stopping grid charging. Confirming it has stopped.")}let h=(d,v,w)=>{let C=s(d);if(!l(C))return;let O=tt(t,n[d]);O===null?c(d,v):O&&w&&i("strip",w.code,w.severity,w.text)};h("deadman_armed","The 5-minute safety timer",{code:"TIMER_ARMED",severity:"note",text:"The 5-minute safety timer is armed."}),h("alert_active","The ECCO alert",{code:"ALERT_ACTIVE",severity:"look",text:"An ECCO alert is active."}),h("planned_stop_owed","The planned stop",{code:"STOP_OWED",severity:"note",text:"A planned stop is owed back to the saved profile."}),h("baseline_tick_overdue","The cheap-rate tick check",{code:"TICK_OVERDUE",severity:"look",text:"A cheap-rate charge tick is overdue and has not been put back."});for(let[d,v]of[["gentle_active","The Gentle charging flag"],["free_power_active","The Free Power flag"],["dump_active","The Dump to Grid flag"]]){let w=s(d);if(!l(w))continue;tt(t,n[d])===null&&c(d,v)}let k=s("readiness"),N=s("readiness_blockers");if(l(k)||l(N)){let d=k.status==="ok"?k.state.toUpperCase():null,v=l(N)?Oe(t,n.readiness_blockers):[];if(l(k)&&d===null&&c("readiness","Gentle readiness"),l(N)&&v===null&&c("readiness_blockers","The readiness reasons"),d==="NOT_READY"||v!==null&&v.length>0){let O=(v??[]).some(le=>Ss.includes(le.toUpperCase())),st=O?"Gentle charging is not ready: a safety or measurement condition needs a look.":"Gentle charging is not ready yet.";i("strip","READINESS_BLOCKED",O?"look":"note",st),i("gentle","GENTLE_BLOCKED",O?"look":"note",st)}}let $=s("start_inhibit");if(l($)){let d=Oe(t,n.start_inhibit);d===null?c("start_inhibit","The start inhibit list"):d.length&&(i("strip","START_INHIBITED","note","A start inhibit is on, so a new charge will not start."),i("gentle","GENTLE_START_INHIBITED","note","A start inhibit is on, so a new charge will not start."))}let M=s("plan_export_hold"),E="";if(l(M)){if(M.status!=="ok")c("plan_export_hold","The override state",["strip","controls"]);else if(M.state!=="clear"){let d=M.attrs.held_by,w=(Array.isArray(d)?d.map(String):String(d??"").split(/[,;]/)).map(O=>O.trim().toLowerCase()).filter(Boolean).map(O=>Rs[O]??"an override");E=w.length?[...new Set(w)].join(", "):"an override";let C=`Override on: ${E}.`;i("strip","OVERRIDE_ON","note",C),i("controls","OVERRIDE_RUNNING","note",C),i("exporting","EXPORT_HELD","note",`Held: ${E}.`),i("gentle","GENTLE_HELD","note",`Held: ${E}.`)}}let J=(d,v,w)=>{let C=s(v);if(l(C)){if(C.status!=="ok"){i(d,`${d.toUpperCase()}_STATE_UNREADABLE`,"note",`${w} state cannot be read right now.`);return}switch(C.state.toUpperCase()){case"IDLE":case"ASSISTED":return;case"RUNNING":i(d,`${d.toUpperCase()}_RUNNING`,"info",`${w} is running.`);return;case"ARMED":i(d,`${d.toUpperCase()}_STARTING`,"note",`${w} is starting.`);return;case"PLANNED":i(d,`${d.toUpperCase()}_SCHEDULED`,"note",`${w} is scheduled.`);return;case"ENDING":i(d,`${d.toUpperCase()}_ENDING`,"note",`${w} is ending and putting the inverter settings back.`);return;case"FAULT":i(d,`${d.toUpperCase()}_FAILED`,"look",`${w} needs you.`),i("geek_record",`${d.toUpperCase()}_UNRESOLVED_FAULT`,"look",`${w} has an unresolved fault.`);return;default:i(d,`${d.toUpperCase()}_STATE_UNREADABLE`,"note",`${w} state cannot be read right now.`)}}};J("charging","charge_control_state","Free Power"),J("exporting","export_control_state","Dump to Grid");let Q=(d,v,w)=>{let C=s(v);if(!l(C))return;if(C.status!=="ok"){i(d,`${d.toUpperCase()}_RECOVERY_UNREADABLE`,"note",`The ${w} recovery state cannot be read right now.`);return}let O=C.state;O==="NONE"||O.startsWith("ACCEPTED")||(i(d,`${d.toUpperCase()}_RECOVERY_OPEN`,"look",`A ${w} recovery is not settled.`),i("geek_record",`${d.toUpperCase()}_RECOVERY_OPEN`,"look",`A ${w} recovery is not settled.`))};Q("charging","free_power_recovery_state","Free Power"),Q("exporting","dump_recovery_state","Dump to Grid");let L=s("reserve_floor_status");if(l(L))if(L.status!=="ok")i("controls","FLOOR_UNREADABLE","note","The inverter's own floor cannot be read right now.");else{let d=L.state.toUpperCase();d==="BELOW"?i("controls","FLOOR_BELOW","note","The inverter's own floor is below your reserve, so your reserve is a planning limit only."):d==="UNREADABLE"?i("controls","FLOOR_UNREADABLE","note","The inverter's own floor cannot be read right now."):["MATCH","ABOVE","PENDING"].includes(d)||i("controls","FLOOR_UNREADABLE","note","The inverter's own floor cannot be read right now.")}if(n.plan_effective_reserve&&n.reserve_setting){let d=me(t,n.plan_effective_reserve),v=me(t,n.reserve_setting);d===null||v===null?i("controls","RESERVE_UNREADABLE","note","Your reserve or the plan reserve cannot be read right now."):Math.abs(d-v)>.05&&i("controls","RESERVE_DIFFERS","note","The plan reserve is different from yours while an override is on.")}let W=o.strategy??null;W&&(typeof W.confidence=="string"&&W.confidence.trim().toLowerCase()==="low"&&i("strategy","CONFIDENCE_LOW","note","Confidence is low."),W.intelligenceOk===!1&&i("strategy","INTELLIGENCE_NOT_OK","note","Advice is out of date or unavailable."),W.adviceDiffers===!0&&i("strategy","ADVICE_DIFFERS","note","Advice differs from what is applied."));let B=s("intel_status");if(l(B)&&(B.status!=="ok"||B.state.toUpperCase()!=="OK")&&i("strategy","INTELLIGENCE_NOT_OK","note","Advice is out of date or unavailable."),typeof o.gentleState=="string"&&Es.includes(o.gentleState)&&i("gentle",`GENTLE_${o.gentleState.toUpperCase()}`,"note","The reason is shown below."),e.health){let d=ui(t,e.health===!0?Wn:e.health);for(let v of d.needLook)i("health",`HEALTH_BAD_${v.key.toUpperCase()}`,"look",`${v.label}: ${v.reason}`);for(let v of d.missing)i("health",`HEALTH_MISSING_${v.key.toUpperCase()}`,"note",`${v.label}: ${v.reason}`)}let ge=s("held_back");if(l(ge)){let d=Oe(t,n.held_back);d===null?i("geek_record","HELD_BACK_UNREADABLE","note","The held-back items cannot be read right now."):d.length&&i("geek_record","HELD_BACK","note","Some items are held back.")}let U=s("fallback_status");if(l(U))if(U.status!=="ok")i("geek_profile","PROFILE_UNREADABLE","note","The saved profile state cannot be read right now.");else switch(U.state){case"Ready":break;case"Drifted":i("geek_profile","PROFILE_DRIFT","look","The inverter no longer matches the saved profile.");break;case"Invalidated":i("geek_profile","PROFILE_INVALID","look","The saved profile is not valid.");break;case"Not Captured":i("geek_profile","PROFILE_NEVER_SAVED","note","No saved profile has been reviewed yet.");break;case"Blocked":i("geek_profile","PROFILE_BLOCKED","look","The saved profile is blocked.");break;default:i("geek_profile","PROFILE_CHECK","note","The saved profile needs a look.")}o.profile?.candidateReady===!0&&i("geek_profile","PROFILE_CANDIDATE_READY","note","A new saved profile is ready to review."),o.profile?.neverReviewed===!0&&i("geek_profile","PROFILE_NEVER_REVIEWED","note","The saved profile has never been reviewed.");let X=Un.flatMap(d=>r.filter(v=>v.scope===d)),K=Object.fromEntries(Un.map(d=>[d,X.filter(v=>v.scope===d)])),Ee=Object.fromEntries(Un.map(d=>[d,K[d].some(v=>v.opens&&v.severity!=="info")]));for(let d of["charging","exporting"])K[d].some(v=>v.code.endsWith("_RUNNING"))&&(Ee[d]=!0);let ne="info";for(let d of X)pi(d.severity)>pi(ne)&&(ne=d.severity);return{items:X,byScope:K,open:Ee,stopped:X.some(d=>d.severity==="stop"),worst:ne,unreadable:a}}var Le=t=>typeof t=="number"&&Number.isFinite(t);function As(t,e,n,o){if(!Le(t)||!Le(e)||!Le(n)||!Le(o)||t<0||t>100||e<0||e>100||n<=0||n>1e3||o<=0||o>100)return null;let a=Math.max(0,t-e)/100*n*Math.sqrt(o/100);return Math.floor(a*10+1e-9)/10}function Ms(t,e){return!Le(t)||!Le(e)||t<0||e<0?null:Math.round(t*e/100*100)/100}var Ts=t=>t===null?ae("--"):pn(ae(t.toFixed(1),"kWh"));function mi(t,e,n,o,r){let a=As(t,e,n,o),i=Ms(a,r);return{kwh:a,kwhText:a===null?"--":Ts(a).text,gbp:i,gbpText:i===null?null:pn(jo(i)).text}}var cu=Object.freeze({PROPOSED:{kind:"PROPOSED",label:"Proposed",icon:"mdi:lightbulb-outline",meaning:"Proposed: shown for review, not armed and not applied."},ARMED:{kind:"ARMED",label:"Armed",icon:"mdi:shield-check-outline",meaning:"Armed: scheduled and waiting to start, not yet running."},EXECUTING:{kind:"EXECUTING",label:"Executing",icon:"mdi:progress-clock",meaning:"Executing: a session is running now and no read-back has confirmed this value yet."},APPLIED_VERIFIED:{kind:"APPLIED_VERIFIED",label:"Applied and verified",icon:"mdi:check-circle-outline",meaning:"Applied and verified: a read-back from the system equals this value."},MISMATCH:{kind:"MISMATCH",label:"Mismatch",icon:"mdi:alert-circle-outline",meaning:"Mismatch: what the system reports differs from the intended value."},UNKNOWN:{kind:"UNKNOWN",label:"Unknown",icon:"mdi:help-circle-outline",meaning:"Unknown: this cannot be read, so no value is shown."}});var Dt={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function hi(t){let e=Dt.effective_reserve;if(t[e]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(Pe(t,e)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let n=ot(t,e);return n===null||n<Ln||n>$n?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+Ln+" to "+$n}:{known:!0,value:n,reason:""}}var gi=Dt.effective_reserve,at=Dt.export_hold;function Lt(t){let e=hi(t);if(!e.known||e.value===null)return{pct:null,markText:ye.unreadable,plainText:ye.unreadable};let n=String(Math.round(e.value));return{pct:e.value,markText:A(ye.mark,{n}),plainText:A(ye.plain,{n})}}function bi(t,e){return t===null?ke.reserveUnreadable:e===null?ke.stopUnreadable:e<t?A(ke.stopBelowReserve,{n:String(Math.round(t))}):null}var ce=(t,e,n,o,r,a=null)=>({key:t,label:e,text:n,kind:o,state:r,note:a}),$t=t=>t==="--"?"unknown":"known";function vi(t,e){let n=e.sources??{};if(n.telemetry_online&&tt(t,n.telemetry_online)!==!0)return null;let o=me(t,n.grid_power);return o===null?null:Math.max(0,-o)}function _i(t,e,n){let o=t.sources??{},r=n.state,a=n.schedule,i,c=[];switch(r){case"planned":i=A(S.plannedHeadline,{when:a.startText,kw:j(a.powerW),stop:V(a.stopSoc),dur:pe(a.durationMin)}),c.push(a.startsIn?A(S.plannedDetail,{t:a.startsIn}):S.plannedStarting);break;case"running":{let h=n.countdown,k={level:V(n.batterySoc),stop:V(n.latchedStopSoc),left:h??""};n.latchedPowerW===null?(i=A(h?S.runningHeadlineNoTarget:S.runningHeadlineNoTargetNoLeft,k),c.push(S.runningTargetMissing)):i=A(h?S.runningHeadline:S.runningHeadlineNoLeft,{...k,kw:j(n.latchedPowerW)}),c.push(S.runningDetail);let N=vi(e,t);N!==null&&c.push(A(S.runningActual,{kw:j(N)}));break}case"held":{let h=yt(n);i=A(S.heldHeadline,{reason:h.reason}),c.push(S.heldDetail,...h.extra);break}case"stopped":i=A(S.stoppedHeadline,{why:n.lastEnd.words??"ended"}),c.push(S.stoppedDetail);break;case"needs_you":i=S.needsYouHeadline,c.push(S.needsYouDetail),n.failureLine&&c.push(n.failureLine);break;case"unknown":i=S.unknownHeadline,c.push(S.unknownDetail);break;default:i=S.idleHeadline,c.push(S.idleDetail),!n.startable&&n.startOffWhy&&c.push(A(ai.detail,{why:n.startOffWhy})),n.lastEnd.kind==="normal"&&n.lastEnd.words&&c.push(A(S.idleLastEnded,{why:n.lastEnd.words}))}let s=[],l=Lt(e);if(r!=="needs_you"&&r!=="unknown"){let h=r==="running",k=n.fields.find(E=>E.key==="stop_soc"),N=h?n.latchedStopSoc:k?.value??null,$=n.batterySoc;if(s.push(ce("battery",D.batteryNow,V($),"Measured",$t(V($)))),h){s.push(ce("stop",D.stopLevel,V(n.latchedStopSoc),"Reported",$t(V(n.latchedStopSoc))));let E=n.latchedPowerW===null?"--":j(n.latchedPowerW);s.push(ce("power",D.exportPower,E,"Reported",$t(E),E==="--"?S.runningTargetMissing:null)),s.push(ce("timeLeft",D.timeLeft,n.countdown??"--","Reported",n.countdown===null?"unknown":"known"));let J=vi(e,t),Q=J===null?"--":j(J);s.push(ce("actual",D.actualExport,Q,"Measured",$t(Q),D.meterReading))}let M=mi($,N,me(e,o.battery_capacity),me(e,o.round_trip),me(e,o.export_rate));s.push(ce("energy",D.energyToStop,M.kwh===null?"--":M.kwhText,"Estimate",M.kwh===null?"unknown":"estimate",M.kwh===null?D.noEnergy:null)),M.kwh!==null&&s.push(M.gbpText===null?ce("worth",D.worth,"--","Estimate","unknown",D.noRate):ce("worth",D.worth,M.gbpText,"Estimate","estimate",D.worthNote)),!h&&n.lastEnd.words&&s.push(ce("lastEnded",D.lastEnded,n.lastEnd.words,"Reported","known"))}let u=r==="running"&&n.batterySoc!==null&&n.latchedStopSoc!==null?{level:n.batterySoc,stop:n.latchedStopSoc,reserve:l.pct,aria:A(D.barAria,{level:String(Math.round(n.batterySoc)),stop:String(Math.round(n.latchedStopSoc))})+(l.pct===null?"":A(D.barAriaReserve,{res:String(Math.round(l.pct))}))}:null,p={plan_export_hold:at};o.recovery_latch&&(p.recovery_latch=o.recovery_latch),o.export_control_state&&(p.export_control_state=o.export_control_state),o.dump_recovery_state&&(p.dump_recovery_state=o.dump_recovery_state);let x=fi(e,{ids:p}),_=x.open.exporting||n.armed||["planned","running","held","needs_you","stopped"].includes(r);return{state:r,reserveShort:r==="idle"?S.idleReserve:null,pill:r==="idle"?n.armed?it.armed:n.startable?it.idle:it.idleNotReady:it[r],headline:i,detail:c,figures:s,bar:u,reserve:l,autoOpen:_,forcedOpen:r==="running"||r==="needs_you",attentionOpen:x.open.exporting}}function Hn(t,e,n){if(t.state==="running")return m`<div class="ecco-panel-stack" data-panel="dump" data-state="running">${er(t,e)}</div>`;if(t.state==="needs_you"||t.state==="unknown")return m`<div class="ecco-panel-stack" data-panel="dump" data-state=${t.state}></div>`;if(t.state==="held")return m`
      <div class="ecco-panel-stack" data-panel="dump" data-state="held">
        ${Zo(t)} ${gn(t,e,n.bannerLine)} ${hn(e)}
        ${t.armed?bn(t,e,{arm:R.armDump}):f}
      </div>
    `;let o=t.schedule.configured,r=o&&e.mode==="later",a=t.fields.find(h=>h.key==="power"),i=t.fields.find(h=>h.key==="stop_soc"),c=t.fields.find(h=>h.key==="duration"),s=n.reserve??null,l=(h,k)=>s&&s.pct!==null&&s.pct>=h&&s.pct<=k?{pct:Qo(s.pct,h,k),text:s.text??""}:null,u=(h,k)=>l(h,k)===null&&s?.plainText?s.plainText:null,p=m`
    <div class="ecco-panel-stack" data-panel="now">
      ${a?Ce({field:a,label:R.exportPower,format:j,tag:R.setByYou,io:e}):f}
      ${i?Ce({field:i,label:R.stopLevel,format:V,tag:R.setByYou,mark:l(i.min,i.max),note:u(i.min,i.max),io:e}):f}
      ${n.afterStop??f}
      ${c?mn(c,R.duration,pe,e):f}
      ${bn(t,e,{arm:R.armDump})}
    </div>
  `,x={schedule_power:R.scheduledExportPower,schedule_stop_soc:R.scheduledStopLevel,schedule_duration:R.scheduledDuration},_=t.schedule.fields.map(h=>{let k=x[h.key]??"";return h.key==="schedule_duration"?mn(h,k,pe,e):h.key==="schedule_stop_soc"?Ce({field:h,label:k,format:V,tag:R.setByYou,mark:l(h.min,h.max),note:u(h.min,h.max),io:e}):Ce({field:h,label:k,format:j,tag:R.setByYou,io:e})});return m`
    <div class="ecco-panel-stack" data-panel="dump" data-state=${t.state}>
      ${gn(t,e,n.bannerLine)} ${hn(e)}
      ${o?qo(e):f}
      ${r?tr(t,e,{blurb:ie.scheduleDump,fields:_}):p}
      <p class="ecco-panel-note">${ie.settingsSaved}</p>
    </div>
  `}var Os=Io([...Yo,"arrowout","chevron","shield"]),Ns={idle:"ecco-t-ok",planned:"ecco-t-info",running:"ecco-t-info",held:"ecco-t-warn",stopped:"ecco-t-neutral",needs_you:"ecco-t-alert",unknown:"ecco-t-neutral"};function Ps(t){return t.state==="estimate"&&t.text.startsWith("about ")?m`<span class="ecco-sr">about </span>${t.text.slice(6)}`:m`${t.text}`}function wi(t){return t.length?m`
    <div class="ecco-panel-stack" data-section="figures">
      ${t.map(e=>m`
          <div class="ecco-field__row" data-figure=${e.key}>
            <span class="ecco-field__k">${e.label}${e.kind?m` <span class="ecco-kind">${e.kind}${e.note?`, ${e.note}`:""}</span>`:e.note?m` <span class="ecco-kind">${e.note}</span>`:f}</span>
            <span class="ecco-field__v ecco-value" data-state=${e.state}>${Ps(e)}</span>
          </div>
        `)}
    </div>
  `:f}function yi(t){let e=n=>Math.max(0,Math.min(100,n));return m`
    <div class="ecco-slider-wrap" data-figure="level-bar">
      <div class="ecco-bar" role="img" aria-label=${t.aria}><i style=${`--v:${e(t.level).toFixed(1)}`}></i></div>
      <i class="ecco-slider__mark ecco-level-stop" style=${`--ecco-mark:${e(t.stop).toFixed(1)}`} aria-hidden="true"></i>
      ${t.reserve===null?f:m`<i class="ecco-slider__mark" style=${`--ecco-mark:${e(t.reserve).toFixed(1)}`} aria-hidden="true"></i>`}
    </div>
  `}var Vn=()=>m`
  <div class="ecco-held" role="note" data-notice="reserve">
    ${Z("shield")}
    <p class="ecco-panel-banner__line" data-safety="reserve-line">${ye.line}</p>
  </div>
`;function Is(t){let e=t.schedule;return A(S.plannedHeadline,{when:e.startText,kw:j(e.powerW),stop:V(e.stopSoc),dur:pe(e.durationMin)})}function xi(t){let{view:e,vm:n,io:o}=t,r=(e.state==="idle"||e.state==="planned"||e.state==="stopped")&&o.mode==="now",a={reserve:{pct:e.reserve.pct,text:e.reserve.markText,plainText:e.reserve.plainText},afterStop:r?Vn():f,bannerLine:Is},i=Ns[e.state]??"ecco-t-neutral";return m`
    <div class="ecco-master__head">
      <span class="ecco-icon-badge ecco-master__b">${Z("arrowout")}</span>
      <p class="ecco-master__title">${Fn.title}</p>
      <div class="ecco-master__main">
        <p class="ecco-master__headline" role=${e.state==="needs_you"?"alert":f} data-headline>${e.headline}</p>
        <p class="ecco-master__sub" data-detail>${[...e.detail,...!t.open&&e.reserveShort?[e.reserveShort]:[]].join(" ")}</p>
      </div>
      <div class="ecco-master__ctl">
        <span class="ecco-pill ecco-pill--sm ${i}" data-pill>${e.state==="running"?m`<span class="ecco-pill__dot"></span>`:f}${e.pill}</span>
        <button
          type="button"
          class="ecco-master__x"
          data-act="toggle"
          aria-expanded=${t.open?"true":"false"}
          aria-controls="ecco-export-body"
          aria-label=${t.open?Pt.collapse:Pt.expand}
          ?disabled=${e.forcedOpen}
          @click=${()=>t.onToggle()}
        >
          ${Z("chevron")}
        </button>
      </div>
    </div>
    ${t.open?t.fold?Ds(t,t.fold,a,r):m`<div class="ecco-master__body" id="ecco-export-body" data-section="body">
          ${e.bar?yi(e.bar):f} ${wi(e.figures)} ${Hn(n,o,a)} ${r?f:Vn()}
        </div>`:f}
  `}function Ds(t,e,n,o){let{view:r,vm:a,io:i}=t,c=e.head.mode==="folded",s=c?{...n,afterStop:f}:n;return m`<div class="ecco-master__body" id="ecco-export-body" data-section="body">
    ${r.bar?yi(r.bar):f} ${wi(r.figures)} ${Eo(m,f,e.head,Hn(a,i,s),e.onToggle)} ${c||!o?Vn():f}
  </div>`}function ki(t){let e=m`${bt(Os)}`,n=Pt.group;return(t.cfg.surface??"flat")==="flat"?m`<ha-card class="ecco-scope ecco-card ecco-master ecco-a-dump" role="group" aria-label=${n} ?data-open=${t.open}>${e}${xi(t)}</ha-card>`:m`<section class="ecco-scope ecco-dock ecco-master ecco-a-dump" role="group" aria-label=${n} ?data-open=${t.open}>${e}${xi(t)}</section>`}var Ei=()=>m`<ha-card class="ecco-scope ecco-card ecco-a-dump"><p class="ecco-panel-note" role="status">${Fn.notConfigured}</p></ha-card>`;var Ft=class{constructor(e,n){g(this,"host");g(this,"config",null);g(this,"ctl",null);g(this,"userOpen",null);g(this,"widthPx",()=>null);g(this,"foldUser",null);g(this,"scheduler");this.host=e,this.scheduler=n}setConfig(e){let n=or(e);this.ctl?.dispose(),this.config=n,this.userOpen=null,this.foldUser=null;let o=n.sources??{};this.ctl=new Nt({kind:"dump",config:()=>({dump_to_grid:n.dump_to_grid,free_power:n.free_power}),extra:()=>({start_inhibit:o.start_inhibit,request_ack:o.request_ack,plan_export_hold:at,gentle:n.gentle,gates:rr(n)}),host:this.host,options:(r,a)=>{let i=this.ctl,c=n.dump_to_grid.stop_soc,s=i?i.staged.value("stop_soc",P(r[c]?.state),a):P(r[c]?.state),l=bi(Lt(r).pct,s);if(l!==null)return{startBlock:l};let u=n.dump_to_grid.duration,p=i?i.staged.value("duration",P(r[u]?.state),a):P(r[u]?.state);return{startBlock:ci(r,n.device,a,this.host.timeZone?.(),p)}},scriptRefusal:r=>si[r]??null,scriptResultId:()=>kt.last_result,scheduler:this.scheduler})}ids(){if(!this.config)return[];let e=[];if(this.config.device)for(let n=1;n<=rt;n+=1){let o=Dn(this.config.device,n);e.push(o.time,o.charge)}return ir(this.config,[gi,at,kt.last_result,...e])}compute(){if(!this.config||!this.ctl)return null;let e=this.ctl.vm();if(e===null)return null;let n=_i(this.config,this.host.states(),e),o=this.config.open===!0?!0:this.config.open===!1?!1:null,r=this.ctl.io().attempt.phase,a=r==="refused"||r==="waiting"||r==="no_answer",i=n.forcedOpen?!0:o??this.userOpen??(n.autoOpen||a);return{vm:e,view:n,open:i}}toggle(){let e=this.compute();!e||e.view.forcedOpen||(this.userOpen=!e.open,this.host.requestUpdate())}fold(e){let n=this.config;if(!n||!this.ctl||n.phone_fold!==!0||!e.open)return null;let o=li(e.view,e.vm,this.ctl.io()),r=Ke({enabled:!0,widthPx:this.widthPx(),forced:o.forced,userOpen:this.foldUser});return r==="plain"?null:{head:{id:"export",mode:r,title:Y.title,hint:Y.hint,status:o.status},onToggle:()=>{this.foldUser=ko(this.foldUser,r),this.host.requestUpdate()}}}template(){let e=this.config,n=this.compute();return!e||!this.ctl||!n?Ei():ki({cfg:e,view:n.view,vm:n.vm,io:this.ctl.io(),open:n.open,onToggle:()=>this.toggle(),fold:this.fold(n)})}needsTick(){let e=this.compute();return!!e&&(e.vm.state==="running"||e.vm.state==="planned"||e.vm.schedule.banner)}dispose(){this.ctl?.dispose()}};var Ls=1e3,Wt=class extends ue{constructor(){super();g(this,"_hass");g(this,"_core");g(this,"_gate",new mt);g(this,"_perf",new ht);g(this,"_tick");g(this,"_revision",0);g(this,"_width",null);g(this,"_resize");this._core=new Ft({states:()=>this._hass?.states??{},call:(n,o,r)=>{this._hass?.callService?.(n,o,r)},now:()=>Date.now(),requestUpdate:()=>this.requestUpdate(),timeZone:()=>this._hass?.config?.time_zone}),this._core.widthPx=()=>this._width}static getStubConfig(){return JSON.parse(JSON.stringify(ar))}setConfig(n){this._core.setConfig(n),this._gate.setIds(this._core.ids()),this._revision+=1,this._look(),this.requestUpdate()}set hass(n){this._hass=n,this._core.config&&(this._look(),this._gate.update(n.states,[this._lookKey(),this._revision])&&this.requestUpdate())}get hass(){return this._hass}getCardSize(){return 3}getGridOptions(){return{columns:"full",rows:"auto"}}connectedCallback(){super.connectedCallback(),this._look(),this._resize===void 0&&typeof ResizeObserver<"u"&&(this._resize=new ResizeObserver(()=>this._measure()),this._resize.observe(this)),this._measure()}disconnectedCallback(){super.disconnectedCallback(),this._stopTick(),this._core.dispose(),this._resize?.disconnect(),this._resize=void 0}_measure(){let n=yo(this),o=Ke({enabled:!0,widthPx:this._width,forced:!1,userOpen:null})==="plain",r=Ke({enabled:!0,widthPx:n,forced:!1,userOpen:null})==="plain";this._width=n,o!==r&&this.requestUpdate()}_lookKey(){let n=this._core.config;return`${this.getAttribute("data-ecco-theme")}|${this.getAttribute("data-ecco-perf")}|${n?.surface??"flat"}`}_look(){let n=this._core.config;if(!n)return;Ao(this,this._hass,n,n.surface),Mo(this,n.wall,this.getBoundingClientRect?.().width);let o=typeof window<"u"?window:void 0;To(this,this._perf.resolve(n.perf,bo(o)))}updated(){let n=this._core.needsTick();n&&this._tick===void 0?this._tick=setInterval(()=>this.requestUpdate(),Ls):n||this._stopTick()}_stopTick(){this._tick!==void 0&&clearInterval(this._tick),this._tick=void 0}render(){return this._core.template()}};g(Wt,"styles",[Re(mo),Re(ho),Xo,Re(So),Fe`
      :host {
        display: block;
      }
      /* the shared small pill is tracked at 0.04em; the text-size floor wants 0.06em for 11 px capitals (reported to the design owner) */
      .ecco-pill--sm {
        letter-spacing: 0.06em;
      }
      .ecco-level-stop {
        background: var(--ecco-text);
        box-shadow: 0 0 8px var(--ecco-a-glow);
      }
      :host([data-surface="dock"]),
      :host([data-surface="scene"]) {
        container-type: inline-size;
      }
    `]);typeof customElements<"u"&&!customElements.get(I)&&customElements.define(I,Wt);typeof window<"u"&&(window.customCards=window.customCards??[],window.customCards.push({type:I,name:"ECCO Exporting",description:"Dump to Grid: export stored battery energy to the grid, down to a stop level you choose.",preview:!1}));export{Wt as EccoExportingCard};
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
lit-html/directive.js:
lit-html/directives/unsafe-html.js:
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
*/
