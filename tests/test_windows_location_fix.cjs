const assert=require('node:assert/strict');
const {acquireDesktop}=require('../app/location-core.js');
function harness(){let t=100000,id=0,jobs=new Map(),fast,err,watch,events=[],calls=0;
 const clock={now:()=>t,set:(f,ms)=>{jobs.set(++id,{f,t:t+ms});return id},clear:k=>jobs.delete(k)};
 const tick=ms=>{let end=t+ms;while(true){let x=[...jobs].sort((a,b)=>a[1].t-b[1].t)[0];if(!x||x[1].t>end)break;jobs.delete(x[0]);t=x[1].t;x[1].f()}t=end};
 const geo={getCurrentPosition:(f,e)=>{fast=f;err=e},watchPosition:f=>{watch=f;return 1},clearWatch:()=>{}};
 let native=()=>Promise.resolve({ok:true,lat:21,lon:105,accuracy:75,timestamp:t});
 const start=(only=false)=>acquireDesktop(only?null:geo,()=>{calls++;return native()}, {phase:x=>events.push(x),fix:(p,s)=>events.push(s+':'+p.coords.accuracy),done:(x,p,d)=>events.push(x+(d?.code?':'+d.code:''))},clock);
 return {start,tick,events,calls:()=>calls,fast:a=>fast({timestamp:t,coords:{latitude:21,longitude:105,accuracy:a}}),deny:()=>err({code:1}),setNative:f=>native=f};
}
async function flush(){for(let i=0;i<8;i++)await Promise.resolve()}
(async()=>{
 let h=harness();h.start();h.fast(20);await flush();assert.deepEqual(h.events,['browser','browser:20','success']);assert.equal(h.calls(),0);
 h=harness();h.start();h.tick(6000);await flush();assert.deepEqual(h.events,['browser','windows','windows:75','success']);assert.equal(h.calls(),1);
 h=harness();h.start();h.deny();await flush();assert.deepEqual(h.events,['browser','denied']);assert.equal(h.calls(),0);
 h=harness();h.setNative(()=>Promise.resolve({ok:false,code:'denied'}));h.start(true);await flush();assert.deepEqual(h.events,['windows','denied:denied']);
 h=harness();let resolve;h.setNative(()=>new Promise(r=>resolve=r));let cancel=h.start(true);await flush();cancel();resolve({ok:true,lat:21,lon:105,accuracy:10,timestamp:100000});await flush();assert.deepEqual(h.events,['windows','cancelled']);
 h=harness();h.setNative(()=>new Promise(()=>{}));h.start(true);await flush();h.tick(34000);assert.deepEqual(h.events,['windows','timeout']);
 h=harness();h.setNative(()=>Promise.resolve({ok:true,lat:21,lon:105,accuracy:400,timestamp:100000}));h.start(true);await flush();assert.deepEqual(h.events,['windows','windows:400','approximate']);
 h=harness();h.start();h.fast(500);h.tick(6000);await flush();assert.deepEqual(h.events,['browser','browser:500','windows','windows:75','success']);
 h=harness();h.setNative(()=>Promise.resolve({ok:true,lat:21,lon:105,accuracy:900,timestamp:106000}));h.start();h.fast(400);h.tick(6000);await flush();assert.deepEqual(h.events,['browser','browser:400','windows','approximate']);
 console.log('9 Windows location scenarios passed');
})().catch(e=>{console.error(e);process.exitCode=1});
