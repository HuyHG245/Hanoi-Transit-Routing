const assert=require('node:assert/strict');const {acquireWindowsFirst}=require('../app/location-core.js');
const stamp=Date.now(),position={coords:{latitude:21,longitude:105,accuracy:30},timestamp:stamp};
async function flush(){for(let i=0;i<20;i++)await Promise.resolve()}
function test(native){const events=[];const geo={getCurrentPosition(ok){events.push('browser-call');ok(position)},watchPosition(){return 1},clearWatch(){}};const stop=acquireWindowsFirst(geo,()=>{events.push('native-call');return native()},{phase:p=>events.push(p),fix:(p,s)=>events.push('fix:'+s),done:r=>events.push(r)});return {events,stop}}
(async()=>{
 let h=test(async()=>({ok:true,lat:21,lon:105,accuracy:30,timestamp:stamp}));await flush();assert.deepEqual(h.events,['windows','native-call','fix:windows','success']);
 h=test(async()=>({ok:false,code:'no_fix'}));await flush();assert.deepEqual(h.events,['windows','native-call','browser','browser-call','fix:browser','success']);
 h=test(async()=>({ok:false,code:'denied'}));await flush();assert.deepEqual(h.events,['windows','native-call','denied']);
 h=test(async()=>({ok:false,code:'disabled'}));await flush();assert.deepEqual(h.events,['windows','native-call','unavailable']);
 let resolve;h=test(()=>new Promise(r=>resolve=r));await flush();h.stop();resolve({ok:true,lat:21,lon:105,accuracy:30,timestamp:stamp});await flush();assert.deepEqual(h.events,['windows','native-call','cancelled']);
 console.log('5 native-first GPS scenarios passed');
})().catch(e=>{console.error(e);process.exitCode=1});
