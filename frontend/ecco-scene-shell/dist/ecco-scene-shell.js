var Ua=Object.defineProperty;var Ga=(e,n)=>{for(var t in n)Ua(e,t,{get:n[t],enumerable:!0})};var Ye=globalThis,Ze=Ye.ShadowRoot&&(Ye.ShadyCSS===void 0||Ye.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,Rt=Symbol(),At=new WeakMap,Xe=class{constructor(n,t,o){if(this._$cssResult$=!0,o!==Rt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=n,this.t=t}get styleSheet(){let n=this.o,t=this.t;if(Ze&&n===void 0){let o=t!==void 0&&t.length===1;o&&(n=At.get(t)),n===void 0&&((this.o=n=new CSSStyleSheet).replaceSync(this.cssText),o&&At.set(t,n))}return n}toString(){return this.cssText}},se=e=>new Xe(typeof e=="string"?e:e+"",void 0,Rt);var Ct=(e,n)=>{if(Ze)e.adoptedStyleSheets=n.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of n){let o=document.createElement("style"),r=Ye.litNonce;r!==void 0&&o.setAttribute("nonce",r),o.textContent=t.cssText,e.appendChild(o)}},Fn=Ze?e=>e:e=>e instanceof CSSStyleSheet?(n=>{let t="";for(let o of n.cssRules)t+=o.cssText;return se(t)})(e):e;var{is:Ha,defineProperty:Ka,getOwnPropertyDescriptor:za,getOwnPropertyNames:Ba,getOwnPropertySymbols:Va,getPrototypeOf:ja}=Object,qe=globalThis,Tt=qe.trustedTypes,Ya=Tt?Tt.emptyScript:"",Xa=qe.reactiveElementPolyfillSupport,Ce=(e,n)=>e,Un={toAttribute(e,n){switch(n){case Boolean:e=e?Ya:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,n){let t=e;switch(n){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},Ot=(e,n)=>!Ha(e,n),Nt={attribute:!0,type:String,converter:Un,reflect:!1,useDefault:!1,hasChanged:Ot};Symbol.metadata??=Symbol("metadata"),qe.litPropertyMetadata??=new WeakMap;var Z=class extends HTMLElement{static addInitializer(n){this._$Ei(),(this.l??=[]).push(n)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(n,t=Nt){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(n)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(n,t),!t.noAccessor){let o=Symbol(),r=this.getPropertyDescriptor(n,o,t);r!==void 0&&Ka(this.prototype,n,r)}}static getPropertyDescriptor(n,t,o){let{get:r,set:a}=za(this.prototype,n)??{get(){return this[t]},set(i){this[t]=i}};return{get:r,set(i){let s=r?.call(this);a?.call(this,i),this.requestUpdate(n,s,o)},configurable:!0,enumerable:!0}}static getPropertyOptions(n){return this.elementProperties.get(n)??Nt}static _$Ei(){if(this.hasOwnProperty(Ce("elementProperties")))return;let n=ja(this);n.finalize(),n.l!==void 0&&(this.l=[...n.l]),this.elementProperties=new Map(n.elementProperties)}static finalize(){if(this.hasOwnProperty(Ce("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Ce("properties"))){let t=this.properties,o=[...Ba(t),...Va(t)];for(let r of o)this.createProperty(r,t[r])}let n=this[Symbol.metadata];if(n!==null){let t=litPropertyMetadata.get(n);if(t!==void 0)for(let[o,r]of t)this.elementProperties.set(o,r)}this._$Eh=new Map;for(let[t,o]of this.elementProperties){let r=this._$Eu(t,o);r!==void 0&&this._$Eh.set(r,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(n){let t=[];if(Array.isArray(n)){let o=new Set(n.flat(1/0).reverse());for(let r of o)t.unshift(Fn(r))}else n!==void 0&&t.push(Fn(n));return t}static _$Eu(n,t){let o=t.attribute;return o===!1?void 0:typeof o=="string"?o:typeof n=="string"?n.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(n=>this.enableUpdating=n),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(n=>n(this))}addController(n){(this._$EO??=new Set).add(n),this.renderRoot!==void 0&&this.isConnected&&n.hostConnected?.()}removeController(n){this._$EO?.delete(n)}_$E_(){let n=new Map,t=this.constructor.elementProperties;for(let o of t.keys())this.hasOwnProperty(o)&&(n.set(o,this[o]),delete this[o]);n.size>0&&(this._$Ep=n)}createRenderRoot(){let n=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Ct(n,this.constructor.elementStyles),n}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(n=>n.hostConnected?.())}enableUpdating(n){}disconnectedCallback(){this._$EO?.forEach(n=>n.hostDisconnected?.())}attributeChangedCallback(n,t,o){this._$AK(n,o)}_$ET(n,t){let o=this.constructor.elementProperties.get(n),r=this.constructor._$Eu(n,o);if(r!==void 0&&o.reflect===!0){let a=(o.converter?.toAttribute!==void 0?o.converter:Un).toAttribute(t,o.type);this._$Em=n,a==null?this.removeAttribute(r):this.setAttribute(r,a),this._$Em=null}}_$AK(n,t){let o=this.constructor,r=o._$Eh.get(n);if(r!==void 0&&this._$Em!==r){let a=o.getPropertyOptions(r),i=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:Un;this._$Em=r;let s=i.fromAttribute(t,a.type);this[r]=s??this._$Ej?.get(r)??s,this._$Em=null}}requestUpdate(n,t,o,r=!1,a){if(n!==void 0){let i=this.constructor;if(r===!1&&(a=this[n]),o??=i.getPropertyOptions(n),!((o.hasChanged??Ot)(a,t)||o.useDefault&&o.reflect&&a===this._$Ej?.get(n)&&!this.hasAttribute(i._$Eu(n,o))))return;this.C(n,t,o)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(n,t,{useDefault:o,reflect:r,wrapped:a},i){o&&!(this._$Ej??=new Map).has(n)&&(this._$Ej.set(n,i??t??this[n]),a!==!0||i!==void 0)||(this._$AL.has(n)||(this.hasUpdated||o||(t=void 0),this._$AL.set(n,t)),r===!0&&this._$Em!==n&&(this._$Eq??=new Set).add(n))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let n=this.scheduleUpdate();return n!=null&&await n,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,a]of this._$Ep)this[r]=a;this._$Ep=void 0}let o=this.constructor.elementProperties;if(o.size>0)for(let[r,a]of o){let{wrapped:i}=a,s=this[r];i!==!0||this._$AL.has(r)||s===void 0||this.C(r,void 0,a,s)}}let n=!1,t=this._$AL;try{n=this.shouldUpdate(t),n?(this.willUpdate(t),this._$EO?.forEach(o=>o.hostUpdate?.()),this.update(t)):this._$EM()}catch(o){throw n=!1,this._$EM(),o}n&&this._$AE(t)}willUpdate(n){}_$AE(n){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(n)),this.updated(n)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(n){return!0}update(n){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(n){}firstUpdated(n){}};Z.elementStyles=[],Z.shadowRootOptions={mode:"open"},Z[Ce("elementProperties")]=new Map,Z[Ce("finalized")]=new Map,Xa?.({ReactiveElement:Z}),(qe.reactiveElementVersions??=[]).push("2.1.2");var Hn=globalThis,It=e=>e,Je=Hn.trustedTypes,Lt=Je?Je.createPolicy("lit-html",{createHTML:e=>e}):void 0,Kn="$lit$",q=`lit$${Math.random().toFixed(9).slice(2)}$`,zn="?"+q,Za=`<${zn}>`,de=document,Ne=()=>de.createComment(""),Oe=e=>e===null||typeof e!="object"&&typeof e!="function",Bn=Array.isArray,Gt=e=>Bn(e)||typeof e?.[Symbol.iterator]=="function",Gn=`[ 	
\f\r]`,Te=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,$t=/-->/g,Dt=/>/g,ce=RegExp(`>|${Gn}(?:([^\\s"'>=/]+)(${Gn}*=${Gn}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Wt=/'/g,Ft=/"/g,Ht=/^(?:script|style|textarea|title)$/i,Vn=e=>(n,...t)=>({_$litType$:e,strings:n,values:t}),_=Vn(1),fe=Vn(2),Jc=Vn(3),J=Symbol.for("lit-noChange"),y=Symbol.for("lit-nothing"),Ut=new WeakMap,le=de.createTreeWalker(de,129);function Kt(e,n){if(!Bn(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return Lt!==void 0?Lt.createHTML(n):n}var zt=(e,n)=>{let t=e.length-1,o=[],r,a=n===2?"<svg>":n===3?"<math>":"",i=Te;for(let s=0;s<t;s++){let c=e[s],l,u,d=-1,h=0;for(;h<c.length&&(i.lastIndex=h,u=i.exec(c),u!==null);)h=i.lastIndex,i===Te?u[1]==="!--"?i=$t:u[1]!==void 0?i=Dt:u[2]!==void 0?(Ht.test(u[2])&&(r=RegExp("</"+u[2],"g")),i=ce):u[3]!==void 0&&(i=ce):i===ce?u[0]===">"?(i=r??Te,d=-1):u[1]===void 0?d=-2:(d=i.lastIndex-u[2].length,l=u[1],i=u[3]===void 0?ce:u[3]==='"'?Ft:Wt):i===Ft||i===Wt?i=ce:i===$t||i===Dt?i=Te:(i=ce,r=void 0);let p=i===ce&&e[s+1].startsWith("/>")?" ":"";a+=i===Te?c+Za:d>=0?(o.push(l),c.slice(0,d)+Kn+c.slice(d)+q+p):c+q+(d===-2?s:p)}return[Kt(e,a+(e[t]||"<?>")+(n===2?"</svg>":n===3?"</math>":"")),o]},Ie=class e{constructor({strings:n,_$litType$:t},o){let r;this.parts=[];let a=0,i=0,s=n.length-1,c=this.parts,[l,u]=zt(n,t);if(this.el=e.createElement(l,o),le.currentNode=this.el.content,t===2||t===3){let d=this.el.content.firstChild;d.replaceWith(...d.childNodes)}for(;(r=le.nextNode())!==null&&c.length<s;){if(r.nodeType===1){if(r.hasAttributes())for(let d of r.getAttributeNames())if(d.endsWith(Kn)){let h=u[i++],p=r.getAttribute(d).split(q),f=/([.?@])?(.*)/.exec(h);c.push({type:1,index:a,name:f[2],strings:p,ctor:f[1]==="."?en:f[1]==="?"?nn:f[1]==="@"?tn:pe}),r.removeAttribute(d)}else d.startsWith(q)&&(c.push({type:6,index:a}),r.removeAttribute(d));if(Ht.test(r.tagName)){let d=r.textContent.split(q),h=d.length-1;if(h>0){r.textContent=Je?Je.emptyScript:"";for(let p=0;p<h;p++)r.append(d[p],Ne()),le.nextNode(),c.push({type:2,index:++a});r.append(d[h],Ne())}}}else if(r.nodeType===8)if(r.data===zn)c.push({type:2,index:a});else{let d=-1;for(;(d=r.data.indexOf(q,d+1))!==-1;)c.push({type:7,index:a}),d+=q.length-1}a++}}static createElement(n,t){let o=de.createElement("template");return o.innerHTML=n,o}};function ue(e,n,t=e,o){if(n===J)return n;let r=o!==void 0?t._$Co?.[o]:t._$Cl,a=Oe(n)?void 0:n._$litDirective$;return r?.constructor!==a&&(r?._$AO?.(!1),a===void 0?r=void 0:(r=new a(e),r._$AT(e,t,o)),o!==void 0?(t._$Co??=[])[o]=r:t._$Cl=r),r!==void 0&&(n=ue(e,r._$AS(e,n.values),r,o)),n}var Qe=class{constructor(n,t){this._$AV=[],this._$AN=void 0,this._$AD=n,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(n){let{el:{content:t},parts:o}=this._$AD,r=(n?.creationScope??de).importNode(t,!0);le.currentNode=r;let a=le.nextNode(),i=0,s=0,c=o[0];for(;c!==void 0;){if(i===c.index){let l;c.type===2?l=new ye(a,a.nextSibling,this,n):c.type===1?l=new c.ctor(a,c.name,c.strings,this,n):c.type===6&&(l=new on(a,this,n)),this._$AV.push(l),c=o[++s]}i!==c?.index&&(a=le.nextNode(),i++)}return le.currentNode=de,r}p(n){let t=0;for(let o of this._$AV)o!==void 0&&(o.strings!==void 0?(o._$AI(n,o,t),t+=o.strings.length-2):o._$AI(n[t])),t++}},ye=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(n,t,o,r){this.type=2,this._$AH=y,this._$AN=void 0,this._$AA=n,this._$AB=t,this._$AM=o,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let n=this._$AA.parentNode,t=this._$AM;return t!==void 0&&n?.nodeType===11&&(n=t.parentNode),n}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(n,t=this){n=ue(this,n,t),Oe(n)?n===y||n==null||n===""?(this._$AH!==y&&this._$AR(),this._$AH=y):n!==this._$AH&&n!==J&&this._(n):n._$litType$!==void 0?this.$(n):n.nodeType!==void 0?this.T(n):Gt(n)?this.k(n):this._(n)}O(n){return this._$AA.parentNode.insertBefore(n,this._$AB)}T(n){this._$AH!==n&&(this._$AR(),this._$AH=this.O(n))}_(n){this._$AH!==y&&Oe(this._$AH)?this._$AA.nextSibling.data=n:this.T(de.createTextNode(n)),this._$AH=n}$(n){let{values:t,_$litType$:o}=n,r=typeof o=="number"?this._$AC(n):(o.el===void 0&&(o.el=Ie.createElement(Kt(o.h,o.h[0]),this.options)),o);if(this._$AH?._$AD===r)this._$AH.p(t);else{let a=new Qe(r,this),i=a.u(this.options);a.p(t),this.T(i),this._$AH=a}}_$AC(n){let t=Ut.get(n.strings);return t===void 0&&Ut.set(n.strings,t=new Ie(n)),t}k(n){Bn(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,o,r=0;for(let a of n)r===t.length?t.push(o=new e(this.O(Ne()),this.O(Ne()),this,this.options)):o=t[r],o._$AI(a),r++;r<t.length&&(this._$AR(o&&o._$AB.nextSibling,r),t.length=r)}_$AR(n=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);n!==this._$AB;){let o=It(n).nextSibling;It(n).remove(),n=o}}setConnected(n){this._$AM===void 0&&(this._$Cv=n,this._$AP?.(n))}},pe=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(n,t,o,r,a){this.type=1,this._$AH=y,this._$AN=void 0,this.element=n,this.name=t,this._$AM=r,this.options=a,o.length>2||o[0]!==""||o[1]!==""?(this._$AH=Array(o.length-1).fill(new String),this.strings=o):this._$AH=y}_$AI(n,t=this,o,r){let a=this.strings,i=!1;if(a===void 0)n=ue(this,n,t,0),i=!Oe(n)||n!==this._$AH&&n!==J,i&&(this._$AH=n);else{let s=n,c,l;for(n=a[0],c=0;c<a.length-1;c++)l=ue(this,s[o+c],t,c),l===J&&(l=this._$AH[c]),i||=!Oe(l)||l!==this._$AH[c],l===y?n=y:n!==y&&(n+=(l??"")+a[c+1]),this._$AH[c]=l}i&&!r&&this.j(n)}j(n){n===y?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,n??"")}},en=class extends pe{constructor(){super(...arguments),this.type=3}j(n){this.element[this.name]=n===y?void 0:n}},nn=class extends pe{constructor(){super(...arguments),this.type=4}j(n){this.element.toggleAttribute(this.name,!!n&&n!==y)}},tn=class extends pe{constructor(n,t,o,r,a){super(n,t,o,r,a),this.type=5}_$AI(n,t=this){if((n=ue(this,n,t,0)??y)===J)return;let o=this._$AH,r=n===y&&o!==y||n.capture!==o.capture||n.once!==o.once||n.passive!==o.passive,a=n!==y&&(o===y||r);r&&this.element.removeEventListener(this.name,this,o),a&&this.element.addEventListener(this.name,this,n),this._$AH=n}handleEvent(n){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,n):this._$AH.handleEvent(n)}},on=class{constructor(n,t,o){this.element=n,this.type=6,this._$AN=void 0,this._$AM=t,this.options=o}get _$AU(){return this._$AM._$AU}_$AI(n){ue(this,n)}},Bt={M:Kn,P:q,A:zn,C:1,L:zt,R:Qe,D:Gt,V:ue,I:ye,H:pe,N:nn,U:tn,B:en,F:on},qa=Hn.litHtmlPolyfillSupport;qa?.(Ie,ye),(Hn.litHtmlVersions??=[]).push("3.3.3");var Vt=(e,n,t)=>{let o=t?.renderBefore??n,r=o._$litPart$;if(r===void 0){let a=t?.renderBefore??null;o._$litPart$=r=new ye(n.insertBefore(Ne(),a),a,void 0,t??{})}return r._$AI(e),r};var jn=globalThis,ne=class extends Z{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let n=super.createRenderRoot();return this.renderOptions.renderBefore??=n.firstChild,n}update(n){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(n),this._$Do=Vt(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return J}};ne._$litElement$=!0,ne.finalized=!0,jn.litElementHydrateSupport?.({LitElement:ne});var Ja=jn.litElementPolyfillSupport;Ja?.({LitElement:ne});(jn.litElementVersions??=[]).push("4.2.2");var jt=`/*
 * ECCO design tokens - v0.2 SPEC (UI specifier, 14 Dec 2026). Plain CSS, no build step, ASCII only.
 * v0.2 = v0.1 plus section 5 at the foot of this file (scene and dock tokens, the measured glass values, feature-button and
 * wall-density tokens). Nothing in sections 1 to 4 changed value, so every v0.1 contrast result still holds. Where v0.2 and
 * UI_SPEC.md disagree, UI_SPEC.md wins; where UI_SPEC.md and a contrast result disagree, the contrast result wins.
 *
 * SCENE SURFACES ARE NIGHT ONLY (owner decision D-UI-1, UI_SPEC section 2.4): a card or shell with surface "scene" or "dock"
 * never sets data-ecco-theme="light", whatever Home Assistant is set to, exactly as the Real House card ignores the HA theme.
 * Flat surfaces (surface "flat": Settings, System Health, Geek, standalone use) follow hass.themes.darkMode as before.
 *
 * What this file is: every colour, size, radius, shadow, type and motion value the new ECCO cards use, derived from the
 * owner's Real House card (custom:ecco-flow-3d-card) and its 2D sibling. components.css only ever reads these tokens.
 *
 * Where it goes: concatenate it in front of components.css and put the result in the card's shadow DOM, either as the
 * first rule block of \`static styles = css\\\`...\\\`\` (Lit) or in the STYLE string of a plain card. It works in a normal
 * document too (the styleguide does exactly that): \`:host\` matches a card host, \`:root\` matches a page.
 *
 * Theme: dark ("Night") is the default and the identity. Light ("Day") is selected with an ATTRIBUTE, never with the
 * Home Assistant theme variables: a card that paints its own surface must also set its own text colour (the 14 Dec
 * Energy Actions light render shows what happens otherwise: navy panel, dark theme text, unreadable).
 *   host.setAttribute('data-ecco-theme', hass.themes && hass.themes.darkMode === false ? 'light' : 'dark');
 * A nested element with its own data-ecco-theme re-themes its subtree (a dark "ink" panel inside a light dashboard).
 *
 * Naming: --ecco-<token>. Three optional INHERITED knobs exist for a theme or card-mod to set; everything else is fixed
 * on purpose (identity and contrast are tested, see DESIGN_SYSTEM.md section 12):
 *   --ecco-theme-font          font-family override
 *   --ecco-theme-accent        interactive accent colour (default ECCO blue)
 *   --ecco-theme-radius-card   outer card radius (default 24px)
 * Safety colours (alert, warn, ok) are deliberately NOT knobs.
 *
 * Browser baseline (already the baseline of the shipped cards): color-mix(), container queries, :focus-visible.
 * No nesting, no :has(), no light-dark(), no relative colour syntax, no @layer, so older WebViews on a wall tablet
 * are not asked for more than the shipped cards already ask.
 */

/* ==========================================================================
   1. Theme-independent tokens (scale, shape, type, motion)
   ========================================================================== */
:host,
:root {
  /* spacing: 4 px grid */
  --ecco-s-1: 4px;
  --ecco-s-2: 8px;
  --ecco-s-3: 12px;
  --ecco-s-4: 16px;
  --ecco-s-5: 20px;
  --ecco-s-6: 24px;
  --ecco-s-8: 32px;
  --ecco-s-10: 40px;
  --ecco-s-12: 48px;

  /* radii (Real House: card 24, scene/panel 20, sub-panel 16, tile 14, metric 11) */
  --ecco-r-card: var(--ecco-theme-radius-card, 24px);
  --ecco-r-panel: 20px;
  --ecco-r-sub: 16px;
  --ecco-r-tile: 14px;
  --ecco-r-field: 12px;
  --ecco-r-bar: 6px;
  --ecco-r-chip: 999px;

  /* touch and icon sizes */
  --ecco-tap: 44px;
  --ecco-tap-lg: 56px;
  --ecco-icon: 22px;
  --ecco-icon-sm: 16px;
  --ecco-icon-lg: 28px;
  --ecco-badge: 36px;
  --ecco-stroke: 1.9;

  /* type */
  --ecco-font: var(--ecco-theme-font, var(--ha-font-family-body, var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif)));
  --ecco-font-mono: ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, "Liberation Mono", monospace;
  --ecco-fs-eyebrow: 11px; /* uppercase, tracked, weight 700+ only */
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

  /* motion */
  --ecco-dur-fast: 160ms;
  --ecco-dur: 280ms;
  --ecco-dur-slow: 600ms;
  --ecco-dur-fade: 900ms;
  --ecco-breathe: 4.5s; /* the Real House link/border breath period */
  --ecco-ease: cubic-bezier(0.2, 0.7, 0.2, 1);
  --ecco-ease-inout: cubic-bezier(0.45, 0, 0.25, 1);

  /* shared constants */
  --ecco-glass-blur: 6px;
}

/* ==========================================================================
   2. Dark theme: "Night" (default; the Real House identity)
   ========================================================================== */
/* @theme-dark */
:host,
:root,
[data-ecco-theme="dark"] {
  color-scheme: dark;

  /* page / card gradient stops (Real House: radial from the top left) */
  --ecco-bg-top: #14213a;
  --ecco-bg-mid: #0a1220;
  --ecco-bg-low: #0d1626;

  /* glass: translucent white over the page, so every surface inherits the navy depth */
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

  /* text */
  --ecco-text: #e9eefb;
  --ecco-text-2: #9aa7c2;
  --ecco-text-3: #6b7894; /* decorative or disabled only, never essential information */
  --ecco-on-solid: #07101d;
  --ecco-focus: #7fe3ff;

  /* elevation */
  --ecco-shadow-card: 0 18px 50px rgba(0, 0, 0, 0.45);
  --ecco-shadow-raised: 0 8px 24px rgba(0, 0, 0, 0.35);
  --ecco-shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.55);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.06);

  /* mix strengths used by the derived tokens below */
  --ecco-tint: 22%;
  --ecco-tint-soft: 14%;
  --ecco-line-mix: 45%;
  --ecco-glow-mix: 42%;

  /* energy accents: base = strokes, fills, glows, rings; ink = text on a surface (>= 4.5:1) */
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

  /* interactive accent and status tones */
  --ecco-accent: var(--ecco-theme-accent, #5aa9ff);
  --ecco-accent-ink: #8cc2ff;
  --ecco-accent-2: #7a6bff; /* second stop of the primary gradient (Power Flow "Today" pill) */
  --ecco-ok: #35e08a;
  --ecco-ok-ink: #62eaa6;
  --ecco-info: var(--ecco-theme-accent, #5aa9ff);
  --ecco-info-ink: #8cc2ff;
  --ecco-warn: #f5b942;
  --ecco-warn-ink: #ffcf70;
  --ecco-alert: #ff6b6b;
  --ecco-alert-ink: #ff9a9a;
  --ecco-alert-solid: #ff5c6c; /* the emergency button fill (matches the shipped status strip) */
  --ecco-neutral: #8e9bb7;
  --ecco-neutral-ink: #aab6cf;

  /* data states (same values and meaning as the mode shell PALETTE, already tested there) */
  --ecco-state-live: #6fdca0;
  --ecco-state-stale: #f2bd5c;
  --ecco-state-unavailable: #ff9d94;
  --ecco-state-unknown: #b4bfce;
  --ecco-state-simulated: #c9b0ff;
  --ecco-state-unverified: #f2bd5c;
}
/* @end */

/* ==========================================================================
   3. Light theme: "Day"
   ========================================================================== */
/* @theme-light */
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
/* @end */

/* ==========================================================================
   4. Derived tokens (soft tint, line, glow) and the default local accent.
   Declared on the same scopes as the theme blocks so that a nested theme island
   recomputes them from ITS OWN base colours (a derived token declared only on
   the host would be inherited stale into an island).
   ========================================================================== */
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

  /* primary button and active-segment gradient (accent to violet) */
  --ecco-gradient-accent: linear-gradient(135deg, var(--ecco-accent), var(--ecco-accent-2));

  /* page and card background: the Real House radial, top-left light */
  --ecco-page: radial-gradient(120% 90% at 20% 0%, var(--ecco-bg-top) 0%, var(--ecco-bg-mid) 48%, var(--ecco-bg-low) 100%);

  /* default local accent: components read --ecco-a*, a modifier class (.ecco-a-solar, .ecco-t-warn ...) re-points them */
  --ecco-a: var(--ecco-accent);
  --ecco-a-ink: var(--ecco-accent-ink);
  --ecco-a-soft: var(--ecco-accent-soft);
  --ecco-a-line: var(--ecco-accent-line);
  --ecco-a-glow: var(--ecco-accent-glow);
}

/* ==========================================================================
   5. v0.2 additions: scene, glass dock, feature buttons, wall density
   Measured basis (UI_SPEC 2.3, spec/tools/contrast_dock.py and contrast_dock2.py, five Real House plates, the brightest
   veiled backdrop is the winter-snow plate at the stage foot, 99.5th percentile rgb 96,101,115):
     - v0.1 / concept C dock (fill 0.74 and 0.68, accent tint 20 %, text-2 #9aa7c2): secondary text only 3.4 to 4.1 : 1 (FAILS 4.5),
       alert-ink 4.0 : 1; primary text #e9eefb passes (7.0 to 8.4 : 1). On an UNVEILED plate it falls to 2.2 to 3.0 : 1.
     - v0.2 dock (fill 0.92 and 0.90, accent tint 8 %, lamp leak 8 %, secondary text --ecco-dock-text-2 #b4c0d8):
       secondary text 6.98 : 1, primary 11.0 : 1, every ink >= 6.3 : 1 at the worst corner (tint stacked on the lightest backdrop).
     - opaque fallback --ecco-dock-solid #0f1830: secondary 7.33 : 1, primary 11.55 : 1.
   Rule: a dock overlaps the scene ONLY inside the veiled lip zone (UI_SPEC 3.1), never over the bare plate.
   ========================================================================== */
:host,
:root,
[data-ecco-theme] {
  /* scene constants (the plate's own colours: light leaks and scrims only, never text) */
  --ecco-scene-lamp: 255, 178, 86;
  --ecco-scene-shadow: 5, 10, 22;
  --ecco-scene-bg: #050a14;
  --ecco-lip: 52px;            /* how far a dock overlaps the foot of the stage on mid and narrow layouts (44px on phone) */
  --ecco-lip-narrow: 44px;
  --ecco-blur-dock: 16px;
  --ecco-blur-chrome: 46px;    /* shell only: the blurred plate copy behind the card chrome; replaced by a pre-blurred 200 px crop when perf is low */
  --ecco-wall-k: 1;            /* density multiplier; the scene shell sets 1.25 at a card width of 1600 px or more */
  --ecco-feature-fill: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
}

/* dark values (the only values a scene or dock surface ever uses) */
:host,
:root,
[data-ecco-theme="dark"] {
  --ecco-dock-fill-1: rgba(20, 30, 58, 0.92);
  --ecco-dock-fill-2: rgba(9, 14, 27, 0.90);
  --ecco-dock-solid: #0f1830;                      /* opaque fallback: no backdrop-filter, perf low, wall tablet */
  --ecco-dock-tint: 8%;                            /* accent corner light; at most 8 % so secondary text keeps >= 6.9 : 1 */
  --ecco-dock-leak: 8%;                            /* garden-lamp light leak along the foot of a dock */
  --ecco-dock-border: rgba(255, 255, 255, 0.14);
  --ecco-dock-text-2: #b4c0d8;                     /* secondary text ON a dock or on the scene chrome; --ecco-text-2 is not used there */
  --ecco-pin-fill: rgba(9, 14, 26, 0.84);          /* = --ecco-glass: the Real House pill plate */
  --ecco-chip-glass: rgba(9, 14, 26, 0.74);        /* title chip, shelf */
  --ecco-strip-fill-1: rgba(26, 38, 70, 0.80);     /* status strip, calm to working */
  --ecco-strip-fill-2: rgba(9, 14, 27, 0.78);
}

/* light values: flat surfaces only. A dock never renders in the light theme, but a flat card that borrows the dock look gets these. */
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

/* Perf switch (UI_SPEC 2.5): set data-ecco-perf="low" on the card host. The shell sets it from config (perf: low) or automatically
   when matchMedia("(prefers-reduced-transparency: reduce)") matches, deviceMemory <= 2 or hardwareConcurrency <= 4.
   Effects are in components.css and scene.css: no backdrop-filter, solid docks, no 46 px blur layer, packets become static dashes. */
`,Yt=`/*
 * ECCO component classes - v0.2 SPEC (UI specifier, 14 Dec 2026; v0.1 by U2 the same day). Plain CSS, no build step, ASCII only.
 * v0.2 = v0.1 with three defect fixes in place (ring caption floor 11 px, an unavailable button is never drawn as a bright
 * primary, section 16) and sections 21 to 31 appended at the foot (docks, strip, metric, gauge, window rail, meter, nav tile,
 * protections row, master card, strategy, chart parts, feature buttons, perf-low and opaque fallbacks). Class names of v0.1 are
 * unchanged. The scene shell's own classes (stage, plate, pins, routes) are in scene.css, which only ecco-scene-shell loads.
 * Needs tokens.css in front of it. Every value here is a token (var(--ecco-*)); there are no raw colours except the
 * mask and shadow black/white that tokens.css cannot express.
 *
 * Conventions
 *   - Prefix \`ecco-\`, BEM-ish: .ecco-block, .ecco-block__part, .ecco-block--variant. No element selectors outside a
 *     class (no bare \`h3\`, \`p\`), so a card's own markup is never restyled by accident.
 *   - Colour is a LOCAL ACCENT: put .ecco-a-solar / .ecco-a-gentle ... (energy) or .ecco-t-ok / .ecco-t-warn ...
 *     (status tone) on any ancestor and every component inside recolours itself through --ecco-a, --ecco-a-ink,
 *     --ecco-a-soft, --ecco-a-line, --ecco-a-glow. Text on a surface uses the -ink value, strokes and fills use the base.
 *   - Container queries (never viewport media queries): the card is the container. Breakpoints used here, on the card's
 *     own width: 520 (hero and emergency go two-column, banner actions stay inline), 620 (3 tile columns), 1000
 *     (4 tile columns). 420 (phone) and 760 (scene beside side panel) are layout guidance for card code.
 *   - Interactive things are at least 44 px high AND wide (--ecco-tap); the emergency button is 56 px.
 *   - Motion is CSS only and every loop stops under prefers-reduced-motion and under data-ecco-motion="off".
 *
 * Sections: 1 base, 2 accents and tones, 3 type, 4 layout, 5 icons, 6 surfaces, 7 tiles, 8 hero, 9 ring, 10 progress,
 * 11 pill chip tag, 12 honest values, 13 timeline and steps, 14 confidence, 15 banner and emergency, 16 controls,
 * 17 details and rows, 18 flow, 19 split bar and skeleton, 19b geek density, 20 motion.
 */

/* ==========================================================================
   1. Base
   ========================================================================== */
.ecco-scope {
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

/* The self-painted card: put it on the <ha-card> (outer rules beat ha-card's own :host rules). */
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

/* ==========================================================================
   2. Local accents (energy) and tones (status)
   ========================================================================== */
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

/* ==========================================================================
   3. Type
   ========================================================================== */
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

/* ==========================================================================
   4. Layout
   ========================================================================== */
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

/* ==========================================================================
   5. Icons (inline SVG, 24 x 24 viewBox, stroke only)
   ========================================================================== */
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

/* ==========================================================================
   6. Surfaces
   ========================================================================== */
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

/* ==========================================================================
   7. Metric tiles
   ========================================================================== */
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
/* Energy-total tile: a 2 px accent bar at the left edge (the Real House "Today" tiles). */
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
/* A tile that does something: a real <button> or <a>, 44 px minimum. */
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

/* ==========================================================================
   8. Hero card: the one big thing a card is about
   ========================================================================== */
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
/* The active breath: a border that rises and falls on the Real House 4.5 s period. */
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

/* ==========================================================================
   9. Progress ring (SVG circle with pathLength="100": stroke-dasharray is in percent)
   Markup:  <div class="ecco-ring" style="--ecco-p:57;--ecco-pred:84">
              <svg viewBox="0 0 48 48" aria-hidden="true"><circle class="ecco-ring__track" cx="24" cy="24" r="21" pathLength="100"/>
              <circle class="ecco-ring__pred" .../><circle class="ecco-ring__fill" .../></svg>
              <div class="ecco-ring__label"><span class="ecco-ring__value">57%</span><span class="ecco-ring__cap">SOC</span></div></div>
   ========================================================================== */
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
/* Predicted arc: from the current value to the predicted value, hatched by low opacity and no round cap. */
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
  font-size: max(11px, calc(var(--ecco-ring-size, 72px) * 0.09)); /* v0.2: floor 11 px (v0.1 had 10 px, below the type floor) */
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

/* ==========================================================================
   10. Linear progress with target tick and predicted marker
   Markup: <div class="ecco-progress" style="--ecco-v:57;--ecco-pred:84;" role="progressbar" ...>
             <div class="ecco-progress__bar"><div class="ecco-progress__pred"></div><div class="ecco-progress__fill"></div></div>
             <span class="ecco-marker ecco-marker--target" style="--ecco-at:80"><span class="ecco-marker__label">Target 80%</span></span>
             <span class="ecco-marker ecco-marker--pred" style="--ecco-at:84"><span class="ecco-marker__label">Predicted 84%</span></span></div>
   ========================================================================== */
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
/* target: a tick through the bar, label above */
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
/* predicted: a diamond on the bar, label below */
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

/* ==========================================================================
   11. Status pill, chip, tag
   ========================================================================== */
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
/* A chip that acts is a button: 44 px high, whole chip tappable. */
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

/* ==========================================================================
   12. Honest values: a number says what kind of number it is
   Markup: <span class="ecco-value" data-state="estimate"><span class="ecco-value__n">3.8</span><span class="ecco-unit">kWh</span></span>
           <span class="ecco-tag">estimate</span>
   known (no attribute) | estimate | stale | unknown | unavailable | simulated
   ========================================================================== */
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

/* ==========================================================================
   13. Timeline (24 h lanes) and step list
   Markup: <div class="ecco-timeline ecco-timeline--now" style="--ecco-now:62"> <div class="ecco-timeline__axis"> ticks </div>
             <div class="ecco-timeline__lanes"> <div class="ecco-timeline__lane"><div class="ecco-timeline__label">Gentle</div>
               <div class="ecco-timeline__track"><span class="ecco-timeline__seg ecco-a-gentle" style="--ecco-from:2;--ecco-to:23"></span></div></div>
             ... <span class="ecco-timeline__now"></span></div></div>
   ========================================================================== */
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
/* planned (not yet happened) is hatched and dashed, done is solid */
.ecco-timeline__seg--planned {
  border-style: dashed;
  background: repeating-linear-gradient(135deg, var(--ecco-a-soft) 0 5px, transparent 5px 10px);
  box-shadow: none;
}
/* "now": a short tick through every track plus a pill on the axis. It never crosses a lane label. */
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

/* ==========================================================================
   14. Confidence meter (five rising bars plus a word; the word is the information, the bars are the glance)
   Markup: <span class="ecco-conf" data-n="4" role="meter" aria-valuemin="0" aria-valuemax="5" aria-valuenow="4"
                 aria-valuetext="High confidence"><span class="ecco-conf__bars"><i></i><i></i><i></i><i></i><i></i></span>
           <span class="ecco-conf__label">High</span></span>      data-n="0": not rated
   ========================================================================== */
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

/* ==========================================================================
   15. Banner (safety information) and the emergency region
   Three intensities, independent of tone:  --calm (fine: one quiet line)  --note (worth reading)  --loud (act now)
   Roles: calm and note use role="status"; loud uses role="alert". The banner never hides, never auto-dismisses.
   ========================================================================== */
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
/* calm: everything is fine. Quiet, thin, no glow, no animation, still readable. */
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
/* note: something worth reading; tinted, no glow */
.ecco-banner--note {
  border-left-width: 4px;
  border-left-color: var(--ecco-a);
}
/* loud: act now. Thick border, solid icon, glow, larger type; the shape differs from calm as well as the colour. */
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
/* The emergency region: its own box, its own label, never beside an END or RESTORE control. */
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

/* ==========================================================================
   16. Controls: button, segmented control, switch, slider
   ========================================================================== */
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
/* v0.2: an unavailable control is never a bright primary (concept A drew a saturated disabled Start). It becomes a quiet outlined tile
   with its reason written next to it (the card writes the reason; this rule only removes the "press me" look). */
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
  /* extends the hit area to 44 x 44 */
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

/* ==========================================================================
   17. Details (collapsible) and key/value rows
   ========================================================================== */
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

/* ==========================================================================
   18. Flow: dashed packets on a dim wire, the 2D / Real House idiom
   Straight wire (stretches to any width, fixed 26 px high):
     <div class="ecco-flowline ecco-a-solar" data-dir="fwd">
       <svg class="ecco-flow" viewBox="0 0 100 4" preserveAspectRatio="none" aria-hidden="true">
         <path class="ecco-flow__base" d="M0 2H100" vector-effect="non-scaling-stroke"/>
         <path class="ecco-flow__packets" d="M0 2H100" vector-effect="non-scaling-stroke" style="--ecco-flow-dur:1.2s;--ecco-dash-on:7"/></svg>
       <svg class="ecco-flowline__arrow" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1l7 5-7 5z"/></svg></div>
   Routed wires (real diagrams) use the same two classes on their own geometry.
   Idle: add ecco-flowline--idle. Reverse: data-dir="rev" (packets run backwards, arrow moves to the left end).
   ========================================================================== */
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
  /* period 15; packet length 4 (trickle) to 9 (heavy), the same range as the 2D flow card's motion model */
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
/* A static arrowhead shows direction when motion is off (hidden otherwise). */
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

/* ==========================================================================
   19. Split bar (energy shares) and skeleton
   ========================================================================== */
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

/* ==========================================================================
   19b. Geek presentation: the same components, tighter, with source and age shown.
   Set data-ecco-mode="geek" on the card host (or on any element inside the shadow DOM). Production is the default.
   Geek never changes a safety banner, an emergency region or a tap target: only density and the mono face.
   ========================================================================== */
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

/* ==========================================================================
   20. Motion
   ========================================================================== */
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
/* Number transition for NON-safety integers: set --ecco-n on .ecco-count and the figure rolls. Safety values never roll.
   NOTE: an @property rule is ignored inside a shadow root. In a card, register the property once at module load:
   CSS.registerProperty({ name: '--ecco-n', syntax: '<integer>', inherits: false, initialValue: '0' });
   The rule below only takes effect in a document stylesheet (the styleguide). */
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

/* Reduced motion: loops stop, the static direction arrow appears, colour changes stay (they carry meaning). */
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
/* The same switch as an attribute, for tests, screenshots and an owner "reduce motion" option:
   data-ecco-motion="off" on the card host or on any ancestor element inside the shadow DOM. */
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

/* ==========================================================================
   21. Dock (v0.2): heavy glass panel that overlaps the scene by a lip. Night only (surface scene or dock).
   Inside a dock --ecco-text-2 is re-pointed to --ecco-dock-text-2, so every v0.1 label, caption and sub-line is glass-safe
   (6.98 : 1 at the worst measured corner, tokens.css section 5). Markup:
     <section class="ecco-dock ecco-a-gentle ecco-dock--live"><header class="ecco-dock__head">...</header> ... </section>
   ========================================================================== */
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
  /* accent corner light: at most --ecco-dock-tint (8 %) so text in the corner keeps its contrast */
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
  background: radial-gradient(110% 80% at 0% 0%, color-mix(in srgb, var(--ecco-a) var(--ecco-dock-tint), transparent) 0%, transparent 62%);
}
.ecco-dock::after {
  /* garden-lamp light leak along the foot */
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

/* ==========================================================================
   22. Status strip family (v0.2). One strip per view, always the first block. Six states, all drawn from the same markup:
   all clear (ecco-t-ok, calm), working (ecco-a-gentle|free|dump or ecco-t-info), note (ecco-t-warn), needs a look (ecco-t-warn),
   stopped latched (ecco-t-alert, loud), stopped unconfirmed (ecco-t-alert, loud, F4 unconfirmed).
   Markup: <div class="ecco-strip ecco-t-ok ecco-strip--calm" role="status">
             <span class="ecco-orb">icon</span><div class="ecco-strip__body"> level, title, text, chips </div>
             <div class="ecco-emergency"> label, button.ecco-btn--emergency, why </div></div>
   The strip is a flat card (own surface, follows the theme). data-surface="scene" gives the glass variant.
   The emergency region is its own bordered box in column 3 (full width under the text on a phone) and is never beside END or RESTORE.
   ========================================================================== */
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
  /* the 8 px edge: shape, not only colour */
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

/* ==========================================================================
   23. Metric (v0.2): the Gentle figures. A kind label is plain small text in the label row (Measured, Reported, Setting, Estimate,
   Forecast), not a boxed badge; estimates carry a tilde and a dotted underline on the number (.ecco-value[data-state="estimate"]);
   "Not available" is set at numeral size. Large variant: three of these carry the Gentle dock at 1440 (power, finish, target).
   Markup: <div class="ecco-metric ecco-metric--lg"><div class="ecco-metric__top"><span class="ecco-metric__label">Actual power</span>
           <span class="ecco-kind">Measured</span></div><div class="ecco-metric__value">3.0<span class="ecco-unit">kW</span></div>
           <div class="ecco-metric__sub">into the battery</div></div>
   ========================================================================== */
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
  /* "Not available" is set at figure size (but never wider than the tile) and says why in the sub-line */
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

/* ==========================================================================
   24. Gauge (v0.2, graft from concept A): the 270 degree tick gauge, tinted by the local accent (violet for Gentle), full-screen
   Gentle variant. The SVG is drawn by gaugeSvg() in the Gentle card (UI_SPEC 3.3): one 270 degree arc path with pathLength="100"
   for track, fill and predicted arc (dotted, hatched means projected), 51 ticks (a major tick every 10 points), a target flag.
   ========================================================================== */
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
/* ring extras (v0.2): tick at the target and a dotted predicted arc, for the compact ring on Home and the docked ring on the scene */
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

/* ==========================================================================
   25. Window rail (v0.2, graft from concept A): tonight's charging window on a time axis with hour ticks.
   Custom properties (percent of the axis): --a open, --b close, --n now, --p predicted finish, --d finish-by. Solid done, hatched
   projected, dashed outline = the window, diamond = expected finish (always an estimate), flag = finish-by (the deadline, a setting).
   The compact rail (Home) has no ticks; the full rail (Gentle screen) has .ecco-win__ticks. Edge labels (.ecco-win__edge, the open and
   close times) are children of .ecco-win__track; the marker labels are children of their .ecco-win__mk.
   ========================================================================== */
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

/* ==========================================================================
   26. Meter (v0.2, graft from concept A): house import against the 11 kW ceiling, with the red limit post.
   --ecco-v is the import as percent of 11 kW; the post sits at 100 %. Never animated. Hidden when the import figure is not trusted.
   ========================================================================== */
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

/* ==========================================================================
   27. Protections row (v0.2): the single home of the four protections (UI_SPEC 5.4). Four items, each an icon badge and one
   sentence; in a row at 1000 px or more, two by two at 640, a column below. Never inside a closed details element.
   ========================================================================== */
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

/* ==========================================================================
   28. Navigation tile (v0.2, graft from concept B): the four tiles at the foot of Home (Charge and export, Intelligence,
   Power flow, System health). A real <a> or <button> (44 px or more), icon badge, title, one live line, chevron.
   ========================================================================== */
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

/* ==========================================================================
   29. Master card (v0.2): Charging and Exporting. A compact head (state pill, one headline, one sub-line, a 44 px expander) that opens
   by itself when something is armed, running or has failed (attention rule, UI_SPEC 4.4). Body: fields, chips, held banner, time bar.
   ========================================================================== */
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
/* read-only mark on a slider track (graft from concept B): the planning reserve on the Dump stop-level slider */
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

/* ==========================================================================
   30. Strategy parts (v0.2): date eyebrow, headline, confidence row, advice-only bar, why list, lanes, energy tiles.
   Lanes reuse section 13 (.ecco-timeline) with a taller track and an in-lane empty note.
   ========================================================================== */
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

/* ==========================================================================
   31. Chart parts (v0.2): period selector (six periods, three by two on a phone), prev and next, live legend chips (toggle and value),
   tooltip, SVG box. The plan overlays (Gentle window band, hatched rest of the charge, 80 % diamond, solar forecast ghost) are drawn
   in the SVG with these classes and exist only on Today. Series colours are the energy tokens; SOC is a dashed text-colour line.
   ========================================================================== */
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
/* plan overlays in the chart SVG (Today only): decoration from existing sources, never stored history */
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

/* ==========================================================================
   32. Feature buttons (v0.2): Start now and Arm are tinted by their feature, not the one blue-violet primary (mint for Free Power,
   orange for Dump to Grid, violet for Gentle). Put .ecco-a-free | .ecco-a-dump | .ecco-a-gentle on the ancestor. A disabled one is
   the quiet outlined tile of section 16 (unavailable), never a bright fill.
   ========================================================================== */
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

/* ==========================================================================
   33. Wall density, perf low, no backdrop-filter (v0.2)
   Wall: the shell sets --ecco-wall-k to 1.25 at 1600 px of card width; key figures grow by that factor, labels never drop below 14 px
   on a wall (the shell sets data-ecco-density="wall"). Perf low (data-ecco-perf="low" on the host, set from config, from
   prefers-reduced-transparency, or from a weak device): docks are opaque, no blur layers, packets are static dashes.
   ========================================================================== */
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
/* v0.2 loops follow the same two guards as v0.1 (prefers-reduced-motion, data-ecco-motion="off") */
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
`,Xt=`/*
 * ECCO scene shell stylesheet - v0.2 SPEC (UI specifier, 14 Dec 2026). Plain CSS, ASCII only. Loaded ONLY by ecco-scene-shell
 * (frontend/ecco-scene-shell), after tokens.css and components.css. Child cards (charging, exporting, strategy, chart) never load it.
 * Ported from concept C "Real House native" (concepts/c-real-house-native/src/concept.css, class prefix rh-) with these changes:
 *   - prefix ecco-, container queries instead of the concept's width classes (rh-wide, rh-mid, rh-narrow);
 *   - docks come from components.css section 21 (heavy glass, measured contrast); this file only places them;
 *   - the stopped state is a data attribute on the shell (data-stopped) that rim-lights the scene;
 *   - perf low and prefers-reduced-transparency drop the 46 px blur layer and every backdrop-filter;
 *   - routes and pins read tokens only; the two scene constants are tokens (--ecco-scene-lamp, --ecco-scene-shadow);
 *   - a designed public fallback (data-scene="vector": inline SVG drawn by the shell, UI_SPEC 3.1.4) in place of the plain gradient.
 *
 * Layout (UI_SPEC 3.1 and 6.1 R5), by the SHELL's own width (container name "shell"):
 *   wide   >= 1000 px  scene left, dock column right (440 px; 520 px from 1600 px), docks stack in the column
 *   mid    640 to 999  scene full width, docks below in two columns, the first dock overlaps the scene by the lip
 *   narrow < 640       scene crop 176 to 340 px high, one column, docks overlap by the lip
 * Breakpoints are fixed numbers because container queries cannot read custom properties.
 */

:host {
  display: block;
}
.ecco-shell {
  container-type: inline-size;
  container-name: shell;
  position: relative;
  isolation: isolate;
  box-sizing: border-box;
  overflow: hidden;
  padding: 16px;
  border-radius: var(--ecco-r-card);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-page);
  box-shadow: var(--ecco-shadow-card);
  display: flex;
  flex-direction: column;
  gap: 14px;
  color: var(--ecco-text);
  font-family: var(--ecco-font);
}
/* the scene bleeds into the card chrome: a blurred, darkened copy of the plate behind everything, fading out downwards.
   --ecco-plate-url is set inline by the shell (a signed media URL, or the 200 px pre-blurred canvas data URL when perf is low). */
.ecco-shell::before {
  content: "";
  position: absolute;
  inset: -40px -40px auto -40px;
  height: 70%;
  z-index: -1;
  background-image: var(--ecco-plate-url, none);
  background-size: cover;
  background-position: 50% 30%;
  filter: blur(var(--ecco-blur-chrome)) saturate(1.4) brightness(0.5);
  opacity: 0.8;
  -webkit-mask-image: linear-gradient(180deg, #000 0%, #000 45%, transparent 100%);
  mask-image: linear-gradient(180deg, #000 0%, #000 45%, transparent 100%);
}
.ecco-shell::after {
  content: "";
  position: absolute;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  background: linear-gradient(180deg, rgba(var(--ecco-scene-shadow), 0.15) 0%, rgba(var(--ecco-scene-shadow), 0) 40%);
}
:host([data-ecco-perf="low"]) .ecco-shell::before,
[data-ecco-perf="low"] .ecco-shell::before {
  filter: none;
  opacity: 0.55;
  height: 46%;
  inset: 0 0 auto 0;
}

/* ---------- layout ---------- */
.ecco-shell__grid {
  display: grid;
  gap: 14px;
  grid-template-columns: minmax(0, 1fr);
  min-width: 0;
}
.ecco-shell__docks {
  display: grid;
  gap: 12px;
  align-content: start;
  min-width: 0;
}
.ecco-shell__rows {
  display: grid;
  gap: 14px;
  min-width: 0;
}
@container shell (max-width: 639px) {
  .ecco-shell {
    padding: 8px;
    gap: 10px;
    border-radius: 22px;
  }
}
@container shell (min-width: 640px) {
  .ecco-shell {
    padding: 12px;
  }
  .ecco-shell__docks--two {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@container shell (min-width: 1000px) {
  .ecco-shell {
    padding: 16px;
  }
  .ecco-shell__grid--side {
    grid-template-columns: minmax(0, 1fr) 440px;
    align-items: stretch;
  }
  .ecco-shell__grid--side > .ecco-scene {
    height: auto;
    min-height: var(--sh);
  }
  .ecco-shell__grid--side .ecco-lip {
    margin-top: 0;
  }
}
@container shell (min-width: 1600px) {
  .ecco-shell__grid--side {
    grid-template-columns: minmax(0, 1fr) 520px;
  }
}

/* ---------- the stage: the plate (or the vector fallback) cropped to a height, with grading veils ---------- */
.ecco-scene {
  position: relative;
  overflow: hidden;
  height: var(--sh, 340px);
  border-radius: var(--ecco-r-panel);
  background: linear-gradient(180deg, #0b1d44 0%, #13294f 38%, #0f2a22 70%, #0a1d17 100%);
  box-shadow: inset 0 0 0 1px var(--ecco-border), 0 10px 30px -14px rgba(0, 0, 0, 0.7);
  container-type: inline-size;
}
.ecco-scene__plate {
  position: absolute;
  left: var(--pl, 0px);
  top: var(--pt, 0px);
  width: var(--pw, 100%);
  aspect-ratio: 1448 / 1086;
}
.ecco-scene__plate > img,
.ecco-scene__plate > .ecco-scene__vector {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}
.ecco-scene__plate > img {
  filter: saturate(1.06) contrast(1.03);
}
.ecco-scene__plate > svg.ecco-scene__routes {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.ecco-scene__veil {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 2;
}
.ecco-scene__veil--top { background: linear-gradient(180deg, rgba(var(--ecco-scene-shadow), 0.55) 0%, rgba(var(--ecco-scene-shadow), 0) 30%); }
.ecco-scene__veil--bottom { background: linear-gradient(0deg, rgba(var(--ecco-scene-shadow), 0.82) 0%, rgba(var(--ecco-scene-shadow), 0) 40%); }
.ecco-scene__veil--spot { background: radial-gradient(70% 80% at var(--sx, 22%) var(--sy, 70%), rgba(var(--ecco-scene-shadow), 0) 0%, rgba(var(--ecco-scene-shadow), 0.22) 55%, rgba(var(--ecco-scene-shadow), 0.58) 100%); }
.ecco-scene__veil--dim { background: rgba(var(--ecco-scene-shadow), 0.5); }
/* the stopped state: the whole scene takes an alert rim light, the ring greys (the card does that), the routes go dead */
.ecco-scene__veil--alert {
  background: radial-gradient(90% 90% at 50% 50%, rgba(0, 0, 0, 0) 40%, color-mix(in srgb, var(--ecco-alert) 30%, transparent) 100%);
  box-shadow: inset 0 0 0 2px var(--ecco-alert-line);
}
.ecco-scene > .ecco-scene__over {
  position: absolute;
  z-index: 4;
}

/* ---------- routes: dim wire, packets travel only while power flows ---------- */
.ecco-route {
  fill: none;
  stroke: var(--rc, var(--ecco-a));
  stroke-linecap: round;
  stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
}
.ecco-route--glow { stroke-width: 9px; opacity: 0.26; filter: blur(3px); }
.ecco-route--base { stroke-width: 3px; opacity: 0.55; }
.ecco-route--pk {
  stroke-width: 3.4px;
  stroke-dasharray: 3 34;
  opacity: 0.98;
  filter: drop-shadow(0 0 4px var(--rc, var(--ecco-a)));
  animation: ecco-scene-run 2.6s linear infinite;
}
.ecco-route--idle.ecco-route--base { opacity: 0.14; stroke-dasharray: 2 7; }
.ecco-route--dead { opacity: 0.1; stroke-dasharray: 2 9; }
@keyframes ecco-scene-run {
  to { stroke-dashoffset: -74; }
}
/* the charging aura on the battery cabinet */
.ecco-scene__aura {
  position: absolute;
  z-index: 1;
  width: 230px;
  height: 84px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  pointer-events: none;
  background: radial-gradient(closest-side, color-mix(in srgb, var(--ecco-a) 62%, transparent) 0%, color-mix(in srgb, var(--ecco-a) 22%, transparent) 55%, transparent 100%);
  mix-blend-mode: screen;
  filter: blur(2px);
}
.ecco-scene__aura::after {
  content: "";
  position: absolute;
  inset: 14% 8%;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.55;
  box-shadow: 0 0 18px var(--ecco-a-glow);
}
.ecco-scene__aura[data-idle] { opacity: 0.35; }
.ecco-scene__aura[data-idle]::after { display: none; }

/* ---------- pins on the scene: the Real House pill idiom ---------- */
.ecco-pin {
  position: absolute;
  z-index: 4;
  display: flex;
  align-items: center;
  gap: 8px;
  box-sizing: border-box;
  padding: 7px 12px 7px 7px;
  border-radius: var(--ecco-r-tile);
  white-space: nowrap;
  color: var(--ecco-text);
  background: var(--ecco-pin-fill);
  border: 1.4px solid var(--ecco-a);
  box-shadow: 0 0 14px -2px var(--ecco-a-glow), 0 8px 18px -8px rgba(0, 0, 0, 0.7);
  -webkit-backdrop-filter: blur(5px);
  backdrop-filter: blur(5px);
}
.ecco-pin[data-idle] {
  border-color: var(--ecco-a-line);
  box-shadow: 0 8px 18px -8px rgba(0, 0, 0, 0.7);
}
.ecco-pin__badge {
  flex: none;
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  color: var(--ecco-a-ink);
  background: var(--ecco-tile);
}
.ecco-pin__body {
  display: grid;
  gap: 1px;
  min-width: 0;
}
.ecco-pin__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.15;
  color: var(--ecco-dock-text-2);
}
.ecco-pin__value {
  font-size: 20px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.015em;
  line-height: 1.05;
  font-variant-numeric: tabular-nums;
}
.ecco-pin__value .ecco-unit {
  font-size: max(11px, 0.62em);
  margin-left: 0.18em;
}
.ecco-pin__sub {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  line-height: 1.15;
  color: var(--ecco-a-ink);
}
.ecco-pin .ecco-ring {
  margin-left: 4px;
}
@container shell (max-width: 639px) {
  .ecco-pin {
    padding: 5px 9px 5px 5px;
    gap: 6px;
    border-radius: 12px;
  }
  .ecco-pin__badge {
    width: 26px;
    height: 26px;
  }
  .ecco-pin__badge .ecco-icon {
    width: 16px;
    height: 16px;
  }
  .ecco-pin__value {
    font-size: 16px;
  }
}

/* ---------- title chip (the ECCO wordmark) and shelf ---------- */
.ecco-title-chip {
  display: grid;
  gap: 1px;
  padding: 10px 14px;
  border-radius: var(--ecco-r-sub);
  background: var(--ecco-chip-glass);
  border: 1px solid var(--ecco-dock-border);
  -webkit-backdrop-filter: blur(8px);
  backdrop-filter: blur(8px);
}
.ecco-title-chip__brand {
  font-size: 13px;
  font-weight: var(--ecco-fw-brand);
  letter-spacing: var(--ecco-ls-wordmark);
  line-height: 1.1;
}
.ecco-title-chip__brand b {
  color: var(--ecco-ok);
  font-weight: var(--ecco-fw-brand);
}
.ecco-title-chip__h {
  margin: 2px 0 0;
  font-size: 22px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-tight);
  line-height: 1.1;
}
.ecco-title-chip__s {
  margin: 2px 0 0;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-dock-text-2);
}
.ecco-shelf {
  padding: 10px 14px 6px;
  border-radius: var(--ecco-r-sub);
  background: var(--ecco-chip-glass);
  border: 1px solid var(--ecco-dock-border);
  -webkit-backdrop-filter: blur(10px);
  backdrop-filter: blur(10px);
  box-shadow: 0 10px 26px -12px rgba(0, 0, 0, 0.7);
}
@container shell (max-width: 639px) {
  .ecco-title-chip {
    padding: 7px 10px;
    border-radius: 13px;
  }
  .ecco-title-chip__h {
    font-size: 17px;
  }
}

/* ---------- the stopped state (shell attribute data-stopped, set from the same deriveStatus the strip uses) ---------- */
.ecco-shell[data-stopped] {
  border-color: var(--ecco-alert-line);
  box-shadow: var(--ecco-shadow-card), 0 0 40px -14px var(--ecco-alert-glow);
}

/* ---------- the designed public fallback scene (no plate): see UI_SPEC 3.1.4 and spec/reference/fallback-scene-sketch.png ---------- */
.ecco-scene__vector {
  background: linear-gradient(180deg, #0b1d44 0%, #17305a 34%, #1d3a52 52%, #0f2a22 70%, #0a1d17 100%);
}
.ecco-scene__vector svg {
  display: block;
  width: 100%;
  height: 100%;
}

/* ---------- wall density: the shell sets data-ecco-density="wall" and --ecco-wall-k at 1600 px ---------- */
:host([data-ecco-density="wall"]) .ecco-pin__value,
[data-ecco-density="wall"] .ecco-pin__value {
  font-size: calc(20px * var(--ecco-wall-k));
}
:host([data-ecco-density="wall"]) .ecco-pin__label,
:host([data-ecco-density="wall"]) .ecco-pin__sub,
[data-ecco-density="wall"] .ecco-pin__label,
[data-ecco-density="wall"] .ecco-pin__sub {
  font-size: 14px;
}

/* ---------- motion and perf guards ---------- */
:host([data-ecco-perf="low"]) .ecco-pin,
:host([data-ecco-perf="low"]) .ecco-title-chip,
:host([data-ecco-perf="low"]) .ecco-shelf,
[data-ecco-perf="low"] .ecco-pin,
[data-ecco-perf="low"] .ecco-title-chip,
[data-ecco-perf="low"] .ecco-shelf {
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}
:host([data-ecco-perf="low"]) .ecco-route--pk,
[data-ecco-perf="low"] .ecco-route--pk {
  animation: none;
  stroke-dasharray: 2 7;
}
:host([data-ecco-perf="low"]) .ecco-route--glow,
[data-ecco-perf="low"] .ecco-route--glow {
  filter: none;
}
@media (prefers-reduced-transparency: reduce) {
  .ecco-pin,
  .ecco-title-chip,
  .ecco-shelf {
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
  .ecco-shell::before {
    filter: none;
    opacity: 0.55;
  }
}
@media (prefers-reduced-motion: reduce) {
  .ecco-route--pk {
    animation: none;
    stroke-dasharray: 2 7;
  }
}
:host([data-ecco-motion="off"]) .ecco-route--pk,
[data-ecco-motion="off"] .ecco-route--pk {
  animation: none;
  stroke-dasharray: 2 7;
}
`;var Zt=`
/* shell-only additions (everything else is the specification's three stylesheets) */
.ecco-scene__img--cur[data-entering] {
  animation: ecco-scene-plate-in var(--ecco-crossfade, 900ms) ease-in-out both;
}
@keyframes ecco-scene-plate-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .ecco-scene__img--cur[data-entering] {
    animation: none;
  }
}
:host([data-ecco-motion="off"]) .ecco-scene__img--cur[data-entering] {
  animation: none;
}
/* a page's focus (L2-C2): the routes outside the page's subject are toned down, never removed */
.ecco-scene__routes g[data-dim] {
  opacity: 0.42;
}
.ecco-pin[data-unknown] .ecco-pin__sub {
  color: var(--ecco-state-unknown);
}
.ecco-pin .ecco-ring__value {
  white-space: nowrap;
}
.ecco-title-chip[data-compact] .ecco-title-chip__s {
  display: none;
}
/* the docked gauge sits on the battery cabinet: a glass disc behind its figure keeps the number legible over a bright plate.
   L1 (19 Dec 2026): the disc covers the whole gauge, scale marks included. It used to stop inside the ring of marks, so on the generic garden plate (the gauge now sits below the title
   chip, over the lighter lawn) the marks lay straight on the picture: 2.4 : 1 against the 3 : 1 the rig wants. The unit beside the figure takes the primary text colour (the muted one measured
   5.4 : 1 against the 7 : 1 a small text needs). */
.ecco-scene__gauge::before {
  content: "";
  position: absolute;
  inset: 0;
  z-index: -1;
  border-radius: 50%;
  background: var(--ecco-pin-fill);
  -webkit-backdrop-filter: blur(6px);
  backdrop-filter: blur(6px);
  box-shadow: 0 0 22px -6px var(--ecco-a-glow);
}
:host([data-ecco-perf="low"]) .ecco-scene__gauge::before,
[data-ecco-perf="low"] .ecco-scene__gauge::before {
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}
@media (prefers-reduced-transparency: reduce) {
  .ecco-scene__gauge::before {
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
.ecco-scene__gauge .ecco-gauge__value .ecco-unit {
  color: var(--ecco-text);
}
.ecco-scene__gauge[data-grey] {
  --ecco-a: var(--ecco-neutral);
  --ecco-a-ink: var(--ecco-neutral-ink);
  --ecco-a-glow: transparent;
}
/* the docks overlap the foot of the scene by exactly the lip (52 px, 44 px on a phone): with a row gap the overlap would be lip - gap */
.ecco-shell__grid {
  row-gap: 0;
}
.ecco-shell__dockslot {
  min-width: 0;
}
/* the advice bar and the Today dock span the docks grid; a lone dock (Power flow) spans it too */
.ecco-shell__docks > .ecco-advice-bar,
.ecco-shell__docks > .ecco-shell__today,
.ecco-shell__docks > .ecco-shell__dockslot:only-child {
  grid-column: 1 / -1;
}
/* mid layout of the side views: scene full width, docks below in two columns (UI_SPEC 6.1 R5); from 1000 px the column is one */
@container shell (min-width: 640px) and (max-width: 999px) {
  .ecco-shell__grid--side .ecco-shell__docks {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
.ecco-shell__dockslot > * {
  display: block;
}
.ecco-shell__placeholder-text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-shell__protect-h {
  margin: 0 0 10px;
}
.ecco-shell__tariff {
  margin-top: var(--ecco-s-3);
}
.ecco-shell__diag {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-dock-text-2);
}
/* the unit beside a pin figure is never under 12 px (the design rule says 11 px at the narrow size; the render rig measured it on a phone) */
.ecco-pin__value .ecco-unit {
  font-size: max(12px, 0.62em);
}
/* the gauge scale marks are drawn in the secondary text colour, not the decorative one: the render rig measured the decorative colour at 2.7 : 1 on the scene (the rule wants 3 : 1) */
.ecco-gauge__tick {
  stroke: var(--ecco-text-2);
}
/* UIFIX (round 3, mobile scrolling): on a phone the four navigation tiles are a 2 x 2 grid of compact tiles (30 px badge, no chevron, 44 px or more high) instead of four full-width rows; every
   title and live line is kept in full (the line wraps instead of being cut) */
@container (max-width: 479px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ecco-nav-tile {
    grid-template-columns: 30px minmax(0, 1fr);
    align-items: start;
    gap: 8px;
    min-height: var(--ecco-tap);
    padding: 8px 10px;
  }
  .ecco-nav-tile .ecco-icon-badge {
    --ecco-badge: 30px;
  }
  .ecco-nav-tile > .ecco-icon:last-child {
    display: none;
  }
  /* L1 (L1-4): on a phone the advice bar is snugger (8 px above and below, 12 px at the sides, a tighter line) so the forecast words that now sit in it do not push the page
     over its budget; every word stays, nothing is cut */
  .ecco-shell__docks > .ecco-advice-bar {
    padding: 8px 12px;
    gap: var(--ecco-s-2);
  }
  .ecco-shell__docks > .ecco-advice-bar p {
    line-height: 1.3;
  }
}
`;var Qa=["home","gentle","masters","strategy","history"],ei=["side","band"],ni=["garden","corridor","sky"],ti=["full","battery","grid","solar","panorama"],qt=["home","solar","battery","grid","forecast"],oi={full:"garden",battery:"garden",grid:"corridor",solar:"sky",panorama:"sky"},ri={home:{layout:"side",crop:"garden"},gentle:{layout:"side",crop:"garden"},masters:{layout:"band",crop:"corridor"},strategy:{layout:"band",crop:"sky"},history:{layout:"band",crop:"sky"}},ai=["solar","house","battery_power","battery_soc","grid_power","grid_outage","solar_forecast_today","solar_forecast_tomorrow"],ii=["pv","load","grid_import","grid_export","battery_charge","battery_discharge","solar_forecast","tariff_band","import_rate"],si=["import_trusted","reserve"],Jt=["free_power_ends_at","dump_armed","dump_start","health"],Qt={masters:"ecco-charge-export",strategy:"intelligence",history:"ecco-power-flow",health:"ecco-system-health"},ci=/^(auto|generic|[a-z][a-z0-9_-]{0,31})$/,Yn=/^[a-z_]+\.[a-z0-9_]+$/,Xn=/^media-source:\/\/[A-Za-z0-9_./~+%-]+$/,G=e=>!!e&&typeof e=="object"&&!Array.isArray(e);function ve(e,n,t,o,r){return e==null?r:typeof e=="string"&&n.includes(e)?e:(o.push(`${t} must be one of: ${n.join(", ")}.`),r)}function rn(e,n,t,o){let r={};if(e==null)return r;if(!G(e))return o.push(`${t} must be a mapping.`),r;for(let[a,i]of Object.entries(e))n.includes(a)?typeof i!="string"||!Yn.test(i)?o.push(`${t}.${a} must be an entity id.`):r[a]=i:o.push(`${t}.${a} is not a known key.`);return r}function Zn(e){let n=e.type;return n.startsWith("custom:")?n.slice(7):`hui-${n}-card`}function eo(e){let n=[];if(!G(e))return{ok:!1,errors:["The card needs a configuration."],config:null};e.type!==void 0&&typeof e.type!="string"&&n.push("type must be text.");let t=ve(e.mode,Qa,"mode",n,"home"),o=ri[t],r=ve(e.layout,ei,"layout",n,o.layout),a=e.focus===void 0||e.focus===null?null:ve(e.focus,ti,"focus",n,"full"),i=ve(e.crop,ni,"crop",n,a&&e.crop===void 0?oi[a]:o.crop),s=ve(e.perf,["auto","low","full"],"perf",n,"auto"),c=ve(e.motion,["auto","off"],"motion",n,"auto"),l="auto";e.wall===!0||e.wall===!1?l=e.wall:e.wall!==void 0&&e.wall!=="auto"&&n.push("wall must be auto, true or false.");let u=null;e.title!==void 0&&e.title!==null&&(typeof e.title=="string"&&e.title.length<=60?u=e.title:n.push("title must be text of at most 60 characters."));let d={};if(e.scene!==void 0&&e.scene!==null)if(!G(e.scene))n.push("scene must be a mapping.");else{let m=e.scene;for(let v of Object.keys(m))["pack","media","plates","routing","sun","weather","force","crossfade_ms","profile"].includes(v)||n.push(`scene.${v} is not a known key.`);if(m.profile!==void 0&&(typeof m.profile=="string"&&ci.test(m.profile)?d.profile=m.profile:n.push("scene.profile must be auto, generic or the name of a registered profile (lower case letters, digits, - and _).")),m.pack!==void 0&&(typeof m.pack=="string"&&m.pack.length>0&&!/^[a-z]+:\/\//i.test(m.pack)?d.pack=m.pack:n.push("scene.pack must be a local path (a CDN or any other address is not allowed).")),m.media!==void 0)if(!G(m.media))n.push("scene.media must be a mapping.");else{d.media={};for(let[v,P]of Object.entries(m.media))typeof P=="string"&&Xn.test(P)?d.media[v]=P:n.push(`scene.media.${v} must be a media-source id.`)}if(m.plates!==void 0)if(!G(m.plates))n.push("scene.plates must be a mapping.");else{d.plates={};for(let[v,P]of Object.entries(m.plates))typeof P=="string"&&P.length>0?d.plates[v]=P:n.push(`scene.plates.${v} must be text.`)}m.routing!==void 0&&(G(m.routing)?d.routing=m.routing:n.push("scene.routing must be a mapping."));for(let v of["sun","weather"]){let P=m[v];P!==void 0&&(typeof P=="string"&&Yn.test(P)?d[v]=P:n.push(`scene.${v} must be an entity id.`))}m.force!==void 0&&(typeof m.force=="string"?d.force=m.force:n.push("scene.force must be text.")),m.crossfade_ms!==void 0&&(typeof m.crossfade_ms=="number"&&m.crossfade_ms>=0&&m.crossfade_ms<=5e3?d.crossfade_ms=m.crossfade_ms:n.push("scene.crossfade_ms must be a number from 0 to 5000."))}let h={};if(e.chrome!==void 0&&e.chrome!==null)if(!G(e.chrome))n.push("chrome must be a mapping.");else{for(let m of Object.keys(e.chrome))["aura","pins","dim_routes"].includes(m)||n.push(`chrome.${m} is not a known key.`);for(let m of["aura","dim_routes"]){let v=e.chrome[m];v!==void 0&&(typeof v=="boolean"?h[m]=v:n.push(`chrome.${m} must be true or false.`))}if(e.chrome.pins!==void 0){let m=e.chrome.pins;Array.isArray(m)&&m.every(v=>typeof v=="string"&&qt.includes(v))?h.pins=[...new Set(m)]:n.push(`chrome.pins must be a list of: ${qt.join(", ")}.`)}}let p=null;if(e.strip_entities!==void 0&&e.strip_entities!==null)if(!G(e.strip_entities))n.push("strip_entities must be a mapping.");else{p={};for(let[m,v]of Object.entries(e.strip_entities))typeof v=="string"&&Yn.test(v)?p[m]=v:n.push(`strip_entities.${m} must be an entity id.`)}let f=rn(e.nodes,ai,"nodes",n),b=rn(e.today,ii,"today",n),k=rn(e.protections,si,"protections",n),M={};if(e.nav!==void 0&&e.nav!==null)if(!G(e.nav))n.push("nav must be a mapping.");else{let{paths:m,...v}=e.nav;if(Object.assign(M,rn(v,Jt,"nav",n)),m!==void 0)if(!G(m))n.push("nav.paths must be a mapping.");else{M.paths={};for(let[P,O]of Object.entries(m))["masters","strategy","history","health"].includes(P)?typeof O=="string"&&/^[A-Za-z0-9_./-]{1,120}$/.test(O)&&!O.includes("..")&&!/^[a-z]+:/i.test(O)?M.paths[P]=O:n.push(`nav.paths.${P} must be a dashboard path.`):n.push(`nav.paths.${P} is not a known key.`)}}let A=[];if(e.docks!==void 0&&e.docks!==null&&(Array.isArray(e.docks)?(e.docks.forEach((m,v)=>{G(m)&&typeof m.type=="string"&&m.type.length>0&&/^(custom:)?[a-z0-9-]+$/.test(m.type)?A.push(m):n.push(`docks[${v}] must be a card with a type.`)}),A.length>4&&n.push("docks may hold at most 4 cards.")):n.push("docks must be a list.")),e.strip_f4_always!==void 0&&typeof e.strip_f4_always!="boolean"&&n.push("strip_f4_always must be true or false."),e.diagnostics!==void 0&&typeof e.diagnostics!="boolean"&&n.push("diagnostics must be true or false."),n.length)return{ok:!1,errors:n,config:null};let E={type:typeof e.type=="string"?e.type:"custom:ecco-scene-shell",mode:t,layout:r,crop:i,focus:a,chrome:h,title:u,scene:d,perf:s,motion:c,wall:l,strip_entities:p,strip_f4_always:e.strip_f4_always===!0,nodes:f,today:b,protections:k,nav:M,docks:A,diagnostics:e.diagnostics===!0};return{ok:!0,errors:[],config:E}}function no(e){let n=new Set,t=o=>{o&&n.add(o)};for(let o of Object.values(e.nodes))t(o);for(let o of Object.values(e.today))t(o);for(let o of Object.values(e.protections))t(o);t(e.scene.sun),t(e.scene.weather);for(let o of Jt)t(e.nav[o]);if(e.strip_entities)for(let o of Object.values(e.strip_entities))t(o);return[...n].sort()}var x={brand:{first:"E",rest:"CCO"},titles:{home:"Tonight at home",gentle:"Gentle Charging",masters:"Charge and export",strategy:"Intelligence",history:"Power flow"},card:{description:"The Real House scene as the setting of an ECCO view, with live pins, the protections row and the feature cards as docks."},scene:{ariaPlate:"The house and garden",ariaVector:"The house and garden, drawn view",diagnosticsDrawn:"Scene: drawn view",diagnosticsPlate:"Scene: picture",diagnosticsNotStopped:"Stopped state: not computed (strip entities missing)",diagnosticsProfilePrivate:"Scene profile: private",diagnosticsProfileMissing:"Scene profile: generic (the named profile is not registered)",diagnosticsProfileInvalid:"Scene profile: generic (the named profile is not valid)"},pins:{home:"Home load",solar:"Solar",battery:"Battery storage",grid:"Grid",forecast:"Solar forecast today",kindForecast:"Forecast",notReporting:"not reporting",none:"--",solarIdle:"No generation",batteryCharging:"Charging",batteryDischarging:"Discharging",batteryHolding:"Holding",gridImporting:"Importing",gridExporting:"Exporting",gridNoFlow:"No flow",gridOutageValue:"GRID OUTAGE",gridOutageSub:"Mains supply lost",gridUnknownSub:"Grid power unknown",gridUnknownDetail:"The grid power reading is not available",forecastTomorrow:"Tomorrow",unitKw:"kW",unitW:"W",unitKwh:"kWh",unitPct:"%"},today:{eyebrow:"Today so far",kind:"Measured",tiles:{pv:"Solar",load:"Home use",grid_import:"Grid import",grid_export:"Grid export",battery_charge:"Battery in",battery_discharge:"Battery out"},forecastLabel:"Solar forecast",forecastKind:"Forecast",forecastNone:"Solar forecast: not available",tariffNow:"Tariff now",tariffUnknown:"Tariff now: not available",perKwh:"per kWh",notReporting:"not reporting"},protections:{heading:"How tonight is protected",dongle:{title:"The dongle protects itself.",text:"It refuses an unsafe start and keeps its own limits running."},ceiling:{title:"11 kW import limit, never raised.",live:"Right now the house imports {amount}.",untrusted:"The house import reading is not trusted right now."},timer:{title:"5-minute safety timer.",text:"If Home Assistant is lost, the dongle stops grid charging after 5 minutes. This is not a guarantee that export stops.",armed:"Armed.",notArmed:"Not armed: no charging session is open.",cannotCheck:"Cannot check this right now."},reserve:{titleWithValue:"Your reserve, {pct} %, is a planning limit",titleNoValue:"Your reserve is a planning limit",text:"inside ECCO. It is not a guaranteed emergency reserve."}},nav:{ariaLabel:"Other views",masters:{title:"Charge and export"},strategy:{title:"Intelligence"},history:{title:"Power flow",line:"Today, yesterday, week, month and year."},health:{title:"System health"},mastersIdle:"Nothing running. Free Power ready.",mastersFreePower:"Free Power is running, {min} min left.",mastersFreePowerNoTime:"Free Power is running.",mastersGentle:"Gentle Charging is running.",mastersDumpRunning:"Dump to Grid is running.",mastersDumpArmed:"Dump to Grid is armed for {time}.",mastersDumpArmedNoTime:"Dump to Grid is armed.",mastersHeld:"Held: {reason}.",mastersUnknown:"Open Charge and export.",strategyAdvice:"Advice only. Tomorrow: charge to {pct} %.",strategyStale:"Advice is out of date.",strategyNone:"No advice to show right now.",strategyUnknown:"Advice cannot be read right now.",healthOk:"All systems healthy.",healthAttention:"{count} need a look: {first}.",healthAttentionNoName:"{count} need a look.",healthPartial:"Some readings are missing.",healthUnknown:"Open System health."},advice:{sentence:"Advice only: ECCO shows this and applies nothing."},placeholder:{notInstalled:"This card is not installed: {tag}",notBuilt:"This card could not be built: {tag}"},weather:{"clear-night":"clear night",sunny:"sunny",partlycloudy:"partly cloudy",cloudy:"cloudy",rainy:"rain",pouring:"heavy rain",snowy:"snow","snowy-rainy":"sleet",fog:"fog",hail:"hail",lightning:"thunder","lightning-rainy":"thunder and rain",windy:"windy","windy-variant":"windy",exceptional:"unsettled"},temperatureUnit:"C",heldNames:{HOLD_BATTERY:"Hold battery",SKIP_TONIGHT:"Skip tonight",PREPARE_POWER_CUT:"Prepare for power cut"},heldGeneric:"an override is on",ringLabel:"{pct} %",ringAria:"Battery level {pct} %"};function D(e,n){return e.replace(/\{([a-z]+)\}/g,(t,o)=>String(n[o]??""))}var li=3e3,di=["hui-error-card"],ui=["visibility","grid_options","layout_options","view_layout","card_mod"];function pi(e,n){let t={...e};for(let o of ui)delete t[o];return{...t,surface:"dock",theme:"dark",perf:n.perf,motion:n.motion}}function an(e){let n=t=>Array.isArray(t)?t.map(n):t&&typeof t=="object"?Object.fromEntries(Object.entries(t).sort(([o],[r])=>o<r?-1:1).map(([o,r])=>[o,n(r)])):t;return JSON.stringify(n(e))}var to=e=>e.type.startsWith("custom:");async function oo(e,n,t){let o=Zn(e),r=pi(e,t);try{if(to(e)&&!n.isDefined(o)&&(await Promise.race([n.whenDefined(o).then(()=>"defined"),n.delay(li)]),!n.isDefined(o)))return{kind:"placeholder",tag:o,reason:"not-installed"};if(n.loadCardHelpers){let s=await(await n.loadCardHelpers()).createCardElement(r);return!s||s.localName&&di.includes(s.localName)?{kind:"placeholder",tag:o,reason:"not-built"}:{kind:"element",element:s,via:"helpers",tag:o}}let a=n.createElement(o);return a.setConfig?.(r),{kind:"element",element:a,via:"fallback",tag:o}}catch{return{kind:"placeholder",tag:o,reason:"not-built"}}}async function ro(e,n){if(!to(e))return!1;let t=Zn(e);return n.isDefined(t)||await n.whenDefined(t),!0}function qn(e,n){try{return e.hass=n,!0}catch{return!1}}function ao(e,n){let t=(o,r)=>{try{r===null?(!e.hasAttribute||e.hasAttribute(o))&&e.removeAttribute?.(o):e.getAttribute?.(o)!==r&&e.setAttribute?.(o,r)}catch{}};t("data-ecco-theme","dark"),t("data-ecco-perf",n.perf),t("data-ecco-motion",n.motion==="off"?"off":null),t("data-ecco-density",n.density==="wall"?"wall":null),t("data-scene-gauge",n.sceneGauge?"on":null)}function Jn(){let e=window;return{loadCardHelpers:typeof e.loadCardHelpers=="function"?()=>e.loadCardHelpers():void 0,isDefined:n=>customElements.get(n)!==void 0,whenDefined:n=>customElements.whenDefined(n),createElement:n=>document.createElement(n),delay:n=>new Promise(t=>setTimeout(()=>t("timeout"),n))}}var fi=new Set(["type","media_content_id","expires"]),hi=24*3600;function io(e,n){if(!e||typeof e!="object"||Array.isArray(e))return!1;let t=e;return!(Object.keys(t).some(o=>!fi.has(o))||t.type!=="media_source/resolve_media"||typeof t.media_content_id!="string"||!n.includes(t.media_content_id)||t.expires!==void 0&&!(typeof t.expires=="number"&&t.expires>0&&t.expires<=hi))}function so(e,n){return n.map(t=>e?e[t]:void 0)}function co(e,n){if(e===null||e.length!==n.length)return!0;for(let t=0;t<n.length;t++)if(e[t]!==n[t])return!0;return!1}var et="ecco-scene-gauge",nt="ecco-gauge-model",uo="ecco-scene-gauge-request";var lo=e=>{if(typeof e!="string")return null;let n=e.replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>200?`${n.slice(0,197)}...`:n},Qn=e=>{if(e===null)return null;if(typeof e=="number"&&Number.isFinite(e)&&e>=0&&e<=100)return e};function po(e,n){return e===null||n===null?e===n:e.level===n.level&&e.target===n.target&&e.predicted===n.predicted&&e.caption===n.caption&&e.ariaLabel===n.ariaLabel}function fo(e){if(!e||typeof e!="object")return null;let n=e,t=Qn(n.level!==void 0?n.level:n.levelPct),o=Qn(n.target!==void 0?n.target:n.targetPct),r=Qn(n.predicted!==void 0?n.predicted:n.predictedPct),a=lo(n.caption),i=lo(n.ariaLabel!==void 0?n.ariaLabel:n.aria);return t===void 0||o===void 0||r===void 0||a===null||i===null?null:{level:t,target:o,predicted:r,caption:a,ariaLabel:i}}function ho(e){return`url("${e.replace(/["\\\n\r]/g,n=>`\\${n.charCodeAt(0).toString(16)} `)}")`}function go(e){return(e.button??0)===0&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey&&!e.defaultPrevented}var gi=/^[A-Za-z0-9_./-]{1,120}$/;function mo(e,n){return!gi.test(e)||e.includes("..")||e.startsWith("//")?!1:(n.pushState(e),n.dispatch("location-changed",{replace:!1}),!0)}function bo(){return{pushState:e=>history.pushState(null,"",e),dispatch:(e,n)=>window.dispatchEvent(new CustomEvent(e,{detail:n}))}}var g=(...e)=>Array.from({length:Math.floor(e.length/2)},(n,t)=>({x:e[2*t],y:e[2*t+1]})),sn={canvas:{width:1448,height:1086},perspective:{X:{field:[12.105,-6.495,14.665,9.607,-3.853,4.53],size:[1448,1086]},Y:{field:[-8.448,-2.224,-7.895,.724,-1.106,.985],size:[1448,1086]},Z:{field:[90,0,0,0,0,0],size:[1448,1086]},S_main:{field:[-38.14,-9.444,-5.991,-6.568,-9.7,-4.422],size:[1448,1086]},S_garage:{vp:{x:-820.3,y:-370.7}}},anchors:{main_pv:{x:610,y:335,label:"Array 1 (main roof)"},garage_pv:{x:1140,y:500,label:"Array 2 (garage roof)"},battery_cabinet:{x:150,y:512,label:"Battery cabinet"},inverter:{x:1002,y:624,label:"Inverter"},pylon_light:{x:1319.5,y:89.5,label:"Pylon top light"},house:{x:784,y:594.5,label:"House connection (wall light)"},chimney:{x:952,y:300,label:"Chimney"}},underside:{from:{x:958,y:621.8},to:{x:1010.5,y:642.8}},power:{solarMain:[{x:752.8,y:375},{x:825.4,y:289.9},{x:924,y:312.3},{x:924,y:485.4},{x:1100.5,y:572},{x:1100.5,y:735.5},{x:1050.8,y:749.1},{x:961,y:712.6},{x:1007,y:699.3},{x:1007,y:641.4}],solarGarage:[{x:1299.4,y:503},{x:1323.6,y:513},{x:1118.5,y:566},{x:1118.5,y:735.5},{x:1127.9,y:739.3},{x:1049.6,y:760.8},{x:926.9,y:710.4},{x:991.5,y:691.9},{x:991.5,y:635.2}],battery:[{x:136,y:523.5},{x:167.7,y:535.1},{x:197.7,y:528.5},{x:532,y:654.7},{x:546.6,y:660.2},{x:653.6,y:700.6},{x:702.4,y:719},{x:744.2,y:734.8},{x:775.1,y:746.5},{x:842.7,y:727.2},{x:985.5,y:686.5},{x:985.5,y:632.8}],grid:[{x:1259,y:228.5},{x:970.8,y:290.5},{x:970.8,y:470},{x:936.7,y:478.1},{x:1109.5,y:561.6},{x:1109.5,y:738.5},{x:1049.9,y:754.8},{x:943.8,y:711.4},{x:998.5,y:695.7},{x:998.5,y:638}],home:[{x:978.5,y:630},{x:978.5,y:644},{x:954.5,y:635.2},{x:954.5,y:535.5},{x:931.5,y:528.2},{x:784,y:564},{x:784,y:594.5}]},buried:{battery:[[3,4],[5,6],[7,9]]},cards:{solar:{at:{x:760,y:10},align:"top-right"},grid:{at:{x:1164.5,y:10},align:"top-right"},battery:{at:{x:381,y:1076},align:"bottom-right"},home:{at:{x:1040,y:928},align:"top-left"}},cardsCompact:{solar:{at:{x:757,y:10},align:"top-right"},grid:{at:{x:1248,y:10},align:"top-right"},battery:{at:{x:10,y:1076},align:"bottom-left"},home:{at:{x:1008,y:926},align:"top-left"}},compactFrom:2.8,info:{solarInfoMain:{card:"solar",port:{side:"bottom",at:.55},elbow:["Z","X"],points:[{x:625,y:226},{x:625,y:296}]},solarInfoGarage:{card:"solar",port:{side:"bottom",at:.925},elbow:["Z","X"],points:[{x:1045,y:264.5},{x:1045,y:490}]},batteryInfo:{card:"battery",port:{side:"top",at:.2875,x:127.5},points:[{x:127.5,y:502}]},gridInfo:{card:"grid",port:{side:"right",at:.2725},elbow:["X","Z"],points:[{x:1319.5,y:92.8}]},homeInfo:{card:"home",port:{side:"top",at:.4,x:1131},elbow:["Z","X"],points:[{x:1e3,y:571}]}},bend:{},traces:[{label:"W6 painted service wire (pylon LL insulator -> chimney right edge), Y",points:g(1259,228.5,1239,233.3,1215,240.7,1191,247.7,1167,254.4,1143,260.6,1127,263.7,1103,267,1079,271.9,1055,275.6,1031,278.1,1007,282.2,991,285,971,286)},{label:"W8 painted wire into the chimney (the grid lands at its contact)",points:g(1071,280.4,1047,283.8,1023,286.2,999,288.2,971,291)},{label:"pylon LL insulator, Z",points:g(1259,199.5,1259,229)},{label:"chimney right (back) edge, Z",points:g(970.6,281,970.6,468.5)},{label:"chimney foot on garage roof, Y",points:g(970.6,468.5,935.6,475.5)},{label:"chimney left edge / gable-glazing frame junction, Z",points:g(924,312.3,924,485.4)},{label:"garage front-left verge tile edge, S_garage",points:g(930,475.5,1108,560)},{label:"garage front-left fascia bottom = top of inverter wall, S_garage",points:g(924.4,486.5,1114.9,577.6)},{label:"garage front corner, Z",points:g(1109.5,575.5,1109.5,738.5)},{label:"door-wall eave tile edge / gutter, Y",points:g(1119.5,565.4,1349,506.8)},{label:"corner downpipe (gooseneck + vertical), Z",points:g(1130.3,571.5,1127.5,580.8,1119.5,588,1118.5,592,1118.5,733,1121.5,736)},{label:"ridge-cap underside shadow line, X (Array 1 route to the chimney)",points:g(815,287.5,924,312.3)},{label:"Array 1 right frame edge, S_main",points:g(809.7,306.8,688,446)},{label:"Array 2 frame L-F-R-B",points:g(987.2,481.9,1114.7,544.6,1298.9,499.6,1170.8,445,987.2,481.9)},{label:"inverter wall plinth bottom / paving, X",points:g(968,682.5,1109.5,738.5)},{label:"door wall base (corner to door jamb), Y",points:g(1109.5,738.5,1133,730.8)},{label:"landing riser-1 foot Y3",points:g(834,719.9,962,682.1)},{label:"lower-step nosing Y4 (battery C2 track)",points:g(841,728.3,972,690.3)},{label:"step foot / gravel junction Y5",points:g(841,739.4,975,699.1)},{label:"pot + EV loop front clearance (inner X track reference)",points:g(1009,724,1025,731,1054,739,1068,738.5,1078,735)},{label:"inverter underside front edge = connection bar, X",points:g(958,621.8,1010.5,642.8)},{label:"painted cable C1",points:g(978.5,639,978.5,680,977,683,974,684.2,967,682.5)},{label:"painted cable C2",points:g(985.5,642,985.5,687,984,690.5,980,692.5,975,693.5)},{label:"painted cable C3",points:g(991.5,645,991.5,691,989.5,694.5,984,696,977,696.5)},{label:"painted cable C4",points:g(998.5,648,998.5,693,996.5,697.5,990,699,978,699)},{label:"painted cable C5",points:g(1007,650,1007,692,1005,697.5,1e3,700.5,991,702.5,979,701.5)},{label:"inverter front face, left edge, Z (the home feed runs up beside it)",points:g(957.5,534,957.5,622)},{label:"internal corner, garage wall / house wall, Z (the home feed turns onto the house wall)",points:g(931.5,490,931.5,618)},{label:"upper window bottom edge, Y (top of the home feed's wall band)",points:g(825,538,918,515)},{label:"dining glazing top edge, Y (bottom of the home feed's wall band)",points:g(795,577.5,916,547.5)},{label:"wall light left of the dining glazing (the home feed ends on it)",points:g(784,595.5,784,609.5)},{label:"battery cabinet front-base ground line, Y (battery exit)",points:g(119.5,527,203.5,509)},{label:"rear path / lawn edge, Y (battery lawn turn)",points:g(100,549.5,320,502.5)},{label:"patio slab front riser foot, X (battery, to the patio corner)",points:g(316,573.5,490,638.8)},{label:"tiered planter box A right face (the battery comes out from behind it)",points:g(842,716,842,745)}],obstacles:[{label:"lawn:flowerbed_lower_left",points:g(47,568,55,575,82,577,112,582,130,595,150,602,175,602,200,612,250,625,265,620,290,627.5,315,637.5,340,655,365,667.5,385,662.5,415,662.5,440,652.5,457.5,640,470,636,490,644,503,646,512,650,518,662,532,677,525,684,334,734.6,325,745,245,721,145,686,100,677,67,660,33,647,0,640,0,575,12,572,28,563,42,562)},{label:"foreground:hedge_front_row",points:g(88,668,125,683,250,722,300,747,350,757,450,787,500,804,550,818,600,835,650,855,690,866,698,880,692,935,690,992,88,775)},{label:"foreground:car",points:g(1188,700,1190,672,1197,660,1215,652,1240,645,1300,632,1330,630,1360,634,1395,645,1420,662,1440,680,1448,690,1448,763,1430,768,1360,780,1340,782,1320,780,1305,762,1268,752,1235,735,1215,730,1197,728,1190,715)},{label:"foreground:bedB_front_raised_bed_planting",points:g(694,862,720,856,760,850,790,856,800,866,962,820,980,840,1015,888,706,970,692,962,690,935,692,880)},{label:"front:flowerbed_front",points:g(605,750,612,720,626,700,655,701,690,698,706,727,782,760,810,752,842,756,860,766,900,768,928,790,928,800,721,800)},{label:"lawn:planting_bed_lower_right",points:g(604,752,622,712,640,704,660,702,680,705,700,722,712,730,790,761.5,800,775,800,838,604,754.8)},{label:"foreground:bedA_rear_bed_planting",points:g(605,748,612,712,650,710,705,725,750,742,790,760,830,768,870,772,910,782,966,800,966,806,800,852,785,852,605,752)},{label:"garage:Left pot + plant on top step",points:g(906,628,912,619,922,613,935,612,946,616,953,624,952,633,945,640,945,666,936,671,915,668,914,642,907,637)},{label:"garage:EV charger cable drop + ground loop",points:g(1079,679,1085,679,1086,720,1084,729,1078,735,1068,738.5,1054,739,1046,736.5,1040.5,731,1041,726,1078,726)},{label:"lawn:sofa",points:g(389,549,394,543,430,535,472,528,540,550,548,557,525,587,470,568,440,576,415,587,390,578)},{label:"lawn:hedge_lower_left",points:g(0,640,33,647,67,660,100,677,267,728,345,750,362,760,0,760)},{label:"lawn:planting_house_corner",points:g(355,515,360,500,378,491,437,479,445,485,447,530,430,532,400,540,388,548,383,556,360,548,356,535)},{label:"foreground:ev_charger_and_cable",points:g(1072,634,1096,634,1096,680,1087,684,1087,733,1078,739,1045,739,1040,731,1048,724,1078,726,1078,684,1072,680)},{label:"front:tiered_planters",points:g(746,700,760,692,775,700,815,695,838,712,842,722,841,748,800,750,752,750,745,735,748,715)},{label:"garage:Large pot + plant below-right of inverter",points:g(1008,690,1011,681,1019,674,1030,670,1041,672,1050,680,1053,690,1051,699,1051,725,1025,731,1009,724)},{label:"garage:Shrubs / trees right of and behind garage",points:g(1339.5,620.5,1339.5,521,1356,509,1349,505,1300,486,1250,462,1200,446,1172,435,1165,420,1448,420,1448,652)},{label:"lawn:shrub_left_of_cabinet",points:g(0,458,20,452,38,468,52,490,70,530,70,547,28,563,12,572,0,575)},{label:"front:plant_pot_porch_right",points:g(660,640,668,612,690,605,712,615,726,632,712,655,703,660,703,697,672,697,671,662,658,655)},{label:"front:plant_pots_by_downpipe",points:g(702,672,712,652,732,646,752,660,758,680,752,690,750,715,718,715,717,707,703,707)},{label:"garage:EV charger body",points:g(1072,640,1074,636,1083,634.5,1093,635,1096,638,1096,674,1093,679,1076,679,1072,675)},{label:"garage:Garage door",points:g(1133.4,596.3,1313.7,547,1313,628,1290,636,1247,641,1215,648,1199,657,1192,668,1190,702.3,1134,720.1)},{label:"garage:Raised flowerbed with planting",points:g(840,760,900,768,924,776,944,812,967.5,817.5,967.5,845,985,860,995,900,840,900)},{label:"front:plant_pot_under_dining",points:g(775,668,783,650,800,645,820,652,827,668,816,682,815,708,788,708,787,684)},{label:"garage:Path light 1",points:g(929.5,777,935,774.5,940.5,777,940.5,811,944,812,944,817.5,924,817.5,924,812,929.5,811)},{label:"lawn:rear_fence_bed",points:g(204,410,225,380,440,380,440,461,320,483,318,486.8,205,510.1)},{label:"lawn:pot_P3_conifer_by_house_corner",points:g(380,450,385,420,398,385,410,379,425,395,430,430,428,452,415,466,396,466)},{label:"lawn:pot_P4_patio",points:g(311,545,318,528,335,518,352,522,360,535,356,551,354,573,328,573,325,551)},{label:"lawn:pot_P6_by_porch",points:g(515,590,522,575,540,570,558,580,560,600,547,603,546,627,523,628,521,602)},{label:"lawn:pot_P7_by_porch",points:g(543,612,548,598,560,592,575,600,577,615,573,616,573,640,549,641,547,616)},{label:"front:porch_entrance_glazing",points:g(597.5,506,617,508,664,539,665,674,597.5,648)},{label:"garage:Small plant beside step",points:g(949,663,950,655,954,650,959,650,963,655,963,663,960,670,951,670)},{label:"lawn:pot_P2_right_of_cabinet",points:g(205,470,212,455,228,452,245,460,244,483,241,505,211,506)},{label:"lawn:pot_P5_patio",points:g(357,530,365,518,380,520,386,535,381,566,361,567)},{label:"roof:skylight",points:g(790,381.5,825.5,388.5,776,456.5,740,442.5)},{label:"roof:gable_glazing_upper",points:g(824.5,462.6,915,347.5,915,517,824.5,535.5)},{label:"roof:right_gable_glazing",points:g(971,332.5,1014.5,364.5,1014.5,460,971,468)},{label:"front:raised_bed_left",points:g(520,653,530,655,545,680,561,679,561,703,520,713)},{label:"lawn:pot_P1_left_of_cabinet",points:g(74,500,82,487,98,484,112,490,112,541,80,541)},{label:"foreground:hedge_left_end_top_corner",points:g(0,640,20,640,32,646,30,660,20,676,0,679)},{label:"front:dining_glazing",points:g(795,577.5,916,547.5,916,659.5,795,694)},{label:"front:bollard_left",points:g(533,642,545,642,546,670,549,679,531,680,533,670)},{label:"front:bollard_mid",points:g(688,686,698,686,698,712,700,718,686,718,688,712)},{label:"front:bollard_steps",points:g(829,734,838,734,838,750,840,756,827,756,829,750)},{label:"lawn:coffee_table",points:g(430.5,576,466,571.5,494,583,493,600,465,606,431,594)},{label:"roof:wall_light_front_left",points:g(452,464,456,463.5,459,465,459,473,451.5,473)},{label:"roof:wall_light_gable_by_corner",points:g(780.5,597,784,595.5,787.5,597,787.5,608,784,609.5,780.5,608)},{label:"front:first_floor_window",points:g(825,464,853,420,916,420,918,515,825,538)},{label:"garage:Path light on right garden wall",points:g(1394.5,615,1398,612,1402,614,1402.5,637,1395,637)},{label:"garage:Path light 2",points:g(983,854,988.5,852,994,854,995,895,982,895)},{label:"foreground:path_light_PL_a",points:g(135,666,146,666,146,691,135,691)},{label:"foreground:path_light_PL_b",points:g(325,724,335,724,335,749,325,749)},{label:"foreground:path_light_PL_g",points:g(693,864,704,864,704,897,693,897)},{label:"foreground:path_light_PL_h",points:g(756,925,770,925,770,956,756,956)},{label:"front:porch_lamp_left",points:g(583,552,591,552,591,568,583,568)},{label:"front:porch_lamp_right",points:g(671,575,679,575,679,591,671,591)},{label:"front:mini_downlight",points:g(733.5,626,739.5,626,739.5,632.5,733.5,632.5)},{label:"garage:Patio glazing, right part",points:g(880,557.2,915.5,548.5,915.5,661,880,668)},{label:"garage:Upper window, right part",points:g(880,427,914.5,420,914.5,517,880,523.5)},{label:"lawn:path_light_PL1",points:g(74,522,83,522,83,550,74,550)},{label:"lawn:path_light_PL2",points:g(245,467,252.5,467,252.5,500,245,500)},{label:"lawn:path_light_PL3",points:g(358,448,364.5,448,364.5,474,358,474)},{label:"lawn:path_light_PL6",points:g(533,642,543,642,543,679,533,679)},{label:"lawn:path_light_PL7",points:g(689,686,697.5,686,697.5,717.5,689,717.5)},{label:"lawn:patio_glazing_approx",points:g(477,452,575,497,575,585,477,548)},{label:"lawn:porch_door",points:g(602,508,641,525,641,664,605,649)},{label:"lawn:porch_side_glazing",points:g(641,525,665,538,665,674,641,664)},{label:"lawn:white_wall_glazing_approx",points:g(795,568,820,560,820,678,795,688)}],equipment:[{label:"Array 1",x:478,y:256,w:334,h:192},{label:"Array 2",x:985,y:443,w:316,h:112},{label:"Battery cabinet",x:93,y:393,w:114,h:134},{label:"Inverter",x:954,y:526,w:72,h:124},{label:"Pylon",x:1252,y:84,w:136,h:348},{label:"Chimney",x:905,y:256,w:72,h:222},{label:"EV charger",x:1066,y:626,w:34,h:60},{label:"Car",x:1183,y:622,w:265,h:165}],nodes:{solarMain:["array1_right_frame_outer_side_at_row_divider_junction","ridge_cap_underside_above_array1_TR_corner","ridge_end_at_chimney_left_edge (roof top-right corner)","garage_fascia_bottom_left_end","garage_fascia_bottom_at_garage_outer_end","inverter_wall_base_beside_garage_corner","ground_turn_onto_inner_X_track","bundle_turn_into_C5_track","C5_riser_base","C5_gland_on_underside_edge"],solarGarage:["array2_frame_R_corner","eave_gutter_below_R","eave_gutter_at_downpipe_head_roof_front_corner","downpipe_foot","downpipe_shoe_kick","ground_turn_onto_outer_X_track","bundle_turn_into_C3_track_at_step_foot","C3_riser_base","C3_gland_on_underside_edge"],battery:["cabinet_exit_front_base_below_status_strip","rear_path_lawn_edge_turn","patio_riser_foot_line_on_lawn_edge","behind bollard_left, path_light_PL6 (hidden from here)","open paving (drawn from here)","behind bollard_mid, flowerbed_front, path_light_PL7, planting_bed_lower_right (hidden from here)","open paving (drawn from here)","behind tiered_planters (hidden from here)","corner under the tiered planters (hidden)","lower-step nosing past planter box A (drawn to the inverter)","C2_riser_base","C2_gland_on_underside_edge"],grid:["pylon_LL_insulator_bottom (W6 attachment)","chimney_right_edge_below_cap (W8 contact; W6 contact 4.5 px above)","chimney_right_edge_foot_on_garage_roof","chimney_front_foot_on_verge_tile_edge","verge_tile_edge_above_garage_front_corner","garage_front_corner_base","ground_turn_onto_middle_X_track","bundle_turn_into_C4_track_at_step_foot","C4_riser_base","C4_gland_on_underside_edge"],home:["C1_gland_on_underside_edge","C1_drop_below_gland","turn_under_inverter_bottom_left_corner","inverter_left_side_at_top (turn into the corner)","internal_corner_garage_wall_house_wall","house_wall_band_above_wall_light","wall_light_top (home end)"]}},Le=e=>!!e&&Number.isFinite(e.x)&&Number.isFinite(e.y),tt=(e,n)=>Array.isArray(e)&&e.length>=n&&e.every(Le)?e.map(t=>({x:t.x,y:t.y})):null,$=e=>!!e&&typeof e=="object"&&!Array.isArray(e),te=e=>typeof e=="number"&&Number.isFinite(e),V=(e,n)=>typeof n=="string"&&Object.prototype.hasOwnProperty.call(e,n),mi=["top-left","top-right","bottom-left","bottom-right","top-center","bottom-center"],bi=["top","bottom","left","right"],xo=(e,n)=>{if(!Array.isArray(e))return null;let t=[];for(let o of e){let r=$(o)&&typeof o.label=="string"?tt(o.points,n):null;if(!r)return null;t.push({label:o.label,points:r})}return t};function yo(e,n){if(!$(n))return e;let t={...e.anchors};for(let[p,f]of Object.entries($(n.anchors)?n.anchors:{}))!$(f)||!V(t,p)||(t[p]={x:te(f.x)?f.x:t[p].x,y:te(f.y)?f.y:t[p].y,label:typeof f.label=="string"?f.label:t[p].label});let o={...e.perspective};for(let[p,f]of Object.entries($(n.perspective)?n.perspective:{})){if(p==="__proto__")continue;let b=f;b&&Le(b.vp)?o[p]={vp:{x:b.vp.x,y:b.vp.y}}:b&&Array.isArray(b.field)&&b.field.length===6&&b.field.every(Number.isFinite)&&Array.isArray(b.size)&&b.size.length===2&&b.size.every(k=>Number.isFinite(k)&&k>0)&&(o[p]={field:[...b.field],size:[b.size[0],b.size[1]]})}let r={...e.power};for(let[p,f]of Object.entries($(n.power)?n.power:{})){let b=tt(f,2);b&&V(r,p)&&(r[p]=b)}let a={...e.buried};for(let p of Object.keys(a))r[p]!==e.power[p]&&delete a[p];let i=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isInteger)&&p[0]>=0&&p[0]<p[1];for(let[p,f]of Object.entries($(n.buried)?n.buried:{}))Array.isArray(f)&&V(r,p)&&(a[p]=f.filter(i).map(([b,k])=>[b,k]));let s=(p,f)=>{let b={...p};for(let[k,M]of Object.entries($(f)?f:{})){if(!$(M)||!V(e.cards,k))continue;let A=b[k]??e.cards[k];b[k]={at:Le(M.at)?{x:M.at.x,y:M.at.y}:A.at,align:mi.includes(M.align)?M.align:A.align}}return b},c={...e.info};for(let[p,f]of Object.entries($(n.info)?n.info:{})){if(!$(f)||!V(c,p))continue;let b=c[p],k={...b.port};if($(f.port)){let E=bi.includes(f.port.side)?f.port.side:b.port.side,m=E!==b.port.side||te(f.port.at);k.side=E,te(f.port.at)&&(k.at=f.port.at);for(let v of["x","y"])te(f.port[v])?k[v]=f.port[v]:(f.port[v]===null||m&&f.port[v]===void 0)&&delete k[v]}let M=Array.isArray(f.elbow)&&f.elbow.length===2&&f.elbow.every(E=>V(o,E))&&f.elbow[0]!==f.elbow[1]?[f.elbow[0],f.elbow[1]]:null,A=f.elbow===null?void 0:M??b.elbow;c[p]={card:V(e.cards,f.card)?f.card:b.card,port:k,...A?{elbow:A}:{},points:f.points===void 0?b.points:tt(f.points,1)??b.points}}let l={...e.bend};for(let[p,f]of Object.entries($(n.bend)?n.bend:{}))(V(e.power,p)||V(e.info,p))&&te(f)&&f>=0&&(l[p]=f);let u={...e.nodes};for(let[p,f]of Object.entries($(n.nodes)?n.nodes:{}))V(u,p)&&Array.isArray(f)&&f.every(b=>typeof b=="string")&&(u[p]=[...f]);let d=$(n.underside)?n.underside:{},h=Array.isArray(n.equipment)&&n.equipment.every(p=>$(p)&&typeof p.label=="string"&&["x","y","w","h"].every(f=>te(p[f])))?n.equipment.map(p=>({label:p.label,x:p.x,y:p.y,w:p.w,h:p.h})):e.equipment;return{canvas:e.canvas,perspective:o,anchors:t,underside:{from:Le(d.from)?{x:d.from.x,y:d.from.y}:e.underside.from,to:Le(d.to)?{x:d.to.x,y:d.to.y}:e.underside.to},power:r,buried:a,cards:s(e.cards,n.cards),cardsCompact:s(e.cardsCompact,n.cardsCompact),compactFrom:te(n.compactFrom)?n.compactFrom:e.compactFrom,info:c,bend:l,traces:xo(n.traces,2)??e.traces,obstacles:xo(n.obstacles,3)??e.obstacles,equipment:h,nodes:u}}var $e=Math.PI/180;function cn(e,n){let t;if("vp"in e)t=Math.atan2(e.vp.y-n.y,e.vp.x-n.x)/$e;else{let[o=0,r=0,a=0,i=0,s=0,c=0]=e.field,l=n.x/e.size[0],u=n.y/e.size[1];t=o+r*l+a*u+i*l*u+s*l*l+c*u*u}for(;t<=-90;)t+=180;for(;t>90;)t-=180;return t}function vo(e,n,t,o){let r={x:Math.cos(n*$e),y:Math.sin(n*$e)},a={x:Math.cos(o*$e),y:Math.sin(o*$e)},i=r.x*a.y-r.y*a.x;if(Math.abs(i)<1e-9)return null;let s=((t.x-e.x)*a.y-(t.y-e.y)*a.x)/i;return{x:e.x+r.x*s,y:e.y+r.y*s}}function wo(e,n,t,o,r){let a=r[n],i=r[o];if(!a||!i)return{x:t.x,y:t.y};let s=vo(e,cn(a,e),t,cn(i,t));for(let c=0;c<8&&s;c++){let l=vo(e,cn(a,{x:(e.x+s.x)/2,y:(e.y+s.y)/2}),t,cn(i,{x:(t.x+s.x)/2,y:(t.y+s.y)/2}));if(!l)break;let u=Math.hypot(l.x-s.x,l.y-s.y);if(s=l,u<.01)break}return s??{x:t.x,y:t.y}}var ot=13,xi=.866*ot,yi=.5*ot,vi=205,wi=262;function Eo(e,n,t=0){return{x:vi+(e-n)*xi,y:wi+(e+n)*yi-t*ot}}var _i={x0:-1,y0:-3,x1:7,y1:3,z:4.2,ridgeZ:6.6,ridgeY:0};var De={x0:5.3,x1:6.3,z0:1.25,z1:2.45,y:_i.y1},Sl=Eo(10.6,-4.8),El=(()=>{let e=Eo((De.x0+De.x1)/2,De.y,(De.z0+De.z1)/2);return{x:e.x+1,y:e.y+2}})();var _o=["solarMain","solarGarage","battery","grid","home"],ko=["solarInfoMain","solarInfoGarage","batteryInfo","gridInfo","homeInfo"],ki=["solar","grid","battery","home"],So={solar:{w:150,h:58},grid:{w:150,h:58},battery:{w:192,h:72},home:{w:140,h:54}},ln=10;function dn(e,n=3){if(e.length<2)return"";let t=i=>`${i.x.toFixed(1)} ${i.y.toFixed(1)}`,o=(i,s)=>Math.hypot(s.x-i.x,s.y-i.y),r=(i,s,c)=>{let l=o(i,s)||1;return{x:i.x+(s.x-i.x)*c/l,y:i.y+(s.y-i.y)*c/l}},a=`M ${t(e[0])}`;for(let i=1;i<e.length-1;i++){let s=e[i-1],c=e[i],l=e[i+1],u=Math.min(n,o(s,c)*.3,o(c,l)*.3);a+=` L ${t(r(c,s,u))} Q ${t(c)} ${t(r(c,l,u))}`}return a+=` L ${t(e[e.length-1])}`,a}function Si(e,n=[],t=3){let o=e.length-1,r=[],a=[],i=0;for(let[s,c]of[...n].sort((l,u)=>l[0]-u[0]))s<i||c>o||s>=c||(s>i&&r.push(dn(e.slice(i,s+1),t)),a.push(dn(e.slice(s,c+1),t)),i=c);return i<o&&r.push(dn(e.slice(i),t)),{drawn:r.join(" "),buried:a.join(" ")}}var Al=sn.anchors,Rl=sn.perspective;function Ei(e,n,t,o){let r=e.align.endsWith("left")?e.at.x:e.align.endsWith("right")?e.at.x-n:e.at.x-n/2,a=e.align.startsWith("top")?e.at.y:e.at.y-t;return{x:Math.max(ln,Math.min(o.width-ln-n,r)),y:Math.max(ln,Math.min(o.height-ln-t,a))}}function Pi(e,n){let t=Math.max(0,Math.min(1,n.at)),o=(r,a,i)=>Number.isFinite(r)?Math.max(a,Math.min(a+i,r)):a+i*t;return n.side==="top"?{x:o(n.x,e.x,e.w),y:e.y}:n.side==="bottom"?{x:o(n.x,e.x,e.w),y:e.y+e.h}:n.side==="left"?{x:e.x,y:o(n.y,e.y,e.h)}:{x:e.x+e.w,y:o(n.y,e.y,e.h)}}function rt(e,n){let t=yo(sn,n),o=e>=t.compactFrom,r={};for(let c of ki){let l=So[c].w*e,u=So[c].h*e,{x:d,y:h}=Ei(o&&t.cardsCompact[c]||t.cards[c],l,u,t.canvas);r[c]={x:d,y:h,w:l,h:u,port:{x:d+l/2,y:h+u/2}}}let a={},i=new Set;for(let c of ko){let l=t.info[c],u=r[l.card],d=Pi(u,l.port);i.has(l.card)||(u.port=d,i.add(l.card));let h=[d];l.elbow&&l.points.length&&h.push(wo(d,l.elbow[0],l.points[0],l.elbow[1],t.perspective)),h.push(...l.points),a[c]=h}for(let c of _o)a[c]=t.power[c];let s=t.underside;return{width:t.canvas.width,height:t.canvas.height,scale:e,pills:r,inverter:{x:(s.from.x+s.to.x)/2,y:(s.from.y+s.to.y)/2},underside:s,anchors:t.anchors,routes:a,bend:t.bend,buried:t.buried,paths:()=>Object.fromEntries(Object.keys(a).map(c=>{let l=ko.includes(c)?[...a[c]].reverse():a[c];return[c,dn(l,t.bend[c]??3)]})),spans:()=>Object.fromEntries(_o.map(c=>[c,Si(a[c],t.buried[c],t.bend[c]??3)])),routing:t}}function Po(e,n){let t=e.paths()[n],o=e.spans()[n];return o.buried?{track:t,drawn:o.drawn,duct:o.buried}:{track:t,drawn:t,duct:""}}var Cl=rt(2);var at={bright_summer_day:"00_bright_summer_day.png",soft_clear_day:"01_soft_clear_day.png",misty_morning:"02_misty_morning.png",golden_hour:"03_golden_hour.png",clear_night:"04_clear_night.png",rainy_day:"05_rainy_day.png",storm_night:"06_storm_night.png",winter_clear_day:"07_winter_clear_day.png",christmas_day:"08_christmas_day.png",christmas_night:"09_christmas_night.png"},pn=Object.keys(at);function it(e,n){return e===12||e===1&&n<=3}function Mi(e){return e.sunUp!==null?!e.sunUp:e.weather==="clear-night"?!0:e.hour<7||e.hour>=19}function Ai(e){return e.elevation===null||e.elevation<-6||e.elevation>15?!1:e.rising!==null?!e.rising:e.hour>=15}function st(e){let n=Mi(e),t=(e.weather??"").toLowerCase();return it(e.month,e.day)?n?"christmas_night":"christmas_day":!n&&(t==="snowy"||t==="snowy-rainy")?"winter_clear_day":n&&(t==="lightning"||t==="lightning-rainy"||t==="exceptional")?"storm_night":!n&&(t==="rainy"||t==="pouring")?"rainy_day":!n&&t==="fog"?"misty_morning":Ai(e)?"golden_hour":t==="clear-night"||n&&["sunny","partlycloudy","cloudy","windy",""].includes(t)||n?"clear_night":t==="partlycloudy"?"soft_clear_day":t==="sunny"||t==="windy"||t==="clear"?"bright_summer_day":"soft_clear_day"}function Mo(e){return e==="clear_night"||e==="storm_night"||e==="christmas_night"}var fn=/^[a-z][a-z0-9_]{0,40}$/,Ao=/^[a-z][a-z0-9_-]{0,31}$/;var Ri=["lightning","lightning-rainy","exceptional"],Ci=e=>Ri.includes((e??"").toLowerCase());function ct(e){return it(e.month,e.day)&&Ci(e.weather)?st({...e,month:6,day:15}):st(e)}var Fe=e=>pn.includes(e);function Ro(e,n){return Fe(e)?Mo(e):n.sunUp!==null?!n.sunUp:n.hour<7||n.hour>=19}function Co(e){return e.startsWith("christmas")?"christmas":null}var we=Object.freeze({version:1,name:"generic",select:ct});var Q=e=>!!e&&typeof e=="object"&&!Array.isArray(e),To=["anchors","cards","cardsCompact","info"],No=["perspective","power","buried","bend","nodes","underside"],Oo=["compactFrom","traces","obstacles","equipment"];function Io(e,n){if(!Q(e))return Q(n)?n:void 0;if(!Q(n))return e;let t={...e},o=e,r=n;for(let a of To){if(r[a]===void 0)continue;if(!Q(r[a])||!Q(o[a])){t[a]=r[a];continue}let i={...o[a]};for(let[s,c]of Object.entries(r[a]))s!=="__proto__"&&(i[s]=Q(c)&&Q(i[s])?{...i[s],...c}:c);t[a]=i}for(let a of No)r[a]!==void 0&&(t[a]=Q(r[a])&&Q(o[a])?{...o[a],...r[a]}:r[a]);for(let a of Oo)r[a]!==void 0&&(t[a]=r[a]);for(let a of Object.keys(r))!To.includes(a)&&!No.includes(a)&&!Oo.includes(a)&&(t[a]=r[a]);return t}function Lo(e){return e<640?"narrow":e<1e3?"mid":"wide"}function $o(e,n){return n==="auto"?e>=1600:n}var Ti=52,Ni=44,lt=8;function Do(e,n){return e==="side"&&n==="wide"?0:n==="narrow"?Ni:Ti}function Wo(e,n,t){return e==="side"||n==="garden"?t==="narrow"?340:t==="mid"?420:560:t==="wide"?270:t==="mid"?220:176}var ee=(e,n,t)=>n>t?n:Math.max(n,Math.min(t,e));function _e(e,n){return{x:e.pl+n.x*e.s,y:e.pt+n.y*e.s}}function Oi(e,n,t,o=1){let r=Math.max(e.w,e.h*n.width/n.height,e.w*o),a=r/n.width,i=n.height*a;return{pw:r,ph:i,s:a,pl:ee(e.w/2-t.x*a,e.w-r,0),pt:ee(e.h/2-t.y*a,e.h-i,0)}}function Ii(e,n){if(e==="garden")return null;if(e==="sky"){let a=n.anchors.main_pv.y;return{y0:a,y1:a}}let t=n.power.grid,o=t[t.length-1]?.y??n.anchors.inverter.y,r=n.anchors.battery_cabinet.y;return{y0:Math.min(r,o),y1:Math.max(r,o)}}var Li=.08;function hn(e,n,t,o,r){if(e==="garden"){let a=o.anchors,i={x:(a.house.x+a.battery_cabinet.x)/2,y:(a.house.y+a.battery_cabinet.y)/2},s=Oi(n,t,i,r==="narrow"?1.15:1);return r==="narrow"&&(s={...s,pl:ee(-.04*n.w,n.w-s.pw,0)}),{transform:s,stageH:n.h,rows:{y0:-s.pt/s.s,y1:(n.h-s.pt)/s.s}}}return dt(Ii(e,o),n,t)}function dt(e,n,t){let o=n.w/t.width,a=Math.max(e.y1-e.y0,0)/(1-2*Li),i=n.h;i/o<a&&(i=Math.ceil(a*o));let s=Math.min(t.height,i/o),c=(e.y0+e.y1)/2,l=ee(c-s/2,0,t.height-s);return{transform:{pw:n.w,ph:t.height*o,s:o,pl:0,pt:-l*o},stageH:i,rows:{y0:l,y1:l+s}}}function Fo(e,n,t){let o=Math.max(1,t.x1-t.x0),r=Math.max(1,t.y1-t.y0),a=Math.max(e.w/n.width,e.h/n.height),i=Math.max(a,Math.min(e.w/o,e.h/r,1)),s=n.width*i,c=n.height*i,l=(t.x0+t.x1)/2,u=(t.y0+t.y1)/2,d={pw:s,ph:c,s:i,pl:ee(e.w/2-l*i,e.w-s,0),pt:ee(e.h/2-u*i,e.h-c,0)};return{transform:d,stageH:e.h,rows:{y0:-d.pt/i,y1:(e.h-d.pt)/i}}}var gn=(e,n,t=0)=>e.x<n.x+n.w+t&&n.x<e.x+e.w+t&&e.y<n.y+n.h+t&&n.y<e.y+e.h+t,Uo=e=>({x:e.x+e.w/2,y:e.y+e.h/2});function Go(e,n,t,o,r=220,a){let i=_e(n,t.battery_cabinet),s=e.h-o-lt-r,c={x:ee(i.x-r/2,8,e.w-8-r),y:ee(i.y-r/2,8,s),w:r,h:r};if(a&&gn(c,a,4)){let l=a.y+a.h+8;return l<=s?{...c,y:l}:{...c,x:ee(a.x+a.w+8,8,e.w-8-r)}}return c}function Ho(e,n,t){return e==="gentle"&&n!=="narrow"&&t}var Ue=(e,n,t)=>({narrow:e,mid:n,wide:t}),Ge={full:{kind:"cover",heights:Ue(340,420,560),routes:"all",dimByDefault:!1,compactChip:!1},battery:{kind:"fit",heights:Ue(300,380,520),routes:["battery","grid"],dimByDefault:!0,compactChip:!1},grid:{kind:"band",heights:Ue(176,230,270),routes:["grid","battery"],dimByDefault:!0,compactChip:!1},solar:{kind:"band",heights:Ue(190,240,300),routes:["solarMain","solarGarage"],dimByDefault:!0,compactChip:!1},panorama:{kind:"band",heights:Ue(150,190,240),routes:"all",dimByDefault:!1,compactChip:!0}},Bo=(e,n)=>Ge[e].heights[n],$i=330,mn=70,Ko=100,zo=50,ke=(e,n,t)=>Math.max(n,Math.min(t,e));function Di(e,n,t){if(e==="full")return null;if(t)return t;let{width:o,height:r}=n.canvas,a=n.anchors,i=(s,c)=>({x0:0,x1:o,y0:ke(s,0,r),y1:ke(c,0,r)});switch(e){case"battery":{let s=[a.battery_cabinet,a.inverter,...n.power.battery],c=s.map(u=>u.x),l=s.map(u=>u.y);return{x0:ke(Math.min(...c)-mn,0,o),x1:ke(Math.max(...c)+mn,0,o),y0:ke(Math.min(...l)-mn,0,r),y1:ke(Math.max(...l)+mn,0,r)}}case"grid":{let s=n.power.grid[n.power.grid.length-1]?.y??a.inverter.y,c=Math.min(a.battery_cabinet.y,s),l=Math.max(a.battery_cabinet.y,s),u=a.pylon_light.y;return Math.max(l,u)-Math.min(c,u)<=$i&&(c=Math.min(c,u),l=Math.max(l,u)),i(c,l)}case"solar":return i(a.main_pv.y-Ko,a.main_pv.y+Ko);case"panorama":{let s=(a.main_pv.y+a.house.y)/2;return i(s-zo,s+zo)}}}function Vo(e,n,t,o,r,a){let i=Di(e,o,a);return i?Ge[e].kind==="fit"?Fo(n,t,i):dt({y0:i.y0,y1:i.y1},n,t):hn("garden",n,t,o,r)}function jo(e,n){if(!e)return[];let t=Ge[e];return!(n??t.dimByDefault)||t.routes==="all"?[]:["solarMain","solarGarage","battery","grid","home"].filter(a=>!t.routes.includes(a))}var Wi=Object.freeze({changeAtMin:0,deltaMin:0});var Kl=Object.freeze({owner:3,intelligence:2,native:1});var S=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),Yo={"charge.targetSoc":{label:"Charge target",unit:"%",min:S.chargeTargetMin,max:S.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:S.bufferMin,max:S.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:S.chargePowerMin,max:S.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:S.stopSocMin,max:S.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:S.exportPowerMin,max:S.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:S.exportDurationMin,max:S.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:S.reserveMin,max:S.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:S.reserveMin,max:S.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},Ui=Object.freeze(Object.keys(Yo));var Xl=1440/5;var ut={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},rd=Object.freeze({hold_battery:ut.hold_cap.max,skip_tonight:ut.skip_cap.max,prepare_power_cut:ut.cut_cap.max}),ad=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"});var zi=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],id=Object.freeze(zi.map(e=>Object.freeze({...e})));var Vi=60,vd=Object.freeze({targetMin:10,targetMax:100,bufferMin:S.bufferMin,bufferMax:S.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),ji="max_charge_power_effective",wd=Object.freeze({name:ji,kind:"SETPOINT_BOUND",authoritativeW:S.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var _d=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:S.chargePowerMin,maxW:S.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:S.chargePowerMin,maxW:S.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:S.chargePowerMin,maxW:S.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:S.chargePowerMin,maxW:S.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var Yi=Object.freeze({stepW:100,minW:S.chargePowerMin,hardMaxW:S.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:S.chargePowerMax,setpointOvershoot:1}),kd=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),Xi=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),Jo={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function Zi(){let e={},n={...Yi,...Xi,targetSocPct:"owner setting",bufferMin:Vi,gridImportLimitW:"owner setting or unknown"};for(let t of Object.keys(Jo)){let o=Jo[t];e[t]=Object.freeze({kind:o[0],value:n[t],replacedBy:o[1]})}return Object.freeze(e)}var Sd=Zi(),Ed=2*1440;var Kd=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"});var qi=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;function R(e,n){if(!n)return null;let t=e[n]?.state;return typeof t!="string"||t===""||t==="unavailable"||t==="unknown"?null:t}function he(e,n){let t=R(e,n);if(t===null)return null;let o=t.trim();if(!qi.test(o))return null;let r=Number(o);return Number.isFinite(r)?r:null}function bn(e){if(e===null||!Number.isFinite(e))return null;let n=Math.abs(e);return Math.round(n)>=1e3?{value:(n/1e3).toFixed(1),unit:"kW"}:{value:String(Math.round(n)),unit:"W"}}function Se(e){return e===null||!Number.isFinite(e)?null:e.toFixed(1)}function Qo(e){return e===null||!Number.isFinite(e)?null:`${e.toFixed(1)}p`}function ge(e,n){let t=new Intl.DateTimeFormat("en-GB",{timeZone:n,hour12:!1,year:"numeric",month:"short",day:"numeric",hour:"2-digit",minute:"2-digit",weekday:"short"}),o={};for(let i of t.formatToParts(new Date(e)))o[i.type]=i.value;let r=new Intl.DateTimeFormat("en-GB",{timeZone:n,month:"numeric"}),a=Number(r.format(new Date(e)));return{y:Number(o.year),mo:a,d:Number(o.day),h:Number(o.hour)%24,mi:Number(o.minute),weekday:o.weekday??"",month:o.month??""}}var xn=e=>`${String(e.h).padStart(2,"0")}:${String(e.mi).padStart(2,"0")}`,er=e=>`${e.weekday} ${e.d} ${e.month}`;function pt(e,n){if(e===null)return null;let t=e.trim();if(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})$/.test(t)){let d=Date.parse(t);return Number.isFinite(d)?d:null}let o=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/.exec(t);if(!o)return null;let[r,a,i,s,c,l]=[Number(o[1]),Number(o[2]),Number(o[3]),Number(o[4]),Number(o[5]),Number(o[6]??0)],u=Date.UTC(r,a-1,i,s,c,l);for(let d=0;d<2;d++){let h=ge(u,n),p=Date.UTC(h.y,h.mo-1,h.d,h.h,h.mi,0),f=Date.UTC(r,a-1,i,s,c,0);u+=f-p}return u}var Ji=(e,n=60)=>e.replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim().slice(0,n);function Qi(e,n){let t=R(e,n.health);if(t!=="healthy"&&t!=="attention"&&t!=="partial")return null;let o=(n.health?e[n.health]?.attributes:void 0)??{},r=typeof o.count=="number"&&Number.isFinite(o.count)&&o.count>0?Math.round(o.count):void 0,a=typeof o.first=="string"&&o.first.trim()?Ji(o.first):void 0;return{word:t,count:r,first:a}}function es(e,n,t,o,r){let a=x.nav,i=d=>{let h=n?R(e,n[d]):null;return h==="on"?"on":h==="off"?"off":null},s=i("gentle_active"),c=i("free_power_active"),l=i("dump_active");if(s==="on")return{line:a.mastersGentle,accent:"gentle"};if(c==="on"){let d=pt(R(e,t.free_power_ends_at),r),h=d===null?null:Math.max(0,Math.round((d-o)/6e4));return{line:h===null?a.mastersFreePowerNoTime:D(a.mastersFreePower,{min:h}),accent:"free"}}if(l==="on")return{line:a.mastersDumpRunning,accent:"dump"};let u=n?R(e,n.plan_export_hold):null;if(u!==null&&u!=="clear"){let d=n?e[n.plan_export_hold]?.attributes?.held_by:void 0,p=(Array.isArray(d)?d.map(String):typeof d=="string"?d.split(/[,;]/).map(f=>f.trim()):[]).map(f=>x.heldNames[f.toUpperCase()]).filter(f=>!!f);return{line:D(a.mastersHeld,{reason:p.length?p.join(", "):x.heldGeneric}),accent:"warn"}}if(R(e,t.dump_armed)==="on"){let d=pt(R(e,t.dump_start),r);return{line:d===null?a.mastersDumpArmedNoTime:D(a.mastersDumpArmed,{time:xn(ge(d,r))}),accent:"dump"}}return s==="off"&&c==="off"&&l==="off"?{line:a.mastersIdle,accent:"free"}:{line:a.mastersUnknown,accent:"neutral"}}function ns(e,n){let t=x.nav,o=n?R(e,n.intent_status):null;if(o===null)return{line:t.strategyUnknown,accent:"neutral"};let r=o.toUpperCase();if(r==="VALID"){let a=n?Number(R(e,n.intent_target)):NaN;return Number.isFinite(a)&&a>=0&&a<=100?{line:D(t.strategyAdvice,{pct:Math.round(a)}),accent:"gentle"}:{line:t.strategyNone,accent:"gentle"}}return r==="STALE"||r==="EXPIRED"?{line:t.strategyStale,accent:"warn"}:{line:t.strategyNone,accent:"neutral"}}function ts(e){let n=x.nav;return e===null?{line:n.healthUnknown,accent:"neutral"}:e.word==="healthy"?{line:n.healthOk,accent:"ok"}:e.word==="partial"?{line:n.healthPartial,accent:"warn"}:{line:e.first?D(n.healthAttention,{count:e.count??1,first:e.first}):D(n.healthAttentionNoName,{count:e.count??1}),accent:"warn"}}function nr(e,n,t,o,r,a){let i={...Qt,...t.paths??{}},s=es(e,n,t,o,r),c=ns(e,n),l=ts(a?a(e):Qi(e,t));return[{key:"masters",title:x.nav.masters.title,line:s.line,accent:s.accent,icon:"swap",href:i.masters},{key:"strategy",title:x.nav.strategy.title,line:c.line,accent:c.accent,icon:"sparkle",href:i.strategy},{key:"history",title:x.nav.history.title,line:x.nav.history.line,accent:"import",icon:"chart",href:i.history},{key:"health",title:x.nav.health.title,line:l.line,accent:l.accent,icon:"heart",href:i.health}]}var me=5;function yn(e,n,t){if(n===null)return{id:e,magnitudeW:null,idle:!1,unknown:!0,reversed:!1};let o=Math.abs(n);return{id:e,magnitudeW:o,idle:o<me,unknown:!1,reversed:t&&n<0}}function tr(e){return[yn("solar",e.solarW===null?null:Math.max(0,e.solarW),!1),yn("battery",e.batteryW,!0),yn("grid",e.gridW,!0),yn("home",e.homeW===null?null:Math.max(0,e.homeW),!1)]}function or(e){return e===null?"unknown":e>=me?"discharging":e<=-me?"charging":"idle"}var os=40;function rr(e,n){let t=s=>he(e,s),o=t(n.solar),r=t(n.house),a=t(n.battery_soc),i=R(e,n.grid_outage);return{solarW:o===null?null:Math.max(0,o),houseW:r===null?null:Math.max(0,r),batteryW:t(n.battery_power),socPct:a===null||a<0||a>100?null:a,gridW:t(n.grid_power),gridConnected:i==="on"?!0:i==="off"?!1:null,forecastTodayKwh:t(n.solar_forecast_today),forecastTomorrowKwh:t(n.solar_forecast_tomorrow)}}function ar(e){return e.gridConnected===!1?"outage":e.gridW===null?"unknown":Math.abs(e.gridW)<=os?"flat":e.gridW>0?"importing":"exporting"}function ir(e){return or(e.batteryW)}function sr(e,n){let t=o=>!!n&&R(e,n[o])==="on";return{gentle:t("gentle_active"),free:t("free_power_active"),dump:t("dump_active")}}var rs=50,cr={battery:5,grid:4,home:3,forecast:3,solar:2},as=["solar","home"],_n={text:x.pins.none,unit:null};function vn(e){let n=bn(e);return n?{text:n.value,unit:n.unit}:_n}var He=(e,n,t,o)=>[e+":",n.unit?`${n.text} ${n.unit}`:n.text,t?`, ${t}`:"",o?`. ${o}`:""].join(" ").replace(/\s+,/g,",").replace(/ \./g,".").replace(/:\s+/,": ").trim();function lr(e,n,t){let o=[],r=x.pins;if(e==="history")return o;if(e==="strategy"){if(t.forecast){let i=Se(n.forecastTodayKwh),s=Se(n.forecastTomorrowKwh),c=i===null?_n:{text:i,unit:r.unitKwh},l=i===null?r.notReporting:s===null?null:`${r.forecastTomorrow} ${s} ${r.unitKwh}`;o.push({key:"forecast",anchor:"main_pv",tone:"solar",icon:"forecast",label:r.forecast,value:c,sub:l,detail:null,kind:r.kindForecast,idle:i===null,unknown:i===null,ring:null,aria:He(r.forecast,c,l,r.kindForecast)})}return o}let a=e==="home"||e==="gentle";if(t.battery){let i=n.batteryW,s=ir(n),c=i===null?_n:vn(i),l=s==="unknown"?r.notReporting:s==="charging"?r.batteryCharging:s==="discharging"?r.batteryDischarging:r.batteryHolding;o.push({key:"battery",anchor:"battery_cabinet",tone:"battery",icon:"battery",label:r.battery,value:c,sub:l,detail:n.socPct===null?null:`${Math.round(n.socPct)} ${r.unitPct}`,kind:null,idle:s==="idle"||s==="unknown",unknown:i===null,ring:n.socPct===null?null:{pct:n.socPct},aria:He(r.battery,c,l,n.socPct===null?null:`${Math.round(n.socPct)} ${r.unitPct}`)})}if(t.grid){let i=ar(n),s="import",c=vn(n.gridW),l=null,u=null;i==="outage"?(s="alert",c={text:r.gridOutageValue,unit:null},l=r.gridOutageSub):i==="unknown"?(s="warn",c=_n,l=r.gridUnknownSub,u=r.gridUnknownDetail):i==="importing"?l=r.gridImporting:i==="exporting"?(s="export",l=r.gridExporting):l=r.gridNoFlow,o.push({key:"grid",anchor:"pylon_light",tone:s,icon:"pylon",label:r.grid,value:c,sub:l,detail:u,kind:null,idle:i==="flat"||i==="unknown",unknown:i==="unknown",ring:null,aria:He(r.grid,c,l,u)})}if(a&&t.house){let i=vn(n.houseW),s=n.houseW===null,c=s?r.notReporting:null;o.push({key:"home",anchor:"house",tone:"house",icon:"home",label:r.home,value:i,sub:c,detail:null,kind:null,idle:s,unknown:s,ring:null,aria:He(r.home,i,c,null)})}if(a&&t.solar){let i=vn(n.solarW),s=n.solarW===null,c=n.solarW!==null&&n.solarW<5,l=s?r.notReporting:c?r.solarIdle:null;o.push({key:"solar",anchor:"main_pv",tone:"solar",icon:"sun",label:r.solar,value:i,sub:l,detail:null,kind:null,idle:s||(n.solarW??0)<=rs,unknown:s,ring:null,aria:He(r.solar,i,l,null)})}return o}function is(e,n){let t=n==="narrow",o=t?26:32,r=t?16:20,a=t?14:19,i=(e.value.text.length+(e.value.unit?e.value.unit.length*.7:0))*r*.58,s=Math.max(e.label.length*6.6,(e.sub?.length??0)*6.4),c=e.ring?48:0,l=Math.ceil(a+o+(t?6:8)+Math.max(i,s)+c),u=Math.ceil((t?10:14)+Math.max(o,14+r*1.1+(e.sub?13:0)));return{w:Math.min(l,t?190:260),h:u}}function dr(e,n,t,o=!1){let r=n==="narrow",a=r&&t||o,i=r?10:14,s=r?10:14,c=Math.max(r?120:160,Math.ceil(e.length*(r?8.8:11.8)+(r?24:32))),l=a?50:r?66:88;return{x:i,y:s,w:Math.min(c,r?240:320),h:l,compact:a}}var ur=4,wn=15,ss=["battery_cabinet","pylon_light"],cs=[0,6,-6,12,-12,18,-18,24,-24],F=(e,n,t)=>n>t?n:Math.max(n,Math.min(t,e));function ls(e,n,t,o,r,a){let{w:i,h:s}=n,c=r.x,l=r.x+r.w-i,u=r.y,d=r.y+r.h-s;if(o.cls==="narrow")switch(e.key){case"solar":case"forecast":return{x:l,y:u,w:i,h:s};case"grid":return{x:l,y:d,w:i,h:s};case"battery":return{x:c,y:d,w:i,h:s};case"home":return{x:c,y:F(a?a.y+a.h+ur*2:u+60,u,d),w:i,h:s}}switch(e.key){case"home":return{x:F(t.x-i/2,c,l),y:F(t.y+14,u,d),w:i,h:s};case"solar":return{x:F(t.x-i/2,c,l),y:F(t.y-s-46,u,d),w:i,h:s};case"forecast":return{x:F(t.x-i/2,c,l),y:F(t.y-s-72,u,d),w:i,h:s};case"battery":return{x:F(t.x-i/2,c,l),y:F(t.y+30,u,d),w:i,h:s};case"grid":return{x:F(t.x-i-20,c,l),y:F(t.y+8,u,d),w:i,h:s}}}function pr(e,n){let t=n.margin??8,o=n.stage.h-n.lip-lt,r={x:t,y:t,w:n.stage.w-2*t,h:Math.max(0,o-t)},a=[],i=[],s=n.obstacles[0]??null,c=[...e].sort((h,p)=>cr[p.key]-cr[h.key]),l=()=>[...n.obstacles,...a.map(h=>h.box)],u=n.cls==="narrow"?ss.map(h=>{let p=_e(n.transform,n.anchors[h]);return{x:p.x-wn,y:p.y-wn,w:2*wn,h:2*wn}}):[],d=(h,p=!1)=>h.x>=r.x&&h.y>=r.y&&h.x+h.w<=r.x+r.w&&h.y+h.h<=r.y+r.h&&!l().some(f=>gn(h,f,ur))&&!(p&&u.some(f=>gn(h,f)));for(let h of c){let p=n.sizes?.[h.key]??is(h,n.cls),f=_e(n.transform,n.anchors[h.anchor]),b=ls(h,p,f,n,r,s),k=Uo(b),M=k.x-f.x,A=k.y-f.y,E=Math.hypot(M,A);E<1e-6?(M=0,A=-1):(M/=E,A/=E);let m=null,v=h.key==="battery"||h.key==="grid";for(let P of cs){let O={...b,x:b.x+M*P,y:b.y+A*P};if(d(O,v)){m={key:h.key,box:O,moved:Math.abs(P),anchorAt:f,forced:!1};break}}if(!m&&!as.includes(h.key)&&h.key!=="forecast"){let P=re=>{let H=null,K=1/0;for(let W=r.y;W+p.h<=r.y+r.h+.001;W+=4)for(let j=r.x;j+p.w<=r.x+r.w+.001;j+=4){let Y={x:j,y:W,w:p.w,h:p.h};if(!d(Y,re))continue;let C=Math.hypot(j-b.x,W-b.y);C<K&&(K=C,H=Y)}return H?{box:H,d:K}:null},O=P(v)??(v?P(!1):null);m=O?{key:h.key,box:O.box,moved:O.d,anchorAt:f,forced:!1}:{key:h.key,box:{...b,x:F(b.x,r.x,r.x+r.w-p.w),y:F(b.y,r.y,r.y+r.h-p.h)},moved:0,anchorAt:f,forced:!0}}m?a.push(m):i.push(h.key)}return{placed:a,dropped:i,floor:o}}function fr(e,n){return n?e.filter(t=>n.includes(t.key)||t.key==="grid"&&(t.tone==="alert"||t.tone==="warn")):e}var hr=e=>D(x.ringLabel,{pct:Math.round(e)}),gr=e=>D(x.ringAria,{pct:Math.round(e)});var ds={home:["dongle","ceiling","timer"],gentle:["dongle","timer","reserve"],masters:["dongle","ceiling","timer"],strategy:[],history:[]};function us(e){let n=x.protections.ceiling,t=e.config.import_trusted,o=t?R(e.states,t)==="on":null,r="";if(o===!1)r=n.untrusted;else if(o===!0){let a=e.readings.gridW===null?null:bn(Math.max(0,e.readings.gridW));r=a?D(n.live,{amount:`${a.value} ${a.unit}`}):n.untrusted}return{key:"ceiling",tone:"import",icon:"bolt",title:n.title,text:r}}function ps(e){let n=x.protections.timer,t=e.deadmanId?R(e.states,e.deadmanId):null,o=t==="on"?n.armed:t==="off"?n.notArmed:n.cannotCheck;return{key:"timer",tone:"warn",icon:"clock",title:n.title,text:`${n.text} ${o}`}}function fs(e){let n=x.protections.reserve,t=he(e.states,e.config.reserve);return{key:"reserve",tone:"info",icon:"gauge",title:t!==null&&t>=0&&t<=100?D(n.titleWithValue,{pct:Math.round(t)}):n.titleNoValue,text:n.text}}function mr(e,n){return ds[e].map(t=>{switch(t){case"dongle":return{key:"dongle",tone:"ok",icon:"shieldcheck",title:x.protections.dongle.title,text:x.protections.dongle.text};case"ceiling":return us(n);case"timer":return ps(n);case"reserve":return fs(n)}})}var yr=6e3,hs=2.4,gs=.45,br=2.6,vr=15,kn=4,ms=9,ft=2.7,bs=5.4,ht=2.6,xs=3.3,ys=.6,xr=5.5,gt=3.1,vs=4.9;function ws(e){if(!(e>me))return 0;let n=Math.log(e/me)/Math.log(yr/me),t=Math.min(1,Math.max(0,n));return Math.pow(t,hs)}function _s(e){return e<750?1:e<3e3?2:e<6e3?3:4}var ks={intensity:0,moving:!1,dashDurationS:0,dashLen:kn,gapLen:vr-kn,packetWidthPx:ft,baseWidthPx:ht,packetOpacity:0,glowPx:0,ballCount:0,ballDurationS:0,ballRadiusPx:gt};function wr(e,n){if(e.unknown||e.idle||n||e.magnitudeW===null)return ks;let t=e.magnitudeW,o=ws(t),r=Math.min(1,t/yr),a=kn+o*(ms-kn);return{intensity:o,moving:!0,dashDurationS:br-o*(br-gs),dashLen:a,gapLen:vr-a,packetWidthPx:ft+o*(bs-ft),baseWidthPx:ht+r*(xs-ht),packetOpacity:.62+o*.36,glowPx:1.6+o*2.4,ballCount:_s(t),ballDurationS:xr-o*(xr-ys),ballRadiusPx:gt+o*(vs-gt)}}var Ss=625;function _r(e,n){return Math.max(.35,e.ballDurationS*n/Ss)}var Es=50,Ps=74,Ms=.1,As={solarMain:"solar",solarGarage:"solar",battery:"battery",grid:"grid",home:"home"};function Rs(e){let n=0;for(let t=1;t<e.length;t++)n+=Math.hypot(e[t].x-e[t-1].x,e[t].y-e[t-1].y);return n}function Cs(e,n){return e==="solar"?"--ecco-solar":e==="battery"?"--ecco-battery":e==="home"?"--ecco-house":n.reversed?"--ecco-export":"--ecco-import"}function kr(e,n,t){let o=tr({solarW:n.solarW,batteryW:n.batteryW,gridW:n.gridW,homeW:n.houseW}),r=new Map(o.map(s=>[s.id,s])),a=["solarMain","solarGarage","battery","grid","home"],i=[];for(let s of a){if(t.hide?.includes(s))continue;let c=!t.stopped&&!!t.dim?.includes(s),l=As[s],u=r.get(l);s==="solarGarage"&&(u={id:"solar",magnitudeW:null,idle:!0,unknown:!1,reversed:!1});let d=Rs(e.routes[s]),h=Po(e,s),p=Cs(l,u),f=u.magnitudeW;if(t.stopped){i.push({key:s,flow:l,colour:p,d:h.drawn,state:"dead",reversed:!1,magnitudeW:f,cycleS:null,lengthPlatePx:d,dim:c});continue}let b=wr(u,!1),k=b.moving&&f!==null&&f>Es,M=null;if(k&&d>0&&t.scale>0){let A=_r(b,d);M=Math.min(12,Math.max(Ms,Ps*A/(d*t.scale)))}i.push({key:s,flow:l,colour:p,d:h.drawn,state:k?"moving":"idle",reversed:k?u.reversed:!1,magnitudeW:f,cycleS:M,lengthPlatePx:d,dim:c})}return i}var Ts={bright_summer_day:"day",soft_clear_day:"day",golden_hour:"day",misty_morning:"overcast",rainy_day:"overcast",clear_night:"night",storm_night:"night",winter_clear_day:"winter",christmas_day:"christmas",christmas_night:"christmas"};function mt(e,n){return n.media&&!e.pack&&!e.media?{...e,media:n.media}:e}function Ns(e,n){if(e.select)try{let t=e.select(n);if(typeof t=="string"&&fn.test(t))return t}catch{}return ct(n)}function Sr(e,n,t,o,r=we){let a=ge(t,o),i=n.sun?e[n.sun]:void 0,s=n.sun?R(e,n.sun):null,c=typeof i?.attributes?.elevation=="number"?i.attributes.elevation:null,l=typeof i?.attributes?.rising=="boolean"?i.attributes.rising:null,u=n.weather?R(e,n.weather)??void 0:void 0,d={month:a.mo,day:a.d,sunUp:s==="above_horizon"?!0:s==="below_horizon"?!1:null,elevation:c,rising:l,weather:u,hour:a.h},h=mt(n,r).media,f=(n.force&&(pn.includes(n.force)||h&&n.force in h)?n.force:null)??Ns(r,d),b=Ro(f,d);if(r.night&&!Fe(f))try{b=!!r.night(f)}catch{}return{key:f,night:b,moonPhase:n.sun?Ls(t):null,season:Co(f)}}var Os=Date.UTC(2e3,0,6,18,14),Is=29.530588853;function Ls(e){let t=(e-Os)/864e5/Is%1;return t<0?t+1:t}var $s=e=>e.startsWith("/")||/^[a-z]+:/i.test(e);function Er(e,n){let t=Fe(e)?Ts[e]:void 0;if(n.media){let o=n.media[e]??(t?n.media[t]:void 0);if(o)return{kind:"media",id:o,key:e}}if(n.pack){let o=n.plates?.[e]??(t?n.plates?.[t]:void 0)??(Fe(e)?at[e]:void 0);if(!o)return null;let r=n.pack.endsWith("/")?n.pack:`${n.pack}/`;return{kind:"pack",url:$s(o)?o:r+o,key:e}}return null}var wt={};Ga(wt,{AUTOMATION_OFF_CHIP:()=>Vr,BASIS_TEXT:()=>Hr,BLOCKER_TEXT:()=>Dr,DEFAULT_TITLE:()=>Fs,DOWN:()=>Cr,END_LINK_TEXT:()=>Xr,ENTITY_KEYS:()=>vt,F4_DEBOUNCE_MS:()=>Hs,F4_PENDING_MS:()=>Gs,HIDEABLE_CHIPS:()=>Ar,INHIBIT_TEXT:()=>Ur,LEVELS:()=>Ys,LEVEL_LABEL:()=>jr,MAX_TEXT:()=>Us,POSTURE_LABEL:()=>zr,POSTURE_TEXT:()=>Br,REQUIRED_KEYS:()=>Mr,SAFETY_BLOCKERS:()=>Wr,SESSION_GRACE_MS:()=>Yr,TAG:()=>Ds,VERSION:()=>Ws,WATCHED_INPUTS:()=>Fr,basisText:()=>Kr,blockerText:()=>Mn,buttonAvailable:()=>Nr,buttonStatePressable:()=>Vs,clean:()=>U,deriveStatus:()=>Xs,deriveTonight:()=>Jr,endClockText:()=>$r,esc:()=>Bs,f4StateText:()=>qr,gridWord:()=>Zr,inhibitText:()=>Gr,leftText:()=>Lr,listText:()=>xt,parseSessionEnd:()=>Ir,parseTime:()=>En,readEntity:()=>Tr,sessionTimes:()=>yt,tokens:()=>An,validateConfig:()=>zs,windowText:()=>Or});var Ds="ecco-status-strip-card",Ws="0.3.0",Fs="ECCO status",Us=200,Gs=15e3,Hs=1e3,vt=Object.freeze(["recovery_latch","recovery_banner","recovery_status","f4_state","f4_button","deadman_armed","gentle_active","free_power_active","dump_active","free_power_ends_at","dump_ends_at","readiness","readiness_blockers","target_soc","target_basis","window_start","window_end","auto_status","start_inhibit","alert_active","plan_export_hold","intent_status","intent_target","planned_stop_owed","baseline_tick_overdue","grid_connected"]),Mr=Object.freeze(["recovery_latch","f4_button"]),Ar=Object.freeze(["tonight","intent"]),Ks=/^[a-z_]+\.[a-z0-9_]+$/,Rr=/^\/(?!\/)[A-Za-z0-9_\-./]*$/;function zs(e){let n=[];if(!e||typeof e!="object")return{ok:!1,errors:["The card needs a configuration."]};let t=e.entities;if(!t||typeof t!="object"||Array.isArray(t))return{ok:!1,errors:["The card needs an entities mapping."]};for(let o of Mr)(typeof t[o]!="string"||!t[o])&&n.push(`entities.${o} is required.`);for(let[o,r]of Object.entries(t))vt.includes(o)?(typeof r!="string"||!Ks.test(r))&&n.push(`entities.${o} must be an entity id.`):n.push(`entities.${o} is not a known key.`);return typeof t.f4_button=="string"&&!t.f4_button.startsWith("button.")&&n.push("entities.f4_button must be a button entity."),e.f4_always!==void 0&&typeof e.f4_always!="boolean"&&n.push("f4_always must be true or false."),e.end_path!==void 0&&(typeof e.end_path!="string"||!Rr.test(e.end_path)||e.end_path.includes(".."))&&n.push("end_path must be a dashboard path such as /ecco-production/ecco-charge-export."),e.theme!==void 0&&!["auto","light","dark"].includes(e.theme)&&n.push("theme must be auto, light or dark."),e.surface!==void 0&&!["flat","scene","dock"].includes(e.surface)&&n.push("surface must be flat, scene or dock."),e.perf!==void 0&&!["auto","low","full"].includes(e.perf)&&n.push("perf must be auto, low or full."),e.motion!==void 0&&!["auto","off"].includes(e.motion)&&n.push("motion must be auto or off."),e.hide_chips!==void 0&&(!Array.isArray(e.hide_chips)||e.hide_chips.some(o=>!Ar.includes(o)))&&n.push("hide_chips must be a list of tonight and intent."),{ok:n.length===0,errors:n}}var Cr=Object.freeze(["unknown","unavailable"]),Bs=e=>String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");function U(e,n=200){let t=String(e??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return t.length>n?`${t.slice(0,n-3)}...`:t}function Tr(e,n,t){let o=e.entities&&e.entities[t]?e.entities[t]:null;if(!o)return{id:null,configured:!1,missing:!0,down:!0,state:null,attrs:{},on:!1};let r=n(o);if(!r||r.state===void 0||r.state===null)return{id:o,configured:!0,missing:!0,down:!0,state:null,attrs:{},on:!1};let a=String(r.state),i=Cr.includes(a);return{id:o,configured:!0,missing:!1,down:i,state:a,attrs:r.attributes||{},on:!i&&a==="on"}}function Nr(e){return!!e&&e.configured===!0&&e.missing!==!0&&e.state!=="unavailable"}function Vs(e){return!!e&&e.state!==void 0&&e.state!==null&&String(e.state)!=="unavailable"}var An=e=>String(e||"").split(/[,;]/).map(n=>n.trim()).filter(Boolean);function En(e){if(typeof e!="string"||!e)return null;let n=Date.parse(e);return Number.isFinite(n)?n:null}function Ke(e,n){let t=new Intl.DateTimeFormat("en-GB",{timeZone:n,hour12:!1,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short"}),o={};for(let r of t.formatToParts(new Date(e)))o[r.type]=r.value;return{y:+o.year,mo:+o.month,d:+o.day,h:+o.hour%24,mi:+o.minute,wd:o.weekday}}var Pn=e=>Math.floor(Date.UTC(e.y,e.mo-1,e.d)/864e5),Ee=e=>`${String(e.h).padStart(2,"0")}:${String(e.mi).padStart(2,"0")}`;function Or(e,n,t,o="UTC"){if(e===null||n===null)return null;let r=Ke(e,o),a=Ke(n,o),i=Ke(t,o);if(t>=e&&t<n)return`now until ${Ee(a)}`;if(n<=t)return`last window ended ${Ee(a)}`;let s=Pn(r)-Pn(i),c;return s===0?c="today":s===1&&i.h>=12&&r.h<12?c="tonight":s===1?c="tomorrow":c=`${r.wd} ${r.d}/${String(r.mo).padStart(2,"0")}`,`${c} ${Ee(r)} to ${Ee(a)}`}function bt(e,n){if(typeof e!="number"||!Number.isFinite(e))return null;try{let t=new Intl.DateTimeFormat("en-GB",{timeZone:n,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"}),o={};for(let a of t.formatToParts(new Date(e)))a.type!=="literal"&&(o[a.type]=Number(a.value));let r={y:o.year,mo:o.month,d:o.day,h:o.hour,mi:o.minute,s:o.second};return Object.values(r).every(a=>Number.isFinite(a))?r:null}catch{return null}}var Sn=e=>Date.UTC(e.y,e.mo-1,e.d,e.h,e.mi,e.s),js=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function Ir(e,n="UTC"){if(typeof e!="string")return null;let t=e.trim(),o=js.exec(t);if(!o)return/(?:[zZ]|[+-]\d{2}:?\d{2})$/.test(t)&&/^\d{4}-\d{2}-\d{2}T/.test(t)?En(t):null;let r={y:+o[1],mo:+o[2],d:+o[3],h:+o[4],mi:+o[5],s:+o[6]};if(r.mo<1||r.mo>12||r.d<1||r.d>31||r.h>23||r.mi>59||r.s>59)return null;let a=Sn(r);if(!Number.isFinite(a))return null;let i=bt(a-12*36e5,n),s=bt(a+12*36e5,n);if(i===null||s===null)return null;let c=Sn(i)-(a-12*36e5),l=Sn(s)-(a+12*36e5),u=h=>{let p=bt(h,n);return p!==null&&Sn(p)===a},d=[a-c,a-l].filter(u);return d.length?Math.min(...d):a-c}function Lr(e){let n=Math.floor(e/6e4);return n<1?"under 1m left":n<60?`${n}m left`:`${Math.floor(n/60)}h ${n%60}m left`}function $r(e,n,t="UTC"){let o=Ke(e,t),r=Ke(n,t);return Pn(o)===Pn(r)?Ee(o):`${o.wd} ${Ee(o)}`}var Dr=Object.freeze({AUTOMATION_DISABLED:"Gentle automation is switched off",RECOVERY_LATCH:"a recovery is waiting to be cleared",DONGLE_UNAVAILABLE:"the dongle is not reporting",FIRMWARE_NOT_R1:"the dongle firmware is not the expected release",SUPERVISION_UNSTABLE:"supervision has not been steady for 10 minutes",URM_NOT_READY:"recovery is not ready",PROFILE_NOT_VALID:"the saved profile is not valid",LIVE_NOT_MATCH:"the inverter does not match the saved profile",IMPORT_DATA_UNTRUSTED:"the grid measurement is not trusted",OVERRIDE_ACTIVE:"an override (Hold battery, Skip tonight or Prepare for power cut) is on",PLAN_INVALID:"the plan is not valid",NO_HEADROOM:"there is not enough import headroom",LEGACY_NOT_RETIRED:"an older writer (SmartDeye) is not yet confirmed retired",OWNER_NOT_PRESENT:"no commissioning session is open",UNATTENDED_NOT_ALLOWED:"unattended charging is not allowed yet",ALERT_DRILL_STALE:"the alert drill is more than 30 days old",RESTORE_MODE_NOT_FULL:"the dongle recovery mode is not FULL (set it to FULL in the Recovery panel)",OUTSIDE_WINDOW:"it is outside the charging window"}),Mn=e=>Dr[e]||`condition ${U(e,40)}`,Wr=Object.freeze(["PROFILE_NOT_VALID","LIVE_NOT_MATCH","URM_NOT_READY","IMPORT_DATA_UNTRUSTED","DONGLE_UNAVAILABLE","FIRMWARE_NOT_R1","SUPERVISION_UNSTABLE"]),Fr=Object.freeze([["alert_active","the alert flag"],["f4_state","the stop state"],["planned_stop_owed","the owed-stop flag"],["baseline_tick_overdue","the overdue-stop flag"],["start_inhibit","the start inhibits"],["plan_export_hold","the override hold"],["gentle_active","the Gentle flag"],["free_power_active","the Free Power flag"],["dump_active","the Dump to Grid flag"],["deadman_armed","the safety timer flag"]]);function xt(e){let n=e.slice(0,3),t=e.length-n.length;return t>0?`${n.join(", ")} and ${t} more`:n.length>1?`${n.slice(0,-1).join(", ")} and ${n[n.length-1]}`:n[0]||""}var Ur=Object.freeze({RECOVERY_LATCH:"A recovery is waiting to be cleared, so no charge will start.",SKIP_TONIGHT:"Skip tonight is on: no charge will start tonight.",HOLD_BATTERY:"Hold battery is on: the battery is being kept where it is.",PREPARE_POWER_CUT:"Prepare for power cut is on: tonight's charge goes to 100 %.",PROFILE_NOT_VALID:"The saved profile is not valid, so charging will not start.",PROFILE_MISMATCH:"The inverter no longer matches the saved profile, so charging will not start.",SUPERVISION_NOT_STABLE:"Supervision is not steady yet, so charging will not start.",CT_UNTRUSTED:"The grid measurement is not trusted, so charging will not start.",OTHER_LEASE:"Another ECCO operation is running, so a new one will not start.",DEADMAN_SUSPECT:"Home Assistant has been quiet for a while, so a new charge will not start."}),Gr=e=>Ur[e]||`A start inhibit is active (${U(e,40)}).`,Hr=Object.freeze({CONFIGURED:"your configured target",INTENT_ACCEPTED:"Intelligence's target, accepted",INTENT_CLAMPED:"Intelligence's target, limited by your bounds",INTENT_INVALID_FALLBACK:"Intelligence advice was not usable, so your configured target",UNAVAILABLE:"no target available"}),Kr=e=>Hr[e]||U(e,60).toLowerCase(),zr="Protection on",Br="Protection only. ECCO is watching and protecting your system. Automatic charging is off by your choice.",Vr="Automatic charging: off",Ys=Object.freeze(["ok","active","notice","attention","critical"]),jr=Object.freeze({ok:"All clear",active:"Working",notice:"Note",attention:"Needs a look",critical:"Stopped for safety"}),Yr=18e4,Xr="Open End and restore";function yt(e,n,t,o){if(!n||!n.configured)return{name:e,state:"unset",text:""};let r=n.down?null:Ir(n.state,o);if(r===null)return{name:e,state:"unreadable",text:`${e}: the end time cannot be read.`};let a=$r(r,t,o),i=r-t;return i>0?{name:e,state:"running",endMs:r,leftMs:i,clock:a,text:`${e}: ${Lr(i)}, ends ${a}.`}:-i<=Yr?{name:e,state:"ending",endMs:r,leftMs:i,clock:a,text:`${e}: due to end at ${a}.`}:{name:e,state:"overdue",endMs:r,leftMs:i,clock:a,text:`${e} was due to end at ${a}.`}}function Xs(e,n,t,o={}){let r=o.timeZone||"UTC",a={};for(let w of vt)a[w]=Tr(e,n,w);let i=[],s=a.recovery_latch.on,c=a.recovery_latch.down,l=s||c,u=a.f4_state.down?null:String(a.f4_state.state).toUpperCase(),d=u==="PENDING",h=u==="UNCONFIRMED",p=[];a.gentle_active.on&&p.push("Gentle charging"),a.free_power_active.on&&p.push("Free Power"),a.dump_active.on&&p.push("Dump to Grid");let f=["gentle_active","free_power_active","dump_active"].filter(w=>a[w].configured&&a[w].down),b=a.deadman_armed.on,k=a.deadman_armed.configured&&a.deadman_armed.down,M=a.planned_stop_owed.on,A=a.baseline_tick_overdue.on,E=Jr(a,t,r),m=[];a.free_power_active.on&&m.push(yt("Free Power",a.free_power_ends_at,t,r)),a.dump_active.on&&m.push(yt("Dump to Grid",a.dump_ends_at,t,r));let v=m.find(w=>w.state==="overdue")||null,P=Fr.filter(([w])=>a[w].configured&&a[w].down).map(([,w])=>w),O=E.readiness==="NOT_READY"?E.blockers.filter(w=>Wr.includes(String(w).toUpperCase())).map(w=>String(w).toUpperCase()):[],re=!1,H=!1,K=!1,W=Zr(a.grid_connected),j=W==="outage",Y=W==="unknown",C=a.start_inhibit.down?[]:An(a.start_inhibit.state).filter(w=>w.toUpperCase()!=="NONE"),Re=a.plan_export_hold.configured&&!a.plan_export_hold.down&&a.plan_export_hold.state!=="clear",je=Re?Zs(a.plan_export_hold.attrs.held_by):[],T="ok",ae=null,N,L="",$n=E.readiness==="NOT_READY"&&E.blockers.some(w=>String(w).toUpperCase()==="AUTOMATION_DISABLED");if(l)if(T="critical",c)N="ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.",L="Nothing new will start. Charging that is already running is being watched by the dongle.";else{let w=!a.recovery_banner.down&&a.recovery_banner.state.toUpperCase()!=="NONE"?U(a.recovery_banner.state):"",ie=a.recovery_status.down?"":U(a.recovery_status.state);N=w||ie||"ECCO has stopped charging and is waiting for a recovery to finish.",w&&ie&&ie!==w?L=ie:L="Nothing new will start until the recovery is cleared on the Geek dashboard."}else if(h)T="critical",N="Grid charging may NOT have stopped. ECCO is retrying.",L="At the inverter display, untick Grid on every slot now.";else if(d)T="attention",N="Stopping grid charging: confirming that the Grid source is clear.";else if(a.alert_active.on)T="attention",N="An ECCO alert is active. The Geek dashboard has the details.";else if(A)T="attention",N="A planned stop is still owed back to the saved profile and is overdue.",L="Tomorrow's cheap-rate charge may not start until it is put back.";else if(p.length){T="active",N=`${p.join(" and ")} ${p.length>1?"are":"is"} running.`;let w=[];for(let xe of m)xe.text&&w.push(xe.text);let ie=!a.auto_status.down&&a.auto_status.configured&&a.gentle_active.on?U(a.auto_status.state):"";ie!==""&&w.push(ie),v&&(T="attention",N=`${v.name} is still running after its end time.`);for(let xe of w){let Mt=L===""?xe:`${L} ${xe}`;Mt.length<=200?L=Mt:i.push(xe)}K=!0}else if(M)T="notice",N="Grid charging was stopped at the target. The charging tick returns after the slot ends.";else if(j)T="attention",N="Grid outage: the mains supply is lost.",L="ECCO cannot charge from the grid until it returns.",H=!0;else if(C.length||Re){T="notice",N=C.length?Gr(C[0]):Pr(je);let w=C.length-1;w>0&&(L=`${w} more reason${w===1?"":"s"} are on the Geek dashboard.`)}else if(P.length)T="attention",N=`ECCO cannot read ${xt(P)}, so it cannot say that all is clear.`,L="The Geek dashboard shows which sensor is missing or unavailable.",re=!0;else if(O.length){T="notice",N=`ECCO is watching, but Gentle charging is not ready: ${Mn(O[0])}.`;let w=O.length-1;w>0&&(L=`${w} more reason${w===1?"":"s"} are on the Geek dashboard.`)}else if($n)T="ok",ae="protection",N=Br;else if(E.readiness==="NOT_READY"){T="notice",N=E.blockers.length?`ECCO is watching, but Gentle charging is not ready: ${Mn(E.blockers[0])}.`:"ECCO is watching, but Gentle charging is not ready.";let w=E.blockers.length-1;w>0&&(L=`${w} more reason${w===1?"":"s"} are on the Geek dashboard.`)}else E.readinessText&&E.readinessTone==="notice"?(T="notice",N=E.readiness===null?"Gentle readiness cannot be read, so ECCO cannot say that all is clear.":`ECCO is watching, but Gentle readiness reads ${U(E.readiness,30)}.`):(T="ok",N="All clear. ECCO is watching and nothing needs you.");if(!K)for(let w of m)w.text&&i.push(w.text);!l&&P.length&&!re&&i.push(`Cannot be read right now: ${xt(P)}.`),!l&&!d&&!h&&(f.length&&i.push("A charging flag cannot be read, so the stop button stays visible."),k&&i.push("The safety timer flag cannot be read, so the stop button stays visible."));let z=[];ae==="protection"?z.push({key:"auto",tone:"info",text:Vr}):E.readinessText&&z.push({key:"readiness",tone:E.readinessTone,text:E.readinessText}),Re&&!C.length?z.push({tone:"notice",text:Pr(je)}):C.length&&!l&&z.push({tone:"notice",text:`${C.length} start inhibit${C.length===1?"":"s"}`}),E.intentText&&z.push({key:"intent",tone:"info",text:E.intentText}),j&&!H&&z.push({tone:"notice",text:"GRID OUTAGE: mains supply lost"}),Y&&z.push({tone:"info",text:"Grid power unknown"});let Dn=!!e.f4_always,X=l||p.length>0||b||k||f.length>0||d||h||M,B=Dn||X,La=a.f4_button,Wn=Nr(La),$a={visible:B,enabled:Wn,mode:X||!Wn?"open":"rest",why:B?qs({latched:l,leases:p,deadman:b,owed:M,f4Pending:d,f4Unconfirmed:h,deadmanUnknown:k,leaseUnknown:f}):"",state:u,stateText:u?qr(u):"stop state unknown",disabledText:Wn?"":"The stop button is not available right now. Use the inverter display to untick Grid."},Pt=typeof e.end_path=="string"&&Rr.test(e.end_path)&&!e.end_path.includes("..")?e.end_path:null,Da=["free_power_active","dump_active"].some(w=>a[w].configured&&a[w].down),Wa={visible:(m.length>0||Da)&&Pt!==null,path:Pt,text:Xr},Fa=a.gentle_active.on?"gentle":a.free_power_active.on?"free":a.dump_active.on?"dump":"info";return{level:T,levelLabel:ae==="protection"?zr:jr[T],posture:ae,accent:Fa,headline:N,detail:L,tonight:E,chips:z,f4:$a,latched:l,notes:i,inhibits:C,grid:W,sessions:m,endLink:Wa}}function Zr(e){return!e||!e.configured||e.missing||e.down?e&&e.configured?"unknown":"unset":e.state==="on"?"connected":e.state==="off"?"outage":"unknown"}function Zs(e){return Array.isArray(e)?e.map(n=>U(n,40)).filter(Boolean):typeof e=="string"&&e?An(e).map(n=>U(n,40)):[]}function Pr(e){return e.length?`Override on: ${e.join(", ")}.`:"An override is on."}function qs(e){return e.latched?"A recovery is open.":e.f4Unconfirmed?"The last stop was not confirmed.":e.f4Pending?"A stop is in progress.":e.leases.length?`${e.leases.join(" and ")} ${e.leases.length>1?"are":"is"} open.`:e.deadman?"The 5-minute safety timer is armed. It stops grid charging by itself if Home Assistant is lost.":e.owed?"A cheap-rate charge is waiting to be put back.":e.deadmanUnknown||e.leaseUnknown.length?"A charging flag cannot be read, so the stop button stays visible.":"Always available."}function qr(e){switch(e){case"NONE":return"no stop in progress";case"PENDING":return"stop in progress, confirming";case"VERIFIED":return"last stop confirmed (two clear reads)";case"UNCONFIRMED":return"last stop NOT confirmed, retrying";default:return`stop state ${U(e,30)}`}}function Jr(e,n,t){let o={target:null,basis:"",windowText:null,readiness:null,readinessText:"",readinessTone:"info",blockers:[],intentText:"",has:!1};if(e.target_soc.configured&&!e.target_soc.down){let i=Number(e.target_soc.state);Number.isFinite(i)&&i>=0&&i<=100&&(o.target=Math.round(i))}e.target_basis.configured&&!e.target_basis.down&&(o.basis=Kr(e.target_basis.state));let r=e.window_start.configured&&!e.window_start.down?En(e.window_start.state):null,a=e.window_end.configured&&!e.window_end.down?En(e.window_end.state):null;if(r!==null&&a!==null&&a>r&&(o.windowText=Or(r,a,n,t)),e.readiness.configured&&!e.readiness.down)if(o.readiness=e.readiness.state.toUpperCase(),o.blockers=e.readiness_blockers.configured&&!e.readiness_blockers.down?An(e.readiness_blockers.state).filter(i=>i.toUpperCase()!=="NONE"):[],o.readiness==="UNATTENDED_READY")o.readinessText="Ready to run unattended",o.readinessTone="good";else if(o.readiness==="ATTENDED_READY")o.readinessText="Ready when you are (attended)",o.readinessTone="good";else if(o.readiness==="NOT_READY"){let i=o.blockers.slice(0,2).map(Mn),s=o.blockers.length-i.length;o.readinessText=i.length?`Not ready: ${i.join("; ")}${s>0?` (and ${s} more)`:""}`:"Not ready",o.readinessTone="notice"}else o.readinessText=`Readiness ${U(o.readiness,30)}`,o.readinessTone="notice";else e.readiness.configured&&(o.readinessText="Readiness cannot be read",o.readinessTone="notice");if(e.intent_status.configured&&!e.intent_status.down&&e.intent_status.state.toUpperCase()==="VALID"&&e.intent_target.configured&&!e.intent_target.down){let i=Number(e.intent_target.state);Number.isFinite(i)&&i>=0&&i<=100&&(o.intentText=`Intelligence suggests ${Math.round(i)} %`)}return o.has=o.target!==null||o.windowText!==null||o.readinessText!=="",o}var Qr=wt;function ea(e,n,t,o,r=!1){if(!e)return{computed:!1,stopped:!1,level:null};let a={entities:e,f4_always:r};if(!Qr.validateConfig(a).ok)return{computed:!1,stopped:!1,level:null};let i=Qr.deriveStatus(a,s=>n[s],t,{timeZone:o});return{computed:!0,stopped:i.level==="critical",level:i.level}}function Js(e){return e===null?null:x.weather[e.toLowerCase()]??null}function Qs(e,n){if(!n)return null;let t=e[n]?.attributes,o=t?.temperature,r=typeof t?.temperature_unit=="string"?t.temperature_unit:"";return typeof o!="number"||!Number.isFinite(o)||/f/i.test(r)?null:`${Math.round(o)} ${x.temperatureUnit}`}function na(e,n,t,o,r,a){let i=ge(r,a),s=Js(o.weather?R(t,o.weather):null),c=Qs(t,o.weather),l=[er(i),xn(i),s,c].filter(u=>!!u).join(", ");return{brand:x.brand,headline:n??x.titles[e],subtitle:l}}var ec=[["pv","solar"],["load","house"],["grid_import","import"],["grid_export","export"],["battery_charge","battery"],["battery_discharge","battery"]];function ta(e,n){let t=he(e,n);return t===null||t<0?null:t}var nc=/^[A-Za-z][A-Za-z -]{0,20}$/,tc={cheap:"ok",peak:"warn",standard:"info"};function oc(e){if(e===null)return null;let n=e.trim();return nc.test(n)?n.charAt(0).toUpperCase()+n.slice(1).toLowerCase():null}function oa(e,n){let t=[];for(let[a,i]of ec){if(!n[a])continue;let s=Se(ta(e,n[a]));t.push({key:a,label:x.today.tiles[a],tone:i,value:s,unit:x.pins.unitKwh,sub:s===null?x.today.notReporting:null,kind:x.today.kind})}let o=null;if(n.solar_forecast){let a=Se(ta(e,n.solar_forecast));o=a===null?{text:x.today.forecastNone,kind:null,tone:"neutral"}:{text:`${x.today.forecastLabel} ${a} ${x.pins.unitKwh}`,kind:x.today.forecastKind,tone:"solar"}}let r=null;if(n.tariff_band||n.import_rate){let a=oc(R(e,n.tariff_band)),i=Qo(he(e,n.import_rate));if(a===null&&i===null)r={text:x.today.tariffUnknown,kind:null,tone:"neutral"};else{let s=[a,i===null?null:`${i} ${x.today.perKwh}`].filter(c=>c!==null);r={text:`${x.today.tariffNow}: ${s.join(", ")}`,kind:null,tone:a?tc[a.toLowerCase()]??"neutral":"neutral"}}}return t.length===0&&!o&&!r?null:{eyebrow:x.today.eyebrow,tiles:t,forecast:o,tariff:r}}var rc=440,ac=520,ic=14,sc={profile:we,source:"generic",note:null};function cc(e,n,t,o){return e==="side"&&n==="wide"?{w:Math.max(200,t-(t>=1600?ac:rc)-ic),h:o}:{w:Math.max(200,t),h:o}}function ra(e){let n=e.config,t=Lo(e.shellW),o=$o(e.shellW,n.wall),r=Do(n.layout,t),a=e.profile??sc,i=a.profile,s=n.focus,c=rt(2,Io(i.routing,n.scene.routing)),l=c.routing,u=l.anchors,d=s?Bo(s,t):Wo(n.layout,n.crop,t),h=e.measured?.stage&&e.measured.stage.w>0&&e.measured.stage.h>0?e.measured.stage:null,p=h&&n.layout==="side"&&t==="wide"?h:cc(n.layout,t,e.shellW,d),f=s?Vo(s,p,l.canvas,l,t,s==="full"?void 0:i.focus?.[s]):hn(n.crop,p,l.canvas,l,t),b={w:p.w,h:f.stageH},k=f.transform,M=Sr(e.states,n.scene,e.nowMs,e.timeZone,i),A=mt(n.scene,i),E=rr(e.states,n.nodes),m=sr(e.states,n.strip_entities),v=ea(n.strip_entities,e.states,e.nowMs,e.timeZone,n.strip_f4_always),P=kr(c,E,{stopped:v.stopped,scale:k.s,hide:i.hide,dim:jo(s,n.chrome.dim_routes)}),O=na(n.mode,n.title,e.states,n.scene,e.nowMs,e.timeZone),re=dr(O.headline,t,n.layout==="band",s?Ge[s].compactChip:!1),H=e.measured?.chip?{...re,w:e.measured.chip.w,h:e.measured.chip.h}:re,K=Ho(n.mode,t,!!e.gauge),W=K?Go(b,k,u,r,220,H):null,j=[H,...W?[W]:[]],Y=fr(lr(n.mode,E,{solar:!!n.nodes.solar,house:!!n.nodes.house,battery:!!n.nodes.battery_power,grid:!!n.nodes.grid_power||!!n.nodes.grid_outage,forecast:!!n.nodes.solar_forecast_today}).map(B=>K&&B.key==="battery"?{...B,ring:null}:B),n.chrome.pins),C=t==="narrow"?Y.find(B=>B.key==="forecast")??null:null,Re=C?[C.label,C.value.unit?`${C.value.text} ${C.value.unit}`:C.value.text].join(" ")+(C.sub?`, ${C.sub}`:""):null,je=pr(C?Y.filter(B=>B.key!=="forecast"):Y,{stage:b,transform:k,anchors:u,cls:t,lip:r,obstacles:j,sizes:e.measured?.pins}),T=n.chrome.aura??(n.mode==="home"||n.mode==="gentle"||n.mode==="masters"),ae=_e(k,u.battery_cabinet),N=(m.gentle||m.free)&&!v.stopped,L=T?{x:ae.x,y:ae.y,accent:m.gentle?"gentle":m.free?"free":"battery",idle:!N}:null,$n=n.mode==="home"?oa(e.states,n.today):null,z=n.mode==="home"?nr(e.states,n.strip_entities,n.nav,e.nowMs,e.timeZone,e.healthFn):[],Dn=mr(n.mode,{states:e.states,config:n.protections,readings:E,deadmanId:n.strip_entities?.deadman_armed}),X=[];return n.diagnostics&&(X.push(A.pack||A.media?x.scene.diagnosticsPlate:x.scene.diagnosticsDrawn),a.source==="private"?X.push(x.scene.diagnosticsProfilePrivate):a.note==="named-missing"?X.push(x.scene.diagnosticsProfileMissing):a.note==="named-invalid"&&X.push(x.scene.diagnosticsProfileInvalid),v.computed||X.push(x.scene.diagnosticsNotStopped)),{cls:t,wall:o,lip:r,stage:b,sh:n.layout==="side"&&t==="wide"?d:f.stageH,transform:k,scene:M,plateRef:Er(M.key,A),mediaIds:A.media?Object.values(A.media):[],focus:s,profile:a,readings:E,activity:m,routes:P,routing:l,layoutV4:c,specs:Y,placement:je,chip:H,title:O,stopped:v,aura:L,gauge:e.gauge&&W?{model:e.gauge,rect:W,grey:v.stopped}:null,gaugeOnScene:K,today:$n,nav:z,protections:Dn,advice:n.mode==="strategy",adviceForecast:Re,diagnostics:X}}var aa=[6e4,3e5,9e5],Rn=(e,n)=>!!e&&!!n&&e.kind===n.kind&&(e.kind==="pack"?e.url===n.url:e.id===n.id),Cn=class{constructor(n){this.shown=null;this.previous=null;this.status="none";this.failures=0;this.nextTryAt=0;this.lastError=null;this.entering=!1;this.failedRef=null;this.token=0;this.env=n}view(){return{url:this.shown?.url??null,previousUrl:this.previous?.url??null,vector:this.shown===null,status:this.status,...this.entering&&this.shown?{enteringFromVector:!0}:{}}}fail(n,t){this.failures+=1,this.failedRef=n,this.lastError=t,this.nextTryAt=this.env.now()+aa[Math.min(this.failures-1,aa.length-1)],this.status=this.shown?"ready":"fallback"}async urlFor(n){return n.kind==="pack"?n.url:this.env.resolveMedia(n.id)}async want(n){if(n===null){let a=this.shown!==null||this.previous!==null;return this.shown=null,this.previous=null,this.entering=!1,this.status="none",this.token+=1,a}if(this.shown&&Rn(this.shown.ref,n)||Rn(this.failedRef,n)&&this.env.now()<this.nextTryAt)return!1;let t=++this.token;this.status=this.shown?"ready":"loading";let o;try{o=await this.urlFor(n)}catch(a){return t===this.token&&this.fail(n,`resolve failed: ${a?.message??"error"}`),!1}let r=await this.env.preload(o).catch(()=>!1);return t!==this.token?!1:r?(this.previous=this.shown,this.entering=this.previous===null,this.shown={ref:n,url:o,resolvedAt:this.env.now()},this.failures=0,this.failedRef=null,this.lastError=null,this.status="ready",!0):(this.fail(n,"image did not load"),!1)}endCrossfade(){let n=this.previous!==null||this.entering;return this.previous=null,this.entering=!1,n}async refreshIfDue(){let n=this.shown;return!n||n.ref.kind!=="media"||this.env.now()-n.resolvedAt<432e5||Rn(this.failedRef,n.ref)&&this.env.now()<this.nextTryAt?!1:this.reresolve(n,"refresh")}async reresolve(n,t){let o=++this.token,r;try{r=await this.urlFor(n.ref)}catch(i){return o===this.token&&this.fail(n.ref,`resolve failed: ${i?.message??"error"}`),!1}let a=await this.env.preload(r).catch(()=>!1);return o!==this.token?!1:a?(this.shown===null&&(this.entering=!0),this.shown={ref:n.ref,url:r,resolvedAt:this.env.now()},this.failures=0,this.failedRef=null,this.lastError=null,this.status="ready",!0):(this.fail(n.ref,"image did not load"),!1)}async reportError(n){if(this.previous&&this.previous.url===n)return this.previous=null,!0;let t=this.shown;return!t||t.url!==n?!1:(this.shown=null,this.previous=null,this.entering=!1,this.status="fallback",t.ref.kind==="media"&&!(Rn(this.failedRef,t.ref)&&this.env.now()<this.nextTryAt)?await this.reresolve(t,"error")||!0:(this.fail(t.ref,"image error"),this.status="fallback",!0))}};var lc="eccoSceneProfiles",_t="ecco-scene-profile",dc=["auto","generic"],ia=1448,sa=1086,uc=64*1024,ca=40,pc=["perspective","anchors","underside","power","buried","cards","cardsCompact","compactFrom","info","bend","traces","obstacles","equipment","nodes"],la=["battery","grid","solar","panorama"],da=["solarMain","solarGarage"],fc=["version","name","isDefault","routing","media","select","night","focus","hide"],oe=e=>!!e&&typeof e=="object"&&!Array.isArray(e),fa=e=>typeof e=="number"&&Number.isFinite(e);function hc(e){try{return JSON.parse(JSON.stringify(e))}catch{return}}function gc(e,n,t){if(!oe(e))return t.push(`focus.${n} must be a region {x0, y0, x1, y1}.`),null;let{x0:o,y0:r,x1:a,y1:i}=e;if(![o,r,a,i].every(fa))return t.push(`focus.${n} needs four numbers.`),null;let s={x0:o,y0:r,x1:a,y1:i};return s.x0<0||s.y0<0||s.x1>ia||s.y1>sa||s.x1-s.x0<40||s.y1-s.y0<40?(t.push(`focus.${n} must lie inside the ${ia} x ${sa} plate and be at least 40 plate px each way.`),null):s}function mc(e){let n=[];if(!oe(e))return{ok:!1,errors:["A profile must be an object."],profile:null};for(let c of Object.keys(e))fc.includes(c)||n.push(`${c} is not a known profile key.`);e.version!==1&&n.push(`version must be ${1}.`);let t=e.name;(typeof t!="string"||!Ao.test(t)||dc.includes(t))&&n.push("name must be lower case letters, digits, - and _ (not auto or generic)."),e.isDefault!==void 0&&typeof e.isDefault!="boolean"&&n.push("isDefault must be true or false."),e.select!==void 0&&typeof e.select!="function"&&n.push("select must be a function."),e.night!==void 0&&typeof e.night!="function"&&n.push("night must be a function.");let o;if(e.routing!==void 0)if(!oe(e.routing))n.push("routing must be an object.");else{for(let l of Object.keys(e.routing))pc.includes(l)||n.push(`routing.${l} is not a known routing key.`);e.routing.compactFrom!==void 0&&!fa(e.routing.compactFrom)&&n.push("routing.compactFrom must be a number.");let c=hc(e.routing);c?JSON.stringify(c).length>uc?n.push("routing is too large."):o=c:n.push("routing must be plain data.")}let r;if(e.media!==void 0)if(!oe(e.media))n.push("media must be an object.");else{let c=Object.entries(e.media);c.length>ca&&n.push(`media may hold at most ${ca} entries.`),r={};for(let[l,u]of c)fn.test(l)?typeof u!="string"||!Xn.test(u)?n.push(`media.${l} must be a media-source id.`):r[l]=u:n.push(`media key ${l.slice(0,40)} is not a scene key or plate family.`)}let a;if(e.focus!==void 0)if(!oe(e.focus))n.push("focus must be an object.");else{a={};for(let[c,l]of Object.entries(e.focus)){if(!la.includes(c)){n.push(`focus.${c} is not a known focus (${la.join(", ")}).`);continue}let u=gc(l,c,n);u&&(a[c]=u)}}let i;if(e.hide!==void 0&&(Array.isArray(e.hide)&&e.hide.every(c=>typeof c=="string"&&da.includes(c))?i=[...new Set(e.hide)]:n.push(`hide must be a list of: ${da.join(", ")} (the routes of an array the house does not have).`)),n.length)return{ok:!1,errors:n,profile:null};let s={version:1,name:t,...e.isDefault===!0?{isDefault:!0}:{},...o?{routing:o}:{},...r?{media:r}:{},...typeof e.select=="function"?{select:e.select}:{},...typeof e.night=="function"?{night:e.night}:{},...a&&Object.keys(a).length?{focus:a}:{},...i&&i.length?{hide:i}:{}};return{ok:!0,errors:[],profile:s}}var ua=new WeakMap;function pa(e,n){if(!oe(e))return{ok:!1,errors:["not an object"],profile:null};let t=ua.get(e);if(t)return t.ok&&t.profile&&t.profile.name!==n?{ok:!1,errors:["the registry key must equal the profile name"],profile:null}:t;let o=mc(e);return ua.set(e,o),o.ok&&o.profile&&o.profile.name!==n?{ok:!1,errors:["the registry key must equal the profile name"],profile:null}:o}function ha(e){if(!oe(e))return null;let n=e[lc];return oe(n)?n:null}var Tn=e=>({profile:we,source:"generic",note:e});function ga(e,n){let t=e??"auto";if(t==="generic")return Tn("forced-generic");let o=n??{};if(t==="auto"){for(let a of Object.keys(o).sort()){let i=pa(o[a],a);if(i.ok&&i.profile?.isDefault)return{profile:i.profile,source:"private",note:null}}return Tn("no-private-profile")}if(!Object.prototype.hasOwnProperty.call(o,t))return Tn("named-missing");let r=pa(o[t],t);return r.ok&&r.profile?{profile:r.profile,source:"private",note:null}:Tn("named-invalid")}function bc(e){return!!e&&e.length>=2&&e[0]>50&&e[1]>50}function xc(e){return e.reducedTransparency?"prefers-reduced-transparency":e.deviceMemory!==void 0&&e.deviceMemory<=2?"device memory 2 GB or less":e.hardwareConcurrency!==void 0&&e.hardwareConcurrency<=4?"4 cores or fewer":bc(e.frameMs)?"slow first frames":null}function ma(e,n,t){return e==="low"?"low":e==="full"?"full":t?"low":xc(n)===null?"full":"low"}var yc=["M330 500 L924 474","M300 498 L480 246 L928 262","M924 478 L990 436 L1306 436 L1349 506"],vc=[[60,430,70,96],[1400,560,60,110],[1240,420,46,70]],Pe=(e,n,t,o,r,a=0)=>`<path d="${e}" fill="none" stroke="${o}" stroke-width="${t}" stroke-linecap="round" stroke-dasharray="0.1 ${n}"${a?` stroke-dashoffset="${a}"`:""} opacity="${r}"/>`,ba=(e,n,t,o,r,a,i,s,c=0)=>`<ellipse cx="${e}" cy="${n}" rx="${t}" ry="${o}" fill="none" stroke="${i}" stroke-width="${a}" stroke-linecap="round" stroke-dasharray="0.1 ${r}"${c?` stroke-dashoffset="${c}"`:""} opacity="${s}"/>`,ze=(e,n,t,o)=>`<circle cx="${e}" cy="${n}" r="${t}" fill="url(#ecco-vs-lamp)" opacity="${o}"/>`;function wc(e){let n=e>>>0;return()=>(n=Math.imul(n,1664525)+1013904223>>>0,n/4294967296)}var Nn=e=>(Math.round(e*10)/10).toString();function _c(e){let n=wc(20261201),t=[];for(let o=0;o<46;o++){let r=n()*1448,a=n()*880,i=1.2+n()*2,s=.55+n()*.35;t.push(`<circle cx="${Nn(r)}" cy="${Nn(a)}" r="${Nn(i)}" opacity="${Nn(s)}"/>`)}return e?`<g fill="#f4f8ff">${t.join("")}</g>`:`<g fill="#ffffff" stroke="#bcd3ea" stroke-width=".8">${t.join("")}</g>`}var kc="M740 770 L743.5 778 L752 778.5 L745.5 784 L747.5 792.5 L740 788 L732.5 792.5 L734.5 784 L728 778.5 L736.5 778Z";function Sc(e){let n=e?"#0f4a2c":"#1c6b3d",t=e?"#0b3a22":"#175a33",o=[];o.push(ze(740,870,120,e?.5:.1)),o.push('<rect x="734" y="938" width="12" height="18" fill="#4a2f1c"/>'),o.push(`<path d="M740 790 L700 852 L780 852Z" fill="${n}"/><path d="M740 820 L688 897 L792 897Z" fill="${t}"/><path d="M740 850 L674 940 L806 940Z" fill="${n}"/>`),o.push(`<path d="M700 852 L740 790 L780 852 M688 897 L740 820 L792 897 M674 940 L740 850 L806 940" fill="none" stroke="#f4f8ff" stroke-width="3" stroke-linejoin="round" opacity="${e?.45:.75}"/>`);let r="M726 832 L754 852 L712 878 L768 894 L700 922 L784 936";return o.push(Pe(r,11,5,"#ff6b5e",e?.95:.6)),o.push(Pe(r,11,5,"#ffd966",e?.95:.6,5.5)),o.push(Pe(r,22,3,"#fff1c9",e?1:.7,11)),o.push(`<path d="${kc}" fill="#ffd966"/>`+ze(740,782,34,e?.9:.25)),`<g transform="translate(0 16)">${o.join("")}</g>`}var Ec="M300 498 L480 246 L928 262 L928 474Z",Pc="M924 478 L990 436 L1306 436 L1349 506 L1112 578 L924 486Z";function xa(e){let n=e?1:.5,t=e?.36:.1,o=[];for(let r of yc)o.push(Pe(r,15,13,"#ffd58a",t)),o.push(Pe(r,15,5,"#fff1c9",n)),o.push(Pe(r,15,5,"#ffb256",n,7.5));for(let[r,a,i,s]of vc)o.push(ba(r,a,i,s,13,4.5,"#fff1c9",n)),o.push(ba(r,a,i*.62,s*.62,13,4.5,"#ffb256",n,6));return o.push(Sc(e)),o.push('<g><circle cx="630" cy="592" r="12" fill="none" stroke="#2f7a45" stroke-width="6"/><circle cx="630" cy="579" r="4.5" fill="#d9483b"/></g>'),e&&o.push(ze(418,606,96,.55)+ze(539,598,96,.55)+ze(735,578,88,.5)),o.push(_c(e)),{ridge:`<path d="M0 300 C180 250 330 290 520 262 C720 232 900 292 1100 258 C1260 232 1360 262 1448 246 L1448 440 L0 440Z" fill="#e8f0f8" opacity="${e?.16:.3}"/>`,lawn:`<rect x="0" y="400" width="1448" height="686" fill="#eef4f8" opacity="${e?.2:.4}"/>`,roofMain:`<path d="${Ec}" fill="#f2f7fb" opacity="${e?.5:.82}"/>`,roofGarage:`<path d="${Pc}" fill="#f2f7fb" opacity="${e?.5:.82}"/>`,top:o.join("")}}var Mc={skyTop:"#070f26",skyMid:"#15305c",skyLow:"#274a6b",ridge1:"#0d2142",ridge2:"#0a1c36",lawnTop:"#143a2a",lawnBottom:"#0a2418",lawnBand:"#0b2a1c",wallFront:"#d9c9a6",wallSide:"#a99874",wallGarage:"#bfae8a",roof:"#243659",roofDark:"#1b2b4b",windowGlowOpacity:1,windowLit:!0,lampOpacity:1,stars:!0,moon:!0,path:"#33415c",pathLine:"#5a6f94",hedge:"#0d3a22",poolRim:"#6b4a2f"},Ac={skyTop:"#6fb1ea",skyMid:"#a9d1f3",skyLow:"#cfe6fb",ridge1:"#6f9bc4",ridge2:"#5a86b0",lawnTop:"#2f6b3a",lawnBottom:"#24552e",lawnBand:"#285f33",wallFront:"#efe2c4",wallSide:"#c9b98f",wallGarage:"#dccdaa",roof:"#44587f",roofDark:"#38496b",windowGlowOpacity:.25,windowLit:!1,lampOpacity:.12,stars:!1,moon:!1,path:"#7e8aa3",pathLine:"#a7b2c8",hedge:"#1f5a30",poolRim:"#8a6a47"},Rc=e=>(Math.round(e*10)/10).toString();function Cc(e,n,t,o){let r=`<circle cx="${e}" cy="${n}" r="${t*2.1}" fill="#bcd0ff" opacity=".12"/>`;if(o===null||!Number.isFinite(o))return`${r}<circle cx="${e}" cy="${n}" r="${t}" fill="#e8eefc" opacity=".92"/>`;let a=(o%1+1)%1,i=Math.cos(2*Math.PI*a),s=`<circle cx="${e}" cy="${n}" r="${t}" fill="#1c2b4d" opacity=".92"/>`;if((1-i)/2<.02)return`${r}${s}`;let c=a<.5,l=Rc(Math.abs(i)*t),u=`${e} ${n-t}`,d=`${e} ${n+t}`,h=c?1:0,p=i>0,b=`M${u} A${t} ${t} 0 0 ${h} ${d} A${l} ${t} 0 0 ${c?p?0:1:p?1:0} ${u}Z`;return`${r}${s}<path d="${b}" fill="#e8eefc" opacity=".95"/>`}function kt(e){let n=e.night?Mc:Ac,t=e.lamp??"rgb(var(--ecco-scene-lamp))",o=d=>`style="stop-color:${t}" stop-opacity="${d}"`,r=(d,h,p,f)=>`<rect x="${d}" y="${h}" width="${p}" height="${f}" rx="3" fill="${n.windowLit?"url(#ecco-vs-win)":"#a9c6e4"}"/>`,a=(d,h,p)=>`<circle cx="${d}" cy="${h}" r="${p}" fill="url(#ecco-vs-lamp)" opacity="${n.lampOpacity}"/>`,i=e.christmas?xa(e.night):null,s=[];s.push('<svg viewBox="0 0 1448 1086" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">'),s.push(`<defs><linearGradient id="ecco-vs-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${n.skyTop}"/><stop offset=".55" stop-color="${n.skyMid}"/><stop offset="1" stop-color="${n.skyLow}"/></linearGradient><linearGradient id="ecco-vs-lawn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${n.lawnTop}"/><stop offset="1" stop-color="${n.lawnBottom}"/></linearGradient><radialGradient id="ecco-vs-lamp"><stop offset="0" ${o(.95)}/><stop offset=".35" ${o(.35)}/><stop offset="1" ${o(0)}/></radialGradient><radialGradient id="ecco-vs-win"><stop offset="0" stop-color="#ffe3a8" stop-opacity="${n.windowGlowOpacity}"/><stop offset="1" stop-color="#ffb256" stop-opacity="${n.windowGlowOpacity}"/></radialGradient><linearGradient id="ecco-vs-pool" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#44d6f2"/><stop offset="1" stop-color="#1b7fb0"/></linearGradient><linearGradient id="ecco-vs-panel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#16346a"/><stop offset="1" stop-color="#0c1d42"/></linearGradient></defs>`),s.push('<rect width="1448" height="1086" fill="url(#ecco-vs-sky)"/>'),n.stars&&s.push('<g fill="#cfe1ff" opacity=".8"><circle cx="140" cy="90" r="2"/><circle cx="360" cy="150" r="1.6"/><circle cx="620" cy="70" r="2.2"/><circle cx="880" cy="120" r="1.6"/><circle cx="1180" cy="60" r="2"/><circle cx="1330" cy="190" r="1.6"/><circle cx="520" cy="190" r="1.4"/><circle cx="240" cy="230" r="1.4"/></g>'),n.moon&&s.push(Cc(1010,128,30,e.moonPhase??null)),s.push(`<path d="M0 300 C180 250 330 290 520 262 C720 232 900 292 1100 258 C1260 232 1360 262 1448 246 L1448 440 L0 440Z" fill="${n.ridge1}"/>`),s.push(`<path d="M0 340 C220 310 420 350 640 326 C860 300 1060 350 1250 322 C1340 310 1400 326 1448 318 L1448 470 L0 470Z" fill="${n.ridge2}"/>`),i&&s.push(i.ridge),s.push('<rect x="0" y="400" width="1448" height="686" fill="url(#ecco-vs-lawn)"/>'),s.push(`<path d="M0 560 L1448 470 L1448 520 L0 640Z" fill="${n.lawnBand}" opacity=".8"/>`),s.push(`<path d="M0 1086 L0 860 L520 800 L1010 790 L1448 840 L1448 1086Z" fill="${n.lawnBand}" opacity=".9"/>`),i&&s.push(i.lawn);let c="M125 548 L168 540 L320 503 L532 660 L654 704 L744 738 L843 732 L985 688";s.push(`<path d="${c}" fill="none" stroke="${n.path}" stroke-width="30" stroke-linecap="round" stroke-linejoin="round" opacity=".92"/>`),s.push(`<path d="${c}" fill="none" stroke="${n.pathLine}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" opacity=".6"/>`),s.push('<g stroke="#6f7f9f" stroke-width="5" fill="none" stroke-linejoin="round"><path d="M1272 432 L1319 100 L1366 432 M1262 432 L1376 432 M1295 300 L1343 300 M1288 250 L1350 250 M1249 228 L1388 228 M1259 228 L1319 190 L1380 228"/><path d="M1295 300 L1343 360 M1343 300 L1295 360 M1288 250 L1350 306 M1350 250 L1288 306 M1280 372 L1358 372 M1272 432 L1358 372 M1366 432 L1280 372" stroke-width="3" opacity=".85"/></g>'),s.push('<circle cx="1319.5" cy="89.5" r="5" fill="#ff7a6b"/>'+a(1319.5,89.5,34)),s.push(`<path d="M300 498 L480 246 L928 262 L928 474Z" fill="${n.roof}"/>`),i&&s.push(i.roofMain),s.push(`<path d="M480 246 L928 262 L928 290 L500 272Z" fill="${n.roofDark}"/>`),s.push('<path d="M500 298 L810 284 L812 440 L480 452Z" fill="url(#ecco-vs-panel)" stroke="#4a76c2" stroke-width="3"/>'),s.push('<path d="M590 294 L592 446 M690 289 L694 443 M780 286 L784 441 M494 346 L810 332 M488 399 L811 386" stroke="#4a76c2" stroke-width="1.6" opacity=".8" fill="none"/>'),s.push(`<path d="M330 460 L520 244 M360 420 L497 266 M890 280 L890 470 M860 276 L860 472 M830 272 L830 470 M958 470 L1116 538 M1000 454 L1180 520 M1060 442 L1250 504" stroke="${n.roofDark}" stroke-width="2.2" fill="none" opacity=".8"/>`),s.push(`<path d="M330 500 L924 474 L924 706 L330 772Z" fill="${n.wallFront}"/>`),s.push(`<path d="M330 500 L924 474 L924 482 L330 508Z" fill="${n.wallSide}" opacity=".55"/>`),s.push(r(380,560,78,92)+r(500,552,78,92)+r(700,530,70,96)+r(800,574,112,112)+r(826,430,90,100));let l=[[380,560,78,92],[500,552,78,92],[700,530,70,96],[800,574,112,112],[826,430,90,100]];s.push(`<g stroke="${n.wallSide}" stroke-width="3" fill="none" opacity=".85">`+l.map(([d,h,p,f])=>`<path d="M${d+p/2} ${h} V${h+f} M${d} ${h+f/2} H${d+p}"/><rect x="${d}" y="${h}" width="${p}" height="${f}" rx="3"/><path d="M${d-5} ${h+f+4} H${d+p+5}" stroke-width="5"/>`).join("")+"</g>"),s.push(`<path d="M597 508 L664 540 L664 674 L597 650Z" fill="#6b4a2f" opacity=".85"/><path d="M606 520 L655 545 L655 664 L606 645Z" fill="${n.windowLit?"url(#ecco-vs-win)":"#a9c6e4"}"/>`),s.push('<circle cx="784" cy="594.5" r="4" fill="#ffd9a0"/>'+a(784,594.5,40)),s.push(a(418,606,70)+a(539,598,70)+a(735,578,64)),s.push('<rect x="905" y="256" width="72" height="222" fill="#6b3d36"/><rect x="899" y="250" width="84" height="12" fill="#4d2a26"/><path d="M905 330 L977 330 M905 400 L977 400" stroke="#4d2a26" stroke-width="2" opacity=".7"/>'),s.push(`<path d="M924 478 L990 436 L1306 436 L1349 506 L1112 578 L924 486Z" fill="${n.roof}"/>`),i&&s.push(i.roofGarage),s.push('<path d="M992 486 L1118 545 L1299 500 L1171 446Z" fill="url(#ecco-vs-panel)" stroke="#4a76c2" stroke-width="3"/>'),s.push(`<path d="M924 486 L1112 578 L1112 738 L924 706Z" fill="${n.wallGarage}"/>`),s.push(`<path d="M1112 578 L1349 507 L1349 742 L1112 738Z" fill="${n.wallSide}"/>`),s.push('<path d="M1133 598 L1313 548 L1313 676 L1133 720Z" fill="#3a4a66"/><path d="M1133 634 L1313 584 M1133 670 L1313 620 M1133 704 L1313 652" stroke="#2a3652" stroke-width="3" opacity=".8" fill="none"/>'),s.push('<rect x="958" y="526" width="60" height="112" rx="6" fill="#e7ecf5" opacity=".95"/><rect x="968" y="540" width="40" height="24" rx="3" fill="#1d2a47"/><circle cx="1010" cy="590" r="3.4" fill="#5eead4"/><path d="M958 622 L1018 642" stroke="#9aa7c2" stroke-width="3"/>'),s.push('<path d="M100 432 L170 438 L170 526 L100 516Z" fill="#e9eef7"/><path d="M170 438 L206 420 L206 512 L170 526Z" fill="#b7c3d6"/><path d="M100 432 L136 414 L206 420 L170 438Z" fill="#f6f8fc"/><rect x="112" y="452" width="46" height="8" rx="2" fill="#38b26b" opacity=".9"/><circle cx="118" cy="480" r="3" fill="#5eead4"/>'),s.push(`<g fill="${n.hedge}"><ellipse cx="60" cy="430" rx="70" ry="96"/><ellipse cx="1400" cy="560" rx="60" ry="110"/><ellipse cx="1240" cy="420" rx="46" ry="70"/></g>`),s.push('<g fill="#2a1d14" opacity=".85"><rect x="54" y="470" width="12" height="52"/><rect x="1394" y="620" width="12" height="60"/></g>'),s.push(`<g stroke="${n.roofDark}" stroke-width="4" opacity=".7">`+Array.from({length:10},(d,h)=>`<path d="M${230+h*30} 392 V${430+h%2*4}"/>`).join("")+'<path d="M230 404 H500 M230 420 H500" stroke-width="2"/></g>'),s.push(`<path d="M330 650 L490 640 L520 678 L360 696Z" fill="${n.path}" opacity=".75"/>`),s.push(`<g fill="${n.pathLine}" opacity=".55">`+[[210,770],[250,790],[300,810],[360,828],[430,842],[520,850]].map(([d,h])=>`<ellipse cx="${d}" cy="${h}" rx="22" ry="8"/>`).join("")+"</g>"),s.push('<g><rect x="1068" y="640" width="26" height="46" rx="4" fill="#cfd8e8" opacity=".9"/><circle cx="1081" cy="652" r="3" fill="#5eead4"/></g>'),s.push(`<g fill="#7a4a34"><path d="M900 690 L930 690 L926 722 L904 722Z"/><path d="M1000 700 L1034 700 L1030 730 L1004 730Z"/></g><g fill="${n.hedge}"><circle cx="915" cy="680" r="16"/><circle cx="1017" cy="690" r="18"/></g>`),s.push(`<ellipse cx="1090" cy="905" rx="150" ry="62" fill="${n.poolRim}"/><ellipse cx="1090" cy="897" rx="132" ry="50" fill="url(#ecco-vs-pool)"/>`),s.push(`<g fill="${n.hedge}"><ellipse cx="640" cy="474" rx="260" ry="30"/><ellipse cx="420" cy="800" rx="170" ry="30"/><ellipse cx="760" cy="840" rx="150" ry="26"/><ellipse cx="1310" cy="820" rx="150" ry="30"/><ellipse cx="560" cy="1000" rx="190" ry="32"/><ellipse cx="240" cy="640" rx="120" ry="24"/></g>`),s.push('<g fill="#e86fa0" opacity=".85"><circle cx="520" cy="470" r="7"/><circle cx="640" cy="462" r="6"/><circle cx="760" cy="470" r="7"/><circle cx="260" cy="636" r="6"/></g>'),s.push('<g fill="#f3ecff" opacity=".85"><circle cx="1240" cy="816" r="6"/><circle cx="1320" cy="828" r="7"/><circle cx="470" cy="996" r="6"/><circle cx="400" cy="796" r="6"/></g>');let u=[[232,530],[450,622],[610,690],[700,722],[900,722],[1160,960],[300,980]];return s.push("<g>"+u.map(([d,h])=>a(d,h,46)).join("")+"</g>"),s.push(`<g fill="#ffd9a0" opacity="${n.lampOpacity}">`+u.map(([d,h])=>`<circle cx="${d}" cy="${h}" r="4"/>`).join("")+"</g>"),i&&s.push(i.top),s.push("</svg>"),s.join("")}function ya(e){return`data:image/svg+xml;utf8,${encodeURIComponent(kt({...e,lamp:"rgb(255,178,86)"}))}`}var va={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z"};var Tc={bolt:"M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",shieldcheck:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",gauge:"M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",sparkle:"M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",chart:"M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6"},Nc={...va,...Tc},Oc=["home","sun","battery","pylon","forecast","bolt","shieldcheck","clock","gauge","swap","sparkle","chart","heart","chevron","alert"];function wa(e=Oc){return _`<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>${e.map(n=>fe`<symbol id=${`i-${n}`} viewBox="0 0 24 24"><path d=${Nc[n]??""} fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"></path></symbol>`)}</defs></svg>`}function be(e,n="ecco-icon"){return _`<svg class=${n} width="22" height="22" aria-hidden="true" focusable="false"><use href=${`#i-${e}`}></use></svg>`}var Ic={solar:"ecco-a-solar",house:"ecco-a-house",import:"ecco-a-import",export:"ecco-a-export",battery:"ecco-a-battery"},_a={ok:"ecco-t-ok",warn:"ecco-t-warn",info:"ecco-t-info",solar:"ecco-a-solar",neutral:"ecco-t-neutral"},Lc={free:"ecco-a-free",gentle:"ecco-a-gentle",dump:"ecco-a-dump",import:"ecco-a-import",ok:"ecco-t-ok",warn:"ecco-t-warn",neutral:"ecco-t-neutral"},$c={ok:"ecco-t-ok",import:"ecco-a-import",warn:"ecco-t-warn",info:"ecco-t-info"};function ka(e){return _`<section class="ecco-dock ecco-a-solar ecco-shell__today" aria-label=${e.eyebrow}>
    <header class="ecco-dock__head"><span class="ecco-eyebrow">${e.eyebrow}</span>
      ${e.forecast?_`<span class=${`ecco-chip ecco-chip--tone ${_a[e.forecast.tone]}`}>${e.forecast.text}${e.forecast.kind?_` <span class="ecco-kind">${e.forecast.kind}</span>`:y}</span>`:y}
    </header>
    ${e.tiles.length?_`<div class="ecco-tiles">${e.tiles.map(n=>_`<div class=${`ecco-tile ecco-tile--bar ${Ic[n.tone]}`} data-tile=${n.key}>
            <div class="ecco-tile__body"><span class="ecco-tile__label">${n.label}</span>
              <span class="ecco-tile__value">${n.value===null?x.pins.none:_`${n.value} <span class="ecco-unit">${n.unit}</span>`}</span>
              ${n.sub?_`<span class="ecco-tile__sub">${n.sub}</span>`:_`<span class="ecco-tile__sub ecco-kind">${n.kind}</span>`}</div></div>`)}</div>`:y}
    ${e.tariff?_`<div class="ecco-shell__tariff"><span class=${`ecco-chip ecco-chip--tone ${_a[e.tariff.tone]}`}>${e.tariff.text}</span></div>`:y}
  </section>`}function Sa(e=null){return _`<div class="ecco-advice-bar ecco-a-gentle" data-advice>${be("sparkle")}<p>${x.advice.sentence}${e?_` <b data-advice-forecast>${e}.</b>`:y}</p></div>`}function Ea(e,n){let t=D(n==="not-installed"?x.placeholder.notInstalled:x.placeholder.notBuilt,{tag:e});return _`<section class="ecco-dock ecco-t-neutral ecco-shell__placeholder" data-placeholder=${e} role="status"><p class="ecco-shell__placeholder-text">${t}</p></section>`}function Pa(e){return e.length?_`<section class="ecco-dock ecco-protect-wrap ecco-shell__protect" aria-label=${x.protections.heading}>
    <p class="ecco-eyebrow ecco-shell__protect-h">${x.protections.heading}</p>
    <div class="ecco-protect">${e.map(n=>_`<div class=${`ecco-protect__item ${$c[n.tone]}`} data-protect=${n.key}><span class="ecco-icon-badge ecco-icon-badge--tint">${be(n.icon)}</span><p class="ecco-protect__text"><b>${n.title}</b>${n.text?_` ${n.text}`:y}</p></div>`)}</div>
  </section>`:y}function Ma(e,n){return _`<nav class="ecco-nav-tiles" aria-label=${x.nav.ariaLabel}>${e.map(t=>_`<a class=${`ecco-nav-tile ${Lc[t.accent]}`} href=${t.href} data-nav=${t.key} @click=${o=>n(t.href,o)}>
      <span class="ecco-icon-badge ecco-icon-badge--tint">${be(t.icon)}</span>
      <span><span class="ecco-nav-tile__title">${t.title}</span><span class="ecco-nav-tile__line">${t.line}</span></span>
      ${be("chevron","ecco-icon ecco-icon--sm")}
    </a>`)}</nav>`}function Aa(e,n,t,o){let r=t.vector,a=!r&&t.enteringFromVector===!0;return{sh:e.sh,crop:n.crop,focus:e.focus,plate:{pw:e.transform.pw,pl:e.transform.pl,pt:e.transform.pt},mode:r?"vector":"plate",plateUrl:t.url,previousUrl:t.previousUrl,crossfadeMs:n.scene.crossfade_ms??900,vectorSvg:r||a?kt({night:e.scene.night,moonPhase:e.scene.moonPhase,christmas:e.scene.season==="christmas"}):null,fromVector:a,routes:e.routes,aura:e.aura,stopped:e.stopped.stopped,title:e.title,chip:e.chip,pins:e.placement.placed.map(i=>({spec:e.specs.find(s=>s.key===i.key),box:i.box})),gauge:e.gauge,onPlateError:o}}function Ra(e){let{m:n,c:t}=e;return _`<div
    class="ecco-shell ecco-scope"
    data-ecco-theme="dark"
    data-ecco-density=${n.wall?"wall":"normal"}
    data-ecco-perf=${e.perf}
    data-layout=${t.layout}
    data-mode=${t.mode}
    data-focus=${n.focus??"none"}
    data-cls=${n.cls}
    ?data-stopped=${n.stopped.stopped}
    style=${e.style}
  >
    ${wa()}
    <div class=${`ecco-shell__grid ecco-shell__grid--${t.layout}`}>
      ${e.scene}
      <div class="ecco-lip">
        <div class=${`ecco-shell__docks${t.layout==="band"?" ecco-shell__docks--two":""}`}>
          ${n.advice?Sa(n.adviceForecast):y} ${e.slots.map((o,r)=>_`<div class="ecco-shell__dockslot" data-dock=${r}>${o}</div>`)} ${n.today?ka(n.today):y}
        </div>
      </div>
    </div>
    ${Pa(n.protections)} ${n.nav.length?Ma(n.nav,e.go):y}
    ${n.diagnostics.length?_`<p class="ecco-shell__diag">${n.diagnostics.join(". ")}</p>`:y}
  </div>`}var Ca={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},On=e=>(...n)=>({_$litDirective$:e,values:n}),Me=class{constructor(n){}get _$AU(){return this._$AM._$AU}_$AT(n,t,o){this._$Ct=n,this._$AM=t,this._$Ci=o}_$AS(n,t){return this.update(n,t)}update(n,t){return this.render(...t)}};var{I:bp}=Bt;var Dc={},Ta=(e,n=Dc)=>e._$AH=n;var Na=On(class extends Me{constructor(){super(...arguments),this.key=y}render(e,n){return this.key=e,n}update(e,[n,t]){return n!==this.key&&(Ta(e),this.key=n),t}});var Be=class extends Me{constructor(n){if(super(n),this.it=y,n.type!==Ca.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(n){if(n===y||n==null)return this._t=void 0,this.it=n;if(n===J)return n;if(typeof n!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(n===this.it)return this._t;this.it=n;let t=[n];return t.raw=t,this._t={_$litType$:this.constructor.resultType,strings:t,values:[]}}};Be.directiveName="unsafeHTML",Be.resultType=1;var St=On(Be);var Wc=e=>e*Math.PI/180,I=e=>(Math.round(e*10)/10).toFixed(1),In=e=>Math.max(0,Math.min(100,e));function Ae(e,n){let t=Wc(135+270*In(e)/100);return{x:110+n*Math.cos(t),y:110+n*Math.sin(t)}}function Et(e,n,t){let o=Ae(e,t),r=Ae(n,t),a=(n-e)*2.7>180?1:0;return`M${I(o.x)} ${I(o.y)} A${t} ${t} 0 ${a} 1 ${I(r.x)} ${I(r.y)}`}function Oa(e){let n=e.level===null||!Number.isFinite(e.level)?null:In(e.level),t=e.target===null||!Number.isFinite(e.target)?null:In(e.target),o=e.predicted===null||!Number.isFinite(e.predicted)?null:In(e.predicted),r=[],a=0;for(let i=0;i<51;i++){let s=i*2,c=s%10===0,l=Ae(s,95),u=Ae(s,86+(c?20:15)),d=n!==null&&s<=n;d&&(a+=1),r.push(`<line class="ecco-gauge__tick" x1="${I(l.x)}" y1="${I(l.y)}" x2="${I(u.x)}" y2="${I(u.y)}"${c?" data-major":""}${d?" data-lit":""}/>`)}if(r.push(`<path class="ecco-gauge__track" d="${Et(0,100,86)}" pathLength="100"/>`),n!==null&&o!==null&&o>n){let i=t===null?o:Math.min(o,t);i>n&&r.push(`<path class="ecco-gauge__pred" d="${Et(n,i,86)}" pathLength="100"/>`)}if(n!==null&&r.push(`<path class="ecco-gauge__fill" d="${Et(0,100,86)}" pathLength="100" style="--ecco-p:${I(n)}"/>`),t!==null){let i=Ae(t,86),s=Ae(t,112);r.push(`<line class="ecco-gauge__flag-line" x1="${I(i.x)}" y1="${I(i.y)}" x2="${I(s.x-6)}" y2="${I(s.y)}"/><rect class="ecco-gauge__flag-box" x="${I(s.x-8)}" y="${I(s.y-11)}" width="30" height="22" rx="11"/><text class="ecco-gauge__flag-text" x="${I(s.x+7)}" y="${I(s.y)}">${Math.round(t)}</text>`)}return{svg:`<svg viewBox="0 0 220 220" aria-hidden="true" focusable="false">${r.join("")}</svg>`,valueText:n===null?"--":String(Math.round(n)),lit:a}}var Fc={house:"ecco-a-house",solar:"ecco-a-solar",battery:"ecco-a-battery",import:"ecco-a-import",export:"ecco-a-export",alert:"ecco-t-alert",warn:"ecco-t-warn",neutral:"ecco-t-neutral"};function Uc(e){return _`<svg class="ecco-scene__routes" viewBox="0 0 1448 1086" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">
    ${e.map(n=>fe`<g style=${`--rc:var(${n.colour})`} data-route=${n.key} data-state=${n.state} ?data-dim=${n.dim}>${n.state==="moving"?fe`<path class="ecco-route ecco-route--glow" d=${n.d}></path><path class="ecco-route ecco-route--base" d=${n.d}></path><path class="ecco-route ecco-route--pk" d=${n.d} style=${`animation-duration:${(n.cycleS??2.6).toFixed(2)}s;animation-direction:${n.reversed?"reverse":"normal"}`}></path>`:n.state==="idle"?fe`<path class="ecco-route ecco-route--base ecco-route--idle" d=${n.d}></path>`:fe`<path class="ecco-route ecco-route--base ecco-route--dead" d=${n.d}></path>`}</g>`)}
  </svg>`}function Gc(e,n){return _`<div class=${`ecco-pin ecco-scene__over ${Fc[e.tone]}`} ?data-idle=${e.idle} ?data-unknown=${e.unknown} data-pin=${e.key} role="group" aria-label=${e.aria} style=${`left:${n.x.toFixed(1)}px;top:${n.y.toFixed(1)}px`}>
    <span class="ecco-pin__badge">${be(e.icon)}</span>
    <span class="ecco-pin__body">
      <span class="ecco-pin__label">${e.label}${e.kind?_` <span class="ecco-kind">${e.kind}</span>`:y}</span>
      <span class="ecco-pin__value">${e.value.text}${e.value.unit?_`<span class="ecco-unit">${e.value.unit}</span>`:y}</span>
      ${e.sub?_`<span class="ecco-pin__sub">${e.sub}</span>`:y}
      ${e.key==="grid"&&e.detail?_`<span class="ecco-sr">${e.detail}</span>`:y}
    </span>
    ${e.ring?_`<span class="ecco-ring ecco-ring--sm ecco-a-battery" role="img" aria-label=${gr(e.ring.pct)} style=${`--ecco-p:${Math.round(e.ring.pct)}`}
          ><svg viewBox="0 0 48 48" aria-hidden="true"><circle class="ecco-ring__track" cx="24" cy="24" r="21" pathLength="100"></circle><circle class="ecco-ring__fill" cx="24" cy="24" r="21" pathLength="100"></circle></svg
          ><span class="ecco-ring__label"><span class="ecco-ring__value">${hr(e.ring.pct)}</span></span></span
        >`:y}
  </div>`}function Hc(e){let n=Oa(e.model);return _`<div class=${`ecco-gauge ecco-a-gentle ecco-scene__over ecco-scene__gauge${e.grey?" ecco-gauge--grey":""}`} ?data-grey=${e.grey} role="img" aria-label=${e.model.ariaLabel} style=${`left:${e.rect.x.toFixed(1)}px;top:${e.rect.y.toFixed(1)}px;--ecco-gauge-size:${e.rect.w}px`}>
    ${St(n.svg)}
    <div class="ecco-gauge__label"><span class="ecco-gauge__value">${n.valueText}${n.valueText==="--"?y:_`<span class="ecco-unit">${x.pins.unitPct}</span>`}</span><span class="ecco-gauge__cap">${e.model.caption}</span></div>
  </div>`}function Ia(e){let n=`--pw:${e.plate.pw.toFixed(1)}px;--pl:${e.plate.pl.toFixed(1)}px;--pt:${e.plate.pt.toFixed(1)}px`,t=e.previousUrl!==null||e.fromVector;return _`<div class="ecco-scene ecco-a-battery" style=${`--sh:${Math.round(e.sh)}px;--ecco-crossfade:${e.crossfadeMs}ms`} data-scene=${e.mode} data-crop=${e.crop} data-focus=${e.focus??"none"} role="group" aria-label=${e.mode==="plate"?x.scene.ariaPlate:x.scene.ariaVector}>
    <div class="ecco-scene__plate" style=${n}>
      ${e.mode==="plate"&&e.previousUrl?_`<img class="ecco-scene__img ecco-scene__img--prev" src=${e.previousUrl} alt="" aria-hidden="true" @error=${()=>e.onPlateError(e.previousUrl)} />`:y}
      ${e.mode==="plate"&&e.plateUrl?Na(e.plateUrl,_`<img class="ecco-scene__img ecco-scene__img--cur" ?data-entering=${t} src=${e.plateUrl} alt="" aria-hidden="true" @error=${()=>e.onPlateError(e.plateUrl)} />`):y}
      ${(e.mode==="vector"||e.fromVector)&&e.vectorSvg?_`<div class="ecco-scene__vector">${St(e.vectorSvg)}</div>`:y}
      ${Uc(e.routes)}
    </div>
    ${e.aura?_`<div class=${`ecco-scene__aura ecco-a-${e.aura.accent}`} ?data-idle=${e.aura.idle} style=${`left:${e.aura.x.toFixed(1)}px;top:${e.aura.y.toFixed(1)}px`} aria-hidden="true"></div>`:y}
    <div class="ecco-scene__veil ecco-scene__veil--top"></div>
    <div class="ecco-scene__veil ecco-scene__veil--bottom"></div>
    ${e.stopped?_`<div class="ecco-scene__veil ecco-scene__veil--alert" aria-hidden="true"></div>`:y}
    <div class="ecco-title-chip ecco-scene__over" ?data-compact=${e.chip.compact} style=${`left:${e.chip.x}px;top:${e.chip.y}px`}>
      <span class="ecco-title-chip__brand"><b>${e.title.brand.first}</b>${e.title.brand.rest}</span>
      <h2 class="ecco-title-chip__h">${e.title.headline}</h2>
      ${e.title.subtitle?_`<p class="ecco-title-chip__s">${e.title.subtitle}</p>`:y}
    </div>
    ${e.gauge?Hc(e.gauge):y}
    ${e.pins.map(o=>Gc(o.spec,o.box))}
  </div>`}var Ve="ecco-scene-shell",af="0.1.0",Kc={home:8,gentle:7,masters:6,strategy:8,history:6},zc=3e4,Bc=6e4,Ln=class extends ne{constructor(){super(...arguments);this._config=null;this._ids=[];this._refs=null;this._nowMs=Date.now();this._shellW=0;this._stage=null;this._perf="full";this._lowReason=!1;this._frames=[];this._gauge=null;this._measuredPins={};this._measuredChip=null;this._kids=new Map;this._plate=null;this._plateKey="";this._lowCopy=null;this._ro=null;this._tick=0;this._plateTick=0;this._fade=0;this._raf=0;this._roFrame=0;this._renders=0;this._model=null;this._onGauge=t=>{t.stopPropagation();let o=fo(t.detail);po(o,this._gauge)||(this._gauge=o,this.requestUpdate())};this._onProfile=()=>{this.requestUpdate()};this._plateError=t=>{this._plate?.reportError(t).then(()=>this._plateChanged())};this._go=(t,o)=>{go(o)&&mo(t,bo())&&o.preventDefault()}}static getStubConfig(){return{type:`custom:${Ve}`,mode:"home",nodes:{solar:"sensor.ecco_pv_power",house:"sensor.ecco_house_power",battery_power:"sensor.ecco_battery_power",battery_soc:"sensor.ecco_battery_soc",grid_power:"sensor.ecco_grid_power"}}}setConfig(t){let o=eo(t);if(!o.ok||!o.config)throw new Error(`ECCO scene shell: ${o.errors.join(" ")}`);let r=this._config?this._config.docks.map(an):[];this._config=o.config,this._ids=no(o.config),this._refs=null,this._plateKey="",this._plate=null,r.join("|")!==o.config.docks.map(an).join("|")&&this._kids.clear(),this._applyHostAttrs(),this.isConnected&&this._measurePerf(),this.requestUpdate()}set hass(t){this._hass=t;for(let r of this._kids.values())r.result?.kind==="element"&&qn(r.result.element,t);let o=so(t?.states,this._ids);co(this._refs,o)&&(this._refs=o,this.requestUpdate())}get hass(){return this._hass}getCardSize(){return this._config?Kc[this._config.mode]:8}getGridOptions(){return{columns:"full",rows:"auto"}}get renderCount(){return this._renders}connectedCallback(){super.connectedCallback(),this.addEventListener(et,this._onGauge),this.addEventListener(nt,this._onGauge),window.addEventListener(_t,this._onProfile),this._tick=window.setInterval(()=>{this._nowMs=Date.now(),this._pollPlate(),this.requestUpdate()},zc),this._plateTick=window.setInterval(()=>this._pollPlate(),Bc),this._measurePerf()}disconnectedCallback(){super.disconnectedCallback(),this.removeEventListener(et,this._onGauge),this.removeEventListener(nt,this._onGauge),window.removeEventListener(_t,this._onProfile),window.clearInterval(this._tick),window.clearInterval(this._plateTick),window.clearTimeout(this._fade),window.cancelAnimationFrame(this._raf),window.clearTimeout(this._roFrame),this._roFrame=0,this._ro?.disconnect(),this._ro=null}_applyHostAttrs(){let t=this._config;this.setAttribute("data-ecco-perf",this._perf),t?.motion==="off"?this.setAttribute("data-ecco-motion","off"):this.removeAttribute("data-ecco-motion")}_measurePerf(){let t=this._config,o=()=>({reducedTransparency:typeof matchMedia=="function"&&matchMedia("(prefers-reduced-transparency: reduce)").matches,deviceMemory:navigator.deviceMemory,hardwareConcurrency:navigator.hardwareConcurrency,frameMs:this._frames}),r=()=>{let s=ma(t?.perf??"auto",o(),this._lowReason);s==="low"&&(this._lowReason=!0),s!==this._perf&&(this._perf=s,this._applyHostAttrs(),this._lowCopy=null,this.requestUpdate())};if(r(),(t?.perf??"auto")!=="auto"||this._frames.length>=2||typeof requestAnimationFrame!="function")return;let a=0,i=s=>{a&&this._frames.push(s-a),a=s,this._frames.length<2?this._raf=requestAnimationFrame(i):r()};this._raf=requestAnimationFrame(s=>{a=s,this._raf=requestAnimationFrame(i)})}_plateEnv(){let t=()=>this._hass;return{now:()=>Date.now(),resolveMedia:async o=>{let r={type:"media_source/resolve_media",media_content_id:o};if(!io(r,this._model?.mediaIds??[]))throw new Error("call refused");let a=t();if(!a?.callWS)throw new Error("no websocket");let i=await a.callWS(r);if(typeof i?.url!="string")throw new Error("no url");return t()?.hassUrl?t().hassUrl(i.url):i.url},preload:o=>new Promise(r=>{let a=new Image;a.onload=()=>r(!0),a.onerror=()=>r(!1),a.src=o})}}_pollPlate(){let t=this._model,o=this._plate;!t||!o||(o.want(t.plateRef).then(r=>r&&this._plateChanged()),o.refreshIfDue().then(r=>r&&this._plateChanged()))}_plateChanged(){window.clearTimeout(this._fade),this._lowCopy=null,this._fade=window.setTimeout(()=>{this._plate?.endCrossfade()&&this.requestUpdate()},(this._config?.scene.crossfade_ms??900)+60),this.requestUpdate()}_makeLowCopy(t){if(this._lowCopy?.url===t)return;this._lowCopy={url:t,data:""};let o=new Image;o.onload=()=>{try{let r=document.createElement("canvas");r.width=200,r.height=Math.max(1,Math.round(200*o.naturalHeight/Math.max(1,o.naturalWidth)));let a=r.getContext("2d");if(!a)return;a.drawImage(o,0,0,r.width,r.height),this._lowCopy={url:t,data:r.toDataURL("image/jpeg",.6)},this.requestUpdate()}catch{}},o.src=t}_ensureKids(){let t=this._config;if(t){t.docks.forEach((o,r)=>{let a=an(o),i=this._kids.get(r);if(i&&i.key===a)return;let s={key:a,result:null};this._kids.set(r,s),oo(o,Jn(),{perf:this._perf,motion:t.motion}).then(c=>{this._kids.get(r)===s&&(s.result=c,c.kind==="element"?qn(c.element,this._hass):c.reason==="not-installed"&&ro(o,Jn()).then(()=>{this._kids.get(r)===s&&(this._kids.delete(r),this._ensureKids(),this.requestUpdate())}),this.requestUpdate())})});for(let o of[...this._kids.keys()])o>=t.docks.length&&this._kids.delete(o)}}_attachKids(t){let o=this.renderRoot;for(let[r,a]of this._kids){let i=o.querySelector(`[data-dock="${r}"]`);if(!i||a.result?.kind!=="element")continue;let s=a.result.element;s.parentNode!==i&&(i.appendChild(s),s.dispatchEvent(new CustomEvent(uo))),ao(a.result.element,{perf:this._perf,motion:this._config?.motion==="off"?"off":"auto",density:t.wall?"wall":"normal",sceneGauge:t.gaugeOnScene})}}_observe(){if(this._ro)return;let t=this.renderRoot.querySelector(".ecco-shell");if(typeof ResizeObserver>"u"||!t)return;this._ro=new ResizeObserver(r=>{let a=!1;for(let i of r)if(i.target===t){let s=Math.round(i.contentRect.width);s>0&&Math.abs(s-this._shellW)>=1&&(this._shellW=s,a=!0)}else{let s=Math.round(i.contentRect.width),c=Math.round(i.contentRect.height);s>0&&c>0&&(!this._stage||Math.abs(this._stage.w-s)>=1||Math.abs(this._stage.h-c)>=1)&&(this._stage={w:s,h:c},a=!0)}a&&!this._roFrame&&(this._roFrame=window.setTimeout(()=>{this._roFrame=0,this.requestUpdate()},0))}),this._ro.observe(t);let o=this.renderRoot.querySelector(".ecco-scene");o&&this._ro.observe(o)}_measureBoxes(){let t=this.renderRoot,o=!1,r={};t.querySelectorAll("[data-pin]").forEach(s=>{let c=s.dataset.pin,l={w:Math.ceil(s.offsetWidth),h:Math.ceil(s.offsetHeight)};r[c]=l;let u=this._measuredPins[c];(!u||Math.abs(u.w-l.w)>2||Math.abs(u.h-l.h)>2)&&(o=!0)});let a=t.querySelector(".ecco-title-chip"),i=null;a&&(i={w:Math.ceil(a.offsetWidth),h:Math.ceil(a.offsetHeight)},(!this._measuredChip||Math.abs(this._measuredChip.w-i.w)>2||Math.abs(this._measuredChip.h-i.h)>2)&&(o=!0)),o&&(this._measuredPins=r,this._measuredChip=i,this.requestUpdate())}willUpdate(){this._ensureKids()}updated(t){this._renders+=1,this._observe();let o=this._model;if(o){this._attachKids(o),this._measureBoxes(),this._plate||(this._plate=new Cn(this._plateEnv()));let r=o.plateRef?JSON.stringify(o.plateRef):"";r!==this._plateKey&&(this._plateKey=r,this._pollPlate())}}render(){let t=this._config;if(!t)return y;let o=this._shellW||this.getBoundingClientRect().width||1e3,r={config:t,states:this._hass?.states??{},nowMs:this._nowMs,timeZone:this._hass?.config?.time_zone,profile:ga(t.scene.profile,ha(typeof window<"u"?window:null)),shellW:o,measured:{pins:this._measuredPins,chip:this._measuredChip,stage:this._stage},gauge:this._gauge,healthFn:this.healthWord},a=ra(r);this._model=a;let i=this._plate?.view()??{url:null,previousUrl:null,vector:!0,status:"none"},s=i.vector,c=s?{night:a.scene.night,moonPhase:a.scene.moonPhase,christmas:a.scene.season==="christmas"}:null,l=this._perf==="low";l&&i.url&&this._makeLowCopy(i.url);let u=s&&c?l?null:ya(c):l&&this._lowCopy?.data?this._lowCopy.data:i.url,d=[`--ecco-plate-url:${u?ho(u):"none"}`];a.wall&&d.push("--ecco-wall-k:1.25");let h=Ia(Aa(a,t,i,this._plateError)),p=t.docks.map((f,b)=>{let k=this._kids.get(b);return k?.result?.kind==="placeholder"?Ea(k.result.tag,k.result.reason):y});return Ra({m:a,c:t,perf:this._perf,style:d.join(";"),scene:h,slots:p,go:this._go})}};Ln.styles=[se(jt),se(Yt),se(Xt),se(Zt)];typeof customElements<"u"&&!customElements.get(Ve)&&customElements.define(Ve,Ln);if(typeof window<"u"){let e=window;e.customCards=e.customCards??[],e.customCards.some(n=>n.type===Ve)||e.customCards.push({type:Ve,name:"ECCO Scene Shell",description:x.card.description})}export{Ln as EccoSceneShell,Ve as TAG,af as VERSION};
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

lit-html/directive-helpers.js:
  (**
   * @license
   * Copyright 2020 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/directives/keyed.js:
  (**
   * @license
   * Copyright 2021 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
