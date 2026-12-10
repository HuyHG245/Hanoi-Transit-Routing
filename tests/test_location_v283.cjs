const assert=require('node:assert/strict');const {valid,acquire}=require('../app/location-core.js');const {reliable}=require('../app/journey-core.js');
let now=100000, jobs=new Map(),i=0;const clock={now:()=>now,set:(fn,ms)=>{jobs.set(++i,{fn,t:now+ms});return i},clear:id=>jobs.delete(id)};function tick(ms){const end=now+ms;while(true){let e=[...jobs].sort((a,b)=>a[1].t-b[1].t)[0];if(!e||e[1].t>end)break;jobs.delete(e[0]);now=e[1].t;e[1].fn()}now=end}
let fast,watch,err,clears=0;const geo={getCurrentPosition:(f,e)=>{fast=f;err=e},watchPosition:(f,e)=>{watch=f;return 1},clearWatch:()=>clears++};let events=[];const p=a=>({timestamp:now,coords:{latitude:21,longitude:105,accuracy:a}});const start=()=>acquire(geo,{fix:p=>events.push(p.coords.accuracy),done:r=>events.push(r)},clock);
let cancel=start();fast(p(200));tick(5000);watch(p(20));assert.deepEqual(events,[200,20,'success']);assert.equal(clears,1);fast(p(10));assert.equal(events.length,3);
events=[];start();tick(12000);assert.deepEqual(events,['timeout']);watch(p(10));assert.equal(events.length,1);
events=[];cancel=start();cancel();fast(p(10));assert.deepEqual(events,['cancelled']);
events=[];start();err({code:1});assert.deepEqual(events,['denied']);assert.equal(valid({...p(10),timestamp:now-90000},now),false);
const f={lat:21,lon:105,accuracy:10,at:now};assert.equal(reliable(f,null,now),true);assert.equal(reliable({...f,at:now-31000},null,now),false);assert.equal(reliable({...f,lon:106,at:now+1000},f,now+1000),false);assert.equal(reliable({...f,accuracy:200},null,now),false);
console.log('12 location and GPS assertions passed');
