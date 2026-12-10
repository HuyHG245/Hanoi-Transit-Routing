/* Mobile-first extras. Data stays local except existing explicit API queries. */
function pickupCard(p,departure,computed){
 const el=txt('div','','pickup-card');el.append(txt('strong',`${p.mode==='metro'?'Metro':'Buýt'} ${p.route_code} · điểm đón đầu tiên`),txt('div',p.stop),txt('small',`Đi bộ tới trạm khoảng ${p.walk_min} phút`,'hint'));
 if(p.arrivals.length){const a=p.arrivals[0];el.append(txt('div',`Xe dự kiến đến ${fmtClock(a.arrival_seconds)} · sau ${Math.ceil(a.minutes_from_departure)} phút tính từ lúc tìm`,'pickup-time'),txt('div',`Chờ sau khi tới trạm khoảng ${Math.ceil(a.wait_after_walk_min)} phút`,'hint'));if(p.arrivals.length>1)el.append(txt('div','Chuyến kế: '+p.arrivals.slice(1).map(x=>fmtClock(x.arrival_seconds)).join(' · '),'hint'));}else el.append(txt('div','Chưa có chuyến phù hợp trong 6 giờ theo lịch mô hình.','warning'));
 if(computed&&p.arrivals.length){const d=txt('p','','hint');d.dataset.pickupAt=String(Date.parse(computed)+p.arrivals[0].minutes_from_departure*60000);d.dataset.computed=String(Date.parse(computed));el.append(d);updatePickupCountdown(d)}
 el.append(txt('small',p.consistent_with_total?'Ước lượng theo lịch tần suất, đã tính trong ETA. Không phải GPS xe.':'Lịch xe dự kiến độc lập; tổng ETA dùng thời gian chờ trung bình. Không phải GPS xe.','hint'));return el;
}
function updateHanoiClock(){$('hanoiClock').textContent=new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hour:'2-digit',minute:'2-digit',weekday:'short',hourCycle:'h23'}).format(new Date())}
updateHanoiClock();setInterval(updateHanoiClock,30000);
// Do not auto-request GPS. A user's tap is the permission/intent boundary.
const nativeButton=$('nativeTracking');
function androidPost(o){if(!window.HanoiNative?.postMessage)return false;window.HanoiNative.postMessage(JSON.stringify(o));return true}
function syncNativeButton(){nativeButton.hidden=!window.HanoiNative?.postMessage||!activeJourney?.boarded;nativeButton.textContent=window.nativeJourneyActive?'Dừng theo dõi nền':'Theo dõi khi khóa màn hình (Android)'}
window.nativeJourneyActive=false;
if(window.HanoiNative?.postMessage){window.HanoiNative.onmessage=e=>{try{let d=JSON.parse(e.data);window.nativeJourneyActive=!!d.active;$('nativeStatus').textContent=d.message||'';syncNativeButton()}catch{}};androidPost({action:'status'});}
nativeButton.onclick=()=>{if(window.nativeJourneyActive){androidPost({action:'stop'});return}let j=activeJourney;if(!j?.boarded)return;let s=j.legs[j.index];androidPost({action:'start',leg:{points:s.points.map(p=>({lat:p.lat,lon:p.lon})),seconds:s.edge_seconds,target:s.to.name,progress:j.progress,alerts:[...j.alerts]}})};
const mobileRender=renderJourney;renderJourney=function(){mobileRender();syncNativeButton()};
const mobileEnd=endJourney;endJourney=function(){androidPost({action:'stop'});window.nativeJourneyActive=false;return mobileEnd()};
$('nextLeg').addEventListener('click',()=>{androidPost({action:'stop'});window.nativeJourneyActive=false;syncNativeButton()});
// Desktop fallback is explicit and bounded; it never silently fabricates coordinates.
let desktopButton=txt('button','Thử định vị Windows');desktopButton.type='button';desktopButton.hidden=true;$('originFix').after(desktopButton);
function setupDesktop(){if(!window.pywebview?.api?.windows_location)return;desktopButton.hidden=false;desktopButton.onclick=async()=>{cancelLocate();const epoch=locationEpoch;desktopButton.disabled=true;$('originFix').textContent='Đang thử dịch vụ định vị Windows (tối đa 10 giây)…';try{let d=await window.pywebview.api.windows_location();if(epoch!==locationEpoch)return;if(!d.ok)throw Error(d.message);let p={coords:{latitude:d.lat,longitude:d.lon,accuracy:d.accuracy},timestamp:d.timestamp};if(!LocationCore.valid(p))throw Error('Vị trí Windows không đủ mới');applyLocation([d.lat,d.lon],d.accuracy,epoch);rememberFix(p)}catch(e){if(epoch===locationEpoch)$('originFix').textContent=e.message+' · chọn điểm đi trên bản đồ hoặc tìm địa chỉ.'}finally{desktopButton.disabled=false}}}
window.addEventListener('pywebviewready',setupDesktop);setupDesktop();
// Keep navigation visibly selected and existing map interactions intact.
for(const b of document.querySelectorAll('.mobile-nav button'))b.addEventListener('click',()=>{for(const a of document.querySelectorAll('.mobile-nav button'))a.removeAttribute('aria-current');b.setAttribute('aria-current','page');if(b.dataset.jump==='mapPanel'&&map)setTimeout(()=>map.invalidateSize(),200)});

// Explicit opt-in only; never automatically store GPS history or cache API responses.
const tripKey='htr_offline_trip_v3';
$('saveTrip').onclick=()=>{try{if(!resultSelection?.found)throw Error('Hãy chọn một phương án trước.');if(!confirm('Lưu lộ trình (gồm tọa độ điểm đi/đến) trên thiết bị này? Xóa bản lưu bất cứ lúc nào.'))return;localStorage.setItem(tripKey,JSON.stringify({savedAt:Date.now(),route:resultSelection}));$('tripStorageStatus').textContent='Đã lưu lộ trình trên thiết bị.'}catch(e){$('tripStorageStatus').textContent=e.message}};
$('loadTrip').onclick=()=>{try{if(activeJourney)throw Error('Dừng hành trình đang theo dõi trước.');let x=JSON.parse(localStorage.getItem(tripKey)||'null');if(!x?.route?.found)throw Error('Chưa có lộ trình đã lưu.');const r={...x.route,offline_saved:true};show([r]);$('tripStorageStatus').textContent='Đã mở bản lưu lúc '+new Date(x.savedAt).toLocaleString('vi-VN')+' · tìm lại đường để có ETA mới.'}catch(e){$('tripStorageStatus').textContent=e.message}};
$('deleteTrip').onclick=()=>{try{localStorage.removeItem(tripKey);$('tripStorageStatus').textContent='Đã xóa bản lưu.'}catch(e){$('tripStorageStatus').textContent='Không xóa được bản lưu.'}};

function updatePickupCountdown(el){const t=Number(el.dataset.pickupAt),age=Date.now()-Number(el.dataset.computed);if(!Number.isFinite(t))return;const remain=Math.ceil((t-Date.now())/60000);el.textContent=remain<=0?'Giờ xe dự kiến đã qua; hãy tìm lại đường.':`Còn khoảng ${remain} phút theo lần tính trước${age>120000?' · dữ liệu đã cũ, tìm lại để cập nhật':''}.`;}
setInterval(()=>{if(document.visibilityState==='visible')document.querySelectorAll('[data-pickup-at]').forEach(updatePickupCountdown)},15000);
