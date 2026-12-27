var za=Object.defineProperty;var Xn=e=>{throw TypeError(e)};var Ka=(e,t,n)=>t in e?za(e,t,{enumerable:!0,configurable:!0,writable:!0,value:n}):e[t]=n;var Kt=(e,t,n)=>Ka(e,typeof t!="symbol"?t+"":t,n),Zn=(e,t,n)=>t.has(e)||Xn("Cannot "+n);var Vt=(e,t,n)=>(Zn(e,t,"read from private field"),n?n.call(e):t.get(e)),Qn=(e,t,n)=>t.has(e)?Xn("Cannot add the same private member more than once"):t instanceof WeakSet?t.add(e):t.set(e,n),jt=(e,t,n,o)=>(Zn(e,t,"write to private field"),o?o.call(e,n):t.set(e,n),n);var _t=globalThis,yt=_t.ShadowRoot&&(_t.ShadyCSS===void 0||_t.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,Bt=Symbol(),Jn=new WeakMap,Ve=class{constructor(t,n,o){if(this._$cssResult$=!0,o!==Bt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=n}get styleSheet(){let t=this.o,n=this.t;if(yt&&t===void 0){let o=n!==void 0&&n.length===1;o&&(t=Jn.get(n)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),o&&Jn.set(n,t))}return t}toString(){return this.cssText}},je=e=>new Ve(typeof e=="string"?e:e+"",void 0,Bt),Yt=(e,...t)=>{let n=e.length===1?e[0]:t.reduce((o,r,a)=>o+(s=>{if(s._$cssResult$===!0)return s.cssText;if(typeof s=="number")return s;throw Error("Value passed to 'css' function must be a 'css' function result: "+s+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(r)+e[a+1],e[0]);return new Ve(n,e,Bt)},eo=(e,t)=>{if(yt)e.adoptedStyleSheets=t.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of t){let o=document.createElement("style"),r=_t.litNonce;r!==void 0&&o.setAttribute("nonce",r),o.textContent=n.cssText,e.appendChild(o)}},qt=yt?e=>e:e=>e instanceof CSSStyleSheet?(t=>{let n="";for(let o of t.cssRules)n+=o.cssText;return je(n)})(e):e;var{is:Va,defineProperty:ja,getOwnPropertyDescriptor:Ba,getOwnPropertyNames:Ya,getOwnPropertySymbols:qa,getPrototypeOf:Xa}=Object,xt=globalThis,to=xt.trustedTypes,Za=to?to.emptyScript:"",Qa=xt.reactiveElementPolyfillSupport,Be=(e,t)=>e,Xt={toAttribute(e,t){switch(t){case Boolean:e=e?Za:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let n=e;switch(t){case Boolean:n=e!==null;break;case Number:n=e===null?null:Number(e);break;case Object:case Array:try{n=JSON.parse(e)}catch{n=null}}return n}},oo=(e,t)=>!Va(e,t),no={attribute:!0,type:String,converter:Xt,reflect:!1,useDefault:!1,hasChanged:oo};Symbol.metadata??=Symbol("metadata"),xt.litPropertyMetadata??=new WeakMap;var he=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,n=no){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(t,n),!n.noAccessor){let o=Symbol(),r=this.getPropertyDescriptor(t,o,n);r!==void 0&&ja(this.prototype,t,r)}}static getPropertyDescriptor(t,n,o){let{get:r,set:a}=Ba(this.prototype,t)??{get(){return this[n]},set(s){this[n]=s}};return{get:r,set(s){let l=r?.call(this);a?.call(this,s),this.requestUpdate(t,l,o)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??no}static _$Ei(){if(this.hasOwnProperty(Be("elementProperties")))return;let t=Xa(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(Be("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Be("properties"))){let n=this.properties,o=[...Ya(n),...qa(n)];for(let r of o)this.createProperty(r,n[r])}let t=this[Symbol.metadata];if(t!==null){let n=litPropertyMetadata.get(t);if(n!==void 0)for(let[o,r]of n)this.elementProperties.set(o,r)}this._$Eh=new Map;for(let[n,o]of this.elementProperties){let r=this._$Eu(n,o);r!==void 0&&this._$Eh.set(r,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let n=[];if(Array.isArray(t)){let o=new Set(t.flat(1/0).reverse());for(let r of o)n.unshift(qt(r))}else t!==void 0&&n.push(qt(t));return n}static _$Eu(t,n){let o=n.attribute;return o===!1?void 0:typeof o=="string"?o:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,n=this.constructor.elementProperties;for(let o of n.keys())this.hasOwnProperty(o)&&(t.set(o,this[o]),delete this[o]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return eo(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,n,o){this._$AK(t,o)}_$ET(t,n){let o=this.constructor.elementProperties.get(t),r=this.constructor._$Eu(t,o);if(r!==void 0&&o.reflect===!0){let a=(o.converter?.toAttribute!==void 0?o.converter:Xt).toAttribute(n,o.type);this._$Em=t,a==null?this.removeAttribute(r):this.setAttribute(r,a),this._$Em=null}}_$AK(t,n){let o=this.constructor,r=o._$Eh.get(t);if(r!==void 0&&this._$Em!==r){let a=o.getPropertyOptions(r),s=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:Xt;this._$Em=r;let l=s.fromAttribute(n,a.type);this[r]=l??this._$Ej?.get(r)??l,this._$Em=null}}requestUpdate(t,n,o,r=!1,a){if(t!==void 0){let s=this.constructor;if(r===!1&&(a=this[t]),o??=s.getPropertyOptions(t),!((o.hasChanged??oo)(a,n)||o.useDefault&&o.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(s._$Eu(t,o))))return;this.C(t,n,o)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,n,{useDefault:o,reflect:r,wrapped:a},s){o&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,s??n??this[t]),a!==!0||s!==void 0)||(this._$AL.has(t)||(this.hasUpdated||o||(n=void 0),this._$AL.set(t,n)),r===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,a]of this._$Ep)this[r]=a;this._$Ep=void 0}let o=this.constructor.elementProperties;if(o.size>0)for(let[r,a]of o){let{wrapped:s}=a,l=this[r];s!==!0||this._$AL.has(r)||l===void 0||this.C(r,void 0,a,l)}}let t=!1,n=this._$AL;try{t=this.shouldUpdate(n),t?(this.willUpdate(n),this._$EO?.forEach(o=>o.hostUpdate?.()),this.update(n)):this._$EM()}catch(o){throw t=!1,this._$EM(),o}t&&this._$AE(n)}willUpdate(t){}_$AE(t){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(t){}firstUpdated(t){}};he.elementStyles=[],he.shadowRootOptions={mode:"open"},he[Be("elementProperties")]=new Map,he[Be("finalized")]=new Map,Qa?.({ReactiveElement:he}),(xt.reactiveElementVersions??=[]).push("2.1.2");var on=globalThis,ro=e=>e,kt=on.trustedTypes,ao=kt?kt.createPolicy("lit-html",{createHTML:e=>e}):void 0,po="$lit$",xe=`lit$${Math.random().toFixed(9).slice(2)}$`,ho="?"+xe,Ja=`<${ho}>`,Me=document,qe=()=>Me.createComment(""),Xe=e=>e===null||typeof e!="object"&&typeof e!="function",rn=Array.isArray,ei=e=>rn(e)||typeof e?.[Symbol.iterator]=="function",Zt=`[ 	
\f\r]`,Ye=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,io=/-->/g,so=/>/g,Ae=RegExp(`>|${Zt}(?:([^\\s"'>=/]+)(${Zt}*=${Zt}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),co=/'/g,lo=/"/g,fo=/^(?:script|style|textarea|title)$/i,an=e=>(t,...n)=>({_$litType$:e,strings:t,values:n}),v=an(1),jc=an(2),Bc=an(3),fe=Symbol.for("lit-noChange"),S=Symbol.for("lit-nothing"),uo=new WeakMap,Te=Me.createTreeWalker(Me,129);function go(e,t){if(!rn(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return ao!==void 0?ao.createHTML(t):t}var ti=(e,t)=>{let n=e.length-1,o=[],r,a=t===2?"<svg>":t===3?"<math>":"",s=Ye;for(let l=0;l<n;l++){let c=e[l],d,u,p=-1,g=0;for(;g<c.length&&(s.lastIndex=g,u=s.exec(c),u!==null);)g=s.lastIndex,s===Ye?u[1]==="!--"?s=io:u[1]!==void 0?s=so:u[2]!==void 0?(fo.test(u[2])&&(r=RegExp("</"+u[2],"g")),s=Ae):u[3]!==void 0&&(s=Ae):s===Ae?u[0]===">"?(s=r??Ye,p=-1):u[1]===void 0?p=-2:(p=s.lastIndex-u[2].length,d=u[1],s=u[3]===void 0?Ae:u[3]==='"'?lo:co):s===lo||s===co?s=Ae:s===io||s===so?s=Ye:(s=Ae,r=void 0);let h=s===Ae&&e[l+1].startsWith("/>")?" ":"";a+=s===Ye?c+Ja:p>=0?(o.push(d),c.slice(0,p)+po+c.slice(p)+xe+h):c+xe+(p===-2?l:h)}return[go(e,a+(e[n]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),o]},Ze=class e{constructor({strings:t,_$litType$:n},o){let r;this.parts=[];let a=0,s=0,l=t.length-1,c=this.parts,[d,u]=ti(t,n);if(this.el=e.createElement(d,o),Te.currentNode=this.el.content,n===2||n===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(r=Te.nextNode())!==null&&c.length<l;){if(r.nodeType===1){if(r.hasAttributes())for(let p of r.getAttributeNames())if(p.endsWith(po)){let g=u[s++],h=r.getAttribute(p).split(xe),w=/([.?@])?(.*)/.exec(g);c.push({type:1,index:a,name:w[2],strings:h,ctor:w[1]==="."?Jt:w[1]==="?"?en:w[1]==="@"?tn:Ie}),r.removeAttribute(p)}else p.startsWith(xe)&&(c.push({type:6,index:a}),r.removeAttribute(p));if(fo.test(r.tagName)){let p=r.textContent.split(xe),g=p.length-1;if(g>0){r.textContent=kt?kt.emptyScript:"";for(let h=0;h<g;h++)r.append(p[h],qe()),Te.nextNode(),c.push({type:2,index:++a});r.append(p[g],qe())}}}else if(r.nodeType===8)if(r.data===ho)c.push({type:2,index:a});else{let p=-1;for(;(p=r.data.indexOf(xe,p+1))!==-1;)c.push({type:7,index:a}),p+=xe.length-1}a++}}static createElement(t,n){let o=Me.createElement("template");return o.innerHTML=t,o}};function Oe(e,t,n=e,o){if(t===fe)return t;let r=o!==void 0?n._$Co?.[o]:n._$Cl,a=Xe(t)?void 0:t._$litDirective$;return r?.constructor!==a&&(r?._$AO?.(!1),a===void 0?r=void 0:(r=new a(e),r._$AT(e,n,o)),o!==void 0?(n._$Co??=[])[o]=r:n._$Cl=r),r!==void 0&&(t=Oe(e,r._$AS(e,t.values),r,o)),t}var Qt=class{constructor(t,n){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:n},parts:o}=this._$AD,r=(t?.creationScope??Me).importNode(n,!0);Te.currentNode=r;let a=Te.nextNode(),s=0,l=0,c=o[0];for(;c!==void 0;){if(s===c.index){let d;c.type===2?d=new Qe(a,a.nextSibling,this,t):c.type===1?d=new c.ctor(a,c.name,c.strings,this,t):c.type===6&&(d=new nn(a,this,t)),this._$AV.push(d),c=o[++l]}s!==c?.index&&(a=Te.nextNode(),s++)}return Te.currentNode=Me,r}p(t){let n=0;for(let o of this._$AV)o!==void 0&&(o.strings!==void 0?(o._$AI(t,o,n),n+=o.strings.length-2):o._$AI(t[n])),n++}},Qe=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,n,o,r){this.type=2,this._$AH=S,this._$AN=void 0,this._$AA=t,this._$AB=n,this._$AM=o,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,n=this._$AM;return n!==void 0&&t?.nodeType===11&&(t=n.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,n=this){t=Oe(this,t,n),Xe(t)?t===S||t==null||t===""?(this._$AH!==S&&this._$AR(),this._$AH=S):t!==this._$AH&&t!==fe&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):ei(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==S&&Xe(this._$AH)?this._$AA.nextSibling.data=t:this.T(Me.createTextNode(t)),this._$AH=t}$(t){let{values:n,_$litType$:o}=t,r=typeof o=="number"?this._$AC(t):(o.el===void 0&&(o.el=Ze.createElement(go(o.h,o.h[0]),this.options)),o);if(this._$AH?._$AD===r)this._$AH.p(n);else{let a=new Qt(r,this),s=a.u(this.options);a.p(n),this.T(s),this._$AH=a}}_$AC(t){let n=uo.get(t.strings);return n===void 0&&uo.set(t.strings,n=new Ze(t)),n}k(t){rn(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,o,r=0;for(let a of t)r===n.length?n.push(o=new e(this.O(qe()),this.O(qe()),this,this.options)):o=n[r],o._$AI(a),r++;r<n.length&&(this._$AR(o&&o._$AB.nextSibling,r),n.length=r)}_$AR(t=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);t!==this._$AB;){let o=ro(t).nextSibling;ro(t).remove(),t=o}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},Ie=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,n,o,r,a){this.type=1,this._$AH=S,this._$AN=void 0,this.element=t,this.name=n,this._$AM=r,this.options=a,o.length>2||o[0]!==""||o[1]!==""?(this._$AH=Array(o.length-1).fill(new String),this.strings=o):this._$AH=S}_$AI(t,n=this,o,r){let a=this.strings,s=!1;if(a===void 0)t=Oe(this,t,n,0),s=!Xe(t)||t!==this._$AH&&t!==fe,s&&(this._$AH=t);else{let l=t,c,d;for(t=a[0],c=0;c<a.length-1;c++)d=Oe(this,l[o+c],n,c),d===fe&&(d=this._$AH[c]),s||=!Xe(d)||d!==this._$AH[c],d===S?t=S:t!==S&&(t+=(d??"")+a[c+1]),this._$AH[c]=d}s&&!r&&this.j(t)}j(t){t===S?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},Jt=class extends Ie{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===S?void 0:t}},en=class extends Ie{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==S)}},tn=class extends Ie{constructor(t,n,o,r,a){super(t,n,o,r,a),this.type=5}_$AI(t,n=this){if((t=Oe(this,t,n,0)??S)===fe)return;let o=this._$AH,r=t===S&&o!==S||t.capture!==o.capture||t.once!==o.once||t.passive!==o.passive,a=t!==S&&(o===S||r);r&&this.element.removeEventListener(this.name,this,o),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},nn=class{constructor(t,n,o){this.element=t,this.type=6,this._$AN=void 0,this._$AM=n,this.options=o}get _$AU(){return this._$AM._$AU}_$AI(t){Oe(this,t)}};var ni=on.litHtmlPolyfillSupport;ni?.(Ze,Qe),(on.litHtmlVersions??=[]).push("3.3.3");var mo=(e,t,n)=>{let o=n?.renderBefore??t,r=o._$litPart$;if(r===void 0){let a=n?.renderBefore??null;o._$litPart$=r=new Qe(t.insertBefore(qe(),a),a,void 0,n??{})}return r._$AI(e),r};var sn=globalThis,ke=class extends he{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=mo(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return fe}};ke._$litElement$=!0,ke.finalized=!0,sn.litElementHydrateSupport?.({LitElement:ke});var oi=sn.litElementPolyfillSupport;oi?.({LitElement:ke});(sn.litElementVersions??=[]).push("4.2.2");function ri(e,t){return t.map(n=>n&&e?e[n]:void 0)}function ai(e,t){if(!e||!t||e.length!==t.length)return!1;for(let n=0;n<e.length;n+=1)if(!Object.is(e[n],t[n]))return!1;return!0}var Et=class{constructor(t=[]){Kt(this,"ids");Kt(this,"last",null);this.ids=t}setIds(t){this.ids=t,this.last=null}update(t,n=[]){let o=[...ri(t,this.ids),...n];return ai(this.last,o)?!1:(this.last=o,!0)}reset(){this.last=null}};function bo(e){return e==="low"||e==="full"?e:"auto"}function ii(e){let t=[];e.reducedTransparency===!0&&t.push("reduced-transparency"),typeof e.deviceMemory=="number"&&Number.isFinite(e.deviceMemory)&&e.deviceMemory<=2&&t.push("device-memory"),typeof e.hardwareConcurrency=="number"&&Number.isFinite(e.hardwareConcurrency)&&e.hardwareConcurrency<=4&&t.push("hardware-threads");let n=e.frameMs;return n&&n.length>=2&&n.slice(0,2).every(o=>typeof o=="number"&&Number.isFinite(o)&&o>50)&&t.push("slow-frames"),t}function si(e,t={}){let n=bo(e);return n==="low"||n==="full"?n:ii(t).length?"low":"full"}var Ne,St=class{constructor(){Qn(this,Ne,!1)}resolve(t,n={}){let o=bo(t);return o!=="auto"?(jt(this,Ne,!1),o):(si("auto",n)==="low"&&jt(this,Ne,!0),Vt(this,Ne)?"low":"full")}get isLow(){return Vt(this,Ne)}};Ne=new WeakMap;function wo(e){let t={};if(!e)return t;try{typeof e.matchMedia=="function"&&(t.reducedTransparency=!!e.matchMedia("(prefers-reduced-transparency: reduce)").matches)}catch{}let n=e.navigator;return n&&(typeof n.deviceMemory=="number"&&(t.deviceMemory=n.deviceMemory),typeof n.hardwareConcurrency=="number"&&(t.hardwareConcurrency=n.hardwareConcurrency)),t}function vo(e){return e==="scene"||e==="dock"?e:"flat"}function ci(e){return e==="light"||e==="dark"?e:"auto"}function li(e,t,n){if(vo(n!==void 0?n:t?.surface)!=="flat")return"dark";let r=ci(t?.theme!==void 0?t.theme:t?.ecco_theme);return r==="light"||r==="dark"?r:e?.themes?.darkMode===!1?"light":"dark"}function Je(e,t,n){n===null?e.getAttribute(t)!==null&&e.removeAttribute(t):e.getAttribute(t)!==n&&e.setAttribute(t,n)}function _o(e,t,n,o){let r=vo(o!==void 0?o:n?.surface),a=li(t,n,r);return Je(e,"data-ecco-theme",a),Je(e,"data-surface",r),Je(e,"data-ecco-motion",n?.motion==="off"?"off":null),a}var di=1600;function ui(e,t){return e===!0?"wall":e===!1?"normal":typeof t=="number"&&Number.isFinite(t)&&t>=di?"wall":"normal"}function yo(e,t,n){if(t!==!0&&t!==!1&&e.getAttribute("data-surface")==="dock")return e.getAttribute("data-ecco-density")==="wall"?"wall":"normal";let o=ui(t,n);return Je(e,"data-ecco-density",o==="wall"?"wall":null),o}function xo(e,t){Je(e,"data-ecco-perf",t==="low"?"low":"full")}var Mo="ecco-intel-entities/1",pi="SHADOW";var me=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",overnight_demand:"sensor.ecco_intel_overnight_demand",export_event:"sensor.ecco_intel_export_event",dump_to_grid:"sensor.ecco_intel_dump_to_grid",predicted_day_load:"sensor.ecco_intel_predicted_day_load",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",predicted_morning_soc:"sensor.ecco_intel_predicted_morning_soc",accuracy:"sensor.ecco_intel_accuracy",data_quality:"sensor.ecco_intel_data_quality",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused",watchdog_fresh:"binary_sensor.ecco_intel_watchdog_fresh"}),hi=Object.freeze(Object.keys(me)),ul=Object.freeze(Object.fromEntries(hi.map(e=>[e,me[e].split(".")[0]]))),fi=Object.freeze(["PAUSED","SELF_TEST_FAILED","STALE","STARTING","BLOCKED","INSUFFICIENT_DATA","NO_ADVICE","OK"]),gi=Object.freeze(["STARTING","PAUSED","STALE","SELF_TEST_FAILED"]),mi=Object.freeze(["OK","BLOCKED","INSUFFICIENT_DATA","NO_ADVICE","WITHHELD"]),ko=Object.freeze(["charge_target","overnight_demand","export_event","dump_to_grid"]),Eo=Object.freeze(["predicted_day_load","pv_tomorrow","predicted_morning_soc"]),No=Object.freeze({charge_target:"%",overnight_demand:"kWh",export_event:"kWh",dump_to_grid:"kWh",predicted_day_load:"kWh",pv_tomorrow:"kWh",predicted_morning_soc:"%"}),bi=Object.freeze(["VERIFIED","VERIFIED_FROM_INTEGRATION"]),So=Object.freeze(["OK","DEGRADED","BLOCKED","UNKNOWN"]),wi=Object.freeze(["OPEN","RECORDED","INVALID"]),Ao=Object.freeze({"I-D1":"Canonical soft planning floor","I-D2":"Inverter physical protection level","I-D3":"Battery capacity authority","I-D4":"Capacity mismatch band","I-D5":"Efficiency basis","I-D6":"Advisory freshness limits","I-D7":"Required signals per advisor (retired)","I-D8":"Derived house-load cut-over and pre-fix history","I-D9":"Clock-change night policy"}),pl=Object.freeze(["mode","applies_nothing","contract_version","integration_version","engine_version","kind","status","generated_at","valid_until","next_run_at","blockers","reason_codes","decisions","pause_control","data_quality","tariff","value","plan","self_test","input_ages","last_good","confidence","advice","p10","p90","coverage_7d","n"]),hl=Object.freeze({tariff:Object.freeze(["provenance","window","price_range"]),value:Object.freeze(["range_gbp","assumptions"]),plan:Object.freeze(["precharge_by","headroom_ceiling_pct","reserve_runout_at"]),input_ages:Object.freeze(["name","age_s","limit_s","status"]),last_good:Object.freeze(["generated_at","values"]),blockers:Object.freeze(["code","text"])});var fl=Object.freeze(["schema","simulated","intelligence_controlled_nothing","money_available","totals","days","ready_for_assisted_evidence","uncertainty","days_dropped"]);var U=(e,t)=>e!==null&&typeof e=="object"&&Object.prototype.hasOwnProperty.call(e,t);function T(e,t){return e&&U(e.attributes,t)?e.attributes[t]:void 0}function re(e){if(typeof e=="number")return Number.isFinite(e)?e:null;if(typeof e=="string"&&/^\s*-?\d+(?:\.\d+)?(?:e[-+]?\d+)?\s*$/i.test(e)){let t=Number(e);return Number.isFinite(t)?t:null}return null}function ge(e){if(typeof e!="string"||!/^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(e)||!/(?:Z|[+-]\d{2}:?\d{2})$/.test(e))return null;let t=Date.parse(e);return Number.isFinite(t)?t:null}var oe=e=>typeof e=="string"&&e.length>0,vi=e=>typeof e=="string"&&e.trim().length>0,ln=e=>Array.isArray(e)?e.filter(oe):[],_i=e=>!!e&&typeof e.state=="string"&&e.state!=="unavailable"&&e.state!=="unknown";function At(e){return T(e,"contract_version")===Mo&&T(e,"mode")===pi&&T(e,"applies_nothing")===!0}function yi(e){return _i(e)?!At(e)||!vi(T(e,"integration_version"))||T(e,"kind")!=="status"||T(e,"status")!==e.state||!fi.includes(e.state)?"not_recognised":"":"not_publishing"}function Ro(e){return Array.isArray(e)?e.filter(t=>U(t,"code")&&oe(t.code)).map(t=>({code:t.code,text:oe(t.text)?t.text:""})):[]}function To(e){let t=null,n=null;return Array.isArray(e)&&e.length===2?[t,n]=e:U(e,"min")&&U(e,"max")?[t,n]=[e.min,e.max]:U(e,"low")&&U(e,"high")&&([t,n]=[e.low,e.high]),t=typeof t=="number"?re(t):null,n=typeof n=="number"?re(n):null,t!==null&&n!==null&&t<=n?[t,n]:null}var gl=Object.freeze({OK:Object.freeze({pill:"Advice ready",tone:"ok",title:null,body:null}),NO_ADVICE:Object.freeze({pill:"No advice needed",tone:"ok",title:"No advice this time",body:"ECCO Intelligence ran and has nothing to advise for this period."}),BLOCKED:Object.freeze({pill:"Blocked",tone:"warn",title:"Advice blocked",body:"Battery advice is withheld until the conditions below are met. Nothing is applied either way."}),INSUFFICIENT_DATA:Object.freeze({pill:"Not enough data",tone:"warn",title:"Not enough data yet",body:"ECCO Intelligence does not have enough recent data to advise. Figures appear once it has."}),STALE:Object.freeze({pill:"Stale",tone:"bad",title:"Result is stale",body:"The last result is older than its validity. No figures are shown until a fresh result arrives."}),PAUSED:Object.freeze({pill:"Paused",tone:"idle",title:"Paused",body:"ECCO Intelligence is paused with the ECCO Intel Paused switch. It produces no advice until the switch is off."}),SELF_TEST_FAILED:Object.freeze({pill:"Self-test failed",tone:"bad",title:"Self-test failed",body:"ECCO Intelligence failed its start-up self-test and publishes no advice. The failed checks are listed below."}),STARTING:Object.freeze({pill:"Starting",tone:"idle",title:"Starting",body:"ECCO Intelligence is starting. The first result normally follows within a few minutes."})}),ml=Object.freeze({not_publishing:Object.freeze({title:"ECCO Intelligence is not publishing.",body:"The status entity is missing, unknown or unavailable."}),not_recognised:Object.freeze({title:"Intelligence output not recognised",body:`This card shows only output of contract ${Mo} that is marked SHADOW and applies nothing. Nothing from this output is shown.`}),expired:Object.freeze({pill:"Expired",title:"Result expired",body:"This result is past its validity. No figures are shown until a fresh result arrives."}),clock_ahead:Object.freeze({pill:"Not current",title:"Result time is ahead of this device",body:"This result is timed more than 2 minutes after this device's clock, so its validity cannot be checked here. No figures are shown. Check the clock of this device and of Home Assistant."}),watchdog_off:Object.freeze({pill:"Not current",title:"Result not confirmed fresh",body:"The ECCO Intel watchdog in Home Assistant does not see this result as fresh. No figures are shown until it does."})}),bl=Object.freeze(["expired","clock_ahead","watchdog_off"]),Co=Object.freeze({charge_target:"Next charge target",overnight_demand:"Overnight demand",export_event:"Export event",dump_to_grid:"Dump to Grid",predicted_day_load:"Demand forecast (day)",pv_tomorrow:"Solar tomorrow",predicted_morning_soc:"Predicted morning battery"}),xi=Object.freeze({OK:"",BLOCKED:"Blocked",INSUFFICIENT_DATA:"Not enough data",NO_ADVICE:"No advice",WITHHELD:"Withheld"}),et=Object.freeze({noAdvice:"No advice",notAvailable:"Not available",updating:"Updating",shadowAdvice:"shadow advice, not applied",predicted:"predicted",tariffNotVerified:"Tariff not verified",tariffFormat:"given, in a format this card does not read",history:"History: last good result",historyNote:"Not current advice. Shown for reference only; nothing here is applied.",drill:"Details",reasons:"Reasons",confidence:"Confidence",blocked:"Blocked conditions",decisions:"Open decisions",accuracy:"Recent accuracy",inputs:"Input ages",dataQuality:"Data quality",selfTest:"Self-test checks",watchdog:"Watchdog",pause:"Pause",pauseHint:"change it with the Pause tile",pauseOnNotYet:"The pause is on; the next result will be PAUSED.",pauseMissing:"The integration cannot see the pause helper (PAUSE_CONTROL_MISSING): install the ECCO Intelligence package.",none:"none",integration:"Integration",notCurrent:"not current: shown only with a result inside its validity",seeDetails:"(see Details for the conditions)"});function ki(e,t,n,o,r){let a={key:e,label:Co[e],unit:No[e],recognised:!1,status:null,value:null,band:null,confidence:null,blockers:[],reasons:[],advice:null,validMs:null,note:""};if(!t||!At(t)||T(t,"kind")!==e||!mi.includes(T(t,"status")))return a.note=et.notAvailable,a;if(a.recognised=!0,a.status=T(t,"status"),a.confidence=oe(T(t,"confidence"))?T(t,"confidence"):null,a.blockers=Ro(T(t,"blockers")),a.reasons=ln(T(t,"reason_codes")),a.status!=="OK")return a.note=xi[a.status],a;let s=ge(T(t,"valid_until")),l=re(t.state);if(!o.allowed||T(t,"generated_at")!==o.generatedAt)return a.note=o.allowed?et.updating:et.noAdvice,a;if(l===null||s===null||r>s)return a.note=et.notAvailable,a;a.value=l,a.validMs=s;let c=re(T(t,"p10")),d=re(T(t,"p90"));typeof T(t,"p10")=="number"&&typeof T(t,"p90")=="number"&&c!==null&&d!==null&&c<=d&&(a.band=[c,d]);let u=T(t,"advice");return a.advice=u!==null&&typeof u=="object"&&!Array.isArray(u)?u:null,a}function Oo(e,t=me,n=Date.now()){let o=e||{},r=o[t.status],a={kind:"",status:null,nowMs:n,watchdog:"missing",paused:"missing"},s=o[t.watchdog_fresh];a.watchdog=s?s.state==="on"?"on":s.state==="off"?"off":"unknown":"missing";let l=o[t.paused];a.paused=l?l.state==="on"?"on":l.state==="off"?"off":"unknown":"missing";let c=yi(r);if(c)return a.kind=c,a;a.status=r.state,a.kind=gi.includes(r.state)?"null":"live",a.generatedAt=T(r,"generated_at"),a.genMs=ge(a.generatedAt),a.validMs=ge(T(r,"valid_until")),a.nextMs=ge(T(r,"next_run_at")),a.integrationVersion=T(r,"integration_version"),a.engineVersion=oe(T(r,"engine_version"))?T(r,"engine_version"):"",a.blockers=Ro(T(r,"blockers")),a.reasons=ln(T(r,"reason_codes")),a.pauseControl=oe(T(r,"pause_control"))?T(r,"pause_control"):null;let d=T(r,"decisions");a.decisions=Object.keys(Ao).map(E=>({label:E,title:Ao[E],status:U(d,E)&&wi.includes(d[E])?d[E]:"UNKNOWN"})),a.expired=a.kind==="live"&&a.validMs!==null&&n>a.validMs,a.clockAhead=a.kind==="live"&&a.genMs!==null&&a.genMs>n+12e4,a.withheld=a.kind!=="live"?"":a.expired?"expired":a.clockAhead?"clock_ahead":a.watchdog==="off"?"watchdog_off":"";let u={allowed:a.kind==="live"&&a.withheld===""&&a.validMs!==null&&a.genMs!==null,generatedAt:a.generatedAt};a.numbersAllowed=u.allowed,a.items=[...ko,...Eo].map(E=>ki(E,o[t[E]],a.status,u,n));let g=(E=>a.items.find(N=>N.key===E))("charge_target").value!==null;if(a.kind==="null"){let E=T(r,"last_good"),N=U(E,"values")&&E.values&&typeof E.values=="object"?E.values:{},H=[...ko,...Eo].filter(G=>U(N,G)&&typeof N[G]=="number"&&re(N[G])!==null).map(G=>({key:G,label:Co[G],unit:No[G],value:N[G]}));a.lastGood=U(E,"generated_at")&&ge(E.generated_at)!==null&&H.length?{genMs:ge(E.generated_at),rows:H}:null;let ne=T(r,"self_test");return a.selfTest=ne&&typeof ne=="object"&&!Array.isArray(ne)?Object.keys(ne).filter(G=>oe(ne[G])).map(G=>({code:G,result:ne[G]})):[],a}let h=T(r,"tariff"),w=U(h,"provenance")&&oe(h.provenance)?h.provenance:null;if(a.tariff={verified:bi.includes(w),provenance:w,window:null,windowRaw:!1,price:null},a.tariff.verified&&u.allowed){let E=U(h,"window")?h.window:null,N=Array.isArray(E)&&E.length===2?E:U(E,"start")&&U(E,"end")?[E.start,E.end]:null,H=N?N.map(ge):null;H&&H[0]!==null&&H[1]!==null&&H[0]<H[1]?a.tariff.window=H:a.tariff.windowRaw=E!=null,a.tariff.price=U(h,"price_range")?To(h.price_range):null}let b=T(r,"value"),x=U(b,"range_gbp")?To(b.range_gbp):null,_=U(b,"assumptions")?oe(b.assumptions)?[b.assumptions]:ln(b.assumptions):[];a.value=a.tariff.verified&&u.allowed&&g&&x&&_.length?{range:x,assumptions:_}:null;let k=T(r,"plan");if(a.plan=null,u.allowed&&g&&k&&typeof k=="object"){let E=U(k,"precharge_by")?ge(k.precharge_by):null,N=U(k,"headroom_ceiling_pct")&&typeof k.headroom_ceiling_pct=="number"?re(k.headroom_ceiling_pct):null,H=U(k,"reserve_runout_at")?ge(k.reserve_runout_at):null;(E!==null||N!==null||H!==null)&&(a.plan={precharge:E,headroom:N,runout:H})}let y=o[t.data_quality],O=y&&At(y)&&T(y,"generated_at")===a.generatedAt&&So.includes(y.state)?y.state:T(r,"data_quality");a.dataQuality=So.includes(O)?O:"UNKNOWN";let z=u.allowed?T(r,"input_ages"):null;a.inputAges=Array.isArray(z)?z.filter(E=>U(E,"name")&&oe(E.name)).map(E=>({name:E.name,age:typeof E.age_s=="number"?re(E.age_s):null,limit:typeof E.limit_s=="number"?re(E.limit_s):null,status:oe(E.status)?E.status:"unknown"})):[];let K=o[t.accuracy];if(a.accuracy=null,u.allowed&&K&&At(K)&&T(K,"status")===a.status&&T(K,"generated_at")===a.generatedAt){let E=re(K.state),N=typeof T(K,"coverage_7d")=="number"?re(T(K,"coverage_7d")):null,H=Number.isInteger(T(K,"n"))?T(K,"n"):null;(E!==null||N!==null||H!==null)&&(a.accuracy={mae:E,coverage:N,n:H})}return a}var cn=Object.freeze({title:"Advice versus reality (Ghost)",banner:"SIMULATION. Intelligence controlled nothing: the real battery did what it did. The Ghost replays the recorded week as if the advice had been followed. It is evidence for the assisted-mode decision, not a decision.",unavailable:"Ghost not available",insufficient:"The Ghost has too little usable recorded data yet to compare a week. Nothing is compared and nothing is applied.",scoreboard:"Week scoreboard",scoreMoney:"Ghost minus actual per day, net before battery wear, closing battery stock valued (pence). Ahead means the Ghost would have done better; behind means worse.",noMoney:"Behaviour only, no money (no verified tariff)",scoreBehaviour:"No verified tariff, so there is no money anywhere here: behaviour only. Each bar is the extra grid import of the Ghost against the real day (kWh).",ahead:"ahead",behind:"behind",level:"level",headline:"Whole week, Ghost minus actual",noiseWithin:"Within the noise: this difference is no bigger than the model's own uncertainty, so it shows no real gain or loss.",noiseOutside:"Larger than the model's own uncertainty, but still a simulation on recorded hourly data.",noiseTitle:"How sure is the number",baseline:"No-advice model baseline",baselineNote:"how far the Ghost is from reality with no advice at all (0 means the recorded flows replay exactly)",rules:"Closing battery stock valued two ways",rulesNote:"the less favourable to the Ghost is used",eff:"If the battery round-trip efficiency were",socTitle:"Battery low point",actual:"actual",ghost:"Ghost",reserve:"reserve",breach:"Ghost went BELOW the reserve",noBreach:"Ghost stayed at or above the reserve",advice:"Advice",followed:"followed",notFollowed:"not followed",noAdvice:"no advice recorded",evidence:"Evidence for the assisted decision",decides:"This decides nothing. Whether to move to assisted mode stays the owner's decision.",quality:"Data quality",noFlags:"no data-quality flags",dropped:"older days left out to keep the summary small"}),wl=Object.freeze({BLOCKED:"the advice was blocked (nothing to follow)",FALLBACK_EXCLUDED:"it was only a conservative fallback, which the Ghost leaves out",NO_WINDOW:"it had no time window, so the Ghost could not act on it",NO_TARGET:"it had no target level",NOT_ADVISABLE:"it advised against exporting",WINDOW_SHORTER_THAN_SLOT:"its window was shorter than half an hour, so it reached no hourly slot"}),vl=Object.freeze({missing_hour:"hours missing",missing_energy:"hours with a missing energy reading",negative_energy:"hours with a negative energy reading",flagged_energy:"hours with a stalled or implausible reading",missing_soc:"hours with no battery level"});var _l=Object.freeze({ahead:Object.freeze({glyph:"\u25B2",word:cn.ahead,cls:"tone-ok"}),behind:Object.freeze({glyph:"\u25BC",word:cn.behind,cls:"tone-bad"}),level:Object.freeze({glyph:"=",word:cn.level,cls:"tone-idle"})}),yl=Object.freeze(["minus","base","plus"]);function Tt(e){return(Math.round(e)%1440+1440)%1440}function Pe(e,t){return Tt(t-e)}function dn(e){let t=Tt(e),n=o=>(o<10?"0":"")+o;return n(Math.floor(t/60))+":"+n(t%60)}function un(e){return Number.isInteger(e)&&e>=0&&e<1440&&e%5===0}var Ei=Object.freeze({changeAtMin:0,deltaMin:0});var Sl=Object.freeze({owner:3,intelligence:2,native:1});var A=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),Io={"charge.targetSoc":{label:"Charge target",unit:"%",min:A.chargeTargetMin,max:A.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:A.bufferMin,max:A.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:A.chargePowerMin,max:A.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:A.stopSocMin,max:A.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:A.exportPowerMin,max:A.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:A.exportDurationMin,max:A.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:A.reserveMin,max:A.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:A.reserveMin,max:A.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},Si=Object.freeze(Object.keys(Io));function pn(e){if(!Array.isArray(e)||e.length!==A.slots)return{ok:!1,why:"the table does not have six slots"};for(let n of e){if(!n||!un(n.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(n.source!=="Grid"&&n.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(n.powerW)||!Number.isFinite(n.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let t=0;for(let n=0;n<A.slots;n++){let o=e[n].startMin,r=e[(n+1)%A.slots].startMin,a=Pe(o,r);if(a<A.minSlotMin)return{ok:!1,why:"slot "+(n+1)+" is shorter than 5 minutes"};t+=a}return t!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}var Cl=1440/5;var hn=["hold_battery","skip_tonight","prepare_power_cut"];var nt={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},$o=Object.freeze({hold_battery:nt.hold_cap.max,skip_tonight:nt.skip_cap.max,prepare_power_cut:nt.cut_cap.max}),Lo=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"}),Ti=[{key:"minExpiryMin",bound:"min_expiry",label:"Shortest allowed override"},{key:"holdDefaultMin",bound:"hold_default",label:"Hold battery default"},{key:"holdCapMin",bound:"hold_cap",label:"Hold battery maximum"},{key:"skipUntilMin",bound:"skip_until",label:"Skip tonight ends at"},{key:"skipCapMin",bound:"skip_cap",label:"Skip tonight maximum"},{key:"cutDefaultMin",bound:"cut_default",label:"Prepare for power cut default"},{key:"cutCapMin",bound:"cut_cap",label:"Prepare for power cut maximum"},{key:"cutReservePct",bound:"cut_reserve",label:"Power-cut reserve"}];function Mi(e){if(typeof e!="number"||!Number.isFinite(e)||e<0)return"unknown";let t=Math.round(e);if(t<60)return t+" min";let n=Math.floor(t/1440),o=Math.floor((t-n*1440)/60),r=t%60,a=[];return n>0&&a.push(n+(n===1?" day":" days")),o>0&&a.push(o+" h"),r>0&&a.push(r+" min"),a.join(" ")}function Do(e,t){if(e.bound==="skip_until")return dn(t);let n=nt[e.bound];return n.unit==="min"?Mi(t):t+" "+n.unit}function Ni(e,t,n){let o=nt[e.bound];return typeof t!="number"||!Number.isFinite(t)?(n.push(e.label+" is not set or cannot be read."),null):Number.isInteger(t)?t<o.min?(n.push(e.label+" must be at least "+Do(e,o.min)+"."),null):t>o.max?(n.push(e.label+" can be at most "+Do(e,o.max)+"."),null):(t-o.min)%o.step!==0?(n.push(e.label+" moves in steps of "+o.step+(o.unit==="%"?" %":" min")+"."),null):t:(n.push(e.label+" must be a whole number."),null)}function fn(e,t={}){if(e==null||typeof e!="object")return{ok:!1,reasons:["No override limits are configured, so no override can be started."],codes:["POLICY_UNCONFIRMED"]};let n=[],o=[];e.confirmed!==!0&&n.push("The owner has not confirmed the override limits (the switch is off or cannot be read), so no override can be started.");let r={};for(let u of Ti){let p=Ni(u,e[u.key],n);p!==null&&(r[u.key]=p)}let a=r.minExpiryMin,s=(u,p,g)=>{a!==void 0&&p!==void 0&&p<a&&n.push(u+" default is shorter than the shortest allowed override."),p!==void 0&&g!==void 0&&p>g&&n.push(u+" default is longer than its maximum.")};s("Hold battery",r.holdDefaultMin,r.holdCapMin),s("Prepare for power cut",r.cutDefaultMin,r.cutCapMin),a!==void 0&&r.skipCapMin!==void 0&&r.skipCapMin<a&&n.push("Skip tonight maximum is shorter than the shortest allowed override.");let l=r.cutReservePct;l!==void 0&&(l<A.reserveMin||l>A.reserveMax)&&n.push("The power-cut reserve must be "+A.reserveMin+"-"+A.reserveMax+" %.");let c=t.currentReservePct;if(typeof c=="number"&&Number.isFinite(c)?l!==void 0&&l<c&&n.push("The power-cut reserve ("+l+" %) is below the current backup reserve ("+c+" %); it would not raise anything."):o.push("The current backup reserve is not known, so the power-cut reserve cannot be compared with it here. An override can only raise a reserve."),n.length>0){let u=[];return e.confirmed!==!0&&u.push("POLICY_UNCONFIRMED"),n.length>u.length&&u.push("POLICY_INVALID"),{ok:!1,reasons:n,codes:u}}return{ok:!0,config:Object.freeze({minExpiryMin:r.minExpiryMin,holdDefaultMin:r.holdDefaultMin,holdCapMin:r.holdCapMin,skipUntilMin:r.skipUntilMin,skipCapMin:r.skipCapMin,cutDefaultMin:r.cutDefaultMin,cutCapMin:r.cutCapMin,cutReservePct:r.cutReservePct}),warnings:o}}var Ri=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],Fl=Object.freeze(Ri.map(e=>Object.freeze({...e})));var Ci=60,Jl=Object.freeze({targetMin:10,targetMax:100,bufferMin:A.bufferMin,bufferMax:A.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),Oi="max_charge_power_effective",ed=Object.freeze({name:Oi,kind:"SETPOINT_BOUND",authoritativeW:A.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var td=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:A.chargePowerMin,maxW:A.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:A.chargePowerMin,maxW:A.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:A.chargePowerMin,maxW:A.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:A.chargePowerMin,maxW:A.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var Ii=Object.freeze({stepW:100,minW:A.chargePowerMin,hardMaxW:A.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:A.chargePowerMax,setpointOvershoot:1}),nd=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),Pi=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),Wo={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function Di(){let e={},t={...Ii,...Pi,targetSocPct:"owner setting",bufferMin:Ci,gridImportLimitW:"owner setting or unknown"};for(let n of Object.keys(Wo)){let o=Wo[n];e[n]=Object.freeze({kind:o[0],value:t[n],replacedBy:o[1]})}return Object.freeze(e)}var od=Di(),rd=2*1440;var xd=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),$i=6,Li=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,Wi=/^(\d{2}):(\d{2})$/;function Re(e,t){if(!t)return null;let n=e[t]?.state;return typeof n!="string"||n===""||n==="unavailable"||n==="unknown"?null:n}function Z(e,t){let n=Re(e,t);if(n===null)return null;let o=n.trim();if(!Li.test(o))return null;let r=Number(o);return Number.isFinite(r)?r:null}function Fi(e){if(e===null)return null;let t=Wi.exec(e.trim());if(!t)return null;let n=Number(t[1]),o=Number(t[2]);return n>23||o>59?null:n*60+o}function gn(e,t){let n=`sensor.${e}_ecco_timezone${t}_`;return{time:`${n}time`,power:`${n}power`,soc:`${n}soc`,charge:`${n}charge`}}function Fo(e,t){let n=[],o=[];for(let a=1;a<=$i;a++){let s=gn(t,a),l=Fi(Re(e,s.time)),c=Z(e,s.power),d=Z(e,s.soc),u=Re(e,s.charge),p=[];l===null&&p.push("start time"),c===null&&p.push("power"),d===null&&p.push("target SOC"),u!=="Grid"&&u!=="None"&&p.push("charge source"),p.length?o.push("slot "+a+" "+p.join(", ")):n.push({startMin:l,powerW:c,targetSoc:d,source:u})}if(o.length)return{table:null,reason:"The six TOU slots cannot all be read ("+o.join("; ")+"), so no comparison is possible."};let r=pn(n);return r.ok?{table:n,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+r.why+"), so no comparison is made."}}var j={confirmed:"input_boolean.ecco_plan_overrides_enabled",revision:"input_number.ecco_plan_revision",min_expiry:"input_number.ecco_plan_policy_min_expiry",hold_default:"input_number.ecco_plan_policy_hold_default",hold_cap:"input_number.ecco_plan_policy_hold_cap",skip_until:"input_datetime.ecco_plan_policy_skip_until",skip_cap:"input_number.ecco_plan_policy_skip_cap",cut_default:"input_number.ecco_plan_policy_cut_default",cut_cap:"input_number.ecco_plan_policy_cut_cap",cut_reserve:"input_number.ecco_plan_policy_cut_reserve",hold_battery_start:"input_datetime.ecco_plan_override_hold_battery_start",hold_battery_expires:"input_datetime.ecco_plan_override_hold_battery_expires",skip_tonight_start:"input_datetime.ecco_plan_override_skip_tonight_start",skip_tonight_expires:"input_datetime.ecco_plan_override_skip_tonight_expires",prepare_power_cut_start:"input_datetime.ecco_plan_override_prepare_power_cut_start",prepare_power_cut_expires:"input_datetime.ecco_plan_override_prepare_power_cut_expires",prepare_power_cut_reserve:"input_number.ecco_plan_override_prepare_power_cut_reserve",hold_battery_expires_epoch:"input_number.ecco_plan_override_hold_battery_expires_epoch",skip_tonight_expires_epoch:"input_number.ecco_plan_override_skip_tonight_expires_epoch",prepare_power_cut_expires_epoch:"input_number.ecco_plan_override_prepare_power_cut_expires_epoch"},Gi=/^(\d{2}):(\d{2})(?::(\d{2}))?$/,Ui=/^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):\d{2}$/;function Hi(e){if(e===null)return null;let t=Gi.exec(e.trim());if(!t)return null;let n=Number(t[1]),o=Number(t[2]),r=t[3]===void 0?0:Number(t[3]);return n>23||o>59||r>59?null:n*60+o+r/60}function zi(e,t){let n=Re(e,t);return n==="on"?!0:n==="off"?!1:null}function Go(e,t,n){let o=Re(e,t);if(o===null)return{ok:!1,reason:n+" cannot be read."};let r=Ui.exec(o.trim());if(!r)return{ok:!1,reason:n+" is not a date and time."};let a=e[t]?.attributes?.timestamp;return typeof a!="number"||!Number.isFinite(a)?{ok:!1,reason:n+" has no timestamp, so its moment cannot be placed."}:{ok:!0,min:Math.round(a/60),text:r[1]+" "+r[2]+":"+r[3]}}var Uo=4102444800,Ki="Held through the absolute epoch record: the date-and-time record does not show it running (it reads earlier, has ended or cannot be read). Home Assistant follows the later of the two.",Vi="A record of this override cannot be read here, so it is not shown as ended. Home Assistant keeps the hold, and any raised reserve, until a cancel settles it.",ji="This record is not trusted here (see the problem listed), but Home Assistant keeps the hold, and any raised reserve, while it runs. A cancel ends it.";function Bi(e){let t=Math.floor(e/1440),n=e-t*1440,o=t+719468,r=Math.floor(o/146097),a=o-r*146097,s=Math.floor((a-Math.floor(a/1460)+Math.floor(a/36524)-Math.floor(a/146096))/365),l=a-(365*s+Math.floor(s/4)-Math.floor(s/100)),c=Math.floor((5*l+2)/153),d=l-Math.floor((153*c+2)/5)+1,u=c<10?c+3:c-9,p=s+r*400+(u<=2?1:0),g=h=>(h<10?"0":"")+h;return p+"-"+g(u)+"-"+g(d)+" "+g(Math.floor(n/60))+":"+g(n%60)}function Yi(e,t,n){if(e[t]===void 0)return{ok:!1,absent:!0,reason:n+" absolute expiry record is not installed."};let o=Z(e,t);if(o===null)return{ok:!1,reason:n+" absolute expiry record cannot be read."};if(o<0||o>Uo)return{ok:!1,reason:n+" absolute expiry record is not a time between 0 and "+Uo+" seconds."};let r=Math.ceil(o/60);return{ok:!0,min:r,text:Bi(r)+" UTC"}}function qi(e,t,n){if(e.ok&&t.ok){let o=t.min>e.min,r=o?t.min:e.min;return{read:r>n?"active":"cleared",endMin:r,endFrom:o?"epoch":"datetime"}}return e.ok&&!t.ok&&"absent"in t?{read:e.min>n?"active":"cleared",endMin:e.min,endFrom:"datetime"}:e.ok&&e.min>n?{read:"active",endMin:e.min,endFrom:"datetime"}:t.ok&&t.min>n?{read:"active",endMin:t.min,endFrom:"epoch"}:{read:"unreadable",endMin:null,endFrom:null}}function Xi(e,t,n){let o=[],r=[];if(t===null)return n.push("The current time is not known, so stored override records cannot be judged."),{rows:o,records:r};let a=[];for(let s of hn){let l=Lo[s],c=j[s+"_start"],d=j[s+"_expires"],u=j[s+"_expires_epoch"],p=Go(e,d,l+" expiry"),g=Yi(e,u,l);p.ok||n.push(p.reason),g.ok||("absent"in g?a.push(l):n.push(g.reason));let h=qi(p,g,t),w=h.endFrom==="epoch"&&g.ok?g.text:p.ok?p.text:null,b=null;if(h.read==="active"&&h.endMin!==null){let x=h.endMin,_=Go(e,c,l+" start");if(!_.ok)n.push(_.reason+" The record is not trusted.");else{let k=x-_.min;if(!(k>0))n.push(l+" starts at or after its expiry. The record is not trusted.");else if(k>$o[s])n.push(l+" lasts longer than its hard ceiling. The record is not trusted.");else{let y={kind:s,startedAtMin:_.min,expiresAtMin:x},O=!0;if(s==="prepare_power_cut"){let z=Z(e,j.prepare_power_cut_reserve);z===null||!Number.isInteger(z)||z<A.reserveMin||z>A.reserveMax?(n.push(l+" has no readable reserve inside "+A.reserveMin+"-"+A.reserveMax+" %. The record is not trusted."),O=!1):y.reservePct=z}O&&(b={override:y,label:l,expiresText:w??"",remainingMin:Math.max(1,x-t),note:h.endFrom==="epoch"?Ki:""})}}}b&&o.push(b),r.push({kind:s,label:l,read:h.read,endMin:h.endMin,endText:h.endMin===null?null:w,note:b?b.note:h.read==="active"?ji:h.read==="unreadable"?Vi:"",epochMissing:!g.ok&&"absent"in g})}return a.length>0&&n.push("The absolute expiry record of "+a.join(", ")+" is not installed (an older helper package), so "+(a.length===1?"it is":"they are")+" judged by the date-and-time record only."),{rows:o,records:r}}function Zi(e){let t=Z(e,j.revision);return t===null?{known:!1,value:null,reason:"The stored plan revision cannot be read."}:!Number.isInteger(t)||t<0?{known:!1,value:null,reason:"The stored plan revision is not a whole number."}:{known:!0,value:t,reason:""}}function Ho(e,t,n,o=null){let r=Object.values(j),a=r.filter(w=>e[w]===void 0);if(a.length===r.length)return null;let s=zi(e,j.confirmed),l={confirmed:s,minExpiryMin:Z(e,j.min_expiry),holdDefaultMin:Z(e,j.hold_default),holdCapMin:Z(e,j.hold_cap),skipUntilMin:Hi(Re(e,j.skip_until)),skipCapMin:Z(e,j.skip_cap),cutDefaultMin:Z(e,j.cut_default),cutCapMin:Z(e,j.cut_cap),cutReservePct:Z(e,j.cut_reserve)},c=fn(l,{currentReservePct:n}),d=fn(l),u=[],{rows:p,records:g}=Xi(e,t,u),h=g.filter(w=>w.read!=="cleared"&&!p.some(b=>b.override.kind===w.kind));return{missing:a,confirmed:s,policy:c,startPolicy:d,socPct:o,revision:Zi(e),active:p,records:g,held:h,problems:u,nowMin:t}}var Qi="weather/subscribe_forecast",Ji="recorder/statistics_during_period";function Ko(e){return e!==null&&typeof e=="object"&&typeof e.subscribeMessage=="function"&&typeof e.sendMessagePromise=="function"}var zo=new WeakMap;function Vo(e){if(!Ko(e))return null;let t=zo.get(e);return t||(t=es(e),zo.set(e,t)),t}function es(e){if(!Ko(e))return null;let t=e;return{async subscribeForecast(n,o,r){let a=await t.subscribeMessage(s=>{let l=s!==null&&typeof s=="object"?s.forecast:void 0;r(Array.isArray(l)?l.filter(c=>c!==null&&typeof c=="object"):[])},{type:Qi,entity_id:n,forecast_type:o});return()=>{try{let s=a();s&&typeof s.catch=="function"&&s.catch(()=>{})}catch{}}},async hourlyStatistics(n,o,r){let a=await t.sendMessagePromise({type:Ji,start_time:new Date(o).toISOString(),end_time:new Date(r).toISOString(),statistic_ids:[n],period:"hour",types:["change"],units:{energy:"kWh"}}),s=a!==null&&typeof a=="object"?a[n]:void 0;return Array.isArray(s)?s:[]}}}var C="ecco-strategy-card",jo=["both","today","tomorrow","tomorrow-dock","tonight","solar","morning","road"],ts=["production","geek"],ns=["gentle_active","free_power_active","dump_active","gentle_status","gentle_auto_inputs","gentle_target","gentle_target_basis","gentle_automation","gentle_unattended","gentle_readiness","gentle_readiness_held","gentle_scheduler","nightly_last_result","nightly_last_attempt","nightly_next_start","solar_accuracy","solar_dampening","plan_export_hold","free_power_armed","free_power_start","free_power_duration","free_power_power","dump_armed","dump_start","dump_duration","dump_power","dump_stop_soc","solar_today","solar_tomorrow","solcast_today","solcast_tomorrow","weather","energy_battery_charge_today","energy_grid_import_today","energy_pv_today","battery_time_to_reserve","tariff_band","import_rate","tariff_ready","next_day_min_rate","next_day_max_rate","today_cheap_rate","today_peak_rate"],os=/^[a-z0-9_]+\.[a-z0-9_]+$/,rs=/^[a-z0-9_]+$/,as=/^\/(?!\/)[A-Za-z0-9_\-./]*$/,is=new Set(["type","view","mode","surface","theme","ecco_theme","perf","motion","wall","advice_bar","status_line","link","plan","entities","grid_options","road"]),ot=["gentle","free_power","dump","solar"],Bo=200;function ss(e){let t={};for(let n of ot)t[n]={proof:null,next:null};if(e==null)return Object.freeze(t);if(typeof e!="object"||Array.isArray(e))throw new Error(`${C}: road must be a mapping`);for(let[n,o]of Object.entries(e)){if(!ot.includes(n))throw new Error(`${C}: road.${n} is not a known feature (${ot.join(", ")})`);if(o===null||typeof o!="object"||Array.isArray(o))throw new Error(`${C}: road.${n} must be a mapping with proof and next`);let r={proof:null,next:null};for(let[a,s]of Object.entries(o)){if(a!=="proof"&&a!=="next")throw new Error(`${C}: road.${n}.${a} is not a known option (proof, next)`);if(!(s==null||s==="")){if(typeof s!="string"||s.length>Bo||!/^[\x20-\x7e]*$/.test(s))throw new Error(`${C}: road.${n}.${a} must be plain ASCII text of at most ${Bo} characters`);r[a]=s.trim()}}t[n]=r}return Object.freeze(t)}function Yo(e){if(e===null||typeof e!="object"||Array.isArray(e))throw new Error(`${C}: invalid configuration`);let t=e;for(let w of Object.keys(t))if(!is.has(w))throw new Error(`${C}: ${w} is not a known option`);let n=t.view===void 0?"both":t.view;if(!jo.includes(n))throw new Error(`${C}: view must be one of ${jo.join(", ")}`);let o=t.mode===void 0?"production":t.mode;if(!ts.includes(o))throw new Error(`${C}: mode must be production or geek`);let r=t.surface===void 0?"flat":t.surface;if(r!=="flat"&&r!=="dock"&&r!=="scene")throw new Error(`${C}: surface must be flat, dock or scene`);let a=t.theme!==void 0?t.theme:t.ecco_theme!==void 0?t.ecco_theme:"auto";if(a!=="auto"&&a!=="light"&&a!=="dark")throw new Error(`${C}: theme must be auto, light or dark`);let s=t.perf===void 0?"auto":t.perf;if(s!=="auto"&&s!=="low"&&s!=="full")throw new Error(`${C}: perf must be auto, low or full`);let l=t.motion===void 0?"auto":t.motion;if(l!=="auto"&&l!=="off")throw new Error(`${C}: motion must be auto or off`);let c=t.wall===void 0?null:t.wall;if(c!==null&&typeof c!="boolean")throw new Error(`${C}: wall must be true or false`);let d=t.advice_bar===void 0?n==="both":t.advice_bar;if(typeof d!="boolean")throw new Error(`${C}: advice_bar must be true or false`);let u=t.status_line===void 0?n==="both"||o==="geek":t.status_line;if(typeof u!="boolean")throw new Error(`${C}: status_line must be true or false`);let p=t.link===void 0||t.link===null?null:t.link;if(p!==null&&(typeof p!="string"||!as.test(p)||p.includes("..")))throw new Error(`${C}: link must be a dashboard path such as /dashboard-production/intelligence`);let g=null;if(t.plan!==void 0&&t.plan!==null){if(typeof t.plan!="object"||Array.isArray(t.plan))throw new Error(`${C}: plan must be a mapping`);for(let b of Object.keys(t.plan))if(b!=="entity_prefix")throw new Error(`${C}: plan.${b} is not a known option`);let w=t.plan.entity_prefix;if(w!=null){if(typeof w!="string"||!rs.test(w))throw new Error(`${C}: plan.entity_prefix must be the dongle's device name (the text before the sensor name in its entity ids)`);g=w}}let h={};if(t.entities!==void 0&&t.entities!==null){if(typeof t.entities!="object"||Array.isArray(t.entities))throw new Error(`${C}: entities must be a mapping`);for(let[w,b]of Object.entries(t.entities)){if(!ns.includes(w))throw new Error(`${C}: entities.${w} is not a known entity key`);if(!(b==null||b==="")){if(typeof b!="string"||!os.test(b))throw new Error(`${C}: entities.${w} must be an entity id`);h[w]=b}}}return Object.freeze({type:typeof t.type=="string"?t.type:`custom:${C}`,view:n,mode:o,surface:r,theme:a,perf:s,motion:l,wall:c,advice_bar:d,status_line:u,link:p,road:ss(t.road),entity_prefix:g,entities:Object.freeze(h)})}function qo(e){return Object.values(e.entities).filter(t=>typeof t=="string")}var Xo=e=>/^[\x20-\x7e]*$/.test(e);function ae(e,t=200){let n=String(e??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>t?`${n.slice(0,Math.max(0,t-3))}...`:n}var be={measured:"Measured",reported:"Reported",setting:"Setting",estimate:"Estimate",forecast:"Forecast"};var cs="no reading available";function mn(e,t,n,o,r){return{n:e,unit:t,state:n,reason:o,text:r,hasValue:n==="known"||n==="estimate"||n==="stale"}}var Zo=(e,t)=>t?`${e} ${t}`:e;function B(e,t=""){return mn(e,t,"known","",Zo(e,t))}function L(e,t={}){let n=ae(e,180)||cs,o=t.dashes?"--":"Not available";return mn(o,"",t.state==="unknown"?"unknown":"unavailable",n,`${o}: ${n}`)}function Mt(e){return e.hasValue?mn(e.n,e.unit,"estimate","",`about ${Zo(e.n,e.unit)}`):e}var Nt=e=>typeof e=="number"&&Number.isFinite(e);function Qo(e,t={}){if(!Nt(e))return L(t.reason??"no power reading",t);let n=t.abs?Math.abs(e):e;if(Math.round(Math.abs(n))>=1e3){let r=(n/1e3).toFixed(1);return B(r==="-0.0"?"0.0":r,"kW")}let o=Math.round(n);return B(String(Object.is(o,-0)?0:o),"W")}function Jo(e,t={}){let n=t.min??0,o=t.max??100;if(!Nt(e))return L(t.reason??"no percentage reading",t);if(e<n||e>o)return L(t.reason??"the reading is out of range",t);let r=t.digits??0,a=e.toFixed(r);return B(a==="-0"||/^-0\.0+$/.test(a)?a.slice(1):a,"%")}function Rt(e,t={}){if(!Nt(e)||e<0)return L(t.reason??"no duration available",t);let n=Math.round(e);if(n<60)return B(String(n),"min");let o=Math.floor(n/60),r=n%60;return B(r===0?`${o} h`:`${o} h ${r} min`)}function er(e,t={}){return!Nt(e)||e<0?L(t.reason??"no rate available",t):B(`${e.toFixed(2)}p`)}var ls=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;function we(e,t){if(!t)return{id:null,status:"unconfigured",state:null,attrs:{}};let n=e[t],o=n?.state,r=n&&n.attributes&&typeof n.attributes=="object"?n.attributes:{};return typeof o!="string"?{id:t,status:"missing",state:null,attrs:r}:o===""?{id:t,status:"empty",state:null,attrs:r}:o==="unavailable"?{id:t,status:"unavailable",state:null,attrs:r}:o==="unknown"?{id:t,status:"unknown",state:null,attrs:r}:{id:t,status:"ok",state:o,attrs:r}}function Y(e,t){let n=we(e,t);return n.status==="ok"?n.state:null}function $(e,t){let n=Y(e,t)?.trim();if(n===void 0||!ls.test(n))return null;let o=Number(n);return Number.isFinite(o)?o:null}function ve(e,t){let n=Y(e,t);return n==="on"?!0:n==="off"?!1:null}function f(e,t){return e.replace(/\{([a-zA-Z0-9_]+)\}/g,(n,o)=>Object.prototype.hasOwnProperty.call(t,o)?String(t[o]):n)}var i={name:"Strategy",day:{today:"Today",tomorrow:"Tomorrow"},dayWord:{today:"today",tomorrow:"tomorrow"},pill:{advice:"Advice only",running:"Running now",armed:"Armed"},adviceBar:"Advice only: ECCO shows this and applies nothing.",adviceBarLabel:"Advice only",status:{intelligence:"Intelligence",qualityLabel:"Data quality",updated:"Updated {time}",updatedStale:"Last result {time}, out of date",noResult:"No result yet",word:{ok:"OK",okNothing:"OK, nothing to advise",blocked:"Blocked",noData:"Not enough data",starting:"Starting",stale:"Out of date",paused:"Paused",failed:"Self-test failed",notPublishing:"Not publishing",notRecognised:"Not recognised"},quality:{OK:"OK",DEGRADED:"Degraded",BLOCKED:"Blocked",UNKNOWN:"Unknown"}},state:{idle:{headline:"No change planned for {day}.",detail:"ECCO Intelligence has nothing to advise for this period."},planned:{headline:"{Day}: charge to {target} % in {from} to {to}.",headlineNoWindow:"{Day}: charge to {target} %.",dock:"Charge to {target} % in {from} to {to}",dockNoWindow:"Charge to {target} %",detailNoWindow:"The charging window cannot be read right now, so no time is shown.",expected:"Expected: {parts}.",partImport:"grid import {x} kWh",partSolar:"solar {x} kWh",partSolarUncorrected:"solar {x} kWh (weather services, not corrected)",actual:"The Gentle card shows what will actually run.",agree:"Intelligence suggests {advice} %. Your Gentle target is {target} %, so they agree.",usesYours:"Intelligence suggests {advice} %. Gentle will use your {target} %.",ifGentleRuns:"Intelligence suggests {advice} %. Your Gentle target is {target} %, used only if Gentle runs.",usesAdvice:"Intelligence suggests {advice} %. Gentle will use the advice, {used} %.",usesClamped:"Intelligence suggests {advice} %. Gentle will use {used} %, the advice kept inside your limits.",usesYoursFallback:"Intelligence suggests {advice} %. The advice cannot be used now, so Gentle will use your {target} %.",unsure:"Intelligence suggests {advice} %. Your Gentle target is {target} %. The Gentle card shows which one will run.",scheduleOnly:"Intelligence suggests {advice} %. The inverter schedule charges to {target} %, and Gentle is not setting a target now. The Gentle card shows which one will run.",covers:"This charge covers a cautious estimate of use until the next charge opens at {time}{solar}.",coversSolarNone:", with no solar counted on",coversSolar:", with {x} kWh of solar counted on",noTarget:"Intelligence suggests {advice} %. The Gentle card shows which target will run.",today:"{Day}: {what} at {time}.",todayDetail:"This is what ECCO has been told to do. Intelligence advice does not control it."},running:{gentle:"Today: Gentle charging is running.",free_power:"Today: Free Power is running.",dump:"Today: Dump to Grid is running.",several:"Today: more than one charge or export is shown as running.",none:"Today: nothing is running.",unknown:"Today: what is running cannot be read right now.",detail:"This is what ECCO is doing now. Intelligence advice does not control it."},paused:{headline:"Advice is paused (you paused ECCO Intelligence).",detail:"No new advice until you switch it back on."},stale:{headline:"Advice is out of date (last result {time}).",headlineNoTime:"Advice is out of date.",detail:"No advice figures are shown until a fresh result arrives.",lastGood:"Last good result at {time}, not current.",clockAhead:"This result is timed ahead of this device's clock, so its validity cannot be checked here.",watchdog:"Home Assistant does not see this result as fresh."},blocked:{headline:"Advice is blocked: {condition}.",headlineNoCondition:"Advice is blocked.",failed:"Advice is unavailable: the self-test failed.",notPublishing:"Advice is unavailable: ECCO Intelligence is not publishing.",notRecognised:"Advice is unavailable: its output is not in a form this card can read.",detail:"Nothing is applied either way."},nodata:{headline:"Not enough data yet to advise.",starting:"ECCO Intelligence is starting.",detail:"Figures appear when ECCO has recent data. Charge finishes: not available (Intelligence gives no finish time).",startingDetail:"The first result normally follows within a few minutes.",updating:"The advice is being updated."}},confidence:{label:"Confidence",todayCaption:"Today follows what is running, so there is no advice to rate.",tomorrowCaption:"Lowest of {n}: {parts}.",noAdvice:"There is no advice to rate right now.",notRatedParts:"Not rated because no confidence is stated for: {parts}.",part:{charge:"charge target",solar:"solar",overnight:"overnight use"}},why:{advice:"Why this advice?",current:"Why this current?",today:"What this is based on",statement:"Nothing in this list is applied by ECCO.",neverProposes:"ECCO Intelligence never advises Hold battery, Skip tonight or Prepare for power cut. Those are only ever your choice.",binding:"The advised level is set by {what}.",need:"Planned use overnight is {use} kWh, with {pv} kWh of solar counted on, so the battery needs about {need} kWh.",needNoSolar:"Planned use overnight is {use} kWh, with no solar counted on, so the battery needs about {need} kWh.",reserve:"The plan stays above your reserve of {x} %, a planning limit inside ECCO.",solar:"Tomorrow's solar is forecast at about {x} kWh, so it is {use}.",solarCounted:"partly counted on",solarNotCounted:"not counted on to cover the night",background:"Some background data is limited: {topics}.",more:"More notes are listed on the Geek dashboard.",none:"ECCO Intelligence gave no reasons for this advice.",unreadable:"The reasons cannot be read right now.",todayRunning:"Gentle charging is running.",todayAuto:"The Gentle plan: {sentence}",todayTariff:"The tariff now is {band}, {rate} per kWh.",todayTariffBand:"The tariff band now is {band}.",todayOutlook:"{time} to your reserve at today's use (estimate).",todayOverride:"{label} is on until {until}.",todayNone:"Nothing is running, so there is nothing to explain yet.",assumptions:"Assumes the charge runs inside its window, use is the cautious level that nine nights in ten stay under, and solar counts only when its forecast is trusted."},tonight:{aria:"Tonight",title:"What happens tonight",eyebrow:"Tonight, {date}",eyebrowUnderway:"Tonight, {date} (under way)",range:"From 18:00 this evening to 08:00 in the morning.",rangeUnderway:"The night that began at 18:00 yesterday evening, until 08:00 this morning.",planHeading:"In order",afterMidnight:"After midnight, {date}",adviceHeading:"Advice only, nothing is scheduled",empty:"Nothing is planned for tonight.",emptyUnreadable:"Tonight cannot be listed in full: some settings cannot be read, so nothing is said to be quiet.",who:{inverter:"Inverter",ecco:"ECCO",you:"You",advice:"Advice only",unknown:"Not known"},ask:"ECCO checks Gentle is ready and asks to start it",askDetail:"If anything is not ready it does not start, and the inverter charges on its own schedule.",freeNow:"Free Power is running",dumpNow:"Dump to Grid is running",sessionNowDetail:"It is running now, so the inverter is not simply following its own schedule.",windowOpenNow:"Cheap-rate window is open now",windowOpenNowDetail:"The inverter charges on its own schedule in this window. Gentle is not running.",windowOpenNowUnknown:"Whether Gentle is running cannot be read. The inverter's own schedule charges in this window.",whoAria:"Who acts: {who}"},solarTrust:{aria:"Solar trust",title:"How far to trust the solar figures",eyebrow:"Solar trust, {date}",todaySoFar:"Made so far today",todayForecast:"Forecast for today",todayForecastSub:"The weather services' figure for the whole day.",todayForecastNone:"No forecast for today is available.",todayForecastNotSetUp:"Today's forecast is not set up on this dashboard.",tomorrow:"Tomorrow",accuracy:"Forecast accuracy",accuracySub:"How close the solar forecasts have been, as ECCO records it.",accuracyNone:"Not measured yet: no accuracy record is published.",accuracyUnreadable:"The accuracy record cannot be read right now.",dampening:"Forecast counted at",dampeningSub:"The share of the weather services' forecast that ECCO counts on (its correction factor in use).",dampeningUnreadable:"The correction factor in use cannot be read right now.",quality:"Data quality",confidence:"Confidence in tomorrow",intelligence:"Intelligence",headlineCorrected:"Tomorrow's solar is {x} kWh, corrected by ECCO Intelligence.",headlineUncorrected:"Tomorrow's solar is {x} kWh from the weather services. It has not been corrected.",headlineNone:"Tomorrow's solar cannot be read, so no figure is counted on.",notRated:"Not rated"},morning:{aria:"Morning report",title:"Last night",eyebrow:"Morning report, {date}",headlineRan:"ECCO started Gentle last night.",headlineNotStarted:"ECCO did not start Gentle last night.",headlineNoRecord:"No Gentle start was recorded for last night.",headlineNotConfirmed:"ECCO could not confirm that Gentle started last night.",headlineChecking:"ECCO is checking whether Gentle can start.",headlineCheckingLate:"The check for last night did not finish, so nothing is known to have been asked.",headlineAsked:"ECCO asked Gentle to start last night, but no answer was recorded.",headlineAskedNow:"ECCO has asked Gentle to start and is waiting for the answer.",headlineRetry:"The first request last night was refused, and no answer to a second try was recorded.",headlineRetryNow:"The first request was refused. ECCO will ask once more.",headlineRetryNotConfirmed:"The first try last night was not confirmed, and no answer to a second try was recorded.",headlineRetryNotConfirmedNow:"The first try was not confirmed. ECCO will ask once more.",headlineEnded:"Gentle charged last night and the charge has ended.",headlineReplaced:"A later window has replaced last night's record, so last night's result is not known.",headlineRunning:"Gentle is still running.",headlineUnreadable:"Last night's result cannot be read.",headlineNotSetUp:"Last night's result is not set up on this dashboard.",who:"Who controlled it",whoWords:{ecco:"ECCO started it",eccoCharge:"ECCO's Gentle charge",inverter:"The inverter's own schedule",unknown:"Not known"},lastResult:"Last result",lastResultNone:"No result is recorded.",window:"Window it was asked for",windowSub:"The cheap-rate window ECCO last looked at.",batteryNow:"Battery level now",batteryTarget:"Gentle target",bought:"Bought from the grid",charged:"Charged into the battery",sinceMidnight:"Counted since midnight.",sinceMidnightNote:"Energy figures count from midnight, so a night that starts before midnight shows only the part after it.",resultStarted:"ECCO started Gentle.",resultSkipped:"Gentle was not started: {why}",resultSkippedNoWhy:"Gentle was not started.",resultNotConfirmed:"Gentle's start was not confirmed: {why}",resultNotConfirmedNoWhy:"Gentle's start was not confirmed.",resultChecking:"ECCO is checking. Nothing has been asked yet.",resultCheckingLate:"The check did not finish. Nothing is known to have been asked.",resultAsked:"ECCO asked, but no answer was recorded.",resultAskedNow:"ECCO has asked. The answer is not recorded yet.",resultRetry:"The first request was refused. No answer to a second try was recorded.",resultRetryNow:"The first request was refused. ECCO asks once more a few minutes later.",resultRetryNotConfirmed:"The first try was not confirmed. No answer to a second try was recorded.",resultRetryNotConfirmedNow:"The first try was not confirmed. ECCO asks once more a few minutes later.",resultEndedNoText:"Gentle's charge has ended.",resultOther:"Last result: {text}"},road:{aria:"Road to everyday use",title:"Road to everyday use",eyebrow:"Road to everyday use",intro:"What each feature does now, what has been proved and what comes next.",recordedNote:"Proof and next steps are written down by hand. They are what was recorded, not measured now.",proofLabel:"Recorded proof",nextLabel:"Next step",noProof:"No proof is recorded on this dashboard.",noNext:"No next step is recorded on this dashboard.",nowLabel:"Now",feature:{gentle:"Gentle Charging",free_power:"Free Power",dump:"Dump to Grid",solar:"Solar Intelligence"},gentle:{ecco:"ECCO is set to start it, if it is ready then.",pending:"ECCO is set to check each night and starts it only if it is ready.",attended:"ECCO is set to start it while your commissioning session is on.",attendedPending:"ECCO is set to check each night and starts it only if it is ready and your commissioning session is on.",inverter:"Not started by ECCO: the inverter charges on its own schedule.",needsYou:"Waits for you to start it.",running:"Running now.",unknown:"Not known: the Gentle settings cannot be read."},session:{armed:"Armed by you.",idle:"Nothing armed. You arm it and ECCO runs it.",running:"Running now.",unknown:"Not known: the schedule or the running flag cannot be read."},solar:{ok:"Giving advice.",paused:"Paused.",stale:"Advice is out of date.",blocked:"Blocked: ECCO is not using it.",nodata:"Not enough data yet.",unknown:"Not known.",adviceOnly:"Advice only."}},plan:{heading:"Planned actions",sun:"Sun forecast",sunCaption:"The shape of the weather services' sun forecast (Forecast). The solar tile shows the day's forecast total.",now:"now",lane:{cheap:"Cheap-rate slot",gentle:"Gentle Charging",free:"Free Power",dump:"Dump to Grid"},nothingPlanned:"Nothing planned",nothingArmed:"Nothing armed",cannotRead:"Cannot be read",cheapNote:"{a} to {b}, every night",cheapAll:"All day",windowNote:"window {a} to {b}",windowRunning:"running now, window {a} to {b}",runningOutside:"running now, outside the usual window",freeNote:"{t}, up to {kw} for {dur}",freeNoPower:"{t} for {dur}",dumpNote:"{t}, {kw} down to {stop} % for {dur}",dumpNoStop:"{t}, {kw} for {dur}",dumpNoPower:"{t} for {dur}",runningManual:"running now (started by you)",suggestedNote:"Saving Session {a} to {b} (suggested, not scheduled)",tagSuggested:"Suggested, not scheduled",tagArmed:"Armed by you",stepNowTime:"Now",stepNoTime:"--:--",gentleRunning:"Gentle charging is running",gentleRunningDetail:"ECCO is charging the battery from the grid inside the window.",windowOpened:"Gentle window opened",windowOpenedDetail:"Charging happens inside this window, at the current ECCO chooses.",windowOpens:"Gentle window opens",windowCloses:"Window closes",windowClosesDetail:"Your original settings are put back when the charge ends.",cheapWindowOpens:"Cheap-rate window opens",cheapWindowCloses:"Cheap-rate window closes",cheapWindowClosesDetail:"The inverter's own charging schedule ends.",tagNeedsYou:"Needs you",who:{openTarget:"ECCO is set to start Gentle and charge to {target} %, if it is still ready then. ECCO chooses the current.",openNoTarget:"ECCO is set to start Gentle, to the target in your settings, if it is still ready then. ECCO chooses the current.",openAttendedTarget:"ECCO is set to start Gentle and charge to {target} %, while your commissioning session is on. ECCO chooses the current.",openAttendedNoTarget:"ECCO is set to start Gentle, to the target in your settings, while your commissioning session is on. ECCO chooses the current.",openPendingTarget:"ECCO checks when the window opens, and starts Gentle to {target} % only if it is ready then. ECCO chooses the current.",openPendingNoTarget:"ECCO checks when the window opens, and starts Gentle, to the target in your settings, only if it is ready then. ECCO chooses the current.",openAttendedPendingTarget:"ECCO checks when the window opens, and starts Gentle to {target} % only if it is ready and your commissioning session is on. ECCO chooses the current.",openAttendedPendingNoTarget:"ECCO checks when the window opens, and starts Gentle, to the target in your settings, only if it is ready and your commissioning session is on. ECCO chooses the current.",lane:{ready:"ECCO starts it, window {a} to {b}",attended:"ECCO starts it with you there, window {a} to {b}",pending:"ECCO checks when it opens, window {a} to {b}",attended_pending:"ECCO checks when it opens, with you there, window {a} to {b}",session_off:"needs your commissioning session on, window {a} to {b}",scheduler_off:"needs you to start it, window {a} to {b}",automation_off:"Not planned: Gentle automation is off",not_ready:"Not planned: Gentle is not ready now",not_ready_no_check:"Not planned: Gentle is not ready now",unreadable:"Not known: Gentle's settings cannot be read",not_set_up:"Not known: not set up on this dashboard",conflict:"Not known: Gentle's settings disagree"},detail:{ready:"ECCO is set to start Gentle when the window opens, if it is still ready then.",attended:"ECCO is set to start Gentle when the window opens, while your commissioning session is on.",pending:"ECCO checks when the window opens and starts Gentle only if it is ready then. Otherwise the inverter charges on its own schedule.",attended_pending:"ECCO checks when the window opens and starts Gentle only if it is ready and your commissioning session is on. Otherwise the inverter charges on its own schedule.",session_off:"ECCO starts Gentle only if your commissioning session is switched on when the window opens. Otherwise the inverter charges on its own schedule.",scheduler_off:"ECCO's nightly Gentle start is switched off, so ECCO will not start it by itself. The inverter charges on its own schedule unless you start Gentle.",automation_off:"Gentle automation is off, so ECCO will not start Gentle. The inverter charges by itself on its own schedule.",not_ready:"Gentle is not ready now. ECCO checks again when the window opens, and starts it only if it is ready then. Otherwise the inverter charges by itself on its own schedule.",not_ready_no_check:"Gentle is not ready now. The inverter charges by itself on its own schedule.",unreadable:"Whether ECCO will start Gentle cannot be told right now. The inverter's own schedule charges in this window.",not_set_up:"Whether ECCO will start Gentle is not set up on this dashboard. The inverter's own schedule charges in this window.",conflict:"Gentle's settings disagree, so whether ECCO will start it cannot be told. The inverter's own schedule charges in this window."}},freeStarts:"Free Power starts",freeDetail:"{kw} for {dur}, armed by you.",freeDetailNoPower:"For {dur}, armed by you.",dumpStarts:"Dump to Grid starts",dumpDetail:"{kw} down to {stop} %, up to {dur}, armed by you.",dumpDetailNoStop:"{kw} for up to {dur}, armed by you.",dumpDetailBare:"Up to {dur}, armed by you.",exportEvent:"Saving Session export",exportEventDetail:"About {kwh} kWh could be exported without going below the minimum.",exportEventNone:"The battery can cover the house through the session.",dumpAdvice:"Dump to Grid could export about {kwh} kWh",dumpAdviceNoKwh:"Dump to Grid could export some energy",gridEstimate:"{x} kWh from the grid",dumpAdviceStop:"Down to {stop} %. Nothing is scheduled.",dumpAdviceBare:"Nothing is scheduled.",overrideOn:"{label} is on",overrideEnds:"{label} ends",overrideUntil:"Until {until}. {effect}",overrideEffect:{hold_battery:"ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",skip_tonight:"ECCO will not start tonight's Gentle charge.",prepare_power_cut:"ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup."},overrideHeld:"An override record cannot be read, so this list may be missing one.",exportHeld:"Exports are held by an override or a power-cut reserve.",cannotListAll:"Some sources cannot be read, so this list may be missing an action.",estimateUpTo:"up to {x} kWh",estimateAbout:"about {x} kWh"},tiles:{charged:{label:"Charged so far",sub:"battery, today"},toAdd:{label:"Still to add",sub:"{n} points to go",subNoPoints:"to reach tonight's target",subDone:"the target is reached"},importSoFar:{label:"Grid import so far",sub:"whole house, today"},solarSoFar:{label:"Solar so far",sub:"of {x} kWh forecast today",subNoForecast:"no forecast for today to compare"},solarForecast:{label:"Solar forecast",corrected:"ECCO's corrected figure.",recent:"ECCO's estimate from recent days, not corrected from a forecast.",range:" Likely {lo} to {hi} kWh.",provider:" Weather services say {x} kWh.",confidence:" Confidence: {word}.",degraded:" Data quality is degraded.",uncorrected:"Weather services' figure, not corrected by ECCO.",cannotRead:"The solar forecast for tomorrow cannot be read right now."},morning:{label:"Battery tomorrow morning",sub:"after the charge",subNoTime:"After the charge.",subAt:"At {time}, after the charge.",subRange:" Likely {lo} to {hi} %.",subConfidence:" Confidence: {word}."},gridEnergy:{label:"Grid energy for the charge",sub:"planned for the overnight charge",na:"The start level is known only when the window opens."},weather:{label:"Weather",subTemp:"{hi} / {lo} {unit}",subRain:", rain {x} {punit}",subTempOnly:"{hi} {unit}"},why:{noAdvice:"ECCO Intelligence has nothing to say about this yet.",blocked:"ECCO Intelligence has this figure blocked.",insufficient:"ECCO Intelligence has too little data for this figure yet.",noFigures:"ECCO Intelligence has no current figures.",none:"ECCO Intelligence has no figure for this.",withheld:"ECCO Intelligence is holding this figure back.",otherDay:"ECCO's latest corrected figure is for a different day."},headToday:"Energy so far and cost",headTomorrow:"Estimated energy and cost",na:"Not available",notSetUp:"This is not set up on this dashboard.",needs:"Needs {what}."},cost:{labelToday:"Cost of tonight's charge",labelTomorrow:"Cost of tomorrow's charge",between:"between {a} and {b}",note:"Estimate: grid energy times the lowest and the highest rate of the day, assuming 0.90 charge efficiency.",noTariffToday:"No verified tariff, so no price is shown. The energy figures above still apply.",noTariffTomorrow:"Tomorrow's import rates are not all published yet and today's rates cannot be read, so no price is shown. ECCO will not price it from a guess.",noTariffTomorrowRead:"Tomorrow's rates cannot be read right now, so no price is shown.",notSetUpTomorrow:"Tomorrow's rates are not set up on this dashboard, so no price is shown.",estimateToday:"Estimate, today's rates",noteTodayRates:"Grid energy times the lowest and the highest of today's rates, because tomorrow's import rates are not all published yet. Assumes 0.90 charge efficiency.",noEnergy:"The energy for the charge is not stated yet, so no price is shown.",negative:"A rate is below zero, which this card does not price.",noWindow:"The charging window cannot be read, so the rates that apply are not known."},dock:{openStrategy:"Open strategy",solarForecast:"Solar forecast {x} kWh",solarUncorrected:"Solar forecast {x} kWh, not corrected",lowestOf:"lowest of {n}",weatherLine:"{cond}, {temps}"},notes:{noTimeZone:"The time zone is not known, so today and tomorrow cannot be placed.",noClock:"The clock is not available, so nothing is dated.",failed:"The strategy cannot be worked out right now."},aria:{lanes:"Planned actions over 24 hours. Solid bars are real, hatched bars are planned.",sun:"Sun forecast over 24 hours",confidence:"Confidence: {word}",dock:"{day}: strategy"}},V={banner:"SHADOW MODE - advice only, nothing is applied",codes:"Reason codes",blockers:"Blocker codes",source:"Source",ids:"Entities",age:"Result age",status:"Status",generated:"Generated",valid:"Valid until",withheld:"Figures withheld",withheldNo:"no",pause:"Pause switch",watchdog:"Watchdog",integration:"Integration",notRated:"not rated",blockersWord:"blockers",label:"Geek",tiers:"Tier {n}",unknownCode:"unknown to this card",confidenceItems:"Item confidence"};var or=36e5,rr=6e4;var ds=new Set(["","unknown","unavailable","none","null","nan"]);function bn(e){if(typeof e=="number")return Number.isFinite(e)?e:null;if(typeof e!="string")return null;let t=e.trim();if(ds.has(t.toLowerCase())||!/^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$/.test(t))return null;let n=Number(t);return Number.isFinite(n)?n:null}function us(e){if(typeof e=="number")return Number.isFinite(e)&&e>0?e:null;if(typeof e!="string"||!/^\d{4}-\d{2}-\d{2}T/.test(e))return null;let t=Date.parse(e);return Number.isFinite(t)?t:null}var tr=new Map;function wn(e){if(typeof e!="string"||!e)return!1;try{return new Intl.DateTimeFormat("en-GB",{timeZone:e}),!0}catch{return!1}}function _e(e,t){let n=tr.get(t);n||(n=new Intl.DateTimeFormat("en-GB",{timeZone:t,hourCycle:"h23",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short"}),tr.set(t,n));let o={};for(let r of n.formatToParts(new Date(e)))o[r.type]=r.value;return{year:Number(o.year),month:Number(o.month),day:Number(o.day),hour:Number(o.hour)%24,minute:Number(o.minute),weekday:o.weekday??""}}var rt=e=>String(e).padStart(2,"0");function $e(e,t){let n=_e(e,t);return`${n.year}-${rt(n.month)}-${rt(n.day)}`}function vn(e,t){let n=_e(e,t);return`${n.year}-${rt(n.month)}-${rt(n.day)}T${rt(n.hour)}`}var ps=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],hs=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function ar(e){let t=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e);if(!t)return e;let n=new Date(Date.UTC(Number(t[1]),Number(t[2])-1,Number(t[3]))).getUTCDay();return`${ps[n]??""} ${Number(t[3])} ${hs[Number(t[2])-1]??""}`}function _n(e,t){let n=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e);if(!n)return[];let o=Date.UTC(Number(n[1]),Number(n[2])-1,Number(n[3])),r=[];for(let a=-15;a<=39;a++){let s=o+a*or;$e(s,t)===e&&_e(s,t).minute===0&&r.push(s)}return r}function ir(e,t){let n=_n(e,t),o=n.find(r=>_e(r,t).hour===12)??n[12]??Date.UTC(2e3,0,1);return $e(o+24*or,t)}function sr(e,t){let n=new Map,o=e&&e.attributes||{},r=Array.isArray(o.detailedHourly)?o.detailedHourly:null,a=Array.isArray(o.detailedForecast)?o.detailedForecast:null,s=r??a;if(!s)return n;let l=r?1:.5;for(let c of s){if(!c||typeof c!="object")continue;let d=c,u=us(d.period_start),p=bn(d.pv_estimate);if(u===null||p===null||p<0)continue;let g=vn(u,t),h=bn(d.pv_estimate10),w=bn(d.pv_estimate90),b=n.get(g),x=u-_e(u,t).minute*rr;b?(b.estimate+=p*l,b.p10=b.p10!==null&&h!==null?b.p10+h*l:null,b.p90=b.p90!==null&&w!==null?b.p90+w*l:null):n.set(g,{start:x,estimate:p*l,p10:h===null?null:h*l,p90:w===null?null:w*l})}return n}var nr={"clear-night":{label:"Clear night",icon:"mdi:weather-night"},cloudy:{label:"Cloudy",icon:"mdi:weather-cloudy"},exceptional:{label:"Exceptional",icon:"mdi:alert-circle-outline"},fog:{label:"Fog",icon:"mdi:weather-fog"},hail:{label:"Hail",icon:"mdi:weather-hail"},lightning:{label:"Lightning",icon:"mdi:weather-lightning"},"lightning-rainy":{label:"Thunderstorm",icon:"mdi:weather-lightning-rainy"},partlycloudy:{label:"Partly cloudy",icon:"mdi:weather-partly-cloudy"},pouring:{label:"Heavy rain",icon:"mdi:weather-pouring"},rainy:{label:"Rain",icon:"mdi:weather-rainy"},snowy:{label:"Snow",icon:"mdi:weather-snowy"},"snowy-rainy":{label:"Sleet",icon:"mdi:weather-snowy-rainy"},sunny:{label:"Sunny",icon:"mdi:weather-sunny"},windy:{label:"Windy",icon:"mdi:weather-windy"},"windy-variant":{label:"Windy and cloudy",icon:"mdi:weather-windy-variant"}};function cr(e){return typeof e=="string"&&nr[e]?nr[e]:{label:"Unknown",icon:"mdi:help-circle-outline"}}var Dd=15*rr;var P=1440,fs=/^(\d{4})-(\d{2})-(\d{2})$/,gs=/^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/;function Ee(e){let t=fs.exec(e);return t?Math.floor(Date.UTC(Number(t[1]),Number(t[2])-1,Number(t[3]))/864e5):null}function Le(e,t){return $e(e,t)}function dr(e,t){return ir($e(e,t),t)}function We(e,t){let n=_e(e,t);return n.hour*60+n.minute}var lr=e=>(e<10?"0":"")+e;function D(e){let t=Math.round(e);return`${lr(Math.floor(t/60))}:${lr(t%60)}`}function Fe(e,t){return D(We(e,t))}function ur(e){if(typeof e!="string")return null;let t=gs.exec(e.trim());if(!t)return null;let n=Number(t[2]),o=Number(t[3]);return n>23||o>59||Ee(t[1])===null?null:{key:t[1],minute:n*60+o}}function ie(e,t){let n=Ee(e);return n===null?null:n*P+t}function Ge(e,t,n){if(!(t>0))return null;let o=n*P,r=o+P,a=Math.max(e,o),s=Math.min(e+t,r);return s>a?{from:a-o,to:s-o,fromBefore:e<o,toAfter:e+t>r}:null}var W=e=>Math.max(0,Math.min(100,e/P*100));function q(e){return ar(e)}function ye(e,t){return{key:$e(e,t),minute:We(e,t)}}var fr=["charge_target","overnight_demand","export_event","dump_to_grid","predicted_day_load","pv_tomorrow","predicted_morning_soc"],ms=["HIGH","MEDIUM","LOW","INSUFFICIENT"],gr=e=>e!==null&&typeof e=="object"&&!Array.isArray(e),bs=e=>typeof e=="string"&&ms.includes(e.toUpperCase())?e.toUpperCase():null,pr=e=>Array.isArray(e)?e.filter(t=>typeof t=="string"&&t.length>0):[],hr=e=>Array.isArray(e)?e.filter(t=>gr(t)&&typeof t.code=="string"&&t.code.length>0).map(t=>({code:String(t.code),text:typeof t.text=="string"?String(t.text):""})):[];function ws(e){return{key:e,recognised:!1,status:null,value:null,confidence:null,reasons:[],blockers:[],advice:null,note:"",band:null,validMs:null}}function vs(){return Object.fromEntries(fr.map(e=>[e,ws(e)]))}function mr(e,t){let n=Oo(e,me,t),o=n.kind||"not_publishing",r={kind:o==="live"||o==="null"||o==="not_recognised"?o:"not_publishing",status:typeof n.status=="string"?n.status:null,withheld:typeof n.withheld=="string"?n.withheld:"",pause:n.paused??"missing",watchdog:n.watchdog??"missing",generatedMs:typeof n.genMs=="number"?n.genMs:null,validMs:typeof n.validMs=="number"?n.validMs:null,dataQuality:typeof n.dataQuality=="string"?n.dataQuality:"UNKNOWN",numbersAllowed:n.numbersAllowed===!0,blockers:hr(n.blockers),reasons:pr(n.reasons),items:vs(),lastGoodMs:n.lastGood&&typeof n.lastGood.genMs=="number"?n.lastGood.genMs:null,integrationVersion:typeof n.integrationVersion=="string"?n.integrationVersion:null};for(let a of n.items??[]){let s=a.key;if(!fr.includes(s))continue;let l=a.advice;r.items[s]={key:s,recognised:a.recognised===!0,status:typeof a.status=="string"?a.status:null,value:typeof a.value=="number"&&Number.isFinite(a.value)?a.value:null,confidence:bs(a.confidence),reasons:pr(a.reasons),blockers:hr(a.blockers),advice:gr(l)?l:null,note:typeof a.note=="string"?a.note:"",band:Array.isArray(a.band)&&a.band.length===2&&typeof a.band[0]=="number"&&typeof a.band[1]=="number"&&Number.isFinite(a.band[0])&&Number.isFinite(a.band[1])&&a.band[0]<=a.band[1]?[a.band[0],a.band[1]]:null,validMs:typeof a.validMs=="number"&&Number.isFinite(a.validMs)?a.validMs:null}}return r}function br(e){let t=Object.fromEntries(Object.entries(e.items).map(([n,o])=>[n,{...o,value:null,advice:null,band:null,validMs:null}]));return{...e,items:t,numbersAllowed:!1}}function X(e,t){let n=e.advice?e.advice[t]:void 0;return typeof n=="number"&&Number.isFinite(n)?n:null}function wr(e,t){let n=e.advice?e.advice[t]:void 0;return typeof n=="string"&&n.length>0?n:null}function vr(e,t){if(!t)return{readable:!1,reason:"The inverter's time slots are not set up on this dashboard."};let{table:n,reason:o}=Fo(e,t);if(!n)return{readable:!1,reason:o??"The inverter's time slots cannot be read."};let r=n.length,a=n.map(l=>l.source==="Grid");if(a.every(Boolean)){let l=new Set(n.map(d=>d.targetSoc)),c=n[0].startMin;return{readable:!0,windows:[{startMin:c,lengthMin:P,endMin:c,targetPct:l.size===1?n[0].targetSoc:null,whole:!0}]}}let s=[];for(let l=0;l<r;l+=1){if(!a[l]||a[(l+r-1)%r])continue;let c=0,d=l,u=new Set;for(;a[d%r];){let g=n[d%r].startMin,h=n[(d+1)%r].startMin;c+=Pe(g,h)||P,u.add(n[d%r].targetSoc),d+=1}let p=n[l].startMin;s.push({startMin:p,lengthMin:c,endMin:(p+c)%P,targetPct:u.size===1?[...u][0]??null:null,whole:!1})}return{readable:!0,windows:s}}function yn(e,t,n){if(!n.armed||!n.start||!n.duration)return{readable:!1,reason:"The schedule is not set up on this dashboard."};let o=ve(e,n.armed);if(o===null)return{readable:!1,reason:"Whether a schedule is armed cannot be read."};if(!o)return{readable:!0,event:null};let r=ur(Y(e,n.start)),a=$(e,n.duration);if(r===null||a===null||!(a>0)||a>1440)return{readable:!1,reason:"A schedule is armed, but its start or length cannot be read."};let s=ie(r.key,r.minute);if(s===null)return{readable:!1,reason:"A schedule is armed, but its start cannot be read."};let l=n.power?$(e,n.power):null,c=t==="dump"&&n.stop?$(e,n.stop):null;return{readable:!0,event:{kind:t,dayKey:r.key,startMinute:r.minute,startAbs:s,lengthMin:Math.round(a),powerW:l!==null&&l>=0?l:null,stopPct:c!==null&&c>=0&&c<=100?c:null}}}function _r(e,t,n){let o=Ho(e,Math.floor(t/6e4),null);return o===null?{readable:!1,rows:[],incomplete:!1}:{readable:!0,rows:o.active.map(a=>{let s=ye(a.override.expiresAtMin*6e4,n);return{kind:a.override.kind,label:a.label,dayKey:s.key,minute:s.minute,expiresAbs:ie(s.key,s.minute),remainingMin:a.remainingMin}}),incomplete:o.held.length>0||o.problems.length>0}}function yr(e,t){let n=[],o=[],r=0;for(let[a,s]of[["gentle",t.gentle],["free_power",t.free_power],["dump",t.dump]]){if(!s)continue;r+=1;let l=ve(e,s);l===!0?n.push(a):l===null&&o.push(a)}return{on:n,unreadable:o,notSetUp:r===0}}function _s(e,t){let n=null,o=null,r=e.items.export_event;if(r.status==="OK"&&r.advice&&r.advice.export_advised===!0){let s=r.advice.event,l=s&&typeof s=="object"?s:null,c=l&&typeof l.start=="string"?Date.parse(l.start):NaN,d=l&&typeof l.end=="string"?Date.parse(l.end):NaN;if(Number.isFinite(c)&&Number.isFinite(d)&&d>c){let u=ye(c,t),p=ye(d,t),g=ie(u.key,u.minute),h=ie(p.key,p.minute);g!==null&&h!==null&&h>g&&(n={startAbs:g,lengthMin:h-g,startMinute:u.minute,endMinute:p.minute,kwh:X(r,"export_kwh")})}}let a=e.items.dump_to_grid;return a.status==="OK"&&a.advice&&a.advice.dump_advisable===!0&&(o={kwh:X(a,"export_kwh"),stopPct:X(a,"stop_soc_pct")}),{exportEvent:n,dumpAdvice:o}}var ys=["NOT_READY","ATTENDED_READY","UNATTENDED_READY"],xs=/^[A-Z][A-Z0-9_]*$/;function xr(e,t){let n=e[t];if(typeof n!="string")return null;let o=n.trim();if(o===""||o==="READINESS_UNREADABLE")return null;if(o==="NONE")return[];let r=o.split(",").map(a=>a.trim());return r.every(a=>xs.test(a)&&a!=="READINESS_UNREADABLE")?r:null}var ks=["LIVE_NOT_MATCH","URM_NOT_READY"];function Es(e,t){if(!t)return[];let n=we(e,t);if(n.status!=="ok")return[];let o=n.attrs.held;return typeof o!="string"?[]:o.split(",").map(r=>r.trim()).filter(r=>ks.includes(r))}function Ss(e,t){let n=t?Y(e,t):null;if(n===null)return!1;let o=n.split(";");return o[0]==="BAD"&&o[1]==="WINDOW_UNDERIVABLE"}function As(e,t){let n=d=>({who:"unknown",why:d});if(!t.automation)return n("not_set_up");let o=ve(e,t.automation);if(o===null)return n("unreadable");if(o===!1)return{who:"inverter",why:"automation_off"};if(!t.readiness)return n("not_set_up");let r=we(e,t.readiness),a=r.status==="ok"?r.state:null;if(a===null||!ys.includes(a))return n("unreadable");let s=()=>{if(!t.scheduler)return n("not_set_up");let d=ve(e,t.scheduler);return d===null?n("unreadable"):d===!1?{who:"you",why:"scheduler_off"}:null};if(a==="NOT_READY"){let d=xr(r.attrs,"attended_blockers"),u=xr(r.attrs,"unattended_blockers");if(d===null||u===null)return n("unreadable");let p=Es(e,t.readinessHeld),g=d.filter(w=>!p.includes(w)),h=u.filter(w=>!p.includes(w));if(u.length>0&&h.length===0)a="UNATTENDED_READY";else if(d.length>0&&g.length===0)a="ATTENDED_READY";else{let w=Ss(e,t.autoInputs),b=y=>w?y.filter(O=>O!=="PLAN_INVALID"):[...y],x=!g.includes("OWNER_NOT_PRESENT"),_=b(h),k=b(g);if(_.length===0||x&&k.length===0){let y=s();return y||{who:"ecco",why:_.length===0?"pending":"attended_pending"}}return!x&&k.every(y=>y==="OWNER_NOT_PRESENT")?s()??{who:"you",why:"session_off"}:{who:"inverter",why:s()===null?"not_ready":"not_ready_no_check"}}}let l=t.unattended?ve(e,t.unattended):null,c=s();return c||(a==="ATTENDED_READY"?{who:"ecco",why:"attended"}:t.unattended?l===null?n("unreadable"):l===!1?n("conflict"):{who:"ecco",why:"ready"}:n("not_set_up"))}function Ot(e){return!(e.who==="ecco"&&(e.why==="ready"||e.why==="attended"))}function Er(e,t,n,o,r){let a=t.entities,s=a.plan_export_hold?Y(e,a.plan_export_hold):null,l=_s(n,r);return{windows:vr(e,t.entity_prefix),gentleStart:As(e,{automation:a.gentle_automation,unattended:a.gentle_unattended,readiness:a.gentle_readiness,scheduler:a.gentle_scheduler,autoInputs:a.gentle_auto_inputs,readinessHeld:a.gentle_readiness_held}),free:yn(e,"free_power",{armed:a.free_power_armed,start:a.free_power_start,duration:a.free_power_duration,power:a.free_power_power}),dump:yn(e,"dump",{armed:a.dump_armed,start:a.dump_start,duration:a.dump_duration,power:a.dump_power,stop:a.dump_stop_soc}),overrides:_r(e,o,r),running:yr(e,{gentle:a.gentle_active,free_power:a.free_power_active,dump:a.dump_active}),exportEvent:l.exportEvent,dumpAdvice:l.dumpAdvice,exportHold:s===null?null:s.toLowerCase()==="held"?!0:s.toLowerCase()==="clear"?!1:null}}var Sr=e=>e===null?null:Qo(e).text,Ar=e=>Rt(e).text;function Ct(e,t){if(e.whole)return[{from:0,to:P,fromBefore:!1,toAfter:!1}];let n=[];for(let o of[t-1,t]){let r=Ge(o*P+e.startMin,e.lengthMin,t);r&&n.push(r)}return n}function xn(e,t,n,o="planned"){let r=[],a=!1;for(let s of e){let l=t.nowMinute;t.which==="today"?n&&l>=s.from&&l<s.to?(a=!0,l>s.from&&r.push({fromPct:W(s.from),toPct:W(l),kind:"real"}),r.push({fromPct:W(l),toPct:W(s.to),kind:o})):s.to<=l?r.push({fromPct:W(s.from),toPct:W(s.to),kind:"past"}):r.push({fromPct:W(s.from),toPct:W(s.to),kind:o}):r.push({fromPct:W(s.from),toPct:W(s.to),kind:o})}return{segs:r,runningInside:a}}function kr(e){return e.map(t=>({a:D(t.startMin),b:D(t.endMin)}))}function Ts(e){let t=D(e.startMinute),n=Ar(e.lengthMin),o=Sr(e.powerW);return e.kind==="free_power"?o?f(i.plan.freeNote,{t,kw:o,dur:n}):f(i.plan.freeNoPower,{t,dur:n}):o&&e.stopPct!==null?f(i.plan.dumpNote,{t,kw:o,stop:Math.round(e.stopPct),dur:n}):o?f(i.plan.dumpNoStop,{t,kw:o,dur:n}):f(i.plan.dumpNoPower,{t,dur:n})}function kn(e,t,n){let o=t.which==="today",r=[],a=e.running.on.includes("gentle");if(e.windows.readable){let s=e.windows.windows,l=[];for(let d of s)for(let u of Ct(d,t.dn))l.push({fromPct:W(u.from),toPct:W(u.to),kind:"real"});let c=s.length===0?i.plan.nothingPlanned:s.some(d=>d.whole)?i.plan.cheapAll:kr(s).map(d=>f(i.plan.cheapNote,d)).join("; ");r.push({key:"cheap",label:i.plan.lane.cheap,accent:"import",segs:l,note:c,state:s.length===0?"empty":"ok"})}else r.push({key:"cheap",label:i.plan.lane.cheap,accent:"import",segs:[],note:i.plan.cannotRead,state:"unreadable"});if(e.windows.readable&&!(o&&e.running.unreadable.includes("gentle"))){let s=e.windows.windows,l=o&&a,c=e.gentleStart,d=[],u,p="ok";if(s.length===0)u=l?i.plan.runningOutside:i.plan.nothingPlanned,p=l?"ok":"empty";else if(l){let g=!1;for(let w of s){let b=xn(Ct(w,t.dn),t,!0);d.push(...b.segs),g=g||b.runningInside}let h=kr(s).map(w=>f(g?i.plan.windowRunning:i.plan.windowNote,w)).join("; ");u=g?h:i.plan.runningOutside}else{let g=[],h=0;for(let w of s){let b=Ct(w,t.dn),x={a:D(w.startMin),b:D(w.endMin)};if(o&&b.length>0&&b.every(_=>_.to<=t.nowMinute)){d.push(...xn(b,t,!1).segs),g.push(f(i.plan.windowNote,x));continue}if(h+=1,c.who==="ecco"||c.who==="you"){d.push(...xn(b,t,!1,c.who==="you"?"suggested":"planned").segs);let _=o&&b.some(k=>k.from<=t.nowMinute&&t.nowMinute<k.to);g.push(f(_?i.plan.windowNote:i.plan.who.lane[c.why],x))}}h>0&&(c.who==="inverter"||c.who==="unknown")&&g.push(i.plan.who.lane[c.why]),h>0&&(p=c.who==="unknown"?"unreadable":c.who==="inverter"?"empty":"ok"),u=g.join("; ")}r.push({key:"gentle",label:i.plan.lane.gentle,accent:"gentle",segs:d,note:u,state:p})}else r.push({key:"gentle",label:i.plan.lane.gentle,accent:"gentle",segs:[],note:i.plan.cannotRead,state:"unreadable"});for(let[s,l,c,d,u]of[["free",e.free,"free_power",i.plan.lane.free,"free"],["dump",e.dump,"dump",i.plan.lane.dump,"dump"]]){let p=o&&e.running.on.includes(c),g=o&&e.running.unreadable.includes(c);if(!l.readable||g){r.push({key:s,label:d,accent:u,segs:[],note:i.plan.cannotRead,state:"unreadable"});continue}let h=[],w=[],b=l.event;if(b){let _=Ge(b.startAbs,b.lengthMin,t.dn);if(_){let k=b.startAbs+b.lengthMin;o&&p&&t.nowAbs>=b.startAbs&&t.nowAbs<k?(t.nowMinute>_.from&&h.push({fromPct:W(_.from),toPct:W(t.nowMinute),kind:"real"}),h.push({fromPct:W(t.nowMinute),toPct:W(_.to),kind:"planned"})):o&&k<=t.nowAbs?h.push({fromPct:W(_.from),toPct:W(_.to),kind:"past"}):h.push({fromPct:W(_.from),toPct:W(_.to),kind:"planned"}),w.push(Ts(b))}}if(s==="dump"&&e.exportEvent){let _=Ge(e.exportEvent.startAbs,e.exportEvent.lengthMin,t.dn);_&&(h.push({fromPct:W(_.from),toPct:W(_.to),kind:"suggested"}),w.push(f(i.plan.suggestedNote,{a:D(e.exportEvent.startMinute),b:D(e.exportEvent.endMinute)})))}p&&h.every(_=>_.kind!=="real")&&w.push(i.plan.runningManual);let x=w.length===0;r.push({key:s,label:d,accent:u,segs:h,note:x?i.plan.nothingArmed:w.join("; "),state:x?"empty":"ok"})}return{isToday:o,nowPct:o?W(t.nowMinute):null,axis:["00:00","06:00","12:00","18:00","24:00"],lanes:r,allReadable:r.every(s=>s.state!=="unreadable"),sun:n}}var Ue=e=>e.toFixed(1);function Ms(e,t){if(e.who==="ecco"){let n=i.plan.who,o=e.why==="attended"?[n.openAttendedTarget,n.openAttendedNoTarget]:e.why==="pending"?[n.openPendingTarget,n.openPendingNoTarget]:e.why==="attended_pending"?[n.openAttendedPendingTarget,n.openAttendedPendingNoTarget]:[n.openTarget,n.openNoTarget],r=t!==null?f(o[0],{target:Math.round(t)}):o[1];return{title:i.plan.windowOpens,detail:r,tag:null}}return{title:i.plan.cheapWindowOpens,detail:i.plan.who.detail[e.why],tag:e.who==="you"?i.plan.tagNeedsYou:null}}function En(e,t,n){let o=t.which==="today",r=[],a=t.dn*P,s=e.running.on.includes("gentle"),l=e.gentleStart;if(o&&s&&r.push({id:"gentle-now",time:i.plan.stepNowTime,title:i.plan.gentleRunning,detail:n.gentleSentence??i.plan.gentleRunningDetail,estimate:null,state:"now",tag:null,sortAbs:t.nowAbs}),e.windows.readable){for(let c of e.windows.windows)if(!c.whole)for(let d of Ct(c,t.dn)){if(!d.fromBefore){let u=a+d.from,p=o&&u<=t.nowAbs;if(p&&!s)continue;let g=D(c.startMin);if(p)r.push({id:`win-open-${d.from}`,time:g,title:i.plan.windowOpened,detail:i.plan.windowOpenedDetail,estimate:null,state:"done",tag:null,sortAbs:u});else{let h=Ms(l,n.gentleTargetPct??c.targetPct);r.push({id:`win-open-${d.from}`,time:g,title:h.title,detail:h.detail,estimate:!o&&n.gridKwh!==null?{text:f(i.plan.gridEstimate,{x:Ue(n.gridKwh)}),kind:"Forecast"}:null,state:"planned",tag:h.tag,sortAbs:u})}}if(!d.toAfter){let u=a+d.to;if(o&&u<=t.nowAbs)continue;let p=l.who==="ecco"||s&&t.nowMinute>=d.from&&t.nowMinute<d.to;r.push({id:`win-close-${d.to}`,time:D(d.to%P),title:p?i.plan.windowCloses:i.plan.cheapWindowCloses,detail:p?i.plan.windowClosesDetail:i.plan.cheapWindowClosesDetail,estimate:null,state:"planned",tag:null,sortAbs:u})}}}for(let[c,d]of[[e.free,"free_power"],[e.dump,"dump"]]){if(!c.readable||!c.event)continue;let u=c.event,p=Ge(u.startAbs,u.lengthMin,t.dn);if(!p||p.fromBefore)continue;let g=a+p.from;if(o&&g<t.nowAbs&&!e.running.on.includes(d))continue;let h=Sr(u.powerW),w=Ar(u.lengthMin),b=u.powerW!==null?u.powerW/1e3*(u.lengthMin/60):null,x=b!==null?{text:f(i.plan.estimateUpTo,{x:Ue(b)}),kind:"Estimate"}:null;if(d==="free_power")r.push({id:"free",time:D(u.startMinute),title:i.plan.freeStarts,detail:h?f(i.plan.freeDetail,{kw:h,dur:w}):f(i.plan.freeDetailNoPower,{dur:w}),estimate:x,state:o&&g<=t.nowAbs?"done":"planned",tag:i.plan.tagArmed,sortAbs:g});else{let _=h&&u.stopPct!==null?f(i.plan.dumpDetail,{kw:h,stop:Math.round(u.stopPct),dur:w}):h?f(i.plan.dumpDetailNoStop,{kw:h,dur:w}):f(i.plan.dumpDetailBare,{dur:w});r.push({id:"dump",time:D(u.startMinute),title:i.plan.dumpStarts,detail:_,estimate:x,state:o&&g<=t.nowAbs?"done":"planned",tag:i.plan.tagArmed,sortAbs:g})}}if(e.exportEvent){let c=Ge(e.exportEvent.startAbs,e.exportEvent.lengthMin,t.dn);c&&!c.fromBefore&&!(o&&a+c.from<t.nowAbs)&&r.push({id:"export-event",time:D(e.exportEvent.startMinute),title:i.plan.exportEvent,detail:e.exportEvent.kwh!==null?f(i.plan.exportEventDetail,{kwh:Ue(e.exportEvent.kwh)}):i.plan.exportEventNone,estimate:e.exportEvent.kwh!==null?{text:f(i.plan.estimateAbout,{x:Ue(e.exportEvent.kwh)}),kind:"Forecast"}:null,state:"planned",tag:i.plan.tagSuggested,sortAbs:a+c.from})}if(o&&e.dumpAdvice){let c=e.dumpAdvice;r.push({id:"dump-advice",time:i.plan.stepNoTime,title:c.kwh!==null?f(i.plan.dumpAdvice,{kwh:Ue(c.kwh)}):i.plan.dumpAdviceNoKwh,detail:c.stopPct!==null?f(i.plan.dumpAdviceStop,{stop:Math.round(c.stopPct)}):i.plan.dumpAdviceBare,estimate:c.kwh!==null?{text:f(i.plan.estimateAbout,{x:Ue(c.kwh)}),kind:"Forecast"}:null,state:"planned",tag:i.plan.tagSuggested,sortAbs:t.nowAbs+1})}for(let c of e.overrides.rows){let d=i.plan.overrideEffect[c.kind];if(o){let u=c.dayKey===t.key?D(c.minute):`${q(c.dayKey)} ${D(c.minute)}`;r.push({id:`ov-${c.kind}`,time:i.plan.stepNowTime,title:f(i.plan.overrideOn,{label:c.label}),detail:f(i.plan.overrideUntil,{until:u,effect:d}),estimate:null,state:"now",tag:null,sortAbs:t.nowAbs+.5})}else c.dayKey===t.key&&r.push({id:`ov-${c.kind}`,time:D(c.minute),title:f(i.plan.overrideEnds,{label:c.label}),detail:d,estimate:null,state:"planned",tag:null,sortAbs:c.expiresAbs})}return o&&e.overrides.rows.length===0&&e.exportHold===!0&&r.push({id:"export-hold",time:i.plan.stepNowTime,title:i.plan.exportHeld,detail:i.plan.overrideEffect.hold_battery,estimate:null,state:"now",tag:null,sortAbs:t.nowAbs+.5}),r.sort((c,d)=>c.sortAbs-d.sortAbs),r}function Sn(e){return e.overrides.incomplete?i.plan.overrideHeld:!e.windows.readable||!e.free.readable||!e.dump.readable||!e.overrides.readable?i.plan.cannotListAll:null}function Tr(e){return e.find(t=>t.state==="planned"&&/^\d\d:\d\d$/.test(t.time)&&(t.id==="free"||t.id==="dump"||t.id.startsWith("win-open")))??null}var Ns=23,Rs=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/;function It(e){if(e===void 0)return null;let t=e.trim();if(!Rs.test(t))return null;let n=Number(t);return Number.isFinite(n)?n:null}function Mr(e,t){if(!t)return{ok:!1,reason:"The Gentle working figures are not set up on this dashboard."};let n=Y(e,t);if(n===null)return{ok:!1,reason:"The Gentle working figures cannot be read."};let o=n.split(";");if(o[0]==="BAD")return{ok:!1,reason:"The Gentle plan cannot work out its figures right now."};if(o.length!==Ns||o[0]!=="OK")return{ok:!1,reason:"The Gentle working figures are not in the expected form."};let r=It(o[10]),a=It(o[17]),s=o[20]==="1"?!0:o[20]==="0"?!1:null;return{ok:!0,targetPct:It(o[2]),levelPct:It(o[3]),kwhToAdd:r!==null&&r>=0?r/1e3:null,efficiency:a!==null&&a>0&&a<=1?a:null,done:s}}var Nr=["INSUFFICIENT","LOW","MEDIUM","HIGH"],Cs={INSUFFICIENT:1,LOW:2,MEDIUM:3,HIGH:5},Se={INSUFFICIENT:"Insufficient evidence",LOW:"Low",MEDIUM:"Medium",HIGH:"High"},Os="Not rated";function at(e=[]){return{level:null,n:0,word:Os,parts:e.map(t=>({label:t.label,word:t.level?Se[t.level]:"not rated"})),rated:!1}}function Rr(e){if(e.length===0||e.some(n=>n.level===null))return at(e);let t="HIGH";for(let n of e)Nr.indexOf(n.level)<Nr.indexOf(t)&&(t=n.level);return{level:t,n:Cs[t],word:Se[t],parts:e.map(n=>({label:n.label,word:Se[n.level]})),rated:!0}}var He=e=>B(e.toFixed(1),"kWh"),Cr=e=>`${e} cannot be read right now.`;function An(e,t,n){if(!t)return L(i.tiles.notSetUp);let o=we(e,t);if(o.status!=="ok")return L(Cr(n),{state:o.status==="unknown"?"unknown":"unavailable"});let r=$(e,t);return r===null||r<0?L(Cr(n)):He(r)}function I(e,t,n,o,r,a){return{key:e,label:t,accent:n,kind:r.hasValue?o:null,kindLabel:r.hasValue&&o?be[o]:null,figure:r,sub:r.hasValue?a:r.reason||a}}function Or(e,t,n){let o=t.entities,r=[];if(r.push(I("charged",i.tiles.charged.label,"battery","measured",An(e,o.energy_battery_charge_today,"The battery energy counter"),i.tiles.charged.sub)),n.ok)if(n.done===!0)r.push(I("to-add",i.tiles.toAdd.label,"gentle","estimate",Mt(He(0)),i.tiles.toAdd.subDone));else if(n.kwhToAdd!==null){let l=n.targetPct!==null&&n.levelPct!==null&&n.targetPct>=n.levelPct?Math.round(n.targetPct-n.levelPct):null;r.push(I("to-add",i.tiles.toAdd.label,"gentle","estimate",Mt(He(n.kwhToAdd)),l!==null?f(i.tiles.toAdd.sub,{n:l}):i.tiles.toAdd.subNoPoints))}else r.push(I("to-add",i.tiles.toAdd.label,"gentle","estimate",L("The energy still to add cannot be worked out right now."),""));else r.push(I("to-add",i.tiles.toAdd.label,"gentle","estimate",L(n.reason),""));r.push(I("import",i.tiles.importSoFar.label,"import","measured",An(e,o.energy_grid_import_today,"The grid import counter"),i.tiles.importSoFar.sub));let a=An(e,o.energy_pv_today,"The solar counter"),s=o.solar_today?$(e,o.solar_today):null;return r.push(I("solar",i.tiles.solarSoFar.label,"solar","measured",a,s!==null&&s>=0?f(i.tiles.solarSoFar.sub,{x:s.toFixed(1)}):i.tiles.solarSoFar.subNoForecast)),r}function Ir(e,t){if(!e.daily)return null;let n=e.daily.find(p=>{let g=typeof p.datetime=="string"?Date.parse(p.datetime):NaN;return Number.isFinite(g)&&Le(g,e.tz)===t});if(!n)return null;let o=e.tempUnit?ae(e.tempUnit.replace(/[^A-Za-z]/g,""),3):"",r=p=>typeof p=="number"&&Number.isFinite(p)?p:null,a=r(n.temperature),s=r(n.templow),l=r(n.precipitation),c=cr(n.condition).label,d=o&&a!==null?s!==null?f(i.tiles.weather.subTemp,{hi:Math.round(a),lo:Math.round(s),unit:o}):f(i.tiles.weather.subTempOnly,{hi:Math.round(a),unit:o}):null,u=l!==null&&l>=0&&e.precipUnit?f(i.tiles.weather.subRain,{x:l.toFixed(1),punit:ae(e.precipUnit,6)}):null;return{condition:c,highText:a!==null?String(Math.round(a)):null,lowText:s!==null?String(Math.round(s)):null,rainText:u,detail:d?`${d}${u??""}`:u?u.replace(/^, /,""):null}}function Is(e,t){let n=wr(e,"at"),o=n!==null?Date.parse(n):NaN,r=t&&Number.isFinite(o)?f(i.tiles.morning.subAt,{time:Fe(o,t)}):i.tiles.morning.subNoTime;return e.band&&(r+=f(i.tiles.morning.subRange,{lo:Math.round(e.band[0]),hi:Math.round(e.band[1])})),e.confidence&&(r+=f(i.tiles.morning.subConfidence,{word:Se[e.confidence]})),r}function Mn(e,t,n,o=null){let r=t.entities,a=r.solar_tomorrow?$(e,r.solar_tomorrow):null,s=a!==null&&a>=0?a:null,l=n.items.pv_tomorrow,c;if(l.status==="OK"&&l.value!==null&&l.value>=0){let d=l.advice,u=d&&typeof d.day=="string"?d.day:null;if(u!==null&&o!==null&&u!==o)c=i.tiles.why.otherDay;else if(d&&d.usable===!1)c=i.tiles.why.insufficient;else{let p=l.band&&l.band[0]<=l.value&&l.value<=l.band[1]?l.band:null;return{kind:"corrected",kwh:l.value,range:p,basis:d&&d.source==="persistence"?"recent_days":"corrected",confidence:l.confidence,degraded:n.kind==="live"&&n.dataQuality==="DEGRADED",providerKwh:s,reason:null}}}else c=l.status===null?i.tiles.why.none:Tn(l.status,l.note,n);return{kind:s!==null?"uncorrected":"none",kwh:s,range:null,basis:null,confidence:null,degraded:!1,providerKwh:s,reason:c}}function Ps(e,t){let n=i.tiles.solarForecast.label,o=i.tiles.solarForecast;if(t.kind==="corrected"&&t.kwh!==null){let r=t.basis==="recent_days"?o.recent:o.corrected;return t.range&&(r+=f(o.range,{lo:t.range[0].toFixed(1),hi:t.range[1].toFixed(1)})),t.providerKwh!==null&&(r+=f(o.provider,{x:t.providerKwh.toFixed(1)})),t.confidence&&(r+=f(o.confidence,{word:Se[t.confidence]})),t.degraded&&(r+=o.degraded),I("solar",n,"solar","forecast",He(t.kwh),r)}return t.kind==="uncorrected"&&t.kwh!==null?I("solar",n,"solar","forecast",He(t.kwh),`${o.uncorrected} ${t.reason??""}`.trim()):I("solar",n,"solar","forecast",L(e.entities.solar_tomorrow?o.cannotRead:i.tiles.notSetUp),"")}function Pr(e,t,n,o,r,a=null,s=null){let l=t.entities,c=[];c.push(Ps(t,s??Mn(e,t,n)));let d=n.items.predicted_morning_soc;c.push(I("morning",i.tiles.morning.label,"battery","forecast",d.value!==null?Mt(Jo(d.value)):L(Tn(d.status,d.note,n)),Is(d,a)));let u=Nn(n);return c.push(I("grid",i.tiles.gridEnergy.label,"import","forecast",u!==null?He(u):L(n.items.charge_target.value!==null?i.tiles.gridEnergy.na:Tn(n.items.charge_target.status,n.items.charge_target.note,n)),i.tiles.gridEnergy.sub)),o?c.push({key:"weather",label:i.tiles.weather.label,accent:"house",kind:"forecast",kindLabel:be.forecast,figure:B(o.condition),sub:o.detail??""}):c.push(I("weather",i.tiles.weather.label,"house","forecast",L(r?"The forecast for tomorrow is not in the weather data.":l.weather?"The weather forecast has not arrived yet.":i.tiles.notSetUp),"")),c}function Nn(e){let t=X(e.items.charge_target,"grid_charge_kwh");return t!==null&&t>=0?t:null}function Tn(e,t,n){return e==="NO_ADVICE"?i.tiles.why.noAdvice:e==="BLOCKED"?i.tiles.why.blocked:e==="INSUFFICIENT_DATA"?i.tiles.why.insufficient:e==="WITHHELD"?i.tiles.why.withheld:n.numbersAllowed?t?`${t}.`:i.tiles.why.none:i.tiles.why.noFigures}var Pt=e=>`GBP ${e.toFixed(2)}`;function Rn(e,t,n,o,r){let a=n==="today"?i.cost.labelToday:i.cost.labelTomorrow,s=p=>({label:a,between:null,note:null,reason:p,kindWord:be.estimate}),l=t.entities,c=n==="today"?i.cost.noTariffToday:i.cost.noTariffTomorrow;if(o===null||!(o>=0))return s(i.cost.noEnergy);let d,u;if(r==="next"){if(!l.tariff_ready)return s(i.cost.notSetUpTomorrow);if(ve(e,l.tariff_ready)!==!0){let g=l.today_cheap_rate?$(e,l.today_cheap_rate):null,h=l.today_peak_rate?$(e,l.today_peak_rate):null;return g===null||h===null||h<g?s(c):g<0?s(i.cost.negative):{label:a,between:f(i.cost.between,{a:Pt(o*g/100),b:Pt(o*h/100)}),note:i.cost.noteTodayRates,reason:null,kindWord:i.cost.estimateToday}}if(d=l.next_day_min_rate?$(e,l.next_day_min_rate):null,u=l.next_day_max_rate?$(e,l.next_day_max_rate):null,d===null||u===null||u<d)return s(i.cost.noTariffTomorrowRead)}else d=l.today_cheap_rate?$(e,l.today_cheap_rate):null,u=l.today_peak_rate?$(e,l.today_peak_rate):null;return d===null||u===null||u<d?s(c):d<0?s(i.cost.negative):{label:a,between:f(i.cost.between,{a:Pt(o*d/100),b:Pt(o*u/100)}),note:i.cost.note,reason:null,kindWord:be.estimate}}var m=e=>({tier:1,words:e}),F=(e,t)=>({tier:2,words:e,topic:t}),se=e=>({tier:3,words:e}),Cn=Object.freeze({TARGET:m("The advised level covers the planned use plus a margin above your reserve."),SHORTFALL:m("Even a full charge may not cover the period, so some import is likely."),CHARGE_WINDOW_LIMIT:m("The charging window is too short to reach the full advised level."),CONSERVATIVE_DEMAND_DEFAULT:m("Overnight use is still a cautious default, not learned from your nights."),RETAIN_BATTERY:m("There is not enough history of your use yet, so the advice is to keep the battery well charged."),PV_CREDIT_IGNORED:m("Tomorrow's solar is not counted on to cover the night."),SOC_NOT_FRESH:m("The battery level is not fresh, so the grid energy needed is not stated."),WINDOW_NOT_OPEN:m("The charging window has not opened yet, so the grid energy needed is not stated yet."),CHANGED:m("The advice has changed since last time."),WINDOW_OVER:m("The charging window has already ended."),INVALID_DESIRED_MORNING_SOC:m("The morning level you want is not a valid percentage."),WRONG_DEMAND_KIND:se("The overnight use figure came in a form the plan cannot use."),OVERNIGHT_LEARNED:m("Overnight use is learned from your recent nights."),PRIOR_BLENDED:m("Overnight use blends a standard pattern with your few recorded nights."),INSUFFICIENT_HISTORY:m("There is not enough history of your nights yet."),CONSERVATIVE_DEFAULT:m("Overnight use is a cautious default until enough nights are learned."),REGIME_UNKNOWN:m("A change in your routine cannot be judged yet."),REGIME_INSUFFICIENT_RECENT:m("The last nights have too little data, so the older pattern is used."),REGIME_LOW_RECENT:m("The last nights used far less than usual, so a return to normal use is planned for."),REGIME_HIGH_RECENT:m("The last nights used far more than usual, so the plan allows for that while it lasts."),STALE_HISTORY:m("No recent clean night was recorded, so older nights are used."),OUTLIERS_CLIPPED:F("A few unusual nights were limited so that one odd night cannot move the plan far.","unusual nights"),NIGHTS_EXCLUDED:F("Some nights are left out of the learning.","excluded nights"),DUPLICATE_NIGHTS_IGNORED:F("Some nights were recorded twice and are ignored.","duplicate nights"),INVALID_VALUES_IGNORED:F("Some night totals were not valid and are ignored.","invalid night totals"),TECHNICAL_MIN_OVERRIDES_USER_RESERVE:m("The battery and inverter need a higher minimum than your reserve, so that is used."),HA_RESERVE_RAISES_USER_RESERVE:m("A higher reserve from your settings is used for this plan."),PREF_RESERVE_RAISE:m("Your reserve raise preference is higher than your reserve, so it is used."),PREF_RESERVE_RAISE_UNKNOWN:m("The reserve raise preference cannot be read."),HA_RESERVE_HELPER_RAISE_ONLY:F("A reserve setting can only raise the advice, never lower it.","the reserve setting"),HA_RESERVE_HELPER_IGNORED:F("A reserve setting was ignored because it is old or not a percentage.","the reserve setting"),NO_DUMP_RANGE:m("A Dump to Grid would need a stop level above what the feature allows, so none is advised."),NO_HEADROOM:m("The battery is at or below the level it must keep, so there is nothing to export."),POWER_NOT_CHECKED:F("The export amount was not checked against the power limits.","the export limits"),STOP_LEVEL:m("A stop level keeps your reserve, a margin and the energy planned until the next refill."),EXPORT_LIMITS_UNKNOWN:m("The export limits are not known, so no export amount is advised."),CANNOT_COVER:m("The battery may not cover the house for the whole event, so some import is expected."),COVER:m("The battery can carry the house through the event and still keep energy for after it."),EXPORT:m("Some energy could also be exported without going below the minimum."),NO_EXPORT:m("The energy available to export is below the amount worth advising."),NO_EVENT_AHEAD:m("There is no Saving Session ahead."),NO_REFILL_AHEAD:m("The time of the next refill is not usable, so no Dump to Grid advice is given."),EVENT_AFTER_REFILL_NOT_MODELLED:m("The event comes after a charge window, which this advice does not plan for yet."),EVENT_SOC_OUT_OF_RANGE:F("The battery level planned for the event is not possible, so the plan is withheld.","the event plan"),EVENT_START_FROM_PLANNED_WINDOW_END:F("The event plan starts from the planned end of the charge.","the event plan"),EVENT_START_HELD_AT_RESERVE:F("The event plan starts from your reserve.","the event plan"),NO_SOC:m("There is no battery level reading, so no recommendation is possible."),STALE_SOC:m("The battery level reading is old, so export advice is withheld."),NO_WINDOW:m("No cheap charging window is known ahead."),PRE_WINDOW_FLOOR:m("The battery is predicted to fall below your reserve before the cheap window opens."),PRE_WINDOW_RISK:m("On a cautious path the battery could reach your reserve before the cheap window opens."),FLOOR_ETA:m("Without grid charging the battery would reach your reserve before the horizon."),EXPORT_WITHHELD:m("No export advice is given because an input is missing or out of date."),SESSION:m("A Saving Session is checked against what the battery can cover."),LOAD_BASELINE_GUARD:m("Recent use is below the longer baseline, so the plan keeps the longer baseline to stay cautious."),PV_FORECAST_REJECTED:m("A solar forecast was rejected as not plausible, so it is not used."),PRECHARGE_NEEDED:m("The battery is predicted to reach your reserve before the charge window opens."),PRECHARGE_TIME_UNKNOWN:F("A top-up before the window may be needed, but its time cannot be worked out.","the plan before the window"),PRECHARGE_NOT_ASSESSED:se("A top-up before the window was not assessed."),PLAN_NO_TARGET:m("The plan has no charge target yet."),PLAN_BELOW_RESERVE_MARGIN:m("The window cannot reach your reserve plus a margin, so no plan is shown."),PLAN_NOT_OK:F("The morning level is not predicted because the plan is not ready.","the plan"),CHARGE_TARGET_NOT_OK:F("The morning level is not predicted because the charge target is not ready.","the charge target"),TARGET_ABOVE_HEADROOM_CEILING:F("The charge target is above the cautious solar headroom level; the target still applies.","the solar headroom"),RESERVE_RUNOUT_AHEAD:m("Without grid charging the battery would reach your reserve before the horizon."),MORNING_SOC_AT_RESERVE:m("On a cautious path the battery reaches your reserve before the morning, so the grid carries the house below it."),MORNING_SOC_ASSUMES_CHARGE:F("The morning level assumes the planned charge happens.","the morning level"),MORNING_SOC_FROM_CHARGE_TARGET:F("The morning level is worked out from the advised charge target.","the morning level"),CYCLING_COST_NOT_STATED:se("The battery wear cost is not stated."),CHARGE_WINDOW_FROM_TARIFF:F("The charging window was checked against the verified tariff.","the charging window"),CHARGE_WINDOW_FROM_TOU_TABLE:F("The charging window comes from the inverter's schedule.","the charging window"),CHARGE_WINDOW_FROM_SOURCE:F("The cheap window comes from the charge window the plan judged.","the charging window"),CHARGE_WINDOW_TOU_INSIDE_TARIFF:F("The charging window lies inside the tariff's cheap band.","the charging window"),CHARGE_WINDOW_TOU_UNCHECKED:m("The tariff's rates do not cover the charging window, so it cannot be checked."),CHARGE_WINDOW_SOURCES_DISAGREE:m("The charging window is priced above the tariff's cheap band, so no window is assumed."),CHARGE_WINDOW_TARIFF_NOT_VERIFIED:F("The tariff is not verified, so it does not check the charging window.","the charging window"),CHARGE_WINDOW_UNKNOWN:m("No charging window is known: the inverter's schedule cannot be read or has none."),CHARGE_WINDOW_NOT_PRICED:se("The charging window is not priced."),CHARGE_WINDOW_CROSSES_MIDNIGHT:m("The charging window runs past midnight, which the advice cannot use yet."),CHARGE_WINDOW_NOT_REPRESENTABLE:m("The charging window cannot be used by the advice (it covers the whole day or never occurs)."),GRID_CHARGE_CURRENT_LIMIT_NOT_MODELLED:F("The charge current limit is not part of the model.","the charge current limit"),GRID_CHARGE_LIMIT_UNKNOWN:m("The grid charge limit cannot be read, so no advice is shown."),TOU_CLAIM_CONFIGURED:se("The inverter's schedule has a grid charging slot."),TOU_CLAIM_NOT_EXPECTED:se("The inverter's schedule does not expect grid charging in the window."),TOU_CLAIM_UNCERTAIN:se("The advice cannot promise that the inverter will charge from the grid."),STARTING:m("ECCO Intelligence is starting. The first result normally follows within a few minutes."),STALE:m("The last result is older than its validity."),PAUSED:m("ECCO Intelligence is paused."),SELF_TEST_FAILED:m("ECCO Intelligence failed its start-up self-test."),INPUT_EXPIRING:m("An input to the advice runs out before the next refresh, so the advice is withheld for now."),INPUTS_NOT_VERIFIED:m("The data checks did not pass, so this advice is withheld."),DATA_QUALITY_BLOCKED:m("Data quality is blocked, so no advice is shown."),PLANNING_INPUTS_MISSING:m("An input the plan rests on is not available."),CYCLE_INTERNAL_ERROR:m("ECCO Intelligence met an internal error and withheld its advice."),QUALITY_INTERNAL_ERROR:m("A data check met an internal error, so advice is withheld."),PAUSE_CONTROL_MISSING:m("ECCO Intelligence cannot see its pause switch."),PAUSE_CONTROL_INVALID:m("ECCO Intelligence cannot read its pause switch."),PUBLISHED_TEXT_REDACTED:se("A detail of a finding is not shown in published text."),NOT_VERIFIED:F("The tariff is not verified.","the tariff rates"),TZ_INVALID:m("The site time zone cannot be used, so no advice is shown."),SITE_DECISIONS_INVALID:m("A recorded site decision is not valid, so no advice is shown until it is corrected."),BASE_CONFIG_MISSING:m("There is no usable site configuration yet."),SITE_CONFIG_NOT_DECIDED:m("The battery configuration is not fully decided yet."),SITECONFIG_INVALID:m("The decided site values do not make a valid configuration."),DEMAND_NOT_AVAILABLE:m("Overnight use is not available yet, so no charge target is advised."),DEMAND_UNKNOWN:m("Tomorrow's use is missing or not a valid number."),DEMAND_INSUFFICIENT:m("The use figures rest on too little history."),INVALID_INPUT:m("An input to the advice is not valid."),INVALID_EVENT:m("The Saving Session times are not valid."),INVALID_WINDOW:m("The charging window times are not valid."),CHARGE_WINDOW:m("The cheap charging window is open or its state is unknown, so no Dump to Grid is advised."),SAVING_SESSION:m("A Saving Session is running or starts within three hours, so no Dump to Grid is advised."),OVERNIGHT_PERIOD_INVALID:m("The period between one charging window and the next cannot be measured, so overnight use is withheld."),DECISIONS_MISSING:m("The site decisions are missing, so no history is used for learning."),NOW_INVALID:m("The time of this cycle is not valid, so no history is used."),INVALID_SESSION:m("The Saving Session times are not valid."),INVERTER_STATUS:m("The inverter is not reporting a healthy state, so export advice is withheld."),INVERTER_NOT_HEALTHY:m("The inverter is not reporting a healthy state, so export advice is withheld."),INVERTER_CLOCK_OFFSET:m("The inverter clock is out of step, so advice that depends on the window is withheld."),LOAD_HISTORY_INSUFFICIENT:m("There is not enough history of the house's use to forecast it."),PV_FORECAST_INSUFFICIENT:m("There is not enough solar history to rate tomorrow's forecast."),PV_FORECAST_IMPLAUSIBLE:m("Tomorrow's solar forecast is not plausible, so it is not used."),PV_NO_OUTPUT_VS_FORECAST:m("The solar panels made almost nothing on recent days although the forecast said they would, so the forecast is not rated."),PLANNING_FLOOR_ADVICE_HONOURS:se("The advice honours the planning floor."),PLANNING_FLOOR_DISPLAY_ONLY:se("The planning floor is shown but not applied to this advice."),VALUE_PROJECTED:se("A savings range was projected against the baselines.")}),Dr=[["HISTORY_","your usage history"],["TARIFF_","the tariff rates"],["VALUE_","the price estimate"],["TOU_","the inverter's schedule"],["CHARGE_WINDOW_","the charging window"],["DST_","the clock change"],["DECISION_","site settings"],["EFFICIENCY_","site settings"],["CAPACITY_","the battery capacity"],["SITE_","site settings"],["ACCEPT_","site settings"],["PHYSICAL_","site settings"],["PLANNING_FLOOR_","site settings"],["FEATURE_STOP_","site settings"],["CALLER_","site settings"],["BASELINE_","a comparison baseline"],["RESERVE_HELPER_","the reserve setting"],["HA_RESERVE_","the reserve setting"],["PREF_RESERVE_","the reserve setting"],["FRESHNESS_OVERRIDE_","freshness settings"],["CONFIG_LIVENESS_","live readings"],["LIVENESS_","live readings"],["SNAPSHOT_","live readings"],["READING_","live readings"],["INPUT_","live readings"],["LIVE_INPUTS_","live readings"],["ONLINE_FLAG_","live readings"],["TELEMETRY_","live readings"],["SUPERVISION_","live readings"],["SOC_","live readings"],["BATTERY_SIGN_","live readings"],["CT_SIGN_","live readings"],["HOUSE_POWER_","live readings"],["POWER_BALANCE_","live readings"],["POWER_LOSS_","live readings"],["LOAD_FALSE_","live readings"],["PROTECTION_LEVEL_","live readings"],["PV_","the solar forecast"],["SOLCAST_","the solar forecast"],["EVENT_","the event plan"]],Ds=[[/^DECISION_D[1-9]_OPEN$/,m("A site decision has not been recorded yet, so battery advice is withheld.")],[/^DECISION_D[1-9]_INVALID$/,m("A recorded site decision is not valid, so no advice is shown until it is corrected.")],[/^(?:STALE|UNKNOWN)_[A-Z0-9_]+$/,F("An input to the advice is out of date or cannot be read.","live readings")]],$s="ECCO Intelligence gave a reason this card does not know ({code}).",Ls="ECCO Intelligence gave a condition this card does not know ({code}).",$r=/^[A-Z][A-Z0-9_]{1,63}$/,Ws=(e,t)=>Object.prototype.hasOwnProperty.call(e,t);function Lr(e){return typeof e=="string"&&$r.test(e)?e:"unreadable code"}function Wr(e){if(typeof e!="string"||!$r.test(e))return null;if(Ws(Cn,e))return{words:Cn[e],source:"exact"};for(let[t,n]of Ds)if(t.test(e))return{words:n,source:"pattern"};for(let[t,n]of Dr)if(e.startsWith(t))return{words:{tier:2,words:`A check on ${n} raised a note.`,topic:n},source:"family"};return null}function Fr(e){let t=Wr(e);return t?{...t.words,known:!0}:{tier:1,words:$s.replace("{code}",Lr(e)),known:!1}}function Gr(e){let t=Wr(e);if(!t)return{text:Ls.replace("{code}",Lr(e)).replace(/\.$/,""),known:!1};let n=t.source==="family"&&t.words.topic?`a check on ${t.words.topic} did not pass`:t.words.words.replace(/\.$/,"");return{text:n.charAt(0).toLowerCase()+n.slice(1),known:!0}}var On=Object.freeze({DEMAND:"tomorrow's use",RESERVE:"your reserve",DESIRED_MORNING_SOC:"the morning level you want",MAX_SOC:"the highest allowed level",CHARGE_WINDOW:"the window length",NO_DEMAND_EVIDENCE:"no history of your use yet"});function Ur(e){return typeof e=="string"&&Object.prototype.hasOwnProperty.call(On,e)?On[e]:null}var pu=Object.freeze(Object.keys(On)),hu=Object.freeze(Object.keys(Cn)),fu=Object.freeze(Dr.map(e=>e[0]));function Hr(...e){for(let t of e)if(t.length>0&&t[0])return Gr(t[0].code).text;return null}function zr(e){if(e.pause==="on")return{state:"paused"};if(e.kind==="not_publishing")return{state:"blocked",variant:"not_publishing",condition:null};if(e.kind==="not_recognised")return{state:"blocked",variant:"not_recognised",condition:null};if(e.kind==="null")switch(e.status){case"PAUSED":return{state:"paused"};case"STALE":return{state:"stale",why:"stale",lastMs:e.lastGoodMs};case"SELF_TEST_FAILED":return{state:"blocked",variant:"failed",condition:null};default:return{state:"nodata",variant:"starting"}}if(e.withheld==="expired")return{state:"stale",why:"expired",lastMs:e.generatedMs};if(e.withheld==="clock_ahead")return{state:"stale",why:"clock_ahead",lastMs:e.generatedMs};if(e.withheld==="watchdog_off")return{state:"stale",why:"watchdog_off",lastMs:e.generatedMs};let t=e.items.charge_target;switch(e.status){case"BLOCKED":return{state:"blocked",variant:"blocked",condition:Hr(e.blockers,t.blockers)};case"INSUFFICIENT_DATA":return{state:"nodata",variant:"nodata"};case"NO_ADVICE":return{state:"idle"};case"OK":return t.value!==null?{state:"planned",targetPct:t.value}:t.status==="NO_ADVICE"?{state:"idle"}:t.status==="BLOCKED"?{state:"blocked",variant:"blocked",condition:Hr(t.blockers,e.blockers)}:t.status==="INSUFFICIENT_DATA"?{state:"nodata",variant:"nodata"}:{state:"nodata",variant:"updating"};default:return{state:"nodata",variant:"nodata"}}}function In(e,t,n){switch(e.state){case"paused":return{headline:i.state.paused.headline,detail:[i.state.paused.detail]};case"stale":{let o=e.lastMs!==null?t(e.lastMs):null,r=[i.state.stale.detail];return e.why==="clock_ahead"&&r.unshift(i.state.stale.clockAhead),e.why==="watchdog_off"&&r.unshift(i.state.stale.watchdog),{headline:o?f(i.state.stale.headline,{time:o}):i.state.stale.headlineNoTime,detail:r}}case"blocked":return{headline:e.variant==="failed"?i.state.blocked.failed:e.variant==="not_publishing"?i.state.blocked.notPublishing:e.variant==="not_recognised"?i.state.blocked.notRecognised:e.condition?f(i.state.blocked.headline,{condition:e.condition}):i.state.blocked.headlineNoCondition,detail:[i.state.blocked.detail]};case"nodata":return e.variant==="starting"?{headline:i.state.nodata.headline,detail:[i.state.nodata.starting,i.state.nodata.startingDetail]}:e.variant==="updating"?{headline:i.state.nodata.headline,detail:[i.state.nodata.updating,i.state.nodata.detail]}:{headline:i.state.nodata.headline,detail:[i.state.nodata.detail]};case"idle":return{headline:f(i.state.idle.headline,{day:n}),detail:[i.state.idle.detail]};default:return null}}function Kr(e){return e.on.length>1?"several":e.on.length===1?e.on[0]:e.notSetUp||e.unreadable.length>0?"unknown":"none"}function Pn(e){return e==="gentle"?i.state.running.gentle:e==="free_power"?i.state.running.free_power:e==="dump"?i.state.running.dump:e==="several"?i.state.running.several:e==="none"?i.state.running.none:i.state.running.unknown}function Vr(e,t,n,o,r=!0){let a=t.entities,s=a.gentle_target?$(e,a.gentle_target):null,l=a.gentle_target_basis?Y(e,a.gentle_target_basis):null,c=o.readable?o.windows.find(h=>h.targetPct!==null)?.targetPct??null:null,d=s!==null&&s>=0&&s<=100?s:null,u=Math.round(n),p=h=>h===null?null:Math.round(h)!==u,g=h=>f(i.state.planned.ifGentleRuns,{advice:u,target:Math.round(h)});return l==="CONFIGURED"&&d!==null?d===n||Math.round(d)===u?{line:f(i.state.planned.agree,{advice:u,target:Math.round(d)}),differs:!1}:{line:r?f(i.state.planned.usesYours,{advice:u,target:Math.round(d)}):g(d),differs:!0}:l==="INTENT_ACCEPTED"&&d!==null?{line:r?f(i.state.planned.usesAdvice,{advice:u,used:Math.round(d)}):g(d),differs:p(d)}:l==="INTENT_CLAMPED"&&d!==null?{line:r?f(i.state.planned.usesClamped,{advice:u,used:Math.round(d)}):g(d),differs:p(d)}:l==="INTENT_INVALID_FALLBACK"&&d!==null?{line:r?f(i.state.planned.usesYoursFallback,{advice:u,target:Math.round(d)}):g(d),differs:p(d)}:d===null&&c!==null?{line:f(i.state.planned.scheduleOnly,{advice:u,target:Math.round(c)}),differs:p(c)}:d!==null?{line:f(i.state.planned.unsure,{advice:u,target:Math.round(d)}),differs:p(d)}:{line:f(i.state.planned.noTarget,{advice:u}),differs:null}}function jr(e,t,n=!1){let o=[];return e!==null&&o.push(f(i.state.planned.partImport,{x:e.toFixed(1)})),t!==null&&o.push(f(n?i.state.planned.partSolarUncorrected:i.state.planned.partSolar,{x:t.toFixed(1)})),o.length?f(i.state.planned.expected,{parts:o.join(", ")}):null}function Dn(e,t,n,o){if(!t)return null;let r=e[t];if(!r||typeof r.state!="string")return null;let a=sr(r,o);if(a.size===0)return null;let s=[];for(let l of _n(n,o)){let c=a.get(vn(l,o));if(!c||!Number.isFinite(c.estimate)||c.estimate<0)continue;let d=_e(l,o);s.push({minute:d.hour*60+d.minute,kwh:c.estimate})}return s.length===0?null:{points:s,peakKwh:Math.max(...s.map(l=>l.kwh)),totalKwh:s.reduce((l,c)=>l+c.kwh,0)}}var Fs=[{from:/\bGrid ticks of the TOU slots\b/gi,to:"Grid tick of each time slot"},{from:/\b(?:the\s+)?lease is (?:active|open)\b/gi,to:"a charge session is open"},{from:/\blease ends\b/gi,to:"the charge ends"},{from:/\bregister 230\b/gi,to:"charge current"},{from:/\bdurable records?\b/gi,to:"saved inverter settings"},{from:/\bsnapshots?\b/gi,to:"saved inverter settings"},{from:/\bimport ceiling\b/gi,to:"house import limit"},{from:/\brecovery latch\b/gi,to:"recovery waiting to be cleared"},{from:/\bdead-?man\b/gi,to:"5-minute safety timer"},{from:/\bSHADOW\b/g,to:"advice only"}],Gs=e=>e&&e.charAt(0).toUpperCase()+e.slice(1);function st(e){let t=String(e);for(let n of Fs)t=t.replace(n.from,(o,r,a)=>r===0||/[.!?:]\s*$/.test(a.slice(0,r))?Gs(n.to):n.to);return t.replace(/(\d)[ \t]?%/g,"$1 %")}var Q=(...e)=>e.join(""),Us=[Q("Partial protection"," only"),Q("can still"," be pressed"),Q("firmware gate (a"," flash"),Q("Fallback"," V1"),Q("in ","V1"),Q("Known","-Good"),Q("OPEN THE SAFETY"," TAB"),Q("Observe"," only"),Q("Backup"," reserve"),Q("failback"," shadow"),Q("Stage"," A")];function Hs(e){let t=String(e),n=t.toLowerCase(),o=[];for(let r of Us)(r===Q("Backup"," reserve")||r===Q("failback"," shadow")?n.includes(r.toLowerCase()):t.includes(r))&&o.push(r);return o}var zs=["registers?","modbus","leases?","snapshots?","transactions?","watchdog","soc","pv","ct","f4","dead-?man","failback","v1","known-good","fallback","tou","write-enable","profile v2"],Ks=["SHADOW","END","Force","Accept"],Vs="sensor|binary_sensor|button|switch|input_boolean|input_number|input_select|input_text|input_datetime|input_button|script|automation|number|select|text|datetime|light|climate|weather|sun|person|update|event|time|date|counter|timer|scene|media_player|calendar|fan|cover|lock|siren|vacuum|water_heater",js=new RegExp(`\\b(?:${Vs})\\.[a-z0-9_]{3,}\\b`,"g"),Bs=new RegExp(`\\b(?:${zs.join("|")})\\b`,"gi"),Ys=new RegExp(`\\b(?:${Ks.join("|")})\\b`,"g"),qs=/\b(?:press|tap|click|hit|use|try|choose|select|run)\s+(?:END|Force|Accept|Start)\b|(?<!\b(?:not|never|cannot|can't|no room to|room to|nothing to)\s)\b(?:raise|increase|turn up)\s+(?:the\s+)?(?:current|limit|import limit|reserve)\b/gi;function it(e,t,n,o){n.lastIndex=0;for(let r of o.matchAll(n))e.push({rule:t,match:r[0]})}function ct(e){let t=String(e),n=[];Xo(t)||n.push({rule:"not-ascii",match:t.replace(/[\x20-\x7e]/g,"")}),t.length>200&&n.push({rule:"too-long",match:`${t.length} characters`}),t.includes("!")&&n.push({rule:"exclamation",match:"!"}),it(n,"percent-spacing",/\d%/g,t),it(n,"forbidden-word",Bs,t),it(n,"forbidden-word",Ys,t),it(n,"entity-id",js,t),t.includes("ecco_")&&n.push({rule:"ecco-substring",match:"ecco_"});for(let o of Hs(t))n.push({rule:"outdated-phrase",match:o});return it(n,"advises-action",qs,t),n}var Br=4;function Yr(e){return typeof e.confidence=="string"&&e.confidence.trim().toLowerCase()==="low"||e.intelligenceOk===!1||e.adviceDiffers===!0}var Xs={charge_target:"charge target",overnight_demand:"overnight use",pv_tomorrow:"solar tomorrow",predicted_morning_soc:"morning level",export_event:"export event",dump_to_grid:"Dump to Grid"};function Zs(e){let t=new Set,n=[],o=(r,a)=>{for(let s of r)t.has(s)||(t.add(s),n.push({code:s,from:a}))};for(let r of["charge_target","overnight_demand","pv_tomorrow","predicted_morning_soc"])o(e.items[r].reasons,Xs[r]??r);return o(e.reasons,"status"),n}var ze=e=>e.toFixed(1);function qr(e){let{intel:t}=e,n=t.items.charge_target,o=[],r=[],a=[],s=Ur(n.advice?n.advice.binding_constraint:null);s&&o.push({text:f(i.why.binding,{what:s}),rank:0});let l=X(n,"demand_planning_kwh"),c=X(n,"pv_credit_used_kwh"),d=X(n,"net_need_kwh");l!==null&&d!==null&&o.push({text:c!==null&&c>0?f(i.why.need,{use:ze(l),pv:ze(c),need:ze(d)}):f(i.why.needNoSolar,{use:ze(l),need:ze(d)}),rank:1});let u=l!==null&&d!==null;for(let{code:b,from:x}of Zs(t)){let _=Fr(b);if(a.push({code:b,words:_.words,tier:_.tier,known:_.known,from:x}),!_.known)o.push({text:_.words,rank:2});else if(_.tier===1){if(b==="TARGET"&&(s||u))continue;o.push({text:_.words,rank:2})}else _.tier===2&&_.topic&&!r.includes(_.topic)&&r.push(_.topic)}let p=t.items.pv_tomorrow;p.value!==null&&c!==null&&o.push({text:f(i.why.solar,{x:ze(p.value),use:c>0?i.why.solarCounted:i.why.solarNotCounted}),rank:3});let g=X(n,"effective_reserve_pct");g!==null&&o.push({text:f(i.why.reserve,{x:Math.round(g)}),rank:4}),r.length>0&&o.push({text:f(i.why.background,{topics:r.join(", ")}),rank:5}),o.sort((b,x)=>b.rank-x.rank);let h=o.slice(0,Br).map(b=>b.text),w=o.length-h.length;return{summary:i.why.advice,open:e.open,clauses:h.length>0?h:[t.numbersAllowed?i.why.none:i.why.unreadable],moreNote:w>0?i.why.more:null,statement:i.why.statement,neverProposes:i.why.neverProposes,assumptions:i.why.assumptions,codes:a}}function $n(e){if(e===null)return null;let t=ae(st(e),190);return t.length>0&&ct(t).length===0?t:null}function Xr(e){let t=[];if(e.gentleRunning){let o=$n(e.gentleSentence);t.push(o?f(i.why.todayAuto,{sentence:o}):i.why.todayRunning)}for(let o of e.overrides)t.push(f(i.why.todayOverride,{label:o.label,until:e.fmtUntil(o)}));if(e.tariffBand){let o=ae(e.tariffBand,24).toLowerCase();e.ratePence!==null&&e.ratePence>=0?t.push(f(i.why.todayTariff,{band:o,rate:er(e.ratePence).n})):t.push(f(i.why.todayTariffBand,{band:o}))}e.outlookMin!==null&&e.outlookMin>=0&&t.push(f(i.why.todayOutlook,{time:Rt(e.outlookMin).text}));let n=t.slice(0,Br);return{summary:e.gentleRunning?i.why.current:i.why.today,open:e.open,clauses:n.length>0?n:[i.why.todayNone],moreNote:t.length>n.length?i.why.more:null,statement:i.why.statement,neverProposes:null,assumptions:null,codes:[]}}function ea(e){let t=i.solarTrust,n=e.cfg.entities,o=[],r=e.todayTiles.find(c=>c.key==="solar");if(r&&o.push({...r,label:t.todaySoFar}),!n.solar_today)o.push(I("forecast-today",t.todayForecast,"solar","forecast",L(t.todayForecastNotSetUp),""));else{let c=$(e.states,n.solar_today);o.push(c!==null&&c>=0?I("forecast-today",t.todayForecast,"solar","forecast",B(c.toFixed(1),"kWh"),t.todayForecastSub):I("forecast-today",t.todayForecast,"solar","forecast",L(t.todayForecastNone),""))}let a=e.tomorrowTiles.find(c=>c.key==="solar");if(a&&o.push({...a,label:`${t.tomorrow}: ${a.label}`}),!n.solar_accuracy)o.push(I("accuracy",t.accuracy,"solar",null,L(t.accuracyNone),""));else{let c=$(e.states,n.solar_accuracy);o.push(c!==null&&c>=0&&c<=100?I("accuracy",t.accuracy,"solar","reported",B(String(Math.round(c)),"%"),t.accuracySub):I("accuracy",t.accuracy,"solar",null,L(t.accuracyUnreadable),""))}if(n.solar_dampening){let c=$(e.states,n.solar_dampening);o.push(c!==null&&c>=0&&c<=1?I("dampening",t.dampening,"solar","reported",B(String(Math.round(c*100)),"%"),t.dampeningSub):I("dampening",t.dampening,"solar",null,L(t.dampeningUnreadable),""))}let s=e.solar,l=t.headlineNone;return s&&s.kind==="corrected"&&s.kwh!==null?l=f(t.headlineCorrected,{x:s.kwh.toFixed(1)}):s&&s.kind==="uncorrected"&&s.kwh!==null&&(l=f(t.headlineUncorrected,{x:s.kwh.toFixed(1)})),{eyebrow:f(t.eyebrow,{date:q(e.todayKey)}),headline:l,tiles:o,facts:[{label:t.confidence,value:e.confidenceWord},{label:t.intelligence,value:e.status.intelligence},{label:t.quality,value:e.status.quality},{label:"",value:e.status.updated}].filter(c=>c.value!=="")}}var Qs=new Set(["ALREADY_ACTIVE","SKIP_TONIGHT","OVERRIDE_ACTIVE","OVERRIDE_UNREADABLE"]),Wn=new Set(["INTERRUPTED","START_FAILED","UNKNOWN"]),Js=new Set(["START_FAILED","UNKNOWN"]),ec={INTERRUPTED:"Home Assistant stopped while the start was being checked or requested. Look at the Gentle status.",START_FAILED:"The start did not complete, and ECCO cannot say that nothing changed. Look at the inverter display and the Gentle status.",UNKNOWN:"The answer to the request could not be read. Look at the inverter display and the Gentle status.",WINDOW_UNAVAILABLE:"The charging window could not be worked out.",MISSED:"The start time passed before Home Assistant had started.",CLOCK_CHANGE:"The window spans a clock change.",AUTOMATION_DISABLED:"Gentle automation was switched off.",RECOVERY_LATCH:"A recovery was waiting to be cleared, or its state could not be read.",TIME_NOT_TRUSTED:"The clock was not trusted yet.",NOT_READY:"Gentle was not ready.",SKIP_TONIGHT:"You had chosen to skip tonight.",OVERRIDE_ACTIVE:"One of your overrides was on.",OVERRIDE_UNREADABLE:"The override records could not be read.",ALREADY_ACTIVE:"A charge session was already open.",TARGET_INVALID:"The charge target was not a usable number.",START_SCRIPT_UNAVAILABLE:"The start routine was not available."};function tc(e){return e.replace(/\s*\([^()]*\b(?:[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|[A-Z]{4,})\b[^()]*\)/g,"").replace(/\s*\([^()]*$/,"").replace(/\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b/g,"").replace(/\s*\(\s*\)/g,"").replace(/\s+([,;.])/g,"$1").replace(/\s+/g," ").trim()}var nc=e=>e.replace(/\b([Tt])onight(?:'s)?(?= Gentle charge)/g,(t,n)=>`${n==="T"?"That":"that"} night's`);function Ln(e,t){let o=String(e).replace(/\s+/g," ").trim().replace(/[\s;:,.]+$/,"");if(o===""||t<2)return"";if(o.length+1<=t)return`${o}.`;let r=(l,c)=>{for(let d=Math.min(t-1,o.length-1);d>=c;d-=1)if(l.includes(o.charAt(d))&&o.charAt(d+1)===" ")return d;return-1},a=r(".",20);if(a<0&&(a=r(";:,",20)),a<0){for(let l=Math.min(t-1,o.length-1);l>=1;l-=1)if(o.charAt(l)===" "){a=l;break}}let s=a>0?o.slice(0,a):o.slice(0,t-1);for(;(s.match(/\(/g)??[]).length>(s.match(/\)/g)??[]).length;){let l=s.lastIndexOf("(");if(s=l>0?s.slice(0,l):"",s==="")break}return s=s.replace(/[\s;:,.]+$/,""),s===""?"":`${s}.`}var Zr=e=>e===""?e:e.charAt(0).toUpperCase()+e.slice(1),Qr=e=>200-(e.length-5),oc=/^(?:FINISHED|ENDED(?: EARLY| NOT SEEN)?)\b/;function rc(e){let t=ae(e,250),n=t.toUpperCase(),o=/^(?:SKIPPED BY DESIGN|SKIPPED|FIX INPUT|BLOCKED)\s+([A-Z0-9_]+)/.exec(n),r=n.startsWith("GAVE UP"),a=n.startsWith("WAITING"),s=[];if(r||a)for(let x of n.matchAll(/\(([A-Z][A-Z0-9_]*)\)/g))x[1]&&s.push(x[1]);let l=s.find(x=>Wn.has(x))??s[0]??null,c=o&&o[1]?o[1]:l,u=n.startsWith("SKIPPED BY DESIGN")||c!==null&&Qs.has(c),p=c!==null&&Wn.has(c)||r&&/\bNOT CONFIRMED\b/.test(n),g=()=>{let x=t.indexOf(" - ");return nc(tc(x>=0?t.slice(x+3):""))},h=x=>{let _=g(),k=st(_),y=c!==null?ec[c]:void 0,O=k!==_&&y!==void 0,z=Ln(k,x),E=z!==""&&!O&&!(c!==null&&Js.has(c))&&ct(z).length===0?z:y!==void 0?Ln(y,x):"";return Zr(E)},w=()=>{if(p){let _=h(Qr(i.morning.resultNotConfirmed));return{kind:"not_confirmed",line:_===""?i.morning.resultNotConfirmedNoWhy:f(i.morning.resultNotConfirmed,{why:_}),code:c,notBySchedule:!1,stage:null}}let x=h(Qr(i.morning.resultSkipped));return{kind:"not_started",line:x===""?i.morning.resultSkippedNoWhy:f(i.morning.resultSkipped,{why:x}),code:c,notBySchedule:u,stage:null}},b=x=>({kind:"pending",line:x==="checking"?i.morning.resultCheckingLate:x==="asked"?i.morning.resultAsked:i.morning.resultRetry,code:x==="retry"?c:null,notBySchedule:!1,stage:x});if(n.startsWith("STARTED"))return{kind:"started",line:i.morning.resultStarted,code:null,notBySchedule:!1,stage:null};if(oc.test(n)){let x=Ln(st(g()),200);return{kind:"ended",line:x!==""&&ct(x).length===0?Zr(x):i.morning.resultEndedNoText,code:null,notBySchedule:!1,stage:null}}return n.startsWith("ASKED")?b("checking"):n.startsWith("REQUESTING")?b("asked"):a?b("retry"):n.startsWith("SKIPPED")||n.startsWith("BLOCKED")||n.startsWith("FIX")||r?w():{kind:"other",line:f(i.morning.resultOther,{text:ae(t,160)}),code:null,notBySchedule:!1,stage:null}}function ac(e,t,n){if(e===null)return null;let o=e.trim();if(!/^\d{9,11}$/.test(o))return null;let r=Number(o)*1e3;if(!Number.isFinite(r))return null;let a=Ee(Le(t,n)),s=ye(r,n),l=ie(s.key,s.minute),c=a!==null&&l!==null&&l>=(a-1)*P+1080&&l<a*P+480&&r<=t,d=a!==null&&l!==null&&l>=a*P+480&&r<=t;return{clock:Fe(r,n),recent:c,later:d,ageMin:r<=t?Math.floor((t-r)/6e4):null}}var ic=75;function ta(e){let t=i.morning,n=e.cfg.entities,o=[],r=n.nightly_last_result?we(e.states,n.nightly_last_result):null,a=n.nightly_last_attempt?we(e.states,n.nightly_last_attempt):null,s=r&&r.status==="ok"?r.state:null,l=a&&a.status==="ok"?ac(a.state,e.nowMs,e.tz):null,c=s!==null&&s.trim()!==""?rc(s):null,d=l!==null&&l.recent,u=d&&c!==null&&c.kind==="pending"&&l!==null&&l.ageMin!==null&&l.ageMin<=ic,p=c!==null&&c.kind==="pending"&&c.stage==="retry"&&c.code!==null&&Wn.has(c.code),g=(k,y)=>k==="checking"?y?{headline:t.headlineChecking,line:t.resultChecking}:{headline:t.headlineCheckingLate,line:t.resultCheckingLate}:k==="retry"&&p?y?{headline:t.headlineRetryNotConfirmedNow,line:t.resultRetryNotConfirmedNow}:{headline:t.headlineRetryNotConfirmed,line:t.resultRetryNotConfirmed}:k==="retry"?y?{headline:t.headlineRetryNow,line:t.resultRetryNow}:{headline:t.headlineRetry,line:t.resultRetry}:y?{headline:t.headlineAskedNow,line:t.resultAskedNow}:{headline:t.headlineAsked,line:t.resultAsked},h=c!==null&&c.kind==="pending"?g(c.stage,u):null,w=k=>k!==null&&k.status!=="ok"&&k.status!=="empty",b={kind:"unknown",word:t.whoWords.unknown},x,_;!n.nightly_last_result||!n.nightly_last_attempt?(x=t.headlineNotSetUp,_=b):w(r)||w(a)||a!==null&&a.status==="ok"&&l===null?(x=t.headlineUnreadable,_=b):e.gentleRunning?(x=t.headlineRunning,_=c&&c.kind==="started"&&d?{kind:"ecco",word:t.whoWords.ecco}:b):c&&d&&c.kind==="started"?(x=t.headlineRan,_={kind:"ecco",word:t.whoWords.ecco}):c&&d&&c.kind==="ended"?(x=t.headlineEnded,_={kind:"ecco",word:t.whoWords.eccoCharge}):c&&d&&c.kind==="not_started"?(x=t.headlineNotStarted,_=c.notBySchedule?b:{kind:"inverter",word:t.whoWords.inverter}):c&&d&&c.kind==="not_confirmed"?(x=t.headlineNotConfirmed,_=b):c&&d&&h!==null?(x=h.headline,_=b):c&&d?(x=t.headlineUnreadable,_=b):l&&l.later?(x=t.headlineReplaced,_=b):(x=t.headlineNoRecord,_=b),l&&l.recent&&o.push(I("window",t.window,"gentle",null,B(l.clock),t.windowSub)),e.auto.ok&&e.auto.levelPct!==null&&e.auto.levelPct>=0&&e.auto.levelPct<=100?o.push(I("battery",t.batteryNow,"battery","measured",B(String(Math.round(e.auto.levelPct)),"%"),e.auto.targetPct!==null?`${t.batteryTarget} ${Math.round(e.auto.targetPct)} %.`:"")):o.push(I("battery",t.batteryNow,"battery","measured",L(e.auto.ok?i.tiles.notSetUp:e.auto.reason),""));for(let[k,y,O,z]of[["bought",t.bought,n.energy_grid_import_today,"import"],["charged",t.charged,n.energy_battery_charge_today,"battery"]]){if(!O){o.push(I(k,y,z,"measured",L(i.tiles.notSetUp),""));continue}let K=$(e.states,O);o.push(I(k,y,z,"measured",K!==null&&K>=0?B(K.toFixed(1),"kWh"):L(`${y} cannot be read right now.`),t.sinceMidnight))}return{eyebrow:f(t.eyebrow,{date:q(e.todayKey)}),headline:x,who:_,resultLine:c&&d?h!==null?h.line:c.line:null,tiles:o,note:t.sinceMidnightNote}}function sc(e){let t=i.road.gentle;if(e.src.running.unreadable.includes("gentle"))return{text:t.unknown,tone:"warn"};if(e.gentleRunning)return{text:t.running,tone:"ok"};let n=e.gentleStart;return n.who==="ecco"?{text:n.why==="attended"?t.attended:n.why==="attended_pending"?t.attendedPending:n.why==="pending"?t.pending:t.ecco,tone:"ok"}:n.who==="you"?{text:t.needsYou,tone:"warn"}:n.who==="inverter"?{text:t.inverter,tone:"neutral"}:{text:t.unknown,tone:"warn"}}function Jr(e,t){let n=i.road.session,o=t==="free_power"?e.src.free:e.src.dump;return e.src.running.unreadable.includes(t)||!o.readable?{text:n.unknown,tone:"warn"}:e.src.running.on.includes(t)?{text:n.running,tone:"ok"}:o.event?{text:n.armed,tone:"ok"}:{text:n.idle,tone:"neutral"}}function cc(e){let t=i.road.solar;switch(e.advice){case"planned":case"idle":return{text:`${t.ok} ${t.adviceOnly}`,tone:"ok"};case"paused":return{text:`${t.paused} ${t.adviceOnly}`,tone:"neutral"};case"stale":return{text:`${t.stale} ${t.adviceOnly}`,tone:"warn"};case"blocked":return{text:`${t.blocked} ${t.adviceOnly}`,tone:"warn"};case"nodata":return{text:`${t.nodata} ${t.adviceOnly}`,tone:"neutral"};default:return{text:t.unknown,tone:"warn"}}}function na(e){let t=i.road,n={gentle:sc(e),free_power:Jr(e,"free_power"),dump:Jr(e,"dump"),solar:cc(e)},o=ot.map(r=>({feature:r,name:t.feature[r],now:n[r].text,nowTone:n[r].tone,proof:e.cfg.road[r].proof,next:e.cfg.road[r].next}));return{eyebrow:t.eyebrow,intro:t.intro,rows:o,note:t.recordedNote}}function oa(e,t,n){let o=i.status.word,r,a="warn";e.kind==="not_publishing"?(r=o.notPublishing,a="alert"):e.kind==="not_recognised"?(r=o.notRecognised,a="alert"):t.state==="paused"?r=o.paused:t.state==="stale"?r=o.stale:e.kind==="null"?(r=e.status==="SELF_TEST_FAILED"?o.failed:o.starting,a=e.status==="SELF_TEST_FAILED"?"alert":"warn"):e.status==="OK"?(r=o.ok,a="ok"):e.status==="NO_ADVICE"?(r=o.okNothing,a="ok"):e.status==="BLOCKED"?r=o.blocked:r=o.noData;let s=e.kind==="live"?i.status.quality[e.dataQuality]??i.status.quality.UNKNOWN:i.status.quality.UNKNOWN,l=t.state==="stale",c=l&&t.state==="stale"&&t.lastMs!==null?t.lastMs:e.generatedMs,d=c===null?i.status.noResult:f(l?i.status.updatedStale:i.status.updated,{time:n(c)});return{intelligence:r,quality:s,updated:d,tone:a,stale:l}}var lc=e=>e?Se[e]:null;function ra(e){try{return dc(e)}catch{let t={status:null,generated:null,valid:null,withheld:"",pause:"unknown",watchdog:"unknown",integration:null,items:[],ids:[]};return{ready:!1,notice:i.notes.failed,nowMs:e.nowMs,tz:null,todayKey:null,tomorrowKey:null,advice:"blocked",intelOk:!1,status:{intelligence:i.status.word.notPublishing,quality:i.status.quality.UNKNOWN,updated:i.status.noResult,tone:"alert",stale:!1},today:null,tomorrow:null,panel:null,windows:null,running:null,nightlyAsk:null,geek:t}}}function dc(e){let{states:t,cfg:n,nowMs:o}=e,r=mr(t,o),a=zr(r),s=a.state==="planned"?r:br(r),l=a.state==="planned"||a.state==="idle",c=pc(s,n),d=typeof e.tz=="string"&&wn(e.tz)?e.tz:null,u=typeof o=="number"&&Number.isFinite(o)&&o>0,p={nowMs:o,tz:d,advice:a.state,intelOk:l,geek:c};if(!d||!u){let R=oa(s,a,()=>"--:--");return{...p,ready:!1,notice:d?i.notes.noClock:i.notes.noTimeZone,todayKey:null,tomorrowKey:null,status:R,today:null,tomorrow:null,panel:null,windows:null,running:null,nightlyAsk:null}}let g=R=>Fe(R,d),h=Le(o,d),w=dr(o,d),b=Ee(h),x=We(o,d),_=ie(h,x),k=n.entities,y=Er(t,n,s,o,d),O=Mr(t,k.gentle_auto_inputs),z=$n(k.gentle_status?Y(t,k.gentle_status):null),K={which:"today",key:h,dn:b,nowMs:o,nowAbs:_,nowMinute:x,tz:d},E={which:"tomorrow",key:w,dn:b+1,nowMs:o,nowAbs:_,nowMinute:x,tz:d},N=Kr(y.running),H=kn(y,K,Dn(t,k.solcast_today,h,d)),ne=En(y,K,{gentleSentence:z,gentleTargetPct:O.ok?O.targetPct:null,gridKwh:null}),G,ce,le;if(N==="gentle"||N==="free_power"||N==="dump"||N==="several"||N==="unknown")G="running",ce=Pn(N),le=[i.state.running.detail];else{let R=In(a,g,i.dayWord.today);if(a.state==="paused"||a.state==="stale"||a.state==="blocked"||a.state==="nodata")G=a.state,ce=R.headline,le=R.detail;else{let ee=Tr(ne);ee?(G="planned",ce=f(i.state.planned.today,{Day:i.day.today,what:ee.title,time:ee.time}),le=[ee.id.startsWith("win-open")&&Ot(y.gentleStart)?i.plan.who.detail[y.gentleStart.why]:i.state.planned.todayDetail]):a.state==="idle"?(G="idle",ce=R.headline,le=R.detail):(G="running",ce=Pn("none"),le=[i.state.running.detail])}}let M=O.ok?O:null,de=y.windows.readable?y.windows.windows:null,Ft=null;if(de){let R=null;for(let ee of de)for(let wt of[b-1,b,b+1]){let te=wt*1440+ee.startMin;te+ee.lengthMin>_&&(R===null||te<R)&&(R=te)}R!==null&&(Ft=Math.floor(R/1440)<=b?"today":"next")}let Sa=M&&M.kwhToAdd!==null&&M.efficiency!==null?M.kwhToAdd/M.efficiency:null,Aa=Ft===null?{label:i.cost.labelToday,between:null,note:null,reason:i.cost.noWindow,kindWord:be.estimate}:Rn(t,n,"today",M&&M.done===!0?0:Sa,Ft),Ta=k.battery_time_to_reserve?$(t,k.battery_time_to_reserve):null,Gt=k.tariff_band?Y(t,k.tariff_band):null,Ma=k.import_rate?$(t,k.import_rate):null,Na=R=>R.dayKey===h?D(R.minute):`${q(R.dayKey)} ${D(R.minute)}`,Ra=Xr({gentleRunning:N==="gentle",gentleSentence:k.gentle_status?Y(t,k.gentle_status):null,overrides:y.overrides.rows,tariffBand:Gt&&Gt!=="Unknown"?Gt:null,ratePence:Ma,outlookMin:Ta,open:!1,fmtUntil:Na}),Ca=N==="gentle"?"gentle":N==="free_power"?"free":N==="dump"?"dump":"accent",Oa=N==="free_power"?"free":N==="dump"?"dump":"gentle",Ut={text:i.pill.advice,tone:"info",live:!1},Ia=N==="gentle"||N==="free_power"||N==="dump"?[{text:i.pill.running,tone:Oa,live:!0},Ut]:[Ut],Vn={which:"today",key:h,dateLabel:q(h),eyebrow:`${i.day.today}, ${q(h)}`,state:G,activity:N,headline:ce,detail:le,pills:Ia,accent:Ca,confidence:at(),confidenceCaption:i.confidence.todayCaption,why:Ra,lanes:H,steps:ne,stepsFootnote:Sn(y),tiles:Or(t,n,O),cost:Aa,dock:{eyebrow:`${i.day.today}, ${q(h)}`,headline:ce,weatherLine:null,solarChip:null,confidenceWord:at().word,confidenceNote:null,confidenceN:0},gentle:y.gentleStart,solar:null},Ht=Nn(s),Ce=e.weather?Ir(e.weather,w):null,Pa=kn(y,E,Dn(t,k.solcast_tomorrow,w,d)),ue=Mn(t,n,a.state==="idle"?r:s,w),pt=a.state!=="planned"?null:Vr(t,n,a.targetPct,y.windows,!Ot(y.gentleStart)),ht=k.gentle_target?$(t,k.gentle_target):null,Da=En(y,E,{gentleSentence:null,gentleTargetPct:ht!==null&&ht>=1&&ht<=100?ht:null,gridKwh:a.state==="planned"?Ht:null}),zt,ft,pe=[],gt;if(a.state==="planned"){zt="planned";let R=y.windows.readable?y.windows.windows.find(te=>!te.whole):void 0,ee=Math.round(a.targetPct);if(R){let te=D(R.startMin),vt=D(R.endMin);ft=f(i.state.planned.headline,{Day:i.day.tomorrow,target:ee,from:te,to:vt}),gt=f(i.state.planned.dock,{target:ee,from:te,to:vt})}else ft=f(i.state.planned.headlineNoWindow,{Day:i.day.tomorrow,target:ee}),gt=f(i.state.planned.dockNoWindow,{target:ee}),pe.push(i.state.planned.detailNoWindow);if(pt&&pe.push(pt.line),R){let te=X(s.items.charge_target,"pv_credit_used_kwh"),vt=te===null?"":te>0?f(i.state.planned.coversSolar,{x:te.toFixed(1)}):i.state.planned.coversSolarNone;pe.push(f(i.state.planned.covers,{time:D(R.startMin),solar:vt}))}let wt=jr(Ht,ue.kwh,ue.kind==="uncorrected");wt&&pe.push(wt),R&&Ot(y.gentleStart)&&pe.push(i.plan.who.detail[y.gentleStart.why]),pe.push(i.state.planned.actual)}else{let R=In(a,g,i.dayWord.tomorrow);zt=a.state,ft=R.headline,gt=R.headline,pe=R.detail,a.state==="stale"&&s.lastGoodMs!==null&&a.lastMs!==s.lastGoodMs&&pe.push(f(i.state.stale.lastGood,{time:g(s.lastGoodMs)}))}let Ke=[{label:i.confidence.part.charge,level:s.items.charge_target.confidence},{label:i.confidence.part.solar,level:s.items.pv_tomorrow.confidence},{label:i.confidence.part.overnight,level:s.items.overnight_demand.confidence}],J=a.state==="planned"?Rr(Ke):at(Ke),mt;a.state!=="planned"?mt=i.confidence.noAdvice:J.rated?mt=f(i.confidence.tomorrowCaption,{n:Ke.length,parts:J.parts.map(R=>`${R.label} ${R.word}`).join(", ")}):mt=f(i.confidence.notRatedParts,{parts:Ke.filter(R=>R.level===null).map(R=>R.label).join(", ")});let $a=Yr({confidence:J.level?J.level.toLowerCase():null,intelligenceOk:l,adviceDiffers:pt?pt.differs:null}),La=a.state==="planned"&&(J.level===null||J.level==="LOW"||J.level==="INSUFFICIENT"),jn=s.items.pv_tomorrow,Wa=ue.kind==="corrected"||jn.value===null?s:{...s,items:{...s.items,pv_tomorrow:{...jn,value:null,band:null,advice:null}}},Fa=qr({intel:Wa,open:$a||La}),Ga=[Ut],Ua=Rn(t,n,"tomorrow",a.state==="planned"?Ht:null,"next"),Bn=`${i.day.tomorrow}, ${q(w)}`,Ha=Ce?Ce.detail?f(i.dock.weatherLine,{cond:Ce.condition,temps:Ce.detail}):Ce.condition:null,Yn={which:"tomorrow",key:w,dateLabel:q(w),eyebrow:Bn,state:zt,activity:null,headline:ft,detail:pe,pills:Ga,accent:"gentle",confidence:J,confidenceCaption:mt,why:Fa,lanes:Pa,steps:Da,stepsFootnote:Sn(y),tiles:Pr(t,n,s,Ce,e.weather!==null&&e.weather.daily!==null,d,ue),cost:Ua,dock:{eyebrow:Bn,headline:gt,weatherLine:Ha,solarChip:ue.kwh!==null?f(ue.kind==="corrected"?i.dock.solarForecast:i.dock.solarUncorrected,{x:ue.kwh.toFixed(1)}):null,confidenceWord:J.word,confidenceNote:J.rated?f(i.dock.lowestOf,{n:Ke.length}):null,confidenceN:J.n},gentle:y.gentleStart,solar:ue},qn=oa(s,a,g),bt=null;return n.view==="solar"?bt={kind:"solar",solar:ea({states:t,cfg:n,todayKey:h,todayTiles:Vn.tiles,tomorrowTiles:Yn.tiles,solar:ue,confidenceWord:J.word,status:qn})}:n.view==="morning"?bt={kind:"morning",morning:ta({states:t,cfg:n,nowMs:o,tz:d,todayKey:h,auto:O,gentleRunning:N==="gentle"})}:n.view==="road"&&(bt={kind:"road",road:na({cfg:n,src:y,advice:a.state,gentleStart:y.gentleStart,gentleRunning:N==="gentle"})}),{...p,ready:!0,notice:null,todayKey:h,tomorrowKey:w,status:qn,today:Vn,tomorrow:Yn,panel:bt,windows:y.windows.readable?y.windows.windows:null,running:y.running,nightlyAsk:uc(t,k.nightly_next_start,d)}}function uc(e,t,n){let o=t?Y(e,t):null,r=o===null?NaN:Date.parse(o);if(!Number.isFinite(r))return null;let a=ye(r,n),s=ie(a.key,a.minute);return s===null?null:{abs:s,clock:D(a.minute)}}function pc(e,t){let n=[...Object.values(me),...Object.values(t.entities).filter(o=>typeof o=="string")];return t.entity_prefix&&n.push(`sensor.${t.entity_prefix}_ecco_timezone1_time (to 6)`),{status:e.status,generated:e.generatedMs===null?null:new Date(e.generatedMs).toISOString(),valid:e.validMs===null?null:new Date(e.validMs).toISOString(),withheld:e.withheld,pause:e.pause,watchdog:e.watchdog,integration:e.integrationVersion,items:Object.values(e.items).map(o=>({key:o.key,status:o.status,confidence:lc(o.confidence),reasons:o.reasons,blockers:o.blockers.map(r=>r.code)})),ids:n}}var aa=`:host,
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
`,ia=`.ecco-scope {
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
`;var hc=Yt`
  :host {
    display: block;
  }
  .ecco-bare {
    display: block;
  }
  .ecco-root {
    container-type: inline-size;
    display: grid;
    gap: var(--ecco-s-4);
    min-width: 0;
  }
  .ecco-card__head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    padding: 0 var(--ecco-s-1);
  }
  .ecco-notice {
    padding: var(--ecco-s-4);
  }

  /* the two days: one column, two from 640 px of card width */
  .ecco-days {
    display: grid;
    gap: var(--ecco-s-4);
    grid-template-columns: minmax(0, 1fr);
    align-items: start;
  }
  @container (min-width: 640px) {
    .ecco-days {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  .ecco-day {
    container-type: inline-size;
    min-width: 0;
  }
  .ecco-panel.ecco-day {
    padding: var(--ecco-s-4);
  }

  /* status line and advice bar */
  .ecco-statusline {
    display: flex;
    flex-wrap: wrap;
    gap: 4px var(--ecco-s-4);
    margin: 0;
    padding: 0 var(--ecco-s-1);
    font-size: var(--ecco-fs-sm);
    color: var(--ecco-text-2);
  }
  .ecco-sl__i b {
    font-weight: var(--ecco-fw-strong);
    color: var(--ecco-text);
  }
  .ecco-sl__i + .ecco-sl__i::before {
    content: "\\00b7";
    margin-right: var(--ecco-s-4);
    color: var(--ecco-text-3);
  }
  .ecco-statusline[data-tone="warn"] .ecco-sl__i:first-child {
    color: var(--ecco-warn-ink);
  }
  .ecco-statusline[data-tone="alert"] .ecco-sl__i:first-child {
    color: var(--ecco-alert-ink);
  }
  .ecco-sl__i[data-stale="true"] {
    color: var(--ecco-warn-ink);
    font-weight: var(--ecco-fw-strong);
  }

  /* one dock */
  .ecco-day__detail {
    display: grid;
    gap: var(--ecco-s-1);
  }
  .ecco-detail-line {
    font-size: var(--ecco-fs-sm);
  }
  .ecco-conf-row {
    padding: var(--ecco-s-2) 0;
  }
  .ecco-conf-cap {
    flex: 1 1 200px;
  }
  .ecco-dock__head .ecco-chips {
    justify-content: flex-end;
  }
  .ecco-reasons > summary span {
    flex: 1 1 auto;
  }

  /* lanes */
  .ecco-timeline__label {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 2px var(--ecco-s-3);
  }
  .ecco-lane-note {
    font-weight: var(--ecco-fw-body);
    color: var(--ecco-text-2);
  }
  .ecco-lane-note[data-state="unreadable"] {
    color: var(--ecco-warn-ink);
    font-weight: var(--ecco-fw-strong);
  }
  /* the axis words are essential text: 12 px, and a label that the "now" flag would cover is hidden */
  .ecco-timeline__axis {
    font-size: var(--ecco-fs-caption);
    height: 18px;
  }
  .ecco-tick--under-now {
    visibility: hidden;
  }
  .ecco-seg--past {
    opacity: 0.45;
  }
  .ecco-seg--suggested {
    border-style: dotted;
  }
  /* the sun curve is for wide docks only (UI_SPEC 3.6.2: 600 px and more; 640 px is the nearest allowed breakpoint) */
  .ecco-sunlane,
  .ecco-sun-caption {
    display: none;
  }
  @container (min-width: 640px) {
    .ecco-sunlane {
      display: grid;
    }
    .ecco-sun-caption {
      display: block;
    }
  }
  .ecco-sunlane__track {
    height: 40px;
    overflow: hidden;
  }
  .ecco-sun {
    display: block;
    width: 100%;
    height: 100%;
  }
  .ecco-sun__area {
    fill: var(--ecco-solar-soft);
    stroke: none;
  }
  .ecco-sun__line {
    fill: none;
    stroke: var(--ecco-solar);
    stroke-width: 1.4;
    stroke-dasharray: 3 3;
    vector-effect: non-scaling-stroke;
  }
  .ecco-step__est {
    display: grid;
    justify-items: end;
    gap: 0;
  }
  .ecco-tag--quiet {
    margin-left: 4px;
    text-transform: none;
    letter-spacing: 0;
    font-size: var(--ecco-fs-caption);
    font-weight: var(--ecco-fw-label);
  }

  /* energy and cost */
  .ecco-day__tiles {
    display: grid;
    gap: var(--ecco-s-2);
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  @container (min-width: 760px) {
    .ecco-day__tiles {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
  }
  .ecco-tile__value .ecco-unit {
    font-size: max(0.72em, var(--ecco-fs-caption));
  }
  .ecco-tile--na .ecco-value__n {
    font-size: clamp(18px, 5.4cqi, 24px);
    letter-spacing: -0.02em;
  }
  .ecco-tile--na .ecco-tile__sub {
    color: var(--ecco-text-2);
  }
  .ecco-cost {
    margin-top: var(--ecco-s-1);
  }

  /* the small Home dock */
  .ecco-compact {
    display: grid;
    gap: var(--ecco-s-2);
    align-content: start;
  }
  .ecco-compact__link {
    justify-self: start;
    text-decoration: none;
  }
  .ecco-compact__solar,
  .ecco-compact__weather {
    margin: 0;
  }

  /* Geek */
  .ecco-geek {
    display: grid;
    gap: var(--ecco-s-1);
    padding: var(--ecco-s-3);
    border: 1px solid var(--ecco-border);
    border-radius: var(--ecco-r-sub);
    font-size: var(--ecco-fs-sm);
  }
  .ecco-geek .ecco-banner {
    margin: 0 0 var(--ecco-s-2);
    padding: var(--ecco-s-2) var(--ecco-s-3);
    border: 1px solid var(--ecco-warn-line);
    border-radius: var(--ecco-r-sub);
    background: var(--ecco-warn-soft);
    color: var(--ecco-warn-ink);
    font-weight: var(--ecco-fw-strong);
  }
  .ecco-geek .ecco-mono,
  .ecco-geek-codes .ecco-mono {
    font-size: var(--ecco-fs-caption);
  }
  .ecco-geek-codes {
    margin-top: var(--ecco-s-2);
  }
  /* the Tonight list: the one divider where the date changes at midnight, and the small word of who acts */
  .ecco-step--divider .ecco-step__detail {
    font-weight: var(--ecco-fw-strong);
    color: var(--ecco-text-2);
  }
`,sa=[je(aa),je(ia),hc];var ca={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},la=e=>(...t)=>({_$litDirective$:e,values:t}),Dt=class{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,n,o){this._$Ct=t,this._$AM=n,this._$Ci=o}_$AS(t,n){return this.update(t,n)}update(t,n){return this.render(...n)}};var lt=class extends Dt{constructor(t){if(super(t),this.it=S,t.type!==ca.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(t){if(t===S||t==null)return this._t=void 0,this.it=t;if(t===fe)return t;if(typeof t!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(t===this.it)return this._t;this.it=t;let n=[t];return n.raw=n,this._t={_$litType$:this.constructor.resultType,strings:n,values:[]}}};lt.directiveName="unsafeHTML",lt.resultType=1;var $t=la(lt);var Fn={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",shield:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3z",shieldcheck:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",bolt:"M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",calendar:"M5 5.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1zM4 10h16M8 3.5v4M16 3.5v4",info:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5.5M12 7.6v.01",check:"M5 12.5l4.5 4.5L19 7.5",stop:"M8.3 3h7.4L21 8.3v7.4L15.7 21H8.3L3 15.7V8.3L8.3 3zM9.5 9.5h5v5h-5z",gauge:"M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",sparkle:"M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",chart:"M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",lock:"M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3M12 14.5v2.5",undo:"M9 6L4 11l5 5M4 11h9a6 6 0 0 1 6 6v1",bell:"M6 17v-6a6 6 0 0 1 12 0v6l1.5 2h-15L6 17zM10 21h4",eye:"M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",arrowin:"M12 4v12M7 11l5 5 5-5M5 20h14",arrowout:"M12 20V8M7 13l5-5 5 5M5 4h14",close:"M6 6l12 12M18 6L6 18",cloud:"M7.5 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.3 1.7 3.6 3.6 0 0 1-.6 7.26H7.5z",sliders:"M4 7h8M16 7h4M4 17h4M12 17h8M14 4.5v5M10 14.5v5",play:"M8 5.5v13l11-6.5L8 5.5z",pause:"M8.5 5.5v13M15.5 5.5v13",menu:"M4 7h16M4 12h16M4 17h16",plus:"M12 5v14M5 12h14",minus:"M5 12h14",back:"M19 12H6M11 6l-6 6 6 6"},pp=Object.freeze(Object.keys(Fn)),da=e=>typeof e=="string"&&Object.prototype.hasOwnProperty.call(Fn,e),ua=e=>`i-${e}`;function pa(e){let t=new Set,n="";for(let o of e){if(!da(o))throw new RangeError(`unknown icon name: ${String(o)}`);t.has(o)||(t.add(o),n+=`<symbol id="${ua(o)}" viewBox="0 0 24 24"><path d="${Fn[o]}"/></symbol>`)}return`<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">${n}</svg>`}function ha(e,t={}){if(!da(e))throw new RangeError(`unknown icon name: ${String(e)}`);return`<svg class="${["ecco-icon",t.size?`ecco-icon--${t.size}`:"",t.cls&&/^[A-Za-z0-9_ -]+$/.test(t.cls)?t.cls:""].filter(Boolean).join(" ")}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#${ua(e)}"/></svg>`}var dt=(e,t="")=>v`${$t(ha(e,t?{cls:t}:{}))}`;function Gn(e){let t=e.live?v`<span class="ecco-pill__dot"></span>`:S;return v`<span class="ecco-pill ${fc(e.tone)} ${e.live?"ecco-pill--live":""}">${t}${e.text}</span>`}function fc(e){switch(e){case"gentle":return"ecco-a-gentle";case"free":return"ecco-a-free";case"dump":return"ecco-a-dump";case"ok":return"ecco-t-ok";case"warn":return"ecco-t-warn";case"alert":return"ecco-t-alert";case"neutral":return"ecco-t-neutral";default:return"ecco-a-accent"}}function Un(e,t){let n=f(i.aria.confidence,{word:e.word});return v`<span class="ecco-conf ${t}" data-n="${String(e.n)}" role="meter" aria-label="${i.confidence.label}" aria-valuemin="0" aria-valuemax="5" aria-valuenow="${String(e.n)}" aria-valuetext="${n}"
    ><span class="ecco-conf__bars"><i></i><i></i><i></i><i></i><i></i></span><span class="ecco-conf__label">${e.word}</span></span
  >`}function gc(e){return v`<span class="ecco-value" data-state="${e.state}"><span class="ecco-value__n">${e.n}</span>${e.unit?v`<span class="ecco-unit">${e.unit}</span>`:S}</span>`}function ut(e){return v`<div class="ecco-tile ecco-tile--bar ecco-a-${e.accent} ${e.figure.hasValue?"":"ecco-tile--na"}">
    <div class="ecco-tile__body">
      <span class="ecco-tile__label">${e.label}${e.kindLabel?v` <span class="ecco-kind">${e.kindLabel}</span>`:S}</span>
      <span class="ecco-tile__value">${gc(e.figure)}</span>
      <span class="ecco-tile__sub">${e.sub}</span>
    </div>
  </div>`}var mc={real:"",planned:"ecco-timeline__seg--planned",past:"ecco-timeline__seg--planned ecco-seg--past",suggested:"ecco-timeline__seg--planned ecco-seg--suggested"},fa=(e,t)=>v`<span class="ecco-timeline__seg ecco-a-${t} ${mc[e.kind]}" style="--ecco-from:${e.fromPct.toFixed(2)};--ecco-to:${e.toPct.toFixed(2)}" aria-hidden="true"></span>`;function ga(e){let o=e.points,r=u=>u/1440*240,a=u=>37-(e.peakKwh>0?u/e.peakKwh*32:0),s=o[0],l=o[o.length-1],c=o.map((u,p)=>`${p===0?"M":"L"}${r(u.minute+30).toFixed(1)},${a(u.kwh).toFixed(1)}`).join(" "),d=`${c} L${r(l.minute+30).toFixed(1)},37 L${r(s.minute+30).toFixed(1)},37 Z`;return v`<div class="ecco-timeline__lane ecco-sunlane">
    <div class="ecco-timeline__label">${i.plan.sun}</div>
    <div class="ecco-timeline__track ecco-sunlane__track">
      <svg class="ecco-sun" viewBox="0 0 ${240} ${40}" preserveAspectRatio="none" role="img" aria-label="${i.aria.sun}">
        <path class="ecco-sun__area" d="${d}"></path>
        <path class="ecco-sun__line" d="${c}"></path>
      </svg>
    </div>
  </div>`}var bc={gentle:"ecco-a-gentle",free:"ecco-a-free",dump:"ecco-a-dump",export:"ecco-a-dump",ov:"ecco-t-warn",win:"ecco-a-gentle"};function ma(e){let t=e.id.split("-")[0]??"",n=bc[t]??"ecco-a-accent";return v`<li class="ecco-step ecco-step--${e.state} ${n}">
    <span class="ecco-step__time">${e.time}</span>
    <span class="ecco-step__dot"></span>
    <div>
      <div class="ecco-step__title">${e.title}${e.tag?v` <span class="ecco-tag ecco-tag--quiet">${e.tag}</span>`:S}</div>
      <div class="ecco-step__detail">${e.detail}</div>
    </div>
    ${e.estimate?v`<span class="ecco-step__est"><span>${e.estimate.text}</span><span class="ecco-kind">${e.estimate.kind}</span></span>`:v`<span></span>`}
  </li>`}var wc=1080,ba=480,wa={ready:!1,notice:null,underway:!1,eyebrow:"",range:"",actor:null,rows:[],advice:[],empty:null,footnote:null,dividerLabel:null};function vc(e,t,n,o=null){return e.id==="export-event"||e.id==="dump-advice"||e.tag===i.plan.tagSuggested?"advice":e.id.startsWith("ov-")||e.id==="export-hold"?"you":e.id==="free"||e.id==="dump"||e.id==="gentle-now"||e.id==="free-now"||e.id==="dump-now"||n&&(o===null||!e.id.startsWith("win-")||o.has(e.id))?"ecco":t.who}function _c(e,t){return(e??[]).filter(n=>!n.whole&&(t-n.startMin+P)%P<n.lengthMin)}var yc=e=>[`win-open-${e.startMin}`,`win-close-${e.endMin}`];function xc(e,t){let n=[];for(let[o,r,a]of[["free_power","free-now",i.tonight.freeNow],["dump","dump-now",i.tonight.dumpNow]])!e||!e.on.includes(o)||n.push({id:r,time:i.plan.stepNowTime,title:a,detail:i.tonight.sessionNowDetail,tag:null,estimate:null,state:"now",who:"ecco",whoWord:i.tonight.who.ecco,afterMidnight:!1,sortAbs:t});return n}function kc(e,t,n,o,r,a){let s=[];for(let l of e){let c=a?"unknown":"inverter",d={tag:null,estimate:null,who:c,whoWord:i.tonight.who[c]};s.push({...d,id:"win-now",time:i.plan.stepNowTime,title:i.tonight.windowOpenNow,detail:a?i.tonight.windowOpenNowUnknown:i.tonight.windowOpenNowDetail,state:"now",afterMidnight:!1,sortAbs:n});let u=n+(l.lengthMin-(t-l.startMin+P)%P);u<o&&s.push({...d,id:`win-close-${l.endMin}`,time:D(l.endMin),title:i.plan.cheapWindowCloses,detail:i.plan.cheapWindowClosesDetail,state:"planned",afterMidnight:u>=r,sortAbs:u})}return s}function va(e){if(!e.ready||!e.today||!e.tomorrow||!e.tz)return{...wa,notice:e.notice??i.notes.noClock};let t=e.today,n=Ee(t.key);if(n===null)return{...wa,notice:i.notes.noClock};let o=We(e.nowMs,e.tz),r=o<ba,a=(r?n-1:n)*P+wc,s=(r?n:n+1)*P+ba,l=(r?n:n+1)*P,c=t.activity==="gentle"||e.running!==null&&e.running.on.includes("gentle"),d=t.gentle,u=n*P+o,p=e.running,g=p?p.on.filter(M=>M!=="gentle"):[],h=p===null||p.notSetUp||p.unreadable.length>0,w=_c(e.windows,o),b=new Set(w.flatMap(yc)),k=(r?t.steps:[...t.steps,...e.tomorrow.steps]).filter(M=>M.state==="now"?!0:M.sortAbs>=a&&M.sortAbs<s).sort((M,de)=>M.sortAbs-de.sortAbs).map(M=>{let de=vc(M,d,c,b);return{id:M.id,time:M.time,title:M.title,detail:M.detail,tag:M.tag,estimate:M.estimate,state:M.state,who:de,whoWord:i.tonight.who[de],afterMidnight:M.state!=="now"&&M.sortAbs>=l,sortAbs:M.sortAbs}}),y=k.filter(M=>M.who!=="advice"),O=e.nightlyAsk;O&&d.who==="ecco"&&!c&&O.abs>u&&O.abs>=a&&O.abs<s&&y.push({id:"nightly-ask",time:O.clock,title:i.tonight.ask,detail:i.tonight.askDetail,tag:null,estimate:null,state:"planned",who:"ecco",whoWord:i.tonight.who.ecco,afterMidnight:O.abs>=l,sortAbs:O.abs}),y.push(...xc(p,u));let z=u>=a&&u<s;!c&&z&&w.length>0&&(y=y.filter(M=>!b.has(M.id)),g.length===0&&y.push(...kc(w,o,u,s,l,h))),y.sort((M,de)=>M.sortAbs-de.sortAbs);let K=k.filter(M=>M.who==="advice"),E=!r&&y.some(M=>M.id.startsWith("win-open")&&M.state==="planned"),N=t.stepsFootnote??(h?i.plan.cannotListAll:null),H=e.todayKey,ne=H?q(H):"",G=e.tomorrowKey,ce=!r&&y.some(M=>M.afterMidnight)&&G?f(i.tonight.afterMidnight,{date:q(G)}):null,le=null;return y.length===0&&(le=N?i.tonight.emptyUnreadable:i.tonight.empty),{ready:!0,notice:null,underway:r,eyebrow:f(r?i.tonight.eyebrowUnderway:i.tonight.eyebrow,{date:ne}),range:r?i.tonight.rangeUnderway:i.tonight.range,actor:E?i.plan.who.detail[d.why]:null,rows:y,advice:K,empty:le,footnote:N,dividerLabel:ce}}var Ec={inverter:"ecco-a-import",ecco:"ecco-a-gentle",you:"ecco-t-warn",advice:"ecco-t-neutral",unknown:"ecco-t-neutral"};function _a(e){return v`<li class="ecco-step ecco-step--${e.state} ${Ec[e.who]}" data-who="${e.who}">
    <span class="ecco-step__time">${e.time}</span>
    <span class="ecco-step__dot"></span>
    <div>
      <div class="ecco-step__title">${e.title} <span class="ecco-tag ecco-tag--quiet" data-part="who" aria-label="${f(i.tonight.whoAria,{who:e.whoWord})}">${e.whoWord}</span>${e.tag?v` <span class="ecco-tag ecco-tag--quiet">${e.tag}</span>`:S}</div>
      <div class="ecco-step__detail">${e.detail}</div>
    </div>
    ${e.estimate?v`<span class="ecco-step__est"><span>${e.estimate.text}</span><span class="ecco-kind">${e.estimate.kind}</span></span>`:v`<span></span>`}
  </li>`}function Sc(e,t){let n=t===null?-1:e.findIndex(o=>o.afterMidnight);return v`<ol class="ecco-steps ecco-a-gentle" data-part="tonight-list">${e.map((o,r)=>v`${r===n?v`<li class="ecco-step ecco-step--divider" data-part="divider" role="presentation"><span class="ecco-step__time"></span><span class="ecco-step__dot"></span><div class="ecco-step__detail">${t}</div><span></span></li>`:S}${_a(o)}`)}</ol>`}function ya(e,t){let n=t.surface==="flat";return e.ready?v`<section class="ecco-day ${n?"ecco-panel":"ecco-dock"} ecco-a-gentle" data-day="tonight" aria-label="${i.tonight.aria}">
    <header class="ecco-dock__head">
      <div class="ecco-dock__titles">
        <p class="ecco-strat__date">${e.eyebrow}</p>
        <h2 class="ecco-strat__h">${i.tonight.title}</h2>
      </div>
    </header>
    <div class="ecco-strat">
      <p class="ecco-caption ecco-detail-line" data-part="range">${e.range}</p>
      ${e.actor?v`<p class="ecco-caption ecco-detail-line" data-part="actor">${e.actor}</p>`:S}
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${i.tonight.planHeading}</h3>
        ${e.rows.length?Sc(e.rows,e.dividerLabel):v`<p class="ecco-caption ecco-notice" role="status" data-part="empty">${e.empty}</p>`}
        ${e.footnote?v`<p class="ecco-caption" data-part="footnote">${e.footnote}</p>`:S}
      </section>
      ${e.advice.length?v`<section class="ecco-sec" data-part="advice">
            <h3 class="ecco-sec__h">${i.tonight.adviceHeading}</h3>
            <ol class="ecco-steps">${e.advice.map(_a)}</ol>
          </section>`:S}
    </div>
  </section>`:v`<div class="ecco-root"><p class="ecco-caption ecco-notice" role="status">${e.notice??i.notes.noClock}</p></div>`}var zn=(e,t,n,o)=>{let r=e.surface==="flat";return v`<section class="ecco-day ${r?"ecco-panel":"ecco-dock"} ${t}" aria-label="${n}">${o}</section>`},Hn=(e,t)=>v`<div class="ecco-kv"><span class="ecco-kv__k">${e}</span><span class="ecco-kv__v">${t}</span></div>`;function Ac(e,t){let n=i.solarTrust;return zn(t,"ecco-a-solar",n.aria,v`
    <header class="ecco-dock__head"><div class="ecco-dock__titles"><p class="ecco-strat__date">${e.eyebrow}</p><h2 class="ecco-strat__h">${n.title}</h2></div></header>
    <div class="ecco-strat" data-panel="solar">
      <p class="ecco-caption ecco-detail-line" data-part="headline">${e.headline}</p>
      <div class="ecco-day__tiles">${e.tiles.map(ut)}</div>
      <div data-part="facts">${e.facts.map(o=>o.label?Hn(o.label,o.value):v`<p class="ecco-caption">${o.value}</p>`)}</div>
    </div>`)}function Tc(e,t){let n=i.morning;return zn(t,"ecco-a-gentle",n.aria,v`
    <header class="ecco-dock__head"><div class="ecco-dock__titles"><p class="ecco-strat__date">${e.eyebrow}</p><h2 class="ecco-strat__h">${e.headline}</h2></div></header>
    <div class="ecco-strat" data-panel="morning">
      ${Hn(n.who,e.who.word)}
      ${e.resultLine?Hn(n.lastResult,e.resultLine):S}
      <div class="ecco-day__tiles">${e.tiles.map(ut)}</div>
      <p class="ecco-caption" data-part="note">${e.note}</p>
    </div>`)}var Mc={ok:"ecco-t-ok",warn:"ecco-t-warn",neutral:"ecco-t-neutral"};function Nc(e){let t=i.road;return v`<div class="ecco-tile ecco-tile--bar ecco-a-${e.feature==="free_power"?"free":e.feature==="dump"?"dump":e.feature==="solar"?"solar":"gentle"}" data-feature="${e.feature}">
    <div class="ecco-tile__body">
      <span class="ecco-tile__label">${e.name}</span>
      <span class="ecco-tile__sub" data-part="now" data-tone="${e.nowTone}"><span class="ecco-tag ecco-tag--quiet ${Mc[e.nowTone]}">${t.nowLabel}</span> ${e.now}</span>
      <span class="ecco-tile__sub" data-part="proof"><span class="ecco-tag ecco-tag--quiet">${t.proofLabel}</span> ${e.proof??t.noProof}</span>
      <span class="ecco-tile__sub" data-part="next"><span class="ecco-tag ecco-tag--quiet">${t.nextLabel}</span> ${e.next??t.noNext}</span>
    </div>
  </div>`}function Rc(e,t){let n=i.road;return zn(t,"ecco-a-gentle",n.aria,v`
    <header class="ecco-dock__head"><div class="ecco-dock__titles"><p class="ecco-strat__date">${e.eyebrow}</p><h2 class="ecco-strat__h">${n.title}</h2></div></header>
    <div class="ecco-strat" data-panel="road">
      <p class="ecco-caption ecco-detail-line">${e.intro}</p>
      <div class="ecco-day__tiles">${e.rows.map(Nc)}</div>
      <p class="ecco-caption" data-part="note">${e.note}</p>
    </div>`)}function Kn(e,t){if(e===null)return v`<div class="ecco-root"><p class="ecco-caption ecco-notice" role="status">${i.notes.failed}</p></div>`;switch(e.kind){case"solar":return Ac(e.solar,t);case"morning":return Tc(e.morning,t);case"road":return Rc(e.road,t)}}var ka={gentle:"ecco-a-gentle",free:"ecco-a-free",dump:"ecco-a-dump",accent:"ecco-a-accent"};function Cc(e){return v`<div class="ecco-timeline__lane" data-lane="${e.key}">
    <div class="ecco-timeline__label"><span>${e.label}</span><span class="ecco-lane-note" data-state="${e.state}">${e.note}</span></div>
    <div class="ecco-timeline__track">${e.segs.map(t=>fa(t,e.accent))}</div>
  </div>`}function Oc(e){let t=e.nowPct!==null?`--ecco-now:${e.nowPct.toFixed(2)}`:"";return v`<div class="ecco-timeline ecco-lanes ${e.isToday?"ecco-timeline--now":""}" style="${t}" role="group" aria-label="${i.aria.lanes}">
    <div class="ecco-timeline__axis">
      ${e.axis.map((n,o)=>v`<span class="ecco-timeline__tick ${o===0?"ecco-timeline__tick--first":o===e.axis.length-1?"ecco-timeline__tick--last":""} ${e.nowPct!==null&&Math.abs(e.nowPct-o*25)<12?"ecco-tick--under-now":""}" style="--ecco-at:${o*25}">${n}</span>`)}
    </div>
    <div class="ecco-timeline__lanes">${e.sun?ga(e.sun):S}${e.lanes.map(Cc)}</div>
  </div>`}function Ic(e,t){return v`<details class="ecco-details ecco-reasons" ?open=${e.open}>
    <summary><span>${e.summary}</span>${dt("chevron")}</summary>
    <div class="ecco-details__body">
      <ul class="ecco-whylist">${e.clauses.map(n=>v`<li>${n}</li>`)}</ul>
      ${e.moreNote?v`<p class="ecco-caption">${e.moreNote}</p>`:S}
      <p class="ecco-caption">${e.statement}</p>
      ${e.neverProposes?v`<p class="ecco-caption">${e.neverProposes}</p>`:S}
      ${e.assumptions?v`<p class="ecco-caption ecco-assumptions">${e.assumptions}</p>`:S}
      ${t&&e.codes.length?Pc(e):S}
    </div>
  </details>`}function Pc(e){return v`<div class="ecco-geek-codes">
    <p class="ecco-eyebrow">${V.codes}</p>
    ${e.codes.map(t=>v`<div class="ecco-kv"><span class="ecco-kv__k"><span class="ecco-mono">${t.code}</span> (${t.from}${t.known?"":`, ${V.unknownCode}`})</span><span class="ecco-kv__v">${f(V.tiers,{n:t.tier})}</span></div>`)}
  </div>`}function Dc(e){let t=e.cost;return t.between?v`<div class="ecco-tile ecco-tile--bar ecco-a-import ecco-cost"><div class="ecco-tile__body">
      <span class="ecco-tile__label">${t.label} <span class="ecco-kind">${t.kindWord}</span></span>
      <span class="ecco-tile__value"><span class="ecco-value" data-state="known"><span class="ecco-value__n">${t.between}</span></span></span>
      <span class="ecco-tile__sub">${t.note}</span>
    </div></div>`:v`<div class="ecco-tile ecco-tile--bar ecco-tile--na ecco-a-import ecco-cost"><div class="ecco-tile__body">
    <span class="ecco-tile__label">${t.label}</span>
    <span class="ecco-tile__value"><span class="ecco-value" data-state="unavailable"><span class="ecco-value__n">${i.tiles.na}</span></span></span>
    <span class="ecco-tile__sub">${t.reason}</span>
  </div></div>`}function $c(e,t){let n=t.mode==="geek",o=ka[e.accent];return v`
    <header class="ecco-dock__head">
      <div class="ecco-dock__titles">
        <p class="ecco-strat__date">${e.eyebrow}</p>
        <h2 class="ecco-strat__h">${e.headline}</h2>
      </div>
      <div class="ecco-chips">${e.pills.map(Gn)}</div>
    </header>
    <div class="ecco-strat">
      <div class="ecco-day__detail">${e.detail.map(r=>v`<p class="ecco-caption ecco-detail-line">${r}</p>`)}</div>
      <div class="ecco-strat__row ecco-conf-row">
        <span class="ecco-sec__h">${i.confidence.label}</span>
        ${Un(e.confidence,o)}
        <span class="ecco-caption ecco-conf-cap">${e.confidenceCaption}</span>
      </div>
      ${Ic(e.why,n)}
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${i.plan.heading}</h3>
        ${Oc(e.lanes)}
        ${e.steps.length?v`<ol class="ecco-steps ${o}">${e.steps.map(ma)}</ol>`:S}
        ${e.stepsFootnote?v`<p class="ecco-caption">${e.stepsFootnote}</p>`:S}
        ${e.lanes.sun?v`<p class="ecco-caption ecco-sun-caption">${i.plan.sunCaption}</p>`:S}
      </section>
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${e.which==="today"?i.tiles.headToday:i.tiles.headTomorrow}</h3>
        <div class="ecco-day__tiles">${e.tiles.map(ut)}</div>
        ${Dc(e)}
      </section>
    </div>
  `}function Lt(e,t){let n=t.surface==="flat",o=e.which==="today"&&e.activity!==null&&e.activity!=="none"&&e.activity!=="unknown";return v`<section class="ecco-day ${n?"ecco-panel":"ecco-dock"} ${o?"ecco-dock--live":""} ${ka[e.accent]}" data-day="${e.which}" data-state="${e.state}" aria-label="${f(i.aria.dock,{day:e.eyebrow})}">
    ${$c(e,t)}
  </section>`}function Lc(e,t,n,o){let r=n.surface==="flat";return v`<section class="ecco-day ecco-compact ${r?"ecco-panel":"ecco-dock"} ecco-a-gentle" data-day="${e.which}" data-state="${e.state}" aria-label="${f(i.aria.dock,{day:t.eyebrow})}">
    <p class="ecco-strat__date">${t.eyebrow}</p>
    <h2 class="ecco-strat__h">${t.headline}</h2>
    ${t.weatherLine?v`<p class="ecco-caption ecco-compact__weather">${t.weatherLine}</p>`:S}
    ${t.solarChip?v`<p class="ecco-compact__solar"><span class="ecco-chip ecco-chip--tone ecco-a-solar">${t.solarChip} <span class="ecco-kind">${be.forecast}</span></span></p>`:S}
    <div class="ecco-strat__row">
      ${Un(e.confidence,"ecco-a-gentle")}
      ${t.confidenceNote?v`<span class="ecco-caption">${t.confidenceNote}</span>`:S}
      ${e.pills.map(Gn)}
    </div>
    ${n.link?v`<a class="ecco-chip ecco-chip--btn ecco-compact__link" href="${n.link}" @click=${o}>${i.dock.openStrategy}${dt("chevron")}</a>`:S}
  </section>`}function Wc(e){return v`<p class="ecco-statusline" data-tone="${e.tone}" role="status">
    <span class="ecco-sl__i"><b>${i.status.intelligence}</b> ${e.intelligence}</span>
    <span class="ecco-sl__i"><b>${i.status.qualityLabel}</b> ${e.quality}</span>
    <span class="ecco-sl__i" data-stale="${e.stale?"true":"false"}">${e.updated}</span>
  </p>`}function xa(){return v`<div class="ecco-advice-bar" role="note">${dt("eye")}<p>${i.adviceBar}</p></div>`}function Fc(e){let t=(n,o)=>v`<div class="ecco-kv"><span class="ecco-kv__k">${n}</span><span class="ecco-kv__v ecco-mono">${o??"--"}</span></div>`;return v`<section class="ecco-geek" aria-label="${V.label}">
    <p class="ecco-banner ecco-banner--note">${V.banner}</p>
    ${t(V.status,e.status)}${t(V.generated,e.generated)}${t(V.valid,e.valid)}
    ${t(V.withheld,e.withheld||V.withheldNo)}${t(V.pause,e.pause)}${t(V.watchdog,e.watchdog)}${t(V.integration,e.integration)}
    <p class="ecco-eyebrow">${V.confidenceItems}</p>
    ${e.items.map(n=>v`<div class="ecco-kv"><span class="ecco-kv__k ecco-mono">${n.key}</span><span class="ecco-kv__v">${n.status??"--"}, ${n.confidence??V.notRated}${n.blockers.length?`, ${V.blockersWord}: ${n.blockers.join(" ")}`:""}</span></div>`)}
    <details class="ecco-details"><summary><span>${V.ids}</span>${dt("chevron")}</summary><div class="ecco-details__body">${e.ids.map(n=>v`<div class="ecco-mono">${n}</div>`)}</div></details>
  </section>`}function Ea(e,t,n){let o=t.surface==="flat",r=$t(pa(["eye","chevron"])),a=p=>o?v`<ha-card class="ecco-card ecco-scope">${r}${p}</ha-card>`:v`<div class="ecco-bare ecco-scope">${r}${p}</div>`;if(!e.ready||!e.today||!e.tomorrow)return a(v`<div class="ecco-root"><p class="ecco-caption ecco-notice" role="status">${e.notice??i.notes.noClock}</p></div>`);let s=t.view==="both"||t.mode==="geek"?v`<div class="ecco-card__head"><div><div class="ecco-wordmark"><span class="ecco-wordmark__e">E</span>CCO</div><h2 class="ecco-title">${i.name}</h2></div></div>`:S,l=t.status_line?Wc(e.status):S,c=t.advice_bar?xa():S,d=t.mode==="geek"?Fc(e.geek):S,u;return t.view==="tomorrow-dock"?u=Lc(e.tomorrow,e.tomorrow.dock,t,n):t.view==="tonight"?u=ya(va(e),t):t.view==="solar"?u=v`${xa()}${Kn(e.panel,t)}`:t.view==="morning"||t.view==="road"?u=Kn(e.panel,t):t.view==="today"?u=Lt(e.today,t):t.view==="tomorrow"?u=Lt(e.tomorrow,t):u=v`<div class="ecco-days">${Lt(e.today,t)}${Lt(e.tomorrow,t)}</div>`,a(v`<div class="ecco-root" data-view="${t.view}">${s}${l}${c}${u}${d}</div>`)}var Gc=3e4,Wt=class extends ke{constructor(){super(...arguments);this._cfg=null;this._hass=null;this._gate=new Et([]);this._perf=new St;this._timer=null;this._now=()=>Date.now();this._reader=null;this._weatherId=null;this._unsub=null;this._subGen=0;this._daily=null;this._rev=0;this._navigate=n=>{let o=this._cfg?.link;!o||typeof window>"u"||typeof history>"u"||(n.preventDefault(),history.pushState(null,"",o),window.dispatchEvent(new CustomEvent("location-changed",{detail:{replace:!1}})))}}static getStubConfig(){return{type:`custom:${C}`}}setConfig(n){let o=Yo(n);this._cfg=o,this._gate.setIds(this._ids(o)),this._daily=null,this._unsubscribeWeather(),this._reader=null,this._weatherId=null,this._hass&&this._applyLook(),this._syncWeather(),this.requestUpdate()}getCardSize(){return this._cfg?.view==="tomorrow-dock"?4:this._cfg?.view==="tonight"?7:this._cfg?.view==="road"||this._cfg?.view==="solar"||this._cfg?.view==="morning"?6:9}getGridOptions(){return{columns:"full",rows:"auto"}}get hass(){return this._hass}set hass(n){if(this._hass=n,!this._cfg||!n)return;let r=this._applyLook();this._syncWeather(),this._gate.update(n.states,[r,this._rev,this._perf.isLow])&&this.requestUpdate()}connectedCallback(){super.connectedCallback(),this._timer===null&&(this._timer=setInterval(()=>this.requestUpdate(),Gc)),this._syncWeather()}disconnectedCallback(){super.disconnectedCallback(),this._timer!==null&&clearInterval(this._timer),this._timer=null,this._unsubscribeWeather(),this._reader=null,this._weatherId=null}render(){let n=this._cfg;if(!n)return v``;let o=ra({states:this._hass?.states??{},cfg:n,nowMs:this._now(),tz:this._hass?.config?.time_zone,weather:this._weatherInputs()});return Ea(o,n,this._navigate)}_applyLook(){let n=this._cfg,o=_o(this,this._hass,{theme:n.theme,surface:n.surface,motion:n.motion},n.surface);return xo(this,this._perf.resolve(n.perf,wo(typeof window<"u"?window:null))),yo(this,n.wall,null),this.setAttribute("data-ecco-mode",n.mode),o}_ids(n){let o=[...qo(n),...Object.values(me),...Object.values(j)];if(n.entity_prefix)for(let r=1;r<=6;r+=1){let a=gn(n.entity_prefix,r);o.push(a.time,a.power,a.soc,a.charge)}return o}_weatherInputs(){let n=this._hass,o=n?.config?.time_zone;if(!n||!o)return null;let r=n.config?.unit_system??{},a=typeof r.temperature=="string"?r.temperature:null,s=typeof r.accumulated_precipitation=="string"?r.accumulated_precipitation:r.length==="km"?"mm":r.length==="mi"?"in":null;return{daily:this._daily,tz:o,tempUnit:a,precipUnit:s}}_syncWeather(){let n=this._cfg,o=this._hass;if(!n||!o)return;let r=n.entities.weather??null,s=r!==null&&(n.view==="both"||n.view==="tomorrow"||n.view==="tomorrow-dock")?Vo(o.connection):null;if(s===this._reader&&r===this._weatherId||(this._unsubscribeWeather(),this._reader=s,this._weatherId=r,!s||!r))return;let l=++this._subGen;s.subscribeForecast(r,"daily",c=>{l===this._subGen&&(this._daily=c,this._rev+=1,this.requestUpdate())}).then(c=>{l!==this._subGen?c():this._unsub=c}).catch(()=>{})}_unsubscribeWeather(){this._subGen+=1;let n=this._unsub;this._unsub=null,n&&n()}};Wt.styles=sa;typeof customElements<"u"&&!customElements.get(C)&&customElements.define(C,Wt);if(typeof window<"u"){let e=window;e.customCards=e.customCards??[],e.customCards.some(t=>t&&t.type===C)||e.customCards.push({type:C,name:"ECCO Strategy Card",description:"Today's and tomorrow's strategies: confidence, reasons, planned actions, estimated energy and cost bounds. Shows ECCO Intelligence advice and applies nothing.",preview:!1})}export{Wt as EccoStrategyCard,Gc as TICK_MS};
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
