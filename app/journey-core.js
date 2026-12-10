/* Pure foreground tracking logic, testable without browser or real GPS. */
(function(root){
 function metres(a,b){const d=Math.PI/180,x=(b.lat-a.lat)*d,y=(b.lon-a.lon)*d;const h=Math.sin(x/2)**2+Math.cos(a.lat*d)*Math.cos(b.lat*d)*Math.sin(y/2)**2;return 12742000*Math.asin(Math.sqrt(Math.min(1,h)))}
 function advance(leg,progress,fix,alerts){
  if(![fix.lat,fix.lon,fix.accuracy].every(Number.isFinite)||fix.accuracy<0||fix.accuracy>100)return {status:'inaccurate',progress};
  let best=null;
  for(let i=progress;i<Math.min(leg.points.length,progress+5);i++){let d=metres(fix,leg.points[i]);if(!best||d<best.d)best={i,d}}
  let fraction=0;
  if(best&&best.d<=Math.max(85,fix.accuracy+30)){progress=best.i}
  else {
   // Approximate position between nearby stops; do not jump far ahead or backwards.
   let match=null,scale=111195,lonScale=scale*Math.cos(fix.lat*Math.PI/180);
   for(let i=progress;i<Math.min(leg.points.length-1,progress+4);i++){
    let a=leg.points[i],b=leg.points[i+1],x=(a.lon-fix.lon)*lonScale,y=(a.lat-fix.lat)*scale,dx=(b.lon-a.lon)*lonScale,dy=(b.lat-a.lat)*scale,den=dx*dx+dy*dy;
    if(!den)continue;let f=Math.max(0,Math.min(1,-(x*dx+y*dy)/den)),d=Math.hypot(x+f*dx,y+f*dy);
    if(!match||d<match.d)match={i,f,d};
   }
   if(!match||match.d>Math.max(85,fix.accuracy+30))return {status:'unmatched',progress};
   progress=match.i;fraction=match.f;
  }
  const minutes=Math.ceil(Math.max(0,leg.edge_seconds.slice(progress).reduce((a,b)=>a+b,0)-fraction*(leg.edge_seconds[progress]||0))/60-1e-9),d=metres(fix,leg.to);
  const threshold=progress===leg.points.length-1&&d+fix.accuracy<=100?'near':minutes>0&&minutes<=5?'5':minutes>0&&minutes<=10?'10':null;
  let alert=null;if(threshold&&!alerts.has(threshold)){alert=threshold;alerts.add(threshold);if(threshold==='5'||threshold==='near')alerts.add('10');if(threshold==='near')alerts.add('5')}
  return {status:'matched',progress,fraction,minutes,alert};
 }
 // Reject stale fixes and implausible jumps during a trip. Do not change progress on rejection.
 function reliable(fix,previous,now=Date.now()){
  if(![fix.lat,fix.lon,fix.accuracy,fix.at].every(Number.isFinite)||Math.abs(fix.lat)>90||Math.abs(fix.lon)>180||fix.accuracy<0||fix.accuracy>100||fix.at>now+5000||now-fix.at>30000)return false;
  if(previous){const elapsed=(fix.at-previous.at)/1000;if(elapsed<0)return false;if(metres(previous,fix)>45*elapsed+previous.accuracy+fix.accuracy+30)return false;}
  return true;
 }
 const api={advance,metres,reliable};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.JourneyCore=api;
})(typeof globalThis!=='undefined'?globalThis:this);
