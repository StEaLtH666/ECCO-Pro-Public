var vr=Object.defineProperty;var kr=Object.getOwnPropertyDescriptor;var G=(e,n,t,r)=>{for(var o=r>1?void 0:r?kr(n,t):n,i=e.length-1,s;i>=0;i--)(s=e[i])&&(o=(r?s(n,t,o):s(o))||o);return r&&o&&vr(n,t,o),o};var je=globalThis,Ge=je.ShadowRoot&&(je.ShadyCSS===void 0||je.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,ft=Symbol(),Qt=new WeakMap,Se=class{constructor(n,t,r){if(this._$cssResult$=!0,r!==ft)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=n,this.t=t}get styleSheet(){let n=this.o,t=this.t;if(Ge&&n===void 0){let r=t!==void 0&&t.length===1;r&&(n=Qt.get(t)),n===void 0&&((this.o=n=new CSSStyleSheet).replaceSync(this.cssText),r&&Qt.set(t,n))}return n}toString(){return this.cssText}},Jt=e=>new Se(typeof e=="string"?e:e+"",void 0,ft),ht=(e,...n)=>{let t=e.length===1?e[0]:n.reduce((r,o,i)=>r+(s=>{if(s._$cssResult$===!0)return s.cssText;if(typeof s=="number")return s;throw Error("Value passed to 'css' function must be a 'css' function result: "+s+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(o)+e[i+1],e[0]);return new Se(t,e,ft)},en=(e,n)=>{if(Ge)e.adoptedStyleSheets=n.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of n){let r=document.createElement("style"),o=je.litNonce;o!==void 0&&r.setAttribute("nonce",o),r.textContent=t.cssText,e.appendChild(r)}},gt=Ge?e=>e:e=>e instanceof CSSStyleSheet?(n=>{let t="";for(let r of n.cssRules)t+=r.cssText;return Jt(t)})(e):e;var{is:Sr,defineProperty:Ar,getOwnPropertyDescriptor:Rr,getOwnPropertyNames:Pr,getOwnPropertySymbols:Cr,getPrototypeOf:Mr}=Object,Ve=globalThis,tn=Ve.trustedTypes,Er=tn?tn.emptyScript:"",Tr=Ve.reactiveElementPolyfillSupport,Ae=(e,n)=>e,Re={toAttribute(e,n){switch(n){case Boolean:e=e?Er:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,n){let t=e;switch(n){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},Be=(e,n)=>!Sr(e,n),nn={attribute:!0,type:String,converter:Re,reflect:!1,useDefault:!1,hasChanged:Be};Symbol.metadata??=Symbol("metadata"),Ve.litPropertyMetadata??=new WeakMap;var W=class extends HTMLElement{static addInitializer(n){this._$Ei(),(this.l??=[]).push(n)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(n,t=nn){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(n)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(n,t),!t.noAccessor){let r=Symbol(),o=this.getPropertyDescriptor(n,r,t);o!==void 0&&Ar(this.prototype,n,o)}}static getPropertyDescriptor(n,t,r){let{get:o,set:i}=Rr(this.prototype,n)??{get(){return this[t]},set(s){this[t]=s}};return{get:o,set(s){let a=o?.call(this);i?.call(this,s),this.requestUpdate(n,a,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(n){return this.elementProperties.get(n)??nn}static _$Ei(){if(this.hasOwnProperty(Ae("elementProperties")))return;let n=Mr(this);n.finalize(),n.l!==void 0&&(this.l=[...n.l]),this.elementProperties=new Map(n.elementProperties)}static finalize(){if(this.hasOwnProperty(Ae("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Ae("properties"))){let t=this.properties,r=[...Pr(t),...Cr(t)];for(let o of r)this.createProperty(o,t[o])}let n=this[Symbol.metadata];if(n!==null){let t=litPropertyMetadata.get(n);if(t!==void 0)for(let[r,o]of t)this.elementProperties.set(r,o)}this._$Eh=new Map;for(let[t,r]of this.elementProperties){let o=this._$Eu(t,r);o!==void 0&&this._$Eh.set(o,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(n){let t=[];if(Array.isArray(n)){let r=new Set(n.flat(1/0).reverse());for(let o of r)t.unshift(gt(o))}else n!==void 0&&t.push(gt(n));return t}static _$Eu(n,t){let r=t.attribute;return r===!1?void 0:typeof r=="string"?r:typeof n=="string"?n.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(n=>this.enableUpdating=n),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(n=>n(this))}addController(n){(this._$EO??=new Set).add(n),this.renderRoot!==void 0&&this.isConnected&&n.hostConnected?.()}removeController(n){this._$EO?.delete(n)}_$E_(){let n=new Map,t=this.constructor.elementProperties;for(let r of t.keys())this.hasOwnProperty(r)&&(n.set(r,this[r]),delete this[r]);n.size>0&&(this._$Ep=n)}createRenderRoot(){let n=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return en(n,this.constructor.elementStyles),n}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(n=>n.hostConnected?.())}enableUpdating(n){}disconnectedCallback(){this._$EO?.forEach(n=>n.hostDisconnected?.())}attributeChangedCallback(n,t,r){this._$AK(n,r)}_$ET(n,t){let r=this.constructor.elementProperties.get(n),o=this.constructor._$Eu(n,r);if(o!==void 0&&r.reflect===!0){let i=(r.converter?.toAttribute!==void 0?r.converter:Re).toAttribute(t,r.type);this._$Em=n,i==null?this.removeAttribute(o):this.setAttribute(o,i),this._$Em=null}}_$AK(n,t){let r=this.constructor,o=r._$Eh.get(n);if(o!==void 0&&this._$Em!==o){let i=r.getPropertyOptions(o),s=typeof i.converter=="function"?{fromAttribute:i.converter}:i.converter?.fromAttribute!==void 0?i.converter:Re;this._$Em=o;let a=s.fromAttribute(t,i.type);this[o]=a??this._$Ej?.get(o)??a,this._$Em=null}}requestUpdate(n,t,r,o=!1,i){if(n!==void 0){let s=this.constructor;if(o===!1&&(i=this[n]),r??=s.getPropertyOptions(n),!((r.hasChanged??Be)(i,t)||r.useDefault&&r.reflect&&i===this._$Ej?.get(n)&&!this.hasAttribute(s._$Eu(n,r))))return;this.C(n,t,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(n,t,{useDefault:r,reflect:o,wrapped:i},s){r&&!(this._$Ej??=new Map).has(n)&&(this._$Ej.set(n,s??t??this[n]),i!==!0||s!==void 0)||(this._$AL.has(n)||(this.hasUpdated||r||(t=void 0),this._$AL.set(n,t)),o===!0&&this._$Em!==n&&(this._$Eq??=new Set).add(n))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let n=this.scheduleUpdate();return n!=null&&await n,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[o,i]of this._$Ep)this[o]=i;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[o,i]of r){let{wrapped:s}=i,a=this[o];s!==!0||this._$AL.has(o)||a===void 0||this.C(o,void 0,i,a)}}let n=!1,t=this._$AL;try{n=this.shouldUpdate(t),n?(this.willUpdate(t),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(t)):this._$EM()}catch(r){throw n=!1,this._$EM(),r}n&&this._$AE(t)}willUpdate(n){}_$AE(n){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(n)),this.updated(n)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(n){return!0}update(n){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(n){}firstUpdated(n){}};W.elementStyles=[],W.shadowRootOptions={mode:"open"},W[Ae("elementProperties")]=new Map,W[Ae("finalized")]=new Map,Tr?.({ReactiveElement:W}),(Ve.reactiveElementVersions??=[]).push("2.1.2");var $t=globalThis,rn=e=>e,We=$t.trustedTypes,on=We?We.createPolicy("lit-html",{createHTML:e=>e}):void 0,un="$lit$",J=`lit$${Math.random().toFixed(9).slice(2)}$`,pn="?"+J,Ir=`<${pn}>`,ue=document,Ce=()=>ue.createComment(""),Me=e=>e===null||typeof e!="object"&&typeof e!="function",vt=Array.isArray,Fr=e=>vt(e)||typeof e?.[Symbol.iterator]=="function",yt=`[ 	
\f\r]`,Pe=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,sn=/-->/g,an=/>/g,ce=RegExp(`>|${yt}(?:([^\\s"'>=/]+)(${yt}*=${yt}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),ln=/'/g,cn=/"/g,fn=/^(?:script|style|textarea|title)$/i,kt=e=>(n,...t)=>({_$litType$:e,strings:n,values:t}),T=kt(1),S=kt(2),jo=kt(3),pe=Symbol.for("lit-noChange"),w=Symbol.for("lit-nothing"),dn=new WeakMap,de=ue.createTreeWalker(ue,129);function hn(e,n){if(!vt(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return on!==void 0?on.createHTML(n):n}var Or=(e,n)=>{let t=e.length-1,r=[],o,i=n===2?"<svg>":n===3?"<math>":"",s=Pe;for(let a=0;a<t;a++){let l=e[a],d,p,c=-1,b=0;for(;b<l.length&&(s.lastIndex=b,p=s.exec(l),p!==null);)b=s.lastIndex,s===Pe?p[1]==="!--"?s=sn:p[1]!==void 0?s=an:p[2]!==void 0?(fn.test(p[2])&&(o=RegExp("</"+p[2],"g")),s=ce):p[3]!==void 0&&(s=ce):s===ce?p[0]===">"?(s=o??Pe,c=-1):p[1]===void 0?c=-2:(c=s.lastIndex-p[2].length,d=p[1],s=p[3]===void 0?ce:p[3]==='"'?cn:ln):s===cn||s===ln?s=ce:s===sn||s===an?s=Pe:(s=ce,o=void 0);let g=s===ce&&e[a+1].startsWith("/>")?" ":"";i+=s===Pe?l+Ir:c>=0?(r.push(d),l.slice(0,c)+un+l.slice(c)+J+g):l+J+(c===-2?a:g)}return[hn(e,i+(e[t]||"<?>")+(n===2?"</svg>":n===3?"</math>":"")),r]},Ee=class e{constructor({strings:n,_$litType$:t},r){let o;this.parts=[];let i=0,s=0,a=n.length-1,l=this.parts,[d,p]=Or(n,t);if(this.el=e.createElement(d,r),de.currentNode=this.el.content,t===2||t===3){let c=this.el.content.firstChild;c.replaceWith(...c.childNodes)}for(;(o=de.nextNode())!==null&&l.length<a;){if(o.nodeType===1){if(o.hasAttributes())for(let c of o.getAttributeNames())if(c.endsWith(un)){let b=p[s++],g=o.getAttribute(c).split(J),u=/([.?@])?(.*)/.exec(b);l.push({type:1,index:i,name:u[2],strings:g,ctor:u[1]==="."?bt:u[1]==="?"?wt:u[1]==="@"?xt:ye}),o.removeAttribute(c)}else c.startsWith(J)&&(l.push({type:6,index:i}),o.removeAttribute(c));if(fn.test(o.tagName)){let c=o.textContent.split(J),b=c.length-1;if(b>0){o.textContent=We?We.emptyScript:"";for(let g=0;g<b;g++)o.append(c[g],Ce()),de.nextNode(),l.push({type:2,index:++i});o.append(c[b],Ce())}}}else if(o.nodeType===8)if(o.data===pn)l.push({type:2,index:i});else{let c=-1;for(;(c=o.data.indexOf(J,c+1))!==-1;)l.push({type:7,index:i}),c+=J.length-1}i++}}static createElement(n,t){let r=ue.createElement("template");return r.innerHTML=n,r}};function ge(e,n,t=e,r){if(n===pe)return n;let o=r!==void 0?t._$Co?.[r]:t._$Cl,i=Me(n)?void 0:n._$litDirective$;return o?.constructor!==i&&(o?._$AO?.(!1),i===void 0?o=void 0:(o=new i(e),o._$AT(e,t,r)),r!==void 0?(t._$Co??=[])[r]=o:t._$Cl=o),o!==void 0&&(n=ge(e,o._$AS(e,n.values),o,r)),n}var mt=class{constructor(n,t){this._$AV=[],this._$AN=void 0,this._$AD=n,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(n){let{el:{content:t},parts:r}=this._$AD,o=(n?.creationScope??ue).importNode(t,!0);de.currentNode=o;let i=de.nextNode(),s=0,a=0,l=r[0];for(;l!==void 0;){if(s===l.index){let d;l.type===2?d=new Te(i,i.nextSibling,this,n):l.type===1?d=new l.ctor(i,l.name,l.strings,this,n):l.type===6&&(d=new _t(i,this,n)),this._$AV.push(d),l=r[++a]}s!==l?.index&&(i=de.nextNode(),s++)}return de.currentNode=ue,o}p(n){let t=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(n,r,t),t+=r.strings.length-2):r._$AI(n[t])),t++}},Te=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(n,t,r,o){this.type=2,this._$AH=w,this._$AN=void 0,this._$AA=n,this._$AB=t,this._$AM=r,this.options=o,this._$Cv=o?.isConnected??!0}get parentNode(){let n=this._$AA.parentNode,t=this._$AM;return t!==void 0&&n?.nodeType===11&&(n=t.parentNode),n}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(n,t=this){n=ge(this,n,t),Me(n)?n===w||n==null||n===""?(this._$AH!==w&&this._$AR(),this._$AH=w):n!==this._$AH&&n!==pe&&this._(n):n._$litType$!==void 0?this.$(n):n.nodeType!==void 0?this.T(n):Fr(n)?this.k(n):this._(n)}O(n){return this._$AA.parentNode.insertBefore(n,this._$AB)}T(n){this._$AH!==n&&(this._$AR(),this._$AH=this.O(n))}_(n){this._$AH!==w&&Me(this._$AH)?this._$AA.nextSibling.data=n:this.T(ue.createTextNode(n)),this._$AH=n}$(n){let{values:t,_$litType$:r}=n,o=typeof r=="number"?this._$AC(n):(r.el===void 0&&(r.el=Ee.createElement(hn(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===o)this._$AH.p(t);else{let i=new mt(o,this),s=i.u(this.options);i.p(t),this.T(s),this._$AH=i}}_$AC(n){let t=dn.get(n.strings);return t===void 0&&dn.set(n.strings,t=new Ee(n)),t}k(n){vt(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,r,o=0;for(let i of n)o===t.length?t.push(r=new e(this.O(Ce()),this.O(Ce()),this,this.options)):r=t[o],r._$AI(i),o++;o<t.length&&(this._$AR(r&&r._$AB.nextSibling,o),t.length=o)}_$AR(n=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);n!==this._$AB;){let r=rn(n).nextSibling;rn(n).remove(),n=r}}setConnected(n){this._$AM===void 0&&(this._$Cv=n,this._$AP?.(n))}},ye=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(n,t,r,o,i){this.type=1,this._$AH=w,this._$AN=void 0,this.element=n,this.name=t,this._$AM=o,this.options=i,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=w}_$AI(n,t=this,r,o){let i=this.strings,s=!1;if(i===void 0)n=ge(this,n,t,0),s=!Me(n)||n!==this._$AH&&n!==pe,s&&(this._$AH=n);else{let a=n,l,d;for(n=i[0],l=0;l<i.length-1;l++)d=ge(this,a[r+l],t,l),d===pe&&(d=this._$AH[l]),s||=!Me(d)||d!==this._$AH[l],d===w?n=w:n!==w&&(n+=(d??"")+i[l+1]),this._$AH[l]=d}s&&!o&&this.j(n)}j(n){n===w?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,n??"")}},bt=class extends ye{constructor(){super(...arguments),this.type=3}j(n){this.element[this.name]=n===w?void 0:n}},wt=class extends ye{constructor(){super(...arguments),this.type=4}j(n){this.element.toggleAttribute(this.name,!!n&&n!==w)}},xt=class extends ye{constructor(n,t,r,o,i){super(n,t,r,o,i),this.type=5}_$AI(n,t=this){if((n=ge(this,n,t,0)??w)===pe)return;let r=this._$AH,o=n===w&&r!==w||n.capture!==r.capture||n.once!==r.once||n.passive!==r.passive,i=n!==w&&(r===w||o);o&&this.element.removeEventListener(this.name,this,r),i&&this.element.addEventListener(this.name,this,n),this._$AH=n}handleEvent(n){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,n):this._$AH.handleEvent(n)}},_t=class{constructor(n,t,r){this.element=n,this.type=6,this._$AN=void 0,this._$AM=t,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(n){ge(this,n)}};var Lr=$t.litHtmlPolyfillSupport;Lr?.(Ee,Te),($t.litHtmlVersions??=[]).push("3.3.3");var gn=(e,n,t)=>{let r=t?.renderBefore??n,o=r._$litPart$;if(o===void 0){let i=t?.renderBefore??null;r._$litPart$=o=new Te(n.insertBefore(Ce(),i),i,void 0,t??{})}return o._$AI(e),o};var St=globalThis,ee=class extends W{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let n=super.createRenderRoot();return this.renderOptions.renderBefore??=n.firstChild,n}update(n){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(n),this._$Do=gn(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return pe}};ee._$litElement$=!0,ee.finalized=!0,St.litElementHydrateSupport?.({LitElement:ee});var Nr=St.litElementPolyfillSupport;Nr?.({LitElement:ee});(St.litElementVersions??=[]).push("4.2.2");var yn=e=>(n,t)=>{t!==void 0?t.addInitializer(()=>{customElements.define(e,n)}):customElements.define(e,n)};var zr={attribute:!0,type:String,converter:Re,reflect:!1,hasChanged:Be},Dr=(e=zr,n,t)=>{let{kind:r,metadata:o}=t,i=globalThis.litPropertyMetadata.get(o);if(i===void 0&&globalThis.litPropertyMetadata.set(o,i=new Map),r==="setter"&&((e=Object.create(e)).wrapped=!0),i.set(t.name,e),r==="accessor"){let{name:s}=t;return{set(a){let l=n.get.call(this);n.set.call(this,a),this.requestUpdate(s,l,e,!0,a)},init(a){return a!==void 0&&this.C(s,void 0,e,a),a}}}if(r==="setter"){let{name:s}=t;return function(a){let l=this[s];n.call(this,a),this.requestUpdate(s,l,e,!0,a)}}throw Error("Unsupported decorator location: "+r)};function Ye(e){return(n,t)=>typeof t=="object"?Dr(e,n,t):((r,o,i)=>{let s=o.hasOwnProperty(i);return o.constructor.createProperty(i,r),s?Object.getOwnPropertyDescriptor(o,i):void 0})(e,n,t)}function te(e){return Ye({...e,state:!0,attribute:!1})}var At="stacked";function mn(e){return e?(Array.isArray(e)?e:[e]).filter(t=>!!t&&!!t.power):[]}var bn=180;function Rt(e){if(e==null||e===!0)return"pulse";if(e===!1)return"off";if(typeof e=="string"){let n=e.trim().toLowerCase();if(n==="pulse"||n==="particles"||n==="off")return n}return null}function Pt(e){if(e==null)return At;if(typeof e=="string"){let n=e.trim().toLowerCase();if(n==="stacked"||n==="side")return n}return null}function wn(e){if(!e||typeof e!="object")throw new Error("ecco-flow-3d-card: invalid configuration");let n=e;if(!n.nodes||typeof n.nodes!="object"||Object.keys(n.nodes).length===0)throw new Error("ecco-flow-3d-card: at least one entry under `nodes:` is required");let t=n.ecco?.tou;for(let r of["slot_start_minutes","slot_target_soc","slot_charge_source","slot_power"]){let o=t?.[r];if(o!==void 0&&(!Array.isArray(o)||o.length!==6))throw new Error(`ecco-flow-3d-card: ecco.tou.${r} must list exactly six entities (slot 1 to slot 6)`)}if(Pt(n.features?.layout)===null)throw new Error("ecco-flow-3d-card: features.layout must be stacked or side");if(Rt(n.scene?.links)===null)throw new Error("ecco-flow-3d-card: scene.links must be pulse, particles or off")}function xn(e,n){return n==="discharge_positive"?e:-e}function _n(e,n){return n==="export_positive"?-e:e}var Hr=150;function $n(e,n,t){let r=n!==null&&t!==null?Math.max(0,n+t):null;return e===null||e===0&&r!==null&&r>Hr?r:Math.max(0,e)}function vn(e,n){if(e!==null)return Math.max(0,e);let t=n.filter(r=>r!==null);return t.length===0?null:Math.max(0,t.reduce((r,o)=>r+o,0))}var Y=5;function Ie(e,n,t){if(n===null)return{id:e,magnitudeW:null,idle:!1,unknown:!0,reversed:!1};let r=Math.abs(n);return{id:e,magnitudeW:r,idle:r<Y,unknown:!1,reversed:t&&n<0}}function kn(e){return[Ie("solar",e.solarW===null?null:Math.max(0,e.solarW),!1),Ie("battery",e.batteryW,!0),Ie("grid",e.gridW,!0),Ie("home",e.homeW===null?null:Math.max(0,e.homeW),!1)]}function Sn(e){return e.id==="home"?!e.reversed:e.reversed}function An(e,n,t,r){let o=s=>Ie("solar",s===null?null:Math.max(0,s),!1),i=o(e);return r>=2&&(n!==null||t!==null)?{card:i,main:o(n),garage:o(t)}:{card:i,main:o(e),garage:null}}function Rn(e){let n=e.filter(t=>!t.unknown);return n.length>0&&n.every(t=>t.idle)}function Pn(e){return e===null?"unknown":e>=Y?"discharging":e<=-Y?"charging":"idle"}function Cn(e){return e===null?"unknown":e>=Y?"importing":e<=-Y?"exporting":"idle"}var Tn=6e3,Ur=2.4,Kr=.45,Mn=2.6,In=15,Xe=4,jr=9,Ct=2.7,Gr=5.4,Mt=2.6,Vr=3.3,Br=.6,En=5.5,Et=3.1,Wr=4.9;function Yr(e){if(!(e>Y))return 0;let n=Math.log(e/Y)/Math.log(Tn/Y),t=Math.min(1,Math.max(0,n));return Math.pow(t,Ur)}function qr(e){return e<750?1:e<3e3?2:e<6e3?3:4}var Xr={intensity:0,moving:!1,dashDurationS:0,dashLen:Xe,gapLen:In-Xe,packetWidthPx:Ct,baseWidthPx:Mt,packetOpacity:0,glowPx:0,ballCount:0,ballDurationS:0,ballRadiusPx:Et};function ne(e,n){if(e.unknown||e.idle||n||e.magnitudeW===null)return Xr;let t=e.magnitudeW,r=Yr(t),o=Math.min(1,t/Tn),i=Xe+r*(jr-Xe);return{intensity:r,moving:!0,dashDurationS:Mn-r*(Mn-Kr),dashLen:i,gapLen:In-i,packetWidthPx:Ct+r*(Gr-Ct),baseWidthPx:Mt+o*(Vr-Mt),packetOpacity:.62+r*.36,glowPx:1.6+r*2.4,ballCount:qr(t),ballDurationS:En-r*(En-Br),ballRadiusPx:Et+r*(Wr-Et)}}var Zr=625,Qr=300;function Tt(e,n){return Math.max(.35,e.ballDurationS*n/Zr)}function Fn(e,n){return!e.moving||!(n>0)?{count:0,durationS:0}:{count:Math.max(1,Math.min(8,Math.round(n*e.ballCount/Qr))),durationS:Tt(e,n)}}var Jr=4.5;function On(e){return .5-.5*Math.cos(2*Math.PI*e/Jr)}var Ln=.05,It=.16,Nn=.2,Ft=.42;function Ot(e){if(e==null||e==="unknown"||e==="unavailable"||e===""||e==="none"||e==="None")return null;let n=Number(e);return Number.isFinite(n)?n:null}function q(e,n){if(e==null||Number.isNaN(e))return"--";let t=n?.power_unit??"auto",r=Math.abs(e);return t==="kw"||t==="auto"&&r>=1e3?`${(e/1e3).toFixed(n?.precision??2)} kW`:`${e.toFixed(n?.precision??0)} W`}function me(e){if(e==null||Number.isNaN(e))return"--";let n=Math.abs(e);return n>=1e4?`${(e/1e3).toFixed(0)} kW`:n>=1e3?`${(e/1e3).toFixed(1)} kW`:`${Math.round(e)} W`}function D(e,n){return e==null||Number.isNaN(e)?"--":`${e.toFixed(n?.energy_precision??1)} kWh`}function fe(e){return e==null||!Number.isFinite(e)?"--":`${Math.round(e)}%`}function X(e){if(e==null||!Number.isFinite(e)||e<0)return"--";let n=Math.round(e);if(n===0)return e>0?"<1 min":"0 min";if(n<60)return`${n} min`;if(n<1440){let o=Math.floor(n/60),i=n%60;return i===0?`${o} h`:`${o} h ${i} min`}let t=Math.floor(n/1440),r=Math.floor(n%1440/60);return r===0?`${t} d`:`${t} d ${r} h`}function Ze(e){if(e==null||!Number.isFinite(e)||e<0)return"--";let n=Math.round(e);if(n===0)return e>0?"<1m":"0m";if(n<60)return`\u2248${n}m`;if(n<1440){let o=Math.floor(n/60),i=n%60;return i===0?`\u2248${o}h`:`\u2248${o}h ${i}m`}let t=Math.floor(n/1440),r=Math.floor(n%1440/60);return r===0?`\u2248${t}d`:`\u2248${t}d ${r}h`}function Qe(e){return e==null||!Number.isFinite(e)?"--":`${e.toFixed(1)} V`}function Je(e){return e==null||!Number.isFinite(e)?"--":`${e.toFixed(2)} Hz`}function re(e){return e==null||!Number.isFinite(e)?"--":`${e.toFixed(1)} \xB0C`}function Lt(e,n){return e===null||n===null||!(n>0)?null:Math.max(0,Math.min(1,e/n))}function be(e){if(e==null||!Number.isFinite(e))return"--:--";let n=(Math.round(e)%1440+1440)%1440;return`${String(Math.floor(n/60)).padStart(2,"0")}:${String(n%60).padStart(2,"0")}`}function Nt(e){return`${String(e.getHours()).padStart(2,"0")}:${String(e.getMinutes()).padStart(2,"0")}`}function we(e){return e===null||!Number.isFinite(e)||e<0?"--":e<5?"just now":e<60?`${Math.floor(e)} s ago`:e<3600?`${Math.floor(e/60)} min ago`:e<86400?`${Math.floor(e/3600)} h ago`:`${Math.floor(e/86400)} d ago`}function I(e,n){return n?e[n]?.state:void 0}function v(e,n){return n?Ot(e[n]?.state):null}function H(e,n){return n?e[n]?.attributes:void 0}function K(e){return e==="on"||e==="true"||e==="True"?"on":e==="off"||e==="false"||e==="False"?"off":"unknown"}var eo=new Map([["s",1/60],["min",1],["h",60],["d",1440]]);function xe(e,n,t){if(!e)return;let r=t==null||t===""?1:eo.get(t);return r!==void 0&&n!==null&&n>=0?n*r:null}var to=["discharging","at_reserve","charging","holding","insufficient_data","stale"];function zn(e){return typeof e=="number"&&Number.isFinite(e)&&e>=0?e:null}function Oe(e,n,t){if(!e||n===void 0)return;let r=t?.status,i=to.includes(r)?r:n!==null?"discharging":"insufficient_data";i==="discharging"&&n===null&&(i="insufficient_data");let s=i==="discharging"||i==="at_reserve",a=typeof t?.summary=="string"&&t.summary.trim()!==""?t.summary:null;return{status:i,minutes:s?n:null,low:i==="discharging"?zn(t?.minutes_low):null,high:i==="discharging"?zn(t?.minutes_high):null,beyondHorizon:i==="discharging"&&t?.beyond_horizon===!0,solarAssisted:i==="discharging"&&t?.solar_assisted===!0,summary:a}}var Dn="Over 3 days";function zt(e){switch(e.status){case"discharging":return e.beyondHorizon?Dn:`${Ze(e.minutes)} to reserve`;case"at_reserve":return"At reserve";case"charging":return"Charging";case"holding":return"Holding";case"stale":return"Telemetry stale";default:return"Insufficient data"}}function Hn(e){if(!e)return{value:"--",sub:"No runtime entity",tone:"muted"};switch(e.status){case"discharging":return{value:e.beyondHorizon?">3 d":Ze(e.minutes),sub:e.beyondHorizon?"to reserve (estimate)":e.low!==null&&e.high!==null?`to reserve \xB7 likely ${X(e.low)} to ${X(e.high)}`:"to reserve (estimate)",tone:"ok"};case"at_reserve":return{value:"At reserve",sub:e.summary??"At or below the reserve",tone:"warn"};case"charging":return{value:"Charging",sub:"No discharge estimate while charging",tone:"ok"};case"holding":return{value:"Holding",sub:"Neither charging nor discharging",tone:"muted"};case"stale":return{value:"Stale",sub:"Estimate paused: telemetry stale",tone:"warn"};default:return{value:"--",sub:e.summary??"Insufficient data",tone:"muted"}}}function et(e){if(e.status!=="discharging")return`Time to reserve: ${e.summary??zt(e)}`;let n=[e.beyondHorizon?`${Dn} until the batteries reach the configured reserve at recent usage`:`Approximately ${X(e.minutes)} until the batteries reach the configured reserve at recent usage`];return!e.beyondHorizon&&e.low!==null&&e.high!==null&&n.push(`likely ${X(e.low)} to ${X(e.high)}`),e.solarAssisted&&n.push("solar-assisted, so it shortens as solar output falls"),n.push("an estimate, not a guarantee"),`Time to reserve: ${n.join("; ")}`}function Un(e,n){if(!e)return{value:"Not available",sub:"No ECCO entity provides a time to charge target",tone:"muted"};let t=xe(e,v(n,e),H(n,e)?.unit_of_measurement);return t==null?{value:"--",sub:"Entity has no value",tone:"muted"}:{value:Ze(t),sub:"to charge target (entity value)",tone:"ok"}}var no=/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;function ro(e){if(!e)return null;let n=no.exec(e.trim());if(!n)return null;let t=new Date(Number(n[1]),Number(n[2])-1,Number(n[3]),Number(n[4]),Number(n[5]),Number(n[6]));return Number.isNaN(t.getTime())?null:t}function oo(e,n,t){return t?"Active \xB7 end time unavailable":n===null?"Active":e===null||e<=0?`Ends ${Nt(n)} \xB7 ending`:`Ends ${Nt(n)} \xB7 ${X(e)} left`}function Dt(e,n,t){let r={phase:"unknown",value:"--",sub:"Not configured",tone:"muted",remainingMin:null,endsAt:null,endTimeUnavailable:!1};if(!e.anyConfigured)return r;let o=(e.scheduleStatus??"").trim().toUpperCase(),i=ro(e.endsAtText),s=(e.endsAtText??"").toLowerCase().includes("unavailable"),a=i?(i.getTime()-n)/6e4:null;if(e.active==="on"){let l=oo(a,i,s);return t==="dump"&&e.exportPowerW!==null&&e.exportPowerW!==void 0&&(l=`${l} \xB7 ${Math.round(e.exportPowerW)} W export`+(e.stopSoc!==null&&e.stopSoc!==void 0?` \xB7 stop ${Math.round(e.stopSoc)}%`:"")),{phase:"active",value:"Active",sub:l,tone:"accent",remainingMin:a,endsAt:i,endTimeUnavailable:s}}if(o==="STARTING")return{phase:"starting",value:"Starting",sub:"Scheduled start in progress",tone:"accent",remainingMin:null,endsAt:null,endTimeUnavailable:!1};if(o==="ARMED"){let l=typeof e.scheduleAttrs?.scheduled_start=="string"?e.scheduleAttrs.scheduled_start:null,d=Ot(String(e.scheduleAttrs?.duration_minutes??""));return{phase:"armed",value:"Armed",sub:`Scheduled ${l?l.slice(0,5):"--:--"}`+(d!==null?` \xB7 ${X(d)}`:""),tone:"ok",remainingMin:null,endsAt:null,endTimeUnavailable:!1}}if(o==="FAILED")return{phase:"failed",value:"Failed",sub:"Last scheduled run failed \xB7 see Energy Actions",tone:"alert",remainingMin:null,endsAt:null,endTimeUnavailable:!1};if(e.active==="off"){let l=o==="COMPLETED";return{phase:l?"completed":"standby",value:l?"Completed":"Standby",sub:l?"Last scheduled run completed":"No session running",tone:"muted",remainingMin:null,endsAt:null,endTimeUnavailable:!1}}return{phase:"unknown",value:"--",sub:"Lease state unavailable",tone:"muted",remainingMin:null,endsAt:null,endTimeUnavailable:!1}}function Kn(e,n,t){let r={slot:null,startMin:null,endMin:null,minutesToChange:null,value:"--",sub:"Schedule unavailable",tone:"muted"};if(e.length!==6||e.some(s=>s===null))return r;if(t==="off")return{...r,sub:"Schedule invalid",tone:"warn"};let o=e,i=(Math.floor(n)%1440+1440)%1440;for(let s=0;s<6;s++){let a=(o[s]%1440+1440)%1440,l=(o[(s+1)%6]%1440+1440)%1440;if(a<l?i>=a&&i<l:i>=a||i<l){let p=(l-i+1440)%1440;return{slot:s+1,startMin:a,endMin:l,minutesToChange:p,value:`Slot ${s+1}`,sub:`${be(a)}\u2013${be(l)} \xB7 ${X(p)} left`,tone:"accent"}}}return{...r,sub:"No slot matches the current time",tone:"warn"}}function jn(e){return e.getHours()*60+e.getMinutes()}function Fe(e){return e.replace(/^.*?\./,"").replace(/^ecco_health_/,"").replace(/^ecco_/,"").replace(/_/g," ")}var io="RTC_CORRECTION_ACTIVE",so="clock correction running";function ao(e){let n=e?.reason_codes;return Array.isArray(n)?n.filter(t=>typeof t=="string").map(t=>t.trim().toUpperCase()):typeof n=="string"?n.toUpperCase().match(/[A-Z][A-Z0-9_]+/g)??[]:[]}function tt(e,n){let t=(I(n,e)??"").trim().toUpperCase();if(t==="HEALTHY")return{word:"Healthy"};if(t==="DEGRADED")return{word:"Degraded"};if(t==="FAILED")return{word:"Failed"};if(t==="WARNING"){let r=ao(H(n,e));return r.length===1&&r[0]===io?{word:"Healthy",note:so}:{word:"Warning"}}return{word:"Unknown"}}function Le(e,n,t){let r=[],o=[],i=[],s=[],a=[];for(let u of e){let f=tt(u,t);f.word==="Failed"?r.push(Fe(u)):f.word==="Degraded"?o.push(Fe(u)):f.word==="Warning"?i.push(Fe(u)):f.word==="Unknown"?s.push(Fe(u)):f.note&&!a.includes(f.note)&&a.push(f.note)}let l=n.filter(u=>K(I(t,u))==="on").map(Fe),d=e.length,p=e.length+n.length,c={failed:r,degraded:o,warning:i,unknown:s,attention:l,notes:a,sensorCount:d};if(p===0)return{grade:"UNKNOWN",value:"--",sub:"No health entities configured",tone:"muted",...c};let b=u=>u.slice(0,2).join(", ")+(u.length>2?` +${u.length-2}`:"");if(r.length>0||l.length>0){let u=[...r,...l];return{grade:"FAILED",value:"Attention",sub:b(u),tone:"alert",...c}}if(o.length>0)return{grade:"DEGRADED",value:"Degraded",sub:b(o),tone:"warn",...c};if(i.length>0)return{grade:"WARNING",value:"Check",sub:b(i),tone:"warn",...c};if(s.length===e.length&&e.length>0)return{grade:"UNKNOWN",value:"Unknown",sub:"Health entities unavailable",tone:"muted",...c};let g=a.length>0?` \xB7 ${a.join(", ")}`:"";return s.length>0?{grade:"HEALTHY",value:"Nominal",sub:`${s.length} unknown: ${b(s)}${g}`,tone:"ok",...c}:{grade:"HEALTHY",value:"Nominal",sub:`${e.length} subsystems healthy${g}`,tone:"ok",...c}}function Gn(e,n,t,r,o){let i=null;for(let a of e){if(!a)continue;let l=n[a]?.last_updated;if(!l)continue;let d=Date.parse(l);Number.isFinite(d)&&(i===null||d>i)&&(i=d)}let s=i===null?null:Math.max(0,(r-i)/1e3);return t==="off"?{ageS:s,stale:!0,reason:"telemetry_offline",telemetry:t}:o>0&&s!==null&&s>o?{ageS:s,stale:!0,reason:"age",telemetry:t}:{ageS:s,stale:!1,reason:null,telemetry:t}}function Vn(e,n){if(e){let r=typeof e.attributes?.elevation=="number"?e.attributes.elevation:null;if(e.state==="above_horizon")return r!==null&&r<8?"dusk":"day";if(e.state==="below_horizon")return r!==null&&r>-6?"dusk":"night"}let t=n.getHours();return t>=8&&t<18?"day":t>=6&&t<8||t>=18&&t<20?"dusk":"night"}function Bn(e){let n=[],t=e.health;(t.failed.length>0||t.attention.length>0)&&n.push({text:"Attention",tone:"alert"}),e.gridConnected==="off"&&n.push({text:"Grid disconnected",tone:"alert"});for(let o of e.sessions)o.view.phase==="failed"&&n.push({text:`${o.name} failed`,tone:"alert"});t.degraded.length>0&&n.push({text:"Degraded",tone:"warn"}),t.warning.length>0&&n.push({text:"Check",tone:"warn"});for(let o of e.sessions)o.view.phase==="active"?n.push({text:`${o.name} active`,tone:"accent"}):o.view.phase==="starting"&&n.push({text:`${o.name} starting`,tone:"accent"});if(n.length===0){if(t.grade==="UNKNOWN")return{open:!1,tone:"muted",word:"Health unknown",reasons:[]};if(t.unknown.length>0){let o=t.unknown.length;return{open:!1,tone:"muted",word:t.notes.length>0?`${o} unknown \xB7 ${t.notes.join(", ")}`:`${o} unknown`,reasons:[]}}return{open:!1,tone:"ok",word:t.notes.length>0?`All healthy \xB7 ${t.notes.join(", ")}`:"All healthy",reasons:[]}}return{open:!0,tone:n.some(o=>o.tone==="alert")?"alert":n.some(o=>o.tone==="warn")?"warn":"accent",word:n.slice(0,2).map(o=>o.text).join(" \xB7 "),reasons:n.map(o=>o.text)}}function Wn(e,n){return e||n}function Ht(e,n){return e.phase==="active"||e.phase==="starting"||e.phase==="armed"||e.phase==="failed"?!0:e.phase==="unknown"&&n}function Yn(e){return!!e&&e.status!=="discharging"&&e.status!=="at_reserve"}function qn(e){if(e.sensorCount===0)return null;let n=e.failed.length+e.degraded.length+e.warning.length+e.unknown.length;return`${Math.max(0,e.sensorCount-n)} of ${e.sensorCount} subsystems healthy`}function Xn(e,n,t){if(e.slot===null||e.startMin===null||e.endMin===null)return{label:"Inverter schedule now",value:"--",note:e.sub};let r=n&&n!=="unknown"&&n!=="unavailable"?n:null,o=[`${be(e.startMin)}\u2013${be(e.endMin)}`];return r&&o.push(r),t!==null&&o.push(fe(t)),{label:"Inverter schedule now",value:e.value,note:o.join(" \xB7 ")}}function Zn(e,n,t){let r=[];return e&&r.push(`Solar ${e}`),n&&r.push(`Home ${n}`),t&&r.push(`${t} from solar`),r.join(" \xB7 ")}function Qn(e,n,t,r,o){let i=n!==null?`${o(n)} still expected`+(t!==null?` \xB7 ${o(t)} so far`:""):t!==null?`${o(t)} generated so far`:r?"Remaining forecast unavailable":"No forecast entity configured";return{value:o(e),sub:i,known:e!==null}}var Jn={bright_summer_day:"00_bright_summer_day.png",soft_clear_day:"01_soft_clear_day.png",misty_morning:"02_misty_morning.png",golden_hour:"03_golden_hour.png",clear_night:"04_clear_night.png",rainy_day:"05_rainy_day.png",storm_night:"06_storm_night.png",winter_clear_day:"07_winter_clear_day.png",christmas_day:"08_christmas_day.png",christmas_night:"09_christmas_night.png"},er=Object.keys(Jn);function lo(e,n){return e===12||e===1&&n<=3}function co(e){return e.sunUp!==null?!e.sunUp:e.weather==="clear-night"?!0:e.hour<7||e.hour>=19}function uo(e){return e.elevation===null||e.elevation<-6||e.elevation>15?!1:e.rising!==null?!e.rising:e.hour>=15}function tr(e){let n=co(e),t=(e.weather??"").toLowerCase();return lo(e.month,e.day)?n?"christmas_night":"christmas_day":!n&&(t==="snowy"||t==="snowy-rainy")?"winter_clear_day":n&&(t==="lightning"||t==="lightning-rainy"||t==="exceptional")?"storm_night":!n&&(t==="rainy"||t==="pouring")?"rainy_day":!n&&t==="fog"?"misty_morning":uo(e)?"golden_hour":t==="clear-night"||n&&["sunny","partlycloudy","cloudy","windy",""].includes(t)||n?"clear_night":t==="partlycloudy"?"soft_clear_day":t==="sunny"||t==="windy"||t==="clear"?"bright_summer_day":"soft_clear_day"}function nr(e,n,t){let r=t?.[n]??Jn[n];return/^(\/|\.|[a-z]+:)/i.test(r)&&t?.[n]?r:(e.endsWith("/")?e:e+"/")+r}function rr(e){return e==="clear_night"||e==="storm_night"||e==="christmas_night"}var oe={sun:"M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",pylon:"M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",home:"M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",battery:"M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",clock:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",plug:"M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",target:"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",leaf:"M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",swap:"M4 8h13l-3-3M20 16H7l3 3",heart:"M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",chevron:"M9 6l6 6-6 6",forecast:"M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",inverter:"M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",alert:"M12 3l10 18H2L12 3zM12 10v5M12 18v.5",moon:"M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z"};var h=(...e)=>Array.from({length:Math.floor(e.length/2)},(n,t)=>({x:e[2*t],y:e[2*t+1]})),nt={canvas:{width:1448,height:1086},perspective:{X:{field:[12.105,-6.495,14.665,9.607,-3.853,4.53],size:[1448,1086]},Y:{field:[-8.448,-2.224,-7.895,.724,-1.106,.985],size:[1448,1086]},Z:{field:[90,0,0,0,0,0],size:[1448,1086]},S_main:{field:[-38.14,-9.444,-5.991,-6.568,-9.7,-4.422],size:[1448,1086]},S_garage:{vp:{x:-820.3,y:-370.7}}},anchors:{main_pv:{x:610,y:335,label:"Array 1 (main roof)"},garage_pv:{x:1140,y:500,label:"Array 2 (garage roof)"},battery_cabinet:{x:150,y:512,label:"Battery cabinet"},inverter:{x:1002,y:624,label:"Inverter"},pylon_light:{x:1319.5,y:89.5,label:"Pylon top light"},house:{x:784,y:594.5,label:"House connection (wall light)"},chimney:{x:952,y:300,label:"Chimney"}},underside:{from:{x:958,y:621.8},to:{x:1010.5,y:642.8}},power:{solarMain:[{x:752.8,y:375},{x:825.4,y:289.9},{x:924,y:312.3},{x:924,y:485.4},{x:1100.5,y:572},{x:1100.5,y:735.5},{x:1050.8,y:749.1},{x:961,y:712.6},{x:1007,y:699.3},{x:1007,y:641.4}],solarGarage:[{x:1299.4,y:503},{x:1323.6,y:513},{x:1118.5,y:566},{x:1118.5,y:735.5},{x:1127.9,y:739.3},{x:1049.6,y:760.8},{x:926.9,y:710.4},{x:991.5,y:691.9},{x:991.5,y:635.2}],battery:[{x:136,y:523.5},{x:167.7,y:535.1},{x:197.7,y:528.5},{x:532,y:654.7},{x:546.6,y:660.2},{x:653.6,y:700.6},{x:702.4,y:719},{x:744.2,y:734.8},{x:775.1,y:746.5},{x:842.7,y:727.2},{x:985.5,y:686.5},{x:985.5,y:632.8}],grid:[{x:1259,y:228.5},{x:970.8,y:290.5},{x:970.8,y:470},{x:936.7,y:478.1},{x:1109.5,y:561.6},{x:1109.5,y:738.5},{x:1049.9,y:754.8},{x:943.8,y:711.4},{x:998.5,y:695.7},{x:998.5,y:638}],home:[{x:978.5,y:630},{x:978.5,y:644},{x:954.5,y:635.2},{x:954.5,y:535.5},{x:931.5,y:528.2},{x:784,y:564},{x:784,y:594.5}]},buried:{battery:[[3,4],[5,6],[7,9]]},cards:{solar:{at:{x:760,y:10},align:"top-right"},grid:{at:{x:1164.5,y:10},align:"top-right"},battery:{at:{x:381,y:1076},align:"bottom-right"},home:{at:{x:1040,y:928},align:"top-left"}},cardsCompact:{solar:{at:{x:757,y:10},align:"top-right"},grid:{at:{x:1248,y:10},align:"top-right"},battery:{at:{x:10,y:1076},align:"bottom-left"},home:{at:{x:1008,y:926},align:"top-left"}},compactFrom:2.8,info:{solarInfoMain:{card:"solar",port:{side:"bottom",at:.55},elbow:["Z","X"],points:[{x:625,y:226},{x:625,y:296}]},solarInfoGarage:{card:"solar",port:{side:"bottom",at:.925},elbow:["Z","X"],points:[{x:1045,y:264.5},{x:1045,y:490}]},batteryInfo:{card:"battery",port:{side:"top",at:.2875,x:127.5},points:[{x:127.5,y:502}]},gridInfo:{card:"grid",port:{side:"right",at:.2725},elbow:["X","Z"],points:[{x:1319.5,y:92.8}]},homeInfo:{card:"home",port:{side:"top",at:.4,x:1131},elbow:["Z","X"],points:[{x:1e3,y:571}]}},bend:{},traces:[{label:"W6 painted service wire (pylon LL insulator -> chimney right edge), Y",points:h(1259,228.5,1239,233.3,1215,240.7,1191,247.7,1167,254.4,1143,260.6,1127,263.7,1103,267,1079,271.9,1055,275.6,1031,278.1,1007,282.2,991,285,971,286)},{label:"W8 painted wire into the chimney (the grid lands at its contact)",points:h(1071,280.4,1047,283.8,1023,286.2,999,288.2,971,291)},{label:"pylon LL insulator, Z",points:h(1259,199.5,1259,229)},{label:"chimney right (back) edge, Z",points:h(970.6,281,970.6,468.5)},{label:"chimney foot on garage roof, Y",points:h(970.6,468.5,935.6,475.5)},{label:"chimney left edge / gable-glazing frame junction, Z",points:h(924,312.3,924,485.4)},{label:"garage front-left verge tile edge, S_garage",points:h(930,475.5,1108,560)},{label:"garage front-left fascia bottom = top of inverter wall, S_garage",points:h(924.4,486.5,1114.9,577.6)},{label:"garage front corner, Z",points:h(1109.5,575.5,1109.5,738.5)},{label:"door-wall eave tile edge / gutter, Y",points:h(1119.5,565.4,1349,506.8)},{label:"corner downpipe (gooseneck + vertical), Z",points:h(1130.3,571.5,1127.5,580.8,1119.5,588,1118.5,592,1118.5,733,1121.5,736)},{label:"ridge-cap underside shadow line, X (Array 1 route to the chimney)",points:h(815,287.5,924,312.3)},{label:"Array 1 right frame edge, S_main",points:h(809.7,306.8,688,446)},{label:"Array 2 frame L-F-R-B",points:h(987.2,481.9,1114.7,544.6,1298.9,499.6,1170.8,445,987.2,481.9)},{label:"inverter wall plinth bottom / paving, X",points:h(968,682.5,1109.5,738.5)},{label:"door wall base (corner to door jamb), Y",points:h(1109.5,738.5,1133,730.8)},{label:"landing riser-1 foot Y3",points:h(834,719.9,962,682.1)},{label:"lower-step nosing Y4 (battery C2 track)",points:h(841,728.3,972,690.3)},{label:"step foot / gravel junction Y5",points:h(841,739.4,975,699.1)},{label:"pot + EV loop front clearance (inner X track reference)",points:h(1009,724,1025,731,1054,739,1068,738.5,1078,735)},{label:"inverter underside front edge = connection bar, X",points:h(958,621.8,1010.5,642.8)},{label:"painted cable C1",points:h(978.5,639,978.5,680,977,683,974,684.2,967,682.5)},{label:"painted cable C2",points:h(985.5,642,985.5,687,984,690.5,980,692.5,975,693.5)},{label:"painted cable C3",points:h(991.5,645,991.5,691,989.5,694.5,984,696,977,696.5)},{label:"painted cable C4",points:h(998.5,648,998.5,693,996.5,697.5,990,699,978,699)},{label:"painted cable C5",points:h(1007,650,1007,692,1005,697.5,1e3,700.5,991,702.5,979,701.5)},{label:"inverter front face, left edge, Z (the home feed runs up beside it)",points:h(957.5,534,957.5,622)},{label:"internal corner, garage wall / house wall, Z (the home feed turns onto the house wall)",points:h(931.5,490,931.5,618)},{label:"upper window bottom edge, Y (top of the home feed's wall band)",points:h(825,538,918,515)},{label:"dining glazing top edge, Y (bottom of the home feed's wall band)",points:h(795,577.5,916,547.5)},{label:"wall light left of the dining glazing (the home feed ends on it)",points:h(784,595.5,784,609.5)},{label:"battery cabinet front-base ground line, Y (battery exit)",points:h(119.5,527,203.5,509)},{label:"rear path / lawn edge, Y (battery lawn turn)",points:h(100,549.5,320,502.5)},{label:"patio slab front riser foot, X (battery, to the patio corner)",points:h(316,573.5,490,638.8)},{label:"tiered planter box A right face (the battery comes out from behind it)",points:h(842,716,842,745)}],obstacles:[{label:"lawn:flowerbed_lower_left",points:h(47,568,55,575,82,577,112,582,130,595,150,602,175,602,200,612,250,625,265,620,290,627.5,315,637.5,340,655,365,667.5,385,662.5,415,662.5,440,652.5,457.5,640,470,636,490,644,503,646,512,650,518,662,532,677,525,684,334,734.6,325,745,245,721,145,686,100,677,67,660,33,647,0,640,0,575,12,572,28,563,42,562)},{label:"foreground:hedge_front_row",points:h(88,668,125,683,250,722,300,747,350,757,450,787,500,804,550,818,600,835,650,855,690,866,698,880,692,935,690,992,88,775)},{label:"foreground:car",points:h(1188,700,1190,672,1197,660,1215,652,1240,645,1300,632,1330,630,1360,634,1395,645,1420,662,1440,680,1448,690,1448,763,1430,768,1360,780,1340,782,1320,780,1305,762,1268,752,1235,735,1215,730,1197,728,1190,715)},{label:"foreground:bedB_front_raised_bed_planting",points:h(694,862,720,856,760,850,790,856,800,866,962,820,980,840,1015,888,706,970,692,962,690,935,692,880)},{label:"front:flowerbed_front",points:h(605,750,612,720,626,700,655,701,690,698,706,727,782,760,810,752,842,756,860,766,900,768,928,790,928,800,721,800)},{label:"lawn:planting_bed_lower_right",points:h(604,752,622,712,640,704,660,702,680,705,700,722,712,730,790,761.5,800,775,800,838,604,754.8)},{label:"foreground:bedA_rear_bed_planting",points:h(605,748,612,712,650,710,705,725,750,742,790,760,830,768,870,772,910,782,966,800,966,806,800,852,785,852,605,752)},{label:"garage:Left pot + plant on top step",points:h(906,628,912,619,922,613,935,612,946,616,953,624,952,633,945,640,945,666,936,671,915,668,914,642,907,637)},{label:"garage:EV charger cable drop + ground loop",points:h(1079,679,1085,679,1086,720,1084,729,1078,735,1068,738.5,1054,739,1046,736.5,1040.5,731,1041,726,1078,726)},{label:"lawn:sofa",points:h(389,549,394,543,430,535,472,528,540,550,548,557,525,587,470,568,440,576,415,587,390,578)},{label:"lawn:hedge_lower_left",points:h(0,640,33,647,67,660,100,677,267,728,345,750,362,760,0,760)},{label:"lawn:planting_house_corner",points:h(355,515,360,500,378,491,437,479,445,485,447,530,430,532,400,540,388,548,383,556,360,548,356,535)},{label:"foreground:ev_charger_and_cable",points:h(1072,634,1096,634,1096,680,1087,684,1087,733,1078,739,1045,739,1040,731,1048,724,1078,726,1078,684,1072,680)},{label:"front:tiered_planters",points:h(746,700,760,692,775,700,815,695,838,712,842,722,841,748,800,750,752,750,745,735,748,715)},{label:"garage:Large pot + plant below-right of inverter",points:h(1008,690,1011,681,1019,674,1030,670,1041,672,1050,680,1053,690,1051,699,1051,725,1025,731,1009,724)},{label:"garage:Shrubs / trees right of and behind garage",points:h(1339.5,620.5,1339.5,521,1356,509,1349,505,1300,486,1250,462,1200,446,1172,435,1165,420,1448,420,1448,652)},{label:"lawn:shrub_left_of_cabinet",points:h(0,458,20,452,38,468,52,490,70,530,70,547,28,563,12,572,0,575)},{label:"front:plant_pot_porch_right",points:h(660,640,668,612,690,605,712,615,726,632,712,655,703,660,703,697,672,697,671,662,658,655)},{label:"front:plant_pots_by_downpipe",points:h(702,672,712,652,732,646,752,660,758,680,752,690,750,715,718,715,717,707,703,707)},{label:"garage:EV charger body",points:h(1072,640,1074,636,1083,634.5,1093,635,1096,638,1096,674,1093,679,1076,679,1072,675)},{label:"garage:Garage door",points:h(1133.4,596.3,1313.7,547,1313,628,1290,636,1247,641,1215,648,1199,657,1192,668,1190,702.3,1134,720.1)},{label:"garage:Raised flowerbed with planting",points:h(840,760,900,768,924,776,944,812,967.5,817.5,967.5,845,985,860,995,900,840,900)},{label:"front:plant_pot_under_dining",points:h(775,668,783,650,800,645,820,652,827,668,816,682,815,708,788,708,787,684)},{label:"garage:Path light 1",points:h(929.5,777,935,774.5,940.5,777,940.5,811,944,812,944,817.5,924,817.5,924,812,929.5,811)},{label:"lawn:rear_fence_bed",points:h(204,410,225,380,440,380,440,461,320,483,318,486.8,205,510.1)},{label:"lawn:pot_P3_conifer_by_house_corner",points:h(380,450,385,420,398,385,410,379,425,395,430,430,428,452,415,466,396,466)},{label:"lawn:pot_P4_patio",points:h(311,545,318,528,335,518,352,522,360,535,356,551,354,573,328,573,325,551)},{label:"lawn:pot_P6_by_porch",points:h(515,590,522,575,540,570,558,580,560,600,547,603,546,627,523,628,521,602)},{label:"lawn:pot_P7_by_porch",points:h(543,612,548,598,560,592,575,600,577,615,573,616,573,640,549,641,547,616)},{label:"front:porch_entrance_glazing",points:h(597.5,506,617,508,664,539,665,674,597.5,648)},{label:"garage:Small plant beside step",points:h(949,663,950,655,954,650,959,650,963,655,963,663,960,670,951,670)},{label:"lawn:pot_P2_right_of_cabinet",points:h(205,470,212,455,228,452,245,460,244,483,241,505,211,506)},{label:"lawn:pot_P5_patio",points:h(357,530,365,518,380,520,386,535,381,566,361,567)},{label:"roof:skylight",points:h(790,381.5,825.5,388.5,776,456.5,740,442.5)},{label:"roof:gable_glazing_upper",points:h(824.5,462.6,915,347.5,915,517,824.5,535.5)},{label:"roof:right_gable_glazing",points:h(971,332.5,1014.5,364.5,1014.5,460,971,468)},{label:"front:raised_bed_left",points:h(520,653,530,655,545,680,561,679,561,703,520,713)},{label:"lawn:pot_P1_left_of_cabinet",points:h(74,500,82,487,98,484,112,490,112,541,80,541)},{label:"foreground:hedge_left_end_top_corner",points:h(0,640,20,640,32,646,30,660,20,676,0,679)},{label:"front:dining_glazing",points:h(795,577.5,916,547.5,916,659.5,795,694)},{label:"front:bollard_left",points:h(533,642,545,642,546,670,549,679,531,680,533,670)},{label:"front:bollard_mid",points:h(688,686,698,686,698,712,700,718,686,718,688,712)},{label:"front:bollard_steps",points:h(829,734,838,734,838,750,840,756,827,756,829,750)},{label:"lawn:coffee_table",points:h(430.5,576,466,571.5,494,583,493,600,465,606,431,594)},{label:"roof:wall_light_front_left",points:h(452,464,456,463.5,459,465,459,473,451.5,473)},{label:"roof:wall_light_gable_by_corner",points:h(780.5,597,784,595.5,787.5,597,787.5,608,784,609.5,780.5,608)},{label:"front:first_floor_window",points:h(825,464,853,420,916,420,918,515,825,538)},{label:"garage:Path light on right garden wall",points:h(1394.5,615,1398,612,1402,614,1402.5,637,1395,637)},{label:"garage:Path light 2",points:h(983,854,988.5,852,994,854,995,895,982,895)},{label:"foreground:path_light_PL_a",points:h(135,666,146,666,146,691,135,691)},{label:"foreground:path_light_PL_b",points:h(325,724,335,724,335,749,325,749)},{label:"foreground:path_light_PL_g",points:h(693,864,704,864,704,897,693,897)},{label:"foreground:path_light_PL_h",points:h(756,925,770,925,770,956,756,956)},{label:"front:porch_lamp_left",points:h(583,552,591,552,591,568,583,568)},{label:"front:porch_lamp_right",points:h(671,575,679,575,679,591,671,591)},{label:"front:mini_downlight",points:h(733.5,626,739.5,626,739.5,632.5,733.5,632.5)},{label:"garage:Patio glazing, right part",points:h(880,557.2,915.5,548.5,915.5,661,880,668)},{label:"garage:Upper window, right part",points:h(880,427,914.5,420,914.5,517,880,523.5)},{label:"lawn:path_light_PL1",points:h(74,522,83,522,83,550,74,550)},{label:"lawn:path_light_PL2",points:h(245,467,252.5,467,252.5,500,245,500)},{label:"lawn:path_light_PL3",points:h(358,448,364.5,448,364.5,474,358,474)},{label:"lawn:path_light_PL6",points:h(533,642,543,642,543,679,533,679)},{label:"lawn:path_light_PL7",points:h(689,686,697.5,686,697.5,717.5,689,717.5)},{label:"lawn:patio_glazing_approx",points:h(477,452,575,497,575,585,477,548)},{label:"lawn:porch_door",points:h(602,508,641,525,641,664,605,649)},{label:"lawn:porch_side_glazing",points:h(641,525,665,538,665,674,641,664)},{label:"lawn:white_wall_glazing_approx",points:h(795,568,820,560,820,678,795,688)}],equipment:[{label:"Array 1",x:478,y:256,w:334,h:192},{label:"Array 2",x:985,y:443,w:316,h:112},{label:"Battery cabinet",x:93,y:393,w:114,h:134},{label:"Inverter",x:954,y:526,w:72,h:124},{label:"Pylon",x:1252,y:84,w:136,h:348},{label:"Chimney",x:905,y:256,w:72,h:222},{label:"EV charger",x:1066,y:626,w:34,h:60},{label:"Car",x:1183,y:622,w:265,h:165}],nodes:{solarMain:["array1_right_frame_outer_side_at_row_divider_junction","ridge_cap_underside_above_array1_TR_corner","ridge_end_at_chimney_left_edge (roof top-right corner)","garage_fascia_bottom_left_end","garage_fascia_bottom_at_garage_outer_end","inverter_wall_base_beside_garage_corner","ground_turn_onto_inner_X_track","bundle_turn_into_C5_track","C5_riser_base","C5_gland_on_underside_edge"],solarGarage:["array2_frame_R_corner","eave_gutter_below_R","eave_gutter_at_downpipe_head_roof_front_corner","downpipe_foot","downpipe_shoe_kick","ground_turn_onto_outer_X_track","bundle_turn_into_C3_track_at_step_foot","C3_riser_base","C3_gland_on_underside_edge"],battery:["cabinet_exit_front_base_below_status_strip","rear_path_lawn_edge_turn","patio_riser_foot_line_on_lawn_edge","behind bollard_left, path_light_PL6 (hidden from here)","open paving (drawn from here)","behind bollard_mid, flowerbed_front, path_light_PL7, planting_bed_lower_right (hidden from here)","open paving (drawn from here)","behind tiered_planters (hidden from here)","corner under the tiered planters (hidden)","lower-step nosing past planter box A (drawn to the inverter)","C2_riser_base","C2_gland_on_underside_edge"],grid:["pylon_LL_insulator_bottom (W6 attachment)","chimney_right_edge_below_cap (W8 contact; W6 contact 4.5 px above)","chimney_right_edge_foot_on_garage_roof","chimney_front_foot_on_verge_tile_edge","verge_tile_edge_above_garage_front_corner","garage_front_corner_base","ground_turn_onto_middle_X_track","bundle_turn_into_C4_track_at_step_foot","C4_riser_base","C4_gland_on_underside_edge"],home:["C1_gland_on_underside_edge","C1_drop_below_gland","turn_under_inverter_bottom_left_corner","inverter_left_side_at_top (turn into the corner)","internal_corner_garage_wall_house_wall","house_wall_band_above_wall_light","wall_light_top (home end)"]}},Ne=e=>!!e&&Number.isFinite(e.x)&&Number.isFinite(e.y),Ut=(e,n)=>Array.isArray(e)&&e.length>=n&&e.every(Ne)?e.map(t=>({x:t.x,y:t.y})):null,U=e=>!!e&&typeof e=="object"&&!Array.isArray(e),ie=e=>typeof e=="number"&&Number.isFinite(e),V=(e,n)=>typeof n=="string"&&Object.prototype.hasOwnProperty.call(e,n),po=["top-left","top-right","bottom-left","bottom-right","top-center","bottom-center"],fo=["top","bottom","left","right"],or=(e,n)=>{if(!Array.isArray(e))return null;let t=[];for(let r of e){let o=U(r)&&typeof r.label=="string"?Ut(r.points,n):null;if(!o)return null;t.push({label:r.label,points:o})}return t};function ir(e,n){if(!U(n))return e;let t={...e.anchors};for(let[g,u]of Object.entries(U(n.anchors)?n.anchors:{}))!U(u)||!V(t,g)||(t[g]={x:ie(u.x)?u.x:t[g].x,y:ie(u.y)?u.y:t[g].y,label:typeof u.label=="string"?u.label:t[g].label});let r={...e.perspective};for(let[g,u]of Object.entries(U(n.perspective)?n.perspective:{})){if(g==="__proto__")continue;let f=u;f&&Ne(f.vp)?r[g]={vp:{x:f.vp.x,y:f.vp.y}}:f&&Array.isArray(f.field)&&f.field.length===6&&f.field.every(Number.isFinite)&&Array.isArray(f.size)&&f.size.length===2&&f.size.every(A=>Number.isFinite(A)&&A>0)&&(r[g]={field:[...f.field],size:[f.size[0],f.size[1]]})}let o={...e.power};for(let[g,u]of Object.entries(U(n.power)?n.power:{})){let f=Ut(u,2);f&&V(o,g)&&(o[g]=f)}let i={...e.buried};for(let g of Object.keys(i))o[g]!==e.power[g]&&delete i[g];let s=g=>Array.isArray(g)&&g.length===2&&g.every(Number.isInteger)&&g[0]>=0&&g[0]<g[1];for(let[g,u]of Object.entries(U(n.buried)?n.buried:{}))Array.isArray(u)&&V(o,g)&&(i[g]=u.filter(s).map(([f,A])=>[f,A]));let a=(g,u)=>{let f={...g};for(let[A,C]of Object.entries(U(u)?u:{})){if(!U(C)||!V(e.cards,A))continue;let P=f[A]??e.cards[A];f[A]={at:Ne(C.at)?{x:C.at.x,y:C.at.y}:P.at,align:po.includes(C.align)?C.align:P.align}}return f},l={...e.info};for(let[g,u]of Object.entries(U(n.info)?n.info:{})){if(!U(u)||!V(l,g))continue;let f=l[g],A={...f.port};if(U(u.port)){let $=fo.includes(u.port.side)?u.port.side:f.port.side,E=$!==f.port.side||ie(u.port.at);A.side=$,ie(u.port.at)&&(A.at=u.port.at);for(let x of["x","y"])ie(u.port[x])?A[x]=u.port[x]:(u.port[x]===null||E&&u.port[x]===void 0)&&delete A[x]}let C=Array.isArray(u.elbow)&&u.elbow.length===2&&u.elbow.every($=>V(r,$))&&u.elbow[0]!==u.elbow[1]?[u.elbow[0],u.elbow[1]]:null,P=u.elbow===null?void 0:C??f.elbow;l[g]={card:V(e.cards,u.card)?u.card:f.card,port:A,...P?{elbow:P}:{},points:u.points===void 0?f.points:Ut(u.points,1)??f.points}}let d={...e.bend};for(let[g,u]of Object.entries(U(n.bend)?n.bend:{}))(V(e.power,g)||V(e.info,g))&&ie(u)&&u>=0&&(d[g]=u);let p={...e.nodes};for(let[g,u]of Object.entries(U(n.nodes)?n.nodes:{}))V(p,g)&&Array.isArray(u)&&u.every(f=>typeof f=="string")&&(p[g]=[...u]);let c=U(n.underside)?n.underside:{},b=Array.isArray(n.equipment)&&n.equipment.every(g=>U(g)&&typeof g.label=="string"&&["x","y","w","h"].every(u=>ie(g[u])))?n.equipment.map(g=>({label:g.label,x:g.x,y:g.y,w:g.w,h:g.h})):e.equipment;return{canvas:e.canvas,perspective:r,anchors:t,underside:{from:Ne(c.from)?{x:c.from.x,y:c.from.y}:e.underside.from,to:Ne(c.to)?{x:c.to.x,y:c.to.y}:e.underside.to},power:o,buried:i,cards:a(e.cards,n.cards),cardsCompact:a(e.cardsCompact,n.cardsCompact),compactFrom:ie(n.compactFrom)?n.compactFrom:e.compactFrom,info:l,bend:d,traces:or(n.traces,2)??e.traces,obstacles:or(n.obstacles,3)??e.obstacles,equipment:b,nodes:p}}var ze=Math.PI/180;function rt(e,n){let t;if("vp"in e)t=Math.atan2(e.vp.y-n.y,e.vp.x-n.x)/ze;else{let[r=0,o=0,i=0,s=0,a=0,l=0]=e.field,d=n.x/e.size[0],p=n.y/e.size[1];t=r+o*d+i*p+s*d*p+a*d*d+l*p*p}for(;t<=-90;)t+=180;for(;t>90;)t-=180;return t}function sr(e,n,t,r){let o={x:Math.cos(n*ze),y:Math.sin(n*ze)},i={x:Math.cos(r*ze),y:Math.sin(r*ze)},s=o.x*i.y-o.y*i.x;if(Math.abs(s)<1e-9)return null;let a=((t.x-e.x)*i.y-(t.y-e.y)*i.x)/s;return{x:e.x+o.x*a,y:e.y+o.y*a}}function ar(e,n,t,r,o){let i=o[n],s=o[r];if(!i||!s)return{x:t.x,y:t.y};let a=sr(e,rt(i,e),t,rt(s,t));for(let l=0;l<8&&a;l++){let d=sr(e,rt(i,{x:(e.x+a.x)/2,y:(e.y+a.y)/2}),t,rt(s,{x:(t.x+a.x)/2,y:(t.y+a.y)/2}));if(!d)break;let p=Math.hypot(d.x-a.x,d.y-a.y);if(a=d,p<.01)break}return a??{x:t.x,y:t.y}}var lt=400,Kt=470,jt=13,ho=.866*jt,go=.5*jt,yo=205,mo=262;function m(e,n,t=0){return{x:yo+(e-n)*ho,y:mo+(e+n)*go-t*jt}}function O(e){return e.map(n=>`${n.x.toFixed(1)},${n.y.toFixed(1)}`).join(" ")}function De(e,n,t,r,o,i){return{top:O([m(e,n,i),m(t,n,i),m(t,r,i),m(e,r,i)]),left:O([m(e,r,o),m(t,r,o),m(t,r,i),m(e,r,i)]),right:O([m(t,n,o),m(t,r,o),m(t,r,i),m(t,n,i)])}}function B(e,n,t,r,o){return O([m(n,e,r),m(t,e,r),m(t,e,o),m(n,e,o)])}function Gt(e,n,t,r,o){return O([m(e,n,r),m(e,t,r),m(e,t,o),m(e,n,o)])}function ve(e,n,t,r,o,i){return m(e,t+(o-t)*n,r+(i-r)*n)}function ot(e){if(e.length<4)return"";let n=`M ${e[0].x.toFixed(1)} ${e[0].y.toFixed(1)}`;for(let t=1;t+2<e.length;t+=3){let r=e[t],o=e[t+1],i=e[t+2];n+=` C ${r.x.toFixed(1)} ${r.y.toFixed(1)}, ${o.x.toFixed(1)} ${o.y.toFixed(1)}, ${i.x.toFixed(1)} ${i.y.toFixed(1)}`}return n}var se={x0:-1,y0:-3,x1:7,y1:3,z:4.2,ridgeZ:6.6,ridgeY:0},dr={x0:7,y0:-1,x1:11,y1:3,z:2.5},_e={x0:-6.2,y0:4.2,x1:-4.6,y1:5.4,z:2.4},he={x0:5.3,x1:6.3,z0:1.25,z1:2.45,y:se.y1},Z=m(10.6,-4.8),Vt=(()=>{let e=m((he.x0+he.x1)/2,he.y,(he.z0+he.z1)/2);return{x:e.x+1,y:e.y+2}})(),ae={solar:{x:8,y:10,w:150,h:58,port:{x:58,y:68}},grid:{x:246,y:22,w:146,h:58,port:{x:330,y:80}},home:{x:214,y:176,w:140,h:54,port:{x:236,y:230}},battery:{x:8,y:388,w:184,h:70,port:{x:108,y:388}}};var $e=["solarMain","solarGarage","battery","grid","home"],lr=["solarInfoMain","solarInfoGarage","batteryInfo","gridInfo","homeInfo"],bo=["solar","grid","battery","home"],cr={solar:{w:150,h:58},grid:{w:150,h:58},battery:{w:192,h:72},home:{w:140,h:54}},it=10;function st(e,n=3){if(e.length<2)return"";let t=s=>`${s.x.toFixed(1)} ${s.y.toFixed(1)}`,r=(s,a)=>Math.hypot(a.x-s.x,a.y-s.y),o=(s,a,l)=>{let d=r(s,a)||1;return{x:s.x+(a.x-s.x)*l/d,y:s.y+(a.y-s.y)*l/d}},i=`M ${t(e[0])}`;for(let s=1;s<e.length-1;s++){let a=e[s-1],l=e[s],d=e[s+1],p=Math.min(n,r(a,l)*.3,r(l,d)*.3);i+=` L ${t(o(l,a,p))} Q ${t(l)} ${t(o(l,d,p))}`}return i+=` L ${t(e[e.length-1])}`,i}function wo(e,n=[],t=3){let r=e.length-1,o=[],i=[],s=0;for(let[a,l]of[...n].sort((d,p)=>d[0]-p[0]))a<s||l>r||a>=l||(a>s&&o.push(st(e.slice(s,a+1),t)),i.push(st(e.slice(a,l+1),t)),s=l);return s<r&&o.push(st(e.slice(s),t)),{drawn:o.join(" "),buried:i.join(" ")}}var Gi=nt.anchors,Vi=nt.perspective;function xo(e,n,t,r){let o=e.align.endsWith("left")?e.at.x:e.align.endsWith("right")?e.at.x-n:e.at.x-n/2,i=e.align.startsWith("top")?e.at.y:e.at.y-t;return{x:Math.max(it,Math.min(r.width-it-n,o)),y:Math.max(it,Math.min(r.height-it-t,i))}}function _o(e,n){let t=Math.max(0,Math.min(1,n.at)),r=(o,i,s)=>Number.isFinite(o)?Math.max(i,Math.min(i+s,o)):i+s*t;return n.side==="top"?{x:r(n.x,e.x,e.w),y:e.y}:n.side==="bottom"?{x:r(n.x,e.x,e.w),y:e.y+e.h}:n.side==="left"?{x:e.x,y:r(n.y,e.y,e.h)}:{x:e.x+e.w,y:r(n.y,e.y,e.h)}}function ct(e,n){let t=ir(nt,n),r=e>=t.compactFrom,o={};for(let l of bo){let d=cr[l].w*e,p=cr[l].h*e,{x:c,y:b}=xo(r&&t.cardsCompact[l]||t.cards[l],d,p,t.canvas);o[l]={x:c,y:b,w:d,h:p,port:{x:c+d/2,y:b+p/2}}}let i={},s=new Set;for(let l of lr){let d=t.info[l],p=o[d.card],c=_o(p,d.port);s.has(d.card)||(p.port=c,s.add(d.card));let b=[c];d.elbow&&d.points.length&&b.push(ar(c,d.elbow[0],d.points[0],d.elbow[1],t.perspective)),b.push(...d.points),i[l]=b}for(let l of $e)i[l]=t.power[l];let a=t.underside;return{width:t.canvas.width,height:t.canvas.height,scale:e,pills:o,inverter:{x:(a.from.x+a.to.x)/2,y:(a.from.y+a.to.y)/2},underside:a,anchors:t.anchors,routes:i,bend:t.bend,buried:t.buried,paths:()=>Object.fromEntries(Object.keys(i).map(l=>{let d=lr.includes(l)?[...i[l]].reverse():i[l];return[l,st(d,t.bend[l]??3)]})),spans:()=>Object.fromEntries($e.map(l=>[l,wo(i[l],t.buried[l],t.bend[l]??3)])),routing:t}}function ur(e,n){let t=e.paths()[n],r=e.spans()[n];return r.buried?{track:t,drawn:r.drawn,duct:r.buried}:{track:t,drawn:t,duct:""}}function pr(e){return e<520?3.2:e<760?2.8:e<1100?2.3:2}var Bi=ct(2);function fr(){let e=Vt,n=ve(.2,.08,se.y1,se.z,se.ridgeY,se.ridgeZ),t=ot([ae.solar.port,{x:58,y:120},{x:150,y:150},n,{x:n.x+16,y:n.y+20},{x:e.x-24,y:e.y-26},e]),r=m(_e.x1,(_e.y0+_e.y1)/2,_e.z*.72),o=ot([{x:r.x+2,y:r.y},{x:r.x+40,y:r.y-2},{x:e.x-60,y:e.y+28},{x:e.x-24,y:e.y+24},{x:e.x-10,y:e.y+22},{x:e.x-4,y:e.y+12},e]),i={x:Z.x-4,y:Z.y-118},s=ot([ae.grid.port,{x:330,y:112},{x:i.x-30,y:i.y+10},{x:i.x-22,y:i.y+44},{x:i.x-14,y:Z.y-6},{x:Z.x-30,y:Z.y+30},{x:300,y:Z.y+40},{x:272,y:Z.y+36},{x:e.x+10,y:e.y+24},e]),a=ot([e,{x:e.x+10,y:e.y-24},{x:e.x-12,y:e.y-48},ae.home.port]);return{solar:t,battery:o,grid:s,home:a}}var $o=15,N={solar:"#f7c948",battery:"#35e08a",grid:"#3ea6ff",home:"#22d3ee"};function hr(e,n,t,r,o){let i=r/24;return S`<g transform="translate(${n} ${t}) scale(${i})" fill="none" stroke=${o} stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d=${oe[e]}></path></g>`}function vo(){let e=[m(-8,-6),m(10,-6),m(10,10),m(-8,10)],n=12,t=[e[3],e[2],{x:e[2].x,y:e[2].y+n},{x:e[3].x,y:e[3].y+n}],r=[e[2],e[1],{x:e[1].x,y:e[1].y+n},{x:e[2].x,y:e[2].y+n}],o=[m(8.2,3.05),m(10.6,3.05),m(10.6,10),m(8.2,10)],i=[m(2.2,3.05),m(3.2,3.05),m(3.2,5.6),m(-4.2,5.6),m(-4.2,4.6),m(2.2,4.6)];return S`
    <g class="ground">
      <polygon points=${O(t)} class="ground-side"></polygon>
      <polygon points=${O(r)} class="ground-side ground-side-r"></polygon>
      <polygon points=${O(e)} class="ground-top"></polygon>
      <polygon points=${O(e)} fill="url(#ef3d-ground-sheen)"></polygon>
      <polygon points=${O(o)} class="drive"></polygon>
      <polygon points=${O(i)} class="drive path"></polygon>
      ${ko()}
    </g>`}function ko(){let e=[];for(let n=0;n<6;n++){let t=-5+n*2.6;e.push(S`<polygon points=${O([m(-7.6,t),m(-1.6,t),m(-1.6,t+1.3),m(-7.6,t+1.3)])} class="lawn-stripe"></polygon>`)}return e}function dt(e,n,t,r=""){let o=m(e,n);return S`
    <g class="tree ${r}">
      <ellipse cx=${o.x} cy=${o.y+2} rx=${t*.9} ry=${t*.38} class="tree-shadow"></ellipse>
      <rect x=${o.x-1.4} y=${o.y-t*1.1} width="2.8" height=${t*1.1} class="trunk"></rect>
      <circle cx=${o.x-t*.35} cy=${o.y-t*1.15} r=${t*.78} class="canopy c2"></circle>
      <circle cx=${o.x+t*.4} cy=${o.y-t*1.25} r=${t*.82} class="canopy c3"></circle>
      <circle cx=${o.x} cy=${o.y-t*1.7} r=${t*.86} class="canopy c1"></circle>
    </g>`}function ke(e,n,t){let r=m(e,n);return S`<g class="shrub"><ellipse cx=${r.x} cy=${r.y} rx=${t} ry=${t*.62} class="canopy c2"></ellipse><ellipse cx=${r.x-t*.4} cy=${r.y-t*.25} rx=${t*.7} ry=${t*.45} class="canopy c1"></ellipse></g>`}function Bt(e,n){let t=m(e,n);return S`<g class="lamp"><line x1=${t.x} y1=${t.y} x2=${t.x} y2=${t.y-9} class="lamp-post"></line><circle cx=${t.x} cy=${t.y-10} r="2.2" class="lamp-light"></circle><circle cx=${t.x} cy=${t.y-10} r="6" class="lamp-halo"></circle></g>`}function So(){let e=se,n=De(e.x0,e.y0,e.x1,e.y1,0,e.z),t=[m(e.x0-.5,e.y1+.5,e.z-.25),m(e.x1+.5,e.y1+.5,e.z-.25),m(e.x1+.5,e.ridgeY,e.ridgeZ),m(e.x0-.5,e.ridgeY,e.ridgeZ)],r=[m(e.x0-.5,e.y0-.5,e.z-.25),m(e.x1+.5,e.y0-.5,e.z-.25),m(e.x1+.5,e.ridgeY,e.ridgeZ),m(e.x0-.5,e.ridgeY,e.ridgeZ)],o=[m(e.x1,e.y0,e.z),m(e.x1,e.y1,e.z),m(e.x1,e.ridgeY,e.ridgeZ)],i=[m(e.x1+.5,e.y1+.5,e.z-.25),m(e.x1+.5,e.y1+.5,e.z-.55),m(e.x1+.5,e.ridgeY,e.ridgeZ-.3),m(e.x1+.5,e.ridgeY,e.ridgeZ)],s=dr,a=De(s.x0,s.y0,s.x1,s.y1,0,s.z),l=De(s.x0-.15,s.y0-.15,s.x1+.15,s.y1+.15,s.z,s.z+.18);return S`
    <g class="house">
      <!-- soft contact shadow -->
      <polygon points=${O([m(e.x0-.6,e.y0-.2),m(s.x1+.9,s.y0-.2),m(s.x1+.9,s.y1+.9),m(e.x0-.6,e.y1+.9)])} class="contact-shadow"></polygon>
      <!-- garage (behind the house's right face order-wise it sits in front, draw after walls) -->
      <polygon points=${n.right} class="wall wall-r"></polygon>
      <polygon points=${O(o)} class="wall wall-r gable"></polygon>
      <polygon points=${n.left} class="wall wall-l"></polygon>
      <!-- windows and door on the front-left wall -->
      <polygon points=${B(e.y1+.02,.2,1.6,1.5,3.2)} class="window"></polygon>
      <polygon points=${B(e.y1+.02,2,3.4,1.5,3.2)} class="window"></polygon>
      <polygon points=${B(e.y1+.02,.2,1.6,.4,1.1)} class="window small"></polygon>
      <polygon points=${B(e.y1+.02,2.3,3.1,0,1.15)} class="door"></polygon>
      <polygon points=${B(e.y1+.02,3.9,4.8,1.5,3.2)} class="window"></polygon>
      <!-- windows on the right wall -->
      <polygon points=${Gt(e.x1+.02,-2.4,-1.2,1.5,3.2)} class="window"></polygon>
      <polygon points=${Gt(e.x1+.02,-2.4,-1.2,.3,1.1)} class="window small"></polygon>
      <!-- garage -->
      <polygon points=${a.right} class="wall wall-r"></polygon>
      <polygon points=${a.left} class="wall wall-l"></polygon>
      <polygon points=${B(s.y1+.02,7.6,10.4,0,1.9)} class="garage-door"></polygon>
      ${[.45,.9,1.35].map(d=>S`<polyline points=${O([m(7.6,s.y1+.03,d),m(10.4,s.y1+.03,d)])} class="garage-line"></polyline>`)}
      <polygon points=${a.top} class="roof-flat"></polygon>
      <polygon points=${l.left} class="roof-lip"></polygon>
      <polygon points=${l.right} class="roof-lip"></polygon>
      <polygon points=${l.top} class="roof-flat-top"></polygon>
      <!-- roof -->
      <polygon points=${O(r)} class="roof roof-back"></polygon>
      <polygon points=${O(t)} class="roof roof-front"></polygon>
      <polygon points=${O(i)} class="fascia"></polygon>
      <polyline points=${O([m(e.x0-.5,e.ridgeY,e.ridgeZ),m(e.x1+.5,e.ridgeY,e.ridgeZ)])} class="ridge"></polyline>
      ${Ao()}
      ${Ro()}
    </g>`}function Ao(){let e=se,n=[],t=5,r=2,o=e.x0+.25,i=e.x1-.75,s=.14,a=(i-o-s*(t-1))/t,l=.16,d=.9,p=.05,c=(d-l-p*(r-1))/r;for(let b=0;b<r;b++)for(let g=0;g<t;g++){let u=o+g*(a+s),f=u+a,A=l+b*(c+p),C=A+c,$=[ve(u,A,e.y1+.5,e.z-.25,e.ridgeY,e.ridgeZ),ve(f,A,e.y1+.5,e.z-.25,e.ridgeY,e.ridgeZ),ve(f,C,e.y1+.5,e.z-.25,e.ridgeY,e.ridgeZ),ve(u,C,e.y1+.5,e.z-.25,e.ridgeY,e.ridgeZ)].map(x=>({x:x.x,y:x.y-1.2}));n.push(S`<polygon points=${O($)} class="pv"></polygon>`),n.push(S`<polygon points=${O($)} fill="url(#ef3d-pv-glare)" class="pv-glare"></polygon>`);let E=(x,R,L)=>({x:x.x+(R.x-x.x)*L,y:x.y+(R.y-x.y)*L});for(let x of[1/3,2/3])n.push(S`<line x1=${E($[0],$[3],x).x} y1=${E($[0],$[3],x).y} x2=${E($[1],$[2],x).x} y2=${E($[1],$[2],x).y} class="pv-line"></line>`),n.push(S`<line x1=${E($[0],$[1],x).x} y1=${E($[0],$[1],x).y} x2=${E($[3],$[2],x).x} y2=${E($[3],$[2],x).y} class="pv-line"></line>`)}return n}function Ro(){let e=he,n=B(e.y+.03,e.x0,e.x1,e.z0,e.z1),t=m(e.x1-.18,e.y+.05,e.z1-.22),r=o=>O([m(e.x0+.18,e.y+.05,o),m(e.x1-.18,e.y+.05,o)]);return S`
    <g class="inverter">
      <polygon points=${n} class="inverter-face"></polygon>
      <polyline points=${r(e.z0+.3)} class="inverter-vent"></polyline>
      <polyline points=${r(e.z0+.5)} class="inverter-vent"></polyline>
      <circle cx=${t.x} cy=${t.y} r="1.6" class="inverter-led"></circle>
      <circle cx=${t.x} cy=${t.y} r="4" class="inverter-led-halo"></circle>
    </g>`}function Po(e){let n=_e,t=De(n.x0,n.y0,n.x1,n.y1,0,n.z),r=n.x0+.18,o=.16,i=.3,s=n.z-.3,a=e===null?i:i+Math.max(0,Math.min(100,e))/100*(s-i),l=m((n.x0+n.x1)/2+.15,n.y1+.04,n.z*.56);return S`
    <g class="battery-cabinet">
      <ellipse cx=${m((n.x0+n.x1)/2,(n.y0+n.y1)/2).x} cy=${m((n.x0+n.x1)/2,(n.y0+n.y1)/2).y+3} rx="20" ry="7" class="contact-shadow soft"></ellipse>
      <polygon points=${t.right} class="cab cab-r"></polygon>
      <polygon points=${t.left} class="cab cab-l"></polygon>
      <polygon points=${t.top} class="cab cab-t"></polygon>
      <polygon points=${B(n.y1+.03,r,r+o,i,s)} class="cab-strip-bg"></polygon>
      ${e===null?w:S`<polygon points=${B(n.y1+.04,r,r+o,i,a)} class="cab-strip"></polygon>`}
      <text x="0" y="0" class="cab-label" transform=${`matrix(0.866 0.5 0 1 ${l.x.toFixed(1)} ${l.y.toFixed(1)})`}>ECCO</text>
    </g>`}function Co(e,n){let t=Z,r=118,o={x:t.x-4,y:t.y-r},i=18,s=(p,c)=>S`<line x1=${t.x-4-c} y1=${p} x2=${t.x-4+c} y2=${p} class="pylon-line"></line>`,a=S`
    <line x1=${t.x-i} y1=${t.y} x2=${o.x-2} y2=${o.y} class="pylon-line"></line>
    <line x1=${t.x+i-8} y1=${t.y} x2=${o.x+2} y2=${o.y} class="pylon-line"></line>
    <line x1=${t.x-i+5} y1=${t.y-2} x2=${o.x} y2=${o.y+4} class="pylon-line thin"></line>
    <line x1=${t.x+i-12} y1=${t.y-2} x2=${o.x} y2=${o.y+4} class="pylon-line thin"></line>`,l=[];for(let p=1;p<7;p++){let c=t.y-r/7*p,b=(i-8)*(1-p/8)+3;l.push(S`<line x1=${t.x-4-b} y1=${c} x2=${t.x-4+b} y2=${c-6} class="pylon-line thin"></line>`),l.push(S`<line x1=${t.x-4+b} y1=${c} x2=${t.x-4-b} y2=${c-6} class="pylon-line thin"></line>`)}let d=[o.y+24,o.y+44].map(p=>S`<path d=${`M ${(t.x-4-26).toFixed(1)} ${p} Q ${(t.x+30).toFixed(1)} ${p+18} ${lt+10} ${p-12}`} class="wire"></path>`);return S`
    <g class=${`pylon ${e?"live":""} ${n?"unknown":""}`}>
      ${a}${l}
      ${s(o.y+22,26)}${s(o.y+42,20)}
      ${d}
      <circle cx=${o.x} cy=${o.y-2} r="3" class="pylon-tip"></circle>
    </g>`}var mr=(e,n)=>(2.3+e*1.2)*n;function br(e,n,t,r,o,i,s,a){return S`
    <g class="pulse" data-path=${e} data-duration=${n.toFixed(3)} data-phase=${t.toFixed(3)} data-reversed=${r?"1":"0"} style=${`--pulse-colour:${o}`}>
      <circle r=${(i*s).toFixed(2)} class="pulse-halo"></circle>
      ${a?S`<circle r=${(i*1.32).toFixed(2)} class="pulse-case"></circle>`:w}
      <circle r=${i.toFixed(2)} class="pulse-glow"></circle>
      <circle r=${(i*.45).toFixed(2)} class="pulse-core"></circle>
    </g>`}function wr(e,n,t,r,o){return S`<g class="chevron" data-path=${e} data-phase=${n} data-reversed=${t?"1":"0"} style=${`--pulse-colour:${r}`}><path d="M -4 -4 L 2 0 L -4 4" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" transform=${`scale(${o})`}></path></g>`}function Ue(e,n,t,r,o,i=1,s=0,a="",l=t,d=""){let{edge:p,motion:c}=r,b=N[e],g=i>1,u=`flow flow-${e} route-${n} ${g?"fine":""} ${p.unknown?"unknown":""} ${p.idle?"idle":""} ${c.moving&&o?"moving":""} ${p.reversed?"reversed":""}`,f=`ef3d-path-${n}`,A=g&&s>0?Math.max(1,Math.round(s/1e3)):1,C=c.ballCount*A,P=c.intensity,$=[];if(c.moving&&o){let y=g?mr(P,i):c.ballRadiusPx,_=g&&s>0?Tt(c,s):c.ballDurationS;for(let k=0;k<C;k++)$.push(br(f,_,k/C,p.reversed,b,y,g?2.6:1.9,g))}let E=[],x=l!==t?`${f}-drawn`:f;if(c.moving&&!o)for(let y of[.3,.55,.8])E.push(wr(x,y,p.reversed,b,i));if(g){let y=(.95+P*.35)*i,_=(3.4+P*2)*i,k=c.moving?.1+P*.16:0,F=c.moving?.3+P*.3:0,M=c.moving?.45+P*.3:.25,Q=`stroke-width:${(.6*i).toFixed(2)}; opacity:${F.toFixed(2)}`;return l!==t?S`
      <g class=${u} style=${`--flow-colour:${b}`}>
        <path d=${l} class="fine-base" style=${`stroke-width:${y.toFixed(2)}`}></path>
        <path d=${l} class="fine-glow" style=${`stroke-width:${_.toFixed(2)}; opacity:${k.toFixed(2)}`}></path>
        <path d=${l} class="fine-highlight" style=${Q}></path>
        <path id=${f} d=${t} class="fine-track"></path>
        <path id=${x} d=${l} class="fine-track"></path>
        ${a?S`<path d=${a} class="fine-riser" style=${`stroke-width:${(.95*i).toFixed(2)}; opacity:${M.toFixed(2)}`}></path>`:w}
        <g mask=${d?`url(#${d})`:w}>${$}</g>
        ${E}
      </g>`:S`
      <g class=${u} style=${`--flow-colour:${b}`}>
        <path d=${t} class="fine-base" style=${`stroke-width:${y.toFixed(2)}`}></path>
        <path d=${t} class="fine-glow" style=${`stroke-width:${_.toFixed(2)}; opacity:${k.toFixed(2)}`}></path>
        <path id=${f} d=${t} class="fine-highlight" style=${Q}></path>
        ${a?S`<path d=${a} class="fine-riser" style=${`stroke-width:${(.95*i).toFixed(2)}; opacity:${M.toFixed(2)}`}></path>`:w}
        ${$}${E}
      </g>`}let R=c.moving?`stroke-dasharray:${c.dashLen.toFixed(1)} ${c.gapLen.toFixed(1)}; animation-duration:${c.dashDurationS.toFixed(2)}s; stroke-width:${c.packetWidthPx.toFixed(2)}; opacity:${c.packetOpacity.toFixed(2)}; --dash-travel:${(-2*$o).toFixed(1)}`:"",L=c.moving?`stroke-width:${(c.packetWidthPx*2.6).toFixed(1)}; opacity:${(.18+c.intensity*.3).toFixed(2)}`:"";return S`
    <g class=${u} style=${`--flow-colour:${b}`}>
      <path d=${t} class="flow-base" style=${`stroke-width:${c.baseWidthPx.toFixed(2)}`}></path>
      <path d=${t} class="flow-dots"></path>
      <path d=${t} class="flow-glow" style=${L}></path>
      <path id=${f} d=${t} class="flow-packets" style=${R}></path>
      ${$}${E}
    </g>`}function Mo(e,n,t,r,o,i,s){let a=!!r&&r.motion.moving,l=`ef3d-info-${e}`,d=!!r&&Sn(r.edge),p=[];if(r&&a&&o){let{count:c,durationS:b}=Fn(r.motion,s),g=mr(r.motion.intensity,i);for(let u=0;u<c;u++)p.push(br(l,b,u/c,d,t,g,2.6,!0))}else if(a)for(let c of s>300?[.3,.7]:[.5])p.push(wr(l,c,d,t,i));return S`<g class=${`info-link info-${e} ${a?"active":""} ${d?"reversed":""}`} style=${`--flow-colour:${t}`}>
    <path d=${n} class="info-glow" style=${`stroke-width:${(2.6*i).toFixed(2)}`}></path>
    <path d=${n} class="info-under" style=${`stroke-width:${(2.4*i).toFixed(2)}`}></path>
    <path id=${l} d=${n} class="info-line" style=${`stroke-width:${(1.2*i).toFixed(2)}`}></path>
    ${p}
  </g>`}function Eo(e,n,t,r,o){return S`<g class=${`info-link pulse-link info-${e} ${r?"active":""}`} style=${`--flow-colour:${t}`}>
    <path d=${n} class="info-glow" style=${`stroke-width:${(2.6*o).toFixed(2)}`}></path>
    <path d=${n} class="info-under" style=${`stroke-width:${(2.4*o).toFixed(2)}`}></path>
    <path d=${n} class="info-line" style=${`stroke-width:${(1.2*o).toFixed(2)}`}></path>
  </g>`}var gr=e=>e.slice(1).reduce((n,t,r)=>n+Math.hypot(t.x-e[r].x,t.y-e[r].y),0);function To(e,n,t,r){return S`<g class=${`node-light ${t?"active":""}`} style=${`--flow-colour:${n}`}><circle cx=${e.x} cy=${e.y} r=${(5*r).toFixed(1)} class="node-light-halo"></circle><circle cx=${e.x} cy=${e.y} r=${(1.6*r).toFixed(1)} class="node-light-core"></circle></g>`}function He(e,n,t,r){return e?S`<g class=${`gland ${t?"active":""}`} style=${`--flow-colour:${n}`}><circle cx=${e.x} cy=${e.y} r=${(2.6*r).toFixed(1)} class="gland-halo"></circle><circle cx=${e.x} cy=${e.y} r=${(.9*r).toFixed(1)} class="gland-core"></circle></g>`:w}function le(e,n,t,r,o,i=1,s=!1){let a=N[e],l=14*i,d=e==="battery",p=19*i,c=2*Math.PI*p,b=t.soc??null,g=b===null?0:Math.max(0,Math.min(100,b))/100*c,u=n.x+52*i,f=n.x+n.w-30*i,A=n.y+n.h/2,C=o.edge.unknown?"unknown":o.edge.idle?"idle":"active";return S`
    <g class=${`pill pill-${e} tone-${t.tone} ${C} ${t.clickable?"clickable":""} ${s?"breathing":""}`}
       style=${`--pill-colour:${a}`}
       role=${t.clickable?"button":"img"}
       tabindex=${t.clickable?0:-1}
       aria-label=${`${t.label}: ${t.value}${t.sub?", "+t.sub:""}`}
       @click=${()=>r(e)}
       @keydown=${P=>{(P.key==="Enter"||P.key===" ")&&(P.preventDefault(),r(e))}}>
      <rect x=${n.x} y=${n.y} width=${n.w} height=${n.h} rx=${l} class="pill-bg"></rect>
      <rect x=${n.x} y=${n.y} width=${n.w} height=${n.h} rx=${l} class="pill-border"></rect>
      <circle cx=${n.x+27*i} cy=${n.y+n.h/2} r=${15*i} class="pill-icon-bg"></circle>
      ${hr(t.icon,n.x+16*i,n.y+n.h/2-11*i,22*i,a)}
      <text x=${u} y=${n.y+19*i} class="pill-label">${t.label}</text>
      <text x=${u} y=${n.y+(t.sub?39:42)*i} class="pill-value">${t.value}</text>
      ${t.sub?S`<text x=${u} y=${n.y+(t.extra?52:n.h/i-8)*i} class="pill-sub">${t.sub}</text>`:w}
      ${t.extra?S`<text x=${u} y=${n.y+n.h-9*i} class="pill-extra">${t.extra}</text>`:w}
      ${d?S`
            <circle cx=${f} cy=${A} r=${p} class="ring-track"></circle>
            ${b===null?w:S`<circle cx=${f} cy=${A} r=${p} class="ring-fill" stroke-dasharray=${`${g.toFixed(1)} ${c.toFixed(1)}`} transform=${`rotate(-90 ${f} ${A})`}></circle>`}
            <text x=${f} y=${A+4*i} class="ring-value">${b===null?"--":`${Math.round(b)}%`}</text>
            <text x=${f} y=${A+14*i} class="ring-caption">SOC</text>`:t.clickable?hr("chevron",n.x+n.w-24*i,n.y+n.h/2-8*i,16*i,"rgba(255,255,255,0.45)"):w}
    </g>`}function Wt(e){if(e.artwork)return Fo(e,e.artwork);let n=fr(),t=e.flows.grid.motion.moving,r=Vt;return S`
    <svg class=${`scene ${e.daylight} ${e.stale?"stale":""} ${e.animate?"":"still"}`} viewBox=${`0 0 ${lt} ${Kt}`} preserveAspectRatio="xMidYMid meet" aria-label="Isometric energy flow scene">
      <defs>
        <radialGradient id="ef3d-sky" cx="30%" cy="12%" r="80%">
          <stop offset="0%" class="sky-a"></stop>
          <stop offset="100%" class="sky-b"></stop>
        </radialGradient>
        <linearGradient id="ef3d-ground-sheen" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#ffffff" stop-opacity="0.07"></stop>
          <stop offset="55%" stop-color="#ffffff" stop-opacity="0"></stop>
          <stop offset="100%" stop-color="#000000" stop-opacity="0.18"></stop>
        </linearGradient>
        <linearGradient id="ef3d-pv-glare" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#ffffff" stop-opacity="0.22"></stop>
          <stop offset="45%" stop-color="#ffffff" stop-opacity="0.02"></stop>
          <stop offset="100%" stop-color="#ffffff" stop-opacity="0"></stop>
        </linearGradient>
        <filter id="ef3d-blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.4"></feGaussianBlur></filter>
        <filter id="ef3d-blur-soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"></feGaussianBlur></filter>
      </defs>
      <rect x="0" y="0" width=${lt} height=${Kt} fill="url(#ef3d-sky)" class="sky"></rect>
      <g class="celestial">
        <circle cx="300" cy="96" r="14" class="moon"></circle>
        <circle cx="300" cy="96" r="30" class="moon-halo"></circle>
        <circle cx="318" cy="128" r="17" class="sun-disc"></circle>
        <circle cx="318" cy="128" r="56" class="sun-halo"></circle>
        ${[[40,92],[122,46],[180,112],[236,70],[352,150],[392,60],[20,160],[288,20]].map(([o,i])=>S`<circle cx=${o} cy=${i} r="1.1" class="star"></circle>`)}
      </g>
      ${vo()}
      ${dt(-6.5,-4.6,13,"back")}
      ${dt(-2.5,-5.2,10,"back")}
      ${dt(9.5,-5.6,11,"back")}
      ${ke(-7.2,1.2,8)}
      ${ke(-6.6,-1,7)}
      ${ke(5,5.2,7)}
      ${ke(6.4,6.4,6)}
      ${ke(-1.5,7.2,8)}
      ${Bt(-4.8,6.6)}
      ${Bt(3.9,5.2)}
      ${Bt(7.4,8.6)}
      ${Co(t,e.flows.grid.edge.unknown)}
      ${So()}
      ${Po(e.pills.battery.soc??null)}
      ${dt(-7.6,8.6,12,"front")}
      ${ke(1.2,8.8,7)}
      <g class="flows">
        ${Ue("grid","grid",n.grid,e.flows.grid,e.animate)}
        ${Ue("solar","solar",n.solar,e.flows.solar,e.animate)}
        ${Ue("battery","battery",n.battery,e.flows.battery,e.animate)}
        ${Ue("home","home",n.home,e.flows.home,e.animate)}
        <circle cx=${r.x} cy=${r.y} r="4.2" class=${`junction led-${e.inverterLed}`}></circle>
        <circle cx=${r.x} cy=${r.y} r="9" class=${`junction-halo led-${e.inverterLed}`}></circle>
      </g>
      ${le("solar",ae.solar,e.pills.solar,e.onPill,e.flows.solar)}
      ${le("grid",ae.grid,e.pills.grid,e.onPill,e.flows.grid)}
      ${le("home",ae.home,e.pills.home,e.onPill,e.flows.home)}
      ${le("battery",ae.battery,e.pills.battery,e.onPill,e.flows.battery)}
    </svg>`}var Io={battery:"B",solarMain:"A1.",solarGarage:"A2.",grid:"G",home:"H",solarInfoMain:"s1.",solarInfoGarage:"s2.",batteryInfo:"b",gridInfo:"g",homeInfo:"h"},yr={battery:"battery",solarMain:"solar",solarGarage:"solar",grid:"grid",home:"home",solarInfoMain:"solar",solarInfoGarage:"solar",batteryInfo:"battery",gridInfo:"grid",homeInfo:"home"};function Fo(e,n){let t=n.layout,r=t.paths(),o=t.scale,i=t.anchors,s=t.routing,a=e.solarSplit??{card:e.flows.solar,main:e.flows.solar,garage:null},l=y=>{let _=t.routes[y];if(_.length<2)return"";let[k,F]=y==="home"?[_[0],_[1]]:[_[_.length-2],_[_.length-1]];return`M ${k.x} ${k.y} L ${F.x} ${F.y}`},d=n.layers[n.layers.length-1],p=!!d&&rr(d.key),c=Object.fromEntries($e.map(y=>[y,ur(t,y)])),b=y=>`ef3d-buried-${y}`,g=$e.filter(y=>c[y].duct).map(y=>S`<mask id=${b(y)} maskUnits="userSpaceOnUse" x="0" y="0" width=${t.width} height=${t.height}><rect width=${t.width} height=${t.height} fill="white"></rect><path d=${c[y].duct} fill="none" stroke="black" stroke-linecap="butt" stroke-linejoin="round" stroke-width=${(26*o).toFixed(1)} filter="url(#ef3d-duct-feather)"></path></mask>`),u=(y,_,k)=>Ue(y,_,c[_].track,k,e.animate,o,gr(t.routes[_]),l(_),c[_].drawn,c[_].duct?b(_):""),f=y=>!!y&&y.motion.moving,A=n.links==="particles"||n.links==="off"?n.links:"pulse",C=(y,_,k,F)=>A==="off"?w:A==="particles"?Mo(_,r[y],k,F,e.animate,o,gr(t.routes[y])):Eo(_,r[y],k,f(F),o),P=[["solarInfoMain",a.main],["solarInfoGarage",a.garage],["batteryInfo",e.flows.battery],["gridInfo",e.flows.grid],["homeInfo",e.flows.home]],$={solar:!1,grid:!1,battery:!1,home:!1};if(A==="pulse")for(let[y,_]of P)f(_)&&($[s.info[y].card]=!0);let E=y=>t.routes[y][0],x=y=>t.routes[y][t.routes[y].length-1],R=(y,_,k)=>y?To(y,_,k,o):w,L=n.debug?S`<g class="debug">
        ${s.obstacles.map(y=>S`<polygon points=${y.points.map(_=>`${_.x},${_.y}`).join(" ")} class="debug-obstacle"><title>${y.label}</title></polygon>`)}
        ${s.equipment.map(y=>S`<rect x=${y.x} y=${y.y} width=${y.w} height=${y.h} class="debug-equipment"></rect><text x=${y.x+3*o} y=${y.y+y.h-3*o} class="debug-equipment-label">${y.label}</text>`)}
        ${s.traces.map(y=>S`<polyline points=${y.points.map(_=>`${_.x},${_.y}`).join(" ")} class="debug-paving"><title>${y.label}</title></polyline>`)}
        ${$e.filter(y=>c[y].duct).map(y=>S`<path d=${c[y].duct} class="debug-buried" style=${`--flow-colour:${N[yr[y]]}`}><title>${y}: buried duct (not drawn)</title></path>`)}
        <line x1=${t.underside.from.x} y1=${t.underside.from.y} x2=${t.underside.to.x} y2=${t.underside.to.y} class="debug-entry"></line>
        <text x=${t.underside.to.x+6*o} y=${t.underside.to.y+3*o} class="debug-label">inverter underside (connection bar)</text>
        ${Object.keys(t.routes).map(y=>t.routes[y].map((_,k)=>S`<g class="debug-node" style=${`--flow-colour:${N[yr[y]]}`}><circle cx=${_.x} cy=${_.y} r=${(y.endsWith("Info")||y.startsWith("solarInfo")?2.6:3.4)*o} class="debug-node-dot"></circle><text x=${_.x+5*o} y=${_.y-4*o} class="debug-node-label">${Io[y]}${k+1}</text><title>${y} ${k+1}: ${_.x},${_.y}${s.nodes[y]?.[k]?" "+s.nodes[y][k]:""}</title></g>`))}
        ${Object.values(i).map(y=>S`<circle cx=${y.x} cy=${y.y} r=${9*o} class="debug-ring"></circle><text x=${y.x+11*o} y=${y.y+12*o} class="debug-label">${y.label} ${y.x},${y.y}</text>`)}
        ${Object.entries(t.pills).map(([y,_])=>S`<rect x=${_.x} y=${_.y} width=${_.w} height=${_.h} class="debug-zone"></rect><circle cx=${_.port.x} cy=${_.port.y} r=${3.5*o} class="debug-port"></circle><text x=${_.x+4*o} y=${_.y-4*o} class="debug-label">${y} card</text>`)}
      </g>`:w;return S`
    <svg class=${`scene artwork links-${A} ${e.daylight} ${p?"night-plate":""} ${e.stale?"stale":""} ${e.animate?"":"still"}`} viewBox=${`0 0 ${t.width} ${t.height}`} preserveAspectRatio="xMidYMid meet" style=${`--k:${o}`} aria-label="Energy flow scene">
      <defs>
        <filter id="ef3d-blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation=${(1.6*o).toFixed(1)}></feGaussianBlur></filter>
        <filter id="ef3d-blur-soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation=${(3.5*o).toFixed(1)}></feGaussianBlur></filter>
        ${g.length?S`<filter id="ef3d-duct-feather" filterUnits="userSpaceOnUse" x="0" y="0" width=${t.width} height=${t.height}><feGaussianBlur stdDeviation=${(1*o).toFixed(1)}></feGaussianBlur></filter>`:w}
        ${g}
      </defs>
      ${n.layers.map(y=>S`<image href=${y.url} x="0" y="0" width=${t.width} height=${t.height} preserveAspectRatio="xMidYMid meet" class=${`plate ${y.entering?"entering":""}`} data-scene=${y.key} @error=${()=>n.onError(y.url)} @load=${()=>n.onLoad(y.url)}></image>`)}
      <g class="flows">
        ${C("solarInfoMain","solar-main",N.solar,a.main)}
        ${a.garage?C("solarInfoGarage","solar-garage",N.solar,a.garage):w}
        ${C("batteryInfo","battery",N.battery,e.flows.battery)}
        ${C("gridInfo","grid",N.grid,e.flows.grid)}
        ${C("homeInfo","home",N.home,e.flows.home)}
        ${u("grid","grid",e.flows.grid)}
        ${u("battery","battery",e.flows.battery)}
        ${u("solar","solarMain",a.main)}
        ${a.garage?u("solar","solarGarage",a.garage):w}
        ${u("home","home",e.flows.home)}
        ${R(E("solarMain"),N.solar,f(a.main))}
        ${a.garage?R(E("solarGarage"),N.solar,f(a.garage)):w}
        ${R(E("battery"),N.battery,f(e.flows.battery))}
        ${R(E("grid"),N.grid,f(e.flows.grid))}
        ${R(x("home"),N.home,f(e.flows.home))}
        ${He(x("grid"),N.grid,f(e.flows.grid),o)}
        ${He(x("battery"),N.battery,f(e.flows.battery),o)}
        ${He(x("solarMain"),N.solar,f(a.main),o)}
        ${a.garage?He(x("solarGarage"),N.solar,f(a.garage),o):w}
        ${He(E("home"),N.home,f(e.flows.home),o)}
      </g>
      ${L}
      ${le("solar",t.pills.solar,e.pills.solar,e.onPill,e.flows.solar,o,$.solar)}
      ${le("grid",t.pills.grid,e.pills.grid,e.onPill,e.flows.grid,o,$.grid)}
      ${le("home",t.pills.home,e.pills.home,e.onPill,e.flows.home,o,$.home)}
      ${le("battery",t.pills.battery,e.pills.battery,e.onPill,e.flows.battery,o,$.battery)}
    </svg>`}var Oo={ecco_health_communications:"Communications",ecco_health_inverter_telemetry:"Inverter readings",ecco_health_runtime_configuration:"Running settings",ecco_health_configuration:"Settings",ecco_health_manual_write_system:"Manual controls",ecco_health_rtc:"Inverter clock",ecco_health_free_power:"Free Power",ecco_health_start_failures:"Start failures",ecco_health_supervision:"Supervision",ecco_health_fallback:"Saved profile",ecco_dump_limits_attention:"Dump to Grid limits"},Lo={fallback:"saved profile",soc:"battery level",tou:"schedule"};function xr(e){let n=e.trim();return n===""?n:n.charAt(0).toUpperCase()+n.slice(1)}function ut(e){let n=e.replace(/^.*?\./,""),t=Oo[n];if(t)return t;let r=n.replace(/^ecco_health_/,"").replace(/^ecco_/,"").replace(/_attention$/,"").split("_").filter(i=>i!=="").map(i=>Lo[i]??i),o=xr(r.join(" "));return o===""?xr(n.replace(/_/g," ")):o}var No=15e3,j=class extends ee{constructor(){super(...arguments);this._detailsOpen=!1;this._todayOpen=!1;this._systemOpen=!1;this._nowMs=Date.now();this._layers=[];this._failedPlates=new Set;this._fadeTimer=0;this._widthPx=0;this._raf=0;this._breathers=[];this._timer=0;this._lengthCache=new WeakMap;this._onMotionPref=()=>{this.requestUpdate()}}static getStubConfig(){return{type:"custom:ecco-flow-3d-card",title:"Energy Flow",subtitle:"Live power overview",nodes:{solar:[{label:"Array 1",power:"sensor.pv1_power"}],inverter:{power:"sensor.inverter_power"},home:{power:"sensor.house_power"},battery:{power:"sensor.battery_power",soc:"sensor.battery_soc",power_sign:"charge_positive"},grid:{power:"sensor.grid_power",power_sign:"import_positive"}}}}setConfig(t){wn(t),this._config=t,this._failedPlates=new Set}_resolveScene(t,r){let o=this._config?.scene;if(!o?.pack)return null;let i=this._config?.ecco??{},s=i.sun?t[i.sun]:void 0,a=typeof s?.attributes?.elevation=="number"?s.attributes.elevation:null,l=typeof s?.attributes?.rising=="boolean"?s.attributes.rising:null,p=(o.force&&er.includes(o.force)?o.force:null)??tr({month:r.getMonth()+1,day:r.getDate(),sunUp:s?s.state==="above_horizon"?!0:s.state==="below_horizon"?!1:null:null,elevation:a,rising:l,weather:i.weather?I(t,i.weather):void 0,hour:r.getHours()});return{key:p,url:nr(o.pack,p,o.scenes)}}willUpdate(){let t=this._resolveScene(this.hass?.states??{},new Date(this._nowMs));if(!t){this._layers.length&&(this._layers=[]);return}let r=this._layers[this._layers.length-1];r&&r.url===t.url||(this._layers=this._layers.length===0?[{url:t.url,key:t.key,entering:!1}]:[...this._layers.slice(-1),{url:t.url,key:t.key,entering:!0}])}_plateLoaded(t){let r=this._layers[this._layers.length-1];!r||r.url!==t||this._layers.length<2||(window.clearTimeout(this._fadeTimer),this._fadeTimer=window.setTimeout(()=>{this._layers=this._layers.filter(o=>o.url===t).map(o=>({...o,entering:!1}))},(this._config?.scene?.crossfade_ms??900)+50))}_plateFailed(t){this._failedPlates.add(t),this.requestUpdate()}getCardSize(){return 8}connectedCallback(){super.connectedCallback(),window.matchMedia&&(this._reducedMotionQuery=window.matchMedia("(prefers-reduced-motion: reduce)"),this._reducedMotionQuery.addEventListener?.("change",this._onMotionPref)),this._timer=window.setInterval(()=>{this._nowMs=Date.now()},No),typeof ResizeObserver<"u"&&(this._resize=new ResizeObserver(t=>{let r=Math.round(t[0]?.contentRect.width??0);r&&Math.abs(r-this._widthPx)>8&&(this._widthPx=r)}),this._resize.observe(this)),this.hasUpdated&&!this._raf&&this._animate()}disconnectedCallback(){super.disconnectedCallback(),this._reducedMotionQuery?.removeEventListener?.("change",this._onMotionPref),window.clearInterval(this._timer),window.clearTimeout(this._fadeTimer),this._resize?.disconnect(),cancelAnimationFrame(this._raf),this._raf=0}firstUpdated(){this._raf||this._animate()}updated(t){this._placeChevrons();let r=this.shadowRoot;this._breathers=r?[...r.querySelectorAll("svg.scene.links-pulse:not(.still) .pulse-link.active, svg.scene.links-pulse:not(.still):not(.stale) .pill.breathing .pill-border")]:[],this._applyLinkPulse(performance.now()/1e3)}get _reducedMotion(){return!!this._reducedMotionQuery?.matches}_moreInfo(t){t&&this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:t},bubbles:!0,composed:!0}))}render(){let t=this._config;if(!t)return T``;let r=this.hass?.states??{},o=t.nodes??{},i=t.ecco??{},s=new Date(this._nowMs),a=mn(o.solar),l=a.map(z=>v(r,z.power)),d=vn(v(r,o.solar_total),l),p=v(r,o.inverter?.power),c=v(r,o.battery?.power),b=c===null?null:xn(c,o.battery?.power_sign),g=v(r,o.grid?.power),u=g===null?null:_n(g,o.grid?.power_sign),f=$n(v(r,o.home?.power),p,u),A=v(r,o.battery?.soc),C=kn({solarW:d,batteryW:b,gridW:u,homeW:f}),P=Object.fromEntries(C.map(z=>[z.id,z])),$=An(d,l[0]??null,l[1]??null,a.length),E=K(I(r,i.telemetry_online)),x=Gn([...a.map(z=>z.power),o.solar_total,o.inverter?.power,o.battery?.power,o.grid?.power,o.home?.power],r,E,this._nowMs,t.features?.stale_after_s??bn),R=x.stale,L=(t.features?.animate_flow??!0)&&!this._reducedMotion,y=o.battery?.time_to_reserve,_=Oe(y,xe(y,v(r,y),H(r,y)?.unit_of_measurement),H(r,y)),k=_&&(_.status==="discharging"||_.status==="at_reserve")?zt(_):"",F=Pn(b),M=Cn(u),Q=K(I(r,o.grid?.connected)),_r={solar:{label:"Solar Generation",value:me(d),sub:a.length>1?a.map((z,pt)=>me(l[pt]??null)).join(" + "):"",tone:d===null?"muted":"ok",icon:"sun",clickable:!!(o.solar_total??a[0]?.power)},grid:{label:"Grid",value:me(u===null?null:Math.abs(u)),sub:Q==="off"?"Disconnected":M==="importing"?"Importing":M==="exporting"?"Exporting":M==="idle"?"Idle":"Unknown",tone:Q==="off"?"alert":M==="unknown"?"muted":"ok",icon:"pylon",clickable:!!o.grid?.power},home:{label:"Home Load",value:me(f),sub:"",tone:f===null?"muted":"ok",icon:"home",clickable:!!o.home?.power},battery:{label:"Battery Storage",value:me(b===null?null:Math.abs(b)),sub:F==="charging"?"Charging":F==="discharging"?"Discharging":F==="idle"?"Idle":"Unknown",extra:k,tone:F==="unknown"?"muted":"ok",icon:"battery",clickable:!!(o.battery?.power??o.battery?.soc),soc:A}},$r=Vn(i.sun?r[i.sun]:void 0,s),Yt=this._layers[this._layers.length-1],qt=!!Yt&&!this._failedPlates.has(Yt.url),Xt={daylight:$r,artwork:qt?{layers:this._layers,layout:this._layout(pr(this._widthPx||this.getBoundingClientRect().width||1200),t.scene?.routing),onError:z=>this._plateFailed(z),onLoad:z=>this._plateLoaded(z),debug:!!t.scene?.debug_anchors,links:Rt(t.scene?.links)??"pulse"}:void 0,solarSplit:qt?{card:{edge:$.card,motion:ne($.card,R)},main:{edge:$.main,motion:ne($.main,R)},garage:$.garage?{edge:$.garage,motion:ne($.garage,R)}:null}:void 0,flows:{solar:{edge:P.solar,motion:ne(P.solar,R)},battery:{edge:P.battery,motion:ne(P.battery,R)},grid:{edge:P.grid,motion:ne(P.grid,R)},home:{edge:P.home,motion:ne(P.home,R)}},stale:R,animate:L,pills:_r,inverterLed:R?"warn":C.some(z=>!z.unknown)?"ok":"off",onPill:z=>{let pt=z==="solar"?o.solar_total??a[0]?.power:z==="grid"?o.grid?.power:z==="home"?o.home?.power:o.battery?.power??o.battery?.soc;this._moreInfo(pt)}},Zt=Rn(C)&&!R,Ke=this._chip(E,x.ageS,R,x.reason);return(Pt(t.features?.layout)??At)==="stacked"?this._renderStacked(Xt,Zt,Ke,x,r,s):T`
      <ha-card style=${`--ef-crossfade:${t.scene?.crossfade_ms??900}ms`}>
        <div class="card">
          <header class="head">
            <div class="titles">
              ${(t.brand??"ECCO")!==""?T`<div class="wordmark"><span class="wm-accent">${(t.brand??"ECCO").slice(0,1)}</span>${(t.brand??"ECCO").slice(1)}</div>`:w}
              <div class="brand">${t.title??"Energy Flow"}</div>
              ${t.subtitle?T`<div class="subtitle">${t.subtitle}</div>`:w}
            </div>
            <button class=${`chip tone-${Ke.tone}`} type="button" @click=${()=>this._moreInfo(i.telemetry_online)} title=${Ke.title}>
              <span class="dot"></span>${Ke.text}
            </button>
          </header>
          ${this._staleStrip(x)}
          <div class="body">
            <div class="scene-wrap">
              ${Wt(Xt)}
              ${Zt?T`<div class="banner idle-banner">Site idle: no power is flowing above ${5} W.</div>`:w}
            </div>
            <div class="side">
              ${t.features?.show_status_panel===!1?w:this._renderStatus(r,s,R,x.ageS)}
              ${this._renderStrips(r)}
            </div>
            ${t.features?.show_details_panel===!1?w:T`<div class="more">${this._renderDetails(r,a,l,d,p,b,u,f)}</div>`}
          </div>
        </div>
      </ha-card>
    `}_staleStrip(t){return t.stale?T`<div class="strip stale-strip">${t.reason==="telemetry_offline"?"Telemetry offline: the values shown are the last received, not live.":`Values are stale: the newest power reading is ${we(t.ageS)}.`}</div>`:w}_chip(t,r,o,i){return t==="off"?{text:"Telemetry offline",tone:"alert",title:"The dongle's telemetry polling is offline"}:o&&i==="age"?{text:`Stale \xB7 ${we(r)}`,tone:"warn",title:"No power reading has updated recently"}:t==="on"?{text:"System online",tone:"ok",title:r===null?"Telemetry online":`Telemetry online \xB7 updated ${we(r)}`}:{text:r===null?"Status unknown":`Updated ${we(r)}`,tone:"muted",title:"No telemetry-online entity configured"}}_touModel(t,r){let o=this._config?.ecco?.tou,i=Kn((o?.slot_start_minutes??[]).map(p=>v(t,p)),jn(r),o?.valid?K(I(t,o.valid)):"unknown"),s=i.slot===null?null:i.slot-1,a=s===null?void 0:o?.slot_target_soc?.[s],l=s===null?void 0:o?.slot_charge_source?.[s],d=s===null?void 0:o?.slot_power?.[s];return{touView:i,slotIdx:s,targetSocId:a,chargeSrcId:l,targetSoc:v(t,a),chargeSrc:I(t,l),slotPower:v(t,d)}}_sessionModel(t){let r=this._config?.ecco??{},o=r.free_power,i=r.dump_to_grid,s=!!(o?.active||o?.status||o?.schedule_status),a=!!(i?.active||i?.status||i?.schedule_status);return{fpConfigured:s,dumpConfigured:a,fp:Dt({active:K(I(t,o?.active)),endsAtText:I(t,o?.ends_at),scheduleStatus:I(t,o?.schedule_status),statusText:I(t,o?.status),scheduleAttrs:H(t,o?.schedule_status),anyConfigured:s},this._nowMs,"free_power"),dump:Dt({active:K(I(t,i?.active)),endsAtText:I(t,i?.ends_at),scheduleStatus:I(t,i?.schedule_status),statusText:I(t,i?.status),scheduleAttrs:H(t,i?.schedule_status),exportPowerW:v(t,i?.export_power),stopSoc:v(t,i?.stop_soc),anyConfigured:a},this._nowMs,"dump")}}_forecastModel(t){let r=this._config,o=r.ecco??{},i=a=>D(a,r.format);return{...Qn(v(t,o.forecast?.today),v(t,o.forecast?.remaining),v(t,r.today?.solar),!!o.forecast?.today,i),entity:o.forecast?.remaining??o.forecast?.today}}_renderStatus(t,r,o,i){let s=this._config,a=s.ecco??{},l=s.nodes??{},d=[],p=a.tou,{touView:c,slotIdx:b,targetSocId:g,chargeSrcId:u,targetSoc:f,chargeSrc:A,slotPower:C}=this._touModel(t,r);d.push({key:"tou",icon:"clock",label:"TOU Slot",value:c.value,sub:c.sub,tone:c.tone,entity:b===null?p?.slot_start_minutes?.[0]:p?.slot_start_minutes?.[b],title:"The slot containing the current local time, from the six slot start sensors"}),d.push({key:"charge",icon:"plug",label:"Charge Source",value:u&&A&&A!=="unknown"&&A!=="unavailable"?A:"--",sub:b===null?"Needs the current slot":C!==null?`Slot limit ${q(C,s.format)}`:"Current slot setting",tone:A&&A.toLowerCase()==="grid"?"accent":"muted",entity:u}),d.push({key:"target",icon:"target",label:"Target SOC",value:fe(f),sub:b===null?"Needs the current slot":`Slot ${c.slot} setting`,tone:f===null?"muted":"accent",entity:g});let P=l.battery?.time_to_reserve,$=xe(P,v(t,P),H(t,P)?.unit_of_measurement),E=Oe(P,$,H(t,P)),x=Hn(E);d.push({key:"runtime",icon:"battery",label:"Runtime",value:x.value,sub:x.sub,tone:x.tone,entity:P,title:E?et(E):"No time-to-reserve entity configured"});let R=a.free_power,L=a.dump_to_grid,{fp:y,dump:_}=this._sessionModel(t);d.push({key:"fp",icon:"leaf",label:"Free Power",value:y.value,sub:y.sub,tone:y.tone,entity:R?.status??R?.active??R?.schedule_status,title:I(t,R?.status)}),d.push({key:"dump",icon:"swap",label:"Dump to Grid",value:_.value,sub:_.sub,tone:_.tone,entity:L?.status??L?.active??L?.schedule_status,title:I(t,L?.status)});let k=Le(a.health?.sensors??[],a.health?.attention??[],t);d.push({key:"health",icon:k.grade==="FAILED"?"alert":"heart",label:"Health",value:k.value,sub:k.sub,tone:k.tone,entity:a.health?.sensors?.[0],wide:!0,title:[...k.failed.map(M=>`FAILED: ${M}`),...k.degraded.map(M=>`DEGRADED: ${M}`),...k.warning.map(M=>`WARNING: ${M}`),...k.attention.map(M=>`attention: ${M}`),...k.unknown.map(M=>`unknown: ${M}`)].join(`
`)||"All configured subsystems healthy"});let F=this._forecastModel(t);return d.push({key:"forecast",icon:"forecast",label:"Forecast Today",value:F.value,sub:F.sub,tone:F.known?"ok":"muted",entity:F.entity,wide:!0}),T`
      <section class="status" aria-label="ECCO system status">
        <div class="status-head">
          <span class="status-title">ECCO System Status</span>
          <span class=${`status-age ${o?"stale":""}`}><span class="dot"></span>${i===null?"No timestamp":`Updated ${we(i)}`}</span>
        </div>
        <div class="tiles">
          ${d.map(M=>T`
              <button
                type="button"
                class=${`tile tone-${M.tone} ${M.wide?"wide":""} ${M.entity?"clickable":""}`}
                title=${M.title??""}
                ?disabled=${!M.entity}
                @click=${()=>this._moreInfo(M.entity)}
              >
                <span class="tile-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d=${oe[M.icon]}></path></svg></span>
                <span class="tile-text">
                  <span class="tile-label">${M.label}</span>
                  <span class="tile-value">${M.value}</span>
                  ${M.sub?T`<span class="tile-sub">${M.sub}</span>`:w}
                </span>
                ${M.entity?T`<svg class="tile-chev" viewBox="0 0 24 24" aria-hidden="true"><path d=${oe.chevron}></path></svg>`:w}
              </button>
            `)}
        </div>
      </section>
    `}get _diagStripOn(){return this._config?.features?.show_diagnostics_strip!==!1}get _todayStripOn(){return this._config?.features?.show_today_strip!==!1&&Object.values(this._config?.today??{}).some(Boolean)}_metric(t,r,o,i="",s=""){return T`
      <button type="button" class=${`metric ${i} ${o?"clickable":""}`} ?disabled=${!o} title=${s||(o??"")} @click=${()=>this._moreInfo(o)}>
        <span class="metric-label">${t}</span>
        <span class="metric-value">${r}</span>
      </button>`}_diagMetrics(t){let r=this._config?.nodes??{},o=this._config?.inverter_details??{},i=K(I(t,r.grid?.connected));return T`<div class="metrics diag-metrics">
      ${this._metric("Grid voltage",Qe(v(t,r.grid?.voltage)),r.grid?.voltage)}
      ${this._metric("Grid frequency",Je(v(t,r.grid?.frequency)),r.grid?.frequency)}
      ${this._metric("Grid status",i==="on"?"Connected":i==="off"?"Disconnected":"Unknown",r.grid?.connected,i==="on"?"tone-ok":i==="off"?"tone-alert":"tone-muted")}
      ${this._metric("AC transformer",re(v(t,o.ac_temperature)),o.ac_temperature)}
      ${this._metric("DC transformer",re(v(t,o.dc_temperature)),o.dc_temperature)}
    </div>`}_shareButton(t){let r=this._config?.today??{},o=Lt(v(t,r.solar),v(t,r.load));return T`<button type="button" class="share" ?disabled=${!r.load} title="Solar Share: today's solar energy over today's home load (the Overview's definition)" @click=${()=>this._moreInfo(r.solar)}>
      <span class="share-label">Solar Share</span>
      <span class="share-value">${o===null?"--":fe(o*100)}</span>
      <span class="share-bar" aria-hidden="true"><span style=${`width:${o===null?0:Math.round(o*100)}%`}></span></span>
    </button>`}_todayMetrics(t){let r=this._config?.today??{},o=this._config?.format;return T`<div class="metrics today-metrics">
      ${this._metric("Solar",D(v(t,r.solar),o),r.solar,"solar")}
      ${this._metric("Home load",D(v(t,r.load),o),r.load,"home")}
      ${this._metric("Grid import",D(v(t,r.import),o),r.import,"grid")}
      ${this._metric("Grid export",D(v(t,r.export),o),r.export,"grid")}
      ${this._metric("Battery charged",D(v(t,r.battery_charge),o),r.battery_charge,"battery")}
      ${this._metric("Battery discharged",D(v(t,r.battery_discharge),o),r.battery_discharge,"battery")}
    </div>`}_renderStrips(t){return!this._diagStripOn&&!this._todayStripOn?w:T`
      ${this._diagStripOn?T`<section class="strip-panel diag" aria-label="Live diagnostics">
              <div class="strip-head"><span class="strip-title">Live diagnostics</span></div>
              ${this._diagMetrics(t)}
            </section>`:w}
      ${this._todayStripOn?T`<section class="strip-panel today-strip" aria-label="Today">
              <div class="strip-head">
                <span class="strip-title">Today</span>
                ${this._shareButton(t)}
              </div>
              ${this._todayMetrics(t)}
            </section>`:w}
    `}_row(t,r,o,i){return T`
      <div class=${`row ${o?"clickable":""}`} @click=${()=>this._moreInfo(o)} role=${o?"button":"listitem"} tabindex=${o?0:-1}>
        <span class="row-label">${t}</span>
        <span class="row-value">${r}${i?T`<span class="row-note">${i}</span>`:w}</span>
      </div>`}_attention(t){let r=this._config?.ecco??{},o=this._config?.nodes??{},i=this._sessionModel(t);return Bn({health:Le(r.health?.sensors??[],r.health?.attention??[],t),gridConnected:K(I(t,o.grid?.connected)),sessions:[{name:"Free Power",view:i.fp},{name:"Dump to Grid",view:i.dump}]})}_foldToggle(t,r){let o=r.target.open;t==="today"?this._todayOpen=o:this._systemOpen=o}_renderTodayFold(t){let r=this._config,o=r.today??{},i=r.format;if(!this._todayStripOn)return w;let s=v(t,o.solar),a=v(t,o.load),l=Lt(s,a),d=Zn(s===null?null:D(s,i),a===null?null:D(a,i),l===null?null:fe(l*100)),p=r.ecco?.forecast?.today||r.ecco?.forecast?.remaining?this._forecastModel(t):null;return T`
      <details class="fold today-fold" ?open=${this._todayOpen} @toggle=${c=>this._foldToggle("today",c)}>
        <summary>
          <span class="fold-title">Today</span>
          <span class="fold-sum">${d}</span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${oe.chevron}></path></svg>
        </summary>
        <div class="fold-body">
          <div class="fold-tools">${this._shareButton(t)}</div>
          ${this._todayMetrics(t)}
          ${p?T`<div class="fold-rows">${this._row("Forecast today",p.value,p.entity,p.sub)}</div>`:w}
        </div>
      </details>
    `}_renderSystemFold(t,r,o){let i=this._config,s=i.ecco??{},a=i.nodes??{},l=i.inverter_details??{},d=[];if(i.features?.show_status_panel!==!1){let{touView:c,chargeSrc:b,targetSoc:g}=this._touModel(t,r);if(s.tou?.slot_start_minutes?.length){let x=Xn(c,b,g);d.push(this._row(x.label,x.value,s.tou.slot_start_minutes[c.slot===null?0:c.slot-1],x.note))}let u=this._sessionModel(t),f=s.free_power,A=s.dump_to_grid;Ht(u.fp,u.fpConfigured)&&d.push(this._row("Free Power",u.fp.value,f?.status??f?.active??f?.schedule_status,u.fp.sub)),Ht(u.dump,u.dumpConfigured)&&d.push(this._row("Dump to Grid",u.dump.value,A?.status??A?.active??A?.schedule_status,u.dump.sub));let C=a.battery?.time_to_reserve,P=Oe(C,xe(C,v(t,C),H(t,C)?.unit_of_measurement),H(t,C));P&&Yn(P)&&d.push(this._row("Time to reserve",et(P).replace(/^Time to reserve: /,""),C));let $=Le(s.health?.sensors??[],s.health?.attention??[],t),E=qn($);E&&d.push(this._row("Health",E,s.health?.sensors?.[0],$.notes.length>0?$.notes.join(", "):void 0));for(let x of s.health?.sensors??[]){let R=tt(x,t);if(R.word==="Healthy")continue;let L=typeof H(t,x)?.summary=="string"?String(H(t,x)?.summary).trim().slice(0,80):void 0;d.push(this._row(ut(x),R.word,x,L))}for(let x of s.health?.attention??[])K(I(t,x))==="on"&&d.push(this._row(ut(x),"Needs attention",x))}if(i.features?.show_details_panel!==!1&&(a.inverter?.state&&d.push(this._row("Inverter state",I(t,a.inverter.state)??"--",a.inverter.state)),a.inverter?.power&&d.push(this._row("AC output",q(v(t,a.inverter.power),i.format),a.inverter.power)),l.temperature&&d.push(this._row("Inverter temperature",re(v(t,l.temperature)),l.temperature)),l.battery_temperature&&d.push(this._row("Battery temperature",re(v(t,l.battery_temperature)),l.battery_temperature)),!this._diagStripOn)){l.ac_temperature&&d.push(this._row("AC transformer",re(v(t,l.ac_temperature)),l.ac_temperature)),l.dc_temperature&&d.push(this._row("DC transformer",re(v(t,l.dc_temperature)),l.dc_temperature));let c=K(I(t,a.grid?.connected));a.grid?.connected&&d.push(this._row("Grid connected",c==="on"?"Yes":c==="off"?"No":"Unknown",a.grid.connected)),a.grid?.voltage&&d.push(this._row("Grid voltage",Qe(v(t,a.grid.voltage)),a.grid.voltage)),a.grid?.frequency&&d.push(this._row("Grid frequency",Je(v(t,a.grid.frequency)),a.grid.frequency))}if(d.length===0&&!this._diagStripOn&&!o.open)return w;let p=Wn(o.open,this._systemOpen);return T`
      <details class="fold system-fold" ?open=${p} @toggle=${c=>this._foldToggle("system",c)}>
        <summary
          @click=${c=>{o.open&&c.preventDefault()}}
        >
          <span class="fold-title">System and diagnostics</span>
          <span class=${`fold-sum tone-${o.tone}`}><span class="dot"></span>${o.word}</span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${oe.chevron}></path></svg>
        </summary>
        <div class="fold-body">
          ${this._diagStripOn?this._diagMetrics(t):w}
          ${d.length>0?T`<div class="fold-rows">${d}</div>`:w}
        </div>
      </details>
    `}_renderStacked(t,r,o,i,s,a){let l=this._config,d=l.ecco??{},p=this._attention(s);return T`
      <ha-card style=${`--ef-crossfade:${l.scene?.crossfade_ms??900}ms`}>
        <div class="card stacked">
          <div class="pad">
            <header class="head one-line">
              <div class="brand" title=${l.subtitle??""}>${l.title??"Energy Flow"}</div>
              <button class=${`chip tone-${o.tone}`} type="button" @click=${()=>this._moreInfo(d.telemetry_online)} title=${o.title}>
                <span class="dot"></span>${o.text}
              </button>
            </header>
            ${this._staleStrip(i)}
            <div class="scene-wrap">
              ${Wt(t)}
              ${r?T`<div class="banner idle-banner">Site idle: no power is flowing above ${5} W.</div>`:w}
            </div>
            <div class="dock">${this._renderTodayFold(s)}${this._renderSystemFold(s,a,p)}</div>
          </div>
        </div>
      </ha-card>
    `}_renderDetails(t,r,o,i,s,a,l,d){let p=this._config,c=p.nodes??{},b=p.ecco??{},g=p.inverter_details??{},u=p.format,f=(k,F,M,Q)=>T`
      <div class=${`row ${M?"clickable":""}`} @click=${()=>this._moreInfo(M)} role=${M?"button":"listitem"} tabindex=${M?0:-1}>
        <span class="row-label">${k}</span>
        <span class="row-value">${F}${Q?T`<span class="row-note">${Q}</span>`:w}</span>
      </div>`,A=k=>re(v(t,k)),C=Un(c.battery?.time_to_target,t),P=K(I(t,c.grid?.connected)),$=c.battery?.time_to_reserve,E=Oe($,xe($,v(t,$),H(t,$)?.unit_of_measurement),H(t,$)),x=Le(b.health?.sensors??[],b.health?.attention??[],t),R=p.today??{},L=this._diagStripOn,y=Object.values(R).some(Boolean)&&!this._todayStripOn,_=v(t,b.forecast?.tomorrow);return T`
      <details class="details" ?open=${this._detailsOpen} @toggle=${k=>this._detailsOpen=k.target.open}>
        <summary>
          <span>Inverter, grid and diagnostics</span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d=${oe.chevron}></path></svg>
        </summary>
        <div class="details-grid">
          <div class="group">
            <div class="group-title">Inverter</div>
            ${f("State",I(t,c.inverter?.state)??"--",c.inverter?.state)}
            ${f("AC output",q(s,u),c.inverter?.power)}
            ${f("Home load",q(d,u),c.home?.power,v(t,c.home?.power)===0&&d!==0?"derived":void 0)}
            ${L?w:f("AC transformer",A(g.ac_temperature),g.ac_temperature)}
            ${L?w:f("DC transformer",A(g.dc_temperature),g.dc_temperature)}
            ${g.temperature?f("Temperature",A(g.temperature),g.temperature):w}
          </div>
          <div class="group">
            <div class="group-title">Grid</div>
            ${L?w:f("Connected",P==="on"?"Yes":P==="off"?"No":"Unknown",c.grid?.connected)}
            ${f("Power",l===null?"--":`${q(Math.abs(l),u)} ${l>=5?"import":l<=-5?"export":""}`,c.grid?.power)}
            ${L?w:f("Voltage",Qe(v(t,c.grid?.voltage)),c.grid?.voltage)}
            ${L?w:f("Frequency",Je(v(t,c.grid?.frequency)),c.grid?.frequency)}
          </div>
          <div class="group">
            <div class="group-title">Solar</div>
            ${r.map((k,F)=>f(k.label??`Array ${F+1}`,q(o[F]??null,u),k.power))}
            ${f("Total",q(i,u),c.solar_total,c.solar_total?void 0:r.length>1?"sum of arrays":void 0)}
            ${b.forecast?.tomorrow?f("Forecast tomorrow",D(_,u),b.forecast.tomorrow):w}
          </div>
          <div class="group">
            <div class="group-title">Battery</div>
            ${f("Power",a===null?"--":`${q(Math.abs(a),u)} ${a>=5?"discharge":a<=-5?"charge":""}`,c.battery?.power)}
            ${f("State of charge",fe(v(t,c.battery?.soc)),c.battery?.soc)}
            ${f("Time to reserve",E?et(E).replace(/^Time to reserve: /,""):"No entity configured",$)}
            ${f("Time to charge target",C.value,c.battery?.time_to_target,C.sub)}
            ${g.battery_temperature?f("Temperature",A(g.battery_temperature),g.battery_temperature):w}
          </div>
          ${(b.health?.sensors?.length??0)>0?T`<div class="group">
                  <div class="group-title">Health</div>
                  ${(b.health?.sensors??[]).map(k=>{let F=tt(k,t);return f(k.replace(/^.*?\./,"").replace(/^ecco_health_/,"").replace(/_/g," "),F.word,k,F.note??(typeof H(t,k)?.summary=="string"&&F.word!=="Healthy"?String(H(t,k)?.summary).trim().slice(0,80):void 0))})}
                  ${(b.health?.attention??[]).map(k=>f(ut(k),K(I(t,k))==="on"?"Needs attention":K(I(t,k))==="off"?"Clear":"Unknown",k))}
                  ${x.attention.length+x.failed.length>0?T`<div class="row-note block">Warnings are listed in full above; the Health tile summarises them.</div>`:w}
                </div>`:w}
          ${y?T`<div class="group today">
                  <div class="group-title">Today</div>
                  ${f("Solar",D(v(t,R.solar),u),R.solar)}
                  ${f("Load",D(v(t,R.load),u),R.load)}
                  ${f("Import",D(v(t,R.import),u),R.import)}
                  ${f("Export",D(v(t,R.export),u),R.export)}
                  ${f("Battery charge",D(v(t,R.battery_charge),u),R.battery_charge)}
                  ${f("Battery discharge",D(v(t,R.battery_discharge),u),R.battery_discharge)}
                </div>`:w}
        </div>
      </details>
    `}_layout(t,r){try{return ct(t,r)}catch{return ct(t)}}_pathFor(t,r){let o=t.querySelector(`#${CSS.escape(r)}`);if(!o)return null;let i=o.getAttribute("d")??"",s=this._lengthCache.get(o);return(!s||s.d!==i)&&(s={d:i,length:o.getTotalLength()},this._lengthCache.set(o,s)),s.length?{path:o,length:s.length}:null}_animate(){this._raf=requestAnimationFrame(()=>this._animate());let t=this.shadowRoot;if(!t||this._reducedMotion)return;let r=performance.now()/1e3;this._applyLinkPulse(r);let o=t.querySelectorAll(".pulse");o.length&&o.forEach(i=>{let s=i.dataset.path,a=parseFloat(i.dataset.duration??""),l=parseFloat(i.dataset.phase??"0");if(!s||!a)return;let d=this._pathFor(t,s);if(!d)return;let p=(r/a+l)%1;i.dataset.reversed==="1"&&(p=1-p);let c=d.path.getPointAtLength(p*d.length);i.setAttribute("transform",`translate(${c.x.toFixed(2)},${c.y.toFixed(2)})`)})}_applyLinkPulse(t){if(!this._breathers.length||this._reducedMotion)return;let r=On(t).toFixed(3);for(let o of this._breathers)o.style.setProperty("--link-pulse",r)}_placeChevrons(){let t=this.shadowRoot;t&&t.querySelectorAll(".chevron").forEach(r=>{let o=r.dataset.path,i=parseFloat(r.dataset.phase??"0.5");if(!o)return;let s=this._pathFor(t,o);if(!s)return;let a=r.dataset.reversed==="1",l=(a?1-i:i)*s.length,d=s.path.getPointAtLength(Math.max(0,l-2)),p=s.path.getPointAtLength(Math.min(s.length,l+2)),c=Math.atan2(p.y-d.y,p.x-d.x)*180/Math.PI+(a?180:0),b=s.path.getPointAtLength(l);r.setAttribute("transform",`translate(${b.x.toFixed(2)},${b.y.toFixed(2)}) rotate(${c.toFixed(1)})`)})}};j.styles=ht`
    :host {
      display: block;
      --ef-bg-a: #0a1220;
      --ef-bg-b: #0d1626;
      --ef-surface: rgba(255, 255, 255, 0.045);
      --ef-surface-2: rgba(255, 255, 255, 0.07);
      --ef-border: rgba(255, 255, 255, 0.09);
      --ef-text: #e9eefb;
      --ef-muted: #8e9bb7;
      --ef-ok: #35e08a;
      --ef-warn: #f5b942;
      --ef-alert: #ff6b6b;
      --ef-accent: #5aa9ff;
      --ef-solar: #f7c948;
      --ef-grid: #3ea6ff;
      --ef-battery: #35e08a;
      --ef-home: #a9dcff;
      color: var(--ef-text);
      font-family: var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, sans-serif);
    }
    ha-card {
      background: radial-gradient(120% 90% at 20% 0%, #14213a 0%, var(--ef-bg-a) 48%, var(--ef-bg-b) 100%);
      border-radius: 24px;
      overflow: hidden;
      border: 1px solid rgba(255, 255, 255, 0.06);
      box-shadow: 0 18px 50px rgba(0, 0, 0, 0.45);
    }
    .card {
      container-type: inline-size;
      padding: 14px 14px 10px;
    }
    .head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      padding: 4px 4px 8px;
    }
    .wordmark {
      font-size: 15px;
      font-weight: 900;
      letter-spacing: 0.34em;
      color: #dfe7f7;
      margin-bottom: 2px;
    }
    .wm-accent {
      color: var(--ef-ok);
    }
    .brand {
      font-size: 24px;
      font-weight: 800;
      letter-spacing: -0.02em;
      line-height: 1.1;
    }
    .subtitle {
      color: var(--ef-muted);
      font-size: 13px;
      margin-top: 3px;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
      color: var(--ef-text);
      border-radius: 999px;
      padding: 8px 14px;
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--ef-muted);
      box-shadow: 0 0 10px currentColor;
      flex: none;
    }
    .tone-ok .dot,
    .status-age .dot {
      background: var(--ef-ok);
      color: var(--ef-ok);
    }
    .tone-warn .dot,
    .status-age.stale .dot {
      background: var(--ef-warn);
      color: var(--ef-warn);
    }
    .tone-alert .dot {
      background: var(--ef-alert);
      color: var(--ef-alert);
    }
    .body {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      grid-template-areas: "scene" "side" "more";
      gap: 12px;
    }
    .scene-wrap {
      grid-area: scene;
    }
    .side {
      grid-area: side;
    }
    .more {
      grid-area: more;
      min-width: 0;
    }
    /* Wide: the scene with the collapsible details under it; status, diagnostics and Today beside it. */
    @container (min-width: 760px) {
      .body {
        grid-template-columns: minmax(0, 1.75fr) minmax(300px, 1fr);
        grid-template-areas: "scene side" "more side";
        grid-template-rows: auto 1fr;
        align-items: start;
      }
    }
    /* Artwork plates: the whole 1448 x 1086 canvas at every width (no crop, so the hardware anchors never move). */
    .scene.artwork {
      aspect-ratio: 1448 / 1086;
      max-height: none;
      height: auto;
      background: #0a1322;
    }
    .scene.artwork .plate {
      image-rendering: auto;
    }
    .scene.artwork .plate.entering {
      animation: ef3d-plate-in var(--ef-crossfade, 900ms) ease-in-out both;
    }
    @keyframes ef3d-plate-in {
      from {
        opacity: 0;
      }
      to {
        opacity: 1;
      }
    }
    .scene.artwork .pill-label {
      font-size: calc(11px * var(--k, 1));
    }
    .scene.artwork .pill-value {
      font-size: calc(19px * var(--k, 1));
    }
    .scene.artwork .pill-sub {
      font-size: calc(10px * var(--k, 1));
    }
    .scene.artwork .ring-value {
      font-size: calc(12px * var(--k, 1));
    }
    .scene.artwork .ring-caption {
      font-size: calc(6.5px * var(--k, 1));
    }
    .scene.artwork .pill-border {
      stroke-width: calc(1.4px * var(--k, 1));
    }
    .scene.artwork .ring-track,
    .scene.artwork .ring-fill {
      stroke-width: calc(5px * var(--k, 1));
    }
    .scene.artwork .pill-bg {
      fill: rgba(7, 12, 24, 0.78);
    }
    .scene.artwork .chevron path {
      stroke-width: 2;
    }
    .scene-wrap {
      position: relative;
      border-radius: 20px;
      overflow: hidden;
      background: #0a1322;
      border: 1px solid rgba(255, 255, 255, 0.05);
    }
    .scene {
      display: block;
      width: 100%;
      height: auto;
      max-height: 640px;
      user-select: none;
    }
    .banner {
      position: absolute;
      left: 12px;
      right: 12px;
      bottom: 12px;
      padding: 8px 12px;
      border-radius: 12px;
      font-size: 12px;
      font-weight: 600;
      background: rgba(10, 15, 28, 0.82);
      border: 1px solid var(--ef-border);
      backdrop-filter: blur(6px);
    }
    .strip {
      margin: 0 0 10px;
      padding: 9px 14px;
      border-radius: 12px;
      font-size: 12.5px;
      font-weight: 600;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
    }
    .stale-strip {
      color: var(--ef-warn);
      border-color: rgba(245, 185, 66, 0.45);
      background: rgba(245, 185, 66, 0.08);
    }
    .side {
      display: flex;
      flex-direction: column;
      gap: 10px;
      min-width: 0;
      container-type: inline-size;
    }
    /* K1 (F8): the calm-state tag used to float over the scene (top right, 92 px down), where it lay on the solar array at tablet widths and on the house at phone width. It now sits in the flow UNDER the
       picture, so it can never cover a node, a route or the house, at any width. */
    .idle-banner {
      position: static;
      margin: 8px 0 0;
      color: var(--ef-muted);
      font-weight: 500;
      backdrop-filter: none;
    }

    /* ---- scene palette (night default) ---- */
    .scene {
      --sky-a: #182845;
      --sky-b: #0a1322;
      --ground-top: #10322d;
      --ground-side: #07160f;
      --lawn: rgba(255, 255, 255, 0.03);
      --drive: #2a3346;
      --wall-l: #3b4356;
      --wall-r: #272e3d;
      --roof: #1a2130;
      --roof-back: #121826;
      --window: #ffd37a;
      --window-glow: 0.75;
      --pv: #163a74;
      --pv-line: rgba(140, 190, 255, 0.35);
      --canopy-1: #1f5a3c;
      --canopy-2: #184830;
      --canopy-3: #12392a;
      --lamp: 1;
      --star: 0.8;
      --moon: 1;
      --sun: 0;
      --cab: #d9dde6;
      --cab-r: #aab1c0;
      --cab-t: #eef1f6;
      --wire: rgba(170, 190, 220, 0.4);
    }
    .scene.dusk {
      --sky-a: #3a3558;
      --sky-b: #121a2e;
      --ground-top: #1c4635;
      --wall-l: #5a5f73;
      --wall-r: #3b4052;
      --window-glow: 0.5;
      --pv: #1b4a8f;
      --star: 0.25;
      --moon: 0.5;
      --sun: 0.55;
      --canopy-1: #2b6a46;
      --canopy-2: #205538;
      --canopy-3: #18432d;
    }
    .scene.day {
      --sky-a: #35598f;
      --sky-b: #16243f;
      --ground-top: #2f6b45;
      --ground-side: #16331f;
      --lawn: rgba(255, 255, 255, 0.05);
      --drive: #4a5569;
      --wall-l: #cdc7bb;
      --wall-r: #9b958b;
      --roof: #2d3443;
      --roof-back: #232a38;
      --window: #2f4b73;
      --window-glow: 0;
      --pv: #2460bb;
      --pv-line: rgba(200, 225, 255, 0.45);
      --canopy-1: #3f8c57;
      --canopy-2: #2f7246;
      --canopy-3: #245a37;
      --lamp: 0;
      --star: 0;
      --moon: 0;
      --sun: 1;
      --wire: rgba(210, 225, 245, 0.45);
    }
    .sky-a {
      stop-color: var(--sky-a);
    }
    .sky-b {
      stop-color: var(--sky-b);
    }
    .star {
      fill: #ffffff;
      opacity: var(--star);
    }
    .moon {
      fill: #e9f0ff;
      opacity: var(--moon);
    }
    .moon-halo {
      fill: #cfe0ff;
      opacity: calc(var(--moon) * 0.12);
      filter: url(#ef3d-blur-soft);
    }
    .sun-disc {
      fill: #ffe9a8;
      opacity: var(--sun);
    }
    .sun-halo {
      fill: #ffd56a;
      opacity: calc(var(--sun) * 0.22);
      filter: url(#ef3d-blur-soft);
    }
    .ground-top {
      fill: var(--ground-top);
    }
    .ground-side {
      fill: var(--ground-side);
    }
    .ground-side-r {
      filter: brightness(0.8);
    }
    .lawn-stripe {
      fill: var(--lawn);
    }
    .drive {
      fill: var(--drive);
      opacity: 0.9;
    }
    .drive.path {
      opacity: 0.55;
    }
    .tree-shadow {
      fill: rgba(0, 0, 0, 0.35);
    }
    .trunk {
      fill: #3b2a1e;
    }
    .canopy.c1 {
      fill: var(--canopy-1);
    }
    .canopy.c2 {
      fill: var(--canopy-2);
    }
    .canopy.c3 {
      fill: var(--canopy-3);
    }
    .lamp-post {
      stroke: #6a7388;
      stroke-width: 1.2;
    }
    .lamp-light {
      fill: #ffe6a0;
      opacity: calc(0.25 + var(--lamp) * 0.75);
    }
    .lamp-halo {
      fill: #ffd36a;
      opacity: calc(var(--lamp) * 0.28);
      filter: url(#ef3d-blur);
    }
    .contact-shadow {
      fill: rgba(0, 0, 0, 0.42);
      filter: url(#ef3d-blur);
    }
    .contact-shadow.soft {
      fill: rgba(0, 0, 0, 0.5);
    }
    .wall-l {
      fill: var(--wall-l);
    }
    .wall-r {
      fill: var(--wall-r);
    }
    .gable {
      filter: brightness(1.06);
    }
    .window {
      fill: var(--window);
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
      filter: drop-shadow(0 0 calc(var(--window-glow) * 6px) rgba(255, 200, 100, var(--window-glow)));
    }
    .window.small {
      opacity: 0.85;
    }
    .door {
      fill: #5a3d2b;
      stroke: rgba(0, 0, 0, 0.4);
      stroke-width: 0.6;
    }
    .garage-door {
      fill: rgba(255, 255, 255, 0.16);
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
    }
    .garage-line {
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
      fill: none;
    }
    .roof-front {
      fill: var(--roof);
    }
    .roof-back {
      fill: var(--roof-back);
    }
    .roof-flat {
      fill: var(--roof-back);
    }
    .roof-flat-top {
      fill: var(--roof);
    }
    .roof-lip {
      fill: #0f1420;
    }
    .fascia {
      fill: #0d111a;
    }
    .ridge {
      stroke: rgba(255, 255, 255, 0.18);
      stroke-width: 1;
      fill: none;
    }
    .pv {
      fill: var(--pv);
      stroke: rgba(190, 220, 255, 0.55);
      stroke-width: 0.7;
    }
    .pv-line {
      stroke: var(--pv-line);
      stroke-width: 0.5;
    }
    .inverter-face {
      fill: #c9ced8;
      stroke: rgba(0, 0, 0, 0.45);
      stroke-width: 0.6;
    }
    .inverter-vent {
      stroke: rgba(0, 0, 0, 0.35);
      stroke-width: 0.6;
      fill: none;
    }
    .inverter-led {
      fill: var(--ef-ok);
    }
    .inverter-led-halo {
      fill: var(--ef-ok);
      opacity: 0.35;
      filter: url(#ef3d-blur);
    }
    .cab-l {
      fill: var(--cab);
    }
    .cab-r {
      fill: var(--cab-r);
    }
    .cab-t {
      fill: var(--cab-t);
    }
    .cab-strip-bg {
      fill: #1b2230;
    }
    .cab-strip {
      fill: var(--ef-battery);
      filter: drop-shadow(0 0 4px rgba(53, 224, 138, 0.9));
    }
    .cab-label {
      font-size: 7.5px;
      font-weight: 800;
      letter-spacing: 0.12em;
      fill: #2b3140;
      text-anchor: middle;
    }
    .pylon-line {
      stroke: #7a879e;
      stroke-width: 1.6;
      stroke-linecap: round;
    }
    .pylon-line.thin {
      stroke-width: 0.8;
      opacity: 0.8;
    }
    .wire {
      stroke: var(--wire);
      stroke-width: 1;
      fill: none;
    }
    .pylon-tip {
      fill: #ff6b6b;
      opacity: 0.9;
    }
    .pylon.live .pylon-line {
      filter: drop-shadow(0 0 3px rgba(62, 166, 255, 0.6));
    }
    .pylon.unknown {
      opacity: 0.6;
    }

    /* ---- flows ---- */
    .flow-base {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      opacity: 0.22;
    }
    .flow-dots {
      fill: none;
      stroke: var(--flow-colour);
      stroke-width: 2.4;
      stroke-linecap: round;
      stroke-dasharray: 0.1 7;
      opacity: 0.55;
    }
    .flow-glow {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      opacity: 0;
      filter: url(#ef3d-blur);
    }
    .flow-packets {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      opacity: 0;
      filter: drop-shadow(0 0 3px var(--flow-colour));
    }
    .flow.moving .flow-packets {
      animation: ef3d-dash linear infinite;
    }
    .flow.moving.reversed .flow-packets {
      animation-direction: reverse;
    }
    .flow.idle .flow-base,
    .flow.idle .flow-dots {
      opacity: 0.14;
    }
    .flow.unknown .flow-base {
      stroke: #6b778d;
      stroke-dasharray: 3 5;
      opacity: 0.45;
    }
    .flow.unknown .flow-dots {
      display: none;
    }
    .scene.stale .flow-base,
    .scene.stale .flow-dots {
      opacity: 0.12;
    }
    /* Artwork routes: thin base, soft glow, crisp highlight, travelling particles. */
    .fine-base {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0.55;
    }
    .fine-glow {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      filter: url(#ef3d-blur);
    }
    .fine-highlight {
      fill: none;
      stroke: #ffffff;
      stroke-linecap: round;
      stroke-linejoin: round;
      mix-blend-mode: screen;
    }
    /* The whole centreline of a partly buried route: the particles' path, never painted. */
    .fine-track {
      fill: none;
      stroke: none;
    }
    .fine-base {
      opacity: 0.4;
    }
    .fine-riser {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      filter: drop-shadow(0 0 3px var(--flow-colour));
    }
    .flow.fine.idle .fine-base {
      opacity: 0.16;
    }
    .flow.fine.idle .fine-riser,
    .flow.fine.unknown .fine-riser {
      opacity: 0.2;
      filter: none;
    }
    .debug-entry {
      stroke: #00e5ff;
      stroke-width: 3;
    }
    .flow.fine.unknown .fine-base {
      stroke: #9aa6bd;
      stroke-dasharray: 4 6;
      opacity: 0.35;
    }
    .scene.stale .fine-base {
      opacity: 0.18;
    }
    .node-light-halo {
      fill: var(--flow-colour);
      opacity: 0.1;
      filter: url(#ef3d-blur-soft);
    }
    .node-light-core {
      fill: var(--flow-colour);
      opacity: 0.35;
    }
    .node-light.active .node-light-halo {
      opacity: 0.5;
    }
    .node-light.active .node-light-core {
      fill: #ffffff;
      opacity: 0.95;
      filter: drop-shadow(0 0 4px var(--flow-colour));
    }
    .gland-halo,
    .gland-core {
      opacity: 0;
    }
    .gland.active .gland-halo {
      fill: var(--flow-colour);
      opacity: 0.45;
      filter: url(#ef3d-blur);
    }
    .gland.active .gland-core {
      fill: #ffffff;
      opacity: 0.9;
    }
    /* Connectors: coloured dots on casing dots, so a card always reads as linked to its equipment; brighter while active. */
    .info-line {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0.72;
      stroke-dasharray: 0.01 calc(6px * var(--k, 1));
    }
    .info-under {
      fill: none;
      stroke: rgb(10, 20, 35);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0.42;
      stroke-dasharray: 0.01 calc(6px * var(--k, 1));
    }
    /* Casings and cores follow the plate's day/night crossfade instead of switching ahead of it (never the group
       opacity, which carries the pulse). */
    .info-under,
    .info-line {
      transition:
        stroke 900ms ease-in-out,
        opacity 900ms ease-in-out;
    }
    .info-link.active .info-under {
      opacity: 0.6;
    }
    /* Night plates: a light casing lifts the dots off the dark sky and the unlit garden. */
    .night-plate .info-under {
      stroke: rgb(225, 236, 255);
      opacity: 0.24;
    }
    .night-plate .info-link.active .info-under {
      opacity: 0.32;
    }
    .night-plate .info-line {
      opacity: 0.85;
    }
    /* The grid's blue would vanish into a blue day sky inside its casing: a pale core keeps the dots filled. */
    .scene:not(.night-plate) .info-grid .info-line {
      stroke: #d6ebff;
    }
    .info-glow {
      fill: none;
      stroke: var(--flow-colour);
      stroke-linecap: round;
      stroke-linejoin: round;
      opacity: 0;
      filter: url(#ef3d-blur);
    }
    .info-link.active .info-line {
      opacity: 1;
    }
    .info-link.active .info-glow {
      opacity: 0.16;
    }
    /* Pulse links (scene.links "pulse", the default): the dotted connector above with no moving parts. While the flow
       carries power its dots and the card's border breathe together on --link-pulse (0..1, one slow sine shared by
       every card, written by the animator on just those elements); idle, unknown and stale links rest faint, grey and
       still, below the bottom of any active breath (core/motion.ts); still mode holds active links steady. */
    .pulse-link {
      opacity: ${Ln};
    }
    .pulse-link:not(.active) .info-line {
      stroke: #8a93a6;
    }
    .pulse-link.active {
      opacity: calc(${It} + ${1-It} * var(--link-pulse, 0.6));
    }
    .scene.still .pulse-link.active {
      opacity: 0.85;
    }
    .scene.links-pulse .pill.idle .pill-border {
      opacity: ${Nn};
    }
    .scene.links-pulse:not(.still):not(.stale) .pill.breathing .pill-border {
      opacity: calc(${Ft} + ${1-Ft} * var(--link-pulse, 0.6));
      filter: drop-shadow(0 0 calc((1px + 5px * var(--link-pulse, 0.6)) * var(--k, 1)) var(--pill-colour));
    }
    /* The grid's blue border would vanish into a blue day sky: a pale stroke, like its link's pale core. */
    .scene.links-pulse:not(.night-plate) .pill.pill-grid:not(.unknown) .pill-border {
      stroke: #d6ebff;
    }
    .debug-obstacle {
      fill: rgba(255, 59, 107, 0.16);
      stroke: rgba(255, 59, 107, 0.85);
      stroke-width: calc(0.8px * var(--k, 1));
    }
    .debug-equipment {
      fill: none;
      stroke: #ffd400;
      stroke-width: calc(0.8px * var(--k, 1));
      stroke-dasharray: 3 3;
    }
    .debug-equipment-label {
      font-size: calc(6px * var(--k, 1));
      fill: #ffe77a;
      paint-order: stroke;
      stroke: rgba(0, 0, 0, 0.85);
      stroke-width: calc(1.4px * var(--k, 1));
    }
    .debug-node-dot {
      fill: var(--flow-colour);
      stroke: #000;
      stroke-width: calc(0.6px * var(--k, 1));
    }
    .debug-node-label {
      font-size: calc(7px * var(--k, 1));
      font-weight: 800;
      fill: #fff;
      paint-order: stroke;
      stroke: rgba(0, 0, 0, 0.9);
      stroke-width: calc(1.8px * var(--k, 1));
    }
    .debug-paving {
      fill: none;
      stroke: #ffffff;
      stroke-width: 2;
      stroke-dasharray: 6 5;
      opacity: 0.9;
    }
    .debug-buried {
      fill: none;
      stroke: var(--flow-colour);
      stroke-width: calc(1.2px * var(--k, 1));
      stroke-dasharray: calc(2px * var(--k, 1)) calc(3px * var(--k, 1));
      opacity: 0.95;
    }
    .debug-ring {
      fill: none;
      stroke: #ff3b6b;
      stroke-width: 2;
    }
    .debug-port {
      fill: #fff;
      stroke: #ff3b6b;
      stroke-width: 2;
    }
    .debug-zone {
      fill: none;
      stroke: #ff3b6b;
      stroke-dasharray: 8 6;
      stroke-width: 2;
    }
    .debug-label {
      font-size: calc(10px * var(--k, 1));
      font-weight: 700;
      fill: #fff;
      paint-order: stroke;
      stroke: rgba(0, 0, 0, 0.8);
      stroke-width: calc(2px * var(--k, 1));
    }
    .pulse-halo {
      fill: var(--pulse-colour);
      opacity: 0.22;
      filter: url(#ef3d-blur);
    }
    .pulse-glow {
      fill: var(--pulse-colour);
      opacity: 0.9;
    }
    .pulse-core {
      fill: #ffffff;
    }
    /* Artwork particles (power routes and connectors): a soft halo, a dark casing disc that keeps them readable on
       bright sky, walls and paving (hidden on night plates, where the glow carries them), the body and a white core. */
    .flow.fine .pulse-halo,
    .info-link .pulse-halo {
      opacity: 0.38;
    }
    .flow.fine .pulse-glow,
    .info-link .pulse-glow {
      opacity: 1;
      filter: drop-shadow(0 0 4px var(--pulse-colour));
    }
    .pulse-case {
      fill: rgb(6, 12, 24);
      opacity: 0.55;
    }
    .night-plate .pulse-case {
      display: none;
    }
    .chevron path {
      stroke: var(--pulse-colour);
    }
    .scene.still .pulse {
      display: none;
    }
    .junction {
      fill: #e7edf7;
    }
    .junction-halo {
      opacity: 0.35;
      filter: url(#ef3d-blur);
    }
    .junction.led-ok,
    .junction-halo.led-ok {
      fill: #e7edf7;
    }
    .junction.led-warn,
    .junction-halo.led-warn {
      fill: var(--ef-warn);
    }
    .junction.led-off,
    .junction-halo.led-off {
      fill: #6b778d;
      opacity: 0.6;
    }
    @keyframes ef3d-dash {
      to {
        stroke-dashoffset: var(--dash-travel, -30);
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .flow.moving .flow-packets {
        animation: none;
      }
      .pulse {
        display: none;
      }
    }

    /* ---- pills ---- */
    .pill {
      cursor: default;
    }
    .pill.clickable {
      cursor: pointer;
    }
    .pill-bg {
      fill: rgba(9, 14, 26, 0.84);
    }
    .pill-border {
      fill: none;
      stroke: var(--pill-colour);
      stroke-width: 1.4;
      opacity: 0.85;
      filter: drop-shadow(0 0 6px var(--pill-colour));
    }
    .pill.idle .pill-border,
    .pill.unknown .pill-border {
      opacity: 0.35;
      filter: none;
    }
    .pill.unknown .pill-border {
      stroke: #6b778d;
      stroke-dasharray: 4 3;
    }
    .pill.clickable:hover .pill-bg,
    .pill.clickable:focus-visible .pill-bg {
      fill: rgba(20, 28, 46, 0.92);
    }
    .pill:focus {
      outline: none;
    }
    .pill-icon-bg {
      fill: rgba(255, 255, 255, 0.06);
    }
    .pill-label {
      font-size: 11px;
      font-weight: 600;
      fill: #c8d2e6;
      letter-spacing: 0.01em;
    }
    .pill-value {
      font-size: 19px;
      font-weight: 800;
      fill: #ffffff;
      letter-spacing: -0.01em;
    }
    .pill.unknown .pill-value {
      fill: #8e9bb7;
    }
    .pill-sub {
      font-size: 10px;
      font-weight: 600;
      fill: var(--pill-colour);
    }
    .pill-extra {
      font-size: 10px;
      font-weight: 600;
      fill: #dfe7f7;
    }
    .scene.artwork .pill-extra {
      font-size: calc(10px * var(--k, 1));
    }
    .pill.tone-alert .pill-sub {
      fill: var(--ef-alert);
    }
    .pill.unknown .pill-sub,
    .pill.idle .pill-sub {
      fill: #8e9bb7;
    }
    .ring-track {
      fill: none;
      stroke: rgba(255, 255, 255, 0.1);
      stroke-width: 5;
    }
    .ring-fill {
      fill: none;
      stroke: var(--pill-colour);
      stroke-width: 5;
      stroke-linecap: round;
      filter: drop-shadow(0 0 4px var(--pill-colour));
    }
    .ring-value {
      font-size: 12px;
      font-weight: 800;
      fill: #fff;
      text-anchor: middle;
    }
    .ring-caption {
      font-size: 6.5px;
      font-weight: 700;
      fill: #8e9bb7;
      text-anchor: middle;
      letter-spacing: 0.1em;
    }

    /* ---- status grid ---- */
    .status {
      border-radius: 20px;
      background: var(--ef-surface);
      border: 1px solid var(--ef-border);
      padding: 12px;
    }
    .status-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 2px 4px 10px;
    }
    .status-title {
      font-weight: 700;
      font-size: 15px;
    }
    .status-age {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--ef-muted);
      font-size: 12px;
    }
    .status-age.stale {
      color: var(--ef-warn);
    }
    .tiles {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }
    .tile {
      display: grid;
      grid-template-columns: 30px minmax(0, 1fr) 12px;
      align-items: center;
      gap: 7px;
      text-align: left;
      border-radius: 14px;
      border: 1px solid var(--ef-border);
      background: rgba(255, 255, 255, 0.035);
      color: inherit;
      padding: 9px 6px 9px 8px;
      font: inherit;
      min-height: 72px;
      cursor: default;
    }
    /* Row three: Health (one column) and Solar Forecast (two columns), as in the reference. */
    .tiles .tile:nth-child(8) {
      grid-column: span 2;
    }
    /* Phones: two readable columns; three columns need about 150 px per tile. */
    @container (max-width: 459px) {
      .tiles {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .tiles .tile:nth-child(8) {
        grid-column: span 1;
      }
    }
    .tile.clickable {
      cursor: pointer;
    }
    .tile.clickable:hover,
    .tile.clickable:focus-visible {
      background: var(--ef-surface-2);
      border-color: rgba(255, 255, 255, 0.16);
      outline: none;
    }
    .tile-icon {
      width: 30px;
      height: 30px;
      border-radius: 50%;
      display: grid;
      place-items: center;
      background: rgba(255, 255, 255, 0.06);
      color: var(--ef-accent);
    }
    .tile-icon svg,
    .tile-chev,
    summary svg {
      width: 18px;
      height: 18px;
      fill: none;
      stroke: currentColor;
      stroke-width: 1.9;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .tile-chev {
      width: 12px;
      height: 12px;
      color: rgba(255, 255, 255, 0.4);
    }
    .tone-ok .tile-icon {
      color: var(--ef-ok);
    }
    .tone-warn .tile-icon {
      color: var(--ef-warn);
    }
    .tone-alert .tile-icon {
      color: var(--ef-alert);
      background: rgba(255, 107, 107, 0.14);
    }
    .tone-accent .tile-icon {
      color: #b8a4ff;
    }
    .tone-muted .tile-icon {
      color: var(--ef-muted);
    }
    .tile-text {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .tile-label {
      font-size: 11px;
      color: var(--ef-muted);
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .tile-value {
      font-size: 16px;
      font-weight: 800;
      letter-spacing: -0.01em;
      line-height: 1.2;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .tone-muted .tile-value {
      color: #c3cbdc;
    }
    .tone-alert .tile-value {
      color: var(--ef-alert);
    }
    .tone-warn .tile-value {
      color: var(--ef-warn);
    }
    .tile-sub {
      font-size: 10.5px;
      color: var(--ef-muted);
      margin-top: 2px;
      overflow: hidden;
      text-overflow: ellipsis;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }

    /* ---- always-visible strips (diagnostics, today) ---- */
    .strip-panel {
      border-radius: 16px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
      padding: 10px;
    }
    .strip-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      min-height: 24px;
      padding: 0 4px 8px;
    }
    .strip-title {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ef-muted);
      font-weight: 700;
    }
    .metrics {
      display: grid;
      gap: 6px;
    }
    /* Diagnostics: one instrument row of five, divided by hairlines (grid status never narrower than its value, so
       "Disconnected" always fits); below about 420 px two rows: grid status and voltage, then frequency and the two
       transformer temperatures. */
    .diag-metrics {
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(max-content, 1.2fr) minmax(0, 1fr) minmax(0, 1fr);
      gap: 0;
    }
    .diag-metrics .metric {
      align-items: center;
      text-align: center;
      border: none;
      background: none;
      padding: 3px 5px 4px;
    }
    .diag-metrics .metric + .metric {
      border-left: 1px solid var(--ef-border);
      border-radius: 0;
    }
    .diag-metrics .metric-label {
      white-space: normal;
      line-height: 1.15;
      min-height: 2.3em;
      display: flex;
      align-items: flex-end;
      justify-content: center;
    }
    .diag-metrics .metric-value {
      font-size: 13px;
      max-width: 100%;
    }
    @container (max-width: 419px) {
      .diag-metrics {
        grid-template-columns: repeat(6, minmax(0, 1fr));
        gap: 6px;
      }
      .diag-metrics .metric,
      .diag-metrics .metric + .metric {
        grid-column: span 2;
        border: 1px solid var(--ef-border);
        border-radius: 11px;
        background: rgba(255, 255, 255, 0.03);
      }
      .diag-metrics .metric:nth-child(1),
      .diag-metrics .metric:nth-child(3) {
        grid-column: span 3;
      }
      .diag-metrics .metric:nth-child(3) {
        order: -1;
      }
      .diag-metrics .metric-label {
        min-height: 0;
      }
    }
    /* Today: three pairs in columns (solar / home, import / export, charged / discharged). */
    .today-metrics {
      grid-template-columns: repeat(3, minmax(0, 1fr));
      grid-template-rows: auto auto;
      grid-auto-flow: column;
    }
    .metric {
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
      text-align: left;
      border-radius: 11px;
      border: 1px solid var(--ef-border);
      background: rgba(255, 255, 255, 0.03);
      color: inherit;
      font: inherit;
      padding: 7px 9px;
      cursor: default;
    }
    .metric.clickable {
      cursor: pointer;
    }
    .metric.clickable:hover,
    .metric.clickable:focus-visible,
    .share:not(:disabled):hover,
    .share:not(:disabled):focus-visible {
      background: var(--ef-surface-2);
      border-color: rgba(255, 255, 255, 0.16);
      outline: none;
    }
    .metric-label {
      font-size: 10.5px;
      color: var(--ef-muted);
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .metric-value {
      font-size: 14px;
      font-weight: 800;
      letter-spacing: -0.01em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      font-variant-numeric: tabular-nums;
    }
    .metric.tone-ok .metric-value {
      color: var(--ef-ok);
    }
    .metric.tone-alert .metric-value {
      color: var(--ef-alert);
    }
    .metric.tone-muted .metric-value {
      color: #c3cbdc;
    }
    /* Today's energies carry a fine accent in their flow colour. */
    .today-metrics .metric {
      padding-left: 13px;
      /* A label that wraps to two lines keeps its value on the same baseline as its row neighbours. */
      justify-content: space-between;
    }
    .today-metrics .metric-label {
      white-space: normal;
      line-height: 1.2;
    }
    .today-metrics .metric::before {
      content: "";
      position: absolute;
      left: 6px;
      top: 9px;
      bottom: 9px;
      width: 2px;
      border-radius: 2px;
      background: var(--accent, var(--ef-muted));
      opacity: 0.85;
    }
    .metric.solar {
      --accent: var(--ef-solar);
    }
    .metric.home {
      --accent: #22d3ee;
    }
    .metric.grid {
      --accent: var(--ef-grid);
    }
    .metric.battery {
      --accent: var(--ef-battery);
    }
    .share {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid rgba(247, 201, 72, 0.32);
      background: rgba(247, 201, 72, 0.07);
      color: inherit;
      font: inherit;
      border-radius: 999px;
      padding: 3px 10px;
      cursor: pointer;
    }
    .share:disabled {
      cursor: default;
    }
    .share-label {
      font-size: 11px;
      color: var(--ef-muted);
      font-weight: 600;
    }
    .share-value {
      font-size: 13px;
      font-weight: 800;
      color: var(--ef-solar);
      font-variant-numeric: tabular-nums;
    }
    .share-bar {
      width: 42px;
      height: 4px;
      border-radius: 4px;
      background: rgba(255, 255, 255, 0.1);
      overflow: hidden;
    }
    .share-bar span {
      display: block;
      height: 100%;
      border-radius: 4px;
      background: var(--ef-solar);
    }

    /* ---- details ---- */
    .details {
      border-radius: 16px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
    }
    summary {
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 14px;
      cursor: pointer;
      font-weight: 600;
      font-size: 13px;
      color: #c8d2e6;
    }
    summary::-webkit-details-marker {
      display: none;
    }
    summary svg {
      width: 16px;
      height: 16px;
      transform: rotate(90deg);
      transition: transform 0.2s ease;
    }
    .details[open] summary svg {
      transform: rotate(-90deg);
    }
    .details-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 10px 18px;
      padding: 0 14px 14px;
    }
    .group-title {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ef-muted);
      font-weight: 700;
      padding: 8px 0 4px;
    }
    .row {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      padding: 5px 0;
      border-bottom: 1px solid rgba(255, 255, 255, 0.05);
      font-size: 13px;
    }
    .row.clickable {
      cursor: pointer;
    }
    .row.clickable:hover .row-value {
      color: #fff;
    }
    .row-label {
      color: var(--ef-muted);
      text-transform: capitalize;
    }
    .row-value {
      text-align: right;
      font-weight: 600;
      display: flex;
      flex-direction: column;
      align-items: flex-end;
    }
    .row-note {
      font-size: 10.5px;
      color: var(--ef-muted);
      font-weight: 500;
    }
    .row-note.block {
      padding: 6px 0;
    }

    /* ---- stacked layout (features.layout: stacked, the default) ----
       The picture takes the whole card width; Today and System and diagnostics fold under it. No dead space: a one-line header, slim padding,
       sections that size to their content and sit two across from a 640 px card. The side layout above is untouched. */
    .card.stacked {
      padding: 0;
    }
    .pad {
      padding: 8px;
    }
    @container (max-width: 519px) {
      .pad {
        padding: 6px;
      }
    }
    .head.one-line {
      align-items: center;
      padding: 2px 4px 8px;
    }
    .stacked .brand {
      font-size: 18px;
      line-height: 1.2;
    }
    .stacked .scene {
      max-height: none;
    }
    .dock {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      align-items: start;
      gap: 8px;
      margin-top: 8px;
    }
    @container (min-width: 640px) {
      .dock {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .dock .fold[open] {
        grid-column: 1 / -1;
      }
    }
    .fold {
      container-type: inline-size;
      min-width: 0;
      border-radius: 16px;
      border: 1px solid var(--ef-border);
      background: var(--ef-surface);
    }
    .fold > summary {
      justify-content: flex-start;
      gap: 10px;
      padding: 10px 14px;
    }
    .fold[open] > summary svg {
      transform: rotate(-90deg);
    }
    .fold > summary svg {
      flex: none;
    }
    .fold-title {
      flex: none;
      font-size: 13px;
      font-weight: 700;
      color: #c8d2e6;
      white-space: nowrap;
    }
    /* L1 (19 Dec 2026): the words on a closed bar are never cut. The summary used to be a one-line, overflow-hidden flex box, and a flex box pushes
       its overflow to the START, so a long summary lost its first letters ("olar 10.8 kWh", "ttention - Grid disconnected") on a phone. It is now ordinary right
       aligned text that wraps onto a second line, with the tone dot in the text flow, and nothing is hidden. The title stays on one line and the chevron keeps its place. */
    .fold-sum {
      display: block;
      flex: 1 1 auto;
      min-width: 0;
      margin-left: auto;
      text-align: right;
      white-space: normal;
      overflow-wrap: anywhere;
      font-size: 12px;
      font-weight: 600;
      color: var(--ef-muted);
    }
    .fold-sum .dot {
      display: inline-block;
      vertical-align: middle;
      margin-right: 7px;
    }
    .fold-sum.tone-warn {
      color: var(--ef-warn);
    }
    .fold-sum.tone-alert {
      color: var(--ef-alert);
    }
    .tone-accent .dot {
      background: var(--ef-accent);
      color: var(--ef-accent);
    }
    .fold-body {
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 0 12px 12px;
    }
    .fold-tools {
      display: flex;
      justify-content: flex-end;
    }
    .fold-rows {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      column-gap: 24px;
    }
    @container (min-width: 560px) {
      .fold-rows {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .stacked .diag-metrics .metric-label {
        min-height: 0;
      }
    }
    /* A wide, opened Today fold: the six totals in one row. */
    @container (min-width: 760px) {
      .stacked .today-metrics {
        grid-template-columns: repeat(6, minmax(0, 1fr));
        grid-template-rows: auto;
        grid-auto-flow: row;
      }
    }
  `,G([Ye({attribute:!1})],j.prototype,"hass",2),G([te()],j.prototype,"_config",2),G([te()],j.prototype,"_detailsOpen",2),G([te()],j.prototype,"_todayOpen",2),G([te()],j.prototype,"_systemOpen",2),G([te()],j.prototype,"_nowMs",2),G([te()],j.prototype,"_layers",2),G([te()],j.prototype,"_widthPx",2),j=G([yn("ecco-flow-3d-card")],j);window.customCards=[...window.customCards??[],{type:"ecco-flow-3d-card",name:"ECCO 3D Energy Flow",description:"Read-only isometric energy flow scene (solar, battery, grid, home) with animated power paths and the ECCO status grid.",preview:!1}];export{j as EccoFlow3dCard};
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
