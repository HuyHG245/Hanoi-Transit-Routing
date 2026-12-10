const assert=require('node:assert/strict');const {advance}=require('../app/journey-core.js');
const points=[{lat:21,lon:105},{lat:21,lon:105.01},{lat:21,lon:105.02}];const leg={points,to:points[2],edge_seconds:[600,600]};const alerts=new Set();
const r=advance(leg,0,{lat:21,lon:105.005,accuracy:10},alerts);assert.equal(r.status,'matched');assert.ok(Math.abs(r.fraction-.5)<1e-7);assert.equal(r.minutes,15);
leg.edge_seconds=[1200,600];assert.equal(advance(leg,0,{lat:21,lon:105.005,accuracy:10},alerts).minutes,20);
console.log('4 live journey assertions passed');
