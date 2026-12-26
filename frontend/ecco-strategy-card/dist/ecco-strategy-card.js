var xa=Object.defineProperty;var Ln=e=>{throw TypeError(e)};var ka=(e,t,n)=>t in e?xa(e,t,{enumerable:!0,configurable:!0,writable:!0,value:n}):e[t]=n;var Lt=(e,t,n)=>ka(e,typeof t!="symbol"?t+"":t,n),Wn=(e,t,n)=>t.has(e)||Ln("Cannot "+n);var Wt=(e,t,n)=>(Wn(e,t,"read from private field"),n?n.call(e):t.get(e)),Fn=(e,t,n)=>t.has(e)?Ln("Cannot add the same private member more than once"):t instanceof WeakSet?t.add(e):t.set(e,n),Ft=(e,t,n,o)=>(Wn(e,t,"write to private field"),o?o.call(e,n):t.set(e,n),n);var lt=globalThis,dt=lt.ShadowRoot&&(lt.ShadyCSS===void 0||lt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,Gt=Symbol(),Gn=new WeakMap,We=class{constructor(t,n,o){if(this._$cssResult$=!0,o!==Gt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=n}get styleSheet(){let t=this.o,n=this.t;if(dt&&t===void 0){let o=n!==void 0&&n.length===1;o&&(t=Gn.get(n)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),o&&Gn.set(n,t))}return t}toString(){return this.cssText}},Fe=e=>new We(typeof e=="string"?e:e+"",void 0,Gt),Ut=(e,...t)=>{let n=e.length===1?e[0]:t.reduce((o,r,a)=>o+(s=>{if(s._$cssResult$===!0)return s.cssText;if(typeof s=="number")return s;throw Error("Value passed to 'css' function must be a 'css' function result: "+s+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(r)+e[a+1],e[0]);return new We(n,e,Gt)},Un=(e,t)=>{if(dt)e.adoptedStyleSheets=t.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of t){let o=document.createElement("style"),r=lt.litNonce;r!==void 0&&o.setAttribute("nonce",r),o.textContent=n.cssText,e.appendChild(o)}},Ht=dt?e=>e:e=>e instanceof CSSStyleSheet?(t=>{let n="";for(let o of t.cssRules)n+=o.cssText;return Fe(n)})(e):e;var{is:Ea,defineProperty:Sa,getOwnPropertyDescriptor:Aa,getOwnPropertyNames:Ma,getOwnPropertySymbols:Ta,getPrototypeOf:Na}=Object,ut=globalThis,Hn=ut.trustedTypes,Oa=Hn?Hn.emptyScript:"",Ca=ut.reactiveElementPolyfillSupport,Ge=(e,t)=>e,zt={toAttribute(e,t){switch(t){case Boolean:e=e?Oa:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let n=e;switch(t){case Boolean:n=e!==null;break;case Number:n=e===null?null:Number(e);break;case Object:case Array:try{n=JSON.parse(e)}catch{n=null}}return n}},Vn=(e,t)=>!Ea(e,t),zn={attribute:!0,type:String,converter:zt,reflect:!1,useDefault:!1,hasChanged:Vn};Symbol.metadata??=Symbol("metadata"),ut.litPropertyMetadata??=new WeakMap;var re=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,n=zn){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(t,n),!n.noAccessor){let o=Symbol(),r=this.getPropertyDescriptor(t,o,n);r!==void 0&&Sa(this.prototype,t,r)}}static getPropertyDescriptor(t,n,o){let{get:r,set:a}=Aa(this.prototype,t)??{get(){return this[n]},set(s){this[n]=s}};return{get:r,set(s){let c=r?.call(this);a?.call(this,s),this.requestUpdate(t,c,o)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??zn}static _$Ei(){if(this.hasOwnProperty(Ge("elementProperties")))return;let t=Na(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(Ge("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Ge("properties"))){let n=this.properties,o=[...Ma(n),...Ta(n)];for(let r of o)this.createProperty(r,n[r])}let t=this[Symbol.metadata];if(t!==null){let n=litPropertyMetadata.get(t);if(n!==void 0)for(let[o,r]of n)this.elementProperties.set(o,r)}this._$Eh=new Map;for(let[n,o]of this.elementProperties){let r=this._$Eu(n,o);r!==void 0&&this._$Eh.set(r,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let n=[];if(Array.isArray(t)){let o=new Set(t.flat(1/0).reverse());for(let r of o)n.unshift(Ht(r))}else t!==void 0&&n.push(Ht(t));return n}static _$Eu(t,n){let o=n.attribute;return o===!1?void 0:typeof o=="string"?o:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,n=this.constructor.elementProperties;for(let o of n.keys())this.hasOwnProperty(o)&&(t.set(o,this[o]),delete this[o]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Un(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,n,o){this._$AK(t,o)}_$ET(t,n){let o=this.constructor.elementProperties.get(t),r=this.constructor._$Eu(t,o);if(r!==void 0&&o.reflect===!0){let a=(o.converter?.toAttribute!==void 0?o.converter:zt).toAttribute(n,o.type);this._$Em=t,a==null?this.removeAttribute(r):this.setAttribute(r,a),this._$Em=null}}_$AK(t,n){let o=this.constructor,r=o._$Eh.get(t);if(r!==void 0&&this._$Em!==r){let a=o.getPropertyOptions(r),s=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:zt;this._$Em=r;let c=s.fromAttribute(n,a.type);this[r]=c??this._$Ej?.get(r)??c,this._$Em=null}}requestUpdate(t,n,o,r=!1,a){if(t!==void 0){let s=this.constructor;if(r===!1&&(a=this[t]),o??=s.getPropertyOptions(t),!((o.hasChanged??Vn)(a,n)||o.useDefault&&o.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(s._$Eu(t,o))))return;this.C(t,n,o)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,n,{useDefault:o,reflect:r,wrapped:a},s){o&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,s??n??this[t]),a!==!0||s!==void 0)||(this._$AL.has(t)||(this.hasUpdated||o||(n=void 0),this._$AL.set(t,n)),r===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,a]of this._$Ep)this[r]=a;this._$Ep=void 0}let o=this.constructor.elementProperties;if(o.size>0)for(let[r,a]of o){let{wrapped:s}=a,c=this[r];s!==!0||this._$AL.has(r)||c===void 0||this.C(r,void 0,a,c)}}let t=!1,n=this._$AL;try{t=this.shouldUpdate(n),t?(this.willUpdate(n),this._$EO?.forEach(o=>o.hostUpdate?.()),this.update(n)):this._$EM()}catch(o){throw t=!1,this._$EM(),o}t&&this._$AE(n)}willUpdate(t){}_$AE(t){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(t){}firstUpdated(t){}};re.elementStyles=[],re.shadowRootOptions={mode:"open"},re[Ge("elementProperties")]=new Map,re[Ge("finalized")]=new Map,Ca?.({ReactiveElement:re}),(ut.reactiveElementVersions??=[]).push("2.1.2");var qt=globalThis,Kn=e=>e,pt=qt.trustedTypes,jn=pt?pt.createPolicy("lit-html",{createHTML:e=>e}):void 0,Qn="$lit$",fe=`lit$${Math.random().toFixed(9).slice(2)}$`,Jn="?"+fe,Ia=`<${Jn}>`,ke=document,He=()=>ke.createComment(""),ze=e=>e===null||typeof e!="object"&&typeof e!="function",Zt=Array.isArray,Ra=e=>Zt(e)||typeof e?.[Symbol.iterator]=="function",Vt=`[ 	
\f\r]`,Ue=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,Bn=/-->/g,Yn=/>/g,ye=RegExp(`>|${Vt}(?:([^\\s"'>=/]+)(${Vt}*=${Vt}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Xn=/'/g,qn=/"/g,eo=/^(?:script|style|textarea|title)$/i,Qt=e=>(t,...n)=>({_$litType$:e,strings:t,values:n}),v=Qt(1),ec=Qt(2),tc=Qt(3),ae=Symbol.for("lit-noChange"),E=Symbol.for("lit-nothing"),Zn=new WeakMap,xe=ke.createTreeWalker(ke,129);function to(e,t){if(!Zt(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return jn!==void 0?jn.createHTML(t):t}var Pa=(e,t)=>{let n=e.length-1,o=[],r,a=t===2?"<svg>":t===3?"<math>":"",s=Ue;for(let c=0;c<n;c++){let l=e[c],d,u,p=-1,g=0;for(;g<l.length&&(s.lastIndex=g,u=s.exec(l),u!==null);)g=s.lastIndex,s===Ue?u[1]==="!--"?s=Bn:u[1]!==void 0?s=Yn:u[2]!==void 0?(eo.test(u[2])&&(r=RegExp("</"+u[2],"g")),s=ye):u[3]!==void 0&&(s=ye):s===ye?u[0]===">"?(s=r??Ue,p=-1):u[1]===void 0?p=-2:(p=s.lastIndex-u[2].length,d=u[1],s=u[3]===void 0?ye:u[3]==='"'?qn:Xn):s===qn||s===Xn?s=ye:s===Bn||s===Yn?s=Ue:(s=ye,r=void 0);let h=s===ye&&e[c+1].startsWith("/>")?" ":"";a+=s===Ue?l+Ia:p>=0?(o.push(d),l.slice(0,p)+Qn+l.slice(p)+fe+h):l+fe+(p===-2?c:h)}return[to(e,a+(e[n]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),o]},Ve=class e{constructor({strings:t,_$litType$:n},o){let r;this.parts=[];let a=0,s=0,c=t.length-1,l=this.parts,[d,u]=Pa(t,n);if(this.el=e.createElement(d,o),xe.currentNode=this.el.content,n===2||n===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(r=xe.nextNode())!==null&&l.length<c;){if(r.nodeType===1){if(r.hasAttributes())for(let p of r.getAttributeNames())if(p.endsWith(Qn)){let g=u[s++],h=r.getAttribute(p).split(fe),b=/([.?@])?(.*)/.exec(g);l.push({type:1,index:a,name:b[2],strings:h,ctor:b[1]==="."?jt:b[1]==="?"?Bt:b[1]==="@"?Yt:Ne}),r.removeAttribute(p)}else p.startsWith(fe)&&(l.push({type:6,index:a}),r.removeAttribute(p));if(eo.test(r.tagName)){let p=r.textContent.split(fe),g=p.length-1;if(g>0){r.textContent=pt?pt.emptyScript:"";for(let h=0;h<g;h++)r.append(p[h],He()),xe.nextNode(),l.push({type:2,index:++a});r.append(p[g],He())}}}else if(r.nodeType===8)if(r.data===Jn)l.push({type:2,index:a});else{let p=-1;for(;(p=r.data.indexOf(fe,p+1))!==-1;)l.push({type:7,index:a}),p+=fe.length-1}a++}}static createElement(t,n){let o=ke.createElement("template");return o.innerHTML=t,o}};function Te(e,t,n=e,o){if(t===ae)return t;let r=o!==void 0?n._$Co?.[o]:n._$Cl,a=ze(t)?void 0:t._$litDirective$;return r?.constructor!==a&&(r?._$AO?.(!1),a===void 0?r=void 0:(r=new a(e),r._$AT(e,n,o)),o!==void 0?(n._$Co??=[])[o]=r:n._$Cl=r),r!==void 0&&(t=Te(e,r._$AS(e,t.values),r,o)),t}var Kt=class{constructor(t,n){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:n},parts:o}=this._$AD,r=(t?.creationScope??ke).importNode(n,!0);xe.currentNode=r;let a=xe.nextNode(),s=0,c=0,l=o[0];for(;l!==void 0;){if(s===l.index){let d;l.type===2?d=new Ke(a,a.nextSibling,this,t):l.type===1?d=new l.ctor(a,l.name,l.strings,this,t):l.type===6&&(d=new Xt(a,this,t)),this._$AV.push(d),l=o[++c]}s!==l?.index&&(a=xe.nextNode(),s++)}return xe.currentNode=ke,r}p(t){let n=0;for(let o of this._$AV)o!==void 0&&(o.strings!==void 0?(o._$AI(t,o,n),n+=o.strings.length-2):o._$AI(t[n])),n++}},Ke=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,n,o,r){this.type=2,this._$AH=E,this._$AN=void 0,this._$AA=t,this._$AB=n,this._$AM=o,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,n=this._$AM;return n!==void 0&&t?.nodeType===11&&(t=n.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,n=this){t=Te(this,t,n),ze(t)?t===E||t==null||t===""?(this._$AH!==E&&this._$AR(),this._$AH=E):t!==this._$AH&&t!==ae&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):Ra(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==E&&ze(this._$AH)?this._$AA.nextSibling.data=t:this.T(ke.createTextNode(t)),this._$AH=t}$(t){let{values:n,_$litType$:o}=t,r=typeof o=="number"?this._$AC(t):(o.el===void 0&&(o.el=Ve.createElement(to(o.h,o.h[0]),this.options)),o);if(this._$AH?._$AD===r)this._$AH.p(n);else{let a=new Kt(r,this),s=a.u(this.options);a.p(n),this.T(s),this._$AH=a}}_$AC(t){let n=Zn.get(t.strings);return n===void 0&&Zn.set(t.strings,n=new Ve(t)),n}k(t){Zt(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,o,r=0;for(let a of t)r===n.length?n.push(o=new e(this.O(He()),this.O(He()),this,this.options)):o=n[r],o._$AI(a),r++;r<n.length&&(this._$AR(o&&o._$AB.nextSibling,r),n.length=r)}_$AR(t=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);t!==this._$AB;){let o=Kn(t).nextSibling;Kn(t).remove(),t=o}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},Ne=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,n,o,r,a){this.type=1,this._$AH=E,this._$AN=void 0,this.element=t,this.name=n,this._$AM=r,this.options=a,o.length>2||o[0]!==""||o[1]!==""?(this._$AH=Array(o.length-1).fill(new String),this.strings=o):this._$AH=E}_$AI(t,n=this,o,r){let a=this.strings,s=!1;if(a===void 0)t=Te(this,t,n,0),s=!ze(t)||t!==this._$AH&&t!==ae,s&&(this._$AH=t);else{let c=t,l,d;for(t=a[0],l=0;l<a.length-1;l++)d=Te(this,c[o+l],n,l),d===ae&&(d=this._$AH[l]),s||=!ze(d)||d!==this._$AH[l],d===E?t=E:t!==E&&(t+=(d??"")+a[l+1]),this._$AH[l]=d}s&&!r&&this.j(t)}j(t){t===E?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},jt=class extends Ne{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===E?void 0:t}},Bt=class extends Ne{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==E)}},Yt=class extends Ne{constructor(t,n,o,r,a){super(t,n,o,r,a),this.type=5}_$AI(t,n=this){if((t=Te(this,t,n,0)??E)===ae)return;let o=this._$AH,r=t===E&&o!==E||t.capture!==o.capture||t.once!==o.once||t.passive!==o.passive,a=t!==E&&(o===E||r);r&&this.element.removeEventListener(this.name,this,o),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},Xt=class{constructor(t,n,o){this.element=t,this.type=6,this._$AN=void 0,this._$AM=n,this.options=o}get _$AU(){return this._$AM._$AU}_$AI(t){Te(this,t)}};var Da=qt.litHtmlPolyfillSupport;Da?.(Ve,Ke),(qt.litHtmlVersions??=[]).push("3.3.3");var no=(e,t,n)=>{let o=n?.renderBefore??t,r=o._$litPart$;if(r===void 0){let a=n?.renderBefore??null;o._$litPart$=r=new Ke(t.insertBefore(He(),a),a,void 0,n??{})}return r._$AI(e),r};var Jt=globalThis,ge=class extends re{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=no(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return ae}};ge._$litElement$=!0,ge.finalized=!0,Jt.litElementHydrateSupport?.({LitElement:ge});var $a=Jt.litElementPolyfillSupport;$a?.({LitElement:ge});(Jt.litElementVersions??=[]).push("4.2.2");function La(e,t){return t.map(n=>n&&e?e[n]:void 0)}function Wa(e,t){if(!e||!t||e.length!==t.length)return!1;for(let n=0;n<e.length;n+=1)if(!Object.is(e[n],t[n]))return!1;return!0}var ht=class{constructor(t=[]){Lt(this,"ids");Lt(this,"last",null);this.ids=t}setIds(t){this.ids=t,this.last=null}update(t,n=[]){let o=[...La(t,this.ids),...n];return Wa(this.last,o)?!1:(this.last=o,!0)}reset(){this.last=null}};function oo(e){return e==="low"||e==="full"?e:"auto"}function Fa(e){let t=[];e.reducedTransparency===!0&&t.push("reduced-transparency"),typeof e.deviceMemory=="number"&&Number.isFinite(e.deviceMemory)&&e.deviceMemory<=2&&t.push("device-memory"),typeof e.hardwareConcurrency=="number"&&Number.isFinite(e.hardwareConcurrency)&&e.hardwareConcurrency<=4&&t.push("hardware-threads");let n=e.frameMs;return n&&n.length>=2&&n.slice(0,2).every(o=>typeof o=="number"&&Number.isFinite(o)&&o>50)&&t.push("slow-frames"),t}function Ga(e,t={}){let n=oo(e);return n==="low"||n==="full"?n:Fa(t).length?"low":"full"}var Ee,ft=class{constructor(){Fn(this,Ee,!1)}resolve(t,n={}){let o=oo(t);return o!=="auto"?(Ft(this,Ee,!1),o):(Ga("auto",n)==="low"&&Ft(this,Ee,!0),Wt(this,Ee)?"low":"full")}get isLow(){return Wt(this,Ee)}};Ee=new WeakMap;function ro(e){let t={};if(!e)return t;try{typeof e.matchMedia=="function"&&(t.reducedTransparency=!!e.matchMedia("(prefers-reduced-transparency: reduce)").matches)}catch{}let n=e.navigator;return n&&(typeof n.deviceMemory=="number"&&(t.deviceMemory=n.deviceMemory),typeof n.hardwareConcurrency=="number"&&(t.hardwareConcurrency=n.hardwareConcurrency)),t}function ao(e){return e==="scene"||e==="dock"?e:"flat"}function Ua(e){return e==="light"||e==="dark"?e:"auto"}function Ha(e,t,n){if(ao(n!==void 0?n:t?.surface)!=="flat")return"dark";let r=Ua(t?.theme!==void 0?t.theme:t?.ecco_theme);return r==="light"||r==="dark"?r:e?.themes?.darkMode===!1?"light":"dark"}function je(e,t,n){n===null?e.getAttribute(t)!==null&&e.removeAttribute(t):e.getAttribute(t)!==n&&e.setAttribute(t,n)}function io(e,t,n,o){let r=ao(o!==void 0?o:n?.surface),a=Ha(t,n,r);return je(e,"data-ecco-theme",a),je(e,"data-surface",r),je(e,"data-ecco-motion",n?.motion==="off"?"off":null),a}var za=1600;function Va(e,t){return e===!0?"wall":e===!1?"normal":typeof t=="number"&&Number.isFinite(t)&&t>=za?"wall":"normal"}function so(e,t,n){if(t!==!0&&t!==!1&&e.getAttribute("data-surface")==="dock")return e.getAttribute("data-ecco-density")==="wall"?"wall":"normal";let o=Va(t,n);return je(e,"data-ecco-density",o==="wall"?"wall":null),o}function co(e,t){je(e,"data-ecco-perf",t==="low"?"low":"full")}var go="ecco-intel-entities/1",Ka="SHADOW";var se=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",overnight_demand:"sensor.ecco_intel_overnight_demand",export_event:"sensor.ecco_intel_export_event",dump_to_grid:"sensor.ecco_intel_dump_to_grid",predicted_day_load:"sensor.ecco_intel_predicted_day_load",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",predicted_morning_soc:"sensor.ecco_intel_predicted_morning_soc",accuracy:"sensor.ecco_intel_accuracy",data_quality:"sensor.ecco_intel_data_quality",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused",watchdog_fresh:"binary_sensor.ecco_intel_watchdog_fresh"}),ja=Object.freeze(Object.keys(se)),vc=Object.freeze(Object.fromEntries(ja.map(e=>[e,se[e].split(".")[0]]))),Ba=Object.freeze(["PAUSED","SELF_TEST_FAILED","STALE","STARTING","BLOCKED","INSUFFICIENT_DATA","NO_ADVICE","OK"]),Ya=Object.freeze(["STARTING","PAUSED","STALE","SELF_TEST_FAILED"]),Xa=Object.freeze(["OK","BLOCKED","INSUFFICIENT_DATA","NO_ADVICE","WITHHELD"]),lo=Object.freeze(["charge_target","overnight_demand","export_event","dump_to_grid"]),uo=Object.freeze(["predicted_day_load","pv_tomorrow","predicted_morning_soc"]),mo=Object.freeze({charge_target:"%",overnight_demand:"kWh",export_event:"kWh",dump_to_grid:"kWh",predicted_day_load:"kWh",pv_tomorrow:"kWh",predicted_morning_soc:"%"}),qa=Object.freeze(["VERIFIED","VERIFIED_FROM_INTEGRATION"]),po=Object.freeze(["OK","DEGRADED","BLOCKED","UNKNOWN"]),Za=Object.freeze(["OPEN","RECORDED","INVALID"]),ho=Object.freeze({"I-D1":"Canonical soft planning floor","I-D2":"Inverter physical protection level","I-D3":"Battery capacity authority","I-D4":"Capacity mismatch band","I-D5":"Efficiency basis","I-D6":"Advisory freshness limits","I-D7":"Required signals per advisor (retired)","I-D8":"Derived house-load cut-over and pre-fix history","I-D9":"Clock-change night policy"}),_c=Object.freeze(["mode","applies_nothing","contract_version","integration_version","engine_version","kind","status","generated_at","valid_until","next_run_at","blockers","reason_codes","decisions","pause_control","data_quality","tariff","value","plan","self_test","input_ages","last_good","confidence","advice","p10","p90","coverage_7d","n"]),yc=Object.freeze({tariff:Object.freeze(["provenance","window","price_range"]),value:Object.freeze(["range_gbp","assumptions"]),plan:Object.freeze(["precharge_by","headroom_ceiling_pct","reserve_runout_at"]),input_ages:Object.freeze(["name","age_s","limit_s","status"]),last_good:Object.freeze(["generated_at","values"]),blockers:Object.freeze(["code","text"])});var xc=Object.freeze(["schema","simulated","intelligence_controlled_nothing","money_available","totals","days","ready_for_assisted_evidence","uncertainty","days_dropped"]);var P=(e,t)=>e!==null&&typeof e=="object"&&Object.prototype.hasOwnProperty.call(e,t);function k(e,t){return e&&P(e.attributes,t)?e.attributes[t]:void 0}function J(e){if(typeof e=="number")return Number.isFinite(e)?e:null;if(typeof e=="string"&&/^\s*-?\d+(?:\.\d+)?(?:e[-+]?\d+)?\s*$/i.test(e)){let t=Number(e);return Number.isFinite(t)?t:null}return null}function ie(e){if(typeof e!="string"||!/^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(e)||!/(?:Z|[+-]\d{2}:?\d{2})$/.test(e))return null;let t=Date.parse(e);return Number.isFinite(t)?t:null}var Q=e=>typeof e=="string"&&e.length>0,Qa=e=>typeof e=="string"&&e.trim().length>0,tn=e=>Array.isArray(e)?e.filter(Q):[],Ja=e=>!!e&&typeof e.state=="string"&&e.state!=="unavailable"&&e.state!=="unknown";function gt(e){return k(e,"contract_version")===go&&k(e,"mode")===Ka&&k(e,"applies_nothing")===!0}function ei(e){return Ja(e)?!gt(e)||!Qa(k(e,"integration_version"))||k(e,"kind")!=="status"||k(e,"status")!==e.state||!Ba.includes(e.state)?"not_recognised":"":"not_publishing"}function bo(e){return Array.isArray(e)?e.filter(t=>P(t,"code")&&Q(t.code)).map(t=>({code:t.code,text:Q(t.text)?t.text:""})):[]}function fo(e){let t=null,n=null;return Array.isArray(e)&&e.length===2?[t,n]=e:P(e,"min")&&P(e,"max")?[t,n]=[e.min,e.max]:P(e,"low")&&P(e,"high")&&([t,n]=[e.low,e.high]),t=typeof t=="number"?J(t):null,n=typeof n=="number"?J(n):null,t!==null&&n!==null&&t<=n?[t,n]:null}var kc=Object.freeze({OK:Object.freeze({pill:"Advice ready",tone:"ok",title:null,body:null}),NO_ADVICE:Object.freeze({pill:"No advice needed",tone:"ok",title:"No advice this time",body:"ECCO Intelligence ran and has nothing to advise for this period."}),BLOCKED:Object.freeze({pill:"Blocked",tone:"warn",title:"Advice blocked",body:"Battery advice is withheld until the conditions below are met. Nothing is applied either way."}),INSUFFICIENT_DATA:Object.freeze({pill:"Not enough data",tone:"warn",title:"Not enough data yet",body:"ECCO Intelligence does not have enough recent data to advise. Figures appear once it has."}),STALE:Object.freeze({pill:"Stale",tone:"bad",title:"Result is stale",body:"The last result is older than its validity. No figures are shown until a fresh result arrives."}),PAUSED:Object.freeze({pill:"Paused",tone:"idle",title:"Paused",body:"ECCO Intelligence is paused with the ECCO Intel Paused switch. It produces no advice until the switch is off."}),SELF_TEST_FAILED:Object.freeze({pill:"Self-test failed",tone:"bad",title:"Self-test failed",body:"ECCO Intelligence failed its start-up self-test and publishes no advice. The failed checks are listed below."}),STARTING:Object.freeze({pill:"Starting",tone:"idle",title:"Starting",body:"ECCO Intelligence is starting. The first result normally follows within a few minutes."})}),Ec=Object.freeze({not_publishing:Object.freeze({title:"ECCO Intelligence is not publishing.",body:"The status entity is missing, unknown or unavailable."}),not_recognised:Object.freeze({title:"Intelligence output not recognised",body:`This card shows only output of contract ${go} that is marked SHADOW and applies nothing. Nothing from this output is shown.`}),expired:Object.freeze({pill:"Expired",title:"Result expired",body:"This result is past its validity. No figures are shown until a fresh result arrives."}),clock_ahead:Object.freeze({pill:"Not current",title:"Result time is ahead of this device",body:"This result is timed more than 2 minutes after this device's clock, so its validity cannot be checked here. No figures are shown. Check the clock of this device and of Home Assistant."}),watchdog_off:Object.freeze({pill:"Not current",title:"Result not confirmed fresh",body:"The ECCO Intel watchdog in Home Assistant does not see this result as fresh. No figures are shown until it does."})}),Sc=Object.freeze(["expired","clock_ahead","watchdog_off"]),wo=Object.freeze({charge_target:"Next charge target",overnight_demand:"Overnight demand",export_event:"Export event",dump_to_grid:"Dump to Grid",predicted_day_load:"Demand forecast (day)",pv_tomorrow:"Solar tomorrow",predicted_morning_soc:"Predicted morning battery"}),ti=Object.freeze({OK:"",BLOCKED:"Blocked",INSUFFICIENT_DATA:"Not enough data",NO_ADVICE:"No advice",WITHHELD:"Withheld"}),Be=Object.freeze({noAdvice:"No advice",notAvailable:"Not available",updating:"Updating",shadowAdvice:"shadow advice, not applied",predicted:"predicted",tariffNotVerified:"Tariff not verified",tariffFormat:"given, in a format this card does not read",history:"History: last good result",historyNote:"Not current advice. Shown for reference only; nothing here is applied.",drill:"Details",reasons:"Reasons",confidence:"Confidence",blocked:"Blocked conditions",decisions:"Open decisions",accuracy:"Recent accuracy",inputs:"Input ages",dataQuality:"Data quality",selfTest:"Self-test checks",watchdog:"Watchdog",pause:"Pause",pauseHint:"change it with the Pause tile",pauseOnNotYet:"The pause is on; the next result will be PAUSED.",pauseMissing:"The integration cannot see the pause helper (PAUSE_CONTROL_MISSING): install the ECCO Intelligence package.",none:"none",integration:"Integration",notCurrent:"not current: shown only with a result inside its validity",seeDetails:"(see Details for the conditions)"});function ni(e,t,n,o,r){let a={key:e,label:wo[e],unit:mo[e],recognised:!1,status:null,value:null,band:null,confidence:null,blockers:[],reasons:[],advice:null,validMs:null,note:""};if(!t||!gt(t)||k(t,"kind")!==e||!Xa.includes(k(t,"status")))return a.note=Be.notAvailable,a;if(a.recognised=!0,a.status=k(t,"status"),a.confidence=Q(k(t,"confidence"))?k(t,"confidence"):null,a.blockers=bo(k(t,"blockers")),a.reasons=tn(k(t,"reason_codes")),a.status!=="OK")return a.note=ti[a.status],a;let s=ie(k(t,"valid_until")),c=J(t.state);if(!o.allowed||k(t,"generated_at")!==o.generatedAt)return a.note=o.allowed?Be.updating:Be.noAdvice,a;if(c===null||s===null||r>s)return a.note=Be.notAvailable,a;a.value=c,a.validMs=s;let l=J(k(t,"p10")),d=J(k(t,"p90"));typeof k(t,"p10")=="number"&&typeof k(t,"p90")=="number"&&l!==null&&d!==null&&l<=d&&(a.band=[l,d]);let u=k(t,"advice");return a.advice=u!==null&&typeof u=="object"&&!Array.isArray(u)?u:null,a}function vo(e,t=se,n=Date.now()){let o=e||{},r=o[t.status],a={kind:"",status:null,nowMs:n,watchdog:"missing",paused:"missing"},s=o[t.watchdog_fresh];a.watchdog=s?s.state==="on"?"on":s.state==="off"?"off":"unknown":"missing";let c=o[t.paused];a.paused=c?c.state==="on"?"on":c.state==="off"?"off":"unknown":"missing";let l=ei(r);if(l)return a.kind=l,a;a.status=r.state,a.kind=Ya.includes(r.state)?"null":"live",a.generatedAt=k(r,"generated_at"),a.genMs=ie(a.generatedAt),a.validMs=ie(k(r,"valid_until")),a.nextMs=ie(k(r,"next_run_at")),a.integrationVersion=k(r,"integration_version"),a.engineVersion=Q(k(r,"engine_version"))?k(r,"engine_version"):"",a.blockers=bo(k(r,"blockers")),a.reasons=tn(k(r,"reason_codes")),a.pauseControl=Q(k(r,"pause_control"))?k(r,"pause_control"):null;let d=k(r,"decisions");a.decisions=Object.keys(ho).map(y=>({label:y,title:ho[y],status:P(d,y)&&Za.includes(d[y])?d[y]:"UNKNOWN"})),a.expired=a.kind==="live"&&a.validMs!==null&&n>a.validMs,a.clockAhead=a.kind==="live"&&a.genMs!==null&&a.genMs>n+12e4,a.withheld=a.kind!=="live"?"":a.expired?"expired":a.clockAhead?"clock_ahead":a.watchdog==="off"?"watchdog_off":"";let u={allowed:a.kind==="live"&&a.withheld===""&&a.validMs!==null&&a.genMs!==null,generatedAt:a.generatedAt};a.numbersAllowed=u.allowed,a.items=[...lo,...uo].map(y=>ni(y,o[t[y]],a.status,u,n));let g=(y=>a.items.find(T=>T.key===y))("charge_target").value!==null;if(a.kind==="null"){let y=k(r,"last_good"),T=P(y,"values")&&y.values&&typeof y.values=="object"?y.values:{},W=[...lo,...uo].filter(D=>P(T,D)&&typeof T[D]=="number"&&J(T[D])!==null).map(D=>({key:D,label:wo[D],unit:mo[D],value:T[D]}));a.lastGood=P(y,"generated_at")&&ie(y.generated_at)!==null&&W.length?{genMs:ie(y.generated_at),rows:W}:null;let ne=k(r,"self_test");return a.selfTest=ne&&typeof ne=="object"&&!Array.isArray(ne)?Object.keys(ne).filter(D=>Q(ne[D])).map(D=>({code:D,result:ne[D]})):[],a}let h=k(r,"tariff"),b=P(h,"provenance")&&Q(h.provenance)?h.provenance:null;if(a.tariff={verified:qa.includes(b),provenance:b,window:null,windowRaw:!1,price:null},a.tariff.verified&&u.allowed){let y=P(h,"window")?h.window:null,T=Array.isArray(y)&&y.length===2?y:P(y,"start")&&P(y,"end")?[y.start,y.end]:null,W=T?T.map(ie):null;W&&W[0]!==null&&W[1]!==null&&W[0]<W[1]?a.tariff.window=W:a.tariff.windowRaw=y!=null,a.tariff.price=P(h,"price_range")?fo(h.price_range):null}let w=k(r,"value"),N=P(w,"range_gbp")?fo(w.range_gbp):null,x=P(w,"assumptions")?Q(w.assumptions)?[w.assumptions]:tn(w.assumptions):[];a.value=a.tariff.verified&&u.allowed&&g&&N&&x.length?{range:N,assumptions:x}:null;let A=k(r,"plan");if(a.plan=null,u.allowed&&g&&A&&typeof A=="object"){let y=P(A,"precharge_by")?ie(A.precharge_by):null,T=P(A,"headroom_ceiling_pct")&&typeof A.headroom_ceiling_pct=="number"?J(A.headroom_ceiling_pct):null,W=P(A,"reserve_runout_at")?ie(A.reserve_runout_at):null;(y!==null||T!==null||W!==null)&&(a.plan={precharge:y,headroom:T,runout:W})}let S=o[t.data_quality],z=S&&gt(S)&&k(S,"generated_at")===a.generatedAt&&po.includes(S.state)?S.state:k(r,"data_quality");a.dataQuality=po.includes(z)?z:"UNKNOWN";let te=u.allowed?k(r,"input_ages"):null;a.inputAges=Array.isArray(te)?te.filter(y=>P(y,"name")&&Q(y.name)).map(y=>({name:y.name,age:typeof y.age_s=="number"?J(y.age_s):null,limit:typeof y.limit_s=="number"?J(y.limit_s):null,status:Q(y.status)?y.status:"unknown"})):[];let Y=o[t.accuracy];if(a.accuracy=null,u.allowed&&Y&&gt(Y)&&k(Y,"status")===a.status&&k(Y,"generated_at")===a.generatedAt){let y=J(Y.state),T=typeof k(Y,"coverage_7d")=="number"?J(k(Y,"coverage_7d")):null,W=Number.isInteger(k(Y,"n"))?k(Y,"n"):null;(y!==null||T!==null||W!==null)&&(a.accuracy={mae:y,coverage:T,n:W})}return a}var en=Object.freeze({title:"Advice versus reality (Ghost)",banner:"SIMULATION. Intelligence controlled nothing: the real battery did what it did. The Ghost replays the recorded week as if the advice had been followed. It is evidence for the assisted-mode decision, not a decision.",unavailable:"Ghost not available",insufficient:"The Ghost has too little usable recorded data yet to compare a week. Nothing is compared and nothing is applied.",scoreboard:"Week scoreboard",scoreMoney:"Ghost minus actual per day, net before battery wear, closing battery stock valued (pence). Ahead means the Ghost would have done better; behind means worse.",noMoney:"Behaviour only, no money (no verified tariff)",scoreBehaviour:"No verified tariff, so there is no money anywhere here: behaviour only. Each bar is the extra grid import of the Ghost against the real day (kWh).",ahead:"ahead",behind:"behind",level:"level",headline:"Whole week, Ghost minus actual",noiseWithin:"Within the noise: this difference is no bigger than the model's own uncertainty, so it shows no real gain or loss.",noiseOutside:"Larger than the model's own uncertainty, but still a simulation on recorded hourly data.",noiseTitle:"How sure is the number",baseline:"No-advice model baseline",baselineNote:"how far the Ghost is from reality with no advice at all (0 means the recorded flows replay exactly)",rules:"Closing battery stock valued two ways",rulesNote:"the less favourable to the Ghost is used",eff:"If the battery round-trip efficiency were",socTitle:"Battery low point",actual:"actual",ghost:"Ghost",reserve:"reserve",breach:"Ghost went BELOW the reserve",noBreach:"Ghost stayed at or above the reserve",advice:"Advice",followed:"followed",notFollowed:"not followed",noAdvice:"no advice recorded",evidence:"Evidence for the assisted decision",decides:"This decides nothing. Whether to move to assisted mode stays the owner's decision.",quality:"Data quality",noFlags:"no data-quality flags",dropped:"older days left out to keep the summary small"}),Ac=Object.freeze({BLOCKED:"the advice was blocked (nothing to follow)",FALLBACK_EXCLUDED:"it was only a conservative fallback, which the Ghost leaves out",NO_WINDOW:"it had no time window, so the Ghost could not act on it",NO_TARGET:"it had no target level",NOT_ADVISABLE:"it advised against exporting",WINDOW_SHORTER_THAN_SLOT:"its window was shorter than half an hour, so it reached no hourly slot"}),Mc=Object.freeze({missing_hour:"hours missing",missing_energy:"hours with a missing energy reading",negative_energy:"hours with a negative energy reading",flagged_energy:"hours with a stalled or implausible reading",missing_soc:"hours with no battery level"});var Tc=Object.freeze({ahead:Object.freeze({glyph:"\u25B2",word:en.ahead,cls:"tone-ok"}),behind:Object.freeze({glyph:"\u25BC",word:en.behind,cls:"tone-bad"}),level:Object.freeze({glyph:"=",word:en.level,cls:"tone-idle"})}),Nc=Object.freeze(["minus","base","plus"]);function mt(e){return(Math.round(e)%1440+1440)%1440}function Oe(e,t){return mt(t-e)}function nn(e){let t=mt(e),n=o=>(o<10?"0":"")+o;return n(Math.floor(t/60))+":"+n(t%60)}function on(e){return Number.isInteger(e)&&e>=0&&e<1440&&e%5===0}var oi=Object.freeze({changeAtMin:0,deltaMin:0});var Rc=Object.freeze({owner:3,intelligence:2,native:1});var _=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),_o={"charge.targetSoc":{label:"Charge target",unit:"%",min:_.chargeTargetMin,max:_.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:_.bufferMin,max:_.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:_.chargePowerMin,max:_.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:_.stopSocMin,max:_.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:_.exportPowerMin,max:_.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:_.exportDurationMin,max:_.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:_.reserveMin,max:_.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:_.reserveMin,max:_.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},ri=Object.freeze(Object.keys(_o));function rn(e){if(!Array.isArray(e)||e.length!==_.slots)return{ok:!1,why:"the table does not have six slots"};for(let n of e){if(!n||!on(n.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(n.source!=="Grid"&&n.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(n.powerW)||!Number.isFinite(n.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let t=0;for(let n=0;n<_.slots;n++){let o=e[n].startMin,r=e[(n+1)%_.slots].startMin,a=Oe(o,r);if(a<_.minSlotMin)return{ok:!1,why:"slot "+(n+1)+" is shorter than 5 minutes"};t+=a}return t!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}var Fc=1440/5;var an=["hold_battery","skip_tonight","prepare_power_cut"];var Xe={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},ko=Object.freeze({hold_battery:Xe.hold_cap.max,skip_tonight:Xe.skip_cap.max,prepare_power_cut:Xe.cut_cap.max}),Eo=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"}),ii=[{key:"minExpiryMin",bound:"min_expiry",label:"Shortest allowed override"},{key:"holdDefaultMin",bound:"hold_default",label:"Hold battery default"},{key:"holdCapMin",bound:"hold_cap",label:"Hold battery maximum"},{key:"skipUntilMin",bound:"skip_until",label:"Skip tonight ends at"},{key:"skipCapMin",bound:"skip_cap",label:"Skip tonight maximum"},{key:"cutDefaultMin",bound:"cut_default",label:"Prepare for power cut default"},{key:"cutCapMin",bound:"cut_cap",label:"Prepare for power cut maximum"},{key:"cutReservePct",bound:"cut_reserve",label:"Power-cut reserve"}];function si(e){if(typeof e!="number"||!Number.isFinite(e)||e<0)return"unknown";let t=Math.round(e);if(t<60)return t+" min";let n=Math.floor(t/1440),o=Math.floor((t-n*1440)/60),r=t%60,a=[];return n>0&&a.push(n+(n===1?" day":" days")),o>0&&a.push(o+" h"),r>0&&a.push(r+" min"),a.join(" ")}function xo(e,t){if(e.bound==="skip_until")return nn(t);let n=Xe[e.bound];return n.unit==="min"?si(t):t+" "+n.unit}function ci(e,t,n){let o=Xe[e.bound];return typeof t!="number"||!Number.isFinite(t)?(n.push(e.label+" is not set or cannot be read."),null):Number.isInteger(t)?t<o.min?(n.push(e.label+" must be at least "+xo(e,o.min)+"."),null):t>o.max?(n.push(e.label+" can be at most "+xo(e,o.max)+"."),null):(t-o.min)%o.step!==0?(n.push(e.label+" moves in steps of "+o.step+(o.unit==="%"?" %":" min")+"."),null):t:(n.push(e.label+" must be a whole number."),null)}function sn(e,t={}){if(e==null||typeof e!="object")return{ok:!1,reasons:["No override limits are configured, so no override can be started."],codes:["POLICY_UNCONFIRMED"]};let n=[],o=[];e.confirmed!==!0&&n.push("The owner has not confirmed the override limits (the switch is off or cannot be read), so no override can be started.");let r={};for(let u of ii){let p=ci(u,e[u.key],n);p!==null&&(r[u.key]=p)}let a=r.minExpiryMin,s=(u,p,g)=>{a!==void 0&&p!==void 0&&p<a&&n.push(u+" default is shorter than the shortest allowed override."),p!==void 0&&g!==void 0&&p>g&&n.push(u+" default is longer than its maximum.")};s("Hold battery",r.holdDefaultMin,r.holdCapMin),s("Prepare for power cut",r.cutDefaultMin,r.cutCapMin),a!==void 0&&r.skipCapMin!==void 0&&r.skipCapMin<a&&n.push("Skip tonight maximum is shorter than the shortest allowed override.");let c=r.cutReservePct;c!==void 0&&(c<_.reserveMin||c>_.reserveMax)&&n.push("The power-cut reserve must be "+_.reserveMin+"-"+_.reserveMax+" %.");let l=t.currentReservePct;if(typeof l=="number"&&Number.isFinite(l)?c!==void 0&&c<l&&n.push("The power-cut reserve ("+c+" %) is below the current backup reserve ("+l+" %); it would not raise anything."):o.push("The current backup reserve is not known, so the power-cut reserve cannot be compared with it here. An override can only raise a reserve."),n.length>0){let u=[];return e.confirmed!==!0&&u.push("POLICY_UNCONFIRMED"),n.length>u.length&&u.push("POLICY_INVALID"),{ok:!1,reasons:n,codes:u}}return{ok:!0,config:Object.freeze({minExpiryMin:r.minExpiryMin,holdDefaultMin:r.holdDefaultMin,holdCapMin:r.holdCapMin,skipUntilMin:r.skipUntilMin,skipCapMin:r.skipCapMin,cutDefaultMin:r.cutDefaultMin,cutCapMin:r.cutCapMin,cutReservePct:r.cutReservePct}),warnings:o}}var li=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and Gentle charge start (the inverter's own charging is unchanged), then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],Bc=Object.freeze(li.map(e=>Object.freeze({...e})));var di=60,sl=Object.freeze({targetMin:10,targetMax:100,bufferMin:_.bufferMin,bufferMax:_.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),ui="max_charge_power_effective",cl=Object.freeze({name:ui,kind:"SETPOINT_BOUND",authoritativeW:_.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var ll=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:_.chargePowerMin,maxW:_.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:_.chargePowerMin,maxW:_.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:_.chargePowerMin,maxW:_.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:_.chargePowerMin,maxW:_.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var pi=Object.freeze({stepW:100,minW:_.chargePowerMin,hardMaxW:_.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:_.chargePowerMax,setpointOvershoot:1}),dl=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),hi=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),So={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function fi(){let e={},t={...pi,...hi,targetSocPct:"owner setting",bufferMin:di,gridImportLimitW:"owner setting or unknown"};for(let n of Object.keys(So)){let o=So[n];e[n]=Object.freeze({kind:o[0],value:t[n],replacedBy:o[1]})}return Object.freeze(e)}var ul=fi(),pl=2*1440;var Ol=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),gi=6,mi=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,bi=/^(\d{2}):(\d{2})$/;function Se(e,t){if(!t)return null;let n=e[t]?.state;return typeof n!="string"||n===""||n==="unavailable"||n==="unknown"?null:n}function V(e,t){let n=Se(e,t);if(n===null)return null;let o=n.trim();if(!mi.test(o))return null;let r=Number(o);return Number.isFinite(r)?r:null}function wi(e){if(e===null)return null;let t=bi.exec(e.trim());if(!t)return null;let n=Number(t[1]),o=Number(t[2]);return n>23||o>59?null:n*60+o}function cn(e,t){let n=`sensor.${e}_ecco_timezone${t}_`;return{time:`${n}time`,power:`${n}power`,soc:`${n}soc`,charge:`${n}charge`}}function Ao(e,t){let n=[],o=[];for(let a=1;a<=gi;a++){let s=cn(t,a),c=wi(Se(e,s.time)),l=V(e,s.power),d=V(e,s.soc),u=Se(e,s.charge),p=[];c===null&&p.push("start time"),l===null&&p.push("power"),d===null&&p.push("target SOC"),u!=="Grid"&&u!=="None"&&p.push("charge source"),p.length?o.push("slot "+a+" "+p.join(", ")):n.push({startMin:c,powerW:l,targetSoc:d,source:u})}if(o.length)return{table:null,reason:"The six TOU slots cannot all be read ("+o.join("; ")+"), so no comparison is possible."};let r=rn(n);return r.ok?{table:n,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+r.why+"), so no comparison is made."}}var F={confirmed:"input_boolean.ecco_plan_overrides_enabled",revision:"input_number.ecco_plan_revision",min_expiry:"input_number.ecco_plan_policy_min_expiry",hold_default:"input_number.ecco_plan_policy_hold_default",hold_cap:"input_number.ecco_plan_policy_hold_cap",skip_until:"input_datetime.ecco_plan_policy_skip_until",skip_cap:"input_number.ecco_plan_policy_skip_cap",cut_default:"input_number.ecco_plan_policy_cut_default",cut_cap:"input_number.ecco_plan_policy_cut_cap",cut_reserve:"input_number.ecco_plan_policy_cut_reserve",hold_battery_start:"input_datetime.ecco_plan_override_hold_battery_start",hold_battery_expires:"input_datetime.ecco_plan_override_hold_battery_expires",skip_tonight_start:"input_datetime.ecco_plan_override_skip_tonight_start",skip_tonight_expires:"input_datetime.ecco_plan_override_skip_tonight_expires",prepare_power_cut_start:"input_datetime.ecco_plan_override_prepare_power_cut_start",prepare_power_cut_expires:"input_datetime.ecco_plan_override_prepare_power_cut_expires",prepare_power_cut_reserve:"input_number.ecco_plan_override_prepare_power_cut_reserve",hold_battery_expires_epoch:"input_number.ecco_plan_override_hold_battery_expires_epoch",skip_tonight_expires_epoch:"input_number.ecco_plan_override_skip_tonight_expires_epoch",prepare_power_cut_expires_epoch:"input_number.ecco_plan_override_prepare_power_cut_expires_epoch"},vi=/^(\d{2}):(\d{2})(?::(\d{2}))?$/,_i=/^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):\d{2}$/;function yi(e){if(e===null)return null;let t=vi.exec(e.trim());if(!t)return null;let n=Number(t[1]),o=Number(t[2]),r=t[3]===void 0?0:Number(t[3]);return n>23||o>59||r>59?null:n*60+o+r/60}function xi(e,t){let n=Se(e,t);return n==="on"?!0:n==="off"?!1:null}function Mo(e,t,n){let o=Se(e,t);if(o===null)return{ok:!1,reason:n+" cannot be read."};let r=_i.exec(o.trim());if(!r)return{ok:!1,reason:n+" is not a date and time."};let a=e[t]?.attributes?.timestamp;return typeof a!="number"||!Number.isFinite(a)?{ok:!1,reason:n+" has no timestamp, so its moment cannot be placed."}:{ok:!0,min:Math.round(a/60),text:r[1]+" "+r[2]+":"+r[3]}}var To=4102444800,ki="Held through the absolute epoch record: the date-and-time record does not show it running (it reads earlier, has ended or cannot be read). Home Assistant follows the later of the two.",Ei="A record of this override cannot be read here, so it is not shown as ended. Home Assistant keeps the hold, and any raised reserve, until a cancel settles it.",Si="This record is not trusted here (see the problem listed), but Home Assistant keeps the hold, and any raised reserve, while it runs. A cancel ends it.";function Ai(e){let t=Math.floor(e/1440),n=e-t*1440,o=t+719468,r=Math.floor(o/146097),a=o-r*146097,s=Math.floor((a-Math.floor(a/1460)+Math.floor(a/36524)-Math.floor(a/146096))/365),c=a-(365*s+Math.floor(s/4)-Math.floor(s/100)),l=Math.floor((5*c+2)/153),d=c-Math.floor((153*l+2)/5)+1,u=l<10?l+3:l-9,p=s+r*400+(u<=2?1:0),g=h=>(h<10?"0":"")+h;return p+"-"+g(u)+"-"+g(d)+" "+g(Math.floor(n/60))+":"+g(n%60)}function Mi(e,t,n){if(e[t]===void 0)return{ok:!1,absent:!0,reason:n+" absolute expiry record is not installed."};let o=V(e,t);if(o===null)return{ok:!1,reason:n+" absolute expiry record cannot be read."};if(o<0||o>To)return{ok:!1,reason:n+" absolute expiry record is not a time between 0 and "+To+" seconds."};let r=Math.ceil(o/60);return{ok:!0,min:r,text:Ai(r)+" UTC"}}function Ti(e,t,n){if(e.ok&&t.ok){let o=t.min>e.min,r=o?t.min:e.min;return{read:r>n?"active":"cleared",endMin:r,endFrom:o?"epoch":"datetime"}}return e.ok&&!t.ok&&"absent"in t?{read:e.min>n?"active":"cleared",endMin:e.min,endFrom:"datetime"}:e.ok&&e.min>n?{read:"active",endMin:e.min,endFrom:"datetime"}:t.ok&&t.min>n?{read:"active",endMin:t.min,endFrom:"epoch"}:{read:"unreadable",endMin:null,endFrom:null}}function Ni(e,t,n){let o=[],r=[];if(t===null)return n.push("The current time is not known, so stored override records cannot be judged."),{rows:o,records:r};let a=[];for(let s of an){let c=Eo[s],l=F[s+"_start"],d=F[s+"_expires"],u=F[s+"_expires_epoch"],p=Mo(e,d,c+" expiry"),g=Mi(e,u,c);p.ok||n.push(p.reason),g.ok||("absent"in g?a.push(c):n.push(g.reason));let h=Ti(p,g,t),b=h.endFrom==="epoch"&&g.ok?g.text:p.ok?p.text:null,w=null;if(h.read==="active"&&h.endMin!==null){let N=h.endMin,x=Mo(e,l,c+" start");if(!x.ok)n.push(x.reason+" The record is not trusted.");else{let A=N-x.min;if(!(A>0))n.push(c+" starts at or after its expiry. The record is not trusted.");else if(A>ko[s])n.push(c+" lasts longer than its hard ceiling. The record is not trusted.");else{let S={kind:s,startedAtMin:x.min,expiresAtMin:N},z=!0;if(s==="prepare_power_cut"){let te=V(e,F.prepare_power_cut_reserve);te===null||!Number.isInteger(te)||te<_.reserveMin||te>_.reserveMax?(n.push(c+" has no readable reserve inside "+_.reserveMin+"-"+_.reserveMax+" %. The record is not trusted."),z=!1):S.reservePct=te}z&&(w={override:S,label:c,expiresText:b??"",remainingMin:Math.max(1,N-t),note:h.endFrom==="epoch"?ki:""})}}}w&&o.push(w),r.push({kind:s,label:c,read:h.read,endMin:h.endMin,endText:h.endMin===null?null:b,note:w?w.note:h.read==="active"?Si:h.read==="unreadable"?Ei:"",epochMissing:!g.ok&&"absent"in g})}return a.length>0&&n.push("The absolute expiry record of "+a.join(", ")+" is not installed (an older helper package), so "+(a.length===1?"it is":"they are")+" judged by the date-and-time record only."),{rows:o,records:r}}function Oi(e){let t=V(e,F.revision);return t===null?{known:!1,value:null,reason:"The stored plan revision cannot be read."}:!Number.isInteger(t)||t<0?{known:!1,value:null,reason:"The stored plan revision is not a whole number."}:{known:!0,value:t,reason:""}}function No(e,t,n,o=null){let r=Object.values(F),a=r.filter(b=>e[b]===void 0);if(a.length===r.length)return null;let s=xi(e,F.confirmed),c={confirmed:s,minExpiryMin:V(e,F.min_expiry),holdDefaultMin:V(e,F.hold_default),holdCapMin:V(e,F.hold_cap),skipUntilMin:yi(Se(e,F.skip_until)),skipCapMin:V(e,F.skip_cap),cutDefaultMin:V(e,F.cut_default),cutCapMin:V(e,F.cut_cap),cutReservePct:V(e,F.cut_reserve)},l=sn(c,{currentReservePct:n}),d=sn(c),u=[],{rows:p,records:g}=Ni(e,t,u),h=g.filter(b=>b.read!=="cleared"&&!p.some(w=>w.override.kind===b.kind));return{missing:a,confirmed:s,policy:l,startPolicy:d,socPct:o,revision:Oi(e),active:p,records:g,held:h,problems:u,nowMin:t}}var Ci="weather/subscribe_forecast",Ii="recorder/statistics_during_period";function Co(e){return e!==null&&typeof e=="object"&&typeof e.subscribeMessage=="function"&&typeof e.sendMessagePromise=="function"}var Oo=new WeakMap;function Io(e){if(!Co(e))return null;let t=Oo.get(e);return t||(t=Ri(e),Oo.set(e,t)),t}function Ri(e){if(!Co(e))return null;let t=e;return{async subscribeForecast(n,o,r){let a=await t.subscribeMessage(s=>{let c=s!==null&&typeof s=="object"?s.forecast:void 0;r(Array.isArray(c)?c.filter(l=>l!==null&&typeof l=="object"):[])},{type:Ci,entity_id:n,forecast_type:o});return()=>{try{let s=a();s&&typeof s.catch=="function"&&s.catch(()=>{})}catch{}}},async hourlyStatistics(n,o,r){let a=await t.sendMessagePromise({type:Ii,start_time:new Date(o).toISOString(),end_time:new Date(r).toISOString(),statistic_ids:[n],period:"hour",types:["change"],units:{energy:"kWh"}}),s=a!==null&&typeof a=="object"?a[n]:void 0;return Array.isArray(s)?s:[]}}}var O="ecco-strategy-card",Ro=["both","today","tomorrow","tomorrow-dock"],Pi=["production","geek"],Di=["gentle_active","free_power_active","dump_active","gentle_status","gentle_auto_inputs","gentle_target","gentle_target_basis","gentle_automation","gentle_unattended","gentle_readiness","gentle_readiness_held","gentle_scheduler","plan_export_hold","free_power_armed","free_power_start","free_power_duration","free_power_power","dump_armed","dump_start","dump_duration","dump_power","dump_stop_soc","solar_today","solar_tomorrow","solcast_today","solcast_tomorrow","weather","energy_battery_charge_today","energy_grid_import_today","energy_pv_today","battery_time_to_reserve","tariff_band","import_rate","tariff_ready","next_day_min_rate","next_day_max_rate","today_cheap_rate","today_peak_rate"],$i=/^[a-z0-9_]+\.[a-z0-9_]+$/,Li=/^[a-z0-9_]+$/,Wi=/^\/[A-Za-z0-9_\-./]*$/,Fi=new Set(["type","view","mode","surface","theme","ecco_theme","perf","motion","wall","advice_bar","status_line","link","plan","entities","grid_options"]);function Po(e){if(e===null||typeof e!="object"||Array.isArray(e))throw new Error(`${O}: invalid configuration`);let t=e;for(let b of Object.keys(t))if(!Fi.has(b))throw new Error(`${O}: ${b} is not a known option`);let n=t.view===void 0?"both":t.view;if(!Ro.includes(n))throw new Error(`${O}: view must be one of ${Ro.join(", ")}`);let o=t.mode===void 0?"production":t.mode;if(!Pi.includes(o))throw new Error(`${O}: mode must be production or geek`);let r=t.surface===void 0?"flat":t.surface;if(r!=="flat"&&r!=="dock"&&r!=="scene")throw new Error(`${O}: surface must be flat, dock or scene`);let a=t.theme!==void 0?t.theme:t.ecco_theme!==void 0?t.ecco_theme:"auto";if(a!=="auto"&&a!=="light"&&a!=="dark")throw new Error(`${O}: theme must be auto, light or dark`);let s=t.perf===void 0?"auto":t.perf;if(s!=="auto"&&s!=="low"&&s!=="full")throw new Error(`${O}: perf must be auto, low or full`);let c=t.motion===void 0?"auto":t.motion;if(c!=="auto"&&c!=="off")throw new Error(`${O}: motion must be auto or off`);let l=t.wall===void 0?null:t.wall;if(l!==null&&typeof l!="boolean")throw new Error(`${O}: wall must be true or false`);let d=t.advice_bar===void 0?n==="both":t.advice_bar;if(typeof d!="boolean")throw new Error(`${O}: advice_bar must be true or false`);let u=t.status_line===void 0?n==="both"||o==="geek":t.status_line;if(typeof u!="boolean")throw new Error(`${O}: status_line must be true or false`);let p=t.link===void 0||t.link===null?null:t.link;if(p!==null&&(typeof p!="string"||!Wi.test(p)||p.includes("..")))throw new Error(`${O}: link must be a dashboard path such as /dashboard-production/intelligence`);let g=null;if(t.plan!==void 0&&t.plan!==null){if(typeof t.plan!="object"||Array.isArray(t.plan))throw new Error(`${O}: plan must be a mapping`);for(let w of Object.keys(t.plan))if(w!=="entity_prefix")throw new Error(`${O}: plan.${w} is not a known option`);let b=t.plan.entity_prefix;if(b!=null){if(typeof b!="string"||!Li.test(b))throw new Error(`${O}: plan.entity_prefix must be the dongle's device name (the text before the sensor name in its entity ids)`);g=b}}let h={};if(t.entities!==void 0&&t.entities!==null){if(typeof t.entities!="object"||Array.isArray(t.entities))throw new Error(`${O}: entities must be a mapping`);for(let[b,w]of Object.entries(t.entities)){if(!Di.includes(b))throw new Error(`${O}: entities.${b} is not a known entity key`);if(!(w==null||w==="")){if(typeof w!="string"||!$i.test(w))throw new Error(`${O}: entities.${b} must be an entity id`);h[b]=w}}}return Object.freeze({type:typeof t.type=="string"?t.type:`custom:${O}`,view:n,mode:o,surface:r,theme:a,perf:s,motion:c,wall:l,advice_bar:d,status_line:u,link:p,entity_prefix:g,entities:Object.freeze(h)})}function Do(e){return Object.values(e.entities).filter(t=>typeof t=="string")}var $o=e=>/^[\x20-\x7e]*$/.test(e);function me(e,t=200){let n=String(e??"").replace(/[^\x20-\x7e]/g," ").replace(/\s+/g," ").trim();return n.length>t?`${n.slice(0,Math.max(0,t-3))}...`:n}var le={measured:"Measured",reported:"Reported",setting:"Setting",estimate:"Estimate",forecast:"Forecast"};var Gi="no reading available";function dn(e,t,n,o,r){return{n:e,unit:t,state:n,reason:o,text:r,hasValue:n==="known"||n==="estimate"||n==="stale"}}var Lo=(e,t)=>t?`${e} ${t}`:e;function ce(e,t=""){return dn(e,t,"known","",Lo(e,t))}function G(e,t={}){let n=me(e,180)||Gi,o=t.dashes?"--":"Not available";return dn(o,"",t.state==="unknown"?"unknown":"unavailable",n,`${o}: ${n}`)}function bt(e){return e.hasValue?dn(e.n,e.unit,"estimate","",`about ${Lo(e.n,e.unit)}`):e}var wt=e=>typeof e=="number"&&Number.isFinite(e);function Wo(e,t={}){if(!wt(e))return G(t.reason??"no power reading",t);let n=t.abs?Math.abs(e):e;if(Math.round(Math.abs(n))>=1e3){let r=(n/1e3).toFixed(1);return ce(r==="-0.0"?"0.0":r,"kW")}let o=Math.round(n);return ce(String(Object.is(o,-0)?0:o),"W")}function Fo(e,t={}){let n=t.min??0,o=t.max??100;if(!wt(e))return G(t.reason??"no percentage reading",t);if(e<n||e>o)return G(t.reason??"the reading is out of range",t);let r=t.digits??0,a=e.toFixed(r);return ce(a==="-0"||/^-0\.0+$/.test(a)?a.slice(1):a,"%")}function vt(e,t={}){if(!wt(e)||e<0)return G(t.reason??"no duration available",t);let n=Math.round(e);if(n<60)return ce(String(n),"min");let o=Math.floor(n/60),r=n%60;return ce(r===0?`${o} h`:`${o} h ${r} min`)}function Go(e,t={}){return!wt(e)||e<0?G(t.reason??"no rate available",t):ce(`${e.toFixed(2)}p`)}var Ui=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;function Ce(e,t){if(!t)return{id:null,status:"unconfigured",state:null,attrs:{}};let n=e[t],o=n?.state,r=n&&n.attributes&&typeof n.attributes=="object"?n.attributes:{};return typeof o!="string"?{id:t,status:"missing",state:null,attrs:r}:o===""?{id:t,status:"empty",state:null,attrs:r}:o==="unavailable"?{id:t,status:"unavailable",state:null,attrs:r}:o==="unknown"?{id:t,status:"unknown",state:null,attrs:r}:{id:t,status:"ok",state:o,attrs:r}}function U(e,t){let n=Ce(e,t);return n.status==="ok"?n.state:null}function $(e,t){let n=U(e,t)?.trim();if(n===void 0||!Ui.test(n))return null;let o=Number(n);return Number.isFinite(o)?o:null}function de(e,t){let n=U(e,t);return n==="on"?!0:n==="off"?!1:null}function m(e,t){return e.replace(/\{([a-zA-Z0-9_]+)\}/g,(n,o)=>Object.prototype.hasOwnProperty.call(t,o)?String(t[o]):n)}var i={name:"Strategy",day:{today:"Today",tomorrow:"Tomorrow"},dayWord:{today:"today",tomorrow:"tomorrow"},pill:{advice:"Advice only",running:"Running now",armed:"Armed"},adviceBar:"Advice only: ECCO shows this and applies nothing.",adviceBarLabel:"Advice only",status:{intelligence:"Intelligence",qualityLabel:"Data quality",updated:"Updated {time}",updatedStale:"Last result {time}, out of date",noResult:"No result yet",word:{ok:"OK",okNothing:"OK, nothing to advise",blocked:"Blocked",noData:"Not enough data",starting:"Starting",stale:"Out of date",paused:"Paused",failed:"Self-test failed",notPublishing:"Not publishing",notRecognised:"Not recognised"},quality:{OK:"OK",DEGRADED:"Degraded",BLOCKED:"Blocked",UNKNOWN:"Unknown"}},state:{idle:{headline:"No change planned for {day}.",detail:"ECCO Intelligence has nothing to advise for this period."},planned:{headline:"{Day}: charge to {target} % in {from} to {to}.",headlineNoWindow:"{Day}: charge to {target} %.",dock:"Charge to {target} % in {from} to {to}",dockNoWindow:"Charge to {target} %",detailNoWindow:"The charging window cannot be read right now, so no time is shown.",expected:"Expected: {parts}.",partImport:"grid import {x} kWh",partSolar:"solar {x} kWh",partSolarUncorrected:"solar {x} kWh (weather services, not corrected)",actual:"The Gentle card shows what will actually run.",agree:"Intelligence suggests {advice} %. Your Gentle target is {target} %, so they agree.",usesYours:"Intelligence suggests {advice} %. Gentle will use your {target} %.",ifGentleRuns:"Intelligence suggests {advice} %. Your Gentle target is {target} %, used only if Gentle runs.",usesAdvice:"Intelligence suggests {advice} %. Gentle will use the advice, {used} %.",usesClamped:"Intelligence suggests {advice} %. Gentle will use {used} %, the advice kept inside your limits.",usesYoursFallback:"Intelligence suggests {advice} %. The advice cannot be used now, so Gentle will use your {target} %.",unsure:"Intelligence suggests {advice} %. Your Gentle target is {target} %. The Gentle card shows which one will run.",scheduleOnly:"Intelligence suggests {advice} %. The inverter schedule charges to {target} %, and Gentle is not setting a target now. The Gentle card shows which one will run.",covers:"This charge covers a cautious estimate of use until the next charge opens at {time}{solar}.",coversSolarNone:", with no solar counted on",coversSolar:", with {x} kWh of solar counted on",noTarget:"Intelligence suggests {advice} %. The Gentle card shows which target will run.",today:"{Day}: {what} at {time}.",todayDetail:"This is what ECCO has been told to do. Intelligence advice does not control it."},running:{gentle:"Today: Gentle charging is running.",free_power:"Today: Free Power is running.",dump:"Today: Dump to Grid is running.",several:"Today: more than one charge or export is shown as running.",none:"Today: nothing is running.",unknown:"Today: what is running cannot be read right now.",detail:"This is what ECCO is doing now. Intelligence advice does not control it."},paused:{headline:"Advice is paused (you paused ECCO Intelligence).",detail:"No new advice until you switch it back on."},stale:{headline:"Advice is out of date (last result {time}).",headlineNoTime:"Advice is out of date.",detail:"No advice figures are shown until a fresh result arrives.",lastGood:"Last good result at {time}, not current.",clockAhead:"This result is timed ahead of this device's clock, so its validity cannot be checked here.",watchdog:"Home Assistant does not see this result as fresh."},blocked:{headline:"Advice is blocked: {condition}.",headlineNoCondition:"Advice is blocked.",failed:"Advice is unavailable: the self-test failed.",notPublishing:"Advice is unavailable: ECCO Intelligence is not publishing.",notRecognised:"Advice is unavailable: its output is not in a form this card can read.",detail:"Nothing is applied either way."},nodata:{headline:"Not enough data yet to advise.",starting:"ECCO Intelligence is starting.",detail:"Figures appear when ECCO has recent data. Charge finishes: not available (Intelligence gives no finish time).",startingDetail:"The first result normally follows within a few minutes.",updating:"The advice is being updated."}},confidence:{label:"Confidence",todayCaption:"Today follows what is running, so there is no advice to rate.",tomorrowCaption:"Lowest of {n}: {parts}.",noAdvice:"There is no advice to rate right now.",notRatedParts:"Not rated because no confidence is stated for: {parts}.",part:{charge:"charge target",solar:"solar",overnight:"overnight use"}},why:{advice:"Why this advice?",current:"Why this current?",today:"What this is based on",statement:"Nothing in this list is applied by ECCO.",neverProposes:"ECCO Intelligence never advises Hold battery, Skip tonight or Prepare for power cut. Those are only ever your choice.",binding:"The advised level is set by {what}.",need:"Planned use overnight is {use} kWh, with {pv} kWh of solar counted on, so the battery needs about {need} kWh.",needNoSolar:"Planned use overnight is {use} kWh, with no solar counted on, so the battery needs about {need} kWh.",reserve:"The plan stays above your reserve of {x} %, a planning limit inside ECCO.",solar:"Tomorrow's solar is forecast at about {x} kWh, so it is {use}.",solarCounted:"partly counted on",solarNotCounted:"not counted on to cover the night",background:"Some background data is limited: {topics}.",more:"More notes are listed on the Geek dashboard.",none:"ECCO Intelligence gave no reasons for this advice.",unreadable:"The reasons cannot be read right now.",todayRunning:"Gentle charging is running.",todayAuto:"The Gentle plan: {sentence}",todayTariff:"The tariff now is {band}, {rate} per kWh.",todayTariffBand:"The tariff band now is {band}.",todayOutlook:"{time} to your reserve at today's use (estimate).",todayOverride:"{label} is on until {until}.",todayNone:"Nothing is running, so there is nothing to explain yet.",assumptions:"Assumes the charge runs inside its window, use is the cautious level that nine nights in ten stay under, and solar counts only when its forecast is trusted."},plan:{heading:"Planned actions",sun:"Sun forecast",sunCaption:"The shape of the weather services' sun forecast (Forecast). The solar tile shows the day's forecast total.",now:"now",lane:{cheap:"Cheap-rate slot",gentle:"Gentle Charging",free:"Free Power",dump:"Dump to Grid"},nothingPlanned:"Nothing planned",nothingArmed:"Nothing armed",cannotRead:"Cannot be read",cheapNote:"{a} to {b}, every night",cheapAll:"All day",windowNote:"window {a} to {b}",windowRunning:"running now, window {a} to {b}",runningOutside:"running now, outside the usual window",freeNote:"{t}, up to {kw} for {dur}",freeNoPower:"{t} for {dur}",dumpNote:"{t}, {kw} down to {stop} % for {dur}",dumpNoStop:"{t}, {kw} for {dur}",dumpNoPower:"{t} for {dur}",runningManual:"running now (started by you)",suggestedNote:"Saving Session {a} to {b} (suggested, not scheduled)",tagSuggested:"Suggested, not scheduled",tagArmed:"Armed by you",stepNowTime:"Now",stepNoTime:"--:--",gentleRunning:"Gentle charging is running",gentleRunningDetail:"ECCO is charging the battery from the grid inside the window.",windowOpened:"Gentle window opened",windowOpenedDetail:"Charging happens inside this window, at the current ECCO chooses.",windowOpens:"Gentle window opens",windowCloses:"Window closes",windowClosesDetail:"Your original settings are put back when the charge ends.",cheapWindowOpens:"Cheap-rate window opens",cheapWindowCloses:"Cheap-rate window closes",cheapWindowClosesDetail:"The inverter's own charging schedule ends.",tagNeedsYou:"Needs you",who:{openTarget:"ECCO is set to start Gentle and charge to {target} %, if it is still ready then. ECCO chooses the current.",openNoTarget:"ECCO is set to start Gentle, to the target in your settings, if it is still ready then. ECCO chooses the current.",openAttendedTarget:"ECCO is set to start Gentle and charge to {target} %, while your commissioning session is on. ECCO chooses the current.",openAttendedNoTarget:"ECCO is set to start Gentle, to the target in your settings, while your commissioning session is on. ECCO chooses the current.",openPendingTarget:"ECCO checks when the window opens, and starts Gentle to {target} % only if it is ready then. ECCO chooses the current.",openPendingNoTarget:"ECCO checks when the window opens, and starts Gentle, to the target in your settings, only if it is ready then. ECCO chooses the current.",openAttendedPendingTarget:"ECCO checks when the window opens, and starts Gentle to {target} % only if it is ready and your commissioning session is on. ECCO chooses the current.",openAttendedPendingNoTarget:"ECCO checks when the window opens, and starts Gentle, to the target in your settings, only if it is ready and your commissioning session is on. ECCO chooses the current.",lane:{ready:"ECCO starts it, window {a} to {b}",attended:"ECCO starts it with you there, window {a} to {b}",pending:"ECCO checks when it opens, window {a} to {b}",attended_pending:"ECCO checks when it opens, with you there, window {a} to {b}",session_off:"needs your commissioning session on, window {a} to {b}",scheduler_off:"needs you to start it, window {a} to {b}",automation_off:"Not planned: Gentle automation is off",not_ready:"Not planned: Gentle is not ready now",not_ready_no_check:"Not planned: Gentle is not ready now",unreadable:"Not known: Gentle's settings cannot be read",not_set_up:"Not known: not set up on this dashboard",conflict:"Not known: Gentle's settings disagree"},detail:{ready:"ECCO is set to start Gentle when the window opens, if it is still ready then.",attended:"ECCO is set to start Gentle when the window opens, while your commissioning session is on.",pending:"ECCO checks when the window opens and starts Gentle only if it is ready then. Otherwise the inverter charges on its own schedule.",attended_pending:"ECCO checks when the window opens and starts Gentle only if it is ready and your commissioning session is on. Otherwise the inverter charges on its own schedule.",session_off:"ECCO starts Gentle only if your commissioning session is switched on when the window opens. Otherwise the inverter charges on its own schedule.",scheduler_off:"ECCO's nightly Gentle start is switched off, so ECCO will not start it by itself. The inverter charges on its own schedule unless you start Gentle.",automation_off:"Gentle automation is off, so ECCO will not start Gentle. The inverter charges by itself on its own schedule.",not_ready:"Gentle is not ready now. ECCO checks again when the window opens, and starts it only if it is ready then. Otherwise the inverter charges by itself on its own schedule.",not_ready_no_check:"Gentle is not ready now. The inverter charges by itself on its own schedule.",unreadable:"Whether ECCO will start Gentle cannot be told right now. The inverter's own schedule charges in this window.",not_set_up:"Whether ECCO will start Gentle is not set up on this dashboard. The inverter's own schedule charges in this window.",conflict:"Gentle's settings disagree, so whether ECCO will start it cannot be told. The inverter's own schedule charges in this window."}},freeStarts:"Free Power starts",freeDetail:"{kw} for {dur}, armed by you.",freeDetailNoPower:"For {dur}, armed by you.",dumpStarts:"Dump to Grid starts",dumpDetail:"{kw} down to {stop} %, up to {dur}, armed by you.",dumpDetailNoStop:"{kw} for up to {dur}, armed by you.",dumpDetailBare:"Up to {dur}, armed by you.",exportEvent:"Saving Session export",exportEventDetail:"About {kwh} kWh could be exported without going below the minimum.",exportEventNone:"The battery can cover the house through the session.",dumpAdvice:"Dump to Grid could export about {kwh} kWh",dumpAdviceNoKwh:"Dump to Grid could export some energy",gridEstimate:"{x} kWh from the grid",dumpAdviceStop:"Down to {stop} %. Nothing is scheduled.",dumpAdviceBare:"Nothing is scheduled.",overrideOn:"{label} is on",overrideEnds:"{label} ends",overrideUntil:"Until {until}. {effect}",overrideEffect:{hold_battery:"ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.",skip_tonight:"ECCO will not start tonight's Gentle charge.",prepare_power_cut:"ECCO will not start a Gentle charge or an export, and plans with a higher reserve. This is not a guaranteed backup."},overrideHeld:"An override record cannot be read, so this list may be missing one.",exportHeld:"Exports are held by an override or a power-cut reserve.",cannotListAll:"Some sources cannot be read, so this list may be missing an action.",estimateUpTo:"up to {x} kWh",estimateAbout:"about {x} kWh"},tiles:{charged:{label:"Charged so far",sub:"battery, today"},toAdd:{label:"Still to add",sub:"{n} points to go",subNoPoints:"to reach tonight's target",subDone:"the target is reached"},importSoFar:{label:"Grid import so far",sub:"whole house, today"},solarSoFar:{label:"Solar so far",sub:"of {x} kWh forecast today",subNoForecast:"no forecast for today to compare"},solarForecast:{label:"Solar forecast",corrected:"ECCO's corrected figure.",recent:"ECCO's estimate from recent days, not corrected from a forecast.",range:" Likely {lo} to {hi} kWh.",provider:" Weather services say {x} kWh.",confidence:" Confidence: {word}.",degraded:" Data quality is degraded.",uncorrected:"Weather services' figure, not corrected by ECCO.",cannotRead:"The solar forecast for tomorrow cannot be read right now."},morning:{label:"Battery tomorrow morning",sub:"after the charge",subNoTime:"After the charge.",subAt:"At {time}, after the charge.",subRange:" Likely {lo} to {hi} %.",subConfidence:" Confidence: {word}."},gridEnergy:{label:"Grid energy for the charge",sub:"planned for the overnight charge",na:"The start level is known only when the window opens."},weather:{label:"Weather",subTemp:"{hi} / {lo} {unit}",subRain:", rain {x} {punit}",subTempOnly:"{hi} {unit}"},why:{noAdvice:"ECCO Intelligence has nothing to say about this yet.",blocked:"ECCO Intelligence has this figure blocked.",insufficient:"ECCO Intelligence has too little data for this figure yet.",noFigures:"ECCO Intelligence has no current figures.",none:"ECCO Intelligence has no figure for this.",withheld:"ECCO Intelligence is holding this figure back.",otherDay:"ECCO's latest corrected figure is for a different day."},headToday:"Energy so far and cost",headTomorrow:"Estimated energy and cost",na:"Not available",notSetUp:"This is not set up on this dashboard.",needs:"Needs {what}."},cost:{labelToday:"Cost of tonight's charge",labelTomorrow:"Cost of tomorrow's charge",between:"between {a} and {b}",note:"Estimate: grid energy times the lowest and the highest rate of the day, assuming 0.90 charge efficiency.",noTariffToday:"No verified tariff, so no price is shown. The energy figures above still apply.",noTariffTomorrow:"Tomorrow's import rates are not all published yet and today's rates cannot be read, so no price is shown. ECCO will not price it from a guess.",noTariffTomorrowRead:"Tomorrow's rates cannot be read right now, so no price is shown.",notSetUpTomorrow:"Tomorrow's rates are not set up on this dashboard, so no price is shown.",estimateToday:"Estimate, today's rates",noteTodayRates:"Grid energy times the lowest and the highest of today's rates, because tomorrow's import rates are not all published yet. Assumes 0.90 charge efficiency.",noEnergy:"The energy for the charge is not stated yet, so no price is shown.",negative:"A rate is below zero, which this card does not price.",noWindow:"The charging window cannot be read, so the rates that apply are not known."},dock:{openStrategy:"Open strategy",solarForecast:"Solar forecast {x} kWh",solarUncorrected:"Solar forecast {x} kWh, not corrected",lowestOf:"lowest of {n}",weatherLine:"{cond}, {temps}"},notes:{noTimeZone:"The time zone is not known, so today and tomorrow cannot be placed.",noClock:"The clock is not available, so nothing is dated.",failed:"The strategy cannot be worked out right now."},aria:{lanes:"Planned actions over 24 hours. Solid bars are real, hatched bars are planned.",sun:"Sun forecast over 24 hours",confidence:"Confidence: {word}",dock:"{day}: strategy"}},L={banner:"SHADOW MODE - advice only, nothing is applied",codes:"Reason codes",blockers:"Blocker codes",source:"Source",ids:"Entities",age:"Result age",status:"Status",generated:"Generated",valid:"Valid until",withheld:"Figures withheld",withheldNo:"no",pause:"Pause switch",watchdog:"Watchdog",integration:"Integration",notRated:"not rated",blockersWord:"blockers",label:"Geek",tiers:"Tier {n}",unknownCode:"unknown to this card",confidenceItems:"Item confidence"};var zo=36e5,Vo=6e4;var Hi=new Set(["","unknown","unavailable","none","null","nan"]);function un(e){if(typeof e=="number")return Number.isFinite(e)?e:null;if(typeof e!="string")return null;let t=e.trim();if(Hi.has(t.toLowerCase())||!/^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$/.test(t))return null;let n=Number(t);return Number.isFinite(n)?n:null}function zi(e){if(typeof e=="number")return Number.isFinite(e)&&e>0?e:null;if(typeof e!="string"||!/^\d{4}-\d{2}-\d{2}T/.test(e))return null;let t=Date.parse(e);return Number.isFinite(t)?t:null}var Uo=new Map;function pn(e){if(typeof e!="string"||!e)return!1;try{return new Intl.DateTimeFormat("en-GB",{timeZone:e}),!0}catch{return!1}}function ue(e,t){let n=Uo.get(t);n||(n=new Intl.DateTimeFormat("en-GB",{timeZone:t,hourCycle:"h23",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short"}),Uo.set(t,n));let o={};for(let r of n.formatToParts(new Date(e)))o[r.type]=r.value;return{year:Number(o.year),month:Number(o.month),day:Number(o.day),hour:Number(o.hour)%24,minute:Number(o.minute),weekday:o.weekday??""}}var qe=e=>String(e).padStart(2,"0");function Ie(e,t){let n=ue(e,t);return`${n.year}-${qe(n.month)}-${qe(n.day)}`}function hn(e,t){let n=ue(e,t);return`${n.year}-${qe(n.month)}-${qe(n.day)}T${qe(n.hour)}`}var Vi=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],Ki=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function Ko(e){let t=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e);if(!t)return e;let n=new Date(Date.UTC(Number(t[1]),Number(t[2])-1,Number(t[3]))).getUTCDay();return`${Vi[n]??""} ${Number(t[3])} ${Ki[Number(t[2])-1]??""}`}function fn(e,t){let n=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e);if(!n)return[];let o=Date.UTC(Number(n[1]),Number(n[2])-1,Number(n[3])),r=[];for(let a=-15;a<=39;a++){let s=o+a*zo;Ie(s,t)===e&&ue(s,t).minute===0&&r.push(s)}return r}function jo(e,t){let n=fn(e,t),o=n.find(r=>ue(r,t).hour===12)??n[12]??Date.UTC(2e3,0,1);return Ie(o+24*zo,t)}function Bo(e,t){let n=new Map,o=e&&e.attributes||{},r=Array.isArray(o.detailedHourly)?o.detailedHourly:null,a=Array.isArray(o.detailedForecast)?o.detailedForecast:null,s=r??a;if(!s)return n;let c=r?1:.5;for(let l of s){if(!l||typeof l!="object")continue;let d=l,u=zi(d.period_start),p=un(d.pv_estimate);if(u===null||p===null||p<0)continue;let g=hn(u,t),h=un(d.pv_estimate10),b=un(d.pv_estimate90),w=n.get(g),N=u-ue(u,t).minute*Vo;w?(w.estimate+=p*c,w.p10=w.p10!==null&&h!==null?w.p10+h*c:null,w.p90=w.p90!==null&&b!==null?w.p90+b*c:null):n.set(g,{start:N,estimate:p*c,p10:h===null?null:h*c,p90:b===null?null:b*c})}return n}var Ho={"clear-night":{label:"Clear night",icon:"mdi:weather-night"},cloudy:{label:"Cloudy",icon:"mdi:weather-cloudy"},exceptional:{label:"Exceptional",icon:"mdi:alert-circle-outline"},fog:{label:"Fog",icon:"mdi:weather-fog"},hail:{label:"Hail",icon:"mdi:weather-hail"},lightning:{label:"Lightning",icon:"mdi:weather-lightning"},"lightning-rainy":{label:"Thunderstorm",icon:"mdi:weather-lightning-rainy"},partlycloudy:{label:"Partly cloudy",icon:"mdi:weather-partly-cloudy"},pouring:{label:"Heavy rain",icon:"mdi:weather-pouring"},rainy:{label:"Rain",icon:"mdi:weather-rainy"},snowy:{label:"Snow",icon:"mdi:weather-snowy"},"snowy-rainy":{label:"Sleet",icon:"mdi:weather-snowy-rainy"},sunny:{label:"Sunny",icon:"mdi:weather-sunny"},windy:{label:"Windy",icon:"mdi:weather-windy"},"windy-variant":{label:"Windy and cloudy",icon:"mdi:weather-windy-variant"}};function Yo(e){return typeof e=="string"&&Ho[e]?Ho[e]:{label:"Unknown",icon:"mdi:help-circle-outline"}}var zl=15*Vo;var K=1440,ji=/^(\d{4})-(\d{2})-(\d{2})$/,Bi=/^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/;function _t(e){let t=ji.exec(e);return t?Math.floor(Date.UTC(Number(t[1]),Number(t[2])-1,Number(t[3]))/864e5):null}function yt(e,t){return Ie(e,t)}function qo(e,t){return jo(Ie(e,t),t)}function xt(e,t){let n=ue(e,t);return n.hour*60+n.minute}var Xo=e=>(e<10?"0":"")+e;function R(e){let t=Math.round(e);return`${Xo(Math.floor(t/60))}:${Xo(t%60)}`}function kt(e,t){return R(xt(e,t))}function Zo(e){if(typeof e!="string")return null;let t=Bi.exec(e.trim());if(!t)return null;let n=Number(t[2]),o=Number(t[3]);return n>23||o>59||_t(t[1])===null?null:{key:t[1],minute:n*60+o}}function be(e,t){let n=_t(e);return n===null?null:n*K+t}function Re(e,t,n){if(!(t>0))return null;let o=n*K,r=o+K,a=Math.max(e,o),s=Math.min(e+t,r);return s>a?{from:a-o,to:s-o,fromBefore:e<o,toAfter:e+t>r}:null}var C=e=>Math.max(0,Math.min(100,e/K*100));function pe(e){return Ko(e)}function Ze(e,t){return{key:Ie(e,t),minute:xt(e,t)}}var er=["charge_target","overnight_demand","export_event","dump_to_grid","predicted_day_load","pv_tomorrow","predicted_morning_soc"],Yi=["HIGH","MEDIUM","LOW","INSUFFICIENT"],tr=e=>e!==null&&typeof e=="object"&&!Array.isArray(e),Xi=e=>typeof e=="string"&&Yi.includes(e.toUpperCase())?e.toUpperCase():null,Qo=e=>Array.isArray(e)?e.filter(t=>typeof t=="string"&&t.length>0):[],Jo=e=>Array.isArray(e)?e.filter(t=>tr(t)&&typeof t.code=="string"&&t.code.length>0).map(t=>({code:String(t.code),text:typeof t.text=="string"?String(t.text):""})):[];function qi(e){return{key:e,recognised:!1,status:null,value:null,confidence:null,reasons:[],blockers:[],advice:null,note:"",band:null,validMs:null}}function Zi(){return Object.fromEntries(er.map(e=>[e,qi(e)]))}function nr(e,t){let n=vo(e,se,t),o=n.kind||"not_publishing",r={kind:o==="live"||o==="null"||o==="not_recognised"?o:"not_publishing",status:typeof n.status=="string"?n.status:null,withheld:typeof n.withheld=="string"?n.withheld:"",pause:n.paused??"missing",watchdog:n.watchdog??"missing",generatedMs:typeof n.genMs=="number"?n.genMs:null,validMs:typeof n.validMs=="number"?n.validMs:null,dataQuality:typeof n.dataQuality=="string"?n.dataQuality:"UNKNOWN",numbersAllowed:n.numbersAllowed===!0,blockers:Jo(n.blockers),reasons:Qo(n.reasons),items:Zi(),lastGoodMs:n.lastGood&&typeof n.lastGood.genMs=="number"?n.lastGood.genMs:null,integrationVersion:typeof n.integrationVersion=="string"?n.integrationVersion:null};for(let a of n.items??[]){let s=a.key;if(!er.includes(s))continue;let c=a.advice;r.items[s]={key:s,recognised:a.recognised===!0,status:typeof a.status=="string"?a.status:null,value:typeof a.value=="number"&&Number.isFinite(a.value)?a.value:null,confidence:Xi(a.confidence),reasons:Qo(a.reasons),blockers:Jo(a.blockers),advice:tr(c)?c:null,note:typeof a.note=="string"?a.note:"",band:Array.isArray(a.band)&&a.band.length===2&&typeof a.band[0]=="number"&&typeof a.band[1]=="number"&&Number.isFinite(a.band[0])&&Number.isFinite(a.band[1])&&a.band[0]<=a.band[1]?[a.band[0],a.band[1]]:null,validMs:typeof a.validMs=="number"&&Number.isFinite(a.validMs)?a.validMs:null}}return r}function or(e){let t=Object.fromEntries(Object.entries(e.items).map(([n,o])=>[n,{...o,value:null,advice:null,band:null,validMs:null}]));return{...e,items:t,numbersAllowed:!1}}function H(e,t){let n=e.advice?e.advice[t]:void 0;return typeof n=="number"&&Number.isFinite(n)?n:null}function rr(e,t){let n=e.advice?e.advice[t]:void 0;return typeof n=="string"&&n.length>0?n:null}function ar(e,t){if(!t)return{readable:!1,reason:"The inverter's time slots are not set up on this dashboard."};let{table:n,reason:o}=Ao(e,t);if(!n)return{readable:!1,reason:o??"The inverter's time slots cannot be read."};let r=n.length,a=n.map(c=>c.source==="Grid");if(a.every(Boolean)){let c=new Set(n.map(d=>d.targetSoc)),l=n[0].startMin;return{readable:!0,windows:[{startMin:l,lengthMin:K,endMin:l,targetPct:c.size===1?n[0].targetSoc:null,whole:!0}]}}let s=[];for(let c=0;c<r;c+=1){if(!a[c]||a[(c+r-1)%r])continue;let l=0,d=c,u=new Set;for(;a[d%r];){let g=n[d%r].startMin,h=n[(d+1)%r].startMin;l+=Oe(g,h)||K,u.add(n[d%r].targetSoc),d+=1}let p=n[c].startMin;s.push({startMin:p,lengthMin:l,endMin:(p+l)%K,targetPct:u.size===1?[...u][0]??null:null,whole:!1})}return{readable:!0,windows:s}}function gn(e,t,n){if(!n.armed||!n.start||!n.duration)return{readable:!1,reason:"The schedule is not set up on this dashboard."};let o=de(e,n.armed);if(o===null)return{readable:!1,reason:"Whether a schedule is armed cannot be read."};if(!o)return{readable:!0,event:null};let r=Zo(U(e,n.start)),a=$(e,n.duration);if(r===null||a===null||!(a>0)||a>1440)return{readable:!1,reason:"A schedule is armed, but its start or length cannot be read."};let s=be(r.key,r.minute);if(s===null)return{readable:!1,reason:"A schedule is armed, but its start cannot be read."};let c=n.power?$(e,n.power):null,l=t==="dump"&&n.stop?$(e,n.stop):null;return{readable:!0,event:{kind:t,dayKey:r.key,startMinute:r.minute,startAbs:s,lengthMin:Math.round(a),powerW:c!==null&&c>=0?c:null,stopPct:l!==null&&l>=0&&l<=100?l:null}}}function ir(e,t,n){let o=No(e,Math.floor(t/6e4),null);return o===null?{readable:!1,rows:[],incomplete:!1}:{readable:!0,rows:o.active.map(a=>{let s=Ze(a.override.expiresAtMin*6e4,n);return{kind:a.override.kind,label:a.label,dayKey:s.key,minute:s.minute,expiresAbs:be(s.key,s.minute),remainingMin:a.remainingMin}}),incomplete:o.held.length>0||o.problems.length>0}}function sr(e,t){let n=[],o=[],r=0;for(let[a,s]of[["gentle",t.gentle],["free_power",t.free_power],["dump",t.dump]]){if(!s)continue;r+=1;let c=de(e,s);c===!0?n.push(a):c===null&&o.push(a)}return{on:n,unreadable:o,notSetUp:r===0}}function Qi(e,t){let n=null,o=null,r=e.items.export_event;if(r.status==="OK"&&r.advice&&r.advice.export_advised===!0){let s=r.advice.event,c=s&&typeof s=="object"?s:null,l=c&&typeof c.start=="string"?Date.parse(c.start):NaN,d=c&&typeof c.end=="string"?Date.parse(c.end):NaN;if(Number.isFinite(l)&&Number.isFinite(d)&&d>l){let u=Ze(l,t),p=Ze(d,t),g=be(u.key,u.minute),h=be(p.key,p.minute);g!==null&&h!==null&&h>g&&(n={startAbs:g,lengthMin:h-g,startMinute:u.minute,endMinute:p.minute,kwh:H(r,"export_kwh")})}}let a=e.items.dump_to_grid;return a.status==="OK"&&a.advice&&a.advice.dump_advisable===!0&&(o={kwh:H(a,"export_kwh"),stopPct:H(a,"stop_soc_pct")}),{exportEvent:n,dumpAdvice:o}}var Ji=["NOT_READY","ATTENDED_READY","UNATTENDED_READY"],es=/^[A-Z][A-Z0-9_]*$/;function cr(e,t){let n=e[t];if(typeof n!="string")return null;let o=n.trim();if(o===""||o==="READINESS_UNREADABLE")return null;if(o==="NONE")return[];let r=o.split(",").map(a=>a.trim());return r.every(a=>es.test(a)&&a!=="READINESS_UNREADABLE")?r:null}var ts=["LIVE_NOT_MATCH","URM_NOT_READY"];function ns(e,t){if(!t)return[];let n=Ce(e,t);if(n.status!=="ok")return[];let o=n.attrs.held;return typeof o!="string"?[]:o.split(",").map(r=>r.trim()).filter(r=>ts.includes(r))}function os(e,t){let n=t?U(e,t):null;if(n===null)return!1;let o=n.split(";");return o[0]==="BAD"&&o[1]==="WINDOW_UNDERIVABLE"}function rs(e,t){let n=d=>({who:"unknown",why:d});if(!t.automation)return n("not_set_up");let o=de(e,t.automation);if(o===null)return n("unreadable");if(o===!1)return{who:"inverter",why:"automation_off"};if(!t.readiness)return n("not_set_up");let r=Ce(e,t.readiness),a=r.status==="ok"?r.state:null;if(a===null||!Ji.includes(a))return n("unreadable");let s=()=>{if(!t.scheduler)return n("not_set_up");let d=de(e,t.scheduler);return d===null?n("unreadable"):d===!1?{who:"you",why:"scheduler_off"}:null};if(a==="NOT_READY"){let d=cr(r.attrs,"attended_blockers"),u=cr(r.attrs,"unattended_blockers");if(d===null||u===null)return n("unreadable");let p=ns(e,t.readinessHeld),g=d.filter(b=>!p.includes(b)),h=u.filter(b=>!p.includes(b));if(u.length>0&&h.length===0)a="UNATTENDED_READY";else if(d.length>0&&g.length===0)a="ATTENDED_READY";else{let b=os(e,t.autoInputs),w=S=>b?S.filter(z=>z!=="PLAN_INVALID"):[...S],N=!g.includes("OWNER_NOT_PRESENT"),x=w(h),A=w(g);if(x.length===0||N&&A.length===0){let S=s();return S||{who:"ecco",why:x.length===0?"pending":"attended_pending"}}return!N&&A.every(S=>S==="OWNER_NOT_PRESENT")?s()??{who:"you",why:"session_off"}:{who:"inverter",why:s()===null?"not_ready":"not_ready_no_check"}}}let c=t.unattended?de(e,t.unattended):null,l=s();return l||(a==="ATTENDED_READY"?{who:"ecco",why:"attended"}:t.unattended?c===null?n("unreadable"):c===!1?n("conflict"):{who:"ecco",why:"ready"}:n("not_set_up"))}function St(e){return!(e.who==="ecco"&&(e.why==="ready"||e.why==="attended"))}function dr(e,t,n,o,r){let a=t.entities,s=a.plan_export_hold?U(e,a.plan_export_hold):null,c=Qi(n,r);return{windows:ar(e,t.entity_prefix),gentleStart:rs(e,{automation:a.gentle_automation,unattended:a.gentle_unattended,readiness:a.gentle_readiness,scheduler:a.gentle_scheduler,autoInputs:a.gentle_auto_inputs,readinessHeld:a.gentle_readiness_held}),free:gn(e,"free_power",{armed:a.free_power_armed,start:a.free_power_start,duration:a.free_power_duration,power:a.free_power_power}),dump:gn(e,"dump",{armed:a.dump_armed,start:a.dump_start,duration:a.dump_duration,power:a.dump_power,stop:a.dump_stop_soc}),overrides:ir(e,o,r),running:sr(e,{gentle:a.gentle_active,free_power:a.free_power_active,dump:a.dump_active}),exportEvent:c.exportEvent,dumpAdvice:c.dumpAdvice,exportHold:s===null?null:s.toLowerCase()==="held"?!0:s.toLowerCase()==="clear"?!1:null}}var ur=e=>e===null?null:Wo(e).text,pr=e=>vt(e).text;function Et(e,t){if(e.whole)return[{from:0,to:K,fromBefore:!1,toAfter:!1}];let n=[];for(let o of[t-1,t]){let r=Re(o*K+e.startMin,e.lengthMin,t);r&&n.push(r)}return n}function mn(e,t,n,o="planned"){let r=[],a=!1;for(let s of e){let c=t.nowMinute;t.which==="today"?n&&c>=s.from&&c<s.to?(a=!0,c>s.from&&r.push({fromPct:C(s.from),toPct:C(c),kind:"real"}),r.push({fromPct:C(c),toPct:C(s.to),kind:o})):s.to<=c?r.push({fromPct:C(s.from),toPct:C(s.to),kind:"past"}):r.push({fromPct:C(s.from),toPct:C(s.to),kind:o}):r.push({fromPct:C(s.from),toPct:C(s.to),kind:o})}return{segs:r,runningInside:a}}function lr(e){return e.map(t=>({a:R(t.startMin),b:R(t.endMin)}))}function as(e){let t=R(e.startMinute),n=pr(e.lengthMin),o=ur(e.powerW);return e.kind==="free_power"?o?m(i.plan.freeNote,{t,kw:o,dur:n}):m(i.plan.freeNoPower,{t,dur:n}):o&&e.stopPct!==null?m(i.plan.dumpNote,{t,kw:o,stop:Math.round(e.stopPct),dur:n}):o?m(i.plan.dumpNoStop,{t,kw:o,dur:n}):m(i.plan.dumpNoPower,{t,dur:n})}function bn(e,t,n){let o=t.which==="today",r=[],a=e.running.on.includes("gentle");if(e.windows.readable){let s=e.windows.windows,c=[];for(let d of s)for(let u of Et(d,t.dn))c.push({fromPct:C(u.from),toPct:C(u.to),kind:"real"});let l=s.length===0?i.plan.nothingPlanned:s.some(d=>d.whole)?i.plan.cheapAll:lr(s).map(d=>m(i.plan.cheapNote,d)).join("; ");r.push({key:"cheap",label:i.plan.lane.cheap,accent:"import",segs:c,note:l,state:s.length===0?"empty":"ok"})}else r.push({key:"cheap",label:i.plan.lane.cheap,accent:"import",segs:[],note:i.plan.cannotRead,state:"unreadable"});if(e.windows.readable&&!(o&&e.running.unreadable.includes("gentle"))){let s=e.windows.windows,c=o&&a,l=e.gentleStart,d=[],u,p="ok";if(s.length===0)u=c?i.plan.runningOutside:i.plan.nothingPlanned,p=c?"ok":"empty";else if(c){let g=!1;for(let b of s){let w=mn(Et(b,t.dn),t,!0);d.push(...w.segs),g=g||w.runningInside}let h=lr(s).map(b=>m(g?i.plan.windowRunning:i.plan.windowNote,b)).join("; ");u=g?h:i.plan.runningOutside}else{let g=[],h=0;for(let b of s){let w=Et(b,t.dn),N={a:R(b.startMin),b:R(b.endMin)};if(o&&w.length>0&&w.every(x=>x.to<=t.nowMinute)){d.push(...mn(w,t,!1).segs),g.push(m(i.plan.windowNote,N));continue}if(h+=1,l.who==="ecco"||l.who==="you"){d.push(...mn(w,t,!1,l.who==="you"?"suggested":"planned").segs);let x=o&&w.some(A=>A.from<=t.nowMinute&&t.nowMinute<A.to);g.push(m(x?i.plan.windowNote:i.plan.who.lane[l.why],N))}}h>0&&(l.who==="inverter"||l.who==="unknown")&&g.push(i.plan.who.lane[l.why]),h>0&&(p=l.who==="unknown"?"unreadable":l.who==="inverter"?"empty":"ok"),u=g.join("; ")}r.push({key:"gentle",label:i.plan.lane.gentle,accent:"gentle",segs:d,note:u,state:p})}else r.push({key:"gentle",label:i.plan.lane.gentle,accent:"gentle",segs:[],note:i.plan.cannotRead,state:"unreadable"});for(let[s,c,l,d,u]of[["free",e.free,"free_power",i.plan.lane.free,"free"],["dump",e.dump,"dump",i.plan.lane.dump,"dump"]]){let p=o&&e.running.on.includes(l),g=o&&e.running.unreadable.includes(l);if(!c.readable||g){r.push({key:s,label:d,accent:u,segs:[],note:i.plan.cannotRead,state:"unreadable"});continue}let h=[],b=[],w=c.event;if(w){let x=Re(w.startAbs,w.lengthMin,t.dn);if(x){let A=w.startAbs+w.lengthMin;o&&p&&t.nowAbs>=w.startAbs&&t.nowAbs<A?(t.nowMinute>x.from&&h.push({fromPct:C(x.from),toPct:C(t.nowMinute),kind:"real"}),h.push({fromPct:C(t.nowMinute),toPct:C(x.to),kind:"planned"})):o&&A<=t.nowAbs?h.push({fromPct:C(x.from),toPct:C(x.to),kind:"past"}):h.push({fromPct:C(x.from),toPct:C(x.to),kind:"planned"}),b.push(as(w))}}if(s==="dump"&&e.exportEvent){let x=Re(e.exportEvent.startAbs,e.exportEvent.lengthMin,t.dn);x&&(h.push({fromPct:C(x.from),toPct:C(x.to),kind:"suggested"}),b.push(m(i.plan.suggestedNote,{a:R(e.exportEvent.startMinute),b:R(e.exportEvent.endMinute)})))}p&&h.every(x=>x.kind!=="real")&&b.push(i.plan.runningManual);let N=b.length===0;r.push({key:s,label:d,accent:u,segs:h,note:N?i.plan.nothingArmed:b.join("; "),state:N?"empty":"ok"})}return{isToday:o,nowPct:o?C(t.nowMinute):null,axis:["00:00","06:00","12:00","18:00","24:00"],lanes:r,allReadable:r.every(s=>s.state!=="unreadable"),sun:n}}var Pe=e=>e.toFixed(1);function is(e,t){if(e.who==="ecco"){let n=i.plan.who,o=e.why==="attended"?[n.openAttendedTarget,n.openAttendedNoTarget]:e.why==="pending"?[n.openPendingTarget,n.openPendingNoTarget]:e.why==="attended_pending"?[n.openAttendedPendingTarget,n.openAttendedPendingNoTarget]:[n.openTarget,n.openNoTarget],r=t!==null?m(o[0],{target:Math.round(t)}):o[1];return{title:i.plan.windowOpens,detail:r,tag:null}}return{title:i.plan.cheapWindowOpens,detail:i.plan.who.detail[e.why],tag:e.who==="you"?i.plan.tagNeedsYou:null}}function wn(e,t,n){let o=t.which==="today",r=[],a=t.dn*K,s=e.running.on.includes("gentle"),c=e.gentleStart;if(o&&s&&r.push({id:"gentle-now",time:i.plan.stepNowTime,title:i.plan.gentleRunning,detail:n.gentleSentence??i.plan.gentleRunningDetail,estimate:null,state:"now",tag:null,sortAbs:t.nowAbs}),e.windows.readable){for(let l of e.windows.windows)if(!l.whole)for(let d of Et(l,t.dn)){if(!d.fromBefore){let u=a+d.from,p=o&&u<=t.nowAbs;if(p&&!s)continue;let g=R(l.startMin);if(p)r.push({id:`win-open-${d.from}`,time:g,title:i.plan.windowOpened,detail:i.plan.windowOpenedDetail,estimate:null,state:"done",tag:null,sortAbs:u});else{let h=is(c,n.gentleTargetPct??l.targetPct);r.push({id:`win-open-${d.from}`,time:g,title:h.title,detail:h.detail,estimate:!o&&n.gridKwh!==null?{text:m(i.plan.gridEstimate,{x:Pe(n.gridKwh)}),kind:"Forecast"}:null,state:"planned",tag:h.tag,sortAbs:u})}}if(!d.toAfter){let u=a+d.to;if(o&&u<=t.nowAbs)continue;let p=c.who==="ecco"||s&&t.nowMinute>=d.from&&t.nowMinute<d.to;r.push({id:`win-close-${d.to}`,time:R(d.to%K),title:p?i.plan.windowCloses:i.plan.cheapWindowCloses,detail:p?i.plan.windowClosesDetail:i.plan.cheapWindowClosesDetail,estimate:null,state:"planned",tag:null,sortAbs:u})}}}for(let[l,d]of[[e.free,"free_power"],[e.dump,"dump"]]){if(!l.readable||!l.event)continue;let u=l.event,p=Re(u.startAbs,u.lengthMin,t.dn);if(!p||p.fromBefore)continue;let g=a+p.from;if(o&&g<t.nowAbs&&!e.running.on.includes(d))continue;let h=ur(u.powerW),b=pr(u.lengthMin),w=u.powerW!==null?u.powerW/1e3*(u.lengthMin/60):null,N=w!==null?{text:m(i.plan.estimateUpTo,{x:Pe(w)}),kind:"Estimate"}:null;if(d==="free_power")r.push({id:"free",time:R(u.startMinute),title:i.plan.freeStarts,detail:h?m(i.plan.freeDetail,{kw:h,dur:b}):m(i.plan.freeDetailNoPower,{dur:b}),estimate:N,state:o&&g<=t.nowAbs?"done":"planned",tag:i.plan.tagArmed,sortAbs:g});else{let x=h&&u.stopPct!==null?m(i.plan.dumpDetail,{kw:h,stop:Math.round(u.stopPct),dur:b}):h?m(i.plan.dumpDetailNoStop,{kw:h,dur:b}):m(i.plan.dumpDetailBare,{dur:b});r.push({id:"dump",time:R(u.startMinute),title:i.plan.dumpStarts,detail:x,estimate:N,state:o&&g<=t.nowAbs?"done":"planned",tag:i.plan.tagArmed,sortAbs:g})}}if(e.exportEvent){let l=Re(e.exportEvent.startAbs,e.exportEvent.lengthMin,t.dn);l&&!l.fromBefore&&!(o&&a+l.from<t.nowAbs)&&r.push({id:"export-event",time:R(e.exportEvent.startMinute),title:i.plan.exportEvent,detail:e.exportEvent.kwh!==null?m(i.plan.exportEventDetail,{kwh:Pe(e.exportEvent.kwh)}):i.plan.exportEventNone,estimate:e.exportEvent.kwh!==null?{text:m(i.plan.estimateAbout,{x:Pe(e.exportEvent.kwh)}),kind:"Forecast"}:null,state:"planned",tag:i.plan.tagSuggested,sortAbs:a+l.from})}if(o&&e.dumpAdvice){let l=e.dumpAdvice;r.push({id:"dump-advice",time:i.plan.stepNoTime,title:l.kwh!==null?m(i.plan.dumpAdvice,{kwh:Pe(l.kwh)}):i.plan.dumpAdviceNoKwh,detail:l.stopPct!==null?m(i.plan.dumpAdviceStop,{stop:Math.round(l.stopPct)}):i.plan.dumpAdviceBare,estimate:l.kwh!==null?{text:m(i.plan.estimateAbout,{x:Pe(l.kwh)}),kind:"Forecast"}:null,state:"planned",tag:i.plan.tagSuggested,sortAbs:t.nowAbs+1})}for(let l of e.overrides.rows){let d=i.plan.overrideEffect[l.kind];if(o){let u=l.dayKey===t.key?R(l.minute):`${pe(l.dayKey)} ${R(l.minute)}`;r.push({id:`ov-${l.kind}`,time:i.plan.stepNowTime,title:m(i.plan.overrideOn,{label:l.label}),detail:m(i.plan.overrideUntil,{until:u,effect:d}),estimate:null,state:"now",tag:null,sortAbs:t.nowAbs+.5})}else l.dayKey===t.key&&r.push({id:`ov-${l.kind}`,time:R(l.minute),title:m(i.plan.overrideEnds,{label:l.label}),detail:d,estimate:null,state:"planned",tag:null,sortAbs:l.expiresAbs})}return o&&e.overrides.rows.length===0&&e.exportHold===!0&&r.push({id:"export-hold",time:i.plan.stepNowTime,title:i.plan.exportHeld,detail:i.plan.overrideEffect.hold_battery,estimate:null,state:"now",tag:null,sortAbs:t.nowAbs+.5}),r.sort((l,d)=>l.sortAbs-d.sortAbs),r}function vn(e){return e.overrides.incomplete?i.plan.overrideHeld:!e.windows.readable||!e.free.readable||!e.dump.readable||!e.overrides.readable?i.plan.cannotListAll:null}function hr(e){return e.find(t=>t.state==="planned"&&/^\d\d:\d\d$/.test(t.time)&&(t.id==="free"||t.id==="dump"||t.id.startsWith("win-open")))??null}var ss=23,cs=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/;function At(e){if(e===void 0)return null;let t=e.trim();if(!cs.test(t))return null;let n=Number(t);return Number.isFinite(n)?n:null}function fr(e,t){if(!t)return{ok:!1,reason:"The Gentle working figures are not set up on this dashboard."};let n=U(e,t);if(n===null)return{ok:!1,reason:"The Gentle working figures cannot be read."};let o=n.split(";");if(o[0]==="BAD")return{ok:!1,reason:"The Gentle plan cannot work out its figures right now."};if(o.length!==ss||o[0]!=="OK")return{ok:!1,reason:"The Gentle working figures are not in the expected form."};let r=At(o[10]),a=At(o[17]),s=o[20]==="1"?!0:o[20]==="0"?!1:null;return{ok:!0,targetPct:At(o[2]),levelPct:At(o[3]),kwhToAdd:r!==null&&r>=0?r/1e3:null,efficiency:a!==null&&a>0&&a<=1?a:null,done:s}}var gr=["INSUFFICIENT","LOW","MEDIUM","HIGH"],ls={INSUFFICIENT:1,LOW:2,MEDIUM:3,HIGH:5},we={INSUFFICIENT:"Insufficient evidence",LOW:"Low",MEDIUM:"Medium",HIGH:"High"},ds="Not rated";function Qe(e=[]){return{level:null,n:0,word:ds,parts:e.map(t=>({label:t.label,word:t.level?we[t.level]:"not rated"})),rated:!1}}function mr(e){if(e.length===0||e.some(n=>n.level===null))return Qe(e);let t="HIGH";for(let n of e)gr.indexOf(n.level)<gr.indexOf(t)&&(t=n.level);return{level:t,n:ls[t],word:we[t],parts:e.map(n=>({label:n.label,word:we[n.level]})),rated:!0}}var De=e=>ce(e.toFixed(1),"kWh"),br=e=>`${e} cannot be read right now.`;function _n(e,t,n){if(!t)return G(i.tiles.notSetUp);let o=Ce(e,t);if(o.status!=="ok")return G(br(n),{state:o.status==="unknown"?"unknown":"unavailable"});let r=$(e,t);return r===null||r<0?G(br(n)):De(r)}function j(e,t,n,o,r,a){return{key:e,label:t,accent:n,kind:r.hasValue?o:null,kindLabel:r.hasValue&&o?le[o]:null,figure:r,sub:r.hasValue?a:r.reason||a}}function wr(e,t,n){let o=t.entities,r=[];if(r.push(j("charged",i.tiles.charged.label,"battery","measured",_n(e,o.energy_battery_charge_today,"The battery energy counter"),i.tiles.charged.sub)),n.ok)if(n.done===!0)r.push(j("to-add",i.tiles.toAdd.label,"gentle","estimate",bt(De(0)),i.tiles.toAdd.subDone));else if(n.kwhToAdd!==null){let c=n.targetPct!==null&&n.levelPct!==null&&n.targetPct>=n.levelPct?Math.round(n.targetPct-n.levelPct):null;r.push(j("to-add",i.tiles.toAdd.label,"gentle","estimate",bt(De(n.kwhToAdd)),c!==null?m(i.tiles.toAdd.sub,{n:c}):i.tiles.toAdd.subNoPoints))}else r.push(j("to-add",i.tiles.toAdd.label,"gentle","estimate",G("The energy still to add cannot be worked out right now."),""));else r.push(j("to-add",i.tiles.toAdd.label,"gentle","estimate",G(n.reason),""));r.push(j("import",i.tiles.importSoFar.label,"import","measured",_n(e,o.energy_grid_import_today,"The grid import counter"),i.tiles.importSoFar.sub));let a=_n(e,o.energy_pv_today,"The solar counter"),s=o.solar_today?$(e,o.solar_today):null;return r.push(j("solar",i.tiles.solarSoFar.label,"solar","measured",a,s!==null&&s>=0?m(i.tiles.solarSoFar.sub,{x:s.toFixed(1)}):i.tiles.solarSoFar.subNoForecast)),r}function vr(e,t){if(!e.daily)return null;let n=e.daily.find(p=>{let g=typeof p.datetime=="string"?Date.parse(p.datetime):NaN;return Number.isFinite(g)&&yt(g,e.tz)===t});if(!n)return null;let o=e.tempUnit?me(e.tempUnit.replace(/[^A-Za-z]/g,""),3):"",r=p=>typeof p=="number"&&Number.isFinite(p)?p:null,a=r(n.temperature),s=r(n.templow),c=r(n.precipitation),l=Yo(n.condition).label,d=o&&a!==null?s!==null?m(i.tiles.weather.subTemp,{hi:Math.round(a),lo:Math.round(s),unit:o}):m(i.tiles.weather.subTempOnly,{hi:Math.round(a),unit:o}):null,u=c!==null&&c>=0&&e.precipUnit?m(i.tiles.weather.subRain,{x:c.toFixed(1),punit:me(e.precipUnit,6)}):null;return{condition:l,highText:a!==null?String(Math.round(a)):null,lowText:s!==null?String(Math.round(s)):null,rainText:u,detail:d?`${d}${u??""}`:u?u.replace(/^, /,""):null}}function us(e,t){let n=rr(e,"at"),o=n!==null?Date.parse(n):NaN,r=t&&Number.isFinite(o)?m(i.tiles.morning.subAt,{time:kt(o,t)}):i.tiles.morning.subNoTime;return e.band&&(r+=m(i.tiles.morning.subRange,{lo:Math.round(e.band[0]),hi:Math.round(e.band[1])})),e.confidence&&(r+=m(i.tiles.morning.subConfidence,{word:we[e.confidence]})),r}function xn(e,t,n,o=null){let r=t.entities,a=r.solar_tomorrow?$(e,r.solar_tomorrow):null,s=a!==null&&a>=0?a:null,c=n.items.pv_tomorrow,l;if(c.status==="OK"&&c.value!==null&&c.value>=0){let d=c.advice,u=d&&typeof d.day=="string"?d.day:null;if(u!==null&&o!==null&&u!==o)l=i.tiles.why.otherDay;else if(d&&d.usable===!1)l=i.tiles.why.insufficient;else{let p=c.band&&c.band[0]<=c.value&&c.value<=c.band[1]?c.band:null;return{kind:"corrected",kwh:c.value,range:p,basis:d&&d.source==="persistence"?"recent_days":"corrected",confidence:c.confidence,degraded:n.kind==="live"&&n.dataQuality==="DEGRADED",providerKwh:s,reason:null}}}else l=c.status===null?i.tiles.why.none:yn(c.status,c.note,n);return{kind:s!==null?"uncorrected":"none",kwh:s,range:null,basis:null,confidence:null,degraded:!1,providerKwh:s,reason:l}}function ps(e,t){let n=i.tiles.solarForecast.label,o=i.tiles.solarForecast;if(t.kind==="corrected"&&t.kwh!==null){let r=t.basis==="recent_days"?o.recent:o.corrected;return t.range&&(r+=m(o.range,{lo:t.range[0].toFixed(1),hi:t.range[1].toFixed(1)})),t.providerKwh!==null&&(r+=m(o.provider,{x:t.providerKwh.toFixed(1)})),t.confidence&&(r+=m(o.confidence,{word:we[t.confidence]})),t.degraded&&(r+=o.degraded),j("solar",n,"solar","forecast",De(t.kwh),r)}return t.kind==="uncorrected"&&t.kwh!==null?j("solar",n,"solar","forecast",De(t.kwh),`${o.uncorrected} ${t.reason??""}`.trim()):j("solar",n,"solar","forecast",G(e.entities.solar_tomorrow?o.cannotRead:i.tiles.notSetUp),"")}function _r(e,t,n,o,r,a=null,s=null){let c=t.entities,l=[];l.push(ps(t,s??xn(e,t,n)));let d=n.items.predicted_morning_soc;l.push(j("morning",i.tiles.morning.label,"battery","forecast",d.value!==null?bt(Fo(d.value)):G(yn(d.status,d.note,n)),us(d,a)));let u=kn(n);return l.push(j("grid",i.tiles.gridEnergy.label,"import","forecast",u!==null?De(u):G(n.items.charge_target.value!==null?i.tiles.gridEnergy.na:yn(n.items.charge_target.status,n.items.charge_target.note,n)),i.tiles.gridEnergy.sub)),o?l.push({key:"weather",label:i.tiles.weather.label,accent:"house",kind:"forecast",kindLabel:le.forecast,figure:ce(o.condition),sub:o.detail??""}):l.push(j("weather",i.tiles.weather.label,"house","forecast",G(r?"The forecast for tomorrow is not in the weather data.":c.weather?"The weather forecast has not arrived yet.":i.tiles.notSetUp),"")),l}function kn(e){let t=H(e.items.charge_target,"grid_charge_kwh");return t!==null&&t>=0?t:null}function yn(e,t,n){return e==="NO_ADVICE"?i.tiles.why.noAdvice:e==="BLOCKED"?i.tiles.why.blocked:e==="INSUFFICIENT_DATA"?i.tiles.why.insufficient:e==="WITHHELD"?i.tiles.why.withheld:n.numbersAllowed?t?`${t}.`:i.tiles.why.none:i.tiles.why.noFigures}var Mt=e=>`GBP ${e.toFixed(2)}`;function En(e,t,n,o,r){let a=n==="today"?i.cost.labelToday:i.cost.labelTomorrow,s=p=>({label:a,between:null,note:null,reason:p,kindWord:le.estimate}),c=t.entities,l=n==="today"?i.cost.noTariffToday:i.cost.noTariffTomorrow;if(o===null||!(o>=0))return s(i.cost.noEnergy);let d,u;if(r==="next"){if(!c.tariff_ready)return s(i.cost.notSetUpTomorrow);if(de(e,c.tariff_ready)!==!0){let g=c.today_cheap_rate?$(e,c.today_cheap_rate):null,h=c.today_peak_rate?$(e,c.today_peak_rate):null;return g===null||h===null||h<g?s(l):g<0?s(i.cost.negative):{label:a,between:m(i.cost.between,{a:Mt(o*g/100),b:Mt(o*h/100)}),note:i.cost.noteTodayRates,reason:null,kindWord:i.cost.estimateToday}}if(d=c.next_day_min_rate?$(e,c.next_day_min_rate):null,u=c.next_day_max_rate?$(e,c.next_day_max_rate):null,d===null||u===null||u<d)return s(i.cost.noTariffTomorrowRead)}else d=c.today_cheap_rate?$(e,c.today_cheap_rate):null,u=c.today_peak_rate?$(e,c.today_peak_rate):null;return d===null||u===null||u<d?s(l):d<0?s(i.cost.negative):{label:a,between:m(i.cost.between,{a:Mt(o*d/100),b:Mt(o*u/100)}),note:i.cost.note,reason:null,kindWord:le.estimate}}var f=e=>({tier:1,words:e}),I=(e,t)=>({tier:2,words:e,topic:t}),ee=e=>({tier:3,words:e}),Sn=Object.freeze({TARGET:f("The advised level covers the planned use plus a margin above your reserve."),SHORTFALL:f("Even a full charge may not cover the period, so some import is likely."),CHARGE_WINDOW_LIMIT:f("The charging window is too short to reach the full advised level."),CONSERVATIVE_DEMAND_DEFAULT:f("Overnight use is still a cautious default, not learned from your nights."),RETAIN_BATTERY:f("There is not enough history of your use yet, so the advice is to keep the battery well charged."),PV_CREDIT_IGNORED:f("Tomorrow's solar is not counted on to cover the night."),SOC_NOT_FRESH:f("The battery level is not fresh, so the grid energy needed is not stated."),WINDOW_NOT_OPEN:f("The charging window has not opened yet, so the grid energy needed is not stated yet."),CHANGED:f("The advice has changed since last time."),WINDOW_OVER:f("The charging window has already ended."),INVALID_DESIRED_MORNING_SOC:f("The morning level you want is not a valid percentage."),WRONG_DEMAND_KIND:ee("The overnight use figure came in a form the plan cannot use."),OVERNIGHT_LEARNED:f("Overnight use is learned from your recent nights."),PRIOR_BLENDED:f("Overnight use blends a standard pattern with your few recorded nights."),INSUFFICIENT_HISTORY:f("There is not enough history of your nights yet."),CONSERVATIVE_DEFAULT:f("Overnight use is a cautious default until enough nights are learned."),REGIME_UNKNOWN:f("A change in your routine cannot be judged yet."),REGIME_INSUFFICIENT_RECENT:f("The last nights have too little data, so the older pattern is used."),REGIME_LOW_RECENT:f("The last nights used far less than usual, so a return to normal use is planned for."),REGIME_HIGH_RECENT:f("The last nights used far more than usual, so the plan allows for that while it lasts."),STALE_HISTORY:f("No recent clean night was recorded, so older nights are used."),OUTLIERS_CLIPPED:I("A few unusual nights were limited so that one odd night cannot move the plan far.","unusual nights"),NIGHTS_EXCLUDED:I("Some nights are left out of the learning.","excluded nights"),DUPLICATE_NIGHTS_IGNORED:I("Some nights were recorded twice and are ignored.","duplicate nights"),INVALID_VALUES_IGNORED:I("Some night totals were not valid and are ignored.","invalid night totals"),TECHNICAL_MIN_OVERRIDES_USER_RESERVE:f("The battery and inverter need a higher minimum than your reserve, so that is used."),HA_RESERVE_RAISES_USER_RESERVE:f("A higher reserve from your settings is used for this plan."),PREF_RESERVE_RAISE:f("Your reserve raise preference is higher than your reserve, so it is used."),PREF_RESERVE_RAISE_UNKNOWN:f("The reserve raise preference cannot be read."),HA_RESERVE_HELPER_RAISE_ONLY:I("A reserve setting can only raise the advice, never lower it.","the reserve setting"),HA_RESERVE_HELPER_IGNORED:I("A reserve setting was ignored because it is old or not a percentage.","the reserve setting"),NO_DUMP_RANGE:f("A Dump to Grid would need a stop level above what the feature allows, so none is advised."),NO_HEADROOM:f("The battery is at or below the level it must keep, so there is nothing to export."),POWER_NOT_CHECKED:I("The export amount was not checked against the power limits.","the export limits"),STOP_LEVEL:f("A stop level keeps your reserve, a margin and the energy planned until the next refill."),EXPORT_LIMITS_UNKNOWN:f("The export limits are not known, so no export amount is advised."),CANNOT_COVER:f("The battery may not cover the house for the whole event, so some import is expected."),COVER:f("The battery can carry the house through the event and still keep energy for after it."),EXPORT:f("Some energy could also be exported without going below the minimum."),NO_EXPORT:f("The energy available to export is below the amount worth advising."),NO_EVENT_AHEAD:f("There is no Saving Session ahead."),NO_REFILL_AHEAD:f("The time of the next refill is not usable, so no Dump to Grid advice is given."),EVENT_AFTER_REFILL_NOT_MODELLED:f("The event comes after a charge window, which this advice does not plan for yet."),EVENT_SOC_OUT_OF_RANGE:I("The battery level planned for the event is not possible, so the plan is withheld.","the event plan"),EVENT_START_FROM_PLANNED_WINDOW_END:I("The event plan starts from the planned end of the charge.","the event plan"),EVENT_START_HELD_AT_RESERVE:I("The event plan starts from your reserve.","the event plan"),NO_SOC:f("There is no battery level reading, so no recommendation is possible."),STALE_SOC:f("The battery level reading is old, so export advice is withheld."),NO_WINDOW:f("No cheap charging window is known ahead."),PRE_WINDOW_FLOOR:f("The battery is predicted to fall below your reserve before the cheap window opens."),PRE_WINDOW_RISK:f("On a cautious path the battery could reach your reserve before the cheap window opens."),FLOOR_ETA:f("Without grid charging the battery would reach your reserve before the horizon."),EXPORT_WITHHELD:f("No export advice is given because an input is missing or out of date."),SESSION:f("A Saving Session is checked against what the battery can cover."),LOAD_BASELINE_GUARD:f("Recent use is below the longer baseline, so the plan keeps the longer baseline to stay cautious."),PV_FORECAST_REJECTED:f("A solar forecast was rejected as not plausible, so it is not used."),PRECHARGE_NEEDED:f("The battery is predicted to reach your reserve before the charge window opens."),PRECHARGE_TIME_UNKNOWN:I("A top-up before the window may be needed, but its time cannot be worked out.","the plan before the window"),PRECHARGE_NOT_ASSESSED:ee("A top-up before the window was not assessed."),PLAN_NO_TARGET:f("The plan has no charge target yet."),PLAN_BELOW_RESERVE_MARGIN:f("The window cannot reach your reserve plus a margin, so no plan is shown."),PLAN_NOT_OK:I("The morning level is not predicted because the plan is not ready.","the plan"),CHARGE_TARGET_NOT_OK:I("The morning level is not predicted because the charge target is not ready.","the charge target"),TARGET_ABOVE_HEADROOM_CEILING:I("The charge target is above the cautious solar headroom level; the target still applies.","the solar headroom"),RESERVE_RUNOUT_AHEAD:f("Without grid charging the battery would reach your reserve before the horizon."),MORNING_SOC_AT_RESERVE:f("On a cautious path the battery reaches your reserve before the morning, so the grid carries the house below it."),MORNING_SOC_ASSUMES_CHARGE:I("The morning level assumes the planned charge happens.","the morning level"),MORNING_SOC_FROM_CHARGE_TARGET:I("The morning level is worked out from the advised charge target.","the morning level"),CYCLING_COST_NOT_STATED:ee("The battery wear cost is not stated."),CHARGE_WINDOW_FROM_TARIFF:I("The charging window was checked against the verified tariff.","the charging window"),CHARGE_WINDOW_FROM_TOU_TABLE:I("The charging window comes from the inverter's schedule.","the charging window"),CHARGE_WINDOW_FROM_SOURCE:I("The cheap window comes from the charge window the plan judged.","the charging window"),CHARGE_WINDOW_TOU_INSIDE_TARIFF:I("The charging window lies inside the tariff's cheap band.","the charging window"),CHARGE_WINDOW_TOU_UNCHECKED:f("The tariff's rates do not cover the charging window, so it cannot be checked."),CHARGE_WINDOW_SOURCES_DISAGREE:f("The charging window is priced above the tariff's cheap band, so no window is assumed."),CHARGE_WINDOW_TARIFF_NOT_VERIFIED:I("The tariff is not verified, so it does not check the charging window.","the charging window"),CHARGE_WINDOW_UNKNOWN:f("No charging window is known: the inverter's schedule cannot be read or has none."),CHARGE_WINDOW_NOT_PRICED:ee("The charging window is not priced."),CHARGE_WINDOW_CROSSES_MIDNIGHT:f("The charging window runs past midnight, which the advice cannot use yet."),CHARGE_WINDOW_NOT_REPRESENTABLE:f("The charging window cannot be used by the advice (it covers the whole day or never occurs)."),GRID_CHARGE_CURRENT_LIMIT_NOT_MODELLED:I("The charge current limit is not part of the model.","the charge current limit"),GRID_CHARGE_LIMIT_UNKNOWN:f("The grid charge limit cannot be read, so no advice is shown."),TOU_CLAIM_CONFIGURED:ee("The inverter's schedule has a grid charging slot."),TOU_CLAIM_NOT_EXPECTED:ee("The inverter's schedule does not expect grid charging in the window."),TOU_CLAIM_UNCERTAIN:ee("The advice cannot promise that the inverter will charge from the grid."),STARTING:f("ECCO Intelligence is starting. The first result normally follows within a few minutes."),STALE:f("The last result is older than its validity."),PAUSED:f("ECCO Intelligence is paused."),SELF_TEST_FAILED:f("ECCO Intelligence failed its start-up self-test."),INPUT_EXPIRING:f("An input to the advice runs out before the next refresh, so the advice is withheld for now."),INPUTS_NOT_VERIFIED:f("The data checks did not pass, so this advice is withheld."),DATA_QUALITY_BLOCKED:f("Data quality is blocked, so no advice is shown."),PLANNING_INPUTS_MISSING:f("An input the plan rests on is not available."),CYCLE_INTERNAL_ERROR:f("ECCO Intelligence met an internal error and withheld its advice."),QUALITY_INTERNAL_ERROR:f("A data check met an internal error, so advice is withheld."),PAUSE_CONTROL_MISSING:f("ECCO Intelligence cannot see its pause switch."),PAUSE_CONTROL_INVALID:f("ECCO Intelligence cannot read its pause switch."),PUBLISHED_TEXT_REDACTED:ee("A detail of a finding is not shown in published text."),NOT_VERIFIED:I("The tariff is not verified.","the tariff rates"),TZ_INVALID:f("The site time zone cannot be used, so no advice is shown."),SITE_DECISIONS_INVALID:f("A recorded site decision is not valid, so no advice is shown until it is corrected."),BASE_CONFIG_MISSING:f("There is no usable site configuration yet."),SITE_CONFIG_NOT_DECIDED:f("The battery configuration is not fully decided yet."),SITECONFIG_INVALID:f("The decided site values do not make a valid configuration."),DEMAND_NOT_AVAILABLE:f("Overnight use is not available yet, so no charge target is advised."),DEMAND_UNKNOWN:f("Tomorrow's use is missing or not a valid number."),DEMAND_INSUFFICIENT:f("The use figures rest on too little history."),INVALID_INPUT:f("An input to the advice is not valid."),INVALID_EVENT:f("The Saving Session times are not valid."),INVALID_WINDOW:f("The charging window times are not valid."),CHARGE_WINDOW:f("The cheap charging window is open or its state is unknown, so no Dump to Grid is advised."),SAVING_SESSION:f("A Saving Session is running or starts within three hours, so no Dump to Grid is advised."),OVERNIGHT_PERIOD_INVALID:f("The period between one charging window and the next cannot be measured, so overnight use is withheld."),DECISIONS_MISSING:f("The site decisions are missing, so no history is used for learning."),NOW_INVALID:f("The time of this cycle is not valid, so no history is used."),INVALID_SESSION:f("The Saving Session times are not valid."),INVERTER_STATUS:f("The inverter is not reporting a healthy state, so export advice is withheld."),INVERTER_NOT_HEALTHY:f("The inverter is not reporting a healthy state, so export advice is withheld."),INVERTER_CLOCK_OFFSET:f("The inverter clock is out of step, so advice that depends on the window is withheld."),LOAD_HISTORY_INSUFFICIENT:f("There is not enough history of the house's use to forecast it."),PV_FORECAST_INSUFFICIENT:f("There is not enough solar history to rate tomorrow's forecast."),PV_FORECAST_IMPLAUSIBLE:f("Tomorrow's solar forecast is not plausible, so it is not used."),PV_NO_OUTPUT_VS_FORECAST:f("The solar panels made almost nothing on recent days although the forecast said they would, so the forecast is not rated."),PLANNING_FLOOR_ADVICE_HONOURS:ee("The advice honours the planning floor."),PLANNING_FLOOR_DISPLAY_ONLY:ee("The planning floor is shown but not applied to this advice."),VALUE_PROJECTED:ee("A savings range was projected against the baselines.")}),yr=[["HISTORY_","your usage history"],["TARIFF_","the tariff rates"],["VALUE_","the price estimate"],["TOU_","the inverter's schedule"],["CHARGE_WINDOW_","the charging window"],["DST_","the clock change"],["DECISION_","site settings"],["EFFICIENCY_","site settings"],["CAPACITY_","the battery capacity"],["SITE_","site settings"],["ACCEPT_","site settings"],["PHYSICAL_","site settings"],["PLANNING_FLOOR_","site settings"],["FEATURE_STOP_","site settings"],["CALLER_","site settings"],["BASELINE_","a comparison baseline"],["RESERVE_HELPER_","the reserve setting"],["HA_RESERVE_","the reserve setting"],["PREF_RESERVE_","the reserve setting"],["FRESHNESS_OVERRIDE_","freshness settings"],["CONFIG_LIVENESS_","live readings"],["LIVENESS_","live readings"],["SNAPSHOT_","live readings"],["READING_","live readings"],["INPUT_","live readings"],["LIVE_INPUTS_","live readings"],["ONLINE_FLAG_","live readings"],["TELEMETRY_","live readings"],["SUPERVISION_","live readings"],["SOC_","live readings"],["BATTERY_SIGN_","live readings"],["CT_SIGN_","live readings"],["HOUSE_POWER_","live readings"],["POWER_BALANCE_","live readings"],["POWER_LOSS_","live readings"],["LOAD_FALSE_","live readings"],["PROTECTION_LEVEL_","live readings"],["PV_","the solar forecast"],["SOLCAST_","the solar forecast"],["EVENT_","the event plan"]],hs=[[/^DECISION_D[1-9]_OPEN$/,f("A site decision has not been recorded yet, so battery advice is withheld.")],[/^DECISION_D[1-9]_INVALID$/,f("A recorded site decision is not valid, so no advice is shown until it is corrected.")],[/^(?:STALE|UNKNOWN)_[A-Z0-9_]+$/,I("An input to the advice is out of date or cannot be read.","live readings")]],fs="ECCO Intelligence gave a reason this card does not know ({code}).",gs="ECCO Intelligence gave a condition this card does not know ({code}).",xr=/^[A-Z][A-Z0-9_]{1,63}$/,ms=(e,t)=>Object.prototype.hasOwnProperty.call(e,t);function kr(e){return typeof e=="string"&&xr.test(e)?e:"unreadable code"}function Er(e){if(typeof e!="string"||!xr.test(e))return null;if(ms(Sn,e))return{words:Sn[e],source:"exact"};for(let[t,n]of hs)if(t.test(e))return{words:n,source:"pattern"};for(let[t,n]of yr)if(e.startsWith(t))return{words:{tier:2,words:`A check on ${n} raised a note.`,topic:n},source:"family"};return null}function Sr(e){let t=Er(e);return t?{...t.words,known:!0}:{tier:1,words:fs.replace("{code}",kr(e)),known:!1}}function Ar(e){let t=Er(e);if(!t)return{text:gs.replace("{code}",kr(e)).replace(/\.$/,""),known:!1};let n=t.source==="family"&&t.words.topic?`a check on ${t.words.topic} did not pass`:t.words.words.replace(/\.$/,"");return{text:n.charAt(0).toLowerCase()+n.slice(1),known:!0}}var An=Object.freeze({DEMAND:"tomorrow's use",RESERVE:"your reserve",DESIRED_MORNING_SOC:"the morning level you want",MAX_SOC:"the highest allowed level",CHARGE_WINDOW:"the window length",NO_DEMAND_EVIDENCE:"no history of your use yet"});function Mr(e){return typeof e=="string"&&Object.prototype.hasOwnProperty.call(An,e)?An[e]:null}var _d=Object.freeze(Object.keys(An)),yd=Object.freeze(Object.keys(Sn)),xd=Object.freeze(yr.map(e=>e[0]));function Tr(...e){for(let t of e)if(t.length>0&&t[0])return Ar(t[0].code).text;return null}function Nr(e){if(e.pause==="on")return{state:"paused"};if(e.kind==="not_publishing")return{state:"blocked",variant:"not_publishing",condition:null};if(e.kind==="not_recognised")return{state:"blocked",variant:"not_recognised",condition:null};if(e.kind==="null")switch(e.status){case"PAUSED":return{state:"paused"};case"STALE":return{state:"stale",why:"stale",lastMs:e.lastGoodMs};case"SELF_TEST_FAILED":return{state:"blocked",variant:"failed",condition:null};default:return{state:"nodata",variant:"starting"}}if(e.withheld==="expired")return{state:"stale",why:"expired",lastMs:e.generatedMs};if(e.withheld==="clock_ahead")return{state:"stale",why:"clock_ahead",lastMs:e.generatedMs};if(e.withheld==="watchdog_off")return{state:"stale",why:"watchdog_off",lastMs:e.generatedMs};let t=e.items.charge_target;switch(e.status){case"BLOCKED":return{state:"blocked",variant:"blocked",condition:Tr(e.blockers,t.blockers)};case"INSUFFICIENT_DATA":return{state:"nodata",variant:"nodata"};case"NO_ADVICE":return{state:"idle"};case"OK":return t.value!==null?{state:"planned",targetPct:t.value}:t.status==="NO_ADVICE"?{state:"idle"}:t.status==="BLOCKED"?{state:"blocked",variant:"blocked",condition:Tr(t.blockers,e.blockers)}:t.status==="INSUFFICIENT_DATA"?{state:"nodata",variant:"nodata"}:{state:"nodata",variant:"updating"};default:return{state:"nodata",variant:"nodata"}}}function Mn(e,t,n){switch(e.state){case"paused":return{headline:i.state.paused.headline,detail:[i.state.paused.detail]};case"stale":{let o=e.lastMs!==null?t(e.lastMs):null,r=[i.state.stale.detail];return e.why==="clock_ahead"&&r.unshift(i.state.stale.clockAhead),e.why==="watchdog_off"&&r.unshift(i.state.stale.watchdog),{headline:o?m(i.state.stale.headline,{time:o}):i.state.stale.headlineNoTime,detail:r}}case"blocked":return{headline:e.variant==="failed"?i.state.blocked.failed:e.variant==="not_publishing"?i.state.blocked.notPublishing:e.variant==="not_recognised"?i.state.blocked.notRecognised:e.condition?m(i.state.blocked.headline,{condition:e.condition}):i.state.blocked.headlineNoCondition,detail:[i.state.blocked.detail]};case"nodata":return e.variant==="starting"?{headline:i.state.nodata.headline,detail:[i.state.nodata.starting,i.state.nodata.startingDetail]}:e.variant==="updating"?{headline:i.state.nodata.headline,detail:[i.state.nodata.updating,i.state.nodata.detail]}:{headline:i.state.nodata.headline,detail:[i.state.nodata.detail]};case"idle":return{headline:m(i.state.idle.headline,{day:n}),detail:[i.state.idle.detail]};default:return null}}function Or(e){return e.on.length>1?"several":e.on.length===1?e.on[0]:e.notSetUp||e.unreadable.length>0?"unknown":"none"}function Tn(e){return e==="gentle"?i.state.running.gentle:e==="free_power"?i.state.running.free_power:e==="dump"?i.state.running.dump:e==="several"?i.state.running.several:e==="none"?i.state.running.none:i.state.running.unknown}function Cr(e,t,n,o,r=!0){let a=t.entities,s=a.gentle_target?$(e,a.gentle_target):null,c=a.gentle_target_basis?U(e,a.gentle_target_basis):null,l=o.readable?o.windows.find(h=>h.targetPct!==null)?.targetPct??null:null,d=s!==null&&s>=0&&s<=100?s:null,u=Math.round(n),p=h=>h===null?null:Math.round(h)!==u,g=h=>m(i.state.planned.ifGentleRuns,{advice:u,target:Math.round(h)});return c==="CONFIGURED"&&d!==null?d===n||Math.round(d)===u?{line:m(i.state.planned.agree,{advice:u,target:Math.round(d)}),differs:!1}:{line:r?m(i.state.planned.usesYours,{advice:u,target:Math.round(d)}):g(d),differs:!0}:c==="INTENT_ACCEPTED"&&d!==null?{line:r?m(i.state.planned.usesAdvice,{advice:u,used:Math.round(d)}):g(d),differs:p(d)}:c==="INTENT_CLAMPED"&&d!==null?{line:r?m(i.state.planned.usesClamped,{advice:u,used:Math.round(d)}):g(d),differs:p(d)}:c==="INTENT_INVALID_FALLBACK"&&d!==null?{line:r?m(i.state.planned.usesYoursFallback,{advice:u,target:Math.round(d)}):g(d),differs:p(d)}:d===null&&l!==null?{line:m(i.state.planned.scheduleOnly,{advice:u,target:Math.round(l)}),differs:p(l)}:d!==null?{line:m(i.state.planned.unsure,{advice:u,target:Math.round(d)}),differs:p(d)}:{line:m(i.state.planned.noTarget,{advice:u}),differs:null}}function Ir(e,t,n=!1){let o=[];return e!==null&&o.push(m(i.state.planned.partImport,{x:e.toFixed(1)})),t!==null&&o.push(m(n?i.state.planned.partSolarUncorrected:i.state.planned.partSolar,{x:t.toFixed(1)})),o.length?m(i.state.planned.expected,{parts:o.join(", ")}):null}function Nn(e,t,n,o){if(!t)return null;let r=e[t];if(!r||typeof r.state!="string")return null;let a=Bo(r,o);if(a.size===0)return null;let s=[];for(let c of fn(n,o)){let l=a.get(hn(c,o));if(!l||!Number.isFinite(l.estimate)||l.estimate<0)continue;let d=ue(c,o);s.push({minute:d.hour*60+d.minute,kwh:l.estimate})}return s.length===0?null:{points:s,peakKwh:Math.max(...s.map(c=>c.kwh)),totalKwh:s.reduce((c,l)=>c+l.kwh,0)}}var bs=[{from:/\bGrid ticks of the TOU slots\b/gi,to:"Grid tick of each time slot"},{from:/\b(?:the\s+)?lease is (?:active|open)\b/gi,to:"a charge session is open"},{from:/\blease ends\b/gi,to:"the charge ends"},{from:/\bregister 230\b/gi,to:"charge current"},{from:/\bdurable records?\b/gi,to:"saved inverter settings"},{from:/\bsnapshots?\b/gi,to:"saved inverter settings"},{from:/\bimport ceiling\b/gi,to:"house import limit"},{from:/\brecovery latch\b/gi,to:"recovery waiting to be cleared"},{from:/\bdead-?man\b/gi,to:"5-minute safety timer"},{from:/\bSHADOW\b/g,to:"advice only"}],ws=e=>e&&e.charAt(0).toUpperCase()+e.slice(1);function Rr(e){let t=String(e);for(let n of bs)t=t.replace(n.from,(o,r,a)=>r===0||/[.!?:]\s*$/.test(a.slice(0,r))?ws(n.to):n.to);return t.replace(/(\d)[ \t]?%/g,"$1 %")}var B=(...e)=>e.join(""),vs=[B("Partial protection"," only"),B("can still"," be pressed"),B("firmware gate (a"," flash"),B("Fallback"," V1"),B("in ","V1"),B("Known","-Good"),B("OPEN THE SAFETY"," TAB"),B("Observe"," only"),B("Backup"," reserve"),B("failback"," shadow"),B("Stage"," A")];function _s(e){let t=String(e),n=t.toLowerCase(),o=[];for(let r of vs)(r===B("Backup"," reserve")||r===B("failback"," shadow")?n.includes(r.toLowerCase()):t.includes(r))&&o.push(r);return o}var ys=["registers?","modbus","leases?","snapshots?","transactions?","watchdog","soc","pv","ct","f4","dead-?man","failback","v1","known-good","fallback","tou","write-enable","profile v2"],xs=["SHADOW","END","Force","Accept"],ks="sensor|binary_sensor|button|switch|input_boolean|input_number|input_select|input_text|input_datetime|input_button|script|automation|number|select|text|datetime|light|climate|weather|sun|person|update|event|time|date|counter|timer|scene|media_player|calendar|fan|cover|lock|siren|vacuum|water_heater",Es=new RegExp(`\\b(?:${ks})\\.[a-z0-9_]{3,}\\b`,"g"),Ss=new RegExp(`\\b(?:${ys.join("|")})\\b`,"gi"),As=new RegExp(`\\b(?:${xs.join("|")})\\b`,"g"),Ms=/\b(?:press|tap|click|hit|use|try|choose|select|run)\s+(?:END|Force|Accept|Start)\b|(?<!\b(?:not|never|cannot|can't|no room to|room to|nothing to)\s)\b(?:raise|increase|turn up)\s+(?:the\s+)?(?:current|limit|import limit|reserve)\b/gi;function Je(e,t,n,o){n.lastIndex=0;for(let r of o.matchAll(n))e.push({rule:t,match:r[0]})}function Pr(e){let t=String(e),n=[];$o(t)||n.push({rule:"not-ascii",match:t.replace(/[\x20-\x7e]/g,"")}),t.length>200&&n.push({rule:"too-long",match:`${t.length} characters`}),t.includes("!")&&n.push({rule:"exclamation",match:"!"}),Je(n,"percent-spacing",/\d%/g,t),Je(n,"forbidden-word",Ss,t),Je(n,"forbidden-word",As,t),Je(n,"entity-id",Es,t),t.includes("ecco_")&&n.push({rule:"ecco-substring",match:"ecco_"});for(let o of _s(t))n.push({rule:"outdated-phrase",match:o});return Je(n,"advises-action",Ms,t),n}var Dr=4;function $r(e){return typeof e.confidence=="string"&&e.confidence.trim().toLowerCase()==="low"||e.intelligenceOk===!1||e.adviceDiffers===!0}var Ts={charge_target:"charge target",overnight_demand:"overnight use",pv_tomorrow:"solar tomorrow",predicted_morning_soc:"morning level",export_event:"export event",dump_to_grid:"Dump to Grid"};function Ns(e){let t=new Set,n=[],o=(r,a)=>{for(let s of r)t.has(s)||(t.add(s),n.push({code:s,from:a}))};for(let r of["charge_target","overnight_demand","pv_tomorrow","predicted_morning_soc"])o(e.items[r].reasons,Ts[r]??r);return o(e.reasons,"status"),n}var $e=e=>e.toFixed(1);function Lr(e){let{intel:t}=e,n=t.items.charge_target,o=[],r=[],a=[],s=Mr(n.advice?n.advice.binding_constraint:null);s&&o.push({text:m(i.why.binding,{what:s}),rank:0});let c=H(n,"demand_planning_kwh"),l=H(n,"pv_credit_used_kwh"),d=H(n,"net_need_kwh");c!==null&&d!==null&&o.push({text:l!==null&&l>0?m(i.why.need,{use:$e(c),pv:$e(l),need:$e(d)}):m(i.why.needNoSolar,{use:$e(c),need:$e(d)}),rank:1});let u=c!==null&&d!==null;for(let{code:w,from:N}of Ns(t)){let x=Sr(w);if(a.push({code:w,words:x.words,tier:x.tier,known:x.known,from:N}),!x.known)o.push({text:x.words,rank:2});else if(x.tier===1){if(w==="TARGET"&&(s||u))continue;o.push({text:x.words,rank:2})}else x.tier===2&&x.topic&&!r.includes(x.topic)&&r.push(x.topic)}let p=t.items.pv_tomorrow;p.value!==null&&l!==null&&o.push({text:m(i.why.solar,{x:$e(p.value),use:l>0?i.why.solarCounted:i.why.solarNotCounted}),rank:3});let g=H(n,"effective_reserve_pct");g!==null&&o.push({text:m(i.why.reserve,{x:Math.round(g)}),rank:4}),r.length>0&&o.push({text:m(i.why.background,{topics:r.join(", ")}),rank:5}),o.sort((w,N)=>w.rank-N.rank);let h=o.slice(0,Dr).map(w=>w.text),b=o.length-h.length;return{summary:i.why.advice,open:e.open,clauses:h.length>0?h:[t.numbersAllowed?i.why.none:i.why.unreadable],moreNote:b>0?i.why.more:null,statement:i.why.statement,neverProposes:i.why.neverProposes,assumptions:i.why.assumptions,codes:a}}function On(e){if(e===null)return null;let t=me(Rr(e),190);return t.length>0&&Pr(t).length===0?t:null}function Wr(e){let t=[];if(e.gentleRunning){let o=On(e.gentleSentence);t.push(o?m(i.why.todayAuto,{sentence:o}):i.why.todayRunning)}for(let o of e.overrides)t.push(m(i.why.todayOverride,{label:o.label,until:e.fmtUntil(o)}));if(e.tariffBand){let o=me(e.tariffBand,24).toLowerCase();e.ratePence!==null&&e.ratePence>=0?t.push(m(i.why.todayTariff,{band:o,rate:Go(e.ratePence).n})):t.push(m(i.why.todayTariffBand,{band:o}))}e.outlookMin!==null&&e.outlookMin>=0&&t.push(m(i.why.todayOutlook,{time:vt(e.outlookMin).text}));let n=t.slice(0,Dr);return{summary:e.gentleRunning?i.why.current:i.why.today,open:e.open,clauses:n.length>0?n:[i.why.todayNone],moreNote:t.length>n.length?i.why.more:null,statement:i.why.statement,neverProposes:null,assumptions:null,codes:[]}}function Fr(e,t,n){let o=i.status.word,r,a="warn";e.kind==="not_publishing"?(r=o.notPublishing,a="alert"):e.kind==="not_recognised"?(r=o.notRecognised,a="alert"):t.state==="paused"?r=o.paused:t.state==="stale"?r=o.stale:e.kind==="null"?(r=e.status==="SELF_TEST_FAILED"?o.failed:o.starting,a=e.status==="SELF_TEST_FAILED"?"alert":"warn"):e.status==="OK"?(r=o.ok,a="ok"):e.status==="NO_ADVICE"?(r=o.okNothing,a="ok"):e.status==="BLOCKED"?r=o.blocked:r=o.noData;let s=e.kind==="live"?i.status.quality[e.dataQuality]??i.status.quality.UNKNOWN:i.status.quality.UNKNOWN,c=t.state==="stale",l=c&&t.state==="stale"&&t.lastMs!==null?t.lastMs:e.generatedMs,d=l===null?i.status.noResult:m(c?i.status.updatedStale:i.status.updated,{time:n(l)});return{intelligence:r,quality:s,updated:d,tone:a,stale:c}}var Os=e=>e?we[e]:null;function Gr(e){try{return Cs(e)}catch{let t={status:null,generated:null,valid:null,withheld:"",pause:"unknown",watchdog:"unknown",integration:null,items:[],ids:[]};return{ready:!1,notice:i.notes.failed,nowMs:e.nowMs,tz:null,todayKey:null,tomorrowKey:null,advice:"blocked",intelOk:!1,status:{intelligence:i.status.word.notPublishing,quality:i.status.quality.UNKNOWN,updated:i.status.noResult,tone:"alert",stale:!1},today:null,tomorrow:null,geek:t}}}function Cs(e){let{states:t,cfg:n,nowMs:o}=e,r=nr(t,o),a=Nr(r),s=a.state==="planned"?r:or(r),c=a.state==="planned"||a.state==="idle",l=Is(s,n),d=typeof e.tz=="string"&&pn(e.tz)?e.tz:null,u=typeof o=="number"&&Number.isFinite(o)&&o>0,p={nowMs:o,tz:d,advice:a.state,intelOk:c,geek:l};if(!d||!u){let M=Fr(s,a,()=>"--:--");return{...p,ready:!1,notice:d?i.notes.noClock:i.notes.noTimeZone,todayKey:null,tomorrowKey:null,status:M,today:null,tomorrow:null}}let g=M=>kt(M,d),h=yt(o,d),b=qo(o,d),w=_t(h),N=xt(o,d),x=be(h,N),A=n.entities,S=dr(t,n,s,o,d),z=fr(t,A.gentle_auto_inputs),te=On(A.gentle_status?U(t,A.gentle_status):null),Y={which:"today",key:h,dn:w,nowMs:o,nowAbs:x,nowMinute:N,tz:d},y={which:"tomorrow",key:b,dn:w+1,nowMs:o,nowAbs:x,nowMinute:N,tz:d},T=Or(S.running),W=bn(S,Y,Nn(t,A.solcast_today,h,d)),ne=wn(S,Y,{gentleSentence:te,gentleTargetPct:z.ok?z.targetPct:null,gridKwh:null}),D,ve,Ae;if(T==="gentle"||T==="free_power"||T==="dump"||T==="several"||T==="unknown")D="running",ve=Tn(T),Ae=[i.state.running.detail];else{let M=Mn(a,g,i.dayWord.today);if(a.state==="paused"||a.state==="stale"||a.state==="blocked"||a.state==="nodata")D=a.state,ve=M.headline,Ae=M.detail;else{let X=hr(ne);X?(D="planned",ve=m(i.state.planned.today,{Day:i.day.today,what:X.title,time:X.time}),Ae=[X.id.startsWith("win-open")&&St(S.gentleStart)?i.plan.who.detail[S.gentleStart.why]:i.state.planned.todayDetail]):a.state==="idle"?(D="idle",ve=M.headline,Ae=M.detail):(D="running",ve=Tn("none"),Ae=[i.state.running.detail])}}let _e=z.ok?z:null,Pn=S.windows.readable?S.windows.windows:null,It=null;if(Pn){let M=null;for(let X of Pn)for(let st of[w-1,w,w+1]){let q=st*1440+X.startMin;q+X.lengthMin>x&&(M===null||q<M)&&(M=q)}M!==null&&(It=Math.floor(M/1440)<=w?"today":"next")}let na=_e&&_e.kwhToAdd!==null&&_e.efficiency!==null?_e.kwhToAdd/_e.efficiency:null,oa=It===null?{label:i.cost.labelToday,between:null,note:null,reason:i.cost.noWindow,kindWord:le.estimate}:En(t,n,"today",_e&&_e.done===!0?0:na,It),ra=A.battery_time_to_reserve?$(t,A.battery_time_to_reserve):null,Rt=A.tariff_band?U(t,A.tariff_band):null,aa=A.import_rate?$(t,A.import_rate):null,ia=M=>M.dayKey===h?R(M.minute):`${pe(M.dayKey)} ${R(M.minute)}`,sa=Wr({gentleRunning:T==="gentle",gentleSentence:A.gentle_status?U(t,A.gentle_status):null,overrides:S.overrides.rows,tariffBand:Rt&&Rt!=="Unknown"?Rt:null,ratePence:aa,outlookMin:ra,open:!1,fmtUntil:ia}),ca=T==="gentle"?"gentle":T==="free_power"?"free":T==="dump"?"dump":"accent",la=T==="free_power"?"free":T==="dump"?"dump":"gentle",Pt={text:i.pill.advice,tone:"info",live:!1},da=T==="gentle"||T==="free_power"||T==="dump"?[{text:i.pill.running,tone:la,live:!0},Pt]:[Pt],ua={which:"today",key:h,dateLabel:pe(h),eyebrow:`${i.day.today}, ${pe(h)}`,state:D,activity:T,headline:ve,detail:Ae,pills:da,accent:ca,confidence:Qe(),confidenceCaption:i.confidence.todayCaption,why:sa,lanes:W,steps:ne,stepsFootnote:vn(S),tiles:wr(t,n,z),cost:oa,dock:{eyebrow:`${i.day.today}, ${pe(h)}`,headline:ve,weatherLine:null,solarChip:null,confidenceWord:Qe().word,confidenceNote:null,confidenceN:0},gentle:S.gentleStart,solar:null},Dt=kn(s),Me=e.weather?vr(e.weather,b):null,pa=bn(S,y,Nn(t,A.solcast_tomorrow,b,d)),he=xn(t,n,a.state==="idle"?r:s,b),nt=a.state!=="planned"?null:Cr(t,n,a.targetPct,S.windows,!St(S.gentleStart)),ot=A.gentle_target?$(t,A.gentle_target):null,ha=wn(S,y,{gentleSentence:null,gentleTargetPct:ot!==null&&ot>=1&&ot<=100?ot:null,gridKwh:a.state==="planned"?Dt:null}),$t,rt,oe=[],at;if(a.state==="planned"){$t="planned";let M=S.windows.readable?S.windows.windows.find(q=>!q.whole):void 0,X=Math.round(a.targetPct);if(M){let q=R(M.startMin),ct=R(M.endMin);rt=m(i.state.planned.headline,{Day:i.day.tomorrow,target:X,from:q,to:ct}),at=m(i.state.planned.dock,{target:X,from:q,to:ct})}else rt=m(i.state.planned.headlineNoWindow,{Day:i.day.tomorrow,target:X}),at=m(i.state.planned.dockNoWindow,{target:X}),oe.push(i.state.planned.detailNoWindow);if(nt&&oe.push(nt.line),M){let q=H(s.items.charge_target,"pv_credit_used_kwh"),ct=q===null?"":q>0?m(i.state.planned.coversSolar,{x:q.toFixed(1)}):i.state.planned.coversSolarNone;oe.push(m(i.state.planned.covers,{time:R(M.startMin),solar:ct}))}let st=Ir(Dt,he.kwh,he.kind==="uncorrected");st&&oe.push(st),M&&St(S.gentleStart)&&oe.push(i.plan.who.detail[S.gentleStart.why]),oe.push(i.state.planned.actual)}else{let M=Mn(a,g,i.dayWord.tomorrow);$t=a.state,rt=M.headline,at=M.headline,oe=M.detail,a.state==="stale"&&s.lastGoodMs!==null&&a.lastMs!==s.lastGoodMs&&oe.push(m(i.state.stale.lastGood,{time:g(s.lastGoodMs)}))}let Le=[{label:i.confidence.part.charge,level:s.items.charge_target.confidence},{label:i.confidence.part.solar,level:s.items.pv_tomorrow.confidence},{label:i.confidence.part.overnight,level:s.items.overnight_demand.confidence}],Z=a.state==="planned"?mr(Le):Qe(Le),it;a.state!=="planned"?it=i.confidence.noAdvice:Z.rated?it=m(i.confidence.tomorrowCaption,{n:Le.length,parts:Z.parts.map(M=>`${M.label} ${M.word}`).join(", ")}):it=m(i.confidence.notRatedParts,{parts:Le.filter(M=>M.level===null).map(M=>M.label).join(", ")});let fa=$r({confidence:Z.level?Z.level.toLowerCase():null,intelligenceOk:c,adviceDiffers:nt?nt.differs:null}),ga=a.state==="planned"&&(Z.level===null||Z.level==="LOW"||Z.level==="INSUFFICIENT"),Dn=s.items.pv_tomorrow,ma=he.kind==="corrected"||Dn.value===null?s:{...s,items:{...s.items,pv_tomorrow:{...Dn,value:null,band:null,advice:null}}},ba=Lr({intel:ma,open:fa||ga}),wa=[Pt],va=En(t,n,"tomorrow",a.state==="planned"?Dt:null,"next"),$n=`${i.day.tomorrow}, ${pe(b)}`,_a=Me?Me.detail?m(i.dock.weatherLine,{cond:Me.condition,temps:Me.detail}):Me.condition:null,ya={which:"tomorrow",key:b,dateLabel:pe(b),eyebrow:$n,state:$t,activity:null,headline:rt,detail:oe,pills:wa,accent:"gentle",confidence:Z,confidenceCaption:it,why:ba,lanes:pa,steps:ha,stepsFootnote:vn(S),tiles:_r(t,n,s,Me,e.weather!==null&&e.weather.daily!==null,d,he),cost:va,dock:{eyebrow:$n,headline:at,weatherLine:_a,solarChip:he.kwh!==null?m(he.kind==="corrected"?i.dock.solarForecast:i.dock.solarUncorrected,{x:he.kwh.toFixed(1)}):null,confidenceWord:Z.word,confidenceNote:Z.rated?m(i.dock.lowestOf,{n:Le.length}):null,confidenceN:Z.n},gentle:S.gentleStart,solar:he};return{...p,ready:!0,notice:null,todayKey:h,tomorrowKey:b,status:Fr(s,a,g),today:ua,tomorrow:ya}}function Is(e,t){let n=[...Object.values(se),...Object.values(t.entities).filter(o=>typeof o=="string")];return t.entity_prefix&&n.push(`sensor.${t.entity_prefix}_ecco_timezone1_time (to 6)`),{status:e.status,generated:e.generatedMs===null?null:new Date(e.generatedMs).toISOString(),valid:e.validMs===null?null:new Date(e.validMs).toISOString(),withheld:e.withheld,pause:e.pause,watchdog:e.watchdog,integration:e.integrationVersion,items:Object.values(e.items).map(o=>({key:o.key,status:o.status,confidence:Os(o.confidence),reasons:o.reasons,blockers:o.blockers.map(r=>r.code)})),ids:n}}var Ur=`:host,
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
`,Hr=`.ecco-scope {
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
`;var Rs=Ut`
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
`,zr=[Fe(Ur),Fe(Hr),Rs];var Vr={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},Kr=e=>(...t)=>({_$litDirective$:e,values:t}),Tt=class{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,n,o){this._$Ct=t,this._$AM=n,this._$Ci=o}_$AS(t,n){return this.update(t,n)}update(t,n){return this.render(...n)}};var et=class extends Tt{constructor(t){if(super(t),this.it=E,t.type!==Vr.CHILD)throw Error(this.constructor.directiveName+"() can only be used in child bindings")}render(t){if(t===E||t==null)return this._t=void 0,this.it=t;if(t===ae)return t;if(typeof t!="string")throw Error(this.constructor.directiveName+"() called with a non-string value");if(t===this.it)return this._t;this.it=t;let n=[t];return n.raw=n,this._t={_$litType$:this.constructor.resultType,strings:n,values:[]}}};et.directiveName="unsafeHTML",et.resultType=1;var Nt=Kr(et);var Cn={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",shield:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3z",shieldcheck:"M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",bolt:"M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",calendar:"M5 5.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1zM4 10h16M8 3.5v4M16 3.5v4",info:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5.5M12 7.6v.01",check:"M5 12.5l4.5 4.5L19 7.5",stop:"M8.3 3h7.4L21 8.3v7.4L15.7 21H8.3L3 15.7V8.3L8.3 3zM9.5 9.5h5v5h-5z",gauge:"M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",sparkle:"M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",chart:"M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",lock:"M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3M12 14.5v2.5",undo:"M9 6L4 11l5 5M4 11h9a6 6 0 0 1 6 6v1",bell:"M6 17v-6a6 6 0 0 1 12 0v6l1.5 2h-15L6 17zM10 21h4",eye:"M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",arrowin:"M12 4v12M7 11l5 5 5-5M5 20h14",arrowout:"M12 20V8M7 13l5-5 5 5M5 4h14",close:"M6 6l12 12M18 6L6 18",cloud:"M7.5 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.3 1.7 3.6 3.6 0 0 1-.6 7.26H7.5z",sliders:"M4 7h8M16 7h4M4 17h4M12 17h8M14 4.5v5M10 14.5v5",play:"M8 5.5v13l11-6.5L8 5.5z",pause:"M8.5 5.5v13M15.5 5.5v13",menu:"M4 7h16M4 12h16M4 17h16",plus:"M12 5v14M5 12h14",minus:"M5 12h14",back:"M19 12H6M11 6l-6 6 6 6"},du=Object.freeze(Object.keys(Cn)),jr=e=>typeof e=="string"&&Object.prototype.hasOwnProperty.call(Cn,e),Br=e=>`i-${e}`;function Yr(e){let t=new Set,n="";for(let o of e){if(!jr(o))throw new RangeError(`unknown icon name: ${String(o)}`);t.has(o)||(t.add(o),n+=`<symbol id="${Br(o)}" viewBox="0 0 24 24"><path d="${Cn[o]}"/></symbol>`)}return`<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">${n}</svg>`}function Xr(e,t={}){if(!jr(e))throw new RangeError(`unknown icon name: ${String(e)}`);return`<svg class="${["ecco-icon",t.size?`ecco-icon--${t.size}`:"",t.cls&&/^[A-Za-z0-9_ -]+$/.test(t.cls)?t.cls:""].filter(Boolean).join(" ")}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#${Br(e)}"/></svg>`}var tt=(e,t="")=>v`${Nt(Xr(e,t?{cls:t}:{}))}`;function In(e){let t=e.live?v`<span class="ecco-pill__dot"></span>`:E;return v`<span class="ecco-pill ${Ps(e.tone)} ${e.live?"ecco-pill--live":""}">${t}${e.text}</span>`}function Ps(e){switch(e){case"gentle":return"ecco-a-gentle";case"free":return"ecco-a-free";case"dump":return"ecco-a-dump";case"ok":return"ecco-t-ok";case"warn":return"ecco-t-warn";case"alert":return"ecco-t-alert";case"neutral":return"ecco-t-neutral";default:return"ecco-a-accent"}}function Rn(e,t){let n=m(i.aria.confidence,{word:e.word});return v`<span class="ecco-conf ${t}" data-n="${String(e.n)}" role="meter" aria-label="${i.confidence.label}" aria-valuemin="0" aria-valuemax="5" aria-valuenow="${String(e.n)}" aria-valuetext="${n}"
    ><span class="ecco-conf__bars"><i></i><i></i><i></i><i></i><i></i></span><span class="ecco-conf__label">${e.word}</span></span
  >`}function Ds(e){return v`<span class="ecco-value" data-state="${e.state}"><span class="ecco-value__n">${e.n}</span>${e.unit?v`<span class="ecco-unit">${e.unit}</span>`:E}</span>`}function qr(e){return v`<div class="ecco-tile ecco-tile--bar ecco-a-${e.accent} ${e.figure.hasValue?"":"ecco-tile--na"}">
    <div class="ecco-tile__body">
      <span class="ecco-tile__label">${e.label}${e.kindLabel?v` <span class="ecco-kind">${e.kindLabel}</span>`:E}</span>
      <span class="ecco-tile__value">${Ds(e.figure)}</span>
      <span class="ecco-tile__sub">${e.sub}</span>
    </div>
  </div>`}var $s={real:"",planned:"ecco-timeline__seg--planned",past:"ecco-timeline__seg--planned ecco-seg--past",suggested:"ecco-timeline__seg--planned ecco-seg--suggested"},Zr=(e,t)=>v`<span class="ecco-timeline__seg ecco-a-${t} ${$s[e.kind]}" style="--ecco-from:${e.fromPct.toFixed(2)};--ecco-to:${e.toPct.toFixed(2)}" aria-hidden="true"></span>`;function Qr(e){let o=e.points,r=u=>u/1440*240,a=u=>37-(e.peakKwh>0?u/e.peakKwh*32:0),s=o[0],c=o[o.length-1],l=o.map((u,p)=>`${p===0?"M":"L"}${r(u.minute+30).toFixed(1)},${a(u.kwh).toFixed(1)}`).join(" "),d=`${l} L${r(c.minute+30).toFixed(1)},37 L${r(s.minute+30).toFixed(1)},37 Z`;return v`<div class="ecco-timeline__lane ecco-sunlane">
    <div class="ecco-timeline__label">${i.plan.sun}</div>
    <div class="ecco-timeline__track ecco-sunlane__track">
      <svg class="ecco-sun" viewBox="0 0 ${240} ${40}" preserveAspectRatio="none" role="img" aria-label="${i.aria.sun}">
        <path class="ecco-sun__area" d="${d}"></path>
        <path class="ecco-sun__line" d="${l}"></path>
      </svg>
    </div>
  </div>`}var Ls={gentle:"ecco-a-gentle",free:"ecco-a-free",dump:"ecco-a-dump",export:"ecco-a-dump",ov:"ecco-t-warn",win:"ecco-a-gentle"};function Jr(e){let t=e.id.split("-")[0]??"",n=Ls[t]??"ecco-a-accent";return v`<li class="ecco-step ecco-step--${e.state} ${n}">
    <span class="ecco-step__time">${e.time}</span>
    <span class="ecco-step__dot"></span>
    <div>
      <div class="ecco-step__title">${e.title}${e.tag?v` <span class="ecco-tag ecco-tag--quiet">${e.tag}</span>`:E}</div>
      <div class="ecco-step__detail">${e.detail}</div>
    </div>
    ${e.estimate?v`<span class="ecco-step__est"><span>${e.estimate.text}</span><span class="ecco-kind">${e.estimate.kind}</span></span>`:v`<span></span>`}
  </li>`}var ea={gentle:"ecco-a-gentle",free:"ecco-a-free",dump:"ecco-a-dump",accent:"ecco-a-accent"};function Ws(e){return v`<div class="ecco-timeline__lane" data-lane="${e.key}">
    <div class="ecco-timeline__label"><span>${e.label}</span><span class="ecco-lane-note" data-state="${e.state}">${e.note}</span></div>
    <div class="ecco-timeline__track">${e.segs.map(t=>Zr(t,e.accent))}</div>
  </div>`}function Fs(e){let t=e.nowPct!==null?`--ecco-now:${e.nowPct.toFixed(2)}`:"";return v`<div class="ecco-timeline ecco-lanes ${e.isToday?"ecco-timeline--now":""}" style="${t}" role="group" aria-label="${i.aria.lanes}">
    <div class="ecco-timeline__axis">
      ${e.axis.map((n,o)=>v`<span class="ecco-timeline__tick ${o===0?"ecco-timeline__tick--first":o===e.axis.length-1?"ecco-timeline__tick--last":""} ${e.nowPct!==null&&Math.abs(e.nowPct-o*25)<12?"ecco-tick--under-now":""}" style="--ecco-at:${o*25}">${n}</span>`)}
    </div>
    <div class="ecco-timeline__lanes">${e.sun?Qr(e.sun):E}${e.lanes.map(Ws)}</div>
  </div>`}function Gs(e,t){return v`<details class="ecco-details ecco-reasons" ?open=${e.open}>
    <summary><span>${e.summary}</span>${tt("chevron")}</summary>
    <div class="ecco-details__body">
      <ul class="ecco-whylist">${e.clauses.map(n=>v`<li>${n}</li>`)}</ul>
      ${e.moreNote?v`<p class="ecco-caption">${e.moreNote}</p>`:E}
      <p class="ecco-caption">${e.statement}</p>
      ${e.neverProposes?v`<p class="ecco-caption">${e.neverProposes}</p>`:E}
      ${e.assumptions?v`<p class="ecco-caption ecco-assumptions">${e.assumptions}</p>`:E}
      ${t&&e.codes.length?Us(e):E}
    </div>
  </details>`}function Us(e){return v`<div class="ecco-geek-codes">
    <p class="ecco-eyebrow">${L.codes}</p>
    ${e.codes.map(t=>v`<div class="ecco-kv"><span class="ecco-kv__k"><span class="ecco-mono">${t.code}</span> (${t.from}${t.known?"":`, ${L.unknownCode}`})</span><span class="ecco-kv__v">${m(L.tiers,{n:t.tier})}</span></div>`)}
  </div>`}function Hs(e){let t=e.cost;return t.between?v`<div class="ecco-tile ecco-tile--bar ecco-a-import ecco-cost"><div class="ecco-tile__body">
      <span class="ecco-tile__label">${t.label} <span class="ecco-kind">${t.kindWord}</span></span>
      <span class="ecco-tile__value"><span class="ecco-value" data-state="known"><span class="ecco-value__n">${t.between}</span></span></span>
      <span class="ecco-tile__sub">${t.note}</span>
    </div></div>`:v`<div class="ecco-tile ecco-tile--bar ecco-tile--na ecco-a-import ecco-cost"><div class="ecco-tile__body">
    <span class="ecco-tile__label">${t.label}</span>
    <span class="ecco-tile__value"><span class="ecco-value" data-state="unavailable"><span class="ecco-value__n">${i.tiles.na}</span></span></span>
    <span class="ecco-tile__sub">${t.reason}</span>
  </div></div>`}function zs(e,t){let n=t.mode==="geek",o=ea[e.accent];return v`
    <header class="ecco-dock__head">
      <div class="ecco-dock__titles">
        <p class="ecco-strat__date">${e.eyebrow}</p>
        <h2 class="ecco-strat__h">${e.headline}</h2>
      </div>
      <div class="ecco-chips">${e.pills.map(In)}</div>
    </header>
    <div class="ecco-strat">
      <div class="ecco-day__detail">${e.detail.map(r=>v`<p class="ecco-caption ecco-detail-line">${r}</p>`)}</div>
      <div class="ecco-strat__row ecco-conf-row">
        <span class="ecco-sec__h">${i.confidence.label}</span>
        ${Rn(e.confidence,o)}
        <span class="ecco-caption ecco-conf-cap">${e.confidenceCaption}</span>
      </div>
      ${Gs(e.why,n)}
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${i.plan.heading}</h3>
        ${Fs(e.lanes)}
        ${e.steps.length?v`<ol class="ecco-steps ${o}">${e.steps.map(Jr)}</ol>`:E}
        ${e.stepsFootnote?v`<p class="ecco-caption">${e.stepsFootnote}</p>`:E}
        ${e.lanes.sun?v`<p class="ecco-caption ecco-sun-caption">${i.plan.sunCaption}</p>`:E}
      </section>
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${e.which==="today"?i.tiles.headToday:i.tiles.headTomorrow}</h3>
        <div class="ecco-day__tiles">${e.tiles.map(qr)}</div>
        ${Hs(e)}
      </section>
    </div>
  `}function Ot(e,t){let n=t.surface==="flat",o=e.which==="today"&&e.activity!==null&&e.activity!=="none"&&e.activity!=="unknown";return v`<section class="ecco-day ${n?"ecco-panel":"ecco-dock"} ${o?"ecco-dock--live":""} ${ea[e.accent]}" data-day="${e.which}" data-state="${e.state}" aria-label="${m(i.aria.dock,{day:e.eyebrow})}">
    ${zs(e,t)}
  </section>`}function Vs(e,t,n,o){let r=n.surface==="flat";return v`<section class="ecco-day ecco-compact ${r?"ecco-panel":"ecco-dock"} ecco-a-gentle" data-day="${e.which}" data-state="${e.state}" aria-label="${m(i.aria.dock,{day:t.eyebrow})}">
    <p class="ecco-strat__date">${t.eyebrow}</p>
    <h2 class="ecco-strat__h">${t.headline}</h2>
    ${t.weatherLine?v`<p class="ecco-caption ecco-compact__weather">${t.weatherLine}</p>`:E}
    ${t.solarChip?v`<p class="ecco-compact__solar"><span class="ecco-chip ecco-chip--tone ecco-a-solar">${t.solarChip} <span class="ecco-kind">${le.forecast}</span></span></p>`:E}
    <div class="ecco-strat__row">
      ${Rn(e.confidence,"ecco-a-gentle")}
      ${t.confidenceNote?v`<span class="ecco-caption">${t.confidenceNote}</span>`:E}
      ${e.pills.map(In)}
    </div>
    ${n.link?v`<a class="ecco-chip ecco-chip--btn ecco-compact__link" href="${n.link}" @click=${o}>${i.dock.openStrategy}${tt("chevron")}</a>`:E}
  </section>`}function Ks(e){return v`<p class="ecco-statusline" data-tone="${e.tone}" role="status">
    <span class="ecco-sl__i"><b>${i.status.intelligence}</b> ${e.intelligence}</span>
    <span class="ecco-sl__i"><b>${i.status.qualityLabel}</b> ${e.quality}</span>
    <span class="ecco-sl__i" data-stale="${e.stale?"true":"false"}">${e.updated}</span>
  </p>`}function js(){return v`<div class="ecco-advice-bar" role="note">${tt("eye")}<p>${i.adviceBar}</p></div>`}function Bs(e){let t=(n,o)=>v`<div class="ecco-kv"><span class="ecco-kv__k">${n}</span><span class="ecco-kv__v ecco-mono">${o??"--"}</span></div>`;return v`<section class="ecco-geek" aria-label="${L.label}">
    <p class="ecco-banner ecco-banner--note">${L.banner}</p>
    ${t(L.status,e.status)}${t(L.generated,e.generated)}${t(L.valid,e.valid)}
    ${t(L.withheld,e.withheld||L.withheldNo)}${t(L.pause,e.pause)}${t(L.watchdog,e.watchdog)}${t(L.integration,e.integration)}
    <p class="ecco-eyebrow">${L.confidenceItems}</p>
    ${e.items.map(n=>v`<div class="ecco-kv"><span class="ecco-kv__k ecco-mono">${n.key}</span><span class="ecco-kv__v">${n.status??"--"}, ${n.confidence??L.notRated}${n.blockers.length?`, ${L.blockersWord}: ${n.blockers.join(" ")}`:""}</span></div>`)}
    <details class="ecco-details"><summary><span>${L.ids}</span>${tt("chevron")}</summary><div class="ecco-details__body">${e.ids.map(n=>v`<div class="ecco-mono">${n}</div>`)}</div></details>
  </section>`}function ta(e,t,n){let o=t.surface==="flat",r=Nt(Yr(["eye","chevron"])),a=p=>o?v`<ha-card class="ecco-card ecco-scope">${r}${p}</ha-card>`:v`<div class="ecco-bare ecco-scope">${r}${p}</div>`;if(!e.ready||!e.today||!e.tomorrow)return a(v`<div class="ecco-root"><p class="ecco-caption ecco-notice" role="status">${e.notice??i.notes.noClock}</p></div>`);let s=t.view==="both"||t.mode==="geek"?v`<div class="ecco-card__head"><div><div class="ecco-wordmark"><span class="ecco-wordmark__e">E</span>CCO</div><h2 class="ecco-title">${i.name}</h2></div></div>`:E,c=t.status_line?Ks(e.status):E,l=t.advice_bar?js():E,d=t.mode==="geek"?Bs(e.geek):E,u;return t.view==="tomorrow-dock"?u=Vs(e.tomorrow,e.tomorrow.dock,t,n):t.view==="today"?u=Ot(e.today,t):t.view==="tomorrow"?u=Ot(e.tomorrow,t):u=v`<div class="ecco-days">${Ot(e.today,t)}${Ot(e.tomorrow,t)}</div>`,a(v`<div class="ecco-root" data-view="${t.view}">${s}${c}${l}${u}${d}</div>`)}var Ys=3e4,Ct=class extends ge{constructor(){super(...arguments);this._cfg=null;this._hass=null;this._gate=new ht([]);this._perf=new ft;this._timer=null;this._now=()=>Date.now();this._reader=null;this._weatherId=null;this._unsub=null;this._subGen=0;this._daily=null;this._rev=0;this._navigate=n=>{let o=this._cfg?.link;!o||typeof window>"u"||typeof history>"u"||(n.preventDefault(),history.pushState(null,"",o),window.dispatchEvent(new CustomEvent("location-changed",{detail:{replace:!1}})))}}static getStubConfig(){return{type:`custom:${O}`}}setConfig(n){let o=Po(n);this._cfg=o,this._gate.setIds(this._ids(o)),this._daily=null,this._unsubscribeWeather(),this._reader=null,this._weatherId=null,this._hass&&this._applyLook(),this._syncWeather(),this.requestUpdate()}getCardSize(){return this._cfg?.view==="tomorrow-dock"?4:9}getGridOptions(){return{columns:"full",rows:"auto"}}get hass(){return this._hass}set hass(n){if(this._hass=n,!this._cfg||!n)return;let r=this._applyLook();this._syncWeather(),this._gate.update(n.states,[r,this._rev,this._perf.isLow])&&this.requestUpdate()}connectedCallback(){super.connectedCallback(),this._timer===null&&(this._timer=setInterval(()=>this.requestUpdate(),Ys)),this._syncWeather()}disconnectedCallback(){super.disconnectedCallback(),this._timer!==null&&clearInterval(this._timer),this._timer=null,this._unsubscribeWeather(),this._reader=null,this._weatherId=null}render(){let n=this._cfg;if(!n)return v``;let o=Gr({states:this._hass?.states??{},cfg:n,nowMs:this._now(),tz:this._hass?.config?.time_zone,weather:this._weatherInputs()});return ta(o,n,this._navigate)}_applyLook(){let n=this._cfg,o=io(this,this._hass,{theme:n.theme,surface:n.surface,motion:n.motion},n.surface);return co(this,this._perf.resolve(n.perf,ro(typeof window<"u"?window:null))),so(this,n.wall,null),this.setAttribute("data-ecco-mode",n.mode),o}_ids(n){let o=[...Do(n),...Object.values(se),...Object.values(F)];if(n.entity_prefix)for(let r=1;r<=6;r+=1){let a=cn(n.entity_prefix,r);o.push(a.time,a.power,a.soc,a.charge)}return o}_weatherInputs(){let n=this._hass,o=n?.config?.time_zone;if(!n||!o)return null;let r=n.config?.unit_system??{},a=typeof r.temperature=="string"?r.temperature:null,s=typeof r.accumulated_precipitation=="string"?r.accumulated_precipitation:r.length==="km"?"mm":r.length==="mi"?"in":null;return{daily:this._daily,tz:o,tempUnit:a,precipUnit:s}}_syncWeather(){let n=this._cfg,o=this._hass;if(!n||!o)return;let r=n.entities.weather??null,s=r!==null&&n.view!=="today"?Io(o.connection):null;if(s===this._reader&&r===this._weatherId||(this._unsubscribeWeather(),this._reader=s,this._weatherId=r,!s||!r))return;let c=++this._subGen;s.subscribeForecast(r,"daily",l=>{c===this._subGen&&(this._daily=l,this._rev+=1,this.requestUpdate())}).then(l=>{c!==this._subGen?l():this._unsub=l}).catch(()=>{})}_unsubscribeWeather(){this._subGen+=1;let n=this._unsub;this._unsub=null,n&&n()}};Ct.styles=zr;typeof customElements<"u"&&!customElements.get(O)&&customElements.define(O,Ct);if(typeof window<"u"){let e=window;e.customCards=e.customCards??[],e.customCards.some(t=>t&&t.type===O)||e.customCards.push({type:O,name:"ECCO Strategy Card",description:"Today's and tomorrow's strategies: confidence, reasons, planned actions, estimated energy and cost bounds. Shows ECCO Intelligence advice and applies nothing.",preview:!1})}export{Ct as EccoStrategyCard,Ys as TICK_MS};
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
