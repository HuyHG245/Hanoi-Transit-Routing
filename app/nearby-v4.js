/* Nearby stops: opt-in refresh, never infer user position from an IP. */
(function(){
 let target=null, revision=0, busy=false, last=0, requestController=null;
 const status=$('nearbyStatus'), rows=$('nearbyRows');
 function stop(){target=null;revision++;requestController?.abort();requestController=null;busy=false;status.textContent='Đã dừng cập nhật trạm.'}
 function render(data){
  rows.replaceChildren();
  for(const r of data.stops){
   const card=txt('details','','nearby-card');
   card.append(txt('summary',`${r.stop.name} · ${r.distance_m} m`));
   for(const l of r.lines){
    const times=l.arrivals.map(a=>`${Math.max(0,Math.ceil(a.in_seconds/60))} phút (${new Date(a.at).toLocaleTimeString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hour:'2-digit',minute:'2-digit'})})`);
    card.append(txt('p',`${l.mode==='metro'?'Metro':'Buýt'} ${l.code} → ${l.headsign}: ${times.join(' · ')||'Không có chuyến trong 6 giờ mô hình'}`));
   }
   const choose=txt('button','Chọn trạm làm điểm đi');choose.type='button';choose.onclick=()=>{resetLocationChoice();setPoint('origin',[r.stop.lat,r.stop.lon],r.stop.name);stop()};card.append(choose);rows.append(card);
  }
  status.textContent=(data.stops.length?`${data.stops.length} trạm · `:'Không có trạm phù hợp · ')+new Date(data.checked_at).toLocaleTimeString('vi-VN')+' · '+data.note;
 }
 async function refresh(){
  if(!target||busy||document.visibilityState!=='visible'||!navigator.onLine)return;
  const token=revision;busy=true;last=Date.now();requestController=new AbortController();
  try{const radius=Math.max(50,Math.min(2000,Number($('radius').value)||500));const res=await fetch('/api/nearby',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({point:target,radius,mode:$('mode').value}),signal:requestController.signal});const data=await res.json();if(token!==revision)return;if(!res.ok)throw Error(data.error);render(data)}catch(e){if(token===revision&&e.name!=='AbortError')status.textContent='Không cập nhật được; dữ liệu bên dưới là lần trước. '+e.message}finally{if(token===revision){busy=false;requestController=null}}
 }
 function loadForPoint(p){if(!Array.isArray(p)||p.length!==2||!p.every(Number.isFinite)){status.textContent='Tọa độ điểm đi không hợp lệ.';return}requestController?.abort();revision++;busy=false;target=p; if(!$('nearbyPanel').open)$('nearbyPanel').open=true;status.textContent='Đang tìm các bến gần vị trí…';refresh()}
 window.HtrNearbyRefresh=loadForPoint;
 $('nearbyLoad').onclick=()=>{try{loadForPoint(point('origin'))}catch(e){status.textContent=e.message}};
 $('nearbyStop').onclick=stop;
 $('origin').addEventListener('input',stop);$('pickO').addEventListener('click',stop);$('locate').addEventListener('click',stop);
 $('nearbyPanel').addEventListener('toggle',()=>{if(!$('nearbyPanel').open&&target)stop()});
 window.addEventListener('pagehide',stop);
 setInterval(()=>{if(target&&$('nearbyPanel').open&&Date.now()-last>=60000)refresh()},15000);
})();
// Pedestrian preview is separate: do not silently change the transit itinerary or ETA.
let walkPreviewLayer=null;
function walkingPreview(r){
 const box=txt('details','','nearby-card');box.append(txt('summary','Chỉ đường đi bộ (tùy chọn)'));
 box.append(txt('p','Xem đường đi bộ thực tế từ TomTom; cần quyền Routing API. Không thay đổi ETA hoặc chuyến xe đã tính.','hint'));
 for(const [i,s] of r.segments.entries()){
  if(s.mode!=='walk'||s.walk_s<=0)continue;
  const b=txt('button',`Chặng ${i+1}: ${s.from.name} → ${s.to.name}`),state=txt('p','','hint');b.type='button';box.append(b,state);
  b.onclick=async e=>{e.stopPropagation();if(resultSelection!==r){state.textContent='Chọn phương án này trước.';return}if(!confirm('Gửi hai tọa độ chặng đi bộ tới TomTom để xem đường?'))return;b.disabled=true;state.textContent='Đang tìm đường đi bộ…';try{const res=await fetch('/api/walking',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({origin:[s.from.lat,s.from.lon],destination:[s.to.lat,s.to.lon]}),signal:AbortSignal.timeout(12000)});const d=await res.json();if(!res.ok)throw Error(d.error);if(resultSelection!==r)return;state.textContent=`${Math.round(d.distance_m)} m · khoảng ${Math.ceil(d.seconds/60)} phút theo TomTom. ETA chính chưa cập nhật.`;if(map){if(walkPreviewLayer)map.removeLayer(walkPreviewLayer);walkPreviewLayer=L.polyline(d.points.map(p=>[p.lat,p.lon]),{color:'#c77b19',weight:5,dashArray:'7 6'}).addTo(map);map.fitBounds(walkPreviewLayer.getBounds(),{padding:[24,24]})}}catch(err){state.textContent='Không lấy được đường đi bộ: '+err.message+' · giữ đường ước lượng.'}finally{b.disabled=false}};
 }
 return box;
}
const drawV3=draw;draw=function(r){if(map&&walkPreviewLayer){map.removeLayer(walkPreviewLayer);walkPreviewLayer=null}return drawV3(r)};
// Replan only after the passenger confirms they are no longer on board.
const replan=txt('button','Tìm lại đường từ GPS hiện tại');replan.type='button';$('journeyProgress').after(replan);
replan.onclick=()=>{if(!activeJourney)return;if(!currentFix||!JourneyCore.reliable(currentFix,null)){ $('journeyNotice').textContent='Chưa có GPS mới và đủ chính xác.';return}if(!confirm('Chỉ tiếp tục nếu bạn đang ở vị trí an toàn, đã xuống xe hoặc chưa lên xe. Dừng theo dõi cũ và tìm lại đường?'))return;const fix=currentFix, dest=resultSelection?.destination;if(!dest)return;endJourney();resetLocationChoice();setPoint('origin',[fix.lat,fix.lon]);setPoint('destination',dest);$('run').click()};
const baseRenderV4=renderJourney;renderJourney=function(){baseRenderV4();if(!activeJourney)return;const j=activeJourney,s=j.legs[j.index];if(j.boarded)$('journeyTarget').textContent+=` · tiếp theo: ${s.points[Math.min(j.progress+1,s.points.length-1)].name}`};
