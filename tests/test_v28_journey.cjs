const assert=require('node:assert/strict');const {advance}=require('../app/journey-core.js');
const points=Array.from({length:3},(_,i)=>({lat:21,lon:105+i*.01}));const leg={points,to:points[2],edge_seconds:[480,480]};const alerts=new Set();
let r=advance(leg,0,{lat:21,lon:105.005,accuracy:10},alerts);assert.equal(r.status,'matched');assert.equal(r.minutes,12);
r=advance(leg,1,{lat:21,lon:105.015,accuracy:10},alerts);assert.equal(r.minutes,4);assert.equal(r.alert,'5');
r=advance(leg,1,{lat:21.01,lon:105.015,accuracy:10},alerts);assert.equal(r.status,'unmatched');
console.log('5 V2.8 tracking assertions passed');
