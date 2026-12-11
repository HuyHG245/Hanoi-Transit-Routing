// Browser WebIDL timers reject arbitrary receivers. Node's normal timer does not.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const ctx=vm.createContext({console,Date,setTimeout,clearTimeout});
vm.runInContext(`const originalSet=setTimeout,originalClear=clearTimeout;globalThis.setTimeout=function(fn,ms){if(this!==globalThis&&this!==undefined)throw TypeError('Illegal invocation');return originalSet(fn,ms)};globalThis.clearTimeout=function(id){if(this!==globalThis&&this!==undefined)throw TypeError('Illegal invocation');return originalClear(id)};`,ctx);
vm.runInContext(fs.readFileSync('app/location-core.js','utf8'),ctx);
(async()=>{const result=await vm.runInContext(`new Promise((resolve,reject)=>{let got=null;LocationCore.acquireWindowsFirst(null,async()=>({ok:true,lat:21,lon:105,accuracy:55,timestamp:Date.now()}),{fix:p=>got=p.coords.accuracy,done:(reason)=>resolve([reason,got])});})`,ctx);assert.equal(result[0],'success');assert.equal(result[1],55);console.log('Browser timer receiver regression passed')})().catch(e=>{console.error(e);process.exitCode=1});
