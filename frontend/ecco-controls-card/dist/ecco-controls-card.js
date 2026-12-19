var _o=Object.defineProperty;var Mn=t=>{throw TypeError(t)};var wo=(t,e,n)=>e in t?_o(t,e,{enumerable:!0,configurable:!0,writable:!0,value:n}):t[e]=n;var B=(t,e,n)=>wo(t,typeof e!="symbol"?e+"":e,n),Tn=(t,e,n)=>e.has(t)||Mn("Cannot "+n);var Ut=(t,e,n)=>(Tn(t,e,"read from private field"),n?n.call(t):e.get(t)),Cn=(t,e,n)=>e.has(t)?Mn("Cannot add the same private member more than once"):e instanceof WeakSet?e.add(t):e.set(t,n),Ht=(t,e,n,r)=>(Tn(t,e,"write to private field"),r?r.call(t,n):e.set(t,n),n);var wt=globalThis,xt=wt.ShadowRoot&&(wt.ShadyCSS===void 0||wt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,Vt=Symbol(),Nn=new WeakMap,Ye=class{constructor(e,n,r){if(this._$cssResult$=!0,r!==Vt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=n}get styleSheet(){let e=this.o,n=this.t;if(xt&&e===void 0){let r=n!==void 0&&n.length===1;r&&(e=Nn.get(n)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),r&&Nn.set(n,e))}return e}toString(){return this.cssText}},Xe=t=>new Ye(typeof t=="string"?t:t+"",void 0,Vt),qe=(t,...e)=>{let n=t.length===1?t[0]:e.reduce((r,o,a)=>r+(i=>{if(i._$cssResult$===!0)return i.cssText;if(typeof i=="number")return i;throw Error("Value passed to 'css' function must be a 'css' function result: "+i+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(o)+t[a+1],t[0]);return new Ye(n,t,Vt)},On=(t,e)=>{if(xt)t.adoptedStyleSheets=e.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of e){let r=document.createElement("style"),o=wt.litNonce;o!==void 0&&r.setAttribute("nonce",o),r.textContent=n.cssText,t.appendChild(r)}},Gt=xt?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let n="";for(let r of e.cssRules)n+=r.cssText;return Xe(n)})(t):t;var{is:xo,defineProperty:yo,getOwnPropertyDescriptor:ko,getOwnPropertyNames:Eo,getOwnPropertySymbols:So,getPrototypeOf:Ro}=Object,yt=globalThis,Pn=yt.trustedTypes,Ao=Pn?Pn.emptyScript:"",Mo=yt.reactiveElementPolyfillSupport,Je=(t,e)=>t,Bt={toAttribute(t,e){switch(e){case Boolean:t=t?Ao:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let n=t;switch(e){case Boolean:n=t!==null;break;case Number:n=t===null?null:Number(t);break;case Object:case Array:try{n=JSON.parse(t)}catch{n=null}}return n}},Dn=(t,e)=>!xo(t,e),In={attribute:!0,type:String,converter:Bt,reflect:!1,useDefault:!1,hasChanged:Dn};Symbol.metadata??=Symbol("metadata"),yt.litPropertyMetadata??=new WeakMap;var ue=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,n=In){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(e,n),!n.noAccessor){let r=Symbol(),o=this.getPropertyDescriptor(e,r,n);o!==void 0&&yo(this.prototype,e,o)}}static getPropertyDescriptor(e,n,r){let{get:o,set:a}=ko(this.prototype,e)??{get(){return this[n]},set(i){this[n]=i}};return{get:o,set(i){let s=o?.call(this);a?.call(this,i),this.requestUpdate(e,s,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??In}static _$Ei(){if(this.hasOwnProperty(Je("elementProperties")))return;let e=Ro(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(Je("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Je("properties"))){let n=this.properties,r=[...Eo(n),...So(n)];for(let o of r)this.createProperty(o,n[o])}let e=this[Symbol.metadata];if(e!==null){let n=litPropertyMetadata.get(e);if(n!==void 0)for(let[r,o]of n)this.elementProperties.set(r,o)}this._$Eh=new Map;for(let[n,r]of this.elementProperties){let o=this._$Eu(n,r);o!==void 0&&this._$Eh.set(o,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let n=[];if(Array.isArray(e)){let r=new Set(e.flat(1/0).reverse());for(let o of r)n.unshift(Gt(o))}else e!==void 0&&n.push(Gt(e));return n}static _$Eu(e,n){let r=n.attribute;return r===!1?void 0:typeof r=="string"?r:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,n=this.constructor.elementProperties;for(let r of n.keys())this.hasOwnProperty(r)&&(e.set(r,this[r]),delete this[r]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return On(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,n,r){this._$AK(e,r)}_$ET(e,n){let r=this.constructor.elementProperties.get(e),o=this.constructor._$Eu(e,r);if(o!==void 0&&r.reflect===!0){let a=(r.converter?.toAttribute!==void 0?r.converter:Bt).toAttribute(n,r.type);this._$Em=e,a==null?this.removeAttribute(o):this.setAttribute(o,a),this._$Em=null}}_$AK(e,n){let r=this.constructor,o=r._$Eh.get(e);if(o!==void 0&&this._$Em!==o){let a=r.getPropertyOptions(o),i=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:Bt;this._$Em=o;let s=i.fromAttribute(n,a.type);this[o]=s??this._$Ej?.get(o)??s,this._$Em=null}}requestUpdate(e,n,r,o=!1,a){if(e!==void 0){let i=this.constructor;if(o===!1&&(a=this[e]),r??=i.getPropertyOptions(e),!((r.hasChanged??Dn)(a,n)||r.useDefault&&r.reflect&&a===this._$Ej?.get(e)&&!this.hasAttribute(i._$Eu(e,r))))return;this.C(e,n,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,n,{useDefault:r,reflect:o,wrapped:a},i){r&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,i??n??this[e]),a!==!0||i!==void 0)||(this._$AL.has(e)||(this.hasUpdated||r||(n=void 0),this._$AL.set(e,n)),o===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[o,a]of this._$Ep)this[o]=a;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[o,a]of r){let{wrapped:i}=a,s=this[o];i!==!0||this._$AL.has(o)||s===void 0||this.C(o,void 0,a,s)}}let e=!1,n=this._$AL;try{e=this.shouldUpdate(n),e?(this.willUpdate(n),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(n)):this._$EM()}catch(r){throw e=!1,this._$EM(),r}e&&this._$AE(n)}willUpdate(e){}_$AE(e){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(e){}firstUpdated(e){}};ue.elementStyles=[],ue.shadowRootOptions={mode:"open"},ue[Je("elementProperties")]=new Map,ue[Je("finalized")]=new Map,Mo?.({ReactiveElement:ue}),(yt.reactiveElementVersions??=[]).push("2.1.2");var Jt=globalThis,Ln=t=>t,kt=Jt.trustedTypes,$n=kt?kt.createPolicy("lit-html",{createHTML:t=>t}):void 0,Gn="$lit$",we=`lit$${Math.random().toFixed(9).slice(2)}$`,Bn="?"+we,To=`<${Bn}>`,Ae=document,Ze=()=>Ae.createComment(""),et=t=>t===null||typeof t!="object"&&typeof t!="function",Qt=Array.isArray,Co=t=>Qt(t)||typeof t?.[Symbol.iterator]=="function",Kt=`[ 	
\f\r]`,Qe=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,Fn=/-->/g,Wn=/>/g,Se=RegExp(`>|${Kt}(?:([^\\s"'>=/]+)(${Kt}*=${Kt}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Un=/'/g,Hn=/"/g,Kn=/^(?:script|style|textarea|title)$/i,Zt=t=>(e,...n)=>({_$litType$:t,strings:e,values:n}),T=Zt(1),qi=Zt(2),Ji=Zt(3),pe=Symbol.for("lit-noChange"),S=Symbol.for("lit-nothing"),Vn=new WeakMap,Re=Ae.createTreeWalker(Ae,129);function zn(t,e){if(!Qt(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return $n!==void 0?$n.createHTML(e):e}var No=(t,e)=>{let n=t.length-1,r=[],o,a=e===2?"<svg>":e===3?"<math>":"",i=Qe;for(let s=0;s<n;s++){let c=t[s],d,l,p=-1,b=0;for(;b<c.length&&(i.lastIndex=b,l=i.exec(c),l!==null);)b=i.lastIndex,i===Qe?l[1]==="!--"?i=Fn:l[1]!==void 0?i=Wn:l[2]!==void 0?(Kn.test(l[2])&&(o=RegExp("</"+l[2],"g")),i=Se):l[3]!==void 0&&(i=Se):i===Se?l[0]===">"?(i=o??Qe,p=-1):l[1]===void 0?p=-2:(p=i.lastIndex-l[2].length,d=l[1],i=l[3]===void 0?Se:l[3]==='"'?Hn:Un):i===Hn||i===Un?i=Se:i===Fn||i===Wn?i=Qe:(i=Se,o=void 0);let m=i===Se&&t[s+1].startsWith("/>")?" ":"";a+=i===Qe?c+To:p>=0?(r.push(d),c.slice(0,p)+Gn+c.slice(p)+we+m):c+we+(p===-2?s:m)}return[zn(t,a+(t[n]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),r]},tt=class t{constructor({strings:e,_$litType$:n},r){let o;this.parts=[];let a=0,i=0,s=e.length-1,c=this.parts,[d,l]=No(e,n);if(this.el=t.createElement(d,r),Re.currentNode=this.el.content,n===2||n===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(o=Re.nextNode())!==null&&c.length<s;){if(o.nodeType===1){if(o.hasAttributes())for(let p of o.getAttributeNames())if(p.endsWith(Gn)){let b=l[i++],m=o.getAttribute(p).split(we),h=/([.?@])?(.*)/.exec(b);c.push({type:1,index:a,name:h[2],strings:m,ctor:h[1]==="."?jt:h[1]==="?"?Yt:h[1]==="@"?Xt:Ie}),o.removeAttribute(p)}else p.startsWith(we)&&(c.push({type:6,index:a}),o.removeAttribute(p));if(Kn.test(o.tagName)){let p=o.textContent.split(we),b=p.length-1;if(b>0){o.textContent=kt?kt.emptyScript:"";for(let m=0;m<b;m++)o.append(p[m],Ze()),Re.nextNode(),c.push({type:2,index:++a});o.append(p[b],Ze())}}}else if(o.nodeType===8)if(o.data===Bn)c.push({type:2,index:a});else{let p=-1;for(;(p=o.data.indexOf(we,p+1))!==-1;)c.push({type:7,index:a}),p+=we.length-1}a++}}static createElement(e,n){let r=Ae.createElement("template");return r.innerHTML=e,r}};function Pe(t,e,n=t,r){if(e===pe)return e;let o=r!==void 0?n._$Co?.[r]:n._$Cl,a=et(e)?void 0:e._$litDirective$;return o?.constructor!==a&&(o?._$AO?.(!1),a===void 0?o=void 0:(o=new a(t),o._$AT(t,n,r)),r!==void 0?(n._$Co??=[])[r]=o:n._$Cl=o),o!==void 0&&(e=Pe(t,o._$AS(t,e.values),o,r)),e}var zt=class{constructor(e,n){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:n},parts:r}=this._$AD,o=(e?.creationScope??Ae).importNode(n,!0);Re.currentNode=o;let a=Re.nextNode(),i=0,s=0,c=r[0];for(;c!==void 0;){if(i===c.index){let d;c.type===2?d=new nt(a,a.nextSibling,this,e):c.type===1?d=new c.ctor(a,c.name,c.strings,this,e):c.type===6&&(d=new qt(a,this,e)),this._$AV.push(d),c=r[++s]}i!==c?.index&&(a=Re.nextNode(),i++)}return Re.currentNode=Ae,o}p(e){let n=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(e,r,n),n+=r.strings.length-2):r._$AI(e[n])),n++}},nt=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,n,r,o){this.type=2,this._$AH=S,this._$AN=void 0,this._$AA=e,this._$AB=n,this._$AM=r,this.options=o,this._$Cv=o?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,n=this._$AM;return n!==void 0&&e?.nodeType===11&&(e=n.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,n=this){e=Pe(this,e,n),et(e)?e===S||e==null||e===""?(this._$AH!==S&&this._$AR(),this._$AH=S):e!==this._$AH&&e!==pe&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Co(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==S&&et(this._$AH)?this._$AA.nextSibling.data=e:this.T(Ae.createTextNode(e)),this._$AH=e}$(e){let{values:n,_$litType$:r}=e,o=typeof r=="number"?this._$AC(e):(r.el===void 0&&(r.el=tt.createElement(zn(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===o)this._$AH.p(n);else{let a=new zt(o,this),i=a.u(this.options);a.p(n),this.T(i),this._$AH=a}}_$AC(e){let n=Vn.get(e.strings);return n===void 0&&Vn.set(e.strings,n=new tt(e)),n}k(e){Qt(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,r,o=0;for(let a of e)o===n.length?n.push(r=new t(this.O(Ze()),this.O(Ze()),this,this.options)):r=n[o],r._$AI(a),o++;o<n.length&&(this._$AR(r&&r._$AB.nextSibling,o),n.length=o)}_$AR(e=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);e!==this._$AB;){let r=Ln(e).nextSibling;Ln(e).remove(),e=r}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},Ie=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,n,r,o,a){this.type=1,this._$AH=S,this._$AN=void 0,this.element=e,this.name=n,this._$AM=o,this.options=a,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=S}_$AI(e,n=this,r,o){let a=this.strings,i=!1;if(a===void 0)e=Pe(this,e,n,0),i=!et(e)||e!==this._$AH&&e!==pe,i&&(this._$AH=e);else{let s=e,c,d;for(e=a[0],c=0;c<a.length-1;c++)d=Pe(this,s[r+c],n,c),d===pe&&(d=this._$AH[c]),i||=!et(d)||d!==this._$AH[c],d===S?e=S:e!==S&&(e+=(d??"")+a[c+1]),this._$AH[c]=d}i&&!o&&this.j(e)}j(e){e===S?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},jt=class extends Ie{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===S?void 0:e}},Yt=class extends Ie{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==S)}},Xt=class extends Ie{constructor(e,n,r,o,a){super(e,n,r,o,a),this.type=5}_$AI(e,n=this){if((e=Pe(this,e,n,0)??S)===pe)return;let r=this._$AH,o=e===S&&r!==S||e.capture!==r.capture||e.once!==r.once||e.passive!==r.passive,a=e!==S&&(r===S||o);o&&this.element.removeEventListener(this.name,this,r),a&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},qt=class{constructor(e,n,r){this.element=e,this.type=6,this._$AN=void 0,this._$AM=n,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(e){Pe(this,e)}};var Oo=Jt.litHtmlPolyfillSupport;Oo?.(tt,nt),(Jt.litHtmlVersions??=[]).push("3.3.3");var jn=(t,e,n)=>{let r=n?.renderBefore??e,o=r._$litPart$;if(o===void 0){let a=n?.renderBefore??null;r._$litPart$=o=new nt(e.insertBefore(Ze(),a),a,void 0,n??{})}return o._$AI(t),o};var en=globalThis,xe=class extends ue{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=jn(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return pe}};xe._$litElement$=!0,xe.finalized=!0,en.litElementHydrateSupport?.({LitElement:xe});var Po=en.litElementPolyfillSupport;Po?.({LitElement:xe});(en.litElementVersions??=[]).push("4.2.2");var Yn=`:host,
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
`,Xn=`.ecco-scope {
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
`;function Io(t,e){return e.map(n=>n&&t?t[n]:void 0)}function Do(t,e){if(!t||!e||t.length!==e.length)return!1;for(let n=0;n<t.length;n+=1)if(!Object.is(t[n],e[n]))return!1;return!0}var Et=class{constructor(e=[]){B(this,"ids");B(this,"last",null);this.ids=e}setIds(e){this.ids=e,this.last=null}update(e,n=[]){let r=[...Io(e,this.ids),...n];return Do(this.last,r)?!1:(this.last=r,!0)}reset(){this.last=null}};function qn(t){return t==="low"||t==="full"?t:"auto"}function Lo(t){let e=[];t.reducedTransparency===!0&&e.push("reduced-transparency"),typeof t.deviceMemory=="number"&&Number.isFinite(t.deviceMemory)&&t.deviceMemory<=2&&e.push("device-memory"),typeof t.hardwareConcurrency=="number"&&Number.isFinite(t.hardwareConcurrency)&&t.hardwareConcurrency<=4&&e.push("hardware-threads");let n=t.frameMs;return n&&n.length>=2&&n.slice(0,2).every(r=>typeof r=="number"&&Number.isFinite(r)&&r>50)&&e.push("slow-frames"),e}function $o(t,e={}){let n=qn(t);return n==="low"||n==="full"?n:Lo(e).length?"low":"full"}var Me,St=class{constructor(){Cn(this,Me,!1)}resolve(e,n={}){let r=qn(e);return r!=="auto"?(Ht(this,Me,!1),r):($o("auto",n)==="low"&&Ht(this,Me,!0),Ut(this,Me)?"low":"full")}get isLow(){return Ut(this,Me)}};Me=new WeakMap;function Jn(t){let e={};if(!t)return e;try{typeof t.matchMedia=="function"&&(e.reducedTransparency=!!t.matchMedia("(prefers-reduced-transparency: reduce)").matches)}catch{}let n=t.navigator;return n&&(typeof n.deviceMemory=="number"&&(e.deviceMemory=n.deviceMemory),typeof n.hardwareConcurrency=="number"&&(e.hardwareConcurrency=n.hardwareConcurrency)),e}function Qn(t){return t==="scene"||t==="dock"?t:"flat"}function Fo(t){return t==="light"||t==="dark"?t:"auto"}function Wo(t,e,n){if(Qn(n!==void 0?n:e?.surface)!=="flat")return"dark";let o=Fo(e?.theme!==void 0?e.theme:e?.ecco_theme);return o==="light"||o==="dark"?o:t?.themes?.darkMode===!1?"light":"dark"}function rt(t,e,n){n===null?t.getAttribute(e)!==null&&t.removeAttribute(e):t.getAttribute(e)!==n&&t.setAttribute(e,n)}function Zn(t,e,n,r){let o=Qn(r!==void 0?r:n?.surface),a=Wo(e,n,o);return rt(t,"data-ecco-theme",a),rt(t,"data-surface",o),rt(t,"data-ecco-motion",n?.motion==="off"?"off":null),a}var Uo=1600;function Ho(t,e){return t===!0?"wall":t===!1?"normal":typeof e=="number"&&Number.isFinite(e)&&e>=Uo?"wall":"normal"}function er(t,e,n){if(e!==!0&&e!==!1&&t.getAttribute("data-surface")==="dock")return t.getAttribute("data-ecco-density")==="wall"?"wall":"normal";let r=Ho(e,n);return rt(t,"data-ecco-density",r==="wall"?"wall":null),r}function tr(t,e){rt(t,"data-ecco-perf",e==="low"?"low":"full")}var nr={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},rr=t=>(...e)=>({_$litDirective$:t,values:e}),Rt=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,n,r){this._$Ct=e,this._$AM=n,this._$Ci=r}_$AS(e,n){return this.update(e,n)}update(e,n){return this.render(...n)}};var ot=class extends Rt{constructor(e){if(super(e),this.it=S,e.type!==nr.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(e){if(e===S||e==null)return this._t=void 0,this.it=e;if(e===pe)return e;if(typeof e!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(e===this.it)return this._t;this.it=e;let n=[e];return n.raw=n,this._t={_$litType$:this.constructor.resultType,strings:n,values:[]}}};ot.directiveName="unsafeHTML",ot.resultType=1;var At=rr(ot);var tn={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",shield:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3z",shieldcheck:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",bolt:"M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",calendar:"M5 5.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1zM4 10h16M8 3.5v4M16 3.5v4",info:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5.5M12 7.6v.01",check:"M5 12.5l4.5 4.5L19 7.5",stop:"M8.3 3h7.4L21 8.3v7.4L15.7 21H8.3L3 15.7V8.3L8.3 3zM9.5 9.5h5v5h-5z",gauge:"M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",sparkle:"M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",chart:"M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",lock:"M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3M12 14.5v2.5",undo:"M9 6L4 11l5 5M4 11h9a6 6 0 0 1 6 6v1",bell:"M6 17v-6a6 6 0 0 1 12 0v6l1.5 2h-15L6 17zM10 21h4",eye:"M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",arrowin:"M12 4v12M7 11l5 5 5-5M5 20h14",arrowout:"M12 20V8M7 13l5-5 5 5M5 4h14",close:"M6 6l12 12M18 6L6 18",cloud:"M7.5 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.3 1.7 3.6 3.6 0 0 1-.6 7.26H7.5z",sliders:"M4 7h8M16 7h4M4 17h4M12 17h8M14 4.5v5M10 14.5v5",play:"M8 5.5v13l11-6.5L8 5.5z",pause:"M8.5 5.5v13M15.5 5.5v13",menu:"M4 7h16M4 12h16M4 17h16",plus:"M12 5v14M5 12h14",minus:"M5 12h14",back:"M19 12H6M11 6l-6 6 6 6"},ys=Object.freeze(Object.keys(tn)),or=t=>typeof t=="string"&&Object.prototype.hasOwnProperty.call(tn,t),ar=t=>`i-${t}`;function ir(t){let e=new Set,n="";for(let r of t){if(!or(r))throw new RangeError(`unknown icon name: ${String(r)}`);e.has(r)||(e.add(r),n+=`<symbol id="${ar(r)}" viewBox="0 0 24 24"><path d="${tn[r]}"/></symbol>`)}return`<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">${n}</svg>`}function nn(t,e={}){if(!or(t))throw new RangeError(`unknown icon name: ${String(t)}`);return`<svg class="${["ecco-icon",e.size?`ecco-icon--${e.size}`:"",e.cls&&/^[A-Za-z0-9_ -]+$/.test(e.cls)?e.cls:""].filter(Boolean).join(" ")}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#${ar(t)}"/></svg>`}function De(t,e=200){let n=String(t??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>e?`${n.slice(0,Math.max(0,e-3))}...`:n}var re=(...t)=>t.join(""),As=[re("Partial protection"," only"),re("can still"," be pressed"),re("firmware gate (a"," flash"),re("Fallback"," V1"),re("in ","V1"),re("Known","-Good"),re("OPEN THE SAFETY"," TAB"),re("Observe"," only"),re("Backup"," reserve"),re("failback"," shadow"),re("Stage"," A")];var Vo=["registers?","modbus","leases?","snapshots?","transactions?","watchdog","soc","pv","ct","f4","dead-?man","failback","v1","known-good","fallback","tou","write-enable","profile v2"],Go=["SHADOW","END","Force","Accept"],Bo="sensor|binary_sensor|button|switch|input_boolean|input_number|input_select|input_text|input_datetime|input_button|script|automation|number|select|text|datetime|light|climate|weather|sun|person|update|event|time|date|counter|timer|scene|media_player|calendar|fan|cover|lock|siren|vacuum|water_heater",Ms=new RegExp(`\\b(?:${Bo})\\.[a-z0-9_]{3,}\\b`,"g"),Ts=new RegExp(`\\b(?:${Vo.join("|")})\\b`,"gi"),Cs=new RegExp(`\\b(?:${Go.join("|")})\\b`,"g");var rn="an override is on";var cr={hold_battery:"Hold battery is on",skip_tonight:"Skip tonight is on",prepare_power_cut:"Prepare for power cut is on"};var on={unreadable:"the stop level cannot be read",belowReserve:"the stop level is below your reserve"};var Ko="no reading available";function dr(t,e,n,r,o){return{n:t,unit:e,state:n,reason:r,text:o,hasValue:n==="known"||n==="estimate"||n==="stale"}}var zo=(t,e)=>e?`${t} ${e}`:t;function lr(t,e=""){return dr(t,e,"known","",zo(t,e))}function jo(t,e={}){let n=De(t,180)||Ko,r=e.dashes?"--":"Not available";return dr(r,"",e.state==="unknown"?"unknown":"unavailable",n,`${r}: ${n}`)}var Yo=t=>typeof t=="number"&&Number.isFinite(t);function ur(t,e={}){if(!Yo(t)||t<0)return jo(e.reason??"no duration available",e);let n=Math.round(t);if(n<60)return lr(String(n),"min");let r=Math.floor(n/60),o=n%60;return lr(o===0?`${r} h`:`${r} h ${o} min`)}var Xo=t=>t.hasValue?t.unit?`${t.n} ${t.unit}`:t.n:"--";var an=t=>Xo(ur(t,{dashes:!0}));function F(t,e){return t.replace(/\{([a-z]+)\}/g,(n,r)=>{let o=e[r];return o==null||o===""?"--":o})}var pr=qe`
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
`;function fe(t){return(Math.round(t)%1440+1440)%1440}function q(t,e){return fe(e-t)}function Le(t){let e=fe(t),n=r=>(r<10?"0":"")+r;return n(Math.floor(e/60))+":"+n(e%60)}function at(t){return Number.isInteger(t)&&t>=0&&t<1440&&t%5===0}var fr=Object.freeze({changeAtMin:0,deltaMin:0});function hr(t){return t.deltaMin!==0}function it(t,e,n){if(n.deltaMin===0||e<=0)return e;let r=q(t,n.changeAtMin);return r>0&&r<e?e-n.deltaMin:e}function mr(t,e){for(let n=0;n<=e;n+=5)if(fe(t+n)<180)return!0;return!1}var ic=Object.freeze({owner:3,intelligence:2,native:1}),sn=["MISMATCH","PROPOSED","ARMED","EXECUTING","APPLIED_VERIFIED"],g=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),me={"charge.targetSoc":{label:"Charge target",unit:"%",min:g.chargeTargetMin,max:g.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:g.bufferMin,max:g.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:g.chargePowerMin,max:g.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:g.stopSocMin,max:g.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:g.exportPowerMin,max:g.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:g.exportDurationMin,max:g.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},$e=Object.freeze(Object.keys(me));function st(t,e){if(!Object.prototype.hasOwnProperty.call(me,t))return{ok:!1,error:"Unknown setting."};let n=me[t];if(typeof e!="number"||!Number.isFinite(e))return{ok:!1,error:n.label+" needs a number."};if(n.time)return at(e)?{ok:!0,value:e}:{ok:!1,error:n.label+" must be a time on the 5-minute grid."};if(e<n.min)return t==="export.stopSoc"?{ok:!1,error:"Stop SOC below "+n.min+" % is not available and is refused, not clamped."}:{ok:!1,error:n.label+" must be at least "+n.min+(n.unit?" "+n.unit:"")+"."};if(e>n.max)return t==="export.stopSoc"?{ok:!1,error:"Stop SOC above "+n.max+" % is not available and is refused, not clamped."}:{ok:!1,error:n.label+" can be at most "+n.max+(n.unit?" "+n.unit:"")+"."};let r=(e-n.min)/n.step;return Math.abs(r-Math.round(r))>1e-9?{ok:!1,error:n.label+" moves in steps of "+n.step+(n.unit?" "+n.unit:"")+"."}:{ok:!0,value:e}}function gr(t,e="owner"){let n={};for(let r of $e){let o=st(r,t[r]);if(!o.ok)throw new Error(r+": "+o.error);n[r]={value:o.value,source:e,revision:1,state:"PROPOSED",observed:null,proposal:null,external:null}}return{revision:1,fields:n}}function Qo(t){return JSON.parse(JSON.stringify(t))}function z(t,e){return{ok:!1,settings:t,error:e,updates:[]}}function he(t,e,n){let r=n==="proposal"?e.proposal?.value:n==="external"?e.external?.value:e.value;return r===void 0?[]:me[t].views.map(a=>({view:a,path:t,kind:n,value:r,state:e.state,preview:e.state!=="APPLIED_VERIFIED"}))}function Mt(t,e){if(!Object.prototype.hasOwnProperty.call(me,e.path))return z(t,"Unknown setting.");let n=Qo(t),r=n.fields[e.path],o=()=>++n.revision;switch(e.type){case"edit":{if(e.expectedRevision!==void 0&&e.expectedRevision!==t.revision)return z(t,"The settings changed (revision "+t.revision+") since this edit was prepared; reload and review.");let a=st(e.path,e.value);return a.ok?r.state==="EXECUTING"?z(t,"An apply is in progress for this setting; it cannot be edited until it ends."):r.external?z(t,"The native side was changed outside ECCO; resolve that first (adopt it or keep the intended value)."):e.source==="intelligence"?a.value===r.value?{ok:!0,settings:t,updates:[]}:(r.proposal={value:a.value,revision:o()},{ok:!0,settings:n,updates:he(e.path,r,"proposal")}):a.value===r.value&&r.source==="owner"?{ok:!0,settings:t,updates:[]}:(r.value=a.value,r.source="owner",r.revision=o(),r.state=r.observed===a.value?"APPLIED_VERIFIED":"PROPOSED",r.proposal&&r.proposal.value===a.value&&(r.proposal=null),{ok:!0,settings:n,updates:he(e.path,r,"value")}):z(t,a.error)}case"adopt-proposal":return r.proposal?r.state==="EXECUTING"?z(t,"An apply is in progress for this setting."):r.external?z(t,"Resolve the external native change first."):(r.value=r.proposal.value,r.source="intelligence",r.proposal=null,r.revision=o(),r.state=r.observed===r.value?"APPLIED_VERIFIED":"PROPOSED",{ok:!0,settings:n,updates:he(e.path,r,"value")}):z(t,"There is no Intelligence proposal to adopt.");case"dismiss-proposal":return r.proposal?(r.proposal=null,o(),{ok:!0,settings:n,updates:[]}):z(t,"There is no Intelligence proposal to dismiss.");case"arm":return r.external?z(t,"Resolve the external native change before arming."):r.state!=="PROPOSED"&&r.state!=="MISMATCH"?z(t,"Only a proposed or mismatched setting can be armed (it is "+r.state+")."):(r.state="ARMED",o(),{ok:!0,settings:n,updates:he(e.path,r,"value")});case"disarm":return r.state!=="ARMED"?z(t,"Only an armed setting can be disarmed."):(r.state="PROPOSED",o(),{ok:!0,settings:n,updates:he(e.path,r,"value")});case"begin":return r.external?z(t,"Resolve the external native change before executing."):r.state!=="ARMED"?z(t,"Only an armed setting can start executing."):(r.state="EXECUTING",o(),{ok:!0,settings:n,updates:he(e.path,r,"value")});case"fail":return r.state!=="EXECUTING"?z(t,"Only an executing setting can fail."):(r.state="MISMATCH",o(),{ok:!0,settings:n,updates:he(e.path,r,"value")});case"readback":{let a=r.observed,i=e.observed;return i!==null&&!Number.isFinite(i)?z(t,"A read-back must be a finite number or null."):i===a?{ok:!0,settings:t,updates:[]}:(r.observed=i,i===null?r.state==="APPLIED_VERIFIED"&&(r.state="PROPOSED"):i===r.value?(r.state="APPLIED_VERIFIED",r.external=null):r.state==="EXECUTING"?r.state="MISMATCH":(r.state==="APPLIED_VERIFIED"||r.state==="MISMATCH"||a!==null&&a!==i)&&(r.external={value:i,revision:n.revision+1},r.state==="APPLIED_VERIFIED"&&(r.state="MISMATCH")),o(),{ok:!0,settings:n,updates:he(e.path,r,r.external?"external":"value")})}case"resolve-external":{if(!r.external)return z(t,"There is no external change to resolve.");if(e.choice==="adopt-native"){let a=st(e.path,r.external.value);if(!a.ok)return z(t,"The native value is outside what ECCO accepts ("+a.error+") and cannot be adopted; keep the intended value.");r.value=r.external.value,r.source="native",r.observed=r.external.value,r.state="APPLIED_VERIFIED"}else r.state="PROPOSED";return r.external=null,r.revision=o(),{ok:!0,settings:n,updates:he(e.path,r,"value")}}default:return z(t,"Unknown action.")}}function br(t,e){let n=sn.length-1;for(let r of e)n=Math.min(n,sn.indexOf(t.fields[r].state));return sn[n]??"MISMATCH"}function Fe(t){if(!Array.isArray(t)||t.length!==g.slots)return{ok:!1,why:"the table does not have six slots"};for(let n of t){if(!n||!at(n.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(n.source!=="Grid"&&n.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(n.powerW)||!Number.isFinite(n.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let e=0;for(let n=0;n<g.slots;n++){let r=t[n].startMin,o=t[(n+1)%g.slots].startMin,a=q(r,o);if(a<g.minSlotMin)return{ok:!1,why:"slot "+(n+1)+" is shorter than 5 minutes"};e+=a}return e!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}function cn(t,e){return t.startMin===e.startMin&&t.powerW===e.powerW&&t.targetSoc===e.targetSoc&&t.source===e.source}function vr(t,e){return t.length===e.length&&t.every((n,r)=>cn(n,e[r]))}var ct=1440/5,_r=t=>t.source+"|"+t.powerW+"|"+t.targetSoc;function Zo(t){let e=[];for(let n=0;n<ct;n++){let r=n*5,o=t[0];for(let a=0;a<t.length;a++){let i=t[a],s=t[(a+1)%t.length];if(q(i.startMin,r)<q(i.startMin,s.startMin)){o=i;break}}e.push({powerW:o.powerW,targetSoc:o.targetSoc,source:o.source,from:null})}return e}function oe(t,e,n,r={}){let o=t.baseline.map(a=>({...a}));return{status:e,reasons:n,slots:o,slotReports:yr(o,o.map(()=>"native-fallback"),t.observed??null),fallback:!0,edits:[],intervals:[],refused:[],slotsNeeded:0,deferredToAfterClockChange:!1,...r}}function yr(t,e,n){return t.map((r,o)=>{let a=n&&n.length===t.length?n[o]:null,i=a===null?"PROPOSED":cn(a,r)?"APPLIED_VERIFIED":"MISMATCH";return{index:o+1,intended:{...r},origin:e[o],observed:a?{...a}:null,state:i}})}function wr(t,e){let n=[];return e.forEach((r,o)=>{let a=t&&t.length===e.length?t[o]:null,i=["startMin","powerW","targetSoc","source"];for(let s of i)(a===null||a[s]!==r[s])&&n.push({slot:o+1,field:s,from:a===null?null:a[s],to:r[s]})}),n}function ea(t){return{powerW:t.powerW,targetSoc:t.targetSoc,source:t.action==="charge"?"Grid":"None",from:t.action}}function ta(t){if(t.action!=="charge"&&t.action!=="export")return"unknown action";if(!at(t.startMin))return t.action+" start is not on the 5-minute grid";if(!Number.isInteger(t.durationMin)||t.durationMin<g.minSlotMin||t.durationMin%5!==0)return t.action+" duration must be a multiple of 5 minutes, at least 5";if(t.durationMin>=1440)return t.action+" cannot cover the whole day";if(t.action==="export"){if(!Number.isInteger(t.targetSoc)||t.targetSoc<g.stopSocMin||t.targetSoc>g.stopSocMax)return"export Stop SOC must be "+g.stopSocMin+"-"+g.stopSocMax+" %";if(t.powerW<g.exportPowerMin||t.powerW>g.exportPowerMax)return"export power is outside "+g.exportPowerMin+"-"+g.exportPowerMax+" W"}else{if(!Number.isFinite(t.targetSoc)||t.targetSoc<g.chargeTargetMin||t.targetSoc>g.chargeTargetMax)return"charge target SOC is outside "+g.chargeTargetMin+"-"+g.chargeTargetMax+" %";if(t.powerW<g.chargePowerMin||t.powerW>g.chargePowerMax)return"charge power is outside "+g.chargePowerMin+"-"+g.chargePowerMax+" W"}return null}function na(t,e){let n=0;for(let r=0;r<t.length;r++)cn(t[r],e[r])||n++;return n}function kr(t){let e=t.day??fr,n=Math.max(5,t.handoverGapMin??5);if(t.transactionOwner)return oe(t,"REFUSED",["Single writer: "+t.transactionOwner+" owns the inverter right now; nothing is compiled until it ends and its restore is verified."]);let r=Fe(t.baseline);if(!r.ok)return oe(t,"REFUSED",["The native baseline is not a valid six-slot day: "+r.why+"."]);if(t.observed){let f=Fe(t.observed);if(!f.ok)return oe(t,"CONFLICT",["The observed inverter table is not a valid six-slot day: "+f.why+"; reconcile before planning."]);let _=t.lastApplied??t.baseline;if(!vr(t.observed,_)){let E=wr(_,t.observed);return oe(t,"CONFLICT",["The inverter table differs from "+(t.lastApplied?"what ECCO last applied":"the owner's baseline")+" ("+E.length+" field(s), first: slot "+E[0].slot+" "+E[0].field+"). It looks edited outside ECCO; review and adopt it or restore before anything is compiled."])}}let o=[],a=t.intervals.filter(f=>f.action==="export"&&t.controlLocked!==!1?(o.push({action:"export",reason:"Control is locked (grid-loss lock): every export start is refused."}),!1):!0);for(let f of a){let _=ta(f);if(_)return oe(t,"REFUSED",["Invalid derived interval: "+_+"."],{refused:o})}if(a.filter(f=>f.action==="charge").length>1||a.filter(f=>f.action==="export").length>1)return oe(t,"REFUSED",["Only one charge and one export interval can be derived per cycle."],{refused:o});let i=a.find(f=>f.action==="charge"),s=a.find(f=>f.action==="export");if(i&&s){let f=q(s.startMin+s.durationMin,i.startMin),_=q(i.startMin+i.durationMin,s.startMin);if(q(i.startMin,s.startMin)<i.durationMin||q(s.startMin,i.startMin)<s.durationMin)return oe(t,"REFUSED",["The export would overlap the charge window; the firmware refuses an export that touches a charge slot."],{refused:o});if(f<n||_<n)return oe(t,"REFUSED",["Fewer than "+n+" minutes between the export and the charge window; time is needed to restore and verify."],{refused:o})}let c=!1;if(hr(e)){for(let f of a){let _=fe(f.startMin+f.durationMin);(f.action==="export"?mr(f.startMin,f.durationMin):f.startMin<180||_<180)&&(c=!0)}if(c)return oe(t,"REFUSED",["Clock-change night: derived changes that start, end or run between 00:00 and 03:00 wait until the night is over; the native table keeps running unchanged."],{refused:o,deferredToAfterClockChange:!0})}let d=Zo(t.baseline);for(let f of a){let _=ea(f);for(let E=0;E<f.durationMin;E+=5)d[(f.startMin+E)/5%ct]={..._}}let l=[];for(let f=0;f<ct;f++){let _=d[(f+ct-1)%ct];_r(_)!==_r(d[f])&&l.push(f*5)}l.length===0&&l.push(t.baseline[0].startMin);let p=l.length;if(p>g.slots)return oe(t,"INFEASIBLE",["Six native slots are not enough: this plan needs "+p+" distinct slots (changes at "+l.map(f=>Le(f)).join(", ")+") and the inverter has exactly "+g.slots+". Nothing is truncated; the native table stays as it is."],{refused:o,slotsNeeded:p,intervals:xr(a,e)});let b=new Set(l);for(let f of t.baseline){if(l.length>=g.slots)break;b.has(f.startMin)||(l.push(f.startMin),b.add(f.startMin))}for(l.sort((f,_)=>f-_);l.length<g.slots;){let f=-1,_=0;for(let M=0;M<l.length;M++){let x=q(l[M],l[(M+1)%l.length])||1440;x>_&&(_=x,f=M)}let E=fe(l[f]+Math.floor(_/2/5)*5);l.push(E),l.sort((M,x)=>M-x)}let m=f=>d[f/5],h=l.map(f=>{let _=m(f);return{startMin:f,powerW:_.powerW,targetSoc:_.targetSoc,source:_.source}}),k=(f,_)=>{let E=q(f,_)||1440;for(let M=0;M<E;M+=5){let x=m(fe(f+M)).from;if(x)return x==="charge"?"derived:charge":"derived:export"}return"native-fallback"},v=0,R=1/0;for(let f=0;f<g.slots;f++){let _=h.map((M,x)=>h[(x+f)%g.slots]),E=na(_,t.baseline);E<R&&(R=E,v=f)}let w=h.map((f,_)=>({...h[(_+v)%g.slots]})),y=h.map((f,_)=>{let E=(_+v)%g.slots;return k(h[E].startMin,h[(E+1)%g.slots].startMin)}),D=Fe(w);if(!D.ok)return oe(t,"REFUSED",["Internal check failed ("+D.why+"); the native table stays as it is."],{refused:o});let C=vr(w,t.baseline);return{status:"OK",reasons:o.map(f=>f.reason),slots:w,slotReports:yr(w,y,t.observed??null),fallback:C,edits:wr(t.observed??t.baseline,w),intervals:xr(a,e),refused:o,slotsNeeded:p,deferredToAfterClockChange:!1}}function xr(t,e){return t.map(n=>({action:n.action,startMin:n.startMin,wallMin:n.durationMin,elapsedMin:it(n.startMin,n.durationMin,e)}))}var se=["hold_battery","skip_tonight","prepare_power_cut"];function Er(t,e,n,r){if(!se.includes(t))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(!Number.isFinite(e))return{ok:!1,error:"The current time is unknown; an override cannot be started without it.",code:"TIME_UNKNOWN"};let o=n??r.defaultExpiryMin[t];if(typeof o!="number"||!Number.isFinite(o))return{ok:!1,error:"An override needs an expiry; there is no open-ended override.",code:"EXPIRY_MISSING"};if(o<r.minExpiryMin)return{ok:!1,error:"The expiry must be at least "+r.minExpiryMin+" minutes.",code:"EXPIRY_BELOW_MIN"};let a=r.maxExpiryMin[t];if(o>a)return{ok:!1,error:"The expiry can be at most "+a+" minutes for this override.",code:"EXPIRY_ABOVE_CAP"};let i={kind:t,startedAtMin:e,expiresAtMin:e+o};if(t==="prepare_power_cut"){let s=r.powerCutReservePct;if(!Number.isFinite(s)||s<g.reserveMin||s>g.reserveMax)return{ok:!1,error:"The power-cut reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.",code:"POWER_CUT_RESERVE_RANGE"};i.reservePct=s}return{ok:!0,override:i}}var lt={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},dt=Object.freeze({hold_battery:lt.hold_cap.max,skip_tonight:lt.skip_cap.max,prepare_power_cut:lt.cut_cap.max}),ge=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"}),ra=[{key:"minExpiryMin",bound:"min_expiry",label:"Shortest allowed override"},{key:"holdDefaultMin",bound:"hold_default",label:"Hold battery default"},{key:"holdCapMin",bound:"hold_cap",label:"Hold battery maximum"},{key:"skipUntilMin",bound:"skip_until",label:"Skip tonight ends at"},{key:"skipCapMin",bound:"skip_cap",label:"Skip tonight maximum"},{key:"cutDefaultMin",bound:"cut_default",label:"Prepare for power cut default"},{key:"cutCapMin",bound:"cut_cap",label:"Prepare for power cut maximum"},{key:"cutReservePct",bound:"cut_reserve",label:"Power-cut reserve"}];function Te(t){if(typeof t!="number"||!Number.isFinite(t)||t<0)return"unknown";let e=Math.round(t);if(e<60)return e+" min";let n=Math.floor(e/1440),r=Math.floor((e-n*1440)/60),o=e%60,a=[];return n>0&&a.push(n+(n===1?" day":" days")),r>0&&a.push(r+" h"),o>0&&a.push(o+" min"),a.join(" ")}function Sr(t,e){if(t.bound==="skip_until")return Le(e);let n=lt[t.bound];return n.unit==="min"?Te(e):e+" "+n.unit}function oa(t,e,n){let r=lt[t.bound];return typeof e!="number"||!Number.isFinite(e)?(n.push(t.label+" is not set or cannot be read."),null):Number.isInteger(e)?e<r.min?(n.push(t.label+" must be at least "+Sr(t,r.min)+"."),null):e>r.max?(n.push(t.label+" can be at most "+Sr(t,r.max)+"."),null):(e-r.min)%r.step!==0?(n.push(t.label+" moves in steps of "+r.step+(r.unit==="%"?" %":" min")+"."),null):e:(n.push(t.label+" must be a whole number."),null)}function ln(t,e={}){if(t==null||typeof t!="object")return{ok:!1,reasons:["No override limits are configured, so no override can be started."],codes:["POLICY_UNCONFIRMED"]};let n=[],r=[];t.confirmed!==!0&&n.push("The owner has not confirmed the override limits (the switch is off or cannot be read), so no override can be started.");let o={};for(let l of ra){let p=oa(l,t[l.key],n);p!==null&&(o[l.key]=p)}let a=o.minExpiryMin,i=(l,p,b)=>{a!==void 0&&p!==void 0&&p<a&&n.push(l+" default is shorter than the shortest allowed override."),p!==void 0&&b!==void 0&&p>b&&n.push(l+" default is longer than its maximum.")};i("Hold battery",o.holdDefaultMin,o.holdCapMin),i("Prepare for power cut",o.cutDefaultMin,o.cutCapMin),a!==void 0&&o.skipCapMin!==void 0&&o.skipCapMin<a&&n.push("Skip tonight maximum is shorter than the shortest allowed override.");let s=o.cutReservePct;s!==void 0&&(s<g.reserveMin||s>g.reserveMax)&&n.push("The power-cut reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.");let c=e.currentReservePct;if(typeof c=="number"&&Number.isFinite(c)?s!==void 0&&s<c&&n.push("The power-cut reserve ("+s+" %) is below the current backup reserve ("+c+" %); it would not raise anything."):r.push("The current backup reserve is not known, so the power-cut reserve cannot be compared with it here. An override can only raise a reserve."),n.length>0){let l=[];return t.confirmed!==!0&&l.push("POLICY_UNCONFIRMED"),n.length>l.length&&l.push("POLICY_INVALID"),{ok:!1,reasons:n,codes:l}}return{ok:!0,config:Object.freeze({minExpiryMin:o.minExpiryMin,holdDefaultMin:o.holdDefaultMin,holdCapMin:o.holdCapMin,skipUntilMin:o.skipUntilMin,skipCapMin:o.skipCapMin,cutDefaultMin:o.cutDefaultMin,cutCapMin:o.cutCapMin,cutReservePct:o.cutReservePct}),warnings:r}}function aa(t){return!!t&&(t.deltaMin===0||t.deltaMin===60||t.deltaMin===-60)&&Number.isInteger(t.changeAtMin)&&t.changeAtMin>=0&&t.changeAtMin<1440}function Rr(t,e,n){if(!Number.isInteger(t)||t<0||t>=1440)return{ok:!1,error:"The local time is unknown."};if(!Number.isInteger(e)||e<0||e>=1440)return{ok:!1,error:"The end time is not a time of day."};if(!aa(n))return{ok:!1,error:"The clock-change information is not valid."};let r=q(t,e),o=r===0?1440:r,a=it(t,o,n);return a>0?{ok:!0,wallMin:o,expiryMin:a}:{ok:!1,error:"The end time is not in the future."}}function ia(t,e){let n=NaN;if(e){let r=Rr(e.nowWallMin,t.skipUntilMin,e.day);r.ok&&(n=r.expiryMin)}return{minExpiryMin:t.minExpiryMin,defaultExpiryMin:{hold_battery:t.holdDefaultMin,skip_tonight:n,prepare_power_cut:t.cutDefaultMin},maxExpiryMin:{hold_battery:t.holdCapMin,skip_tonight:t.skipCapMin,prepare_power_cut:t.cutCapMin},powerCutReservePct:t.cutReservePct}}var sa=[30,60,120,240,480,720,1440,2880,4320,10080];function Ar(t,e,n){let r=t==="hold_battery"?e.holdCapMin:t==="skip_tonight"?e.skipCapMin:e.cutCapMin,o=t==="hold_battery"?e.holdDefaultMin:t==="prepare_power_cut"?e.cutDefaultMin:null,a=new Set;for(let s of sa)s>=e.minExpiryMin&&s<=r&&a.add(s);o!==null&&a.add(o),a.add(r);let i=[...a].filter(s=>s>=e.minExpiryMin&&s<=r).map(s=>({id:"d"+s,label:Te(s),expiryMin:s,untilMin:null,isDefault:o===s}));if((t==="hold_battery"||t==="skip_tonight")&&n){let s=Rr(n.nowWallMin,e.skipUntilMin,n.day);s.ok&&s.expiryMin>=e.minExpiryMin&&s.expiryMin<=r&&i.push({id:"until",label:"until "+Le(e.skipUntilMin),expiryMin:s.expiryMin,untilMin:e.skipUntilMin,isDefault:t==="skip_tonight"})}return i.sort((s,c)=>s.expiryMin-c.expiryMin||s.id.localeCompare(c.id))}function Mr(t,e,n,r,o){if(!r||r.ok!==!0||!r.config)return{ok:!1,error:"The override limits are not valid, so no override can be started."+(r&&r.ok===!1&&r.reasons.length?" "+r.reasons.join(" "):""),code:r&&r.ok===!1&&r.codes&&r.codes[0]||"POLICY_INVALID"};let a=r.config;if(!se.includes(t))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(n!=null&&(typeof n!="number"||!Number.isInteger(n)))return{ok:!1,error:"The expiry must be a whole number of minutes.",code:"EXPIRY_NOT_WHOLE"};if(t==="prepare_power_cut"){let c=o.currentReservePct;if(typeof c!="number"||!Number.isFinite(c))return{ok:!1,error:"The current backup reserve is not known, so it cannot be shown that the power-cut reserve raises it.",code:"RESERVE_UNKNOWN"};if(a.cutReservePct<c)return{ok:!1,error:"The power-cut reserve ("+a.cutReservePct+" %) is below the current backup reserve ("+c+" %); an override never lowers a reserve.",code:"RESERVE_BELOW_CURRENT"}}let i=Er(t,e,n,ia(a,o.clock));if(!i.ok)return i;let s=i.override.expiresAtMin-i.override.startedAtMin;return!(s>0)||!(s<=dt[t])?{ok:!1,error:"The expiry is beyond the hard ceiling of "+Te(dt[t])+".",code:"EXPIRY_ABOVE_CEILING"}:i}var ca=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],la=Object.freeze(ca.map(t=>Object.freeze({...t})));var da=["HIGH","MEDIUM","LOW","INSUFFICIENT"];function Tt(t){return{known:!1,reason:t,state:"PROPOSED"}}function dn(t,e){if(!t)return Tt("No Intelligence advice is available.");let n=t[e];return n==null?Tt("Intelligence did not provide this."):typeof n!="number"||!Number.isFinite(n)||n<0?Tt("Intelligence provided a value that is not a valid amount."):{known:!0,value:n,state:"PROPOSED",origin:"intelligence",simulated:!1}}var ua=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"];function Tr(t){let{advice:e,settings:n,chargePlan:r}=t,o=[],a="UNKNOWN";e&&typeof e.confidence=="string"&&da.includes(e.confidence)&&(a=e.confidence);let i={known:a!=="UNKNOWN",level:a,state:"PROPOSED"},s,c=e?.chargeFinishMin;if(typeof c=="number"&&Number.isFinite(c)&&c>=0&&c<1440)s={known:!0,value:Math.round(c),state:"PROPOSED",origin:"intelligence",simulated:!1};else if(r&&(r.status==="OK"||r.status==="BUFFER_TOO_SMALL")&&r.finishNominalMin!==null){let m=n.fields["charge.windowStartMin"].value;s={known:!0,value:fe(m+r.finishNominalMin),state:br(n,ua),origin:"planner",simulated:!0},r.status==="BUFFER_TOO_SMALL"&&o.push({origin:"planner",text:"Buffer too small: the stress case overruns the charge window (simulated, not measured)."})}else s=Tt(r&&r.status==="NOTHING_TO_CHARGE"?"No overnight charge is expected to be needed.":"No finish time is available from advice or the planner.");let d=n.fields["reserve.backupPct"],l={known:!0,value:d.value,state:d.state,origin:"settings",simulated:!1};if(e&&Array.isArray(e.why))for(let m of e.why.slice(0,8))typeof m=="string"&&m.trim()&&o.push({origin:"advice",text:m.trim().slice(0,200)});let p=n.fields["charge.targetSoc"];o.push({origin:"settings",text:"Charge target "+p.value+" % ("+p.source+", revision "+p.revision+", "+p.state+")."});let b=n.fields["export.stopSoc"];return o.push({origin:"settings",text:"Export stops at "+b.value+" % ("+b.source+", revision "+b.revision+", "+b.state+")."}),o.push({origin:"settings",text:"Backup reserve "+d.value+" % ("+d.source+", "+d.state+")."}),i.known?a!=="HIGH"&&o.push({origin:"advice",text:"Confidence is "+a+": ECCO holds rather than acts on this forecast."}):o.push({origin:"advice",text:"Confidence is unknown, so nothing here is presented as a firm forecast."}),{importKwh:dn(e,"expectedImportKwh"),exportKwh:dn(e,"expectedExportKwh"),solarKwh:dn(e,"expectedSolarKwh"),chargeFinishMin:s,reservePct:l,confidence:i,why:o}}var pa=60,Mc=Object.freeze({targetMin:10,targetMax:100,bufferMin:g.bufferMin,bufferMax:g.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),fa="max_charge_power_effective",Tc=Object.freeze({name:fa,kind:"SETPOINT_BOUND",authoritativeW:g.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var Cc=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var ha=Object.freeze({stepW:100,minW:g.chargePowerMin,hardMaxW:g.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:g.chargePowerMax,setpointOvershoot:1}),Nc=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),ma=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),Cr={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function ga(){let t={},e={...ha,...ma,targetSocPct:"owner setting",bufferMin:pa,gridImportLimitW:"owner setting or unknown"};for(let n of Object.keys(Cr)){let r=Cr[n];t[n]=Object.freeze({kind:r[0],value:e[n],replacedBy:r[1]})}return Object.freeze(t)}var Oc=ga(),Pc=2*1440;var ba=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),va=6,_a=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,wa=/^(\d{2}):(\d{2})$/,xa=/^\d{4}-\d{2}-\d{2} (\d{2}):(\d{2}):\d{2}$/;function W(t,e){if(!e)return null;let n=t[e]?.state;return typeof n!="string"||n===""||n==="unavailable"||n==="unknown"?null:n}function O(t,e){let n=W(t,e);if(n===null)return null;let r=n.trim();if(!_a.test(r))return null;let o=Number(r);return Number.isFinite(o)?o:null}var J=(t,e)=>W(t,e)==="on";function ya(t){if(t===null)return null;let e=wa.exec(t.trim());if(!e)return null;let n=Number(e[1]),r=Number(e[2]);return n>23||r>59?null:n*60+r}function Nr(t){if(t===null)return null;let e=xa.exec(t.trim());if(!e)return null;let n=Number(e[1]),r=Number(e[2]);return n>23||r>59?null:n*60+r}function ka(t,e){let n=`sensor.${t}_ecco_timezone${e}_`;return{time:`${n}time`,power:`${n}power`,soc:`${n}soc`,charge:`${n}charge`}}function Ea(t){return{fpActive:`binary_sensor.${t}_free_power_active`,fpOp:`binary_sensor.${t}_free_power_operation_in_progress`,fpSnapshot:`binary_sensor.${t}_free_power_snapshot_valid`,dgActive:`binary_sensor.${t}_dump_to_grid_active`,dgOp:`binary_sensor.${t}_dump_to_grid_operation_in_progress`,dgSnapshot:`binary_sensor.${t}_dump_to_grid_snapshot_valid`}}function un(t,e){let n=t[e]?.attributes;return n&&typeof n=="object"?n:{}}function Or(t){return typeof t=="number"&&Number.isFinite(t)?t:null}function Sa(t,e){let n=h=>({advice:null,available:!1,note:h,chargeTargetPct:null}),r=W(t,e.status);if(r===null)return n("The Intelligence advice is not available (its status cannot be read).");if(J(t,e.paused))return n("Intelligence is paused by the owner; it publishes no advice.");if(r!=="OK")return n("Intelligence status is "+r+"; it publishes no figures.");if(W(t,e.fresh)!=="on")return n("The Intelligence advice is not fresh; it is not shown as a forecast.");let o=e.charge_target,a=un(t,o).advice,i=a&&typeof a=="object"&&!Array.isArray(a)?a:{},s=un(t,o).confidence,c=[],d=O(t,o),l=i.binding_constraint;d!==null&&c.push("Charge target advice "+d+" %"+(typeof l=="string"?" (limited by "+l.toLowerCase().replace(/_/g," ")+")":"")+"."),i.conservative_fallback===!0&&c.push("Not enough demand evidence yet, so Intelligence advises keeping the battery well charged.");let p=Or(i.net_need_kwh);p!==null&&c.push("Net overnight need after solar credit: "+p.toFixed(1)+" kWh.");let b=un(t,o).blockers;if(Array.isArray(b))for(let h of b.slice(0,4)){let k=h&&typeof h=="object"?h.text:null;typeof k=="string"&&k.trim()&&c.push("Blocked: "+k.trim())}return c.push("Import is the grid energy Intelligence plans for the overnight charge; it does not include daytime import."),{advice:{expectedImportKwh:Or(i.grid_charge_kwh),expectedExportKwh:O(t,e.export_event),expectedSolarKwh:O(t,e.pv_tomorrow),chargeFinishMin:null,confidence:typeof s=="string"?s:null,why:c},available:!0,note:null,chargeTargetPct:d}}function Ra(t,e){let n=[],r=[];for(let a=1;a<=va;a++){let i=ka(e,a),s=ya(W(t,i.time)),c=O(t,i.power),d=O(t,i.soc),l=W(t,i.charge),p=[];s===null&&p.push("start time"),c===null&&p.push("power"),d===null&&p.push("target SOC"),l!=="Grid"&&l!=="None"&&p.push("charge source"),p.length?r.push("slot "+a+" "+p.join(", ")):n.push({startMin:s,powerW:c,targetSoc:d,source:l})}if(r.length)return{table:null,reason:"The six TOU slots cannot all be read ("+r.join("; ")+"), so no comparison is possible."};let o=Fe(n);return o.ok?{table:n,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+o.why+"), so no comparison is made."}}var We=0,Ue=100;function ut(t,e){if(!e)return{known:!1,value:null,reason:"No backup reserve entity is configured (plan.reserve)."};if(t[e]===void 0)return{known:!1,value:null,reason:"The backup reserve entity was not found, so the reserve now is not known."};let n=W(t,e);if(n===null)return{known:!1,value:null,reason:"The backup reserve cannot be read."};let r=O(t,e);return r===null?{known:!1,value:null,reason:"The backup reserve ("+n.trim().slice(0,24)+") is not a number, so it is not used."}:r<We||r>Ue?{known:!1,value:null,reason:"The backup reserve reads "+r+", which is not a percentage from "+We+" to "+Ue+", so it is not used."}:{known:!0,value:r,reason:""}}function be(t,e,n,r=null){if(e===null)return{value:null,reason:n,observed:null};let o=st(t,e);return o.ok?{value:o.value,reason:"",observed:r}:{value:null,reason:"The value "+e+" is outside what ECCO accepts ("+o.error+")",observed:null}}function Pr(t,e){let n=t.plan??{},r=t.free_power,o=t.schedule,a=t.dump_to_grid,i=a?.schedule,s=n.entity_prefix,c={...ba,...n.advice??{}},d=Sa(e,c),l=s?Ra(e,s):{table:null,reason:"No TOU slot prefix is configured (plan.entity_prefix), so the six slots are not read."},p=l.table,b=p?p.filter(N=>N.source==="Grid"):[],m=b.length===1?b[0]:null,h={};for(let N of $e)h[N]={value:null,reason:"This card has no entity for it.",observed:null};let k=o?Nr(W(e,o.start)):null,v=o?O(e,o.duration):null,R=o?O(e,o.power):r?O(e,r.max_charge_power):null;h["charge.powerW"]=be("charge.powerW",R,"The charge power cannot be read."),h["charge.windowStartMin"]=be("charge.windowStartMin",k,o?"The scheduled charge start cannot be read.":"No schedule is configured, so there is no charge window.");let w=null;k!==null&&v!==null&&Number.isInteger(v)&&v>0&&v<1440&&(w=(k+v)%1440),h["charge.windowEndMin"]=be("charge.windowEndMin",w,o?"The scheduled charge end cannot be worked out (start or duration unreadable, or not on the 5-minute grid).":"No schedule is configured, so there is no charge window."),h["charge.targetSoc"]=be("charge.targetSoc",m?m.targetSoc:null,"The charge target is not stated: the inverter table has no single grid-charge slot to read it from.",m?m.targetSoc:null),h["charge.bufferMin"]={value:null,reason:"No finish-before-window-end buffer is set by any entity this card reads.",observed:null};let y=a?J(e,a.active):!1,D=i?O(e,i.power):a?O(e,a.export_power):null,C=i?O(e,i.stop_soc):a?O(e,a.stop_soc):null,f=a&&y?O(e,a.active_export_power):null,_=a&&y?O(e,a.active_stop_soc):null,E=i?Nr(W(e,i.start)):null,M=i?O(e,i.duration):a?O(e,a.duration):null;h["export.powerW"]=be("export.powerW",D,"The export power cannot be read.",f),h["export.stopSoc"]=be("export.stopSoc",C,"The Stop SOC cannot be read.",_),h["export.startMin"]=be("export.startMin",E,i?"The scheduled export start cannot be read.":"No export schedule is configured, so there is no export start time."),h["export.durationMin"]=be("export.durationMin",M,"The export duration cannot be read.");let x=ut(e,n.reserve);h["reserve.backupPct"]=x.known?be("reserve.backupPct",x.value,x.reason):{value:null,reason:x.reason,observed:null},h["reserve.planningPct"]={value:null,reason:"Intelligence's planning reserve is not read by this card.",observed:null};let I={};for(let N of $e)I[N]=h[N].value!==null?h[N].value:me[N].min;let H=gr(I,"owner"),le=o?J(e,o.armed):!1,Q=r?J(e,r.active):!1,u=i?J(e,i.armed):!1,A=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"],P=["export.stopSoc","export.powerW","export.startMin","export.durationMin"],U=(N,V)=>{let Y=Mt(H,{type:V,path:N});Y.ok&&(H=Y.settings)},j=(N,V,Y)=>{for(let G of N)h[G].value!==null&&(Y?(U(G,"arm"),U(G,"begin")):V&&U(G,"arm"))};j(A,le,Q),j(P,u,y);for(let N of $e){let V=h[N];if(V.value===null||V.observed===null)continue;let Y=Mt(H,{type:"readback",path:N,observed:V.observed});Y.ok&&(H=Y.settings)}let ze=null;if(d.chargeTargetPct!==null&&h["charge.targetSoc"].value!==null&&d.chargeTargetPct!==h["charge.targetSoc"].value){let N=Mt(H,{type:"edit",path:"charge.targetSoc",value:d.chargeTargetPct,source:"intelligence"});N.ok&&(H=N.settings,ze=H.fields["charge.targetSoc"].proposal?.value??null)}let vt=$e.map(N=>{let V=h[N],Y=H.fields[N],G=me[N];return N==="reserve.backupPct"&&V.value===null&&x.known&&x.value!==null?{path:N,label:G.label,unit:G.unit,known:!0,value:x.value,state:Y.state,source:Y.source,observed:null,proposal:null,note:"Read from your backup reserve helper. The plan's own settings model holds whole percents from "+G.min+" to "+G.max+" only, so it keeps no figure for this value; the installed overrides accept any reserve from "+We+" to "+Ue+" %."}:{path:N,label:G.label,unit:G.unit,known:V.value!==null,...V.value===null?{reason:V.reason}:{},value:Y.value,state:Y.state,source:Y.source,observed:Y.observed,proposal:N==="charge.targetSoc"?ze:null}}),_t=[],Sn=null;if(p){let N=[],V=de=>h[de].value;if(le||Q){let de=V("charge.windowStartMin"),je=V("charge.powerW"),Oe=V("charge.targetSoc");de===null||v===null||je===null||Oe===null?_t.push("The armed charge could not be placed in the table: "+(Oe===null?"its target SOC is unknown.":"its start, duration or power is unreadable.")):N.push({action:"charge",startMin:de,durationMin:v,targetSoc:Oe,powerW:je})}if(u||y){let de=V("export.startMin"),je=V("export.powerW"),Oe=V("export.stopSoc"),An=V("export.durationMin");de===null||je===null||Oe===null||An===null?_t.push("The armed export could not be placed in the table: a start, duration, power or Stop SOC is unreadable."):N.push({action:"export",startMin:de,durationMin:An,targetSoc:Oe,powerW:je})}let Y=null,G=s?Ea(s):null;G&&(J(e,G.fpActive)||J(e,G.fpOp)||J(e,G.fpSnapshot))||Q||r&&(J(e,r.operation_in_progress)||J(e,r.snapshot_valid))?Y="Free Power":(G&&(J(e,G.dgActive)||J(e,G.dgOp)||J(e,G.dgSnapshot))||y||a&&(J(e,a.operation_in_progress)||J(e,a.snapshot_valid)))&&(Y="Dump to Grid");let Rn=n.control_lock?W(e,n.control_lock)==="off":!1;!Rn&&N.some(de=>de.action==="export")&&_t.push(n.control_lock?"Control is locked or its state is unreadable, so the export is not placed in the table (fail-safe).":"No grid-loss lock state is configured (plan.control_lock), so an export is not placed in the table (fail-safe)."),Sn=kr({baseline:p,intervals:N,observed:p,lastApplied:null,transactionOwner:Y,controlLocked:!Rn})}let vo=Aa(Tr({advice:d.advice,settings:H}),vt,d);return{settings:H,fields:vt,tomorrow:vo,tou:{readable:p!==null,reason:l.reason,observed:p,compile:Sn,notes:_t},overrides:[],adviceAvailable:d.available,adviceNote:d.note,currentReserve:x}}function Aa(t,e,n){let r=d=>e.find(l=>l.path===d)?.known===!0,o=e.find(d=>d.path==="reserve.backupPct"),a=o!==void 0&&o.known&&o.note!==void 0,i=t.why.filter(d=>d.origin!=="settings"?!0:d.text.startsWith("Charge target ")?r("charge.targetSoc"):d.text.startsWith("Export stops at ")?r("export.stopSoc"):d.text.startsWith("Backup reserve ")?r("reserve.backupPct"):!0).map(d=>d.origin==="settings"&&d.text.startsWith("Backup reserve ")&&a?{...d,text:"Backup reserve "+o.value+" % (owner's helper, no read-back)."}:d);r("charge.targetSoc")||i.push({origin:"settings",text:"Charge target: unknown (no single grid-charge slot to read it from)."}),r("export.stopSoc")||i.push({origin:"settings",text:"Export Stop SOC: unknown (not readable)."}),r("reserve.backupPct")||i.push({origin:"settings",text:"Backup reserve: unknown (no entity configured or readable)."});let s=d=>!d.known&&n.note?{...d,reason:n.note}:d,c=t.reservePct.known&&!r("reserve.backupPct")?{known:!1,reason:e.find(d=>d.path==="reserve.backupPct")?.reason??"Unknown.",state:"PROPOSED"}:t.reservePct.known&&a?{...t.reservePct,value:o.value}:t.reservePct;return{...t,why:i,importKwh:s(t.importKwh),exportKwh:s(t.exportKwh),solarKwh:s(t.solarKwh),chargeFinishMin:s(t.chargeFinishMin),reservePct:c}}var K={confirmed:"input_boolean.ecco_plan_overrides_enabled",revision:"input_number.ecco_plan_revision",min_expiry:"input_number.ecco_plan_policy_min_expiry",hold_default:"input_number.ecco_plan_policy_hold_default",hold_cap:"input_number.ecco_plan_policy_hold_cap",skip_until:"input_datetime.ecco_plan_policy_skip_until",skip_cap:"input_number.ecco_plan_policy_skip_cap",cut_default:"input_number.ecco_plan_policy_cut_default",cut_cap:"input_number.ecco_plan_policy_cut_cap",cut_reserve:"input_number.ecco_plan_policy_cut_reserve",hold_battery_start:"input_datetime.ecco_plan_override_hold_battery_start",hold_battery_expires:"input_datetime.ecco_plan_override_hold_battery_expires",skip_tonight_start:"input_datetime.ecco_plan_override_skip_tonight_start",skip_tonight_expires:"input_datetime.ecco_plan_override_skip_tonight_expires",prepare_power_cut_start:"input_datetime.ecco_plan_override_prepare_power_cut_start",prepare_power_cut_expires:"input_datetime.ecco_plan_override_prepare_power_cut_expires",prepare_power_cut_reserve:"input_number.ecco_plan_override_prepare_power_cut_reserve",hold_battery_expires_epoch:"input_number.ecco_plan_override_hold_battery_expires_epoch",skip_tonight_expires_epoch:"input_number.ecco_plan_override_skip_tonight_expires_epoch",prepare_power_cut_expires_epoch:"input_number.ecco_plan_override_prepare_power_cut_expires_epoch"},Ma=/^(\d{2}):(\d{2})(?::(\d{2}))?$/,Ta=/^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):\d{2}$/;function Ca(t){if(t===null)return null;let e=Ma.exec(t.trim());if(!e)return null;let n=Number(e[1]),r=Number(e[2]),o=e[3]===void 0?0:Number(e[3]);return n>23||r>59||o>59?null:n*60+r+o/60}function Na(t,e){let n=W(t,e);return n==="on"?!0:n==="off"?!1:null}function Ir(t,e,n){let r=W(t,e);if(r===null)return{ok:!1,reason:n+" cannot be read."};let o=Ta.exec(r.trim());if(!o)return{ok:!1,reason:n+" is not a date and time."};let a=t[e]?.attributes?.timestamp;return typeof a!="number"||!Number.isFinite(a)?{ok:!1,reason:n+" has no timestamp, so its moment cannot be placed."}:{ok:!0,min:Math.round(a/60),text:o[1]+" "+o[2]+":"+o[3]}}var Dr=4102444800,Oa="Held through the absolute epoch record: the date-and-time record does not show it running (it reads earlier, has ended or cannot be read). Home Assistant follows the later of the two.",Pa="A record of this override cannot be read here, so it is not shown as ended. Home Assistant keeps the hold, and any raised reserve, until a cancel settles it.",Ia="This record is not trusted here (see the problem listed), but Home Assistant keeps the hold, and any raised reserve, while it runs. A cancel ends it.";function Da(t){let e=Math.floor(t/1440),n=t-e*1440,r=e+719468,o=Math.floor(r/146097),a=r-o*146097,i=Math.floor((a-Math.floor(a/1460)+Math.floor(a/36524)-Math.floor(a/146096))/365),s=a-(365*i+Math.floor(i/4)-Math.floor(i/100)),c=Math.floor((5*s+2)/153),d=s-Math.floor((153*c+2)/5)+1,l=c<10?c+3:c-9,p=i+o*400+(l<=2?1:0),b=m=>(m<10?"0":"")+m;return p+"-"+b(l)+"-"+b(d)+" "+b(Math.floor(n/60))+":"+b(n%60)}function La(t,e,n){if(t[e]===void 0)return{ok:!1,absent:!0,reason:n+" absolute expiry record is not installed."};let r=O(t,e);if(r===null)return{ok:!1,reason:n+" absolute expiry record cannot be read."};if(r<0||r>Dr)return{ok:!1,reason:n+" absolute expiry record is not a time between 0 and "+Dr+" seconds."};let o=Math.ceil(r/60);return{ok:!0,min:o,text:Da(o)+" UTC"}}function $a(t,e,n){if(t.ok&&e.ok){let r=e.min>t.min,o=r?e.min:t.min;return{read:o>n?"active":"cleared",endMin:o,endFrom:r?"epoch":"datetime"}}return t.ok&&!e.ok&&"absent"in e?{read:t.min>n?"active":"cleared",endMin:t.min,endFrom:"datetime"}:t.ok&&t.min>n?{read:"active",endMin:t.min,endFrom:"datetime"}:e.ok&&e.min>n?{read:"active",endMin:e.min,endFrom:"epoch"}:{read:"unreadable",endMin:null,endFrom:null}}function Fa(t,e,n){let r=[],o=[];if(e===null)return n.push("The current time is not known, so stored override records cannot be judged."),{rows:r,records:o};let a=[];for(let i of se){let s=ge[i],c=K[i+"_start"],d=K[i+"_expires"],l=K[i+"_expires_epoch"],p=Ir(t,d,s+" expiry"),b=La(t,l,s);p.ok||n.push(p.reason),b.ok||("absent"in b?a.push(s):n.push(b.reason));let m=$a(p,b,e),h=m.endFrom==="epoch"&&b.ok?b.text:p.ok?p.text:null,k=null;if(m.read==="active"&&m.endMin!==null){let v=m.endMin,R=Ir(t,c,s+" start");if(!R.ok)n.push(R.reason+" The record is not trusted.");else{let w=v-R.min;if(!(w>0))n.push(s+" starts at or after its expiry. The record is not trusted.");else if(w>dt[i])n.push(s+" lasts longer than its hard ceiling. The record is not trusted.");else{let y={kind:i,startedAtMin:R.min,expiresAtMin:v},D=!0;if(i==="prepare_power_cut"){let C=O(t,K.prepare_power_cut_reserve);C===null||!Number.isInteger(C)||C<g.reserveMin||C>g.reserveMax?(n.push(s+" has no readable reserve inside "+g.reserveMin+"-"+g.reserveMax+" %. The record is not trusted."),D=!1):y.reservePct=C}D&&(k={override:y,label:s,expiresText:h??"",remainingMin:Math.max(1,v-e),note:m.endFrom==="epoch"?Oa:""})}}}k&&r.push(k),o.push({kind:i,label:s,read:m.read,endMin:m.endMin,endText:m.endMin===null?null:h,note:k?k.note:m.read==="active"?Ia:m.read==="unreadable"?Pa:"",epochMissing:!b.ok&&"absent"in b})}return a.length>0&&n.push("The absolute expiry record of "+a.join(", ")+" is not installed (an older helper package), so "+(a.length===1?"it is":"they are")+" judged by the date-and-time record only."),{rows:r,records:o}}function Wa(t){let e=O(t,K.revision);return e===null?{known:!1,value:null,reason:"The stored plan revision cannot be read."}:!Number.isInteger(e)||e<0?{known:!1,value:null,reason:"The stored plan revision is not a whole number."}:{known:!0,value:e,reason:""}}function Ua(t,e,n,r=null){let o=Object.values(K),a=o.filter(h=>t[h]===void 0);if(a.length===o.length)return null;let i=Na(t,K.confirmed),s={confirmed:i,minExpiryMin:O(t,K.min_expiry),holdDefaultMin:O(t,K.hold_default),holdCapMin:O(t,K.hold_cap),skipUntilMin:Ca(W(t,K.skip_until)),skipCapMin:O(t,K.skip_cap),cutDefaultMin:O(t,K.cut_default),cutCapMin:O(t,K.cut_cap),cutReservePct:O(t,K.cut_reserve)},c=ln(s,{currentReservePct:n}),d=ln(s),l=[],{rows:p,records:b}=Fa(t,e,l),m=b.filter(h=>h.read!=="cleared"&&!p.some(k=>k.override.kind===h.kind));return{missing:a,confirmed:i,policy:c,startPolicy:d,socPct:r,revision:Wa(t),active:p,records:b,held:m,problems:l,nowMin:e}}function Lr(t,e,n){let r=Pr(t,e),o=r.fields.find(c=>c.path==="reserve.backupPct"),a=t.plan?.battery_soc??t.dump_to_grid?.battery_soc,i=a?O(e,a):null,s=Ua(e,n,o&&o.known?o.value:null,i);return s?{...r,overrides:s.active.map(c=>c.override),helpers:s}:{...r,helpers:null}}var L={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function pn(t,e,n){let r={kind:t};return e.untilLocal===!0?r.until_local=!0:typeof e.expiryMin=="number"&&(r.expiry_min=e.expiryMin),typeof n=="number"&&(r.expected_revision=n),{domain:"script",service:"turn_on",data:{entity_id:L.start_script,variables:r}}}function $r(t,e){let n={kind:t};return typeof e=="number"&&(n.expected_revision=e),{domain:"script",service:"turn_on",data:{entity_id:L.cancel_script,variables:n}}}var tl=Object.freeze({PROPOSED:{kind:"PROPOSED",label:"Proposed",icon:"mdi:lightbulb-outline",meaning:"Proposed: shown for review, not armed and not applied."},ARMED:{kind:"ARMED",label:"Armed",icon:"mdi:shield-check-outline",meaning:"Armed: scheduled and waiting to start, not yet running."},EXECUTING:{kind:"EXECUTING",label:"Executing",icon:"mdi:progress-clock",meaning:"Executing: a session is running now and no read-back has confirmed this value yet."},APPLIED_VERIFIED:{kind:"APPLIED_VERIFIED",label:"Applied and verified",icon:"mdi:check-circle-outline",meaning:"Applied and verified: a read-back from the system equals this value."},MISMATCH:{kind:"MISMATCH",label:"Mismatch",icon:"mdi:alert-circle-outline",meaning:"Mismatch: what the system reports differs from the intended value."},UNKNOWN:{kind:"UNKNOWN",label:"Unknown",icon:"mdi:help-circle-outline",meaning:"Unknown: this cannot be read, so no value is shown."}});function Fr(t,e){return"The battery is at "+Math.round(t)+" percent, below the "+Math.round(e)+" percent reserve. Nothing is charging. Use Charge Battery if you want it filled."}function Wr(t,e){return t.endMin!==null&&t.endText!==null&&e!==null&&t.endMin>e?"Held by Home Assistant until "+t.endText+" (ends in "+Te(t.endMin-e)+")":"Held by Home Assistant (a record cannot be read here)"}var Ha=["NOT_ACTIVE","REVISION_CONFLICT","REVISION_UNREADABLE","UNKNOWN_KIND"],Va=" Home Assistant keeps the hold, and any raised reserve, until a cancel is confirmed.";function fn(t,e,n){let r=e.data.variables??{},o=se.find(a=>a===r.kind);o!==void 0&&(e.data.entity_id===L.cancel_script?t[o]={revision:typeof r.expected_revision=="number"?r.expected_revision:null,answer:n}:e.data.entity_id===L.start_script&&delete t[o])}function Ga(t,e,n,r,o,a){if(!n)return null;let i=n.revision;if(i!==null&&r!==null&&r>i+1)return null;let s=i!==null&&r!==null&&r>i,c=o!==n.answer,d=o==="CANCELLED "+t+".",l=o!==null&&Ha.some(k=>o.startsWith("REFUSED "+k+" "));if(c&&!d&&!l)return null;if(!s&&!c)return{outcome:"pending",text:"Cancel sent for "+e+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(a===void 0)return{outcome:"pending",text:"Cancel sent for "+e+". The records cannot be read back because the current time is not known."};let p=a.read==="cleared",b=a.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+e+": "+b+(r!==null?" (plan revision "+r+")":"")+"."};if(p&&l)return{outcome:"confirmed",text:"Nothing to cancel for "+e+": "+(a.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+e+": "+b+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let m=a.read==="active"?"a record still holds it until "+(a.endText??"an unknown time"):"a record cannot be read here",h=l&&!s?"Home Assistant did not carry it out. Its answer was: "+o+" "+m.charAt(0).toUpperCase()+m.slice(1):m;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+e+": "+h+"."+Va}}var ae={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function Ba(t,e){let n=p=>t[p]!==void 0,r=n(L.start_script),o=n(L.cancel_script),a=n(K.confirmed),i=n(ae.effective_reserve),s=n(ae.export_hold),c=typeof e=="string"&&e!==""?e:null,d=c===null?"not_configured":n(c)?"installed":"missing",l=[];return r||l.push(L.start_script),o||l.push(L.cancel_script),a||l.push(K.confirmed),i||l.push(ae.effective_reserve),s||l.push(ae.export_hold),d==="missing"&&c!==null&&l.push(c),{startScript:r,cancelScript:o,confirmationSwitch:a,effectiveReserve:i,exportHold:s,guardedDump:d,missing:l}}var Ka="Overrides ready.",za="Overrides only partly ready.",ja="Turn on the confirmation switch: override limits reviewed and confirmed.";function Ya(t,e,n,r){if(!t.startScript&&!t.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+L.start_script+", "+L.cancel_script+") were not found."};if(!t.startScript||!t.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(t.startScript?L.cancel_script:L.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(e===!1)return{kind:"needs_confirmation",text:ja};if(e===null)return{kind:"confirmation_unreadable",text:"The confirmation switch (override limits reviewed and confirmed) cannot be read, so no override can be started."};if(!n.ok)return{kind:"limits_unusable",text:"The override limits are not usable: "+(n.reasons&&n.reasons[0]||"see the limits below.")};if(r!==null)return{kind:"revision_unreadable",text:r.replace(/\.$/,"")+", so no override can be started."};let o=[];return t.effectiveReserve||o.push("the effective-reserve sensor"),t.exportHold||o.push("the export-hold sensor"),t.guardedDump==="missing"&&o.push("the guarded Dump to Grid start script"),o.length?{kind:"ready_with_gaps",text:za+" Not found: "+o.join(", ")+"."}:{kind:"ready",text:Ka}}function pt(t){let e=ae.effective_reserve;if(t[e]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(W(t,e)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let n=O(t,e);return n===null||n<We||n>Ue?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+We+" to "+Ue}:{known:!0,value:n,reason:""}}function Xa(t,e,n,r,o=null){let a=t!==null&&n!==null?n>Math.ceil(t):null,i=o!==null?"Your reserve":"Reserve now";return{nowPct:t,nowReason:e,targetPct:n,targetReason:r,planPct:o!==null&&o.known?o.value:null,planReason:o!==null&&!o.known?o.reason:"",nowText:t!==null?i+" "+t+" %":i+" unknown ("+e+")",targetText:n!==null?"Power cut target "+n+" %":"Power cut target unknown ("+r+")",planText:o===null?null:o.known?"Plan reserve now "+o.value+" %":"Plan reserve now unknown ("+o.reason+")",canRaise:a}}function Ur(t){let e=t.snap.helpers;if(!e)return null;let n=Math.floor(t.nowMs/6e4),r=e.revision.known?e.revision.value:null,o=[L.start_script,L.cancel_script].filter(v=>t.states[v]===void 0),a=t.snap.fields.find(v=>v.path==="reserve.backupPct"),i=a&&a.known?a.value:null,s=e.startPolicy.ok?e.startPolicy.config:null,c=Ba(t.states,t.guardedStart),d=Ya(c,e.confirmed,e.startPolicy.ok?{ok:!0}:{ok:!1,reasons:e.startPolicy.reasons},e.revision.known?null:e.revision.reason),l=t.snap.currentReserve,p=pt(t.states),b=e.active.length>0||e.held.length>0||p.known&&(i===null||p.value!==i),m=Xa(i,l?l.reason:"The backup reserve cannot be read.",s?s.cutReservePct:null,"the override limits are not usable",b?p:null),h=W(t.states,L.last_result);return{kinds:se.map(v=>{let R=e.active.find(_=>_.override.kind===v)??null,w=[],y=null;if(!s)y=e.startPolicy.ok?null:e.startPolicy.reasons[0]??"The override limits are not usable.";else{let _=Ar(v,s,t.clock),E=_.length?_[0]:null,M=Mr(v,n,E?E.expiryMin:null,e.startPolicy,{clock:t.clock,currentReservePct:i});if(!M.ok&&(M.code==="RESERVE_UNKNOWN"||M.code==="RESERVE_BELOW_CURRENT"))y=M.error;else if(v==="prepare_power_cut"&&m.canRaise===!1){let x=m.nowPct,I=Math.ceil(x);y="The power cut target ("+m.targetPct+" %) is not above the reserve now ("+x+" %"+(I===x?"":", which the plan uses as "+I+" %")+"), so it cannot raise the reserve."}else _.length===0?y="No length fits the owner's limits.":w=_.map(x=>({id:x.id,label:x.label,isDefault:x.isDefault,call:x.untilMin!==null?pn(v,{untilLocal:!0},r):pn(v,{expiryMin:x.expiryMin},r)}))}let D=e.held.find(_=>_.kind===v)??null,C=R||null,f=v==="prepare_power_cut"&&C&&typeof C.override.reservePct=="number"&&e.socPct!==null&&e.socPct<C.override.reservePct?Fr(e.socPct,C.override.reservePct):null;return{kind:v,label:ge[v],active:R!==null,activeText:R?"Active until "+R.expiresText+" (ends in "+Te(R.remainingMin)+")":D?Wr(D,n):null,held:D!==null,note:(R?R.note:D?D.note:"")||null,readback:Ga(v,ge[v],t.cancels?.[v],r,h,e.records.find(_=>_.kind===v)),choices:w,blockedReason:y,cancel:R||D?$r(v,r):null,belowReserve:f,reserve:v==="prepare_power_cut"?m:null}}),install:c,readiness:d,lastResult:h,missingScripts:o}}var ye={script:"script.ecco_reserve_set",result_text:"input_text.ecco_reserve_set_result",fields:["value","confirm"],refusal_codes:["NOT_A_NUMBER","OUT_OF_RANGE","NOT_WHOLE","HELPER_UNREADABLE","DEFAULTS_PENDING","RESERVE_UNREADABLE","CONFIRM_NEEDED"],failure_codes:["WRITE_NOT_CONFIRMED"],result_prefixes:["OK","REFUSED","FAILED","WRITING"],min:0,max:80},He=ye.script,Ct=ye.min,Nt=ye.max;function Hr(t){return typeof t=="number"&&Number.isFinite(t)&&Number.isInteger(t)&&t>=Ct&&t<=Nt}function hn(t,e){return!Hr(t)||typeof e!="boolean"?null:{domain:"script",service:"turn_on",data:{entity_id:He,variables:{value:t,confirm:e}}}}function Vr(t){if(typeof t!="object"||t===null)return!1;let e=t;if(e.domain!=="script"||e.service!=="turn_on"||typeof e.data!="object"||e.data===null||Array.isArray(e.data))return!1;let n=e.data;if(Object.keys(e.data).some(a=>a!=="entity_id"&&a!=="variables")||n.entity_id!==He||typeof n.variables!="object"||n.variables===null||Array.isArray(n.variables))return!1;let r=n.variables,o=Object.keys(n.variables);return o.length!==2||!o.includes("value")||!o.includes("confirm")?!1:Hr(r.value)&&typeof r.confirm=="boolean"}var Z={owner_reserve:"input_number.ecco_minimum_reserve_soc",first_run_flag:"input_boolean.ecco_defaults_initialized",floor_status:"sensor.ecco_reserve_floor_status",floor_below:"binary_sensor.ecco_reserve_floor_registers_below_reserve"},ht=ye.result_text,qa=3e4,Ja=["MATCH","BELOW","ABOVE","PENDING","UNREADABLE"],Gr="A register reading is not proof of how the battery behaves.";function Br(t){return typeof t=="number"&&Number.isFinite(t)&&Number.isInteger(t)&&t>=0&&t<=100?t:null}function Kr(t,e){if(typeof t!="string")return null;let n=t.replace(/\s+/g," ").trim();return n===""?null:n.slice(0,e)}function Qa(t){let e=Z.floor_status,n=Z.floor_below,r=k=>({available:!1,status:"UNAVAILABLE",floorPct:null,planPct:null,headline:k,reason:null,flagState:"unavailable",flagText:"The warning sensor was not read.",problem:k});if(t[e]===void 0)return r("The floor read-back was not found, so nothing can be said about the inverter's floor registers.");let o=W(t,e);if(o===null)return r("The floor read-back cannot be read (it is unavailable or unknown), so nothing can be said about the inverter's floor registers.");if(!Ja.includes(o))return r("The floor read-back reads a state this card does not know ("+o.slice(0,24)+"), so it is not used.");let a=o,i=t[e]?.attributes??{},s=Br(i.floor_percent),c=Br(i.effective_reserve_percent),d=Kr(i.reason,200),l;a==="MATCH"?l=(s!==null&&c!==null?"The inverter's floor registers read "+s+" %, the same as the reserve ECCO's plan uses ("+c+" %). ":"The inverter's floor registers read the same as the reserve ECCO's plan uses. ")+Gr:a==="BELOW"?l=(s!==null&&c!==null?"The inverter's floor registers read "+s+" %, below the reserve ECCO's plan uses ("+c+" %). ":"The inverter's floor registers read below the reserve ECCO's plan uses. ")+"For now your reserve is a setting inside ECCO: it shapes ECCO's own plan and export starts, and the inverter has not been set to it.":a==="ABOVE"?l=(s!==null&&c!==null?"The inverter's floor registers read "+s+" %, above the reserve ECCO's plan uses ("+c+" %). ":"The inverter's floor registers read above the reserve ECCO's plan uses. ")+Gr:a==="PENDING"?l="Waiting: the registers cannot be compared with the reserve right now (a lease, a restore, another write, an edit or a fresh configuration read is pending). Nothing is wrong.":l="The inverter's floor registers cannot be read, so nothing can be said about them.";let p=t[n]===void 0?null:W(t,n);if(p!=="on"&&p!=="off")return{available:!1,status:a,floorPct:s,planPct:c,headline:l,reason:d,flagState:"unavailable",flagText:"The warning sensor cannot be read.",problem:t[n]===void 0?"The floor read-back warning sensor was not found.":"The floor read-back warning sensor cannot be read."};let b=p,m=a==="BELOW"||a==="UNREADABLE",h=b==="on"?"Warning on: the registers read below the reserve, or cannot be read.":"Warning off. That is only what the registers say; it does not tell what the battery will do.";return b==="on"!==m?{available:!1,status:a,floorPct:s,planPct:c,headline:l,reason:d,flagState:b,flagText:h,problem:"The two floor read-back sensors disagree ("+a+", warning "+b+")."}:{available:!0,status:a,floorPct:s,planPct:c,headline:l,reason:d,flagState:b,flagText:h,problem:null}}var Za={NOT_A_NUMBER:"Refused: the value was not one number. Nothing was written.",OUT_OF_RANGE:"Refused: the value is outside the allowed range. Nothing was written.",NOT_WHOLE:"Refused: the value must be a whole percent. Nothing was written.",HELPER_UNREADABLE:"Refused: your reserve (or its range) cannot be read, so a change cannot be judged. Nothing was written.",DEFAULTS_PENDING:"Refused: the first-run defaults are still pending, so a value written now would not last (the first-run seed would put its starting value over it at the next start). Nothing was written.",RESERVE_UNREADABLE:"Refused: the reserve ECCO's plan uses cannot be read, so a lowering cannot be judged. Nothing was written.",CONFIRM_NEEDED:"Not changed: Home Assistant asks you to confirm this change first. Nothing was written."},ei={WRITE_NOT_CONFIRMED:"Not confirmed: your reserve did not read back as requested after the write. Check it above. Nothing was retried."},ti="Home Assistant reports the request went through.",ni="Home Assistant reports that your reserve already was that value. Nothing was written.",ri="Not finished: Home Assistant has not written its final answer. If this stays, the run did not finish and your reserve may or may not have changed.",oi="No answer yet.",ft="An answer this card does not know. It is shown as it is.";function ai(t){let e=ht;if(t[e]===void 0)return{kind:"unavailable",code:null,text:null,lead:"The script's result text was not found, so its answers cannot be shown.",noChange:!1};let n=t[e]?.state;if(typeof n!="string"||n==="unavailable")return{kind:"unavailable",code:null,text:null,lead:"The script's result text cannot be read, so its answers cannot be shown.",noChange:!1};let r=Kr(n==="unknown"?"":n,255);if(r===null)return{kind:"none",code:null,text:null,lead:oi,noChange:!1};let o=ye.result_prefixes,a=/^[A-Z]+/.exec(r)?.[0]??"";if(!o.includes(a))return{kind:"unknown",code:null,text:r,lead:ft,noChange:!1};if(a==="OK"){let c=/NO CHANGE/.test(r);return{kind:"ok",code:null,text:r,lead:c?ni:ti,noChange:c}}if(a==="WRITING")return{kind:"writing",code:null,text:r,lead:ri,noChange:!1};let i=/^[A-Z]+ ([A-Z_]+)\b/.exec(r)?.[1]??"";return a==="REFUSED"?ye.refusal_codes.includes(i)?{kind:"refused",code:i,text:r,lead:Za[i]??ft,noChange:!1}:{kind:"unknown",code:null,text:r,lead:ft,noChange:!1}:ye.failure_codes.includes(i)?{kind:"failed",code:i,text:r,lead:ei[i]??ft,noChange:!1}:{kind:"unknown",code:null,text:r,lead:ft,noChange:!1}}var ii=/^[+-]?\d+(?:\.\d+)?$/;function si(t,e,n){let r=t.trim();if(r==="")return{ok:!1,code:"EMPTY",text:"Type a whole percent from "+e+" to "+n+"."};if(!ii.test(r))return{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+e+" to "+n+"."};let o=Number(r);return Number.isFinite(o)?Number.isInteger(o)?o<e||o>n?{ok:!1,code:"OUT_OF_RANGE",text:"Your reserve must be from "+e+" to "+n+" percent."}:{ok:!0,value:o}:{ok:!1,code:"NOT_WHOLE",text:"Your reserve must be a whole percent."}:{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+e+" to "+n+"."}}function mn(){return{draft:null,confirming:null,sent:null}}function Ce(t){return t===null?"unknown":t+" %"}function ci(t,e){let n=t[e]?.attributes??{},r=typeof n.min=="number"?n.min:null,o=typeof n.max=="number"?n.max:null;if(r===null||o===null||!Number.isFinite(r)||!Number.isFinite(o))return null;let a=Math.max(Ct,Math.ceil(r)),i=Math.min(Nt,Math.floor(o));return a<=i?{lo:a,hi:i}:null}function li(t,e,n){let r=e.known&&e.value!==null&&e.value>t?" A power-cut reserve is running, so the plan keeps using "+e.value+" % until it ends.":"";return n<t?"Lowering your reserve from "+t+" % to "+n+" % lets ECCO's own export starts, and what the TOU editor accepts, go down to "+n+" %. It does not change the inverter."+r:e.known&&e.value!==null&&n<e.value?"Your reserve "+t+" % to "+n+" % stays below the reserve ECCO's plan uses now ("+(e.value??"?")+" %), because a power-cut reserve is running. The plan keeps using "+(e.value??"?")+" % until it ends.":"Home Assistant asked for a confirmation before setting your reserve to "+n+" %. Nothing is written until you confirm. It does not change the inverter."}function di(t){return(t.status==="MATCH"||t.status==="BELOW"||t.status==="ABOVE")&&t.floorPct!==null?t.floorPct+" %":t.status==="PENDING"?"waiting":t.status==="UNREADABLE"?"cannot be read":"unknown"}function zr(t){let{states:e,ownerEntity:n,ui:r}=t,o=ut(e,n),a=pt(e),i=Qa(e),s=ai(e),c=e[ht]===void 0?null:e[ht]?.state??null,d=n===Z.owner_reserve?ci(e,Z.owner_reserve):null,l=d?d.lo:Ct,p=d?d.hi:Nt,b="none",m=null,h=r.sent;if(h!==null&&(c===h.answerBefore?b=t.nowMs-h.atMs>qa?"no_answer":"waiting":b="answered"),h!==null&&b==="answered"){let I=o.known?o.value:null;s.kind==="ok"?m=I===h.value?{outcome:"confirmed",text:"Confirmed: your reserve reads "+h.value+" %."}:{outcome:"not_confirmed",text:"NOT confirmed: Home Assistant reported OK, but your reserve reads "+Ce(I)+" now, not "+h.value+" %."}:s.kind==="refused"?m={outcome:"refused",text:"Your reserve reads "+Ce(I)+"."}:s.kind==="failed"?m={outcome:"not_confirmed",text:"Your reserve reads "+Ce(I)+" now. Check it in Home Assistant's settings."}:s.kind==="writing"?m={outcome:"pending",text:"Your reserve reads "+Ce(I)+" now; the request has not finished."}:m={outcome:"unknown",text:"Your reserve reads "+Ce(I)+"."}}let k={phase:b,answerRaw:c,readback:m,sentText:h===null?null:"Sent: set your reserve to "+h.value+" %"+(h.confirm?" (confirmed).":".")},v=null;t.scriptPresent?n!==Z.owner_reserve?v=n===void 0||n===""?"No reserve entity is configured (plan.reserve), so your reserve cannot be changed here.":"This card's reserve entity (plan.reserve) is not the helper the guarded reserve script writes, so your reserve cannot be changed here.":!o.known||o.value===null?v="Your reserve cannot be read ("+o.reason.replace(/\.$/,"")+"), so it cannot be changed here.":d===null?v="The allowed range of your reserve cannot be read, so it cannot be changed here.":W(e,Z.first_run_flag)!=="on"?v="The first-run defaults are still pending (the first-run flag does not read on), so a value written now would not last and the guarded reserve script would refuse it. Nothing is sent.":s.kind==="unavailable"?v="Your reserve cannot be changed here. "+s.lead:i.available?b==="waiting"&&(v="Waiting for Home Assistant to answer the last request."):v=(i.problem??"The floor read-back is not available.").replace(/\.$/,"")+", so the control is off until it is.":v="The guarded reserve script was not found, so your reserve cannot be changed here.";let R=v===null,w=o.known&&o.value!==null?o.value:null,y=r.draft!==null?r.draft:w===null?"":String(w),D=si(y,l,p),C=null,f=null,_="none",E=null,M=null;if(!D.ok)C=r.draft===null?null:D.text;else if(w!==null){f=D.value;let I=h!==null&&b==="answered"&&!h.confirm&&h.value===f&&s.kind==="refused"&&s.code==="CONFIRM_NEEDED";f===w?(_="no_change",C=r.draft===null?null:"This is already your reserve."):!a.known&&f<w?(_="blocked",C="The reserve ECCO's plan uses cannot be read ("+a.reason+"), so a lowering cannot be judged and is not offered."):I||a.known&&a.value!==null&&(f<w||f<a.value)?(_="lower_confirm",E="Lower to "+f+" %",r.confirming!==null&&r.confirming.value===f&&(M={value:f,text:li(w,a,f),confirmText:"Confirm: set "+f+" %",keepText:"Keep "+w+" %"})):(_="set",E="Set to "+f+" %")}let x={enabled:R,disabledWhy:v,lo:l,hi:p,fieldText:y,value:f,problem:C,action:_,setText:E,confirm:M};return{standing:"Your reserve is a setting inside ECCO's plan. Ordinary use of the house can still take the battery below it, and it does nothing if Home Assistant is down. An independent reserve is planned for a later version.",ownerText:Ce(w),ownerKnown:w!==null,planText:Ce(a.known?a.value:null),planKnown:a.known,floorText:di(i),readback:i,result:s,request:k,edit:x}}function jr(t,e){return{draft:e,confirming:null,sent:t.sent}}function Yr(t,e,n){let r=e.edit;if(!r.enabled||r.value===null||e.request.phase==="waiting")return{ui:t,call:null};if(r.action==="lower_confirm")return{ui:{draft:t.draft,confirming:{value:r.value},sent:t.sent},call:null};if(r.action!=="set")return{ui:t,call:null};let o=hn(r.value,!1);return o===null?{ui:t,call:null}:{ui:{draft:t.draft,confirming:null,sent:{value:r.value,confirm:!1,answerBefore:e.request.answerRaw,atMs:n}},call:o}}function Xr(t,e,n){let r=e.edit;if(!r.enabled||r.value===null||r.action!=="lower_confirm"||e.request.phase==="waiting")return{ui:t,call:null};let o=t.confirming!==null&&t.confirming.value===r.value;if(!o)return{ui:t,call:null};let a=hn(r.value,o);return a===null?{ui:t,call:null}:{ui:{draft:t.draft,confirming:null,sent:{value:r.value,confirm:o,answerBefore:e.request.answerRaw,atMs:n}},call:a}}function qr(t){return{draft:null,confirming:null,sent:t.sent}}var ee="ecco-controls-card",Ot="sensor.ecco_start_inhibit_sync_state",Pt="sensor.ecco_start_inhibit_sync_age",Jr=t=>typeof t=="string"&&/^[a-z_]+\.[a-z0-9_]+$/.test(t);function Qr(t){if(typeof t!="object"||t===null||Array.isArray(t))throw new Error(`${ee}: invalid configuration`);let e=t,n=e.plan;if(n!==void 0){if(typeof n!="object"||n===null||Array.isArray(n))throw new Error(`${ee}: plan must be a mapping`);for(let[a,i]of Object.entries(n))if(i!==void 0&&!Jr(i))throw new Error(`${ee}: plan.${a} must be an entity id`)}let r=e.sources;if(r!==void 0){if(typeof r!="object"||r===null||Array.isArray(r))throw new Error(`${ee}: sources must be a mapping`);for(let[a,i]of Object.entries(r))if(i!==void 0&&!Jr(i))throw new Error(`${ee}: sources.${a} must be an entity id`)}if(e.reserve_panel!==void 0&&typeof e.reserve_panel!="boolean")throw new Error(`${ee}: reserve_panel must be true or false`);let o=e.surface;if(o!==void 0&&o!=="flat"&&o!=="dock"&&o!=="scene")throw new Error(`${ee}: surface must be flat, dock or scene`);return{...e,type:String(e.type??`custom:${ee}`)}}function Zr(t){let e={reserve:gn(t)};return t.plan?.battery_soc&&(e.battery_soc=t.plan.battery_soc),{type:"custom:ecco-energy-actions-card",show_plan:!0,plan:e}}var gn=t=>t.plan?.reserve??Z.owner_reserve,eo={type:`custom:${ee}`,surface:"flat",plan:{reserve:Z.owner_reserve,battery_soc:"sensor.ecco_battery_soc"},sources:{}};var ui={hold_battery:4320,prepare_power_cut:10080},mt=(t,e)=>Object.keys(t).every(n=>e.includes(n)),to=t=>typeof t=="number"&&Number.isInteger(t)&&t>=0&&t<=1e9;function pi(t){if(t.domain!=="script"||t.service!=="turn_on"||typeof t.data!="object"||t.data===null||Array.isArray(t.data))return!1;let e=t.data;if(!mt(t.data,["entity_id","variables"])||e.entity_id!==L.start_script||typeof e.variables!="object"||e.variables===null||Array.isArray(e.variables))return!1;let n=e.variables;if(!mt(n,["kind","expiry_min","until_local","expected_revision"])||n.kind!=="hold_battery"&&n.kind!=="prepare_power_cut"||"expected_revision"in n&&!to(n.expected_revision))return!1;let r="expiry_min"in n,o="until_local"in n;if(r===o)return!1;if(o)return n.until_local===!0&&n.kind==="hold_battery";let a=n.expiry_min;return typeof a=="number"&&Number.isInteger(a)&&a>=1&&a<=ui[n.kind]}function fi(t){if(t.domain!=="script"||t.service!=="turn_on"||typeof t.data!="object"||t.data===null||Array.isArray(t.data))return!1;let e=t.data;if(!mt(t.data,["entity_id","variables"])||e.entity_id!==L.cancel_script||typeof e.variables!="object"||e.variables===null||Array.isArray(e.variables))return!1;let n=e.variables;return!mt(n,["kind","expected_revision"])||n.kind!=="hold_battery"&&n.kind!=="skip_tonight"&&n.kind!=="prepare_power_cut"?!1:!("expected_revision"in n)||to(n.expected_revision)}function no(t){if(typeof t!="object"||t===null||Array.isArray(t))return!1;let e=t;return mt(e,["domain","service","data"])?pi(e)||fi(e)||Vr(t):!1}function bn(t,e){if(typeof t!="number"||!Number.isFinite(t))return null;let r=(d=>((Math.floor(d/6e4)-e(d))%1440+1440)%1440)(t),o=e(t),a=o-e(t+864e5);if(a===0)return{nowWallMin:r,day:{changeAtMin:0,deltaMin:0}};if(a!==60&&a!==-60)return null;let i=t,s=t+864e5;for(;s-i>6e4;){let d=Math.floor((i+s)/2);e(d)===o?i=d:s=d}let c=((Math.floor(s/6e4)-o)%1440+1440)%1440;return{nowWallMin:r,day:{changeAtMin:c,deltaMin:a}}}function ro(t){return bn(t,e=>new Date(e).getTimezoneOffset())}var hi=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function oo(t){if(!t)return null;let e=hi.exec(t.trim());if(!e)return null;let[,n,r,o,a,i,s]=e,c=new Date(Number(n),Number(r)-1,Number(o),Number(a),Number(i),Number(s));return Number.isNaN(c.getTime())?null:c}var mi=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;function gt(t,e){if(!e)return{id:null,status:"unconfigured",state:null,attrs:{}};let n=t[e],r=n?.state,o=n&&n.attributes&&typeof n.attributes=="object"?n.attributes:{};return typeof r!="string"?{id:e,status:"missing",state:null,attrs:o}:r===""?{id:e,status:"empty",state:null,attrs:o}:r==="unavailable"?{id:e,status:"unavailable",state:null,attrs:o}:r==="unknown"?{id:e,status:"unknown",state:null,attrs:o}:{id:e,status:"ok",state:r,attrs:o}}function Ve(t,e){let n=gt(t,e);return n.status==="ok"?n.state:null}function bt(t,e){let n=Ve(t,e)?.trim();if(n===void 0||!mi.test(n))return null;let r=Number(n);return Number.isFinite(r)?r:null}function vn(t,e){let n=Ve(t,e);return n==="on"?!0:n==="off"?!1:null}function Ne(t,e){let n=Ve(t,e);return n===null?null:n.split(/[,;]/).map(r=>r.trim()).filter(r=>r!==""&&r.toUpperCase()!=="NONE")}var Vl={[["STOP","SOC","UNREADABLE"].join("_")]:on.unreadable,[["STOP","SOC","BELOW","RESERVE"].join("_")]:on.belowReserve};var yi=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/,ki=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],Ei=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function ke(t,e){if(typeof t!="number"||!Number.isFinite(t))return null;try{let n=new Intl.DateTimeFormat("en-GB",{timeZone:e,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"}),r={};for(let l of n.formatToParts(new Date(t)))l.type!=="literal"&&(r[l.type]=Number(l.value));let{year:o,month:a,day:i,hour:s,minute:c,second:d}=r;return[o,a,i,s,c,d].some(l=>l===void 0||!Number.isFinite(l))?null:{y:o,mo:a,d:i,h:s,mi:c,s:d}}catch{return null}}var It=t=>Date.UTC(t.y,t.mo-1,t.d,t.h,t.mi,t.s);function _n(t,e){if(typeof t!="string")return null;if(!e){let p=oo(t);return p===null?null:p.getTime()}let n=yi.exec(t.trim());if(!n)return null;let r={y:Number(n[1]),mo:Number(n[2]),d:Number(n[3]),h:Number(n[4]),mi:Number(n[5]),s:Number(n[6])};if(r.mo<1||r.mo>12||r.d<1||r.d>31||r.h>23||r.mi>59||r.s>59)return null;let o=It(r);if(!Number.isFinite(o))return null;let a=ke(o-12*36e5,e),i=ke(o+12*36e5,e);if(a===null||i===null)return null;let s=It(a)-(o-12*36e5),c=It(i)-(o+12*36e5),d=p=>{let b=ke(p,e);return b!==null&&It(b)===o},l=[o-s,o-c].filter(d);return l.length?Math.min(...l):o-s}var Ge=t=>String(t).padStart(2,"0");function wn(t,e){if(typeof t!="number"||!Number.isFinite(t))return null;if(!e){let r=new Date(t);return`${Ge(r.getHours())}:${Ge(r.getMinutes())}`}let n=ke(t,e);return n===null?null:`${Ge(n.h)}:${Ge(n.mi)}`}function Dt(t,e){if(typeof t!="number"||!Number.isFinite(t))return null;let n;if(e)n=ke(t,e);else{let o=new Date(t);n={y:o.getFullYear(),mo:o.getMonth()+1,d:o.getDate(),h:o.getHours(),mi:o.getMinutes(),s:0}}return n===null?null:`${ki[new Date(Date.UTC(n.y,n.mo-1,n.d)).getUTCDay()]} ${n.d} ${Ei[n.mo-1]} ${Ge(n.h)}:${Ge(n.mi)}`}function ao(t,e){if(!e)return{status:"unconfigured",by:[]};let n=t[e]?.state;if(typeof n!="string"||n===""||n==="unknown"||n==="unavailable")return{status:"unreadable",by:[]};if(n==="clear")return{status:"clear",by:[]};let r=t[e]?.attributes?.held_by,o=(Array.isArray(r)?r.map(String):String(r??"").split(/[,;]/)).map(i=>i.trim().toLowerCase()).filter(Boolean),a=[...new Set(o.map(i=>cr[i]??rn))];return{status:"held",by:a.length?a:[rn]}}var ie={overrides:"Overrides",reserve:"Your reserve",open:"Show",close:"Hide",notInstalled:"Overrides are not installed here.",startFold:"Start an override",reserveFold:"Change your reserve",set:"Set",group:"Overrides and your reserve",cancelOne:"Cancel {label}",startOne:"{label}: start for {len}",startGroup:"{label}: {verb}"},io={hold_battery:"ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",skip_tonight:"ECCO will not start an export or a Gentle charge tonight. The inverter's own cheap-rate charging is not changed.",prepare_power_cut:"Raises the reserve ECCO plans with and holds back exports and Gentle charging. It does not charge the battery and is not a guaranteed backup."},$={summaryNone:"No override is on.",summaryOn:"{names} on.",running:"Override on until {until} ({left} left).",runningUnknown:"An override is on but its end time cannot be read.",idle:"Not on.",skipIdle:"Skip tonight is off. You can start it on the Gentle card.",startFor:"Start for",startAgainFor:"Start again for",cancel:"Cancel",reserveNow:"Your reserve {now}. Power cut target {target}.",belowReserve:"The battery is at {level} %, below the {res} % reserve this override raised. Nothing is charging.",notOffered:"{label} cannot be started right now. Your override limits do not allow a length.",prepareNotRaising:"Prepare for power cut is not offered: its reserve is not above your reserve.",prepareReserveUnknown:"Prepare for power cut is not offered: your reserve cannot be read.",cancelPending:"Cancel sent for {label}. Waiting for Home Assistant to confirm it.",cancelConfirmed:"{label} cancelled.",cancelNotConfirmed:"Cancel NOT confirmed for {label}: it may still be on. Check the line above.",cancelNothing:"Nothing to cancel: {label} is not on.",started:"{label} started.",cancelled:"{label} cancelled."},Lt={ready:null,ready_with_gaps:"Some override status cannot be read right now.",needs_confirmation:"The override limits have not been confirmed, so no override can be started. Confirm them on the Geek dashboard.",confirmation_unreadable:"Overrides cannot be read, so ECCO will not start a charge or an export.",limits_unusable:"The override limits are not usable, so no override can be started.",revision_unreadable:"Overrides cannot be started right now: the plan state cannot be read.",partial:"Overrides are only partly installed, so they cannot be started or cancelled here.",not_installed:"Overrides are not installed here."},ve={dongleRefuses:"The dongle also refuses a start while this is on.",notConfirmed:"The dongle has not confirmed this yet; ECCO's own starts are held back.",oldFirmware:"ECCO's own starts are held back. Until the R1 firmware is running, this does not stop a press of the dongle's own Start button.",administrator:"Overrides and your reserve are ECCO settings that an administrator can still change.",unreadable:"Overrides cannot be read, so ECCO will not start a charge or an export."},so={POLICY_UNCONFIRMED:"Not started: the override limits have not been confirmed.",POLICY_INVALID:"Not started: the override limits are not valid.",UNKNOWN_KIND:"Not changed: ECCO does not know that override.",EXPIRY_NOT_WHOLE:"Not started: the length must be a whole number of minutes.",UNTIL_NOT_ALLOWED:"Not started: Prepare for power cut has no until-a-time choice.",RESERVE_UNKNOWN:"Not started: your reserve cannot be read.",RESERVE_BELOW_CURRENT:"Not started: the power cut reserve is below your reserve. An override never lowers a reserve.",EXPIRY_MISSING:"Not started: an override needs an end time.",EXPIRY_BELOW_MIN:"Not started: that is shorter than the shortest allowed override.",EXPIRY_ABOVE_CAP:"Not started: that is longer than your limit for this override.",EXPIRY_ABOVE_CEILING:"Not started: that is longer than the longest allowed override.",REVISION_UNREADABLE:"Not changed: the plan state cannot be read.",REVISION_CONFLICT:"Not changed: the plan changed since you looked. Look again and try once more.",NOT_ACTIVE:"Nothing to cancel: that override is not on."},co="Home Assistant refused this. Nothing was changed.",X={summary:"{now} (planning limit).",summaryUnknown:"Cannot be read right now.",yours:"Your reserve (planning limit)",plan:"Plan is using",line:"Your reserve is a planning limit inside ECCO. It is not a guaranteed emergency reserve: the house can still use the battery below it, and it does nothing if Home Assistant fails.",effect:"Changing your reserve changes what ECCO's plan uses. It does not change the inverter.",fieldLabel:"Set your reserve (whole percent, {lo} to {hi})",fieldAria:"Your reserve in percent, {lo} to {hi}",confirmLower:"Lowering your reserve from {from} % to {to} % lets ECCO plan and start exports down to {to} %. It does not change the inverter.",confirmKeeps:" A power-cut reserve is running, so the plan keeps using {plan} % until it ends.",confirmAsked:"Home Assistant asked for a confirmation before setting your reserve to {to} %. Nothing is changed until you confirm.",confirmBelowPlan:"Your reserve {from} % to {to} % stays below the reserve ECCO's plan uses now ({plan} %), because a power-cut reserve is running.",blockedLowering:"A lowering needs the reserve ECCO's plan uses, and that cannot be read right now.",floorNote:"The inverter's own floor is below your reserve, so your reserve is a planning limit only.",sent:"Sent: set your reserve to {n} %{confirmed}.",sentConfirmed:" (confirmed)",waiting:"Waiting for Home Assistant's answer.",noAnswer:"No answer after 30 seconds. Your reserve may or may not have changed: check the value above.",done:"Done: your reserve reads {n} %.",notConfirmed:"Not confirmed: your reserve reads {now} now, not {n} %. Check it above.",notFinished:"Not finished: Home Assistant has not written its final answer. Your reserve reads {now} now.",unknownAnswer:"Home Assistant gave an answer ECCO does not know. Your reserve reads {now} now.",alreadyThat:"This is already your reserve.",noChange:"Home Assistant reports that your reserve already was that value. Nothing was changed."},_e={notSetUp:"Changing your reserve is not set up here.",ownerUnreadable:"Your reserve cannot be read, so it cannot be changed here.",rangeUnreadable:"The allowed range of your reserve cannot be read, so it cannot be changed here.",firstRun:"ECCO's first-run defaults are still being set, so a change now would not last.",resultUnavailable:"Changing your reserve is off: Home Assistant's answer to it cannot be read.",floorUnreadable:"Changing your reserve is off while the inverter's own floor cannot be read.",waiting:"Waiting for Home Assistant to answer the last change.",other:"Changing your reserve is not available right now."},xn={NOT_A_NUMBER:"Not changed: the value was not one number.",OUT_OF_RANGE:"Not changed: the value is outside the allowed range.",NOT_WHOLE:"Not changed: the value must be a whole percent.",HELPER_UNREADABLE:"Not changed: your reserve or its range cannot be read.",DEFAULTS_PENDING:"Not changed: ECCO's first-run defaults are still being set, so a change now would not last.",RESERVE_UNREADABLE:"Not changed: the reserve ECCO's plan uses cannot be read, so a lowering cannot be judged.",CONFIRM_NEEDED:"Not changed: Home Assistant asks you to confirm this change first.",WRITE_NOT_CONFIRMED:"Not confirmed: your reserve did not read back as requested after the change."};function Si(t){if(typeof t!="string")return!1;let e=/^ecco-r1\/(\d+)\.(\d+)$/.exec(t.trim());return e!==null&&Number(e[1])===1&&Number(e[2])>=0}var Ri=900,Ai=Object.freeze({hold_battery:"HOLD_BATTERY",skip_tonight:"SKIP_TONIGHT",prepare_power_cut:"PREPARE_POWER_CUT"});function lo(t,e){let n=e.sources??{};return{contract:n.r1_contract?Ve(t,n.r1_contract):null,syncState:Ve(t,n.start_inhibit_sync_state??Ot),syncAgeS:bt(t,n.start_inhibit_sync_age??Pt),dongleTokens:n.start_inhibit?Ne(t,n.start_inhibit):void 0}}function yn(t,e,n){if(!Si(n.contract))return ve.oldFirmware;if(!e)return ve.dongleRefuses;let r=Array.isArray(n.dongleTokens)&&n.dongleTokens.map(a=>a.toUpperCase()).includes(Ai[t]),o=n.syncAgeS!==null&&n.syncAgeS>=0&&n.syncAgeS<=Ri;return n.syncState==="IN_SYNC"&&r&&o?ve.dongleRefuses:ve.notConfirmed}function Mi(t,e){let n=ke(t,e);return n===null?new Date(t).getTimezoneOffset():Math.round((t-Date.UTC(n.y,n.mo-1,n.d,n.h,n.mi,n.s))/6e4)}var Ti=(t,e,n)=>{if(t===null)return"--";let r=Dt(e,n),o=Dt(t,n);return r!==null&&o!==null&&r.slice(0,r.lastIndexOf(" "))===o.slice(0,o.lastIndexOf(" "))?wn(t,n):o};function Ci(t,e){if(t===null)return null;let n=t.trim(),r=/^REFUSED ([A-Z][A-Z0-9_]*)\b/.exec(n);if(r)return so[r[1]]??co;let o=/^STARTED ([a-z_]+)\b/.exec(n);if(o)return F($.started,{label:e(o[1])});let a=/^CANCELLED ([a-z_]+)\b/.exec(n);return a?F($.cancelled,{label:e(a[1])}):null}function uo(t){let{cfg:e,states:n,nowMs:r,timeZone:o}=t,a=Lr(Zr(e),n,Math.floor(r/6e4)),i=o?bn(r,w=>Mi(w,o)):ro(r),s=Ur({snap:a,states:n,nowMs:r,clock:i,guardedStart:null,cancels:t.cancels}),c={installed:!1,summary:$.summaryNone,notice:Lt.not_installed??null,kinds:[],running:0,unreadable:!1,generalSentence:null,administrator:ve.administrator,lastAnswer:null,autoOpen:!1};if(s===null)return{...c,summary:Lt.not_installed??""};let d=lo(n,e),p=ao(n,ae.export_hold).status==="unreadable"||(a.helpers?.records??[]).some(w=>w.read==="unreadable"),b=s.readiness.kind==="ready"||s.readiness.kind==="ready_with_gaps",m=p?ve.unreadable:Lt[s.readiness.kind]??null,h=se.map(w=>{let y=s.kinds.find(u=>u.kind===w),D=ge[w],C=a.helpers?.active.find(u=>u.override.kind===w)??null,f=y.active||y.held,_;if(C){let u=_n(`${C.expiresText}:00`,o);_=F($.running,{until:Ti(u,r,o),left:an(C.remainingMin)})}else y.held?_=$.runningUnknown:_=w==="skip_tonight"?$.skipIdle:$.idle;let E=w==="skip_tonight"||!b?[]:y.choices.map(u=>({id:u.id,label:u.label,isDefault:u.isDefault,call:u.call})),M=null;w!=="skip_tonight"&&b&&E.length===0&&(w==="prepare_power_cut"&&y.reserve?.nowPct===null?M=$.prepareReserveUnknown:w==="prepare_power_cut"&&y.reserve?.canRaise===!1?M=$.prepareNotRaising:M=F($.notOffered,{label:D}));let x=a.helpers?.socPct??null,I=C&&typeof C.override.reservePct=="number"?C.override.reservePct:null,H=w==="prepare_power_cut"&&I!==null&&x!==null&&x<I?F($.belowReserve,{level:String(Math.round(x)),res:String(Math.round(I))}):null,le=w==="prepare_power_cut"&&y.reserve?F($.reserveNow,{now:y.reserve.nowPct===null?"--":`${y.reserve.nowPct} %`,target:y.reserve.targetPct===null?"--":`${y.reserve.targetPct} %`}):null,Q=null;if(y.readback){let u=y.readback.outcome==="pending"?$.cancelPending:y.readback.outcome==="confirmed"?/^Nothing to cancel/.test(y.readback.text)?$.cancelNothing:$.cancelConfirmed:$.cancelNotConfirmed;Q={outcome:y.readback.outcome,text:F(u,{label:D})}}return{kind:w,label:D,running:f,status:_,oneLiner:io[w]??"",sentence:yn(w,f,d),reserveLine:le,belowReserve:H,choices:E,notOffered:M,cancel:y.cancel,readback:Q}}),k=h.filter(w=>w.running),v=n[L.last_result]?.state??null,R=t.answerBefore!==void 0&&v!==null&&v!==t.answerBefore&&v!=="unknown"&&v!=="unavailable"&&v!==""?v:null;return{installed:!0,summary:k.length?F($.summaryOn,{names:k.map(w=>w.label).join(", ")}):$.summaryNone,notice:m,kinds:h,running:k.length,unreadable:p,generalSentence:k.length===0?yn("hold_battery",!1,d):null,administrator:ve.administrator,lastAnswer:Ci(R,w=>ge[w]??w),autoOpen:k.length>0||p}}var kn=Object.freeze({communications:"sensor.ecco_health_communications",runtime_configuration:"sensor.ecco_health_runtime_configuration",telemetry_online:"binary_sensor.ecco_clock_dongle_telemetry_online",configuration_online:"binary_sensor.ecco_clock_dongle_configuration_online",ntp_synced:"binary_sensor.ecco_clock_dongle_ntp_synced",raw_cache_valid:"binary_sensor.ecco_clock_dongle_manual_configuration_raw_cache_valid",inverter_state:"sensor.ecco_clock_dongle_ecco_inverter_system_state",inverter_warning:"sensor.ecco_clock_dongle_ecco_inverter_warning",inverter_fault:"sensor.ecco_clock_dongle_ecco_inverter_fault",manual_write:"binary_sensor.ecco_clock_dongle_manual_write_in_progress",rtc_correction:"binary_sensor.ecco_clock_dongle_rtc_correction_in_progress",free_operation:"binary_sensor.ecco_clock_dongle_free_power_operation_in_progress",free_active:"binary_sensor.ecco_clock_dongle_free_power_active",free_snapshot:"binary_sensor.ecco_clock_dongle_free_power_snapshot_valid",dump_operation:"binary_sensor.ecco_clock_dongle_dump_to_grid_operation_in_progress",dump_active:"binary_sensor.ecco_clock_dongle_dump_to_grid_active",dump_snapshot:"binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid",free_recovery:"sensor.ecco_clock_dongle_free_power_recovery_state",dump_recovery:"sensor.ecco_clock_dongle_dump_to_grid_recovery_state",supervision:"sensor.ecco_supervision_status",start_failures:"sensor.ecco_health_start_failures",fallback:["sensor.ecco","fallback_status"].join("_")}),Ke={link:"Dongle link",configuration:"Configuration",clock:"Clock",inverter:"Inverter",sessions:"Charge sessions",recovery:"Recovery",supervision:"Supervision",profile:"Saved profile"},Ni=(t,e)=>{let n=gt(t,e);return n.status==="missing"||n.status==="unconfigured"?null:t[n.id]?.state??null},$t=t=>t===null||["unknown","unavailable","none",""].includes(t.toLowerCase()),po=t=>t==="NONE"||t.startsWith("ACCEPTED");function Be(t,e){let n=e.find(o=>o.status==="bad");if(n)return{key:t,label:Ke[t],status:"bad",reason:n.reason};let r=e.find(o=>o.status==="missing");return r?{key:t,label:Ke[t],status:"missing",reason:r.reason}:{key:t,label:Ke[t],status:"ok",reason:""}}function ce(t,e,n,r,o=!1){return $t(t)?{status:"missing",reason:r}:(o?t.toLowerCase()===e.toLowerCase():t===e)?{status:"ok",reason:""}:{status:"bad",reason:n}}function fo(t,e=kn){let n=u=>Ni(t,e[u]),r=n("communications"),o=[];o.push(Be("link",[ce(r,"HEALTHY","The dongle link is not healthy.","The dongle link cannot be read."),ce(n("telemetry_online"),"on","The dongle is not sending readings.","The dongle readings cannot be checked."),ce(n("configuration_online"),"on","The inverter settings are not being read.","The inverter settings read cannot be checked."),ce(n("raw_cache_valid"),"on","The saved settings copy is not valid.","The saved settings copy cannot be checked.")])),o.push(Be("configuration",[ce(n("runtime_configuration"),"HEALTHY","The configuration needs checking.","The configuration cannot be read.")])),o.push(Be("clock",[ce(n("ntp_synced"),"on","The dongle clock is not in step.","The dongle clock cannot be checked.")]));let a=n("inverter_warning"),i=n("inverter_fault");o.push(Be("inverter",[ce(n("inverter_state"),"normal","The inverter is not in its normal state.","The inverter state cannot be read.",!0),ce(a,"00000000","The inverter reports a warning.","The inverter warnings cannot be read."),ce(i,"0000000000000000","The inverter reports a fault.","The inverter faults cannot be read.")]));let s=[n("manual_write"),n("rtc_correction"),n("free_operation"),n("free_active"),n("dump_operation"),n("dump_active")],c=s.some(u=>u==="on"),d=n("start_failures"),l=t[e.start_failures??""]?.attributes?.reason_codes,p=Array.isArray(l)?l.join(","):String(l??""),b=d==="WARNING"&&(p.includes("FREE_POWER_START_FAILED")||p.includes("DUMP_TO_GRID_START_FAILED"));o.push(Be("sessions",[...s.map(u=>ce(u==="on"?"off":u,"off","A charge session flag reads an unexpected value.","A charge session flag cannot be read.")),b?{status:"bad",reason:"A charge start failed recently."}:{status:"ok",reason:""}]));let m=n("free_snapshot"),h=n("dump_snapshot"),k=n("free_recovery"),v=n("dump_recovery"),R=u=>u===null||["unknown","unavailable",""].includes(u.toLowerCase()),w=n("free_active")==="on",y=n("dump_active")==="on",D=n("free_operation")==="on",C=n("dump_operation")==="on",f=[];f.push($t(m)?{status:"missing",reason:"The recovery state cannot be read."}:m==="on"&&!w&&!D?{status:"bad",reason:"A recovery is waiting to be cleared."}:{status:"ok",reason:""}),f.push($t(h)?{status:"missing",reason:"The recovery state cannot be read."}:h==="on"&&!y&&!C?{status:"bad",reason:"A recovery is waiting to be cleared."}:{status:"ok",reason:""}),f.push(R(k)?{status:"missing",reason:"The recovery state cannot be read."}:po(k)?{status:"ok",reason:""}:{status:"bad",reason:"A recovery is not settled."}),f.push(R(v)?{status:"missing",reason:"The recovery state cannot be read."}:po(v)?{status:"ok",reason:""}:{status:"bad",reason:"A recovery is not settled."}),o.push(Be("recovery",f));let _=n("supervision");o.push(_==="Lost"?{key:"supervision",label:Ke.supervision,status:"bad",reason:"Supervision of the dongle is lost."}:{key:"supervision",label:Ke.supervision,status:"ok",reason:""});let E=n("fallback"),M=E===null||$t(E)?"cannot be read":E==="Ready"?"":"needs a look on the Geek dashboard";o.push({key:"profile",label:Ke.profile,status:M?"info":"ok",reason:M?`The saved profile ${M}.`:""});let x=o.filter(u=>u.status==="bad"),I=o.filter(u=>u.status==="missing"),H=x.length?"attention":I.length?"partial":"nominal",le=x[0]??I[0]??null,Q;if(H==="nominal")Q="All systems healthy.";else{let u=[];x.length&&u.push(`${x.length} ${x.length===1?"needs":"need"} a look: ${x[0].label}.`),I.length&&u.push("Some readings are missing."),Q=u.join(" ")}return{level:H,word:H==="nominal"?"Healthy":H==="attention"?"Needs a look":"Partial",busy:c,items:o,needLook:x,missing:I,first:le,text:De(Q)}}var En=["strip","gentle","charging","exporting","controls","strategy","health","geek_record","geek_profile"],Oi=["info","note","look","stop"],Pi=["held","reduced","blocked","degraded","start_inhibited","stopped","fault"],Ii=["RECOVERY_LATCH","DONGLE_UNAVAILABLE","FIRMWARE_NOT_R1","SUPERVISION_UNSTABLE","URM_NOT_READY","PROFILE_NOT_VALID","LIVE_NOT_MATCH","IMPORT_DATA_UNTRUSTED"],Di={hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"},ho=t=>Oi.indexOf(t);function mo(t,e){let n=e.ids,r=e.ctx??{},o=[],a=[],i=(u,A,P,U,j=!0)=>{o.push({code:A,scope:u,severity:P,text:De(U),opens:j})},s=(u,A,P=["strip"])=>{a.includes(u)||a.push(u);for(let U of P)i(U,`INPUT_UNREADABLE_${u.toUpperCase()}`,"note",`${A} cannot be read right now.`)},c=u=>gt(t,n[u]),d=u=>u.status!=="unconfigured",l=c("recovery_latch"),p=l.status==="ok"&&l.state==="on",b=l.status==="ok"&&l.state==="off";p?(i("strip","LATCH_ON","stop","ECCO has stopped charging and is waiting for a recovery to finish."),i("gentle","GENTLE_STOPPED","stop","ECCO has stopped charging and is waiting for a recovery to finish."),i("geek_record","RECORD_LATCH_ON","stop","A recovery is waiting to be cleared.")):b||(a.includes("recovery_latch")||a.push("recovery_latch"),i("strip","LATCH_UNREADABLE","stop","ECCO cannot read its recovery state, so it treats ECCO as stopped until it can."),i("gentle","GENTLE_STOPPED","stop","ECCO cannot read its recovery state, so it treats ECCO as stopped until it can."),i("geek_record","RECORD_LATCH_UNREADABLE","stop","The recovery state cannot be read."));let m=c("f4_state");if(d(m))if(m.status!=="ok")s("f4_state","The stop progress");else{let u=m.state.toUpperCase();u==="UNCONFIRMED"?(i("strip","STOP_UNCONFIRMED","stop","Grid charging may NOT have stopped. ECCO is retrying."),i("gentle","GENTLE_STOPPED","stop","Grid charging may NOT have stopped. ECCO is retrying.")):u==="PENDING"&&i("strip","STOP_PENDING","look","Stopping grid charging. Confirming it has stopped.")}let h=(u,A,P)=>{let U=c(u);if(!d(U))return;let j=vn(t,n[u]);j===null?s(u,A):j&&P&&i("strip",P.code,P.severity,P.text)};h("deadman_armed","The 5-minute safety timer",{code:"TIMER_ARMED",severity:"note",text:"The 5-minute safety timer is armed."}),h("alert_active","The ECCO alert",{code:"ALERT_ACTIVE",severity:"look",text:"An ECCO alert is active."}),h("planned_stop_owed","The planned stop",{code:"STOP_OWED",severity:"note",text:"A planned stop is owed back to the saved profile."}),h("baseline_tick_overdue","The cheap-rate tick check",{code:"TICK_OVERDUE",severity:"look",text:"A cheap-rate charge tick is overdue and has not been put back."});for(let[u,A]of[["gentle_active","The Gentle charging flag"],["free_power_active","The Free Power flag"],["dump_active","The Dump to Grid flag"]]){let P=c(u);if(!d(P))continue;vn(t,n[u])===null&&s(u,A)}let k=c("readiness"),v=c("readiness_blockers");if(d(k)||d(v)){let u=k.status==="ok"?k.state.toUpperCase():null,A=d(v)?Ne(t,n.readiness_blockers):[];if(d(k)&&u===null&&s("readiness","Gentle readiness"),d(v)&&A===null&&s("readiness_blockers","The readiness reasons"),u==="NOT_READY"||A!==null&&A.length>0){let j=(A??[]).some(vt=>Ii.includes(vt.toUpperCase())),ze=j?"Gentle charging is not ready: a safety or measurement condition needs a look.":"Gentle charging is not ready yet.";i("strip","READINESS_BLOCKED",j?"look":"note",ze),i("gentle","GENTLE_BLOCKED",j?"look":"note",ze)}}let R=c("start_inhibit");if(d(R)){let u=Ne(t,n.start_inhibit);u===null?s("start_inhibit","The start inhibit list"):u.length&&(i("strip","START_INHIBITED","note","A start inhibit is on, so a new charge will not start."),i("gentle","GENTLE_START_INHIBITED","note","A start inhibit is on, so a new charge will not start."))}let w=c("plan_export_hold"),y="";if(d(w)){if(w.status!=="ok")s("plan_export_hold","The override state",["strip","controls"]);else if(w.state!=="clear"){let u=w.attrs.held_by,P=(Array.isArray(u)?u.map(String):String(u??"").split(/[,;]/)).map(j=>j.trim().toLowerCase()).filter(Boolean).map(j=>Di[j]??"an override");y=P.length?[...new Set(P)].join(", "):"an override";let U=`Override on: ${y}.`;i("strip","OVERRIDE_ON","note",U),i("controls","OVERRIDE_RUNNING","note",U),i("exporting","EXPORT_HELD","note",`Held: ${y}.`),i("gentle","GENTLE_HELD","note",`Held: ${y}.`)}}let D=(u,A,P)=>{let U=c(A);if(d(U)){if(U.status!=="ok"){i(u,`${u.toUpperCase()}_STATE_UNREADABLE`,"note",`${P} state cannot be read right now.`);return}switch(U.state.toUpperCase()){case"IDLE":case"ASSISTED":return;case"RUNNING":i(u,`${u.toUpperCase()}_RUNNING`,"info",`${P} is running.`);return;case"ARMED":i(u,`${u.toUpperCase()}_STARTING`,"note",`${P} is starting.`);return;case"PLANNED":i(u,`${u.toUpperCase()}_SCHEDULED`,"note",`${P} is scheduled.`);return;case"ENDING":i(u,`${u.toUpperCase()}_ENDING`,"note",`${P} is ending and putting the inverter settings back.`);return;case"FAULT":i(u,`${u.toUpperCase()}_FAILED`,"look",`${P} needs you.`),i("geek_record",`${u.toUpperCase()}_UNRESOLVED_FAULT`,"look",`${P} has an unresolved fault.`);return;default:i(u,`${u.toUpperCase()}_STATE_UNREADABLE`,"note",`${P} state cannot be read right now.`)}}};D("charging","charge_control_state","Free Power"),D("exporting","export_control_state","Dump to Grid");let C=(u,A,P)=>{let U=c(A);if(!d(U))return;if(U.status!=="ok"){i(u,`${u.toUpperCase()}_RECOVERY_UNREADABLE`,"note",`The ${P} recovery state cannot be read right now.`);return}let j=U.state;j==="NONE"||j.startsWith("ACCEPTED")||(i(u,`${u.toUpperCase()}_RECOVERY_OPEN`,"look",`A ${P} recovery is not settled.`),i("geek_record",`${u.toUpperCase()}_RECOVERY_OPEN`,"look",`A ${P} recovery is not settled.`))};C("charging","free_power_recovery_state","Free Power"),C("exporting","dump_recovery_state","Dump to Grid");let f=c("reserve_floor_status");if(d(f))if(f.status!=="ok")i("controls","FLOOR_UNREADABLE","note","The inverter's own floor cannot be read right now.");else{let u=f.state.toUpperCase();u==="BELOW"?i("controls","FLOOR_BELOW","note","The inverter's own floor is below your reserve, so your reserve is a planning limit only."):u==="UNREADABLE"?i("controls","FLOOR_UNREADABLE","note","The inverter's own floor cannot be read right now."):["MATCH","ABOVE","PENDING"].includes(u)||i("controls","FLOOR_UNREADABLE","note","The inverter's own floor cannot be read right now.")}if(n.plan_effective_reserve&&n.reserve_setting){let u=bt(t,n.plan_effective_reserve),A=bt(t,n.reserve_setting);u===null||A===null?i("controls","RESERVE_UNREADABLE","note","Your reserve or the plan reserve cannot be read right now."):Math.abs(u-A)>.05&&i("controls","RESERVE_DIFFERS","note","The plan reserve is different from yours while an override is on.")}let _=r.strategy??null;_&&(typeof _.confidence=="string"&&_.confidence.trim().toLowerCase()==="low"&&i("strategy","CONFIDENCE_LOW","note","Confidence is low."),_.intelligenceOk===!1&&i("strategy","INTELLIGENCE_NOT_OK","note","Advice is out of date or unavailable."),_.adviceDiffers===!0&&i("strategy","ADVICE_DIFFERS","note","Advice differs from what is applied."));let E=c("intel_status");if(d(E)&&(E.status!=="ok"||E.state.toUpperCase()!=="OK")&&i("strategy","INTELLIGENCE_NOT_OK","note","Advice is out of date or unavailable."),typeof r.gentleState=="string"&&Pi.includes(r.gentleState)&&i("gentle",`GENTLE_${r.gentleState.toUpperCase()}`,"note","The reason is shown below."),e.health){let u=fo(t,e.health===!0?kn:e.health);for(let A of u.needLook)i("health",`HEALTH_BAD_${A.key.toUpperCase()}`,"look",`${A.label}: ${A.reason}`);for(let A of u.missing)i("health",`HEALTH_MISSING_${A.key.toUpperCase()}`,"note",`${A.label}: ${A.reason}`)}let M=c("held_back");if(d(M)){let u=Ne(t,n.held_back);u===null?i("geek_record","HELD_BACK_UNREADABLE","note","The held-back items cannot be read right now."):u.length&&i("geek_record","HELD_BACK","note","Some items are held back.")}let x=c("fallback_status");if(d(x))if(x.status!=="ok")i("geek_profile","PROFILE_UNREADABLE","note","The saved profile state cannot be read right now.");else switch(x.state){case"Ready":break;case"Drifted":i("geek_profile","PROFILE_DRIFT","look","The inverter no longer matches the saved profile.");break;case"Invalidated":i("geek_profile","PROFILE_INVALID","look","The saved profile is not valid.");break;case"Not Captured":i("geek_profile","PROFILE_NEVER_SAVED","note","No saved profile has been reviewed yet.");break;case"Blocked":i("geek_profile","PROFILE_BLOCKED","look","The saved profile is blocked.");break;default:i("geek_profile","PROFILE_CHECK","note","The saved profile needs a look.")}r.profile?.candidateReady===!0&&i("geek_profile","PROFILE_CANDIDATE_READY","note","A new saved profile is ready to review."),r.profile?.neverReviewed===!0&&i("geek_profile","PROFILE_NEVER_REVIEWED","note","The saved profile has never been reviewed.");let I=En.flatMap(u=>o.filter(A=>A.scope===u)),H=Object.fromEntries(En.map(u=>[u,I.filter(A=>A.scope===u)])),le=Object.fromEntries(En.map(u=>[u,H[u].some(A=>A.opens&&A.severity!=="info")]));for(let u of["charging","exporting"])H[u].some(A=>A.code.endsWith("_RUNNING"))&&(le[u]=!0);let Q="info";for(let u of I)ho(u.severity)>ho(Q)&&(Q=u.severity);return{items:I,byScope:H,open:le,stopped:I.some(u=>u.severity==="stop"),worst:Q,unreadable:a}}function Li(t){return t===null?null:/^The guarded reserve script was not found|^No reserve entity is configured|^This card's reserve entity/.test(t)?_e.notSetUp:/^Your reserve cannot be read \(/.test(t)?_e.ownerUnreadable:/^The allowed range of your reserve cannot be read/.test(t)?_e.rangeUnreadable:/^The first-run defaults are still pending/.test(t)?_e.firstRun:/^Your reserve cannot be changed here\./.test(t)?_e.resultUnavailable:/floor read-back/.test(t)?_e.floorUnreadable:/^Waiting for Home Assistant to answer/.test(t)?_e.waiting:_e.other}function $i(t,e,n){let r=e!==null&&e>t?F(X.confirmKeeps,{plan:String(e)}):"";return n<t?F(X.confirmLower,{from:String(t),to:String(n)})+r:e!==null&&n<e?F(X.confirmBelowPlan,{from:String(t),to:String(n),plan:String(e)}):F(X.confirmAsked,{to:String(n)})}function go(t,e,n,r){let o=gn(t),a=zr({states:e,ownerEntity:o,scriptPresent:e[He]!==void 0,ui:r,nowMs:n}),i=ut(e,o),s=pt(e),c=i.known?i.value:null,d=s.known?s.value:null,l=a.edit,p=l.problem;l.action==="blocked"&&(p=X.blockedLowering);let b=null;l.enabled&&l.confirm&&c!==null&&(b={text:$i(c,d,l.confirm.value),yes:l.confirm.confirmText,keep:l.confirm.keepText});let m=a.request,h=null;if(m.sentText!==null){if(m.phase==="waiting")h=`${m.sentText} ${X.waiting}`;else if(m.phase==="no_answer")h=`${m.sentText} ${X.noAnswer}`;else if(m.phase==="answered"&&m.readback){let R=a.result;R.kind==="refused"||R.kind==="failed"?h=`${m.sentText} ${xn[R.code??""]??xn.WRITE_NOT_CONFIRMED} ${m.readback.text}`:R.kind==="ok"&&R.noChange?h=`${m.sentText} ${X.noChange}`:h=`${m.sentText} ${m.readback.text}`}}let v=mo(e,{ids:{reserve_floor_status:Z.floor_status,plan_effective_reserve:ae.effective_reserve,reserve_setting:o}}).byScope.controls.filter(R=>R.code.startsWith("FLOOR_")||R.code.startsWith("RESERVE_")).map(R=>R.text);return{shown:t.reserve_panel!==!1,summary:c===null?X.summaryUnknown:F(X.summary,{now:`${c} %`}),owner:c,plan:d,ownerText:c===null?"--":`${c} %`,planText:d===null?"--":`${d} %`,enabled:l.enabled,offWhy:Li(l.disabledWhy),fieldText:l.fieldText,lo:l.lo,hi:l.hi,fieldAria:F(X.fieldAria,{lo:String(l.lo),hi:String(l.hi)}),fieldLabel:F(X.fieldLabel,{lo:String(l.lo),hi:String(l.hi)}),setText:l.setText,action:l.action,problem:p,confirm:b,request:h,notes:v,autoOpen:v.length>0||m.phase==="waiting"||m.phase==="no_answer"||b!==null,vm:a}}var Fi=ir(["sliders","shield","chevron","undo","clock","alert","info"]),Ee=t=>T`${At(nn(t))}`;function Wi(t){let e=t.overrides;return T`
    <div class="ecco-panel-stack" data-section="overrides-body">
      ${e.kinds.map(n=>T`
          <div class="ecco-panel-stack" data-kind=${n.kind}>
            <p class="ecco-panel-banner__line">${n.label}</p>
            <p class="ecco-panel-note" data-line="one-liner">${n.oneLiner}</p>
            ${n.reserveLine?T`<p class="ecco-panel-note" data-line="reserve-now">${n.reserveLine}</p>`:S}
            ${n.kind==="skip_tonight"&&!n.running?T`<p class="ecco-panel-note" data-line="status">${n.status}</p>`:S}
            ${n.choices.length?T`<div class="ecco-chips-row" role="group" aria-label=${F(ie.startGroup,{label:n.label,verb:n.running?$.startAgainFor:$.startFor})}>
                  <span class="ecco-panel-note">${n.running?$.startAgainFor:$.startFor}</span>
                  ${n.choices.map(r=>T`<button type="button" class="ecco-chip ecco-chip--btn" data-act="start" data-kind=${n.kind} data-choice=${r.id} ?data-default=${r.isDefault} aria-pressed="false" aria-label=${F(ie.startOne,{label:n.label,len:r.label})} @click=${()=>t.on.start(n.kind,r.id)}>${r.label}</button>`)}
                </div>`:S}
            ${n.notOffered?T`<p class="ecco-panel-note" data-line="not-offered">${n.notOffered}</p>`:S}
          </div>
        `)}
      ${e.generalSentence?T`<p class="ecco-panel-note" data-line="sentence">${e.generalSentence}</p>`:S}
    </div>
  `}function Ui(t){let e=t.overrides,n=e.kinds.filter(r=>r.running);return T`
    <section class="ecco-panel-stack ecco-a-accent" data-panel="overrides">
      <div class="ecco-panel-head">
        <h3 class="ecco-master__title">${ie.overrides}</h3>
        <span class="ecco-field__v" data-summary>${e.summary}</span>
      </div>
      ${n.map(r=>T`
          <div class="ecco-timebox" data-running=${r.kind}>
            <p class="ecco-panel-banner__line">${r.label}. ${r.status}</p>
            <p class="ecco-panel-note" data-line="sentence">${r.sentence}</p>
            ${r.belowReserve?T`<p class="ecco-panel-note" data-line="below-reserve">${r.belowReserve}</p>`:S}
            ${r.cancel?T`<button type="button" class="ecco-btn ecco-btn--tonal" data-act="cancel" data-kind=${r.kind} aria-label=${F(ie.cancelOne,{label:r.label})} @click=${()=>t.on.cancel(r.kind)}>${Ee("undo")}${$.cancel}</button>`:S}
          </div>
        `)}
      ${e.kinds.map(r=>r.readback?T`<p class="ecco-panel-note" role="status" data-readback=${r.readback.outcome}>${r.readback.text}</p>`:S)}
      ${e.notice?T`<div class="ecco-held" role="status" data-notice="overrides">${Ee("info")}<p class="ecco-panel-banner__line">${e.notice}</p></div>`:S}
      ${e.installed?T`<details class="ecco-details" data-fold="overrides" ?open=${t.openOverrides} @toggle=${r=>t.onToggle("overrides",r.target.open)}>
            <summary>${Ee("sliders")}<span>${ie.startFold}</span>${Ee("chevron")}</summary>
            <div class="ecco-details__body">${Wi(t)}</div>
          </details>`:S}
      ${e.lastAnswer?T`<p class="ecco-panel-note" role="status" data-line="answer">${e.lastAnswer}</p>`:S}
      ${e.installed?T`<p class="ecco-panel-note" data-line="administrator">${e.administrator}</p>`:S}
    </section>
  `}function Hi(t){let e=t.reserve;return T`
    <div class="ecco-panel-stack" data-section="reserve-body">
      <div class="ecco-field__row" data-figure="reserve-own"><span class="ecco-field__k">${X.yours}</span><span class="ecco-field__v">${e.ownerText}</span></div>
      <div class="ecco-field__row" data-figure="reserve-plan"><span class="ecco-field__k">${X.plan}</span><span class="ecco-field__v">${e.planText}</span></div>
      ${e.notes.map(n=>T`<p class="ecco-panel-note" data-line="reserve-note">${n}</p>`)}
      <div class="ecco-field">
        <label class="ecco-field__k" for="ecco-reserve-input">${e.fieldLabel}</label>
        <div class="ecco-panel-row">
          <input id="ecco-reserve-input" class="ecco-panel-input" type="number" inputmode="numeric" data-field="reserve" min=${String(e.lo)} max=${String(e.hi)} step="1" .value=${e.fieldText} ?disabled=${!e.enabled} aria-label=${e.fieldAria} @input=${n=>t.on.typeReserve(n.target.value)} />
          <button type="button" class="ecco-btn ecco-btn--tonal" data-act="reserve-set" ?disabled=${!e.enabled||e.setText===null} @click=${()=>t.on.setReserve()}>${e.setText??ie.set}</button>
        </div>
      </div>
      ${e.offWhy?T`<p class="ecco-panel-note" role="note" data-line="reserve-off">${e.offWhy}</p>`:S}
      ${e.enabled&&e.problem?T`<p class="ecco-panel-note" role="note" data-line="reserve-problem">${e.problem}</p>`:S}
      ${e.enabled&&e.confirm?T`<div class="ecco-held" role="alert" data-notice="reserve-confirm">
            ${Ee("alert")}
            <div class="ecco-panel-stack">
              <p class="ecco-panel-banner__line">${e.confirm.text}</p>
              <div class="ecco-panel-row">
                <button type="button" class="ecco-btn ecco-btn--tonal" data-act="reserve-confirm" @click=${()=>t.on.confirmReserve()}>${e.confirm.yes}</button>
                <button type="button" class="ecco-btn" data-act="reserve-keep" @click=${()=>t.on.keepReserve()}>${e.confirm.keep}</button>
              </div>
            </div>
          </div>`:S}
      ${e.request?T`<p class="ecco-panel-note" role="status" data-line="reserve-request">${e.request}</p>`:S}
      <p class="ecco-panel-note" data-line="reserve-effect">${X.effect}</p>
      <div class="ecco-held" role="note" data-notice="reserve">
        ${Ee("shield")}
        <p class="ecco-panel-banner__line" data-safety="reserve-line">${X.line}</p>
      </div>
    </div>
  `}function Vi(t){let e=t.reserve;return e.shown?T`
    <section class="ecco-panel-stack ecco-a-battery" data-panel="reserve">
      <div class="ecco-panel-head">
        <h3 class="ecco-master__title">${ie.reserve}</h3>
        <span class="ecco-field__v" data-summary>${e.summary}</span>
      </div>
      <details class="ecco-details" data-fold="reserve" ?open=${t.openReserve} @toggle=${n=>t.onToggle("reserve",n.target.open)}>
        <summary>${Ee("shield")}<span>${ie.reserveFold}</span>${Ee("chevron")}</summary>
        <div class="ecco-details__body">${Hi(t)}</div>
      </details>
    </section>
  `:S}function bo(t){let e=T`${At(Fi)}<div class="ecco-panel-stack">${Ui(t)}${Vi(t)}</div>`;return(t.cfg.surface??"flat")==="flat"?T`<ha-card class="ecco-scope ecco-card" role="group" aria-label=${ie.group}>${e}</ha-card>`:T`<section class="ecco-scope ecco-dock" role="group" aria-label=${ie.group}>${e}</section>`}var Gi=[...Object.values(K),...Object.values(L),...Object.values(ae),...Object.values(Z),ht,He,Ot,Pt],Ft=class{constructor(e){B(this,"host");B(this,"config",null);B(this,"dropped",0);B(this,"cancels",{});B(this,"reserveUi",mn());B(this,"answerBefore");B(this,"openOverrides",!1);B(this,"openReserve",!1);this.host=e}setConfig(e){this.config=Qr(e),this.reserveUi=mn(),this.answerBefore=void 0}compute(){let e=this.config;if(!e)return null;let n=this.host.states(),r=this.host.now(),o=this.host.timeZone?.();return{overrides:uo({cfg:e,states:n,nowMs:r,timeZone:o,cancels:this.cancels,answerBefore:this.answerBefore}),reserve:go(e,n,r,this.reserveUi)}}send(e){if(!no(e))return this.dropped+=1,!1;let n=e;return this.host.call(n.domain,n.service,JSON.parse(JSON.stringify(n.data))),!0}lastAnswer(){return W(this.host.states(),L.last_result)}startOverride(e,n){let r=this.compute(),o=r?.overrides.kinds.find(a=>a.kind===e)?.choices.find(a=>a.id===n);!r||!o||(this.answerBefore=this.host.states()[L.last_result]?.state??null,fn(this.cancels,o.call,this.lastAnswer()),this.send(o.call),this.host.requestUpdate())}cancelOverride(e){let n=this.compute(),r=n?.overrides.kinds.find(o=>o.kind===e)?.cancel;!n||!r||(this.answerBefore=this.host.states()[L.last_result]?.state??null,fn(this.cancels,r,this.lastAnswer()),this.send(r),this.host.requestUpdate())}typeReserve(e){this.reserveUi=jr(this.reserveUi,e),this.host.requestUpdate()}setReserve(){let e=this.compute();if(!e)return;let n=Yr(this.reserveUi,e.reserve.vm,this.host.now());this.reserveUi=n.ui,n.call&&this.send(n.call),this.host.requestUpdate()}confirmReserve(){let e=this.compute();if(!e)return;let n=Xr(this.reserveUi,e.reserve.vm,this.host.now());this.reserveUi=n.ui,n.call&&this.send(n.call),this.host.requestUpdate()}keepReserve(){this.reserveUi=qr(this.reserveUi),this.host.requestUpdate()}needsTick(){let e=this.compute();return!!e&&e.overrides.running>0}toggle(e,n){e==="overrides"?this.openOverrides=n:this.openReserve=n}template(){let e=this.config,n=this.compute();return!e||!n?null:bo({cfg:e,overrides:n.overrides,reserve:n.reserve,openOverrides:this.openOverrides,openReserve:this.openReserve||n.reserve.autoOpen,onToggle:(r,o)=>this.toggle(r,o),on:{start:(r,o)=>this.startOverride(r,o),cancel:r=>this.cancelOverride(r),typeReserve:r=>this.typeReserve(r),setReserve:()=>this.setReserve(),confirmReserve:()=>this.confirmReserve(),keepReserve:()=>this.keepReserve()}})}ids(){let e=this.config;if(!e)return[];let n=new Set(Gi),r=o=>{if(typeof o=="string")n.add(o);else if(typeof o=="object"&&o!==null)for(let a of Object.values(o))r(a)};return r(e.plan),r(e.sources),[...n].filter(o=>/^[a-z_]+\.[a-z0-9_]+$/.test(o))}};var Bi=3e4,Wt=class extends xe{constructor(){super();B(this,"_hass");B(this,"_core");B(this,"_gate",new Et);B(this,"_perf",new St);B(this,"_tick");B(this,"_revision",0);this._core=new Ft({states:()=>this._hass?.states??{},call:(n,r,o)=>{this._hass?.callService?.(n,r,o)},now:()=>Date.now(),requestUpdate:()=>this.requestUpdate(),timeZone:()=>this._hass?.config?.time_zone})}static getStubConfig(){return JSON.parse(JSON.stringify(eo))}setConfig(n){this._core.setConfig(n),this._gate.setIds(this._core.ids()),this._revision+=1,this._look(),this.requestUpdate()}set hass(n){this._hass=n,this._core.config&&(this._look(),this._gate.update(n.states,[this._lookKey(),this._revision])&&this.requestUpdate())}get hass(){return this._hass}getCardSize(){return 3}getGridOptions(){return{columns:"full",rows:"auto"}}connectedCallback(){super.connectedCallback(),this._look()}disconnectedCallback(){super.disconnectedCallback(),this._stopTick()}_lookKey(){let n=this._core.config;return`${this.getAttribute("data-ecco-theme")}|${this.getAttribute("data-ecco-perf")}|${n?.surface??"flat"}`}_look(){let n=this._core.config;n&&(Zn(this,this._hass,n,n.surface),er(this,n.wall,this.getBoundingClientRect?.().width),tr(this,this._perf.resolve(n.perf,Jn(typeof window<"u"?window:void 0))))}updated(){let n=this._core.needsTick();n&&this._tick===void 0?this._tick=setInterval(()=>this.requestUpdate(),Bi):n||this._stopTick()}_stopTick(){this._tick!==void 0&&clearInterval(this._tick),this._tick=void 0}render(){return this._core.template()??T``}};B(Wt,"styles",[Xe(Yn),Xe(Xn),pr,qe`
      :host {
        display: block;
      }
      :host([data-surface="dock"]),
      :host([data-surface="scene"]) {
        container-type: inline-size;
      }
      .ecco-panel-head {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        justify-content: space-between;
        gap: var(--ecco-s-1) var(--ecco-s-3);
      }
      .ecco-panel-head .ecco-field__v {
        text-align: right;
      }
      .ecco-chip--btn[data-default] {
        border-color: var(--ecco-a-line);
      }
    `]);typeof customElements<"u"&&!customElements.get(ee)&&customElements.define(ee,Wt);typeof window<"u"&&(window.customCards=window.customCards??[],window.customCards.push({type:ee,name:"ECCO Controls",description:"Overrides (Hold battery, Skip tonight, Prepare for power cut) and your reserve, each through its one guarded script.",preview:!1}));export{Wt as EccoControlsCard};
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
