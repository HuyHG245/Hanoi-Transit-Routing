/* Bounded geolocation acquisition, stale callbacks ignored. */
(function(root){
function valid(p,now=Date.now(),age=60000){let c=p?.coords;return !!c&&[c.latitude,c.longitude,c.accuracy,p.timestamp].every(Number.isFinite)&&Math.abs(c.latitude)<=90&&Math.abs(c.longitude)<=180&&c.accuracy>=0&&p.timestamp<=now+5000&&now-p.timestamp<=age}
function acquire(geo,callbacks={},clock={set:(fn,ms)=>setTimeout(fn,ms),clear:id=>clearTimeout(id),now:()=>Date.now()},options={}){
 let closed=false,best=null,watch=null,fast=null,deadline=null;
 function finish(reason){if(closed)return;closed=true;clock.clear(fast);clock.clear(deadline);if(watch!==null)geo.clearWatch(watch);callbacks.done?.(reason,best)}
 function accept(p){if(closed||!valid(p,clock.now()))return;if(!best||p.coords.accuracy<best.coords.accuracy){best=p;callbacks.fix?.(p)}if(best.coords.accuracy<=50)finish('success')}
 function error(e){if(!closed&&e.code===1)finish('denied')}
 deadline=clock.set(()=>finish(best?'approximate':'timeout'),options.deadline??12000);
 fast=clock.set(()=>{if(closed)return;try{watch=geo.watchPosition(accept,error,{enableHighAccuracy:true,timeout:8000,maximumAge:0});if(closed&&watch!==null)geo.clearWatch(watch)}catch{finish(best?'approximate':'unavailable')}},3000);
 try{geo.getCurrentPosition(accept,error,{enableHighAccuracy:false,timeout:4000,maximumAge:60000})}catch{finish('unavailable')}
 return ()=>finish('cancelled');
}
// Desktop-only coordinator: a single click, bounded browser then Windows fallback.
// Explicit denial is respected. Cancellation invalidates late native replies.
function acquireDesktop(geo,native,callbacks={},clock={set:(fn,ms)=>setTimeout(fn,ms),clear:id=>clearTimeout(id),now:()=>Date.now()}){
 let closed=false,browserCancel=null,timer=null,phase='browser',best=null;
 function finish(reason,detail){if(closed)return;closed=true;clock.clear(timer);browserCancel?.();callbacks.done?.(reason,best,detail)}
 function startNative(){if(closed)return;phase='windows';callbacks.phase?.(phase);
  timer=clock.set(()=>finish('timeout',{message:'Windows không phản hồi trong thời gian cho phép.'}),34000);
  Promise.resolve().then(()=>closed?null:native()).then(d=>{
   if(closed)return;if(!d?.ok){finish(best?'approximate':d?.code==='denied'?'denied':'unavailable',d);return}
   const p={coords:{latitude:d.lat,longitude:d.lon,accuracy:d.accuracy},timestamp:d.timestamp};
   if(!valid(p,clock.now())){finish(best?'approximate':'unavailable',{message:'Windows không trả về tọa độ mới và hợp lệ.'});return}
   if(!best||p.coords.accuracy<best.coords.accuracy){best=p;callbacks.fix?.(p,'windows',d.provider)}finish(best.coords.accuracy>150?'approximate':'success');
  }).catch(()=>finish(best?'approximate':'unavailable',{message:'Không kết nối được bộ định vị Windows.'}));
 }
 if(geo){callbacks.phase?.(phase);browserCancel=acquire(geo,{fix:p=>{if(!closed){best=p;callbacks.fix?.(p,'browser')}},done:(reason,p)=>{if(closed)return;if((p&&p.coords.accuracy<=150)||reason==='denied'||reason==='cancelled')finish(reason);else startNative()}},clock,{deadline:6000});}
 else startNative();
 return ()=>finish('cancelled');
}
// Windows native first; browser fallback only for technical failure, not permission denial.
function acquireWindowsFirst(geo,native,callbacks={},clock={set:(fn,ms)=>setTimeout(fn,ms),clear:id=>clearTimeout(id),now:()=>Date.now()}){
 let closed=false,phaseCancel=null,best=null;
 function finish(reason,detail){if(closed)return;closed=true;callbacks.done?.(reason,best,detail)}
 function fallback(detail){
  if(closed)return;
  if(!geo){finish('unavailable',detail);return}
  callbacks.phase?.('browser');
  phaseCancel=acquire(geo,{fix:p=>{if(!closed){best=p;callbacks.fix?.(p,'browser')}},done:(reason,p)=>finish(reason,p?null:detail)},clock,{deadline:20000});
 }
 phaseCancel=acquireDesktop(null,native,{phase:callbacks.phase,fix:(p,source,provider)=>{if(!closed){best=p;callbacks.fix?.(p,source,provider)}},done:(reason,p,detail)=>{
  if(closed)return;
  if(p||reason==='denied'||reason==='cancelled'||['disabled','service_disabled','busy'].includes(detail?.code)){finish(reason,detail);return}
  fallback(detail);
 }},clock);
 return ()=>{if(closed)return;finish('cancelled');phaseCancel?.()};
}
const api={valid,acquire,acquireDesktop,acquireWindowsFirst};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.LocationCore=api;
})(globalThis);
