/* Bounded geolocation acquisition, stale callbacks ignored. */
(function(root){
function valid(p,now=Date.now(),age=60000){let c=p?.coords;return !!c&&[c.latitude,c.longitude,c.accuracy,p.timestamp].every(Number.isFinite)&&Math.abs(c.latitude)<=90&&Math.abs(c.longitude)<=180&&c.accuracy>=0&&p.timestamp<=now+5000&&now-p.timestamp<=age}
function acquire(geo,callbacks={},clock={set:setTimeout,clear:clearTimeout,now:Date.now}){
 let closed=false,best=null,watch=null,fast=null,deadline=null;
 function finish(reason){if(closed)return;closed=true;clock.clear(fast);clock.clear(deadline);if(watch!==null)geo.clearWatch(watch);callbacks.done?.(reason,best)}
 function accept(p){if(closed||!valid(p,clock.now()))return;if(!best||p.coords.accuracy<best.coords.accuracy){best=p;callbacks.fix?.(p)}if(best.coords.accuracy<=50)finish('success')}
 function error(e){if(!closed&&e.code===1)finish('denied')}
 deadline=clock.set(()=>finish(best?'approximate':'timeout'),12000);
 fast=clock.set(()=>{if(closed)return;try{watch=geo.watchPosition(accept,error,{enableHighAccuracy:true,timeout:8000,maximumAge:0});if(closed&&watch!==null)geo.clearWatch(watch)}catch{finish(best?'approximate':'unavailable')}},3000);
 try{geo.getCurrentPosition(accept,error,{enableHighAccuracy:false,timeout:4000,maximumAge:60000})}catch{finish('unavailable')}
 return ()=>finish('cancelled');
}
const api={valid,acquire};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.LocationCore=api;
})(globalThis);
