var ia=Object.defineProperty;var sa=Object.getOwnPropertyDescriptor;var W=(e,n,t,r)=>{for(var a=r>1?void 0:r?sa(n,t):n,o=e.length-1,i;o>=0;o--)(i=e[o])&&(a=(r?i(n,t,a):i(a))||a);return r&&a&&ia(n,t,a),a};var Xe=globalThis,Je=Xe.ShadowRoot&&(Xe.ShadyCSS===void 0||Xe.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,ht=Symbol(),un=new WeakMap,Ae=class{constructor(n,t,r){if(this._$cssResult$=!0,r!==ht)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=n,this.t=t}get styleSheet(){let n=this.o,t=this.t;if(Je&&n===void 0){let r=t!==void 0&&t.length===1;r&&(n=un.get(t)),n===void 0&&((this.o=n=new CSSStyleSheet).replaceSync(this.cssText),r&&un.set(t,n))}return n}toString(){return this.cssText}},pn=e=>new Ae(typeof e=="string"?e:e+"",void 0,ht),ne=(e,...n)=>{let t=e.length===1?e[0]:n.reduce((r,a,o)=>r+(i=>{if(i._$cssResult$===!0)return i.cssText;if(typeof i=="number")return i;throw Error("Value passed to 'css' function must be a 'css' function result: "+i+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(a)+e[o+1],e[0]);return new Ae(t,e,ht)},mn=(e,n)=>{if(Je)e.adoptedStyleSheets=n.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of n){let r=document.createElement("style"),a=Xe.litNonce;a!==void 0&&r.setAttribute("nonce",a),r.textContent=t.cssText,e.appendChild(r)}},ft=Je?e=>e:e=>e instanceof CSSStyleSheet?(n=>{let t="";for(let r of n.cssRules)t+=r.cssText;return pn(t)})(e):e;var{is:la,defineProperty:ca,getOwnPropertyDescriptor:da,getOwnPropertyNames:ua,getOwnPropertySymbols:pa,getPrototypeOf:ma}=Object,Qe=globalThis,hn=Qe.trustedTypes,ha=hn?hn.emptyScript:"",fa=Qe.reactiveElementPolyfillSupport,Ce=(e,n)=>e,De={toAttribute(e,n){switch(n){case Boolean:e=e?ha:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,n){let t=e;switch(n){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},Ze=(e,n)=>!la(e,n),fn={attribute:!0,type:String,converter:De,reflect:!1,useDefault:!1,hasChanged:Ze};Symbol.metadata??=Symbol("metadata"),Qe.litPropertyMetadata??=new WeakMap;var re=class extends HTMLElement{static addInitializer(n){this._$Ei(),(this.l??=[]).push(n)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(n,t=fn){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(n)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(n,t),!t.noAccessor){let r=Symbol(),a=this.getPropertyDescriptor(n,r,t);a!==void 0&&ca(this.prototype,n,a)}}static getPropertyDescriptor(n,t,r){let{get:a,set:o}=da(this.prototype,n)??{get(){return this[t]},set(i){this[t]=i}};return{get:a,set(i){let s=a?.call(this);o?.call(this,i),this.requestUpdate(n,s,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(n){return this.elementProperties.get(n)??fn}static _$Ei(){if(this.hasOwnProperty(Ce("elementProperties")))return;let n=ma(this);n.finalize(),n.l!==void 0&&(this.l=[...n.l]),this.elementProperties=new Map(n.elementProperties)}static finalize(){if(this.hasOwnProperty(Ce("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Ce("properties"))){let t=this.properties,r=[...ua(t),...pa(t)];for(let a of r)this.createProperty(a,t[a])}let n=this[Symbol.metadata];if(n!==null){let t=litPropertyMetadata.get(n);if(t!==void 0)for(let[r,a]of t)this.elementProperties.set(r,a)}this._$Eh=new Map;for(let[t,r]of this.elementProperties){let a=this._$Eu(t,r);a!==void 0&&this._$Eh.set(a,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(n){let t=[];if(Array.isArray(n)){let r=new Set(n.flat(1/0).reverse());for(let a of r)t.unshift(ft(a))}else n!==void 0&&t.push(ft(n));return t}static _$Eu(n,t){let r=t.attribute;return r===!1?void 0:typeof r=="string"?r:typeof n=="string"?n.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(n=>this.enableUpdating=n),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(n=>n(this))}addController(n){(this._$EO??=new Set).add(n),this.renderRoot!==void 0&&this.isConnected&&n.hostConnected?.()}removeController(n){this._$EO?.delete(n)}_$E_(){let n=new Map,t=this.constructor.elementProperties;for(let r of t.keys())this.hasOwnProperty(r)&&(n.set(r,this[r]),delete this[r]);n.size>0&&(this._$Ep=n)}createRenderRoot(){let n=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return mn(n,this.constructor.elementStyles),n}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(n=>n.hostConnected?.())}enableUpdating(n){}disconnectedCallback(){this._$EO?.forEach(n=>n.hostDisconnected?.())}attributeChangedCallback(n,t,r){this._$AK(n,r)}_$ET(n,t){let r=this.constructor.elementProperties.get(n),a=this.constructor._$Eu(n,r);if(a!==void 0&&r.reflect===!0){let o=(r.converter?.toAttribute!==void 0?r.converter:De).toAttribute(t,r.type);this._$Em=n,o==null?this.removeAttribute(a):this.setAttribute(a,o),this._$Em=null}}_$AK(n,t){let r=this.constructor,a=r._$Eh.get(n);if(a!==void 0&&this._$Em!==a){let o=r.getPropertyOptions(a),i=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:De;this._$Em=a;let s=i.fromAttribute(t,o.type);this[a]=s??this._$Ej?.get(a)??s,this._$Em=null}}requestUpdate(n,t,r,a=!1,o){if(n!==void 0){let i=this.constructor;if(a===!1&&(o=this[n]),r??=i.getPropertyOptions(n),!((r.hasChanged??Ze)(o,t)||r.useDefault&&r.reflect&&o===this._$Ej?.get(n)&&!this.hasAttribute(i._$Eu(n,r))))return;this.C(n,t,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(n,t,{useDefault:r,reflect:a,wrapped:o},i){r&&!(this._$Ej??=new Map).has(n)&&(this._$Ej.set(n,i??t??this[n]),o!==!0||i!==void 0)||(this._$AL.has(n)||(this.hasUpdated||r||(t=void 0),this._$AL.set(n,t)),a===!0&&this._$Em!==n&&(this._$Eq??=new Set).add(n))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let n=this.scheduleUpdate();return n!=null&&await n,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[a,o]of this._$Ep)this[a]=o;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[a,o]of r){let{wrapped:i}=o,s=this[a];i!==!0||this._$AL.has(a)||s===void 0||this.C(a,void 0,o,s)}}let n=!1,t=this._$AL;try{n=this.shouldUpdate(t),n?(this.willUpdate(t),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(t)):this._$EM()}catch(r){throw n=!1,this._$EM(),r}n&&this._$AE(t)}willUpdate(n){}_$AE(n){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(n)),this.updated(n)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(n){return!0}update(n){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(n){}firstUpdated(n){}};re.elementStyles=[],re.shadowRootOptions={mode:"open"},re[Ce("elementProperties")]=new Map,re[Ce("finalized")]=new Map,fa?.({ReactiveElement:re}),(Qe.reactiveElementVersions??=[]).push("2.1.2");var yt=globalThis,gn=e=>e,et=yt.trustedTypes,bn=et?et.createPolicy("lit-html",{createHTML:e=>e}):void 0,Sn="$lit$",le=`lit$${Math.random().toFixed(9).slice(2)}$`,En="?"+le,ga=`<${En}>`,fe=document,Oe=()=>fe.createComment(""),Ie=e=>e===null||typeof e!="object"&&typeof e!="function",St=Array.isArray,ba=e=>St(e)||typeof e?.[Symbol.iterator]=="function",gt=`[ 	
\f\r]`,Ne=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,vn=/-->/g,_n=/>/g,me=RegExp(`>|${gt}(?:([^\\s"'>=/]+)(${gt}*=${gt}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),wn=/'/g,xn=/"/g,kn=/^(?:script|style|textarea|title)$/i,Et=e=>(n,...t)=>({_$litType$:e,strings:n,values:t}),u=Et(1),Ui=Et(2),Vi=Et(3),ge=Symbol.for("lit-noChange"),m=Symbol.for("lit-nothing"),yn=new WeakMap,he=fe.createTreeWalker(fe,129);function Rn(e,n){if(!St(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return bn!==void 0?bn.createHTML(n):n}var va=(e,n)=>{let t=e.length-1,r=[],a,o=n===2?"<svg>":n===3?"<math>":"",i=Ne;for(let s=0;s<t;s++){let l=e[s],c,d,p=-1,v=0;for(;v<l.length&&(i.lastIndex=v,d=i.exec(l),d!==null);)v=i.lastIndex,i===Ne?d[1]==="!--"?i=vn:d[1]!==void 0?i=_n:d[2]!==void 0?(kn.test(d[2])&&(a=RegExp("</"+d[2],"g")),i=me):d[3]!==void 0&&(i=me):i===me?d[0]===">"?(i=a??Ne,p=-1):d[1]===void 0?p=-2:(p=i.lastIndex-d[2].length,c=d[1],i=d[3]===void 0?me:d[3]==='"'?xn:wn):i===xn||i===wn?i=me:i===vn||i===_n?i=Ne:(i=me,a=void 0);let b=i===me&&e[s+1].startsWith("/>")?" ":"";o+=i===Ne?l+ga:p>=0?(r.push(c),l.slice(0,p)+Sn+l.slice(p)+le+b):l+le+(p===-2?s:b)}return[Rn(e,o+(e[t]||"<?>")+(n===2?"</svg>":n===3?"</math>":"")),r]},$e=class e{constructor({strings:n,_$litType$:t},r){let a;this.parts=[];let o=0,i=0,s=n.length-1,l=this.parts,[c,d]=va(n,t);if(this.el=e.createElement(c,r),he.currentNode=this.el.content,t===2||t===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(a=he.nextNode())!==null&&l.length<s;){if(a.nodeType===1){if(a.hasAttributes())for(let p of a.getAttributeNames())if(p.endsWith(Sn)){let v=d[i++],b=a.getAttribute(p).split(le),h=/([.?@])?(.*)/.exec(v);l.push({type:1,index:o,name:h[2],strings:b,ctor:h[1]==="."?vt:h[1]==="?"?_t:h[1]==="@"?wt:ye}),a.removeAttribute(p)}else p.startsWith(le)&&(l.push({type:6,index:o}),a.removeAttribute(p));if(kn.test(a.tagName)){let p=a.textContent.split(le),v=p.length-1;if(v>0){a.textContent=et?et.emptyScript:"";for(let b=0;b<v;b++)a.append(p[b],Oe()),he.nextNode(),l.push({type:2,index:++o});a.append(p[v],Oe())}}}else if(a.nodeType===8)if(a.data===En)l.push({type:2,index:o});else{let p=-1;for(;(p=a.data.indexOf(le,p+1))!==-1;)l.push({type:7,index:o}),p+=le.length-1}o++}}static createElement(n,t){let r=fe.createElement("template");return r.innerHTML=n,r}};function xe(e,n,t=e,r){if(n===ge)return n;let a=r!==void 0?t._$Co?.[r]:t._$Cl,o=Ie(n)?void 0:n._$litDirective$;return a?.constructor!==o&&(a?._$AO?.(!1),o===void 0?a=void 0:(a=new o(e),a._$AT(e,t,r)),r!==void 0?(t._$Co??=[])[r]=a:t._$Cl=a),a!==void 0&&(n=xe(e,a._$AS(e,n.values),a,r)),n}var bt=class{constructor(n,t){this._$AV=[],this._$AN=void 0,this._$AD=n,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(n){let{el:{content:t},parts:r}=this._$AD,a=(n?.creationScope??fe).importNode(t,!0);he.currentNode=a;let o=he.nextNode(),i=0,s=0,l=r[0];for(;l!==void 0;){if(i===l.index){let c;l.type===2?c=new Le(o,o.nextSibling,this,n):l.type===1?c=new l.ctor(o,l.name,l.strings,this,n):l.type===6&&(c=new xt(o,this,n)),this._$AV.push(c),l=r[++s]}i!==l?.index&&(o=he.nextNode(),i++)}return he.currentNode=fe,a}p(n){let t=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(n,r,t),t+=r.strings.length-2):r._$AI(n[t])),t++}},Le=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(n,t,r,a){this.type=2,this._$AH=m,this._$AN=void 0,this._$AA=n,this._$AB=t,this._$AM=r,this.options=a,this._$Cv=a?.isConnected??!0}get parentNode(){let n=this._$AA.parentNode,t=this._$AM;return t!==void 0&&n?.nodeType===11&&(n=t.parentNode),n}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(n,t=this){n=xe(this,n,t),Ie(n)?n===m||n==null||n===""?(this._$AH!==m&&this._$AR(),this._$AH=m):n!==this._$AH&&n!==ge&&this._(n):n._$litType$!==void 0?this.$(n):n.nodeType!==void 0?this.T(n):ba(n)?this.k(n):this._(n)}O(n){return this._$AA.parentNode.insertBefore(n,this._$AB)}T(n){this._$AH!==n&&(this._$AR(),this._$AH=this.O(n))}_(n){this._$AH!==m&&Ie(this._$AH)?this._$AA.nextSibling.data=n:this.T(fe.createTextNode(n)),this._$AH=n}$(n){let{values:t,_$litType$:r}=n,a=typeof r=="number"?this._$AC(n):(r.el===void 0&&(r.el=$e.createElement(Rn(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===a)this._$AH.p(t);else{let o=new bt(a,this),i=o.u(this.options);o.p(t),this.T(i),this._$AH=o}}_$AC(n){let t=yn.get(n.strings);return t===void 0&&yn.set(n.strings,t=new $e(n)),t}k(n){St(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,r,a=0;for(let o of n)a===t.length?t.push(r=new e(this.O(Oe()),this.O(Oe()),this,this.options)):r=t[a],r._$AI(o),a++;a<t.length&&(this._$AR(r&&r._$AB.nextSibling,a),t.length=a)}_$AR(n=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);n!==this._$AB;){let r=gn(n).nextSibling;gn(n).remove(),n=r}}setConnected(n){this._$AM===void 0&&(this._$Cv=n,this._$AP?.(n))}},ye=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(n,t,r,a,o){this.type=1,this._$AH=m,this._$AN=void 0,this.element=n,this.name=t,this._$AM=a,this.options=o,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=m}_$AI(n,t=this,r,a){let o=this.strings,i=!1;if(o===void 0)n=xe(this,n,t,0),i=!Ie(n)||n!==this._$AH&&n!==ge,i&&(this._$AH=n);else{let s=n,l,c;for(n=o[0],l=0;l<o.length-1;l++)c=xe(this,s[r+l],t,l),c===ge&&(c=this._$AH[l]),i||=!Ie(c)||c!==this._$AH[l],c===m?n=m:n!==m&&(n+=(c??"")+o[l+1]),this._$AH[l]=c}i&&!a&&this.j(n)}j(n){n===m?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,n??"")}},vt=class extends ye{constructor(){super(...arguments),this.type=3}j(n){this.element[this.name]=n===m?void 0:n}},_t=class extends ye{constructor(){super(...arguments),this.type=4}j(n){this.element.toggleAttribute(this.name,!!n&&n!==m)}},wt=class extends ye{constructor(n,t,r,a,o){super(n,t,r,a,o),this.type=5}_$AI(n,t=this){if((n=xe(this,n,t,0)??m)===ge)return;let r=this._$AH,a=n===m&&r!==m||n.capture!==r.capture||n.once!==r.once||n.passive!==r.passive,o=n!==m&&(r===m||a);a&&this.element.removeEventListener(this.name,this,r),o&&this.element.addEventListener(this.name,this,n),this._$AH=n}handleEvent(n){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,n):this._$AH.handleEvent(n)}},xt=class{constructor(n,t,r){this.element=n,this.type=6,this._$AN=void 0,this._$AM=t,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(n){xe(this,n)}};var _a=yt.litHtmlPolyfillSupport;_a?.($e,Le),(yt.litHtmlVersions??=[]).push("3.3.3");var Mn=(e,n,t)=>{let r=t?.renderBefore??n,a=r._$litPart$;if(a===void 0){let o=t?.renderBefore??null;r._$litPart$=a=new Le(n.insertBefore(Oe(),o),o,void 0,t??{})}return a._$AI(e),a};var kt=globalThis,ce=class extends re{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let n=super.createRenderRoot();return this.renderOptions.renderBefore??=n.firstChild,n}update(n){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(n),this._$Do=Mn(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return ge}};ce._$litElement$=!0,ce.finalized=!0,kt.litElementHydrateSupport?.({LitElement:ce});var wa=kt.litElementPolyfillSupport;wa?.({LitElement:ce});(kt.litElementVersions??=[]).push("4.2.2");var Tn=e=>(n,t)=>{t!==void 0?t.addInitializer(()=>{customElements.define(e,n)}):customElements.define(e,n)};var xa={attribute:!0,type:String,converter:De,reflect:!1,hasChanged:Ze},ya=(e=xa,n,t)=>{let{kind:r,metadata:a}=t,o=globalThis.litPropertyMetadata.get(a);if(o===void 0&&globalThis.litPropertyMetadata.set(a,o=new Map),r==="setter"&&((e=Object.create(e)).wrapped=!0),o.set(t.name,e),r==="accessor"){let{name:i}=t;return{set(s){let l=n.get.call(this);n.set.call(this,s),this.requestUpdate(i,l,e,!0,s)},init(s){return s!==void 0&&this.C(i,void 0,e,s),s}}}if(r==="setter"){let{name:i}=t;return function(s){let l=this[i];n.call(this,s),this.requestUpdate(i,l,e,!0,s)}}throw Error("Unsupported decorator location: "+r)};function tt(e){return(n,t)=>typeof t=="object"?ya(e,n,t):((r,a,o)=>{let i=a.hasOwnProperty(o);return a.constructor.createProperty(o,r),i?Object.getOwnPropertyDescriptor(a,o):void 0})(e,n,t)}function V(e){return tt({...e,state:!0,attribute:!1})}var Rt="Energy Actions";var Sa=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,Ea=/DEFERRED/i,ka=/^(RESTORING|STARTING|ACTIVATION VERIFY)/i;function rt(e){let{active:n,armed:t,operationInProgress:r,statusText:a}=e;return n===null||t===null||r===null?"unavailable":a&&Sa.test(a)?"recovery_attention":a&&Ea.test(a)?"deferred":a&&ka.test(a)?"busy":n?"active":r?"busy":t?"armed":"ready"}function Pn(e){return e==="armed"}function Mt(e){return e!=="busy"&&e!=="unavailable"}function An(e){return e==="ready"||e==="armed"}var Ra={unavailable:"Unavailable",recovery_attention:"Attention Needed",deferred:"Waiting For Inverter",busy:"Working",active:"Active",armed:"Armed",ready:"Ready"};function Cn(e){return Ra[e]}var Ma=/RECOVERY REQUIRED|OPERATOR DECISION REQUIRED|ACCEPT REFUSED|Recovery Arm first|RESTORE BLOCKED|RECOVERY BLOCKED|\bFAILED\b|VERIFY ERROR|VERIFY TIMEOUT|VERIFY REFUSED/i,Ta=/DEFERRED/i,Pa=/^(RESTORING|STARTING)/i;function at(e){let{active:n,armed:t,operationInProgress:r,snapshotValid:a,statusText:o}=e;return n===null||t===null||r===null||a===null?"unavailable":o&&Ma.test(o)?"recovery_attention":o&&Ta.test(o)?"deferred":o&&Pa.test(o)?"busy":n?"active":r?"busy":a?"deferred":t?"armed":"ready"}function Dn(e){return e==="armed"}function ot(e){return e!=="busy"&&e!=="unavailable"}function Nn(e){return e==="ready"||e==="armed"}var Aa={unavailable:"Unavailable",recovery_attention:"Attention Needed",deferred:"Waiting For Inverter",busy:"Working",active:"Active",armed:"Armed",ready:"Ready"};function Ca(e){return Aa[e]}function Tt(e,n){return e==="ready"&&n===!0?"scheduled":e}function Pt(e){return e==="scheduled"?"Scheduled":e==="interlocked"?"Interlocked":Ca(e)}var Da=/target (\d+)\s*W export/i,Na=/Stop SOC (\d+)\s*%/i;function On(e,n){if(e!==null&&Number.isFinite(e))return e;let t=n?Da.exec(n):null;return t?Number(t[1]):null}function In(e,n){if(e!==null&&Number.isFinite(e))return e;let t=n?Na.exec(n):null;return t?Number(t[1]):null}var Oa=/OPERATOR DECISION REQUIRED|ACCEPT REFUSED|Recovery Arm first/i;function $n(e,n){return n===!0&&!!e&&Oa.test(e)}var Ia=/RECOVERY BLOCKED|inverter writes? (?:are |is )?locked|deliberate recovery required/i,$a=/START FAILED|ACTIVATION (?:VERIFY|WRITE) FAILED/i,La=/OPERATOR DECISION REQUIRED/i,Wa=/press End Free Power|retry(?:ing)? restore/i,Fa=/\bRECOVERY REQUIRED\b/i,Ua=/snapshot retained/i,Va=/RESTORE BLOCKED/i;function Ln(e){let n=e.statusText??"",t=e.snapshotValid;return Ia.test(n)?{actionable:!1,actionLabel:null,secondary:!1,explanation:"Deliberate recovery is required - this will not clear on its own."}:$a.test(n)&&t===!1?{actionable:!1,actionLabel:null,secondary:!1,explanation:"No saved snapshot is held - there is nothing to restore."}:La.test(n)&&Wa.test(n)&&t===!0?{actionable:!0,actionLabel:"Retry End & Restore",secondary:!1,explanation:null}:Fa.test(n)&&t===!0?{actionable:!0,actionLabel:"Restore Saved Settings",secondary:!1,explanation:null}:Ua.test(n)&&t===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!0,explanation:null}:Va.test(n)?t===!0?{actionable:!0,actionLabel:"Attempt Restore",secondary:!0,explanation:"Operator decision required - live inverter state matches neither the saved snapshot nor Free Power's intended state. Restoring is not guaranteed to resolve the mismatch."}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Operator decision required, and no confirmed snapshot is held to restore - review the inverter's live state directly."}:t===!0?{actionable:!0,actionLabel:"End & Restore Now",secondary:!1,explanation:null}:{actionable:!1,actionLabel:null,secondary:!1,explanation:"Unable to confirm a saved snapshot is held - review the firmware status directly before acting."}}var Ha=new Set(["active","busy","recovery_attention","deferred"]);function Ba(e){return e!==null&&Ha.has(e)}function We(e,n){return(e==="ready"||e==="armed")&&Ba(n)}function Fe(e,n){return e&&!n}function At(e,n){switch(n){case"busy":return`${e} is restoring inverter state.`;case"recovery_attention":case"deferred":return`${e} requires recovery before this can be used.`;default:return`${e} currently owns inverter control.`}}var Wn=["recovery_attention","deferred","busy","active","armed","scheduled","interlocked","ready","unavailable"];function Fn(e){let n=Wn.indexOf(e);return n<0?Wn.length:n}function Un(e,n){return e!=="unavailable"||n!=="unavailable"}function Ct(e,n){return Fn(n)<Fn(e)?"dump_to_grid":"free_power"}function Vn(e){switch(e){case"recovery_attention":return"fault";case"busy":case"deferred":return"warning";case"active":return"info";default:return"none"}}function Hn(e){switch(e){case"fault":return"fault";case"warning":return"warning";case"info":return"accent";default:return null}}function Bn(e){return e==="dump_to_grid"?"Dump to Grid":"Free Power"}function Gn(e,n,t){let r=t?.trim()??"";return r?`${e}: ${n} - ${r}`:`${e}: ${n}`}function Dt(e){return e.armed===!0?"armed":"hidden"}function Nt(e){return!!e&&/^REJECTED/i.test(e.trim())}function Ot(e){return!!e&&/^BLOCKED/i.test(e.trim())}function It(e){return e===!0}function $t(e,n){return e==="ready"&&n==="armed"?"scheduled":e}function Lt(e){return{domain:"input_boolean",service:"turn_on",data:{entity_id:e}}}function Wt(e){return{domain:"script",service:"turn_on",data:{entity_id:e}}}function Kn(e,n){return{domain:"input_datetime",service:"set_datetime",data:{entity_id:e,datetime:n}}}function Ft(e,n){return{domain:"input_number",service:"set_value",data:{entity_id:e,value:n}}}function jn(e,n){return n===null||!Number.isFinite(n)||n<=0?e:Math.min(e,n)}var Ga=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function be(e){if(!e)return null;let n=Ga.exec(e.trim());if(!n)return null;let[,t,r,a,o,i,s]=n,l=new Date(Number(t),Number(r)-1,Number(a),Number(o),Number(i),Number(s));return Number.isNaN(l.getTime())?null:l}function zn(e){let n=t=>t.toString().padStart(2,"0");return`${e.getFullYear()}-${n(e.getMonth()+1)}-${n(e.getDate())} ${n(e.getHours())}:${n(e.getMinutes())}:${n(e.getSeconds())}`}var Ka=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],ja=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function Ut(e){let n=Ka[e.getDay()],t=e.getDate(),r=ja[e.getMonth()],a=e.getHours().toString().padStart(2,"0"),o=e.getMinutes().toString().padStart(2,"0");return`${n} ${t} ${r} \u2022 ${a}:${o}`}function Ue(e,n){let t=e-n;if(t<=0)return null;let r=Math.floor(t/1e3),a=Math.floor(r/3600),o=Math.floor(r%3600/60),i=r%60;return a>0?`${a}h ${o}m`:o>0?`${o}m ${i.toString().padStart(2,"0")}s`:`${i}s`}function ae(e){return e==null||Number.isNaN(e)?"--":Math.abs(e)>=1e3?`${(e/1e3).toFixed(2)} kW`:`${e.toFixed(0)} W`}function ve(e){if(e==null||Number.isNaN(e))return"--";let n=Math.round(e);if(n<60)return`${n} min`;let t=Math.floor(n/60),r=n%60;return r===0?`${t}h`:`${t}h ${r}m`}function Se(e){return e==null||Number.isNaN(e)?"--":`${Math.round(e)}%`}function E(e){if(e==null||e==="unknown"||e==="unavailable"||e==="")return null;let n=Number(e);return Number.isFinite(n)?n:null}function S(e){return e==null||e==="unknown"||e==="unavailable"||e===""?null:e==="on"}function oe(e){return(Math.round(e)%1440+1440)%1440}function G(e,n){return oe(n-e)}function K(e){let n=oe(e),t=r=>(r<10?"0":"")+r;return t(Math.floor(n/60))+":"+t(n%60)}function Ve(e){return Number.isInteger(e)&&e>=0&&e<1440&&e%5===0}var Yn=Object.freeze({changeAtMin:0,deltaMin:0});function qn(e){return e.deltaMin!==0}function He(e,n,t){if(t.deltaMin===0||n<=0)return n;let r=G(e,t.changeAtMin);return r>0&&r<n?n-t.deltaMin:n}function Xn(e,n){for(let t=0;t<=n;t+=5)if(oe(e+t)<180)return!0;return!1}var Ws=Object.freeze({owner:3,intelligence:2,native:1}),Vt=["MISMATCH","PROPOSED","ARMED","EXECUTING","APPLIED_VERIFIED"],g=Object.freeze({slots:6,minSlotMin:5,bufferMin:0,bufferMax:120,stopSocMin:10,stopSocMax:90,chargeTargetMin:20,chargeTargetMax:100,chargePowerMin:500,chargePowerMax:8e3,exportPowerMin:500,exportPowerMax:3e3,exportDurationMin:10,exportDurationMax:240,reserveMin:10,reserveMax:100}),Z={"charge.targetSoc":{label:"Charge target",unit:"%",min:g.chargeTargetMin,max:g.chargeTargetMax,step:1,views:["charge-card","tou-table","tomorrow-plan"]},"charge.bufferMin":{label:"Finish before the window ends",unit:"min",min:g.bufferMin,max:g.bufferMax,step:5,views:["charge-card","tomorrow-plan"]},"charge.powerW":{label:"Maximum charge power",unit:"W",min:g.chargePowerMin,max:g.chargePowerMax,step:100,views:["charge-card","tou-table","tomorrow-plan"]},"charge.windowStartMin":{label:"Charge window start",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"charge.windowEndMin":{label:"Charge window end",unit:"",min:0,max:1439,step:5,time:!0,views:["charge-card","export-card","tou-table","tomorrow-plan"]},"export.stopSoc":{label:"Export down to (Stop SOC)",unit:"%",min:g.stopSocMin,max:g.stopSocMax,step:1,views:["export-card","tou-table","tomorrow-plan","reserve-summary"]},"export.powerW":{label:"Export power",unit:"W",min:g.exportPowerMin,max:g.exportPowerMax,step:100,views:["export-card","tou-table","tomorrow-plan"]},"export.startMin":{label:"Export start",unit:"",min:0,max:1439,step:5,time:!0,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"export.durationMin":{label:"Export duration",unit:"min",min:g.exportDurationMin,max:g.exportDurationMax,step:5,views:["export-card","charge-card","tou-table","tomorrow-plan"]},"reserve.backupPct":{label:"Backup reserve (enforced)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,views:["charge-card","export-card","reserve-summary","tomorrow-plan"]},"reserve.planningPct":{label:"Planning reserve (advice)",unit:"%",min:g.reserveMin,max:g.reserveMax,step:1,views:["reserve-summary","tomorrow-plan"]}},Ee=Object.freeze(Object.keys(Z));function Be(e,n){if(!Object.prototype.hasOwnProperty.call(Z,e))return{ok:!1,error:"Unknown setting."};let t=Z[e];if(typeof n!="number"||!Number.isFinite(n))return{ok:!1,error:t.label+" needs a number."};if(t.time)return Ve(n)?{ok:!0,value:n}:{ok:!1,error:t.label+" must be a time on the 5-minute grid."};if(n<t.min)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC below "+t.min+" % is not available and is refused, not clamped."}:{ok:!1,error:t.label+" must be at least "+t.min+(t.unit?" "+t.unit:"")+"."};if(n>t.max)return e==="export.stopSoc"?{ok:!1,error:"Stop SOC above "+t.max+" % is not available and is refused, not clamped."}:{ok:!1,error:t.label+" can be at most "+t.max+(t.unit?" "+t.unit:"")+"."};let r=(n-t.min)/t.step;return Math.abs(r-Math.round(r))>1e-9?{ok:!1,error:t.label+" moves in steps of "+t.step+(t.unit?" "+t.unit:"")+"."}:{ok:!0,value:n}}function Jn(e,n="owner"){let t={};for(let r of Ee){let a=Be(r,e[r]);if(!a.ok)throw new Error(r+": "+a.error);t[r]={value:a.value,source:n,revision:1,state:"PROPOSED",observed:null,proposal:null,external:null}}return{revision:1,fields:t}}function za(e){return JSON.parse(JSON.stringify(e))}function F(e,n){return{ok:!1,settings:e,error:n,updates:[]}}function ie(e,n,t){let r=t==="proposal"?n.proposal?.value:t==="external"?n.external?.value:n.value;return r===void 0?[]:Z[e].views.map(o=>({view:o,path:e,kind:t,value:r,state:n.state,preview:n.state!=="APPLIED_VERIFIED"}))}function it(e,n){if(!Object.prototype.hasOwnProperty.call(Z,n.path))return F(e,"Unknown setting.");let t=za(e),r=t.fields[n.path],a=()=>++t.revision;switch(n.type){case"edit":{if(n.expectedRevision!==void 0&&n.expectedRevision!==e.revision)return F(e,"The settings changed (revision "+e.revision+") since this edit was prepared; reload and review.");let o=Be(n.path,n.value);return o.ok?r.state==="EXECUTING"?F(e,"An apply is in progress for this setting; it cannot be edited until it ends."):r.external?F(e,"The native side was changed outside ECCO; resolve that first (adopt it or keep the intended value)."):n.source==="intelligence"?o.value===r.value?{ok:!0,settings:e,updates:[]}:(r.proposal={value:o.value,revision:a()},{ok:!0,settings:t,updates:ie(n.path,r,"proposal")}):o.value===r.value&&r.source==="owner"?{ok:!0,settings:e,updates:[]}:(r.value=o.value,r.source="owner",r.revision=a(),r.state=r.observed===o.value?"APPLIED_VERIFIED":"PROPOSED",r.proposal&&r.proposal.value===o.value&&(r.proposal=null),{ok:!0,settings:t,updates:ie(n.path,r,"value")}):F(e,o.error)}case"adopt-proposal":return r.proposal?r.state==="EXECUTING"?F(e,"An apply is in progress for this setting."):r.external?F(e,"Resolve the external native change first."):(r.value=r.proposal.value,r.source="intelligence",r.proposal=null,r.revision=a(),r.state=r.observed===r.value?"APPLIED_VERIFIED":"PROPOSED",{ok:!0,settings:t,updates:ie(n.path,r,"value")}):F(e,"There is no Intelligence proposal to adopt.");case"dismiss-proposal":return r.proposal?(r.proposal=null,a(),{ok:!0,settings:t,updates:[]}):F(e,"There is no Intelligence proposal to dismiss.");case"arm":return r.external?F(e,"Resolve the external native change before arming."):r.state!=="PROPOSED"&&r.state!=="MISMATCH"?F(e,"Only a proposed or mismatched setting can be armed (it is "+r.state+")."):(r.state="ARMED",a(),{ok:!0,settings:t,updates:ie(n.path,r,"value")});case"disarm":return r.state!=="ARMED"?F(e,"Only an armed setting can be disarmed."):(r.state="PROPOSED",a(),{ok:!0,settings:t,updates:ie(n.path,r,"value")});case"begin":return r.external?F(e,"Resolve the external native change before executing."):r.state!=="ARMED"?F(e,"Only an armed setting can start executing."):(r.state="EXECUTING",a(),{ok:!0,settings:t,updates:ie(n.path,r,"value")});case"fail":return r.state!=="EXECUTING"?F(e,"Only an executing setting can fail."):(r.state="MISMATCH",a(),{ok:!0,settings:t,updates:ie(n.path,r,"value")});case"readback":{let o=r.observed,i=n.observed;return i!==null&&!Number.isFinite(i)?F(e,"A read-back must be a finite number or null."):i===o?{ok:!0,settings:e,updates:[]}:(r.observed=i,i===null?r.state==="APPLIED_VERIFIED"&&(r.state="PROPOSED"):i===r.value?(r.state="APPLIED_VERIFIED",r.external=null):r.state==="EXECUTING"?r.state="MISMATCH":(r.state==="APPLIED_VERIFIED"||r.state==="MISMATCH"||o!==null&&o!==i)&&(r.external={value:i,revision:t.revision+1},r.state==="APPLIED_VERIFIED"&&(r.state="MISMATCH")),a(),{ok:!0,settings:t,updates:ie(n.path,r,r.external?"external":"value")})}case"resolve-external":{if(!r.external)return F(e,"There is no external change to resolve.");if(n.choice==="adopt-native"){let o=Be(n.path,r.external.value);if(!o.ok)return F(e,"The native value is outside what ECCO accepts ("+o.error+") and cannot be adopted; keep the intended value.");r.value=r.external.value,r.source="native",r.observed=r.external.value,r.state="APPLIED_VERIFIED"}else r.state="PROPOSED";return r.external=null,r.revision=a(),{ok:!0,settings:t,updates:ie(n.path,r,"value")}}default:return F(e,"Unknown action.")}}function Qn(e,n){let t=Vt.length-1;for(let r of n)t=Math.min(t,Vt.indexOf(e.fields[r].state));return Vt[t]??"MISMATCH"}function ke(e){if(!Array.isArray(e)||e.length!==g.slots)return{ok:!1,why:"the table does not have six slots"};for(let t of e){if(!t||!Ve(t.startMin))return{ok:!1,why:"a slot start is unreadable or off the 5-minute grid"};if(t.source!=="Grid"&&t.source!=="None")return{ok:!1,why:"a slot has an unknown charge source"};if(!Number.isFinite(t.powerW)||!Number.isFinite(t.targetSoc))return{ok:!1,why:"a slot power or target SOC is unreadable"}}let n=0;for(let t=0;t<g.slots;t++){let r=e[t].startMin,a=e[(t+1)%g.slots].startMin,o=G(r,a);if(o<g.minSlotMin)return{ok:!1,why:"slot "+(t+1)+" is shorter than 5 minutes"};n+=o}return n!==1440?{ok:!1,why:"the six starts are not one 24-hour cycle in slot order"}:{ok:!0}}function Ht(e,n){return e.startMin===n.startMin&&e.powerW===n.powerW&&e.targetSoc===n.targetSoc&&e.source===n.source}function Zn(e,n){return e.length===n.length&&e.every((t,r)=>Ht(t,n[r]))}var Ge=1440/5,er=e=>e.source+"|"+e.powerW+"|"+e.targetSoc;function Ya(e){let n=[];for(let t=0;t<Ge;t++){let r=t*5,a=e[0];for(let o=0;o<e.length;o++){let i=e[o],s=e[(o+1)%e.length];if(G(i.startMin,r)<G(i.startMin,s.startMin)){a=i;break}}n.push({powerW:a.powerW,targetSoc:a.targetSoc,source:a.source,from:null})}return n}function X(e,n,t,r={}){let a=e.baseline.map(o=>({...o}));return{status:n,reasons:t,slots:a,slotReports:rr(a,a.map(()=>"native-fallback"),e.observed??null),fallback:!0,edits:[],intervals:[],refused:[],slotsNeeded:0,deferredToAfterClockChange:!1,...r}}function rr(e,n,t){return e.map((r,a)=>{let o=t&&t.length===e.length?t[a]:null,i=o===null?"PROPOSED":Ht(o,r)?"APPLIED_VERIFIED":"MISMATCH";return{index:a+1,intended:{...r},origin:n[a],observed:o?{...o}:null,state:i}})}function tr(e,n){let t=[];return n.forEach((r,a)=>{let o=e&&e.length===n.length?e[a]:null,i=["startMin","powerW","targetSoc","source"];for(let s of i)(o===null||o[s]!==r[s])&&t.push({slot:a+1,field:s,from:o===null?null:o[s],to:r[s]})}),t}function qa(e){return{powerW:e.powerW,targetSoc:e.targetSoc,source:e.action==="charge"?"Grid":"None",from:e.action}}function Xa(e){if(e.action!=="charge"&&e.action!=="export")return"unknown action";if(!Ve(e.startMin))return e.action+" start is not on the 5-minute grid";if(!Number.isInteger(e.durationMin)||e.durationMin<g.minSlotMin||e.durationMin%5!==0)return e.action+" duration must be a multiple of 5 minutes, at least 5";if(e.durationMin>=1440)return e.action+" cannot cover the whole day";if(e.action==="export"){if(!Number.isInteger(e.targetSoc)||e.targetSoc<g.stopSocMin||e.targetSoc>g.stopSocMax)return"export Stop SOC must be "+g.stopSocMin+"-"+g.stopSocMax+" %";if(e.powerW<g.exportPowerMin||e.powerW>g.exportPowerMax)return"export power is outside "+g.exportPowerMin+"-"+g.exportPowerMax+" W"}else{if(!Number.isFinite(e.targetSoc)||e.targetSoc<g.chargeTargetMin||e.targetSoc>g.chargeTargetMax)return"charge target SOC is outside "+g.chargeTargetMin+"-"+g.chargeTargetMax+" %";if(e.powerW<g.chargePowerMin||e.powerW>g.chargePowerMax)return"charge power is outside "+g.chargePowerMin+"-"+g.chargePowerMax+" W"}return null}function Ja(e,n){let t=0;for(let r=0;r<e.length;r++)Ht(e[r],n[r])||t++;return t}function ar(e){let n=e.day??Yn,t=Math.max(5,e.handoverGapMin??5);if(e.transactionOwner)return X(e,"REFUSED",["Single writer: "+e.transactionOwner+" owns the inverter right now; nothing is compiled until it ends and its restore is verified."]);let r=ke(e.baseline);if(!r.ok)return X(e,"REFUSED",["The native baseline is not a valid six-slot day: "+r.why+"."]);if(e.observed){let f=ke(e.observed);if(!f.ok)return X(e,"CONFLICT",["The observed inverter table is not a valid six-slot day: "+f.why+"; reconcile before planning."]);let w=e.lastApplied??e.baseline;if(!Zn(e.observed,w)){let A=tr(w,e.observed);return X(e,"CONFLICT",["The inverter table differs from "+(e.lastApplied?"what ECCO last applied":"the owner's baseline")+" ("+A.length+" field(s), first: slot "+A[0].slot+" "+A[0].field+"). It looks edited outside ECCO; review and adopt it or restore before anything is compiled."])}}let a=[],o=e.intervals.filter(f=>f.action==="export"&&e.controlLocked!==!1?(a.push({action:"export",reason:"Control is locked (grid-loss lock): every export start is refused."}),!1):!0);for(let f of o){let w=Xa(f);if(w)return X(e,"REFUSED",["Invalid derived interval: "+w+"."],{refused:a})}if(o.filter(f=>f.action==="charge").length>1||o.filter(f=>f.action==="export").length>1)return X(e,"REFUSED",["Only one charge and one export interval can be derived per cycle."],{refused:a});let i=o.find(f=>f.action==="charge"),s=o.find(f=>f.action==="export");if(i&&s){let f=G(s.startMin+s.durationMin,i.startMin),w=G(i.startMin+i.durationMin,s.startMin);if(G(i.startMin,s.startMin)<i.durationMin||G(s.startMin,i.startMin)<s.durationMin)return X(e,"REFUSED",["The export would overlap the charge window; the firmware refuses an export that touches a charge slot."],{refused:a});if(f<t||w<t)return X(e,"REFUSED",["Fewer than "+t+" minutes between the export and the charge window; time is needed to restore and verify."],{refused:a})}let l=!1;if(qn(n)){for(let f of o){let w=oe(f.startMin+f.durationMin);(f.action==="export"?Xn(f.startMin,f.durationMin):f.startMin<180||w<180)&&(l=!0)}if(l)return X(e,"REFUSED",["Clock-change night: derived changes that start, end or run between 00:00 and 03:00 wait until the night is over; the native table keeps running unchanged."],{refused:a,deferredToAfterClockChange:!0})}let c=Ya(e.baseline);for(let f of o){let w=qa(f);for(let A=0;A<f.durationMin;A+=5)c[(f.startMin+A)/5%Ge]={...w}}let d=[];for(let f=0;f<Ge;f++){let w=c[(f+Ge-1)%Ge];er(w)!==er(c[f])&&d.push(f*5)}d.length===0&&d.push(e.baseline[0].startMin);let p=d.length;if(p>g.slots)return X(e,"INFEASIBLE",["Six native slots are not enough: this plan needs "+p+" distinct slots (changes at "+d.map(f=>K(f)).join(", ")+") and the inverter has exactly "+g.slots+". Nothing is truncated; the native table stays as it is."],{refused:a,slotsNeeded:p,intervals:nr(o,n)});let v=new Set(d);for(let f of e.baseline){if(d.length>=g.slots)break;v.has(f.startMin)||(d.push(f.startMin),v.add(f.startMin))}for(d.sort((f,w)=>f-w);d.length<g.slots;){let f=-1,w=0;for(let O=0;O<d.length;O++){let P=G(d[O],d[(O+1)%d.length])||1440;P>w&&(w=P,f=O)}let A=oe(d[f]+Math.floor(w/2/5)*5);d.push(A),d.sort((O,P)=>O-P)}let b=f=>c[f/5],h=d.map(f=>{let w=b(f);return{startMin:f,powerW:w.powerW,targetSoc:w.targetSoc,source:w.source}}),y=(f,w)=>{let A=G(f,w)||1440;for(let O=0;O<A;O+=5){let P=b(oe(f+O)).from;if(P)return P==="charge"?"derived:charge":"derived:export"}return"native-fallback"},_=0,R=1/0;for(let f=0;f<g.slots;f++){let w=h.map((O,P)=>h[(P+f)%g.slots]),A=Ja(w,e.baseline);A<R&&(R=A,_=f)}let x=h.map((f,w)=>({...h[(w+_)%g.slots]})),C=h.map((f,w)=>{let A=(w+_)%g.slots;return y(h[A].startMin,h[(A+1)%g.slots].startMin)}),k=ke(x);if(!k.ok)return X(e,"REFUSED",["Internal check failed ("+k.why+"); the native table stays as it is."],{refused:a});let D=Zn(x,e.baseline);return{status:"OK",reasons:a.map(f=>f.reason),slots:x,slotReports:rr(x,C,e.observed??null),fallback:D,edits:tr(e.observed??e.baseline,x),intervals:nr(o,n),refused:a,slotsNeeded:p,deferredToAfterClockChange:!1}}function nr(e,n){return e.map(t=>({action:t.action,startMin:t.startMin,wallMin:t.durationMin,elapsedMin:He(t.startMin,t.durationMin,n)}))}var de=["hold_battery","skip_tonight","prepare_power_cut"];function or(e,n,t,r){if(!de.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(!Number.isFinite(n))return{ok:!1,error:"The current time is unknown; an override cannot be started without it.",code:"TIME_UNKNOWN"};let a=t??r.defaultExpiryMin[e];if(typeof a!="number"||!Number.isFinite(a))return{ok:!1,error:"An override needs an expiry; there is no open-ended override.",code:"EXPIRY_MISSING"};if(a<r.minExpiryMin)return{ok:!1,error:"The expiry must be at least "+r.minExpiryMin+" minutes.",code:"EXPIRY_BELOW_MIN"};let o=r.maxExpiryMin[e];if(a>o)return{ok:!1,error:"The expiry can be at most "+o+" minutes for this override.",code:"EXPIRY_ABOVE_CAP"};let i={kind:e,startedAtMin:n,expiresAtMin:n+a};if(e==="prepare_power_cut"){let s=r.powerCutReservePct;if(!Number.isFinite(s)||s<g.reserveMin||s>g.reserveMax)return{ok:!1,error:"The power-cut reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.",code:"POWER_CUT_RESERVE_RANGE"};i.reservePct=s}return{ok:!0,override:i}}var Ke={min_expiry:{min:5,max:60,step:5,unit:"min"},hold_default:{min:5,max:4320,step:5,unit:"min"},hold_cap:{min:5,max:4320,step:5,unit:"min"},skip_until:{min:180,max:1435,step:5,unit:"minute of day"},skip_cap:{min:5,max:2160,step:5,unit:"min"},cut_default:{min:5,max:10080,step:5,unit:"min"},cut_cap:{min:5,max:10080,step:5,unit:"min"},cut_reserve:{min:10,max:100,step:1,unit:"%"},revision:{min:0,max:1e9,step:1,unit:""}},ue=Object.freeze({hold_battery:Ke.hold_cap.max,skip_tonight:Ke.skip_cap.max,prepare_power_cut:Ke.cut_cap.max}),J=Object.freeze({hold_battery:"Hold battery",skip_tonight:"Skip tonight",prepare_power_cut:"Prepare for power cut"}),Qa=[{key:"minExpiryMin",bound:"min_expiry",label:"Shortest allowed override"},{key:"holdDefaultMin",bound:"hold_default",label:"Hold battery default"},{key:"holdCapMin",bound:"hold_cap",label:"Hold battery maximum"},{key:"skipUntilMin",bound:"skip_until",label:"Skip tonight ends at"},{key:"skipCapMin",bound:"skip_cap",label:"Skip tonight maximum"},{key:"cutDefaultMin",bound:"cut_default",label:"Prepare for power cut default"},{key:"cutCapMin",bound:"cut_cap",label:"Prepare for power cut maximum"},{key:"cutReservePct",bound:"cut_reserve",label:"Power-cut reserve"}];function ee(e){if(typeof e!="number"||!Number.isFinite(e)||e<0)return"unknown";let n=Math.round(e);if(n<60)return n+" min";let t=Math.floor(n/1440),r=Math.floor((n-t*1440)/60),a=n%60,o=[];return t>0&&o.push(t+(t===1?" day":" days")),r>0&&o.push(r+" h"),a>0&&o.push(a+" min"),o.join(" ")}function ir(e,n){if(e.bound==="skip_until")return K(n);let t=Ke[e.bound];return t.unit==="min"?ee(n):n+" "+t.unit}function Za(e,n,t){let r=Ke[e.bound];return typeof n!="number"||!Number.isFinite(n)?(t.push(e.label+" is not set or cannot be read."),null):Number.isInteger(n)?n<r.min?(t.push(e.label+" must be at least "+ir(e,r.min)+"."),null):n>r.max?(t.push(e.label+" can be at most "+ir(e,r.max)+"."),null):(n-r.min)%r.step!==0?(t.push(e.label+" moves in steps of "+r.step+(r.unit==="%"?" %":" min")+"."),null):n:(t.push(e.label+" must be a whole number."),null)}function Bt(e,n={}){if(e==null||typeof e!="object")return{ok:!1,reasons:["No override limits are configured, so no override can be started."],codes:["POLICY_UNCONFIRMED"]};let t=[],r=[];e.confirmed!==!0&&t.push("The owner has not confirmed the override limits (the switch is off or cannot be read), so no override can be started.");let a={};for(let d of Qa){let p=Za(d,e[d.key],t);p!==null&&(a[d.key]=p)}let o=a.minExpiryMin,i=(d,p,v)=>{o!==void 0&&p!==void 0&&p<o&&t.push(d+" default is shorter than the shortest allowed override."),p!==void 0&&v!==void 0&&p>v&&t.push(d+" default is longer than its maximum.")};i("Hold battery",a.holdDefaultMin,a.holdCapMin),i("Prepare for power cut",a.cutDefaultMin,a.cutCapMin),o!==void 0&&a.skipCapMin!==void 0&&a.skipCapMin<o&&t.push("Skip tonight maximum is shorter than the shortest allowed override.");let s=a.cutReservePct;s!==void 0&&(s<g.reserveMin||s>g.reserveMax)&&t.push("The power-cut reserve must be "+g.reserveMin+"-"+g.reserveMax+" %.");let l=n.currentReservePct;if(typeof l=="number"&&Number.isFinite(l)?s!==void 0&&s<l&&t.push("The power-cut reserve ("+s+" %) is below the current backup reserve ("+l+" %); it would not raise anything."):r.push("The current backup reserve is not known, so the power-cut reserve cannot be compared with it here. An override can only raise a reserve."),t.length>0){let d=[];return e.confirmed!==!0&&d.push("POLICY_UNCONFIRMED"),t.length>d.length&&d.push("POLICY_INVALID"),{ok:!1,reasons:t,codes:d}}return{ok:!0,config:Object.freeze({minExpiryMin:a.minExpiryMin,holdDefaultMin:a.holdDefaultMin,holdCapMin:a.holdCapMin,skipUntilMin:a.skipUntilMin,skipCapMin:a.skipCapMin,cutDefaultMin:a.cutDefaultMin,cutCapMin:a.cutCapMin,cutReservePct:a.cutReservePct}),warnings:r}}function eo(e){return!!e&&(e.deltaMin===0||e.deltaMin===60||e.deltaMin===-60)&&Number.isInteger(e.changeAtMin)&&e.changeAtMin>=0&&e.changeAtMin<1440}function sr(e,n,t){if(!Number.isInteger(e)||e<0||e>=1440)return{ok:!1,error:"The local time is unknown."};if(!Number.isInteger(n)||n<0||n>=1440)return{ok:!1,error:"The end time is not a time of day."};if(!eo(t))return{ok:!1,error:"The clock-change information is not valid."};let r=G(e,n),a=r===0?1440:r,o=He(e,a,t);return o>0?{ok:!0,wallMin:a,expiryMin:o}:{ok:!1,error:"The end time is not in the future."}}function to(e,n){let t=NaN;if(n){let r=sr(n.nowWallMin,e.skipUntilMin,n.day);r.ok&&(t=r.expiryMin)}return{minExpiryMin:e.minExpiryMin,defaultExpiryMin:{hold_battery:e.holdDefaultMin,skip_tonight:t,prepare_power_cut:e.cutDefaultMin},maxExpiryMin:{hold_battery:e.holdCapMin,skip_tonight:e.skipCapMin,prepare_power_cut:e.cutCapMin},powerCutReservePct:e.cutReservePct}}var no=[30,60,120,240,480,720,1440,2880,4320,10080];function lr(e,n,t){let r=e==="hold_battery"?n.holdCapMin:e==="skip_tonight"?n.skipCapMin:n.cutCapMin,a=e==="hold_battery"?n.holdDefaultMin:e==="prepare_power_cut"?n.cutDefaultMin:null,o=new Set;for(let s of no)s>=n.minExpiryMin&&s<=r&&o.add(s);a!==null&&o.add(a),o.add(r);let i=[...o].filter(s=>s>=n.minExpiryMin&&s<=r).map(s=>({id:"d"+s,label:ee(s),expiryMin:s,untilMin:null,isDefault:a===s}));if((e==="hold_battery"||e==="skip_tonight")&&t){let s=sr(t.nowWallMin,n.skipUntilMin,t.day);s.ok&&s.expiryMin>=n.minExpiryMin&&s.expiryMin<=r&&i.push({id:"until",label:"until "+K(n.skipUntilMin),expiryMin:s.expiryMin,untilMin:n.skipUntilMin,isDefault:e==="skip_tonight"})}return i.sort((s,l)=>s.expiryMin-l.expiryMin||s.id.localeCompare(l.id))}function cr(e,n,t,r,a){if(!r||r.ok!==!0||!r.config)return{ok:!1,error:"The override limits are not valid, so no override can be started."+(r&&r.ok===!1&&r.reasons.length?" "+r.reasons.join(" "):""),code:r&&r.ok===!1&&r.codes&&r.codes[0]||"POLICY_INVALID"};let o=r.config;if(!de.includes(e))return{ok:!1,error:"Unknown override.",code:"UNKNOWN_KIND"};if(t!=null&&(typeof t!="number"||!Number.isInteger(t)))return{ok:!1,error:"The expiry must be a whole number of minutes.",code:"EXPIRY_NOT_WHOLE"};if(e==="prepare_power_cut"){let l=a.currentReservePct;if(typeof l!="number"||!Number.isFinite(l))return{ok:!1,error:"The current backup reserve is not known, so it cannot be shown that the power-cut reserve raises it.",code:"RESERVE_UNKNOWN"};if(o.cutReservePct<l)return{ok:!1,error:"The power-cut reserve ("+o.cutReservePct+" %) is below the current backup reserve ("+l+" %); an override never lowers a reserve.",code:"RESERVE_BELOW_CURRENT"}}let i=or(e,n,t,to(o,a.clock));if(!i.ok)return i;let s=i.override.expiresAtMin-i.override.startedAtMin;return!(s>0)||!(s<=ue[e])?{ok:!1,error:"The expiry is beyond the hard ceiling of "+ee(ue[e])+".",code:"EXPIRY_ABOVE_CEILING"}:i}var ro=[{key:"minExpiryMin",value:15,why:"Under a quarter hour is almost certainly a mis-tap and would make the plan flicker."},{key:"holdDefaultMin",value:240,why:"Covers an evening of extra use (cooking, guests) without outliving it."},{key:"holdCapMin",value:1440,why:"A forgotten hold costs at most one night of export; two days needs a deliberate restart."},{key:"skipUntilMin",value:420,why:"Skips tonight's export and the overnight charge, then planning resumes before the morning sun."},{key:"skipCapMin",value:1440,why:"Skip is a one-night action; a day is the most it needs."},{key:"cutDefaultMin",value:1440,why:"Most warnings and outages are shorter than a day; extending is a conscious step."},{key:"cutCapMin",value:4320,why:"Matches the design example of 72 h; a raised reserve only costs forgone export."},{key:"cutReservePct",value:80,why:"Hours of essential load while still leaving room for solar; the design example."}],dr=Object.freeze(ro.map(e=>Object.freeze({...e})));var ao=["HIGH","MEDIUM","LOW","INSUFFICIENT"];function st(e){return{known:!1,reason:e,state:"PROPOSED"}}function Gt(e,n){if(!e)return st("No Intelligence advice is available.");let t=e[n];return t==null?st("Intelligence did not provide this."):typeof t!="number"||!Number.isFinite(t)||t<0?st("Intelligence provided a value that is not a valid amount."):{known:!0,value:t,state:"PROPOSED",origin:"intelligence",simulated:!1}}var oo=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"];function ur(e){let{advice:n,settings:t,chargePlan:r}=e,a=[],o="UNKNOWN";n&&typeof n.confidence=="string"&&ao.includes(n.confidence)&&(o=n.confidence);let i={known:o!=="UNKNOWN",level:o,state:"PROPOSED"},s,l=n?.chargeFinishMin;if(typeof l=="number"&&Number.isFinite(l)&&l>=0&&l<1440)s={known:!0,value:Math.round(l),state:"PROPOSED",origin:"intelligence",simulated:!1};else if(r&&(r.status==="OK"||r.status==="BUFFER_TOO_SMALL")&&r.finishNominalMin!==null){let b=t.fields["charge.windowStartMin"].value;s={known:!0,value:oe(b+r.finishNominalMin),state:Qn(t,oo),origin:"planner",simulated:!0},r.status==="BUFFER_TOO_SMALL"&&a.push({origin:"planner",text:"Buffer too small: the stress case overruns the charge window (simulated, not measured)."})}else s=st(r&&r.status==="NOTHING_TO_CHARGE"?"No overnight charge is expected to be needed.":"No finish time is available from advice or the planner.");let c=t.fields["reserve.backupPct"],d={known:!0,value:c.value,state:c.state,origin:"settings",simulated:!1};if(n&&Array.isArray(n.why))for(let b of n.why.slice(0,8))typeof b=="string"&&b.trim()&&a.push({origin:"advice",text:b.trim().slice(0,200)});let p=t.fields["charge.targetSoc"];a.push({origin:"settings",text:"Charge target "+p.value+" % ("+p.source+", revision "+p.revision+", "+p.state+")."});let v=t.fields["export.stopSoc"];return a.push({origin:"settings",text:"Export stops at "+v.value+" % ("+v.source+", revision "+v.revision+", "+v.state+")."}),a.push({origin:"settings",text:"Backup reserve "+c.value+" % ("+c.source+", "+c.state+")."}),i.known?o!=="HIGH"&&a.push({origin:"advice",text:"Confidence is "+o+": ECCO holds rather than acts on this forecast."}):a.push({origin:"advice",text:"Confidence is unknown, so nothing here is presented as a firm forecast."}),{importKwh:Gt(n,"expectedImportKwh"),exportKwh:Gt(n,"expectedExportKwh"),solarKwh:Gt(n,"expectedSolarKwh"),chargeFinishMin:s,reservePct:d,confidence:i,why:a}}var io=60,il=Object.freeze({targetMin:10,targetMax:100,bufferMin:g.bufferMin,bufferMax:g.bufferMax,bufferStep:5,replanMin:5,replanMax:15}),so="max_charge_power_effective",sl=Object.freeze({name:so,kind:"SETPOINT_BOUND",authoritativeW:g.chargePowerMax,effectiveRule:"min(firmware setpoint bound, owner operating limit); unknown when either is unknown",source:"the firmware slot-power bound (compile time) and the owner's grid charge operating limit helper; the planner's effective maximum grid charge power figure",isNot:Object.freeze(["a measured battery-side charge power (the realised power was above it on the nights checked)","the grid import limit (the import was above it, and it is separate and unknown)","the inverter's rated power or the battery's own current limit","a BMS limit or a derating"]),confidence:"Established by code for what it is; the realised power against it is established by saved data for one setpoint only; the setpoint unit stays UNSETTLED"});var ll=Object.freeze({UNCONSTRAINED:Object.freeze({id:"UNCONSTRAINED",label:"No path assumed (the generic model)",setpointUnit:"W (generic)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:100,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"No path is assumed: the generic model's own parameters apply unchanged.",source:"the model's defaults",confidence:"NOT_BUILT"}),FREE_POWER_LEASE:Object.freeze({id:"FREE_POWER_LEASE",label:"Free Power start (a fixed rate for a duration)",setpointUnit:"W, staged once; the firmware turns it into a grid-charge current at the battery voltage of that moment and sets the slot powers to it",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:0,maxAdjustmentsPerWindow:0,midWindowAdjustment:!1,ownerConfirmationPerChange:!1,existsToday:!0,automaticApplyAuthorised:!1,limitation:"The rate is fixed at the START and verified against; a change from outside during a lease blocks the automatic restore; there is no stop at a target SOC.",source:"firmware Free Power START and restore classifier; docs/product-ui/FEASIBILITY_MATRIX.md 2.2",confidence:"CODE"}),TOU_SLOT_EDITOR:Object.freeze({id:"TOU_SLOT_EDITOR",label:"Guarded TOU slot editor (slot power), owner confirms each write",setpointUnit:"W, the slot power setting (a multiple of 100, 500 to the firmware bound)",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:60,maxAdjustmentsPerWindow:1,midWindowAdjustment:!0,ownerConfirmationPerChange:!0,existsToday:!0,automaticApplyAuthorised:!1,limitation:"One field of one slot per request through Review, a typed confirmation and Apply; no durable snapshot and no rollback; refused near slot boundaries, in a lease and on clock-change nights; no live proof of a charge-rate response below the top rate.",source:"the TOU editor package and docs (one field per request, 500 to 8000 W in steps of 100); dwell and adjustment count are PROPOSED policy, not device limits",confidence:"CODE for the range and step; PROPOSED_POLICY for dwell and count"}),RATE_CONTROLLER_PROPOSED:Object.freeze({id:"RATE_CONTROLLER_PROPOSED",label:"A guarded rate controller (does not exist)",setpointUnit:"W, the slot power setting, changed by a firmware controller on the Dump to Grid V1.1 pattern",stepW:100,minW:g.chargePowerMin,maxW:g.chargePowerMax,minDwellMin:30,maxAdjustmentsPerWindow:6,midWindowAdjustment:!0,ownerConfirmationPerChange:!1,existsToday:!1,automaticApplyAuthorised:!1,limitation:"Not built, not reviewed, not proven: the proof list in GENTLE_LIVE_ACTUATION_PROOF.md must exist first.",source:"docs/product-ui/FEASIBILITY_MATRIX.md 2.2 (the Dump V1.1 limits are the template); the numbers are the model's own proposals",confidence:"NOT_BUILT"})});var lo=Object.freeze({stepW:100,minW:g.chargePowerMin,hardMaxW:g.chargePowerMax,hysteresisW:500,dwellMin:30,decreaseSlackMin:15,replanMin:10,maxChanges:6,maxSocAgeMin:15,socResolutionPct:1,chargeEff:.95,taperStartSocPct:90,taperEndFraction:.15,topHoldMin:20,socRegressionTolPct:3,socJumpPctPerHour:60,demandMarginPct:20,assumedDemandW:2e3,solarCreditPct:0,maxHouseholdAgeMin:15,setpointConversionEff:.85,maxForecastAgeMin:120,maxCeilingAgeMin:60,maxGridLimitAgeMin:60,maxDecreaseStepW:g.chargePowerMax,setpointOvershoot:1}),cl=Object.freeze({maxDecreaseStepW:1e3,setpointOvershoot:1.1}),co=Object.freeze({fallbackPolicy:"KEEP_CURRENT",unknownDemandPolicy:"FALLBACK",setpointBasis:"UNSETTLED",actuatorProfile:"UNCONSTRAINED"}),pr={stepW:["OWNER_SET","the editor's setpoint step"],minW:["OWNER_SET","the editor's minimum charge power"],hardMaxW:["OWNER_SET","the editor's maximum charge power"],hysteresisW:["PROVISIONAL","the owner's confirmation after watching real nights"],dwellMin:["PROVISIONAL","the owner's confirmation and the actuator's settle time"],decreaseSlackMin:["PROVISIONAL","the owner's confirmation after watching real nights"],replanMin:["PROVISIONAL","the owner's confirmation and the actuator's cadence"],maxChanges:["PROVISIONAL","the write budget of a proven actuator"],maxSocAgeMin:["PROVISIONAL","the real update rate of the SOC sensor"],socResolutionPct:["PROVISIONAL","the real resolution of the SOC sensor"],chargeEff:["PROVISIONAL","the measured grid-to-battery energy ratio over several nights"],taperStartSocPct:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],taperEndFraction:["MEASURED_REQUIRED","the BMS taper curve measured over several full charges"],topHoldMin:["MEASURED_REQUIRED","the measured time from the last taper step to the BMS finishing the top of charge"],socRegressionTolPct:["PROVISIONAL","the measured noise and update behaviour of the SOC sensor"],socJumpPctPerHour:["PROVISIONAL","the measured fastest real charge rate of the battery"],demandMarginPct:["PROVISIONAL","the measured spread of real demand against its forecast"],assumedDemandW:["MEASURED_REQUIRED","the measured overnight household demand profile (unknown today)"],solarCreditPct:["PROVISIONAL","a measured forecast skill gate (none exists: 0 means no solar inside the hard grid limit)"],maxHouseholdAgeMin:["PROVISIONAL","the real update rate of the demand and solar sensors"],setpointConversionEff:["PROVISIONAL","the measured grid-to-battery power ratio at the settled setpoint basis (unmeasured; pessimistic by design)"],maxForecastAgeMin:["PROVISIONAL","the real refresh rate of the demand and solar forecasts"],maxCeilingAgeMin:["PROVISIONAL","the real update rate of the live battery and grid-charge limits"],maxGridLimitAgeMin:["PROVISIONAL","the real update rate of the grid import limit, when it is read from a device"],maxDecreaseStepW:["PROVISIONAL","the owner's confirmation (recommended 1000 W; off by default)"],fallbackPolicy:["PROVISIONAL","the owner's choice"],unknownDemandPolicy:["PROVISIONAL","the owner's choice"],setpointBasis:["PROVISIONAL","live proof of what the actuator's setpoint means: AC grid watts or DC battery watts"],actuatorProfile:["PROVISIONAL","the owner's decision on which one path may later apply a recommendation (none is authorised today)"],setpointOvershoot:["PROVISIONAL","commanded setpoint against measured battery-side and grid-side power at several setpoints (the saved nights hold one setpoint only, and the real power was above it)"],targetSocPct:["OWNER_SET","the owner's charge target"],bufferMin:["OWNER_SET","the owner's finish-early buffer (60 minutes when not given)"],gridImportLimitW:["OWNER_SET","the owner's or installer's safe grid import limit (unknown means no headroom constraint)"]};function uo(){let e={},n={...lo,...co,targetSocPct:"owner setting",bufferMin:io,gridImportLimitW:"owner setting or unknown"};for(let t of Object.keys(pr)){let r=pr[t];e[t]=Object.freeze({kind:r[0],value:n[t],replacedBy:r[1]})}return Object.freeze(e)}var dl=uo(),ul=2*1440;var po=Object.freeze({status:"sensor.ecco_intel_status",charge_target:"sensor.ecco_intel_charge_target",export_event:"sensor.ecco_intel_export_event",pv_tomorrow:"sensor.ecco_intel_pv_tomorrow",fresh:"binary_sensor.ecco_intel_fresh",paused:"input_boolean.ecco_intel_paused"}),mo=6,ho=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/,fo=/^(\d{2}):(\d{2})$/,go=/^\d{4}-\d{2}-\d{2} (\d{2}):(\d{2}):\d{2}$/;function I(e,n){if(!n)return null;let t=e[n]?.state;return typeof t!="string"||t===""||t==="unavailable"||t==="unknown"?null:t}function T(e,n){let t=I(e,n);if(t===null)return null;let r=t.trim();if(!ho.test(r))return null;let a=Number(r);return Number.isFinite(a)?a:null}var j=(e,n)=>I(e,n)==="on";function bo(e){if(e===null)return null;let n=fo.exec(e.trim());if(!n)return null;let t=Number(n[1]),r=Number(n[2]);return t>23||r>59?null:t*60+r}function mr(e){if(e===null)return null;let n=go.exec(e.trim());if(!n)return null;let t=Number(n[1]),r=Number(n[2]);return t>23||r>59?null:t*60+r}function vo(e,n){let t=`sensor.${e}_ecco_timezone${n}_`;return{time:`${t}time`,power:`${t}power`,soc:`${t}soc`,charge:`${t}charge`}}function _o(e){return{fpActive:`binary_sensor.${e}_free_power_active`,fpOp:`binary_sensor.${e}_free_power_operation_in_progress`,fpSnapshot:`binary_sensor.${e}_free_power_snapshot_valid`,dgActive:`binary_sensor.${e}_dump_to_grid_active`,dgOp:`binary_sensor.${e}_dump_to_grid_operation_in_progress`,dgSnapshot:`binary_sensor.${e}_dump_to_grid_snapshot_valid`}}function Kt(e,n){let t=e[n]?.attributes;return t&&typeof t=="object"?t:{}}function hr(e){return typeof e=="number"&&Number.isFinite(e)?e:null}function wo(e,n){let t=h=>({advice:null,available:!1,note:h,chargeTargetPct:null}),r=I(e,n.status);if(r===null)return t("The Intelligence advice is not available (its status cannot be read).");if(j(e,n.paused))return t("Intelligence is paused by the owner; it publishes no advice.");if(r!=="OK")return t("Intelligence status is "+r+"; it publishes no figures.");if(I(e,n.fresh)!=="on")return t("The Intelligence advice is not fresh; it is not shown as a forecast.");let a=n.charge_target,o=Kt(e,a).advice,i=o&&typeof o=="object"&&!Array.isArray(o)?o:{},s=Kt(e,a).confidence,l=[],c=T(e,a),d=i.binding_constraint;c!==null&&l.push("Charge target advice "+c+" %"+(typeof d=="string"?" (limited by "+d.toLowerCase().replace(/_/g," ")+")":"")+"."),i.conservative_fallback===!0&&l.push("Not enough demand evidence yet, so Intelligence advises keeping the battery well charged.");let p=hr(i.net_need_kwh);p!==null&&l.push("Net overnight need after solar credit: "+p.toFixed(1)+" kWh.");let v=Kt(e,a).blockers;if(Array.isArray(v))for(let h of v.slice(0,4)){let y=h&&typeof h=="object"?h.text:null;typeof y=="string"&&y.trim()&&l.push("Blocked: "+y.trim())}return l.push("Import is the grid energy Intelligence plans for the overnight charge; it does not include daytime import."),{advice:{expectedImportKwh:hr(i.grid_charge_kwh),expectedExportKwh:T(e,n.export_event),expectedSolarKwh:T(e,n.pv_tomorrow),chargeFinishMin:null,confidence:typeof s=="string"?s:null,why:l},available:!0,note:null,chargeTargetPct:c}}function xo(e,n){let t=[],r=[];for(let o=1;o<=mo;o++){let i=vo(n,o),s=bo(I(e,i.time)),l=T(e,i.power),c=T(e,i.soc),d=I(e,i.charge),p=[];s===null&&p.push("start time"),l===null&&p.push("power"),c===null&&p.push("target SOC"),d!=="Grid"&&d!=="None"&&p.push("charge source"),p.length?r.push("slot "+o+" "+p.join(", ")):t.push({startMin:s,powerW:l,targetSoc:c,source:d})}if(r.length)return{table:null,reason:"The six TOU slots cannot all be read ("+r.join("; ")+"), so no comparison is possible."};let a=ke(t);return a.ok?{table:t,reason:null}:{table:null,reason:"The inverter's six slots are not a valid six-slot day ("+a.why+"), so no comparison is made."}}var Re=0,Me=100;function jt(e,n){if(!n)return{known:!1,value:null,reason:"No backup reserve entity is configured (plan.reserve)."};if(e[n]===void 0)return{known:!1,value:null,reason:"The backup reserve entity was not found, so the reserve now is not known."};let t=I(e,n);if(t===null)return{known:!1,value:null,reason:"The backup reserve cannot be read."};let r=T(e,n);return r===null?{known:!1,value:null,reason:"The backup reserve ("+t.trim().slice(0,24)+") is not a number, so it is not used."}:r<Re||r>Me?{known:!1,value:null,reason:"The backup reserve reads "+r+", which is not a percentage from "+Re+" to "+Me+", so it is not used."}:{known:!0,value:r,reason:""}}function se(e,n,t,r=null){if(n===null)return{value:null,reason:t,observed:null};let a=Be(e,n);return a.ok?{value:a.value,reason:"",observed:r}:{value:null,reason:"The value "+n+" is outside what ECCO accepts ("+a.error+")",observed:null}}function fr(e,n){let t=e.plan??{},r=e.free_power,a=e.schedule,o=e.dump_to_grid,i=o?.schedule,s=t.entity_prefix,l={...po,...t.advice??{}},c=wo(n,l),d=s?xo(n,s):{table:null,reason:"No TOU slot prefix is configured (plan.entity_prefix), so the six slots are not read."},p=d.table,v=p?p.filter(M=>M.source==="Grid"):[],b=v.length===1?v[0]:null,h={};for(let M of Ee)h[M]={value:null,reason:"This card has no entity for it.",observed:null};let y=a?mr(I(n,a.start)):null,_=a?T(n,a.duration):null,R=a?T(n,a.power):r?T(n,r.max_charge_power):null;h["charge.powerW"]=se("charge.powerW",R,"The charge power cannot be read."),h["charge.windowStartMin"]=se("charge.windowStartMin",y,a?"The scheduled charge start cannot be read.":"No schedule is configured, so there is no charge window.");let x=null;y!==null&&_!==null&&Number.isInteger(_)&&_>0&&_<1440&&(x=(y+_)%1440),h["charge.windowEndMin"]=se("charge.windowEndMin",x,a?"The scheduled charge end cannot be worked out (start or duration unreadable, or not on the 5-minute grid).":"No schedule is configured, so there is no charge window."),h["charge.targetSoc"]=se("charge.targetSoc",b?b.targetSoc:null,"The charge target is not stated: the inverter table has no single grid-charge slot to read it from.",b?b.targetSoc:null),h["charge.bufferMin"]={value:null,reason:"No finish-before-window-end buffer is set by any entity this card reads.",observed:null};let C=o?j(n,o.active):!1,k=i?T(n,i.power):o?T(n,o.export_power):null,D=i?T(n,i.stop_soc):o?T(n,o.stop_soc):null,f=o&&C?T(n,o.active_export_power):null,w=o&&C?T(n,o.active_stop_soc):null,A=i?mr(I(n,i.start)):null,O=i?T(n,i.duration):o?T(n,o.duration):null;h["export.powerW"]=se("export.powerW",k,"The export power cannot be read.",f),h["export.stopSoc"]=se("export.stopSoc",D,"The Stop SOC cannot be read.",w),h["export.startMin"]=se("export.startMin",A,i?"The scheduled export start cannot be read.":"No export schedule is configured, so there is no export start time."),h["export.durationMin"]=se("export.durationMin",O,"The export duration cannot be read.");let P=jt(n,t.reserve);h["reserve.backupPct"]=P.known?se("reserve.backupPct",P.value,P.reason):{value:null,reason:P.reason,observed:null},h["reserve.planningPct"]={value:null,reason:"Intelligence's planning reserve is not read by this card.",observed:null};let z={};for(let M of Ee)z[M]=h[M].value!==null?h[M].value:Z[M].min;let Q=Jn(z,"owner"),nn=a?j(n,a.armed):!1,pt=r?j(n,r.active):!1,rn=i?j(n,i.armed):!1,ra=["charge.targetSoc","charge.bufferMin","charge.powerW","charge.windowStartMin","charge.windowEndMin"],aa=["export.stopSoc","export.powerW","export.startMin","export.durationMin"],mt=(M,$)=>{let U=it(Q,{type:$,path:M});U.ok&&(Q=U.settings)},an=(M,$,U)=>{for(let L of M)h[L].value!==null&&(U?(mt(L,"arm"),mt(L,"begin")):$&&mt(L,"arm"))};an(ra,nn,pt),an(aa,rn,C);for(let M of Ee){let $=h[M];if($.value===null||$.observed===null)continue;let U=it(Q,{type:"readback",path:M,observed:$.observed});U.ok&&(Q=U.settings)}let on=null;if(c.chargeTargetPct!==null&&h["charge.targetSoc"].value!==null&&c.chargeTargetPct!==h["charge.targetSoc"].value){let M=it(Q,{type:"edit",path:"charge.targetSoc",value:c.chargeTargetPct,source:"intelligence"});M.ok&&(Q=M.settings,on=Q.fields["charge.targetSoc"].proposal?.value??null)}let sn=Ee.map(M=>{let $=h[M],U=Q.fields[M],L=Z[M];return M==="reserve.backupPct"&&$.value===null&&P.known&&P.value!==null?{path:M,label:L.label,unit:L.unit,known:!0,value:P.value,state:U.state,source:U.source,observed:null,proposal:null,note:"Read from your backup reserve helper. The plan's own settings model holds whole percents from "+L.min+" to "+L.max+" only, so it keeps no figure for this value; the installed overrides accept any reserve from "+Re+" to "+Me+" %."}:{path:M,label:L.label,unit:L.unit,known:$.value!==null,...$.value===null?{reason:$.reason}:{},value:U.value,state:U.state,source:U.source,observed:U.observed,proposal:M==="charge.targetSoc"?on:null}}),qe=[],ln=null;if(p){let M=[],$=te=>h[te].value;if(nn||pt){let te=$("charge.windowStartMin"),Pe=$("charge.powerW"),we=$("charge.targetSoc");te===null||_===null||Pe===null||we===null?qe.push("The armed charge could not be placed in the table: "+(we===null?"its target SOC is unknown.":"its start, duration or power is unreadable.")):M.push({action:"charge",startMin:te,durationMin:_,targetSoc:we,powerW:Pe})}if(rn||C){let te=$("export.startMin"),Pe=$("export.powerW"),we=$("export.stopSoc"),dn=$("export.durationMin");te===null||Pe===null||we===null||dn===null?qe.push("The armed export could not be placed in the table: a start, duration, power or Stop SOC is unreadable."):M.push({action:"export",startMin:te,durationMin:dn,targetSoc:we,powerW:Pe})}let U=null,L=s?_o(s):null;L&&(j(n,L.fpActive)||j(n,L.fpOp)||j(n,L.fpSnapshot))||pt||r&&(j(n,r.operation_in_progress)||j(n,r.snapshot_valid))?U="Free Power":(L&&(j(n,L.dgActive)||j(n,L.dgOp)||j(n,L.dgSnapshot))||C||o&&(j(n,o.operation_in_progress)||j(n,o.snapshot_valid)))&&(U="Dump to Grid");let cn=t.control_lock?I(n,t.control_lock)==="off":!1;!cn&&M.some(te=>te.action==="export")&&qe.push(t.control_lock?"Control is locked or its state is unreadable, so the export is not placed in the table (fail-safe).":"No grid-loss lock state is configured (plan.control_lock), so an export is not placed in the table (fail-safe)."),ln=ar({baseline:p,intervals:M,observed:p,lastApplied:null,transactionOwner:U,controlLocked:!cn})}let oa=yo(ur({advice:c.advice,settings:Q}),sn,c);return{settings:Q,fields:sn,tomorrow:oa,tou:{readable:p!==null,reason:d.reason,observed:p,compile:ln,notes:qe},overrides:[],adviceAvailable:c.available,adviceNote:c.note,currentReserve:P}}function yo(e,n,t){let r=c=>n.find(d=>d.path===c)?.known===!0,a=n.find(c=>c.path==="reserve.backupPct"),o=a!==void 0&&a.known&&a.note!==void 0,i=e.why.filter(c=>c.origin!=="settings"?!0:c.text.startsWith("Charge target ")?r("charge.targetSoc"):c.text.startsWith("Export stops at ")?r("export.stopSoc"):c.text.startsWith("Backup reserve ")?r("reserve.backupPct"):!0).map(c=>c.origin==="settings"&&c.text.startsWith("Backup reserve ")&&o?{...c,text:"Backup reserve "+a.value+" % (owner's helper, no read-back)."}:c);r("charge.targetSoc")||i.push({origin:"settings",text:"Charge target: unknown (no single grid-charge slot to read it from)."}),r("export.stopSoc")||i.push({origin:"settings",text:"Export Stop SOC: unknown (not readable)."}),r("reserve.backupPct")||i.push({origin:"settings",text:"Backup reserve: unknown (no entity configured or readable)."});let s=c=>!c.known&&t.note?{...c,reason:t.note}:c,l=e.reservePct.known&&!r("reserve.backupPct")?{known:!1,reason:n.find(c=>c.path==="reserve.backupPct")?.reason??"Unknown.",state:"PROPOSED"}:e.reservePct.known&&o?{...e.reservePct,value:a.value}:e.reservePct;return{...e,why:i,importKwh:s(e.importKwh),exportKwh:s(e.exportKwh),solarKwh:s(e.solarKwh),chargeFinishMin:s(e.chargeFinishMin),reservePct:l}}var H={confirmed:"input_boolean.ecco_plan_overrides_enabled",revision:"input_number.ecco_plan_revision",min_expiry:"input_number.ecco_plan_policy_min_expiry",hold_default:"input_number.ecco_plan_policy_hold_default",hold_cap:"input_number.ecco_plan_policy_hold_cap",skip_until:"input_datetime.ecco_plan_policy_skip_until",skip_cap:"input_number.ecco_plan_policy_skip_cap",cut_default:"input_number.ecco_plan_policy_cut_default",cut_cap:"input_number.ecco_plan_policy_cut_cap",cut_reserve:"input_number.ecco_plan_policy_cut_reserve",hold_battery_start:"input_datetime.ecco_plan_override_hold_battery_start",hold_battery_expires:"input_datetime.ecco_plan_override_hold_battery_expires",skip_tonight_start:"input_datetime.ecco_plan_override_skip_tonight_start",skip_tonight_expires:"input_datetime.ecco_plan_override_skip_tonight_expires",prepare_power_cut_start:"input_datetime.ecco_plan_override_prepare_power_cut_start",prepare_power_cut_expires:"input_datetime.ecco_plan_override_prepare_power_cut_expires",prepare_power_cut_reserve:"input_number.ecco_plan_override_prepare_power_cut_reserve",hold_battery_expires_epoch:"input_number.ecco_plan_override_hold_battery_expires_epoch",skip_tonight_expires_epoch:"input_number.ecco_plan_override_skip_tonight_expires_epoch",prepare_power_cut_expires_epoch:"input_number.ecco_plan_override_prepare_power_cut_expires_epoch"},So=/^(\d{2}):(\d{2})(?::(\d{2}))?$/,Eo=/^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):\d{2}$/;function ko(e){if(e===null)return null;let n=So.exec(e.trim());if(!n)return null;let t=Number(n[1]),r=Number(n[2]),a=n[3]===void 0?0:Number(n[3]);return t>23||r>59||a>59?null:t*60+r+a/60}function Ro(e,n){let t=I(e,n);return t==="on"?!0:t==="off"?!1:null}function gr(e,n,t){let r=I(e,n);if(r===null)return{ok:!1,reason:t+" cannot be read."};let a=Eo.exec(r.trim());if(!a)return{ok:!1,reason:t+" is not a date and time."};let o=e[n]?.attributes?.timestamp;return typeof o!="number"||!Number.isFinite(o)?{ok:!1,reason:t+" has no timestamp, so its moment cannot be placed."}:{ok:!0,min:Math.round(o/60),text:a[1]+" "+a[2]+":"+a[3]}}var br=4102444800,Mo="Held through the absolute epoch record: the date-and-time record does not show it running (it reads earlier, has ended or cannot be read). Home Assistant follows the later of the two.",To="A record of this override cannot be read here, so it is not shown as ended. Home Assistant keeps the hold, and any raised reserve, until a cancel settles it.",Po="This record is not trusted here (see the problem listed), but Home Assistant keeps the hold, and any raised reserve, while it runs. A cancel ends it.";function Ao(e){let n=Math.floor(e/1440),t=e-n*1440,r=n+719468,a=Math.floor(r/146097),o=r-a*146097,i=Math.floor((o-Math.floor(o/1460)+Math.floor(o/36524)-Math.floor(o/146096))/365),s=o-(365*i+Math.floor(i/4)-Math.floor(i/100)),l=Math.floor((5*s+2)/153),c=s-Math.floor((153*l+2)/5)+1,d=l<10?l+3:l-9,p=i+a*400+(d<=2?1:0),v=b=>(b<10?"0":"")+b;return p+"-"+v(d)+"-"+v(c)+" "+v(Math.floor(t/60))+":"+v(t%60)}function Co(e,n,t){if(e[n]===void 0)return{ok:!1,absent:!0,reason:t+" absolute expiry record is not installed."};let r=T(e,n);if(r===null)return{ok:!1,reason:t+" absolute expiry record cannot be read."};if(r<0||r>br)return{ok:!1,reason:t+" absolute expiry record is not a time between 0 and "+br+" seconds."};let a=Math.ceil(r/60);return{ok:!0,min:a,text:Ao(a)+" UTC"}}function Do(e,n,t){if(e.ok&&n.ok){let r=n.min>e.min,a=r?n.min:e.min;return{read:a>t?"active":"cleared",endMin:a,endFrom:r?"epoch":"datetime"}}return e.ok&&!n.ok&&"absent"in n?{read:e.min>t?"active":"cleared",endMin:e.min,endFrom:"datetime"}:e.ok&&e.min>t?{read:"active",endMin:e.min,endFrom:"datetime"}:n.ok&&n.min>t?{read:"active",endMin:n.min,endFrom:"epoch"}:{read:"unreadable",endMin:null,endFrom:null}}function No(e,n,t){let r=[],a=[];if(n===null)return t.push("The current time is not known, so stored override records cannot be judged."),{rows:r,records:a};let o=[];for(let i of de){let s=J[i],l=H[i+"_start"],c=H[i+"_expires"],d=H[i+"_expires_epoch"],p=gr(e,c,s+" expiry"),v=Co(e,d,s);p.ok||t.push(p.reason),v.ok||("absent"in v?o.push(s):t.push(v.reason));let b=Do(p,v,n),h=b.endFrom==="epoch"&&v.ok?v.text:p.ok?p.text:null,y=null;if(b.read==="active"&&b.endMin!==null){let _=b.endMin,R=gr(e,l,s+" start");if(!R.ok)t.push(R.reason+" The record is not trusted.");else{let x=_-R.min;if(!(x>0))t.push(s+" starts at or after its expiry. The record is not trusted.");else if(x>ue[i])t.push(s+" lasts longer than its hard ceiling. The record is not trusted.");else{let C={kind:i,startedAtMin:R.min,expiresAtMin:_},k=!0;if(i==="prepare_power_cut"){let D=T(e,H.prepare_power_cut_reserve);D===null||!Number.isInteger(D)||D<g.reserveMin||D>g.reserveMax?(t.push(s+" has no readable reserve inside "+g.reserveMin+"-"+g.reserveMax+" %. The record is not trusted."),k=!1):C.reservePct=D}k&&(y={override:C,label:s,expiresText:h??"",remainingMin:Math.max(1,_-n),note:b.endFrom==="epoch"?Mo:""})}}}y&&r.push(y),a.push({kind:i,label:s,read:b.read,endMin:b.endMin,endText:b.endMin===null?null:h,note:y?y.note:b.read==="active"?Po:b.read==="unreadable"?To:"",epochMissing:!v.ok&&"absent"in v})}return o.length>0&&t.push("The absolute expiry record of "+o.join(", ")+" is not installed (an older helper package), so "+(o.length===1?"it is":"they are")+" judged by the date-and-time record only."),{rows:r,records:a}}function Oo(e){let n=T(e,H.revision);return n===null?{known:!1,value:null,reason:"The stored plan revision cannot be read."}:!Number.isInteger(n)||n<0?{known:!1,value:null,reason:"The stored plan revision is not a whole number."}:{known:!0,value:n,reason:""}}function Io(e,n,t,r=null){let a=Object.values(H),o=a.filter(h=>e[h]===void 0);if(o.length===a.length)return null;let i=Ro(e,H.confirmed),s={confirmed:i,minExpiryMin:T(e,H.min_expiry),holdDefaultMin:T(e,H.hold_default),holdCapMin:T(e,H.hold_cap),skipUntilMin:ko(I(e,H.skip_until)),skipCapMin:T(e,H.skip_cap),cutDefaultMin:T(e,H.cut_default),cutCapMin:T(e,H.cut_cap),cutReservePct:T(e,H.cut_reserve)},l=Bt(s,{currentReservePct:t}),c=Bt(s),d=[],{rows:p,records:v}=No(e,n,d),b=v.filter(h=>h.read!=="cleared"&&!p.some(y=>y.override.kind===h.kind));return{missing:o,confirmed:i,policy:l,startPolicy:c,socPct:r,revision:Oo(e),active:p,records:v,held:b,problems:d,nowMin:n}}function vr(e,n,t){let r=fr(e,n),a=r.fields.find(l=>l.path==="reserve.backupPct"),o=e.plan?.battery_soc??e.dump_to_grid?.battery_soc,i=o?T(n,o):null,s=Io(n,t,a&&a.known?a.value:null,i);return s?{...r,overrides:s.active.map(l=>l.override),helpers:s}:{...r,helpers:null}}var je=Object.freeze({PROPOSED:{kind:"PROPOSED",label:"Proposed",icon:"mdi:lightbulb-outline",meaning:"Proposed: shown for review, not armed and not applied."},ARMED:{kind:"ARMED",label:"Armed",icon:"mdi:shield-check-outline",meaning:"Armed: scheduled and waiting to start, not yet running."},EXECUTING:{kind:"EXECUTING",label:"Executing",icon:"mdi:progress-clock",meaning:"Executing: a session is running now and no read-back has confirmed this value yet."},APPLIED_VERIFIED:{kind:"APPLIED_VERIFIED",label:"Applied and verified",icon:"mdi:check-circle-outline",meaning:"Applied and verified: a read-back from the system equals this value."},MISMATCH:{kind:"MISMATCH",label:"Mismatch",icon:"mdi:alert-circle-outline",meaning:"Mismatch: what the system reports differs from the intended value."},UNKNOWN:{kind:"UNKNOWN",label:"Unknown",icon:"mdi:help-circle-outline",meaning:"Unknown: this cannot be read, so no value is shown."}}),$o="SHADOW / advice only. Nothing shown here is applied by this view: it displays what Home Assistant, the inverter and Intelligence report, and it writes nothing.",Lo="Quick overrides: none active. Shown as status only; starting one needs a plan helper that does not exist yet.",Wo="Quick overrides: none active.",Fo="Status only: nothing in this view starts, cancels or enforces an override. An override can only hold back ECCO's own export starts or raise the reserve ECCO's plan uses; it never writes the inverter's table, does not change the inverter's own reserve and never stops a running session.",Uo="This list only shows the records Home Assistant holds: nothing in it starts, cancels or enforces an override. Start and Cancel are under Quick overrides. An override only holds back ECCO's own export starts or raises the reserve ECCO's plan uses, and never stops a running session.";function qt(e,n){return"The battery is at "+Math.round(e)+" percent, below the "+Math.round(n)+" percent reserve. Nothing is charging. Use Charge Battery if you want it filled."}function Xt(e,n){return e.endMin!==null&&e.endText!==null&&n!==null&&e.endMin>n?"Held by Home Assistant until "+e.endText+" (ends in "+ee(e.endMin-n)+")":"Held by Home Assistant (a record cannot be read here)"}var Vo={HIGH:"High",MEDIUM:"Medium",LOW:"Low",INSUFFICIENT:"Insufficient evidence"},zt=e=>e.toFixed(1)+" kWh";function Yt(e){return je[e]}function _r(e){return`${K(e.startMin)} ${e.source==="Grid"?"charge from grid":"no grid charge"}, ${e.powerW} W, to ${e.targetSoc} %`}var Ho=e=>"time"in Z[e.path];function wr(e,n){return Ho(e)?K(n):e.unit?`${n} ${e.unit}`:String(n)}function Bo(e){if(!e.known)return{path:e.path,label:e.label,known:!1,text:"Unknown",reason:e.reason??"Not readable.",chip:je.UNKNOWN,remarks:[]};let n=[],t=r=>wr(e,r);return e.observed!==null&&e.observed!==e.value&&n.push(`The system reports ${t(e.observed)}, not ${t(e.value)}.`),e.proposal!==null&&n.push(`Intelligence suggests ${t(e.proposal)} (not adopted; nothing here changes it).`),e.state==="PROPOSED"&&e.observed===null&&n.push("No read-back is available for this value."),e.note&&n.push(e.note),{path:e.path,label:e.label,known:!0,text:wr(e,e.value),reason:"",chip:Yt(e.state),remarks:n}}function Go(e){let n=e.intended,t=e.observed;if(!t)return null;let r=[];return n.startMin!==t.startMin&&r.push(`start ${K(n.startMin)} intended, ${K(t.startMin)} on the inverter`),n.source!==t.source&&r.push(`charge source ${n.source} intended, ${t.source} on the inverter`),n.powerW!==t.powerW&&r.push(`power ${n.powerW} W intended, ${t.powerW} W on the inverter`),n.targetSoc!==t.targetSoc&&r.push(`target ${n.targetSoc} % intended, ${t.targetSoc} % on the inverter`),r.length?`Slot ${e.index} differs from the inverter: ${r.join("; ")}. It is not applied there, and this view does not apply it.`:null}var Ko={"native-fallback":"Native (unchanged)","derived:charge":"Derived from the charge plan","derived:export":"Derived from the export plan"},jo={OK:"Compiled",INFEASIBLE:"Does not fit six slots",CONFLICT:"Conflict with a manual change",REFUSED:"Not compiled"};function zo(e){let n=e.tou;if(!n.readable||!n.compile)return{readable:!1,headline:n.reason??"The six slots cannot be read.",statusText:null,reasons:[...n.notes],slots:[],mismatchCount:0};let t=n.compile,r=t.slotReports.map((s,l)=>{let c=t.slotReports[(l+1)%t.slotReports.length],d=s.state==="MISMATCH"?Go(s):null,p=s.state==="APPLIED_VERIFIED"?"APPLIED_VERIFIED":s.state==="MISMATCH"?"MISMATCH":"PROPOSED";return{index:s.index,rangeText:`${K(s.intended.startMin)} to ${K(c.intended.startMin)}`,spanMin:G(s.intended.startMin,c.intended.startMin)||1440,intendedText:_r(s.intended),inverterText:s.observed?_r(s.observed):null,originText:Ko[s.origin]??s.origin,chip:je[p],mismatch:d}}),a=r.filter(s=>s.mismatch!==null).length,o=[...new Set([...t.reasons,...n.notes])],i;return t.status==="OK"&&t.fallback?i="No armed charge or export changes the table: the six slots are as the inverter reports them.":t.status==="OK"?i=`If the armed plan were compiled, ${a} of the six slots would differ from what the inverter reports.`:t.status==="INFEASIBLE"?i="The plan does not fit the inverter's six slots. Nothing is truncated; the native table stays as it is.":t.status==="CONFLICT"?i="The inverter's table looks changed outside ECCO. Nothing is planned until that is reviewed.":i="The plan is not compiled; the native table stays as it is.",{readable:!0,headline:i,statusText:jo[t.status]??t.status,reasons:o,slots:r,mismatchCount:a}}var Yo={hold_battery:()=>"Intended: ECCO's own scheduled and guarded export starts are held; charging and the inverter table are untouched.",skip_tonight:()=>"Intended: ECCO's own export starts tonight are held; charging continues.",prepare_power_cut:e=>`Intended: the reserve ECCO's plan uses is ${e??"?"} % or more, and ECCO's own export starts are held. The inverter's own reserve is not changed.`};function qo(){let e=(t,r)=>t==="skipUntilMin"?K(r):t==="cutReservePct"?`${r} %`:ee(r),n={minExpiryMin:"Shortest allowed override",holdDefaultMin:"Hold battery default",holdCapMin:"Hold battery maximum",skipUntilMin:"Skip tonight ends at",skipCapMin:"Skip tonight maximum",cutDefaultMin:"Prepare for power cut default",cutCapMin:"Prepare for power cut maximum",cutReservePct:"Power-cut reserve"};return dr.map(t=>`${n[t.key]??t.key}: ${e(t.key,t.value)}. ${t.why}`)}function xr(e){let n=t=>ee(t);return`Limits set by you: ${J.hold_battery} default ${n(e.holdDefaultMin)}, up to ${n(e.holdCapMin)}; ${J.skip_tonight} until ${K(e.skipUntilMin)}, up to ${n(e.skipCapMin)}; ${J.prepare_power_cut} default ${n(e.cutDefaultMin)}, up to ${n(e.cutCapMin)}, reserve ${e.cutReservePct} %. Hard ceilings no setting can exceed: ${n(ue.hold_battery)}, ${n(ue.skip_tonight)}, ${n(ue.prepare_power_cut)}.`}function Xo(e){return e.held.length>0?" Home Assistant also holds, or cannot read the record of: "+e.held.map(n=>J[n.kind]).join(", ")+" (see below).":""}function Jo(e){let n=e.policy,t=!n.ok&&e.startPolicy.ok,r=e.active.map(o=>({kind:o.override.kind,label:o.label,untilText:`until ${o.expiresText}`,countdownText:`ends in ${ee(o.remainingMin)}`,effectText:Yo[o.override.kind](o.override.reservePct),belowReserve:o.override.kind==="prepare_power_cut"&&typeof o.override.reservePct=="number"&&e.socPct!==null&&e.socPct<o.override.reservePct?qt(e.socPct,o.override.reservePct):null,note:o.note})),a=e.revision.known?e.revision.value===0?"Plan revision: none recorded yet.":`Plan revision ${e.revision.value} (stored in the plan helper).`:`Plan revision: unknown (${e.revision.reason})`;return{policyOk:n.ok||t,policyLine:n.ok?xr(n.config):e.startPolicy.ok?xr(e.startPolicy.config)+" The power-cut reserve is not above the reserve now, so Prepare for power cut is not offered.":"The override limits are not usable, so no override can be started. Nothing falls back to proposed values.",reasons:n.ok||t?[]:[...n.reasons],warnings:n.ok?[...n.warnings]:[],missing:[...e.missing],proposed:n.ok||t?[]:qo(),revisionText:a,rows:r,held:e.held.map(o=>({kind:o.kind,label:o.label,text:Xt(o,e.nowMin),note:o.note})),problems:[...e.problems],note:Fo,recordsNote:Uo}}function Sr(e){let n=e.helpers??null,t=e.tomorrow,r=(o,i,s,l)=>s.known?{key:o,label:i,known:!0,text:l(s.value),reason:"",note:s.simulated?"simulated, not measured":"",chip:Yt(s.state)}:{key:o,label:i,known:!1,text:"Unknown",reason:s.reason,note:"",chip:je.UNKNOWN},a=[r("import","Expected import",t.importKwh,zt),r("export","Expected export",t.exportKwh,zt),r("solar","Expected solar",t.solarKwh,zt),r("finish","Charge finishes",t.chargeFinishMin,o=>K(o)),r("reserve","Reserve",t.reservePct,o=>`${o} %`)];return a.push(t.confidence.known?{key:"confidence",label:"Confidence",known:!0,text:Vo[t.confidence.level]??t.confidence.level,reason:"",note:"",chip:Yt(t.confidence.state)}:{key:"confidence",label:"Confidence",known:!1,text:"Unknown",reason:"Intelligence did not state how sure it is.",note:"",chip:je.UNKNOWN}),{statusLine:$o,adviceNote:e.adviceNote,figures:a,why:t.why.map(o=>({origin:o.origin,text:o.text})),settings:e.fields.map(Bo),tou:zo(e),overridesLine:n?(e.overrides.length===0?Wo:`Quick overrides active: ${e.overrides.map(o=>J[o.kind]).join(", ")} (status only).`)+Xo(n):e.overrides.length===0?Lo:`Quick overrides active: ${e.overrides.map(o=>o.kind).join(", ")} (status only).`,overrideBlock:n?Jo(n):null}}var yr={import:"Import",export:"Export",solar:"Solar",reserve:"Your reserve"};function Er(e){let n=e.figures.filter(s=>s.known&&yr[s.key]!==void 0).map(s=>yr[s.key]+" "+s.text),t=n.length>0?n.join(" \xB7 "):e.adviceNote??"No figures yet.",r=e.overrideBlock,a=e.tou.headline,o=null,i=!1;if(r){let s=[r.policyOk?"Limits in force":"Limits not usable"];r.problems.length>0&&s.push(r.problems.length+(r.problems.length===1?" record problem":" record problems")),r.missing.length>0&&s.push(r.missing.length+" helper"+(r.missing.length===1?"":"s")+" not found"),s.push(r.revisionText.replace(/ \(stored in the plan helper\)\.$/,".").replace(/\.$/,"")),o=s.join(" \xB7 "),i=!r.policyOk||r.problems.length>0||r.missing.length>0}return{tomorrow:t,tou:a,limits:o,limitsAttention:i}}var B={last_result:"input_text.ecco_plan_last_result",start_script:"script.ecco_plan_override_start",cancel_script:"script.ecco_plan_override_cancel"};function Jt(e,n,t){let r={kind:e};return n.untilLocal===!0?r.until_local=!0:typeof n.expiryMin=="number"&&(r.expiry_min=n.expiryMin),typeof t=="number"&&(r.expected_revision=t),{domain:"script",service:"turn_on",data:{entity_id:B.start_script,variables:r}}}function kr(e,n){let t={kind:e};return typeof n=="number"&&(t.expected_revision=n),{domain:"script",service:"turn_on",data:{entity_id:B.cancel_script,variables:t}}}function Rr(e){return/^script\.[a-z0-9_]+$/.test(e)?{domain:"script",service:"turn_on",data:{entity_id:e}}:null}function Mr(e,n){if(typeof e!="object"||e===null)return!1;let t=e;if(t.domain!=="script"||t.service!=="turn_on"||typeof t.data!="object"||t.data===null)return!1;let r=t.data;if(Object.keys(t.data).some(i=>i!=="entity_id"&&i!=="variables"))return!1;let a=r.entity_id,o=typeof n=="string"&&n!==""&&a===n;return a!==B.start_script&&a!==B.cancel_script&&!o?!1:r.variables===void 0?!0:typeof r.variables!="object"||r.variables===null||o?!1:Object.keys(r.variables).every(i=>i==="kind"||i==="expiry_min"||i==="until_local"||i==="expected_revision")}var Qo=["NOT_ACTIVE","REVISION_CONFLICT","REVISION_UNREADABLE","UNKNOWN_KIND"],Zo=" Home Assistant keeps the hold, and any raised reserve, until a cancel is confirmed.";function Tr(e,n,t){let r=n.data.variables??{},a=de.find(o=>o===r.kind);a!==void 0&&(n.data.entity_id===B.cancel_script?e[a]={revision:typeof r.expected_revision=="number"?r.expected_revision:null,answer:t}:n.data.entity_id===B.start_script&&delete e[a])}function ei(e,n,t,r,a,o){if(!t)return null;let i=t.revision;if(i!==null&&r!==null&&r>i+1)return null;let s=i!==null&&r!==null&&r>i,l=a!==t.answer,c=a==="CANCELLED "+e+".",d=a!==null&&Qo.some(y=>a.startsWith("REFUSED "+y+" "));if(l&&!c&&!d)return null;if(!s&&!l)return{outcome:"pending",text:"Cancel sent for "+n+". Waiting for Home Assistant to answer: the plan revision and both records are read back before it is called cancelled."};if(o===void 0)return{outcome:"pending",text:"Cancel sent for "+n+". The records cannot be read back because the current time is not known."};let p=o.read==="cleared",v=o.epochMissing?"the date-and-time record reads as ended (the absolute record is not installed)":"both records read as ended";if(p&&s)return{outcome:"confirmed",text:"Cancel confirmed for "+n+": "+v+(r!==null?" (plan revision "+r+")":"")+"."};if(p&&d)return{outcome:"confirmed",text:"Nothing to cancel for "+n+": "+(o.epochMissing?"the date-and-time record already reads as ended (the absolute record is not installed)":"both records already read as ended")+"."};if(p)return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+v+", but the plan revision did not move as a cancel moves it (or cannot be read), so the answer is not taken on trust."};let b=o.read==="active"?"a record still holds it until "+(o.endText??"an unknown time"):"a record cannot be read here",h=d&&!s?"Home Assistant did not carry it out. Its answer was: "+a+" "+b.charAt(0).toUpperCase()+b.slice(1):b;return{outcome:"not_confirmed",text:"Cancel NOT confirmed for "+n+": "+h+"."+Zo}}var ze={effective_reserve:"sensor.ecco_plan_effective_reserve",export_hold:"sensor.ecco_plan_export_hold"};function ti(e,n){let t=p=>e[p]!==void 0,r=t(B.start_script),a=t(B.cancel_script),o=t(H.confirmed),i=t(ze.effective_reserve),s=t(ze.export_hold),l=typeof n=="string"&&n!==""?n:null,c=l===null?"not_configured":t(l)?"installed":"missing",d=[];return r||d.push(B.start_script),a||d.push(B.cancel_script),o||d.push(H.confirmed),i||d.push(ze.effective_reserve),s||d.push(ze.export_hold),c==="missing"&&l!==null&&d.push(l),{startScript:r,cancelScript:a,confirmationSwitch:o,effectiveReserve:i,exportHold:s,guardedDump:c,missing:d}}var ni="Overrides ready.",ri="Overrides only partly ready.",ai="Turn on the confirmation switch: override limits reviewed and confirmed.";function oi(e,n,t,r){if(!e.startScript&&!e.cancelScript)return{kind:"not_installed",text:"Overrides are not installed: the guarded scripts ("+B.start_script+", "+B.cancel_script+") were not found."};if(!e.startScript||!e.cancelScript)return{kind:"partial",text:"Only part of the override package is installed: "+(e.startScript?B.cancel_script:B.start_script)+" was not found, so overrides cannot be started or cancelled here."};if(n===!1)return{kind:"needs_confirmation",text:ai};if(n===null)return{kind:"confirmation_unreadable",text:"The confirmation switch (override limits reviewed and confirmed) cannot be read, so no override can be started."};if(!t.ok)return{kind:"limits_unusable",text:"The override limits are not usable: "+(t.reasons&&t.reasons[0]||"see the limits below.")};if(r!==null)return{kind:"revision_unreadable",text:r.replace(/\.$/,"")+", so no override can be started."};let a=[];return e.effectiveReserve||a.push("the effective-reserve sensor"),e.exportHold||a.push("the export-hold sensor"),e.guardedDump==="missing"&&a.push("the guarded Dump to Grid start script"),a.length?{kind:"ready_with_gaps",text:ri+" Not found: "+a.join(", ")+"."}:{kind:"ready",text:ni}}function Qt(e){let n=ze.effective_reserve;if(e[n]===void 0)return{known:!1,value:null,reason:"the effective-reserve sensor was not found"};if(I(e,n)===null)return{known:!1,value:null,reason:"the effective-reserve sensor cannot be read"};let t=T(e,n);return t===null||t<Re||t>Me?{known:!1,value:null,reason:"the effective-reserve sensor does not read a percentage from "+Re+" to "+Me}:{known:!0,value:t,reason:""}}function ii(e,n,t,r,a=null){let o=e!==null&&t!==null?t>Math.ceil(e):null,i=a!==null?"Your reserve":"Reserve now";return{nowPct:e,nowReason:n,targetPct:t,targetReason:r,planPct:a!==null&&a.known?a.value:null,planReason:a!==null&&!a.known?a.reason:"",nowText:e!==null?i+" "+e+" %":i+" unknown ("+n+")",targetText:t!==null?"Power cut target "+t+" %":"Power cut target unknown ("+r+")",planText:a===null?null:a.known?"Plan reserve now "+a.value+" %":"Plan reserve now unknown ("+a.reason+")",canRaise:o}}function Pr(e){let n=e.snap.helpers;if(!n)return null;let t=Math.floor(e.nowMs/6e4),r=n.revision.known?n.revision.value:null,a=[B.start_script,B.cancel_script].filter(_=>e.states[_]===void 0),o=e.snap.fields.find(_=>_.path==="reserve.backupPct"),i=o&&o.known?o.value:null,s=n.startPolicy.ok?n.startPolicy.config:null,l=ti(e.states,e.guardedStart),c=oi(l,n.confirmed,n.startPolicy.ok?{ok:!0}:{ok:!1,reasons:n.startPolicy.reasons},n.revision.known?null:n.revision.reason),d=e.snap.currentReserve,p=Qt(e.states),v=n.active.length>0||n.held.length>0||p.known&&(i===null||p.value!==i),b=ii(i,d?d.reason:"The backup reserve cannot be read.",s?s.cutReservePct:null,"the override limits are not usable",v?p:null),h=I(e.states,B.last_result);return{kinds:de.map(_=>{let R=n.active.find(w=>w.override.kind===_)??null,x=[],C=null;if(!s)C=n.startPolicy.ok?null:n.startPolicy.reasons[0]??"The override limits are not usable.";else{let w=lr(_,s,e.clock),A=w.length?w[0]:null,O=cr(_,t,A?A.expiryMin:null,n.startPolicy,{clock:e.clock,currentReservePct:i});if(!O.ok&&(O.code==="RESERVE_UNKNOWN"||O.code==="RESERVE_BELOW_CURRENT"))C=O.error;else if(_==="prepare_power_cut"&&b.canRaise===!1){let P=b.nowPct,z=Math.ceil(P);C="The power cut target ("+b.targetPct+" %) is not above the reserve now ("+P+" %"+(z===P?"":", which the plan uses as "+z+" %")+"), so it cannot raise the reserve."}else w.length===0?C="No length fits the owner's limits.":x=w.map(P=>({id:P.id,label:P.label,isDefault:P.isDefault,call:P.untilMin!==null?Jt(_,{untilLocal:!0},r):Jt(_,{expiryMin:P.expiryMin},r)}))}let k=n.held.find(w=>w.kind===_)??null,D=R||null,f=_==="prepare_power_cut"&&D&&typeof D.override.reservePct=="number"&&n.socPct!==null&&n.socPct<D.override.reservePct?qt(n.socPct,D.override.reservePct):null;return{kind:_,label:J[_],active:R!==null,activeText:R?"Active until "+R.expiresText+" (ends in "+ee(R.remainingMin)+")":k?Xt(k,t):null,held:k!==null,note:(R?R.note:k?k.note:"")||null,readback:ei(_,J[_],e.cancels?.[_],r,h,n.records.find(w=>w.kind===_)),choices:x,blockedReason:C,cancel:R||k?kr(_,r):null,belowReserve:f,reserve:_==="prepare_power_cut"?b:null}}),install:l,readiness:c,lastResult:h,missingScripts:a}}var pe={script:"script.ecco_reserve_set",result_text:"input_text.ecco_reserve_set_result",fields:["value","confirm"],refusal_codes:["NOT_A_NUMBER","OUT_OF_RANGE","NOT_WHOLE","HELPER_UNREADABLE","DEFAULTS_PENDING","RESERVE_UNREADABLE","CONFIRM_NEEDED"],failure_codes:["WRITE_NOT_CONFIRMED"],result_prefixes:["OK","REFUSED","FAILED","WRITING"],min:0,max:80},lt=pe.script,ct=pe.min,dt=pe.max;function Ar(e){return typeof e=="number"&&Number.isFinite(e)&&Number.isInteger(e)&&e>=ct&&e<=dt}function Zt(e,n){return!Ar(e)||typeof n!="boolean"?null:{domain:"script",service:"turn_on",data:{entity_id:lt,variables:{value:e,confirm:n}}}}function Cr(e){if(typeof e!="object"||e===null)return!1;let n=e;if(n.domain!=="script"||n.service!=="turn_on"||typeof n.data!="object"||n.data===null||Array.isArray(n.data))return!1;let t=n.data;if(Object.keys(n.data).some(o=>o!=="entity_id"&&o!=="variables")||t.entity_id!==lt||typeof t.variables!="object"||t.variables===null||Array.isArray(t.variables))return!1;let r=t.variables,a=Object.keys(t.variables);return a.length!==2||!a.includes("value")||!a.includes("confirm")?!1:Ar(r.value)&&typeof r.confirm=="boolean"}var Te={owner_reserve:"input_number.ecco_minimum_reserve_soc",first_run_flag:"input_boolean.ecco_defaults_initialized",floor_status:"sensor.ecco_reserve_floor_status",floor_below:"binary_sensor.ecco_reserve_floor_registers_below_reserve"},en=pe.result_text,si=3e4,li=["MATCH","BELOW","ABOVE","PENDING","UNREADABLE"],Dr="A register reading is not proof of how the battery behaves.";function Nr(e){return typeof e=="number"&&Number.isFinite(e)&&Number.isInteger(e)&&e>=0&&e<=100?e:null}function Or(e,n){if(typeof e!="string")return null;let t=e.replace(/\s+/g," ").trim();return t===""?null:t.slice(0,n)}function ci(e){let n=Te.floor_status,t=Te.floor_below,r=y=>({available:!1,status:"UNAVAILABLE",floorPct:null,planPct:null,headline:y,reason:null,flagState:"unavailable",flagText:"The warning sensor was not read.",problem:y});if(e[n]===void 0)return r("The floor read-back was not found, so nothing can be said about the inverter's floor registers.");let a=I(e,n);if(a===null)return r("The floor read-back cannot be read (it is unavailable or unknown), so nothing can be said about the inverter's floor registers.");if(!li.includes(a))return r("The floor read-back reads a state this card does not know ("+a.slice(0,24)+"), so it is not used.");let o=a,i=e[n]?.attributes??{},s=Nr(i.floor_percent),l=Nr(i.effective_reserve_percent),c=Or(i.reason,200),d;o==="MATCH"?d=(s!==null&&l!==null?"The inverter's floor registers read "+s+" %, the same as the reserve ECCO's plan uses ("+l+" %). ":"The inverter's floor registers read the same as the reserve ECCO's plan uses. ")+Dr:o==="BELOW"?d=(s!==null&&l!==null?"The inverter's floor registers read "+s+" %, below the reserve ECCO's plan uses ("+l+" %). ":"The inverter's floor registers read below the reserve ECCO's plan uses. ")+"For now your reserve is a setting inside ECCO: it shapes ECCO's own plan and export starts, and the inverter has not been set to it.":o==="ABOVE"?d=(s!==null&&l!==null?"The inverter's floor registers read "+s+" %, above the reserve ECCO's plan uses ("+l+" %). ":"The inverter's floor registers read above the reserve ECCO's plan uses. ")+Dr:o==="PENDING"?d="Waiting: the registers cannot be compared with the reserve right now (a lease, a restore, another write, an edit or a fresh configuration read is pending). Nothing is wrong.":d="The inverter's floor registers cannot be read, so nothing can be said about them.";let p=e[t]===void 0?null:I(e,t);if(p!=="on"&&p!=="off")return{available:!1,status:o,floorPct:s,planPct:l,headline:d,reason:c,flagState:"unavailable",flagText:"The warning sensor cannot be read.",problem:e[t]===void 0?"The floor read-back warning sensor was not found.":"The floor read-back warning sensor cannot be read."};let v=p,b=o==="BELOW"||o==="UNREADABLE",h=v==="on"?"Warning on: the registers read below the reserve, or cannot be read.":"Warning off. That is only what the registers say; it does not tell what the battery will do.";return v==="on"!==b?{available:!1,status:o,floorPct:s,planPct:l,headline:d,reason:c,flagState:v,flagText:h,problem:"The two floor read-back sensors disagree ("+o+", warning "+v+")."}:{available:!0,status:o,floorPct:s,planPct:l,headline:d,reason:c,flagState:v,flagText:h,problem:null}}var di={NOT_A_NUMBER:"Refused: the value was not one number. Nothing was written.",OUT_OF_RANGE:"Refused: the value is outside the allowed range. Nothing was written.",NOT_WHOLE:"Refused: the value must be a whole percent. Nothing was written.",HELPER_UNREADABLE:"Refused: your reserve (or its range) cannot be read, so a change cannot be judged. Nothing was written.",DEFAULTS_PENDING:"Refused: the first-run defaults are still pending, so a value written now would not last (the first-run seed would put its starting value over it at the next start). Nothing was written.",RESERVE_UNREADABLE:"Refused: the reserve ECCO's plan uses cannot be read, so a lowering cannot be judged. Nothing was written.",CONFIRM_NEEDED:"Not changed: Home Assistant asks you to confirm this change first. Nothing was written."},ui={WRITE_NOT_CONFIRMED:"Not confirmed: your reserve did not read back as requested after the write. Check it above. Nothing was retried."},pi="Home Assistant reports the request went through.",mi="Home Assistant reports that your reserve already was that value. Nothing was written.",hi="Not finished: Home Assistant has not written its final answer. If this stays, the run did not finish and your reserve may or may not have changed.",fi="No answer yet.",Ye="An answer this card does not know. It is shown as it is.";function gi(e){let n=en;if(e[n]===void 0)return{kind:"unavailable",code:null,text:null,lead:"The script's result text was not found, so its answers cannot be shown.",noChange:!1};let t=e[n]?.state;if(typeof t!="string"||t==="unavailable")return{kind:"unavailable",code:null,text:null,lead:"The script's result text cannot be read, so its answers cannot be shown.",noChange:!1};let r=Or(t==="unknown"?"":t,255);if(r===null)return{kind:"none",code:null,text:null,lead:fi,noChange:!1};let a=pe.result_prefixes,o=/^[A-Z]+/.exec(r)?.[0]??"";if(!a.includes(o))return{kind:"unknown",code:null,text:r,lead:Ye,noChange:!1};if(o==="OK"){let l=/NO CHANGE/.test(r);return{kind:"ok",code:null,text:r,lead:l?mi:pi,noChange:l}}if(o==="WRITING")return{kind:"writing",code:null,text:r,lead:hi,noChange:!1};let i=/^[A-Z]+ ([A-Z_]+)\b/.exec(r)?.[1]??"";return o==="REFUSED"?pe.refusal_codes.includes(i)?{kind:"refused",code:i,text:r,lead:di[i]??Ye,noChange:!1}:{kind:"unknown",code:null,text:r,lead:Ye,noChange:!1}:pe.failure_codes.includes(i)?{kind:"failed",code:i,text:r,lead:ui[i]??Ye,noChange:!1}:{kind:"unknown",code:null,text:r,lead:Ye,noChange:!1}}var bi=/^[+-]?\d+(?:\.\d+)?$/;function vi(e,n,t){let r=e.trim();if(r==="")return{ok:!1,code:"EMPTY",text:"Type a whole percent from "+n+" to "+t+"."};if(!bi.test(r))return{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+n+" to "+t+"."};let a=Number(r);return Number.isFinite(a)?Number.isInteger(a)?a<n||a>t?{ok:!1,code:"OUT_OF_RANGE",text:"Your reserve must be from "+n+" to "+t+" percent."}:{ok:!0,value:a}:{ok:!1,code:"NOT_WHOLE",text:"Your reserve must be a whole percent."}:{ok:!1,code:"NOT_A_NUMBER",text:"That is not a number. Type a whole percent from "+n+" to "+t+"."}}function Ir(){return{draft:null,confirming:null,sent:null}}var _i="Changing your reserve changes what ECCO's plan uses. It does not change the inverter.",$r=_i;function _e(e){return e===null?"unknown":e+" %"}function wi(e,n){let t=e[n]?.attributes??{},r=typeof t.min=="number"?t.min:null,a=typeof t.max=="number"?t.max:null;if(r===null||a===null||!Number.isFinite(r)||!Number.isFinite(a))return null;let o=Math.max(ct,Math.ceil(r)),i=Math.min(dt,Math.floor(a));return o<=i?{lo:o,hi:i}:null}function xi(e,n,t){let r=n.known&&n.value!==null&&n.value>e?" A power-cut reserve is running, so the plan keeps using "+n.value+" % until it ends.":"";return t<e?"Lowering your reserve from "+e+" % to "+t+" % lets ECCO's own export starts, and what the TOU editor accepts, go down to "+t+" %. It does not change the inverter."+r:n.known&&n.value!==null&&t<n.value?"Your reserve "+e+" % to "+t+" % stays below the reserve ECCO's plan uses now ("+(n.value??"?")+" %), because a power-cut reserve is running. The plan keeps using "+(n.value??"?")+" % until it ends.":"Home Assistant asked for a confirmation before setting your reserve to "+t+" %. Nothing is written until you confirm. It does not change the inverter."}function yi(e){return(e.status==="MATCH"||e.status==="BELOW"||e.status==="ABOVE")&&e.floorPct!==null?e.floorPct+" %":e.status==="PENDING"?"waiting":e.status==="UNREADABLE"?"cannot be read":"unknown"}function Lr(e){let{states:n,ownerEntity:t,ui:r}=e,a=jt(n,t),o=Qt(n),i=ci(n),s=gi(n),l=n[en]===void 0?null:n[en]?.state??null,c=t===Te.owner_reserve?wi(n,Te.owner_reserve):null,d=c?c.lo:ct,p=c?c.hi:dt,v="none",b=null,h=r.sent;if(h!==null&&(l===h.answerBefore?v=e.nowMs-h.atMs>si?"no_answer":"waiting":v="answered"),h!==null&&v==="answered"){let z=a.known?a.value:null;s.kind==="ok"?b=z===h.value?{outcome:"confirmed",text:"Confirmed: your reserve reads "+h.value+" %."}:{outcome:"not_confirmed",text:"NOT confirmed: Home Assistant reported OK, but your reserve reads "+_e(z)+" now, not "+h.value+" %."}:s.kind==="refused"?b={outcome:"refused",text:"Your reserve reads "+_e(z)+"."}:s.kind==="failed"?b={outcome:"not_confirmed",text:"Your reserve reads "+_e(z)+" now. Check it in Home Assistant's settings."}:s.kind==="writing"?b={outcome:"pending",text:"Your reserve reads "+_e(z)+" now; the request has not finished."}:b={outcome:"unknown",text:"Your reserve reads "+_e(z)+"."}}let y={phase:v,answerRaw:l,readback:b,sentText:h===null?null:"Sent: set your reserve to "+h.value+" %"+(h.confirm?" (confirmed).":".")},_=null;e.scriptPresent?t!==Te.owner_reserve?_=t===void 0||t===""?"No reserve entity is configured (plan.reserve), so your reserve cannot be changed here.":"This card's reserve entity (plan.reserve) is not the helper the guarded reserve script writes, so your reserve cannot be changed here.":!a.known||a.value===null?_="Your reserve cannot be read ("+a.reason.replace(/\.$/,"")+"), so it cannot be changed here.":c===null?_="The allowed range of your reserve cannot be read, so it cannot be changed here.":I(n,Te.first_run_flag)!=="on"?_="The first-run defaults are still pending (the first-run flag does not read on), so a value written now would not last and the guarded reserve script would refuse it. Nothing is sent.":s.kind==="unavailable"?_="Your reserve cannot be changed here. "+s.lead:i.available?v==="waiting"&&(_="Waiting for Home Assistant to answer the last request."):_=(i.problem??"The floor read-back is not available.").replace(/\.$/,"")+", so the control is off until it is.":_="The guarded reserve script was not found, so your reserve cannot be changed here.";let R=_===null,x=a.known&&a.value!==null?a.value:null,C=r.draft!==null?r.draft:x===null?"":String(x),k=vi(C,d,p),D=null,f=null,w="none",A=null,O=null;if(!k.ok)D=r.draft===null?null:k.text;else if(x!==null){f=k.value;let z=h!==null&&v==="answered"&&!h.confirm&&h.value===f&&s.kind==="refused"&&s.code==="CONFIRM_NEEDED";f===x?(w="no_change",D=r.draft===null?null:"This is already your reserve."):!o.known&&f<x?(w="blocked",D="The reserve ECCO's plan uses cannot be read ("+o.reason+"), so a lowering cannot be judged and is not offered."):z||o.known&&o.value!==null&&(f<x||f<o.value)?(w="lower_confirm",A="Lower to "+f+" %",r.confirming!==null&&r.confirming.value===f&&(O={value:f,text:xi(x,o,f),confirmText:"Confirm: set "+f+" %",keepText:"Keep "+x+" %"})):(w="set",A="Set to "+f+" %")}let P={enabled:R,disabledWhy:_,lo:d,hi:p,fieldText:C,value:f,problem:D,action:w,setText:A,confirm:O};return{ownerText:_e(x),ownerKnown:x!==null,planText:_e(o.known?o.value:null),planKnown:o.known,floorText:yi(i),readback:i,result:s,request:y,edit:P}}function Wr(e,n){return{draft:n,confirming:null,sent:e.sent}}function Fr(e,n,t){let r=n.edit;if(!r.enabled||r.value===null||n.request.phase==="waiting")return{ui:e,call:null};if(r.action==="lower_confirm")return{ui:{draft:e.draft,confirming:{value:r.value},sent:e.sent},call:null};if(r.action!=="set")return{ui:e,call:null};let a=Zt(r.value,!1);return a===null?{ui:e,call:null}:{ui:{draft:e.draft,confirming:null,sent:{value:r.value,confirm:!1,answerBefore:n.request.answerRaw,atMs:t}},call:a}}function Ur(e,n,t){let r=n.edit;if(!r.enabled||r.value===null||r.action!=="lower_confirm"||n.request.phase==="waiting")return{ui:e,call:null};let a=e.confirming!==null&&e.confirming.value===r.value;if(!a)return{ui:e,call:null};let o=Zt(r.value,a);return o===null?{ui:e,call:null}:{ui:{draft:e.draft,confirming:null,sent:{value:r.value,confirm:a,answerBefore:n.request.answerRaw,atMs:t}},call:o}}function Vr(e){return{draft:null,confirming:null,sent:e.sent}}var Hr={MATCH:{label:"Registers match",icon:"mdi:equal"},BELOW:{label:"Registers below",icon:"mdi:arrow-down-bold-outline"},ABOVE:{label:"Registers above",icon:"mdi:arrow-up-bold-outline"},PENDING:{label:"Waiting",icon:"mdi:progress-clock"},UNREADABLE:{label:"Cannot be read",icon:"mdi:help-circle-outline"},UNAVAILABLE:{label:"Not available",icon:"mdi:help-circle-outline"}},Kl=Object.values(Hr).map(e=>e.label);function Si(e,n){let t=e.edit,r=e.readback,a=e.request,o=e.result,i=Hr[r.status]??{label:"Not available",icon:"mdi:help-circle-outline"};return u`
      <div class="plan-block reserve-panel" data-block="reserve">
        <h3 class="plan-heading">Your reserve</h3>
        <p class="plan-reason reserve-effect" data-reserve-effect>${$r}</p>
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
        ${r.reason?u`<details class="plan-why"><summary>Why?</summary><p class="plan-reason" data-readback-reason>${r.reason}</p></details>`:m}
        <div class="reserve-edit" data-reserve-edit=${t.enabled?"on":"off"}>
          <div class="reserve-field">
            <span class="plan-note">Set your reserve (whole percent, ${t.lo} to ${t.hi})</span>
            <span class="reserve-row">
              <input class="reserve-input" type="number" inputmode="numeric" min=${t.lo} max=${t.hi} step="1" .value=${t.fieldText} ?disabled=${!t.enabled}
                aria-label=${"Your reserve in percent, "+t.lo+" to "+t.hi} data-reserve-input @input=${s=>n.type(s.target.value)} />
              <button type="button" class="plan-control-btn reserve-btn" data-reserve-set ?disabled=${!t.enabled||t.setText===null} @click=${()=>n.set()}>${t.setText??"Set"}</button>
            </span>
          </div>
          ${t.disabledWhy?u`<p class="plan-reason" data-reserve-disabled role="note">${t.disabledWhy}</p>`:m}
          ${t.enabled&&t.problem?u`<p class="plan-reason" data-reserve-problem role="note">${t.problem}</p>`:m}
          ${t.enabled&&t.confirm?u`<div class="reserve-confirm" data-reserve-confirm role="alert">
                <p class="plan-reason reserve-confirm-text" data-reserve-confirm-text>${t.confirm.text}</p>
                <div class="plan-control-buttons">
                  <button type="button" class="plan-control-btn is-default reserve-btn" data-reserve-confirm-yes @click=${()=>n.confirm()}>${t.confirm.confirmText}</button>
                  <button type="button" class="plan-control-btn reserve-btn" data-reserve-confirm-keep @click=${()=>n.keep()}>${t.confirm.keepText}</button>
                </div>
              </div>`:m}
        </div>
        ${a.sentText&&a.phase==="waiting"?u`<p class="plan-reason" data-reserve-request="waiting" role="status">${a.sentText} Waiting for Home Assistant's answer.</p>`:m}
        ${a.sentText&&a.phase==="no_answer"?u`<p class="plan-reason reserve-warn" data-reserve-request="no_answer" role="status">${a.sentText} No answer after 30 seconds. Your reserve may or may not have changed: check the value above.</p>`:m}
        ${a.sentText&&a.phase==="answered"&&a.readback?u`<p class="plan-reason reserve-answer" data-reserve-request="answered" data-readback-outcome=${a.readback.outcome} role="status">${a.sentText} ${o.lead} ${a.readback.text}</p>`:m}
        ${o.text?u`<p class="plan-reason plan-result" data-reserve-result role="status">Last answer: ${o.text}</p>`:o.kind==="unavailable"?m:u`<p class="plan-reason" data-reserve-result-none>${o.lead}</p>`}
      </div>
    `}function Br(){return{ui:Ir()}}function Gr(e,n,t){return({config:r,states:a,nowMs:o})=>{if(r?.plan?.reserve_panel!==!0)return m;let i=t.ui,s=Lr({states:a,ownerEntity:r.plan.reserve,scriptPresent:a[lt]!==void 0,ui:i,nowMs:o}),l=c=>{t.ui=c.ui,c.call&&e(c.call),n()};return Si(s,{type:c=>{t.ui===i&&(t.ui=Wr(t.ui,c),n())},set:()=>{t.ui===i&&l(Fr(i,s,o))},confirm:()=>{t.ui===i&&l(Ur(i,s,o))},keep:()=>{t.ui===i&&(t.ui=Vr(t.ui),n())}})}}var Kr=ne`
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
`;function tn(e){return u`<span class="plan-chip chip-${e.kind.toLowerCase()}" title=${e.meaning}><ha-icon icon=${e.icon} aria-hidden="true"></ha-icon><span class="plan-chip-text">${e.label}</span></span>`}function zr(e){return u`
    <div class="plan-figure ${e.known?"":"is-unknown"}" data-figure=${e.key}>
      <dt>${e.label}</dt>
      <dd>
        <span class="plan-figure-value">${e.text}</span>
        ${e.note?u`<span class="plan-note">${e.note}</span>`:m}
        ${tn(e.chip)}
        ${e.known?m:u`<span class="plan-reason">${e.reason}</span>`}
      </dd>
    </div>
  `}function Yr(e){return u`
    <li class="plan-setting ${e.known?"":"is-unknown"}" data-setting=${e.path}>
      <span class="plan-setting-label">${e.label}</span>
      <span class="plan-setting-value">${e.text}</span>
      ${tn(e.chip)}
      ${e.known?e.remarks.map(n=>u`<span class="plan-reason">${n}</span>`):u`<span class="plan-reason">${e.reason}</span>`}
    </li>
  `}function Ei(e){return u`
    <li class="plan-setting" data-override=${e.kind}>
      <span class="plan-setting-label">${e.label}</span>
      <span class="plan-setting-value">${e.untilText}</span>
      <span class="plan-note">${e.countdownText}</span>
      <span class="plan-reason">${e.effectText}</span>
      ${e.note?u`<span class="plan-reason" data-override-note>${e.note}</span>`:m}
      ${e.belowReserve?u`<span class="plan-reason plan-below-reserve" data-below-reserve role="note">${e.belowReserve}</span>`:m}
    </li>
  `}function ki(e){return u`
    <li class="plan-setting" data-override-held=${e.kind}>
      <span class="plan-setting-label">${e.label}</span>
      <span class="plan-setting-value">${e.text}</span>
      <span class="plan-reason">${e.note}</span>
    </li>
  `}function qr(e,n=!1){return u`
    <div class="plan-override-block" data-block="overrides">
      ${e.rows.length?u`<ul class="plan-settings">${e.rows.map(Ei)}</ul>`:m}${e.held.length?u`<ul class="plan-settings" data-override-held-list>${e.held.map(ki)}</ul>`:m}${n&&(e.rows.length||e.held.length)?u`<p class="plan-reason" data-records-note>${e.recordsNote}</p>`:m}
      <p class="plan-reason" data-override-policy=${e.policyOk?"ok":"unusable"}>${e.policyLine}</p>
      ${e.reasons.length?u`<ul class="plan-reasons">${e.reasons.map(t=>u`<li>${t}</li>`)}</ul>`:m}
      ${e.warnings.length?u`<ul class="plan-reasons">${e.warnings.map(t=>u`<li>${t}</li>`)}</ul>`:m}
      ${e.problems.length?u`<ul class="plan-reasons" data-override-problems>${e.problems.map(t=>u`<li>${t}</li>`)}</ul>`:m}
      ${e.missing.length?u`<p class="plan-reason">Plan helper entities not found: ${e.missing.join(", ")}.</p>`:m}
      ${e.proposed.length?u`
            <details class="plan-why">
              <summary>Proposed values (not in use)</summary>
              <ul>${e.proposed.map(t=>u`<li>${t}</li>`)}</ul>
            </details>
          `:m}
      <p class="plan-reason">${e.revisionText}</p>${n?m:u`
      <p class="plan-reason">${e.note}</p>`}
    </div>
  `}function Xr(e){return u`
    <li class="plan-slot ${e.mismatch?"is-mismatch":""}" data-slot=${e.index}>
      <div class="plan-slot-head">
        <span class="plan-slot-name">Slot ${e.index}</span>
        <span class="plan-slot-range">${e.rangeText}</span>
        ${tn(e.chip)}
      </div>
      <div class="plan-slot-line"><span class="plan-slot-key">Intended</span> ${e.intendedText} <span class="plan-note">${e.originText}</span></div>
      <div class="plan-slot-line"><span class="plan-slot-key">Inverter</span> ${e.inverterText??"not read"}</div>
      ${e.mismatch?u`<p class="plan-mismatch" role="note"><ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon><span>${e.mismatch}</span></p>`:m}
    </li>
  `}function Ri(e,n,t){let r=e.tou;return u`
      <h2 class="plan-title">Plan <span class="plan-badge"><ha-icon icon="mdi:shield-check-outline" aria-hidden="true"></ha-icon>Guarded controls</span></h2>
      <p class="plan-statusline" role="status"><ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon><span>${e.statusLine}</span></p>

      <div class="plan-block" data-block="tomorrow">
        <details class="plan-why plan-fold" data-fold="tomorrow">
          <summary><h3 class="plan-heading">Tomorrow's Plan</h3><span class="plan-fold-line" data-summary="tomorrow">${t.tomorrow}</span></summary>
          ${e.adviceNote?u`<p class="plan-reason plan-advice-note">${e.adviceNote}</p>`:m}
          <dl class="plan-figures">${e.figures.map(a=>zr(a.key==="reserve"?{...a,label:"Your reserve"}:a))}</dl>
          <details class="plan-why">
            <summary>Why?</summary>
            <ul>${e.why.map(a=>u`<li data-origin=${a.origin}>${a.text}</li>`)}</ul>
          </details>
          <details class="plan-why plan-settings-details">
            <summary>Planned settings</summary>
            <ul class="plan-settings">${e.settings.map(Yr)}</ul>
          </details>
        </details>
        <p class="plan-overrides">${e.overridesLine}</p>${e.overrideBlock?u`<details class="plan-why plan-fold ${t.limitsAttention?"needs-attention":""}" data-fold="limits">
              <summary><span class="plan-fold-title">Override limits and records</span><span class="plan-fold-line" data-summary="limits">${t.limits}</span></summary>
              ${qr(e.overrideBlock,!0)}
            </details>`:m}${n}
      </div>

      <div class="plan-block" data-block="tou">
        <details class="plan-why plan-fold" data-fold="tou">
          <summary><h3 class="plan-heading">Six-slot TOU timeline${r.statusText?u` <span class="plan-note">${r.statusText}</span>`:m}</h3><span class="plan-fold-line" data-summary="tou">${t.tou}</span></summary>
          <p class="plan-tou-headline">${r.headline}</p>
          ${r.reasons.length?u`<ul class="plan-reasons">${r.reasons.map(a=>u`<li>${a}</li>`)}</ul>`:m}
          ${r.slots.length?u`
                <div class="plan-bar" aria-hidden="true">
                  ${r.slots.map(a=>u`<span class="plan-seg ${a.mismatch?"is-mismatch":""}" style=${"flex-grow:"+a.spanMin}>${a.index}</span>`)}
                </div>
                <ol class="plan-slots">${r.slots.map(Xr)}</ol>
              `:m}
        </details>
      </div>
    `}function jr(e,n,t){let r=e.tou,a=t?u`<span class="plan-badge"><ha-icon icon="mdi:shield-check-outline" aria-hidden="true"></ha-icon>Guarded controls</span>`:u`<span class="plan-badge"><ha-icon icon="mdi:eye-outline" aria-hidden="true"></ha-icon>Read only</span>`;return u`
      <h2 class="plan-title">Plan ${a}</h2>
      <p class="plan-statusline" role="status"><ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon><span>${e.statusLine}</span></p>

      <div class="plan-block" data-block="tomorrow">
        <h3 class="plan-heading">Tomorrow's Plan</h3>
        ${e.adviceNote?u`<p class="plan-reason plan-advice-note">${e.adviceNote}</p>`:m}
        <dl class="plan-figures">${e.figures.map(zr)}</dl>
        <details class="plan-why">
          <summary>Why?</summary>
          <ul>${e.why.map(o=>u`<li data-origin=${o.origin}>${o.text}</li>`)}</ul>
        </details>
        <details class="plan-why plan-settings-details">
          <summary>Planned settings</summary>
          <ul class="plan-settings">${e.settings.map(Yr)}</ul>
        </details>
        <p class="plan-overrides">${e.overridesLine}</p>${e.overrideBlock?qr(e.overrideBlock):m}${n}
      </div>

      <div class="plan-block" data-block="tou">
        <h3 class="plan-heading">Six-slot TOU timeline${r.statusText?u` <span class="plan-note">${r.statusText}</span>`:m}</h3>
        <p class="plan-tou-headline">${r.headline}</p>
        ${r.reasons.length?u`<ul class="plan-reasons">${r.reasons.map(o=>u`<li>${o}</li>`)}</ul>`:m}
        ${r.slots.length?u`
              <div class="plan-bar" aria-hidden="true">
                ${r.slots.map(o=>u`<span class="plan-seg ${o.mismatch?"is-mismatch":""}" style=${"flex-grow:"+o.spanMin}>${o.index}</span>`)}
              </div>
              <ol class="plan-slots">${r.slots.map(Xr)}</ol>
            `:m}
      </div>
    `}function Mi(e,n=m,t=m){return n!==m?u`
    <section class="plan-section plan-compact" aria-label="Plan, with guarded controls">${Ri(e,n,Er(e))}${t}</section>
  `:t!==m?u`
    <section class="plan-section" aria-label="Plan, with guarded controls">${jr(e,m,!0)}${t}</section>
  `:u`
    <section class="plan-section" aria-label="Plan, read only">${jr(e,m,!1)}</section>
  `}function Jr(e,n,t,r,a){if(!e||e.show_plan!==!0)return m;let o=typeof t=="number"&&Number.isFinite(t)?t:Date.now(),i=vr(e,n??{},Math.floor(o/6e4)),s=Sr(i),l=e.dump_to_grid?.guarded_start;return Mi(s,r?r({snap:i,states:n??{},nowMs:o,guardedStart:typeof l=="string"?l:null}):m,a?a({config:e,states:n??{},nowMs:o}):m)}var Qr=ne`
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
  ${Kr}
`;function Ti(e,n){if(typeof e!="number"||!Number.isFinite(e))return null;let r=(c=>((Math.floor(c/6e4)-n(c))%1440+1440)%1440)(e),a=n(e),o=a-n(e+864e5);if(o===0)return{nowWallMin:r,day:{changeAtMin:0,deltaMin:0}};if(o!==60&&o!==-60)return null;let i=e,s=e+864e5;for(;s-i>6e4;){let c=Math.floor((i+s)/2);n(c)===a?i=c:s=c}let l=((Math.floor(s/6e4)-a)%1440+1440)%1440;return{nowWallMin:r,day:{changeAtMin:l,deltaMin:o}}}function Zr(e){return Ti(e,n=>new Date(n).getTimezoneOffset())}var Pi={hold_battery:"Holds back ECCO's own scheduled and guarded export starts. It does not stop the battery charging or discharging, and it does not stop the dongle's own Start button.",skip_tonight:"Holds back ECCO's own scheduled and guarded export starts tonight. It does not stop the battery charging or discharging, and it does not stop the dongle's own Start button.",prepare_power_cut:"Sets the reserve ECCO's plan uses to the larger of your own reserve and the power-cut reserve, and holds back ECCO's own export starts. It does not change the inverter's own reserve and does not stop the house using the battery. It does not charge the battery."},Ai={hold_battery:"Holds back ECCO's own export starts.",skip_tonight:"Holds back ECCO's own export starts tonight.",prepare_power_cut:"Raises the reserve ECCO's plan uses and holds back its export starts. Never charges."},Ci="Partial protection only: the dongle's own Start button (the Dump to Grid or Free Power start entity) can still be pressed from Home Assistant or by an assistant. These overrides and the reserve protect ECCO's own starts and this card, not an administrator, an assistant or a press of the dongle's own button, and their helpers are plain helpers that an administrator or assistant can write. Binding the Start button needs a firmware gate (a flash, approved separately).";function Di(e,n){return u`
    <div class="plan-control" data-control=${e.kind}>
      <div class="plan-control-head">
        <span class="plan-setting-label">${e.label}</span>
        ${e.activeText?e.held?u`<span class="plan-setting-value" data-control-held>${e.activeText}</span>`:u`<span class="plan-setting-value" data-control-active>${e.activeText}</span>`:m}
      </div>
      <p class="plan-reason plan-effect" data-effect>${Ai[e.kind]??""}</p>
      ${e.reserve?u`<p class="plan-reason plan-reserve-line" data-reserve-line><span data-reserve-now>${e.reserve.nowText}</span>${e.reserve.planText!==null?u` &middot; <span data-reserve-plan>${e.reserve.planText}</span>`:m} &middot; <span data-reserve-target>${e.reserve.targetText}</span></p>`:m}
      ${e.note?u`<p class="plan-reason" data-control-note role="note">${e.note}</p>`:m}
      ${e.belowReserve?u`<p class="plan-reason plan-below-reserve" data-below-reserve role="note">${e.belowReserve}</p>`:m}
      ${e.blockedReason?u`<p class="plan-reason" data-control-blocked>${e.blockedReason}</p>`:m}
      <div class="plan-control-buttons">
        ${e.choices.length?u`<span class="plan-note">${e.active?"Start again for":"Start for"}</span>`:m}
        ${e.choices.map(t=>u`<button type="button" class="plan-control-btn ${t.isDefault?"is-default":""}" data-choice=${t.id}
            aria-label=${e.label+": start for "+t.label} @click=${()=>n(t.call)}>${t.label}</button>`)}
        ${e.cancel?u`<button type="button" class="plan-control-btn is-cancel" data-cancel aria-label=${"Cancel "+e.label} @click=${()=>n(e.cancel)}>Cancel</button>`:m}
      </div>
      <details class="plan-why plan-fold plan-kind-more" data-fold="kind-more">
        <summary>What ${e.label} does</summary>
        <p class="plan-reason">${Pi[e.kind]??""}</p>
      </details>
      ${e.readback?u`<p class="plan-reason plan-readback" data-readback=${e.readback.outcome} role="status">${e.readback.text}</p>`:m}
    </div>
  `}function Ni(e,n){return u`
    <div class="plan-controls" data-block="controls">
      <div class="plan-controls-head">
        <h3 class="plan-heading">Quick overrides</h3>
        ${e.readiness.kind!=="not_installed"&&e.readiness.kind!=="partial"?u`<span class="plan-readiness" data-readiness=${e.readiness.kind} role="status">${e.readiness.text}</span>`:m}
      </div>
      <details class="plan-why plan-fold plan-intro" data-fold="overrides-intro">
        <summary>What quick overrides do</summary>
        <p class="plan-reason">They hold back ECCO's own export starts and, for Prepare for power cut, set the reserve ECCO's plan uses. They do not change the inverter's own reserve or any inverter setting, do not stop the house using the battery and never charge it. Home Assistant checks every one against your limits again and may refuse it.</p>
      </details>
      <p class="plan-reason plan-limitation" data-plan-limitation role="note">${Ci}</p>
      ${e.missingScripts.length?u`<p class="plan-reason" data-controls-missing data-readiness=${e.readiness.kind}>${e.readiness.kind==="partial"?e.readiness.text:"The guarded scripts were not found ("+e.missingScripts.join(", ")+"), so the overrides are not installed here and no override can be started or cancelled."}</p>`:e.kinds.map(t=>Di(t,n))}
      ${e.lastResult?u`<p class="plan-reason plan-result" data-plan-result role="status">Last answer: ${e.lastResult}</p>`:m}
    </div>
  `}var ea={};function ta(e){return({snap:n,states:t,nowMs:r,guardedStart:a})=>{let o=Pr({snap:n,states:t,nowMs:r,clock:Zr(r),cancels:ea,guardedStart:a});return o?Ni(o,i=>{Tr(ea,i,o.lastResult),e(i)}):m}}var na=ne`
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
`;var ut=4e3,Oi=1e3,N=class extends ce{constructor(){super(...arguments);this._confirmEndRestore=!1;this._confirmEndDump=!1;this._dumpMode="now";this._nowMs=Date.now();this._mode="now";this._track=null;this._reserveCell=Br()}static getStubConfig(){return{type:"custom:ecco-energy-actions-card",title:Rt,free_power:{active:"binary_sensor.free_power_active",operation_in_progress:"binary_sensor.free_power_operation_in_progress",snapshot_valid:"binary_sensor.free_power_snapshot_valid",status:"sensor.free_power_status",ends_at:"sensor.free_power_ends_at",failures:"sensor.free_power_failures_since_boot",start_attempts:"sensor.free_power_start_attempts_since_boot",start_successes:"sensor.free_power_start_successes_since_boot",restore_successes:"sensor.free_power_restore_successes_since_boot",write_enable:"switch.free_power_write_enable",max_charge_power:"number.free_power_max_charge_power",duration:"number.free_power_duration",start:"button.start_free_power_charge_now",end_restore:"button.end_free_power_restore_now"},schedule:{armed:"input_boolean.ecco_free_power_schedule_armed",start:"input_datetime.ecco_free_power_schedule_start",duration:"input_number.ecco_free_power_schedule_duration",power:"input_number.ecco_free_power_schedule_power",last_result:"input_text.ecco_free_power_schedule_last_result",status:"sensor.ecco_free_power_schedule_status",cancel:"script.ecco_free_power_cancel_schedule"},dump_to_grid:{active:"binary_sensor.dump_to_grid_active",operation_in_progress:"binary_sensor.dump_to_grid_operation_in_progress",snapshot_valid:"binary_sensor.dump_to_grid_snapshot_valid",status:"sensor.dump_to_grid_status",ends_at:"sensor.dump_to_grid_ends_at",battery_soc:"sensor.ecco_battery_soc",failures:"sensor.dump_to_grid_failures_since_boot",start_attempts:"sensor.dump_to_grid_start_attempts_since_boot",start_successes:"sensor.dump_to_grid_start_successes_since_boot",restore_successes:"sensor.dump_to_grid_restore_successes_since_boot",write_enable:"switch.dump_to_grid_write_enable",export_power:"number.dump_to_grid_export_power",stop_soc:"number.dump_to_grid_stop_soc",duration:"number.dump_to_grid_duration",start:"button.start_dump_to_grid_now",end_restore:"button.end_dump_to_grid_restore_now",active_export_power:"sensor.dump_to_grid_active_export_power",active_stop_soc:"sensor.dump_to_grid_active_stop_soc",last_end_reason:"sensor.dump_to_grid_last_end_reason",recovery_arm:"switch.dump_to_grid_recovery_arm",recovery_force_restore:"button.dump_to_grid_force_restore_original",recovery_accept:"button.dump_to_grid_accept_current_state",recovery_state:"sensor.dump_to_grid_recovery_state",schedule:{armed:"input_boolean.ecco_dump_to_grid_schedule_armed",start:"input_datetime.ecco_dump_to_grid_schedule_start",duration:"input_number.ecco_dump_to_grid_schedule_duration",power:"input_number.ecco_dump_to_grid_schedule_power",stop_soc:"input_number.ecco_dump_to_grid_schedule_stop_soc",last_result:"input_text.ecco_dump_to_grid_schedule_last_result",status:"sensor.ecco_dump_to_grid_schedule_status",cancel:"script.ecco_dump_to_grid_cancel_schedule"}}}}setConfig(t){if(!t||typeof t!="object")throw new Error("ecco-energy-actions-card: invalid configuration");if(!t.free_power)throw new Error("ecco-energy-actions-card: `free_power:` entity mapping is required");this._config=t}getCardSize(){return this._config?.schedule||this._config?.dump_to_grid?.schedule?6:4}disconnectedCallback(){super.disconnectedCallback(),this._stopTicking(),this._confirmTimer&&clearTimeout(this._confirmTimer),this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer)}shouldUpdate(t){return!!this._config}willUpdate(){let t=this._config?.free_power;if(t){this._pendingPower!==void 0&&E(this._entityState(t.max_charge_power))===this._pendingPower&&(this._pendingPower=void 0),this._pendingDuration!==void 0&&E(this._entityState(t.duration))===this._pendingDuration&&(this._pendingDuration=void 0);let o=S(this._entityState(t.active)),i=S(this._entityState(t.write_enable)),s=S(this._entityState(t.operation_in_progress)),l=this._entityState(t.status),c=rt({active:o,armed:i,operationInProgress:s,statusText:l});this._lastVisualState!==void 0&&this._lastVisualState!==c&&this._confirmEndRestore&&(this._confirmEndRestore=!1,this._confirmTimer&&clearTimeout(this._confirmTimer)),this._lastVisualState=c}let r=this._config?.schedule;r&&(this._pendingSchedulePower!==void 0&&E(this._entityState(r.power))===this._pendingSchedulePower&&(this._pendingSchedulePower=void 0),this._pendingScheduleDuration!==void 0&&E(this._entityState(r.duration))===this._pendingScheduleDuration&&(this._pendingScheduleDuration=void 0));let a=this._config?.dump_to_grid;if(a){this._pendingDumpPower!==void 0&&E(this._entityState(a.export_power))===this._pendingDumpPower&&(this._pendingDumpPower=void 0),this._pendingDumpStopSoc!==void 0&&E(this._entityState(a.stop_soc))===this._pendingDumpStopSoc&&(this._pendingDumpStopSoc=void 0),this._pendingDumpDuration!==void 0&&E(this._entityState(a.duration))===this._pendingDumpDuration&&(this._pendingDumpDuration=void 0);let o=a.schedule;o&&(this._pendingDumpSchedulePower!==void 0&&E(this._entityState(o.power))===this._pendingDumpSchedulePower&&(this._pendingDumpSchedulePower=void 0),this._pendingDumpScheduleStopSoc!==void 0&&E(this._entityState(o.stop_soc))===this._pendingDumpScheduleStopSoc&&(this._pendingDumpScheduleStopSoc=void 0),this._pendingDumpScheduleDuration!==void 0&&E(this._entityState(o.duration))===this._pendingDumpScheduleDuration&&(this._pendingDumpScheduleDuration=void 0));let i=S(this._entityState(a.active)),s=S(this._entityState(a.write_enable)),l=S(this._entityState(a.operation_in_progress)),c=S(this._entityState(a.snapshot_valid)),d=this._entityState(a.status),p=at({active:i,armed:s,operationInProgress:l,snapshotValid:c,statusText:d});this._lastDumpVisualState!==void 0&&this._lastDumpVisualState!==p&&this._confirmEndDump&&(this._confirmEndDump=!1,this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer)),this._lastDumpVisualState=p}if(this._config?.layout==="tabbed"&&this._track===null&&this.hass){let o=this._trackSummary();Un(o.fp.state,o.dump.state)&&(this._track=Ct(o.fp.state,o.dump.state))}}updated(){let t=this._active()||this._scheduleArmed()||this._dumpActive()||this._dumpScheduleArmed();t&&!this._tickTimer?this._tickTimer=setInterval(()=>{this._nowMs=Date.now()},Oi):!t&&this._tickTimer&&this._stopTicking()}_stopTicking(){this._tickTimer&&(clearInterval(this._tickTimer),this._tickTimer=void 0)}_active(){let t=this._config?.free_power;return t?S(this._entityState(t.active))===!0:!1}_scheduleArmed(){let t=this._config?.schedule;return t?S(this._entityState(t.armed))===!0:!1}_dumpActive(){let t=this._config?.dump_to_grid;return t?S(this._entityState(t.active))===!0:!1}_dumpScheduleArmed(){let t=this._config?.dump_to_grid?.schedule;return t?S(this._entityState(t.armed))===!0:!1}_freePowerVisualStateForInterlock(){let t=this._config?.free_power;if(!t||!this.hass)return null;let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=this._entityState(t.status);return rt({active:r,armed:a,operationInProgress:o,statusText:i})}_dumpVisualStateForInterlock(){let t=this._config?.dump_to_grid;if(!t||!this.hass)return null;let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapshot_valid)),s=this._entityState(t.status);return at({active:r,armed:a,operationInProgress:o,snapshotValid:i,statusText:s})}_entityState(t){if(!(!t||!this.hass))return this.hass.states[t]?.state}_entity(t){if(!(!t||!this.hass))return this.hass.states[t]}_moreInfo(t){t&&this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:t},bubbles:!0,composed:!0}))}_callService(t,r,a){this.hass?.callService&&this.hass.callService(t,r,a)}_callServiceObj(t){this._callService(t.domain,t.service,t.data)}render(){if(!this._config)return u``;let t=this._config.title??Rt;return this._config.layout==="tabbed"?this._renderTabbed(t):u`
      <ha-card>
        <h1 class="card-title">${t}</h1>
        <div class="actions-grid">
          ${this._renderFreePowerTile()}
          ${this._renderDumpToGridTile()}
        </div>${this._renderPlan()}
      </ha-card>
    `}_renderPlan(){return Jr(this._config,this.hass?.states,void 0,ta(t=>this._callPlanService(t)),Gr(t=>this._callReserveService(t),()=>this.requestUpdate(),this._reserveCell))}_callPlanService(t){Mr(t,this._config?.dump_to_grid?.guarded_start)&&this._callService(t.domain,t.service,t.data)}_callReserveService(t){Cr(t)&&this._callService(t.domain,t.service,t.data)}_pressDumpStart(t){if(t.guarded_start!==void 0&&t.guarded_start!==""){let r=Rr(t.guarded_start);r&&this._callPlanService(r);return}this._callService("button","press",{entity_id:t.start})}_trackSummary(){let t=this._freePowerVisualStateForInterlock(),r=this._dumpVisualStateForInterlock(),a={state:"unavailable",pill:"unavailable",label:"Unavailable",statusText:void 0},o=this._config?.free_power;if(t!==null&&o){let l=this._config?.schedule,c=l?$t(t,Dt({armed:S(this._entityState(l.armed))})):t,d=We(t,r)?"interlocked":c;a={state:d,pill:d,label:this._labelFor(d),statusText:this._entityState(o.status)}}let i=this._config?.dump_to_grid,s=i&&this.hass?{state:"unavailable",pill:"unavailable",label:"Unavailable",statusText:void 0}:{state:"unavailable",pill:"locked",label:"Coming Soon",statusText:void 0};if(r!==null&&i){let l=i.schedule,c=Tt(r,l?S(this._entityState(l.armed)):null),d=We(r,t)?"interlocked":c;s={state:d,pill:d,label:Pt(d),statusText:this._entityState(i.status)}}return{fp:a,dump:s}}_selectTrack(t){this._confirmTimer&&clearTimeout(this._confirmTimer),this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer),this._confirmEndRestore=!1,this._confirmEndDump=!1,this._track=t}_renderTabbed(t){let r=this._trackSummary(),a=this._track??Ct(r.fp.state,r.dump.state),o=a==="free_power"?"dump_to_grid":"free_power",i=a==="free_power"?r.dump:r.fp,s=Hn(Vn(i.state)),l=s==="fault"?"mdi:alert-circle-outline":s==="warning"?"mdi:alert-outline":"mdi:information-outline";return u`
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
        ${s?u`
              <div class="track-alert track-alert-${s}" role="status">
                <ha-icon icon=${l}></ha-icon>
                <div class="track-alert-text">${Gn(Bn(o),i.label,i.statusText)}</div>
                <button type="button" class="track-alert-show" @click=${()=>this._selectTrack(o)}>Show</button>
              </div>
            `:m}
        <div class="actions-grid is-tabbed">
          ${a==="free_power"?this._renderFreePowerTile():this._renderDumpToGridTile()}
        </div>${this._renderPlan()}
      </ha-card>
    `}_renderFreePowerTile(){let t=this._config?.free_power;if(!t||!this.hass)return this._renderFreePowerUnavailable("Free Power is not configured on this card.");let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapshot_valid)),s=this._entityState(t.status),l=rt({active:r,armed:a,operationInProgress:o,statusText:s});if(l==="unavailable")return this._renderFreePowerUnavailable("Free Power entities are unavailable right now.");let c=this._config?.schedule,d=c?S(this._entityState(c.armed)):null,p=Dt({armed:d}),v=c?$t(l,p):l,b=this._dumpVisualStateForInterlock(),h=We(l,b),y=h?"interlocked":v,_=h?At("Dump to Grid",b):void 0,R=this._entity(t.max_charge_power),x=this._entity(t.duration),C=this._pendingPower??E(R?.state),k=this._pendingDuration??E(x?.state),D=this._iconFor(y),f=this._labelFor(y);return u`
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
    `}_iconFor(t){if(t==="scheduled")return"mdi:calendar-clock";if(t==="interlocked")return"mdi:lock-outline";switch(t){case"active":return"mdi:flash";case"armed":return"mdi:shield-flash-outline";case"busy":return"mdi:autorenew";case"deferred":return"mdi:timer-sand";case"recovery_attention":return"mdi:alert-circle-outline";case"unavailable":return"mdi:flash-off-outline";default:return"mdi:flash-outline"}}_labelFor(t){return t==="scheduled"?"Scheduled":t==="interlocked"?"Interlocked":Cn(t)}_renderInterlockBanner(t){return u`
      <div class="interlock-banner">
        <ha-icon icon="mdi:lock-outline"></ha-icon>
        <div class="interlock-banner-text">${t}</div>
      </div>
    `}_renderFreePowerUnavailable(t){return u`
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
    `}_renderFreePowerBody(t,r){switch(t){case"active":return this._renderActiveBody(r);case"busy":return this._renderBusyBody(r.statusText,r.fp.status);case"deferred":return this._renderDeferredBody(r.statusText,r.fp.status);case"recovery_attention":return this._renderAttentionBody(r);default:return this._renderReadyOrArmedBody(t,r)}}_renderReadyOrArmedBody(t,r){let a=!!r.schedule,o=a?this._mode:"now";return u`
      ${a?this._renderModeSelector():m}
      ${o==="later"&&r.schedule?this._renderLaterPanel(r.schedule):this._renderNowPanel(t,r)}
    `}_renderModeSelector(){let t=this._mode==="now";return u`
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
    `}_renderNowPanel(t,r){let a=t==="armed",o=Fe(Pn(t),r.interlocked),i=Fe(An(t),r.interlocked);return u`
      <p class="tile-description">Charge the battery from free/zero-cost grid energy.</p>

      ${this._renderNumberControl({label:"Max Charge Power",icon:"mdi:flash",entity:r.stagedPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:ae,disabled:r.interlocked,onPreview:s=>this._pendingPower=s,onCommit:s=>this._commitNumber("power",s,r.fp.max_charge_power)})}
      ${this._renderNumberControl({label:"Duration",icon:"mdi:timer-outline",entity:r.stagedDurationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:ve,disabled:r.interlocked,onPreview:s=>this._pendingDuration=s,onCommit:s=>this._commitNumber("duration",s,r.fp.duration)})}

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
    `}_renderLaterPanel(t){let r=S(this._entityState(t.armed)),a=It(r),o=this._entityState(t.start),i=be(o),s=this._entity(t.duration),l=this._entity(t.power),c=this._entity(t.status),d=this._entityState(t.last_result),p=this._pendingScheduleDuration??E(s?.state),v=this._pendingSchedulePower??E(l?.state),b=c?.attributes?.effective_power_limit_w,h=typeof b=="number"?b:E(typeof b=="string"?b:void 0),y=this._numericAttr(l?.attributes?.max,8e3),_=jn(y,h),R=Nt(d),x=Ot(d),C=!a&&i!==null&&i.getTime()>this._nowMs;return u`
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

      ${this._renderNumberControl({label:"Scheduled Power",icon:"mdi:flash",entity:l,value:v,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,maxOverride:_,formatValue:ae,disabled:a||!l,onPreview:k=>this._pendingSchedulePower=k,onCommit:k=>this._commitScheduleNumber("power",k,t.power)})}
      ${this._renderNumberControl({label:"Scheduled Duration",icon:"mdi:timer-outline",entity:s,value:p,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:ve,disabled:a||!s,onPreview:k=>this._pendingScheduleDuration=k,onCommit:k=>this._commitScheduleNumber("duration",k,t.duration)})}

      ${d?u`<p class="firmware-note ${R||x?"is-warning":""}">${d}</p>`:m}

      <div class="action-row">
        <button
          class="schedule-arm-toggle"
          ?disabled=${a||!C}
          @click=${()=>this._callServiceObj(Lt(t.armed))}
        >
          <ha-icon icon="mdi:calendar-arrow-right"></ha-icon>
          Arm Schedule
        </button>
      </div>
      <p class="arm-caption">
        ${a?"Fields are locked while this schedule is armed - cancel it above to edit, then re-arm.":"Arm Schedule never touches the manual Free Power write-enable switch - Home Assistant arms and starts the inverter automatically when the time comes."}
      </p>
    `}_renderScheduleBanner(t){let r=this._entityState(t.start),a=be(r),o=E(this._entityState(t.duration)),i=E(this._entityState(t.power)),s=a?Ue(a.getTime(),this._nowMs):null;return u`
      <div class="schedule-banner">
        <ha-icon icon="mdi:calendar-clock"></ha-icon>
        <div class="schedule-banner-text">
          <div class="schedule-banner-line">
            ${a?Ut(a):"--"} • ${ae(i)} • ${ve(o)}
          </div>
          <div class="schedule-banner-countdown">${s?`Starts in ${s}`:"Starting..."}</div>
        </div>
        <button
          type="button"
          class="schedule-cancel-button"
          @click=${()=>this._callServiceObj(Wt(t.cancel))}
        >
          Cancel
        </button>
      </div>
    `}_toDatetimeLocalValue(t){let r=a=>a.toString().padStart(2,"0");return`${t.getFullYear()}-${r(t.getMonth()+1)}-${r(t.getDate())}T${r(t.getHours())}:${r(t.getMinutes())}`}_handleScheduleStartChange(t,r){if(!r)return;let a=new Date(r);Number.isNaN(a.getTime())||this._callServiceObj(Kn(t,zn(a)))}_commitScheduleNumber(t,r,a){t==="power"?this._pendingSchedulePower=r:this._pendingScheduleDuration=r,this._callServiceObj(Ft(a,r))}_renderActiveBody(t){let r=this._entityState(t.fp.ends_at),a=be(r),o=a?Ue(a.getTime(),this._nowMs):null;return u`
      <div class="active-hero">
        <div class="active-hero-time">${o??"--:--"}</div>
        <div class="active-hero-label">time remaining</div>
      </div>
      <div class="active-secondary-line">
        ${ae(t.stagedPowerW)} target • ends ${a?this._formatClock(a):r??"--"}
      </div>

      <div class="readiness-row">
        <ha-icon icon=${t.snapshotValid?"mdi:content-save-check-outline":"mdi:content-save-alert-outline"}></ha-icon>
        <span>${t.snapshotValid?"Original settings snapshot saved":"No snapshot recorded - check status"}</span>
      </div>

      ${this._renderStatusLine(t.statusText,t.fp.status,{alwaysShow:!0})}
      ${this._renderDiagnosticsDetails(t.fp)}
      ${this._renderEndRestoreButton(t.fp.end_restore,"End & Restore Now",!1,Mt("active"))}
    `}_renderBusyBody(t,r){return u`
      <div class="transition-panel">
        <ha-icon class="spin" icon="mdi:autorenew"></ha-icon>
        <div class="transition-text">
          <div class="transition-headline">Working...</div>
          ${this._renderTransitionDetail(t??"Free Power is mid-transaction.",r)}
        </div>
      </div>
      <p class="transition-hint">Controls are disabled while a transaction is in flight - this clears on its own.</p>
    `}_renderDeferredBody(t,r){return u`
      <div class="transition-panel deferred">
        <ha-icon icon="mdi:timer-sand"></ha-icon>
        <div class="transition-text">
          <div class="transition-headline">Waiting for inverter bus</div>
          ${this._renderTransitionDetail(t??"Modbus bus busy - the watchdog will retry.",r)}
        </div>
      </div>
      <p class="transition-hint">This is expected occasionally - the watchdog retries automatically. No action needed.</p>
    `}_renderAttentionBody(t){let r=Ln({statusText:t.statusText,snapshotValid:t.snapshotValid});return u`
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
      ${r.actionable?this._renderEndRestoreButton(t.fp.end_restore,r.actionLabel??"End & Restore Now",r.secondary,Mt("recovery_attention")):m}
    `}_renderTransitionDetail(t,r){return u`
      <div
        class="transition-detail clickable"
        tabindex="0"
        role="button"
        @click=${()=>this._moreInfo(r)}
        @keydown=${a=>{(a.key==="Enter"||a.key===" ")&&(a.preventDefault(),this._moreInfo(r))}}
      >
        ${t}
      </div>
    `}_renderStatusLine(t,r,a){return!(a?.alwaysShow||!!t&&t!=="Inactive")||!t?m:u`
      <p
        class="firmware-note clickable"
        tabindex="0"
        role="button"
        @click=${()=>this._moreInfo(r)}
        @keydown=${i=>{(i.key==="Enter"||i.key===" ")&&(i.preventDefault(),this._moreInfo(r))}}
      >
        ${t}
      </p>
    `}_renderDiagnosticsDetails(t){let r=[],a=(o,i)=>{let s=E(this._entityState(i));s!==null&&r.push({label:o,value:s.toString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:u`
      <details class="diagnostics-details">
        <summary>Details</summary>
        <div class="diagnostics-row">
          ${r.map(o=>u`<span class="diagnostic-chip">${o.label}: ${o.value}</span>`)}
        </div>
      </details>
    `}_renderEndRestoreButton(t,r,a,o){let i=this._confirmEndRestore;return u`
      <button
        class="end-restore-button ${a?"secondary":""} ${i?"confirming":""}"
        ?disabled=${!o}
        @click=${()=>this._handleEndRestoreClick(t)}
      >
        <ha-icon icon="mdi:backup-restore"></ha-icon>
        ${i?"Tap again to End & Restore":r}
        ${i?u`<span class="confirm-progress" style="animation-duration:${ut}ms"></span>`:m}
      </button>
    `}_handleEndRestoreClick(t){if(!this._confirmEndRestore){this._confirmEndRestore=!0,this._confirmTimer=setTimeout(()=>{this._confirmEndRestore=!1},ut);return}this._confirmTimer&&clearTimeout(this._confirmTimer),this._confirmEndRestore=!1,this._callService("button","press",{entity_id:t})}_toggleArm(t,r){this._callService("switch",r?"turn_off":"turn_on",{entity_id:t})}_commitNumber(t,r,a){t==="power"?this._pendingPower=r:this._pendingDuration=r,this._callService("number","set_value",{entity_id:a,value:r})}_commitDumpNumber(t,r,a){t==="power"?this._pendingDumpPower=r:t==="stop_soc"?this._pendingDumpStopSoc=r:this._pendingDumpDuration=r,this._callService("number","set_value",{entity_id:a,value:r})}_handleEndDumpClick(t){if(!this._confirmEndDump){this._confirmEndDump=!0,this._confirmDumpTimer=setTimeout(()=>{this._confirmEndDump=!1},ut);return}this._confirmDumpTimer&&clearTimeout(this._confirmDumpTimer),this._confirmEndDump=!1,this._callService("button","press",{entity_id:t})}_numericAttr(t,r){if(typeof t=="number"&&Number.isFinite(t))return t;if(typeof t=="string"){let a=E(t);if(a!==null)return a}return r}_formatClock(t){let r=t.getHours().toString().padStart(2,"0"),a=t.getMinutes().toString().padStart(2,"0");return`${r}:${a}`}_renderNumberControl(t){let r=t.entity?.attributes??{},a=this._numericAttr(r.min,t.fallbackMin),o=t.maxOverride??this._numericAttr(r.max,t.fallbackMax),i=this._numericAttr(r.step,t.fallbackStep),s=t.value??a,l=t.disabled??!t.entity,c=o>a?Math.max(0,Math.min(100,(s-a)/(o-a)*100)):0;return u`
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
          @input=${d=>{let p=Number(d.target.value);Number.isFinite(p)&&t.onPreview(p)}}
          @change=${d=>{let p=Number(d.target.value);Number.isFinite(p)&&t.onCommit(p)}}
        />
      </div>
    `}_renderDumpToGridTile(){let t=this._config?.dump_to_grid;if(!t||!this.hass)return this._renderDumpToGridLockedShell();let r=S(this._entityState(t.active)),a=S(this._entityState(t.write_enable)),o=S(this._entityState(t.operation_in_progress)),i=S(this._entityState(t.snapshot_valid)),s=this._entityState(t.status),l=at({active:r,armed:a,operationInProgress:o,snapshotValid:i,statusText:s});if(l==="unavailable")return this._renderDumpUnavailable("Dump to Grid entities are unavailable right now.");let c=t.schedule,d=c?S(this._entityState(c.armed)):null,p=Tt(l,d),v=this._freePowerVisualStateForInterlock(),b=We(l,v),h=b?"interlocked":p,y=b?At("Free Power",v):void 0,_=this._entity(t.export_power),R=this._entity(t.stop_soc),x=this._entity(t.duration),C=this._pendingDumpPower??E(_?.state),k=this._pendingDumpStopSoc??E(R?.state),D=this._pendingDumpDuration??E(x?.state),f=this._dumpIconFor(h),w=Pt(h);return u`
      <div class="tile dump-to-grid-tile state-${h}">
        <div class="tile-header">
          <div class="tile-heading">
            <ha-icon class="tile-icon" icon=${f}></ha-icon>
            <span class="tile-name">Dump to Grid</span>
          </div>
          <span class="state-pill state-${h}">${w}</span>
        </div>

        <div class="dump-to-grid-body">
          ${c&&d===!0?this._renderDumpScheduleBanner(c):m}
          ${b?this._renderInterlockBanner(y):m}

          ${this._renderDumpBody(l,{dump:t,statusText:s,snapshotValid:i,interlocked:b,stagedPowerW:C,stagedStopSoc:k,stagedDurationMin:D,stagedPowerEntity:_,stagedStopSocEntity:R,stagedDurationEntity:x})}
        </div>
      </div>
    `}_renderDumpToGridLockedShell(){return u`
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
    `}_dumpIconFor(t){switch(t){case"scheduled":return"mdi:calendar-clock";case"interlocked":return"mdi:lock-outline";case"active":return"mdi:transmission-tower-export";case"armed":return"mdi:shield-flash-outline";case"busy":return"mdi:autorenew";case"deferred":return"mdi:timer-sand";case"recovery_attention":return"mdi:alert-circle-outline";case"unavailable":return"mdi:transmission-tower-off";default:return"mdi:transmission-tower-export"}}_renderDumpUnavailable(t){return u`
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
    `}_renderDumpBody(t,r){switch(t){case"active":return this._renderDumpActiveBody(r);case"busy":return this._renderBusyBody(r.statusText??"Dump to Grid is mid-transaction.",r.dump.status);case"deferred":return this._renderDumpDeferredBody(r);case"recovery_attention":return this._renderDumpAttentionBody(r);default:return this._renderDumpReadyOrArmedBody(t,r)}}_renderDumpReadyOrArmedBody(t,r){let a=r.dump.schedule,o=a?this._dumpMode:"now";return u`
      ${a?this._renderDumpModeSelector():m}
      ${o==="later"&&a?this._renderDumpLaterPanel(a):this._renderDumpNowPanel(t,r)}
      ${this._renderDumpLastEndReason(r.dump)}
    `}_renderDumpModeSelector(){let t=this._dumpMode==="now";return u`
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
    `}_renderDumpNowPanel(t,r){let a=t==="armed",o=Fe(Dn(t),r.interlocked),i=Fe(Nn(t),r.interlocked);return u`
      <p class="tile-description">Export stored battery energy to the grid down to a chosen floor.</p>

      ${this._renderNumberControl({label:"Export Power",icon:"mdi:transmission-tower-export",entity:r.stagedPowerEntity,value:r.stagedPowerW,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:ae,disabled:r.interlocked,onPreview:s=>this._pendingDumpPower=s,onCommit:s=>this._commitDumpNumber("power",s,r.dump.export_power)})}
      ${this._renderNumberControl({label:"Stop SOC",icon:"mdi:battery-arrow-down",entity:r.stagedStopSocEntity,value:r.stagedStopSoc,fallbackMin:10,fallbackMax:90,fallbackStep:1,formatValue:Se,disabled:r.interlocked,onPreview:s=>this._pendingDumpStopSoc=s,onCommit:s=>this._commitDumpNumber("stop_soc",s,r.dump.stop_soc)})}
      ${this._renderNumberControl({label:"Duration",icon:"mdi:timer-outline",entity:r.stagedDurationEntity,value:r.stagedDurationMin,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:ve,disabled:r.interlocked,onPreview:s=>this._pendingDumpDuration=s,onCommit:s=>this._commitDumpNumber("duration",s,r.dump.duration)})}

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
    `}_renderDumpLaterPanel(t){let r=S(this._entityState(t.armed)),a=It(r),o=this._entityState(t.start),i=be(o),s=this._entity(t.duration),l=this._entity(t.power),c=this._entity(t.stop_soc),d=this._entityState(t.last_result),p=this._pendingDumpScheduleDuration??E(s?.state),v=this._pendingDumpSchedulePower??E(l?.state),b=this._pendingDumpScheduleStopSoc??E(c?.state),h=Nt(d)||!!d&&/^FAILED/i.test(d.trim()),y=Ot(d),_=!!l&&!!s&&!!c&&r!==null,R=_&&!a&&i!==null&&i.getTime()>this._nowMs;return u`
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

      ${this._renderNumberControl({label:"Scheduled Export Power",icon:"mdi:transmission-tower-export",entity:l,value:v,fallbackMin:500,fallbackMax:8e3,fallbackStep:100,formatValue:ae,disabled:a||!l,onPreview:x=>this._pendingDumpSchedulePower=x,onCommit:x=>this._commitDumpScheduleNumber("power",x,t.power)})}
      ${this._renderNumberControl({label:"Scheduled Stop SOC",icon:"mdi:battery-arrow-down",entity:c,value:b,fallbackMin:10,fallbackMax:90,fallbackStep:1,formatValue:Se,disabled:a||!c,onPreview:x=>this._pendingDumpScheduleStopSoc=x,onCommit:x=>this._commitDumpScheduleNumber("stop_soc",x,t.stop_soc)})}
      ${this._renderNumberControl({label:"Scheduled Duration",icon:"mdi:timer-outline",entity:s,value:p,fallbackMin:1,fallbackMax:240,fallbackStep:1,formatValue:ve,disabled:a||!s,onPreview:x=>this._pendingDumpScheduleDuration=x,onCommit:x=>this._commitDumpScheduleNumber("duration",x,t.duration)})}

      ${_?m:u`<p class="firmware-note is-warning">
            Scheduled Dump to Grid helpers are unavailable - is ecco_dump_to_grid_schedule.yaml installed?
          </p>`}
      ${d?u`<p class="firmware-note ${h||y?"is-warning":""}">${d}</p>`:m}

      <div class="action-row">
        <button
          class="schedule-arm-toggle"
          ?disabled=${!R}
          @click=${()=>this._callServiceObj(Lt(t.armed))}
        >
          <ha-icon icon="mdi:calendar-arrow-right"></ha-icon>
          Arm Schedule
        </button>
      </div>
      <p class="arm-caption">
        ${a?"Fields are locked while this schedule is armed - cancel it above to edit, then re-arm.":"Arm Schedule never touches the Dump to Grid write-enable switch. At the start time Home Assistant stages these values, arms and presses Start; the firmware re-checks Stop SOC, charging TOU slots and Free Power itself. Arming is refused if it overlaps an armed Free Power schedule or a charging TOU slot."}
      </p>
    `}_renderDumpScheduleBanner(t){let r=be(this._entityState(t.start)),a=E(this._entityState(t.duration)),o=E(this._entityState(t.power)),i=E(this._entityState(t.stop_soc)),s=r?Ue(r.getTime(),this._nowMs):null;return u`
      <div class="schedule-banner">
        <ha-icon icon="mdi:calendar-clock"></ha-icon>
        <div class="schedule-banner-text">
          <div class="schedule-banner-line">
            ${r?Ut(r):"--"} • ${ae(o)} • stop
            ${Se(i)} • ${ve(a)}
          </div>
          <div class="schedule-banner-countdown">${s?`Starts in ${s}`:"Starting..."}</div>
        </div>
        <button
          type="button"
          class="schedule-cancel-button"
          @click=${()=>this._callServiceObj(Wt(t.cancel))}
        >
          Cancel
        </button>
      </div>
    `}_commitDumpScheduleNumber(t,r,a){t==="power"?this._pendingDumpSchedulePower=r:t==="stop_soc"?this._pendingDumpScheduleStopSoc=r:this._pendingDumpScheduleDuration=r,this._callServiceObj(Ft(a,r))}_renderDumpLastEndReason(t){let r=this._entityState(t.last_end_reason);return!r||r==="unknown"||r==="unavailable"?m:u`<p class="firmware-note">Last lease ended: ${r}</p>`}_renderDumpActiveBody(t){let r=this._entityState(t.dump.ends_at),a=be(r),o=a?Ue(a.getTime(),this._nowMs):null,i=E(this._entityState(t.dump.battery_soc)),s=On(E(this._entityState(t.dump.active_export_power)),t.statusText),l=In(E(this._entityState(t.dump.active_stop_soc)),t.statusText);return u`
      <div class="active-hero">
        <div class="active-hero-time">${o??"--:--"}</div>
        <div class="active-hero-label">time remaining</div>
      </div>
      <div class="active-secondary-line">
        Target ${ae(s)} export • ends ${a?this._formatClock(a):r??"--"}
      </div>
      <div class="active-secondary-line">
        Battery: ${Se(i)} • stops at ${Se(l)}
      </div>

      <div class="readiness-row">
        <ha-icon icon=${t.snapshotValid?"mdi:content-save-check-outline":"mdi:content-save-alert-outline"}></ha-icon>
        <span>${t.snapshotValid?"Original settings snapshot saved":"No snapshot recorded - check status"}</span>
      </div>

      ${this._renderStatusLine(t.statusText,t.dump.status,{alwaysShow:!0})}
      ${this._renderDumpDiagnosticsDetails(t.dump)}
      ${this._renderEndDumpButton(t.dump.end_restore,"End & Restore Now",ot("active"))}
    `}_renderDumpDeferredBody(t){return u`
      ${this._renderDeferredBody(t.statusText,t.dump.status)}
      ${t.snapshotValid===!0?this._renderEndDumpButton(t.dump.end_restore,"End & Restore Now",ot("deferred")):m}
    `}_renderDumpAttentionBody(t){let a=!!t.dump.recovery_arm&&!!t.dump.recovery_force_restore&&!!t.dump.recovery_accept&&$n(t.statusText,t.snapshotValid);return u`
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
      ${this._renderEndDumpButton(t.dump.end_restore,"End & Restore Now",ot("recovery_attention"))}
    `}_renderDumpRecoveryPanel(t){let r=S(this._entityState(t.recovery_arm))===!0,a=this._entityState(t.recovery_state);return u`
      <div class="dump-recovery-panel">
        ${a&&a!=="unknown"&&a!=="unavailable"?u`<p class="firmware-note">${a}</p>`:m}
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
    `}_renderDumpDiagnosticsDetails(t){let r=[],a=(o,i)=>{let s=E(this._entityState(i));s!==null&&r.push({label:o,value:s.toString()})};return a("Starts",t.start_attempts),a("Started OK",t.start_successes),a("Restored OK",t.restore_successes),a("Failures",t.failures),r.length===0?m:u`
      <details class="diagnostics-details">
        <summary>Details</summary>
        <div class="diagnostics-row">
          ${r.map(o=>u`<span class="diagnostic-chip">${o.label}: ${o.value}</span>`)}
        </div>
      </details>
    `}_renderEndDumpButton(t,r,a){let o=this._confirmEndDump;return u`
      <button
        class="end-restore-button ${o?"confirming":""}"
        ?disabled=${!a}
        @click=${()=>this._handleEndDumpClick(t)}
      >
        <ha-icon icon="mdi:backup-restore"></ha-icon>
        ${o?"Tap again to End & Restore":r}
        ${o?u`<span class="confirm-progress" style="animation-duration:${ut}ms"></span>`:m}
      </button>
    `}};N.styles=[Qr,na,ne`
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
  `],W([tt({attribute:!1})],N.prototype,"hass",2),W([V()],N.prototype,"_config",2),W([V()],N.prototype,"_pendingPower",2),W([V()],N.prototype,"_pendingDuration",2),W([V()],N.prototype,"_pendingSchedulePower",2),W([V()],N.prototype,"_pendingScheduleDuration",2),W([V()],N.prototype,"_confirmEndRestore",2),W([V()],N.prototype,"_pendingDumpPower",2),W([V()],N.prototype,"_pendingDumpStopSoc",2),W([V()],N.prototype,"_pendingDumpDuration",2),W([V()],N.prototype,"_confirmEndDump",2),W([V()],N.prototype,"_dumpMode",2),W([V()],N.prototype,"_pendingDumpSchedulePower",2),W([V()],N.prototype,"_pendingDumpScheduleStopSoc",2),W([V()],N.prototype,"_pendingDumpScheduleDuration",2),W([V()],N.prototype,"_nowMs",2),W([V()],N.prototype,"_mode",2),W([V()],N.prototype,"_track",2),N=W([Tn("ecco-energy-actions-card")],N);window.customCards=[...window.customCards??[],{type:"ecco-energy-actions-card",name:"ECCO Energy Actions Card",description:"Free Power as a real product feature (staged controls, two-step arm/start safety, live firmware states, Now/Later scheduling) plus a locked Dump to Grid preview.",preview:!1}];export{N as EccoEnergyActionsCard};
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
