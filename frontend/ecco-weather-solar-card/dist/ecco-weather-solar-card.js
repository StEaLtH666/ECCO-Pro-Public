var ze={weather:"weather.forecast_home",sun:"sun.sun",blend_today:"sensor.ecco_solar_forecast_today",blend_remaining:"sensor.ecco_solar_forecast_remaining",blend_tomorrow:"sensor.ecco_solar_forecast_tomorrow",solcast_today:"sensor.solcast_pv_forecast_forecast_today",solcast_tomorrow:"sensor.solcast_pv_forecast_forecast_tomorrow",solcast_remaining:"sensor.solcast_pv_forecast_forecast_remaining_today",solcast_last_polled:"sensor.solcast_pv_forecast_api_last_polled",forecast_solar_today:"sensor.energy_production_today",forecast_solar_remaining:"sensor.energy_production_today_remaining",forecast_solar_tomorrow:"sensor.energy_production_tomorrow",forecast_solar_current_hour:"sensor.energy_current_hour",forecast_solar_next_hour:"sensor.energy_next_hour",pv_power:"sensor.ecco_pv_power",pv_today:"sensor.ecco_clock_dongle_ecco_day_pv_energy",pv_energy_statistic:"sensor.ecco_clock_dongle_ecco_total_pv_energy",blend_mae:"sensor.ecco_blend_mae",solcast_mae:"sensor.ecco_solcast_mae",forecast_solar_mae:"sensor.ecco_forecast_solar_mae",blend_error:"sensor.ecco_blend_error",solcast_error:"sensor.ecco_solcast_error",forecast_solar_error:"sensor.ecco_forecast_solar_error",best_source:"sensor.ecco_forecast_best_source",learning_days:"sensor.ecco_forecast_learning_days"},Ce={weather_hours:3,solcast_hours:24,forecast_solar_hours:6},Ne=["full","solar_strip","daily_compact"],xo={full:"Weather & Solar",solar_strip:"Solar forecast",daily_compact:"Next days"},S=36e5,B=6e4,wo=/^[a-z_]+\.[a-z0-9_]+$/,He=new Set(["","unknown","unavailable","none","null","nan"]);function De(e){if(e===null||typeof e!="object"||Array.isArray(e))throw new Error("ecco-weather-solar-card: the configuration must be a mapping");let t=e,o={...ze},c=t.entities;if(c!==void 0){if(c===null||typeof c!="object"||Array.isArray(c))throw new Error("ecco-weather-solar-card: `entities` must be a mapping");for(let[u,g]of Object.entries(c)){if(!(u in ze))throw new Error(`ecco-weather-solar-card: unknown entities key \`${u}\``);if(typeof g!="string"||!wo.test(g))throw new Error(`ecco-weather-solar-card: entities.${u} must be an entity id`);o[u]=g}}if(!o.weather.startsWith("weather."))throw new Error("ecco-weather-solar-card: entities.weather must be a weather entity");let r={...Ce};if(t.stale!==void 0){if(t.stale===null||typeof t.stale!="object"||Array.isArray(t.stale))throw new Error("ecco-weather-solar-card: `stale` must be a mapping");for(let[u,g]of Object.entries(t.stale)){if(!(u in Ce))throw new Error(`ecco-weather-solar-card: unknown stale key \`${u}\``);if(typeof g!="number"||!Number.isFinite(g)||g<=0||g>168)throw new Error(`ecco-weather-solar-card: stale.${u} must be 0-168 hours`);r[u]=g}}let a=(u,g,h,v)=>{let w=t[u];if(w===void 0)return g;if(typeof w!="number"||!Number.isInteger(w)||w<h||w>v)throw new Error(`ecco-weather-solar-card: ${u} must be an integer ${h}-${v}`);return w},n=(u,g)=>{let h=t[u];if(h===void 0)return g;if(typeof h!="boolean")throw new Error(`ecco-weather-solar-card: ${u} must be true or false`);return h},i=t.layout===void 0?"full":Ne.includes(t.layout)?t.layout:null;if(i===null)throw new Error(`ecco-weather-solar-card: layout must be one of ${Ne.join(", ")}`);let l=t.title===void 0?xo[i]:String(t.title).slice(0,80),p=new Set(["type","title","layout","entities","hourly_hours","daily_days","show_accuracy","show_insights","stale","grid_options","view_layout","visibility","theme","surface","perf","motion"]),f=(u,g,h)=>{let v=t[u];if(v===void 0)return h;if(typeof v!="string"||!g.includes(v))throw new Error(`ecco-weather-solar-card: ${u} must be ${g.join(", ")}`);return v};for(let u of Object.keys(t))if(!p.has(u))throw new Error(`ecco-weather-solar-card: unknown option \`${u}\``);return{title:l,layout:i,entities:o,hourly_hours:a("hourly_hours",12,1,48),daily_days:a("daily_days",5,1,7),show_accuracy:n("show_accuracy",!0),show_insights:n("show_insights",!0),stale:r,theme:f("theme",["auto","light","dark"],"auto"),surface:f("surface",["flat","dock","scene"],"flat"),perf:f("perf",["auto","low","full"],"auto"),motion:f("motion",["auto","off"],"auto")}}function _(e){if(typeof e=="number")return Number.isFinite(e)?e:null;if(typeof e!="string")return null;let t=e.trim();if(He.has(t.toLowerCase())||!/^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$/.test(t))return null;let o=Number(t);return Number.isFinite(o)?o:null}function C(e,t){let o=e[t];return o&&typeof o=="object"&&typeof o.state=="string"?o:void 0}function I(e,t){let o=C(e,t);return o?_(o.state):null}function U(e){return!!e&&!He.has(e.state.trim().toLowerCase())}function F(e){if(typeof e=="number")return Number.isFinite(e)&&e>0?e:null;if(typeof e!="string"||!/^\d{4}-\d{2}-\d{2}T/.test(e))return null;let t=Date.parse(e);return Number.isFinite(t)?t:null}function ee(e,t=1){return e===null?"--":e.toFixed(t)}function W(e){return e===null?"--":`${e.toFixed(1)} kWh`}var Me=new Map;function _o(e){if(typeof e!="string"||!e)return!1;try{return new Intl.DateTimeFormat("en-GB",{timeZone:e}),!0}catch{return!1}}function oe(e){return e&&_o(e.time_zone)?e.time_zone:"UTC"}function O(e,t){let o=Me.get(t);o||(o=new Intl.DateTimeFormat("en-GB",{timeZone:t,hourCycle:"h23",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short"}),Me.set(t,o));let c={};for(let r of o.formatToParts(new Date(e)))c[r.type]=r.value;return{year:Number(c.year),month:Number(c.month),day:Number(c.day),hour:Number(c.hour)%24,minute:Number(c.minute),weekday:c.weekday??""}}var T=e=>String(e).padStart(2,"0");function E(e,t){let o=O(e,t);return`${o.year}-${T(o.month)}-${T(o.day)}`}function ne(e,t){let o=O(e,t);return`${o.year}-${T(o.month)}-${T(o.day)}T${T(o.hour)}`}function R(e,t){if(e===null)return"--";let o=O(e,t);return`${T(o.hour)}:${T(o.minute)}`}function he(e,t){return O(e,t).weekday}var Te=new Map;function yo(e,t){let o=Te.get(t);return o||(o=new Intl.DateTimeFormat("en-GB",{timeZone:t,timeZoneName:"short"}),Te.set(t,o)),o.formatToParts(new Date(e)).find(c=>c.type==="timeZoneName")?.value??t}var ko=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"],$o=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];function me(e){let t=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e);if(!t)return e;let o=new Date(Date.UTC(Number(t[1]),Number(t[2])-1,Number(t[3]))).getUTCDay();return`${ko[o]??""} ${Number(t[3])} ${$o[Number(t[2])-1]??""}`}function Re(e,t){let o=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e);if(!o)return[];let c=Date.UTC(Number(o[1]),Number(o[2])-1,Number(o[3])),r=[];for(let a=-15;a<=39;a++){let n=c+a*S;E(n,t)===e&&O(n,t).minute===0&&r.push(n)}return r}function Pe(e,t){let o=Re(e,t),c=o.find(r=>O(r,t).hour===12)??o[12]??Date.UTC(2e3,0,1);return E(c+24*S,t)}function te(e){if(e===null||e<0)return"--";let t=Math.round(e/B),o=Math.floor(t/60),c=t%60;return o>0?`${o} h ${T(c)} min`:`${c} min`}function je(e){if(e===null)return"update time unknown";if(e<0)return"just now";let t=Math.floor(e/B);if(t<1)return"just now";if(t<60)return`${t} min ago`;let o=Math.floor(t/60);return o<48?`${o} h ago`:`${Math.floor(o/24)} days ago`}function ae(e,t,o,c,r){if(t===null)return{label:e,status:"unknown",ageMs:null,detail:r};let a=o-t,n=a>c*S?"stale":"fresh";return{label:e,status:n,ageMs:a,detail:r}}function Ie(e,t){let o=null;for(let c of t){let r=C(e,c);if(!r||!U(r))continue;let a=F(r.last_updated)??F(r.last_changed);a!==null&&(o===null||a>o)&&(o=a)}return o}function be(e,t,o,c){let r=C(e,t.solcast_last_polled),a=r&&U(r)?F(r.state):null;return a!==null?ae("Solcast",a,o,c.solcast_hours,"last API poll"):ae("Solcast",Ie(e,[t.solcast_today,t.solcast_tomorrow,t.solcast_remaining]),o,c.solcast_hours,"newest sensor update")}function ve(e,t,o,c){return ae("Forecast.Solar",Ie(e,[t.forecast_solar_today,t.forecast_solar_remaining,t.forecast_solar_tomorrow]),o,c.forecast_solar_hours,"newest sensor update")}function xe(e,t,o,c,r){let a=C(e,t.weather),n=a&&U(a)?F(a.last_updated)??F(a.last_changed):null,i=ae("Met.no weather",n,c,r.weather_hours,"current conditions"),l=o&&o.length?F(o[0].datetime):null;return l!==null&&c-l>r.weather_hours*S?{...i,status:"stale",detail:"hourly forecast starts in the past"}:i}function q(e,t,o,c){let r=C(e,t),a=r?_(r.state):null,n=r&&r.attributes||{},i=u=>Object.prototype.hasOwnProperty.call(n,u),l=i("solcast_kwh")?_(n.solcast_kwh):I(e,o),p=i("forecast_solar_kwh")?_(n.forecast_solar_kwh):I(e,c);return{blend:a,solcast:l,forecastSolar:p,basis:a===null?"none":l!==null&&p!==null?"both":l!==null?"solcast":p!==null?"forecast_solar":"none"}}function ie(e,t){let o=new Map,c=e&&e.attributes||{},r=Array.isArray(c.detailedHourly)?c.detailedHourly:null,a=Array.isArray(c.detailedForecast)?c.detailedForecast:null,n=r??a;if(!n)return o;let i=r?1:.5;for(let l of n){if(!l||typeof l!="object")continue;let p=l,f=F(p.period_start),u=_(p.pv_estimate);if(f===null||u===null||u<0)continue;let g=ne(f,t),h=_(p.pv_estimate10),v=_(p.pv_estimate90),w=o.get(g),m=f-O(f,t).minute*B;w?(w.estimate+=u*i,w.p10=w.p10!==null&&h!==null?w.p10+h*i:null,w.p90=w.p90!==null&&v!==null?w.p90+v*i:null):o.set(g,{start:m,estimate:u*i,p10:h===null?null:h*i,p90:v===null?null:v*i})}return o}function we(e,t){let o=new Map;if(!e)return o;for(let c of e){if(!c||typeof c!="object")continue;let r=typeof c.start=="number"?c.start:F(c.start),a=_(c.change);if(r===null||a===null||a<0)continue;let n=ne(r,t);o.set(n,(o.get(n)??0)+a)}return o}function Ue(e,t){let o=new Map;for(let c of e??[]){let r=F(c&&c.datetime);if(r===null)continue;let a=ne(r,t);o.has(a)||o.set(a,c)}return o}function se(e,t,o,c,r){return Re(e,t).map(a=>{let n=ne(a,t),i=o.get(n),l=r.get(n);return{key:n,start:a,hour:O(a,t).hour,solcast:i?i.estimate:null,p10:i?i.p10:null,p90:i?i.p90:null,actual:c.has(n)?c.get(n):null,cloud:l?_(l.cloud_coverage):null,rain:l?_(l.precipitation):null,rainProbability:l?_(l.precipitation_probability):null}})}function So(e,t){let o=!1,c=0;for(let r of e)r.solcast!==null&&(o=!0,t>=r.start+S?c+=r.solcast:t>r.start&&(c+=r.solcast*((t-r.start)/S)));return o?c:null}function Fo(e){let t=!1,o=0;for(let c of e)c.actual!==null&&(t=!0,o+=c.actual);return t?o:null}function zo(e){let t=null;for(let o of e)o.solcast!==null&&o.solcast>0&&(!t||o.solcast>t.solcast)&&(t=o);return t}function Co(e,t,o){let c=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e);if(!c||!Number.isFinite(t)||!Number.isFinite(o))return null;let r=Number(c[1]),a=Number(c[2]),n=Number(c[3]),i=Math.PI/180,f=((357.5291+.98560028*((Date.UTC(r,a-1,n)-Date.UTC(2e3,0,1))/864e5+.5-o/360))%360+360)%360,u=f*i,g=1.9148*Math.sin(u)+.02*Math.sin(2*u)+3e-4*Math.sin(3*u),h=((f+g+180+102.9372)%360+360)%360*i,v=.0053*Math.sin(u)-.0069*Math.sin(2*h),w=Math.asin(Math.sin(h)*Math.sin(23.44*i)),m=(Math.sin(-.833*i)-Math.sin(t*i)*Math.sin(w))/(Math.cos(t*i)*Math.cos(w));if(m>1||m<-1)return null;let x=Math.acos(m)/i/360,y=Date.UTC(r,a-1,n,12)-(o/360-v)*864e5;return{rise:y-x*864e5,set:y+x*864e5}}function _e(e,t,o,c,r){let a=C(e,t),n=a&&U(a)&&a.attributes||{},i=F(n.next_rising),l=F(n.next_setting),p=E(c,r),f=o?o.latitude:void 0,u=o?o.longitude:void 0,g=typeof f=="number"&&typeof u=="number"?Co(p,f,u):null,h=null,v=null,w="none",m="none";i!==null&&E(i,r)===p?(h=i,w="home_assistant"):g&&(h=g.rise,w="calculated"),l!==null&&E(l,r)===p?(v=l,m="home_assistant"):g&&(v=g.set,m="calculated");let x=a&&U(a)?a.state==="above_horizon"?!0:a.state==="below_horizon"?!1:null:null,y="unknown";h!==null&&v!==null&&(y=c<h?"before_sunrise":c<v?"day":"after_sunset");let A=h!==null&&v!==null&&v>h?v-h:null,N=y==="day"&&v!==null?v-c:y==="after_sunset"?0:y==="before_sunrise"?A:null;return{available:h!==null||v!==null,aboveHorizon:x,sunrise:h,sunset:v,sunriseSource:w,sunsetSource:m,daylightMs:A,remainingMs:N,nextSunrise:i??(y==="before_sunrise"?h:null),phase:y}}var Ee={"clear-night":{label:"Clear night",icon:"mdi:weather-night"},cloudy:{label:"Cloudy",icon:"mdi:weather-cloudy"},exceptional:{label:"Exceptional",icon:"mdi:alert-circle-outline"},fog:{label:"Fog",icon:"mdi:weather-fog"},hail:{label:"Hail",icon:"mdi:weather-hail"},lightning:{label:"Lightning",icon:"mdi:weather-lightning"},"lightning-rainy":{label:"Thunderstorm",icon:"mdi:weather-lightning-rainy"},partlycloudy:{label:"Partly cloudy",icon:"mdi:weather-partly-cloudy"},pouring:{label:"Heavy rain",icon:"mdi:weather-pouring"},rainy:{label:"Rain",icon:"mdi:weather-rainy"},snowy:{label:"Snow",icon:"mdi:weather-snowy"},"snowy-rainy":{label:"Sleet",icon:"mdi:weather-snowy-rainy"},sunny:{label:"Sunny",icon:"mdi:weather-sunny"},windy:{label:"Windy",icon:"mdi:weather-windy"},"windy-variant":{label:"Windy and cloudy",icon:"mdi:weather-windy-variant"}};function ce(e){return typeof e=="string"&&Ee[e]?Ee[e]:{label:"Unknown",icon:"mdi:help-circle-outline"}}var Ae=["N","NNE","NE","ENE","E","ESE","SE","SSE","S","SSW","SW","WSW","W","WNW","NW","NNW"];function le(e){if(typeof e=="string"&&Ae.includes(e.toUpperCase()))return e.toUpperCase();let t=_(e);return t===null?"--":Ae[Math.round((t%360+360)%360/22.5)%16]}function ye(e,t,o){return(e??[]).filter(c=>{let r=F(c&&c.datetime);return r!==null&&r+S>t}).slice(0,o)}function de(e,t,o,c){let r=E(t,c);return(e??[]).filter(a=>{let n=F(a&&a.datetime);return n!==null&&E(n,c)>=r}).slice(0,o)}var No=15*B;function Le(e){let t=e[0],o=e[e.length-1];if(t===void 0||o===void 0)return null;let c=Number(o.slice(0,2))*60+Number(o.slice(3,5))+14;return`${t} to ${T(Math.floor(c/60))}:${T(c%60)}`}function We(e,t,o,c){let r=/^(\d{4})-(\d{2})-(\d{2})$/.exec(t),a=r?Date.UTC(Number(r[1]),Number(r[2])-1,Number(r[3])):NaN,n=new Map,i=0,l=0,p=0;for(let m=a-15*S;m<=a+39*S;m+=No){let x=O(m,o);if(`${x.year}-${T(x.month)}-${T(x.day)}`!==t)continue;i++;let y=`${T(x.hour)}:${T(x.minute)}`;n.set(y,(n.get(y)??0)+1),m%S===0&&(l++,m+S>c&&p++)}let f=[...n].filter(([,m])=>m>1).map(([m])=>m).sort(),u=[];if(i>0&&i<96)for(let m=0;m<96;m++){let x=`${T(Math.floor(m/4))}:${T(m%4*15)}`;n.has(x)||u.push(x)}let g=[],h=new Set;for(let m of e??[]){let x=F(m&&m.datetime);x===null||x+S<=c||h.has(x)||E(x,o)!==t||(h.add(x),g.push({t:x,f:m}))}g.sort((m,x)=>m.t-x.t);let v=g.map(m=>R(m.t,o)),w=new Map;for(let m of v)w.set(m,(w.get(m)??0)+1);return{entries:g.map(m=>m.f),labels:g.map((m,x)=>{let y=v[x];return(n.get(y)??0)>1||(w.get(y)??0)>1?`${y} ${yo(m.t,o)}`:y}),dayLength:i/4,hourSteps:l,hoursAhead:p,repeated:Le(f),skipped:Le(u)}}function J(e){return e.some(t=>_(t.precipitation_probability)!==null)}function Mo(e){let t=e.filter(r=>r.solcast!==null&&r.solcast>0),o=t.map(r=>r.cloud).filter(r=>r!==null),c=t.map(r=>r.rain).filter(r=>r!==null);return{cloud:o.length?o.reduce((r,a)=>r+a,0)/o.length:null,rain:c.length?c.reduce((r,a)=>r+a,0):null,hours:o.length}}function Oe(e,t){let o=(i,l,p)=>{let f=C(e,p);return{source:i,mae:I(e,l),error:f?_(f.state):null,errorPct:f?_((f.attributes||{}).error_percent):null}},c=[o("Blend",t.blend_mae,t.blend_error),o("Solcast",t.solcast_mae,t.solcast_error),o("Forecast.Solar",t.forecast_solar_mae,t.forecast_solar_error)],r=C(e,t.best_source),a=C(e,t.blend_error),n=a&&a.attributes?a.attributes.scored_date:void 0;return{rows:c,bestSource:r&&U(r)?r.state:null,learningDays:I(e,t.learning_days),scoredDate:typeof n=="string"&&/^\d{4}-\d{2}-\d{2}$/.test(n)?n:null,available:c.some(i=>i.mae!==null||i.error!==null)}}function Ve(e){let t=[],o=(l,p)=>{if(p.solcast===null||p.forecastSolar===null)return;let f=(p.solcast+p.forecastSolar)/2,u=Math.abs(p.solcast-p.forecastSolar);if(f>=1&&u/f>=.3){let g=p.solcast>p.forecastSolar?"Solcast":"Forecast.Solar";t.push(`${l}: the two forecasts disagree by ${u.toFixed(1)} kWh (${g} is higher); the ECCO blend sits halfway at ${W(p.blend)}.`)}};for(let[l,p]of[["Today",e.today],["Tomorrow",e.tomorrow]])(p.basis==="solcast"||p.basis==="forecast_solar")&&t.push(`${l}: the ECCO blend is using ${p.basis==="solcast"?"Solcast":"Forecast.Solar"} only (the other source is unavailable).`);o("Today",e.today),o("Tomorrow",e.tomorrow);let c=So(e.todayPoints,e.now),r=e.pvToday??Fo(e.todayPoints);if(c!==null&&r!==null&&c>=.5){let l=Math.round(r/c*100);t.push(`So far today: ${r.toFixed(1)} kWh generated against ${c.toFixed(1)} kWh in Solcast's profile to this time (${l}%).`)}let a=zo(e.tomorrowPoints);a&&t.push(`Tomorrow's Solcast peak is ${a.solcast.toFixed(1)} kWh in the ${R(a.start,e.tz)} hour.`);let n=Mo(e.tomorrowPoints);n.cloud!==null&&n.hours>=3&&t.push(`Tomorrow's daylight hours average ${Math.round(n.cloud)}% cloud cover${n.rain!==null?` with ${n.rain.toFixed(1)} mm of rain`:""} (Met.no, ${n.hours} h covered).`);let i=e.accuracy;if(i.bestSource&&i.learningDays!==null&&i.learningDays>=7){let l=i.rows.find(f=>f.source===i.bestSource),p=i.rows.find(f=>f.source==="Blend");l&&l.mae!==null&&t.push(`Over ${Math.round(i.learningDays)} scored days ${i.bestSource} has been most accurate (mean error ${l.mae.toFixed(1)} kWh${p&&p.mae!==null&&i.bestSource!=="Blend"?`; blend ${p.mae.toFixed(1)} kWh`:""}).`)}return t}var To="weather/subscribe_forecast",Eo="recorder/statistics_during_period";function Ke(e){return e!==null&&typeof e=="object"&&typeof e.subscribeMessage=="function"&&typeof e.sendMessagePromise=="function"}var Be=new WeakMap;function qe(e){if(!Ke(e))return null;let t=Be.get(e);return t||(t=Ao(e),Be.set(e,t)),t}function Ao(e){if(!Ke(e))return null;let t=e;return{async subscribeForecast(o,c,r){let a=await t.subscribeMessage(n=>{let i=n!==null&&typeof n=="object"?n.forecast:void 0;r(Array.isArray(i)?i.filter(l=>l!==null&&typeof l=="object"):[])},{type:To,entity_id:o,forecast_type:c});return()=>{try{let n=a();n&&typeof n.catch=="function"&&n.catch(()=>{})}catch{}}},async hourlyStatistics(o,c,r){let a=await t.sendMessagePromise({type:Eo,start_time:new Date(c).toISOString(),end_time:new Date(r).toISOString(),statistic_ids:[o],period:"hour",types:["change"],units:{energy:"kWh"}}),n=a!==null&&typeof a=="object"?a[o]:void 0;return Array.isArray(n)?n:[]}}}function s(e){return String(e).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}var Y=(e,t="")=>`<ha-icon class="${s(t)}" icon="${s(e)}"></ha-icon>`,D=e=>`<span class="na">${s(e)}</span>`,P=(e,t)=>typeof e=="string"&&e.length<=12?e:t;function Ze(e,t,o="full"){return o==="solar_strip"?`<style>${t}</style><div class="ecco-scope"><div class="ecco-card wsc"><div class="wrap strip"><div class="srow">`+(e?`<div class="stitle">${s(e)}</div>`:"")+'<div class="stotals" data-region="totals"></div><div class="scurve" data-region="curve"></div><div class="fresh sfresh" data-region="fresh"></div></div></div></div></div>':o==="daily_compact"?`<style>${t}</style><div class="ecco-scope"><div class="ecco-card wsc"><div class="wrap compact"><div class="head">${e?`<div class="title">${s(e)}</div>`:""}<div class="fresh" data-region="fresh"></div></div><section class="days" data-region="daily"></section></div></div></div>`:`<style>${t}</style><div class="ecco-scope"><div class="ecco-card wsc"><div class="wrap"><div class="head"><div class="title">${s(e)}</div><div class="fresh" data-region="fresh"></div></div><div class="grid top"><section class="panel" data-region="now"></section><section class="panel" data-region="sun"></section></div><section class="panel" data-region="solar"></section><section class="panel" data-region="chart"></section><section class="panel" data-region="hourly"></section><section class="panel" data-region="daily"></section><section class="panel" data-region="accuracy"></section><section class="panel" data-region="insights"></section><div class="foot">Read-only: this card displays forecasts and sends no command to Home Assistant or the inverter.</div></div></div></div>`}function pe(e){return e.map(t=>{let o=t.status==="fresh"?"ok":t.status==="stale"?"warn":"unk",c=t.status==="unknown"?`${t.label}: update time unknown`:`${t.label}: ${je(t.ageMs)}${t.status==="stale"?" (stale)":""}`;return`<span class="chip ${o}" title="${s(t.detail)}">${s(c)}</span>`}).join("")}function Xe(e){if(!e.found)return`<h3>Now</h3>${D(`Weather entity ${e.entityId} not found or unavailable.`)}`;let t=ce(e.condition),o=e.temperature===null?"--":`${e.temperature.toFixed(1)} ${s(e.temperatureUnit)}`,c=[["Humidity",e.humidity===null?"--":`${Math.round(e.humidity)} %`],["Wind",e.windSpeed===null?"--":`${e.windSpeed.toFixed(0)} ${s(e.windUnit)} ${s(le(e.windBearing))}`],["Cloud cover",e.cloud===null?"--":`${Math.round(e.cloud)} %`],["Rain this hour",e.rainThisHour===null?"--":`${e.rainThisHour.toFixed(1)} ${s(e.rainUnit)}`],["Pressure",e.pressure===null?"--":`${e.pressure.toFixed(0)} ${s(e.pressureUnit)}`],["UV index",e.uv===null?"--":e.uv.toFixed(1)]];return`<h3>Now</h3><div class="now">${Y(t.icon,"big")}<div><div class="temp">${o}</div><div class="cond">${s(t.label)}</div></div></div><dl class="kv">${c.map(([r,a])=>`<dt>${s(r)}</dt><dd>${a}</dd>`).join("")}</dl>`}function Ge(e,t,o){if(!e.available)return`<h3>Sun</h3>${D("Sun times unavailable (no Sun integration data and no location).")}`;let c=i=>i==="calculated"?' <span class="calc" title="Already passed today: calculated from the Home Assistant location (the Sun integration exposes only the next event).">calc</span>':"",r;e.phase==="day"?r=te(e.remainingMs):e.phase==="after_sunset"?r=`0 min (sun has set${e.nextSunrise!==null?`; rises ${s(R(e.nextSunrise,o))}`:""})`:e.phase==="before_sunrise"?r=`${te(e.remainingMs)} (sun rises in ${te(e.sunrise!==null?e.sunrise-t:null)})`:r="--";let a=[["Sunrise",`${s(R(e.sunrise,o))}${c(e.sunriseSource)}`],["Sunset",`${s(R(e.sunset,o))}${c(e.sunsetSource)}`],["Daylight",s(te(e.daylightMs))],["Daylight left",r]],n=e.aboveHorizon===null?"":`<div class="sub">${e.aboveHorizon?"Sun above the horizon":"Sun below the horizon"}</div>`;return`<h3>Sun</h3>${Y(e.aboveHorizon?"mdi:white-balance-sunny":"mdi:weather-sunset","mid")}${n}<dl class="kv">${a.map(([i,l])=>`<dt>${s(i)}</dt><dd>${l}</dd>`).join("")}</dl>`}var Je=e=>e.basis==="both"?"50/50 blend":e.basis==="solcast"?"Solcast only":e.basis==="forecast_solar"?"Forecast.Solar only":"unavailable";function Qe(e){let t=(o,c)=>{let r=Je(c);return`<div class="tot"><div class="lbl">${s(o)}</div><div class="big blend">${s(W(c.blend))}</div><div class="basis ${c.basis==="both"?"":"warn"}">${s(r)}</div><div class="src"><span class="sc">Solcast ${s(W(c.solcast))}</span><span class="fs">Forecast.Solar ${s(W(c.forecastSolar))}</span></div></div>`};return`<h3>Solar forecast <span class="sub">ECCO blend</span></h3><div class="grid three">${t("Today",e.today)}${t("Remaining today",e.remaining)}${t("Tomorrow",e.tomorrow)}</div><div class="sub">Generated today ${s(W(e.pvToday))} - PV now ${e.pvNow===null?"--":`${s(Math.round(e.pvNow))} W`}</div>`}function eo(e){let t=(o,c,r)=>`<div class="stot"><div class="lbl">${s(o)}</div><div class="big blend">${s(W(c.blend))}</div><div class="srcl"><span class="sc">Solcast ${s(ee(c.solcast))}</span> · <span class="fs">Forecast.Solar ${s(ee(c.forecastSolar))}</span> · <span class="basis ${c.basis==="both"?"":"warn"}">${s(Je(c))}</span></div>${r}</div>`;return t("Today",e.today,"")+t("Remaining today",e.remaining,`<div class="gen">generated so far ${s(W(e.pvToday))}</div>`)+t("Tomorrow",e.tomorrow,"")}function oo(e){if(e.solcastNote)return D(e.solcastNote);let t=e.points,o=b=>b.solcast!==null&&b.solcast>0||b.actual!==null&&b.actual>0,c=t.findIndex(o);if(c<0)return D("No hourly solar data for this day yet.");let r=t.length-1;for(;r>c&&!o(t[r]);)r--;let a=t.slice(Math.max(0,c-1),Math.min(t.length-1,r+1)+1),n=0;for(let b of a)n=Math.max(n,b.solcast??0,b.actual??0);let i=to(n*1.05).max,l=220,p=48,f=3,u=5,g=p-f-u,h=l/a.length,v=a[0].start,w=a.length*S,m=b=>(b-v)/S*h,x=b=>f+g-Math.min(b,i)/i*g,y=[],A=a.filter(b=>b.solcast!==null);if(A.length){let b=A.map(z=>`${(m(z.start)+h/2).toFixed(1)},${x(z.solcast).toFixed(1)}`),k=(f+g).toFixed(1);y.push(`<polygon class="sc-a" points="${(m(A[0].start)+h/2).toFixed(1)},${k} ${b.join(" ")} ${(m(A[A.length-1].start)+h/2).toFixed(1)},${k}"/>`)}for(let b of a){if(b.actual===null)continue;let k=h*.56,z=m(b.start)+h/2;y.push(`<rect class="act" x="${(z-k/2).toFixed(1)}" y="${x(b.actual).toFixed(1)}" width="${k.toFixed(1)}" height="${(f+g-x(b.actual)).toFixed(1)}"><title>${s(R(b.start,e.tz))} actual ${s(b.actual.toFixed(2))} kWh</title></rect>`)}A.length&&y.push(`<polyline class="sc-l" points="${A.map(b=>`${(m(b.start)+h/2).toFixed(1)},${x(b.solcast).toFixed(1)}`).join(" ")}"/>`);for(let[b,k]of[[e.sunrise,"sunrise"],[e.sunset,"sunset"]])b===null||b<v||b>v+w||y.push(`<line class="sun-t" x1="${m(b).toFixed(1)}" x2="${m(b).toFixed(1)}" y1="${p-u}" y2="${p}"><title>${s(k)} ${s(R(b,e.tz))}</title></line>`);let N="";if(e.now>=v&&e.now<v+w){let b=m(e.now);y.push(`<line class="nowl" x1="${b.toFixed(1)}" x2="${b.toFixed(1)}" y1="${f}" y2="${f+g}"><title>now</title></line>`);let k=b/l*100;N=`<span class="nowlbl${k>70?" l":""}" style="left:${k.toFixed(1)}%">now ${s(R(e.now,e.tz))}</span>`}let M=`Hourly solar today: Solcast estimate${a.some(b=>b.actual!==null)?" and actual generation":""}`;return`<div class="spark-box"${e.actualNote?` title="${s(e.actualNote)}"`:""}><svg class="spark" viewBox="0 0 ${l} ${p}" role="img" aria-label="${s(M)}" preserveAspectRatio="none">${y.join("")}</svg>${N}</div>`}function to(e){let t=Math.max(e,.4)/4,o=10**Math.floor(Math.log10(t)),c=10*o;for(let r of[1,2,2.5,5])if(r*o>=t){c=r*o;break}return{step:c,max:c*Math.max(1,Math.ceil(Math.max(e,.4)/c-1e-9))}}var Lo=e=>String(Math.round(e*100)/100);function co(e){let o=`<h3>Hourly solar <span class="sub">kWh per hour</span></h3>${'<div class="tabs" role="tablist">'+["today","tomorrow"].map(d=>`<button type="button" role="tab" data-action="chart-day" data-day="${d}" aria-selected="${e.day===d}" class="${e.day===d?"on":""}">${d==="today"?"Today":"Tomorrow"}</button>`).join("")+"</div>"}`,c=e.points,r=d=>d.solcast!==null&&d.solcast>0||d.actual!==null&&d.actual>0,a=c.findIndex(r);if(a<0)return`${o}<div>${D(e.solcastNote??"No hourly solar data for this day yet.")}</div>${e.actualNote?`<div class="note">${s(e.actualNote)}</div>`:""}`;let n=c.length-1;for(;n>a&&!r(c[n]);)n--;let i=Math.max(0,a-1),l=Math.min(c.length-1,n+1),p=c.slice(i,l+1),f=0;for(let d of p)f=Math.max(f,d.solcast??0,d.p90??0,d.actual??0);let u=to(f*1.05),g=u.max,h=720,v=250,w=42,m=10,x=12,y=58,A=h-w-m,N=v-x-y,M=A/p.length,b=d=>w+d*M,k=d=>x+N-Math.min(d,g)/g*N,z=[];for(let d=0;d*u.step<=g+1e-9;d++){let $=d*u.step;z.push(`<line class="grid-l" x1="${w}" x2="${h-m}" y1="${k($).toFixed(1)}" y2="${k($).toFixed(1)}"/><text class="ax" x="${w-6}" y="${(k($)+4).toFixed(1)}" text-anchor="end">${s(Lo($))}</text>`)}let X=p.map((d,$)=>({i:$,p:d})).filter(d=>d.p.p10!==null&&d.p.p90!==null);if(X.length>=2){let d=X.map(L=>`${(b(L.i)+M/2).toFixed(1)},${k(L.p.p90).toFixed(1)}`),$=X.slice().reverse().map(L=>`${(b(L.i)+M/2).toFixed(1)},${k(L.p.p10).toFixed(1)}`);z.push(`<polygon class="band" points="${d.concat($).join(" ")}"><title>Solcast P10-P90 range</title></polygon>`)}p.forEach((d,$)=>{let L=b($)+M/2,j=`${R(d.start,e.tz)}`;if(d.actual!==null){let H=M*.56;z.push(`<rect class="act" x="${(L-H/2).toFixed(1)}" y="${k(d.actual).toFixed(1)}" width="${H.toFixed(1)}" height="${(x+N-k(d.actual)).toFixed(1)}" rx="2"><title>${s(j)} actual ${s(d.actual.toFixed(2))} kWh</title></rect>`)}if(d.cloud!==null){let H=Math.max(.06,Math.min(1,d.cloud/100)).toFixed(2);z.push(`<rect class="cloud" x="${(b($)+1).toFixed(1)}" y="${x+N+22}" width="${(M-2).toFixed(1)}" height="9" style="opacity:${H}"><title>${s(j)} cloud ${s(Math.round(d.cloud))}%</title></rect>`)}if(d.rain!==null&&d.rain>0){let H=Math.min(12,3+d.rain*4);z.push(`<rect class="rain" x="${(L-3).toFixed(1)}" y="${(x+N+46-H).toFixed(1)}" width="6" height="${H.toFixed(1)}" rx="1"><title>${s(j)} rain ${s(d.rain.toFixed(1))} mm${d.rainProbability!==null?` (${s(Math.round(d.rainProbability))}%)`:""}</title></rect>`)}$%(p.length>16?3:2)===0&&z.push(`<text class="ax" x="${L.toFixed(1)}" y="${x+N+16}" text-anchor="middle">${s(j.slice(0,2))}</text>`)});let G=p.map((d,$)=>({i:$,p:d})).filter(d=>d.p.solcast!==null);if(G.length){z.push(`<polyline class="sc-l" points="${G.map(d=>`${(b(d.i)+M/2).toFixed(1)},${k(d.p.solcast).toFixed(1)}`).join(" ")}"/>`);for(let d of G)z.push(`<circle class="sc-d" cx="${(b(d.i)+M/2).toFixed(1)}" cy="${k(d.p.solcast).toFixed(1)}" r="2.6"><title>${s(R(d.p.start,e.tz))} Solcast ${s(d.p.solcast.toFixed(2))} kWh${d.p.p10!==null&&d.p.p90!==null?` (P10 ${s(d.p.p10.toFixed(2))} - P90 ${s(d.p.p90.toFixed(2))})`:""}</title></circle>`)}if(e.day==="today"){let d=p.findIndex($=>e.now>=$.start&&e.now<$.start+S);if(d>=0){let $=b(d)+(e.now-p[d].start)/S*M;z.push(`<line class="nowl" x1="${$.toFixed(1)}" x2="${$.toFixed(1)}" y1="${x}" y2="${x+N}"><title>now</title></line>`);let L=[[d,e.fsCurrentHour,"this hour"],[d+1,e.fsNextHour,"next hour"]];for(let[j,H,Q]of L){if(H===null||j>=p.length)continue;let V=b(j)+M/2,K=k(H);z.push(`<path class="fs-m" d="M${V.toFixed(1)} ${(K-5).toFixed(1)} L${(V+5).toFixed(1)} ${K.toFixed(1)} L${V.toFixed(1)} ${(K+5).toFixed(1)} L${(V-5).toFixed(1)} ${K.toFixed(1)} Z"><title>Forecast.Solar ${s(Q)} ${s(H.toFixed(2))} kWh</title></path>`)}}}z.push(`<text class="ax axl" x="${w}" y="${x+N+30}" text-anchor="end">cloud</text><text class="ax axl" x="${w}" y="${x+N+45}" text-anchor="end">rain</text>`);let re=`Hourly solar for ${e.day}: Solcast estimate${p.some(d=>d.actual!==null)?" and actual generation":""}`,fe=`<div class="legend"><span class="lg act">Actual PV</span><span class="lg sc">Solcast</span><span class="lg band">Solcast P10-P90</span>${e.day==="today"?'<span class="lg fs">Forecast.Solar this / next hour</span>':""}<span class="lg cloud">Cloud cover</span><span class="lg rain">Rain</span></div>`,ge=[e.solcastNote,e.actualNote,"Hourly profile: Solcast. Forecast.Solar and the ECCO blend are daily totals in Home Assistant (no hourly series)."].filter(d=>!!d).map(d=>`<div class="note">${s(d)}</div>`).join("");return`${o}<svg class="chart" viewBox="0 0 ${h} ${v}" role="img" aria-label="${s(re)}" preserveAspectRatio="xMidYMid meet">${z.join("")}</svg>${fe}${ge}`}function ke(e,t){return e.error?D(`${t} unavailable: ${e.error}`):e.loading?D(`Loading ${t.toLowerCase()}...`):e.entries.length?null:D(`${t} unavailable.`)}var ro='<div class="note">Rain shows forecast amount; this weather source provides no rain probability.</div>';function ao(e,t,o,c){let r=ce(e.condition),a=_(e.temperature),n=_(e.precipitation),i=_(e.precipitation_probability),l=_(e.cloud_coverage);return`<div class="hc"><div class="t">${s(t)}</div>${Y(r.icon)}<div class="v" title="${s(r.label)}">${s(a===null?"--":`${a.toFixed(0)}${o.tempUnit}`)}</div><div class="r">${s(n===null?"--":`${n.toFixed(1)} ${o.rainUnit}`)}${c?`<br>${s(i===null?"--":`${Math.round(i)}%`)}`:""}</div><div class="c">${s(l===null?"--":`${Math.round(l)}%`)} cloud</div><div class="w">${s(ee(_(e.wind_speed),0))} ${s(le(e.wind_bearing))}</div></div>`}function no(e){let t="<h3>Hourly weather</h3>",o=ke(e,"Hourly forecast");if(o)return t+o;let c=J(e.entries),r=e.entries.map(a=>{let n=F(a.datetime);return ao(a,n===null?"--":R(n,e.tz),e,c)}).join("");return`${t}<div class="hours">${r}</div>${c?"":ro}`}function io(e){let t="<h3>Next days</h3>",o=ke(e,"Daily forecast");if(o)return t+o;let c=J(e.entries),r=e.entries.map(a=>{let n=F(a.datetime),i=ce(a.condition),l=_(a.temperature),p=_(a.templow),f=_(a.precipitation),u=_(a.precipitation_probability);return`<div class="dr"><span class="d">${s(n===null?"--":he(n,e.tz))}</span>${Y(i.icon)}<span class="cl">${s(i.label)}</span><span class="hl">${s(l===null?"--":l.toFixed(0))}${s(e.tempUnit)} / ${s(p===null?"--":p.toFixed(0))}${s(e.tempUnit)}</span><span class="rn">${s(f===null?"--":`${f.toFixed(1)} ${e.rainUnit}`)}${c?` ${s(u===null?"--":`${Math.round(u)}%`)}`:""}</span><span class="wd">${s(ee(_(a.wind_speed),0))} ${s(e.windUnit)} ${s(le(a.wind_bearing))}</span></div>`}).join("");return`${t}<div class="days">${r}</div>`}var Ye=e=>{if(e===null)return"--";let t=e.toFixed(0);return t==="-0"?"0":t};function so(e,t,o,c){let r=F(e.datetime),a=ce(e.condition),n=_(e.precipitation_probability),i=_(e.precipitation),l=`<span class="d">${s(r===null?"--":he(r,t.tz))}</span>${Y(a.icon)}<span class="cl">${s(a.label)}</span><span class="hl" title="${s(t.tempUnit)}">${s(Ye(_(e.temperature)))}° / ${s(Ye(_(e.templow)))}°</span><span class="rn">${s(i===null?"--":`${i.toFixed(1)} ${t.rainUnit}`)}</span>${o?`<span class="pp">${s(n===null?"--":`${Math.round(n)}%`)}</span>`:""}`,p=`dc${o?" p":""}`;if(!c||r===null)return`<div class="${p}">${l}</div>`;let f=E(r,t.tz);return`<button type="button" class="${p}" data-action="weather-hours" data-date="${s(f)}" title="${s(`Show the hourly forecast for ${me(f)}`)}">${l}${Y("mdi:chevron-right","go")}</button>`}function lo(e){let t=ke(e,"Daily forecast");if(t)return t;let o=J(e.entries);return e.entries.map(c=>so(c,e,o,!0)).join("")}function po(e){let t=me(e.day),o=`<div class="dhead"><button type="button" class="back" data-action="weather-days" data-date="${s(e.day)}">${Y("mdi:chevron-left")}<span>Back to days</span></button><h3 class="dtitle">${s(t)} <span class="sub">hourly</span></h3></div>`,c=e.summary?`<div class="dsum">${so(e.summary,e,J([e.summary]),!1)}</div>`:"",r=e.hours,a=Number.isInteger(r.dayLength)?String(r.dayLength):r.dayLength.toFixed(2).replace(/0$/,""),n=r.repeated?`Clocks go back on this day: it has ${a} hours, and the times from ${r.repeated} occur twice.`:r.skipped?`Clocks go forward on this day: it has ${a} hours, and there are no times from ${r.skipped}.`:null,i=g=>g.filter(h=>!!h).map(h=>`<div class="note">${s(h)}</div>`).join(""),l=e.error?D(`Hourly forecast unavailable: ${e.error}`):e.loading?D("Loading hourly forecast..."):r.entries.length?null:D("Hourly forecast not available for this day.");if(l)return`${o}${c}<div class="dstate">${l}</div>${i([n])}`;let p=J(r.entries),f=r.entries.map((g,h)=>ao(g,r.labels[h]??"--",e,p)).join(""),u=r.entries.length<r.hoursAhead?`The hourly forecast covers ${r.entries.length} of the ${r.hoursAhead} ${r.hoursAhead<r.hourSteps?"remaining ":""}hours of this day; hours it does not include are not shown.`:null;return`${o}${c}<div class="hours" role="region" tabindex="0" aria-label="${s(`Hourly forecast for ${t}`)}" data-strip="${s(e.day)}">${f}</div>${i([u,n])}${p?"":ro}`}function uo(e,t){if(!t)return"";let o='<h3>Forecast accuracy <span class="sub">ECCO day-ahead scorecard</span></h3>';if(!e.available)return`${o}${D("No scored days yet (the scorecard sensors are unavailable).")}`;let c=r=>`<tr${e.bestSource===r.source?' class="best"':""}><th scope="row">${s(r.source)}</th><td>${s(W(r.mae))}</td><td>${s(r.error===null?"--":`${r.error>0?"+":""}${r.error.toFixed(1)} kWh`)}${r.errorPct===null?"":` <span class="sub">(${s(r.errorPct>0?"+":"")}${s(r.errorPct.toFixed(0))}%)</span>`}</td></tr>`;return`${o}<table class="acc"><thead><tr><th scope="col">Source</th><th scope="col">Mean abs. error</th><th scope="col">Last scored day${e.scoredDate?` (${s(e.scoredDate)})`:""}</th></tr></thead><tbody>${e.rows.map(c).join("")}</tbody></table><div class="note">${s(e.learningDays===null?"--":Math.round(e.learningDays))} scored days. Most accurate so far: ${s(e.bestSource??"--")}. Positive error = over-forecast. The blend weighting is fixed at 50/50; this table only reports.</div>`}function fo(e,t){if(!t)return"";let o="<h3>ECCO insights</h3>";return e.length?`${o}<ul class="ins">${e.map(c=>`<li>${s(c)}</li>`).join("")}</ul><div class="note">Explanatory only: ECCO does not act on these notes.</div>`:`${o}${D("Nothing notable in the current forecasts.")}`}var Ho=String.raw`:host,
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
`,Do=`
:host{display:block;container-type:inline-size}
.ecco-scope{display:block;
--ews-text:var(--ecco-text);--ews-muted:var(--ecco-text-2);--ews-line:var(--ecco-border);--ews-panel:var(--ecco-panel);--ews-tile:var(--ecco-tile);
--ews-solar:var(--ecco-solar);--ews-blend:var(--ecco-solar);--ews-blend-ink:var(--ecco-solar-ink);--ews-sc:var(--ecco-gentle);--ews-sc-ink:var(--ecco-gentle-ink);
--ews-fs:var(--ecco-accent);--ews-fs-ink:var(--ecco-accent-ink);--ews-cloud:var(--ecco-neutral);--ews-rain:var(--ecco-house);--ews-rain-ink:var(--ecco-house-ink);
--ews-ok:var(--ecco-ok-ink);--ews-warn:var(--ecco-warn-ink)}
.wsc{padding:0}
.wrap{padding:var(--ecco-s-4);display:flex;flex-direction:column;gap:var(--ecco-s-3)}
.head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--ecco-s-2)}
.title{font-size:var(--ecco-fs-lg);font-weight:var(--ecco-fw-num);letter-spacing:var(--ecco-ls-tight)}
.fresh{display:flex;flex-wrap:wrap;gap:6px}
.chip{font-size:var(--ecco-fs-caption);font-weight:var(--ecco-fw-label);padding:3px 10px;border-radius:var(--ecco-r-chip);border:1px solid var(--ews-line);background:var(--ews-tile);color:var(--ews-muted)}
.chip.ok{border-color:var(--ecco-ok-line);color:var(--ecco-ok-ink)}.chip.warn{color:var(--ews-warn);border-color:var(--ecco-warn-line);background:var(--ecco-warn-soft)}.chip.unk{opacity:.85}
.panel{background:var(--ews-panel);border:1px solid var(--ews-line);border-radius:var(--ecco-r-sub);padding:var(--ecco-s-3) var(--ecco-s-4);min-width:0;box-shadow:var(--ecco-edge)}
.panel:empty{display:none}
h3{margin:0 0 var(--ecco-s-2);font-size:var(--ecco-fs-base);font-weight:var(--ecco-fw-strong)}
.sub{color:var(--ews-muted);font-size:var(--ecco-fs-sm);font-weight:var(--ecco-fw-body)}
.note{color:var(--ews-muted);font-size:var(--ecco-fs-caption);margin-top:6px}
.na{color:var(--ews-muted);font-style:italic;font-size:var(--ecco-fs-sm)}
.grid{display:grid;gap:var(--ecco-s-3)}.grid.top{grid-template-columns:1fr 1fr}.grid.three{grid-template-columns:repeat(3,1fr);gap:10px}
.now{display:flex;align-items:center;gap:var(--ecco-s-3);margin-bottom:6px}
ha-icon.big{--mdc-icon-size:48px;color:var(--ews-blend)}ha-icon.mid{--mdc-icon-size:32px;color:var(--ews-blend)}
.temp{font-size:var(--ecco-fs-2xl);font-weight:var(--ecco-fw-num);letter-spacing:var(--ecco-ls-num)}.cond{color:var(--ews-muted)}
dl.kv{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;margin:6px 0 0;font-size:var(--ecco-fs-sm)}
dl.kv dt{color:var(--ews-muted)}dl.kv dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}
.calc{font-size:var(--ecco-fs-caption);color:var(--ews-muted);border:1px solid var(--ews-line);border-radius:6px;padding:0 4px;margin-left:4px}
.tot{background:var(--ews-tile);border:1px solid var(--ews-line);border-radius:var(--ecco-r-tile);padding:10px;min-width:0}
.tot .lbl{color:var(--ews-muted);font-size:var(--ecco-fs-sm)}.tot .big{font-size:var(--ecco-fs-xl);font-weight:var(--ecco-fw-num);letter-spacing:var(--ecco-ls-num);font-variant-numeric:tabular-nums}
.blend{color:var(--ews-blend-ink)}.basis{font-size:var(--ecco-fs-caption);color:var(--ews-muted)}.basis.warn{color:var(--ews-warn)}
.src{display:flex;flex-direction:column;font-size:var(--ecco-fs-caption);margin-top:4px;gap:1px}.src .sc{color:var(--ews-sc-ink)}.src .fs{color:var(--ews-fs-ink)}
.tabs{display:inline-flex;gap:4px;margin:0 0 6px}
.tabs button{font:inherit;font-size:var(--ecco-fs-sm);font-weight:var(--ecco-fw-strong);min-height:44px;min-width:44px;padding:4px var(--ecco-s-4);border-radius:var(--ecco-r-chip);border:1px solid var(--ews-line);background:transparent;color:var(--ews-muted);cursor:pointer}
.tabs button.on{color:var(--ews-text);border-color:var(--ecco-solar-line);background:var(--ecco-solar-soft)}
svg.chart{width:100%;height:auto;display:block}
.chart .grid-l{stroke:var(--ews-line);stroke-width:1}.chart .ax{fill:var(--ews-muted);font-size:12px}
.chart .act{fill:var(--ews-solar);opacity:.85}.chart .band{fill:var(--ews-sc);opacity:.18}
.chart .sc-l{fill:none;stroke:var(--ews-sc);stroke-width:2}.chart .sc-d{fill:var(--ews-sc)}
.chart .fs-m{fill:var(--ews-fs)}.chart .nowl{stroke:var(--ews-text);stroke-dasharray:3 3;opacity:.6}
.chart .cloud{fill:var(--ews-cloud)}.chart .rain{fill:var(--ews-rain)}
.legend{display:flex;flex-wrap:wrap;gap:10px;font-size:var(--ecco-fs-caption);color:var(--ews-muted);margin-top:4px}
.lg::before{content:"";display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.lg.act::before{background:var(--ews-solar)}.lg.sc::before{background:var(--ews-sc)}.lg.band::before{background:var(--ews-sc);opacity:.3}
.lg.fs::before{background:var(--ews-fs);transform:rotate(45deg) scale(.8)}.lg.cloud::before{background:var(--ews-cloud)}.lg.rain::before{background:var(--ews-rain)}
.hours{display:flex;gap:6px;overflow-x:auto;padding-bottom:4px;scrollbar-width:thin}
.hc{flex:0 0 auto;min-width:64px;text-align:center;font-size:var(--ecco-fs-caption);padding:6px 4px;border-radius:var(--ecco-r-field);background:var(--ews-tile);border:1px solid var(--ews-line)}
.hc .t{color:var(--ews-muted)}.hc .v{font-size:var(--ecco-fs-base);font-weight:var(--ecco-fw-strong)}.hc .r{color:var(--ews-rain-ink)}.hc .c,.hc .w{color:var(--ews-muted)}
.days{display:flex;flex-direction:column}
.dr{display:grid;grid-template-columns:3.2em 28px 1fr auto auto auto;align-items:center;gap:var(--ecco-s-2);padding:5px 0;border-top:1px solid var(--ews-line);font-size:var(--ecco-fs-sm)}
.dr:first-child{border-top:0}.dr .cl{color:var(--ews-muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dr .rn{color:var(--ews-rain-ink)}.dr .wd{color:var(--ews-muted)}.dr .hl{font-variant-numeric:tabular-nums}
table.acc{width:100%;border-collapse:collapse;font-size:var(--ecco-fs-sm)}
table.acc th,table.acc td{text-align:left;padding:4px 6px;border-top:1px solid var(--ews-line)}
table.acc thead th{color:var(--ews-muted);font-weight:var(--ecco-fw-label);border-top:0}table.acc tr.best th{color:var(--ews-ok)}
ul.ins{margin:0;padding-left:18px;font-size:var(--ecco-fs-sm);display:flex;flex-direction:column;gap:4px}
.foot{color:var(--ews-muted);font-size:var(--ecco-fs-caption);text-align:center}
@container (max-width: 560px){
.grid.top{grid-template-columns:1fr}.grid.three{grid-template-columns:1fr}
.tot{display:grid;grid-template-columns:1fr auto;align-items:baseline}.tot .src{grid-column:1/-1;flex-direction:row;gap:12px;flex-wrap:wrap}
.dr{grid-template-columns:3em 24px 1fr auto;font-size:var(--ecco-fs-sm)}.dr .cl,.dr .wd{display:none}
.wrap{padding:var(--ecco-s-3)}
.chart .ax{font-size:18px}.chart .axl{display:none}}
`,$e=`${Ho}
${Do}`,go=`
.wrap.strip{padding:10px var(--ecco-s-4);gap:0}
.srow{display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px}
.stitle{font-size:var(--ecco-fs-eyebrow);font-weight:var(--ecco-fw-num);letter-spacing:var(--ecco-ls-eyebrow);text-transform:uppercase;color:var(--ews-muted);max-width:7em;line-height:1.2}
.stotals{display:contents}
.stot{min-width:0}.stot .lbl{font-size:var(--ecco-fs-caption);font-weight:var(--ecco-fw-label);color:var(--ews-muted);white-space:nowrap}
.stot .big{font-size:var(--ecco-fs-xl);font-weight:var(--ecco-fw-num);line-height:1.1;font-variant-numeric:tabular-nums;white-space:nowrap}
.srcl,.gen{font-size:var(--ecco-fs-caption);line-height:1.3;color:var(--ews-muted);margin-top:2px;white-space:nowrap}.srcl .basis{font-size:var(--ecco-fs-caption)}
.scurve{flex:1 1 220px;min-width:160px;align-self:center}
.spark-box{position:relative;width:100%}
svg.spark{width:100%;height:48px;display:block}
.spark .sc-a{fill:var(--ews-blend);opacity:.18}.spark .sc-l{fill:none;stroke:var(--ews-blend);stroke-width:1.5;vector-effect:non-scaling-stroke}
.spark .act{fill:var(--ews-solar);opacity:.85}
.spark .nowl{stroke:var(--ews-fs);stroke-width:1.2;stroke-dasharray:3 2;vector-effect:non-scaling-stroke}
.spark .sun-t{stroke:var(--ews-muted);stroke-width:1.2;vector-effect:non-scaling-stroke}
.nowlbl{position:absolute;top:0;margin-left:3px;font-size:var(--ecco-fs-caption);font-weight:var(--ecco-fw-label);color:var(--ews-fs-ink);white-space:nowrap;pointer-events:none}
.nowlbl.l{margin-left:-3px;transform:translateX(-100%)}
.sfresh{margin-left:auto;justify-content:flex-end}
.wrap.compact{padding:var(--ecco-s-3) var(--ecco-s-4);gap:var(--ecco-s-2)}
.dc{display:grid;grid-template-columns:2.8em 22px minmax(0,1fr) auto auto 16px;align-items:center;gap:var(--ecco-s-2);padding:4px 0;border-top:1px solid var(--ews-line);font-size:var(--ecco-fs-sm)}
.dc.p{grid-template-columns:2.8em 22px minmax(0,1fr) auto auto auto 16px}
.dc:first-child{border-top:0}.dc .cl{color:var(--ews-muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dc .hl,.dc .rn,.dc .pp{font-variant-numeric:tabular-nums;white-space:nowrap}.dc .rn,.dc .pp{color:var(--ews-rain-ink)}
.dc ha-icon{--mdc-icon-size:20px}.dc ha-icon.go{--mdc-icon-size:16px;color:var(--ews-muted)}
button.dc{font:inherit;font-size:var(--ecco-fs-sm);color:inherit;background:transparent;border:0;border-top:1px solid var(--ews-line);border-radius:0;
margin:0;padding:4px 6px;min-height:44px;width:100%;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent}
button.dc:first-child{border-top:0}
button.dc:hover{background:var(--ecco-solar-soft)}button.dc:hover ha-icon.go{color:var(--ews-blend-ink)}button.dc:active{background:var(--ecco-solar-soft)}
button.dc:focus-visible,button.back:focus-visible,.days .hours:focus-visible{outline:3px solid var(--ecco-focus);outline-offset:-2px;border-radius:var(--ecco-r-field)}
.dhead{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.dtitle{margin:0;font-size:var(--ecco-fs-base)}
button.back{display:inline-flex;align-items:center;gap:2px;font:inherit;font-size:var(--ecco-fs-sm);min-height:44px;padding:4px 14px 4px 8px;border-radius:var(--ecco-r-chip);
border:1px solid var(--ews-line);background:transparent;color:var(--ews-text);cursor:pointer;-webkit-tap-highlight-color:transparent}
button.back ha-icon{--mdc-icon-size:18px}button.back:hover,button.back:active{border-color:var(--ecco-solar-line);background:var(--ecco-solar-soft)}
.dsum .dc{grid-template-columns:2.8em 22px minmax(0,1fr) auto auto}.dsum .dc.p{grid-template-columns:2.8em 22px minmax(0,1fr) auto auto auto}
.dstate{padding:4px 0}
.days .hours{margin-top:4px;scroll-snap-type:x proximity}.days .hc{scroll-snap-align:start}
@container (max-width: 560px){
.srow{gap:8px 12px}.scurve{flex-basis:100%}.sfresh{margin-left:0;justify-content:flex-start}}
`;var ue="ecco-weather-solar-card",Go="0.1.0",Ro=10*B,Po=B,Se=/^\d{4}-\d{2}-\d{2}$/,jo=e=>{let t=e.getAttribute("data-action"),o=e.getAttribute("data-date");if((t==="weather-hours"||t==="weather-days")&&o!==null&&Se.test(o))return`[data-action="${t}"][data-date="${o}"]`;let c=e.getAttribute("data-strip");return c!==null&&Se.test(c)?`[data-strip="${c}"]`:null},Io=5*B,ho=e=>{let t=e!==null&&typeof e=="object"?e:null;return(t&&typeof t.message=="string"?t.message:t&&typeof t.code=="string"?t.code:String(e)).slice(0,160)},Uo=(e,t)=>e==="full"?["hourly","daily"]:e==="daily_compact"?t?["daily","hourly"]:["daily"]:[],mo=(e,t,o)=>!e||!U(e)?`Solcast sensor ${t} not found or unavailable.`:o.size===0?"Solcast hourly detail is not available (enable the detailed forecast attributes in the Solcast integration options).":null,Fe=class extends HTMLElement{constructor(){super(...arguments);this.now=()=>Date.now();this._config=null;this._states={};this._haConfig=null;this._reader=null;this._hassSeen=!1;this._root=null;this._listening=!1;this._connected=!1;this._gen=0;this._forecast={hourly:Z(),daily:Z()};this._forecastFor="";this._stats=null;this._statsError=null;this._statsAt=0;this._statsFor="";this._statsInFlight=!1;this._day="today";this._openDay=null;this._signature="";this._version=0;this._darkMode=null;this._onClick=o=>{let c=o.target,r=c&&typeof c.closest=="function"?c.closest("[data-action]"):null;if(!r)return;let a=r.getAttribute("data-action"),n=o.detail,i=typeof n=="number"&&n>1;if(a==="chart-day"){let l=r.getAttribute("data-day");if(l!=="today"&&l!=="tomorrow")return;this._day=l,this._render(!0)}else a==="weather-hours"&&!i?this._showDay(r.getAttribute("data-date")):a==="weather-days"&&!i&&this._showDays()}}_look(){let o=this._config;if(!o||typeof this.setAttribute!="function")return;let c=o.surface!=="flat"?"dark":o.theme!=="auto"?o.theme:this._darkMode===!1?"light":"dark",r=(a,n)=>{let i=this.getAttribute(a);n===null?i!==null&&this.removeAttribute(a):i!==n&&this.setAttribute(a,n)};r("data-ecco-theme",c),r("data-surface",o.surface),r("data-ecco-motion",o.motion==="off"?"off":null),r("data-ecco-perf",o.perf==="low"?"low":null)}setConfig(o){let c=De(o),r=!this._config||this._config.entities.weather!==c.entities.weather,a=!this._config||this._config.layout!==c.layout;this._config=c,(r||a)&&(this._openDay=null),this._look(),this._buildShell(),(r||a)&&this._resubscribe(),this._statsFor!==c.entities.pv_energy_statistic&&(this._statsAt=0),this._maybeFetchStats(),this._render(!0)}set hass(o){let c=o!==null&&typeof o=="object"?o:{};this._states=c.states!==null&&typeof c.states=="object"?c.states:{};let r=c.config!==null&&typeof c.config=="object"?c.config:null;this._haConfig=r?{time_zone:typeof r.time_zone=="string"?r.time_zone:void 0,latitude:typeof r.latitude=="number"?r.latitude:void 0,longitude:typeof r.longitude=="number"?r.longitude:void 0}:null,this._hassSeen=!0;let a=c.themes!==null&&typeof c.themes=="object"?c.themes.darkMode:void 0;this._darkMode=typeof a=="boolean"?a:null,this._look();let n=qe(c.connection);n!==this._reader?(this._reader=n,this._resubscribe()):this._ensureSubscribed(),this._maybeFetchStats(),this._render(!1)}connectedCallback(){this._connected=!0,this._ensureSubscribed(),this._maybeFetchStats(),this._render(!0)}disconnectedCallback(){this._connected=!1,this._unsubscribeAll()}getCardSize(){let o=this._config?this._config.layout:"full";return o==="solar_strip"?2:o==="daily_compact"?5:14}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}static getStubConfig(){return{}}_unsubscribeAll(){this._gen++;for(let o of["hourly","daily"]){let c=this._forecast[o];c.unsub&&c.unsub(),c.unsub=null,c.pending=!1}}_resubscribe(){this._unsubscribeAll(),this._forecast={hourly:Z(),daily:Z()},this._forecastFor="",this._ensureSubscribed()}_dropForecast(o){let c=this._forecast[o];c.unsub&&c.unsub(),this._forecast[o]=Z()}_expireOpenDay(o){this._openDay!==null&&this._openDay<E(o,oe(this._haConfig))&&(this._openDay=null,this._dropForecast("hourly"))}_ensureSubscribed(){if(!this._config||!this._connected)return;this._expireOpenDay(this.now());let o=this._config.entities.weather,c=Uo(this._config.layout,this._openDay!==null);if(!this._reader){if(!this._hassSeen)return;for(let a of c){let n=this._forecast[a];!n.unsub&&!n.pending&&(n.error="no Home Assistant websocket connection (the forecast needs Home Assistant 2023.9 or newer)",n.errorAt=this.now())}return}this._forecastFor!==o&&(this._unsubscribeAll(),this._forecast={hourly:Z(),daily:Z()},this._forecastFor=o);let r=this._gen;for(let a of c){let n=this._forecast[a];if(n.unsub||n.pending||n.error&&this.now()-n.errorAt<Io)continue;n.pending=!0;let i=()=>r!==this._gen||this._forecast[a]!==n;this._reader.subscribeForecast(o,a,l=>{i()||(n.entries=l,n.error=null,this._version++,this._render(!1))}).then(l=>{if(i()){l();return}n.pending=!1,n.unsub=l},l=>{i()||(n.pending=!1,n.error=ho(l),n.errorAt=this.now(),this._version++,this._render(!1))})}}_maybeFetchStats(){if(!this._config||!this._connected||!this._reader||this._statsInFlight||this._config.layout==="daily_compact")return;let o=this._config.entities.pv_energy_statistic,c=this.now();if(this._statsFor===o&&c-this._statsAt<Ro)return;this._statsInFlight=!0,this._statsAt=c;let r=Math.floor((c-48*S)/S)*S;this._reader.hourlyStatistics(o,r,c).then(a=>{this._statsInFlight=!1,this._statsFor=o,this._stats=a,this._statsError=null,this._version++,this._render(!1)},a=>{this._statsInFlight=!1,this._statsFor=o,this._stats=null,this._statsError=ho(a),this._version++,this._render(!1)})}_buildShell(){if(!this._config)return;let o=this.shadowRoot??this.attachShadow({mode:"open"}),c=this._config.layout;o.innerHTML=Ze(this._config.title,c==="full"?$e:$e+go,c),this._listening||(o.addEventListener("click",this._onClick),this._listening=!0),this._root=o,this._signature=""}_region(o){return this._root?this._root.querySelector(`[data-region="${o}"]`):null}_sig(o){if(!this._config)return"";let c=[String(Math.floor(o/Po)),String(this._version),this._day,this._openDay??"",oe(this._haConfig)];for(let r of Object.values(this._config.entities)){let a=this._states[r];c.push(a?`${a.state}|${a.last_updated??""}`:"-")}return c.join("")}_set(o,c){let r=this._region(o);if(!(!r||r.innerHTML===c)){if(this._config&&this._config.layout==="daily_compact"&&o==="daily"){this._setKeepingPlace(r,c);return}r.innerHTML=c}}_setKeepingPlace(o,c){let r=this._root&&this._root.activeElement?this._root.activeElement:null,a=r&&typeof r.getAttribute=="function"?jo(r):null,n=()=>typeof o.querySelector=="function"?o.querySelector(".hours"):null,i=n(),l=i&&i.scrollLeft>0?{day:i.getAttribute("data-strip"),left:i.scrollLeft}:null;o.innerHTML=c;let p=l?n():null;l&&p&&p.getAttribute("data-strip")===l.day&&(p.scrollLeft=l.left),a&&this._focus(a,'[data-action="weather-days"]','[data-action="weather-hours"]')}_actualNote(o){return this._config?this._statsError?`Actual PV history unavailable: ${this._statsError}`:this._reader?this._stats&&o.size===0?`No hourly statistics for ${this._config.entities.pv_energy_statistic} yet (it needs a total_increasing energy sensor recorded in long-term statistics).`:null:"Actual PV history needs the Home Assistant websocket connection.":null}_render(o){if(!this._config||!this._root)return;let c=this.now();this._expireOpenDay(c);let r=this._sig(c);if(!o&&r===this._signature)return;this._signature=r;let a=oe(this._haConfig);if(this._config.layout==="solar_strip"){this._renderStrip(c,a);return}if(this._config.layout==="daily_compact"){this._renderCompact(c,a);return}let n=this._config.entities,i=this._states,l=this._forecast.hourly.entries,p=this._forecast.daily.entries,f=C(i,n.weather),u=f&&f.attributes||{},g=ye(l,c,1)[0],h={found:!!f&&U(f),entityId:n.weather,condition:f?f.state:void 0,temperature:_(u.temperature),temperatureUnit:P(u.temperature_unit,"°C"),humidity:_(u.humidity),windSpeed:_(u.wind_speed),windUnit:P(u.wind_speed_unit,"km/h"),windBearing:u.wind_bearing,cloud:_(u.cloud_coverage),pressure:_(u.pressure),pressureUnit:P(u.pressure_unit,"hPa"),rainThisHour:g?_(g.precipitation):null,rainUnit:P(u.precipitation_unit,"mm"),uv:_(u.uv_index)},v=_e(i,n.sun,this._haConfig,c,a),w=q(i,n.blend_today,n.solcast_today,n.forecast_solar_today),m=q(i,n.blend_remaining,n.solcast_remaining,n.forecast_solar_remaining),x=q(i,n.blend_tomorrow,n.solcast_tomorrow,n.forecast_solar_tomorrow),y=I(i,n.pv_today),A=E(c,a),N=Pe(A,a),M=Ue(l,a),b=we(this._stats,a),k=ie(C(i,n.solcast_today),a),z=ie(C(i,n.solcast_tomorrow),a),X=se(A,a,k,b,M),G=se(N,a,z,new Map,M),re=this._day==="today"?n.solcast_today:n.solcast_tomorrow,fe=mo(C(i,re),re,this._day==="today"?k:z),ge=this._day==="today"?this._actualNote(b):null,d=(bo,vo)=>this._set(bo,vo),$=this._config.stale;d("fresh",pe([xe(i,n,l,c,$),be(i,n,c,$),ve(i,n,c,$)])),d("now",Xe(h)),d("sun",Ge(v,c,a)),d("solar",Qe({today:w,remaining:m,tomorrow:x,pvToday:y,pvNow:I(i,n.pv_power)})),d("chart",co({day:this._day,points:this._day==="today"?X:G,now:c,tz:a,solcastNote:fe,actualNote:ge,fsCurrentHour:I(i,n.forecast_solar_current_hour),fsNextHour:I(i,n.forecast_solar_next_hour),sunrise:v.sunrise,sunset:v.sunset}));let L=P(u.temperature_unit,"°C"),j=P(u.wind_speed_unit,"km/h"),H=P(u.precipitation_unit,"mm"),Q=this._forecast.hourly,V=this._forecast.daily;d("hourly",no({entries:ye(l,c,this._config.hourly_hours),tz:a,error:Q.error,loading:Q.entries===null&&!Q.error,tempUnit:L,windUnit:j,rainUnit:H})),d("daily",io({entries:de(p,c,this._config.daily_days,a),tz:a,error:V.error,loading:V.entries===null&&!V.error,tempUnit:L,windUnit:j,rainUnit:H}));let K=Oe(i,n);d("accuracy",uo(K,this._config.show_accuracy)),d("insights",fo(this._config.show_insights?Ve({today:w,tomorrow:x,todayPoints:X,tomorrowPoints:G,now:c,tz:a,accuracy:K,pvToday:y}):[],this._config.show_insights))}_renderStrip(o,c){if(!this._config)return;let r=this._config.entities,a=this._states,n=this._config.stale,i=q(a,r.blend_today,r.solcast_today,r.forecast_solar_today),l=q(a,r.blend_remaining,r.solcast_remaining,r.forecast_solar_remaining),p=q(a,r.blend_tomorrow,r.solcast_tomorrow,r.forecast_solar_tomorrow),f=we(this._stats,c),u=ie(C(a,r.solcast_today),c),g=se(E(o,c),c,u,f,new Map),h=_e(a,r.sun,this._haConfig,o,c);this._set("fresh",pe([be(a,r,o,n),ve(a,r,o,n)])),this._set("totals",eo({today:i,remaining:l,tomorrow:p,pvToday:I(a,r.pv_today)})),this._set("curve",oo({points:g,now:o,tz:c,solcastNote:mo(C(a,r.solcast_today),r.solcast_today,u),actualNote:this._actualNote(f),sunrise:h.sunrise,sunset:h.sunset}))}_renderCompact(o,c){if(!this._config)return;let r=this._config.entities,a=this._states,n=C(a,r.weather),i=n&&n.attributes||{},l=this._forecast.daily,p=this._forecast.hourly,f=this._openDay,u=P(i.temperature_unit,"°C"),g=P(i.precipitation_unit,"mm");if(this._set("fresh",pe([xe(a,r,f===null?null:p.entries,o,this._config.stale)])),f===null){this._set("daily",lo({entries:de(l.entries,o,this._config.daily_days,c),tz:c,error:l.error,loading:l.entries===null&&!l.error,tempUnit:u,windUnit:P(i.wind_speed_unit,"km/h"),rainUnit:g}));return}let h=(l.entries??[]).find(v=>{let w=F(v&&v.datetime);return w!==null&&E(w,c)===f})??null;this._set("daily",po({day:f,summary:h,hours:We(p.entries,f,c,o),tz:c,error:p.error,loading:p.entries===null&&!p.error,tempUnit:u,rainUnit:g}))}_showDay(o){if(!this._config||this._config.layout!=="daily_compact"||this._openDay!==null||o===null||!Se.test(o))return;let c=this.now(),r=oe(this._haConfig);de(this._forecast.daily.entries,c,this._config.daily_days,r).some(n=>{let i=F(n.datetime);return i!==null&&E(i,r)===o})&&(this._openDay=o,this._ensureSubscribed(),this._render(!0),this._focus('[data-action="weather-days"]'))}_showDays(){let o=this._openDay;o!==null&&(this._openDay=null,this._dropForecast("hourly"),this._render(!0),this._focus(`[data-action="weather-hours"][data-date="${o}"]`,'[data-action="weather-hours"]'))}_focus(...o){for(let c of o){let r=this._root?this._root.querySelector(c):null;if(r&&typeof r.focus=="function"){r.focus({preventScroll:!0});return}}}};function Z(){return{entries:null,error:null,errorAt:0,unsub:null,pending:!1}}typeof customElements<"u"&&!customElements.get(ue)&&customElements.define(ue,Fe);if(typeof window<"u"){let e=window;e.customCards=e.customCards||[],e.customCards.some(t=>t.type===ue)||e.customCards.push({type:ue,name:"ECCO Weather & Solar",description:"Read-only weather, sun times and the ECCO blended solar forecast with an hourly solar chart.",preview:!1})}export{ue as CARD_TAG,Go as CARD_VERSION,Fe as EccoWeatherSolarCard,Io as FORECAST_RETRY_MS,Po as RENDER_BUCKET_MS,Ro as STATS_REFRESH_MS};
