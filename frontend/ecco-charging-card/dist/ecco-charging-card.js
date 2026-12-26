var Xl=Object.defineProperty;var Lr=e=>{throw TypeError(e)};var Jl=(e,t,n)=>t in e?Xl(e,t,{enumerable:!0,configurable:!0,writable:!0,value:n}):e[t]=n;var G=(e,t,n)=>Jl(e,typeof t!="symbol"?t+"":t,n),Wr=(e,t,n)=>t.has(e)||Lr("Cannot "+n);var io=(e,t,n)=>(Wr(e,t,"read from private field"),n?n.call(e):t.get(e)),Fr=(e,t,n)=>t.has(e)?Lr("Cannot add the same private member more than once"):t instanceof WeakSet?t.add(e):t.set(e,n),so=(e,t,n,o)=>(Wr(e,t,"write to private field"),o?o.call(e,n):t.set(e,n),n);var cn=globalThis,un=cn.ShadowRoot&&(cn.ShadyCSS===void 0||cn.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,lo=Symbol(),Ur=new WeakMap,Ot=class{constructor(t,n,o){if(this._$cssResult$=!0,o!==lo)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=n}get styleSheet(){let t=this.o,n=this.t;if(un&&t===void 0){let o=n!==void 0&&n.length===1;o&&(t=Ur.get(n)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),o&&Ur.set(n,t))}return t}toString(){return this.cssText}},ht=e=>new Ot(typeof e=="string"?e:e+"",void 0,lo),It=(e,...t)=>{let n=e.length===1?e[0]:t.reduce((o,r,a)=>o+(i=>{if(i._$cssResult$===!0)return i.cssText;if(typeof i=="number")return i;throw Error("Value passed to 'css' function must be a 'css' function result: "+i+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(r)+e[a+1],e[0]);return new Ot(n,e,lo)},Hr=(e,t)=>{if(un)e.adoptedStyleSheets=t.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of t){let o=document.createElement("style"),r=cn.litNonce;r!==void 0&&o.setAttribute("nonce",r),o.textContent=n.cssText,e.appendChild(o)}},co=un?e=>e:e=>e instanceof CSSStyleSheet?(t=>{let n="";for(let o of t.cssRules)n+=o.cssText;return ht(n)})(e):e;var{is:Ql,defineProperty:Zl,getOwnPropertyDescriptor:ec,getOwnPropertyNames:tc,getOwnPropertySymbols:nc,getPrototypeOf:oc}=Object,dn=globalThis,Gr=dn.trustedTypes,rc=Gr?Gr.emptyScript:"",ac=dn.reactiveElementPolyfillSupport,Pt=(e,t)=>e,uo={toAttribute(e,t){switch(t){case Boolean:e=e?rc:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let n=e;switch(t){case Boolean:n=e!==null;break;case Number:n=e===null?null:Number(e);break;case Object:case Array:try{n=JSON.parse(e)}catch{n=null}}return n}},Br=(e,t)=>!Ql(e,t),Vr={attribute:!0,type:String,converter:uo,reflect:!1,useDefault:!1,hasChanged:Br};Symbol.metadata??=Symbol("metadata"),dn.litPropertyMetadata??=new WeakMap;var Te=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,n=Vr){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(t,n),!n.noAccessor){let o=Symbol(),r=this.getPropertyDescriptor(t,o,n);r!==void 0&&Zl(this.prototype,t,r)}}static getPropertyDescriptor(t,n,o){let{get:r,set:a}=ec(this.prototype,t)??{get(){return this[n]},set(i){this[n]=i}};return{get:r,set(i){let s=r?.call(this);a?.call(this,i),this.requestUpdate(t,s,o)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??Vr}static _$Ei(){if(this.hasOwnProperty(Pt("elementProperties")))return;let t=oc(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(Pt("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Pt("properties"))){let n=this.properties,o=[...tc(n),...nc(n)];for(let r of o)this.createProperty(r,n[r])}let t=this[Symbol.metadata];if(t!==null){let n=litPropertyMetadata.get(t);if(n!==void 0)for(let[o,r]of n)this.elementProperties.set(o,r)}this._$Eh=new Map;for(let[n,o]of this.elementProperties){let r=this._$Eu(n,o);r!==void 0&&this._$Eh.set(r,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let n=[];if(Array.isArray(t)){let o=new Set(t.flat(1/0).reverse());for(let r of o)n.unshift(co(r))}else t!==void 0&&n.push(co(t));return n}static _$Eu(t,n){let o=n.attribute;return o===!1?void 0:typeof o=="string"?o:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,n=this.constructor.elementProperties;for(let o of n.keys())this.hasOwnProperty(o)&&(t.set(o,this[o]),delete this[o]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Hr(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,n,o){this._$AK(t,o)}_$ET(t,n){let o=this.constructor.elementProperties.get(t),r=this.constructor._$Eu(t,o);if(r!==void 0&&o.reflect===!0){let a=(o.converter?.toAttribute!==void 0?o.converter:uo).toAttribute(n,o.type);this._$Em=t,a==null?this.removeAttribute(r):this.setAttribute(r,a),this._$Em=null}}_$AK(t,n){let o=this.constructor,r=o._$Eh.get(t);if(r!==void 0&&this._$Em!==r){let a=o.getPropertyOptions(r),i=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:uo;this._$Em=r;let s=i.fromAttribute(n,a.type);this[r]=s??this._$Ej?.get(r)??s,this._$Em=null}}requestUpdate(t,n,o,r=!1,a){if(t!==void 0){let i=this.constructor;if(r===!1&&(a=this[t]),o??=i.getPropertyOptions(t),!((o.hasChanged??Br)(a,n)||o.useDefault&&o.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(i._$Eu(t,o))))return;this.C(t,n,o)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,n,{useDefault:o,reflect:r,wrapped:a},i){o&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,i??n??this[t]),a!==!0||i!==void 0)||(this._$AL.has(t)||(this.hasUpdated||o||(n=void 0),this._$AL.set(t,n)),r===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,a]of this._$Ep)this[r]=a;this._$Ep=void 0}let o=this.constructor.elementProperties;if(o.size>0)for(let[r,a]of o){let{wrapped:i}=a,s=this[r];i!==!0||this._$AL.has(r)||s===void 0||this.C(r,void 0,a,s)}}let t=!1,n=this._$AL;try{t=this.shouldUpdate(n),t?(this.willUpdate(n),this._$EO?.forEach(o=>o.hostUpdate?.()),this.update(n)):this._$EM()}catch(o){throw t=!1,this._$EM(),o}t&&this._$AE(n)}willUpdate(t){}_$AE(t){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(t){}firstUpdated(t){}};Te.elementStyles=[],Te.shadowRootOptions={mode:"open"},Te[Pt("elementProperties")]=new Map,Te[Pt("finalized")]=new Map,ac?.({ReactiveElement:Te}),(dn.reactiveElementVersions??=[]).push("2.1.2");var _o=globalThis,zr=e=>e,pn=_o.trustedTypes,Kr=pn?pn.createPolicy("lit-html",{createHTML:e=>e}):void 0,Qr="$lit$",Ue=`lit$${Math.random().toFixed(9).slice(2)}$`,Zr="?"+Ue,ic=`<${Zr}>`,Ze=document,$t=()=>Ze.createComment(""),Lt=e=>e===null||typeof e!="object"&&typeof e!="function",vo=Array.isArray,sc=e=>vo(e)||typeof e?.[Symbol.iterator]=="function",po=`[ 	
\f\r]`,Dt=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,jr=/-->/g,Yr=/>/g,Je=RegExp(`>|${po}(?:([^\\s"'>=/]+)(${po}*=${po}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),qr=/'/g,Xr=/"/g,ea=/^(?:script|style|textarea|title)$/i,wo=e=>(t,...n)=>({_$litType$:e,strings:t,values:n}),f=wo(1),Yf=wo(2),qf=wo(3),Me=Symbol.for("lit-noChange"),m=Symbol.for("lit-nothing"),Jr=new WeakMap,Qe=Ze.createTreeWalker(Ze,129);function ta(e,t){if(!vo(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return Kr!==void 0?Kr.createHTML(t):t}var lc=(e,t)=>{let n=e.length-1,o=[],r,a=t===2?"<svg>":t===3?"<math>":"",i=Dt;for(let s=0;s<n;s++){let l=e[s],c,d,p=-1,h=0;for(;h<l.length&&(i.lastIndex=h,d=i.exec(l),d!==null);)h=i.lastIndex,i===Dt?d[1]==="!--"?i=jr:d[1]!==void 0?i=Yr:d[2]!==void 0?(ea.test(d[2])&&(r=RegExp("</"+d[2],"g")),i=Je):d[3]!==void 0&&(i=Je):i===Je?d[0]===">"?(i=r??Dt,p=-1):d[1]===void 0?p=-2:(p=i.lastIndex-d[2].length,c=d[1],i=d[3]===void 0?Je:d[3]==='"'?Xr:qr):i===Xr||i===qr?i=Je:i===jr||i===Yr?i=Dt:(i=Je,r=void 0);let g=i===Je&&e[s+1].startsWith("/>")?" ":"";a+=i===Dt?l+ic:p>=0?(o.push(c),l.slice(0,p)+Qr+l.slice(p)+Ue+g):l+Ue+(p===-2?s:g)}return[ta(e,a+(e[n]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),o]},Wt=class e{constructor({strings:t,_$litType$:n},o){let r;this.parts=[];let a=0,i=0,s=t.length-1,l=this.parts,[c,d]=lc(t,n);if(this.el=e.createElement(c,o),Qe.currentNode=this.el.content,n===2||n===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(r=Qe.nextNode())!==null&&l.length<s;){if(r.nodeType===1){if(r.hasAttributes())for(let p of r.getAttributeNames())if(p.endsWith(Qr)){let h=d[i++],g=r.getAttribute(p).split(Ue),w=/([.?@])?(.*)/.exec(h);l.push({type:1,index:a,name:w[2],strings:g,ctor:w[1]==="."?ho:w[1]==="?"?go:w[1]==="@"?mo:mt}),r.removeAttribute(p)}else p.startsWith(Ue)&&(l.push({type:6,index:a}),r.removeAttribute(p));if(ea.test(r.tagName)){let p=r.textContent.split(Ue),h=p.length-1;if(h>0){r.textContent=pn?pn.emptyScript:"";for(let g=0;g<h;g++)r.append(p[g],$t()),Qe.nextNode(),l.push({type:2,index:++a});r.append(p[h],$t())}}}else if(r.nodeType===8)if(r.data===Zr)l.push({type:2,index:a});else{let p=-1;for(;(p=r.data.indexOf(Ue,p+1))!==-1;)l.push({type:7,index:a}),p+=Ue.length-1}a++}}static createElement(t,n){let o=Ze.createElement("template");return o.innerHTML=t,o}};function gt(e,t,n=e,o){if(t===Me)return t;let r=o!==void 0?n._$Co?.[o]:n._$Cl,a=Lt(t)?void 0:t._$litDirective$;return r?.constructor!==a&&(r?._$AO?.(!1),a===void 0?r=void 0:(r=new a(e),r._$AT(e,n,o)),o!==void 0?(n._$Co??=[])[o]=r:n._$Cl=r),r!==void 0&&(t=gt(e,r._$AS(e,t.values),r,o)),t}var fo=class{constructor(t,n){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:n},parts:o}=this._$AD,r=(t?.creationScope??Ze).importNode(n,!0);Qe.currentNode=r;let a=Qe.nextNode(),i=0,s=0,l=o[0];for(;l!==void 0;){if(i===l.index){let c;l.type===2?c=new Ft(a,a.nextSibling,this,t):l.type===1?c=new l.ctor(a,l.name,l.strings,this,t):l.type===6&&(c=new bo(a,this,t)),this._$AV.push(c),l=o[++s]}i!==l?.index&&(a=Qe.nextNode(),i++)}return Qe.currentNode=Ze,r}p(t){let n=0;for(let o of this._$AV)o!==void 0&&(o.strings!==void 0?(o._$AI(t,o,n),n+=o.strings.length-2):o._$AI(t[n])),n++}},Ft=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,n,o,r){this.type=2,this._$AH=m,this._$AN=void 0,this._$AA=t,this._$AB=n,this._$AM=o,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,n=this._$AM;return n!==void 0&&t?.nodeType===11&&(t=n.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,n=this){t=gt(this,t,n),Lt(t)?t===m||t==null||t===""?(this._$AH!==m&&this._$AR(),this._$AH=m):t!==this._$AH&&t!==Me&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):sc(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==m&&Lt(this._$AH)?this._$AA.nextSibling.data=t:this.T(Ze.createTextNode(t)),this._$AH=t}$(t){let{values:n,_$litType$:o}=t,r=typeof o=="number"?this._$AC(t):(o.el===void 0&&(o.el=Wt.createElement(ta(o.h,o.h[0]),this.options)),o);if(this._$AH?._$AD===r)this._$AH.p(n);else{let a=new fo(r,this),i=a.u(this.options);a.p(n),this.T(i),this._$AH=a}}_$AC(t){let n=Jr.get(t.strings);return n===void 0&&Jr.set(t.strings,n=new Wt(t)),n}k(t){vo(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,o,r=0;for(let a of t)r===n.length?n.push(o=new e(this.O($t()),this.O($t()),this,this.options)):o=n[r],o._$AI(a),r++;r<n.length&&(this._$AR(o&&o._$AB.nextSibling,r),n.length=r)}_$AR(t=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);t!==this._$AB;){let o=zr(t).nextSibling;zr(t).remove(),t=o}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},mt=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,n,o,r,a){this.type=1,this._$AH=m,this._$AN=void 0,this.element=t,this.name=n,this._$AM=r,this.options=a,o.length>2||o[0]!==""||o[1]!==""?(this._$AH=Array(o.length-1).fill(new String),this.strings=o):this._$AH=m}_$AI(t,n=this,o,r){let a=this.strings,i=!1;if(a===void 0)t=gt(this,t,n,0),i=!Lt(t)||t!==this._$AH&&t!==Me,i&&(this._$AH=t);else{let s=t,l,c;for(t=a[0],l=0;l<a.length-1;l++)c=gt(this,s[o+l],n,l),c===Me&&(c=this._$AH[l]),i||=!Lt(c)||c!==this._$AH[l],c===m?t=m:t!==m&&(t+=(c??"")+a[l+1]),this._$AH[l]=c}i&&!r&&this.j(t)}j(t){t===m?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},ho=class extends mt{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===m?void 0:t}},go=class extends mt{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==m)}},mo=class extends mt{constructor(t,n,o,r,a){super(t,n,o,r,a),this.type=5}_$AI(t,n=this){if((t=gt(this,t,n,0)??m)===Me)return;let o=this._$AH,r=t===m&&o!==m||t.capture!==o.capture||t.once!==o.once||t.passive!==o.passive,a=t!==m&&(o===m||r);r&&this.element.removeEventListener(this.name,this,o),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},bo=class{constructor(t,n,o){this.element=t,this.type=6,this._$AN=void 0,this._$AM=n,this.options=o}get _$AU(){return this._$AM._$AU}_$AI(t){gt(this,t)}};var cc=_o.litHtmlPolyfillSupport;cc?.(Wt,Ft),(_o.litHtmlVersions??=[]).push("3.3.3");var na=(e,t,n)=>{let o=n?.renderBefore??t,r=o._$litPart$;if(r===void 0){let a=n?.renderBefore??null;o._$litPart$=r=new Ft(t.insertBefore($t(),a),a,void 0,n??{})}return r._$AI(e),r};var xo=globalThis,He=class extends Te{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=na(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return Me}};He._$litElement$=!0,He.finalized=!0,xo.litElementHydrateSupport?.({LitElement:He});var uc=xo.litElementPolyfillSupport;uc?.({LitElement:He});(xo.litElementVersions??=[]).push("4.2.2");var oa=`:host,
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
`,ra=`.ecco-scope {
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
`;function dc(e,t){return t.map(n=>n&&e?e[n]:void 0)}function pc(e,t){if(!e||!t||e.length!==t.length)return!1;for(let n=0;n<e.length;n+=1)if(!Object.is(e[n],t[n]))return!1;return!0}var fn=class{constructor(t=[]){G(this,"ids");G(this,"last",null);this.ids=t}setIds(t){this.ids=t,this.last=null}update(t,n=[]){let o=[...dc(t,this.ids),...n];return pc(this.last,o)?!1:(this.last=o,!0)}reset(){this.last=null}};var aa=e=>/^[\x20-\x7e]*$/.test(e);function hn(e,t=200){let n=String(e??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>t?`${n.slice(0,Math.max(0,t-3))}...`:n}function yo(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}var la=600,fc=56;function hc(e){return typeof e=="number"&&Number.isFinite(e)&&e>0&&e<la}function gc(e,t){let n=typeof e=="number"&&Number.isFinite(e)&&e>0?e:null;if(n===null)return null;let o=typeof t=="number"&&Number.isFinite(t)&&t>0?t:null;return o!==null&&o>=la?Math.max(n,o):n}function ca(e){let t=typeof e.clientWidth=="number"?e.clientWidth:null,n=e.ownerDocument?.defaultView??null,o=n!==null&&typeof n.innerWidth=="number"?n.innerWidth:null;return gc(t,o)}function gn(e){return e.enabled!==!0||!hc(e.widthPx)?"plain":e.forced?"held":e.userOpen===!0?"open":"folded"}function ua(e,t){return t==="folded"?!0:t==="open"?!1:e}var ia=e=>`ecco-pfold-${e}-head`,sa=e=>`ecco-pfold-${e}-body`,mc=e=>e!=="open",ko=e=>String(e).replace(/\s+/g," ").trim();function da(e,t,n,o,r){let a=n.mode==="folded",i=mc(n.mode)?ko(n.status):"";return e`<div class="ecco-pfold" data-pfold=${n.id} data-pfold-mode=${n.mode}>
    <div class="ecco-pfold__head"><button type="button" class="ecco-pfold__btn" id=${ia(n.id)} aria-expanded=${a?"false":"true"} aria-controls=${sa(n.id)} aria-disabled=${n.mode==="held"?"true":"false"} data-pfold-toggle @click=${r}><span class="ecco-pfold__text"><span class="ecco-pfold__title">${ko(n.title)}</span><span class="ecco-pfold__hint">${ko(n.hint)}</span>${i===""?t:e`<span class="ecco-pfold__status" data-pfold-status title=${i}>${i}</span>`}</span><span class="ecco-pfold__chev" aria-hidden="true"></span></button></div>
    <div class="ecco-pfold__body" id=${sa(n.id)} role="region" aria-labelledby=${ia(n.id)} ?hidden=${a}>${a?t:o}</div></div>`}var pa=`
.ecco-pfold { display: block; min-width: 0; }
.ecco-pfold__head { margin: 0; }
.ecco-pfold__btn { display: flex; align-items: center; gap: 12px; box-sizing: border-box; width: 100%; min-height: ${fc}px; margin: 0; padding: 8px 14px; text-align: left; font: inherit; color: var(--ecco-text); background: var(--ecco-tile); border: 1px solid var(--ecco-border-strong); border-radius: var(--ecco-r-field); cursor: pointer; -webkit-tap-highlight-color: transparent; }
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
`;function fa(e){return e==="low"||e==="full"?e:"auto"}function bc(e){let t=[];e.reducedTransparency===!0&&t.push("reduced-transparency"),typeof e.deviceMemory=="number"&&Number.isFinite(e.deviceMemory)&&e.deviceMemory<=2&&t.push("device-memory"),typeof e.hardwareConcurrency=="number"&&Number.isFinite(e.hardwareConcurrency)&&e.hardwareConcurrency<=4&&t.push("hardware-threads");let n=e.frameMs;return n&&n.length>=2&&n.slice(0,2).every(o=>typeof o=="number"&&Number.isFinite(o)&&o>50)&&t.push("slow-frames"),t}function _c(e,t={}){let n=fa(e);return n==="low"||n==="full"?n:bc(t).length?"low":"full"}var et,mn=class{constructor(){Fr(this,et,!1)}resolve(t,n={}){let o=fa(t);return o!=="auto"?(so(this,et,!1),o):(_c("auto",n)==="low"&&so(this,et,!0),io(this,et)?"low":"full")}get isLow(){return io(this,et)}};et=new WeakMap;function ha(e){let t={};if(!e)return t;try{typeof e.matchMedia=="function"&&(t.reducedTransparency=!!e.matchMedia("(prefers-reduced-transparency: reduce)").matches)}catch{}let n=e.navigator;return n&&(typeof n.deviceMemory=="number"&&(t.deviceMemory=n.deviceMemory),typeof n.hardwareConcurrency=="number"&&(t.hardwareConcurrency=n.hardwareConcurrency)),t}var ga={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},ma=e=>(...t)=>({_$litDirective$:e,values:t}),bn=class{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,n,o){this._$Ct=t,this._$AM=n,this._$Ci=o}_$AS(t,n){return this.update(t,n)}update(t,n){return this.render(...n)}};var Ut=class extends bn{constructor(t){if(super(t),this.it=m,t.type!==ga.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(t){if(t===m||t==null)return this._t=void 0,this.it=t;if(t===Me)return t;if(typeof t!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(t===this.it)return this._t;this.it=t;let n=[t];return n.raw=n,this._t={_$litType$:this.constructor.resultType,strings:n,values:[]}}};Ut.directiveName="unsafeHTML",Ut.resultType=1;var tt=ma(Ut);var So={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",shield:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3z",shieldcheck:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",bolt:"M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",calendar:"M5 5.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1zM4 10h16M8 3.5v4M16 3.5v4",info:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5.5M12 7.6v.01",check:"M5 12.5l4.5 4.5L19 7.5",stop:"M8.3 3h7.4L21 8.3v7.4L15.7 21H8.3L3 15.7V8.3L8.3 3zM9.5 9.5h5v5h-5z",gauge:"M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",sparkle:"M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",chart:"M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",lock:"M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3M12 14.5v2.5",undo:"M9 6L4 11l5 5M4 11h9a6 6 0 0 1 6 6v1",bell:"M6 17v-6a6 6 0 0 1 12 0v6l1.5 2h-15L6 17zM10 21h4",eye:"M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",arrowin:"M12 4v12M7 11l5 5 5-5M5 20h14",arrowout:"M12 20V8M7 13l5-5 5 5M5 4h14",close:"M6 6l12 12M18 6L6 18",cloud:"M7.5 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.3 1.7 3.6 3.6 0 0 1-.6 7.26H7.5z",sliders:"M4 7h8M16 7h4M4 17h4M12 17h8M14 4.5v5M10 14.5v5",play:"M8 5.5v13l11-6.5L8 5.5z",pause:"M8.5 5.5v13M15.5 5.5v13",menu:"M4 7h16M4 12h16M4 17h16",plus:"M12 5v14M5 12h14",minus:"M5 12h14",back:"M19 12H6M11 6l-6 6 6 6"},yh=Object.freeze(Object.keys(So)),ba=e=>typeof e=="string"&&Object.prototype.hasOwnProperty.call(So,e),_a=e=>`i-${e}`;function va(e){let t=new Set,n="";for(let o of e){if(!ba(o))throw new RangeError(`unknown icon name: ${String(o)}`);t.has(o)||(t.add(o),n+=`<symbol id="${_a(o)}" viewBox="0 0 24 24"><path d="${So[o]}"/></symbol>`)}return`<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">${n}</svg>`}function _n(e,t={}){if(!ba(e))throw new RangeError(`unknown icon name: ${String(e)}`);return`<svg class="${["ecco-icon",t.size?`ecco-icon--${t.size}`:"",t.cls&&/^[A-Za-z0-9_ -]+$/.test(t.cls)?t.cls:""].filter(Boolean).join(" ")}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#${_a(e)}"/></svg>`}var vc=[{from:/\bGrid ticks of the TOU slots\b/gi,to:"Grid tick of each time slot"},{from:/\b(?:the\s+)?lease is (?:active|open)\b/gi,to:"a charge session is open"},{from:/\blease ends\b/gi,to:"the charge ends"},{from:/\bregister 230\b/gi,to:"charge current"},{from:/\bdurable records?\b/gi,to:"saved inverter settings"},{from:/\bsnapshots?\b/gi,to:"saved inverter settings"},{from:/\bimport ceiling\b/gi,to:"house import limit"},{from:/\brecovery latch\b/gi,to:"recovery waiting to be cleared"},{from:/\bdead-?man\b/gi,to:"5-minute safety timer"},{from:/\bSHADOW\b/g,to:"advice only"}],wc=e=>e&&e.charAt(0).toUpperCase()+e.slice(1);function nt(e){let t=String(e);for(let n of vc)t=t.replace(n.from,(o,r,a)=>r===0||/[.!?:]\s*$/.test(a.slice(0,r))?wc(n.to):n.to);return t.replace(/(\d)[ \t]?%/g,"$1 %")}var de=(...e)=>e.join(""),xc=[de("Partial protection"," only"),de("can still"," be pressed"),de("firmware gate (a"," flash"),de("Fallback"," V1"),de("in ","V1"),de("Known","-Good"),de("OPEN THE SAFETY"," TAB"),de("Observe"," only"),de("Backup"," reserve"),de("failback"," shadow"),de("Stage"," A")];function yc(e){let t=String(e),n=t.toLowerCase(),o=[];for(let r of xc)(r===de("Backup"," reserve")||r===de("failback"," shadow")?n.includes(r.toLowerCase()):t.includes(r))&&o.push(r);return o}var kc=["registers?","modbus","leases?","snapshots?","transactions?","watchdog","soc","pv","ct","f4","dead-?man","failback","v1","known-good","fallback","tou","write-enable","profile v2"],Sc=["SHADOW","END","Force","Accept"],Ec="sensor|binary_sensor|button|switch|input_boolean|input_number|input_select|input_text|input_datetime|input_button|script|automation|number|select|text|datetime|light|climate|weather|sun|person|update|event|time|date|counter|timer|scene|media_player|calendar|fan|cover|lock|siren|vacuum|water_heater",Ac=new RegExp(`\\b(?:${Ec})\\.[a-z0-9_]{3,}\\b`,"g"),Rc=new RegExp(`\\b(?:${kc.join("|")})\\b`,"gi"),Tc=new RegExp(`\\b(?:${Sc.join("|")})\\b`,"g"),Mc=/\b(?:press|tap|click|hit|use|try|choose|select|run)\s+(?:END|Force|Accept|Start)\b|(?<!\b(?:not|never|cannot|can't|no room to|room to|nothing to)\s)\b(?:raise|increase|turn up)\s+(?:the\s+)?(?:current|limit|import limit|reserve)\b/gi;function Ht(e,t,n,o){n.lastIndex=0;for(let r of o.matchAll(n))e.push({rule:t,match:r[0]})}function ot(e){let t=String(e),n=[];aa(t)||n.push({rule:"not-ascii",match:t.replace(/[\x20-\x7e]/g,"")}),t.length>200&&n.push({rule:"too-long",match:`${t.length} characters`}),t.includes("!")&&n.push({rule:"exclamation",match:"!"}),Ht(n,"percent-spacing",/\d%/g,t),Ht(n,"forbidden-word",Rc,t),Ht(n,"forbidden-word",Tc,t),Ht(n,"entity-id",Ac,t),t.includes("ecco_")&&n.push({rule:"ecco-substring",match:"ecco_"});for(let o of yc(t))n.push({rule:"outdated-phrase",match:o});return Ht(n,"advises-action",Mc,t),n}var Ao={free_power:"Free Power",dump:"Dump to Grid"},Y={armFreePower:"Arm Free Power",armDump:"Arm Dump to Grid",disarm:"Disarm",startNow:"Start now",endRestore:"End and restore settings",confirmTap:"Tap again to confirm.",confirmArm:"Tap again to arm.",cancel:"Cancel",cancelScheduled:"Cancel the scheduled session",armSchedule:"Arm schedule",now:"Now",later:"Later",startField:"Start",setByYou:"set by you",duration:"Duration",maxChargePower:"Max charge power",exportPower:"Export power",stopLevel:"Stop at battery level",scheduledPower:"Scheduled power",scheduledExportPower:"Scheduled export power",scheduledStopLevel:"Scheduled stop level",scheduledDuration:"Scheduled duration",armedTag:"Armed",scheduledTag:"Scheduled"};var Ce={armedLine:"Armed. Ready to start.",startTwoSteps:"Start takes two steps: Arm, then Start now. The arm works once. The dongle checks again and can still refuse.",settingsSaved:"Your original settings are saved when it starts and put back when it ends.",scheduleFreePower:"Schedule a Free Power session. Home Assistant starts it at the time you set.",scheduleDump:"At the start time Home Assistant starts the export. The dongle checks the stop level and the cheap-rate slots again, and refuses a clash with Free Power or a charging slot.",scheduleLocked:"Fields are locked while this schedule is armed. Cancel it above to change them, then arm it again.",scheduleHelpersMissing:"Scheduling is not available.",settingsBack:"Settings go back when it is safe.",noEndLevel:"It runs until the timer ends; there is no stop at a battery level.",startsIn:"Starts in {t}.",timeLeft:"{t} left",noTimer:"--"},vn={free_power:"Check before arming: starts {when}, {kw} for {dur}. It runs until the timer ends.",dump:"Check before arming: starts {when}, exports {kw} down to {stop}, for up to {dur}.",nothingSent:"Nothing is sent until you tap again."},wa={RECOVERY_LATCH:"a recovery is open",SKIP_TONIGHT:"Skip tonight is on",HOLD_BATTERY:"Hold battery is on",PREPARE_POWER_CUT:"Prepare for power cut is on",PROFILE_NOT_VALID:"there is no valid saved profile",SUPERVISION_NOT_STABLE:"the Home Assistant link is not steady yet",DEADMAN_SUSPECT:"the Home Assistant link is not steady",CT_UNTRUSTED:"the grid measurement is not trusted",OTHER_LEASE:"another operation is running"},xa=["PROFILE_MISMATCH"],wn="a start condition is not met",xn="the start conditions cannot be checked right now",Ro="an override is on",ya="the overrides cannot be read, so ECCO will not start an export",ka={hold_battery:"Hold battery is on",skip_tonight:"Skip tonight is on",prepare_power_cut:"Prepare for power cut is on"},he={telemetryOff:"the dongle is not sending readings",telemetryUnreadable:"the dongle's readings cannot be read",configurationOff:"the inverter settings are not being read back",configurationUnreadable:"the inverter settings readback cannot be read",timeOff:"the clock is not trusted yet",timeUnreadable:"the clock check cannot be read",rtcRunning:"the inverter clock is being corrected",rtcUnreadable:"the clock correction state cannot be read",manualWriteRunning:"a manual inverter write is in progress",manualWriteUnreadable:"the manual write state cannot be read",gateClosed:"the start conditions are not met"},Sa={TIME_LEASES:"the clock is not trusted yet",TIME_SCHEDULES:"the Home Assistant clock is not trusted yet",TELEMETRY_OFFLINE:"the dongle is not sending readings",CONFIGURATION_OFFLINE:"the inverter settings are not being read back",TELEMETRY_STALE:"the last reading from the dongle is too old",RECOVERY_LATCH:"a recovery is open",FREE_POWER_ACTIVE:"Free Power is running or waiting to be put back",FREE_POWER_OPERATION:"Free Power is starting or being put back",FREE_POWER_SNAPSHOT:"Free Power is waiting to be put back",DUMP_ACTIVE:"Dump to Grid is running or waiting to be put back",DUMP_OPERATION:"Dump to Grid is starting or being put back",DUMP_SNAPSHOT:"Dump to Grid is waiting to be put back",MANUAL_WRITE:"a manual inverter write is in progress",OVERRIDE_ACTIVE:"Hold battery, Skip tonight or Prepare for power cut is on",OVERRIDE_UNREADABLE:"the overrides cannot be read",RESERVE_UNKNOWN:"your reserve cannot be read",RESERVE_INVALID:"your reserve cannot be read",REVISION_UNREADABLE:"the plan records cannot be read",IMPORT_CEILING_UNREADABLE:"the grid import limit cannot be read",IMPORT_CEILING_INVALID:"the grid import limit is not usable",IMPORT_UNREADABLE:"the grid import reading cannot be read",REQUEST_UNREADABLE:"the charge request cannot be read",IMPORT_HEADROOM:"there is not enough spare grid import room"},To={unreadable:"the stop level cannot be read",belowReserve:"the stop level is below your reserve"},Mo={gentle:"Gentle Charging holds the inverter.",gentleUnreadable:"ECCO cannot tell who holds the inverter. Nothing new will start."},yn={R_START_RECOVERY_REQUIRED:"Not started: a recovery is open. Clear it on the Geek dashboard first.",R_START_SKIP_TONIGHT:"Not started: Skip tonight is on.",R_START_OVERRIDE_ACTIVE:"Not started: Hold battery or Prepare for power cut is on.",R_START_PROFILE_NOT_VALID:"Not started: there is no valid saved profile. Review and save it on the Geek dashboard.",R_START_PROFILE_MISMATCH:"Not started: the inverter no longer matches the saved profile (Gentle only).",R_START_SUPERVISION_NOT_STABLE:"Not started: the Home Assistant link is not steady yet.",R_START_CT_UNTRUSTED:"Not started: the grid measurement is not trusted.",R_START_NO_HEADROOM:"Not started: there is not enough spare grid import room right now.",R_START_OTHER_LATCH:"Not started: another operation is waiting to be put back.",R_DUMP_START_CLOCK_MARGIN:"Not started: a cheap-rate charging slot starts within 5 minutes.",R_RAISE_NO_HEADROOM:"Held: not enough spare import room to raise the current safely. Nothing was changed.",R_F4_LATCHED:"Not changed: a recovery is open."},Co="Not started: refused, retry later. Tell the owner if it persists.",Ea="Start sent. Waiting for the dongle to answer.",Aa="No answer after 30 seconds. Check the state above before trying again.",kn={idleHeadline:"No charging session is running.",idleDetail:"Free Power: ready.",plannedHeadline:"Free Power starts {when}: {kw} for {dur}.",plannedDetail:"Starts in {t}. Your original settings are saved when it starts and put back when it ends.",runningHeadline:"Free Power charging: {kw}, {left} left, ends {end}.",runningHeadlineLate:"Free Power charging: {kw}. It was due to end at {end}.",runningHeadlineNoEnd:"Free Power charging: {kw}.",runningDetail:"Your original settings are saved and will be put back at the end. It runs until the timer ends; there is no stop at a battery level.",heldHeadline:"Held: {reason}.",heldDetailNothing:"Nothing is charging.",heldBusy:"Waiting for the inverter (busy). ECCO retries by itself.",stoppedHeadline:"Free Power ended: {why}.",stoppedDetail:"Your settings are back as they were.",needsYouHeadline:"Free Power needs you. Your settings may not be back to normal and ECCO will not retry by itself.",needsYouDetail:"New sessions are blocked. If grid charging is still running, use STOP GRID CHARGING at the top. Recovery: Geek dashboard, Recovery.",unknownHeadline:"Free Power cannot be read right now. Nothing will start.",unknownDetail:"Values show --, never 0."},Gt={stopLevel:"stop level reached",time:"time reached",you:"you ended it",safety:"stopped for safety"},ne={nowSeg:"Start now or later",scheduleHeading:"Schedule",notReported:"not reported",heldBy:"Held",startOff:"Start is off: {why}.",scheduleHoldOff:"Arm schedule is off: {why}.",scheduleValueUnreadable:"a scheduled value cannot be read",scheduleChangeSaving:"a change is still being saved",armFirst:"Arm first, then Start now.",durationChips:"Common lengths",lastAnswer:"Last answer: {t}",scheduleNotArmed:"Not armed: {t}",scheduleArmed:"Schedule armed.",scheduleCancelled:"Schedule cancelled.",scheduleStarted:"Started.",scheduleGeneric:"Home Assistant did not carry this out. Nothing was changed.",scheduleFailed:"Failed to start. Nothing was changed.",noValue:"--",valueNotAvailable:"not available",scheduleStartsIn:"Starts in {t}",scheduleStarting:"Starting...",runningHeading:"Running",endedLine:"Last session ended: {why}."};var Cc="no reading available";function No(e,t,n,o,r){return{n:e,unit:t,state:n,reason:o,text:r,hasValue:n==="known"||n==="estimate"||n==="stale"}}var Ra=(e,t)=>t?`${e} ${t}`:e;function Ee(e,t=""){return No(e,t,"known","",Ra(e,t))}function Ne(e,t={}){let n=hn(e,180)||Cc,o=t.dashes?"--":"Not available";return No(o,"",t.state==="unknown"?"unknown":"unavailable",n,`${o}: ${n}`)}function Sn(e){return e.hasValue?No(e.n,e.unit,"estimate","",`about ${Ra(e.n,e.unit)}`):e}var En=e=>typeof e=="number"&&Number.isFinite(e);function Ge(e,t={}){if(!En(e))return Ne(t.reason??"no power reading",t);let n=t.abs?Math.abs(e):e;if(Math.round(Math.abs(n))>=1e3){let r=(n/1e3).toFixed(1);return Ee(r==="-0.0"?"0.0":r,"kW")}let o=Math.round(n);return Ee(String(Object.is(o,-0)?0:o),"W")}function An(e,t={}){let n=t.min??0,o=t.max??100;if(!En(e))return Ne(t.reason??"no percentage reading",t);if(e<n||e>o)return Ne(t.reason??"the reading is out of range",t);let r=t.digits??0,a=e.toFixed(r);return Ee(a==="-0"||/^-0\.0+$/.test(a)?a.slice(1):a,"%")}function rt(e,t={}){if(!En(e)||e<0)return Ne(t.reason??"no duration available",t);let n=Math.round(e);if(n<60)return Ee(String(n),"min");let o=Math.floor(n/60),r=n%60;return Ee(r===0?`${o} h`:`${o} h ${r} min`)}function Ta(e,t={}){return!En(e)||e<0?Ne(t.reason??"no price available",t):Ee(`GBP ${e.toFixed(2)}`)}var Oo=e=>e.hasValue?e.unit?`${e.n} ${e.unit}`:e.n:"--",be=e=>Oo(Ge(e,{dashes:!0})),Ma=e=>Oo(An(e,{dashes:!0})),Ve=e=>Oo(rt(e,{dashes:!0}));function re(e,t){return e.replace(/\{([a-z]+)\}/g,(n,o)=>{let r=t[o];return r==null||r===""?"--":r})}var at={busy:"the inverter is busy",deferred:"waiting for the inverter",interlock:"another operation holds the inverter",busyLine:"Waiting for the inverter (busy). ECCO retries by itself.",more:"and {n} more"};function Vt(e){if(e.visual==="busy")return{reason:at.busy,extra:[at.busyLine]};if(e.visual==="deferred")return{reason:at.deferred,extra:[at.busyLine]};if(e.interlocked)return{reason:at.interlock,extra:e.interlockText?[e.interlockText]:[]};let[t,...n]=e.holdReasons,o=n.length?` (${re(at.more,{n:String(n.length)})})`:"";return{reason:`${t??at.deferred}${o}`,extra:n.length?[`${n.map(r=>r.charAt(0).toUpperCase()+r.slice(1)).join(". ")}.`]:[]}}function Nc(e){return e.lastEnd.words??"ended"}function Ca(e,t={}){let n=kn;switch(e.state){case"planned":{let o=e.schedule;return{headline:re(n.plannedHeadline,{when:o.startText,kw:be(o.powerW),dur:Ve(o.durationMin)}),detail:[o.startsIn?re(n.plannedDetail,{t:o.startsIn}):n.plannedDetail.replace("Starts in {t}. ","Starting now. ")]}}case"running":{let o=e.countdown&&e.endsClock?n.runningHeadline:e.endsClock?n.runningHeadlineLate:n.runningHeadlineNoEnd;return{headline:re(o,{kw:be(t.measuredW??null),left:e.countdown,end:e.endsClock}),detail:[n.runningDetail]}}case"held":{let o=Vt(e);return{headline:re(n.heldHeadline,{reason:o.reason}),detail:[n.heldDetailNothing,...o.extra]}}case"stopped":return{headline:re(n.stoppedHeadline,{why:Nc(e)}),detail:[n.stoppedDetail]};case"needs_you":return{headline:n.needsYouHeadline,detail:[n.needsYouDetail,...e.failureLine?[e.failureLine]:[]]};case"unknown":return{headline:n.unknownHeadline,detail:[n.unknownDetail]};default:return{headline:n.idleHeadline,detail:[n.idleDetail]}}}var bt=e=>f`${tt(_n(e))}`,Na=It`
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
`;function Oc(e){let t=(e??"").trim();if(t===""||t==="unknown"||t==="unavailable")return null;let n=/^[A-Za-z]+/.exec(t)?.[0]?.toUpperCase()??"",o=nt(t.replace(/^[A-Za-z ]+?\s*-\s*/,"").trim()),r=o!==""&&o!==t&&ot(o).length===0;switch(n){case"ARMED":return ne.scheduleArmed;case"CANCELLED":return ne.scheduleCancelled;case"STARTED":return ne.scheduleStarted;case"REJECTED":case"BLOCKED":return r?re(ne.scheduleNotArmed,{t:o}):ne.scheduleGeneric;case"FAILED":return ne.scheduleFailed;default:{let a=nt(t);return ot(a).length===0&&/[a-z]/.test(a)?a:null}}}function Oa(e){let t=e.mode==="now";return f`
    <div class="ecco-seg" role="radiogroup" aria-label=${ne.nowSeg}>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-now" aria-checked=${t?"true":"false"} @click=${()=>e.setMode("now")}>${Y.now}</button>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-later" aria-checked=${t?"false":"true"} @click=${()=>e.setMode("later")}>${Y.later}</button>
    </div>
  `}var Ic=(e,t,n)=>n>t?Math.max(0,Math.min(100,(e-t)/(n-t)*100)):0;function Rn(e){let t=e.field,n=t.value!==null,o=e.format(t.value),r=n?Ic(t.value,t.min,t.max):0,a=t.key;return f`
    <div class="ecco-field" data-field=${a}>
      <div class="ecco-field__row">
        <span class="ecco-field__k">${e.label}${e.tag?f` <span class="ecco-kind">${e.tag}</span>`:m}</span>
        <span class="ecco-field__v" data-value>${o}</span>
      </div>
      <div class="ecco-slider-wrap">
        <input
          type="range"
          class="ecco-slider"
          style=${`--ecco-fill:${r.toFixed(1)}%`}
          min=${String(t.min)}
          max=${String(t.max)}
          step=${String(t.step)}
          .value=${String(n?t.value:t.min)}
          ?disabled=${t.disabled||!n}
          aria-label=${`${e.label}, ${o}`}
          @input=${i=>e.io.preview(a,Number(i.target.value))}
          @change=${i=>e.io.commit(a,Number(i.target.value))}
        />
        ${e.mark?f`<i class="ecco-slider__mark" style=${`--ecco-mark:${e.mark.pct.toFixed(1)}`} aria-hidden="true"></i>`:m}
      </div>
      ${e.mark?f`<p class="ecco-panel-note" data-mark>${e.mark.text}</p>`:e.note?f`<p class="ecco-panel-note" data-mark-note>${e.note}</p>`:m}
    </div>
  `}var Pc=[30,60,120,180];function Io(e,t,n,o){let r=Pc.filter(a=>a>=e.min&&a<=e.max&&Math.abs((a-e.min)/e.step-Math.round((a-e.min)/e.step))<1e-9);return f`
    <div class="ecco-field" data-field-chips=${e.key}>
      ${Rn({field:e,label:t,format:n,tag:Y.setByYou,io:o})}
      ${r.length?f`<div class="ecco-chips-row" role="group" aria-label=${ne.durationChips}>
            ${r.map(a=>f`<button type="button" class="ecco-chip ecco-chip--btn" data-minutes=${String(a)} aria-pressed=${e.value===a?"true":"false"} ?disabled=${e.disabled} @click=${()=>o.commit(e.key,a)}>${n(a)}</button>`)}
          </div>`:m}
    </div>
  `}function Ia(e){if(e.state!=="held")return m;let t=Vt(e);return f`
    <div class="ecco-held" role="status" data-notice="held">
      ${bt("lock")}
      <div><p class="ecco-panel-banner__line">${ne.heldBy}: ${t.reason}.</p>${t.extra.map(n=>f`<p class="ecco-panel-note">${n}</p>`)}</div>
    </div>
  `}function Po(e){let t=e.attempt;return t.phase==="refused"?f`<div class="ecco-refuse" role="status" data-notice="refused">${bt("alert")}<p class="ecco-panel-banner__line">${t.text}</p></div>`:t.phase==="waiting"?f`<p class="ecco-panel-note" role="status" data-notice="waiting">${Ea}</p>`:t.phase==="no_answer"?f`<p class="ecco-panel-note" role="status" data-notice="no-answer">${Aa}</p>`:m}function Do(e,t,n){let o=e.schedule;if(!o.banner)return m;let r=f`<button type="button" class="ecco-btn ecco-btn--tonal" data-act="cancel-schedule" aria-label=${Y.cancelScheduled} @click=${()=>t.cancelSchedule()}>${Y.cancel}</button>`;return e.state==="planned"?f`<div class="ecco-panel-row" data-notice="schedule">${r}</div>`:f`
    <div class="ecco-timebox" data-notice="schedule">
      <div class="ecco-panel-banner">
        ${bt("calendar")}
        <div class="ecco-panel-banner__text">
          <p class="ecco-panel-banner__line">${n(e)}</p>
          <p class="ecco-panel-note">${o.startsIn?re(ne.scheduleStartsIn,{t:o.startsIn}):ne.scheduleStarting}</p>
        </div>
        ${r}
      </div>
    </div>
  `}function $o(e,t,n){let o=!e.canStart&&e.startOffWhy&&(e.armed||e.interlocked||e.holdReasons.length>0)?re(ne.startOff,{why:e.startOffWhy}):null;return f`
    <div class="ecco-panel-stack">
      ${e.armed?f`<p class="ecco-panel-note" data-armed>${Ce.armedLine}</p>`:m}
      <div class="ecco-panel-row">
        <button type="button" class="ecco-btn ecco-btn--tonal" data-act="arm" ?disabled=${!e.canArm} aria-pressed=${e.armed?"true":"false"} @click=${()=>t.arm()}>${e.armed?Y.disarm:n.arm}</button>
        <button type="button" class="ecco-btn ecco-btn--feature" data-act="start" ?disabled=${!e.canStart} @click=${()=>t.start()}>${bt("play")}${Y.startNow}</button>
      </div>
      ${o?f`<p class="ecco-panel-note" data-start-off>${o}</p>`:m}
      <p class="ecco-panel-note">${Ce.startTwoSteps}</p>
    </div>
  `}function Pa(e,t){return e.state!=="running"?m:f`
    <div class="ecco-panel-stack" data-section="end">
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="end" ?disabled=${!e.canEnd} aria-live="polite" @click=${()=>t.tapEnd()}>
        ${bt("undo")}${t.confirming?Y.confirmTap:Y.endRestore}
      </button>
      <p class="ecco-panel-note">${Ce.settingsBack}</p>
    </div>
  `}function Dc(e){let t=Oc(e.schedule.lastResult);return t?f`<p class="ecco-panel-note ${e.schedule.rejected||e.schedule.blocked?"ecco-panel-note--warn":""}" role="status" data-result>${re(ne.lastAnswer,{t})}</p>`:m}function $c(e){let t=e.schedule,n={when:t.startText,kw:be(t.powerW),stop:Ma(t.stopSoc),dur:Ve(t.durationMin)};return re(e.kind==="dump"?vn.dump:vn.free_power,n)}function Lc(e,t){let n=e.schedule,o=t.scheduleHold,r=t.armScheduleConfirming&&o===null;return f`
    <div class="ecco-panel-stack" data-section="arm-schedule">
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="arm-schedule" ?disabled=${n.locked||!n.canArm||o!==null} aria-live="polite" @click=${()=>t.armSchedule()}>
        ${bt("calendar")}${r?Y.confirmArm:Y.armSchedule}
      </button>
      ${r?f`<p class="ecco-panel-note" role="status" data-notice="arm-summary">${$c(e)} ${vn.nothingSent}</p>`:o!==null&&!n.locked?f`<p class="ecco-panel-note ecco-panel-note--warn" data-notice="schedule-hold">${re(ne.scheduleHoldOff,{why:o})}</p>`:m}
    </div>
  `}function Da(e,t,n){let o=e.schedule;return f`
    <div class="ecco-panel-stack" data-panel="later">
      <p class="ecco-panel-note">${n.blurb}</p>
      <div class="ecco-field">
        <label class="ecco-field__k" for="ecco-schedule-start">${Y.startField}</label>
        <input
          id="ecco-schedule-start"
          type="datetime-local"
          class="ecco-panel-input"
          data-field="schedule_start"
          .value=${o.datetimeLocal}
          min=${o.minDatetimeLocal}
          ?disabled=${o.locked}
          @change=${r=>t.setScheduleStart(r.target.value)}
        />
      </div>
      ${n.fields}
      ${o.helpersAvailable?m:f`<p class="ecco-panel-note" data-notice="no-helpers">${Ce.scheduleHelpersMissing}</p>`}
      ${Dc(e)}
      ${Lc(e,t)}
      ${o.locked?f`<p class="ecco-panel-note">${Ce.scheduleLocked}</p>`:m}
    </div>
  `}function $a(e){return e==="scene"||e==="dock"?e:"flat"}function Wc(e){return e==="light"||e==="dark"?e:"auto"}function Fc(e,t,n){if($a(n!==void 0?n:t?.surface)!=="flat")return"dark";let r=Wc(t?.theme!==void 0?t.theme:t?.ecco_theme);return r==="light"||r==="dark"?r:e?.themes?.darkMode===!1?"light":"dark"}function Bt(e,t,n){n===null?e.getAttribute(t)!==null&&e.removeAttribute(t):e.getAttribute(t)!==n&&e.setAttribute(t,n)}function La(e,t,n,o){let r=$a(o!==void 0?o:n?.surface),a=Fc(t,n,r);return Bt(e,"data-ecco-theme",a),Bt(e,"data-surface",r),Bt(e,"data-ecco-motion",n?.motion==="off"?"off":null),a}var Uc=1600;function Hc(e,t){return e===!0?"wall":e===!1?"normal":typeof t=="number"&&Number.isFinite(t)&&t>=Uc?"wall":"normal"}function Wa(e,t,n){if(t!==!0&&t!==!1&&e.getAttribute("data-surface")==="dock")return e.getAttribute("data-ecco-density")==="wall"?"wall":"normal";let o=Hc(t,n);return Bt(e,"data-ecco-density",o==="wall"?"wall":null),o}function Fa(e,t){Bt(e,"data-ecco-perf",t==="low"?"low":"full")}function Oe(e){return(Math.round(e)%1440+1440)%1440}function ce(e,t){return Oe(t-e)}function _t(e){let t=Oe(e),n=o=>(o<10?"0":"")+o;return n(Math.floor(t/60))+":"+n(t%60)}function zt(e){return Number.isInteger(e)&&e>=0&&e<1440&&e%5===0}var Ua=Object.freeze({changeAtMin:0,deltaMin:0});function Ha(e){return e.deltaMin!==0}function Kt(e,t,n){if(n.deltaMin===0||t<=0)return t;let o=ce(e,n.changeAtMin);return o>0&&o<t?t-n.deltaMin:t}function Ga(e,t){for(let n=0;n<=t;n+=5)if(Oe(e+n)<180)return!0;return!1}var zh=Object.freeze({owner:3,intelligence:2,native:1}),Lo=["MISMATCH","PROPOSED","ARMED","EXECUTING","APPLIED_VERIFIED"],x=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),Pe={"charge.targetSoc":{label:"Charge target",unit:"%",min:x.chargeTargetMin,max:x.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:x.bufferMin,max:x.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:x.chargePowerMin,max:x.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:x.stopSocMin,max:x.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:x.exportPowerMin,max:x.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:x.exportDurationMin,max:x.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:x.reserveMin,max:x.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:x.reserveMin,max:x.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},vt=Object.freeze(Object.keys(Pe));function jt(e,t){if(!Object.prototype.hasOwnProperty.call(Pe,e))return{ok:!1,error:"Unknown setting."};let n=Pe[e];if(typeof t!="number"||!Number.isFinite(t))return{ok:!1,error:n.label+" needs a number."};if(n.time)return zt(t)?{ok:!0,value:t}:{ok:!1,error:n.label+" must be a time on the 5-minute grid."};if(t<n.min)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC below "+n.min+" % is not available and is refused, not clamped."}:{ok:!1,error:n.label+" must be at least "+n.min+(n.unit?" "+n.unit:"")+"."};if(t>n.max)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC above "+n.max+" % is not available and is refused, not clamped."}:{ok:!1,error:n.label+" can be at most "+n.max+(n.unit?" "+n.unit:"")+"."};let o=(t-n.min)/n.step;return Math.abs(o-Math.round(o))>1e-9?{ok:!1,error:n.label+" moves in steps of "+n.step+(n.unit?" "+n.unit:"")+"."}:{ok:!0,value:t}}function Va(e,t="owner"){let n={};for(let o of vt){let r=jt(o,e[o]);if(!r.ok)throw new Error(o+": "+r.error);n[o]={value:r.value,source:t,revision:1,state:"PROPOSED",observed:null,proposal:null,external:null}}return{revision:1,fields:n}}function Gc(e){return JSON.parse(JSON.stringify(e))}function ee(e,t){return{ok:!1,settings:e,error:t,updates:[]}}function Ie(e,t,n){let o=n==="proposal"?t.proposal?.value:n==="external"?t.external?.value:t.value;return o===void 0?[]:Pe[e].views.map(a=>({view:a,path:e,kind:n,value:o,state:t.state,preview:t.state!=="APPLIED_VERIFIED"}))}function Tn(e,t){if(!Object.prototype.hasOwnProperty.call(Pe,t.path))return ee(e,"Unknown setting.");let n=Gc(e),o=n.fields[t.path],r=()=>++n.revision;switch(t.type){case"edit":{if(t.expectedRevision!==void 0&&t.expectedRevision!==e.revision)return ee(e,"The settings changed (revision "+e.revision+") since this edit was prepared; reload and review.");let a=jt(t.path,t.value);return a.ok?o.state==="EXECUTING"?ee(e,"An apply is in progress for this setting; it cannot be edited until it ends."):o.external?ee(e,"The native side was changed outside ECCO; resolve that first (adopt it or keep the intended value)."):t.source==="intelligence"?a.value===o.value?{ok:!0,settings:e,updates:[]}:(o.proposal={value:a.value,revision:r()},{ok:!0,settings:n,updates:Ie(t.path,o,"proposal")}):a.value===o.value&&o.source==="owner"?{ok:!0,settings:e,updates:[]}:(o.value=a.value,o.source="owner",o.revision=r(),o.state=o.observed===a.value?"APPLIED_VERIFIED":"PROPOSED",o.proposal&&o.proposal.value===a.value&&(o.proposal=null),{ok:!0,settings:n,updates:Ie(t.path,o,"value")}):ee(e,a.error)}case"adopt-proposal":return o.proposal?o.state==="EXECUTING"?ee(e,"An apply is in progress for this setting."):o.external?ee(e,"Resolve the external native change first."):(o.value=o.proposal.value,o.source="intelligence",o.proposal=null,o.revision=r(),o.state=o.observed===o.value?"APPLIED_VERIFIED":"PROPOSED",{ok:!0,settings:n,updates:Ie(t.path,o,"value")}):ee(e,"There is no Intelligence proposal to adopt.");case"dismiss-proposal":return o.proposal?(o.proposal=null,r(),{ok:!0,settings:n,updates:[]}):ee(e,"There is no Intelligence proposal to dismiss.");case"arm":return o.external?ee(e,"Resolve the external native change before arming."):o.state!=="PROPOSED"&&o.state!=="MISMATCH"?ee(e,"Only a proposed or mismatched setting can be armed (it is "+o.state+")."):(o.state="ARMED",r(),{ok:!0,settings:n,updates:Ie(t.path,o,"value")});case"disarm":return o.state!=="ARMED"?ee(e,"Only an armed setting can be disarmed."):(o.state="PROPOSED",r(),{ok:!0,settings:n,updates:Ie(t.path,o,"value")});case"begin":return o.external?ee(e,"Resolve the external native change before executing."):o.state!=="ARMED"?ee(e,"Only an armed setting can start executing."):(o.state="EXECUTING",r(),{ok:!0,settings:n,updates:Ie(t.path,o,"value")});case"fail":return o.state!=="EXECUTING"?ee(e,"Only an executing setting can fail."):(o.state="MISMATCH",r(),{ok:!0,settings:n,updates:Ie(t.path,o,"value")});case"readback":{let a=o.observed,i=t.observed;return i!==null&&!Number.isFinite(i)?ee(e,"A read-back must be a finite number or null."):i===a?{ok:!0,settings:e,updates:[]}:(o.observed=i,i===null?o.state==="APPLIED_VERIFIED"&&(o.state="PROPOSED"):i===o.value?(o.state="APPLIED_VERIFIED",o.external=null):o.state==="EXECUTING"?o.state="MISMATCH":(o.state==="APPLIED_VERIFIED"||o.state==="MISMATCH"||a!==null&&a!==i)&&(o.external={value:i,revision:n.revision+1},o.state==="APPLIED_VERIFIED"&&(o.state="MISMATCH")),r(),{ok:!0,settings:n,updates:Ie(t.path,o,o.external?"external":"value")})}case"resolve-external":{if(!o.external)return ee(e,"There is no external change to resolve.");if(t.choice==="adopt-native"){let a=jt(t.path,o.external.value);if(!a.ok)return ee(e,"The native value is outside what ECCO accepts ("+a.error+") and cannot be adopted; keep the intended value.");o.value=o.external.value,o.source="native",o.observed=o.external.value,o.state="APPLIED_VERIFIED"}else o.state="PROPOSED";return o.external=null,o.revision=r(),{ok:!0,settings:n,updates:Ie(t.path,o,"value")}}default:return ee(e,"Unknown action.")}}function Ba(e,t){let n=Lo.length-1;for(let o of t)n=Math.min(n,Lo.indexOf(e.fields[o].state));return Lo[n]??"MISMATCH"}function wt(e){if(!Array.isArray(e)||e.length!==x.slots)return{ok:!1,why:"the table does not have six slots"};for(let n of e){if(!n||!zt(n.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(n.source!=="Grid"&&n.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(n.powerW)||!Number.isFinite(n.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let t=0;for(let n=0;n<x.slots;n++){let o=e[n].startMin,r=e[(n+1)%x.slots].startMin,a=ce(o,r);if(a<x.minSlotMin)return{ok:!1,why:"slot "+(n+1)+" is shorter than 5 minutes"};t+=a}return t!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}function Wo(e,t){return e.startMin===t.startMin&&e.powerW===t.powerW&&e.targetSoc===t.targetSoc&&e.source===t.source}function za(e,t){return e.length===t.length&&e.every((n,o)=>Wo(n,t[o]))}var Yt=1440/5,Ka=e=>e.source+"|"+e.powerW+"|"+e.targetSoc;function Vc(e){let t=[];for(let n=0;n<Yt;n++){let o=n*5,r=e[0];for(let a=0;a<e.length;a++){let i=e[a],s=e[(a+1)%e.length];if(ce(i.startMin,o)<ce(i.startMin,s.startMin)){r=i;break}}t.push({powerW:r.powerW,targetSoc:r.targetSoc,source:r.source,from:null})}return t}function _e(e,t,n,o={}){let r=e.baseline.map(a=>({...a}));return{status:t,reasons:n,slots:r,slotReports:qa(r,r.map(()=>"native-fallback"),e.observed??null),fallback:!0,edits:[],intervals:[],refused:[],slotsNeeded:0,deferredToAfterClockChange:!1,...o}}function qa(e,t,n){return e.map((o,r)=>{let a=n&&n.length===e.length?n[r]:null,i=a===null?"PROPOSED":Wo(a,o)?"APPLIED_VERIFIED":"MISMATCH";return{index:r+1,intended:{...o},origin:t[r],observed:a?{...a}:null,state:i}})}function ja(e,t){let n=[];return t.forEach((o,r)=>{let a=e&&e.length===t.length?e[r]:null,i=["startMin","powerW","targetSoc","source"];for(let s of i)(a===null||a[s]!==o[s])&&n.push({slot:r+1,field:s,from:a===null?null:a[s],to:o[s]})}),n}function Bc(e){return{powerW:e.powerW,targetSoc:e.targetSoc,source:e.action==="charge"?"Grid":"None",from:e.action}}function zc(e){if(e.action!=="charge"&&e.action!=="export")return"unknown action";if(!zt(e.startMin))return e.action+" start is not on the 5-minute grid";if(!Number.isInteger(e.durationMin)||e.durationMin<x.minSlotMin||e.durationMin%5!==0)return e.action+" duration must be a multiple of 5 minutes, at least 5";if(e.durationMin>=1440)return e.action+" cannot cover the whole day";if(e.action==="export"){if(!Number.isInteger(e.targetSoc)||e.targetSoc<x.stopSocMin||e.targetSoc>x.stopSocMax)return"export Stop SOC must be "+x.stopSocMin+"-"+x.stopSocMax+" %";if(e.powerW<x.exportPowerMin||e.powerW>x.exportPowerMax)return"export power is outside "+x.exportPowerMin+"-"+x.exportPowerMax+" W"}else{if(!Number.isFinite(e.targetSoc)||e.targetSoc<x.chargeTargetMin||e.targetSoc>x.chargeTargetMax)return"charge target SOC is outside "+x.chargeTargetMin+"-"+x.chargeTargetMax+" %";if(e.powerW<x.chargePowerMin||e.powerW>x.chargePowerMax)return"charge power is outside "+x.chargePowerMin+"-"+x.chargePowerMax+" W"}return null}function Kc(e,t){let n=0;for(let o=0;o<e.length;o++)Wo(e[o],t[o])||n++;return n}function Xa(e){let t=e.day??Ua,n=Math.max(5,e.handoverGapMin??5);if(e.transactionOwner)return _e(e,"REFUSED",["Single writer: "+e.transactionOwner+" owns the inverter right now; nothing is compiled until it ends and its restore is verified."]);let o=wt(e.baseline);if(!o.ok)return _e(e,"REFUSED",["The native baseline is not a valid six-slot day: "+o.why+"."]);if(e.observed){let _=wt(e.observed);if(!_.ok)return _e(e,"CONFLICT",["The observed inverter table is not a valid six-slot day: "+_.why+"; reconcile before planning."]);let y=e.lastApplied??e.baseline;if(!za(e.observed,y)){let P=ja(y,e.observed);return _e(e,"CONFLICT",["The inverter table differs from "+(e.lastApplied?"what ECCO last applied":"the owner's baseline")+" ("+P.length+" field(s), first: slot "+P[0].slot+" "+P[0].field+"). It looks edited outside ECCO; review and adopt it or restore before anything is compiled."])}}let r=[],a=e.intervals.filter(_=>_.action==="export"&&e.controlLocked!==!1?(r.push({action:"export",reason:"Control is locked (grid-loss lock): every export start is refused."}),!1):!0);for(let _ of a){let y=zc(_);if(y)return _e(e,"REFUSED",["Invalid derived interval: "+y+"."],{refused:r})}if(a.filter(_=>_.action==="charge").length>1||a.filter(_=>_.action==="export").length>1)return _e(e,"REFUSED",["Only one charge and one export interval can be derived per cycle."],{refused:r});let i=a.find(_=>_.action==="charge"),s=a.find(_=>_.action==="export");if(i&&s){let _=ce(s.startMin+s.durationMin,i.startMin),y=ce(i.startMin+i.durationMin,s.startMin);if(ce(i.startMin,s.startMin)<i.durationMin||ce(s.startMin,i.startMin)<s.durationMin)return _e(e,"REFUSED",["The export would overlap the charge window; the firmware refuses an export that touches a charge slot."],{refused:r});if(_<n||y<n)return _e(e,"REFUSED",["Fewer than "+n+" minutes between the export and the charge window; time is needed to restore and verify."],{refused:r})}let l=!1;if(Ha(t)){for(let _ of a){let y=Oe(_.startMin+_.durationMin);(_.action==="export"?Ga(_.startMin,_.durationMin):_.startMin<180||y<180)&&(l=!0)}if(l)return _e(e,"REFUSED",["Clock-change night: derived changes that start, end or run between 00:00 and 03:00 wait until the night is over; the native table keeps running unchanged."],{refused:r,deferredToAfterClockChange:!0})}let c=Vc(e.baseline);for(let _ of a){let y=Bc(_);for(let P=0;P<_.durationMin;P+=5)c[(_.startMin+P)/5%Yt]={...y}}let d=[];for(let _=0;_<Yt;_++){let y=c[(_+Yt-1)%Yt];Ka(y)!==Ka(c[_])&&d.push(_*5)}d.length===0&&d.push(e.baseline[0].startMin);let p=d.length;if(p>x.slots)return _e(e,"INFEASIBLE",["Six native slots are not enough: this plan needs "+p+" distinct slots (changes at "+d.map(_=>_t(_)).join(", ")+") and the inverter has exactly "+x.slots+". Nothing is truncated; the native table stays as it is."],{refused:r,slotsNeeded:p,intervals:Ya(a,t)});let h=new Set(d);for(let _ of e.baseline){if(d.length>=x.slots)break;h.has(_.startMin)||(d.push(_.startMin),h.add(_.startMin))}for(d.sort((_,y)=>_-y);d.length<x.slots;){let _=-1,y=0;for(let W=0;W<d.length;W++){let M=ce(d[W],d[(W+1)%d.length])||1440;M>y&&(y=M,_=W)}let P=Oe(d[_]+Math.floor(y/2/5)*5);d.push(P),d.sort((W,M)=>W-M)}let g=_=>c[_/5],w=d.map(_=>{let y=g(_);return{startMin:_,powerW:y.powerW,targetSoc:y.targetSoc,source:y.source}}),S=(_,y)=>{let P=ce(_,y)||1440;for(let W=0;W<P;W+=5){let M=g(Oe(_+W)).from;if(M)return M==="charge"?"derived:charge":"derived:export"}return"native-fallback"},v=0,b=1/0;for(let _=0;_<x.slots;_++){let y=w.map((W,M)=>w[(M+_)%x.slots]),P=Kc(y,e.baseline);P<b&&(b=P,v=_)}let D=w.map((_,y)=>({...w[(y+v)%x.slots]})),A=w.map((_,y)=>{let P=(y+v)%x.slots;return S(w[P].startMin,w[(P+1)%x.slots].startMin)}),I=wt(D);if(!I.ok)return _e(e,"REFUSED",["Internal check failed ("+I.why+"); the native table stays as it is."],{refused:r});let T=za(D,e.baseline);return{status:"OK",reasons:r.map(_=>_.reason),slots:D,slotReports:qa(D,A,e.observed??null),fallback:T,edits:ja(e.observed??e.baseline,D),intervals:Ya(a,t),refused:r,slotsNeeded:p,deferredToAfterClockChange:!1}}function Ya(e,t){return e.map(n=>({action:n.action,startMin:n.startMin,wallMin:n.durationMin,elapsedMin:Kt(n.startMin,n.durationMin,t)}))}var it=["hold_battery","skip_tonight","prepare_power_cut"];function Ja(e,t,n,o){if(!it.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(!Number.isFinite(t))return{ok:!1,error:"The current time is unknown; an override cannot be started without it.",code:"TIME_UNKNOWN"};let r=n??o.defaultExpiryMin[e];if(typeof r!="number"||!Number.isFinite(r))return{ok:!1,error:"An override needs an expiry; there is no open-ended override.",code:"EXPIRY_MISSING"};if(r<o.minExpiryMin)return{ok:!1,error:"The expiry must be at least "+o.minExpiryMin+" minutes.",code:"EXPIRY_BELOW_MIN"};let a=o.maxExpiryMin[e];if(r>a)return{ok:!1,error:"The expiry can be at most "+a+" minutes for this override.",code:"EXPIRY_ABOVE_CAP"};let i={kind:e,startedAtMin:t,expiresAtMin:t+r};if(e==="prepare_power_cut"){let s=o.powerCutReservePct;if(!Number.isFinite(s)||s<x.reserveMin||s>x.reserveMax)return{ok:!1,error:"The power-cut reserve must be "+x.reserveMin+"-"+x.reserveMax+" %.",code:"POWER_CUT_RESERVE_RANGE"};i.reservePct=s}return{ok:!0,override:i}}var qt={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},Xt=Object.freeze({hold_battery:qt.hold_cap.max,skip_tonight:qt.skip_cap.max,prepare_power_cut:qt.cut_cap.max}),xt=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"}),jc=[{key:"minExpiryMin",bound:"min_expiry",label:"Shortest allowed override"},{key:"holdDefaultMin",bound:"hold_default",label:"Hold battery default"},{key:"holdCapMin",bound:"hold_cap",label:"Hold battery maximum"},{key:"skipUntilMin",bound:"skip_until",label:"Skip tonight ends at"},{key:"skipCapMin",bound:"skip_cap",label:"Skip tonight maximum"},{key:"cutDefaultMin",bound:"cut_default",label:"Prepare for power cut default"},{key:"cutCapMin",bound:"cut_cap",label:"Prepare for power cut maximum"},{key:"cutReservePct",bound:"cut_reserve",label:"Power-cut reserve"}];function st(e){if(typeof e!="number"||!Number.isFinite(e)||e<0)return"unknown";let t=Math.round(e);if(t<60)return t+" min";let n=Math.floor(t/1440),o=Math.floor((t-n*1440)/60),r=t%60,a=[];return n>0&&a.push(n+(n===1?" day":" days")),o>0&&a.push(o+" h"),r>0&&a.push(r+" min"),a.join(" ")}function Qa(e,t){if(e.bound==="skip_until")return _t(t);let n=qt[e.bound];return n.unit==="min"?st(t):t+" "+n.unit}function Yc(e,t,n){let o=qt[e.bound];return typeof t!="number"||!Number.isFinite(t)?(n.push(e.label+" is not set or cannot be read."),null):Number.isInteger(t)?t<o.min?(n.push(e.label+" must be at least "+Qa(e,o.min)+"."),null):t>o.max?(n.push(e.label+" can be at most "+Qa(e,o.max)+"."),null):(t-o.min)%o.step!==0?(n.push(e.label+" moves in steps of "+o.step+(o.unit==="%"?" %":" min")+"."),null):t:(n.push(e.label+" must be a whole number."),null)}function Fo(e,t={}){if(e==null||typeof e!="object")return{ok:!1,reasons:["No override limits are configured, so no override can be started."],codes:["POLICY_UNCONFIRMED"]};let n=[],o=[];e.confirmed!==!0&&n.push("The owner has not confirmed the override limits (the switch is off or cannot be read), so no override can be started.");let r={};for(let d of jc){let p=Yc(d,e[d.key],n);p!==null&&(r[d.key]=p)}let a=r.minExpiryMin,i=(d,p,h)=>{a!==void 0&&p!==void 0&&p<a&&n.push(d+" default is shorter than the shortest allowed override."),p!==void 0&&h!==void 0&&p>h&&n.push(d+" default is longer than its maximum.")};i("Hold battery",r.holdDefaultMin,r.holdCapMin),i("Prepare for power cut",r.cutDefaultMin,r.cutCapMin),a!==void 0&&r.skipCapMin!==void 0&&r.skipCapMin<a&&n.push("Skip tonight maximum is shorter than the shortest allowed override.");let s=r.cutReservePct;s!==void 0&&(s<x.reserveMin||s>x.reserveMax)&&n.push("The power-cut reserve must be "+x.reserveMin+"-"+x.reserveMax+" %.");let l=t.currentReservePct;if(typeof l=="number"&&Number.isFinite(l)?s!==void 0&&s<l&&n.push("The power-cut reserve ("+s+" %) is below the current backup reserve ("+l+" %); it would not raise anything."):o.push("The current backup reserve is not known, so the power-cut reserve cannot be compared with it here. An override can only raise a reserve."),n.length>0){let d=[];return e.confirmed!==!0&&d.push("POLICY_UNCONFIRMED"),n.length>d.length&&d.push("POLICY_INVALID"),{ok:!1,reasons:n,codes:d}}return{ok:!0,config:Object.freeze({minExpiryMin:r.minExpiryMin,holdDefaultMin:r.holdDefaultMin,holdCapMin:r.holdCapMin,skipUntilMin:r.skipUntilMin,skipCapMin:r.skipCapMin,cutDefaultMin:r.cutDefaultMin,cutCapMin:r.cutCapMin,cutReservePct:r.cutReservePct}),warnings:o}}function qc(e){return!!e&&(e.deltaMin===0||e.deltaMin===60||e.deltaMin===-60)&&Number.isInteger(e.changeAtMin)&&e.changeAtMin>=0&&e.changeAtMin<1440}function Za(e,t,n){if(!Number.isInteger(e)||e<0||e>=1440)return{ok:!1,error:"The local time is unknown."};if(!Number.isInteger(t)||t<0||t>=1440)return{ok:!1,error:"The end time is not a time of day."};if(!qc(n))return{ok:!1,error:"The clock-change information is not valid."};let o=ce(e,t),r=o===0?1440:o,a=Kt(e,r,n);return a>0?{ok:!0,wallMin:r,expiryMin:a}:{ok:!1,error:"The end time is not in the future."}}function Xc(e,t){let n=NaN;if(t){let o=Za(t.nowWallMin,e.skipUntilMin,t.day);o.ok&&(n=o.expiryMin)}return{minExpiryMin:e.minExpiryMin,defaultExpiryMin:{hold_battery:e.holdDefaultMin,skip_tonight:n,prepare_power_cut:e.cutDefaultMin},maxExpiryMin:{hold_battery:e.holdCapMin,skip_tonight:e.skipCapMin,prepare_power_cut:e.cutCapMin},powerCutReservePct:e.cutReservePct}}var Jc=[30,60,120,240,480,720,1440,2880,4320,10080];function ei(e,t,n){let o=e==="hold_battery"?t.holdCapMin:e==="skip_tonight"?t.skipCapMin:t.cutCapMin,r=e==="hold_battery"?t.holdDefaultMin:e==="prepare_power_cut"?t.cutDefaultMin:null,a=new Set;for(let s of Jc)s>=t.minExpiryMin&&s<=o&&a.add(s);r!==null&&a.add(r),a.add(o);let i=[...a].filter(s=>s>=t.minExpiryMin&&s<=o).map(s=>({id:"d"+s,label:st(s),expiryMin:s,untilMin:null,isDefault:r===s}));if((e==="hold_battery"||e==="skip_tonight")&&n){let s=Za(n.nowWallMin,t.skipUntilMin,n.day);s.ok&&s.expiryMin>=t.minExpiryMin&&s.expiryMin<=o&&i.push({id:"until",label:"until "+_t(t.skipUntilMin),expiryMin:s.expiryMin,untilMin:t.skipUntilMin,isDefault:e==="skip_tonight"})}return i.sort((s,l)=>s.expiryMin-l.expiryMin||s.id.localeCompare(l.id))}function ti(e,t,n,o,r){if(!o||o.ok!==!0||!o.config)return{ok:!1,error:"The override limits are not valid, so no override can be started."+(o&&o.ok===!1&&o.reasons.length?" "+o.reasons.join(" "):""),code:o&&o.ok===!1&&o.codes&&o.codes[0]||"POLICY_INVALID"};let a=o.config;if(!it.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(n!=null&&(typeof n!="number"||!Number.isInteger(n)))return{ok:!1,error:"The expiry must be a whole number of minutes.",code:"EXPIRY_NOT_WHOLE"};if(e==="prepare_power_cut"){let l=r.currentReservePct;if(typeof l!="number"||!Number.isFinite(l))return{ok:!1,error:"The current backup reserve is not known, so it cannot be shown that the power-cut reserve raises it.",code:"RESERVE_UNKNOWN"};if(a.cutReservePct<l)return{ok:!1,error:"The power-cut reserve ("+a.cutReservePct+" %) is below the current backup reserve ("+l+" %); an override never lowers a reserve.",code:"RESERVE_BELOW_CURRENT"}}let i=Ja(e,t,n,Xc(a,r.clock));if(!i.ok)return i;let s=i.override.expiresAtMin-i.override.startedAtMin;return!(s>0)||!(s<=Xt[e])?{ok:!1,error:"The expiry is beyond the hard ceiling of "+st(Xt[e])+".",code:"EXPIRY_ABOVE_CEILING"}:i}var Qc=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],Zc=Object.freeze(Qc.map(e=>Object.freeze({...e})));var eu=["HIGH","MEDIUM","LOW","INSUFFICIENT"];function Mn(e){return{known:!1,reason:e,state:"PROPOSED"}}function Uo(e,t){if(!e)return Mn("No Intelligence advice is available.");let n=e[t];return n==null?Mn("Intelligence did not provide this."):typeof n!="number"||!Number.isFinite(n)||n<0?Mn("Intelligence provided a value that is not a valid amount."):{known:!0,value:n,state:"PROPOSED",origin:"intelligence",simulated:!1}}var tu=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"];function ni(e){let{advice:t,settings:n,chargePlan:o}=e,r=[],a="UNKNOWN";t&&typeof t.confidence=="string"&&eu.includes(t.confidence)&&(a=t.confidence);let i={known:a!=="UNKNOWN",level:a,state:"PROPOSED"},s,l=t?.chargeFinishMin;if(typeof l=="number"&&Number.isFinite(l)&&l>=0&&l<1440)s={known:!0,value:Math.round(l),state:"PROPOSED",origin:"intelligence",simulated:!1};else if(o&&(o.status==="OK"||o.status==="BUFFER_TOO_SMALL")&&o.finishNominalMin!==null){let g=n.fields["charge.windowStartMin"].value;s={known:!0,value:Oe(g+o.finishNominalMin),state:Ba(n,tu),origin:"planner",simulated:!0},o.status==="BUFFER_TOO_SMALL"&&r.push({origin:"planner",text:"Buffer too small: the stress case overruns the charge window (simulated, not measured)."})}else s=Mn(o&&o.status==="NOTHING_TO_CHARGE"?"No overnight charge is expected to be needed.":"No finish time is available from advice or the planner.");let c=n.fields["reserve.backupPct"],d={known:!0,value:c.value,state:c.state,origin:"settings",simulated:!1};if(t&&Array.isArray(t.why))for(let g of t.why.slice(0,8))typeof g=="string"&&g.trim()&&r.push({origin:"advice",text:g.trim().slice(0,200)});let p=n.fields["charge.targetSoc"];r.push({origin:"settings",text:"Charge target "+p.value+" % ("+p.source+", revision "+p.revision+", "+p.state+")."});let h=n.fields["export.stopSoc"];return r.push({origin:"settings",text:"Export stops at "+h.value+" % ("+h.source+", revision "+h.revision+", "+h.state+")."}),r.push({origin:"settings",text:"Backup reserve "+c.value+" % ("+c.source+", "+c.state+")."}),i.known?a!=="HIGH"&&r.push({origin:"advice",text:"Confidence is "+a+": ECCO holds rather than acts on this forecast."}):r.push({origin:"advice",text:"Confidence is unknown, so nothing here is presented as a firm forecast."}),{importKwh:Uo(t,"expectedImportKwh"),exportKwh:Uo(t,"expectedExportKwh"),solarKwh:Uo(t,"expectedSolarKwh"),chargeFinishMin:s,reservePct:d,confidence:i,why:r}}var nu=60,fg=Object.freeze({targetMin:10,targetMax:100,bufferMin:x.bufferMin,bufferMax:x.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),ou="max_charge_power_effective",hg=Object.freeze({name:ou,kind:"SETPOINT_BOUND",authoritativeW:x.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var gg=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:x.chargePowerMin,maxW:x.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:x.chargePowerMin,maxW:x.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:x.chargePowerMin,maxW:x.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:x.chargePowerMin,maxW:x.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var ru=Object.freeze({stepW:100,minW:x.chargePowerMin,hardMaxW:x.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:x.chargePowerMax,setpointOvershoot:1}),mg=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),au=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),oi={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function iu(){let e={},t={...ru,...au,targetSocPct:"owner setting",bufferMin:nu,gridImportLimitW:"owner setting or unknown"};for(let n of Object.keys(oi)){let o=oi[n];e[n]=Object.freeze({kind:o[0],value:t[n],replacedBy:o[1]})}return Object.freeze(e)}var bg=iu(),_g=2*1440;var Jt=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),su=6,lu=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,cu=/^(\d{2}):(\d{2})$/,uu=/^\d{4}-\d{2}-\d{2} (\d{2}):(\d{2}):\d{2}$/;function N(e,t){if(!t)return null;let n=e[t]?.state;return typeof n!="string"||n===""||n==="unavailable"||n==="unknown"?null:n}function C(e,t){let n=N(e,t);if(n===null)return null;let o=n.trim();if(!lu.test(o))return null;let r=Number(o);return Number.isFinite(r)?r:null}var ue=(e,t)=>N(e,t)==="on";function du(e){if(e===null)return null;let t=cu.exec(e.trim());if(!t)return null;let n=Number(t[1]),o=Number(t[2]);return n>23||o>59?null:n*60+o}function ri(e){if(e===null)return null;let t=uu.exec(e.trim());if(!t)return null;let n=Number(t[1]),o=Number(t[2]);return n>23||o>59?null:n*60+o}function pu(e,t){let n=`sensor.${e}_ecco_timezone${t}_`;return{time:`${n}time`,power:`${n}power`,soc:`${n}soc`,charge:`${n}charge`}}function fu(e){return{fpActive:`binary_sensor.${e}_free_power_active`,fpOp:`binary_sensor.${e}_free_power_operation_in_progress`,fpSnapshot:`binary_sensor.${e}_free_power_snapshot_valid`,dgActive:`binary_sensor.${e}_dump_to_grid_active`,dgOp:`binary_sensor.${e}_dump_to_grid_operation_in_progress`,dgSnapshot:`binary_sensor.${e}_dump_to_grid_snapshot_valid`}}function Ho(e,t){let n=e[t]?.attributes;return n&&typeof n=="object"?n:{}}function ai(e){return typeof e=="number"&&Number.isFinite(e)?e:null}function hu(e,t){let n=w=>({advice:null,available:!1,note:w,chargeTargetPct:null}),o=N(e,t.status);if(o===null)return n("The Intelligence advice is not available (its status cannot be read).");if(ue(e,t.paused))return n("Intelligence is paused by the owner; it publishes no advice.");if(o!=="OK")return n("Intelligence status is "+o+"; it publishes no figures.");if(N(e,t.fresh)!=="on")return n("The Intelligence advice is not fresh; it is not shown as a forecast.");let r=t.charge_target,a=Ho(e,r).advice,i=a&&typeof a=="object"&&!Array.isArray(a)?a:{},s=Ho(e,r).confidence,l=[],c=C(e,r),d=i.binding_constraint;c!==null&&l.push("Charge target advice "+c+" %"+(typeof d=="string"?" (limited by "+d.toLowerCase().replace(/_/g," ")+")":"")+"."),i.conservative_fallback===!0&&l.push("Not enough demand evidence yet, so Intelligence advises keeping the battery well charged.");let p=ai(i.net_need_kwh);p!==null&&l.push("Net overnight need after solar credit: "+p.toFixed(1)+" kWh.");let h=Ho(e,r).blockers;if(Array.isArray(h))for(let w of h.slice(0,4)){let S=w&&typeof w=="object"?w.text:null;typeof S=="string"&&S.trim()&&l.push("Blocked: "+S.trim())}return l.push("Import is the grid energy Intelligence plans for the overnight charge; it does not include daytime import."),{advice:{expectedImportKwh:ai(i.grid_charge_kwh),expectedExportKwh:C(e,t.export_event),expectedSolarKwh:C(e,t.pv_tomorrow),chargeFinishMin:null,confidence:typeof s=="string"?s:null,why:l},available:!0,note:null,chargeTargetPct:c}}function Go(e,t){let n=[],o=[];for(let a=1;a<=su;a++){let i=pu(t,a),s=du(N(e,i.time)),l=C(e,i.power),c=C(e,i.soc),d=N(e,i.charge),p=[];s===null&&p.push("start time"),l===null&&p.push("power"),c===null&&p.push("target SOC"),d!=="Grid"&&d!=="None"&&p.push("charge source"),p.length?o.push("slot "+a+" "+p.join(", ")):n.push({startMin:s,powerW:l,targetSoc:c,source:d})}if(o.length)return{table:null,reason:"The six TOU slots cannot all be read ("+o.join("; ")+"), so no comparison is possible."};let r=wt(n);return r.ok?{table:n,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+r.why+"), so no comparison is made."}}var yt=0,kt=100;function gu(e,t){if(!t)return{known:!1,value:null,reason:"No backup reserve entity is configured (plan.reserve)."};if(e[t]===void 0)return{known:!1,value:null,reason:"The backup reserve entity was not found, so the reserve now is not known."};let n=N(e,t);if(n===null)return{known:!1,value:null,reason:"The backup reserve cannot be read."};let o=C(e,t);return o===null?{known:!1,value:null,reason:"The backup reserve ("+n.trim().slice(0,24)+") is not a number, so it is not used."}:o<yt||o>kt?{known:!1,value:null,reason:"The backup reserve reads "+o+", which is not a percentage from "+yt+" to "+kt+", so it is not used."}:{known:!0,value:o,reason:""}}function De(e,t,n,o=null){if(t===null)return{value:null,reason:n,observed:null};let r=jt(e,t);return r.ok?{value:r.value,reason:"",observed:o}:{value:null,reason:"The value "+t+" is outside what ECCO accepts ("+r.error+")",observed:null}}function ii(e,t){let n=e.plan??{},o=e.free_power,r=e.schedule,a=e.dump_to_grid,i=a?.schedule,s=n.entity_prefix,l={...Jt,...n.advice??{}},c=hu(t,l),d=s?Go(t,s):{table:null,reason:"No TOU slot prefix is configured (plan.entity_prefix), so the six slots are not read."},p=d.table,h=p?p.filter(O=>O.source==="Grid"):[],g=h.length===1?h[0]:null,w={};for(let O of vt)w[O]={value:null,reason:"This card has no entity for it.",observed:null};let S=r?ri(N(t,r.start)):null,v=r?C(t,r.duration):null,b=r?C(t,r.power):o?C(t,o.max_charge_power):null;w["charge.powerW"]=De("charge.powerW",b,"The charge power cannot be read."),w["charge.windowStartMin"]=De("charge.windowStartMin",S,r?"The scheduled charge start cannot be read.":"No schedule is configured, so there is no charge window.");let D=null;S!==null&&v!==null&&Number.isInteger(v)&&v>0&&v<1440&&(D=(S+v)%1440),w["charge.windowEndMin"]=De("charge.windowEndMin",D,r?"The scheduled charge end cannot be worked out (start or duration unreadable, or not on the 5-minute grid).":"No schedule is configured, so there is no charge window."),w["charge.targetSoc"]=De("charge.targetSoc",g?g.targetSoc:null,"The charge target is not stated: the inverter table has no single grid-charge slot to read it from.",g?g.targetSoc:null),w["charge.bufferMin"]={value:null,reason:"No finish-before-window-end buffer is set by any entity this card reads.",observed:null};let A=a?ue(t,a.active):!1,I=i?C(t,i.power):a?C(t,a.export_power):null,T=i?C(t,i.stop_soc):a?C(t,a.stop_soc):null,_=a&&A?C(t,a.active_export_power):null,y=a&&A?C(t,a.active_stop_soc):null,P=i?ri(N(t,i.start)):null,W=i?C(t,i.duration):a?C(t,a.duration):null;w["export.powerW"]=De("export.powerW",I,"The export power cannot be read.",_),w["export.stopSoc"]=De("export.stopSoc",T,"The Stop SOC cannot be read.",y),w["export.startMin"]=De("export.startMin",P,i?"The scheduled export start cannot be read.":"No export schedule is configured, so there is no export start time."),w["export.durationMin"]=De("export.durationMin",W,"The export duration cannot be read.");let M=gu(t,n.reserve);w["reserve.backupPct"]=M.known?De("reserve.backupPct",M.value,M.reason):{value:null,reason:M.reason,observed:null},w["reserve.planningPct"]={value:null,reason:"Intelligence's planning reserve is not read by this card.",observed:null};let J={};for(let O of vt)J[O]=w[O].value!==null?w[O].value:Pe[O].min;let Q=Va(J,"owner"),ke=r?ue(t,r.armed):!1,oe=o?ue(t,o.active):!1,Se=i?ue(t,i.armed):!1,$e=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"],B=["export.stopSoc","export.powerW","export.startMin","export.durationMin"],ie=(O,z)=>{let K=Tn(Q,{type:z,path:O});K.ok&&(Q=K.settings)},$=(O,z,K)=>{for(let V of O)w[V].value!==null&&(K?(ie(V,"arm"),ie(V,"begin")):z&&ie(V,"arm"))};$($e,ke,oe),$(B,Se,A);for(let O of vt){let z=w[O];if(z.value===null||z.observed===null)continue;let K=Tn(Q,{type:"readback",path:O,observed:z.observed});K.ok&&(Q=K.settings)}let F=null;if(c.chargeTargetPct!==null&&w["charge.targetSoc"].value!==null&&c.chargeTargetPct!==w["charge.targetSoc"].value){let O=Tn(Q,{type:"edit",path:"charge.targetSoc",value:c.chargeTargetPct,source:"intelligence"});O.ok&&(Q=O.settings,F=Q.fields["charge.targetSoc"].proposal?.value??null)}let se=vt.map(O=>{let z=w[O],K=Q.fields[O],V=Pe[O];return O==="reserve.backupPct"&&z.value===null&&M.known&&M.value!==null?{path:O,label:V.label,unit:V.unit,known:!0,value:M.value,state:K.state,source:K.source,observed:null,proposal:null,note:"Read from your backup reserve helper. The plan's own settings model holds whole percents from "+V.min+" to "+V.max+" only, so it keeps no figure for this value; the installed overrides accept any reserve from "+yt+" to "+kt+" %."}:{path:O,label:V.label,unit:V.unit,known:z.value!==null,...z.value===null?{reason:z.reason}:{},value:K.value,state:K.state,source:K.source,observed:K.observed,proposal:O==="charge.targetSoc"?F:null}}),le=[],Ye=null;if(p){let O=[],z=te=>w[te].value;if(ke||oe){let te=z("charge.windowStartMin"),qe=z("charge.powerW"),Fe=z("charge.targetSoc");te===null||v===null||qe===null||Fe===null?le.push("The armed charge could not be placed in the table: "+(Fe===null?"its target SOC is unknown.":"its start, duration or power is unreadable.")):O.push({action:"charge",startMin:te,durationMin:v,targetSoc:Fe,powerW:qe})}if(Se||A){let te=z("export.startMin"),qe=z("export.powerW"),Fe=z("export.stopSoc"),R=z("export.durationMin");te===null||qe===null||Fe===null||R===null?le.push("The armed export could not be placed in the table: a start, duration, power or Stop SOC is unreadable."):O.push({action:"export",startMin:te,durationMin:R,targetSoc:Fe,powerW:qe})}let K=null,V=s?fu(s):null;V&&(ue(t,V.fpActive)||ue(t,V.fpOp)||ue(t,V.fpSnapshot))||oe||o&&(ue(t,o.operation_in_progress)||ue(t,o.snapshot_valid))?K="Free Power":(V&&(ue(t,V.dgActive)||ue(t,V.dgOp)||ue(t,V.dgSnapshot))||A||a&&(ue(t,a.operation_in_progress)||ue(t,a.snapshot_valid)))&&(K="Dump to Grid");let We=n.control_lock?N(t,n.control_lock)==="off":!1;!We&&O.some(te=>te.action==="export")&&le.push(n.control_lock?"Control is locked or its state is unreadable, so the export is not placed in the table (fail-safe).":"No grid-loss lock state is configured (plan.control_lock), so an export is not placed in the table (fail-safe)."),Ye=Xa({baseline:p,intervals:O,observed:p,lastApplied:null,transactionOwner:K,controlLocked:!We})}let Le=mu(ni({advice:c.advice,settings:Q}),se,c);return{settings:Q,fields:se,tomorrow:Le,tou:{readable:p!==null,reason:d.reason,observed:p,compile:Ye,notes:le},overrides:[],adviceAvailable:c.available,adviceNote:c.note,currentReserve:M}}function mu(e,t,n){let o=c=>t.find(d=>d.path===c)?.known===!0,r=t.find(c=>c.path==="reserve.backupPct"),a=r!==void 0&&r.known&&r.note!==void 0,i=e.why.filter(c=>c.origin!=="settings"?!0:c.text.startsWith("Charge target ")?o("charge.targetSoc"):c.text.startsWith("Export stops at ")?o("export.stopSoc"):c.text.startsWith("Backup reserve ")?o("reserve.backupPct"):!0).map(c=>c.origin==="settings"&&c.text.startsWith("Backup reserve ")&&a?{...c,text:"Backup reserve "+r.value+" % (owner's helper, no read-back)."}:c);o("charge.targetSoc")||i.push({origin:"settings",text:"Charge target: unknown (no single grid-charge slot to read it from)."}),o("export.stopSoc")||i.push({origin:"settings",text:"Export Stop SOC: unknown (not readable)."}),o("reserve.backupPct")||i.push({origin:"settings",text:"Backup reserve: unknown (no entity configured or readable)."});let s=c=>!c.known&&n.note?{...c,reason:n.note}:c,l=e.reservePct.known&&!o("reserve.backupPct")?{known:!1,reason:t.find(c=>c.path==="reserve.backupPct")?.reason??"Unknown.",state:"PROPOSED"}:e.reservePct.known&&a?{...e.reservePct,value:r.value}:e.reservePct;return{...e,why:i,importKwh:s(e.importKwh),exportKwh:s(e.exportKwh),solarKwh:s(e.solarKwh),chargeFinishMin:s(e.chargeFinishMin),reservePct:l}}var H={mode:"input_select.ecco_gentle_mode",manual_current:"input_number.ecco_gentle_request_manual",target_soc:"input_number.ecco_gentle_manual_target_soc",finish_time:"input_datetime.ecco_gentle_manual_window_end",auto_request:"sensor.ecco_gentle_auto_request",status:"sensor.ecco_gentle_auto_status"},si=5,li=185,ci=5,ui=["Manual","Auto"],Nn=e=>typeof e=="number"&&Number.isInteger(e)&&e>=si&&e<=li&&e%ci===0,Bo=e=>typeof e=="number"&&Number.isInteger(e)&&e>=0&&e<=100,bu=/^([01][0-9]|2[0-3]):[0-5][0-9](?::00)?$/;function di(e){return e==="Manual"||e==="Auto"?{domain:"input_select",service:"select_option",data:{entity_id:H.mode,option:e}}:null}function pi(e){let t=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return Nn(t)?{domain:"input_number",service:"set_value",data:{entity_id:H.manual_current,value:t}}:null}function On(e){let t=typeof e=="number"?e:/^[0-9]{1,3}$/.test(e.trim())?Number(e.trim()):NaN;return Bo(t)?{domain:"input_number",service:"set_value",data:{entity_id:H.target_soc,value:t}}:null}function In(e){let t=e.trim();return bu.test(t)?{domain:"input_datetime",service:"set_datetime",data:{entity_id:H.finish_time,time:t.slice(0,5)+":00"}}:null}function Qt(e){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let t=e;if(Object.keys(e).sort().join(",")!=="data,domain,service"||typeof t.data!="object"||t.data===null||Array.isArray(t.data))return!1;let n=t.data,o=Object.keys(t.data).sort().join(",");return t.domain==="input_select"&&t.service==="select_option"?o==="entity_id,option"&&n.entity_id===H.mode&&(n.option==="Manual"||n.option==="Auto"):t.domain==="input_number"&&t.service==="set_value"?o!=="entity_id,value"?!1:n.entity_id===H.manual_current&&Nn(n.value)||n.entity_id===H.target_soc&&Bo(n.value):t.domain==="input_datetime"&&t.service==="set_datetime"?o==="entity_id,time"&&n.entity_id===H.finish_time&&typeof n.time=="string"&&/^([01][0-9]|2[0-3]):[0-5][0-9]:00$/.test(n.time):!1}var _u="The Gentle charge status is not available.",Cn=(e,t)=>{let n=e[t]?.state;return typeof n=="string"&&n!=="unknown"&&n!=="unavailable"&&n!==""?n:null};function Vo(e,t){let n=Cn(e,t);if(n===null||!/^-?[0-9]+(?:\.[0-9]+)?$/.test(n.trim()))return null;let o=Number(n);return Number.isFinite(o)?o:null}function fi(e){for(let l of[H.mode,H.manual_current,H.target_soc,H.finish_time])if(e[l]===void 0)return null;let t=Cn(e,H.mode),n=t==="Auto"?"Auto":"Manual",o=Vo(e,H.manual_current),r=Vo(e,H.auto_request),a=Vo(e,H.target_soc),i=Cn(e,H.finish_time),s=Cn(e,H.status);return{mode:n,modeReadable:t==="Auto"||t==="Manual",manualCurrent:o!==null&&Nn(o)?o:null,autoCurrent:n==="Auto"&&r!==null&&Nn(r)?r:null,targetSoc:a!==null&&Bo(a)?a:null,finishTime:i!==null&&/^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(i)?i.slice(0,5):null,status:s!==null?s:_u}}function hi(){let e=[];for(let t=si;t<=li;t+=ci)e.push(t);return e}var Z={confirmed:"input_boolean.ecco_plan_overrides_enabled",revision:"input_number.ecco_plan_revision",min_expiry:"input_number.ecco_plan_policy_min_expiry",hold_default:"input_number.ecco_plan_policy_hold_default",hold_cap:"input_number.ecco_plan_policy_hold_cap",skip_until:"input_datetime.ecco_plan_policy_skip_until",skip_cap:"input_number.ecco_plan_policy_skip_cap",cut_default:"input_number.ecco_plan_policy_cut_default",cut_cap:"input_number.ecco_plan_policy_cut_cap",cut_reserve:"input_number.ecco_plan_policy_cut_reserve",hold_battery_start:"input_datetime.ecco_plan_override_hold_battery_start",hold_battery_expires:"input_datetime.ecco_plan_override_hold_battery_expires",skip_tonight_start:"input_datetime.ecco_plan_override_skip_tonight_start",skip_tonight_expires:"input_datetime.ecco_plan_override_skip_tonight_expires",prepare_power_cut_start:"input_datetime.ecco_plan_override_prepare_power_cut_start",prepare_power_cut_expires:"input_datetime.ecco_plan_override_prepare_power_cut_expires",prepare_power_cut_reserve:"input_number.ecco_plan_override_prepare_power_cut_reserve",hold_battery_expires_epoch:"input_number.ecco_plan_override_hold_battery_expires_epoch",skip_tonight_expires_epoch:"input_number.ecco_plan_override_skip_tonight_expires_epoch",prepare_power_cut_expires_epoch:"input_number.ecco_plan_override_prepare_power_cut_expires_epoch"},vu=/^(\d{2}):(\d{2})(?::(\d{2}))?$/,wu=/^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):\d{2}$/;function xu(e){if(e===null)return null;let t=vu.exec(e.trim());if(!t)return null;let n=Number(t[1]),o=Number(t[2]),r=t[3]===void 0?0:Number(t[3]);return n>23||o>59||r>59?null:n*60+o+r/60}function yu(e,t){let n=N(e,t);return n==="on"?!0:n==="off"?!1:null}function gi(e,t,n){let o=N(e,t);if(o===null)return{ok:!1,reason:n+" cannot be read."};let r=wu.exec(o.trim());if(!r)return{ok:!1,reason:n+" is not a date and time."};let a=e[t]?.attributes?.timestamp;return typeof a!="number"||!Number.isFinite(a)?{ok:!1,reason:n+" has no timestamp, so its moment cannot be placed."}:{ok:!0,min:Math.round(a/60),text:r[1]+" "+r[2]+":"+r[3]}}var mi=4102444800,ku="Held through the absolute epoch record: the date-and-time record does not show it running (it reads earlier, has ended or cannot be read). Home Assistant follows the later of the two.",Su="A record of this override cannot be read here, so it is not shown as ended. Home Assistant keeps the hold, and any raised reserve, until a cancel settles it.",Eu="This record is not trusted here (see the problem listed), but Home Assistant keeps the hold, and any raised reserve, while it runs. A cancel ends it.";function Au(e){let t=Math.floor(e/1440),n=e-t*1440,o=t+719468,r=Math.floor(o/146097),a=o-r*146097,i=Math.floor((a-Math.floor(a/1460)+Math.floor(a/36524)-Math.floor(a/146096))/365),s=a-(365*i+Math.floor(i/4)-Math.floor(i/100)),l=Math.floor((5*s+2)/153),c=s-Math.floor((153*l+2)/5)+1,d=l<10?l+3:l-9,p=i+r*400+(d<=2?1:0),h=g=>(g<10?"0":"")+g;return p+"-"+h(d)+"-"+h(c)+" "+h(Math.floor(n/60))+":"+h(n%60)}function Ru(e,t,n){if(e[t]===void 0)return{ok:!1,absent:!0,reason:n+" absolute expiry record is not installed."};let o=C(e,t);if(o===null)return{ok:!1,reason:n+" absolute expiry record cannot be read."};if(o<0||o>mi)return{ok:!1,reason:n+" absolute expiry record is not a time between 0 and "+mi+" seconds."};let r=Math.ceil(o/60);return{ok:!0,min:r,text:Au(r)+" UTC"}}function Tu(e,t,n){if(e.ok&&t.ok){let o=t.min>e.min,r=o?t.min:e.min;return{read:r>n?"active":"cleared",endMin:r,endFrom:o?"epoch":"datetime"}}return e.ok&&!t.ok&&"absent"in t?{read:e.min>n?"active":"cleared",endMin:e.min,endFrom:"datetime"}:e.ok&&e.min>n?{read:"active",endMin:e.min,endFrom:"datetime"}:t.ok&&t.min>n?{read:"active",endMin:t.min,endFrom:"epoch"}:{read:"unreadable",endMin:null,endFrom:null}}function Mu(e,t,n){let o=[],r=[];if(t===null)return n.push("The current time is not known, so stored override records cannot be judged."),{rows:o,records:r};let a=[];for(let i of it){let s=xt[i],l=Z[i+"_start"],c=Z[i+"_expires"],d=Z[i+"_expires_epoch"],p=gi(e,c,s+" expiry"),h=Ru(e,d,s);p.ok||n.push(p.reason),h.ok||("absent"in h?a.push(s):n.push(h.reason));let g=Tu(p,h,t),w=g.endFrom==="epoch"&&h.ok?h.text:p.ok?p.text:null,S=null;if(g.read==="active"&&g.endMin!==null){let v=g.endMin,b=gi(e,l,s+" start");if(!b.ok)n.push(b.reason+" The record is not trusted.");else{let D=v-b.min;if(!(D>0))n.push(s+" starts at or after its expiry. The record is not trusted.");else if(D>Xt[i])n.push(s+" lasts longer than its hard ceiling. The record is not trusted.");else{let A={kind:i,startedAtMin:b.min,expiresAtMin:v},I=!0;if(i==="prepare_power_cut"){let T=C(e,Z.prepare_power_cut_reserve);T===null||!Number.isInteger(T)||T<x.reserveMin||T>x.reserveMax?(n.push(s+" has no readable reserve inside "+x.reserveMin+"-"+x.reserveMax+" %. The record is not trusted."),I=!1):A.reservePct=T}I&&(S={override:A,label:s,expiresText:w??"",remainingMin:Math.max(1,v-t),note:g.endFrom==="epoch"?ku:""})}}}S&&o.push(S),r.push({kind:i,label:s,read:g.read,endMin:g.endMin,endText:g.endMin===null?null:w,note:S?S.note:g.read==="active"?Eu:g.read==="unreadable"?Su:"",epochMissing:!h.ok&&"absent"in h})}return a.length>0&&n.push("The absolute expiry record of "+a.join(", ")+" is not installed (an older helper package), so "+(a.length===1?"it is":"they are")+" judged by the date-and-time record only."),{rows:o,records:r}}function Cu(e){let t=C(e,Z.revision);return t===null?{known:!1,value:null,reason:"The stored plan revision cannot be read."}:!Number.isInteger(t)||t<0?{known:!1,value:null,reason:"The stored plan revision is not a whole number."}:{known:!0,value:t,reason:""}}function Nu(e,t,n,o=null){let r=Object.values(Z),a=r.filter(w=>e[w]===void 0);if(a.length===r.length)return null;let i=yu(e,Z.confirmed),s={confirmed:i,minExpiryMin:C(e,Z.min_expiry),holdDefaultMin:C(e,Z.hold_default),holdCapMin:C(e,Z.hold_cap),skipUntilMin:xu(N(e,Z.skip_until)),skipCapMin:C(e,Z.skip_cap),cutDefaultMin:C(e,Z.cut_default),cutCapMin:C(e,Z.cut_cap),cutReservePct:C(e,Z.cut_reserve)},l=Fo(s,{currentReservePct:n}),c=Fo(s),d=[],{rows:p,records:h}=Mu(e,t,d),g=h.filter(w=>w.read!=="cleared"&&!p.some(S=>S.override.kind===w.kind));return{missing:a,confirmed:i,policy:l,startPolicy:c,socPct:o,revision:Cu(e),active:p,records:h,held:g,problems:d,nowMin:t}}function bi(e,t,n){let o=ii(e,t),r=o.fields.find(l=>l.path==="reserve.backupPct"),a=e.plan?.battery_soc??e.dump_to_grid?.battery_soc,i=a?C(t,a):null,s=Nu(t,n,r&&r.known?r.value:null,i);return s?{...o,overrides:s.active.map(l=>l.override),helpers:s}:{...o,helpers:null}}var q={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function zo(e,t,n){let o={kind:e};return t.untilLocal===!0?o.until_local=!0:typeof t.expiryMin=="number"&&(o.expiry_min=t.expiryMin),typeof n=="number"&&(o.expected_revision=n),{domain:"script",service:"turn_on",data:{entity_id:q.start_script,variables:o}}}function _i(e,t){let n={kind:e};return typeof t=="number"&&(n.expected_revision=t),{domain:"script",service:"turn_on",data:{entity_id:q.cancel_script,variables:n}}}function vi(e){return/^script\.[a-z0-9_]+$/.test(e)?{domain:"script",service:"turn_on",data:{entity_id:e}}:null}function wi(e,t){if(typeof e!="object"||e===null)return!1;if(Qt(e))return!0;let n=e;if(n.domain!=="script"||n.service!=="turn_on"||typeof n.data!="object"||n.data===null)return!1;let o=n.data;if(Object.keys(n.data).some(i=>i!=="entity_id"&&i!=="variables"))return!1;let r=o.entity_id,a=typeof t=="string"&&t!==""&&r===t;return r!==q.start_script&&r!==q.cancel_script&&!a?!1:o.variables===void 0?!0:typeof o.variables!="object"||o.variables===null||a?!1:Object.keys(o.variables).every(i=>i==="kind"||i==="expiry_min"||i==="until_local"||i==="expected_revision")}var Ko=["latch","recovery_banner","recovery_status","f4_state","deadman_armed","alert_active","planned_stop_owed","baseline_tick_overdue","lease_active","lease_status","lease_holding","operator_needed","stop_needs_owner","stop_state","commanded_current","ends_at","import_ceiling","last_reason","free_power_active","dump_active","readiness","readiness_blockers","start_inhibit","plan_export_hold","automation_enabled","nightly_last_result","auto_status","auto_inputs","request_current","mode","target_effective","target_configured","target_basis","window_start","window_end","intent_status","intent_target","intent_latest_finish","battery_soc","battery_power","battery_current","grid_power","house_power","telemetry_online","telemetry_updated","time_trusted","import_trusted","inverter_link_ok","import_ceiling_helper","battery_capacity","start_headroom","grid_charge_current","import_rates_ahead"],jo=e=>typeof e=="string"&&/^[a-z][a-z0-9_]*$/.test(e);function Ou(e){if(!jo(e))throw new RangeError("the device slug must be lower case words joined by underscores");return Object.freeze({latch:"binary_sensor.ecco_recovery_latch",recovery_banner:"sensor.ecco_recovery_banner",recovery_status:`sensor.${e}_ecco_recovery_status`,f4_state:`sensor.${e}_ecco_f4_state`,deadman_armed:`binary_sensor.${e}_ecco_deadman_armed`,alert_active:"binary_sensor.ecco_alert_active",planned_stop_owed:`binary_sensor.${e}_ecco_planned_stop_owed`,baseline_tick_overdue:`binary_sensor.${e}_ecco_baseline_tick_overdue`,lease_active:`binary_sensor.${e}_gentle_charge_active`,lease_status:`sensor.${e}_gentle_charge_status`,lease_holding:`binary_sensor.${e}_gentle_charge_holding`,operator_needed:`binary_sensor.${e}_gentle_charge_operator_needed`,stop_needs_owner:`binary_sensor.${e}_gentle_charge_stop_needs_owner`,stop_state:`sensor.${e}_ecco_gentle_stop_state`,commanded_current:`sensor.${e}_gentle_charge_commanded_current`,ends_at:`sensor.${e}_gentle_charge_ends_at`,import_ceiling:`sensor.${e}_gentle_charge_import_ceiling_in_force`,last_reason:`sensor.${e}_gentle_charge_last_reason`,free_power_active:`binary_sensor.${e}_free_power_active`,dump_active:`binary_sensor.${e}_dump_to_grid_active`,readiness:"sensor.ecco_readiness_gentle",readiness_blockers:"sensor.ecco_readiness_gentle_blockers",start_inhibit:`sensor.${e}_ecco_start_inhibit`,plan_export_hold:"sensor.ecco_plan_export_hold",automation_enabled:"input_boolean.ecco_gentle_automation_enabled",nightly_last_result:"input_text.ecco_nightly_last_result",auto_status:H.status,auto_inputs:"sensor.ecco_gentle_auto_inputs",request_current:"sensor.ecco_gentle_request_current",mode:H.mode,target_effective:"sensor.ecco_gentle_effective_target_soc",target_configured:"sensor.ecco_gentle_configured_target_soc",target_basis:"sensor.ecco_gentle_target_basis",window_start:"sensor.ecco_gentle_window_start",window_end:"sensor.ecco_gentle_window_end",intent_status:"sensor.ecco_intent_tonight_status",intent_target:"sensor.ecco_intent_tonight_target_soc",intent_latest_finish:"sensor.ecco_intent_tonight_latest_finish",battery_soc:"sensor.ecco_battery_soc",battery_power:"sensor.ecco_battery_power",battery_current:"sensor.ecco_battery_current",grid_power:"sensor.ecco_grid_power",house_power:"sensor.ecco_house_power",telemetry_online:`binary_sensor.${e}_telemetry_online`,telemetry_updated:`sensor.${e}_last_telemetry_update`,time_trusted:"binary_sensor.ecco_time_trusted_for_ha_schedules",import_trusted:`binary_sensor.${e}_ecco_import_data_trusted`,inverter_link_ok:`binary_sensor.${e}_ecco_inverter_link_ok`,import_ceiling_helper:"input_number.ecco_gentle_import_ceiling",battery_capacity:"input_number.ecco_battery_model_capacity",start_headroom:"sensor.ecco_readiness_start_headroom",grid_charge_current:`sensor.${e}_ecco_grid_charge_current`,import_rates_ahead:"sensor.ecco_import_rates_ahead"})}var Iu=/^[a-z_]+\.[a-z0-9_]+$/,Pn=e=>typeof e=="string"&&Iu.test(e);function Dn(e,t){let n={...Ou(e)};if(t)for(let o of Ko){let r=t[o];Pn(r)&&(n[o]=r)}return Object.freeze(n)}function xi(e){return{recovery_latch:e.latch,recovery_banner:e.recovery_banner,recovery_status:e.recovery_status,f4_state:e.f4_state,deadman_armed:e.deadman_armed,gentle_active:e.lease_active,free_power_active:e.free_power_active,dump_active:e.dump_active,readiness:e.readiness,readiness_blockers:e.readiness_blockers,target_soc:e.target_effective,target_basis:e.target_basis,window_start:e.window_start,window_end:e.window_end,auto_status:e.auto_status,start_inhibit:e.start_inhibit,alert_active:e.alert_active,plan_export_hold:e.plan_export_hold,intent_status:e.intent_status,intent_target:e.intent_target,planned_stop_owed:e.planned_stop_owed,baseline_tick_overdue:e.baseline_tick_overdue}}var yi=["tonight","gentle","master","settings","full"],Pu=["scene","dock","flat"],Du=["all","now","controls"],$u=/^\/[A-Za-z0-9/_-]*$/,lt=e=>typeof e=="object"&&e!==null&&!Array.isArray(e);function ki(e,t,n=0){let o=[];for(let[r,a]of Object.entries(t))lt(a)?n>=1?o.push(`${e}.${r} is nested too deeply.`):o.push(...ki(`${e}.${r}`,a,n+1)):Pn(a)||o.push(`${e}.${r} must be an entity id.`);return o}function Si(e){let t=[];if(!lt(e))return{ok:!1,errors:["The card needs a configuration."],config:null};let n=e.view===void 0?"gentle":e.view;yi.includes(n)||t.push(`view must be one of ${yi.join(", ")}.`);let o=e.surface===void 0?"flat":e.surface;Pu.includes(o)||t.push("surface must be scene, dock or flat.");let r=e.theme===void 0?e.ecco_theme===void 0?"auto":e.ecco_theme:e.theme;r!=="auto"&&r!=="light"&&r!=="dark"&&t.push("theme must be auto, light or dark.");let a=e.perf===void 0?"auto":e.perf;a!=="auto"&&a!=="low"&&a!=="full"&&t.push("perf must be auto, low or full.");let i=e.motion===void 0?"auto":e.motion;i!=="auto"&&i!=="off"&&t.push("motion must be auto or off.");let s=e.wall===void 0||e.wall==="auto"?"auto":e.wall;s!=="auto"&&typeof s!="boolean"&&t.push("wall must be true, false or auto.");let l=e.gauge===void 0?"dock":e.gauge;l!=="dock"&&l!=="scene"&&t.push("gauge must be dock or scene.");let c=e.plan===void 0?{}:e.plan;lt(c)||t.push("plan must be a mapping.");let d=lt(c)?c.entity_prefix:void 0,p=e.device!==void 0?e.device:d;jo(p)?e.device!==void 0&&d!==void 0&&d!==p&&t.push("device and plan: entity_prefix must be the same name."):t.push("The card needs the dongle's device name: device, or plan: entity_prefix.");let h={},g=e.gentle;if(g!==void 0)if(!lt(g))t.push("gentle must be a mapping.");else for(let[T,_]of Object.entries(g))Ko.includes(T)?Pn(_)?h[T]=_:t.push(`gentle.${T} must be an entity id.`):t.push(`gentle.${T} is not a known key.`);let w=T=>{let _=e[T];return _==null?null:typeof _!="string"||!$u.test(_)?(t.push(`${T} must be a path inside Home Assistant such as /ecco-settings.`),null):_},S={};for(let T of["free_power","schedule","sources"]){let _=e[T];if(_===void 0)continue;if(!lt(_)){t.push(`${T} must be a mapping of entity ids.`);continue}let y=ki(T,_);y.length?t.push(...y):S[T]=_}let v=e.phone_fold;v!==void 0&&typeof v!="boolean"&&t.push("phone_fold must be true or false.");let b=e.settings_part===void 0?"all":e.settings_part;Du.includes(b)?b!=="all"&&n!=="settings"&&t.push("settings_part can only be used with view: settings."):t.push("settings_part must be all, now or controls.");let D=w("gentle_path"),A=w("settings_path"),I=e.time_zone;return I!==void 0&&typeof I!="string"&&t.push("time_zone must be a name such as Europe/London."),t.length?{ok:!1,errors:t,config:null}:{ok:!0,errors:[],config:{type:typeof e.type=="string"?e.type:"custom:ecco-charging-card",view:n,surface:o,theme:r,perf:a,motion:i,wall:s,gauge:l,device:p,plan:lt(c)?{...c,entity_prefix:p}:{entity_prefix:p},gentle:h,gentle_path:D,settings_path:A,...v===!0?{phone_fold:!0}:{},...b==="now"||b==="controls"?{settings_part:b}:{},...S.free_power?{free_power:S.free_power}:{},...S.schedule?{schedule:S.schedule}:{},...S.sources?{sources:S.sources}:{},time_zone:typeof I=="string"?I:null,grid_options:{columns:"full",rows:"auto"}}}}var $n=e=>e&&e.charAt(0).toUpperCase()+e.slice(1),u={cardName:"ECCO Charging",config:{title:"ECCO Charging: the card is not set up correctly.",notConfigured:"Not configured.",waiting:"Waiting for Home Assistant.",zone:"Home Assistant's time zone is not known, so times are not shown.",pickerDescription:"The master Charging card and the Gentle Charging interface: progress, actual power, target, expected finish, the charging window and why."},eyebrowGentle:"Gentle Charging",eyebrowTonight:"Tonight's charge",eyebrowCharging:"Charging",kind:{measured:"Measured",estimate:"Estimate",setting:"Setting",reported:"Reported"},advicePill:"Advice only",pill:{planned:"Planned",planned_not_ready:"Not ready",charging:"Charging",charging_no_charge:"No charge",reduced:"Reduced",held:"Held",ending:"Ending",stopping:"Stopping",target_reached:"Target reached",window_over:"Window over",skipped:"Skipped",held_off:"Held off",stopped:"Stopped",fault:"Needs you",off:"Off",no_plan:"No plan",unknown:"Unknown",needs_look:"Needs a look"},figure:{power:"Actual power",finish:"Expected finish",target:"Target"},powerSub:{charging:"into the battery",none:"No charge measured",notReporting:"Not reporting",notStarted:"Not charging yet"},finishSub:{estimate:"not guaranteed",notStarted:"No forecast until the charge starts",noForecast:"No forecast: an input cannot be read.",noCurrent:"No forecast: the current ECCO will ask for is not known.",done:"Target reached",over:"The window is over",nothing:"Nothing left to add",notInTime:"Not in time",noChargeMeasured:"No forecast: no charge is measured",held:"No forecast while held",notCharging:"Not charging"},targetSub:{none:"No target set",zero:"This slot charges nothing (target 0 %)",configured:"your configured target",table:"your configured target (from the inverter table)",manual:"your manual target"},notAvailable:"Not available",dashes:"--",cost:{label:"Cost of tonight",value:"Not available",sub:"No verified tariff",estimateLabel:"Estimate, today's rates",publishedLabel:"At the published rates",batteryOnly:"Battery charge only, no standing charge and no house use.",tomorrowPartly:"Tomorrow's rates are not all published yet.",tooShort:"The window is too short to add it all, so this is for what it can add.",why:{gap:"Rates are missing for part of the charging window, so no cost is worked out.",negative:"A rate in the window is below zero, so no cost is shown.",no_window:"There is no charging window to price.",no_energy:"The energy to add cannot be worked out: the battery size or level is not known.",no_power:"The charging current is not known, so the cost cannot be worked out."}},inUse:{title:"In use now",labels:{control:"In control",window:"Charging window",chargesTo:"Charges to",level:"Battery level now",toAdd:"Still to add",requested:"Requested current",actual:"Actual current",finish:"Expected finish",room:"Room for charging",rate:"Why this rate"},control:{inverter:"The inverter's own schedule. Gentle Charging is off.",auto:"Gentle Charging, current chosen by ECCO (Auto).",manual:"Gentle Charging, current set by you (Manual).",unknown:"Not known: the Gentle Charging settings cannot be read."},chip:{inverter:"Inverter schedule",gentle:"Gentle Charging",manual:"Your manual settings",none:"Nothing set",unknown:"Not known"},window:{none:"None",noneNote:"No charging window is set.",manualNote:"From your manual finish time. There is no start time."},notSet:"Not set",notAvailable:"Not available",kindEstimate:"Estimate",switchOnLead:"To switch on automatic charging you need:",switchOnUnreadable:"a readable readiness status",actualNone:"No charge measured",actualNoneNote:"Nothing is going into the battery.",actualNotReporting:"Not reporting",actualNotReportingNote:"The battery readings are not fresh.",roomNote:"This is what the start check would allow now. It is a limit, not a promise."},window:{none:"No charging window is set.",slotsUnreadable:"The inverter's time slots cannot be read, so tonight's window is not shown."},rail:{now:"now",est:"est.",finishBy:"finish by",aim:"aim",over:"Window over"},meter:{label:"House import now",notTrusted:"Meter not trusted",notTrustedWhy:"The house import reading is not trusted right now.",notReporting:"The house import reading is not available.",setByYou:"set by you",note:"The limit is never raised. If the house needs the power, ECCO lowers its own charging first."},why:{title:"Why",unavailable:"The Gentle charge status is not available.",onGeek:"The full status sentence is on the Geek dashboard.",assumptionsTitle:"How this is worked out",fullNote:"The battery may take longer near full.",unknownReason:"ECCO Intelligence gave a reason this card does not know."},whyFold:{title:"Why this charge",hint:"What is in use, the reason and the cost",held:"Kept open: the charge is held, reduced or needs a look."},controls:{changeTarget:"Change target",changeTargetInSettings:"See the inverter schedule",setInSettings:"Set the target in Settings and Scheduling.",manualSheetNote:"These are your manual settings. They are used only when the inverter has no charging slot that applies.",manualTarget:"Target battery level (%)",manualFinish:"Finish by (HH:MM)",editsWords:"This edits your manual target and manual finish time, not the inverter table.",save:"Save",cancelEdit:"Cancel",invalidTarget:"The target must be a whole number from 0 to 100.",invalidFinish:"The finish time must be a time such as 05:30.",skip:"Skip tonight",skipIsOn:"Skip tonight is on. Cancel",skipNote:"Skip tonight holds back ECCO's Gentle charge for tonight. It does not change the inverter's own cheap-rate charging.",skipUnavailable:"Skip tonight is not available:",stopPointer:"Stop it with STOP GRID CHARGING at the top of the page.",settingsNote:"Target and finish time are settings; changing them never starts a charge.",openGentle:"Open Gentle Charging",navigating:"Opening"},safety:{stopPointerStopped:"STOP GRID CHARGING stays at the top of the page if grid charging is still running.",refusalHead:"Why a start was refused"},settings:{title:"Gentle Charging settings",mode:"Mode",modeAuto:"Auto",modeManual:"Manual",modeHint:"Auto: ECCO chooses the current. Manual: you choose it.",modeUnreadable:"The mode cannot be read, so ECCO treats it as Manual.",current:"Current",currentAuto:"chosen by ECCO (read only)",currentWaiting:"waiting for measurements",currentNotSet:"not set",currentRange:"5 A to 185 A, in steps of 5 A.",target:"Target battery level",targetHint:"0 % to 100 % (0 means not set).",finish:"Finish by",finishHint:"A time of day such as 05:30.",rule:"ECCO picks the charging current and the dongle enforces the limits. Your target and window decide when it starts and where it stops.",neverStarts:"These settings never start a charge.",status:"Status",inUseTitle:"In use now",gentleControls:"Gentle Charging controls",manualTitleSpare:"Your manual settings (not in use)",manualTitleInUse:"Your manual settings (in use)",manualSpare:"Manual settings are a spare. ECCO uses them only when the inverter has no charging slot that applies.",manualIgnoredToday:"Today the inverter slot applies, so they are ignored.",manualNoSlot:"No inverter slot applies, so ECCO is using these.",manualTargetLabel:"Target battery level",manualFinishNote:"Not used until a target is set.",seeSchedule:"See the inverter schedule",scheduleNote:"The charging window and target in use come from the inverter's time slots. Change them in the slot editor on this page."},master:{title:"Charging",summaryLead:"Tonight",ready:"Ready.",notReady:"Not ready.",readyAttended:"Ready, but only when you start it.",readinessUnknown:"Readiness cannot be read.",freePowerSlot:"Free Power",pillReady:"Ready",pillNotReady:"Not ready",pillStandby:"Standby",pillRunning:"Running",pillHeld:"Held",pillNeedsYou:"Needs you",pillScheduled:"Scheduled",pillEnded:"Ended",pillUnavailable:"Unavailable",pillStillOn:"Still on",fpEnding:"Free Power is ending. Its settings are waiting to be put back.",fpStarting:"Free Power is starting or ending.",fpDeferredOn:"Charging may carry on until your settings are back.",fpDeferredOff:"Waiting for the inverter. ECCO retries by itself.",fpBusyOn:"Your original settings are put back at the end.",fpUnreadableOn1:"Its settings may still be changed.",fpUnreadableOn2:"If grid charging is still running, use STOP GRID CHARGING at the top.",fpUnknownIfOn:"Free Power cannot be read right now, so it is not known whether it is on.",fpUnknownIfOn1:"If it is on, its settings may still be changed.",idle:"No charging session is running.",freePowerRunning:"Free Power is running.",freePowerNoCharge:"No charge is being measured right now.",freePowerPowerNotReporting:"The charging power is not being reported, so no figure is shown.",open:"Open",close:"Close"},unknownGeneric:"Gentle Charging cannot be read. Nothing new will start; charging already running is watched by the dongle.",unknownDetail:"Progress, power and finish time: not available (never shown as 0).",statusFallback:"Gentle charging status cannot be read. Nothing new will start.",detailsGeek:"Details: Geek dashboard.",recoveryPointer:"Open Geek dashboard, Recovery."},Ei=Object.freeze({AUTOMATION_DISABLED:"Gentle automation is switched off",RECOVERY_LATCH:"a recovery is waiting to be cleared",DONGLE_UNAVAILABLE:"the dongle is not reporting",FIRMWARE_NOT_R1:"the dongle firmware is not the expected release",SUPERVISION_UNSTABLE:"the Home Assistant link has not been steady for 10 minutes",URM_NOT_READY:"recovery is not ready",PROFILE_NOT_VALID:"the saved profile is not valid",LIVE_NOT_MATCH:"the inverter does not match the saved profile",IMPORT_DATA_UNTRUSTED:"the grid measurement is not trusted",OVERRIDE_ACTIVE:"an override (Hold battery, Skip tonight or Prepare for power cut) is on",PLAN_INVALID:"there is no valid plan right now",NO_HEADROOM:"there is not enough import headroom",LEGACY_NOT_RETIRED:"an older writer is not yet confirmed retired",OWNER_NOT_PRESENT:"no commissioning session is open",UNATTENDED_NOT_ALLOWED:"unattended charging is not allowed yet",ALERT_DRILL_STALE:"the alert drill is more than 30 days old",RESTORE_MODE_NOT_FULL:"the dongle recovery mode is not FULL (set it to FULL in the Recovery panel)",OUTSIDE_WINDOW:"it is outside the charging window"}),Ln="a start condition is not met",Yo=Object.freeze({WINDOW_UNDERIVABLE:"no charging window is open right now",TARGET_INVALID:"no target battery level is set"}),qo=Object.freeze({AUTOMATION_DISABLED:"Gentle automation switched on",RECOVERY_LATCH:"the recovery cleared",DONGLE_UNAVAILABLE:"the dongle reporting",FIRMWARE_NOT_R1:"the expected dongle firmware",SUPERVISION_UNSTABLE:"a steady Home Assistant link for 10 minutes",URM_NOT_READY:"recovery ready",PROFILE_NOT_VALID:"a valid saved profile",LIVE_NOT_MATCH:"the inverter matching the saved profile",IMPORT_DATA_UNTRUSTED:"a trusted grid measurement",OVERRIDE_ACTIVE:"no override on (Hold battery, Skip tonight or Prepare for power cut)",PLAN_INVALID:"a valid plan",NO_HEADROOM:"enough import headroom",LEGACY_NOT_RETIRED:"the older charging writer confirmed retired",OWNER_NOT_PRESENT:"a commissioning session opened by you",UNATTENDED_NOT_ALLOWED:"unattended charging allowed by you",ALERT_DRILL_STALE:"an alert drill within the last 30 days",RESTORE_MODE_NOT_FULL:"the dongle recovery mode set to FULL",OUTSIDE_WINDOW:"to be inside the charging window"}),Ai=Object.freeze({WINDOW_UNDERIVABLE:"a charging window that is open now or opens within 12 hours",TARGET_INVALID:"a target battery level above 0 %"}),Gg=Object.freeze({RECOVERY_LATCH:"A recovery is waiting to be cleared, so no charge will start.",SKIP_TONIGHT:"Skip tonight is on: no charge will start tonight.",HOLD_BATTERY:"Hold battery is on: ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",PREPARE_POWER_CUT:"Prepare for power cut is on: ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup.",PROFILE_NOT_VALID:"The saved profile is not valid, so charging will not start.",PROFILE_MISMATCH:"The inverter no longer matches the saved profile, so charging will not start.",SUPERVISION_NOT_STABLE:"The Home Assistant link is not steady yet, so charging will not start.",CT_UNTRUSTED:"The grid measurement is not trusted, so charging will not start.",OTHER_LEASE:"Another ECCO operation is running, so a new one will not start.",DEADMAN_SUSPECT:"Home Assistant has been quiet for a while, so a new charge will not start."}),Ri=Object.freeze({RECOVERY_LATCH:"a recovery is waiting to be cleared",PROFILE_NOT_VALID:"the saved profile is not valid",PROFILE_MISMATCH:"the inverter no longer matches the saved profile",SUPERVISION_NOT_STABLE:"the Home Assistant link is not steady yet",CT_UNTRUSTED:"the grid measurement is not trusted",OTHER_LEASE:"another ECCO operation is running",DEADMAN_SUSPECT:"Home Assistant has been quiet for a while"});var Xo=["SKIP_TONIGHT","HOLD_BATTERY","PREPARE_POWER_CUT"],Ti=Object.freeze({HOLD_BATTERY:"ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",PREPARE_POWER_CUT:"ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup.",SKIP_TONIGHT:"No charge will start tonight."}),Mi=Object.freeze({SKIP_TONIGHT:"Skip tonight",HOLD_BATTERY:"Hold battery",PREPARE_POWER_CUT:"Prepare for power cut"}),St=Object.freeze({CONFIGURED:"your configured target",INTENT_ACCEPTED:"Intelligence's target, accepted",INTENT_CLAMPED:"Intelligence's target, limited by your bounds",INTENT_INVALID_FALLBACK:"Intelligence advice was not usable, so your configured target",UNAVAILABLE:"no target available"}),Ci=Object.freeze({R_START_RECOVERY_REQUIRED:"Not started: a recovery is open. Clear it on the Geek dashboard first.",R_START_SKIP_TONIGHT:"Not started: Skip tonight is on.",R_START_OVERRIDE_ACTIVE:"Not started: Hold battery or Prepare for power cut is on.",R_START_PROFILE_NOT_VALID:"Not started: there is no valid saved profile. Review and save it on the Geek dashboard.",R_START_PROFILE_MISMATCH:"Not started: the inverter no longer matches the saved profile (Gentle only).",R_START_SUPERVISION_NOT_STABLE:"Not started: the Home Assistant link is not steady yet.",R_START_CT_UNTRUSTED:"Not started: the grid measurement is not trusted.",R_START_NO_HEADROOM:"Not started: there is not enough spare grid import room right now.",R_START_OTHER_LATCH:"Not started: another operation is waiting to be put back.",R_DUMP_START_CLOCK_MARGIN:"Not started: a cheap-rate charging slot starts within 5 minutes.",R_RAISE_NO_HEADROOM:"Held: not enough spare import room to raise the current safely. Nothing was changed.",R_F4_LATCHED:"Not changed: a recovery is open."}),Ni="Not started: refused, retry later. Tell the owner if it persists.",Oi=Object.freeze({DEMAND:"what the house is expected to use overnight",RESERVE:"your reserve plus a margin",DESIRED_MORNING_SOC:"the battery level you want in the morning",MAX_SOC:"the most the battery can hold",CHARGE_WINDOW:"how much the charging window can add",NO_DEMAND_EVIDENCE:"not having enough evidence yet of what the house uses overnight"}),Ii=Object.freeze({TARGET:"the target covers what the house is expected to use",SHORTFALL:"even a full charge may not cover the whole period",CHARGE_WINDOW_LIMIT:"the window cannot reach the target at the charging power allowed",CONSERVATIVE_DEMAND_DEFAULT:"overnight use is still a cautious default, not learned yet",RETAIN_BATTERY:"there is not enough evidence to charge to less than full",PV_CREDIT_IGNORED:"a solar credit was not used",SOC_NOT_FRESH:"the battery level reading is old",WINDOW_NOT_OPEN:"the window has not opened yet",CHANGED:"the target moved since the last advice"}),E={plannedHeadline:(e,t)=>`Tonight: charge to ${e} % by ${t}.`,tonightCharging:e=>`Charging to ${e} %`,tonightPlanned:(e,t)=>`Charge to ${e} % by ${t}`,plannedAttendedHeadline:"Ready, but ECCO will not start it by itself.",plannedDetail:(e,t,n)=>[e?`Window ${e}.`:"",`Target: ${t}.`,n??""].filter(Boolean).join(" "),plannedAttendedDetail:(e,t,n)=>`Tonight: charge to ${e} % by ${t}${n?` (window ${n})`:""}. Unattended charging is not switched on.`,windowText:(e,t)=>`${e} to ${t}`,manualFinish:e=>`Finish by ${e}`,aboutCurrentAuto:e=>`About ${e} A, chosen by ECCO (Auto).`,aboutCurrentManual:e=>`About ${e} A, set by you (Manual).`,notReadyHeadline:"Not ready for tonight.",notReadyDetail:e=>{let t=e[0];if(!t)return"Tonight's charge will not start until this is fixed.";let n=e[1],o=e.length-2;return`${n?`${$n(t)}; ${n}${o>0?` (${o} more)`:""}`:$n(t)}. Tonight's charge will not start until this is fixed.`},chargingHeadline:(e,t)=>e!==null&&t!==null?`Charging: ${e} % of ${t} %.`:t!==null?`Charging towards ${t} %.`:"Charging.",chargingDetailFallback:(e,t)=>e!==null?`Charging at ${e} A${t?` (${t})`:""}.`:"Charging.",noChargeHeadline:"Gentle is open, but no charge is measured.",noChargeDetail:e=>`${e?`The battery shows ${e}.`:"The battery power cannot be read."} It may be full, the import limit may be at its floor, or the reading is old.`,reducedHeadline:e=>e!==null?`Reduced to ${e} A because the house is using more power.`:"Reduced because the house is using more power.",reducedDetail:"ECCO only ever lowers its own charging when the house needs power. It can go back up when the load drops.",heldHeadline:e=>`Held. ECCO will not raise the current until ${e}.`,heldDetail:"Charging continues at the current it has, or stops, as the dongle decides.",heldUntil:{recovery:"recovery is cleared",link:"the Home Assistant link is steady again",override:"the override ends",generic:"the hold ends"},endingHeadline:"Putting the inverter settings back.",endingDetailFallback:"ECCO is putting the inverter settings back the way they were.",stoppingHeadline:"Stopping grid charging. Confirming it has stopped.",stoppingDetail:"The strip shows the result.",reachedHeadline:e=>`Target reached (${e} %).`,reachedDetail:"Grid charging stopped as planned. ECCO puts the cheap-rate charge back on after the window ends.",overHeadline:(e,t)=>`The charging window ended at ${e}.${t!==null?` Battery ${t} %.`:" Battery level not available."}`,skippedHeadline:"Tonight's charge is skipped (Skip tonight is on).",skippedDetail:"Cancel Skip tonight to charge tonight.",heldOffHeadline:e=>`Tonight's charge will not start: ${e} is on.`,heldOffTail:"Cancel it on the Controls card.",stoppedHeadline:e=>`ECCO stopped grid charging (${e}).`,stoppedDetail:"Check the inverter display: Grid ticks should be off. Do not change settings. Nothing new will start until recovery is cleared (Geek dashboard, Recovery).",stoppedWhy:{open:"a recovery is open",unreadable:"the recovery state cannot be read"},latchUnreadableDetail:"ECCO cannot read its recovery state, so it treats ECCO as stopped until it can. Nothing new will start. Charging already running is watched by the dongle.",faultHeadline:"Grid charging may NOT have stopped. At the inverter display untick Grid on every slot now.",faultDetail:{unconfirmed:"The stop could not be confirmed. ECCO is retrying every 15 seconds.",needsOwner:"ECCO could not confirm that grid charging stopped. Nothing new will start.",untrusted:"The grid measurement is not trusted while ECCO is charging. ECCO has lowered the current and stops grid charging within 30 seconds. Change nothing.",inverterLink:"The dongle cannot talk to the inverter, so it cannot stop grid charging. At the display untick Grid on every slot."},tickOverdue:"A cheap-rate charge tick was left off after a planned stop and has not been put back. Tomorrow's cheap charge will not run.",offHeadline:"Gentle Charging is off.",offDetail:"ECCO will not start a charge by itself. (Switch it on: Geek dashboard, Readiness.) The inverter still charges on its own schedule in any time slot that has grid charging ticked.",offInverter:"The inverter still charges in any time slot that has grid charging ticked.",fpStillOnDeferred:e=>`Free Power is still on (charging power ${e}). Its settings are waiting to be put back.`,fpOnBusy:e=>`Free Power is on (charging power ${e}). It is starting or ending.`,fpOnUnreadable:e=>`Free Power is on (charging power ${e}), but part of it cannot be read right now.`,fpArmedHeld:(e,t)=>`Free Power is armed${e?` for ${e}`:""}, but held: ${t}.`,noPlanHeadline:"No charge is planned: no target or finish time is set.",noPlanDetail:"Set the target in Settings and Scheduling.",zeroTargetDetail:"This slot charges nothing (target 0 %). Set the target in Settings and Scheduling.",unknownHeadline:u.unknownGeneric,unknownDetail:u.unknownDetail,floorNote:e=>e},k={chipCurrent:(e,t)=>`${e} A, ${t?"chosen by ECCO":"set by you"}`,chipCurrentNext:(e,t)=>`will ask for ${e} A, ${t?"chosen by ECCO":"set by you"}`,chipCurrentNone:"-- A, waiting for measurements",chipPoints:(e,t)=>`${e} points to go${t?`, about ${t} kWh`:""}`,chipWindow:(e,t)=>`Window ${e} to ${t}`,chipOpens:e=>`Opens in ${e}`,chipAdvice:e=>`Advice only: Intelligence suggests ${e} %`,predicted:e=>`Predicted ${e} %`,pointsToGo:e=>`${e} points to go`,reachSub:(e,t,n)=>`At this rate about ${e} % by ${t}, not ${n} %.`,finishTilde:e=>`~${e}`,finishLine:e=>`Finish by ${e}`,railNow:e=>`now ${e}`,railEst:e=>`${e} est.`,railFinishBy:e=>`finish by ${e}`,railAim:e=>`aim ${e}`,railOpens:e=>`Opens in ${e}`,meterValue:(e,t)=>`${e} kW of the ${t} kW limit`,meterValueW:(e,t)=>`${e} W of the ${t} kW limit`,meterNotes:e=>e?u.meter.setByYou:"",tonightSummary:(e,t,n,o,r)=>{let a=[];return a.push(e?`Tonight ${e}`:"Tonight: no window set"),t!==null&&(a[0]=`${a[0]}, to ${t} %`),n!==null&&(a[0]=`${a[0]}, about ${n} A${o?`, ${o}`:""}`),`${a[0]}. ${r}`},goalAria:(e,t,n)=>`Battery level ${e??"not available"}, target ${t??"not set"}${n?`, predicted ${n}`:""}`,gaugeCaptionNone:"Level not available",assumptions:(e,t)=>`${e} W per amp and ${t.toFixed(2)} efficiency are assumed constants, not measured at every current.`,askingLimited:e=>`ECCO is asking for ${e} A, limited by the house import limit.`,askingGentlest:e=>`ECCO is asking for ${e} A, the gentlest allowed current.`,askingLowest:(e,t)=>`ECCO is asking for ${e} A, the lowest current that still finishes by ${t}.`,windowAim:(e,t)=>`The window is ${e}; ECCO aims to finish by ${t}.`,houseAllowance:e=>`It allows for the house using about ${e} kW (the larger of now and the last 15 minutes).`,intelLimited:e=>`Intelligence's advice is limited by ${e}.`,intelClause:e=>$n(e)+".",askingManual:e=>`You set ${e} A. ECCO does not change it.`,rateOff:e=>`ECCO is not choosing a rate. Gentle Charging is off, so the inverter charges on its own schedule in any time slot that has grid charging ticked${e!==null?`, up to its limit of ${e} A`:""}.`,windowIn:e=>`From ${e}.`,slotName:e=>`inverter slot ${e}`,slotsName:"the inverter's time slots",opensIn:e=>`Opens in ${e}.`,openNow:"Open now.",chargesToNote:e=>`${$n(e)}.`,toAddValue:(e,t)=>`${e} points${t?`, about ${t} kWh from the grid`:""}`,toAddNote:e=>`About ${e} kWh goes into the battery.`,toAddDone:"Nothing left to add",requestedValue:e=>`${e} A`,requestedNote:e=>e?"Chosen by ECCO (Auto).":"Set by you (Manual).",requestedNone:"None",requestedNoneNote:e=>`ECCO is not asking for a current. The inverter charges on its own schedule in any time slot that has grid charging ticked${e!==null?`, up to its limit of ${e} A`:""}.`,actualValue:e=>`${e} A`,finishIfStarts:(e,t,n)=>`${t?`If it starts at ${t}`:"If it starts now"}, at ${n} A: about ${e}.`,finishShort:(e,t)=>`At this current about ${e} % by ${t}; the window is too short for more.`,finishAtRate:"At the present charge rate. Not guaranteed.",finishNoCurrent:"The current it would charge at is not known.",roomValue:(e,t)=>`Up to ${e} A (about ${t} kW)`,roomLimit:e=>`The house import limit is ${e} kW.`,manualSummary:(e,t,n)=>`Target ${e.replace(/^Not /,"not ")}. Finish by ${t}${n?` (${n.replace(/\.$/,"").toLowerCase()})`:""}.`,whyDifferent:(e,t,n)=>`Other pages show ${e} % because the inverter slot${t!==null?` (slot ${t})`:""} is in use. The manual target below (${n.replace(/^Not /,"not ")}) is a spare that is not in use.`};var zg=Object.freeze({PROPOSED:{kind:"PROPOSED",label:"Proposed",icon:"mdi:lightbulb-outline",meaning:"Proposed: shown for review, not armed and not applied."},ARMED:{kind:"ARMED",label:"Armed",icon:"mdi:shield-check-outline",meaning:"Armed: scheduled and waiting to start, not yet running."},EXECUTING:{kind:"EXECUTING",label:"Executing",icon:"mdi:progress-clock",meaning:"Executing: a session is running now and no read-back has confirmed this value yet."},APPLIED_VERIFIED:{kind:"APPLIED_VERIFIED",label:"Applied and verified",icon:"mdi:check-circle-outline",meaning:"Applied and verified: a read-back from the system equals this value."},MISMATCH:{kind:"MISMATCH",label:"Mismatch",icon:"mdi:alert-circle-outline",meaning:"Mismatch: what the system reports differs from the intended value."},UNKNOWN:{kind:"UNKNOWN",label:"Unknown",icon:"mdi:help-circle-outline",meaning:"Unknown: this cannot be read, so no value is shown."}});function Pi(e,t){return"The battery is at "+Math.round(e)+" percent, below the "+Math.round(t)+" percent reserve. Nothing is charging. Use Charge Battery if you want it filled."}function Di(e,t){return e.endMin!==null&&e.endText!==null&&t!==null&&e.endMin>t?"Held by Home Assistant until "+e.endText+" (ends in "+st(e.endMin-t)+")":"Held by Home Assistant (a record cannot be read here)"}var Lu=["NOT_ACTIVE","REVISION_CONFLICT","REVISION_UNREADABLE","UNKNOWN_KIND"],Wu=" Home Assistant keeps the hold, and any raised reserve, until a cancel is confirmed.";function Fu(e,t,n,o,r,a){if(!n)return null;let i=n.revision;if(i!==null&&o!==null&&o>i+1)return null;let s=i!==null&&o!==null&&o>i,l=r!==n.answer,c=r==="CANCELLED "+e+".",d=r!==null&&Lu.some(S=>r.startsWith("REFUSED "+S+" "));if(l&&!c&&!d)return null;if(!s&&!l)return{outcome:"pending",text:"Cancel sent for "+t+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(a===void 0)return{outcome:"pending",text:"Cancel sent for "+t+". The records cannot be read back because the current time is not known."};let p=a.read==="cleared",h=a.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+t+": "+h+(o!==null?" (plan revision "+o+")":"")+"."};if(p&&d)return{outcome:"confirmed",text:"Nothing to cancel for "+t+": "+(a.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+t+": "+h+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let g=a.read==="active"?"a record still holds it until "+(a.endText??"an unknown time"):"a record cannot be read here",w=d&&!s?"Home Assistant did not carry it out. Its answer was: "+r+" "+g.charAt(0).toUpperCase()+g.slice(1):g;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+t+": "+w+"."+Wu}}var Zt={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function Uu(e,t){let n=p=>e[p]!==void 0,o=n(q.start_script),r=n(q.cancel_script),a=n(Z.confirmed),i=n(Zt.effective_reserve),s=n(Zt.export_hold),l=typeof t=="string"&&t!==""?t:null,c=l===null?"not_configured":n(l)?"installed":"missing",d=[];return o||d.push(q.start_script),r||d.push(q.cancel_script),a||d.push(Z.confirmed),i||d.push(Zt.effective_reserve),s||d.push(Zt.export_hold),c==="missing"&&l!==null&&d.push(l),{startScript:o,cancelScript:r,confirmationSwitch:a,effectiveReserve:i,exportHold:s,guardedDump:c,missing:d}}var Hu="Overrides ready.",Gu="Overrides only partly ready.",Vu="Turn on the confirmation switch: override limits reviewed and confirmed.";function Bu(e,t,n,o){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+q.start_script+", "+q.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?q.cancel_script:q.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(t===!1)return{kind:"needs_confirmation",text:Vu};if(t===null)return{kind:"confirmation_unreadable",text:"The confirmation switch (override limits reviewed and confirmed) cannot be read, so no override can be started."};if(!n.ok)return{kind:"limits_unusable",text:"The override limits are not usable: "+(n.reasons&&n.reasons[0]||"see the limits below.")};if(o!==null)return{kind:"revision_unreadable",text:o.replace(/\.$/,"")+", so no override can be started."};let r=[];return e.effectiveReserve||r.push("the effective-reserve sensor"),e.exportHold||r.push("the export-hold sensor"),e.guardedDump==="missing"&&r.push("the guarded Dump to Grid start script"),r.length?{kind:"ready_with_gaps",text:Gu+" Not found: "+r.join(", ")+"."}:{kind:"ready",text:Hu}}function zu(e){let t=Zt.effective_reserve;if(e[t]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(N(e,t)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let n=C(e,t);return n===null||n<yt||n>kt?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+yt+" to "+kt}:{known:!0,value:n,reason:""}}function Ku(e,t,n,o,r=null){let a=e!==null&&n!==null?n>Math.ceil(e):null,i=r!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:t,targetPct:n,targetReason:o,planPct:r!==null&&r.known?r.value:null,planReason:r!==null&&!r.known?r.reason:"",nowText:e!==null?i+" "+e+" %":i+" unknown ("+t+")",targetText:n!==null?"Power cut target "+n+" %":"Power cut target unknown ("+o+")",planText:r===null?null:r.known?"Plan reserve now "+r.value+" %":"Plan reserve now unknown ("+r.reason+")",canRaise:a}}function $i(e){let t=e.snap.helpers;if(!t)return null;let n=Math.floor(e.nowMs/6e4),o=t.revision.known?t.revision.value:null,r=[q.start_script,q.cancel_script].filter(v=>e.states[v]===void 0),a=e.snap.fields.find(v=>v.path==="reserve.backupPct"),i=a&&a.known?a.value:null,s=t.startPolicy.ok?t.startPolicy.config:null,l=Uu(e.states,e.guardedStart),c=Bu(l,t.confirmed,t.startPolicy.ok?{ok:!0}:{ok:!1,reasons:t.startPolicy.reasons},t.revision.known?null:t.revision.reason),d=e.snap.currentReserve,p=zu(e.states),h=t.active.length>0||t.held.length>0||p.known&&(i===null||p.value!==i),g=Ku(i,d?d.reason:"The backup reserve cannot be read.",s?s.cutReservePct:null,"the override limits are not usable",h?p:null),w=N(e.states,q.last_result);return{kinds:it.map(v=>{let b=t.active.find(y=>y.override.kind===v)??null,D=[],A=null;if(!s)A=t.startPolicy.ok?null:t.startPolicy.reasons[0]??"The override limits are not usable.";else{let y=ei(v,s,e.clock),P=y.length?y[0]:null,W=ti(v,n,P?P.expiryMin:null,t.startPolicy,{clock:e.clock,currentReservePct:i});if(!W.ok&&(W.code==="RESERVE_UNKNOWN"||W.code==="RESERVE_BELOW_CURRENT"))A=W.error;else if(v==="prepare_power_cut"&&g.canRaise===!1){let M=g.nowPct,J=Math.ceil(M);A="The power cut target ("+g.targetPct+" %) is not above the reserve now ("+M+" %"+(J===M?"":", which the plan uses as "+J+" %")+"), so it cannot raise the reserve."}else y.length===0?A="No length fits the owner's limits.":D=y.map(M=>({id:M.id,label:M.label,isDefault:M.isDefault,call:M.untilMin!==null?zo(v,{untilLocal:!0},o):zo(v,{expiryMin:M.expiryMin},o)}))}let I=t.held.find(y=>y.kind===v)??null,T=b||null,_=v==="prepare_power_cut"&&T&&typeof T.override.reservePct=="number"&&t.socPct!==null&&t.socPct<T.override.reservePct?Pi(t.socPct,T.override.reservePct):null;return{kind:v,label:xt[v],active:b!==null,activeText:b?"Active until "+b.expiresText+" (ends in "+st(b.remainingMin)+")":I?Di(I,n):null,held:I!==null,note:(b?b.note:I?I.note:"")||null,readback:Fu(v,xt[v],e.cancels?.[v],o,w,t.records.find(y=>y.kind===v)),choices:D,blockedReason:A,cancel:b||I?_i(v,o):null,belowReserve:_,reserve:v==="prepare_power_cut"?g:null}}),install:l,readiness:c,lastResult:w,missingScripts:r}}function Li(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;let o=(c=>((Math.floor(c/6e4)-t(c))%1440+1440)%1440)(e),r=t(e),a=r-t(e+864e5);if(a===0)return{nowWallMin:o,day:{changeAtMin:0,deltaMin:0}};if(a!==60&&a!==-60)return null;let i=e,s=e+864e5;for(;s-i>6e4;){let c=Math.floor((i+s)/2);t(c)===r?i=c:s=c}let l=((Math.floor(s/6e4)-r)%1440+1440)%1440;return{nowWallMin:o,day:{changeAtMin:l,deltaMin:a}}}var Wi=new Map;function Ui(e){let t=Wi.get(e);return t||(t=new Intl.DateTimeFormat("en-GB",{timeZone:e,hourCycle:"h23",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",weekday:"short"}),Wi.set(e,t)),t}function Wn(e,t){let n={};for(let o of Ui(t).formatToParts(new Date(e)))n[o.type]=o.value;return{y:+(n.year??0),mo:+(n.month??0),d:+(n.day??0),h:+(n.hour??0)%24,mi:+(n.minute??0),s:+(n.second??0),wd:n.weekday??""}}function Hi(e){if(typeof e!="string"||e==="")return!1;try{return Ui(e).format(0),!0}catch{return!1}}function Jo(e,t){let n=Wn(e,t);return Date.UTC(n.y,n.mo-1,n.d,n.h,n.mi,n.s)-Math.floor(e/1e3)*1e3}var Gi=(e,t)=>0-Jo(e,t)/6e4;function Vi(e,t,n,o,r,a,i){let s=Date.UTC(e,t-1,n,o,r,a),l=s-Jo(s,i),c=Jo(l,i);return s-c!==l&&(l=s-c),l}var ju=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function Yu(e,t){if(typeof e!="string")return null;let n=ju.exec(e.trim());if(!n)return null;let[o,r,a,i,s,l]=n.slice(1).map(Number);if(r<1||r>12||a<1||a>31||i>23||s>59||l>59)return null;let c=Vi(o,r,a,i,s,l,t);return Number.isFinite(c)?c:null}function Qo(e,t){return Yu(e,t)??en(e)}var qu=/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})$/;function en(e){if(typeof e!="string")return null;let t=e.trim();if(!qu.test(t))return null;let n=Date.parse(t);return Number.isFinite(n)?n:null}var Fi=e=>String(e).padStart(2,"0");function L(e,t){let n=Wn(e,t);return`${Fi(n.h)}:${Fi(n.mi)}`}function Bi(e,t){let n=Wn(e,t);return n.h*60+n.mi}function Zo(e,t,n,o){let r=Wn(e,o),a=Date.UTC(r.y,r.mo-1,r.d+n+Math.floor(t/1440)),i=new Date(a),s=(t%1440+1440)%1440;return Vi(i.getUTCFullYear(),i.getUTCMonth()+1,i.getUTCDate(),Math.floor(s/60),s%60,0,o)}function zi(e){if(!Number.isFinite(e))return e;let t=Math.floor(e),n=e-t;return n<.5?t:n>.5?t+1:t%2===0?t:t+1}function Ki(e,t){return e==="manual"?{kind:"edit",label:u.controls.changeTarget,words:u.controls.editsWords,initialTarget:t?t.targetSoc:null,initialFinish:t?t.finishTime:null}:e==="tou"?{kind:"navigate",label:u.controls.changeTargetInSettings,words:u.controls.changeTargetInSettings,initialTarget:null,initialFinish:null}:{kind:"navigate",label:u.controls.setInSettings,words:u.controls.setInSettings,initialTarget:null,initialFinish:null}}function ji(e,t){let n=On(e);if(!n)return{ok:!1,error:u.controls.invalidTarget};let o=In(t);return o?{ok:!0,calls:[n,o]}:{ok:!1,error:u.controls.invalidFinish}}var Yi=e=>fi(e),Xu={offered:!1,mode:"hidden",label:u.controls.skip,call:null,reason:null},Ju={not_installed:"the override scripts are not installed",partial:"the override scripts are only partly installed",needs_confirmation:"the override limits have not been confirmed yet",confirmation_unreadable:"the override confirmation cannot be read",limits_unusable:"the override limits are not usable",revision_unreadable:"the plan revision cannot be read"};function Qu(e){return{type:"ecco-charging-card",show_plan:!0,plan:e??{}}}function qi(e,t,n,o,r){if(e!=="planned"&&e!=="planned_not_ready"&&e!=="skipped")return Xu;let a=p=>({offered:!0,mode:"blocked",label:u.controls.skip,call:null,reason:`${u.controls.skipUnavailable} ${p}.`}),i=bi(Qu(n),t,Math.floor(o/6e4));if(!i.helpers)return a("the plan helpers are not installed");let s=$i({snap:i,states:t,nowMs:o,clock:Li(o,p=>Gi(p,r)),guardedStart:null});if(!s)return a("the plan helpers are not installed");let l=s.kinds.find(p=>p.kind==="skip_tonight");if(!l)return a("the override is not known");if((l.active||l.held)&&l.cancel)return{offered:!0,mode:"cancel",label:u.controls.skipIsOn,call:l.cancel,reason:null};if(e==="skipped")return a("it cannot be cancelled from here");let c=Ju[s.readiness.kind];if(c)return a(c);if(l.choices.length===0)return a((l.blockedReason?"no length fits the owner's limits":"no length is offered").replace(/\.$/,""));let d=l.choices.find(p=>p.isDefault)??l.choices[0];return d?{offered:!0,mode:"start",label:u.controls.skip,call:d.call,reason:null}:a("no length is offered")}function Zu(e){if(!wi(e,null)||Qt(e))return!1;let t=e,n=t.data.entity_id;if(n!==q.start_script&&n!==q.cancel_script)return!1;let o=t.data.variables;return o!==void 0&&o.kind==="skip_tonight"}var ed=[H.target_soc,H.finish_time];function Xi(e,t){if(Qt(e)){let n=e.data.entity_id;return typeof n=="string"&&ed.includes(n)?!0:t.view==="settings"}return Zu(e)?!0:t.view==="master"||t.view==="full"?!!t.slotPredicate&&t.slotPredicate(e)===!0:!1}var Ji=e=>e!==null&&Number.isFinite(e)&&e>=5;function er(e,t,n){let o=e===!0&&Ji(t)?t:n;return Ji(o)?o:null}function Zi(e){let t=e.ai;if(!t)return{kind:"none",reason:"no_inputs"};if(t.done)return{kind:"none",reason:"target_reached"};if(t.over)return{kind:"none",reason:"window_over"};let n=er(e.leaseActive,e.commandedA,e.requestA);if(n===null)return{kind:"none",reason:"no_current"};let o=n*t.wpa*t.eff;if(!(t.whneed>0&&o>0))return{kind:"none",reason:"nothing_to_add"};let r=o*t.lendS/3600;if(r>=t.whneed){let i=e.nowMs+t.whneed/o*3600*1e3;return{kind:"on_track",etaMs:i,hm:L(i,e.tz),currentA:n,rateW:o}}return{kind:"short",reachPct:zi(Math.min(t.soc+r/t.whneed*(t.tgt-t.soc),t.tgt)),endHm:L(t.endS*1e3,e.tz),targetPct:t.tgt,currentA:n,rateW:o}}function td(e){if(typeof e!="string")return null;let t=/on track to reach \d{1,3} ?% by (\d{2}:\d{2})\./.exec(e);return t?t[1]:null}var Qi=e=>Number(e.slice(0,2))*60+Number(e.slice(3,5));function es(e,t){let n=td(t);if(n===null)return{hm:e.hm,agrees:null};let o=Math.abs(Qi(n)-Qi(e.hm)),r=Math.min(o,1440-o);return r===0?{hm:e.hm,agrees:!0}:r===1?{hm:n,agrees:!0}:{hm:e.hm,agrees:!1}}var tr=53.5,rs=8985,nr=.9,ts=1800,nd={state:"unavailable",published:[],estimated:[]},od=e=>{if(typeof e!="object"||e===null)return null;let t=e,n=t.s,o=t.e,r=t.p;return typeof n!="number"||typeof o!="number"||typeof r!="number"||!Number.isFinite(n)||!Number.isFinite(o)||!Number.isFinite(r)||o<=n?null:{s:n,e:o,p:r}},ns=e=>Array.isArray(e)?e.map(od).filter(t=>t!==null):[];function as(e,t){let n=N(e,t);if(n===null)return nd;let o=n.toLowerCase();if(o!=="complete"&&o!=="partial"&&o!=="none")return{state:"unreadable",published:[],estimated:[]};let r=e[t]?.attributes,a=r&&typeof r=="object"?r:{},i=ns(a.published),s=a.estimate_reason==="OK";return{state:o,published:i,estimated:s?ns(a.estimated):[]}}var os=(e,t,n)=>{for(let o of e)if(o.s<=t&&n<=o.e)return o;return null};function is(e){let t=e.rates;if(t.state==="unavailable"||t.state==="unreadable"||t.state==="none")return{kind:"na",why:"no_tariff"};if(t.published.length===0&&t.estimated.length===0)return{kind:"na",why:"no_tariff"};if(e.endMs===null)return{kind:"na",why:"no_window"};let n=Math.floor(Math.max(e.startMs??e.nowMs,e.nowMs)/1e3),o=Math.floor(e.endMs/1e3);if(!(o>n))return{kind:"na",why:"no_window"};if(e.gridKwh===null||!(e.gridKwh>0)||!Number.isFinite(e.gridKwh))return{kind:"na",why:"no_energy"};if(e.gridW===null||!(e.gridW>0)||!Number.isFinite(e.gridW))return{kind:"na",why:"no_power"};let r=e.gridKwh*1e3,a=0,i=!1,s=0;for(let l=n;l<o;){let c=(Math.floor(l/ts)+1)*ts,d=Math.min(c,o),p=os(t.published,l,d),h=p??os(t.estimated,l,d);if(h===null)return{kind:"na",why:"gap"};if(h.p<0)return{kind:"na",why:"negative"};if(p===null&&r>0&&(i=!0),r>0){let g=Math.min(r,e.gridW*(d-l)/3600);a+=g/1e3*h.p,r-=g}s+=1,l=d}return{kind:"priced",gbp:Math.round(a)/100,estimate:i,short:r>1e-6,windowSlots:s}}var rd=["stopped","fault","unknown","needs_look","stopping"],ad=["target_reached","window_over","no_plan","skipped","held_off","held"],Fn=e=>(Math.round(e*10)/10).toFixed(1);function or(e,t,n,o,r){if(e==="PLAN_INVALID"&&!t.ok){let a=o[t.code];if(a)return a}return n[e]??r}function id(e){return e.automation===!1?"inverter":e.automation===null?"unknown":e.mode==="Auto"?"gentle_auto":e.mode==="Manual"?"gentle_manual":"unknown"}function sd(e){let t=e.gridChargeA;return e.automation===!1?{a:t,limitA:t}:e.leaseActive===!0&&e.commandedA!==null&&e.commandedA>=5?{a:e.commandedA,limitA:t}:{a:e.requestA,limitA:t}}var rr=(e,t=tr)=>e===null?null:Math.min(e*t,rs);function ld(e,t,n){let o=e.socPct;if(o===null||n===null||n<=0)return null;let r=Math.round(n-o);if(r<=0)return null;let a=null,i=nr;return t&&!t.done&&t.whneed>0?(a=t.whneed/1e3,i=t.eff):e.capacityKwh!==null&&(a=(n-o)/100*e.capacityKwh),{points:r,batteryKwh:a,gridKwh:a===null?null:a/i}}function cd(e,t,n){let o=u.inUse.labels.window;if(!t.known||t.endMs===null)return{key:"window",label:o,value:u.inUse.window.none,kind:null,note:t.reason||u.inUse.window.noneNote,na:!0};let r=t.phase==="ahead"&&t.opensMs!==null?rt(Math.max(0,Math.round(((t.startMs??t.opensMs)-e.nowMs)/6e4))).text:null,a=n==="manual"?u.inUse.window.manualNote:t.slotNo!==null?k.windowIn(k.slotName(t.slotNo)):k.windowIn(k.slotsName),i=t.phase==="open"?k.openNow:r?k.opensIn(r):"",s=t.startMs===null?`Finish by ${L(t.endMs,e.tz)}`:`${L(t.startMs,e.tz)} to ${L(t.endMs,e.tz)}`;return{key:"window",label:o,value:s,kind:"Setting",note:[a,i].filter(Boolean).join(" "),na:!1}}function ud(e,t,n,o){let r={label:u.cost.label,value:u.cost.value,sub:u.cost.sub},{inp:a,win:i}=e;if(ad.includes(e.state)||t===null)return r;let s=is({rates:a.rates,startMs:i.startMs,endMs:i.endMs,nowMs:a.nowMs,gridKwh:t.gridKwh,gridW:rr(n,o)});if(s.kind==="na"){if(s.why==="no_tariff")return r;let d=s.why;return{...r,why:u.cost.why[d]}}let l=Sn(Ta(s.gbp)).text,c=[u.cost.batteryOnly,s.estimate?u.cost.tomorrowPartly:"",s.short?u.cost.tooShort:""].filter(Boolean).join(" ");return{label:u.cost.label,value:l,sub:s.estimate?u.cost.estimateLabel:u.cost.publishedLabel,why:c}}function dd(e,t,n,o,r){let a=u.inUse.labels.finish,{inp:i,win:s}=e,l=(w,S)=>({key:"finish",label:a,value:w,kind:null,note:S,na:!0});if(e.state==="charging"||e.state==="reduced")return e.eta?.kind==="on_track"&&e.etaHm?{key:"finish",label:a,value:`About ${e.etaHm}`,kind:"Estimate",note:k.finishAtRate,na:!1}:e.eta?.kind==="short"?{key:"finish",label:a,value:u.finishSub.notInTime,kind:"Estimate",note:k.finishShort(e.eta.reachPct,e.eta.endHm),na:!1}:l(u.dashes,u.finishSub.nothing);if(!["planned","planned_not_ready","off"].includes(e.state))return l(u.dashes,null);if(t===null)return l(u.dashes,u.finishSub.nothing);if(t.batteryKwh===null)return l(u.dashes,u.inUse.notAvailable);if(n===null)return l(u.dashes,k.finishNoCurrent);let c=rr(n,o)*r,d=s.known?Math.max(s.startMs??i.nowMs,i.nowMs):null;if(d===null)return l(u.dashes,u.window.none);let p=t.batteryKwh*1e3/c,h=d+p*36e5,g=s.phase==="open"?null:L(d,i.tz);if(s.endMs!==null&&h>s.endMs){let w=i.socPct,S=e.target,v=c*(s.endMs-d)/36e5,b=Math.round(Math.min(w+v/(t.batteryKwh*1e3)*(S-w),S));return{key:"finish",label:a,value:u.finishSub.notInTime,kind:"Estimate",note:k.finishShort(b,L(s.endMs,i.tz)),na:!1}}return{key:"finish",label:a,value:`About ${L(h,i.tz)}`,kind:"Estimate",note:k.finishIfStarts(L(h,i.tz),g,n),na:!1}}function ss(e){let{inp:t,win:n,aiRaw:o,ai:r}=e,a=id(t),i=n.source==="sensors"||n.source==="table"?"inverter_slot":n.source==="manual"?"manual":t.tou.table===null&&o.ok===!1&&o.code==="UNREADABLE"?"unreadable":"none",s=r?.wpa??tr,l=r?.eff??nr,{a:c,limitA:d}=sd(t),p=ld(t,r,e.target),h=t.manualTargetPct,g=h===null?u.inUse.notAvailable:h===0?u.inUse.notSet:`${Math.round(h)} %`,w=t.manualFinish??u.inUse.notAvailable,S=h===null||h===0?u.settings.manualFinishNote:null,v=i==="manual",b=i==="inverter_slot",D=b&&h!==null&&e.target!==null&&Math.round(h)!==Math.round(e.target),A={targetPct:h,targetText:g,finishText:w,finishNote:S,inUse:v,note:v?u.settings.manualNoSlot:b?`${u.settings.manualSpare} ${u.settings.manualIgnoredToday}`:u.settings.manualSpare,whyDifferent:D?k.whyDifferent(Math.round(e.target),n.slotNo,g):null,summary:k.manualSummary(g,w,S),title:v?u.settings.manualTitleInUse:u.settings.manualTitleSpare},I=a==="inverter"?i==="inverter_slot"&&n.slotNo!==null?`${u.inUse.chip.inverter} (slot ${n.slotNo})`:u.inUse.chip.inverter:a==="unknown"?u.inUse.chip.unknown:u.inUse.chip.gentle,T=[],_=i==="inverter_slot"&&n.slotNo!==null&&(e.targetWords===u.targetSub.table||e.targetWords===St.CONFIGURED);T.push({key:"control",label:u.inUse.labels.control,value:a==="inverter"?u.inUse.control.inverter:a==="gentle_auto"?u.inUse.control.auto:a==="gentle_manual"?u.inUse.control.manual:u.inUse.control.unknown,kind:null,note:null,na:a==="unknown"}),T.push(cd(t,n,i)),T.push(e.target===null||e.target<=0?{key:"chargesTo",label:u.inUse.labels.chargesTo,value:u.inUse.notSet,kind:null,note:e.target===0?u.targetSub.zero:u.targetSub.none,na:!0}:{key:"chargesTo",label:u.inUse.labels.chargesTo,value:`${Math.round(e.target)} %`,kind:"Setting",note:k.chargesToNote(_?`your configured target, from ${k.slotName(n.slotNo)}`:e.targetWords),na:!1}),T.push(t.socPct===null?{key:"level",label:u.inUse.labels.level,value:u.inUse.notAvailable,kind:null,note:t.telemetry.reason?`${t.telemetry.reason}.`:null,na:!0}:{key:"level",label:u.inUse.labels.level,value:`${Math.round(t.socPct)} %`,kind:"Measured",note:null,na:!1}),t.socPct!==null&&e.target!==null&&e.target>0&&T.push(p===null?{key:"toAdd",label:u.inUse.labels.toAdd,value:k.toAddDone,kind:null,note:null,na:!0}:{key:"toAdd",label:u.inUse.labels.toAdd,value:k.toAddValue(p.points,p.gridKwh===null?null:Fn(p.gridKwh)),kind:"Estimate",note:p.batteryKwh===null?null:k.toAddNote(Fn(p.batteryKwh)),na:!1});let y=a!=="inverter"&&a!=="unknown"?t.leaseActive===!0&&t.commandedA!==null&&t.commandedA>=5?t.commandedA:t.requestA:null;if(T.push(y!==null?{key:"requested",label:u.inUse.labels.requested,value:k.requestedValue(y),kind:"Setting",note:k.requestedNote(a==="gentle_auto"),na:!1}:{key:"requested",label:u.inUse.labels.requested,value:k.requestedNone,kind:null,note:a==="unknown"?u.inUse.control.unknown:k.requestedNoneNote(d),na:!0}),T.push(!t.telemetry.fresh||t.chargeA===null?{key:"actual",label:u.inUse.labels.actual,value:u.inUse.actualNotReporting,kind:null,note:u.inUse.actualNotReportingNote,na:!0}:t.chargeA>=1?{key:"actual",label:u.inUse.labels.actual,value:k.actualValue(Math.round(t.chargeA)),kind:"Measured",note:null,na:!1}:{key:"actual",label:u.inUse.labels.actual,value:u.inUse.actualNone,kind:null,note:u.inUse.actualNoneNote,na:!0}),T.push(dd(e,p,c,s,l)),t.importTrusted===!0&&t.telemetry.fresh&&t.startHeadroomA!==null){let W=Fn(rr(t.startHeadroomA,s)/1e3),M=t.importCeilingHelperW??t.importCeilingW,J=M===null?null:String(M/1e3===Math.round(M/1e3)?M/1e3:Fn(M/1e3));T.push({key:"room",label:u.inUse.labels.room,value:k.roomValue(Math.round(t.startHeadroomA),W),kind:"Reported",note:[J?k.roomLimit(J):"",u.inUse.roomNote].filter(Boolean).join(" "),na:!1})}e.rate&&T.push({key:"rate",label:u.inUse.labels.rate,value:e.rate,kind:null,note:null,na:!1});let P=null;if(t.automation===!1){let W=(t.blockers??[]).map(J=>or(J,o,qo,Ai,Ln)),M=[...new Set(W)];t.blockers===null&&M.push(u.inUse.switchOnUnreadable),M.length===0&&M.push(qo.AUTOMATION_DISABLED),P={lead:u.inUse.switchOnLead,items:M}}return{visible:!rd.includes(e.state),who:a,source:i,slotNo:n.slotNo,chip:I,rows:T,switchOn:P,manual:A,plannedA:c,cost:ud(e,p,c,s),energy:p}}var ar=4,ir=96,Hn=14,sr=e=>e<Hn?"l":e>100-Hn?"r":"c",Un=(e,t,n)=>e!==null&&t!==null&&Math.abs(e-t)<n,pd=e=>Math.round(e*10)/10;function ls(e){let{startMs:t,endMs:n}=e;if(!(n>t))return null;let o=n-t,r=v=>pd(ar+(v-t)/o*(ir-ar)),a=v=>v>=t&&v<=n,i=e.nowMs<t?"ahead":e.nowMs>=n?"over":"open",s=[r(t)],l=36e5,c=Math.ceil(t/l)*l;for(;c<n&&s.length<26;c+=l)c>t&&s.push(r(c));s.push(r(n));let d=i==="open"?r(e.nowMs):null,p=null,h=null;i==="open"&&d!==null&&(e.cannotFinish?h=ir:e.etaMs!==null&&a(e.etaMs)&&(p=r(e.etaMs),h=p));let g=e.finishByMs!==null&&a(e.finishByMs)?r(e.finishByMs):null,w=null;p!==null&&(p<Hn+2||p>100-Hn-2?!Un(p,d,22)&&!Un(p,g,22)&&(w={anchor:sr(p),side:"above"}):w={anchor:sr(p),side:"below"});let S=g!==null&&!Un(g,d,24)&&!(w?.side==="above"&&Un(g,p,22))?"r":null;return{phase:i,a:ar,b:ir,n:d,p:h,est:p,d:g,ticks:s,startLabel:L(t,e.tz),endLabel:L(n,e.tz),nowLabel:d!==null?k.railNow(L(e.nowMs,e.tz)):null,estLabel:p!==null&&e.etaMs!==null?k.railEst(e.etaHm??L(e.etaMs,e.tz)):null,finishByLabel:g!==null&&e.finishByMs!==null?Math.abs(e.finishByMs-n)<6e4?k.railFinishBy(L(n,e.tz)):k.railAim(L(e.finishByMs,e.tz)):null,opensLabel:i==="ahead"&&e.opensIn?k.railOpens(e.opensIn):null,dim:i==="over",place:{now:d!==null?sr(d):"c",est:w,finishBy:S}}}var fd=Object.freeze(["recovery_latch","recovery_banner","recovery_status","f4_state","f4_button","deadman_armed","gentle_active","free_power_active","dump_active","free_power_ends_at","dump_ends_at","readiness","readiness_blockers","target_soc","target_basis","window_start","window_end","auto_status","start_inhibit","alert_active","plan_export_hold","intent_status","intent_target","planned_stop_owed","baseline_tick_overdue","grid_connected"]),xm=Object.freeze(["recovery_latch","f4_button"]),ym=Object.freeze(["tonight","intent"]);var hd=/^\/(?!\/)[A-Za-z0-9_\-./]*$/;var gd=Object.freeze(["unknown","unavailable"]);function ve(e,t=200){let n=String(e??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>t?`${n.slice(0,t-3)}...`:n}function md(e,t,n){let o=e.entities&&e.entities[n]?e.entities[n]:null;if(!o)return{id:null,configured:!1,missing:!0,down:!0,state:null,attrs:{},on:!1};let r=t(o);if(!r||r.state===void 0||r.state===null)return{id:o,configured:!0,missing:!0,down:!0,state:null,attrs:{},on:!1};let a=String(r.state),i=gd.includes(a);return{id:o,configured:!0,missing:!1,down:i,state:a,attrs:r.attributes||{},on:!i&&a==="on"}}function bd(e){return!!e&&e.configured===!0&&e.missing!==!0&&e.state!=="unavailable"}var dr=e=>String(e||"").split(/[,;]/).map(t=>t.trim()).filter(Boolean);function cr(e){if(typeof e!="string"||!e)return null;let t=Date.parse(e);return Number.isFinite(t)?t:null}function tn(e,t){let n=new Intl.DateTimeFormat("en-GB",{timeZone:t,hour12:!1,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short"}),o={};for(let r of n.formatToParts(new Date(e)))o[r.type]=r.value;return{y:+o.year,mo:+o.month,d:+o.day,h:+o.hour%24,mi:+o.minute,wd:o.weekday}}var Vn=e=>Math.floor(Date.UTC(e.y,e.mo-1,e.d)/864e5),Et=e=>`${String(e.h).padStart(2,"0")}:${String(e.mi).padStart(2,"0")}`;function _d(e,t,n,o="UTC"){if(e===null||t===null)return null;let r=tn(e,o),a=tn(t,o),i=tn(n,o);if(n>=e&&n<t)return`now until ${Et(a)}`;if(t<=n)return`last window ended ${Et(a)}`;let s=Vn(r)-Vn(i),l;return s===0?l="today":s===1&&i.h>=12&&r.h<12?l="tonight":s===1?l="tomorrow":l=`${r.wd} ${r.d}/${String(r.mo).padStart(2,"0")}`,`${l} ${Et(r)} to ${Et(a)}`}function lr(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;try{let n=new Intl.DateTimeFormat("en-GB",{timeZone:t,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"}),o={};for(let a of n.formatToParts(new Date(e)))a.type!=="literal"&&(o[a.type]=Number(a.value));let r={y:o.year,mo:o.month,d:o.day,h:o.hour,mi:o.minute,s:o.second};return Object.values(r).every(a=>Number.isFinite(a))?r:null}catch{return null}}var Gn=e=>Date.UTC(e.y,e.mo-1,e.d,e.h,e.mi,e.s),vd=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function wd(e,t="UTC"){if(typeof e!="string")return null;let n=e.trim(),o=vd.exec(n);if(!o)return/(?:[zZ]|[+-]\d{2}:?\d{2})$/.test(n)&&/^\d{4}-\d{2}-\d{2}T/.test(n)?cr(n):null;let r={y:+o[1],mo:+o[2],d:+o[3],h:+o[4],mi:+o[5],s:+o[6]};if(r.mo<1||r.mo>12||r.d<1||r.d>31||r.h>23||r.mi>59||r.s>59)return null;let a=Gn(r);if(!Number.isFinite(a))return null;let i=lr(a-12*36e5,t),s=lr(a+12*36e5,t);if(i===null||s===null)return null;let l=Gn(i)-(a-12*36e5),c=Gn(s)-(a+12*36e5),d=h=>{let g=lr(h,t);return g!==null&&Gn(g)===a},p=[a-l,a-c].filter(d);return p.length?Math.min(...p):a-l}function xd(e){let t=Math.floor(e/6e4);return t<1?"under 1m left":t<60?`${t}m left`:`${Math.floor(t/60)}h ${t%60}m left`}function yd(e,t,n="UTC"){let o=tn(e,n),r=tn(t,n);return Vn(o)===Vn(r)?Et(o):`${o.wd} ${Et(o)}`}var kd=Object.freeze({AUTOMATION_DISABLED:"Gentle automation is switched off",RECOVERY_LATCH:"a recovery is waiting to be cleared",DONGLE_UNAVAILABLE:"the dongle is not reporting",FIRMWARE_NOT_R1:"the dongle firmware is not the expected release",SUPERVISION_UNSTABLE:"supervision has not been steady for 10 minutes",URM_NOT_READY:"recovery is not ready",PROFILE_NOT_VALID:"the saved profile is not valid",LIVE_NOT_MATCH:"the inverter does not match the saved profile",IMPORT_DATA_UNTRUSTED:"the grid measurement is not trusted",OVERRIDE_ACTIVE:"an override (Hold battery, Skip tonight or Prepare for power cut) is on",PLAN_INVALID:"the plan is not valid",NO_HEADROOM:"there is not enough import headroom",LEGACY_NOT_RETIRED:"an older writer (SmartDeye) is not yet confirmed retired",OWNER_NOT_PRESENT:"no commissioning session is open",UNATTENDED_NOT_ALLOWED:"unattended charging is not allowed yet",ALERT_DRILL_STALE:"the alert drill is more than 30 days old",RESTORE_MODE_NOT_FULL:"the dongle recovery mode is not FULL (set it to FULL in the Recovery panel)",OUTSIDE_WINDOW:"it is outside the charging window"}),ur=e=>kd[e]||`condition ${ve(e,40)}`,Sd=Object.freeze(["PROFILE_NOT_VALID","LIVE_NOT_MATCH","URM_NOT_READY","IMPORT_DATA_UNTRUSTED","DONGLE_UNAVAILABLE","FIRMWARE_NOT_R1","SUPERVISION_UNSTABLE"]),Ed=Object.freeze([["alert_active","the alert flag"],["f4_state","the stop state"],["planned_stop_owed","the owed-stop flag"],["baseline_tick_overdue","the overdue-stop flag"],["start_inhibit","the start inhibits"],["plan_export_hold","the override hold"],["gentle_active","the Gentle flag"],["free_power_active","the Free Power flag"],["dump_active","the Dump to Grid flag"],["deadman_armed","the safety timer flag"]]);function cs(e){let t=e.slice(0,3),n=e.length-t.length;return n>0?`${t.join(", ")} and ${n} more`:t.length>1?`${t.slice(0,-1).join(", ")} and ${t[t.length-1]}`:t[0]||""}var Ad=Object.freeze({RECOVERY_LATCH:"A recovery is waiting to be cleared, so no charge will start.",SKIP_TONIGHT:"Skip tonight is on: no charge will start tonight.",HOLD_BATTERY:"Hold battery is on: the battery is being kept where it is.",PREPARE_POWER_CUT:"Prepare for power cut is on: tonight's charge goes to 100 %.",PROFILE_NOT_VALID:"The saved profile is not valid, so charging will not start.",PROFILE_MISMATCH:"The inverter no longer matches the saved profile, so charging will not start.",SUPERVISION_NOT_STABLE:"Supervision is not steady yet, so charging will not start.",CT_UNTRUSTED:"The grid measurement is not trusted, so charging will not start.",OTHER_LEASE:"Another ECCO operation is running, so a new one will not start.",DEADMAN_SUSPECT:"Home Assistant has been quiet for a while, so a new charge will not start."}),Rd=e=>Ad[e]||`A start inhibit is active (${ve(e,40)}).`,Td=Object.freeze({CONFIGURED:"your configured target",INTENT_ACCEPTED:"Intelligence's target, accepted",INTENT_CLAMPED:"Intelligence's target, limited by your bounds",INTENT_INVALID_FALLBACK:"Intelligence advice was not usable, so your configured target",UNAVAILABLE:"no target available"}),Md=e=>Td[e]||ve(e,60).toLowerCase(),Cd="Protection on",Nd="Protection only. ECCO is watching and protecting your system. Automatic charging is off by your choice.",Od="Automatic charging: off",km=Object.freeze(["ok","active","notice","attention","critical"]),Id=Object.freeze({ok:"All clear",active:"Working",notice:"Note",attention:"Needs a look",critical:"Stopped for safety"}),Pd=18e4,Dd="Open End and restore";function us(e,t,n,o){if(!t||!t.configured)return{name:e,state:"unset",text:""};let r=t.down?null:wd(t.state,o);if(r===null)return{name:e,state:"unreadable",text:`${e}: the end time cannot be read.`};let a=yd(r,n,o),i=r-n;return i>0?{name:e,state:"running",endMs:r,leftMs:i,clock:a,text:`${e}: ${xd(i)}, ends ${a}.`}:-i<=Pd?{name:e,state:"ending",endMs:r,leftMs:i,clock:a,text:`${e}: due to end at ${a}.`}:{name:e,state:"overdue",endMs:r,leftMs:i,clock:a,text:`${e} was due to end at ${a}.`}}function ps(e,t,n,o={}){let r=o.timeZone||"UTC",a={};for(let R of fd)a[R]=md(e,t,R);let i=[],s=a.recovery_latch.on,l=a.recovery_latch.down,c=s||l,d=a.f4_state.down?null:String(a.f4_state.state).toUpperCase(),p=d==="PENDING",h=d==="UNCONFIRMED",g=[];a.gentle_active.on&&g.push("Gentle charging"),a.free_power_active.on&&g.push("Free Power"),a.dump_active.on&&g.push("Dump to Grid");let w=["gentle_active","free_power_active","dump_active"].filter(R=>a[R].configured&&a[R].down),S=a.deadman_armed.on,v=a.deadman_armed.configured&&a.deadman_armed.down,b=a.planned_stop_owed.on,D=a.baseline_tick_overdue.on,A=Ud(a,n,r),I=[];a.free_power_active.on&&I.push(us("Free Power",a.free_power_ends_at,n,r)),a.dump_active.on&&I.push(us("Dump to Grid",a.dump_ends_at,n,r));let T=I.find(R=>R.state==="overdue")||null,_=Ed.filter(([R])=>a[R].configured&&a[R].down).map(([,R])=>R),y=A.readiness==="NOT_READY"?A.blockers.filter(R=>Sd.includes(String(R).toUpperCase())).map(R=>String(R).toUpperCase()):[],P=!1,W=!1,M=!1,J=$d(a.grid_connected),Q=J==="outage",ke=J==="unknown",oe=a.start_inhibit.down?[]:dr(a.start_inhibit.state).filter(R=>R.toUpperCase()!=="NONE"),Se=a.plan_export_hold.configured&&!a.plan_export_hold.down&&a.plan_export_hold.state!=="clear",$e=Se?Ld(a.plan_export_hold.attrs.held_by):[],B="ok",ie=null,$,F="",se=A.readiness==="NOT_READY"&&A.blockers.some(R=>String(R).toUpperCase()==="AUTOMATION_DISABLED");if(c)if(B="critical",l)$="ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.",F="Nothing new will start. Charging that is already running is being watched by the dongle.";else{let R=!a.recovery_banner.down&&a.recovery_banner.state.toUpperCase()!=="NONE"?ve(a.recovery_banner.state):"",Xe=a.recovery_status.down?"":ve(a.recovery_status.state);$=R||Xe||"ECCO has stopped charging and is waiting for a recovery to finish.",R&&Xe&&Xe!==R?F=Xe:F="Nothing new will start until the recovery is cleared on the Geek dashboard."}else if(h)B="critical",$="Grid charging may NOT have stopped. ECCO is retrying.",F="At the inverter display, untick Grid on every slot now.";else if(p)B="attention",$="Stopping grid charging: confirming that the Grid source is clear.";else if(a.alert_active.on)B="attention",$="An ECCO alert is active. The Geek dashboard has the details.";else if(D)B="attention",$="A planned stop is still owed back to the saved profile and is overdue.",F="Tomorrow's cheap-rate charge may not start until it is put back.";else if(g.length){B="active",$=`${g.join(" and ")} ${g.length>1?"are":"is"} running.`;let R=[];for(let ft of I)ft.text&&R.push(ft.text);let Xe=!a.auto_status.down&&a.auto_status.configured&&a.gentle_active.on?ve(a.auto_status.state):"";Xe!==""&&R.push(Xe),T&&(B="attention",$=`${T.name} is still running after its end time.`);for(let ft of R){let $r=F===""?ft:`${F} ${ft}`;$r.length<=200?F=$r:i.push(ft)}M=!0}else if(b)B="notice",$="Grid charging was stopped at the target. The charging tick returns after the slot ends.";else if(Q)B="attention",$="Grid outage: the mains supply is lost.",F="ECCO cannot charge from the grid until it returns.",W=!0;else if(oe.length||Se){B="notice",$=oe.length?Rd(oe[0]):ds($e);let R=oe.length-1;R>0&&(F=`${R} more reason${R===1?"":"s"} are on the Geek dashboard.`)}else if(_.length)B="attention",$=`ECCO cannot read ${cs(_)}, so it cannot say that all is clear.`,F="The Geek dashboard shows which sensor is missing or unavailable.",P=!0;else if(y.length){B="notice",$=`ECCO is watching, but Gentle charging is not ready: ${ur(y[0])}.`;let R=y.length-1;R>0&&(F=`${R} more reason${R===1?"":"s"} are on the Geek dashboard.`)}else if(se)B="ok",ie="protection",$=Nd;else if(A.readiness==="NOT_READY"){B="notice",$=A.blockers.length?`ECCO is watching, but Gentle charging is not ready: ${ur(A.blockers[0])}.`:"ECCO is watching, but Gentle charging is not ready.";let R=A.blockers.length-1;R>0&&(F=`${R} more reason${R===1?"":"s"} are on the Geek dashboard.`)}else A.readinessText&&A.readinessTone==="notice"?(B="notice",$=A.readiness===null?"Gentle readiness cannot be read, so ECCO cannot say that all is clear.":`ECCO is watching, but Gentle readiness reads ${ve(A.readiness,30)}.`):(B="ok",$="All clear. ECCO is watching and nothing needs you.");if(!M)for(let R of I)R.text&&i.push(R.text);!c&&_.length&&!P&&i.push(`Cannot be read right now: ${cs(_)}.`),!c&&!p&&!h&&(w.length&&i.push("A charging flag cannot be read, so the stop button stays visible."),v&&i.push("The safety timer flag cannot be read, so the stop button stays visible."));let le=[];ie==="protection"?le.push({key:"auto",tone:"info",text:Od}):A.readinessText&&le.push({key:"readiness",tone:A.readinessTone,text:A.readinessText}),Se&&!oe.length?le.push({tone:"notice",text:ds($e)}):oe.length&&!c&&le.push({tone:"notice",text:`${oe.length} start inhibit${oe.length===1?"":"s"}`}),A.intentText&&le.push({key:"intent",tone:"info",text:A.intentText}),Q&&!W&&le.push({tone:"notice",text:"GRID OUTAGE: mains supply lost"}),ke&&le.push({tone:"info",text:"Grid power unknown"});let Ye=!!e.f4_always,Le=c||g.length>0||S||v||w.length>0||p||h||b,O=Ye||Le,z=a.f4_button,K=bd(z),V={visible:O,enabled:K,mode:Le||!K?"open":"rest",why:O?Wd({latched:c,leases:g,deadman:S,owed:b,f4Pending:p,f4Unconfirmed:h,deadmanUnknown:v,leaseUnknown:w}):"",state:d,stateText:d?Fd(d):"stop state unknown",disabledText:K?"":"The stop button is not available right now. Use the inverter display to untick Grid."},We=typeof e.end_path=="string"&&hd.test(e.end_path)&&!e.end_path.includes("..")?e.end_path:null,te=["free_power_active","dump_active"].some(R=>a[R].configured&&a[R].down),qe={visible:(I.length>0||te)&&We!==null,path:We,text:Dd},Fe=a.gentle_active.on?"gentle":a.free_power_active.on?"free":a.dump_active.on?"dump":"info";return{level:B,levelLabel:ie==="protection"?Cd:Id[B],posture:ie,accent:Fe,headline:$,detail:F,tonight:A,chips:le,f4:V,latched:c,notes:i,inhibits:oe,grid:J,sessions:I,endLink:qe}}function $d(e){return!e||!e.configured||e.missing||e.down?e&&e.configured?"unknown":"unset":e.state==="on"?"connected":e.state==="off"?"outage":"unknown"}function Ld(e){return Array.isArray(e)?e.map(t=>ve(t,40)).filter(Boolean):typeof e=="string"&&e?dr(e).map(t=>ve(t,40)):[]}function ds(e){return e.length?`Override on: ${e.join(", ")}.`:"An override is on."}function Wd(e){return e.latched?"A recovery is open.":e.f4Unconfirmed?"The last stop was not confirmed.":e.f4Pending?"A stop is in progress.":e.leases.length?`${e.leases.join(" and ")} ${e.leases.length>1?"are":"is"} open.`:e.deadman?"The 5-minute safety timer is armed. It stops grid charging by itself if Home Assistant is lost.":e.owed?"A cheap-rate charge is waiting to be put back.":e.deadmanUnknown||e.leaseUnknown.length?"A charging flag cannot be read, so the stop button stays visible.":"Always available."}function Fd(e){switch(e){case"NONE":return"no stop in progress";case"PENDING":return"stop in progress, confirming";case"VERIFIED":return"last stop confirmed (two clear reads)";case"UNCONFIRMED":return"last stop NOT confirmed, retrying";default:return`stop state ${ve(e,30)}`}}function Ud(e,t,n){let o={target:null,basis:"",windowText:null,readiness:null,readinessText:"",readinessTone:"info",blockers:[],intentText:"",has:!1};if(e.target_soc.configured&&!e.target_soc.down){let i=Number(e.target_soc.state);Number.isFinite(i)&&i>=0&&i<=100&&(o.target=Math.round(i))}e.target_basis.configured&&!e.target_basis.down&&(o.basis=Md(e.target_basis.state));let r=e.window_start.configured&&!e.window_start.down?cr(e.window_start.state):null,a=e.window_end.configured&&!e.window_end.down?cr(e.window_end.state):null;if(r!==null&&a!==null&&a>r&&(o.windowText=_d(r,a,t,n)),e.readiness.configured&&!e.readiness.down)if(o.readiness=e.readiness.state.toUpperCase(),o.blockers=e.readiness_blockers.configured&&!e.readiness_blockers.down?dr(e.readiness_blockers.state).filter(i=>i.toUpperCase()!=="NONE"):[],o.readiness==="UNATTENDED_READY")o.readinessText="Ready to run unattended",o.readinessTone="good";else if(o.readiness==="ATTENDED_READY")o.readinessText="Ready when you are (attended)",o.readinessTone="good";else if(o.readiness==="NOT_READY"){let i=o.blockers.slice(0,2).map(ur),s=o.blockers.length-i.length;o.readinessText=i.length?`Not ready: ${i.join("; ")}${s>0?` (and ${s} more)`:""}`:"Not ready",o.readinessTone="notice"}else o.readinessText=`Readiness ${ve(o.readiness,30)}`,o.readinessTone="notice";else e.readiness.configured&&(o.readinessText="Readiness cannot be read",o.readinessTone="notice");if(e.intent_status.configured&&!e.intent_status.down&&e.intent_status.state.toUpperCase()==="VALID"&&e.intent_target.configured&&!e.intent_target.down){let i=Number(e.intent_target.state);Number.isFinite(i)&&i>=0&&i<=100&&(o.intentText=`Intelligence suggests ${Math.round(i)} %`)}return o.has=o.target!==null||o.windowText!==null||o.readinessText!=="",o}var hs=["ok","active","notice","attention","critical"],gs=e=>hs.indexOf(e),fs={level:"critical",levelLabel:"Stopped for safety",headline:"ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.",detail:"",latched:!0,f4State:null,inhibits:[],notes:[]};function ms(e,t,n,o){try{let r=ps({entities:xi(e),f4_always:!1},s=>t[s],n,{timeZone:o}),a=r.level;if(!hs.includes(a))return fs;let i=r.f4??{};return{level:a,levelLabel:String(r.levelLabel??""),headline:String(r.headline??""),detail:String(r.detail??""),latched:r.latched===!0,f4State:typeof i.state=="string"?i.state:null,inhibits:Array.isArray(r.inhibits)?r.inhibits.filter(s=>typeof s=="string"):[],notes:Array.isArray(r.notes)?r.notes.filter(s=>typeof s=="string"):[]}}catch{return fs}}var Gd=2028e4,Vd=(e,t=0)=>({known:!1,source:"none",startMs:null,endMs:null,phase:null,opensMs:null,tableTargetPct:null,gridSlotCount:t,slotNo:null,reason:e}),bs=(e,t,n)=>n>=t?null:n>=e?"open":"ahead",_s=(e,t)=>Math.max(e,t-Gd);function Bd(e,t,n){if(!e)return null;let o=Bi(t,n),r=e.findIndex(a=>a.source==="Grid"&&a.startMin===o);return r<0?null:r+1}function vs(e,t){let n=e.nowMs,o=e.tz,r=e.windowStartMs,a=e.windowEndMs;if(r!==null&&a!==null&&a>r){let c=bs(r,a,n);if(c!==null)return{known:!0,source:"sensors",startMs:r,endMs:a,phase:c,opensMs:_s(r,a),tableTargetPct:null,gridSlotCount:0,slotNo:Bd(e.tou.table,r,o),reason:""}}let i=e.tou.table,s="",l=0;if(i){let c=null;for(let d=0;d<i.length;d+=1){let p=i[d],h=i[(d+1)%i.length];if(!p||!h||p.source!=="Grid"||p.startMin===h.startMin)continue;l+=1;let g=((h.startMin-p.startMin)%1440+1440)%1440||1440;for(let w of[-1,0,1]){let S=Zo(n,p.startMin,w,o),v=Zo(n,p.startMin+g,w,o);v>n&&(c===null||S<c.start)&&(c={start:S,end:v,target:p.targetSoc,slot:d+1})}}if(c){let d=bs(c.start,c.end,n);if(d!==null)return{known:!0,source:"table",startMs:c.start,endMs:c.end,phase:d,opensMs:_s(c.start,c.end),tableTargetPct:c.target,gridSlotCount:l,slotNo:c.slot,reason:""}}s=u.window.none}else s=u.window.slotsUnreadable;return t.ok&&t.src==="manual"?{known:!0,source:"manual",startMs:null,endMs:t.endS*1e3,phase:"open",opensMs:null,tableTargetPct:null,gridSlotCount:l,slotNo:null,reason:""}:Vd(s,l)}var zd=["planned","charging","reduced","held","charging_no_charge"];function ws(e){let{inp:t,ai:n}=e,o=e.sentence??(t.autoStatus===null?u.why.unavailable:u.why.onGeek),r=[],a=[],i=zd.includes(e.state),s=er(t.leaseActive,t.commandedA,t.requestA),l=null;if(t.automation===!1?l=k.rateOff(t.gridChargeA):t.mode==="Manual"&&s!==null&&(l=k.askingManual(s)),i&&n){let h=L(n.aimS*1e3,t.tz),g=s;g!==null&&(t.mode==="Auto"?r.push(n.needa>n.capa?k.askingLimited(g):n.needa<=n.lo?k.askingGentlest(g):k.askingLowest(g,h)):t.mode==="Manual"&&r.push(k.askingManual(g))),l===null&&r.length>0&&t.mode==="Auto"&&(l=r[0]),e.win.known&&e.win.startMs!==null&&e.win.endMs!==null&&r.push(k.windowAim(`${L(e.win.startMs,t.tz)} to ${L(e.win.endMs,t.tz)}`,h));let w=Ge(n.house);w.hasValue&&r.push(k.houseAllowance(w.unit==="kW"?w.n:(n.house/1e3).toFixed(1)))}if(i&&(t.targetBasis==="INTENT_ACCEPTED"||t.targetBasis==="INTENT_CLAMPED")&&t.intel.usable){let h=t.intel.binding?Oi[t.intel.binding]:void 0;h&&a.push(k.intelLimited(h));let g=!1;for(let w of t.intel.reasonCodes.slice(0,3)){let S=Ii[w];S?a.push(k.intelClause(S)):g=!0}g&&a.push(u.why.unknownReason)}let c=[];i&&n&&c.push(k.assumptions(n.wpa,n.eff)),i&&e.target===100&&c.push(u.why.fullNote);let d=c.length?c.join(" "):null,p=r.length>0||a.length>0||d!==null;return{layer1:o,layer2:r,layer3:a,assumptions:d,open:e.openByAttention&&p,hasMore:p,visible:!0,rate:l}}var Es={planned:{severity:0,tone:"ok",live:!1,grey:!1,dim:!1,frozen:!1,cap:null},planned_not_ready:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},charging:{severity:1,tone:"gentle",live:!0,grey:!1,dim:!1,frozen:!1,cap:null},charging_no_charge:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},reduced:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},held:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:"Held"},ending:{severity:1,tone:"info",live:!1,grey:!1,dim:!1,frozen:!0,cap:null},stopping:{severity:3,tone:"warn",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},target_reached:{severity:0,tone:"ok",live:!1,grey:!1,dim:!1,frozen:!1,cap:null},window_over:{severity:0,tone:"ok",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},skipped:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},held_off:{severity:2,tone:"warn",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},stopped:{severity:4,tone:"alert",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},fault:{severity:4,tone:"alert",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},off:{severity:0,tone:"neutral",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},no_plan:{severity:0,tone:"neutral",live:!1,grey:!1,dim:!0,frozen:!1,cap:null},unknown:{severity:3,tone:"warn",live:!1,grey:!0,dim:!1,frozen:!1,cap:null},needs_look:{severity:3,tone:"warn",live:!1,grey:!0,dim:!1,frozen:!1,cap:null}},xs={held:"held",reduced:"reduced",planned_not_ready:"blocked",charging_no_charge:"degraded",skipped:"start_inhibited",held_off:"start_inhibited",stopped:"stopped",fault:"fault",needs_look:"fault",unknown:"degraded"};function Be(e,t=200){if(e==null)return null;let n=hn(e,t);return n?(n=n.replace(/\bThe lease is (?:active|open)\b/g,"The charge session is open").replace(/\bthe lease is (?:active|open)\b/g,"the charge session is open"),n=nt(n),ot(n).length===0?n:null):null}var Kd=["planned","charging","charging_no_charge","reduced","held","ending","target_reached","window_over"],As=["stopped","fault","unknown","needs_look","stopping","off","no_plan"],jd=e=>e.replace(/[.\s]+$/,""),At=e=>e.toUpperCase(),Yd=["RESTORING","END REQUESTED","END DEFERRED","END HELD","RESTORE VERIFIED","RESTORE DEFERRED"],qd=["OPERATOR DECISION REQUIRED","RECOVERY BLOCKED"],ys=(e,t)=>{if(e===null)return!1;let n=At(e.trim());return t.some(o=>n.startsWith(o))};function Xd(e){if(e===null)return null;let t=/^\s*(R_[A-Z0-9_]+)/.exec(e);if(!t)return null;let n=t[1];return!n.startsWith("R_START_")&&!n.startsWith("R_DUMP_START_")&&n!=="R_RAISE_NO_HEADROOM"&&n!=="R_F4_LATCHED"?null:Ci[n]??Ni}function Jd(e){let t=e.autoInputs,n=t.ok&&e.telemetry.fresh?t:null,o=vs(e,t),r=e.targetEffective??e.targetConfigured??(t.ok?t.tgt:null),a=e.targetBasis?St[e.targetBasis]??St.CONFIGURED??"":St.CONFIGURED??"";r===null&&o.tableTargetPct!==null&&(r=o.tableTargetPct,a=u.targetSub.table);let i=t.ok?t.src:o.source==="table"||e.tou.table!==null&&o.gridSlotCount===1?"tou":null;return{inp:e,ai:n,aiRaw:t,win:o,target:r,targetWords:a,sentence:Be(e.autoStatus),mode:e.mode,src:i}}function ks(e){let t=new Set;for(let n of e.inhibits??[])t.add(At(n));for(let n of e.heldBy)t.add(At(n));return Xo.filter(n=>t.has(n))}function Qd(e){return(e.inhibits??[]).map(At).filter(t=>!Xo.includes(t))}function Zd(e){let{inp:t}=e;if(t.latch===null)return{row:1,state:"stopped",stoppedWhy:"unreadable"};if(t.latch)return{row:2,state:"stopped",stoppedWhy:"open"};if(t.f4State==="UNCONFIRMED")return{row:3,state:"fault",cause:"unconfirmed"};if(t.f4State==="PENDING")return{row:4,state:"stopping"};if(t.operatorNeeded===!0||t.stopNeedsOwner===!0||ys(t.leaseStatus,qd))return{row:5,state:"fault",cause:"needsOwner"};if(t.leaseActive===null||t.operatorNeeded===null||t.stopNeedsOwner===null)return{row:18,state:"unknown"};if(t.leaseActive){if(t.importTrusted===!1)return{row:5,state:"fault",cause:"untrusted"};if(t.inverterLinkOk===!1)return{row:5,state:"fault",cause:"inverterLink"};if(t.holding===null||t.stopState===null)return{row:18,state:"unknown"};if(t.holding){let a=new Set([...(t.inhibits??[]).map(At),...t.heldBy.map(At)]);return{row:7,state:"held",heldUntil:a.has("RECOVERY_LATCH")?"recovery":ks(t).length?"override":a.has("SUPERVISION_NOT_STABLE")||a.has("DEADMAN_SUSPECT")?"link":"generic"}}if(t.stopState.toUpperCase()==="SUSPENDED"||t.stopState.toUpperCase()==="AT_MINIMUM_NOT_SUSPENDED")return{row:6,state:"reduced"}}if(ys(t.leaseStatus,Yd))return{row:8,state:"ending"};if(t.leaseActive)return t.chargeW!==null&&t.chargeW>300?e.sentence!==null&&/^Reduced to \d+ A/.test(e.sentence)?{row:9,state:"reduced"}:{row:9,state:"charging"}:{row:10,state:"charging_no_charge"};if(e.ai&&e.ai.done)return{row:11,state:"target_reached"};if(e.ai&&e.ai.over)return{row:12,state:"window_over"};if(t.hold===null&&t.inhibits===null)return{row:18,state:"unknown"};let n=ks(t);if(n.length>0||t.hold==="held")return n.includes("SKIP_TONIGHT")?{row:14,state:"skipped",override:"SKIP_TONIGHT"}:{row:14,state:"held_off",override:n[0]??""};if(t.automation===null)return{row:18,state:"unknown"};if(!t.automation)return{row:16,state:"off"};if(t.readiness===null)return{row:18,state:"unknown"};let o=t.readiness==="UNATTENDED_READY"||t.readiness==="ATTENDED_READY",r=Qd(t);if(!o||r.length>0){let a=[];for(let i of t.blockers??[])a.push(or(i,e.aiRaw,Ei,Yo,Ln));for(let i of r){let s=Ri[i];s&&!a.includes(s)&&a.push(s)}return{row:15,state:"planned_not_ready",notReady:a}}return e.win.known&&e.target!==null&&e.target>0?{row:13,state:"planned"}:!e.win.known&&e.win.source==="none"&&t.tou.table===null&&!e.aiRaw.ok?{row:18,state:"unknown"}:{row:17,state:"no_plan",zeroTarget:e.target===0}}var fr=(e,t)=>({figure:Ne(e,{dashes:!0}),sub:t});function ep(e,t){let n={label:u.figure.power,kind:u.kind.measured};if(!e.telemetry.fresh||e.chargeW===null){let r=fr("the battery power is not reporting",u.powerSub.notReporting);return{...n,figure:r.figure,sub:r.sub,na:!0}}if(e.chargeW>300)return{...n,figure:Ge(e.chargeW),sub:u.powerSub.charging,na:!1};let o=fr("no charge is being measured",t?u.powerSub.none:u.powerSub.notStarted);return{...n,figure:o.figure,sub:o.sub,na:!0}}function tp(e){let t={label:u.figure.target,kind:u.kind.setting};if(e.target===null)return{...t,figure:Ne("no target is set"),sub:u.targetSub.none,na:!0};let n=An(e.target);return n.hasValue?{...t,figure:n,sub:e.target===0?u.targetSub.zero:e.targetWords,na:!1}:{...t,figure:Ne("the target is not a percentage"),sub:u.targetSub.none,na:!0}}function np(e,t){let n={label:u.figure.finish,kind:u.kind.estimate},o=e.inp,r=(s,l,c=null)=>{let d=fr(s,l);return{fig:{...n,figure:d.figure,sub:d.sub,na:!0},eta:c,etaHm:null}};if(t==="target_reached")return{fig:{...n,figure:Ee("Done"),sub:u.finishSub.done,na:!0},eta:null,etaHm:null};if(t==="charging_no_charge")return r("no charge is measured",u.finishSub.noChargeMeasured);if(t==="held")return r("the charge is held",u.finishSub.held);if(t==="planned"||t==="planned_not_ready"||t==="skipped"||t==="held_off")return r("the charge has not started",u.finishSub.notStarted);if(t!=="charging"&&t!=="reduced")return r("not charging",u.finishSub.notCharging);let a=Zi({ai:e.ai,leaseActive:o.leaseActive,commandedA:o.commandedA,requestA:o.requestA,nowMs:o.nowMs,tz:o.tz});if(a.kind==="on_track"){let s=es(a,o.autoStatus);return{fig:{...n,figure:Sn(Ee(s.hm)),sub:u.finishSub.estimate,na:!1},eta:a,etaHm:s.hm}}if(a.kind==="short")return{fig:{...n,figure:Ee(u.finishSub.notInTime),sub:k.reachSub(a.reachPct,a.endHm,a.targetPct),na:!0},eta:a,etaHm:null};let i=a.reason==="no_inputs"?u.finishSub.noForecast:a.reason==="no_current"?u.finishSub.noCurrent:a.reason==="window_over"?u.finishSub.over:u.finishSub.nothing;return r(i,i,a)}function op(e){let t=d=>({visible:!1,hiddenWhy:d,importW:null,limitW:null,setByYou:!1,fillPct:0,valueText:"",importKw:null});if(e.importTrusted!==!0)return t(u.meter.notTrusted+". "+u.meter.notTrustedWhy);if(!e.telemetry.fresh||e.gridW===null)return t(u.meter.notReporting);let n=Math.max(0,e.gridW),o=e.leaseActive===!0?e.importCeilingW:null,r=o??e.importCeilingHelperW??e.importCeilingW,a=o===null&&e.importCeilingHelperW!==null,i=Ge(n),s=i.unit==="kW"?i.n:(n/1e3).toFixed(1),l=r===null?null:String(r/1e3===Math.round(r/1e3)?r/1e3:(r/1e3).toFixed(1)),c=r===null?0:Math.min(100,Math.max(0,n/r*100));return{visible:!0,hiddenWhy:"",importW:n,limitW:r,setByYou:a,fillPct:Math.round(c*10)/10,importKw:s,valueText:l===null?`${s} kW`:k.meterValue(s,l)}}function rp(e,t){if(t.stoppedWhy==="unreadable")return E.stoppedWhy.unreadable;for(let n of[e.inp.banner,e.inp.recoveryStatus]){let o=Be(n,120);if(o&&o.toUpperCase()!=="NONE"&&o.length<=60&&!/[.!?]\s/.test(o))return jd(o)}return E.stoppedWhy.open}function ap(e,t){let n=e.inp;if(!["planned","planned_not_ready","charging","charging_no_charge","reduced","held"].includes(t))return null;let o=n.mode==="Auto";return n.leaseActive===!0&&n.commandedA!==null&&n.commandedA>=5?{text:k.chipCurrent(n.commandedA,o),tone:"plain"}:n.requestA!==null?{text:k.chipCurrentNext(n.requestA,o),tone:"plain"}:{text:k.chipCurrentNone,tone:"plain"}}function ip(e,t){let n=e.inp;if(!["planned","planned_not_ready","charging","charging_no_charge","reduced","held"].includes(t)||n.socPct===null||e.target===null||e.target<=0)return null;let o=Math.round(e.target-n.socPct);if(o<=0)return null;let r=e.ai?(e.ai.whneed/1e3).toFixed(1):null;return{text:k.chipPoints(o,r),tone:"plain"}}function Rs(e,t){return!e.known||e.endMs===null?null:e.startMs===null?E.manualFinish(L(e.endMs,t)):E.windowText(L(e.startMs,t),L(e.endMs,t))}function sp(e,t,n){let o=e.win;if(!o.known||o.startMs===null||o.endMs===null||As.includes(t))return null;let r=e.inp,a=n.eta?.kind==="short",i=null;n.eta?.kind==="on_track"&&(i=n.eta.etaMs);let s=r.intentFinishMs!==null&&r.intentFinishMs>=o.startMs&&r.intentFinishMs<=o.endMs?r.intentFinishMs:e.ai?e.ai.aimS*1e3:null,l=o.phase==="ahead"&&o.opensMs!==null?rt(Math.max(0,Math.round((o.opensMs-r.nowMs)/6e4))).text:null,c=ls({startMs:o.startMs,endMs:o.endMs,nowMs:r.nowMs,tz:r.tz,etaMs:i,cannotFinish:a,finishByMs:s,opensIn:l,etaHm:n.etaHm});return c?t==="window_over"?{...c,phase:"over",dim:!0,n:null,p:null,est:null}:c:null}function lp(e,t,n){let o=Es[t],a=e.inp.socPct,i=e.target!==null&&e.target>0?e.target:null,s=null,l="";return(t==="charging"||t==="reduced")&&n.eta&&(n.eta.kind==="on_track"&&i!==null?s=i:n.eta.kind==="short"&&(s=n.eta.reachPct,l=k.predicted(n.eta.reachPct))),l===""&&a!==null&&i!==null&&i>a&&(l=k.pointsToGo(Math.round(i-a))),{levelPct:a,targetPct:i,predictedPct:s,live:o.live,grey:o.grey||a===null,dim:o.dim,frozen:o.frozen,cap:o.cap,caption:a===null?k.gaugeCaptionNone:l,aria:k.goalAria(a===null?null:`${Math.round(a)} %`,i===null?null:`${i} %`,s!==null&&s!==i?`${s} %`:null)}}function Ss(e,t){let n=e.inp,o=Rs(e.win,n.tz),r=n.requestA,a=n.readiness==="UNATTENDED_READY"?u.master.ready:n.readiness==="ATTENDED_READY"?u.master.readyAttended:n.readiness===null?u.master.readinessUnknown:u.master.notReady;return t==="off"?`${E.offHeadline}`:k.tonightSummary(o,e.target!==null&&e.target>0?e.target:null,r,n.mode,a)}var cp=e=>E.heldUntil[e];function pr(e,t,n){let o=e.inp,r=t.state,a=Es[r],i=o.leaseActive===!0,s=np(e,r),l=ep(o,i),c=tp(e),d=e.win,p=Rs(d,o.tz),h=d.endMs!==null?L(d.endMs,o.tz):null,g=o.mode,w=g==="Auto",S=o.requestA!==null?w?E.aboutCurrentAuto(o.requestA):E.aboutCurrentManual(o.requestA):null,v="",b="",D=null,A=u.pill[r];switch(r){case"planned":{let F=e.target??0;o.readiness==="ATTENDED_READY"?(v=E.plannedAttendedHeadline,b=E.plannedAttendedDetail(F,h??"--:--",p)):(v=E.plannedHeadline(F,h??"--:--"),b=E.plannedDetail(p,e.targetWords,S));break}case"planned_not_ready":v=E.notReadyHeadline,b=E.notReadyDetail(t.notReady??[]);break;case"charging":{v=E.chargingHeadline(o.socPct===null?null:Math.round(o.socPct),e.target!==null&&e.target>0?e.target:null),b=e.sentence??E.chargingDetailFallback(o.commandedA!==null&&o.commandedA>=5?o.commandedA:null,g);break}case"charging_no_charge":{v=E.noChargeHeadline;let F=null;if(o.telemetry.fresh&&o.batteryW!==null){let se=Ge(Math.abs(o.batteryW));F=`${se.n} ${se.unit}${o.batteryW<0?" going in":o.batteryW>0?" coming out":""}`.trim()}b=E.noChargeDetail(F);break}case"reduced":{let F=o.commandedA!==null&&o.commandedA>=5?o.commandedA:null;v=E.reducedHeadline(F),b=E.reducedDetail;break}case"held":v=E.heldHeadline(cp(t.heldUntil??"generic")),b=E.heldDetail;break;case"ending":{v=E.endingHeadline,b=Be(o.leaseStatus)??E.endingDetailFallback;break}case"stopping":v=E.stoppingHeadline,b=E.stoppingDetail;break;case"target_reached":v=E.reachedHeadline(e.ai?e.ai.tgt:e.target??0),b=E.reachedDetail;break;case"window_over":v=E.overHeadline(e.ai?L(e.ai.endS*1e3,o.tz):h??"--:--",o.socPct===null?null:Math.round(o.socPct)),b="";break;case"skipped":v=E.skippedHeadline,b=E.skippedDetail;break;case"held_off":{let F=t.override?Mi[t.override]??"An override":"An override";v=E.heldOffHeadline(F),b=`${t.override?Ti[t.override]??"":""} ${E.heldOffTail}`.trim();break}case"stopped":{v=E.stoppedHeadline(rp(e,t)),b=t.stoppedWhy==="unreadable"?E.latchUnreadableDetail:E.stoppedDetail,D=Xd(o.lastReason);break}case"fault":v=E.faultHeadline,b=t.cause==="unconfirmed"?E.faultDetail.unconfirmed:t.cause==="untrusted"?E.faultDetail.untrusted:t.cause==="inverterLink"?E.faultDetail.inverterLink:E.faultDetail.needsOwner;break;case"off":v=E.offHeadline,b=E.offDetail;break;case"no_plan":v=E.noPlanHeadline,b=t.zeroTarget?E.zeroTargetDetail:E.noPlanDetail;break;case"unknown":v=E.unknownHeadline,b=E.unknownDetail;break;case"needs_look":{v=(n?Be(n.headline):null)??"ECCO needs a look.",b=(n?Be(n.detail):null)??u.detailsGeek;break}}r==="needs_look"&&(A=u.pill.needs_look);let I=[],T=ap(e,r);T&&I.push(T);let _=ip(e,r);_&&I.push(_),d.known&&d.endMs!==null&&!As.includes(r)&&I.push({text:d.startMs===null?E.manualFinish(L(d.endMs,o.tz)):k.chipWindow(L(d.startMs,o.tz),L(d.endMs,o.tz)),tone:"plain"});let y=o.targetBasis==="INTENT_ACCEPTED"||o.targetBasis==="INTENT_CLAMPED";o.intentStatus==="VALID"&&o.intentTarget!==null&&!y&&Math.round(o.intentTarget)!==e.target&&["planned","planned_not_ready","charging","reduced","held","skipped","held_off"].includes(r)&&I.push({text:k.chipAdvice(Math.round(o.intentTarget)),tone:"advice"});let P=sp(e,r,s),W=lp(e,r,s),M=d.phase==="ahead"&&d.opensMs!==null?rt(Math.max(0,Math.round((d.opensMs-o.nowMs)/6e4))).text:null,J;s.eta?.kind==="on_track"&&s.etaHm?J={label:u.figure.finish,text:k.finishTilde(s.etaHm),sub:e.target!==null&&h?`Expected to reach ${e.target} %. ${k.finishLine(h)}.`:u.finishSub.estimate,estimate:!0,na:!1}:r==="planned"&&p?J={label:"Charging window",text:p,sub:M?k.chipOpens(M):"Window is open",estimate:!1,na:!1}:J={label:u.figure.finish,text:u.dashes,sub:s.fig.sub,estimate:!1,na:!0};let Q=["charging","charging_no_charge","reduced","held","ending"].includes(r),ke=["stopping","stopped","fault","needs_look","unknown"].includes(r),oe=Q||ke?v:o.freePowerActive===!0?u.master.freePowerRunning:u.master.idle,Se=r==="charging"&&e.target!==null&&e.target>0?E.tonightCharging(e.target):r==="planned"&&o.readiness!=="ATTENDED_READY"&&e.target!==null&&h?E.tonightPlanned(e.target,h):v,$e=r==="held"?u.master.pillHeld:Q?u.master.pillRunning:ke?u.master.pillNeedsYou:o.freePowerActive===!0?u.master.pillRunning:r==="planned"?u.master.pillReady:r==="skipped"||r==="held_off"?u.master.pillHeld:r==="planned_not_ready"?u.master.pillNotReady:u.master.pillStandby,B=ws({inp:o,ai:e.ai,aiRaw:e.aiRaw,state:r,sentence:e.sentence,target:e.target,win:d,openByAttention:xs[r]!==void 0,eta:s.eta}),ie=ss({inp:o,win:d,aiRaw:e.aiRaw,ai:e.ai,target:e.target,targetWords:e.targetWords,state:r,eta:s.eta,etaHm:s.etaHm,rate:B.rate}),$={state:r,ladderRow:t.row,severity:a.severity,tone:a.tone,live:a.live,floor:!1,pill:A,headline:v,detail:b,tonightHeadline:Se,master:{headline:oe,sub:r==="off"?`${E.offHeadline} ${E.offInverter}`:Ss(e,r),pill:$e,autoOpen:Q||ke||o.freePowerActive===!0||o.dumpActive===!0},note:null,refusal:D,attentionWord:xs[r]??null,figures:{power:l,finish:s.fig,target:c},cost:ie.visible?ie.cost:null,inUse:ie,chips:I,gauge:W,window:d,rail:P,meter:op(o),why:void 0,tonight:J,mode:g,src:e.src,planned:r==="planned"||r==="planned_not_ready",summary:Ss(e,r),eta:s.eta,sentence:e.sentence,target:e.target};return $.why=B,Kd.includes(r)||($.why={...$.why,visible:!1,open:!1}),$}function Ts(e,t){let n=Jd(e),o=Zd(n),r=pr(n,o,t);if(!t)return r;let a=gs(t.level);if(a<=r.severity)return r;if(a>=4){let i=t.latched?{row:null,state:"stopped",stoppedWhy:e.latch===null?"unreadable":"open"}:{row:null,state:"fault",cause:t.f4State==="UNCONFIRMED"?"unconfirmed":"needsOwner"};r=pr(n,i,t)}else a===3?r=pr(n,t.f4State==="PENDING"?{row:null,state:"stopping"}:{row:null,state:"needs_look"},t):r={...r,severity:a,note:Be(t.headline)??u.detailsGeek,tone:r.tone==="ok"||r.tone==="neutral"?a===2?"warn":"info":r.tone};return r.floor=!0,r.severity<a&&(r.severity=a),r}var up={stopped:90,fault:90,stopping:80,needs_look:70,unknown:60,charging:50,charging_no_charge:50,reduced:50,held:50,ending:50,planned:30,planned_not_ready:25,skipped:25,held_off:25,off:10,no_plan:10,target_reached:10,window_over:10},dp={needs_you:75,running:55,held:52,stopped:40,unknown:28,planned:20,idle:0},pp=55,fp=20,hp=e=>e.stillOn?pp:e.armedHold?fp:dp[e.state],gp=300;function hr(e,t){return e===null||e.state!=="running"?null:t===null?u.master.freePowerPowerNotReporting:t<=gp?u.master.freePowerNoCharge:null}var mp={pill:u.master.pillStillOn,tone:"warn",live:!1},bp={needs_you:{pill:u.master.pillNeedsYou,tone:"alert",live:!1},running:{pill:u.master.pillRunning,tone:"gentle",live:!0},held:{pill:u.master.pillHeld,tone:"warn",live:!1},stopped:{pill:u.master.pillEnded,tone:"warn",live:!1},unknown:{pill:u.master.pillUnavailable,tone:"warn",live:!1},planned:{pill:u.master.pillScheduled,tone:"ok",live:!1}};function Ms(e,t,n){let o={source:"gentle",state:e.state,headline:e.master.headline,sub:e.master.sub,pill:e.master.pill,tone:e.tone,live:e.live};if(t===null||!t.engaged||t.state==="idle"||hp(t)<=up[e.state])return o;let r=t.stillOn?mp:bp[t.state];return{source:"free_power",state:t.stillOn?"free_power_still_on":`free_power_${t.state}`,headline:t.headline,sub:hr(t,n)??"",pill:r.pill,tone:r.tone,live:r.live}}var _p=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/,vp=e=>{if(e===void 0)return null;let t=e.trim();if(!_p.test(t))return null;let n=Number(t);return Number.isFinite(n)?n:null},ct=(e,t)=>({ok:!1,code:e,text:t});function Cs(e){if(typeof e!="string"||e.trim()==="")return ct("UNREADABLE","the automatic-law inputs cannot be read");let t=e.split(";");if(t[0]==="BAD")return ct((t[1]??"").trim()||"BAD",t.slice(2).join(";").trim());if(t[0]!=="OK")return ct("FORMAT","the automatic-law inputs are not in the expected form");if(t.length!==23)return ct("FORMAT",`the automatic-law inputs have ${t.length} fields, not 23`);let n=t[1];if(n!=="tou"&&n!=="manual")return ct("FORMAT","the source of the window is not known");let o=[];for(let l=2;l<23;l+=1){let c=vp(t[l]);if(c===null)return ct("FORMAT",`field ${l} of the automatic-law inputs is not a number`);o[l]=c}let r=l=>o[l],a=r(20),i=r(21);return r(2)>=0&&r(2)<=100&&r(3)>=0&&r(3)<=100&&r(4)>0&&r(5)>0&&r(7)>=0&&r(8)>=0&&r(9)>=r(8)&&r(10)>=0&&r(16)>0&&r(16)<1e3&&r(17)>0&&r(17)<=1&&(a===0||a===1)&&(i===0||i===1)?{ok:!0,src:n,tgt:r(2),soc:r(3),aimS:r(4),endS:r(5),leftS:r(6),lendS:r(7),lo:r(8),hi:r(9),whneed:r(10),needw:r(11),needwe:r(12),capw:r(13),needa:r(14),capa:r(15),wpa:r(16),eff:r(17),rstep:r(18),house:r(19),done:a===1,over:i===1,dwell:r(22)}:ct("FORMAT","a number in the automatic-law inputs is outside its range")}var wp=9e4,xp=3e4,ae=(e,t)=>{let n=N(e,t??void 0);return n==="on"?!0:n==="off"?!1:null};function Ns(e,t){let n=N(e,t);return n===null?null:n.split(/[,;]/).map(o=>o.trim()).filter(o=>o!==""&&o.toUpperCase()!=="NONE")}var nn=e=>e!==null&&e>=0&&e<=100?e:null;function yp(e,t,n,o){let r=ae(e,t.telemetry_online);if(r!==!0)return{online:r,fresh:!1,reason:r===!1?"the dongle is not sending readings":"the dongle's readings cannot be read"};if(ae(e,t.time_trusted)!==!0)return{online:r,fresh:!0,reason:""};let i=Qo(N(e,t.telemetry_updated),o);if(i===null)return{online:r,fresh:!1,reason:"the time of the last reading cannot be read"};let s=n-i;return s>wp||s<-xp?{online:r,fresh:!1,reason:"the last reading is out of date"}:{online:r,fresh:!0,reason:""}}function kp(e){let t=Jt;if(!(N(e,t.status)==="OK"&&N(e,t.fresh)==="on"&&N(e,t.paused)!=="on"))return{usable:!1,binding:null,reasonCodes:[]};let r=e[t.charge_target]?.attributes,a=r&&typeof r=="object"?r.advice:null,i=a&&typeof a=="object"&&!Array.isArray(a)?a.binding_constraint:null,s=r&&typeof r=="object"?r.reason_codes:null;return{usable:!0,binding:typeof i=="string"&&/^[A-Z_]{3,40}$/.test(i)?i:null,reasonCodes:Array.isArray(s)?s.filter(l=>typeof l=="string"&&/^[A-Z_]{3,40}$/.test(l)).slice(0,8):[]}}function Os(e,t,n,o,r){let a=yp(n,e,o,r),i=a.fresh,s=i?nn(C(n,e.battery_soc)):null,l=i?C(n,e.battery_power):null,c=i?C(n,e.grid_power):null,d=N(n,e.plan_export_hold),p=n[e.plan_export_hold]?.attributes?.held_by,h=Array.isArray(p)?p.filter(b=>typeof b=="string"):typeof p=="string"&&p?p.split(/[,;]/).map(b=>b.trim()).filter(Boolean):[],g=C(n,e.import_ceiling),w=C(n,e.import_ceiling_helper),S=b=>b!==null&&b>0&&b<=11e3?b:null,v=C(n,e.intent_target);return{nowMs:o,tz:r,latch:ae(n,e.latch),banner:N(n,e.recovery_banner),recoveryStatus:N(n,e.recovery_status),f4State:(()=>{let b=N(n,e.f4_state);return b===null?null:b.toUpperCase()})(),alertActive:ae(n,e.alert_active),plannedStopOwed:ae(n,e.planned_stop_owed),baselineOverdue:ae(n,e.baseline_tick_overdue),deadmanArmed:ae(n,e.deadman_armed),leaseActive:ae(n,e.lease_active),leaseStatus:N(n,e.lease_status),holding:ae(n,e.lease_holding),operatorNeeded:ae(n,e.operator_needed),stopNeedsOwner:ae(n,e.stop_needs_owner),stopState:N(n,e.stop_state),commandedA:C(n,e.commanded_current),endsAtMs:Qo(N(n,e.ends_at),r),importCeilingW:S(g),lastReason:N(n,e.last_reason),freePowerActive:ae(n,e.free_power_active),dumpActive:ae(n,e.dump_active),readiness:N(n,e.readiness)?.toUpperCase()??null,blockers:Ns(n,e.readiness_blockers),inhibits:Ns(n,e.start_inhibit),hold:d==="held"?"held":d==="clear"?"clear":null,heldBy:h,automation:ae(n,e.automation_enabled),autoStatus:N(n,e.auto_status),autoInputs:Cs(N(n,e.auto_inputs)),requestA:(()=>{let b=C(n,e.request_current);return b!==null&&b>=5&&b<=185?b:null})(),mode:(()=>{let b=N(n,e.mode);return b==="Auto"||b==="Manual"?b:null})(),targetEffective:nn(C(n,e.target_effective)),targetConfigured:nn(C(n,e.target_configured)),targetBasis:N(n,e.target_basis)?.toUpperCase()??null,windowStartMs:en(N(n,e.window_start)),windowEndMs:en(N(n,e.window_end)),intentStatus:N(n,e.intent_status)?.toUpperCase()??null,intentTarget:nn(v),intentFinishMs:en(N(n,e.intent_latest_finish)),intel:kp(n),telemetry:a,socPct:s,chargeW:l===null?null:l<0?-l:0,batteryW:l,gridW:c,importTrusted:ae(n,e.import_trusted),inverterLinkOk:ae(n,e.inverter_link_ok),importCeilingHelperW:S(w),tou:Go(n,t),chargeA:(()=>{let b=i?C(n,e.battery_current):null;return b===null?null:b<0?-b:0})(),capacityKwh:(()=>{let b=C(n,e.battery_capacity);return b!==null&&b>0&&b<=1e3?b:null})(),startHeadroomA:(()=>{let b=C(n,e.start_headroom);return b!==null&&b>=0&&b<=1e3?b:null})(),gridChargeA:(()=>{let b=C(n,e.grid_charge_current);return b!==null&&b>=5&&b<=185?b:null})(),manualTargetPct:nn(C(n,H.target_soc)),manualFinish:(()=>{let b=N(n,H.finish_time);return b!==null&&/^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(b)?b.slice(0,5):null})(),rates:as(n,e.import_rates_ahead)}}function Is(e,t,n,o){let r=Dn(e.device,e.gentle),a=Os(r,e.device,t,n,o),i=ms(r,t,n,o),s=Ts(a,i),l=Yi(t);return{ids:r,inputs:a,strip:i,hero:s,skip:qi(s.state,t,e.plan,n,o),change:Ki(s.src,l),settings:l}}var Sp=["planned","charging","target_reached","window_over"],Ep=[/^Ready: will charge to \d{1,3} ?% by \d{2}:\d{2}(?:, about \d{1,3} A)? \((?:Auto|Manual)\)\.$/,/^Ready: will charge at \d{1,3} A \((?:Auto|Manual)\), which is enough to reach \d{1,3} ?% by \d{2}:\d{2}\.$/,/^Charging at \d{1,3} A \((?:Auto|Manual)\), on track to reach \d{1,3} ?% by \d{2}:\d{2}\.$/,/^Target reached \(\d{1,3} ?%\)\.$/,/^The charging window is over\.$/,/^The charging window is not open yet; it opens at \d{2}:\d{2}(?: tomorrow)? \(finish \d{2}:\d{2}\)\.$/];function Ap(e){return e!==null&&Ep.some(t=>t.test(e))}function Ps(e,t){let n=[];return Sp.includes(e.state)||n.push("state"),e.floor&&n.push("floor"),e.severity>=2&&n.push("severity"),(e.tone==="warn"||e.tone==="alert")&&n.push("tone"),e.attentionWord!==null&&n.push("attention"),e.note!==null&&n.push("note"),e.refusal!==null&&n.push("refusal"),e.sentence===null?n.push("sentence-unreadable"):Ap(e.sentence)||n.push("sentence-unknown"),t.telemetry.fresh||n.push("telemetry-stale"),t.autoInputs.ok||n.push("inputs-unreadable"),t.latch!==!1&&n.push("latch"),t.operatorNeeded!==!1&&n.push("operator"),t.stopNeedsOwner!==!1&&n.push("owner-stop"),t.alertActive!==!1&&n.push("alert"),t.plannedStopOwed!==!1&&n.push("stop-owed"),t.baselineOverdue!==!1&&n.push("tick-overdue"),t.importTrusted!==!0&&n.push("import-untrusted"),t.inverterLinkOk!==!0&&n.push("link"),{forced:n.length>0,reasons:n}}function Rp(e,t,n=2e4){if(!e)return null;let o=[e],r=0;for(;o.length>0&&r<n;){let a=o.pop();if(r+=1,a.localName===t)return a;a.shadowRoot&&o.push(a.shadowRoot);let i=a.children;if(i)for(let s=i.length-1;s>=0;s-=1)o.push(i[s])}return null}function Ds(e,t="ecco-tou-settings-card"){let n=Rp(e,t);return!n||typeof n.scrollIntoView!="function"?!1:(n.scrollIntoView({behavior:"smooth",block:"start"}),!0)}function Rt(e,t){try{return e()}catch{return t}}var gr=220,Tp=110,Mp=110,on=86,$s=135,Cp=405,j=e=>e.toFixed(1),we=e=>Math.min(100,Math.max(0,e)),Mt=e=>typeof e=="number"&&Number.isFinite(e);function Tt(e,t){let n=($s+(Cp-$s)*(we(e)/100))*Math.PI/180;return{x:Tp+t*Math.cos(n),y:Mp+t*Math.sin(n)}}function mr(e,t,n=on){let o=Tt(e,n),r=Tt(t,n),a=(we(t)-we(e))*2.7>180?1:0;return`M${j(o.x)} ${j(o.y)} A${n} ${n} 0 ${a} 1 ${j(r.x)} ${j(r.y)}`}function Np(e,t,n){let o=Mt(e)?we(e):null,r=Mt(t)&&t>0?we(t):null,a=[];for(let l=0;l<=50;l+=1){let c=l*2,d=c%10===0,p=Tt(c,on+9),h=Tt(c,on+(d?20:15));a.push({at:c,major:d,lit:o!==null&&c<=o,x1:p.x,y1:p.y,x2:h.x,y2:h.y})}let i=null;if(o!==null&&Mt(n)){let l=r===null?we(n):Math.min(we(n),r);l>o&&(i=l)}let s=null;if(r!==null){let l=Tt(r,on),c=Tt(r,on+26);s={line:{x1:l.x,y1:l.y,x2:c.x-6,y2:c.y},box:{x:c.x-8,y:c.y-11,width:30,height:22},text:{x:c.x+7,y:c.y},label:String(Math.round(r))}}return{level:o,target:r,predictedEnd:i,ticks:a,track:mr(0,100),fill:o!==null&&o>0?mr(0,100):null,predicted:o!==null&&i!==null?mr(o,i):null,flag:s}}function Ls(e,t,n,o=gr){let r=Np(e,t,n),a=[];for(let i of r.ticks)a.push(`<line class="ecco-gauge__tick" x1="${j(i.x1)}" y1="${j(i.y1)}" x2="${j(i.x2)}" y2="${j(i.y2)}"${i.major?" data-major":""}${i.lit?" data-lit":""}/>`);if(a.push(`<path class="ecco-gauge__track" d="${r.track}" pathLength="100"/>`),r.predicted!==null&&r.level!==null&&r.predictedEnd!==null&&a.push(`<path class="ecco-gauge__pred" d="${r.predicted}" pathLength="${j(r.predictedEnd-r.level)}"/>`),r.fill!==null&&r.level!==null&&a.push(`<path class="ecco-gauge__fill" d="${r.fill}" pathLength="100" style="--ecco-p:${j(r.level)}"/>`),r.flag){let i=r.flag;a.push(`<line class="ecco-gauge__flag-line" x1="${j(i.line.x1)}" y1="${j(i.line.y1)}" x2="${j(i.line.x2)}" y2="${j(i.line.y2)}"/><rect class="ecco-gauge__flag-box" x="${j(i.box.x)}" y="${j(i.box.y)}" width="${i.box.width}" height="${i.box.height}" rx="11"/><text class="ecco-gauge__flag-text" x="${j(i.text.x)}" y="${j(i.text.y)}">${yo(i.label)}</text>`)}return`<svg viewBox="0 0 ${gr} ${gr}" data-size="${Math.round(o)}" aria-hidden="true" focusable="false">${a.join("")}</svg>`}var ut=21,Ae=24;function Ws(e,t,n){let o=Mt(e)?we(e):null,r=Mt(t)&&t>0?we(t):null,a=[`<circle class="ecco-ring__track" cx="${Ae}" cy="${Ae}" r="${ut}" pathLength="100"/>`];if(o!==null&&Mt(n)&&n>o){let i=r===null?we(n):Math.min(we(n),r);i>o&&a.push(`<circle class="ecco-ring__pred" cx="${Ae}" cy="${Ae}" r="${ut}" pathLength="100" style="--ecco-p:${j(o)};--ecco-pred:${j(i)}"/>`)}if(o!==null&&o>0&&a.push(`<circle class="ecco-ring__fill" cx="${Ae}" cy="${Ae}" r="${ut}" pathLength="100" style="--ecco-p:${j(o)}"/>`),r!==null){let i=r/100*2*Math.PI,s=Ae+(ut-3)*Math.cos(i),l=Ae+(ut-3)*Math.sin(i),c=Ae+(ut+3)*Math.cos(i),d=Ae+(ut+3)*Math.sin(i);a.push(`<line class="tick" x1="${j(s)}" y1="${j(l)}" x2="${j(c)}" y2="${j(d)}"/>`)}return`<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false">${a.join("")}</svg>`}var Op=["moon","bolt","clock","check","alert","info","chevron","target","gauge","calendar","sliders","undo","lock","plug","battery","stop","leaf"],rn=()=>f`${tt(va(Op))}`,xe=(e,t)=>f`${tt(_n(e,t?{size:t}:{}))}`;function br(e){switch(e){case"ok":return"ecco-t-ok";case"info":return"ecco-t-info";case"warn":return"ecco-t-warn";case"alert":return"ecco-t-alert";case"neutral":return"ecco-t-neutral";default:return"ecco-a-gentle"}}function Us(e){return f`<span class="ecco-pill ecco-pill--sm ${br(e.tone)} ${e.live?"ecco-pill--live":""}" data-pill=${e.state}>${e.live?f`<span class="ecco-pill__dot"></span>`:m}${e.pill}</span>`}function Ip(e){let t=e.figure;return t.state==="estimate"?f`<span class="ecco-value" data-state="estimate"><span class="ecco-value__n">${t.n}</span></span>`:t.unit?f`${t.n}<span class="ecco-unit">${t.unit}</span>`:f`${t.n}`}var Pp=e=>`${e.label}: ${e.figure.text}. ${e.kind}.`;function dt(e,t,n=!0){return f`<div class="ecco-metric ${n?"ecco-metric--lg":""} ${e.na?"ecco-metric--na":""}" data-fig=${t} data-fig-state=${e.figure.state} aria-label=${Pp(e)}>
    <div class="ecco-metric__top"><span class="ecco-metric__label">${e.label}</span><span class="ecco-kind">${e.kind}</span></div>
    <div class="ecco-metric__value">${Ip(e)}</div>
    <div class="ecco-metric__sub">${e.sub}</div>
  </div>`}function _r(e){let t=e.value===u.cost.value;return f`<div class="ecco-metric ${t?"ecco-metric--na":""}" data-fig="cost" data-cost=${t?"na":"priced"} aria-label=${`${e.label}: ${e.value}. ${e.sub}.${e.why?` ${e.why}`:""}`}>
    <div class="ecco-metric__top"><span class="ecco-metric__label">${e.label}</span><span class="ecco-kind">${u.kind.estimate}</span></div>
    <div class="ecco-metric__value">${e.value}</div>
    <div class="ecco-metric__sub">${e.sub}</div>
    ${e.why?f`<div class="ecco-metric__sub" data-cost-why>${e.why}</div>`:m}
  </div>`}var Hs=["control","window","chargesTo","requested"];function Bn(e,t){if(!e.visible)return m;let n=t?e.rows.filter(o=>t.includes(o.key)):e.rows;return f`<section class="ecco-inuse" data-inuse aria-label=${u.inUse.title}>
    <header class="ecco-inuse__head"><b class="ecco-eyebrow">${u.inUse.title}</b><span class="ecco-chip" data-inuse-chip>${e.chip}</span></header>
    <div class="ecco-inuse__rows">
      ${n.map(o=>f`<div class="ecco-inuse__row ${o.na?"ecco-inuse__row--na":""}" data-inuse-row=${o.key}>
          <span class="ecco-inuse__k">${o.label}</span>
          <span class="ecco-inuse__d"><span class="ecco-inuse__v" data-inuse-value>${o.value}</span>${o.kind?f` <span class="ecco-kind">${o.kind}</span>`:m}${o.note?f`<span class="ecco-ctl__note ecco-inuse__n">${o.note}</span>`:m}</span>
        </div>`)}
    </div>
    ${e.switchOn?f`<div class="ecco-inuse__need" data-switch-on><p class="ecco-ctl__note" style="margin:0">${e.switchOn.lead}</p><ul class="ecco-inuse__list">${e.switchOn.items.map(o=>f`<li>${o}</li>`)}</ul></div>`:m}
  </section>`}function zn(e){return e.length?f`<div class="ecco-chips" data-chips>${e.map(t=>f`<span class="ecco-chip ${t.tone==="advice"?"ecco-chip--tone ecco-a-gentle":t.tone==="warn"?"ecco-chip--tone ecco-t-warn":""}" data-chip=${t.tone}>${t.text}</span>`)}</div>`:m}function vr(e,t,n){let o=e.levelPct;return f`<div class="ecco-gauge ecco-a-gentle ${e.grey?"ecco-gauge--grey":""}" data-gauge data-grey=${e.grey?"1":"0"} data-dim=${e.dim?"1":"0"} data-frozen=${e.frozen?"1":"0"} role="img" aria-label=${e.aria}
    style=${`--ecco-p:${o===null?0:o.toFixed(1)}`}>
    ${tt(Ls(o,e.targetPct,e.predictedPct,t))}
    <div class="ecco-gauge__label"><span class="ecco-gauge__value">${o===null?u.dashes:f`${Math.round(o)}<span class="ecco-unit">%</span>`}</span><span class="ecco-gauge__cap">${e.cap?`${e.cap}. `:""}${e.caption}</span></div>
    <span class="ecco-sr">${n}</span>
  </div>`}function Gs(e){let t=e.levelPct;return f`<div class="ecco-ring ecco-ring--target ecco-ring--lg ecco-a-gentle" data-ring data-grey=${e.grey?"1":"0"} data-dim=${e.dim?"1":"0"} role="img" aria-label=${e.aria} style=${`--ecco-ring-size:96px;--ecco-ring-w:5.5;--ecco-p:${t===null?0:t.toFixed(1)}`}>
    ${tt(Ws(t,e.targetPct,e.predictedPct))}
    <div class="ecco-ring__label"><span class="ecco-ring__value">${t===null?u.dashes:`${Math.round(t)} %`}</span></div>
  </div>`}var Fs=e=>e==="l"?"ecco-win__lab--l":e==="r"?"ecco-win__lab--r":"";function Kn(e,t,n=!0){let o=e.n??e.a,r=e.p??o,a=e.d??e.b,i=[`Charging window ${e.startLabel} to ${e.endLabel}`,e.nowLabel,e.estLabel,e.finishByLabel,e.opensLabel].filter(Boolean).join(", ");return f`<div class="ecco-rail"><div class="ecco-win ${e.dim?"ecco-win--dim":""}" data-rail=${e.phase} role="img" aria-label=${i} style=${`--a:${e.a};--b:${e.b};--n:${o};--p:${r};--d:${a}`}>
    ${t?f`<div class="ecco-win__ticks">${e.ticks.map(s=>f`<i style=${`--at:${s}`}></i>`)}</div>`:m}
    <div class="ecco-win__track">
      <span class="ecco-win__open"></span><span class="ecco-win__done"></span>${e.p!==null?f`<span class="ecco-win__pred"></span>`:m}
      ${e.n!==null&&e.nowLabel?f`<span class="ecco-win__mk ecco-win__now" style=${`--at:${e.n}`}><span class="ecco-win__lab ${Fs(e.place.now)}">${e.nowLabel}</span></span>`:m}
      ${e.est!==null&&e.estLabel?f`<span class="ecco-win__mk ecco-win__est" style=${`--at:${e.est}`}>${e.place.est?f`<span class="ecco-win__lab ecco-win__lab--${e.place.est.side} ${Fs(e.place.est.anchor)}">${e.estLabel}</span>`:m}</span>`:m}
      ${e.d!==null&&e.finishByLabel?f`<span class="ecco-win__mk ecco-win__dead" style=${`--at:${e.d}`}>${e.place.finishBy?f`<span class="ecco-win__lab ecco-win__lab--r ecco-win__lab--above">${e.finishByLabel}</span>`:m}</span>`:m}
      <span class="ecco-win__edge" style="left:0">${e.startLabel}</span><span class="ecco-win__edge" style="right:0">${e.endLabel}</span>
    </div>
  </div>${n&&e.opensLabel?f`<p class="ecco-ctl__note" data-opens style="margin:0">${e.opensLabel}</p>`:m}</div>`}function wr(e){return e.visible?f`<div class="ecco-meter" data-meter="visible">
    <div class="ecco-meter__row"><span>${u.meter.label}</span><span><b>${e.valueText}</b>${e.setByYou?f` <i>${u.meter.setByYou}</i>`:m}</span></div>
    <div class="ecco-meter__bar" role="img" aria-label=${e.valueText}><span class="ecco-meter__fill" style=${`--ecco-v:${e.fillPct}`}></span><span class="ecco-meter__limit"></span></div>
    <p class="ecco-ctl__note" data-meter-note>${u.meter.note}</p>
  </div>`:f`<div class="ecco-meter" data-meter="hidden"><div class="ecco-meter__row"><span>${u.meter.label}</span><span data-meter-why>${e.hiddenWhy}</span></div></div>`}function xr(e){return f`<div class="ecco-why ecco-a-gentle" data-why>
    <span class="ecco-why__icon">${xe("info")}</span>
    <div class="ecco-why__text">
      <b class="ecco-eyebrow">${u.why.title}</b>
      <p data-why-1 style="margin:2px 0 0">${e.layer1}</p>
      ${e.hasMore?f`<details class="ecco-details" ?open=${e.open} data-why-more>
            <summary>${u.why.assumptionsTitle}</summary>
            <div class="ecco-details__body">
              ${e.layer2.map(t=>f`<p data-why-2 style="margin:4px 0">${t}</p>`)}
              ${e.layer3.map(t=>f`<p data-why-3 style="margin:4px 0">${t}</p>`)}
              ${e.assumptions?f`<p data-why-assume class="ecco-ctl__note" style="margin:4px 0">${e.assumptions}</p>`:m}
            </div>
          </details>`:m}
    </div>
  </div>`}function jn(e,t,n,o,r){let a=e.model.hero;return e.cfg.surface!=="flat"?f`<section class="ecco-dock ecco-scope ${t} ${n?"ecco-dock--live":""}" data-view=${o} data-state=${a.state}>${rn()}${r}</section>`:f`<ha-card class="ecco-card ecco-scope ${t}" data-view=${o} data-state=${a.state}>${rn()}${r}</ha-card>`}var kr=e=>e.model.hero.tone==="alert"?"ecco-t-alert":"ecco-a-gentle";function Sr(e,t,n){let o=e.model.hero;return f`<header class="ecco-dock__head">
    <span class="ecco-icon-badge ecco-icon-badge--tint">${xe(o.state==="stopped"||o.state==="fault"?"alert":"moon")}</span>
    <div class="ecco-dock__titles"><span class="ecco-eyebrow">${t}</span><h3 class="ecco-dock__title" data-headline>${n}</h3></div>
    ${Us(o)}
  </header>`}function Dp(e,t,n,o){return n?f`<a class="ecco-btn ecco-btn--tonal" href=${n} data-link=${o} @click=${r=>{r.preventDefault(),e.on.navigate(n)}}>${t}</a>`:m}function Vs(e){let t=e.model.hero;return f`
    ${t.detail?f`<p class="ecco-dock__text" data-detail style="margin:0 0 8px">${t.detail}</p>`:m}
    ${t.note?f`<div class="ecco-held" data-note>${xe("info")}<span>${t.note}</span></div>`:m}
    ${t.refusal?f`<div class="ecco-refuse" data-refusal>${xe("alert")}<span>${t.refusal}</span></div>`:m}
  `}function $p(e){if(!e.sheet.open)return m;let t=e.sheet;return f`<div class="ecco-timebox" data-sheet>
    <label class="ecco-field"><span class="ecco-field__k">${u.controls.manualTarget}</span>
      <input class="ecco-input" type="number" min="0" max="100" step="1" inputmode="numeric" data-sheet-target .value=${t.target} @input=${n=>e.on.setSheetTarget(n.target.value)} />
    </label>
    <label class="ecco-field"><span class="ecco-field__k">${u.controls.manualFinish}</span>
      <input class="ecco-input" type="time" data-sheet-finish .value=${t.finish} @input=${n=>e.on.setSheetFinish(n.target.value)} />
    </label>
    <p class="ecco-ctl__note" data-sheet-note>${u.controls.manualSheetNote}</p>
    <p class="ecco-ctl__note" data-sheet-edits>${e.model.change.words}</p>
    ${t.error?f`<div class="ecco-refuse" data-sheet-error>${xe("alert")}<span>${t.error}</span></div>`:m}
    <div class="ecco-ctl"><button class="ecco-btn ecco-btn--primary" type="button" data-sheet-save @click=${()=>e.on.saveSheet()}>${u.controls.save}</button>
      <button class="ecco-btn" type="button" data-sheet-cancel @click=${()=>e.on.closeSheet()}>${u.controls.cancelEdit}</button></div>
  </div>`}function Bs(e,t){let n=e.model,o=n.change,r=n.skip,a=e.cfg.settings_path,i=["planned","planned_not_ready","skipped","held_off","no_plan","off","target_reached","window_over"].includes(n.hero.state);return f`<div class="ecco-ctl" data-controls>
    ${i?o.kind==="edit"?f`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="edit" aria-expanded=${e.sheet.open?"true":"false"} @click=${()=>e.sheet.open?e.on.closeSheet():e.on.openSheet()}>${o.label}</button>`:a?f`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="navigate" @click=${()=>e.on.navigate(a)}>${o.label}</button>`:f`<p class="ecco-ctl__note" data-change-target="text">${o.label}</p>`:m}
    ${r.offered?f`<button class="ecco-btn" type="button" data-skip=${r.mode} ?disabled=${r.mode==="blocked"} @click=${()=>e.on.skip()}>${r.label}</button>`:m}
    ${r.reason?f`<p class="ecco-ctl__note" data-skip-reason>${r.reason}</p>`:m}
    ${r.offered&&r.mode!=="blocked"&&n.hero.state!=="skipped"?f`<p class="ecco-ctl__note" data-skip-note>${u.controls.skipNote}</p>`:m}
    ${t?f`<p class="ecco-ctl__note" data-pointer>${u.controls.stopPointer} ${u.controls.settingsNote}</p>`:m}
  </div>
  ${$p(e)}`}function Lp(e){let t=e.model,n=t.hero.state,o=["planned","planned_not_ready","skipped","held_off","no_plan","off"].includes(n),r=t.change.kind==="edit"?e.cfg.gentle_path:e.cfg.settings_path,a=t.skip;return!o&&!a.offered?m:f`<div class="ecco-ctl" data-controls>
    ${o&&r?f`<button class="ecco-btn ecco-btn--tonal" type="button" data-change-target="navigate" @click=${()=>e.on.navigate(r)}>${t.change.label}</button>`:m}
    ${a.offered?f`<button class="ecco-btn" type="button" data-skip=${a.mode} ?disabled=${a.mode==="blocked"} @click=${()=>e.on.skip()}>${a.label}</button>`:m}
    ${a.reason?f`<p class="ecco-ctl__note" data-skip-reason>${a.reason}</p>`:m}
  </div>`}function Wp(e,t){let n=e.model.hero,o=e.cfg.gauge==="dock"&&e.sceneGauge!==!0;return f`
    ${Vs(e)}
    <div class="gentle-top" data-gentle-top>
      ${o?vr(n.gauge,e.gaugeSize,n.headline):m}
      <div class="ecco-metrics ecco-metrics--3 gentle-figures" data-figures>
        ${dt(n.figures.power,"power")}${dt(n.figures.finish,"finish")}${dt(n.figures.target,"target")}
      </div>
    </div>
    ${zn(n.chips)}
    ${n.rail?Kn(n.rail,!0):m}
    ${da(f,m,t.head,f`${Bn(n.inUse)}${n.why.visible?xr(n.why):m}${n.cost?_r(n.cost):m}`,t.onToggle)}
    ${wr(n.meter)}
    ${Bs(e,!0)}
  `}function zs(e){if(e.fold)return Wp(e,e.fold);let t=e.model.hero,n=e.cfg.gauge==="dock"&&e.sceneGauge!==!0;return f`
    ${Vs(e)}
    <div class="gentle-top" data-gentle-top>
      ${n?vr(t.gauge,e.gaugeSize,t.headline):m}
      <div class="ecco-metrics ecco-metrics--3 gentle-figures" data-figures>
        ${dt(t.figures.power,"power")}${dt(t.figures.finish,"finish")}${dt(t.figures.target,"target")}
      </div>
    </div>
    ${zn(t.chips)}
    ${t.rail?Kn(t.rail,!0):m}
    ${Bn(t.inUse)}
    ${t.why.visible?xr(t.why):m}
    ${t.cost?_r(t.cost):m}
    ${wr(t.meter)}
    ${Bs(e,!0)}
  `}function Ks(e){let t=e.model.hero;return jn(e,kr(e),t.live,"gentle",f`${Sr(e,u.eyebrowGentle,t.headline)}${zs(e)}`)}var Fp=["planned","charging","reduced"];function js(e){let t=e.model.hero,n=t.tonight,o=[t.why.layer1,t.why.layer2[0]].filter(Boolean).slice(0,2).join(" ");return jn(e,kr(e),t.live,"tonight",f`${Sr(e,u.eyebrowTonight,t.tonightHeadline)}
      ${t.note?f`<div class="ecco-held" data-note>${xe("info")}<span>${t.note}</span></div>`:m}
      <div class="tonight-row" data-tonight-row>
        ${Gs(t.gauge)}
        <div class="tonight-fig ${n.na?"ecco-metric--na":""}" data-tonight-fig aria-label=${`${n.label}: ${n.text}`}>
          <span class="ecco-metric__label">${n.label}</span>
          <span class="ecco-metric__value tonight-value">${n.estimate?f`<span class="ecco-value" data-state="estimate"><span class="ecco-value__n">${n.text.replace(/^~/,"")}</span></span>`:n.text}</span>
          <span class="ecco-metric__sub">${n.sub}</span>
          ${n.estimate?f`<span class="ecco-kind">${u.kind.estimate}</span>`:m}
        </div>
      </div>
      ${t.rail?Kn(t.rail,!1,!1):m}
      ${t.detail&&!Fp.includes(t.state)?f`<p class="ecco-dock__text" data-detail style="margin:0 0 8px">${t.detail}</p>`:m}
      ${t.why.visible&&o?f`<p class="ecco-dock__text" data-why-short style="margin:0 0 8px">${o}</p>`:m}
      ${zn(t.chips.filter(r=>!r.text.startsWith("Window ")))}
      ${Lp(e)}
      ${Dp(e,u.controls.openGentle,e.cfg.gentle_path,"open-gentle")}`)}function Up(e,t){let n=e.slotStatus;if(!n||!n.engaged||n.state==="held"&&!n.stillOn)return m;let o=t.source==="free_power"?null:hr(n,e.model.inputs.chargeW),r=[...t.source==="free_power"?[]:[n.headline],...n.detail,...o?[o]:[]];return r.length===0?m:f`<div class="ecco-field" data-fp-status data-fp-state=${n.state}><div class="ecco-field__row"><span class="ecco-field__k">${u.master.freePowerSlot}</span></div>
      ${r.map(a=>f`<span class="ecco-field__v" style="font-size:var(--ecco-fs-sm)" data-fp-line>${a}</span>`)}</div>`}function Ys(e,t){let n=e.model.hero;return f`<div class="ecco-field" data-gentle-row><div class="ecco-field__row"><span class="ecco-field__k">${u.eyebrowGentle}</span></div>
      <span class="ecco-field__v" style="font-size:var(--ecco-fs-sm)" data-summary>${n.master.sub}</span></div>
    ${Up(e,t)}
    <div class="ecco-master__slot" data-slot="free-power" data-slot-state=${e.slot?"provided":"empty"}>${e.slot?e.slotContent:m}</div>
    ${n.refusal?f`<div class="ecco-refuse" data-refusal>${xe("alert")}<span>${n.refusal}</span></div>`:m}`}function Hp(e){let t=e.model.hero.master.pill;return e.slotReady===!0&&(t===u.master.pillStandby||t===u.master.pillNotReady)?u.master.pillReady:t}function qs(e){let t=Ms(e.model.hero,e.slotStatus??null,e.model.inputs.chargeW);return t.source==="gentle"?{...t,pill:Hp(e)}:t}function Xs(e){let t=e.model.hero,n=qs(e),o=e.masterOpen,r=n.tone==="alert"||n.tone==="warn"?br(n.tone):n.live?"ecco-a-gentle ecco-pill--live":"ecco-a-free",a=f`<div class="ecco-master__head">
      <span class="ecco-icon-badge ecco-master__b">${xe(n.source==="free_power"&&n.tone==="alert"?"alert":"leaf")}</span>
      <p class="ecco-master__title">${u.master.title}</p>
      <div class="ecco-master__main"><p class="ecco-master__headline" data-headline>${n.headline}</p>${n.sub?f`<p class="ecco-master__sub" data-sub>${n.sub}</p>`:m}</div>
      <div class="ecco-master__ctl"><span class="ecco-pill ecco-pill--sm ${r}" data-head=${n.source} data-pill=${n.state}>${n.live?f`<span class="ecco-pill__dot"></span>`:m}${n.pill}</span><button class="ecco-master__x" type="button" aria-expanded=${o?"true":"false"} aria-label=${o?u.master.close:u.master.open} data-master-toggle @click=${()=>e.on.toggleMaster()}>${xe("chevron")}</button></div>
    </div>
    ${o?f`<div class="ecco-master__body" data-master-body>${Ys(e,n)}</div>`:m}`,i="ecco-a-free ecco-master";return e.cfg.surface!=="flat"?f`<section class="ecco-dock ecco-scope ${i}" data-view="master" data-state=${t.state} ?data-open=${o}>${rn()}${a}</section>`:f`<ha-card class="ecco-card ecco-scope ${i}" data-view="master" data-state=${t.state} ?data-open=${o}>${rn()}${a}</ha-card>`}function Js(e){let t=e.model.hero,n=qs(e);return jn(e,kr(e),t.live,"full",f`${Sr(e,u.eyebrowGentle,t.headline)}${zs(e)}
      <div class="ecco-master__body" data-master-body style="border-top:1px solid var(--ecco-hairline);margin-top:12px;padding-top:12px">
        <p class="ecco-master__headline" data-master-headline>${n.headline}</p>
        ${n.sub&&n.source==="free_power"?f`<p class="ecco-master__sub" data-master-sub>${n.sub}</p>`:m}
        ${Ys(e,n)}
      </div>`)}var yr=e=>{let t=e?.target;return typeof t?.value=="string"?t.value:""};function Gp(e,t){let n=t.mode==="Auto";return f`
    <div class="ecco-field" data-setting="mode">
      <div class="ecco-field__row"><span class="ecco-field__k">${u.settings.mode}</span></div>
      <div class="ecco-seg" role="radiogroup" aria-label=${u.settings.mode}>
        ${ui.map(o=>f`<button type="button" class="ecco-seg__opt" role="radio" aria-checked=${t.mode===o?"true":"false"} data-mode=${o} @click=${()=>e.on.setting(di(o))}>${o==="Auto"?u.settings.modeAuto:u.settings.modeManual}</button>`)}
      </div>
      <span class="ecco-ctl__note">${u.settings.modeHint}</span>
      ${t.modeReadable?m:f`<span class="ecco-ctl__note" data-mode-note>${u.settings.modeUnreadable}</span>`}
    </div>
    <div class="ecco-field" data-setting="current">
      <div class="ecco-field__row"><span class="ecco-field__k">${u.settings.current}</span>
        ${n?f`<span class="ecco-field__v" data-auto-current>${t.autoCurrent!==null?`${t.autoCurrent} A, ${u.settings.currentAuto}`:u.settings.currentWaiting}</span>`:f`<select class="ecco-input" data-input="current" aria-label=${u.settings.current} @change=${o=>e.on.setting(pi(yr(o)))}>
              ${t.manualCurrent===null?f`<option value="" selected disabled>${u.settings.currentNotSet}</option>`:m}
              ${hi().map(o=>f`<option value=${String(o)} ?selected=${o===t.manualCurrent}>${o} A</option>`)}
            </select>`}
      </div>
      <span class="ecco-ctl__note">${u.settings.currentRange}</span>
    </div>`}function Vp(e,t){let n=e.model.hero.inUse.manual;return f`<details class="ecco-details ecco-manual" data-manual-fold data-manual-in-use=${n.inUse?"1":"0"} ?open=${n.inUse}>
    <summary data-manual-title>${n.title}</summary>
    <div class="ecco-details__body">
      <p class="ecco-ctl__note" data-manual-summary style="margin:0 0 var(--ecco-s-3)">${n.summary}</p>
      <div class="ecco-field" data-setting="target">
        <div class="ecco-field__row"><span class="ecco-field__k">${u.settings.target}</span>
          <input class="ecco-input" type="number" min="0" max="100" step="1" inputmode="numeric" data-input="target" aria-label=${u.settings.target} .value=${t.targetSoc===null?"":String(t.targetSoc)} @change=${o=>e.on.setting(On(yr(o)))} />
        </div>
        <span class="ecco-ctl__note">${u.settings.targetHint}</span>
      </div>
      <div class="ecco-field" data-setting="finish">
        <div class="ecco-field__row"><span class="ecco-field__k">${u.settings.finish}</span>
          <input class="ecco-input" type="time" data-input="finish" aria-label=${u.settings.finish} .value=${t.finishTime??""} @change=${o=>e.on.setting(In(yr(o)))} />
        </div>
        <span class="ecco-ctl__note">${u.settings.finishHint}${n.finishNote?` ${n.finishNote}`:""}</span>
      </div>
      <p class="ecco-ctl__note" data-manual-note>${n.note}</p>
      ${n.whyDifferent?f`<p class="ecco-ctl__note" data-manual-why>${n.whyDifferent}</p>`:m}
    </div>
  </details>`}function Qs(e){let t=e.model.hero.inUse;return f`
    ${Bn(t,Hs)}
    <div class="ecco-ctl" data-schedule-row>
      <button class="ecco-btn ecco-btn--tonal" type="button" data-schedule-link @click=${()=>e.on.schedule()}>${u.settings.seeSchedule}</button>
      <p class="ecco-ctl__note" data-schedule-note>${u.settings.scheduleNote}</p>
    </div>`}function Zs(e,t,n){return f`
    <div class="settings-grid" data-settings-grid>
      <div class="settings-col" data-settings-col="gentle">${n?m:f`<b class="ecco-eyebrow">${u.settings.gentleControls}</b>`}${Gp(e,t)}</div>
      <div class="settings-col" data-settings-col="manual">${Vp(e,t)}</div>
    </div>
    <p class="ecco-ctl__note" data-settings-status role="status">${u.settings.status}: ${Be(t.status)??u.statusFallback}</p>
    <p class="ecco-ctl__note" data-settings-rule>${u.settings.rule} ${u.settings.neverStarts}</p>`}function Bp(e,t){return f`${Qs(e)}${Zs(e,t,!1)}`}function el(e){let t=e.model.settings,n=e.cfg.settings_part??"all",o=n==="controls"?u.settings.gentleControls:u.settings.title,r=t?n==="now"?Qs(e):n==="controls"?Zs(e,t,!0):Bp(e,t):f`<p class="ecco-ctl__note" data-settings-missing>${u.statusFallback}</p>`,a=f`<header class="ecco-dock__head"><span class="ecco-icon-badge ecco-icon-badge--tint">${xe("sliders")}</span>
      <div class="ecco-dock__titles"><span class="ecco-eyebrow">${u.eyebrowGentle}</span><h3 class="ecco-dock__title" data-headline>${o}</h3></div></header>
    ${r}`;return jn(e,"ecco-a-gentle",!1,"settings",a)}function tl(e,t){if(typeof e=="string")/^[a-z_]+\.[a-z0-9_]+$/.test(e)&&t.push(e);else if(typeof e=="object"&&e!==null)for(let n of Object.values(e))tl(n,t)}var Er="ecco-charging-card",zp=3e4,Kp={tonight:5,gentle:8,master:2,settings:5,full:12},ze=class ze extends He{constructor(){super(...arguments);this.sceneGauge=null;this.now=()=>Date.now();this.freePowerSlot=typeof ze.defaultSlot=="function"?ze.defaultSlot():ze.defaultSlot;this.dropped=[];this._config=null;this._errors=[u.config.notConfigured];this._hass=null;this._gate=new fn([]);this._perf=new mn;this._timer=null;this._model=null;this._gaugeJson="";this._resize=null;this._sheet={open:!1,target:"",finish:"",error:null};this._masterUser=null;this._tick=0;this._width=null;this._foldUser=null;this.widthPx=()=>this._width;this._onGaugeRequest=n=>{n.stopPropagation(),this._gaugeJson="",this._publishGauge()}}static getStubConfig(){return{view:"gentle",device:"ecco_clock_dongle"}}setConfig(n){let o=Si(n);if(this._errors=o.errors,this._config=o.config,this._model=null,o.config){let r=Dn(o.config.device,o.config.gentle),a=[...Object.values(r),...Object.values(H),...Object.values(Z),q.start_script,q.cancel_script,q.last_result,...Object.values(Jt)];for(let i of[1,2,3,4,5,6])for(let s of["time","power","soc","charge"])a.push(`sensor.${o.config.device}_ecco_timezone${i}_${s}`);o.config.plan.reserve&&a.push(o.config.plan.reserve),o.config.plan.battery_soc&&a.push(o.config.plan.battery_soc);for(let i of[o.config.free_power,o.config.schedule,o.config.sources])tl(i,a);this._gate.setIds(a)}this.requestUpdate()}set hass(n){if(this._hass=n,!this._config)return;let o=La(this,n,this._config,this._config.surface),r=this._perf.resolve(this._config.perf,ha(typeof window>"u"?null:window));Fa(this,r),this._gate.update(n.states,[o,r])&&this.requestUpdate()}get hass(){return this._hass}getCardSize(){return Kp[this._config?.view??"gentle"]}getGridOptions(){return{columns:"full",rows:"auto"}}get cardModel(){return this._model}get gaugeModel(){return this._model?this._model.hero.gauge:null}connectedCallback(){super.connectedCallback(),this.addEventListener("ecco-scene-gauge-request",this._onGaugeRequest),this.freePowerSlot?.bind?.({requestUpdate:()=>this.requestUpdate()}),this._timer===null&&(this._timer=setInterval(()=>this._tick+=1,zp));let n=this._timer;if(n&&typeof n.unref=="function"&&n.unref(),this._resize===null&&typeof ResizeObserver<"u"){let o=new ResizeObserver(()=>{this._density(),this._measure()});o.observe(this),this._resize=o}this._measure()}disconnectedCallback(){this.removeEventListener("ecco-scene-gauge-request",this._onGaugeRequest),this.freePowerSlot?.dispose?.(),this._timer!==null&&clearInterval(this._timer),this._timer=null,this._resize?.disconnect(),this._resize=null,super.disconnectedCallback()}_measure(){let n=ca(this),o=gn({enabled:!0,widthPx:this._width,forced:!1,userOpen:null})==="plain",r=gn({enabled:!0,widthPx:n,forced:!1,userOpen:null})==="plain";this._width=n,o!==r&&this.requestUpdate()}send(n){let o=this._config;if(!o||!this._hass?.callService)return!1;let r=this.freePowerSlot;if(!Xi(n,{view:o.view,slotPredicate:r?s=>Rt(()=>r.isCall(s),!1):null}))return this.dropped.push(n),this.dropped.length>20&&this.dropped.shift(),!1;let i=n;return Promise.resolve(this._hass.callService(i.domain,i.service,i.data)).catch(()=>{}),!0}_navigate(n){/^\/[A-Za-z0-9/_-]*$/.test(n)&&(typeof history>"u"||typeof window>"u"||(history.pushState(null,"",n),window.dispatchEvent(new CustomEvent("location-changed",{detail:{replace:!1}}))))}_handlers(){return{navigate:n=>this._navigate(n),openSheet:()=>{let n=this._model?.change;this._sheet={open:!0,target:n?.initialTarget===null||n?.initialTarget===void 0?"":String(n.initialTarget),finish:n?.initialFinish??"",error:null},this.requestUpdate()},closeSheet:()=>{this._sheet={...this._sheet,open:!1,error:null},this.requestUpdate()},setSheetTarget:n=>{this._sheet={...this._sheet,target:n}},setSheetFinish:n=>{this._sheet={...this._sheet,finish:n}},saveSheet:()=>{let n=ji(this._sheet.target,this._sheet.finish);if(!n.ok){this._sheet={...this._sheet,error:n.error},this.requestUpdate();return}let o=0;for(let r of n.calls)this.send(r)&&(o+=1);this._sheet=o===n.calls.length?{open:!1,target:"",finish:"",error:null}:{...this._sheet,error:"The settings could not be sent."},this.requestUpdate()},skip:()=>{let n=this._model?.skip.call;n&&this.send(n)},toggleMaster:()=>{this._masterUser=!this._masterOpen(),this.requestUpdate()},setting:n=>{n&&this.send(n)},schedule:()=>this._showSchedule()}}_showSchedule(){if(Ds(typeof document>"u"?null:document))return;let o=this._config?.settings_path;o&&this._navigate(o)}_slotContext(n,o,r){let a=this._config;return{states:n,nowMs:o,tz:r,measuredW:this._model?.inputs.chargeW??null,send:i=>this.send(i),config:a}}_masterOpen(){if(this._masterUser!==null)return this._masterUser;let n=this._model?.hero,o=this.freePowerSlot,r=this._config,a=this._hass,i=!1;if(o?.wantsOpen&&r&&a&&this._model){let s=r.time_zone??a.config?.time_zone??"UTC";i=Rt(()=>o.wantsOpen?.(this._slotContext(a.states,this.now(),s))===!0,!1)}return(n?.master.autoOpen??!1)||i}_errorCard(n){return f`<ha-card class="ecco-card ecco-scope"><div class="ecco-banner ecco-banner--note" role="alert" data-config-error><div class="ecco-banner__body">
      <p class="ecco-banner__title">${u.config.title}</p>${n.map(o=>f`<p class="ecco-banner__text">${o}</p>`)}</div></div></ha-card>`}render(){let n=this._config;if(!n)return this._errorCard(this._errors);let o=this._hass;if(!o)return this._errorCard([u.config.waiting]);let r=n.time_zone??o.config?.time_zone;if(!r||!Hi(r))return this._errorCard([u.config.zone]);let a=this.now(),i=Is(n,o.states,a,r);this._model=i;let s=this.freePowerSlot,l=s&&(n.view==="master"||n.view==="full")?Rt(()=>s.render(this._slotContext(o.states,a,r)),m):null,c=s?.startability&&(n.view==="master"||n.view==="full")?Rt(()=>s?.startability?.(this._slotContext(o.states,a,r))??null,null):null,d=s?.status&&(n.view==="master"||n.view==="full")?Rt(()=>s?.status?.(this._slotContext(o.states,a,r))??null,null):null,p={cfg:n,model:i,sheet:this._sheet,masterOpen:n.view==="full"?!0:this._masterOpen(),on:this._handlers(),slot:s,slotContent:l,slotReady:c===null?null:c.ready,slotStatus:d,gaugeSize:220,sceneGauge:this.sceneGauge==="on",fold:this._whyFold(n,i)};switch(n.view){case"tonight":return js(p);case"master":return Xs(p);case"settings":return el(p);case"full":return Js(p);default:return Ks(p)}}_whyFold(n,o){if(n.phone_fold!==!0||n.view!=="gentle"&&n.view!=="full"||!o.hero.why.visible)return null;let r=Ps(o.hero,o.inputs),a=gn({enabled:!0,widthPx:this.widthPx(),forced:r.forced,userOpen:this._foldUser});return a==="plain"?null:{head:{id:"why",mode:a,title:u.whyFold.title,hint:u.whyFold.hint,status:a==="held"?u.whyFold.held:o.hero.why.layer1},onToggle:()=>{this._foldUser=ua(this._foldUser,a),this.requestUpdate()}}}_density(){let n=this._config;if(!n)return;let o=this.clientWidth;Wa(this,n.wall,typeof o=="number"&&o>0?o:null)}updated(n){this._density(),this._publishGauge()}_publishGauge(){let n=this._model?.hero.gauge;if(!n)return;let o=JSON.stringify(n);o!==this._gaugeJson&&(this._gaugeJson=o,this.dispatchEvent(new CustomEvent("ecco-gauge-model",{detail:n,bubbles:!0,composed:!0})))}};ze.properties={_sheet:{state:!0},_masterUser:{state:!0},_tick:{state:!0},sceneGauge:{type:String,attribute:"data-scene-gauge"}},ze.defaultSlot=null,ze.styles=[ht(oa),ht(ra),Na,ht(pa),It`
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
      /* UI5: "In use now" - label left, value and its note right on a wide card; stacked on a narrow one */
      .ecco-inuse { margin: var(--ecco-s-3) 0; padding: var(--ecco-s-3) var(--ecco-s-4); border: 1px solid var(--ecco-hairline); border-radius: var(--ecco-r-field); }
      .ecco-inuse__head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--ecco-s-2); margin-bottom: var(--ecco-s-2); }
      .ecco-inuse__rows { display: grid; gap: var(--ecco-s-2); }
      .ecco-inuse__row { display: grid; grid-template-columns: minmax(0, 1fr); gap: 2px; padding-bottom: var(--ecco-s-2); border-bottom: 1px solid var(--ecco-hairline); }
      .ecco-inuse__row:last-child { border-bottom: 0; padding-bottom: 0; }
      .ecco-inuse__k { color: var(--ecco-text-2); font-size: var(--ecco-fs-sm); }
      .ecco-inuse__d { display: grid; gap: 2px; min-width: 0; overflow-wrap: anywhere; }
      .ecco-inuse__v { font-weight: var(--ecco-fw-num); }
      .ecco-inuse__row--na .ecco-inuse__v { color: var(--ecco-state-unknown); }
      .ecco-inuse__n { margin: 0; }
      .ecco-inuse__need { margin-top: var(--ecco-s-3); }
      .ecco-inuse__list { margin: 4px 0 0; padding-left: 1.2em; }
      @container (min-width: 460px) { .ecco-inuse__row { grid-template-columns: minmax(7.5em, 11em) minmax(0, 1fr); gap: var(--ecco-s-3); } }
      /* K1 (F2): on a wide dock (the Gentle page at the page width, 880 px and over) the facts sit in two columns, so that every fact stays visible without a page twice as tall as the scene */
      @container (min-width: 880px) {
        .ecco-inuse__rows { grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: var(--ecco-s-5); align-items: start; }
        .ecco-inuse__row:nth-last-child(2):nth-child(odd) { border-bottom: 0; padding-bottom: 0; }
      }
      /* UI5 (owner item 8): the Gentle settings in two columns on a wide card (mode and current left, your manual settings right), one column on a narrow one */
      [data-view="settings"] .settings-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0 var(--ecco-s-5); align-items: start; }
      @container (min-width: 640px) { [data-view="settings"] .settings-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
      [data-view="settings"] .ecco-manual > summary { min-height: var(--ecco-tap); display: flex; align-items: center; cursor: pointer; }
      [data-view="settings"] .ecco-manual { margin: 0 0 var(--ecco-s-4); }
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
    `];var an=ze;typeof customElements<"u"&&!customElements.get(Er)&&customElements.define(Er,an);if(typeof window<"u"){let e=window;e.customCards=[...e.customCards??[],{type:Er,name:u.cardName,description:u.config.pickerDescription}]}function Ar(e){return e.armed===!0?"armed":"hidden"}function nl(e){return!!e&&/^REJECTED/i.test(e.trim())}function ol(e){return!!e&&/^BLOCKED/i.test(e.trim())}function rl(e){return e===!0}function al(e,t){return e==="ready"&&t==="armed"?"scheduled":e}function il(e){return{domain:"input_boolean",service:"turn_on",data:{entity_id:e}}}function sl(e){return{domain:"script",service:"turn_on",data:{entity_id:e}}}function ll(e,t){return{domain:"input_datetime",service:"set_datetime",data:{entity_id:e,datetime:t}}}function cl(e,t){return{domain:"input_number",service:"set_value",data:{entity_id:e,value:t}}}function ul(e,t){return t===null||!Number.isFinite(t)||t<=0?e:Math.min(e,t)}var jp=3e4,Yp=1440,qp=10,Xp=90,Rr=(e,t,n)=>({domain:e,service:t,data:n});function dl(e,t){return Rr("switch",t?"turn_off":"turn_on",{entity_id:e})}function pl(e){return Rr("button","press",{entity_id:e})}function Yn(e,t){return Rr("number","set_value",{entity_id:e,value:t})}function qn(e,t){if(e==="free_power")return t.free_power?pl(t.free_power.start):null;let n=t.dump_to_grid?.guarded_start;return typeof n=="string"&&n!==""?vi(n):null}function fl(e,t){let n=e==="free_power"?t.free_power?.end_restore:t.dump_to_grid?.end_restore;return n?pl(n):null}var hl=e=>il(e),gl=e=>sl(e),ml=(e,t)=>ll(e,t),Xn=(e,t)=>cl(e,t);function Re(e,t){return typeof t!="number"||!Number.isFinite(t)||!Number.isInteger(t)?!1:e==="power"?t>=0&&t<=jp:e==="duration"?t>=1&&t<=Yp:t>=qp&&t<=Xp}var Ke=(e,t)=>{let n=Object.keys(e);return n.length===t.length&&t.every(o=>n.includes(o))},X=(e,t,n)=>typeof e=="string"&&typeof t=="string"&&t!==""&&e===t&&e.startsWith(n+"."),Jp=/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/;function Jn(e,t){if(typeof e!="object"||e===null||Array.isArray(e))return!1;let n=e;if(!Ke(n,["domain","service","data"])||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let o=n.data,r=t.free_power,a=t.dump_to_grid,i=t.schedule,s=a?.schedule;switch(`${String(n.domain)}.${String(n.service)}`){case"switch.turn_on":case"switch.turn_off":return Ke(o,["entity_id"])&&(X(o.entity_id,r?.write_enable,"switch")||X(o.entity_id,a?.write_enable,"switch"));case"button.press":{if(!Ke(o,["entity_id"]))return!1;let c=o.entity_id;return X(c,r?.start,"button")||X(c,r?.end_restore,"button")||X(c,a?.end_restore,"button")}case"script.turn_on":{if(!Ke(o,["entity_id"]))return!1;let c=o.entity_id,d=a?.guarded_start;return typeof d=="string"&&/^script\.[a-z0-9_]+$/.test(d)&&X(c,d,"script")||X(c,i?.cancel,"script")||X(c,s?.cancel,"script")}case"number.set_value":{if(!Ke(o,["entity_id","value"]))return!1;let c=o.entity_id,d=o.value;return X(c,r?.max_charge_power,"number")&&Re("power",d)||X(c,r?.duration,"number")&&Re("duration",d)||X(c,a?.export_power,"number")&&Re("power",d)||X(c,a?.stop_soc,"number")&&Re("stop_soc",d)||X(c,a?.duration,"number")&&Re("duration",d)}case"input_boolean.turn_on":return Ke(o,["entity_id"])&&(X(o.entity_id,i?.armed,"input_boolean")||X(o.entity_id,s?.armed,"input_boolean"));case"input_datetime.set_datetime":{if(!Ke(o,["entity_id","datetime"]))return!1;let c=o.datetime;return typeof c=="string"&&Jp.test(c)&&(X(o.entity_id,i?.start,"input_datetime")||X(o.entity_id,s?.start,"input_datetime"))}case"input_number.set_value":{if(!Ke(o,["entity_id","value"]))return!1;let c=o.entity_id,d=o.value;return X(c,i?.power,"input_number")&&Re("power",d)||X(c,i?.duration,"input_number")&&Re("duration",d)||X(c,s?.power,"input_number")&&Re("power",d)||X(c,s?.stop_soc,"input_number")&&Re("stop_soc",d)||X(c,s?.duration,"input_number")&&Re("duration",d)}default:return!1}}var bl={now:()=>Date.now(),setTimeout:(e,t)=>globalThis.setTimeout(e,t),clearTimeout:e=>globalThis.clearTimeout(e)},_l=4e3,Tr=class{constructor(t=_l,n=bl){G(this,"timeoutMs");G(this,"sched");G(this,"armedAt",null);G(this,"timer");G(this,"lastState");G(this,"onChange");this.timeoutMs=t,this.sched=n}get confirming(){return this.armedAt!==null&&this.sched.now()-this.armedAt<=this.timeoutMs}press(){return this.confirming?(this.reset(!1),"confirmed"):(this.clearTimer(),this.armedAt=this.sched.now(),this.timer=this.sched.setTimeout(()=>{this.timer=void 0,this.armedAt=null,this.onChange?.()},this.timeoutMs),"armed")}reset(t=!0){let n=this.armedAt!==null;this.clearTimer(),this.armedAt=null,n&&t&&this.onChange?.()}observe(t){this.lastState!==void 0&&this.lastState!==t&&this.armedAt!==null&&this.reset(!0),this.lastState=t}dispose(){this.clearTimer(),this.armedAt=null,this.onChange=void 0}clearTimer(){this.timer!==void 0&&this.sched.clearTimeout(this.timer),this.timer=void 0}};function Mr(e=_l,t=bl){return new Tr(e,t)}var Qp=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|ACCEPT REFUSED|Recovery Arm first|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,Zp=/DEFERRED/i,ef=/^(RESTORING|STARTING)/i;function Qn(e){let{active:t,armed:n,operationInProgress:o,snapshotValid:r,statusText:a}=e;return t===null||n===null||o===null||r===null?"unavailable":a&&Qp.test(a)?"recovery_attention":a&&Zp.test(a)?"deferred":a&&ef.test(a)?"busy":t?"active":o?"busy":r?"deferred":n?"armed":"ready"}function vl(e){return e==="armed"}function wl(e){return e!=="busy"&&e!=="unavailable"}function xl(e){return e==="ready"||e==="armed"}function yl(e,t){return e==="ready"&&t===!0?"scheduled":e}var tf=/target (\d+)\s*W export/i,nf=/Stop SOC (\d+)\s*%/i;function kl(e,t){if(e!==null&&Number.isFinite(e))return e;let n=t?tf.exec(t):null;return n?Number(n[1]):null}function Sl(e,t){if(e!==null&&Number.isFinite(e))return e;let n=t?nf.exec(t):null;return n?Number(n[1]):null}var of=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,rf=/DEFERRED/i,af=/^(RESTORING|STARTING|ACTIVATION VERIFY)/i;function Zn(e){let{active:t,armed:n,operationInProgress:o,statusText:r}=e;return t===null||n===null||o===null?"unavailable":r&&of.test(r)?"recovery_attention":r&&rf.test(r)?"deferred":r&&af.test(r)?"busy":t?"active":o?"busy":n?"armed":"ready"}function El(e){return e==="armed"}function Al(e){return e!=="busy"&&e!=="unavailable"}function Rl(e){return e==="ready"||e==="armed"}function pe(e){if(e==null||e==="unknown"||e==="unavailable"||e==="")return null;let t=Number(e);return Number.isFinite(t)?t:null}function fe(e){return e==null||e==="unknown"||e==="unavailable"||e===""?null:e==="on"}function U(e,t){if(t)return e[t]?.state}function sn(e,t){if(typeof e=="number"&&Number.isFinite(e))return e;if(typeof e=="string"){let n=pe(e);if(n!==null)return n}return t}function ln(e,t){return{active:fe(U(t,e.active)),armed:fe(U(t,e.write_enable)),operationInProgress:fe(U(t,e.operation_in_progress)),statusText:U(t,e.status)}}function Cr(e,t){return{active:fe(U(t,e.active)),armed:fe(U(t,e.write_enable)),operationInProgress:fe(U(t,e.operation_in_progress)),snapshotValid:fe(U(t,e.snapshot_valid)),statusText:U(t,e.status)}}function sf(e,t,n){return e==="free_power"?t.free_power?Zn(ln(t.free_power,n)):null:t.dump_to_grid?Qn(Cr(t.dump_to_grid,n)):null}function Ml(e,t,n){return sf(e==="free_power"?"dump":"free_power",t,n)}function Cl(e,t){if(!e||!e.active&&!e.snapshot_valid&&!e.operation_in_progress)return null;let n=o=>o?fe(U(t,o)):!1;return{active:n(e.active),snapshotValid:n(e.snapshot_valid),operationInProgress:n(e.operation_in_progress)}}var Tl=(e,t)=>fe(U(e,t)),lf={[["STOP","SOC","UNREADABLE"].join("_")]:To.unreadable,[["STOP","SOC","BELOW","RESERVE"].join("_")]:To.belowReserve},cf=e=>Sa[e]??lf[e]??wn;function Nl(e,t){let n=[],o=a=>{n.includes(a)||n.push(a)};if(!e)return{reasons:n};let r=(a,i,s,l)=>{if(!a)return;let c=Tl(t,a);c===null?o(l):c!==i&&o(s)};if(r(e.telemetry_online,!0,he.telemetryOff,he.telemetryUnreadable),r(e.configuration_online,!0,he.configurationOff,he.configurationUnreadable),r(e.time_trusted,!0,he.timeOff,he.timeUnreadable),r(e.rtc_correction,!1,he.rtcRunning,he.rtcUnreadable),r(e.manual_write,!1,he.manualWriteRunning,he.manualWriteUnreadable),e.start_gate){let a=Tl(t,e.start_gate);if(a===null)o(xn);else if(a===!1){let i=t[e.start_gate]?.attributes?.blocked_by,l=(Array.isArray(i)?i.map(String):typeof i=="string"?i.split(/[,;]/):[]).map(c=>c.trim().toUpperCase()).filter(Boolean).map(cf);l.length===0&&o(he.gateClosed);for(let c of l)o(c)}}return{reasons:n}}var eo=e=>e!==null&&(e.active===!0||e.snapshotValid===!0||e.operationInProgress===!0),Ol=e=>e!==null&&!eo(e)&&(e.active===null||e.snapshotValid===null||e.operationInProgress===null);var i_=Object.freeze(Object.keys(yn)),uf={free_power:"FREE_POWER",dump:"DUMP"};function df(e){if(typeof e!="string")return null;let t=e.trim().split(";"),n={};for(let r of t){let a=r.indexOf("=");if(a<=0)return null;n[r.slice(0,a).trim()]=r.slice(a+1).trim()}if(!n.feat||!n.res||n.rc===void 0)return null;let o=r=>r!==void 0&&/^\d+$/.test(r)?Number(r):null;return{seq:o(n.seq),feat:n.feat,res:n.res,rc:n.rc,up:o(n.up)}}function pf(e){return typeof e=="string"&&Object.prototype.hasOwnProperty.call(yn,e)?yn[e]:Co}var ff={phase:"none",code:null,text:null,source:null},hf=3e4;function gf(e){if(typeof e!="string")return null;let t=/^REFUSED ([A-Z][A-Z0-9_]*)\b/.exec(e.trim());return t?t[1]:null}var to=class{constructor(t,n){G(this,"before",null);G(this,"kind");G(this,"scriptText");this.kind=t,this.scriptText=n}begin(t,n,o){this.before={ack:t??null,script:n??null,atMs:o}}reset(){this.before=null}get pending(){return this.before!==null}result(t,n,o){let r=this.before;if(r===null)return ff;let a=t??null,i=n??null;if(i!==null&&i!==r.script){let s=gf(i);if(s!==null)return{phase:"refused",code:s,text:this.scriptText?.(s)??Co,source:"script"}}if(a!==null&&a!==r.ack){let s=df(a);if(s!==null&&s.feat===uf[this.kind]){if(s.res==="REFUSED")return{phase:"refused",code:s.rc,text:pf(s.rc),source:"dongle"};if(s.res==="ACCEPTED")return{phase:"accepted",code:null,text:null,source:"dongle"}}}return o-r.atMs>hf?{phase:"no_answer",code:null,text:null,source:null}:{phase:"waiting",code:null,text:null,source:null}}};var no=15e3,Nr=class{constructor(t=no){G(this,"ttlMs");G(this,"map",new Map);this.ttlMs=t}set(t,n,o){typeof n=="number"&&Number.isFinite(n)&&this.map.set(t,{value:n,atMs:o})}get(t,n){let o=this.map.get(t);if(o!==void 0){if(n-o.atMs>this.ttlMs){this.map.delete(t);return}return o.value}}value(t,n,o){let r=this.get(t,o);return r!==void 0?r:n}reconcile(t,n,o){let r=this.get(t,o);return r!==void 0&&pe(n)===r?(this.map.delete(t),!0):!1}reconcileAll(t,n){for(let o of Object.keys(t))this.reconcile(o,t[o],n)}get size(){return this.map.size}clear(){this.map.clear()}};function Il(e=no){return new Nr(e)}var mf=new Set(["active","busy","recovery_attention","deferred"]);function bf(e){return e!==null&&mf.has(e)}function Pl(e,t){return(e==="ready"||e==="armed")&&bf(t)}function Or(e,t){return e&&!t}function Dl(e,t){switch(t){case"busy":return`${e} is restoring inverter state.`;case"recovery_attention":case"deferred":return`${e} requires recovery before this can be used.`;default:return`${e} currently owns inverter control.`}}var _f=/RECOVERY BLOCKED|inverter writes? (?:are |is )?locked|deliberate recovery required/i,vf=/START FAILED|ACTIVATION (?:VERIFY|WRITE) FAILED/i,wf=/OPERATOR DECISION REQUIRED/i,xf=/press End Free Power|retry(?:ing)? restore/i,yf=/\bRECOVERY REQUIRED\b/i,kf=/snapshot retained/i,Sf=/RESTORE BLOCKED/i;function $l(e){let t=e.statusText??"",n=e.snapshotValid;return _f.test(t)?{actionable:!1,actionLabel:null,secondary:!1,explanation:"Deliberate recovery is required - this will not clear on its own."}:vf.test(t)&&n===!1?{actionable:!1,actionLabel:null,secondary:!1,explanation:"No saved snapshot is held - there is nothing to restore."}:wf.test(t)&&xf.test(t)&&n===!0?{actionable:!0,actionLabel:"Retry End & Restore",secondary:!1,explanation:null}:yf.test(t)&&n===!0?{actionable:!0,actionLabel:"Restore Saved Settings",secondary:!1,explanation:null}:kf.test(t)&&n===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!0,explanation:null}:Sf.test(t)?n===!0?{actionable:!0,actionLabel:"Attempt Restore",secondary:!0,explanation:"Operator decision required - live inverter state matches neither the saved snapshot nor Free Power's intended state. Restoring is not guaranteed to resolve the mismatch."}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Operator decision required, and no confirmed snapshot is held to restore - review the inverter's live state directly."}:n===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!1,explanation:null}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Unable to confirm a saved snapshot is held - review the firmware status directly before acting."}}var Ef=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function Ll(e){if(!e)return null;let t=Ef.exec(e.trim());if(!t)return null;let[,n,o,r,a,i,s]=t,l=new Date(Number(n),Number(o)-1,Number(r),Number(a),Number(i),Number(s));return Number.isNaN(l.getTime())?null:l}function Ir(e,t){let n=e-t;if(n<=0)return null;let o=Math.floor(n/1e3),r=Math.floor(o/3600),a=Math.floor(o%3600/60),i=o%60;return r>0?`${r}h ${a}m`:a>0?`${a}m ${i.toString().padStart(2,"0")}s`:`${i}s`}function Af(e,t){if(!t)return{id:null,status:"unconfigured",state:null,attrs:{}};let n=e[t],o=n?.state,r=n&&n.attributes&&typeof n.attributes=="object"?n.attributes:{};return typeof o!="string"?{id:t,status:"missing",state:null,attrs:r}:o===""?{id:t,status:"empty",state:null,attrs:r}:o==="unavailable"?{id:t,status:"unavailable",state:null,attrs:r}:o==="unknown"?{id:t,status:"unknown",state:null,attrs:r}:{id:t,status:"ok",state:o,attrs:r}}function Rf(e,t){let n=Af(e,t);return n.status==="ok"?n.state:null}function Wl(e,t){let n=Rf(e,t);return n===null?null:n.split(/[,;]/).map(o=>o.trim()).filter(o=>o!==""&&o.toUpperCase()!=="NONE")}var Tf=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/,Mf=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],Cf=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function pt(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;try{let n=new Intl.DateTimeFormat("en-GB",{timeZone:t,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"}),o={};for(let d of n.formatToParts(new Date(e)))d.type!=="literal"&&(o[d.type]=Number(d.value));let{year:r,month:a,day:i,hour:s,minute:l,second:c}=o;return[r,a,i,s,l,c].some(d=>d===void 0||!Number.isFinite(d))?null:{y:r,mo:a,d:i,h:s,mi:l,s:c}}catch{return null}}var oo=e=>Date.UTC(e.y,e.mo-1,e.d,e.h,e.mi,e.s);function Pr(e,t){if(typeof e!="string")return null;if(!t){let p=Ll(e);return p===null?null:p.getTime()}let n=Tf.exec(e.trim());if(!n)return null;let o={y:Number(n[1]),mo:Number(n[2]),d:Number(n[3]),h:Number(n[4]),mi:Number(n[5]),s:Number(n[6])};if(o.mo<1||o.mo>12||o.d<1||o.d>31||o.h>23||o.mi>59||o.s>59)return null;let r=oo(o);if(!Number.isFinite(r))return null;let a=pt(r-12*36e5,t),i=pt(r+12*36e5,t);if(a===null||i===null)return null;let s=oo(a)-(r-12*36e5),l=oo(i)-(r+12*36e5),c=p=>{let h=pt(p,t);return h!==null&&oo(h)===r},d=[r-s,r-l].filter(c);return d.length?Math.min(...d):r-s}var Ct=e=>String(e).padStart(2,"0");function Fl(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;if(!t){let o=new Date(e);return`${Ct(o.getHours())}:${Ct(o.getMinutes())}`}let n=pt(e,t);return n===null?null:`${Ct(n.h)}:${Ct(n.mi)}`}function Ul(e,t){if(typeof e!="number"||!Number.isFinite(e))return null;let n;if(t)n=pt(e,t);else{let r=new Date(e);n={y:r.getFullYear(),mo:r.getMonth()+1,d:r.getDate(),h:r.getHours(),mi:r.getMinutes(),s:0}}return n===null?null:`${Mf[new Date(Date.UTC(n.y,n.mo-1,n.d)).getUTCDay()]} ${n.d} ${Cf[n.mo-1]} ${Ct(n.h)}:${Ct(n.mi)}`}function Gl(e,t){if(t)return Wl(e,t)}function Vl(e,t){if(!t)return{status:"unconfigured",by:[]};let n=e[t]?.state;if(typeof n!="string"||n===""||n==="unknown"||n==="unavailable")return{status:"unreadable",by:[]};if(n==="clear")return{status:"clear",by:[]};let o=e[t]?.attributes?.held_by,r=(Array.isArray(o)?o.map(String):String(o??"").split(/[,;]/)).map(i=>i.trim().toLowerCase()).filter(Boolean),a=[...new Set(r.map(i=>ka[i]??Ro))];return{status:"held",by:a.length?a:[Ro]}}function Nf(e){if(typeof e!="string")return{kind:"none",words:null};let t=e.trim();return t===""||t==="unknown"||t==="unavailable"?{kind:"none",words:null}:/STOP SOC REACHED/i.test(t)?{kind:"normal",words:Gt.stopLevel}:/DURATION EXPIRED/i.test(t)?{kind:"normal",words:Gt.time}:/manual End/i.test(t)?{kind:"normal",words:Gt.you}:/TELEMETRY LOST|CONFIG READBACK STALE|CONFIG DRIFT|POWER RUNAWAY|NET GRID EXPORT|ESP RESTARTED|WRITE LOCK STUCK|failing closed/i.test(t)?{kind:"safety",words:Gt.safety}:{kind:"unknown",words:null}}var Hl=["RECOVERY_LATCH","SKIP_TONIGHT","HOLD_BATTERY","PREPARE_POWER_CUT","PROFILE_NOT_VALID","SUPERVISION_NOT_STABLE","DEADMAN_SUSPECT","CT_UNTRUSTED","OTHER_LEASE"];function Of(e){if(e===void 0)return[];if(e===null)return[xn];let t=e.map(r=>r.toUpperCase()).filter(r=>!xa.includes(r)),n=Hl.filter(r=>t.includes(r)).map(r=>wa[r]),o=t.some(r=>!Hl.includes(r))?[wn]:[];return[...n,...o]}function If(e){return!e||e.status==="unconfigured"||e.status==="clear"?[]:e.status==="unreadable"?[ya]:e.by}function Pf(e,t,n,o){return e==="unavailable"?"unknown":e==="recovery_attention"?"needs_you":e==="active"?"running":e==="busy"||e==="deferred"||t==="interlocked"||n?"held":t==="scheduled"?"planned":e==="ready"&&o==="safety"?"stopped":"idle"}function je(e,t,n,o){let r=(e.entityId?t[e.entityId]?.attributes:void 0)??{},a=pe(U(t,e.entityId)),i=sn(r.min,e.fallbackMin),s=e.maxOverride??sn(r.max,e.fallbackMax),l=sn(r.step,e.fallbackStep);return{key:e.key,entityId:e.entityId??null,value:n?n.value(e.key,a,o):a,entityValue:a,min:i,max:s,step:l,disabled:e.disabled||!e.entityId||t[e.entityId]===void 0}}var ye=e=>String(e).padStart(2,"0");function Df(e){let t=/^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?$/.exec((e??"").trim());return t?`${t[1]}T${t[2]}:${t[3]}`:""}function Bl(e){let t=/^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec((e??"").trim());if(!t)return null;let n=Number(t[2]),o=Number(t[3]),r=t[4]===void 0?0:Number(t[4]);return n>23||o>59||r>59?null:`${t[1]} ${ye(n)}:${ye(o)}:${ye(r)}`}function $f(e,t){if(!t){let o=new Date(e);return`${o.getFullYear()}-${ye(o.getMonth()+1)}-${ye(o.getDate())}T${ye(o.getHours())}:${ye(o.getMinutes())}`}let n=pt(e,t);return n===null?"":`${n.y}-${ye(n.mo)}-${ye(n.d)}T${ye(n.h)}:${ye(n.mi)}`}function Lf(e,t,n,o,r,a){if(!t)return{configured:!1,armedRaw:null,banner:!1,locked:!1,startMs:null,startText:null,startsIn:null,powerW:null,durationMin:null,stopSoc:null,fields:[],lastResult:void 0,rejected:!1,blocked:!1,helpersAvailable:!1,canArm:!1,datetimeLocal:"",minDatetimeLocal:""};let i=fe(U(n,t.armed)),s=Ar({armed:i})==="armed",l=rl(i),c=U(n,t.start),d=Pr(c,a),p=U(n,t.last_result),h=n[t.power],g=e==="dump"?t:void 0,w;if(e==="free_power"){let D=n[t.status]?.attributes?.effective_power_limit_w,A=typeof D=="number"?D:pe(typeof D=="string"?D:void 0);w=ul(sn(h?.attributes?.max,8e3),A)}let S=[je({key:"schedule_power",entityId:t.power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,maxOverride:w,disabled:l},n,o,r)];g&&S.push(je({key:"schedule_stop_soc",entityId:g.stop_soc,fallbackMin:10,fallbackMax:90,fallbackStep:1,disabled:l},n,o,r)),S.push(je({key:"schedule_duration",entityId:t.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:l},n,o,r));let v=e==="dump"?!!h&&!!n[t.duration]&&!!(g&&n[g.stop_soc])&&i!==null:!0,b=d!==null&&d>r;return{configured:!0,armedRaw:i,banner:s,locked:l,startMs:d,startText:Ul(d,a),startsIn:d!==null?Ir(d,r):null,powerW:pe(U(n,t.power)),durationMin:pe(U(n,t.duration)),stopSoc:g?pe(U(n,g.stop_soc)):null,fields:S,lastResult:p,rejected:nl(p)||e==="dump"&&!!p&&/^FAILED/i.test(p.trim()),blocked:ol(p),helpersAvailable:v,canArm:v&&!l&&b,datetimeLocal:Df(c),minDatetimeLocal:$f(r,a)}}function zl(e,t,n,o,r,a,i={}){let s=i.timeZone,l=e==="dump"?t:void 0,c=e==="free_power"?t:void 0,d=n??l?.schedule,p=l?Qn(Cr(l,o)):Zn(ln(c,o)),h=Lf(e,d,o,i.staged,a,s),g=p;d&&(g=l?yl(p,h.armedRaw):al(p,Ar({armed:h.armedRaw})));let w=e==="free_power"?Ao.dump:Ao.free_power,S=Pl(p,r),v=p==="ready"||p==="armed",b=i.gentle??null,D=v&&(eo(b)||Ol(b)),A=S||D,I=S?Dl(w,r):D?eo(b)?Mo.gentle:Mo.gentleUnreadable:null,T=A?"interlocked":g,_=[];if(v&&!A)for(let te of[...Of(i.startInhibit),...l?If(i.planHold):[],...i.gates?.reasons??[]])_.includes(te)||_.push(te);let y=_.length>0,P=l?qn("dump",{dump_to_grid:l})!==null:!0,W=l?vl(p):El(p),M=l?xl(p):Rl(p),J=l?wl(p):Al(p),Q=i.startBlock??null,ke=Or(W,A)&&!y&&P&&Q===null,oe=Or(M,A)&&(p==="armed"||!y&&P),Se=p==="active"&&J,$e=A?I:y?_[0]:P?Q:"the guarded start is not set up",B=v&&!A&&!y&&P&&Q===null,ie=U(o,t.ends_at),$=Pr(ie,s),F=$!==null?Ir($,a):null,se=[];c?(se.push(je({key:"power",entityId:c.max_charge_power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,disabled:A},o,i.staged,a)),se.push(je({key:"duration",entityId:c.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:A},o,i.staged,a))):l&&(se.push(je({key:"power",entityId:l.export_power,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,disabled:A},o,i.staged,a)),se.push(je({key:"stop_soc",entityId:l.stop_soc,fallbackMin:10,fallbackMax:90,fallbackStep:1,disabled:A},o,i.staged,a)),se.push(je({key:"duration",entityId:l.duration,fallbackMin:1,fallbackMax:240,fallbackStep:1,disabled:A},o,i.staged,a)));let le=l?U(o,l.last_end_reason):void 0,Ye=i.lastEnd??le,Le=Nf(Ye),O=U(o,t.status),z=fe(U(o,t.snapshot_valid)),K=Pf(p,T,y,Le.kind),V=null,We=null;if(p==="recovery_attention"){V=$l({statusText:O,snapshotValid:z});let te=V.explanation?nt(V.explanation):null;We=te!==null&&ot(te).length===0?te:null}return{kind:e,visual:p,display:T,state:K,copyKey:`${e}:${K}`,armed:p==="armed",interlocked:A,interlockText:I,holdReasons:_,startOffWhy:$e,canStart:ke,startable:B,canArm:oe,canEnd:Se,statusText:O,snapshotValid:z,endsAtText:ie,endsAtMs:$,countdown:F,endsClock:Fl($,s),fields:se,schedule:h,latchedPowerW:l?kl(pe(U(o,l.active_export_power)),O):null,latchedStopSoc:l?Sl(pe(U(o,l.active_stop_soc)),O):null,batterySoc:l?pe(U(o,l.battery_soc)):null,lastEnd:{text:Ye??void 0,kind:Le.kind,words:Le.words},failureLine:We,recovery:V}}var ro=class{constructor(t){G(this,"kind");G(this,"confirm");G(this,"armConfirm");G(this,"staged");G(this,"attempt");G(this,"mode","now");G(this,"dropped",0);G(this,"init");G(this,"scheduleHoldNow",null);G(this,"pendingStart",null);this.init=t,this.kind=t.kind,this.confirm=Mr(void 0,t.scheduler),this.confirm.onChange=()=>t.host.requestUpdate(),this.armConfirm=Mr(void 0,t.scheduler),this.armConfirm.onChange=()=>t.host.requestUpdate(),this.staged=Il(),this.attempt=new to(t.kind,t.scriptRefusal)}dispose(){this.confirm.dispose(),this.armConfirm.dispose()}send(t){return t===null?!1:Jn(t,this.init.config())?(this.init.host.call(t.domain,t.service,{...t.data}),!0):(this.dropped+=1,!1)}reads(t){let n=this.init.extra?.();return{ack:U(t,n?.request_ack)??null,script:U(t,this.init.scriptResultId?.())??null}}vm(){let t=this.init.config(),n=this.kind==="dump"?t.dump_to_grid:t.free_power;if(!n)return null;let o=this.init.host.states(),r=this.init.host.now(),a=this.init.extra?.();this.reconcile(o,r);let i={timeZone:this.init.host.timeZone?.(),staged:this.staged,gentle:Cl(a?.gentle,o),startInhibit:Gl(o,a?.start_inhibit),planHold:this.kind==="dump"?Vl(o,a?.plan_export_hold):void 0,gates:Nl(a?.gates,o)},s=zl(this.kind,n,this.kind==="free_power"?t.schedule:void 0,o,Ml(this.kind,t,o),r,{...i,...this.init.options?.(o,r)});return this.confirm.observe(s.visual),this.scheduleHoldNow=this.scheduleHoldFor(s,o,r),this.armConfirm.observe(this.armSignature(s,this.scheduleHoldNow)),this.attempt.pending&&s.visual!=="ready"&&s.visual!=="armed"&&this.attempt.reset(),s}scheduleHoldFor(t,n,o){let r=t.schedule;return!r.configured||!r.canArm?null:r.startMs===null||r.powerW===null||r.durationMin===null||this.kind==="dump"&&r.stopSoc===null?ne.scheduleValueUnreadable:r.fields.some(a=>a.value!==a.entityValue)||this.startSaving(n,o)?ne.scheduleChangeSaving:this.init.scheduleBlock?.(n,o)??null}startSaving(t,n){let o=this.pendingStart;if(o===null)return!1;let r=this.init.config(),a=this.kind==="dump"?r.dump_to_grid?.schedule:r.schedule,i=a?U(t,a.start):void 0;return n-o.atMs>no||i!==void 0&&Wf(i,o.stamp)?(this.pendingStart=null,!1):!0}armSignature(t,n){let o=t.schedule;return JSON.stringify([t.kind,t.state,t.display,o.configured,o.armedRaw,o.locked,o.canArm,o.startMs,o.powerW,o.durationMin,o.stopSoc,o.fields.map(r=>[r.key,r.value,r.entityValue]),n])}reconcile(t,n){let o=this.init.config(),r=l=>l?t[l]?.state:void 0,a=o.free_power,i=o.dump_to_grid,s=this.kind==="dump"?i?.schedule:o.schedule;this.kind==="free_power"?this.staged.reconcileAll({power:r(a?.max_charge_power),duration:r(a?.duration)},n):this.staged.reconcileAll({power:r(i?.export_power),stop_soc:r(i?.stop_soc),duration:r(i?.duration)},n),s&&this.staged.reconcileAll({schedule_power:r(s.power),schedule_duration:r(s.duration),schedule_stop_soc:r(s.stop_soc)},n)}io(){let t=this.init.host,n=()=>this.init.config(),o=t.states(),{ack:r,script:a}=this.reads(o),i=this;return{mode:this.mode,confirming:this.confirm.confirming,armScheduleConfirming:this.armConfirm.confirming,scheduleHold:this.scheduleHoldNow,attempt:this.attempt.result(r,a,t.now()),setMode(s){i.mode=s,i.confirm.reset(),i.armConfirm.reset(),t.requestUpdate()},arm(){let s=i.vm(),l=i.kind==="dump"?n().dump_to_grid:n().free_power;!s||!l||!s.canArm||(i.attempt.reset(),i.send(dl(l.write_enable,s.armed)))},start(){let s=i.vm();if(!s||!s.canStart)return;let l=i.reads(t.states());i.attempt.begin(l.ack,l.script,t.now()),i.send(qn(i.kind,n())),t.requestUpdate()},tapEnd(){let s=i.vm();!s||!s.canEnd||(i.confirm.press()==="confirmed"&&i.send(fl(i.kind,n())),t.requestUpdate())},preview(s,l){Number.isFinite(l)&&(i.staged.set(s,l,t.now()),t.requestUpdate())},commit(s,l){if(!Number.isFinite(l))return;let c=n(),d=c.free_power,p=c.dump_to_grid,h=i.kind==="dump"?p?.schedule:c.schedule,g=null;s==="power"?g=Yn((i.kind==="dump"?p?.export_power:d?.max_charge_power)??"",l):s==="duration"?g=Yn((i.kind==="dump"?p?.duration:d?.duration)??"",l):s==="stop_soc"?g=i.kind==="dump"?Yn(p?.stop_soc??"",l):null:s==="schedule_power"?g=h?Xn(h.power,l):null:s==="schedule_duration"?g=h?Xn(h.duration,l):null:s==="schedule_stop_soc"&&(g=i.kind==="dump"&&p?.schedule?Xn(p.schedule.stop_soc,l):null),g!==null&&(i.staged.set(s,l,t.now()),i.send(g),t.requestUpdate())},setScheduleStart(s){let l=Bl(s),c=n(),d=i.kind==="dump"?c.dump_to_grid?.schedule:c.schedule;l===null||!d||(i.send(ml(d.start,l))&&(i.pendingStart={stamp:l,atMs:t.now()}),t.requestUpdate())},armSchedule(){let s=i.vm(),l=n(),c=i.kind==="dump"?l.dump_to_grid?.schedule:l.schedule;if(!s||!c||!s.schedule.canArm||i.scheduleHoldNow!==null){i.armConfirm.reset();return}i.armConfirm.press()==="confirmed"&&i.send(hl(c.armed)),t.requestUpdate()},cancelSchedule(){i.armConfirm.reset();let s=n(),l=i.kind==="dump"?s.dump_to_grid?.schedule:s.schedule;l&&i.send(gl(l.cancel))}}}};function Wf(e,t){let n=r=>{let a=/^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/.exec(r.trim());return a?`${a[1]} ${a[2]}:${a[3]}:${a[4]??"00"}`:null},o=n(e);return o!==null&&o===n(t)}var Kl=e=>re(kn.plannedHeadline,{when:e.schedule.startText,kw:be(e.schedule.powerW),dur:Ve(e.schedule.durationMin)});function jl(e,t){if(e.state==="running")return f`<div class="ecco-panel-stack" data-panel="free-power" data-state="running">${Pa(e,t)}</div>`;if(e.state==="needs_you"||e.state==="unknown")return f`<div class="ecco-panel-stack" data-panel="free-power" data-state=${e.state}></div>`;if(e.state==="held")return f`
      <div class="ecco-panel-stack" data-panel="free-power" data-state="held">
        ${Ia(e)} ${Do(e,t,Kl)} ${Po(t)}
        ${e.armed?$o(e,t,{arm:Y.armFreePower}):m}
      </div>
    `;let n=e.schedule.configured,o=n&&t.mode==="later",[r,a]=e.fields,i=f`
    <div class="ecco-panel-stack" data-panel="now">
      ${r?Rn({field:r,label:Y.maxChargePower,format:be,tag:Y.setByYou,io:t}):m}
      ${a?Io(a,Y.duration,Ve,t):m}
      ${$o(e,t,{arm:Y.armFreePower})}
    </div>
  `,s={schedule_power:Y.scheduledPower,schedule_duration:Y.scheduledDuration},l=e.schedule.fields.map(c=>c.key==="schedule_duration"?Io(c,s[c.key]??Y.duration,Ve,t):Rn({field:c,label:s[c.key]??"",format:be,tag:Y.setByYou,io:t}));return f`
    <div class="ecco-panel-stack" data-panel="free-power" data-state=${e.state}>
      ${Do(e,t,Kl)} ${Po(t)}
      ${n?Oa(t):m}
      ${o?Da(e,t,{blurb:Ce.scheduleFreePower,fields:l}):i}
      <p class="ecco-panel-note">${Ce.settingsSaved}</p>
    </div>
  `}var Yl=e=>e.config,Nt=e=>{let t=Yl(e);return{...t.free_power?{free_power:t.free_power}:{},...t.schedule?{schedule:t.schedule}:{}}},Ff=["planned","running","held","needs_you","stopped","unknown"],Uf=["needs_you","unknown"],ql=e=>e.state==="held"&&(e.visual==="busy"||e.visual==="deferred"),Dr=e=>e.state==="held"&&!ql(e)&&e.schedule.banner===!0;function Hf(e){return e.state==="held"?ql(e)||Dr(e):e.state!=="idle"}function Gf(e,t,n){let o=u.master,r=be(n),a=t===!0;return e.state==="unknown"?t===null?{headline:o.fpUnknownIfOn,detail:[o.fpUnknownIfOn1,o.fpUnreadableOn2]}:a?{headline:E.fpOnUnreadable(r),detail:[o.fpUnreadableOn1,o.fpUnreadableOn2]}:null:e.state!=="held"?null:e.visual==="deferred"?a?{headline:E.fpStillOnDeferred(r),detail:[o.fpDeferredOn]}:{headline:o.fpEnding,detail:[o.fpDeferredOff]}:e.visual==="busy"?a?{headline:E.fpOnBusy(r),detail:[o.fpBusyOn]}:{headline:o.fpStarting,detail:[]}:Dr(e)?{headline:E.fpArmedHeld(e.schedule.startText,Vt(e).reason),detail:[]}:null}var ao=class{constructor(){this.ctl=null;this.last=null;this.cfgRef=null;this.host={requestUpdate:()=>{}}}bind(t){this.host=t}dispose(){this.ctl?.dispose(),this.ctl=null}controller(t){return this.last=t,this.ctl&&this.cfgRef===t.config?this.ctl:(this.ctl?.dispose(),this.cfgRef=t.config,this.ctl=new ro({kind:"free_power",config:()=>this.last?Nt(this.last):{},extra:()=>{let n=this.last?Yl(this.last).sources:void 0;return{...n?.start_inhibit?{start_inhibit:n.start_inhibit}:{},...n?.request_ack?{request_ack:n.request_ack}:{},...n?.gentle?{gentle:n.gentle}:{},...n?.gates?{gates:n.gates}:{}}},host:{states:()=>this.last?.states??{},call:(n,o,r)=>{this.last?.send({domain:n,service:o,data:r})},now:()=>this.last?.nowMs??Date.now(),requestUpdate:()=>this.host.requestUpdate(),timeZone:()=>this.last?.tz}}),this.ctl)}render(t){if(!Nt(t).free_power)return m;let n=this.controller(t),o=n.vm();return o===null?m:Uf.includes(o.state)?m:jl(o,n.io())}status(t){let n=Nt(t).free_power;if(!n)return null;let o=this.controller(t).vm();if(o===null)return null;let r=t.measuredW??null,a=Ca(o,{measuredW:r,timeZone:t.tz}),i=ln(n,t.states).active,l=i===!0&&(o.state==="held"||o.state==="unknown"),c=Gf(o,i,r),d=c&&c.detail.length>0?c.detail:a.detail;return{state:o.state,headline:c?.headline??a.headline,detail:d,engaged:Hf(o),stillOn:l,armedHold:Dr(o)}}isCall(t){return this.last?Jn(t,Nt(this.last)):!1}startability(t){if(!Nt(t).free_power)return null;let n=this.controller(t).vm();return n===null?{ready:!1,why:null}:{ready:n.startable,why:n.startable?null:n.startOffWhy??n.holdReasons[0]??null}}wantsOpen(t){if(!Nt(t).free_power)return!1;let n=this.controller(t).vm();return n!==null&&(Ff.includes(n.state)||n.schedule.banner===!0)}};an.defaultSlot=()=>new ao;export{an as EccoChargingCard};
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
