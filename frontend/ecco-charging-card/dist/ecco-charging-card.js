var cc=Object.defineProperty;var co=e=>{throw TypeError(e)};var lc=(e,t,n)=>t in e?cc(e,t,{enumerable:!0,configurable:!0,writable:!0,value:n}):e[t]=n;var W=(e,t,n)=>lc(e,typeof t!="symbol"?t+"":t,n),lo=(e,t,n)=>t.has(e)||co("Cannot "+n);var Fn=(e,t,n)=>(lo(e,t,"read from private field"),n?n.call(e):t.get(e)),uo=(e,t,n)=>t.has(e)?co("Cannot add the same private member more than once"):t instanceof WeakSet?t.add(e):t.set(e,n),Wn=(e,t,n,r)=>(lo(e,t,"write to private field"),r?r.call(e,n):t.set(e,n),n);var Xt=globalThis,Jt=Xt.ShadowRoot&&(Xt.ShadyCSS===void 0||Xt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,Un=Symbol(),po=new WeakMap,xt=class{constructor(t,n,r){if(this._$cssResult$=!0,r!==Un)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=n}get styleSheet(){let t=this.o,n=this.t;if(Jt&&t===void 0){let r=n!==void 0&&n.length===1;r&&(t=po.get(n)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),r&&po.set(n,t))}return t}toString(){return this.cssText}},it=e=>new xt(typeof e=="string"?e:e+"",void 0,Un),yt=(e,...t)=>{let n=e.length===1?e[0]:t.reduce((r,o,a)=>r+(i=>{if(i._$cssResult$===!0)return i.cssText;if(typeof i=="number")return i;throw Error("Value passed to 'css' function must be a 'css' function result: "+i+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(o)+e[a+1],e[0]);return new xt(n,e,Un)},fo=(e,t)=>{if(Jt)e.adoptedStyleSheets=t.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of t){let r=document.createElement("style"),o=Xt.litNonce;o!==void 0&&r.setAttribute("nonce",o),r.textContent=n.cssText,e.appendChild(r)}},Hn=Jt?e=>e:e=>e instanceof CSSStyleSheet?(t=>{let n="";for(let r of t.cssRules)n+=r.cssText;return it(n)})(e):e;var{is:dc,defineProperty:uc,getOwnPropertyDescriptor:pc,getOwnPropertyNames:fc,getOwnPropertySymbols:hc,getPrototypeOf:gc}=Object,Qt=globalThis,ho=Qt.trustedTypes,mc=ho?ho.emptyScript:"",bc=Qt.reactiveElementPolyfillSupport,kt=(e,t)=>e,Vn={toAttribute(e,t){switch(t){case Boolean:e=e?mc:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let n=e;switch(t){case Boolean:n=e!==null;break;case Number:n=e===null?null:Number(e);break;case Object:case Array:try{n=JSON.parse(e)}catch{n=null}}return n}},mo=(e,t)=>!dc(e,t),go={attribute:!0,type:String,converter:Vn,reflect:!1,useDefault:!1,hasChanged:mo};Symbol.metadata??=Symbol("metadata"),Qt.litPropertyMetadata??=new WeakMap;var ke=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,n=go){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(t,n),!n.noAccessor){let r=Symbol(),o=this.getPropertyDescriptor(t,r,n);o!==void 0&&uc(this.prototype,t,o)}}static getPropertyDescriptor(t,n,r){let{get:o,set:a}=pc(this.prototype,t)??{get(){return this[n]},set(i){this[n]=i}};return{get:o,set(i){let s=o?.call(this);a?.call(this,i),this.requestUpdate(t,s,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??go}static _$Ei(){if(this.hasOwnProperty(kt("elementProperties")))return;let t=gc(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(kt("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(kt("properties"))){let n=this.properties,r=[...fc(n),...hc(n)];for(let o of r)this.createProperty(o,n[o])}let t=this[Symbol.metadata];if(t!==null){let n=litPropertyMetadata.get(t);if(n!==void 0)for(let[r,o]of n)this.elementProperties.set(r,o)}this._$Eh=new Map;for(let[n,r]of this.elementProperties){let o=this._$Eu(n,r);o!==void 0&&this._$Eh.set(o,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let n=[];if(Array.isArray(t)){let r=new Set(t.flat(1/0).reverse());for(let o of r)n.unshift(Hn(o))}else t!==void 0&&n.push(Hn(t));return n}static _$Eu(t,n){let r=n.attribute;return r===!1?void 0:typeof r=="string"?r:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,n=this.constructor.elementProperties;for(let r of n.keys())this.hasOwnProperty(r)&&(t.set(r,this[r]),delete this[r]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return fo(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,n,r){this._$AK(t,r)}_$ET(t,n){let r=this.constructor.elementProperties.get(t),o=this.constructor._$Eu(t,r);if(o!==void 0&&r.reflect===!0){let a=(r.converter?.toAttribute!==void 0?r.converter:Vn).toAttribute(n,r.type);this._$Em=t,a==null?this.removeAttribute(o):this.setAttribute(o,a),this._$Em=null}}_$AK(t,n){let r=this.constructor,o=r._$Eh.get(t);if(o!==void 0&&this._$Em!==o){let a=r.getPropertyOptions(o),i=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:Vn;this._$Em=o;let s=i.fromAttribute(n,a.type);this[o]=s??this._$Ej?.get(o)??s,this._$Em=null}}requestUpdate(t,n,r,o=!1,a){if(t!==void 0){let i=this.constructor;if(o===!1&&(a=this[t]),r??=i.getPropertyOptions(t),!((r.hasChanged??mo)(a,n)||r.useDefault&&r.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(i._$Eu(t,r))))return;this.C(t,n,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,n,{useDefault:r,reflect:o,wrapped:a},i){r&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,i??n??this[t]),a!==!0||i!==void 0)||(this._$AL.has(t)||(this.hasUpdated||r||(n=void 0),this._$AL.set(t,n)),o===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[o,a]of this._$Ep)this[o]=a;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[o,a]of r){let{wrapped:i}=a,s=this[o];i!==!0||this._$AL.has(o)||s===void 0||this.C(o,void 0,a,s)}}let t=!1,n=this._$AL;try{t=this.shouldUpdate(n),t?(this.willUpdate(n),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(n)):this._$EM()}catch(r){throw t=!1,this._$EM(),r}t&&this._$AE(n)}willUpdate(t){}_$AE(t){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(t){}firstUpdated(t){}};ke.elementStyles=[],ke.shadowRootOptions={mode:"open"},ke[kt("elementProperties")]=new Map,ke[kt("finalized")]=new Map,bc?.({ReactiveElement:ke}),(Qt.reactiveElementVersions??=[]).push("2.1.2");var qn=globalThis,bo=e=>e,Zt=qn.trustedTypes,vo=Zt?Zt.createPolicy("lit-html",{createHTML:e=>e}):void 0,So="$lit$",Pe=`lit$${Math.random().toFixed(9).slice(2)}$`,Eo="?"+Pe,vc=`<${Eo}>`,ze=document,Et=()=>ze.createComment(""),Mt=e=>e===null||typeof e!="object"&&typeof e!="function",Xn=Array.isArray,_c=e=>Xn(e)||typeof e?.[Symbol.iterator]=="function",Gn=`[ 	
\f\r]`,St=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,_o=/-->/g,wo=/>/g,Ve=RegExp(`>|${Gn}(?:([^\\s"'>=/]+)(${Gn}*=${Gn}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),xo=/'/g,yo=/"/g,Mo=/^(?:script|style|textarea|title)$/i,Jn=e=>(t,...n)=>({_$litType$:e,strings:t,values:n}),f=Jn(1),mp=Jn(2),bp=Jn(3),Se=Symbol.for("lit-noChange"),m=Symbol.for("lit-nothing"),ko=new WeakMap,Ge=ze.createTreeWalker(ze,129);function Ao(e,t){if(!Xn(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return vo!==void 0?vo.createHTML(t):t}var wc=(e,t)=>{let n=e.length-1,r=[],o,a=t===2?"<svg>":t===3?"<math>":"",i=St;for(let s=0;s<n;s++){let c=e[s],l,d,u=-1,h=0;for(;h<c.length&&(i.lastIndex=h,d=i.exec(c),d!==null);)h=i.lastIndex,i===St?d[1]==="!--"?i=_o:d[1]!==void 0?i=wo:d[2]!==void 0?(Mo.test(d[2])&&(o=RegExp("</"+d[2],"g")),i=Ve):d[3]!==void 0&&(i=Ve):i===Ve?d[0]===">"?(i=o??St,u=-1):d[1]===void 0?u=-2:(u=i.lastIndex-d[2].length,l=d[1],i=d[3]===void 0?Ve:d[3]==='"'?yo:xo):i===yo||i===xo?i=Ve:i===_o||i===wo?i=St:(i=Ve,o=void 0);let g=i===Ve&&e[s+1].startsWith("/>")?" ":"";a+=i===St?c+vc:u>=0?(r.push(l),c.slice(0,u)+So+c.slice(u)+Pe+g):c+Pe+(u===-2?s:g)}return[Ao(e,a+(e[n]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),r]},At=class e{constructor({strings:t,_$litType$:n},r){let o;this.parts=[];let a=0,i=0,s=t.length-1,c=this.parts,[l,d]=wc(t,n);if(this.el=e.createElement(l,r),Ge.currentNode=this.el.content,n===2||n===3){let u=this.el.content.firstChild;u.replaceWith(...u.childNodes)}for(;(o=Ge.nextNode())!==null&&c.length<s;){if(o.nodeType===1){if(o.hasAttributes())for(let u of o.getAttributeNames())if(u.endsWith(So)){let h=d[i++],g=o.getAttribute(u).split(Pe),w=/([.?@])?(.*)/.exec(h);c.push({type:1,index:a,name:w[2],strings:g,ctor:w[1]==="."?Bn:w[1]==="?"?Kn:w[1]==="@"?jn:ct}),o.removeAttribute(u)}else u.startsWith(Pe)&&(c.push({type:6,index:a}),o.removeAttribute(u));if(Mo.test(o.tagName)){let u=o.textContent.split(Pe),h=u.length-1;if(h>0){o.textContent=Zt?Zt.emptyScript:"";for(let g=0;g<h;g++)o.append(u[g],Et()),Ge.nextNode(),c.push({type:2,index:++a});o.append(u[h],Et())}}}else if(o.nodeType===8)if(o.data===Eo)c.push({type:2,index:a});else{let u=-1;for(;(u=o.data.indexOf(Pe,u+1))!==-1;)c.push({type:7,index:a}),u+=Pe.length-1}a++}}static createElement(t,n){let r=ze.createElement("template");return r.innerHTML=t,r}};function st(e,t,n=e,r){if(t===Se)return t;let o=r!==void 0?n._$Co?.[r]:n._$Cl,a=Mt(t)?void 0:t._$litDirective$;return o?.constructor!==a&&(o?._$AO?.(!1),a===void 0?o=void 0:(o=new a(e),o._$AT(e,n,r)),r!==void 0?(n._$Co??=[])[r]=o:n._$Cl=o),o!==void 0&&(t=st(e,o._$AS(e,t.values),o,r)),t}var zn=class{constructor(t,n){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:n},parts:r}=this._$AD,o=(t?.creationScope??ze).importNode(n,!0);Ge.currentNode=o;let a=Ge.nextNode(),i=0,s=0,c=r[0];for(;c!==void 0;){if(i===c.index){let l;c.type===2?l=new Tt(a,a.nextSibling,this,t):c.type===1?l=new c.ctor(a,c.name,c.strings,this,t):c.type===6&&(l=new Yn(a,this,t)),this._$AV.push(l),c=r[++s]}i!==c?.index&&(a=Ge.nextNode(),i++)}return Ge.currentNode=ze,o}p(t){let n=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(t,r,n),n+=r.strings.length-2):r._$AI(t[n])),n++}},Tt=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,n,r,o){this.type=2,this._$AH=m,this._$AN=void 0,this._$AA=t,this._$AB=n,this._$AM=r,this.options=o,this._$Cv=o?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,n=this._$AM;return n!==void 0&&t?.nodeType===11&&(t=n.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,n=this){t=st(this,t,n),Mt(t)?t===m||t==null||t===""?(this._$AH!==m&&this._$AR(),this._$AH=m):t!==this._$AH&&t!==Se&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):_c(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==m&&Mt(this._$AH)?this._$AA.nextSibling.data=t:this.T(ze.createTextNode(t)),this._$AH=t}$(t){let{values:n,_$litType$:r}=t,o=typeof r=="number"?this._$AC(t):(r.el===void 0&&(r.el=At.createElement(Ao(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===o)this._$AH.p(n);else{let a=new zn(o,this),i=a.u(this.options);a.p(n),this.T(i),this._$AH=a}}_$AC(t){let n=ko.get(t.strings);return n===void 0&&ko.set(t.strings,n=new At(t)),n}k(t){Xn(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,r,o=0;for(let a of t)o===n.length?n.push(r=new e(this.O(Et()),this.O(Et()),this,this.options)):r=n[o],r._$AI(a),o++;o<n.length&&(this._$AR(r&&r._$AB.nextSibling,o),n.length=o)}_$AR(t=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);t!==this._$AB;){let r=bo(t).nextSibling;bo(t).remove(),t=r}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},ct=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,n,r,o,a){this.type=1,this._$AH=m,this._$AN=void 0,this.element=t,this.name=n,this._$AM=o,this.options=a,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=m}_$AI(t,n=this,r,o){let a=this.strings,i=!1;if(a===void 0)t=st(this,t,n,0),i=!Mt(t)||t!==this._$AH&&t!==Se,i&&(this._$AH=t);else{let s=t,c,l;for(t=a[0],c=0;c<a.length-1;c++)l=st(this,s[r+c],n,c),l===Se&&(l=this._$AH[c]),i||=!Mt(l)||l!==this._$AH[c],l===m?t=m:t!==m&&(t+=(l??"")+a[c+1]),this._$AH[c]=l}i&&!o&&this.j(t)}j(t){t===m?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},Bn=class extends ct{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===m?void 0:t}},Kn=class extends ct{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==m)}},jn=class extends ct{constructor(t,n,r,o,a){super(t,n,r,o,a),this.type=5}_$AI(t,n=this){if((t=st(this,t,n,0)??m)===Se)return;let r=this._$AH,o=t===m&&r!==m||t.capture!==r.capture||t.once!==r.once||t.passive!==r.passive,a=t!==m&&(r===m||o);o&&this.element.removeEventListener(this.name,this,r),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},Yn=class{constructor(t,n,r){this.element=t,this.type=6,this._$AN=void 0,this._$AM=n,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(t){st(this,t)}};var xc=qn.litHtmlPolyfillSupport;xc?.(At,Tt),(qn.litHtmlVersions??=[]).push("3.3.3");var To=(e,t,n)=>{let r=n?.renderBefore??t,o=r._$litPart$;if(o===void 0){let a=n?.renderBefore??null;r._$litPart$=o=new Tt(t.insertBefore(Et(),a),a,void 0,n??{})}return o._$AI(e),o};var Qn=globalThis,De=class extends ke{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=To(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return Se}};De._$litElement$=!0,De.finalized=!0,Qn.litElementHydrateSupport?.({LitElement:De});var yc=Qn.litElementPolyfillSupport;yc?.({LitElement:De});(Qn.litElementVersions??=[]).push("4.2.2");var Ro=`:host,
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
`,Co=`.ecco-scope {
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
`;function kc(e,t){return t.map(n=>n&&e?e[n]:void 0)}function Sc(e,t){if(!e||!t||e.length!==t.length)return!1;for(let n=0;n<e.length;n+=1)if(!Object.is(e[n],t[n]))return!1;return!0}var en=class{constructor(t=[]){W(this,"ids");W(this,"last",null);this.ids=t}setIds(t){this.ids=t,this.last=null}update(t,n=[]){let r=[...kc(t,this.ids),...n];return Sc(this.last,r)?!1:(this.last=r,!0)}reset(){this.last=null}};var Oo=e=>/^[\x20-\x7e]*$/.test(e);function tn(e,t=200){let n=String(e??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>t?`${n.slice(0,Math.max(0,t-3))}...`:n}function Zn(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}var Po=600,Ec=56;function Mc(e){return typeof e=="number"&&Number.isFinite(e)&&e>0&&e<Po}function Ac(e,t){let n=typeof e=="number"&&Number.isFinite(e)&&e>0?e:null;if(n===null)return null;let r=typeof t=="number"&&Number.isFinite(t)&&t>0?t:null;return r!==null&&r>=Po?Math.max(n,r):n}function Do(e){let t=typeof e.clientWidth=="number"?e.clientWidth:null,n=e.ownerDocument?.defaultView??null,r=n!==null&&typeof n.innerWidth=="number"?n.innerWidth:null;return Ac(t,r)}function nn(e){return e.enabled!==!0||!Mc(e.widthPx)?"plain":e.forced?"held":e.userOpen===!0?"open":"folded"}function $o(e,t){return t==="folded"?!0:t==="open"?!1:e}var No=e=>`ecco-pfold-${e}-head`,Io=e=>`ecco-pfold-${e}-body`,Tc=e=>e!=="open",er=e=>String(e).replace(/\s+/g," ").trim();function Lo(e,t,n,r,o){let a=n.mode==="folded",i=Tc(n.mode)?er(n.status):"";return e`<div class="ecco-pfold" data-pfold=${n.id} data-pfold-mode=${n.mode}>
    <div class="ecco-pfold__head"><button type="button" class="ecco-pfold__btn" id=${No(n.id)} aria-expanded=${a?"false":"true"} aria-controls=${Io(n.id)} aria-disabled=${n.mode==="held"?"true":"false"} data-pfold-toggle @click=${o}><span class="ecco-pfold__text"><span class="ecco-pfold__title">${er(n.title)}</span><span class="ecco-pfold__hint">${er(n.hint)}</span>${i===""?t:e`<span class="ecco-pfold__status" data-pfold-status title=${i}>${i}</span>`}</span><span class="ecco-pfold__chev" aria-hidden="true"></span></button></div>
    <div class="ecco-pfold__body" id=${Io(n.id)} role="region" aria-labelledby=${No(n.id)} ?hidden=${a}>${a?t:r}</div></div>`}var Fo=`
.ecco-pfold { display: block; min-width: 0; }
.ecco-pfold__head { margin: 0; }
.ecco-pfold__btn { display: flex; align-items: center; gap: 12px; box-sizing: border-box; width: 100%; min-height: ${Ec}px; margin: 0; padding: 8px 14px; text-align: left; font: inherit; color: var(--ecco-text); background: var(--ecco-tile); border: 1px solid var(--ecco-border-strong); border-radius: var(--ecco-r-field); cursor: pointer; -webkit-tap-highlight-color: transparent; }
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
`;function Wo(e){return e==="low"||e==="full"?e:"auto"}function Rc(e){let t=[];e.reducedTransparency===!0&&t.push("reduced-transparency"),typeof e.deviceMemory=="number"&&Number.isFinite(e.deviceMemory)&&e.deviceMemory<=2&&t.push("device-memory"),typeof e.hardwareConcurrency=="number"&&Number.isFinite(e.hardwareConcurrency)&&e.hardwareConcurrency<=4&&t.push("hardware-threads");let n=e.frameMs;return n&&n.length>=2&&n.slice(0,2).every(r=>typeof r=="number"&&Number.isFinite(r)&&r>50)&&t.push("slow-frames"),t}function Cc(e,t={}){let n=Wo(e);return n==="low"||n==="full"?n:Rc(t).length?"low":"full"}var Be,rn=class{constructor(){uo(this,Be,!1)}resolve(t,n={}){let r=Wo(t);return r!=="auto"?(Wn(this,Be,!1),r):(Cc("auto",n)==="low"&&Wn(this,Be,!0),Fn(this,Be)?"low":"full")}get isLow(){return Fn(this,Be)}};Be=new WeakMap;function Uo(e){let t={};if(!e)return t;try{typeof e.matchMedia=="function"&&(t.reducedTransparency=!!e.matchMedia("(prefers-reduced-transparency: reduce)").matches)}catch{}let n=e.navigator;return n&&(typeof n.deviceMemory=="number"&&(t.deviceMemory=n.deviceMemory),typeof n.hardwareConcurrency=="number"&&(t.hardwareConcurrency=n.hardwareConcurrency)),t}var Ho={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},Vo=e=>(...t)=>({_$litDirective$:e,values:t}),on=class{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,n,r){this._$Ct=t,this._$AM=n,this._$Ci=r}_$AS(t,n){return this.update(t,n)}update(t,n){return this.render(...n)}};var Rt=class extends on{constructor(t){if(super(t),this.it=m,t.type!==Ho.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(t){if(t===m||t==null)return this._t=void 0,this.it=t;if(t===Se)return t;if(typeof t!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(t===this.it)return this._t;this.it=t;let n=[t];return n.raw=n,this._t={_$litType$:this.constructor.resultType,strings:n,values:[]}}};Rt.directiveName="unsafeHTML",Rt.resultType=1;var Ke=Vo(Rt);var tr={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",shield:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3z",shieldcheck:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",bolt:"M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",calendar:"M5 5.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1zM4 10h16M8 3.5v4M16 3.5v4",info:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5.5M12 7.6v.01",check:"M5 12.5l4.5 4.5L19 7.5",stop:"M8.3 3h7.4L21 8.3v7.4L15.7 21H8.3L3 15.7V8.3L8.3 3zM9.5 9.5h5v5h-5z",gauge:"M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",sparkle:"M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",chart:"M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",lock:"M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3M12 14.5v2.5",undo:"M9 6L4 11l5 5M4 11h9a6 6 0 0 1 6 6v1",bell:"M6 17v-6a6 6 0 0 1 12 0v6l1.5 2h-15L6 17zM10 21h4",eye:"M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",arrowin:"M12 4v12M7 11l5 5 5-5M5 20h14",arrowout:"M12 20V8M7 13l5-5 5 5M5 4h14",close:"M6 6l12 12M18 6L6 18",cloud:"M7.5 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.3 1.7 3.6 3.6 0 0 1-.6 7.26H7.5z",sliders:"M4 7h8M16 7h4M4 17h4M12 17h8M14 4.5v5M10 14.5v5",play:"M8 5.5v13l11-6.5L8 5.5z",pause:"M8.5 5.5v13M15.5 5.5v13",menu:"M4 7h16M4 12h16M4 17h16",plus:"M12 5v14M5 12h14",minus:"M5 12h14",back:"M19 12H6M11 6l-6 6 6 6"},zp=Object.freeze(Object.keys(tr)),Go=e=>typeof e=="string"&&Object.prototype.hasOwnProperty.call(tr,e),zo=e=>`i-${e}`;function Bo(e){let t=new Set,n="";for(let r of e){if(!Go(r))throw new RangeError(`unknown icon name: ${String(r)}`);t.has(r)||(t.add(r),n+=`<symbol id="${zo(r)}" viewBox="0 0 24 24"><path d="${tr[r]}"/></symbol>`)}return`<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">${n}</svg>`}function an(e,t={}){if(!Go(e))throw new RangeError(`unknown icon name: ${String(e)}`);return`<svg class="${["ecco-icon",t.size?`ecco-icon--${t.size}`:"",t.cls&&/^[A-Za-z0-9_ -]+$/.test(t.cls)?t.cls:""].filter(Boolean).join(" ")}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#${zo(e)}"/></svg>`}var Oc=[{from:/\bGrid ticks of the TOU slots\b/gi,to:"Grid tick of each time slot"},{from:/\b(?:the\s+)?lease is (?:active|open)\b/gi,to:"a charge session is open"},{from:/\blease ends\b/gi,to:"the charge ends"},{from:/\bregister 230\b/gi,to:"charge current"},{from:/\bdurable records?\b/gi,to:"saved inverter settings"},{from:/\bsnapshots?\b/gi,to:"saved inverter settings"},{from:/\bimport ceiling\b/gi,to:"house import limit"},{from:/\brecovery latch\b/gi,to:"recovery waiting to be cleared"},{from:/\bdead-?man\b/gi,to:"5-minute safety timer"},{from:/\bSHADOW\b/g,to:"advice only"}],Nc=e=>e&&e.charAt(0).toUpperCase()+e.slice(1);function je(e){let t=String(e);for(let n of Oc)t=t.replace(n.from,(r,o,a)=>o===0||/[.!?:]\s*$/.test(a.slice(0,o))?Nc(n.to):n.to);return t.replace(/(\d)[ \t]?%/g,"$1 %")}var ie=(...e)=>e.join(""),Ic=[ie("Partial protection"," only"),ie("can still"," be pressed"),ie("firmware gate (a"," flash"),ie("Fallback"," V1"),ie("in ","V1"),ie("Known","-Good"),ie("OPEN THE SAFETY"," TAB"),ie("Observe"," only"),ie("Backup"," reserve"),ie("failback"," shadow"),ie("Stage"," A")];function Pc(e){let t=String(e),n=t.toLowerCase(),r=[];for(let o of Ic)(o===ie("Backup"," reserve")||o===ie("failback"," shadow")?n.includes(o.toLowerCase()):t.includes(o))&&r.push(o);return r}var Dc=["registers?","modbus","leases?","snapshots?","transactions?","watchdog","soc","pv","ct","f4","dead-?man","failback","v1","known-good","fallback","tou","write-enable","profile v2"],$c=["SHADOW","END","Force","Accept"],Lc="sensor|binary_sensor|button|switch|input_boolean|input_number|input_select|input_text|input_datetime|input_button|script|automation|number|select|text|datetime|light|climate|weather|sun|person|update|event|time|date|counter|timer|scene|media_player|calendar|fan|cover|lock|siren|vacuum|water_heater",Fc=new RegExp(`\\b(?:${Lc})\\.[a-z0-9_]{3,}\\b`,"g"),Wc=new RegExp(`\\b(?:${Dc.join("|")})\\b`,"gi"),Uc=new RegExp(`\\b(?:${$c.join("|")})\\b`,"g"),Hc=/\b(?:press|tap|click|hit|use|try|choose|select|run)\s+(?:END|Force|Accept|Start)\b|(?<!\b(?:not|never|cannot|can't|no room to|room to|nothing to)\s)\b(?:raise|increase|turn up)\s+(?:the\s+)?(?:current|limit|import limit|reserve)\b/gi;function Ct(e,t,n,r){n.lastIndex=0;for(let o of r.matchAll(n))e.push({rule:t,match:o[0]})}function Ye(e){let t=String(e),n=[];Oo(t)||n.push({rule:"not-ascii",match:t.replace(/[\x20-\x7e]/g,"")}),t.length>200&&n.push({rule:"too-long",match:`${t.length} characters`}),t.includes("!")&&n.push({rule:"exclamation",match:"!"}),Ct(n,"percent-spacing",/\d%/g,t),Ct(n,"forbidden-word",Wc,t),Ct(n,"forbidden-word",Uc,t),Ct(n,"entity-id",Fc,t),t.includes("ecco_")&&n.push({rule:"ecco-substring",match:"ecco_"});for(let r of Pc(t))n.push({rule:"outdated-phrase",match:r});return Ct(n,"advises-action",Hc,t),n}var rr={free_power:"Free Power",dump:"Dump to Grid"},j={armFreePower:"Arm Free Power",armDump:"Arm Dump to Grid",disarm:"Disarm",startNow:"Start now",endRestore:"End and restore settings",confirmTap:"Tap again to confirm.",cancel:"Cancel",cancelScheduled:"Cancel the scheduled session",armSchedule:"Arm schedule",now:"Now",later:"Later",startField:"Start",setByYou:"set by you",duration:"Duration",maxChargePower:"Max charge power",exportPower:"Export power",stopLevel:"Stop at battery level",scheduledPower:"Scheduled power",scheduledExportPower:"Scheduled export power",scheduledStopLevel:"Scheduled stop level",scheduledDuration:"Scheduled duration",armedTag:"Armed",scheduledTag:"Scheduled"};var Ee={armedLine:"Armed. Ready to start.",startTwoSteps:"Start takes two steps: Arm, then Start now. The arm works once. The dongle checks again and can still refuse.",settingsSaved:"Your original settings are saved when it starts and put back when it ends.",scheduleFreePower:"Schedule a Free Power session. Home Assistant starts it at the time you set.",scheduleDump:"At the start time Home Assistant starts the export. The dongle checks the stop level and the cheap-rate slots again, and refuses a clash with Free Power or a charging slot.",scheduleLocked:"Fields are locked while this schedule is armed. Cancel it above to change them, then arm it again.",scheduleHelpersMissing:"Scheduling is not available.",settingsBack:"Settings go back when it is safe.",noEndLevel:"It runs until the timer ends; there is no stop at a battery level.",startsIn:"Starts in {t}.",timeLeft:"{t} left",noTimer:"--"},Ko={RECOVERY_LATCH:"a recovery is open",SKIP_TONIGHT:"Skip tonight is on",HOLD_BATTERY:"Hold battery is on",PREPARE_POWER_CUT:"Prepare for power cut is on",PROFILE_NOT_VALID:"there is no valid saved profile",SUPERVISION_NOT_STABLE:"the Home Assistant link is not steady yet",DEADMAN_SUSPECT:"the Home Assistant link is not steady",CT_UNTRUSTED:"the grid measurement is not trusted",OTHER_LEASE:"another operation is running"},jo=["PROFILE_MISMATCH"],Yo="a start condition is not met",qo="the start conditions cannot be checked right now",or="an override is on",Xo="the overrides cannot be read, so ECCO will not start an export",Jo={hold_battery:"Hold battery is on",skip_tonight:"Skip tonight is on",prepare_power_cut:"Prepare for power cut is on"},ar={gentle:"Gentle Charging holds the inverter.",gentleUnreadable:"ECCO cannot tell who holds the inverter. Nothing new will start."},sn={R_START_RECOVERY_REQUIRED:"Not started: a recovery is open. Clear it on the Geek dashboard first.",R_START_SKIP_TONIGHT:"Not started: Skip tonight is on.",R_START_OVERRIDE_ACTIVE:"Not started: Hold battery or Prepare for power cut is on.",R_START_PROFILE_NOT_VALID:"Not started: there is no valid saved profile. Review and save it on the Geek dashboard.",R_START_PROFILE_MISMATCH:"Not started: the inverter no longer matches the saved profile (Gentle only).",R_START_SUPERVISION_NOT_STABLE:"Not started: the Home Assistant link is not steady yet.",R_START_CT_UNTRUSTED:"Not started: the grid measurement is not trusted.",R_START_NO_HEADROOM:"Not started: there is not enough spare grid import room right now.",R_START_OTHER_LATCH:"Not started: another operation is waiting to be put back.",R_DUMP_START_CLOCK_MARGIN:"Not started: a cheap-rate charging slot starts within 5 minutes.",R_RAISE_NO_HEADROOM:"Held: not enough spare import room to raise the current safely. Nothing was changed.",R_F4_LATCHED:"Not changed: a recovery is open."},ir="Not started: refused, retry later. Tell the owner if it persists.",Qo="Start sent. Waiting for the dongle to answer.",Zo="No answer after 30 seconds. Check the state above before trying again.",sr={idleHeadline:"No charging session is running.",idleDetail:"Free Power: ready.",plannedHeadline:"Free Power starts {when}: {kw} for {dur}.",plannedDetail:"Starts in {t}. Your original settings are saved when it starts and put back when it ends.",runningHeadline:"Free Power charging: {kw}, {left} left, ends {end}.",runningDetail:"Your original settings are saved and will be put back at the end. It runs until the timer ends; there is no stop at a battery level.",heldHeadline:"Held: {reason}.",heldDetailNothing:"Nothing is charging.",heldBusy:"Waiting for the inverter (busy). ECCO retries by itself.",stoppedHeadline:"Free Power ended: {why}.",stoppedDetail:"Your settings are back as they were.",needsYouHeadline:"Free Power needs you. Your settings may not be back to normal and ECCO will not retry by itself.",needsYouDetail:"New sessions are blocked. If grid charging is still running, use STOP GRID CHARGING at the top. Recovery: Geek dashboard, Recovery.",unknownHeadline:"Free Power cannot be read right now. Nothing will start.",unknownDetail:"Values show --, never 0."},Ot={stopLevel:"stop level reached",time:"time reached",you:"you ended it",safety:"stopped for safety"},ae={nowSeg:"Start now or later",scheduleHeading:"Schedule",notReported:"not reported",heldBy:"Held",startOff:"Start is off: {why}.",armFirst:"Arm first, then Start now.",durationChips:"Common lengths",lastAnswer:"Last answer: {t}",scheduleNotArmed:"Not armed: {t}",scheduleArmed:"Schedule armed.",scheduleCancelled:"Schedule cancelled.",scheduleStarted:"Started.",scheduleGeneric:"Home Assistant did not carry this out. Nothing was changed.",scheduleFailed:"Failed to start. Nothing was changed.",noValue:"--",valueNotAvailable:"not available",scheduleStartsIn:"Starts in {t}",scheduleStarting:"Starting...",runningHeading:"Running",endedLine:"Last session ended: {why}."};var Vc="no reading available";function cr(e,t,n,r,o){return{n:e,unit:t,state:n,reason:r,text:o,hasValue:n==="known"||n==="estimate"||n==="stale"}}var ea=(e,t)=>t?`${e} ${t}`:e;function Me(e,t=""){return cr(e,t,"known","",ea(e,t))}function $e(e,t={}){let n=tn(e,180)||Vc,r=t.dashes?"--":"Not available";return cr(r,"",t.state==="unknown"?"unknown":"unavailable",n,`${r}: ${n}`)}function ta(e){return e.hasValue?cr(e.n,e.unit,"estimate","",`about ${ea(e.n,e.unit)}`):e}var lr=e=>typeof e=="number"&&Number.isFinite(e);function Le(e,t={}){if(!lr(e))return $e(t.reason??"no power reading",t);let n=t.abs?Math.abs(e):e;if(Math.round(Math.abs(n))>=1e3){let o=(n/1e3).toFixed(1);return Me(o==="-0.0"?"0.0":o,"kW")}let r=Math.round(n);return Me(String(Object.is(r,-0)?0:r),"W")}function dr(e,t={}){let n=t.min??0,r=t.max??100;if(!lr(e))return $e(t.reason??"no percentage reading",t);if(e<n||e>r)return $e(t.reason??"the reading is out of range",t);let o=t.digits??0,a=e.toFixed(o);return Me(a==="-0"||/^-0\.0+$/.test(a)?a.slice(1):a,"%")}function Nt(e,t={}){if(!lr(e)||e<0)return $e(t.reason??"no duration available",t);let n=Math.round(e);if(n<60)return Me(String(n),"min");let r=Math.floor(n/60),o=n%60;return Me(o===0?`${r} h`:`${r} h ${o} min`)}var na=e=>e.hasValue?e.unit?`${e.n} ${e.unit}`:e.n:"--",It=e=>na(Le(e,{dashes:!0}));var Pt=e=>na(Nt(e,{dashes:!0}));function Ae(e,t){return e.replace(/\{([a-z]+)\}/g,(n,r)=>{let o=t[r];return o==null||o===""?"--":o})}var qe={busy:"the inverter is busy",deferred:"waiting for the inverter",interlock:"another operation holds the inverter",busyLine:"Waiting for the inverter (busy). ECCO retries by itself.",more:"and {n} more"};function ra(e){if(e.visual==="busy")return{reason:qe.busy,extra:[qe.busyLine]};if(e.visual==="deferred")return{reason:qe.deferred,extra:[qe.busyLine]};if(e.interlocked)return{reason:qe.interlock,extra:e.interlockText?[e.interlockText]:[]};let[t,...n]=e.holdReasons,r=n.length?` (${Ae(qe.more,{n:String(n.length)})})`:"";return{reason:`${t??qe.deferred}${r}`,extra:n.length?[`${n.map(o=>o.charAt(0).toUpperCase()+o.slice(1)).join(". ")}.`]:[]}}var lt=e=>f`${Ke(an(e))}`,oa=yt`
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
`;function Gc(e){let t=(e??"").trim();if(t===""||t==="unknown"||t==="unavailable")return null;let n=/^[A-Za-z]+/.exec(t)?.[0]?.toUpperCase()??"",r=je(t.replace(/^[A-Za-z ]+?\s*-\s*/,"").trim()),o=r!==""&&r!==t&&Ye(r).length===0;switch(n){case"ARMED":return ae.scheduleArmed;case"CANCELLED":return ae.scheduleCancelled;case"STARTED":return ae.scheduleStarted;case"REJECTED":case"BLOCKED":return o?Ae(ae.scheduleNotArmed,{t:r}):ae.scheduleGeneric;case"FAILED":return ae.scheduleFailed;default:{let a=je(t);return Ye(a).length===0&&/[a-z]/.test(a)?a:null}}}function aa(e){let t=e.mode==="now";return f`
    <div class="ecco-seg" role="radiogroup" aria-label=${ae.nowSeg}>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-now" aria-checked=${t?"true":"false"} @click=${()=>e.setMode("now")}>${j.now}</button>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-later" aria-checked=${t?"false":"true"} @click=${()=>e.setMode("later")}>${j.later}</button>
    </div>
  `}var zc=(e,t,n)=>n>t?Math.max(0,Math.min(100,(e-t)/(n-t)*100)):0;function cn(e){let t=e.field,n=t.value!==null,r=e.format(t.value),o=n?zc(t.value,t.min,t.max):0,a=t.key;return f`
    <div class="ecco-field" data-field=${a}>
      <div class="ecco-field__row">
        <span class="ecco-field__k">${e.label}${e.tag?f` <span class="ecco-kind">${e.tag}</span>`:m}</span>
        <span class="ecco-field__v" data-value>${r}</span>
      </div>
      <div class="ecco-slider-wrap">
        <input
          type="range"
          class="ecco-slider"
          style=${`--ecco-fill:${o.toFixed(1)}%`}
          min=${String(t.min)}
          max=${String(t.max)}
          step=${String(t.step)}
          .value=${String(n?t.value:t.min)}
          ?disabled=${t.disabled||!n}
          aria-label=${`${e.label}, ${r}`}
          @input=${i=>e.io.preview(a,Number(i.target.value))}
          @change=${i=>e.io.commit(a,Number(i.target.value))}
        />
        ${e.mark?f`<i class="ecco-slider__mark" style=${`--ecco-mark:${e.mark.pct.toFixed(1)}`} aria-hidden="true"></i>`:m}
      </div>
      ${e.mark?f`<p class="ecco-panel-note" data-mark>${e.mark.text}</p>`:e.note?f`<p class="ecco-panel-note" data-mark-note>${e.note}</p>`:m}
    </div>
  `}var Bc=[30,60,120,180];function ur(e,t,n,r){let o=Bc.filter(a=>a>=e.min&&a<=e.max&&Math.abs((a-e.min)/e.step-Math.round((a-e.min)/e.step))<1e-9);return f`
    <div class="ecco-field" data-field-chips=${e.key}>
      ${cn({field:e,label:t,format:n,tag:j.setByYou,io:r})}
      ${o.length?f`<div class="ecco-chips-row" role="group" aria-label=${ae.durationChips}>
            ${o.map(a=>f`<button type="button" class="ecco-chip ecco-chip--btn" data-minutes=${String(a)} aria-pressed=${e.value===a?"true":"false"} ?disabled=${e.disabled} @click=${()=>r.commit(e.key,a)}>${n(a)}</button>`)}
          </div>`:m}
    </div>
  `}function ia(e){if(e.state!=="held")return m;let t=ra(e);return f`
    <div class="ecco-held" role="status" data-notice="held">
      ${lt("lock")}
      <div><p class="ecco-panel-banner__line">${ae.heldBy}: ${t.reason}.</p>${t.extra.map(n=>f`<p class="ecco-panel-note">${n}</p>`)}</div>
    </div>
  `}function pr(e){let t=e.attempt;return t.phase==="refused"?f`<div class="ecco-refuse" role="status" data-notice="refused">${lt("alert")}<p class="ecco-panel-banner__line">${t.text}</p></div>`:t.phase==="waiting"?f`<p class="ecco-panel-note" role="status" data-notice="waiting">${Qo}</p>`:t.phase==="no_answer"?f`<p class="ecco-panel-note" role="status" data-notice="no-answer">${Zo}</p>`:m}function fr(e,t,n){let r=e.schedule;if(!r.banner)return m;let o=f`<button type="button" class="ecco-btn ecco-btn--tonal" data-act="cancel-schedule" aria-label=${j.cancelScheduled} @click=${()=>t.cancelSchedule()}>${j.cancel}</button>`;return e.state==="planned"?f`<div class="ecco-panel-row" data-notice="schedule">${o}</div>`:f`
    <div class="ecco-timebox" data-notice="schedule">
      <div class="ecco-panel-banner">
        ${lt("calendar")}
        <div class="ecco-panel-banner__text">
          <p class="ecco-panel-banner__line">${n(e)}</p>
          <p class="ecco-panel-note">${r.startsIn?Ae(ae.scheduleStartsIn,{t:r.startsIn}):ae.scheduleStarting}</p>
        </div>
        ${o}
      </div>
    </div>
  `}function hr(e,t,n){let r=!e.canStart&&e.startOffWhy&&(e.armed||e.interlocked||e.holdReasons.length>0)?Ae(ae.startOff,{why:e.startOffWhy}):null;return f`
    <div class="ecco-panel-stack">
      ${e.armed?f`<p class="ecco-panel-note" data-armed>${Ee.armedLine}</p>`:m}
      <div class="ecco-panel-row">
        <button type="button" class="ecco-btn ecco-btn--tonal" data-act="arm" ?disabled=${!e.canArm} aria-pressed=${e.armed?"true":"false"} @click=${()=>t.arm()}>${e.armed?j.disarm:n.arm}</button>
        <button type="button" class="ecco-btn ecco-btn--feature" data-act="start" ?disabled=${!e.canStart} @click=${()=>t.start()}>${lt("play")}${j.startNow}</button>
      </div>
      ${r?f`<p class="ecco-panel-note" data-start-off>${r}</p>`:m}
      <p class="ecco-panel-note">${Ee.startTwoSteps}</p>
    </div>
  `}function sa(e,t){return e.state!=="running"?m:f`
    <div class="ecco-panel-stack" data-section="end">
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="end" ?disabled=${!e.canEnd} aria-live="polite" @click=${()=>t.tapEnd()}>
        ${lt("undo")}${t.confirming?j.confirmTap:j.endRestore}
      </button>
      <p class="ecco-panel-note">${Ee.settingsBack}</p>
    </div>
  `}function Kc(e){let t=Gc(e.schedule.lastResult);return t?f`<p class="ecco-panel-note ${e.schedule.rejected||e.schedule.blocked?"ecco-panel-note--warn":""}" role="status" data-result>${Ae(ae.lastAnswer,{t})}</p>`:m}function ca(e,t,n){let r=e.schedule;return f`
    <div class="ecco-panel-stack" data-panel="later">
      <p class="ecco-panel-note">${n.blurb}</p>
      <div class="ecco-field">
        <label class="ecco-field__k" for="ecco-schedule-start">${j.startField}</label>
        <input
          id="ecco-schedule-start"
          type="datetime-local"
          class="ecco-panel-input"
          data-field="schedule_start"
          .value=${r.datetimeLocal}
          min=${r.minDatetimeLocal}
          ?disabled=${r.locked}
          @change=${o=>t.setScheduleStart(o.target.value)}
        />
      </div>
      ${n.fields}
      ${r.helpersAvailable?m:f`<p class="ecco-panel-note" data-notice="no-helpers">${Ee.scheduleHelpersMissing}</p>`}
      ${Kc(e)}
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="arm-schedule" ?disabled=${r.locked||!r.canArm} @click=${()=>t.armSchedule()}>${lt("calendar")}${j.armSchedule}</button>
      ${r.locked?f`<p class="ecco-panel-note">${Ee.scheduleLocked}</p>`:m}
    </div>
  `}function la(e){return e==="scene"||e==="dock"?e:"flat"}function jc(e){return e==="light"||e==="dark"?e:"auto"}function Yc(e,t,n){if(la(n!==void 0?n:t?.surface)!=="flat")return"dark";let o=jc(t?.theme!==void 0?t.theme:t?.ecco_theme);return o==="light"||o==="dark"?o:e?.themes?.darkMode===!1?"light":"dark"}function Dt(e,t,n){n===null?e.getAttribute(t)!==null&&e.removeAttribute(t):e.getAttribute(t)!==n&&e.setAttribute(t,n)}function da(e,t,n,r){let o=la(r!==void 0?r:n?.surface),a=Yc(t,n,o);return Dt(e,"data-ecco-theme",a),Dt(e,"data-surface",o),Dt(e,"data-ecco-motion",n?.motion==="off"?"off":null),a}var qc=1600;function Xc(e,t){return e===!0?"wall":e===!1?"normal":typeof t=="number"&&Number.isFinite(t)&&t>=qc?"wall":"normal"}function ua(e,t,n){if(t!==!0&&t!==!1&&e.getAttribute("data-surface")==="dock")return e.getAttribute("data-ecco-density")==="wall"?"wall":"normal";let r=Xc(t,n);return Dt(e,"data-ecco-density",r==="wall"?"wall":null),r}function pa(e,t){Dt(e,"data-ecco-perf",t==="low"?"low":"full")}function Te(e){return(Math.round(e)%1440+1440)%1440}function re(e,t){return Te(t-e)}function dt(e){let t=Te(e),n=r=>(r<10?"0":"")+r;return n(Math.floor(t/60))+":"+n(t%60)}function $t(e){return Number.isInteger(e)&&e>=0&&e<1440&&e%5===0}var fa=Object.freeze({changeAtMin:0,deltaMin:0});function ha(e){return e.deltaMin!==0}function Lt(e,t,n){if(n.deltaMin===0||t<=0)return t;let r=re(e,n.changeAtMin);return r>0&&r<t?t-n.deltaMin:t}function ga(e,t){for(let n=0;n<=t;n+=5)if(Te(e+n)<180)return!0;return!1}var hf=Object.freeze({owner:3,intelligence:2,native:1}),gr=["MISMATCH","PROPOSED","ARMED","EXECUTING","APPLIED_VERIFIED"],v=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),Ce={"charge.targetSoc":{label:"Charge target",unit:"%",min:v.chargeTargetMin,max:v.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:v.bufferMin,max:v.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:v.chargePowerMin,max:v.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:v.stopSocMin,max:v.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:v.exportPowerMin,max:v.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:v.exportDurationMin,max:v.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:v.reserveMin,max:v.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:v.reserveMin,max:v.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},ut=Object.freeze(Object.keys(Ce));function Ft(e,t){if(!Object.prototype.hasOwnProperty.call(Ce,e))return{ok:!1,error:"Unknown setting."};let n=Ce[e];if(typeof t!="number"||!Number.isFinite(t))return{ok:!1,error:n.label+" needs a number."};if(n.time)return $t(t)?{ok:!0,value:t}:{ok:!1,error:n.label+" must be a time on the 5-minute grid."};if(t<n.min)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC below "+n.min+" % is not available and is refused, not clamped."}:{ok:!1,error:n.label+" must be at least "+n.min+(n.unit?" "+n.unit:"")+"."};if(t>n.max)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC above "+n.max+" % is not available and is refused, not clamped."}:{ok:!1,error:n.label+" can be at most "+n.max+(n.unit?" "+n.unit:"")+"."};let r=(t-n.min)/n.step;return Math.abs(r-Math.round(r))>1e-9?{ok:!1,error:n.label+" moves in steps of "+n.step+(n.unit?" "+n.unit:"")+"."}:{ok:!0,value:t}}function ma(e,t="owner"){let n={};for(let r of ut){let o=Ft(r,e[r]);if(!o.ok)throw new Error(r+": "+o.error);n[r]={value:o.value,source:t,revision:1,state:"PROPOSED",observed:null,proposal:null,external:null}}return{revision:1,fields:n}}function Jc(e){return JSON.parse(JSON.stringify(e))}function Z(e,t){return{ok:!1,settings:e,error:t,updates:[]}}function Re(e,t,n){let r=n==="proposal"?t.proposal?.value:n==="external"?t.external?.value:t.value;return r===void 0?[]:Ce[e].views.map(a=>({view:a,path:e,kind:n,value:r,state:t.state,preview:t.state!=="APPLIED_VERIFIED"}))}function ln(e,t){if(!Object.prototype.hasOwnProperty.call(Ce,t.path))return Z(e,"Unknown setting.");let n=Jc(e),r=n.fields[t.path],o=()=>++n.revision;switch(t.type){case"edit":{if(t.expectedRevision!==void 0&&t.expectedRevision!==e.revision)return Z(e,"The settings changed (revision "+e.revision+") since this edit was prepared; reload and review.");let a=Ft(t.path,t.value);return a.ok?r.state==="EXECUTING"?Z(e,"An apply is in progress for this setting; it cannot be edited until it ends."):r.external?Z(e,"The native side was changed outside ECCO; resolve that first (adopt it or keep the intended value)."):t.source==="intelligence"?a.value===r.value?{ok:!0,settings:e,updates:[]}:(r.proposal={value:a.value,revision:o()},{ok:!0,settings:n,updates:Re(t.path,r,"proposal")}):a.value===r.value&&r.source==="owner"?{ok:!0,settings:e,updates:[]}:(r.value=a.value,r.source="owner",r.revision=o(),r.state=r.observed===a.value?"APPLIED_VERIFIED":"PROPOSED",r.proposal&&r.proposal.value===a.value&&(r.proposal=null),{ok:!0,settings:n,updates:Re(t.path,r,"value")}):Z(e,a.error)}case"adopt-proposal":return r.proposal?r.state==="EXECUTING"?Z(e,"An apply is in progress for this setting."):r.external?Z(e,"Resolve the external native change first."):(r.value=r.proposal.value,r.source="intelligence",r.proposal=null,r.revision=o(),r.state=r.observed===r.value?"APPLIED_VERIFIED":"PROPOSED",{ok:!0,settings:n,updates:Re(t.path,r,"value")}):Z(e,"There is no Intelligence proposal to adopt.");case"dismiss-proposal":return r.proposal?(r.proposal=null,o(),{ok:!0,settings:n,updates:[]}):Z(e,"There is no Intelligence proposal to dismiss.");case"arm":return r.external?Z(e,"Resolve the external native change before arming."):r.state!=="PROPOSED"&&r.state!=="MISMATCH"?Z(e,"Only a proposed or mismatched setting can be armed (it is "+r.state+")."):(r.state="ARMED",o(),{ok:!0,settings:n,updates:Re(t.path,r,"value")});case"disarm":return r.state!=="ARMED"?Z(e,"Only an armed setting can be disarmed."):(r.state="PROPOSED",o(),{ok:!0,settings:n,updates:Re(t.path,r,"value")});case"begin":return r.external?Z(e,"Resolve the external native change before executing."):r.state!=="ARMED"?Z(e,"Only an armed setting can start executing."):(r.state="EXECUTING",o(),{ok:!0,settings:n,updates:Re(t.path,r,"value")});case"fail":return r.state!=="EXECUTING"?Z(e,"Only an executing setting can fail."):(r.state="MISMATCH",o(),{ok:!0,settings:n,updates:Re(t.path,r,"value")});case"readback":{let a=r.observed,i=t.observed;return i!==null&&!Number.isFinite(i)?Z(e,"A read-back must be a finite number or null."):i===a?{ok:!0,settings:e,updates:[]}:(r.observed=i,i===null?r.state==="APPLIED_VERIFIED"&&(r.state="PROPOSED"):i===r.value?(r.state="APPLIED_VERIFIED",r.external=null):r.state==="EXECUTING"?r.state="MISMATCH":(r.state==="APPLIED_VERIFIED"||r.state==="MISMATCH"||a!==null&&a!==i)&&(r.external={value:i,revision:n.revision+1},r.state==="APPLIED_VERIFIED"&&(r.state="MISMATCH")),o(),{ok:!0,settings:n,updates:Re(t.path,r,r.external?"external":"value")})}case"resolve-external":{if(!r.external)return Z(e,"There is no external change to resolve.");if(t.choice==="adopt-native"){let a=Ft(t.path,r.external.value);if(!a.ok)return Z(e,"The native value is outside what ECCO accepts ("+a.error+") and cannot be adopted; keep the intended value.");r.value=r.external.value,r.source="native",r.observed=r.external.value,r.state="APPLIED_VERIFIED"}else r.state="PROPOSED";return r.external=null,r.revision=o(),{ok:!0,settings:n,updates:Re(t.path,r,"value")}}default:return Z(e,"Unknown action.")}}function ba(e,t){let n=gr.length-1;for(let r of t)n=Math.min(n,gr.indexOf(e.fields[r].state));return gr[n]??"MISMATCH"}function pt(e){if(!Array.isArray(e)||e.length!==v.slots)return{ok:!1,why:"the table does not have six slots"};for(let n of e){if(!n||!$t(n.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(n.source!=="Grid"&&n.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(n.powerW)||!Number.isFinite(n.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let t=0;for(let n=0;n<v.slots;n++){let r=e[n].startMin,o=e[(n+1)%v.slots].startMin,a=re(r,o);if(a<v.minSlotMin)return{ok:!1,why:"slot "+(n+1)+" is shorter than 5 minutes"};t+=a}return t!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}function mr(e,t){return e.startMin===t.startMin&&e.powerW===t.powerW&&e.targetSoc===t.targetSoc&&e.source===t.source}function va(e,t){return e.length===t.length&&e.every((n,r)=>mr(n,t[r]))}var Wt=1440/5,_a=e=>e.source+"|"+e.powerW+"|"+e.targetSoc;function Qc(e){let t=[];for(let n=0;n<Wt;n++){let r=n*5,o=e[0];for(let a=0;a<e.length;a++){let i=e[a],s=e[(a+1)%e.length];if(re(i.startMin,r)<re(i.startMin,s.startMin)){o=i;break}}t.push({powerW:o.powerW,targetSoc:o.targetSoc,source:o.source,from:null})}return t}function ge(e,t,n,r={}){let o=e.baseline.map(a=>({...a}));return{status:t,reasons:n,slots:o,slotReports:ya(o,o.map(()=>"native-fallback"),e.observed??null),fallback:!0,edits:[],intervals:[],refused:[],slotsNeeded:0,deferredToAfterClockChange:!1,...r}}function ya(e,t,n){return e.map((r,o)=>{let a=n&&n.length===e.length?n[o]:null,i=a===null?"PROPOSED":mr(a,r)?"APPLIED_VERIFIED":"MISMATCH";return{index:o+1,intended:{...r},origin:t[o],observed:a?{...a}:null,state:i}})}function wa(e,t){let n=[];return t.forEach((r,o)=>{let a=e&&e.length===t.length?e[o]:null,i=["startMin","powerW","targetSoc","source"];for(let s of i)(a===null||a[s]!==r[s])&&n.push({slot:o+1,field:s,from:a===null?null:a[s],to:r[s]})}),n}function Zc(e){return{powerW:e.powerW,targetSoc:e.targetSoc,source:e.action==="charge"?"Grid":"None",from:e.action}}function el(e){if(e.action!=="charge"&&e.action!=="export")return"unknown action";if(!$t(e.startMin))return e.action+" start is not on the 5-minute grid";if(!Number.isInteger(e.durationMin)||e.durationMin<v.minSlotMin||e.durationMin%5!==0)return e.action+" duration must be a multiple of 5 minutes, at least 5";if(e.durationMin>=1440)return e.action+" cannot cover the whole day";if(e.action==="export"){if(!Number.isInteger(e.targetSoc)||e.targetSoc<v.stopSocMin||e.targetSoc>v.stopSocMax)return"export Stop SOC must be "+v.stopSocMin+"-"+v.stopSocMax+" %";if(e.powerW<v.exportPowerMin||e.powerW>v.exportPowerMax)return"export power is outside "+v.exportPowerMin+"-"+v.exportPowerMax+" W"}else{if(!Number.isFinite(e.targetSoc)||e.targetSoc<v.chargeTargetMin||e.targetSoc>v.chargeTargetMax)return"charge target SOC is outside "+v.chargeTargetMin+"-"+v.chargeTargetMax+" %";if(e.powerW<v.chargePowerMin||e.powerW>v.chargePowerMax)return"charge power is outside "+v.chargePowerMin+"-"+v.chargePowerMax+" W"}return null}function tl(e,t){let n=0;for(let r=0;r<e.length;r++)mr(e[r],t[r])||n++;return n}function ka(e){let t=e.day??fa,n=Math.max(5,e.handoverGapMin??5);if(e.transactionOwner)return ge(e,"REFUSED",["Single writer: "+e.transactionOwner+" owns the inverter right now; nothing is compiled until it ends and its restore is verified."]);let r=pt(e.baseline);if(!r.ok)return ge(e,"REFUSED",["The native baseline is not a valid six-slot day: "+r.why+"."]);if(e.observed){let _=pt(e.observed);if(!_.ok)return ge(e,"CONFLICT",["The observed inverter table is not a valid six-slot day: "+_.why+"; reconcile before planning."]);let k=e.lastApplied??e.baseline;if(!va(e.observed,k)){let O=wa(k,e.observed);return ge(e,"CONFLICT",["The inverter table differs from "+(e.lastApplied?"what ECCO last applied":"the owner's baseline")+" ("+O.length+" field(s), first: slot "+O[0].slot+" "+O[0].field+"). It looks edited outside ECCO; review and adopt it or restore before anything is compiled."])}}let o=[],a=e.intervals.filter(_=>_.action==="export"&&e.controlLocked!==!1?(o.push({action:"export",reason:"Control is locked (grid-loss lock): every export start is refused."}),!1):!0);for(let _ of a){let k=el(_);if(k)return ge(e,"REFUSED",["Invalid derived interval: "+k+"."],{refused:o})}if(a.filter(_=>_.action==="charge").length>1||a.filter(_=>_.action==="export").length>1)return ge(e,"REFUSED",["Only one charge and one export interval can be derived per cycle."],{refused:o});let i=a.find(_=>_.action==="charge"),s=a.find(_=>_.action==="export");if(i&&s){let _=re(s.startMin+s.durationMin,i.startMin),k=re(i.startMin+i.durationMin,s.startMin);if(re(i.startMin,s.startMin)<i.durationMin||re(s.startMin,i.startMin)<s.durationMin)return ge(e,"REFUSED",["The export would overlap the charge window; the firmware refuses an export that touches a charge slot."],{refused:o});if(_<n||k<n)return ge(e,"REFUSED",["Fewer than "+n+" minutes between the export and the charge window; time is needed to restore and verify."],{refused:o})}let c=!1;if(ha(t)){for(let _ of a){let k=Te(_.startMin+_.durationMin);(_.action==="export"?ga(_.startMin,_.durationMin):_.startMin<180||k<180)&&(c=!0)}if(c)return ge(e,"REFUSED",["Clock-change night: derived changes that start, end or run between 00:00 and 03:00 wait until the night is over; the native table keeps running unchanged."],{refused:o,deferredToAfterClockChange:!0})}let l=Qc(e.baseline);for(let _ of a){let k=Zc(_);for(let O=0;O<_.durationMin;O+=5)l[(_.startMin+O)/5%Wt]={...k}}let d=[];for(let _=0;_<Wt;_++){let k=l[(_+Wt-1)%Wt];_a(k)!==_a(l[_])&&d.push(_*5)}d.length===0&&d.push(e.baseline[0].startMin);let u=d.length;if(u>v.slots)return ge(e,"INFEASIBLE",["Six native slots are not enough: this plan needs "+u+" distinct slots (changes at "+d.map(_=>dt(_)).join(", ")+") and the inverter has exactly "+v.slots+". Nothing is truncated; the native table stays as it is."],{refused:o,slotsNeeded:u,intervals:xa(a,t)});let h=new Set(d);for(let _ of e.baseline){if(d.length>=v.slots)break;h.has(_.startMin)||(d.push(_.startMin),h.add(_.startMin))}for(d.sort((_,k)=>_-k);d.length<v.slots;){let _=-1,k=0;for(let L=0;L<d.length;L++){let N=re(d[L],d[(L+1)%d.length])||1440;N>k&&(k=N,_=L)}let O=Te(d[_]+Math.floor(k/2/5)*5);d.push(O),d.sort((L,N)=>L-N)}let g=_=>l[_/5],w=d.map(_=>{let k=g(_);return{startMin:_,powerW:k.powerW,targetSoc:k.targetSoc,source:k.source}}),E=(_,k)=>{let O=re(_,k)||1440;for(let L=0;L<O;L+=5){let N=g(Te(_+L)).from;if(N)return N==="charge"?"derived:charge":"derived:export"}return"native-fallback"},b=0,x=1/0;for(let _=0;_<v.slots;_++){let k=w.map((L,N)=>w[(N+_)%v.slots]),O=tl(k,e.baseline);O<x&&(x=O,b=_)}let P=w.map((_,k)=>({...w[(k+b)%v.slots]})),M=w.map((_,k)=>{let O=(k+b)%v.slots;return E(w[O].startMin,w[(O+1)%v.slots].startMin)}),T=pt(P);if(!T.ok)return ge(e,"REFUSED",["Internal check failed ("+T.why+"); the native table stays as it is."],{refused:o});let C=va(P,e.baseline);return{status:"OK",reasons:o.map(_=>_.reason),slots:P,slotReports:ya(P,M,e.observed??null),fallback:C,edits:wa(e.observed??e.baseline,P),intervals:xa(a,t),refused:o,slotsNeeded:u,deferredToAfterClockChange:!1}}function xa(e,t){return e.map(n=>({action:n.action,startMin:n.startMin,wallMin:n.durationMin,elapsedMin:Lt(n.startMin,n.durationMin,t)}))}var Xe=["hold_battery","skip_tonight","prepare_power_cut"];function Sa(e,t,n,r){if(!Xe.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(!Number.isFinite(t))return{ok:!1,error:"The current time is unknown; an override cannot be started without it.",code:"TIME_UNKNOWN"};let o=n??r.defaultExpiryMin[e];if(typeof o!="number"||!Number.isFinite(o))return{ok:!1,error:"An override needs an expiry; there is no open-ended override.",code:"EXPIRY_MISSING"};if(o<r.minExpiryMin)return{ok:!1,error:"The expiry must be at least "+r.minExpiryMin+" minutes.",code:"EXPIRY_BELOW_MIN"};let a=r.maxExpiryMin[e];if(o>a)return{ok:!1,error:"The expiry can be at most "+a+" minutes for this override.",code:"EXPIRY_ABOVE_CAP"};let i={kind:e,startedAtMin:t,expiresAtMin:t+o};if(e==="prepare_power_cut"){let s=r.powerCutReservePct;if(!Number.isFinite(s)||s<v.reserveMin||s>v.reserveMax)return{ok:!1,error:"The power-cut reserve must be "+v.reserveMin+"-"+v.reserveMax+" %.",code:"POWER_CUT_RESERVE_RANGE"};i.reservePct=s}return{ok:!0,override:i}}var Ut={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},Ht=Object.freeze({hold_battery:Ut.hold_cap.max,skip_tonight:Ut.skip_cap.max,prepare_power_cut:Ut.cut_cap.max}),ft=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"}),nl=[{key:"minExpiryMin",bound:"min_expiry",label:"Shortest allowed override"},{key:"holdDefaultMin",bound:"hold_default",label:"Hold battery default"},{key:"holdCapMin",bound:"hold_cap",label:"Hold battery maximum"},{key:"skipUntilMin",bound:"skip_until",label:"Skip tonight ends at"},{key:"skipCapMin",bound:"skip_cap",label:"Skip tonight maximum"},{key:"cutDefaultMin",bound:"cut_default",label:"Prepare for power cut default"},{key:"cutCapMin",bound:"cut_cap",label:"Prepare for power cut maximum"},{key:"cutReservePct",bound:"cut_reserve",label:"Power-cut reserve"}];function Je(e){if(typeof e!="number"||!Number.isFinite(e)||e<0)return"unknown";let t=Math.round(e);if(t<60)return t+" min";let n=Math.floor(t/1440),r=Math.floor((t-n*1440)/60),o=t%60,a=[];return n>0&&a.push(n+(n===1?" day":" days")),r>0&&a.push(r+" h"),o>0&&a.push(o+" min"),a.join(" ")}function Ea(e,t){if(e.bound==="skip_until")return dt(t);let n=Ut[e.bound];return n.unit==="min"?Je(t):t+" "+n.unit}function rl(e,t,n){let r=Ut[e.bound];return typeof t!="number"||!Number.isFinite(t)?(n.push(e.label+" is not set or cannot be read."),null):Number.isInteger(t)?t<r.min?(n.push(e.label+" must be at least "+Ea(e,r.min)+"."),null):t>r.max?(n.push(e.label+" can be at most "+Ea(e,r.max)+"."),null):(t-r.min)%r.step!==0?(n.push(e.label+" moves in steps of "+r.step+(r.unit==="%"?" %":" min")+"."),null):t:(n.push(e.label+" must be a whole number."),null)}function br(e,t={}){if(e==null||typeof e!="object")return{ok:!1,reasons:["No override limits are configured, so no override can be started."],codes:["POLICY_UNCONFIRMED"]};let n=[],r=[];e.confirmed!==!0&&n.push("The owner has not confirmed the override limits (the switch is off or cannot be read), so no override can be started.");let o={};for(let d of nl){let u=rl(d,e[d.key],n);u!==null&&(o[d.key]=u)}let a=o.minExpiryMin,i=(d,u,h)=>{a!==void 0&&u!==void 0&&u<a&&n.push(d+" default is shorter than the shortest allowed override."),u!==void 0&&h!==void 0&&u>h&&n.push(d+" default is longer than its maximum.")};i("Hold battery",o.holdDefaultMin,o.holdCapMin),i("Prepare for power cut",o.cutDefaultMin,o.cutCapMin),a!==void 0&&o.skipCapMin!==void 0&&o.skipCapMin<a&&n.push("Skip tonight maximum is shorter than the shortest allowed override.");let s=o.cutReservePct;s!==void 0&&(s<v.reserveMin||s>v.reserveMax)&&n.push("The power-cut reserve must be "+v.reserveMin+"-"+v.reserveMax+" %.");let c=t.currentReservePct;if(typeof c=="number"&&Number.isFinite(c)?s!==void 0&&s<c&&n.push("The power-cut reserve ("+s+" %) is below the current backup reserve ("+c+" %); it would not raise anything."):r.push("The current backup reserve is not known, so the power-cut reserve cannot be compared with it here. An override can only raise a reserve."),n.length>0){let d=[];return e.confirmed!==!0&&d.push("POLICY_UNCONFIRMED"),n.length>d.length&&d.push("POLICY_INVALID"),{ok:!1,reasons:n,codes:d}}return{ok:!0,config:Object.freeze({minExpiryMin:o.minExpiryMin,holdDefaultMin:o.holdDefaultMin,holdCapMin:o.holdCapMin,skipUntilMin:o.skipUntilMin,skipCapMin:o.skipCapMin,cutDefaultMin:o.cutDefaultMin,cutCapMin:o.cutCapMin,cutReservePct:o.cutReservePct}),warnings:r}}function ol(e){return!!e&&(e.deltaMin===0||e.deltaMin===60||e.deltaMin===-60)&&Number.isInteger(e.changeAtMin)&&e.changeAtMin>=0&&e.changeAtMin<1440}function Ma(e,t,n){if(!Number.isInteger(e)||e<0||e>=1440)return{ok:!1,error:"The local time is unknown."};if(!Number.isInteger(t)||t<0||t>=1440)return{ok:!1,error:"The end time is not a time of day."};if(!ol(n))return{ok:!1,error:"The clock-change information is not valid."};let r=re(e,t),o=r===0?1440:r,a=Lt(e,o,n);return a>0?{ok:!0,wallMin:o,expiryMin:a}:{ok:!1,error:"The end time is not in the future."}}function al(e,t){let n=NaN;if(t){let r=Ma(t.nowWallMin,e.skipUntilMin,t.day);r.ok&&(n=r.expiryMin)}return{minExpiryMin:e.minExpiryMin,defaultExpiryMin:{hold_battery:e.holdDefaultMin,skip_tonight:n,prepare_power_cut:e.cutDefaultMin},maxExpiryMin:{hold_battery:e.holdCapMin,skip_tonight:e.skipCapMin,prepare_power_cut:e.cutCapMin},powerCutReservePct:e.cutReservePct}}var il=[30,60,120,240,480,720,1440,2880,4320,10080];function Aa(e,t,n){let r=e==="hold_battery"?t.holdCapMin:e==="skip_tonight"?t.skipCapMin:t.cutCapMin,o=e==="hold_battery"?t.holdDefaultMin:e==="prepare_power_cut"?t.cutDefaultMin:null,a=new Set;for(let s of il)s>=t.minExpiryMin&&s<=r&&a.add(s);o!==null&&a.add(o),a.add(r);let i=[...a].filter(s=>s>=t.minExpiryMin&&s<=r).map(s=>({id:"d"+s,label:Je(s),expiryMin:s,untilMin:null,isDefault:o===s}));if((e==="hold_battery"||e==="skip_tonight")&&n){let s=Ma(n.nowWallMin,t.skipUntilMin,n.day);s.ok&&s.expiryMin>=t.minExpiryMin&&s.expiryMin<=r&&i.push({id:"until",label:"until "+dt(t.skipUntilMin),expiryMin:s.expiryMin,untilMin:t.skipUntilMin,isDefault:e==="skip_tonight"})}return i.sort((s,c)=>s.expiryMin-c.expiryMin||s.id.localeCompare(c.id))}function Ta(e,t,n,r,o){if(!r||r.ok!==!0||!r.config)return{ok:!1,error:"The override limits are not valid, so no override can be started."+(r&&r.ok===!1&&r.reasons.length?" "+r.reasons.join(" "):""),code:r&&r.ok===!1&&r.codes&&r.codes[0]||"POLICY_INVALID"};let a=r.config;if(!Xe.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(n!=null&&(typeof n!="number"||!Number.isInteger(n)))return{ok:!1,error:"The expiry must be a whole number of minutes.",code:"EXPIRY_NOT_WHOLE"};if(e==="prepare_power_cut"){let c=o.currentReservePct;if(typeof c!="number"||!Number.isFinite(c))return{ok:!1,error:"The current backup reserve is not known, so it cannot be shown that the power-cut reserve raises it.",code:"RESERVE_UNKNOWN"};if(a.cutReservePct<c)return{ok:!1,error:"The power-cut reserve ("+a.cutReservePct+" %) is below the current backup reserve ("+c+" %); an override never lowers a reserve.",code:"RESERVE_BELOW_CURRENT"}}let i=Sa(e,t,n,al(a,o.clock));if(!i.ok)return i;let s=i.override.expiresAtMin-i.override.startedAtMin;return!(s>0)||!(s<=Ht[e])?{ok:!1,error:"The expiry is beyond the hard ceiling of "+Je(Ht[e])+".",code:"EXPIRY_ABOVE_CEILING"}:i}var sl=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],cl=Object.freeze(sl.map(e=>Object.freeze({...e})));var ll=["HIGH","MEDIUM","LOW","INSUFFICIENT"];function dn(e){return{known:!1,reason:e,state:"PROPOSED"}}function vr(e,t){if(!e)return dn("No Intelligence advice is available.");let n=e[t];return n==null?dn("Intelligence did not provide this."):typeof n!="number"||!Number.isFinite(n)||n<0?dn("Intelligence provided a value that is not a valid amount."):{known:!0,value:n,state:"PROPOSED",origin:"intelligence",simulated:!1}}var dl=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"];function Ra(e){let{advice:t,settings:n,chargePlan:r}=e,o=[],a="UNKNOWN";t&&typeof t.confidence=="string"&&ll.includes(t.confidence)&&(a=t.confidence);let i={known:a!=="UNKNOWN",level:a,state:"PROPOSED"},s,c=t?.chargeFinishMin;if(typeof c=="number"&&Number.isFinite(c)&&c>=0&&c<1440)s={known:!0,value:Math.round(c),state:"PROPOSED",origin:"intelligence",simulated:!1};else if(r&&(r.status==="OK"||r.status==="BUFFER_TOO_SMALL")&&r.finishNominalMin!==null){let g=n.fields["charge.windowStartMin"].value;s={known:!0,value:Te(g+r.finishNominalMin),state:ba(n,dl),origin:"planner",simulated:!0},r.status==="BUFFER_TOO_SMALL"&&o.push({origin:"planner",text:"Buffer too small: the stress case overruns the charge window (simulated, not measured)."})}else s=dn(r&&r.status==="NOTHING_TO_CHARGE"?"No overnight charge is expected to be needed.":"No finish time is available from advice or the planner.");let l=n.fields["reserve.backupPct"],d={known:!0,value:l.value,state:l.state,origin:"settings",simulated:!1};if(t&&Array.isArray(t.why))for(let g of t.why.slice(0,8))typeof g=="string"&&g.trim()&&o.push({origin:"advice",text:g.trim().slice(0,200)});let u=n.fields["charge.targetSoc"];o.push({origin:"settings",text:"Charge target "+u.value+" % ("+u.source+", revision "+u.revision+", "+u.state+")."});let h=n.fields["export.stopSoc"];return o.push({origin:"settings",text:"Export stops at "+h.value+" % ("+h.source+", revision "+h.revision+", "+h.state+")."}),o.push({origin:"settings",text:"Backup reserve "+l.value+" % ("+l.source+", "+l.state+")."}),i.known?a!=="HIGH"&&o.push({origin:"advice",text:"Confidence is "+a+": ECCO holds rather than acts on this forecast."}):o.push({origin:"advice",text:"Confidence is unknown, so nothing here is presented as a firm forecast."}),{importKwh:vr(t,"expectedImportKwh"),exportKwh:vr(t,"expectedExportKwh"),solarKwh:vr(t,"expectedSolarKwh"),chargeFinishMin:s,reservePct:d,confidence:i,why:o}}var ul=60,$f=Object.freeze({targetMin:10,targetMax:100,bufferMin:v.bufferMin,bufferMax:v.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),pl="max_charge_power_effective",Lf=Object.freeze({name:pl,kind:"SETPOINT_BOUND",authoritativeW:v.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var Ff=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:v.chargePowerMin,maxW:v.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:v.chargePowerMin,maxW:v.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:v.chargePowerMin,maxW:v.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:v.chargePowerMin,maxW:v.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var fl=Object.freeze({stepW:100,minW:v.chargePowerMin,hardMaxW:v.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:v.chargePowerMax,setpointOvershoot:1}),Wf=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),hl=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),Ca={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function gl(){let e={},t={...fl,...hl,targetSocPct:"owner setting",bufferMin:ul,gridImportLimitW:"owner setting or unknown"};for(let n of Object.keys(Ca)){let r=Ca[n];e[n]=Object.freeze({kind:r[0],value:t[n],replacedBy:r[1]})}return Object.freeze(e)}var Uf=gl(),Hf=2*1440;var Vt=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),ml=6,bl=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,vl=/^(\d{2}):(\d{2})$/,_l=/^\d{4}-\d{2}-\d{2} (\d{2}):(\d{2}):\d{2}$/;function R(e,t){if(!t)return null;let n=e[t]?.state;return typeof n!="string"||n===""||n==="unavailable"||n==="unknown"?null:n}function A(e,t){let n=R(e,t);if(n===null)return null;let r=n.trim();if(!bl.test(r))return null;let o=Number(r);return Number.isFinite(o)?o:null}var oe=(e,t)=>R(e,t)==="on";function wl(e){if(e===null)return null;let t=vl.exec(e.trim());if(!t)return null;let n=Number(t[1]),r=Number(t[2]);return n>23||r>59?null:n*60+r}function Oa(e){if(e===null)return null;let t=_l.exec(e.trim());if(!t)return null;let n=Number(t[1]),r=Number(t[2]);return n>23||r>59?null:n*60+r}function xl(e,t){let n=`sensor.${e}_ecco_timezone${t}_`;return{time:`${n}time`,power:`${n}power`,soc:`${n}soc`,charge:`${n}charge`}}function yl(e){return{fpActive:`binary_sensor.${e}_free_power_active`,fpOp:`binary_sensor.${e}_free_power_operation_in_progress`,fpSnapshot:`binary_sensor.${e}_free_power_snapshot_valid`,dgActive:`binary_sensor.${e}_dump_to_grid_active`,dgOp:`binary_sensor.${e}_dump_to_grid_operation_in_progress`,dgSnapshot:`binary_sensor.${e}_dump_to_grid_snapshot_valid`}}function _r(e,t){let n=e[t]?.attributes;return n&&typeof n=="object"?n:{}}function Na(e){return typeof e=="number"&&Number.isFinite(e)?e:null}function kl(e,t){let n=w=>({advice:null,available:!1,note:w,chargeTargetPct:null}),r=R(e,t.status);if(r===null)return n("The Intelligence advice is not available (its status cannot be read).");if(oe(e,t.paused))return n("Intelligence is paused by the owner; it publishes no advice.");if(r!=="OK")return n("Intelligence status is "+r+"; it publishes no figures.");if(R(e,t.fresh)!=="on")return n("The Intelligence advice is not fresh; it is not shown as a forecast.");let o=t.charge_target,a=_r(e,o).advice,i=a&&typeof a=="object"&&!Array.isArray(a)?a:{},s=_r(e,o).confidence,c=[],l=A(e,o),d=i.binding_constraint;l!==null&&c.push("Charge target advice "+l+" %"+(typeof d=="string"?" (limited by "+d.toLowerCase().replace(/_/g," ")+")":"")+"."),i.conservative_fallback===!0&&c.push("Not enough demand evidence yet, so Intelligence advises keeping the battery well charged.");let u=Na(i.net_need_kwh);u!==null&&c.push("Net overnight need after solar credit: "+u.toFixed(1)+" kWh.");let h=_r(e,o).blockers;if(Array.isArray(h))for(let w of h.slice(0,4)){let E=w&&typeof w=="object"?w.text:null;typeof E=="string"&&E.trim()&&c.push("Blocked: "+E.trim())}return c.push("Import is the grid energy Intelligence plans for the overnight charge; it does not include daytime import."),{advice:{expectedImportKwh:Na(i.grid_charge_kwh),expectedExportKwh:A(e,t.export_event),expectedSolarKwh:A(e,t.pv_tomorrow),chargeFinishMin:null,confidence:typeof s=="string"?s:null,why:c},available:!0,note:null,chargeTargetPct:l}}function wr(e,t){let n=[],r=[];for(let a=1;a<=ml;a++){let i=xl(t,a),s=wl(R(e,i.time)),c=A(e,i.power),l=A(e,i.soc),d=R(e,i.charge),u=[];s===null&&u.push("start time"),c===null&&u.push("power"),l===null&&u.push("target SOC"),d!=="Grid"&&d!=="None"&&u.push("charge source"),u.length?r.push("slot "+a+" "+u.join(", ")):n.push({startMin:s,powerW:c,targetSoc:l,source:d})}if(r.length)return{table:null,reason:"The six TOU slots cannot all be read ("+r.join("; ")+"), so no comparison is possible."};let o=pt(n);return o.ok?{table:n,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+o.why+"), so no comparison is made."}}var ht=0,gt=100;function Sl(e,t){if(!t)return{known:!1,value:null,reason:"No backup reserve entity is configured (plan.reserve)."};if(e[t]===void 0)return{known:!1,value:null,reason:"The backup reserve entity was not found, so the reserve now is not known."};let n=R(e,t);if(n===null)return{known:!1,value:null,reason:"The backup reserve cannot be read."};let r=A(e,t);return r===null?{known:!1,value:null,reason:"The backup reserve ("+n.trim().slice(0,24)+") is not a number, so it is not used."}:r<ht||r>gt?{known:!1,value:null,reason:"The backup reserve reads "+r+", which is not a percentage from "+ht+" to "+gt+", so it is not used."}:{known:!0,value:r,reason:""}}function Oe(e,t,n,r=null){if(t===null)return{value:null,reason:n,observed:null};let o=Ft(e,t);return o.ok?{value:o.value,reason:"",observed:r}:{value:null,reason:"The value "+t+" is outside what ECCO accepts ("+o.error+")",observed:null}}function Ia(e,t){let n=e.plan??{},r=e.free_power,o=e.schedule,a=e.dump_to_grid,i=a?.schedule,s=n.entity_prefix,c={...Vt,...n.advice??{}},l=kl(t,c),d=s?wr(t,s):{table:null,reason:"No TOU slot prefix is configured (plan.entity_prefix), so the six slots are not read."},u=d.table,h=u?u.filter(y=>y.source==="Grid"):[],g=h.length===1?h[0]:null,w={};for(let y of ut)w[y]={value:null,reason:"This card has no entity for it.",observed:null};let E=o?Oa(R(t,o.start)):null,b=o?A(t,o.duration):null,x=o?A(t,o.power):r?A(t,r.max_charge_power):null;w["charge.powerW"]=Oe("charge.powerW",x,"The charge power cannot be read."),w["charge.windowStartMin"]=Oe("charge.windowStartMin",E,o?"The scheduled charge start cannot be read.":"No schedule is configured, so there is no charge window.");let P=null;E!==null&&b!==null&&Number.isInteger(b)&&b>0&&b<1440&&(P=(E+b)%1440),w["charge.windowEndMin"]=Oe("charge.windowEndMin",P,o?"The scheduled charge end cannot be worked out (start or duration unreadable, or not on the 5-minute grid).":"No schedule is configured, so there is no charge window."),w["charge.targetSoc"]=Oe("charge.targetSoc",g?g.targetSoc:null,"The charge target is not stated: the inverter table has no single grid-charge slot to read it from.",g?g.targetSoc:null),w["charge.bufferMin"]={value:null,reason:"No finish-before-window-end buffer is set by any entity this card reads.",observed:null};let M=a?oe(t,a.active):!1,T=i?A(t,i.power):a?A(t,a.export_power):null,C=i?A(t,i.stop_soc):a?A(t,a.stop_soc):null,_=a&&M?A(t,a.active_export_power):null,k=a&&M?A(t,a.active_stop_soc):null,O=i?Oa(R(t,i.start)):null,L=i?A(t,i.duration):a?A(t,a.duration):null;w["export.powerW"]=Oe("export.powerW",T,"The export power cannot be read.",_),w["export.stopSoc"]=Oe("export.stopSoc",C,"The Stop SOC cannot be read.",k),w["export.startMin"]=Oe("export.startMin",O,i?"The scheduled export start cannot be read.":"No export schedule is configured, so there is no export start time."),w["export.durationMin"]=Oe("export.durationMin",L,"The export duration cannot be read.");let N=Sl(t,n.reserve);w["reserve.backupPct"]=N.known?Oe("reserve.backupPct",N.value,N.reason):{value:null,reason:N.reason,observed:null},w["reserve.planningPct"]={value:null,reason:"Intelligence's planning reserve is not read by this card.",observed:null};let B={};for(let y of ut)B[y]=w[y].value!==null?w[y].value:Ce[y].min;let q=ma(B,"owner"),pe=o?oe(t,o.armed):!1,K=r?oe(t,r.active):!1,X=i?oe(t,i.armed):!1,te=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"],ee=["export.stopSoc","export.powerW","export.startMin","export.durationMin"],J=(y,D)=>{let H=ln(q,{type:D,path:y});H.ok&&(q=H.settings)},fe=(y,D,H)=>{for(let V of y)w[V].value!==null&&(H?(J(V,"arm"),J(V,"begin")):D&&J(V,"arm"))};fe(te,pe,K),fe(ee,X,M);for(let y of ut){let D=w[y];if(D.value===null||D.observed===null)continue;let H=ln(q,{type:"readback",path:y,observed:D.observed});H.ok&&(q=H.settings)}let ce=null;if(l.chargeTargetPct!==null&&w["charge.targetSoc"].value!==null&&l.chargeTargetPct!==w["charge.targetSoc"].value){let y=ln(q,{type:"edit",path:"charge.targetSoc",value:l.chargeTargetPct,source:"intelligence"});y.ok&&(q=y.settings,ce=q.fields["charge.targetSoc"].proposal?.value??null)}let rt=ut.map(y=>{let D=w[y],H=q.fields[y],V=Ce[y];return y==="reserve.backupPct"&&D.value===null&&N.known&&N.value!==null?{path:y,label:V.label,unit:V.unit,known:!0,value:N.value,state:H.state,source:H.source,observed:null,proposal:null,note:"Read from your backup reserve helper. The plan's own settings model holds whole percents from "+V.min+" to "+V.max+" only, so it keeps no figure for this value; the installed overrides accept any reserve from "+ht+" to "+gt+" %."}:{path:y,label:V.label,unit:V.unit,known:D.value!==null,...D.value===null?{reason:D.reason}:{},value:H.value,state:H.state,source:H.source,observed:H.observed,proposal:y==="charge.targetSoc"?ce:null}}),he=[],Ne=null;if(u){let y=[],D=ye=>w[ye].value;if(pe||K){let ye=D("charge.windowStartMin"),wt=D("charge.powerW"),at=D("charge.targetSoc");ye===null||b===null||wt===null||at===null?he.push("The armed charge could not be placed in the table: "+(at===null?"its target SOC is unknown.":"its start, duration or power is unreadable.")):y.push({action:"charge",startMin:ye,durationMin:b,targetSoc:at,powerW:wt})}if(X||M){let ye=D("export.startMin"),wt=D("export.powerW"),at=D("export.stopSoc"),so=D("export.durationMin");ye===null||wt===null||at===null||so===null?he.push("The armed export could not be placed in the table: a start, duration, power or Stop SOC is unreadable."):y.push({action:"export",startMin:ye,durationMin:so,targetSoc:at,powerW:wt})}let H=null,V=s?yl(s):null;V&&(oe(t,V.fpActive)||oe(t,V.fpOp)||oe(t,V.fpSnapshot))||K||r&&(oe(t,r.operation_in_progress)||oe(t,r.snapshot_valid))?H="Free Power":(V&&(oe(t,V.dgActive)||oe(t,V.dgOp)||oe(t,V.dgSnapshot))||M||a&&(oe(t,a.operation_in_progress)||oe(t,a.snapshot_valid)))&&(H="Dump to Grid");let ot=n.control_lock?R(t,n.control_lock)==="off":!1;!ot&&y.some(ye=>ye.action==="export")&&he.push(n.control_lock?"Control is locked or its state is unreadable, so the export is not placed in the table (fail-safe).":"No grid-loss lock state is configured (plan.control_lock), so an export is not placed in the table (fail-safe)."),Ne=ka({baseline:u,intervals:y,observed:u,lastApplied:null,transactionOwner:H,controlLocked:!ot})}let Ie=El(Ra({advice:l.advice,settings:q}),rt,l);return{settings:q,fields:rt,tomorrow:Ie,tou:{readable:u!==null,reason:d.reason,observed:u,compile:Ne,notes:he},overrides:[],adviceAvailable:l.available,adviceNote:l.note,currentReserve:N}}function El(e,t,n){let r=l=>t.find(d=>d.path===l)?.known===!0,o=t.find(l=>l.path==="reserve.backupPct"),a=o!==void 0&&o.known&&o.note!==void 0,i=e.why.filter(l=>l.origin!=="settings"?!0:l.text.startsWith("Charge target ")?r("charge.targetSoc"):l.text.startsWith("Export stops at ")?r("export.stopSoc"):l.text.startsWith("Backup reserve ")?r("reserve.backupPct"):!0).map(l=>l.origin==="settings"&&l.text.startsWith("Backup reserve ")&&a?{...l,text:"Backup reserve "+o.value+" % (owner's helper, no read-back)."}:l);r("charge.targetSoc")||i.push({origin:"settings",text:"Charge target: unknown (no single grid-charge slot to read it from)."}),r("export.stopSoc")||i.push({origin:"settings",text:"Export Stop SOC: unknown (not readable)."}),r("reserve.backupPct")||i.push({origin:"settings",text:"Backup reserve: unknown (no entity configured or readable)."});let s=l=>!l.known&&n.note?{...l,reason:n.note}:l,c=e.reservePct.known&&!r("reserve.backupPct")?{known:!1,reason:t.find(l=>l.path==="reserve.backupPct")?.reason??"Unknown.",state:"PROPOSED"}:e.reservePct.known&&a?{...e.reservePct,value:o.value}:e.reservePct;return{...e,why:i,importKwh:s(e.importKwh),exportKwh:s(e.exportKwh),solarKwh:s(e.solarKwh),chargeFinishMin:s(e.chargeFinishMin),reservePct:c}}var F={mode:"input_select.ecco_gentle_mode",manual_current:"input_number.ecco_gentle_request_manual",target_soc:"input_number.ecco_gentle_manual_target_soc",finish_time:"input_datetime.ecco_gentle_manual_window_end",auto_request:"sensor.ecco_gentle_auto_request",status:"sensor.ecco_gentle_auto_status"},Pa=5,Da=185,$a=5,La=["Manual","Auto"],pn=e=>typeof e=="number"&&Number.isInteger(e)&&e>=Pa&&e<=Da&&e%$a===0,yr=e=>typeof e=="number"&&Number.isInteger(e)&&e>=0&&e<=100,Ml=/^([01][0-9]|2[0-3]):[0-5][0-9](?::00)?$/;function Fa(e){return e==="Manual"||e==="Auto"?{domain:"input_select",service:"select_option",data:{entity_id:F.mode,option:e}}:null}function Wa(e){let t=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return pn(t)?{domain:"input_number",service:"set_value",data:{entity_id:F.manual_current,value:t}}:null}function fn(e){let t=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return yr(t)?{domain:"input_number",service:"set_value",data:{entity_id:F.target_soc,value:t}}:null}function hn(e){let t=e.trim();return Ml.test(t)?{domain:"input_datetime",service:"set_datetime",data:{entity_id:F.finish_time,time:t.slice(0,5)+":00"}}:null}function Gt(e){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let t=e;if(Object.keys(e).sort().join(",")!=="data,domain,service"||typeof t.data!="object"||t.data===null||Array.isArray(t.data))return!1;let n=t.data,r=Object.keys(t.data).sort().join(",");return t.domain==="input_select"&&t.service==="select_option"?r==="entity_id,option"&&n.entity_id===F.mode&&(n.option==="Manual"||n.option==="Auto"):t.domain==="input_number"&&t.service==="set_value"?r!=="entity_id,value"?!1:n.entity_id===F.manual_current&&pn(n.value)||n.entity_id===F.target_soc&&yr(n.value):t.domain==="input_datetime"&&t.service==="set_datetime"?r==="entity_id,time"&&n.entity_id===F.finish_time&&typeof n.time=="string"&&/^([01][0-9]|2[0-3]):[0-5][0-9]:00$/.test(n.time):!1}var Al="The Gentle charge status is not available.",un=(e,t)=>{let n=e[t]?.state;return typeof n=="string"&&n!=="unknown"&&n!=="unavailable"&&n!==""?n:null};function xr(e,t){let n=un(e,t);if(n===null||!/^-?[0-9]+(?:\.[0-9]+)?$/.test(n.trim()))return null;let r=Number(n);return Number.isFinite(r)?r:null}function Ua(e){for(let c of[F.mode,F.manual_current,F.target_soc,F.finish_time])if(e[c]===void 0)return null;let t=un(e,F.mode),n=t==="Auto"?"Auto":"Manual",r=xr(e,F.manual_current),o=xr(e,F.auto_request),a=xr(e,F.target_soc),i=un(e,F.finish_time),s=un(e,F.status);return{mode:n,modeReadable:t==="Auto"||t==="Manual",manualCurrent:r!==null&&pn(r)?r:null,autoCurrent:n==="Auto"&&o!==null&&pn(o)?o:null,targetSoc:a!==null&&yr(a)?a:null,finishTime:i!==null&&/^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(i)?i.slice(0,5):null,status:s!==null?s:Al}}function Ha(){let e=[];for(let t=Pa;t<=Da;t+=$a)e.push(t);return e}var Q={confirmed:"input_boolean.ecco_plan_overrides_enabled",revision:"input_number.ecco_plan_revision",min_expiry:"input_number.ecco_plan_policy_min_expiry",hold_default:"input_number.ecco_plan_policy_hold_default",hold_cap:"input_number.ecco_plan_policy_hold_cap",skip_until:"input_datetime.ecco_plan_policy_skip_until",skip_cap:"input_number.ecco_plan_policy_skip_cap",cut_default:"input_number.ecco_plan_policy_cut_default",cut_cap:"input_number.ecco_plan_policy_cut_cap",cut_reserve:"input_number.ecco_plan_policy_cut_reserve",hold_battery_start:"input_datetime.ecco_plan_override_hold_battery_start",hold_battery_expires:"input_datetime.ecco_plan_override_hold_battery_expires",skip_tonight_start:"input_datetime.ecco_plan_override_skip_tonight_start",skip_tonight_expires:"input_datetime.ecco_plan_override_skip_tonight_expires",prepare_power_cut_start:"input_datetime.ecco_plan_override_prepare_power_cut_start",prepare_power_cut_expires:"input_datetime.ecco_plan_override_prepare_power_cut_expires",prepare_power_cut_reserve:"input_number.ecco_plan_override_prepare_power_cut_reserve",hold_battery_expires_epoch:"input_number.ecco_plan_override_hold_battery_expires_epoch",skip_tonight_expires_epoch:"input_number.ecco_plan_override_skip_tonight_expires_epoch",prepare_power_cut_expires_epoch:"input_number.ecco_plan_override_prepare_power_cut_expires_epoch"},Tl=/^(\d{2}):(\d{2})(?::(\d{2}))?$/,Rl=/^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):\d{2}$/;function Cl(e){if(e===null)return null;let t=Tl.exec(e.trim());if(!t)return null;let n=Number(t[1]),r=Number(t[2]),o=t[3]===void 0?0:Number(t[3]);return n>23||r>59||o>59?null:n*60+r+o/60}function Ol(e,t){let n=R(e,t);return n==="on"?!0:n==="off"?!1:null}function Va(e,t,n){let r=R(e,t);if(r===null)return{ok:!1,reason:n+" cannot be read."};let o=Rl.exec(r.trim());if(!o)return{ok:!1,reason:n+" is not a date and time."};let a=e[t]?.attributes?.timestamp;return typeof a!="number"||!Number.isFinite(a)?{ok:!1,reason:n+" has no timestamp, so its moment cannot be placed."}:{ok:!0,min:Math.round(a/60),text:o[1]+" "+o[2]+":"+o[3]}}var Ga=4102444800,Nl="Held through the absolute epoch record: the date-and-time record does not show it running (it reads earlier, has ended or cannot be read). Home Assistant follows the later of the two.",Il="A record of this override cannot be read here, so it is not shown as ended. Home Assistant keeps the hold, and any raised reserve, until a cancel settles it.",Pl="This record is not trusted here (see the problem listed), but Home Assistant keeps the hold, and any raised reserve, while it runs. A cancel ends it.";function Dl(e){let t=Math.floor(e/1440),n=e-t*1440,r=t+719468,o=Math.floor(r/146097),a=r-o*146097,i=Math.floor((a-Math.floor(a/1460)+Math.floor(a/36524)-Math.floor(a/146096))/365),s=a-(365*i+Math.floor(i/4)-Math.floor(i/100)),c=Math.floor((5*s+2)/153),l=s-Math.floor((153*c+2)/5)+1,d=c<10?c+3:c-9,u=i+o*400+(d<=2?1:0),h=g=>(g<10?"0":"")+g;return u+"-"+h(d)+"-"+h(l)+" "+h(Math.floor(n/60))+":"+h(n%60)}function $l(e,t,n){if(e[t]===void 0)return{ok:!1,absent:!0,reason:n+" absolute expiry record is not installed."};let r=A(e,t);if(r===null)return{ok:!1,reason:n+" absolute expiry record cannot be read."};if(r<0||r>Ga)return{ok:!1,reason:n+" absolute expiry record is not a time between 0 and "+Ga+" seconds."};let o=Math.ceil(r/60);return{ok:!0,min:o,text:Dl(o)+" UTC"}}function Ll(e,t,n){if(e.ok&&t.ok){let r=t.min>e.min,o=r?t.min:e.min;return{read:o>n?"active":"cleared",endMin:o,endFrom:r?"epoch":"datetime"}}return e.ok&&!t.ok&&"absent"in t?{read:e.min>n?"active":"cleared",endMin:e.min,endFrom:"datetime"}:e.ok&&e.min>n?{read:"active",endMin:e.min,endFrom:"datetime"}:t.ok&&t.min>n?{read:"active",endMin:t.min,endFrom:"epoch"}:{read:"unreadable",endMin:null,endFrom:null}}function Fl(e,t,n){let r=[],o=[];if(t===null)return n.push("The current time is not known, so stored override records cannot be judged."),{rows:r,records:o};let a=[];for(let i of Xe){let s=ft[i],c=Q[i+"_start"],l=Q[i+"_expires"],d=Q[i+"_expires_epoch"],u=Va(e,l,s+" expiry"),h=$l(e,d,s);u.ok||n.push(u.reason),h.ok||("absent"in h?a.push(s):n.push(h.reason));let g=Ll(u,h,t),w=g.endFrom==="epoch"&&h.ok?h.text:u.ok?u.text:null,E=null;if(g.read==="active"&&g.endMin!==null){let b=g.endMin,x=Va(e,c,s+" start");if(!x.ok)n.push(x.reason+" The record is not trusted.");else{let P=b-x.min;if(!(P>0))n.push(s+" starts at or after its expiry. The record is not trusted.");else if(P>Ht[i])n.push(s+" lasts longer than its hard ceiling. The record is not trusted.");else{let M={kind:i,startedAtMin:x.min,expiresAtMin:b},T=!0;if(i==="prepare_power_cut"){let C=A(e,Q.prepare_power_cut_reserve);C===null||!Number.isInteger(C)||C<v.reserveMin||C>v.reserveMax?(n.push(s+" has no readable reserve inside "+v.reserveMin+"-"+v.reserveMax+" %. The record is not trusted."),T=!1):M.reservePct=C}T&&(E={override:M,label:s,expiresText:w??"",remainingMin:Math.max(1,b-t),note:g.endFrom==="epoch"?Nl:""})}}}E&&r.push(E),o.push({kind:i,label:s,read:g.read,endMin:g.endMin,endText:g.endMin===null?null:w,note:E?E.note:g.read==="active"?Pl:g.read==="unreadable"?Il:"",epochMissing:!h.ok&&"absent"in h})}return a.length>0&&n.push("The absolute expiry record of "+a.join(", ")+" is not installed (an older helper package), so "+(a.length===1?"it is":"they are")+" judged by the date-and-time record only."),{rows:r,records:o}}function Wl(e){let t=A(e,Q.revision);return t===null?{known:!1,value:null,reason:"The stored plan revision cannot be read."}:!Number.isInteger(t)||t<0?{known:!1,value:null,reason:"The stored plan revision is not a whole number."}:{known:!0,value:t,reason:""}}function Ul(e,t,n,r=null){let o=Object.values(Q),a=o.filter(w=>e[w]===void 0);if(a.length===o.length)return null;let i=Ol(e,Q.confirmed),s={confirmed:i,minExpiryMin:A(e,Q.min_expiry),holdDefaultMin:A(e,Q.hold_default),holdCapMin:A(e,Q.hold_cap),skipUntilMin:Cl(R(e,Q.skip_until)),skipCapMin:A(e,Q.skip_cap),cutDefaultMin:A(e,Q.cut_default),cutCapMin:A(e,Q.cut_cap),cutReservePct:A(e,Q.cut_reserve)},c=br(s,{currentReservePct:n}),l=br(s),d=[],{rows:u,records:h}=Fl(e,t,d),g=h.filter(w=>w.read!=="cleared"&&!u.some(E=>E.override.kind===w.kind));return{missing:a,confirmed:i,policy:c,startPolicy:l,socPct:r,revision:Wl(e),active:u,records:h,held:g,problems:d,nowMin:t}}function za(e,t,n){let r=Ia(e,t),o=r.fields.find(c=>c.path==="reserve.backupPct"),a=e.plan?.battery_soc??e.dump_to_grid?.battery_soc,i=a?A(t,a):null,s=Ul(t,n,o&&o.known?o.value:null,i);return s?{...r,overrides:s.active.map(c=>c.override),helpers:s}:{...r,helpers:null}}var G={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function kr(e,t,n){let r={kind:e};return t.untilLocal===!0?r.until_local=!0:typeof t.expiryMin=="number"&&(r.expiry_min=t.expiryMin),typeof n=="number"&&(r.expected_revision=n),{domain:"script",service:"turn_on",data:{entity_id:G.start_script,variables:r}}}function Ba(e,t){let n={kind:e};return typeof t=="number"&&(n.expected_revision=t),{domain:"script",service:"turn_on",data:{entity_id:G.cancel_script,variables:n}}}function Ka(e){return/^script\.[a-z0-9_]+$/.test(e)?{domain:"script",service:"turn_on",data:{entity_id:e}}:null}function ja(e,t){if(typeof e!="object"||e===null)return!1;if(Gt(e))return!0;let n=e;if(n.domain!=="script"||n.service!=="turn_on"||typeof n.data!="object"||n.data===null)return!1;let r=n.data;if(Object.keys(n.data).some(i=>i!=="entity_id"&&i!=="variables"))return!1;let o=r.entity_id,a=typeof t=="string"&&t!==""&&o===t;return o!==G.start_script&&o!==G.cancel_script&&!a?!1:r.variables===void 0?!0:typeof r.variables!="object"||r.variables===null||a?!1:Object.keys(r.variables).every(i=>i==="kind"||i==="expiry_min"||i==="until_local"||i==="expected_revision")}var Sr=["latch","recovery_banner","recovery_status","f4_state","deadman_armed","alert_active","planned_stop_owed","baseline_tick_overdue","lease_active","lease_status","lease_holding","operator_needed","stop_needs_owner","stop_state","commanded_current","ends_at","import_ceiling","last_reason","free_power_active","dump_active","readiness","readiness_blockers","start_inhibit","plan_export_hold","automation_enabled","nightly_last_result","auto_status","auto_inputs","request_current","mode","target_effective","target_configured","target_basis","window_start","window_end","intent_status","intent_target","intent_latest_finish","battery_soc","battery_power","battery_current","grid_power","house_power","telemetry_online","telemetry_updated","time_trusted","import_trusted","inverter_link_ok","import_ceiling_helper"],Er=e=>typeof e=="string"&&/^[a-z][a-z0-9_]*$/.test(e);function Hl(e){if(!Er(e))throw new RangeError("the device slug must be lower case words joined by underscores");return Object.freeze({latch:"binary_sensor.ecco_recovery_latch",recovery_banner:"sensor.ecco_recovery_banner",recovery_status:`sensor.${e}_ecco_recovery_status`,f4_state:`sensor.${e}_ecco_f4_state`,deadman_armed:`binary_sensor.${e}_ecco_deadman_armed`,alert_active:"binary_sensor.ecco_alert_active",planned_stop_owed:`binary_sensor.${e}_ecco_planned_stop_owed`,baseline_tick_overdue:`binary_sensor.${e}_ecco_baseline_tick_overdue`,lease_active:`binary_sensor.${e}_gentle_charge_active`,lease_status:`sensor.${e}_gentle_charge_status`,lease_holding:`binary_sensor.${e}_gentle_charge_holding`,operator_needed:`binary_sensor.${e}_gentle_charge_operator_needed`,stop_needs_owner:`binary_sensor.${e}_gentle_charge_stop_needs_owner`,stop_state:`sensor.${e}_ecco_gentle_stop_state`,commanded_current:`sensor.${e}_gentle_charge_commanded_current`,ends_at:`sensor.${e}_gentle_charge_ends_at`,import_ceiling:`sensor.${e}_gentle_charge_import_ceiling_in_force`,last_reason:`sensor.${e}_gentle_charge_last_reason`,free_power_active:`binary_sensor.${e}_free_power_active`,dump_active:`binary_sensor.${e}_dump_to_grid_active`,readiness:"sensor.ecco_readiness_gentle",readiness_blockers:"sensor.ecco_readiness_gentle_blockers",start_inhibit:`sensor.${e}_ecco_start_inhibit`,plan_export_hold:"sensor.ecco_plan_export_hold",automation_enabled:"input_boolean.ecco_gentle_automation_enabled",nightly_last_result:"input_text.ecco_nightly_last_result",auto_status:F.status,auto_inputs:"sensor.ecco_gentle_auto_inputs",request_current:"sensor.ecco_gentle_request_current",mode:F.mode,target_effective:"sensor.ecco_gentle_effective_target_soc",target_configured:"sensor.ecco_gentle_configured_target_soc",target_basis:"sensor.ecco_gentle_target_basis",window_start:"sensor.ecco_gentle_window_start",window_end:"sensor.ecco_gentle_window_end",intent_status:"sensor.ecco_intent_tonight_status",intent_target:"sensor.ecco_intent_tonight_target_soc",intent_latest_finish:"sensor.ecco_intent_tonight_latest_finish",battery_soc:"sensor.ecco_battery_soc",battery_power:"sensor.ecco_battery_power",battery_current:"sensor.ecco_battery_current",grid_power:"sensor.ecco_grid_power",house_power:"sensor.ecco_house_power",telemetry_online:`binary_sensor.${e}_telemetry_online`,telemetry_updated:`sensor.${e}_last_telemetry_update`,time_trusted:"binary_sensor.ecco_time_trusted_for_ha_schedules",import_trusted:`binary_sensor.${e}_ecco_import_data_trusted`,inverter_link_ok:`binary_sensor.${e}_ecco_inverter_link_ok`,import_ceiling_helper:"input_number.ecco_gentle_import_ceiling"})}var Vl=/^[a-z_]+\.[a-z0-9_]+$/,gn=e=>typeof e=="string"&&Vl.test(e);function mn(e,t){let n={...Hl(e)};if(t)for(let r of Sr){let o=t[r];gn(o)&&(n[r]=o)}return Object.freeze(n)}function Ya(e){return{recovery_latch:e.latch,recovery_banner:e.recovery_banner,recovery_status:e.recovery_status,f4_state:e.f4_state,deadman_armed:e.deadman_armed,gentle_active:e.lease_active,free_power_active:e.free_power_active,dump_active:e.dump_active,readiness:e.readiness,readiness_blockers:e.readiness_blockers,target_soc:e.target_effective,target_basis:e.target_basis,window_start:e.window_start,window_end:e.window_end,auto_status:e.auto_status,start_inhibit:e.start_inhibit,alert_active:e.alert_active,plan_export_hold:e.plan_export_hold,intent_status:e.intent_status,intent_target:e.intent_target,planned_stop_owed:e.planned_stop_owed,baseline_tick_overdue:e.baseline_tick_overdue}}var qa=["tonight","gentle","master","settings","full"],Gl=["scene","dock","flat"],zl=/^\/[A-Za-z0-9/_-]*$/,Qe=e=>typeof e=="object"&&e!==null&&!Array.isArray(e);function Xa(e,t,n=0){let r=[];for(let[o,a]of Object.entries(t))Qe(a)?n>=1?r.push(`${e}.${o} is nested too deeply.`):r.push(...Xa(`${e}.${o}`,a,n+1)):gn(a)||r.push(`${e}.${o} must be an entity id.`);return r}function Ja(e){let t=[];if(!Qe(e))return{ok:!1,errors:["The card needs a configuration."],config:null};let n=e.view===void 0?"gentle":e.view;qa.includes(n)||t.push(`view must be one of ${qa.join(", ")}.`);let r=e.surface===void 0?"flat":e.surface;Gl.includes(r)||t.push("surface must be scene, dock or flat.");let o=e.theme===void 0?e.ecco_theme===void 0?"auto":e.ecco_theme:e.theme;o!=="auto"&&o!=="light"&&o!=="dark"&&t.push("theme must be auto, light or dark.");let a=e.perf===void 0?"auto":e.perf;a!=="auto"&&a!=="low"&&a!=="full"&&t.push("perf must be auto, low or full.");let i=e.motion===void 0?"auto":e.motion;i!=="auto"&&i!=="off"&&t.push("motion must be auto or off.");let s=e.wall===void 0||e.wall==="auto"?"auto":e.wall;s!=="auto"&&typeof s!="boolean"&&t.push("wall must be true, false or auto.");let c=e.gauge===void 0?"dock":e.gauge;c!=="dock"&&c!=="scene"&&t.push("gauge must be dock or scene.");let l=e.plan===void 0?{}:e.plan;Qe(l)||t.push("plan must be a mapping.");let d=Qe(l)?l.entity_prefix:void 0,u=e.device!==void 0?e.device:d;Er(u)?e.device!==void 0&&d!==void 0&&d!==u&&t.push("device and plan: entity_prefix must be the same name."):t.push("The card needs the dongle's device name: device, or plan: entity_prefix.");let h={},g=e.gentle;if(g!==void 0)if(!Qe(g))t.push("gentle must be a mapping.");else for(let[T,C]of Object.entries(g))Sr.includes(T)?gn(C)?h[T]=C:t.push(`gentle.${T} must be an entity id.`):t.push(`gentle.${T} is not a known key.`);let w=T=>{let C=e[T];return C==null?null:typeof C!="string"||!zl.test(C)?(t.push(`${T} must be a path inside Home Assistant such as /ecco-settings.`),null):C},E={};for(let T of["free_power","schedule","sources"]){let C=e[T];if(C===void 0)continue;if(!Qe(C)){t.push(`${T} must be a mapping of entity ids.`);continue}let _=Xa(T,C);_.length?t.push(..._):E[T]=C}let b=e.phone_fold;b!==void 0&&typeof b!="boolean"&&t.push("phone_fold must be true or false.");let x=w("gentle_path"),P=w("settings_path"),M=e.time_zone;return M!==void 0&&typeof M!="string"&&t.push("time_zone must be a name such as Europe/London."),t.length?{ok:!1,errors:t,config:null}:{ok:!0,errors:[],config:{type:typeof e.type=="string"?e.type:"custom:ecco-charging-card",view:n,surface:r,theme:o,perf:a,motion:i,wall:s,gauge:c,device:u,plan:Qe(l)?{...l,entity_prefix:u}:{entity_prefix:u},gentle:h,gentle_path:x,settings_path:P,...b===!0?{phone_fold:!0}:{},...E.free_power?{free_power:E.free_power}:{},...E.schedule?{schedule:E.schedule}:{},...E.sources?{sources:E.sources}:{},time_zone:typeof M=="string"?M:null,grid_options:{columns:"full",rows:"auto"}}}}var Mr=e=>e&&e.charAt(0).toUpperCase()+e.slice(1),p={cardName:"ECCO Charging",config:{title:"ECCO Charging: the card is not set up correctly.",notConfigured:"Not configured.",waiting:"Waiting for Home Assistant.",zone:"Home Assistant's time zone is not known, so times are not shown.",pickerDescription:"The master Charging card and the Gentle Charging interface: progress, actual power, target, expected finish, the charging window and why."},eyebrowGentle:"Gentle Charging",eyebrowTonight:"Tonight's charge",eyebrowCharging:"Charging",kind:{measured:"Measured",estimate:"Estimate",setting:"Setting",reported:"Reported"},advicePill:"Advice only",pill:{planned:"Planned",planned_not_ready:"Not ready",charging:"Charging",charging_no_charge:"No charge",reduced:"Reduced",held:"Held",ending:"Ending",stopping:"Stopping",target_reached:"Target reached",window_over:"Window over",skipped:"Skipped",held_off:"Held off",stopped:"Stopped",fault:"Needs you",off:"Off",no_plan:"No plan",unknown:"Unknown",needs_look:"Needs a look"},figure:{power:"Actual power",finish:"Expected finish",target:"Target"},powerSub:{charging:"into the battery",none:"No charge measured",notReporting:"Not reporting",notStarted:"Not charging yet"},finishSub:{estimate:"not guaranteed",notStarted:"No forecast until the charge starts",noForecast:"No forecast: an input cannot be read.",noCurrent:"No forecast: the current ECCO will ask for is not known.",done:"Target reached",over:"The window is over",nothing:"Nothing left to add",notInTime:"Not in time",noChargeMeasured:"No forecast: no charge is measured",held:"No forecast while held",notCharging:"Not charging"},targetSub:{none:"No target set",zero:"This slot charges nothing (target 0 %)",configured:"your configured target",table:"your configured target (from the inverter table)",manual:"your manual target"},notAvailable:"Not available",dashes:"--",cost:{label:"Cost of tonight",value:"Not available",sub:"No verified tariff"},window:{none:"No charging window is set.",slotsUnreadable:"The inverter's time slots cannot be read, so tonight's window is not shown."},rail:{now:"now",est:"est.",finishBy:"finish by",aim:"aim",over:"Window over"},meter:{label:"House import now",notTrusted:"Meter not trusted",notTrustedWhy:"The house import reading is not trusted right now.",notReporting:"The house import reading is not available.",setByYou:"set by you",note:"The limit is never raised. If the house needs the power, ECCO lowers its own charging first."},why:{title:"Why",unavailable:"The Gentle charge status is not available.",onGeek:"The full status sentence is on the Geek dashboard.",assumptionsTitle:"How this is worked out",fullNote:"The battery may take longer near full.",unknownReason:"ECCO Intelligence gave a reason this card does not know."},whyFold:{title:"Why this charge",hint:"The reason, how it is worked out and the cost",held:"Kept open: the charge is held, reduced or needs a look."},controls:{changeTarget:"Change target",changeTargetInSettings:"Change target in Settings",setInSettings:"Set the target in Settings and Scheduling.",manualSheetNote:"These are your manual settings. They are used only when the inverter table has no charging slot.",manualTarget:"Target battery level (%)",manualFinish:"Finish by (HH:MM)",editsWords:"This edits your manual target and manual finish time, not the inverter table.",save:"Save",cancelEdit:"Cancel",invalidTarget:"The target must be a whole number from 0 to 100.",invalidFinish:"The finish time must be a time such as 05:30.",skip:"Skip tonight",skipIsOn:"Skip tonight is on. Cancel",skipNote:"Skip tonight holds back ECCO's Gentle charge for tonight. It does not change the inverter's own cheap-rate charging.",skipUnavailable:"Skip tonight is not available:",stopPointer:"Stop it with STOP GRID CHARGING at the top of the page.",settingsNote:"Target and finish time are settings; changing them never starts a charge.",openGentle:"Open Gentle Charging",navigating:"Opening"},safety:{stopPointerStopped:"STOP GRID CHARGING stays at the top of the page if grid charging is still running.",refusalHead:"Why a start was refused"},settings:{title:"Gentle Charging settings",mode:"Mode",modeAuto:"Auto",modeManual:"Manual",modeHint:"Auto: ECCO chooses the current. Manual: you choose it.",modeUnreadable:"The mode cannot be read, so ECCO treats it as Manual.",current:"Current",currentAuto:"chosen by ECCO (read only)",currentWaiting:"waiting for measurements",currentNotSet:"not set",currentRange:"5 A to 185 A, in steps of 5 A.",target:"Target battery level",targetHint:"0 % to 100 % (0 means not set).",finish:"Finish by",finishHint:"A time of day such as 05:30.",rule:"ECCO picks the charging current and the dongle enforces the limits. Your target and window decide when it starts and where it stops.",neverStarts:"These settings never start a charge.",status:"Status"},master:{title:"Charging",summaryLead:"Tonight",ready:"Ready.",notReady:"Not ready.",readyAttended:"Ready, but only when you start it.",readinessUnknown:"Readiness cannot be read.",freePowerSlot:"Free Power",pillReady:"Ready",pillRunning:"Running",pillHeld:"Held",pillNeedsYou:"Needs you",idle:"No charging session is running.",freePowerRunning:"Free Power is running.",dumpRunning:"Dump to Grid is running.",open:"Open",close:"Close"},unknownGeneric:"Gentle Charging cannot be read. Nothing new will start; charging already running is watched by the dongle.",unknownDetail:"Progress, power and finish time: not available (never shown as 0).",statusFallback:"Gentle charging status cannot be read. Nothing new will start.",detailsGeek:"Details: Geek dashboard.",recoveryPointer:"Open Geek dashboard, Recovery."},Qa=Object.freeze({AUTOMATION_DISABLED:"Gentle automation is switched off",RECOVERY_LATCH:"a recovery is waiting to be cleared",DONGLE_UNAVAILABLE:"the dongle is not reporting",FIRMWARE_NOT_R1:"the dongle firmware is not the expected release",SUPERVISION_UNSTABLE:"the Home Assistant link has not been steady for 10 minutes",URM_NOT_READY:"recovery is not ready",PROFILE_NOT_VALID:"the saved profile is not valid",LIVE_NOT_MATCH:"the inverter does not match the saved profile",IMPORT_DATA_UNTRUSTED:"the grid measurement is not trusted",OVERRIDE_ACTIVE:"an override (Hold battery, Skip tonight or Prepare for power cut) is on",PLAN_INVALID:"the plan is not valid",NO_HEADROOM:"there is not enough import headroom",LEGACY_NOT_RETIRED:"an older writer is not yet confirmed retired",OWNER_NOT_PRESENT:"no commissioning session is open",UNATTENDED_NOT_ALLOWED:"unattended charging is not allowed yet",ALERT_DRILL_STALE:"the alert drill is more than 30 days old",OUTSIDE_WINDOW:"it is outside the charging window"}),Za="a start condition is not met",uh=Object.freeze({RECOVERY_LATCH:"A recovery is waiting to be cleared, so no charge will start.",SKIP_TONIGHT:"Skip tonight is on: no charge will start tonight.",HOLD_BATTERY:"Hold battery is on: ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",PREPARE_POWER_CUT:"Prepare for power cut is on: ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup.",PROFILE_NOT_VALID:"The saved profile is not valid, so charging will not start.",PROFILE_MISMATCH:"The inverter no longer matches the saved profile, so charging will not start.",SUPERVISION_NOT_STABLE:"The Home Assistant link is not steady yet, so charging will not start.",CT_UNTRUSTED:"The grid measurement is not trusted, so charging will not start.",OTHER_LEASE:"Another ECCO operation is running, so a new one will not start.",DEADMAN_SUSPECT:"Home Assistant has been quiet for a while, so a new charge will not start."}),ei=Object.freeze({RECOVERY_LATCH:"a recovery is waiting to be cleared",PROFILE_NOT_VALID:"the saved profile is not valid",PROFILE_MISMATCH:"the inverter no longer matches the saved profile",SUPERVISION_NOT_STABLE:"the Home Assistant link is not steady yet",CT_UNTRUSTED:"the grid measurement is not trusted",OTHER_LEASE:"another ECCO operation is running",DEADMAN_SUSPECT:"Home Assistant has been quiet for a while"});var Ar=["SKIP_TONIGHT","HOLD_BATTERY","PREPARE_POWER_CUT"],ti=Object.freeze({HOLD_BATTERY:"ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",PREPARE_POWER_CUT:"ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup.",SKIP_TONIGHT:"No charge will start tonight."}),ni=Object.freeze({SKIP_TONIGHT:"Skip tonight",HOLD_BATTERY:"Hold battery",PREPARE_POWER_CUT:"Prepare for power cut"}),bn=Object.freeze({CONFIGURED:"your configured target",INTENT_ACCEPTED:"Intelligence's target, accepted",INTENT_CLAMPED:"Intelligence's target, limited by your bounds",INTENT_INVALID_FALLBACK:"Intelligence advice was not usable, so your configured target",UNAVAILABLE:"no target available"}),ri=Object.freeze({R_START_RECOVERY_REQUIRED:"Not started: a recovery is open. Clear it on the Geek dashboard first.",R_START_SKIP_TONIGHT:"Not started: Skip tonight is on.",R_START_OVERRIDE_ACTIVE:"Not started: Hold battery or Prepare for power cut is on.",R_START_PROFILE_NOT_VALID:"Not started: there is no valid saved profile. Review and save it on the Geek dashboard.",R_START_PROFILE_MISMATCH:"Not started: the inverter no longer matches the saved profile (Gentle only).",R_START_SUPERVISION_NOT_STABLE:"Not started: the Home Assistant link is not steady yet.",R_START_CT_UNTRUSTED:"Not started: the grid measurement is not trusted.",R_START_NO_HEADROOM:"Not started: there is not enough spare grid import room right now.",R_START_OTHER_LATCH:"Not started: another operation is waiting to be put back.",R_DUMP_START_CLOCK_MARGIN:"Not started: a cheap-rate charging slot starts within 5 minutes.",R_RAISE_NO_HEADROOM:"Held: not enough spare import room to raise the current safely. Nothing was changed.",R_F4_LATCHED:"Not changed: a recovery is open."}),oi="Not started: refused, retry later. Tell the owner if it persists.",ai=Object.freeze({DEMAND:"what the house is expected to use overnight",RESERVE:"your reserve plus a margin",DESIRED_MORNING_SOC:"the battery level you want in the morning",MAX_SOC:"the most the battery can hold",CHARGE_WINDOW:"how much the charging window can add",NO_DEMAND_EVIDENCE:"not having enough evidence yet of what the house uses overnight"}),ii=Object.freeze({TARGET:"the target covers what the house is expected to use",SHORTFALL:"even a full charge may not cover the whole period",CHARGE_WINDOW_LIMIT:"the window cannot reach the target at the charging power allowed",CONSERVATIVE_DEMAND_DEFAULT:"overnight use is still a cautious default, not learned yet",RETAIN_BATTERY:"there is not enough evidence to charge to less than full",PV_CREDIT_IGNORED:"a solar credit was not used",SOC_NOT_FRESH:"the battery level reading is old",WINDOW_NOT_OPEN:"the window has not opened yet",CHANGED:"the target moved since the last advice"}),S={plannedHeadline:(e,t)=>`Tonight: charge to ${e} % by ${t}.`,tonightCharging:e=>`Charging to ${e} %`,tonightPlanned:(e,t)=>`Charge to ${e} % by ${t}`,plannedAttendedHeadline:"Ready, but ECCO will not start it by itself.",plannedDetail:(e,t,n)=>[e?`Window ${e}.`:"",`Target: ${t}.`,n??""].filter(Boolean).join(" "),plannedAttendedDetail:(e,t,n)=>`Tonight: charge to ${e} % by ${t}${n?` (window ${n})`:""}. Unattended charging is not switched on.`,windowText:(e,t)=>`${e} to ${t}`,manualFinish:e=>`Finish by ${e}`,aboutCurrentAuto:e=>`About ${e} A, chosen by ECCO (Auto).`,aboutCurrentManual:e=>`About ${e} A, set by you (Manual).`,notReadyHeadline:"Not ready for tonight.",notReadyDetail:e=>{let t=e[0];if(!t)return"Tonight's charge will not start until this is fixed.";let n=e[1],r=e.length-2;return`${n?`${Mr(t)}; ${n}${r>0?` (${r} more)`:""}`:Mr(t)}. Tonight's charge will not start until this is fixed.`},chargingHeadline:(e,t)=>e!==null&&t!==null?`Charging: ${e} % of ${t} %.`:t!==null?`Charging towards ${t} %.`:"Charging.",chargingDetailFallback:(e,t)=>e!==null?`Charging at ${e} A${t?` (${t})`:""}.`:"Charging.",noChargeHeadline:"Gentle is open, but no charge is measured.",noChargeDetail:e=>`${e?`The battery shows ${e}.`:"The battery power cannot be read."} It may be full, the import limit may be at its floor, or the reading is old.`,reducedHeadline:e=>e!==null?`Reduced to ${e} A because the house is using more power.`:"Reduced because the house is using more power.",reducedDetail:"ECCO only ever lowers its own charging when the house needs power. It can go back up when the load drops.",heldHeadline:e=>`Held. ECCO will not raise the current until ${e}.`,heldDetail:"Charging continues at the current it has, or stops, as the dongle decides.",heldUntil:{recovery:"recovery is cleared",link:"the Home Assistant link is steady again",override:"the override ends",generic:"the hold ends"},endingHeadline:"Putting the inverter settings back.",endingDetailFallback:"ECCO is putting the inverter settings back the way they were.",stoppingHeadline:"Stopping grid charging. Confirming it has stopped.",stoppingDetail:"The strip shows the result.",reachedHeadline:e=>`Target reached (${e} %).`,reachedDetail:"Grid charging stopped as planned. ECCO puts the cheap-rate charge back on after the window ends.",overHeadline:(e,t)=>`The charging window ended at ${e}.${t!==null?` Battery ${t} %.`:" Battery level not available."}`,skippedHeadline:"Tonight's charge is skipped (Skip tonight is on).",skippedDetail:"Cancel Skip tonight to charge tonight.",heldOffHeadline:e=>`Tonight's charge will not start: ${e} is on.`,heldOffTail:"Cancel it on the Controls card.",stoppedHeadline:e=>`ECCO stopped grid charging (${e}).`,stoppedDetail:"Check the inverter display: Grid ticks should be off. Do not change settings. Nothing new will start until recovery is cleared (Geek dashboard, Recovery).",stoppedWhy:{open:"a recovery is open",unreadable:"the recovery state cannot be read"},latchUnreadableDetail:"ECCO cannot read its recovery state, so it treats ECCO as stopped until it can. Nothing new will start. Charging already running is watched by the dongle.",faultHeadline:"Grid charging may NOT have stopped. At the inverter display untick Grid on every slot now.",faultDetail:{unconfirmed:"The stop could not be confirmed. ECCO is retrying every 15 seconds.",needsOwner:"ECCO could not confirm that grid charging stopped. Nothing new will start.",untrusted:"The grid measurement is not trusted while ECCO is charging. ECCO has lowered the current and stops grid charging within 30 seconds. Change nothing.",inverterLink:"The dongle cannot talk to the inverter, so it cannot stop grid charging. At the display untick Grid on every slot."},tickOverdue:"A cheap-rate charge tick was left off after a planned stop and has not been put back. Tomorrow's cheap charge will not run.",offHeadline:"Gentle Charging is off.",offDetail:"ECCO will not start a charge by itself. (Switch it on: Geek dashboard, Readiness.)",noPlanHeadline:"No charge is planned: no target or finish time is set.",noPlanDetail:"Set the target in Settings and Scheduling.",zeroTargetDetail:"This slot charges nothing (target 0 %). Set the target in Settings and Scheduling.",unknownHeadline:p.unknownGeneric,unknownDetail:p.unknownDetail,floorNote:e=>e},I={chipCurrent:(e,t)=>`${e} A, ${t?"chosen by ECCO":"set by you"}`,chipCurrentNext:(e,t)=>`will ask for ${e} A, ${t?"chosen by ECCO":"set by you"}`,chipCurrentNone:"-- A, waiting for measurements",chipPoints:(e,t)=>`${e} points to go${t?`, about ${t} kWh`:""}`,chipWindow:(e,t)=>`Window ${e} to ${t}`,chipOpens:e=>`Opens in ${e}`,chipAdvice:e=>`Advice only: Intelligence suggests ${e} %`,predicted:e=>`Predicted ${e} %`,pointsToGo:e=>`${e} points to go`,reachSub:(e,t,n)=>`At this rate about ${e} % by ${t}, not ${n} %.`,finishTilde:e=>`~${e}`,finishLine:e=>`Finish by ${e}`,railNow:e=>`now ${e}`,railEst:e=>`${e} est.`,railFinishBy:e=>`finish by ${e}`,railAim:e=>`aim ${e}`,railOpens:e=>`Opens in ${e}`,meterValue:(e,t)=>`${e} kW of the ${t} kW limit`,meterValueW:(e,t)=>`${e} W of the ${t} kW limit`,meterNotes:e=>e?p.meter.setByYou:"",tonightSummary:(e,t,n,r,o)=>{let a=[];return a.push(e?`Tonight ${e}`:"Tonight: no window set"),t!==null&&(a[0]=`${a[0]}, to ${t} %`),n!==null&&(a[0]=`${a[0]}, about ${n} A${r?`, ${r}`:""}`),`${a[0]}. ${o}`},goalAria:(e,t,n)=>`Battery level ${e??"not available"}, target ${t??"not set"}${n?`, predicted ${n}`:""}`,gaugeCaptionNone:"Level not available",assumptions:(e,t)=>`${e} W per amp and ${t.toFixed(2)} efficiency are assumed constants, not measured at every current.`,askingLimited:e=>`ECCO is asking for ${e} A, limited by the house import limit.`,askingGentlest:e=>`ECCO is asking for ${e} A, the gentlest allowed current.`,askingLowest:(e,t)=>`ECCO is asking for ${e} A, the lowest current that still finishes by ${t}.`,windowAim:(e,t)=>`The window is ${e}; ECCO aims to finish by ${t}.`,houseAllowance:e=>`It allows for the house using about ${e} kW (the larger of now and the last 15 minutes).`,intelLimited:e=>`Intelligence's advice is limited by ${e}.`,intelClause:e=>Mr(e)+"."};var hh=Object.freeze({PROPOSED:{kind:"PROPOSED",label:"Proposed",icon:"mdi:lightbulb-outline",meaning:"Proposed: shown for review, not armed and not applied."},ARMED:{kind:"ARMED",label:"Armed",icon:"mdi:shield-check-outline",meaning:"Armed: scheduled and waiting to start, not yet running."},EXECUTING:{kind:"EXECUTING",label:"Executing",icon:"mdi:progress-clock",meaning:"Executing: a session is running now and no read-back has confirmed this value yet."},APPLIED_VERIFIED:{kind:"APPLIED_VERIFIED",label:"Applied and verified",icon:"mdi:check-circle-outline",meaning:"Applied and verified: a read-back from the system equals this value."},MISMATCH:{kind:"MISMATCH",label:"Mismatch",icon:"mdi:alert-circle-outline",meaning:"Mismatch: what the system reports differs from the intended value."},UNKNOWN:{kind:"UNKNOWN",label:"Unknown",icon:"mdi:help-circle-outline",meaning:"Unknown: this cannot be read, so no value is shown."}});function si(e,t){return"The battery is at "+Math.round(e)+" percent, below the "+Math.round(t)+" percent reserve. Nothing is charging. Use Charge Battery if you want it filled."}function ci(e,t){return e.endMin!==null&&e.endText!==null&&t!==null&&e.endMin>t?"Held by Home Assistant until "+e.endText+" (ends in "+Je(e.endMin-t)+")":"Held by Home Assistant (a record cannot be read here)"}var Bl=["NOT_ACTIVE","REVISION_CONFLICT","REVISION_UNREADABLE","UNKNOWN_KIND"],Kl=" Home Assistant keeps the hold, and any raised reserve, until a cancel is confirmed.";function jl(e,t,n,r,o,a){if(!n)return null;let i=n.revision;if(i!==null&&r!==null&&r>i+1)return null;let s=i!==null&&r!==null&&r>i,c=o!==n.answer,l=o==="CANCELLED "+e+".",d=o!==null&&Bl.some(E=>o.startsWith("REFUSED "+E+" "));if(c&&!l&&!d)return null;if(!s&&!c)return{outcome:"pending",text:"Cancel sent for "+t+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(a===void 0)return{outcome:"pending",text:"Cancel sent for "+t+". The records cannot be read back because the current time is not known."};let u=a.read==="cleared",h=a.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(u&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+t+": "+h+(r!==null?" (plan revision "+r+")":"")+"."};if(u&&d)return{outcome:"confirmed",text:"Nothing to cancel for "+t+": "+(a.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(u)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+t+": "+h+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let g=a.read==="active"?"a record still holds it until "+(a.endText??"an unknown time"):"a record cannot be read here",w=d&&!s?"Home Assistant did not carry it out. Its answer was: "+o+" "+g.charAt(0).toUpperCase()+g.slice(1):g;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+t+": "+w+"."+Kl}}var zt={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function Yl(e,t){let n=u=>e[u]!==void 0,r=n(G.start_script),o=n(G.cancel_script),a=n(Q.confirmed),i=n(zt.effective_reserve),s=n(zt.export_hold),c=typeof t=="string"&&t!==""?t:null,l=c===null?"not_configured":n(c)?"installed":"missing",d=[];return r||d.push(G.start_script),o||d.push(G.cancel_script),a||d.push(Q.confirmed),i||d.push(zt.effective_reserve),s||d.push(zt.export_hold),l==="missing"&&c!==null&&d.push(c),{startScript:r,cancelScript:o,confirmationSwitch:a,effectiveReserve:i,exportHold:s,guardedDump:l,missing:d}}var ql="Overrides ready.",Xl="Overrides only partly ready.",Jl="Turn on the confirmation switch: override limits reviewed and confirmed.";function Ql(e,t,n,r){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+G.start_script+", "+G.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?G.cancel_script:G.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(t===!1)return{kind:"needs_confirmation",text:Jl};if(t===null)return{kind:"confirmation_unreadable",text:"The confirmation switch (override limits reviewed and confirmed) cannot be read, so no override can be started."};if(!n.ok)return{kind:"limits_unusable",text:"The override limits are not usable: "+(n.reasons&&n.reasons[0]||"see the limits below.")};if(r!==null)return{kind:"revision_unreadable",text:r.replace(/\.$/,"")+", so no override can be started."};let o=[];return e.effectiveReserve||o.push("the effective-reserve sensor"),e.exportHold||o.push("the export-hold sensor"),e.guardedDump==="missing"&&o.push("the guarded Dump to Grid start script"),o.length?{kind:"ready_with_gaps",text:Xl+" Not found: "+o.join(", ")+"."}:{kind:"ready",text:ql}}function Zl(e){let t=zt.effective_reserve;if(e[t]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(R(e,t)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let n=A(e,t);return n===null||n<ht||n>gt?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+ht+" to "+gt}:{known:!0,value:n,reason:""}}function ed(e,t,n,r,o=null){let a=e!==null&&n!==null?n>Math.ceil(e):null,i=o!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:t,targetPct:n,targetReason:r,planPct:o!==null&&o.known?o.value:null,planReason:o!==null&&!o.known?o.reason:"",nowText:e!==null?i+" "+e+" %":i+" unknown ("+t+")",targetText:n!==null?"Power cut target "+n+" %":"Power cut target unknown ("+r+")",planText:o===null?null:o.known?"Plan reserve now "+o.value+" %":"Plan reserve now unknown ("+o.reason+")",canRaise:a}}function li(e){let t=e.snap.helpers;if(!t)return null;let n=Math.floor(e.nowMs/6e4),r=t.revision.known?t.revision.value:null,o=[G.start_script,G.cancel_script].filter(b=>e.states[b]===void 0),a=e.snap.fields.find(b=>b.path==="reserve.backupPct"),i=a&&a.known?a.value:null,s=t.startPolicy.ok?t.startPolicy.config:null,c=Yl(e.states,e.guardedStart),l=Ql(c,t.confirmed,t.startPolicy.ok?{ok:!0}:{ok:!1,reasons:t.startPolicy.reasons},t.revision.known?null:t.revision.reason),d=e.snap.currentReserve,u=Zl(e.states),h=t.active.length>0||t.held.length>0||u.known&&(i===null||u.value!==i),g=ed(i,d?d.reason:"The backup reserve cannot be read.",s?s.cutReservePct:null,"the override limits are not usable",h?u:null),w=R(e.states,G.last_result);return{kinds:Xe.map(b=>{let x=t.active.find(k=>k.override.kind===b)??null,P=[],M=null;if(!s)M=t.startPolicy.ok?null:t.startPolicy.reasons[0]??"The override limits are not usable.";else{let k=Aa(b,s,e.clock),O=k.length?k[0]:null,L=Ta(b,n,O?O.expiryMin:null,t.startPolicy,{clock:e.clock,currentReservePct:i});if(!L.ok&&(L.code==="RESERVE_UNKNOWN"||L.code==="RESERVE_BELOW_CURRENT"))M=L.error;else if(b==="prepare_power_cut"&&g.canRaise===!1){let N=g.nowPct,B=Math.ceil(N);M="The power cut target ("+g.targetPct+" %) is not above the reserve now ("+N+" %"+(B===N?"":", which the plan uses as "+B+" %")+"), so it cannot raise the reserve."}else k.length===0?M="No length fits the owner's limits.":P=k.map(N=>({id:N.id,label:N.label,isDefault:N.isDefault,call:N.untilMin!==null?kr(b,{untilLocal:!0},r):kr(b,{expiryMin:N.expiryMin},r)}))}let T=t.held.find(k=>k.kind===b)??null,C=x||null,_=b==="prepare_power_cut"&&C&&typeof C.override.reservePct=="number"&&t.socPct!==null&&t.socPct<C.override.reservePct?si(t.socPct,C.override.reservePct):null;return{kind:b,label:ft[b],active:x!==null,activeText:x?"Active until "+x.expiresText+" (ends in "+Je(x.remainingMin)+")":T?ci(T,n):null,held:T!==null,note:(x?x.note:T?T.note:"")||null,readback:jl(b,ft[b],e.cancels?.[b],r,w,t.records.find(k=>k.kind===b)),choices:P,blockedReason:M,cancel:x||T?Ba(b,r):null,belowReserve:_,reserve:b==="prepare_power_cut"?g:null}}),install:c,readiness:l,lastResult:w,missingScripts:o}}function di(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;let r=(l=>((Math.floor(l/6e4)-t(l))%1440+1440)%1440)(e),o=t(e),a=o-t(e+864e5);if(a===0)return{nowWallMin:r,day:{changeAtMin:0,deltaMin:0}};if(a!==60&&a!==-60)return null;let i=e,s=e+864e5;for(;s-i>6e4;){let l=Math.floor((i+s)/2);t(l)===o?i=l:s=l}let c=((Math.floor(s/6e4)-o)%1440+1440)%1440;return{nowWallMin:r,day:{changeAtMin:c,deltaMin:a}}}var ui=new Map;function fi(e){let t=ui.get(e);return t||(t=new Intl.DateTimeFormat("en-GB",{timeZone:e,hourCycle:"h23",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",weekday:"short"}),ui.set(e,t)),t}function Rr(e,t){let n={};for(let r of fi(t).formatToParts(new Date(e)))n[r.type]=r.value;return{y:+(n.year??0),mo:+(n.month??0),d:+(n.day??0),h:+(n.hour??0)%24,mi:+(n.minute??0),s:+(n.second??0),wd:n.weekday??""}}function hi(e){if(typeof e!="string"||e==="")return!1;try{return fi(e).format(0),!0}catch{return!1}}function Tr(e,t){let n=Rr(e,t);return Date.UTC(n.y,n.mo-1,n.d,n.h,n.mi,n.s)-Math.floor(e/1e3)*1e3}var gi=(e,t)=>0-Tr(e,t)/6e4;function mi(e,t,n,r,o,a,i){let s=Date.UTC(e,t-1,n,r,o,a),c=s-Tr(s,i),l=Tr(c,i);return s-l!==c&&(c=s-l),c}var td=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function nd(e,t){if(typeof e!="string")return null;let n=td.exec(e.trim());if(!n)return null;let[r,o,a,i,s,c]=n.slice(1).map(Number);if(o<1||o>12||a<1||a>31||i>23||s>59||c>59)return null;let l=mi(r,o,a,i,s,c,t);return Number.isFinite(l)?l:null}function Cr(e,t){return nd(e,t)??Bt(e)}var rd=/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})$/;function Bt(e){if(typeof e!="string")return null;let t=e.trim();if(!rd.test(t))return null;let n=Date.parse(t);return Number.isFinite(n)?n:null}var pi=e=>String(e).padStart(2,"0");function z(e,t){let n=Rr(e,t);return`${pi(n.h)}:${pi(n.mi)}`}function Or(e,t,n,r){let o=Rr(e,r),a=Date.UTC(o.y,o.mo-1,o.d+n+Math.floor(t/1440)),i=new Date(a),s=(t%1440+1440)%1440;return mi(i.getUTCFullYear(),i.getUTCMonth()+1,i.getUTCDate(),Math.floor(s/60),s%60,0,r)}function bi(e){if(!Number.isFinite(e))return e;let t=Math.floor(e),n=e-t;return n<.5?t:n>.5?t+1:t%2===0?t:t+1}function vi(e,t){return e==="manual"?{kind:"edit",label:p.controls.changeTarget,words:p.controls.editsWords,initialTarget:t?t.targetSoc:null,initialFinish:t?t.finishTime:null}:e==="tou"?{kind:"navigate",label:p.controls.changeTargetInSettings,words:p.controls.changeTargetInSettings,initialTarget:null,initialFinish:null}:{kind:"navigate",label:p.controls.setInSettings,words:p.controls.setInSettings,initialTarget:null,initialFinish:null}}function _i(e,t){let n=fn(e);if(!n)return{ok:!1,error:p.controls.invalidTarget};let r=hn(t);return r?{ok:!0,calls:[n,r]}:{ok:!1,error:p.controls.invalidFinish}}var wi=e=>Ua(e),od={offered:!1,mode:"hidden",label:p.controls.skip,call:null,reason:null},ad={not_installed:"the override scripts are not installed",partial:"the override scripts are only partly installed",needs_confirmation:"the override limits have not been confirmed yet",confirmation_unreadable:"the override confirmation cannot be read",limits_unusable:"the override limits are not usable",revision_unreadable:"the plan revision cannot be read"};function id(e){return{type:"ecco-charging-card",show_plan:!0,plan:e??{}}}function xi(e,t,n,r,o){if(e!=="planned"&&e!=="planned_not_ready"&&e!=="skipped")return od;let a=u=>({offered:!0,mode:"blocked",label:p.controls.skip,call:null,reason:`${p.controls.skipUnavailable} ${u}.`}),i=za(id(n),t,Math.floor(r/6e4));if(!i.helpers)return a("the plan helpers are not installed");let s=li({snap:i,states:t,nowMs:r,clock:di(r,u=>gi(u,o)),guardedStart:null});if(!s)return a("the plan helpers are not installed");let c=s.kinds.find(u=>u.kind==="skip_tonight");if(!c)return a("the override is not known");if((c.active||c.held)&&c.cancel)return{offered:!0,mode:"cancel",label:p.controls.skipIsOn,call:c.cancel,reason:null};if(e==="skipped")return a("it cannot be cancelled from here");let l=ad[s.readiness.kind];if(l)return a(l);if(c.choices.length===0)return a((c.blockedReason?"no length fits the owner's limits":"no length is offered").replace(/\.$/,""));let d=c.choices.find(u=>u.isDefault)??c.choices[0];return d?{offered:!0,mode:"start",label:p.controls.skip,call:d.call,reason:null}:a("no length is offered")}function sd(e){if(!ja(e,null)||Gt(e))return!1;let t=e,n=t.data.entity_id;if(n!==G.start_script&&n!==G.cancel_script)return!1;let r=t.data.variables;return r!==void 0&&r.kind==="skip_tonight"}var cd=[F.target_soc,F.finish_time];function yi(e,t){if(Gt(e)){let n=e.data.entity_id;return typeof n=="string"&&cd.includes(n)?!0:t.view==="settings"}return sd(e)?!0:t.view==="master"||t.view==="full"?!!t.slotPredicate&&t.slotPredicate(e)===!0:!1}var ki=e=>e!==null&&Number.isFinite(e)&&e>=5;function Nr(e,t,n){let r=e===!0&&ki(t)?t:n;return ki(r)?r:null}function Ei(e){let t=e.ai;if(!t)return{kind:"none",reason:"no_inputs"};if(t.done)return{kind:"none",reason:"target_reached"};if(t.over)return{kind:"none",reason:"window_over"};let n=Nr(e.leaseActive,e.commandedA,e.requestA);if(n===null)return{kind:"none",reason:"no_current"};let r=n*t.wpa*t.eff;if(!(t.whneed>0&&r>0))return{kind:"none",reason:"nothing_to_add"};let o=r*t.lendS/3600;if(o>=t.whneed){let i=e.nowMs+t.whneed/r*3600*1e3;return{kind:"on_track",etaMs:i,hm:z(i,e.tz),currentA:n,rateW:r}}return{kind:"short",reachPct:bi(Math.min(t.soc+o/t.whneed*(t.tgt-t.soc),t.tgt)),endHm:z(t.endS*1e3,e.tz),targetPct:t.tgt,currentA:n,rateW:r}}function ld(e){if(typeof e!="string")return null;let t=/on track to reach \d{1,3} ?% by (\d{2}:\d{2})\./.exec(e);return t?t[1]:null}var Si=e=>Number(e.slice(0,2))*60+Number(e.slice(3,5));function Mi(e,t){let n=ld(t);if(n===null)return{hm:e.hm,agrees:null};let r=Math.abs(Si(n)-Si(e.hm)),o=Math.min(r,1440-r);return o===0?{hm:e.hm,agrees:!0}:o===1?{hm:n,agrees:!0}:{hm:e.hm,agrees:!1}}var Ir=4,Pr=96,_n=14,Dr=e=>e<_n?"l":e>100-_n?"r":"c",vn=(e,t,n)=>e!==null&&t!==null&&Math.abs(e-t)<n,dd=e=>Math.round(e*10)/10;function Ai(e){let{startMs:t,endMs:n}=e;if(!(n>t))return null;let r=n-t,o=b=>dd(Ir+(b-t)/r*(Pr-Ir)),a=b=>b>=t&&b<=n,i=e.nowMs<t?"ahead":e.nowMs>=n?"over":"open",s=[o(t)],c=36e5,l=Math.ceil(t/c)*c;for(;l<n&&s.length<26;l+=c)l>t&&s.push(o(l));s.push(o(n));let d=i==="open"?o(e.nowMs):null,u=null,h=null;i==="open"&&d!==null&&(e.cannotFinish?h=Pr:e.etaMs!==null&&a(e.etaMs)&&(u=o(e.etaMs),h=u));let g=e.finishByMs!==null&&a(e.finishByMs)?o(e.finishByMs):null,w=null;u!==null&&(u<_n+2||u>100-_n-2?!vn(u,d,22)&&!vn(u,g,22)&&(w={anchor:Dr(u),side:"above"}):w={anchor:Dr(u),side:"below"});let E=g!==null&&!vn(g,d,24)&&!(w?.side==="above"&&vn(g,u,22))?"r":null;return{phase:i,a:Ir,b:Pr,n:d,p:h,est:u,d:g,ticks:s,startLabel:z(t,e.tz),endLabel:z(n,e.tz),nowLabel:d!==null?I.railNow(z(e.nowMs,e.tz)):null,estLabel:u!==null&&e.etaMs!==null?I.railEst(e.etaHm??z(e.etaMs,e.tz)):null,finishByLabel:g!==null&&e.finishByMs!==null?Math.abs(e.finishByMs-n)<6e4?I.railFinishBy(z(n,e.tz)):I.railAim(z(e.finishByMs,e.tz)):null,opensLabel:i==="ahead"&&e.opensIn?I.railOpens(e.opensIn):null,dim:i==="over",place:{now:d!==null?Dr(d):"c",est:w,finishBy:E}}}var ud=Object.freeze(["recovery_latch","recovery_banner","recovery_status","f4_state","f4_button","deadman_armed","gentle_active","free_power_active","dump_active","readiness","readiness_blockers","target_soc","target_basis","window_start","window_end","auto_status","start_inhibit","alert_active","plan_export_hold","intent_status","intent_target","planned_stop_owed","baseline_tick_overdue","grid_connected"]),Lh=Object.freeze(["recovery_latch","f4_button"]);var pd=Object.freeze(["unknown","unavailable"]);function _e(e,t=200){let n=String(e??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>t?`${n.slice(0,t-3)}...`:n}function fd(e,t,n){let r=e.entities&&e.entities[n]?e.entities[n]:null;if(!r)return{id:null,configured:!1,missing:!0,down:!0,state:null,attrs:{},on:!1};let o=t(r);if(!o||o.state===void 0||o.state===null)return{id:r,configured:!0,missing:!0,down:!0,state:null,attrs:{},on:!1};let a=String(o.state),i=pd.includes(a);return{id:r,configured:!0,missing:!1,down:i,state:a,attrs:o.attributes||{},on:!i&&a==="on"}}function hd(e){return!!e&&e.configured===!0&&e.missing!==!0&&e.state!=="unavailable"}var Lr=e=>String(e||"").split(/[,;]/).map(t=>t.trim()).filter(Boolean);function Ti(e){if(typeof e!="string"||!e)return null;let t=Date.parse(e);return Number.isFinite(t)?t:null}function $r(e,t){let n=new Intl.DateTimeFormat("en-GB",{timeZone:t,hour12:!1,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short"}),r={};for(let o of n.formatToParts(new Date(e)))r[o.type]=o.value;return{y:+r.year,mo:+r.month,d:+r.day,h:+r.hour%24,mi:+r.minute,wd:r.weekday}}var Ri=e=>Math.floor(Date.UTC(e.y,e.mo-1,e.d)/864e5),wn=e=>`${String(e.h).padStart(2,"0")}:${String(e.mi).padStart(2,"0")}`;function gd(e,t,n,r="UTC"){if(e===null||t===null)return null;let o=$r(e,r),a=$r(t,r),i=$r(n,r);if(n>=e&&n<t)return`now until ${wn(a)}`;if(t<=n)return`last window ended ${wn(a)}`;let s=Ri(o)-Ri(i),c;return s===0?c="today":s===1&&i.h>=12&&o.h<12?c="tonight":s===1?c="tomorrow":c=`${o.wd} ${o.d}/${String(o.mo).padStart(2,"0")}`,`${c} ${wn(o)} to ${wn(a)}`}var md=Object.freeze({AUTOMATION_DISABLED:"Gentle automation is switched off",RECOVERY_LATCH:"a recovery is waiting to be cleared",DONGLE_UNAVAILABLE:"the dongle is not reporting",FIRMWARE_NOT_R1:"the dongle firmware is not the expected release",SUPERVISION_UNSTABLE:"supervision has not been steady for 10 minutes",URM_NOT_READY:"recovery is not ready",PROFILE_NOT_VALID:"the saved profile is not valid",LIVE_NOT_MATCH:"the inverter does not match the saved profile",IMPORT_DATA_UNTRUSTED:"the grid measurement is not trusted",OVERRIDE_ACTIVE:"an override (Hold battery, Skip tonight or Prepare for power cut) is on",PLAN_INVALID:"the plan is not valid",NO_HEADROOM:"there is not enough import headroom",LEGACY_NOT_RETIRED:"an older writer (SmartDeye) is not yet confirmed retired",OWNER_NOT_PRESENT:"no commissioning session is open",UNATTENDED_NOT_ALLOWED:"unattended charging is not allowed yet",ALERT_DRILL_STALE:"the alert drill is more than 30 days old",OUTSIDE_WINDOW:"it is outside the charging window"}),Ni=e=>md[e]||`condition ${_e(e,40)}`,bd=Object.freeze(["PROFILE_NOT_VALID","LIVE_NOT_MATCH","URM_NOT_READY","IMPORT_DATA_UNTRUSTED","DONGLE_UNAVAILABLE","FIRMWARE_NOT_R1","SUPERVISION_UNSTABLE"]),vd=Object.freeze([["alert_active","the alert flag"],["f4_state","the stop state"],["planned_stop_owed","the owed-stop flag"],["baseline_tick_overdue","the overdue-stop flag"],["start_inhibit","the start inhibits"],["plan_export_hold","the override hold"],["gentle_active","the Gentle flag"],["free_power_active","the Free Power flag"],["dump_active","the Dump to Grid flag"],["deadman_armed","the safety timer flag"]]);function Ci(e){let t=e.slice(0,3),n=e.length-t.length;return n>0?`${t.join(", ")} and ${n} more`:t.length>1?`${t.slice(0,-1).join(", ")} and ${t[t.length-1]}`:t[0]||""}var _d=Object.freeze({RECOVERY_LATCH:"A recovery is waiting to be cleared, so no charge will start.",SKIP_TONIGHT:"Skip tonight is on: no charge will start tonight.",HOLD_BATTERY:"Hold battery is on: the battery is being kept where it is.",PREPARE_POWER_CUT:"Prepare for power cut is on: tonight's charge goes to 100 %.",PROFILE_NOT_VALID:"The saved profile is not valid, so charging will not start.",PROFILE_MISMATCH:"The inverter no longer matches the saved profile, so charging will not start.",SUPERVISION_NOT_STABLE:"Supervision is not steady yet, so charging will not start.",CT_UNTRUSTED:"The grid measurement is not trusted, so charging will not start.",OTHER_LEASE:"Another ECCO operation is running, so a new one will not start.",DEADMAN_SUSPECT:"Home Assistant has been quiet for a while, so a new charge will not start."}),wd=e=>_d[e]||`A start inhibit is active (${_e(e,40)}).`,xd=Object.freeze({CONFIGURED:"your configured target",INTENT_ACCEPTED:"Intelligence's target, accepted",INTENT_CLAMPED:"Intelligence's target, limited by your bounds",INTENT_INVALID_FALLBACK:"Intelligence advice was not usable, so your configured target",UNAVAILABLE:"no target available"}),yd=e=>xd[e]||_e(e,60).toLowerCase(),Fh=Object.freeze(["ok","active","notice","attention","critical"]),kd=Object.freeze({ok:"All clear",active:"Working",notice:"Note",attention:"Needs a look",critical:"Stopped for safety"});function Ii(e,t,n,r={}){let o=r.timeZone||"UTC",a={};for(let y of ud)a[y]=fd(e,t,y);let i=[],s=a.recovery_latch.on,c=a.recovery_latch.down,l=s||c,d=a.f4_state.down?null:String(a.f4_state.state).toUpperCase(),u=d==="PENDING",h=d==="UNCONFIRMED",g=[];a.gentle_active.on&&g.push("Gentle charging"),a.free_power_active.on&&g.push("Free Power"),a.dump_active.on&&g.push("Dump to Grid");let w=["gentle_active","free_power_active","dump_active"].filter(y=>a[y].configured&&a[y].down),E=a.deadman_armed.on,b=a.deadman_armed.configured&&a.deadman_armed.down,x=a.planned_stop_owed.on,P=a.baseline_tick_overdue.on,M=Td(a,n,o),T=vd.filter(([y])=>a[y].configured&&a[y].down).map(([,y])=>y),C=M.readiness==="NOT_READY"?M.blockers.filter(y=>bd.includes(String(y).toUpperCase())).map(y=>String(y).toUpperCase()):[],_=!1,k=!1,O=Sd(a.grid_connected),L=O==="outage",N=O==="unknown",B=a.start_inhibit.down?[]:Lr(a.start_inhibit.state).filter(y=>y.toUpperCase()!=="NONE"),q=a.plan_export_hold.configured&&!a.plan_export_hold.down&&a.plan_export_hold.state!=="clear",pe=q?Ed(a.plan_export_hold.attrs.held_by):[],K="ok",X,te="";if(l)if(K="critical",c)X="ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.",te="Nothing new will start. Charging that is already running is being watched by the dongle.";else{let y=!a.recovery_banner.down&&a.recovery_banner.state.toUpperCase()!=="NONE"?_e(a.recovery_banner.state):"",D=a.recovery_status.down?"":_e(a.recovery_status.state);X=y||D||"ECCO has stopped charging and is waiting for a recovery to finish.",y&&D&&D!==y?te=D:te="Nothing new will start until the recovery is cleared on the Geek dashboard."}else if(h)K="critical",X="Grid charging may NOT have stopped. ECCO is retrying.",te="At the inverter display, untick Grid on every slot now.";else if(u)K="attention",X="Stopping grid charging: confirming that the Grid source is clear.";else if(a.alert_active.on)K="attention",X="An ECCO alert is active. The Geek dashboard has the details.";else if(P)K="attention",X="A planned stop is still owed back to the saved profile and is overdue.",te="Tomorrow's cheap-rate charge may not start until it is put back.";else if(g.length)K="active",X=`${g.join(" and ")} ${g.length>1?"are":"is"} running.`,!a.auto_status.down&&a.auto_status.configured&&a.gentle_active.on&&(te=_e(a.auto_status.state));else if(x)K="notice",X="Grid charging was stopped at the target. The charging tick returns after the slot ends.";else if(L)K="attention",X="Grid outage: the mains supply is lost.",te="ECCO cannot charge from the grid until it returns.",k=!0;else if(B.length||q){K="notice",X=B.length?wd(B[0]):Oi(pe);let y=B.length-1;y>0&&(te=`${y} more reason${y===1?"":"s"} are on the Geek dashboard.`)}else if(T.length)K="attention",X=`ECCO cannot read ${Ci(T)}, so it cannot say that all is clear.`,te="The Geek dashboard shows which sensor is missing or unavailable.",_=!0;else if(C.length){K="notice",X=`ECCO is watching, but Gentle charging is not ready: ${Ni(C[0])}.`;let y=C.length-1;y>0&&(te=`${y} more reason${y===1?"":"s"} are on the Geek dashboard.`)}else K="ok",X="All clear. ECCO is watching and nothing needs you.";!l&&T.length&&!_&&i.push(`Cannot be read right now: ${Ci(T)}.`),!l&&!u&&!h&&(w.length&&i.push("A charging flag cannot be read, so the stop button stays visible."),b&&i.push("The safety timer flag cannot be read, so the stop button stays visible."));let ee=[];M.readinessText&&ee.push({tone:M.readinessTone,text:M.readinessText}),q&&!B.length?ee.push({tone:"notice",text:Oi(pe)}):B.length&&!l&&ee.push({tone:"notice",text:`${B.length} start inhibit${B.length===1?"":"s"}`}),M.intentText&&ee.push({tone:"info",text:M.intentText}),L&&!k&&ee.push({tone:"notice",text:"GRID OUTAGE: mains supply lost"}),N&&ee.push({tone:"info",text:"Grid power unknown"});let J=!!e.f4_always,fe=l||g.length>0||E||b||w.length>0||u||h||x,ce=J||fe,rt=a.f4_button,he=hd(rt),Ne={visible:ce,enabled:he,mode:fe||!he?"open":"rest",why:ce?Md({latched:l,leases:g,deadman:E,owed:x,f4Pending:u,f4Unconfirmed:h,deadmanUnknown:b,leaseUnknown:w}):"",state:d,stateText:d?Ad(d):"stop state unknown",disabledText:he?"":"The stop button is not available right now. Use the inverter display to untick Grid."},Ie=a.gentle_active.on?"gentle":a.free_power_active.on?"free":a.dump_active.on?"dump":"info";return{level:K,levelLabel:kd[K],accent:Ie,headline:X,detail:te,tonight:M,chips:ee,f4:Ne,latched:l,notes:i,inhibits:B,grid:O}}function Sd(e){return!e||!e.configured||e.missing||e.down?e&&e.configured?"unknown":"unset":e.state==="on"?"connected":e.state==="off"?"outage":"unknown"}function Ed(e){return Array.isArray(e)?e.map(t=>_e(t,40)).filter(Boolean):typeof e=="string"&&e?Lr(e).map(t=>_e(t,40)):[]}function Oi(e){return e.length?`Override on: ${e.join(", ")}.`:"An override is on."}function Md(e){return e.latched?"A recovery is open.":e.f4Unconfirmed?"The last stop was not confirmed.":e.f4Pending?"A stop is in progress.":e.leases.length?`${e.leases.join(" and ")} ${e.leases.length>1?"are":"is"} open.`:e.deadman?"The 5-minute safety timer is armed. It stops grid charging by itself if Home Assistant is lost.":e.owed?"A cheap-rate charge is waiting to be put back.":e.deadmanUnknown||e.leaseUnknown.length?"A charging flag cannot be read, so the stop button stays visible.":"Always available."}function Ad(e){switch(e){case"NONE":return"no stop in progress";case"PENDING":return"stop in progress, confirming";case"VERIFIED":return"last stop confirmed (two clear reads)";case"UNCONFIRMED":return"last stop NOT confirmed, retrying";default:return`stop state ${_e(e,30)}`}}function Td(e,t,n){let r={target:null,basis:"",windowText:null,readiness:null,readinessText:"",readinessTone:"info",blockers:[],intentText:"",has:!1};if(e.target_soc.configured&&!e.target_soc.down){let i=Number(e.target_soc.state);Number.isFinite(i)&&i>=0&&i<=100&&(r.target=Math.round(i))}e.target_basis.configured&&!e.target_basis.down&&(r.basis=yd(e.target_basis.state));let o=e.window_start.configured&&!e.window_start.down?Ti(e.window_start.state):null,a=e.window_end.configured&&!e.window_end.down?Ti(e.window_end.state):null;if(o!==null&&a!==null&&a>o&&(r.windowText=gd(o,a,t,n)),e.readiness.configured&&!e.readiness.down)if(r.readiness=e.readiness.state.toUpperCase(),r.blockers=e.readiness_blockers.configured&&!e.readiness_blockers.down?Lr(e.readiness_blockers.state).filter(i=>i.toUpperCase()!=="NONE"):[],r.readiness==="UNATTENDED_READY")r.readinessText="Ready to run unattended",r.readinessTone="good";else if(r.readiness==="ATTENDED_READY")r.readinessText="Ready when you are (attended)",r.readinessTone="good";else if(r.readiness==="NOT_READY"){let i=r.blockers.slice(0,2).map(Ni),s=r.blockers.length-i.length;r.readinessText=i.length?`Not ready: ${i.join("; ")}${s>0?` (and ${s} more)`:""}`:"Not ready",r.readinessTone="notice"}else r.readinessText=`Readiness ${_e(r.readiness,30)}`,r.readinessTone="notice";else e.readiness.configured&&(r.readinessText="Readiness cannot be read",r.readinessTone="notice");if(e.intent_status.configured&&!e.intent_status.down&&e.intent_status.state.toUpperCase()==="VALID"&&e.intent_target.configured&&!e.intent_target.down){let i=Number(e.intent_target.state);Number.isFinite(i)&&i>=0&&i<=100&&(r.intentText=`Intelligence suggests ${Math.round(i)} %`)}return r.has=r.target!==null||r.windowText!==null||r.readinessText!=="",r}var Di=["ok","active","notice","attention","critical"],$i=e=>Di.indexOf(e),Pi={level:"critical",levelLabel:"Stopped for safety",headline:"ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.",detail:"",latched:!0,f4State:null,inhibits:[],notes:[]};function Li(e,t,n,r){try{let o=Ii({entities:Ya(e),f4_always:!1},s=>t[s],n,{timeZone:r}),a=o.level;if(!Di.includes(a))return Pi;let i=o.f4??{};return{level:a,levelLabel:String(o.levelLabel??""),headline:String(o.headline??""),detail:String(o.detail??""),latched:o.latched===!0,f4State:typeof i.state=="string"?i.state:null,inhibits:Array.isArray(o.inhibits)?o.inhibits.filter(s=>typeof s=="string"):[],notes:Array.isArray(o.notes)?o.notes.filter(s=>typeof s=="string"):[]}}catch{return Pi}}var Cd=2028e4,Od=(e,t=0)=>({known:!1,source:"none",startMs:null,endMs:null,phase:null,opensMs:null,tableTargetPct:null,gridSlotCount:t,reason:e}),Fi=(e,t,n)=>n>=t?null:n>=e?"open":"ahead",Wi=(e,t)=>Math.max(e,t-Cd);function Ui(e,t){let n=e.nowMs,r=e.tz,o=e.windowStartMs,a=e.windowEndMs;if(o!==null&&a!==null&&a>o){let l=Fi(o,a,n);if(l!==null)return{known:!0,source:"sensors",startMs:o,endMs:a,phase:l,opensMs:Wi(o,a),tableTargetPct:null,gridSlotCount:0,reason:""}}let i=e.tou.table,s="",c=0;if(i){let l=null;for(let d=0;d<i.length;d+=1){let u=i[d],h=i[(d+1)%i.length];if(!u||!h||u.source!=="Grid"||u.startMin===h.startMin)continue;c+=1;let g=((h.startMin-u.startMin)%1440+1440)%1440||1440;for(let w of[-1,0,1]){let E=Or(n,u.startMin,w,r),b=Or(n,u.startMin+g,w,r);b>n&&(l===null||E<l.start)&&(l={start:E,end:b,target:u.targetSoc})}}if(l){let d=Fi(l.start,l.end,n);if(d!==null)return{known:!0,source:"table",startMs:l.start,endMs:l.end,phase:d,opensMs:Wi(l.start,l.end),tableTargetPct:l.target,gridSlotCount:c,reason:""}}s=p.window.none}else s=p.window.slotsUnreadable;return t.ok&&t.src==="manual"?{known:!0,source:"manual",startMs:null,endMs:t.endS*1e3,phase:"open",opensMs:null,tableTargetPct:null,gridSlotCount:c,reason:""}:Od(s,c)}var Nd=["planned","charging","reduced","held","charging_no_charge"];function Hi(e){let{inp:t,ai:n}=e,r=e.sentence??(t.autoStatus===null?p.why.unavailable:p.why.onGeek),o=[],a=[],i=Nd.includes(e.state);if(i&&n){let d=z(n.aimS*1e3,t.tz),u=Nr(t.leaseActive,t.commandedA,t.requestA);u!==null&&o.push(n.needa>n.capa?I.askingLimited(u):n.needa<=n.lo?I.askingGentlest(u):I.askingLowest(u,d)),e.win.known&&e.win.startMs!==null&&e.win.endMs!==null&&o.push(I.windowAim(`${z(e.win.startMs,t.tz)} to ${z(e.win.endMs,t.tz)}`,d));let h=Le(n.house);h.hasValue&&o.push(I.houseAllowance(h.unit==="kW"?h.n:(n.house/1e3).toFixed(1)))}if(i&&(t.targetBasis==="INTENT_ACCEPTED"||t.targetBasis==="INTENT_CLAMPED")&&t.intel.usable){let d=t.intel.binding?ai[t.intel.binding]:void 0;d&&a.push(I.intelLimited(d));let u=!1;for(let h of t.intel.reasonCodes.slice(0,3)){let g=ii[h];g?a.push(I.intelClause(g)):u=!0}u&&a.push(p.why.unknownReason)}let s=[];i&&n&&s.push(I.assumptions(n.wpa,n.eff)),i&&e.target===100&&s.push(p.why.fullNote);let c=s.length?s.join(" "):null,l=o.length>0||a.length>0||c!==null;return{layer1:r,layer2:o,layer3:a,assumptions:c,open:e.openByAttention&&l,hasMore:l,visible:!0}}var Bi={planned:{severity:0,tone:"ok",live:!1,grey:!1,dim:!1,frozen:!1,cap:null},planned_not_ready:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},charging:{severity:1,tone:"gentle",live:!0,grey:!1,dim:!1,frozen:!1,cap:null},charging_no_charge:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},reduced:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},held:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:"Held"},ending:{severity:1,tone:"info",live:!1,grey:!1,dim:!1,frozen:!0,cap:null},stopping:{severity:3,tone:"warn",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},target_reached:{severity:0,tone:"ok",live:!1,grey:!1,dim:!1,frozen:!1,cap:null},window_over:{severity:0,tone:"ok",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},skipped:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},held_off:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},stopped:{severity:4,tone:"alert",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},fault:{severity:4,tone:"alert",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},off:{severity:0,tone:"neutral",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},no_plan:{severity:0,tone:"neutral",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},unknown:{severity:3,tone:"warn",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},needs_look:{severity:3,tone:"warn",live:!1,grey:!0,dim:!1,frozen:!1,cap:null}},Id={held:"held",reduced:"reduced",planned_not_ready:"blocked",charging_no_charge:"degraded",skipped:"start_inhibited",held_off:"start_inhibited",stopped:"stopped",fault:"fault",needs_look:"fault",unknown:"degraded"};function Fe(e,t=200){if(e==null)return null;let n=tn(e,t);return n?(n=n.replace(/\bThe lease is (?:active|open)\b/g,"The charge session is open").replace(/\bthe lease is (?:active|open)\b/g,"the charge session is open"),n=je(n),Ye(n).length===0?n:null):null}var Pd=["planned","charging","charging_no_charge","reduced","held","ending","target_reached","window_over"],Wr=["stopped","fault","unknown","needs_look","stopping","off","no_plan"],Dd=e=>e.replace(/[.\s]+$/,""),mt=e=>e.toUpperCase(),$d=["RESTORING","END REQUESTED","END DEFERRED","END HELD","RESTORE VERIFIED","RESTORE DEFERRED"],Ld=["OPERATOR DECISION REQUIRED","RECOVERY BLOCKED"],Vi=(e,t)=>{if(e===null)return!1;let n=mt(e.trim());return t.some(r=>n.startsWith(r))};function Fd(e){if(e===null)return null;let t=/^\s*(R_[A-Z0-9_]+)/.exec(e);if(!t)return null;let n=t[1];return!n.startsWith("R_START_")&&!n.startsWith("R_DUMP_START_")&&n!=="R_RAISE_NO_HEADROOM"&&n!=="R_F4_LATCHED"?null:ri[n]??oi}function Wd(e){let t=e.autoInputs,n=t.ok&&e.telemetry.fresh?t:null,r=Ui(e,t),o=e.targetEffective??e.targetConfigured??(t.ok?t.tgt:null),a=e.targetBasis?bn[e.targetBasis]??bn.CONFIGURED??"":bn.CONFIGURED??"";o===null&&r.tableTargetPct!==null&&(o=r.tableTargetPct,a=p.targetSub.table);let i=t.ok?t.src:r.source==="table"||e.tou.table!==null&&r.gridSlotCount===1?"tou":null;return{inp:e,ai:n,aiRaw:t,win:r,target:o,targetWords:a,sentence:Fe(e.autoStatus),mode:e.mode,src:i}}function Gi(e){let t=new Set;for(let n of e.inhibits??[])t.add(mt(n));for(let n of e.heldBy)t.add(mt(n));return Ar.filter(n=>t.has(n))}function Ud(e){return(e.inhibits??[]).map(mt).filter(t=>!Ar.includes(t))}function Hd(e){let{inp:t}=e;if(t.latch===null)return{row:1,state:"stopped",stoppedWhy:"unreadable"};if(t.latch)return{row:2,state:"stopped",stoppedWhy:"open"};if(t.f4State==="UNCONFIRMED")return{row:3,state:"fault",cause:"unconfirmed"};if(t.f4State==="PENDING")return{row:4,state:"stopping"};if(t.operatorNeeded===!0||t.stopNeedsOwner===!0||Vi(t.leaseStatus,Ld))return{row:5,state:"fault",cause:"needsOwner"};if(t.leaseActive===null||t.operatorNeeded===null||t.stopNeedsOwner===null)return{row:18,state:"unknown"};if(t.leaseActive){if(t.importTrusted===!1)return{row:5,state:"fault",cause:"untrusted"};if(t.inverterLinkOk===!1)return{row:5,state:"fault",cause:"inverterLink"};if(t.holding===null||t.stopState===null)return{row:18,state:"unknown"};if(t.holding){let a=new Set([...(t.inhibits??[]).map(mt),...t.heldBy.map(mt)]);return{row:7,state:"held",heldUntil:a.has("RECOVERY_LATCH")?"recovery":Gi(t).length?"override":a.has("SUPERVISION_NOT_STABLE")||a.has("DEADMAN_SUSPECT")?"link":"generic"}}if(t.stopState.toUpperCase()==="SUSPENDED"||t.stopState.toUpperCase()==="AT_MINIMUM_NOT_SUSPENDED")return{row:6,state:"reduced"}}if(Vi(t.leaseStatus,$d))return{row:8,state:"ending"};if(t.leaseActive)return t.chargeW!==null&&t.chargeW>300?e.sentence!==null&&/^Reduced to \d+ A/.test(e.sentence)?{row:9,state:"reduced"}:{row:9,state:"charging"}:{row:10,state:"charging_no_charge"};if(e.ai&&e.ai.done)return{row:11,state:"target_reached"};if(e.ai&&e.ai.over)return{row:12,state:"window_over"};if(t.hold===null&&t.inhibits===null)return{row:18,state:"unknown"};let n=Gi(t);if(n.length>0||t.hold==="held")return n.includes("SKIP_TONIGHT")?{row:14,state:"skipped",override:"SKIP_TONIGHT"}:{row:14,state:"held_off",override:n[0]??""};if(t.automation===null)return{row:18,state:"unknown"};if(!t.automation)return{row:16,state:"off"};if(t.readiness===null)return{row:18,state:"unknown"};let r=t.readiness==="UNATTENDED_READY"||t.readiness==="ATTENDED_READY",o=Ud(t);if(!r||o.length>0){let a=[];for(let i of t.blockers??[])a.push(Qa[i]??Za);for(let i of o){let s=ei[i];s&&!a.includes(s)&&a.push(s)}return{row:15,state:"planned_not_ready",notReady:a}}return e.win.known&&e.target!==null&&e.target>0?{row:13,state:"planned"}:!e.win.known&&e.win.source==="none"&&t.tou.table===null&&!e.aiRaw.ok?{row:18,state:"unknown"}:{row:17,state:"no_plan",zeroTarget:e.target===0}}var Ur=(e,t)=>({figure:$e(e,{dashes:!0}),sub:t});function Vd(e,t){let n={label:p.figure.power,kind:p.kind.measured};if(!e.telemetry.fresh||e.chargeW===null){let o=Ur("the battery power is not reporting",p.powerSub.notReporting);return{...n,figure:o.figure,sub:o.sub,na:!0}}if(e.chargeW>300)return{...n,figure:Le(e.chargeW),sub:p.powerSub.charging,na:!1};let r=Ur("no charge is being measured",t?p.powerSub.none:p.powerSub.notStarted);return{...n,figure:r.figure,sub:r.sub,na:!0}}function Gd(e){let t={label:p.figure.target,kind:p.kind.setting};if(e.target===null)return{...t,figure:$e("no target is set"),sub:p.targetSub.none,na:!0};let n=dr(e.target);return n.hasValue?{...t,figure:n,sub:e.target===0?p.targetSub.zero:e.targetWords,na:!1}:{...t,figure:$e("the target is not a percentage"),sub:p.targetSub.none,na:!0}}function zd(e,t){let n={label:p.figure.finish,kind:p.kind.estimate},r=e.inp,o=(s,c,l=null)=>{let d=Ur(s,c);return{fig:{...n,figure:d.figure,sub:d.sub,na:!0},eta:l,etaHm:null}};if(t==="target_reached")return{fig:{...n,figure:Me("Done"),sub:p.finishSub.done,na:!0},eta:null,etaHm:null};if(t==="charging_no_charge")return o("no charge is measured",p.finishSub.noChargeMeasured);if(t==="held")return o("the charge is held",p.finishSub.held);if(t==="planned"||t==="planned_not_ready"||t==="skipped"||t==="held_off")return o("the charge has not started",p.finishSub.notStarted);if(t!=="charging"&&t!=="reduced")return o("not charging",p.finishSub.notCharging);let a=Ei({ai:e.ai,leaseActive:r.leaseActive,commandedA:r.commandedA,requestA:r.requestA,nowMs:r.nowMs,tz:r.tz});if(a.kind==="on_track"){let s=Mi(a,r.autoStatus);return{fig:{...n,figure:ta(Me(s.hm)),sub:p.finishSub.estimate,na:!1},eta:a,etaHm:s.hm}}if(a.kind==="short")return{fig:{...n,figure:Me(p.finishSub.notInTime),sub:I.reachSub(a.reachPct,a.endHm,a.targetPct),na:!0},eta:a,etaHm:null};let i=a.reason==="no_inputs"?p.finishSub.noForecast:a.reason==="no_current"?p.finishSub.noCurrent:a.reason==="window_over"?p.finishSub.over:p.finishSub.nothing;return o(i,i,a)}function Bd(e){let t=d=>({visible:!1,hiddenWhy:d,importW:null,limitW:null,setByYou:!1,fillPct:0,valueText:"",importKw:null});if(e.importTrusted!==!0)return t(p.meter.notTrusted+". "+p.meter.notTrustedWhy);if(!e.telemetry.fresh||e.gridW===null)return t(p.meter.notReporting);let n=Math.max(0,e.gridW),r=e.leaseActive===!0?e.importCeilingW:null,o=r??e.importCeilingHelperW??e.importCeilingW,a=r===null&&e.importCeilingHelperW!==null,i=Le(n),s=i.unit==="kW"?i.n:(n/1e3).toFixed(1),c=o===null?null:String(o/1e3===Math.round(o/1e3)?o/1e3:(o/1e3).toFixed(1)),l=o===null?0:Math.min(100,Math.max(0,n/o*100));return{visible:!0,hiddenWhy:"",importW:n,limitW:o,setByYou:a,fillPct:Math.round(l*10)/10,importKw:s,valueText:c===null?`${s} kW`:I.meterValue(s,c)}}function Kd(e,t){if(t.stoppedWhy==="unreadable")return S.stoppedWhy.unreadable;for(let n of[e.inp.banner,e.inp.recoveryStatus]){let r=Fe(n,120);if(r&&r.toUpperCase()!=="NONE"&&r.length<=60&&!/[.!?]\s/.test(r))return Dd(r)}return S.stoppedWhy.open}function jd(e,t){let n=e.inp;if(!["planned","planned_not_ready","charging","charging_no_charge","reduced","held"].includes(t))return null;let r=n.mode==="Auto";return n.leaseActive===!0&&n.commandedA!==null&&n.commandedA>=5?{text:I.chipCurrent(n.commandedA,r),tone:"plain"}:n.requestA!==null?{text:I.chipCurrentNext(n.requestA,r),tone:"plain"}:{text:I.chipCurrentNone,tone:"plain"}}function Yd(e,t){let n=e.inp;if(!["planned","planned_not_ready","charging","charging_no_charge","reduced","held"].includes(t)||n.socPct===null||e.target===null||e.target<=0)return null;let r=Math.round(e.target-n.socPct);if(r<=0)return null;let o=e.ai?(e.ai.whneed/1e3).toFixed(1):null;return{text:I.chipPoints(r,o),tone:"plain"}}function Ki(e,t){return!e.known||e.endMs===null?null:e.startMs===null?S.manualFinish(z(e.endMs,t)):S.windowText(z(e.startMs,t),z(e.endMs,t))}function qd(e,t,n){let r=e.win;if(!r.known||r.startMs===null||r.endMs===null||Wr.includes(t))return null;let o=e.inp,a=n.eta?.kind==="short",i=null;n.eta?.kind==="on_track"&&(i=n.eta.etaMs);let s=o.intentFinishMs!==null&&o.intentFinishMs>=r.startMs&&o.intentFinishMs<=r.endMs?o.intentFinishMs:e.ai?e.ai.aimS*1e3:null,c=r.phase==="ahead"&&r.opensMs!==null?Nt(Math.max(0,Math.round((r.opensMs-o.nowMs)/6e4))).text:null,l=Ai({startMs:r.startMs,endMs:r.endMs,nowMs:o.nowMs,tz:o.tz,etaMs:i,cannotFinish:a,finishByMs:s,opensIn:c,etaHm:n.etaHm});return l?t==="window_over"?{...l,phase:"over",dim:!0,n:null,p:null,est:null}:l:null}function Xd(e,t,n){let r=Bi[t],a=e.inp.socPct,i=e.target!==null&&e.target>0?e.target:null,s=null,c="";return(t==="charging"||t==="reduced")&&n.eta&&(n.eta.kind==="on_track"&&i!==null?s=i:n.eta.kind==="short"&&(s=n.eta.reachPct,c=I.predicted(n.eta.reachPct))),c===""&&a!==null&&i!==null&&i>a&&(c=I.pointsToGo(Math.round(i-a))),{levelPct:a,targetPct:i,predictedPct:s,live:r.live,grey:r.grey||a===null,dim:r.dim,frozen:r.frozen,cap:r.cap,caption:a===null?I.gaugeCaptionNone:c,aria:I.goalAria(a===null?null:`${Math.round(a)} %`,i===null?null:`${i} %`,s!==null&&s!==i?`${s} %`:null)}}function zi(e,t){let n=e.inp,r=Ki(e.win,n.tz),o=n.requestA,a=n.readiness==="UNATTENDED_READY"?p.master.ready:n.readiness==="ATTENDED_READY"?p.master.readyAttended:n.readiness===null?p.master.readinessUnknown:p.master.notReady;return t==="off"?`${S.offHeadline}`:I.tonightSummary(r,e.target!==null&&e.target>0?e.target:null,o,n.mode,a)}var Jd=e=>S.heldUntil[e];function Fr(e,t,n){let r=e.inp,o=t.state,a=Bi[o],i=r.leaseActive===!0,s=zd(e,o),c=Vd(r,i),l=Gd(e),d=e.win,u=Ki(d,r.tz),h=d.endMs!==null?z(d.endMs,r.tz):null,g=r.mode,w=g==="Auto",E=r.requestA!==null?w?S.aboutCurrentAuto(r.requestA):S.aboutCurrentManual(r.requestA):null,b="",x="",P=null,M=p.pill[o];switch(o){case"planned":{let J=e.target??0;r.readiness==="ATTENDED_READY"?(b=S.plannedAttendedHeadline,x=S.plannedAttendedDetail(J,h??"--:--",u)):(b=S.plannedHeadline(J,h??"--:--"),x=S.plannedDetail(u,e.targetWords,E));break}case"planned_not_ready":b=S.notReadyHeadline,x=S.notReadyDetail(t.notReady??[]);break;case"charging":{b=S.chargingHeadline(r.socPct===null?null:Math.round(r.socPct),e.target!==null&&e.target>0?e.target:null),x=e.sentence??S.chargingDetailFallback(r.commandedA!==null&&r.commandedA>=5?r.commandedA:null,g);break}case"charging_no_charge":{b=S.noChargeHeadline;let J=null;if(r.telemetry.fresh&&r.batteryW!==null){let fe=Le(Math.abs(r.batteryW));J=`${fe.n} ${fe.unit}${r.batteryW<0?" going in":r.batteryW>0?" coming out":""}`.trim()}x=S.noChargeDetail(J);break}case"reduced":{let J=r.commandedA!==null&&r.commandedA>=5?r.commandedA:null;b=S.reducedHeadline(J),x=S.reducedDetail;break}case"held":b=S.heldHeadline(Jd(t.heldUntil??"generic")),x=S.heldDetail;break;case"ending":{b=S.endingHeadline,x=Fe(r.leaseStatus)??S.endingDetailFallback;break}case"stopping":b=S.stoppingHeadline,x=S.stoppingDetail;break;case"target_reached":b=S.reachedHeadline(e.ai?e.ai.tgt:e.target??0),x=S.reachedDetail;break;case"window_over":b=S.overHeadline(e.ai?z(e.ai.endS*1e3,r.tz):h??"--:--",r.socPct===null?null:Math.round(r.socPct)),x="";break;case"skipped":b=S.skippedHeadline,x=S.skippedDetail;break;case"held_off":{let J=t.override?ni[t.override]??"An override":"An override";b=S.heldOffHeadline(J),x=`${t.override?ti[t.override]??"":""} ${S.heldOffTail}`.trim();break}case"stopped":{b=S.stoppedHeadline(Kd(e,t)),x=t.stoppedWhy==="unreadable"?S.latchUnreadableDetail:S.stoppedDetail,P=Fd(r.lastReason);break}case"fault":b=S.faultHeadline,x=t.cause==="unconfirmed"?S.faultDetail.unconfirmed:t.cause==="untrusted"?S.faultDetail.untrusted:t.cause==="inverterLink"?S.faultDetail.inverterLink:S.faultDetail.needsOwner;break;case"off":b=S.offHeadline,x=S.offDetail;break;case"no_plan":b=S.noPlanHeadline,x=t.zeroTarget?S.zeroTargetDetail:S.noPlanDetail;break;case"unknown":b=S.unknownHeadline,x=S.unknownDetail;break;case"needs_look":{b=(n?Fe(n.headline):null)??"ECCO needs a look.",x=(n?Fe(n.detail):null)??p.detailsGeek;break}}o==="needs_look"&&(M=p.pill.needs_look);let T=[],C=jd(e,o);C&&T.push(C);let _=Yd(e,o);_&&T.push(_),d.known&&d.endMs!==null&&!Wr.includes(o)&&T.push({text:d.startMs===null?S.manualFinish(z(d.endMs,r.tz)):I.chipWindow(z(d.startMs,r.tz),z(d.endMs,r.tz)),tone:"plain"});let k=r.targetBasis==="INTENT_ACCEPTED"||r.targetBasis==="INTENT_CLAMPED";r.intentStatus==="VALID"&&r.intentTarget!==null&&!k&&Math.round(r.intentTarget)!==e.target&&["planned","planned_not_ready","charging","reduced","held","skipped","held_off"].includes(o)&&T.push({text:I.chipAdvice(Math.round(r.intentTarget)),tone:"advice"});let O=qd(e,o,s),L=Xd(e,o,s),N=d.phase==="ahead"&&d.opensMs!==null?Nt(Math.max(0,Math.round((d.opensMs-r.nowMs)/6e4))).text:null,B;s.eta?.kind==="on_track"&&s.etaHm?B={label:p.figure.finish,text:I.finishTilde(s.etaHm),sub:e.target!==null&&h?`Expected to reach ${e.target} %. ${I.finishLine(h)}.`:p.finishSub.estimate,estimate:!0,na:!1}:o==="planned"&&u?B={label:"Charging window",text:u,sub:N?I.chipOpens(N):"Window is open",estimate:!1,na:!1}:B={label:p.figure.finish,text:p.dashes,sub:s.fig.sub,estimate:!1,na:!0};let q=["charging","charging_no_charge","reduced","held","ending"].includes(o),pe=["stopping","stopped","fault","needs_look","unknown"].includes(o),K=q||pe?b:r.freePowerActive===!0?p.master.freePowerRunning:r.dumpActive===!0?p.master.dumpRunning:p.master.idle,X=o==="charging"&&e.target!==null&&e.target>0?S.tonightCharging(e.target):o==="planned"&&r.readiness!=="ATTENDED_READY"&&e.target!==null&&h?S.tonightPlanned(e.target,h):b,te=o==="held"?p.master.pillHeld:q?p.master.pillRunning:pe?p.master.pillNeedsYou:r.freePowerActive===!0||r.dumpActive===!0?p.master.pillRunning:p.master.pillReady,ee={state:o,ladderRow:t.row,severity:a.severity,tone:a.tone,live:a.live,floor:!1,pill:M,headline:b,detail:x,tonightHeadline:X,master:{headline:K,sub:zi(e,o),pill:te,autoOpen:q||pe||r.freePowerActive===!0||r.dumpActive===!0},note:null,refusal:P,attentionWord:Id[o]??null,figures:{power:c,finish:s.fig,target:l},cost:Wr.includes(o)?null:{label:p.cost.label,value:p.cost.value,sub:p.cost.sub},chips:T,gauge:L,window:d,rail:O,meter:Bd(r),why:void 0,tonight:B,mode:g,src:e.src,planned:o==="planned"||o==="planned_not_ready",summary:zi(e,o),eta:s.eta,sentence:e.sentence,target:e.target};return ee.why=Hi({inp:r,ai:e.ai,aiRaw:e.aiRaw,state:o,sentence:e.sentence,target:e.target,win:d,openByAttention:ee.attentionWord!==null,eta:s.eta}),Pd.includes(o)||(ee.why={...ee.why,visible:!1,open:!1}),ee}function ji(e,t){let n=Wd(e),r=Hd(n),o=Fr(n,r,t);if(!t)return o;let a=$i(t.level);if(a<=o.severity)return o;if(a>=4){let i=t.latched?{row:null,state:"stopped",stoppedWhy:e.latch===null?"unreadable":"open"}:{row:null,state:"fault",cause:t.f4State==="UNCONFIRMED"?"unconfirmed":"needsOwner"};o=Fr(n,i,t)}else a===3?o=Fr(n,t.f4State==="PENDING"?{row:null,state:"stopping"}:{row:null,state:"needs_look"},t):o={...o,severity:a,note:Fe(t.headline)??p.detailsGeek,tone:o.tone==="ok"||o.tone==="neutral"?a===2?"warn":"info":o.tone};return o.floor=!0,o.severity<a&&(o.severity=a),o}var Qd=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/,Zd=e=>{if(e===void 0)return null;let t=e.trim();if(!Qd.test(t))return null;let n=Number(t);return Number.isFinite(n)?n:null},Ze=(e,t)=>({ok:!1,code:e,text:t});function Yi(e){if(typeof e!="string"||e.trim()==="")return Ze("UNREADABLE","the automatic-law inputs cannot be read");let t=e.split(";");if(t[0]==="BAD")return Ze((t[1]??"").trim()||"BAD",t.slice(2).join(";").trim());if(t[0]!=="OK")return Ze("FORMAT","the automatic-law inputs are not in the expected form");if(t.length!==23)return Ze("FORMAT",`the automatic-law inputs have ${t.length} fields, not 23`);let n=t[1];if(n!=="tou"&&n!=="manual")return Ze("FORMAT","the source of the window is not known");let r=[];for(let c=2;c<23;c+=1){let l=Zd(t[c]);if(l===null)return Ze("FORMAT",`field ${c} of the automatic-law inputs is not a number`);r[c]=l}let o=c=>r[c],a=o(20),i=o(21);return o(2)>=0&&o(2)<=100&&o(3)>=0&&o(3)<=100&&o(4)>0&&o(5)>0&&o(7)>=0&&o(8)>=0&&o(9)>=o(8)&&o(10)>=0&&o(16)>0&&o(16)<1e3&&o(17)>0&&o(17)<=1&&(a===0||a===1)&&(i===0||i===1)?{ok:!0,src:n,tgt:o(2),soc:o(3),aimS:o(4),endS:o(5),leftS:o(6),lendS:o(7),lo:o(8),hi:o(9),whneed:o(10),needw:o(11),needwe:o(12),capw:o(13),needa:o(14),capa:o(15),wpa:o(16),eff:o(17),rstep:o(18),house:o(19),done:a===1,over:i===1,dwell:o(22)}:Ze("FORMAT","a number in the automatic-law inputs is outside its range")}var eu=9e4,tu=3e4,ne=(e,t)=>{let n=R(e,t??void 0);return n==="on"?!0:n==="off"?!1:null};function qi(e,t){let n=R(e,t);return n===null?null:n.split(/[,;]/).map(r=>r.trim()).filter(r=>r!==""&&r.toUpperCase()!=="NONE")}var xn=e=>e!==null&&e>=0&&e<=100?e:null;function nu(e,t,n,r){let o=ne(e,t.telemetry_online);if(o!==!0)return{online:o,fresh:!1,reason:o===!1?"the dongle is not sending readings":"the dongle's readings cannot be read"};if(ne(e,t.time_trusted)!==!0)return{online:o,fresh:!0,reason:""};let i=Cr(R(e,t.telemetry_updated),r);if(i===null)return{online:o,fresh:!1,reason:"the time of the last reading cannot be read"};let s=n-i;return s>eu||s<-tu?{online:o,fresh:!1,reason:"the last reading is out of date"}:{online:o,fresh:!0,reason:""}}function ru(e){let t=Vt;if(!(R(e,t.status)==="OK"&&R(e,t.fresh)==="on"&&R(e,t.paused)!=="on"))return{usable:!1,binding:null,reasonCodes:[]};let o=e[t.charge_target]?.attributes,a=o&&typeof o=="object"?o.advice:null,i=a&&typeof a=="object"&&!Array.isArray(a)?a.binding_constraint:null,s=o&&typeof o=="object"?o.reason_codes:null;return{usable:!0,binding:typeof i=="string"&&/^[A-Z_]{3,40}$/.test(i)?i:null,reasonCodes:Array.isArray(s)?s.filter(c=>typeof c=="string"&&/^[A-Z_]{3,40}$/.test(c)).slice(0,8):[]}}function Xi(e,t,n,r,o){let a=nu(n,e,r,o),i=a.fresh,s=i?xn(A(n,e.battery_soc)):null,c=i?A(n,e.battery_power):null,l=i?A(n,e.grid_power):null,d=R(n,e.plan_export_hold),u=n[e.plan_export_hold]?.attributes?.held_by,h=Array.isArray(u)?u.filter(x=>typeof x=="string"):typeof u=="string"&&u?u.split(/[,;]/).map(x=>x.trim()).filter(Boolean):[],g=A(n,e.import_ceiling),w=A(n,e.import_ceiling_helper),E=x=>x!==null&&x>0&&x<=11e3?x:null,b=A(n,e.intent_target);return{nowMs:r,tz:o,latch:ne(n,e.latch),banner:R(n,e.recovery_banner),recoveryStatus:R(n,e.recovery_status),f4State:(()=>{let x=R(n,e.f4_state);return x===null?null:x.toUpperCase()})(),alertActive:ne(n,e.alert_active),plannedStopOwed:ne(n,e.planned_stop_owed),baselineOverdue:ne(n,e.baseline_tick_overdue),deadmanArmed:ne(n,e.deadman_armed),leaseActive:ne(n,e.lease_active),leaseStatus:R(n,e.lease_status),holding:ne(n,e.lease_holding),operatorNeeded:ne(n,e.operator_needed),stopNeedsOwner:ne(n,e.stop_needs_owner),stopState:R(n,e.stop_state),commandedA:A(n,e.commanded_current),endsAtMs:Cr(R(n,e.ends_at),o),importCeilingW:E(g),lastReason:R(n,e.last_reason),freePowerActive:ne(n,e.free_power_active),dumpActive:ne(n,e.dump_active),readiness:R(n,e.readiness)?.toUpperCase()??null,blockers:qi(n,e.readiness_blockers),inhibits:qi(n,e.start_inhibit),hold:d==="held"?"held":d==="clear"?"clear":null,heldBy:h,automation:ne(n,e.automation_enabled),autoStatus:R(n,e.auto_status),autoInputs:Yi(R(n,e.auto_inputs)),requestA:(()=>{let x=A(n,e.request_current);return x!==null&&x>=5&&x<=185?x:null})(),mode:(()=>{let x=R(n,e.mode);return x==="Auto"||x==="Manual"?x:null})(),targetEffective:xn(A(n,e.target_effective)),targetConfigured:xn(A(n,e.target_configured)),targetBasis:R(n,e.target_basis)?.toUpperCase()??null,windowStartMs:Bt(R(n,e.window_start)),windowEndMs:Bt(R(n,e.window_end)),intentStatus:R(n,e.intent_status)?.toUpperCase()??null,intentTarget:xn(b),intentFinishMs:Bt(R(n,e.intent_latest_finish)),intel:ru(n),telemetry:a,socPct:s,chargeW:c===null?null:c<0?-c:0,batteryW:c,gridW:l,importTrusted:ne(n,e.import_trusted),inverterLinkOk:ne(n,e.inverter_link_ok),importCeilingHelperW:E(w),tou:wr(n,t)}}function Ji(e,t,n,r){let o=mn(e.device,e.gentle),a=Xi(o,e.device,t,n,r),i=Li(o,t,n,r),s=ji(a,i),c=wi(t);return{ids:o,inputs:a,strip:i,hero:s,skip:xi(s.state,t,e.plan,n,r),change:vi(s.src,c),settings:c}}var ou=["planned","charging","target_reached","window_over"],au=[/^Ready: will charge to \d{1,3} ?% by \d{2}:\d{2}(?:, about \d{1,3} A)? \((?:Auto|Manual)\)\.$/,/^Ready: will charge at \d{1,3} A \((?:Auto|Manual)\), which is enough to reach \d{1,3} ?% by \d{2}:\d{2}\.$/,/^Charging at \d{1,3} A \((?:Auto|Manual)\), on track to reach \d{1,3} ?% by \d{2}:\d{2}\.$/,/^Target reached \(\d{1,3} ?%\)\.$/,/^The charging window is over\.$/,/^The charging window is not open yet; it opens at \d{2}:\d{2}(?: tomorrow)? \(finish \d{2}:\d{2}\)\.$/];function iu(e){return e!==null&&au.some(t=>t.test(e))}function Qi(e,t){let n=[];return ou.includes(e.state)||n.push("state"),e.floor&&n.push("floor"),e.severity>=2&&n.push("severity"),(e.tone==="warn"||e.tone==="alert")&&n.push("tone"),e.attentionWord!==null&&n.push("attention"),e.note!==null&&n.push("note"),e.refusal!==null&&n.push("refusal"),e.sentence===null?n.push("sentence-unreadable"):iu(e.sentence)||n.push("sentence-unknown"),t.telemetry.fresh||n.push("telemetry-stale"),t.autoInputs.ok||n.push("inputs-unreadable"),t.latch!==!1&&n.push("latch"),t.operatorNeeded!==!1&&n.push("operator"),t.stopNeedsOwner!==!1&&n.push("owner-stop"),t.alertActive!==!1&&n.push("alert"),t.plannedStopOwed!==!1&&n.push("stop-owed"),t.baselineOverdue!==!1&&n.push("tick-overdue"),t.importTrusted!==!0&&n.push("import-untrusted"),t.inverterLinkOk!==!0&&n.push("link"),{forced:n.length>0,reasons:n}}function yn(e,t){try{return e()}catch{return t}}var Hr=220,su=110,cu=110,Kt=86,Zi=135,lu=405,U=e=>e.toFixed(1),me=e=>Math.min(100,Math.max(0,e)),vt=e=>typeof e=="number"&&Number.isFinite(e);function bt(e,t){let n=(Zi+(lu-Zi)*(me(e)/100))*Math.PI/180;return{x:su+t*Math.cos(n),y:cu+t*Math.sin(n)}}function Vr(e,t,n=Kt){let r=bt(e,n),o=bt(t,n),a=(me(t)-me(e))*2.7>180?1:0;return`M${U(r.x)} ${U(r.y)} A${n} ${n} 0 ${a} 1 ${U(o.x)} ${U(o.y)}`}function du(e,t,n){let r=vt(e)?me(e):null,o=vt(t)&&t>0?me(t):null,a=[];for(let c=0;c<=50;c+=1){let l=c*2,d=l%10===0,u=bt(l,Kt+9),h=bt(l,Kt+(d?20:15));a.push({at:l,major:d,lit:r!==null&&l<=r,x1:u.x,y1:u.y,x2:h.x,y2:h.y})}let i=null;if(r!==null&&vt(n)){let c=o===null?me(n):Math.min(me(n),o);c>r&&(i=c)}let s=null;if(o!==null){let c=bt(o,Kt),l=bt(o,Kt+26);s={line:{x1:c.x,y1:c.y,x2:l.x-6,y2:l.y},box:{x:l.x-8,y:l.y-11,width:30,height:22},text:{x:l.x+7,y:l.y},label:String(Math.round(o))}}return{level:r,target:o,predictedEnd:i,ticks:a,track:Vr(0,100),fill:r!==null&&r>0?Vr(0,100):null,predicted:r!==null&&i!==null?Vr(r,i):null,flag:s}}function es(e,t,n,r=Hr){let o=du(e,t,n),a=[];for(let i of o.ticks)a.push(`<line class="ecco-gauge__tick" x1="${U(i.x1)}" y1="${U(i.y1)}" x2="${U(i.x2)}" y2="${U(i.y2)}"${i.major?" data-major":""}${i.lit?" data-lit":""}/>`);if(a.push(`<path class="ecco-gauge__track" d="${o.track}" pathLength="100"/>`),o.predicted!==null&&o.level!==null&&o.predictedEnd!==null&&a.push(`<path class="ecco-gauge__pred" d="${o.predicted}" pathLength="${U(o.predictedEnd-o.level)}"/>`),o.fill!==null&&o.level!==null&&a.push(`<path class="ecco-gauge__fill" d="${o.fill}" pathLength="100" style="--ecco-p:${U(o.level)}"/>`),o.flag){let i=o.flag;a.push(`<line class="ecco-gauge__flag-line" x1="${U(i.line.x1)}" y1="${U(i.line.y1)}" x2="${U(i.line.x2)}" y2="${U(i.line.y2)}"/><rect class="ecco-gauge__flag-box" x="${U(i.box.x)}" y="${U(i.box.y)}" width="${i.box.width}" height="${i.box.height}" rx="11"/><text class="ecco-gauge__flag-text" x="${U(i.text.x)}" y="${U(i.text.y)}">${Zn(i.label)}</text>`)}return`<svg viewBox="0 0 ${Hr} ${Hr}" data-size="${Math.round(r)}" aria-hidden="true" focusable="false">${a.join("")}</svg>`}var et=21,we=24;function ts(e,t,n){let r=vt(e)?me(e):null,o=vt(t)&&t>0?me(t):null,a=[`<circle class="ecco-ring__track" cx="${we}" cy="${we}" r="${et}" pathLength="100"/>`];if(r!==null&&vt(n)&&n>r){let i=o===null?me(n):Math.min(me(n),o);i>r&&a.push(`<circle class="ecco-ring__pred" cx="${we}" cy="${we}" r="${et}" pathLength="100" style="--ecco-p:${U(r)};--ecco-pred:${U(i)}"/>`)}if(r!==null&&r>0&&a.push(`<circle class="ecco-ring__fill" cx="${we}" cy="${we}" r="${et}" pathLength="100" style="--ecco-p:${U(r)}"/>`),o!==null){let i=o/100*2*Math.PI,s=we+(et-3)*Math.cos(i),c=we+(et-3)*Math.sin(i),l=we+(et+3)*Math.cos(i),d=we+(et+3)*Math.sin(i);a.push(`<line class="tick" x1="${U(s)}" y1="${U(c)}" x2="${U(l)}" y2="${U(d)}"/>`)}return`<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false">${a.join("")}</svg>`}var uu=["moon","bolt","clock","check","alert","info","chevron","target","gauge","calendar","sliders","undo","lock","plug","battery","stop","leaf"],jt=()=>f`${Ke(Bo(uu))}`,be=(e,t)=>f`${Ke(an(e,t?{size:t}:{}))}`;function Gr(e){switch(e){case"ok":return"ecco-t-ok";case"info":return"ecco-t-info";case"warn":return"ecco-t-warn";case"alert":return"ecco-t-alert";case"neutral":return"ecco-t-neutral";default:return"ecco-a-gentle"}}function rs(e){return f`<span class="ecco-pill ecco-pill--sm ${Gr(e.tone)} ${e.live?"ecco-pill--live":""}" data-pill=${e.state}>${e.live?f`<span class="ecco-pill__dot"></span>`:m}${e.pill}</span>`}function pu(e){let t=e.figure;return t.state==="estimate"?f`<span class="ecco-value" data-state="estimate"><span class="ecco-value__n">${t.n}</span></span>`:t.unit?f`${t.n}<span class="ecco-unit">${t.unit}</span>`:f`${t.n}`}var fu=e=>`${e.label}: ${e.figure.text}. ${e.kind}.`;function tt(e,t,n=!0){return f`<div class="ecco-metric ${n?"ecco-metric--lg":""} ${e.na?"ecco-metric--na":""}" data-fig=${t} data-fig-state=${e.figure.state} aria-label=${fu(e)}>
    <div class="ecco-metric__top"><span class="ecco-metric__label">${e.label}</span><span class="ecco-kind">${e.kind}</span></div>
    <div class="ecco-metric__value">${pu(e)}</div>
    <div class="ecco-metric__sub">${e.sub}</div>
  </div>`}function zr(e){return f`<div class="ecco-metric ecco-metric--na" data-fig="cost" aria-label=${`${e.label}: ${e.value}. ${e.sub}.`}>
    <div class="ecco-metric__top"><span class="ecco-metric__label">${e.label}</span><span class="ecco-kind">${p.kind.estimate}</span></div>
    <div class="ecco-metric__value">${e.value}</div>
    <div class="ecco-metric__sub">${e.sub}</div>
  </div>`}function kn(e){return e.length?f`<div class="ecco-chips" data-chips>${e.map(t=>f`<span class="ecco-chip ${t.tone==="advice"?"ecco-chip--tone ecco-a-gentle":t.tone==="warn"?"ecco-chip--tone ecco-t-warn":""}" data-chip=${t.tone}>${t.text}</span>`)}</div>`:m}function Br(e,t,n){let r=e.levelPct;return f`<div class="ecco-gauge ecco-a-gentle ${e.grey?"ecco-gauge--grey":""}" data-gauge data-grey=${e.grey?"1":"0"} data-dim=${e.dim?"1":"0"} data-frozen=${e.frozen?"1":"0"} role="img" aria-label=${e.aria}
    style=${`--ecco-p:${r===null?0:r.toFixed(1)}`}>
    ${Ke(es(r,e.targetPct,e.predictedPct,t))}
    <div class="ecco-gauge__label"><span class="ecco-gauge__value">${r===null?p.dashes:f`${Math.round(r)}<span class="ecco-unit">%</span>`}</span><span class="ecco-gauge__cap">${e.cap?`${e.cap}. `:""}${e.caption}</span></div>
    <span class="ecco-sr">${n}</span>
  </div>`}function os(e){let t=e.levelPct;return f`<div class="ecco-ring ecco-ring--target ecco-ring--lg ecco-a-gentle" data-ring data-grey=${e.grey?"1":"0"} data-dim=${e.dim?"1":"0"} role="img" aria-label=${e.aria} style=${`--ecco-ring-size:96px;--ecco-ring-w:5.5;--ecco-p:${t===null?0:t.toFixed(1)}`}>
    ${Ke(ts(t,e.targetPct,e.predictedPct))}
    <div class="ecco-ring__label"><span class="ecco-ring__value">${t===null?p.dashes:`${Math.round(t)} %`}</span></div>
  </div>`}var ns=e=>e==="l"?"ecco-win__lab--l":e==="r"?"ecco-win__lab--r":"";function Sn(e,t,n=!0){let r=e.n??e.a,o=e.p??r,a=e.d??e.b,i=[`Charging window ${e.startLabel} to ${e.endLabel}`,e.nowLabel,e.estLabel,e.finishByLabel,e.opensLabel].filter(Boolean).join(", ");return f`<div class="ecco-rail"><div class="ecco-win ${e.dim?"ecco-win--dim":""}" data-rail=${e.phase} role="img" aria-label=${i} style=${`--a:${e.a};--b:${e.b};--n:${r};--p:${o};--d:${a}`}>
    ${t?f`<div class="ecco-win__ticks">${e.ticks.map(s=>f`<i style=${`--at:${s}`}></i>`)}</div>`:m}
    <div class="ecco-win__track">
      <span class="ecco-win__open"></span><span class="ecco-win__done"></span>${e.p!==null?f`<span class="ecco-win__pred"></span>`:m}
      ${e.n!==null&&e.nowLabel?f`<span class="ecco-win__mk ecco-win__now" style=${`--at:${e.n}`}><span class="ecco-win__lab ${ns(e.place.now)}">${e.nowLabel}</span></span>`:m}
      ${e.est!==null&&e.estLabel?f`<span class="ecco-win__mk ecco-win__est" style=${`--at:${e.est}`}>${e.place.est?f`<span class="ecco-win__lab ecco-win__lab--${e.place.est.side} ${ns(e.place.est.anchor)}">${e.estLabel}</span>`:m}</span>`:m}
      ${e.d!==null&&e.finishByLabel?f`<span class="ecco-win__mk ecco-win__dead" style=${`--at:${e.d}`}>${e.place.finishBy?f`<span class="ecco-win__lab ecco-win__lab--r ecco-win__lab--above">${e.finishByLabel}</span>`:m}</span>`:m}
      <span class="ecco-win__edge" style="left:0">${e.startLabel}</span><span class="ecco-win__edge" style="right:0">${e.endLabel}</span>
    </div>
  </div>${n&&e.opensLabel?f`<p class="ecco-ctl__note" data-opens style="margin:0">${e.opensLabel}</p>`:m}</div>`}function Kr(e){return e.visible?f`<div class="ecco-meter" data-meter="visible">
    <div class="ecco-meter__row"><span>${p.meter.label}</span><span><b>${e.valueText}</b>${e.setByYou?f` <i>${p.meter.setByYou}</i>`:m}</span></div>
    <div class="ecco-meter__bar" role="img" aria-label=${e.valueText}><span class="ecco-meter__fill" style=${`--ecco-v:${e.fillPct}`}></span><span class="ecco-meter__limit"></span></div>
    <p class="ecco-ctl__note" data-meter-note>${p.meter.note}</p>
  </div>`:f`<div class="ecco-meter" data-meter="hidden"><div class="ecco-meter__row"><span>${p.meter.label}</span><span data-meter-why>${e.hiddenWhy}</span></div></div>`}function jr(e){return f`<div class="ecco-why ecco-a-gentle" data-why>
    <span class="ecco-why__icon">${be("info")}</span>
    <div class="ecco-why__text">
      <b class="ecco-eyebrow">${p.why.title}</b>
      <p data-why-1 style="margin:2px 0 0">${e.layer1}</p>
      ${e.hasMore?f`<details class="ecco-details" ?open=${e.open} data-why-more>
            <summary>${p.why.assumptionsTitle}</summary>
            <div class="ecco-details__body">
              ${e.layer2.map(t=>f`<p data-why-2 style="margin:4px 0">${t}</p>`)}
              ${e.layer3.map(t=>f`<p data-why-3 style="margin:4px 0">${t}</p>`)}
              ${e.assumptions?f`<p data-why-assume class="ecco-ctl__note" style="margin:4px 0">${e.assumptions}</p>`:m}
            </div>
          </details>`:m}
    </div>
  </div>`}function En(e,t,n,r,o){let a=e.model.hero;return e.cfg.surface!=="flat"?f`<section class="ecco-dock ecco-scope ${t} ${n?"ecco-dock--live":""}" data-view=${r} data-state=${a.state}>${jt()}${o}</section>`:f`<ha-card class="ecco-card ecco-scope ${t}" data-view=${r} data-state=${a.state}>${jt()}${o}</ha-card>`}var qr=e=>e.model.hero.tone==="alert"?"ecco-t-alert":"ecco-a-gentle";function Xr(e,t,n){let r=e.model.hero;return f`<header class="ecco-dock__head">
    <span class="ecco-icon-badge ecco-icon-badge--tint">${be(r.state==="stopped"||r.state==="fault"?"alert":"moon")}</span>
    <div class="ecco-dock__titles"><span class="ecco-eyebrow">${t}</span><h3 class="ecco-dock__title" data-headline>${n}</h3></div>
    ${rs(r)}
  </header>`}function hu(e,t,n,r){return n?f`<a class="ecco-btn ecco-btn--tonal" href=${n} data-link=${r} @click=${o=>{o.preventDefault(),e.on.navigate(n)}}>${t}</a>`:m}function as(e){let t=e.model.hero;return f`
    ${t.detail?f`<p class="ecco-dock__text" data-detail style="margin:0 0 8px">${t.detail}</p>`:m}
    ${t.note?f`<div class="ecco-held" data-note>${be("info")}<span>${t.note}</span></div>`:m}
    ${t.refusal?f`<div class="ecco-refuse" data-refusal>${be("alert")}<span>${t.refusal}</span></div>`:m}
  `}function gu(e){if(!e.sheet.open)return m;let t=e.sheet;return f`<div class="ecco-timebox" data-sheet>
    <label class="ecco-field"><span class="ecco-field__k">${p.controls.manualTarget}</span>
      <input class="ecco-input" type="number" min="0" max="100" step="1" inputmode="numeric" data-sheet-target .value=${t.target} @input=${n=>e.on.setSheetTarget(n.target.value)} />
    </label>
    <label class="ecco-field"><span class="ecco-field__k">${p.controls.manualFinish}</span>
      <input class="ecco-input" type="time" data-sheet-finish .value=${t.finish} @input=${n=>e.on.setSheetFinish(n.target.value)} />
    </label>
    <p class="ecco-ctl__note" data-sheet-note>${p.controls.manualSheetNote}</p>
    <p class="ecco-ctl__note" data-sheet-edits>${e.model.change.words}</p>
    ${t.error?f`<div class="ecco-refuse" data-sheet-error>${be("alert")}<span>${t.error}</span></div>`:m}
    <div class="ecco-ctl"><button class="ecco-btn ecco-btn--primary" type="button" data-sheet-save @click=${()=>e.on.saveSheet()}>${p.controls.save}</button>
      <button class="ecco-btn" type="button" data-sheet-cancel @click=${()=>e.on.closeSheet()}>${p.controls.cancelEdit}</button></div>
  </div>`}function is(e,t){let n=e.model,r=n.change,o=n.skip,a=e.cfg.settings_path,i=["planned","planned_not_ready","skipped","held_off","no_plan","off","target_reached","window_over"].includes(n.hero.state);return f`<div class="ecco-ctl" data-controls>
    ${i?r.kind==="edit"?f`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="edit" aria-expanded=${e.sheet.open?"true":"false"} @click=${()=>e.sheet.open?e.on.closeSheet():e.on.openSheet()}>${r.label}</button>`:a?f`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="navigate" @click=${()=>e.on.navigate(a)}>${r.label}</button>`:f`<p class="ecco-ctl__note" data-change-target="text">${r.label}</p>`:m}
    ${o.offered?f`<button class="ecco-btn" type="button" data-skip=${o.mode} ?disabled=${o.mode==="blocked"} @click=${()=>e.on.skip()}>${o.label}</button>`:m}
    ${o.reason?f`<p class="ecco-ctl__note" data-skip-reason>${o.reason}</p>`:m}
    ${o.offered&&o.mode!=="blocked"&&n.hero.state!=="skipped"?f`<p class="ecco-ctl__note" data-skip-note>${p.controls.skipNote}</p>`:m}
    ${t?f`<p class="ecco-ctl__note" data-pointer>${p.controls.stopPointer} ${p.controls.settingsNote}</p>`:m}
  </div>
  ${gu(e)}`}function mu(e){let t=e.model,n=t.hero.state,r=["planned","planned_not_ready","skipped","held_off","no_plan","off"].includes(n),o=t.change.kind==="edit"?e.cfg.gentle_path:e.cfg.settings_path,a=t.skip;return!r&&!a.offered?m:f`<div class="ecco-ctl" data-controls>
    ${r&&o?f`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="navigate" @click=${()=>e.on.navigate(o)}>${t.change.label}</button>`:m}
    ${a.offered?f`<button class="ecco-btn" type="button" data-skip=${a.mode} ?disabled=${a.mode==="blocked"} @click=${()=>e.on.skip()}>${a.label}</button>`:m}
    ${a.reason?f`<p class="ecco-ctl__note" data-skip-reason>${a.reason}</p>`:m}
  </div>`}function bu(e,t){let n=e.model.hero,r=e.cfg.gauge==="dock"&&e.sceneGauge!==!0;return f`
    ${as(e)}
    <div class="gentle-top" data-gentle-top>
      ${r?Br(n.gauge,e.gaugeSize,n.headline):m}
      <div class="ecco-metrics ecco-metrics--3 gentle-figures" data-figures>
        ${tt(n.figures.power,"power")}${tt(n.figures.finish,"finish")}${tt(n.figures.target,"target")}
      </div>
    </div>
    ${kn(n.chips)}
    ${n.rail?Sn(n.rail,!0):m}
    ${Lo(f,m,t.head,f`${n.why.visible?jr(n.why):m}${n.cost?zr(n.cost):m}`,t.onToggle)}
    ${Kr(n.meter)}
    ${is(e,!0)}
  `}function ss(e){if(e.fold)return bu(e,e.fold);let t=e.model.hero,n=e.cfg.gauge==="dock"&&e.sceneGauge!==!0;return f`
    ${as(e)}
    <div class="gentle-top" data-gentle-top>
      ${n?Br(t.gauge,e.gaugeSize,t.headline):m}
      <div class="ecco-metrics ecco-metrics--3 gentle-figures" data-figures>
        ${tt(t.figures.power,"power")}${tt(t.figures.finish,"finish")}${tt(t.figures.target,"target")}
      </div>
    </div>
    ${kn(t.chips)}
    ${t.rail?Sn(t.rail,!0):m}
    ${t.why.visible?jr(t.why):m}
    ${t.cost?zr(t.cost):m}
    ${Kr(t.meter)}
    ${is(e,!0)}
  `}function cs(e){let t=e.model.hero;return En(e,qr(e),t.live,"gentle",f`${Xr(e,p.eyebrowGentle,t.headline)}${ss(e)}`)}var vu=["planned","charging","reduced"];function ls(e){let t=e.model.hero,n=t.tonight,r=[t.why.layer1,t.why.layer2[0]].filter(Boolean).slice(0,2).join(" ");return En(e,qr(e),t.live,"tonight",f`${Xr(e,p.eyebrowTonight,t.tonightHeadline)}
      ${t.note?f`<div class="ecco-held" data-note>${be("info")}<span>${t.note}</span></div>`:m}
      <div class="tonight-row" data-tonight-row>
        ${os(t.gauge)}
        <div class="tonight-fig ${n.na?"ecco-metric--na":""}" data-tonight-fig aria-label=${`${n.label}: ${n.text}`}>
          <span class="ecco-metric__label">${n.label}</span>
          <span class="ecco-metric__value tonight-value">${n.estimate?f`<span class="ecco-value" data-state="estimate"><span class="ecco-value__n">${n.text.replace(/^~/,"")}</span></span>`:n.text}</span>
          <span class="ecco-metric__sub">${n.sub}</span>
          ${n.estimate?f`<span class="ecco-kind">${p.kind.estimate}</span>`:m}
        </div>
      </div>
      ${t.rail?Sn(t.rail,!1,!1):m}
      ${t.detail&&!vu.includes(t.state)?f`<p class="ecco-dock__text" data-detail style="margin:0 0 8px">${t.detail}</p>`:m}
      ${t.why.visible&&r?f`<p class="ecco-dock__text" data-why-short style="margin:0 0 8px">${r}</p>`:m}
      ${kn(t.chips.filter(o=>!o.text.startsWith("Window ")))}
      ${mu(e)}
      ${hu(e,p.controls.openGentle,e.cfg.gentle_path,"open-gentle")}`)}function ds(e){let t=e.model.hero;return f`<div class="ecco-field" data-gentle-row><div class="ecco-field__row"><span class="ecco-field__k">${p.eyebrowGentle}</span></div>
      <span class="ecco-field__v" style="font-size:var(--ecco-fs-sm)" data-summary>${t.summary}</span></div>
    <div class="ecco-master__slot" data-slot="free-power" data-slot-state=${e.slot?"provided":"empty"}>${e.slot?e.slotContent:m}</div>
    ${t.refusal?f`<div class="ecco-refuse" data-refusal>${be("alert")}<span>${t.refusal}</span></div>`:m}`}function us(e){let t=e.model.hero,n=t.master,r=e.masterOpen,o=f`<div class="ecco-master__head">
      <span class="ecco-icon-badge ecco-master__b">${be("leaf")}</span>
      <p class="ecco-master__title">${p.master.title}</p>
      <div class="ecco-master__main"><p class="ecco-master__headline" data-headline>${n.headline}</p><p class="ecco-master__sub" data-sub>${n.sub}</p></div>
      <div class="ecco-master__ctl"><span class="ecco-pill ecco-pill--sm ${t.tone==="alert"||t.tone==="warn"?Gr(t.tone):t.live?"ecco-a-gentle ecco-pill--live":"ecco-a-free"}" data-pill=${t.state}>${t.live?f`<span class="ecco-pill__dot"></span>`:m}${n.pill}</span><button class="ecco-master__x" type="button" aria-expanded=${r?"true":"false"} aria-label=${r?p.master.close:p.master.open} data-master-toggle @click=${()=>e.on.toggleMaster()}>${be("chevron")}</button></div>
    </div>
    ${r?f`<div class="ecco-master__body" data-master-body>${ds(e)}</div>`:m}`,a="ecco-a-free ecco-master";return e.cfg.surface!=="flat"?f`<section class="ecco-dock ecco-scope ${a}" data-view="master" data-state=${t.state} ?data-open=${r}>${jt()}${o}</section>`:f`<ha-card class="ecco-card ecco-scope ${a}" data-view="master" data-state=${t.state} ?data-open=${r}>${jt()}${o}</ha-card>`}function ps(e){let t=e.model.hero;return En(e,qr(e),t.live,"full",f`${Xr(e,p.eyebrowGentle,t.headline)}${ss(e)}
      <div class="ecco-master__body" data-master-body style="border-top:1px solid var(--ecco-hairline);margin-top:12px;padding-top:12px">
        <p class="ecco-master__headline" data-master-headline>${t.master.headline}</p>
        ${ds(e)}
      </div>`)}var Yr=e=>{let t=e?.target;return typeof t?.value=="string"?t.value:""};function _u(e,t){let n=t.mode==="Auto";return f`
    <div class="ecco-field" data-setting="mode">
      <div class="ecco-field__row"><span class="ecco-field__k">${p.settings.mode}</span></div>
      <div class="ecco-seg" role="radiogroup" aria-label=${p.settings.mode}>
        ${La.map(r=>f`<button type="button" class="ecco-seg__opt" role="radio" aria-checked=${t.mode===r?"true":"false"} data-mode=${r} @click=${()=>e.on.setting(Fa(r))}>${r==="Auto"?p.settings.modeAuto:p.settings.modeManual}</button>`)}
      </div>
      <span class="ecco-ctl__note">${p.settings.modeHint}</span>
      ${t.modeReadable?m:f`<span class="ecco-ctl__note" data-mode-note>${p.settings.modeUnreadable}</span>`}
    </div>
    <div class="ecco-field" data-setting="current">
      <div class="ecco-field__row"><span class="ecco-field__k">${p.settings.current}</span>
        ${n?f`<span class="ecco-field__v" data-auto-current>${t.autoCurrent!==null?`${t.autoCurrent} A, ${p.settings.currentAuto}`:p.settings.currentWaiting}</span>`:f`<select class="ecco-input" data-input="current" aria-label=${p.settings.current} @change=${r=>e.on.setting(Wa(Yr(r)))}>
              ${t.manualCurrent===null?f`<option value="" selected disabled>${p.settings.currentNotSet}</option>`:m}
              ${Ha().map(r=>f`<option value=${String(r)} ?selected=${r===t.manualCurrent}>${r} A</option>`)}
            </select>`}
      </div>
      <span class="ecco-ctl__note">${p.settings.currentRange}</span>
    </div>
    <div class="ecco-field" data-setting="target">
      <div class="ecco-field__row"><span class="ecco-field__k">${p.settings.target}</span>
        <input class="ecco-input" type="number" min="0" max="100" step="1" inputmode="numeric" data-input="target" aria-label=${p.settings.target} .value=${t.targetSoc===null?"":String(t.targetSoc)} @change=${r=>e.on.setting(fn(Yr(r)))} />
      </div>
      <span class="ecco-ctl__note">${p.settings.targetHint}</span>
    </div>
    <div class="ecco-field" data-setting="finish">
      <div class="ecco-field__row"><span class="ecco-field__k">${p.settings.finish}</span>
        <input class="ecco-input" type="time" data-input="finish" aria-label=${p.settings.finish} .value=${t.finishTime??""} @change=${r=>e.on.setting(hn(Yr(r)))} />
      </div>
      <span class="ecco-ctl__note">${p.settings.finishHint}</span>
    </div>
    <p class="ecco-ctl__note" data-settings-status role="status">${p.settings.status}: ${Fe(t.status)??p.statusFallback}</p>
    <p class="ecco-ctl__note" data-settings-rule>${p.settings.rule} ${p.settings.neverStarts}</p>`}function fs(e){let t=e.model.settings,n=f`<header class="ecco-dock__head"><span class="ecco-icon-badge ecco-icon-badge--tint">${be("sliders")}</span>
      <div class="ecco-dock__titles"><span class="ecco-eyebrow">${p.eyebrowGentle}</span><h3 class="ecco-dock__title" data-headline>${p.settings.title}</h3></div></header>
    ${t?_u(e,t):f`<p class="ecco-ctl__note" data-settings-missing>${p.statusFallback}</p>`}`;return En(e,"ecco-a-gentle",!1,"settings",n)}function hs(e,t){if(typeof e=="string")/^[a-z_]+\.[a-z0-9_]+$/.test(e)&&t.push(e);else if(typeof e=="object"&&e!==null)for(let n of Object.values(e))hs(n,t)}var Jr="ecco-charging-card",wu=3e4,xu={tonight:5,gentle:8,master:2,settings:5,full:12},We=class We extends De{constructor(){super(...arguments);this.sceneGauge=null;this.now=()=>Date.now();this.freePowerSlot=typeof We.defaultSlot=="function"?We.defaultSlot():We.defaultSlot;this.dropped=[];this._config=null;this._errors=[p.config.notConfigured];this._hass=null;this._gate=new en([]);this._perf=new rn;this._timer=null;this._model=null;this._gaugeJson="";this._resize=null;this._sheet={open:!1,target:"",finish:"",error:null};this._masterUser=null;this._tick=0;this._width=null;this._foldUser=null;this.widthPx=()=>this._width;this._onGaugeRequest=n=>{n.stopPropagation(),this._gaugeJson="",this._publishGauge()}}static getStubConfig(){return{view:"gentle",device:"ecco_clock_dongle"}}setConfig(n){let r=Ja(n);if(this._errors=r.errors,this._config=r.config,this._model=null,r.config){let o=mn(r.config.device,r.config.gentle),a=[...Object.values(o),...Object.values(F),...Object.values(Q),G.start_script,G.cancel_script,G.last_result,...Object.values(Vt)];for(let i of[1,2,3,4,5,6])for(let s of["time","power","soc","charge"])a.push(`sensor.${r.config.device}_ecco_timezone${i}_${s}`);r.config.plan.reserve&&a.push(r.config.plan.reserve),r.config.plan.battery_soc&&a.push(r.config.plan.battery_soc);for(let i of[r.config.free_power,r.config.schedule,r.config.sources])hs(i,a);this._gate.setIds(a)}this.requestUpdate()}set hass(n){if(this._hass=n,!this._config)return;let r=da(this,n,this._config,this._config.surface),o=this._perf.resolve(this._config.perf,Uo(typeof window>"u"?null:window));pa(this,o),this._gate.update(n.states,[r,o])&&this.requestUpdate()}get hass(){return this._hass}getCardSize(){return xu[this._config?.view??"gentle"]}getGridOptions(){return{columns:"full",rows:"auto"}}get cardModel(){return this._model}get gaugeModel(){return this._model?this._model.hero.gauge:null}connectedCallback(){super.connectedCallback(),this.addEventListener("ecco-scene-gauge-request",this._onGaugeRequest),this.freePowerSlot?.bind?.({requestUpdate:()=>this.requestUpdate()}),this._timer===null&&(this._timer=setInterval(()=>this._tick+=1,wu));let n=this._timer;if(n&&typeof n.unref=="function"&&n.unref(),this._resize===null&&typeof ResizeObserver<"u"){let r=new ResizeObserver(()=>{this._density(),this._measure()});r.observe(this),this._resize=r}this._measure()}disconnectedCallback(){this.removeEventListener("ecco-scene-gauge-request",this._onGaugeRequest),this.freePowerSlot?.dispose?.(),this._timer!==null&&clearInterval(this._timer),this._timer=null,this._resize?.disconnect(),this._resize=null,super.disconnectedCallback()}_measure(){let n=Do(this),r=nn({enabled:!0,widthPx:this._width,forced:!1,userOpen:null})==="plain",o=nn({enabled:!0,widthPx:n,forced:!1,userOpen:null})==="plain";this._width=n,r!==o&&this.requestUpdate()}send(n){let r=this._config;if(!r||!this._hass?.callService)return!1;let o=this.freePowerSlot;if(!yi(n,{view:r.view,slotPredicate:o?s=>yn(()=>o.isCall(s),!1):null}))return this.dropped.push(n),this.dropped.length>20&&this.dropped.shift(),!1;let i=n;return Promise.resolve(this._hass.callService(i.domain,i.service,i.data)).catch(()=>{}),!0}_navigate(n){/^\/[A-Za-z0-9/_-]*$/.test(n)&&(typeof history>"u"||typeof window>"u"||(history.pushState(null,"",n),window.dispatchEvent(new CustomEvent("location-changed",{detail:{replace:!1}}))))}_handlers(){return{navigate:n=>this._navigate(n),openSheet:()=>{let n=this._model?.change;this._sheet={open:!0,target:n?.initialTarget===null||n?.initialTarget===void 0?"":String(n.initialTarget),finish:n?.initialFinish??"",error:null},this.requestUpdate()},closeSheet:()=>{this._sheet={...this._sheet,open:!1,error:null},this.requestUpdate()},setSheetTarget:n=>{this._sheet={...this._sheet,target:n}},setSheetFinish:n=>{this._sheet={...this._sheet,finish:n}},saveSheet:()=>{let n=_i(this._sheet.target,this._sheet.finish);if(!n.ok){this._sheet={...this._sheet,error:n.error},this.requestUpdate();return}let r=0;for(let o of n.calls)this.send(o)&&(r+=1);this._sheet=r===n.calls.length?{open:!1,target:"",finish:"",error:null}:{...this._sheet,error:"The settings could not be sent."},this.requestUpdate()},skip:()=>{let n=this._model?.skip.call;n&&this.send(n)},toggleMaster:()=>{this._masterUser=!this._masterOpen(),this.requestUpdate()},setting:n=>{n&&this.send(n)}}}_slotContext(n,r,o){let a=this._config;return{states:n,nowMs:r,tz:o,send:i=>this.send(i),config:a}}_masterOpen(){if(this._masterUser!==null)return this._masterUser;let n=this._model?.hero,r=this.freePowerSlot,o=this._config,a=this._hass,i=!1;if(r?.wantsOpen&&o&&a&&this._model){let s=o.time_zone??a.config?.time_zone??"UTC";i=yn(()=>r.wantsOpen?.(this._slotContext(a.states,this.now(),s))===!0,!1)}return(n?.master.autoOpen??!1)||i}_errorCard(n){return f`<ha-card class="ecco-card ecco-scope"><div class="ecco-banner ecco-banner--note" role="alert" data-config-error><div class="ecco-banner__body">
      <p class="ecco-banner__title">${p.config.title}</p>${n.map(r=>f`<p class="ecco-banner__text">${r}</p>`)}</div></div></ha-card>`}render(){let n=this._config;if(!n)return this._errorCard(this._errors);let r=this._hass;if(!r)return this._errorCard([p.config.waiting]);let o=n.time_zone??r.config?.time_zone;if(!o||!hi(o))return this._errorCard([p.config.zone]);let a=this.now(),i=Ji(n,r.states,a,o);this._model=i;let s=this.freePowerSlot,c=s&&(n.view==="master"||n.view==="full")?yn(()=>s.render(this._slotContext(r.states,a,o)),m):null,l={cfg:n,model:i,sheet:this._sheet,masterOpen:n.view==="full"?!0:this._masterOpen(),on:this._handlers(),slot:s,slotContent:c,gaugeSize:220,sceneGauge:this.sceneGauge==="on",fold:this._whyFold(n,i)};switch(n.view){case"tonight":return ls(l);case"master":return us(l);case"settings":return fs(l);case"full":return ps(l);default:return cs(l)}}_whyFold(n,r){if(n.phone_fold!==!0||n.view!=="gentle"&&n.view!=="full"||!r.hero.why.visible)return null;let o=Qi(r.hero,r.inputs),a=nn({enabled:!0,widthPx:this.widthPx(),forced:o.forced,userOpen:this._foldUser});return a==="plain"?null:{head:{id:"why",mode:a,title:p.whyFold.title,hint:p.whyFold.hint,status:a==="held"?p.whyFold.held:r.hero.why.layer1},onToggle:()=>{this._foldUser=$o(this._foldUser,a),this.requestUpdate()}}}_density(){let n=this._config;if(!n)return;let r=this.clientWidth;ua(this,n.wall,typeof r=="number"&&r>0?r:null)}updated(n){this._density(),this._publishGauge()}_publishGauge(){let n=this._model?.hero.gauge;if(!n)return;let r=JSON.stringify(n);r!==this._gaugeJson&&(this._gaugeJson=r,this.dispatchEvent(new CustomEvent("ecco-gauge-model",{detail:n,bubbles:!0,composed:!0})))}};We.properties={_sheet:{state:!0},_masterUser:{state:!0},_tick:{state:!0},sceneGauge:{type:String,attribute:"data-scene-gauge"}},We.defaultSlot=null,We.styles=[it(Ro),it(Co),oa,it(Fo),yt`
      :host { display: block; }
      .gentle-top { display: flex; flex-wrap: wrap; gap: var(--ecco-s-4); align-items: center; justify-content: center; margin-bottom: var(--ecco-s-3); }
      .gentle-top .ecco-gauge { --ecco-gauge-size: 220px; }
      @container (max-width: 459px) { .gentle-top .ecco-gauge { --ecco-gauge-size: 190px; } }
      .gentle-figures { flex: 1 1 260px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
      @container (min-width: 380px) { .gentle-figures { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
      .gentle-top + .ecco-chips, .ecco-chips { margin: var(--ecco-s-2) 0; }
      .ecco-rail { margin: var(--ecco-s-3) 0; }
      .ecco-rail > .ecco-win { margin: 0; }
      .ecco-why, .ecco-meter, .ecco-metric[data-fig="cost"] { margin: var(--ecco-s-3) 0; }
      .ecco-metric[data-fig="cost"] { max-width: 260px; }
      .ecco-ctl { margin-top: var(--ecco-s-3); }
      .tonight-row { display: flex; align-items: center; gap: var(--ecco-s-4); margin-bottom: var(--ecco-s-2); }
      .tonight-fig { display: grid; gap: 2px; min-width: 0; }
      .tonight-value { font-size: clamp(30px, 9cqi, 40px); font-weight: var(--ecco-fw-num); letter-spacing: var(--ecco-ls-num); line-height: 1.1; font-variant-numeric: tabular-nums; }
      .tonight-fig.ecco-metric--na .tonight-value { font-size: clamp(20px, 6cqi, 28px); color: var(--ecco-state-unknown); overflow-wrap: anywhere; }
      .ecco-input { min-height: var(--ecco-tap); min-width: 88px; padding: 0 12px; border-radius: var(--ecco-r-field); border: 1px solid var(--ecco-border-strong); background: var(--ecco-tile); color: var(--ecco-text); font: inherit; }
      .ecco-master__slot:empty { display: none; }
      [data-view="settings"] .ecco-field { margin: 0 0 var(--ecco-s-4); }
      [data-view="settings"] .ecco-ctl__note { margin: 0 0 var(--ecco-s-3); }
      .ecco-why .ecco-details > summary { min-height: var(--ecco-tap); display: flex; align-items: center; cursor: pointer; }
      a.ecco-btn { text-decoration: none; }
      .ecco-gauge--grey .ecco-gauge__label { color: var(--ecco-text-2); }
      /* a grey or dim state tints the drawing only, never the words: no opacity on anything that carries text */
      .ecco-gauge[data-grey="1"] > svg, .ecco-ring[data-grey="1"] > svg { filter: grayscale(1); }
      .ecco-gauge[data-dim="1"] > svg, .ecco-ring[data-dim="1"] > svg { filter: saturate(0.55); }
      .ecco-gauge__tick { opacity: 1; }
      /* the unit beside a large figure is read as body text (7 : 1): the full text colour, not the quiet one */
      .ecco-metric__value .ecco-unit { color: var(--ecco-text); }
      :host([data-ecco-density="wall"]) .ecco-metric__value .ecco-unit { font-size: max(0.6em, 28px); }
      /* a control that cannot be used is a quiet outlined tile with its words still readable, never a faded one (UI_SPEC I12) */
      .ecco-ctl > .ecco-btn[disabled] { opacity: 1; background: transparent; border-style: dashed; color: var(--ecco-text-2); }
      .ecco-win--dim .ecco-win__track { filter: saturate(0.4); }
      /* 11 px caps need 0.06em of tracking (UI_SPEC 6.3): the small pill is made to the rule */
      .ecco-pill--sm { letter-spacing: 0.08em; }
      /* a control may wrap its words and never spills out of its cell */
      .ecco-ctl > .ecco-btn { box-sizing: border-box; min-width: 0; white-space: normal; height: auto; min-height: var(--ecco-tap); padding-block: 8px; }
      @container (max-width: 459px) { .ecco-ctl { grid-template-columns: minmax(0, 1fr); } }
    `];var Yt=We;typeof customElements<"u"&&!customElements.get(Jr)&&customElements.define(Jr,Yt);if(typeof window<"u"){let e=window;e.customCards=[...e.customCards??[],{type:Jr,name:p.cardName,description:p.config.pickerDescription}]}function Qr(e){return e.armed===!0?"armed":"hidden"}function gs(e){return!!e&&/^REJECTED/i.test(e.trim())}function ms(e){return!!e&&/^BLOCKED/i.test(e.trim())}function bs(e){return e===!0}function vs(e,t){return e==="ready"&&t==="armed"?"scheduled":e}function _s(e){return{domain:"input_boolean",service:"turn_on",data:{entity_id:e}}}function ws(e){return{domain:"script",service:"turn_on",data:{entity_id:e}}}function xs(e,t){return{domain:"input_datetime",service:"set_datetime",data:{entity_id:e,datetime:t}}}function ys(e,t){return{domain:"input_number",service:"set_value",data:{entity_id:e,value:t}}}function ks(e,t){return t===null||!Number.isFinite(t)||t<=0?e:Math.min(e,t)}var yu=3e4,ku=1440,Su=10,Eu=90,Zr=(e,t,n)=>({domain:e,service:t,data:n});function Ss(e,t){return Zr("switch",t?"turn_off":"turn_on",{entity_id:e})}function Es(e){return Zr("button","press",{entity_id:e})}function Mn(e,t){return Zr("number","set_value",{entity_id:e,value:t})}function An(e,t){if(e==="free_power")return t.free_power?Es(t.free_power.start):null;let n=t.dump_to_grid?.guarded_start;return typeof n=="string"&&n!==""?Ka(n):null}function Ms(e,t){let n=e==="free_power"?t.free_power?.end_restore:t.dump_to_grid?.end_restore;return n?Es(n):null}var As=e=>_s(e),Ts=e=>ws(e),Rs=(e,t)=>xs(e,t),Tn=(e,t)=>ys(e,t);function xe(e,t){return typeof t!="number"||!Number.isFinite(t)||!Number.isInteger(t)?!1:e==="power"?t>=0&&t<=yu:e==="duration"?t>=1&&t<=ku:t>=Su&&t<=Eu}var Ue=(e,t)=>{let n=Object.keys(e);return n.length===t.length&&t.every(r=>n.includes(r))},Y=(e,t,n)=>typeof e=="string"&&typeof t=="string"&&t!==""&&e===t&&e.startsWith(n+"."),Mu=/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/;function Rn(e,t){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let n=e;if(!Ue(n,["domain","service","data"])||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let r=n.data,o=t.free_power,a=t.dump_to_grid,i=t.schedule,s=a?.schedule;switch(`${String(n.domain)}.${String(n.service)}`){case"switch.turn_on":case"switch.turn_off":return Ue(r,["entity_id"])&&(Y(r.entity_id,o?.write_enable,"switch")||Y(r.entity_id,a?.write_enable,"switch"));case"button.press":{if(!Ue(r,["entity_id"]))return!1;let l=r.entity_id;return Y(l,o?.start,"button")||Y(l,o?.end_restore,"button")||Y(l,a?.end_restore,"button")}case"script.turn_on":{if(!Ue(r,["entity_id"]))return!1;let l=r.entity_id,d=a?.guarded_start;return typeof d=="string"&&/^script\.[a-z0-9_]+$/.test(d)&&Y(l,d,"script")||Y(l,i?.cancel,"script")||Y(l,s?.cancel,"script")}case"number.set_value":{if(!Ue(r,["entity_id","value"]))return!1;let l=r.entity_id,d=r.value;return Y(l,o?.max_charge_power,"number")&&xe("power",d)||Y(l,o?.duration,"number")&&xe("duration",d)||Y(l,a?.export_power,"number")&&xe("power",d)||Y(l,a?.stop_soc,"number")&&xe("stop_soc",d)||Y(l,a?.duration,"number")&&xe("duration",d)}case"input_boolean.turn_on":return Ue(r,["entity_id"])&&(Y(r.entity_id,i?.armed,"input_boolean")||Y(r.entity_id,s?.armed,"input_boolean"));case"input_datetime.set_datetime":{if(!Ue(r,["entity_id","datetime"]))return!1;let l=r.datetime;return typeof l=="string"&&Mu.test(l)&&(Y(r.entity_id,i?.start,"input_datetime")||Y(r.entity_id,s?.start,"input_datetime"))}case"input_number.set_value":{if(!Ue(r,["entity_id","value"]))return!1;let l=r.entity_id,d=r.value;return Y(l,i?.power,"input_number")&&xe("power",d)||Y(l,i?.duration,"input_number")&&xe("duration",d)||Y(l,s?.power,"input_number")&&xe("power",d)||Y(l,s?.stop_soc,"input_number")&&xe("stop_soc",d)||Y(l,s?.duration,"input_number")&&xe("duration",d)}default:return!1}}var Cs={now:()=>Date.now(),setTimeout:(e,t)=>globalThis.setTimeout(e,t),clearTimeout:e=>globalThis.clearTimeout(e)},Os=4e3,eo=class{constructor(t=Os,n=Cs){W(this,"timeoutMs");W(this,"sched");W(this,"armedAt",null);W(this,"timer");W(this,"lastState");W(this,"onChange");this.timeoutMs=t,this.sched=n}get confirming(){return this.armedAt!==null&&this.sched.now()-this.armedAt<=this.timeoutMs}press(){return this.confirming?(this.reset(!1),"confirmed"):(this.clearTimer(),this.armedAt=this.sched.now(),this.timer=this.sched.setTimeout(()=>{this.timer=void 0,this.armedAt=null,this.onChange?.()},this.timeoutMs),"armed")}reset(t=!0){let n=this.armedAt!==null;this.clearTimer(),this.armedAt=null,n&&t&&this.onChange?.()}observe(t){this.lastState!==void 0&&this.lastState!==t&&this.armedAt!==null&&this.reset(!0),this.lastState=t}dispose(){this.clearTimer(),this.armedAt=null,this.onChange=void 0}clearTimer(){this.timer!==void 0&&this.sched.clearTimeout(this.timer),this.timer=void 0}};function Ns(e=Os,t=Cs){return new eo(e,t)}var Au=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|ACCEPT REFUSED|Recovery Arm first|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,Tu=/DEFERRED/i,Ru=/^(RESTORING|STARTING)/i;function Cn(e){let{active:t,armed:n,operationInProgress:r,snapshotValid:o,statusText:a}=e;return t===null||n===null||r===null||o===null?"unavailable":a&&Au.test(a)?"recovery_attention":a&&Tu.test(a)?"deferred":a&&Ru.test(a)?"busy":t?"active":r?"busy":o?"deferred":n?"armed":"ready"}function Is(e){return e==="armed"}function Ps(e){return e!=="busy"&&e!=="unavailable"}function Ds(e){return e==="ready"||e==="armed"}function $s(e,t){return e==="ready"&&t===!0?"scheduled":e}var Cu=/target (\d+)\s*W export/i,Ou=/Stop SOC (\d+)\s*%/i;function Ls(e,t){if(e!==null&&Number.isFinite(e))return e;let n=t?Cu.exec(t):null;return n?Number(n[1]):null}function Fs(e,t){if(e!==null&&Number.isFinite(e))return e;let n=t?Ou.exec(t):null;return n?Number(n[1]):null}var Nu=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,Iu=/DEFERRED/i,Pu=/^(RESTORING|STARTING|ACTIVATION VERIFY)/i;function On(e){let{active:t,armed:n,operationInProgress:r,statusText:o}=e;return t===null||n===null||r===null?"unavailable":o&&Nu.test(o)?"recovery_attention":o&&Iu.test(o)?"deferred":o&&Pu.test(o)?"busy":t?"active":r?"busy":n?"armed":"ready"}function Ws(e){return e==="armed"}function Us(e){return e!=="busy"&&e!=="unavailable"}function Hs(e){return e==="ready"||e==="armed"}function se(e){if(e==null||e==="unknown"||e==="unavailable"||e==="")return null;let t=Number(e);return Number.isFinite(t)?t:null}function ue(e){return e==null||e==="unknown"||e==="unavailable"||e===""?null:e==="on"}function $(e,t){if(t)return e[t]?.state}function qt(e,t){if(typeof e=="number"&&Number.isFinite(e))return e;if(typeof e=="string"){let n=se(e);if(n!==null)return n}return t}function to(e,t){return{active:ue($(t,e.active)),armed:ue($(t,e.write_enable)),operationInProgress:ue($(t,e.operation_in_progress)),statusText:$(t,e.status)}}function no(e,t){return{active:ue($(t,e.active)),armed:ue($(t,e.write_enable)),operationInProgress:ue($(t,e.operation_in_progress)),snapshotValid:ue($(t,e.snapshot_valid)),statusText:$(t,e.status)}}function Du(e,t,n){return e==="free_power"?t.free_power?On(to(t.free_power,n)):null:t.dump_to_grid?Cn(no(t.dump_to_grid,n)):null}function Vs(e,t,n){return Du(e==="free_power"?"dump":"free_power",t,n)}function Gs(e,t){if(!e||!e.active&&!e.snapshot_valid&&!e.operation_in_progress)return null;let n=r=>r?ue($(t,r)):!1;return{active:n(e.active),snapshotValid:n(e.snapshot_valid),operationInProgress:n(e.operation_in_progress)}}var Nn=e=>e!==null&&(e.active===!0||e.snapshotValid===!0||e.operationInProgress===!0),zs=e=>e!==null&&!Nn(e)&&(e.active===null||e.snapshotValid===null||e.operationInProgress===null);var gm=Object.freeze(Object.keys(sn)),$u={free_power:"FREE_POWER",dump:"DUMP"};function Lu(e){if(typeof e!="string")return null;let t=e.trim().split(";"),n={};for(let o of t){let a=o.indexOf("=");if(a<=0)return null;n[o.slice(0,a).trim()]=o.slice(a+1).trim()}if(!n.feat||!n.res||n.rc===void 0)return null;let r=o=>o!==void 0&&/^\d+$/.test(o)?Number(o):null;return{seq:r(n.seq),feat:n.feat,res:n.res,rc:n.rc,up:r(n.up)}}function Fu(e){return typeof e=="string"&&Object.prototype.hasOwnProperty.call(sn,e)?sn[e]:ir}var Wu={phase:"none",code:null,text:null,source:null},Uu=3e4;function Hu(e){if(typeof e!="string")return null;let t=/^REFUSED ([A-Z][A-Z0-9_]*)\b/.exec(e.trim());return t?t[1]:null}var In=class{constructor(t,n){W(this,"before",null);W(this,"kind");W(this,"scriptText");this.kind=t,this.scriptText=n}begin(t,n,r){this.before={ack:t??null,script:n??null,atMs:r}}reset(){this.before=null}get pending(){return this.before!==null}result(t,n,r){let o=this.before;if(o===null)return Wu;let a=t??null,i=n??null;if(i!==null&&i!==o.script){let s=Hu(i);if(s!==null)return{phase:"refused",code:s,text:this.scriptText?.(s)??ir,source:"script"}}if(a!==null&&a!==o.ack){let s=Lu(a);if(s!==null&&s.feat===$u[this.kind]){if(s.res==="REFUSED")return{phase:"refused",code:s.rc,text:Fu(s.rc),source:"dongle"};if(s.res==="ACCEPTED")return{phase:"accepted",code:null,text:null,source:"dongle"}}}return r-o.atMs>Uu?{phase:"no_answer",code:null,text:null,source:null}:{phase:"waiting",code:null,text:null,source:null}}};var Bs=15e3,ro=class{constructor(t=Bs){W(this,"ttlMs");W(this,"map",new Map);this.ttlMs=t}set(t,n,r){typeof n=="number"&&Number.isFinite(n)&&this.map.set(t,{value:n,atMs:r})}get(t,n){let r=this.map.get(t);if(r!==void 0){if(n-r.atMs>this.ttlMs){this.map.delete(t);return}return r.value}}value(t,n,r){let o=this.get(t,r);return o!==void 0?o:n}reconcile(t,n,r){let o=this.get(t,r);return o!==void 0&&se(n)===o?(this.map.delete(t),!0):!1}reconcileAll(t,n){for(let r of Object.keys(t))this.reconcile(r,t[r],n)}get size(){return this.map.size}clear(){this.map.clear()}};function Ks(e=Bs){return new ro(e)}var Vu=new Set(["active","busy","recovery_attention","deferred"]);function Gu(e){return e!==null&&Vu.has(e)}function js(e,t){return(e==="ready"||e==="armed")&&Gu(t)}function oo(e,t){return e&&!t}function Ys(e,t){switch(t){case"busy":return`${e} is restoring inverter state.`;case"recovery_attention":case"deferred":return`${e} requires recovery before this can be used.`;default:return`${e} currently owns inverter control.`}}var zu=/RECOVERY BLOCKED|inverter writes? (?:are |is )?locked|deliberate recovery required/i,Bu=/START FAILED|ACTIVATION (?:VERIFY|WRITE) FAILED/i,Ku=/OPERATOR DECISION REQUIRED/i,ju=/press End Free Power|retry(?:ing)? restore/i,Yu=/\bRECOVERY REQUIRED\b/i,qu=/snapshot retained/i,Xu=/RESTORE BLOCKED/i;function qs(e){let t=e.statusText??"",n=e.snapshotValid;return zu.test(t)?{actionable:!1,actionLabel:null,secondary:!1,explanation:"Deliberate recovery is required - this will not clear on its own."}:Bu.test(t)&&n===!1?{actionable:!1,actionLabel:null,secondary:!1,explanation:"No saved snapshot is held - there is nothing to restore."}:Ku.test(t)&&ju.test(t)&&n===!0?{actionable:!0,actionLabel:"Retry End & Restore",secondary:!1,explanation:null}:Yu.test(t)&&n===!0?{actionable:!0,actionLabel:"Restore Saved Settings",secondary:!1,explanation:null}:qu.test(t)&&n===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!0,explanation:null}:Xu.test(t)?n===!0?{actionable:!0,actionLabel:"Attempt Restore",secondary:!0,explanation:"Operator decision required - live inverter state matches neither the saved snapshot nor Free Power's intended state. Restoring is not guaranteed to resolve the mismatch."}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Operator decision required, and no confirmed snapshot is held to restore - review the inverter's live state directly."}:n===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!1,explanation:null}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Unable to confirm a saved snapshot is held - review the firmware status directly before acting."}}var Ju=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function Xs(e){if(!e)return null;let t=Ju.exec(e.trim());if(!t)return null;let[,n,r,o,a,i,s]=t,c=new Date(Number(n),Number(r)-1,Number(o),Number(a),Number(i),Number(s));return Number.isNaN(c.getTime())?null:c}function ao(e,t){let n=e-t;if(n<=0)return null;let r=Math.floor(n/1e3),o=Math.floor(r/3600),a=Math.floor(r%3600/60),i=r%60;return o>0?`${o}h ${a}m`:a>0?`${a}m ${i.toString().padStart(2,"0")}s`:`${i}s`}function Qu(e,t){if(!t)return{id:null,status:"unconfigured",state:null,attrs:{}};let n=e[t],r=n?.state,o=n&&n.attributes&&typeof n.attributes=="object"?n.attributes:{};return typeof r!="string"?{id:t,status:"missing",state:null,attrs:o}:r===""?{id:t,status:"empty",state:null,attrs:o}:r==="unavailable"?{id:t,status:"unavailable",state:null,attrs:o}:r==="unknown"?{id:t,status:"unknown",state:null,attrs:o}:{id:t,status:"ok",state:r,attrs:o}}function Zu(e,t){let n=Qu(e,t);return n.status==="ok"?n.state:null}function Js(e,t){let n=Zu(e,t);return n===null?null:n.split(/[,;]/).map(r=>r.trim()).filter(r=>r!==""&&r.toUpperCase()!=="NONE")}var ep=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/,tp=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],np=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function nt(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;try{let n=new Intl.DateTimeFormat("en-GB",{timeZone:t,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"}),r={};for(let d of n.formatToParts(new Date(e)))d.type!=="literal"&&(r[d.type]=Number(d.value));let{year:o,month:a,day:i,hour:s,minute:c,second:l}=r;return[o,a,i,s,c,l].some(d=>d===void 0||!Number.isFinite(d))?null:{y:o,mo:a,d:i,h:s,mi:c,s:l}}catch{return null}}var Pn=e=>Date.UTC(e.y,e.mo-1,e.d,e.h,e.mi,e.s);function io(e,t){if(typeof e!="string")return null;if(!t){let u=Xs(e);return u===null?null:u.getTime()}let n=ep.exec(e.trim());if(!n)return null;let r={y:Number(n[1]),mo:Number(n[2]),d:Number(n[3]),h:Number(n[4]),mi:Number(n[5]),s:Number(n[6])};if(r.mo<1||r.mo>12||r.d<1||r.d>31||r.h>23||r.mi>59||r.s>59)return null;let o=Pn(r);if(!Number.isFinite(o))return null;let a=nt(o-12*36e5,t),i=nt(o+12*36e5,t);if(a===null||i===null)return null;let s=Pn(a)-(o-12*36e5),c=Pn(i)-(o+12*36e5),l=u=>{let h=nt(u,t);return h!==null&&Pn(h)===o},d=[o-s,o-c].filter(l);return d.length?Math.min(...d):o-s}var _t=e=>String(e).padStart(2,"0");function Qs(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;if(!t){let r=new Date(e);return`${_t(r.getHours())}:${_t(r.getMinutes())}`}let n=nt(e,t);return n===null?null:`${_t(n.h)}:${_t(n.mi)}`}function Zs(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;let n;if(t)n=nt(e,t);else{let o=new Date(e);n={y:o.getFullYear(),mo:o.getMonth()+1,d:o.getDate(),h:o.getHours(),mi:o.getMinutes(),s:0}}return n===null?null:`${tp[new Date(Date.UTC(n.y,n.mo-1,n.d)).getUTCDay()]} ${n.d} ${np[n.mo-1]} ${_t(n.h)}:${_t(n.mi)}`}function tc(e,t){if(t)return Js(e,t)}function nc(e,t){if(!t)return{status:"unconfigured",by:[]};let n=e[t]?.state;if(typeof n!="string"||n===""||n==="unknown"||n==="unavailable")return{status:"unreadable",by:[]};if(n==="clear")return{status:"clear",by:[]};let r=e[t]?.attributes?.held_by,o=(Array.isArray(r)?r.map(String):String(r??"").split(/[,;]/)).map(i=>i.trim().toLowerCase()).filter(Boolean),a=[...new Set(o.map(i=>Jo[i]??or))];return{status:"held",by:a.length?a:[or]}}function rp(e){if(typeof e!="string")return{kind:"none",words:null};let t=e.trim();return t===""||t==="unknown"||t==="unavailable"?{kind:"none",words:null}:/STOP SOC REACHED/i.test(t)?{kind:"normal",words:Ot.stopLevel}:/DURATION EXPIRED/i.test(t)?{kind:"normal",words:Ot.time}:/manual End/i.test(t)?{kind:"normal",words:Ot.you}:/TELEMETRY LOST|CONFIG READBACK STALE|CONFIG DRIFT|POWER RUNAWAY|NET GRID EXPORT|ESP RESTARTED|WRITE LOCK STUCK|failing closed/i.test(t)?{kind:"safety",words:Ot.safety}:{kind:"unknown",words:null}}var ec=["RECOVERY_LATCH","SKIP_TONIGHT","HOLD_BATTERY","PREPARE_POWER_CUT","PROFILE_NOT_VALID","SUPERVISION_NOT_STABLE","DEADMAN_SUSPECT","CT_UNTRUSTED","OTHER_LEASE"];function op(e){if(e===void 0)return[];if(e===null)return[qo];let t=e.map(o=>o.toUpperCase()).filter(o=>!jo.includes(o)),n=ec.filter(o=>t.includes(o)).map(o=>Ko[o]),r=t.some(o=>!ec.includes(o))?[Yo]:[];return[...n,...r]}function ap(e){return!e||e.status==="unconfigured"||e.status==="clear"?[]:e.status==="unreadable"?[Xo]:e.by}function ip(e,t,n,r){return e==="unavailable"?"unknown":e==="recovery_attention"?"needs_you":e==="active"?"running":e==="busy"||e==="deferred"||t==="interlocked"||n?"held":t==="scheduled"?"planned":e==="ready"&&r==="safety"?"stopped":"idle"}function He(e,t,n,r){let o=(e.entityId?t[e.entityId]?.attributes:void 0)??{},a=se($(t,e.entityId)),i=qt(o.min,e.fallbackMin),s=e.maxOverride??qt(o.max,e.fallbackMax),c=qt(o.step,e.fallbackStep);return{key:e.key,entityId:e.entityId??null,value:n?n.value(e.key,a,r):a,entityValue:a,min:i,max:s,step:c,disabled:e.disabled||!e.entityId||t[e.entityId]===void 0}}var ve=e=>String(e).padStart(2,"0");function sp(e){let t=/^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?$/.exec((e??"").trim());return t?`${t[1]}T${t[2]}:${t[3]}`:""}function rc(e){let t=/^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec((e??"").trim());if(!t)return null;let n=Number(t[2]),r=Number(t[3]),o=t[4]===void 0?0:Number(t[4]);return n>23||r>59||o>59?null:`${t[1]} ${ve(n)}:${ve(r)}:${ve(o)}`}function cp(e,t){if(!t){let r=new Date(e);return`${r.getFullYear()}-${ve(r.getMonth()+1)}-${ve(r.getDate())}T${ve(r.getHours())}:${ve(r.getMinutes())}`}let n=nt(e,t);return n===null?"":`${n.y}-${ve(n.mo)}-${ve(n.d)}T${ve(n.h)}:${ve(n.mi)}`}function lp(e,t,n,r,o,a){if(!t)return{configured:!1,armedRaw:null,banner:!1,locked:!1,startMs:null,startText:null,startsIn:null,powerW:null,durationMin:null,stopSoc:null,fields:[],lastResult:void 0,rejected:!1,blocked:!1,helpersAvailable:!1,canArm:!1,datetimeLocal:"",minDatetimeLocal:""};let i=ue($(n,t.armed)),s=Qr({armed:i})==="armed",c=bs(i),l=$(n,t.start),d=io(l,a),u=$(n,t.last_result),h=n[t.power],g=e==="dump"?t:void 0,w;if(e==="free_power"){let P=n[t.status]?.attributes?.effective_power_limit_w,M=typeof P=="number"?P:se(typeof P=="string"?P:void 0);w=ks(qt(h?.attributes?.max,8e3),M)}let E=[He({key:"schedule_power",entityId:t.power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,maxOverride:w,disabled:c},n,r,o)];g&&E.push(He({key:"schedule_stop_soc",entityId:g.stop_soc,fallbackMin:10,fallbackMax:90,fallbackStep:1,disabled:c},n,r,o)),E.push(He({key:"schedule_duration",entityId:t.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:c},n,r,o));let b=e==="dump"?!!h&&!!n[t.duration]&&!!(g&&n[g.stop_soc])&&i!==null:!0,x=d!==null&&d>o;return{configured:!0,armedRaw:i,banner:s,locked:c,startMs:d,startText:Zs(d,a),startsIn:d!==null?ao(d,o):null,powerW:se($(n,t.power)),durationMin:se($(n,t.duration)),stopSoc:g?se($(n,g.stop_soc)):null,fields:E,lastResult:u,rejected:gs(u)||e==="dump"&&!!u&&/^FAILED/i.test(u.trim()),blocked:ms(u),helpersAvailable:b,canArm:b&&!c&&x,datetimeLocal:sp(l),minDatetimeLocal:cp(o,a)}}function oc(e,t,n,r,o,a,i={}){let s=i.timeZone,c=e==="dump"?t:void 0,l=e==="free_power"?t:void 0,d=n??c?.schedule,u=c?Cn(no(c,r)):On(to(l,r)),h=lp(e,d,r,i.staged,a,s),g=u;d&&(g=c?$s(u,h.armedRaw):vs(u,Qr({armed:h.armedRaw})));let w=e==="free_power"?rr.dump:rr.free_power,E=js(u,o),b=u==="ready"||u==="armed",x=i.gentle??null,P=b&&(Nn(x)||zs(x)),M=E||P,T=E?Ys(w,o):P?Nn(x)?ar.gentle:ar.gentleUnreadable:null,C=M?"interlocked":g,_=b&&!M?[...op(i.startInhibit),...c?ap(i.planHold):[]]:[],k=_.length>0,O=c?An("dump",{dump_to_grid:c})!==null:!0,L=c?Is(u):Ws(u),N=c?Ds(u):Hs(u),B=c?Ps(u):Us(u),q=i.startBlock??null,pe=oo(L,M)&&!k&&O&&q===null,K=oo(N,M)&&(u==="armed"||!k&&O),X=u==="active"&&B,te=M?T:k?_[0]:O?q:"the guarded start is not set up",ee=$(r,t.ends_at),J=io(ee,s),fe=J!==null?ao(J,a):null,ce=[];l?(ce.push(He({key:"power",entityId:l.max_charge_power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,disabled:M},r,i.staged,a)),ce.push(He({key:"duration",entityId:l.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:M},r,i.staged,a))):c&&(ce.push(He({key:"power",entityId:c.export_power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,disabled:M},r,i.staged,a)),ce.push(He({key:"stop_soc",entityId:c.stop_soc,fallbackMin:10,fallbackMax:90,fallbackStep:1,disabled:M},r,i.staged,a)),ce.push(He({key:"duration",entityId:c.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:M},r,i.staged,a)));let rt=c?$(r,c.last_end_reason):void 0,he=i.lastEnd??rt,Ne=rp(he),Ie=$(r,t.status),y=ue($(r,t.snapshot_valid)),D=ip(u,C,k,Ne.kind),H=null,V=null;if(u==="recovery_attention"){H=qs({statusText:Ie,snapshotValid:y});let ot=H.explanation?je(H.explanation):null;V=ot!==null&&Ye(ot).length===0?ot:null}return{kind:e,visual:u,display:C,state:D,copyKey:`${e}:${D}`,armed:u==="armed",interlocked:M,interlockText:T,holdReasons:_,startOffWhy:te,canStart:pe,canArm:K,canEnd:X,statusText:Ie,snapshotValid:y,endsAtText:ee,endsAtMs:J,countdown:fe,endsClock:Qs(J,s),fields:ce,schedule:h,latchedPowerW:c?Ls(se($(r,c.active_export_power)),Ie):null,latchedStopSoc:c?Fs(se($(r,c.active_stop_soc)),Ie):null,batterySoc:c?se($(r,c.battery_soc)):null,lastEnd:{text:he??void 0,kind:Ne.kind,words:Ne.words},failureLine:V,recovery:H}}var Dn=class{constructor(t){W(this,"kind");W(this,"confirm");W(this,"staged");W(this,"attempt");W(this,"mode","now");W(this,"dropped",0);W(this,"init");this.init=t,this.kind=t.kind,this.confirm=Ns(void 0,t.scheduler),this.confirm.onChange=()=>t.host.requestUpdate(),this.staged=Ks(),this.attempt=new In(t.kind,t.scriptRefusal)}dispose(){this.confirm.dispose()}send(t){return t===null?!1:Rn(t,this.init.config())?(this.init.host.call(t.domain,t.service,{...t.data}),!0):(this.dropped+=1,!1)}reads(t){let n=this.init.extra?.();return{ack:$(t,n?.request_ack)??null,script:$(t,this.init.scriptResultId?.())??null}}vm(){let t=this.init.config(),n=this.kind==="dump"?t.dump_to_grid:t.free_power;if(!n)return null;let r=this.init.host.states(),o=this.init.host.now(),a=this.init.extra?.();this.reconcile(r,o);let i={timeZone:this.init.host.timeZone?.(),staged:this.staged,gentle:Gs(a?.gentle,r),startInhibit:tc(r,a?.start_inhibit),planHold:this.kind==="dump"?nc(r,a?.plan_export_hold):void 0},s=oc(this.kind,n,this.kind==="free_power"?t.schedule:void 0,r,Vs(this.kind,t,r),o,{...i,...this.init.options?.(r,o)});return this.confirm.observe(s.visual),this.attempt.pending&&s.visual!=="ready"&&s.visual!=="armed"&&this.attempt.reset(),s}reconcile(t,n){let r=this.init.config(),o=c=>c?t[c]?.state:void 0,a=r.free_power,i=r.dump_to_grid,s=this.kind==="dump"?i?.schedule:r.schedule;this.kind==="free_power"?this.staged.reconcileAll({power:o(a?.max_charge_power),duration:o(a?.duration)},n):this.staged.reconcileAll({power:o(i?.export_power),stop_soc:o(i?.stop_soc),duration:o(i?.duration)},n),s&&this.staged.reconcileAll({schedule_power:o(s.power),schedule_duration:o(s.duration),schedule_stop_soc:o(s.stop_soc)},n)}io(){let t=this.init.host,n=()=>this.init.config(),r=t.states(),{ack:o,script:a}=this.reads(r),i=this;return{mode:this.mode,confirming:this.confirm.confirming,attempt:this.attempt.result(o,a,t.now()),setMode(s){i.mode=s,i.confirm.reset(),t.requestUpdate()},arm(){let s=i.vm(),c=i.kind==="dump"?n().dump_to_grid:n().free_power;!s||!c||!s.canArm||(i.attempt.reset(),i.send(Ss(c.write_enable,s.armed)))},start(){let s=i.vm();if(!s||!s.canStart)return;let c=i.reads(t.states());i.attempt.begin(c.ack,c.script,t.now()),i.send(An(i.kind,n())),t.requestUpdate()},tapEnd(){let s=i.vm();!s||!s.canEnd||(i.confirm.press()==="confirmed"&&i.send(Ms(i.kind,n())),t.requestUpdate())},preview(s,c){Number.isFinite(c)&&(i.staged.set(s,c,t.now()),t.requestUpdate())},commit(s,c){if(!Number.isFinite(c))return;let l=n(),d=l.free_power,u=l.dump_to_grid,h=i.kind==="dump"?u?.schedule:l.schedule,g=null;s==="power"?g=Mn((i.kind==="dump"?u?.export_power:d?.max_charge_power)??"",c):s==="duration"?g=Mn((i.kind==="dump"?u?.duration:d?.duration)??"",c):s==="stop_soc"?g=i.kind==="dump"?Mn(u?.stop_soc??"",c):null:s==="schedule_power"?g=h?Tn(h.power,c):null:s==="schedule_duration"?g=h?Tn(h.duration,c):null:s==="schedule_stop_soc"&&(g=i.kind==="dump"&&u?.schedule?Tn(u.schedule.stop_soc,c):null),g!==null&&(i.staged.set(s,c,t.now()),i.send(g),t.requestUpdate())},setScheduleStart(s){let c=rc(s),l=n(),d=i.kind==="dump"?l.dump_to_grid?.schedule:l.schedule;c===null||!d||i.send(Rs(d.start,c))},armSchedule(){let s=i.vm(),c=n(),l=i.kind==="dump"?c.dump_to_grid?.schedule:c.schedule;!s||!l||!s.schedule.canArm||i.send(As(l.armed))},cancelSchedule(){let s=n(),c=i.kind==="dump"?s.dump_to_grid?.schedule:s.schedule;c&&i.send(Ts(c.cancel))}}}};var ac=e=>Ae(sr.plannedHeadline,{when:e.schedule.startText,kw:It(e.schedule.powerW),dur:Pt(e.schedule.durationMin)});function ic(e,t){if(e.state==="running")return f`<div class="ecco-panel-stack" data-panel="free-power" data-state="running">${sa(e,t)}</div>`;if(e.state==="needs_you"||e.state==="unknown")return f`<div class="ecco-panel-stack" data-panel="free-power" data-state=${e.state}></div>`;if(e.state==="held")return f`
      <div class="ecco-panel-stack" data-panel="free-power" data-state="held">
        ${ia(e)} ${fr(e,t,ac)} ${pr(t)}
        ${e.armed?hr(e,t,{arm:j.armFreePower}):m}
      </div>
    `;let n=e.schedule.configured,r=n&&t.mode==="later",[o,a]=e.fields,i=f`
    <div class="ecco-panel-stack" data-panel="now">
      ${o?cn({field:o,label:j.maxChargePower,format:It,tag:j.setByYou,io:t}):m}
      ${a?ur(a,j.duration,Pt,t):m}
      ${hr(e,t,{arm:j.armFreePower})}
    </div>
  `,s={schedule_power:j.scheduledPower,schedule_duration:j.scheduledDuration},c=e.schedule.fields.map(l=>l.key==="schedule_duration"?ur(l,s[l.key]??j.duration,Pt,t):cn({field:l,label:s[l.key]??"",format:It,tag:j.setByYou,io:t}));return f`
    <div class="ecco-panel-stack" data-panel="free-power" data-state=${e.state}>
      ${fr(e,t,ac)} ${pr(t)}
      ${n?aa(t):m}
      ${r?ca(e,t,{blurb:Ee.scheduleFreePower,fields:c}):i}
      <p class="ecco-panel-note">${Ee.settingsSaved}</p>
    </div>
  `}var sc=e=>e.config,$n=e=>{let t=sc(e);return{...t.free_power?{free_power:t.free_power}:{},...t.schedule?{schedule:t.schedule}:{}}},dp=["planned","running","held","needs_you","stopped","unknown"],Ln=class{constructor(){this.ctl=null;this.last=null;this.cfgRef=null;this.host={requestUpdate:()=>{}}}bind(t){this.host=t}dispose(){this.ctl?.dispose(),this.ctl=null}controller(t){return this.last=t,this.ctl&&this.cfgRef===t.config?this.ctl:(this.ctl?.dispose(),this.cfgRef=t.config,this.ctl=new Dn({kind:"free_power",config:()=>this.last?$n(this.last):{},extra:()=>{let n=this.last?sc(this.last).sources:void 0;return{...n?.start_inhibit?{start_inhibit:n.start_inhibit}:{},...n?.request_ack?{request_ack:n.request_ack}:{},...n?.gentle?{gentle:n.gentle}:{}}},host:{states:()=>this.last?.states??{},call:(n,r,o)=>{this.last?.send({domain:n,service:r,data:o})},now:()=>this.last?.nowMs??Date.now(),requestUpdate:()=>this.host.requestUpdate(),timeZone:()=>this.last?.tz}}),this.ctl)}render(t){if(!$n(t).free_power)return m;let n=this.controller(t),r=n.vm();return r===null?m:ic(r,n.io())}isCall(t){return this.last?Rn(t,$n(this.last)):!1}wantsOpen(t){if(!$n(t).free_power)return!1;let n=this.controller(t).vm();return n!==null&&(dp.includes(n.state)||n.schedule.banner===!0)}};Yt.defaultSlot=()=>new Ln;export{Yt as EccoChargingCard};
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
