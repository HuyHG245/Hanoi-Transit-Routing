/* A location fix is never silently replaced by a geocoder result. */
let locationCancel=null,locationEpoch=0,locationPending=false,locationNeedsConfirm=false;
function cancelLocate(){locationEpoch++;let cancel=locationCancel;locationCancel=null;locationPending=false;cancel?.();$('locate').textContent='Vị trí của tôi';$('locate').disabled=false;}
function resetLocationChoice(){cancelLocate();locationNeedsConfirm=false;$('confirmOrigin').hidden=true;}
async function reverseOrigin(p,rev,epoch){try{let response=await fetch('/api/reverse',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lat:p[0],lon:p[1]}),signal:AbortSignal.timeout(6500)});let d=await response.json();if(!response.ok||!d.address||rev!==revisions.origin||epoch!==locationEpoch)return;$('origin').value=d.address;$('originFix').textContent+=' · Địa chỉ gần đúng (TomTom)';}catch{/* Coordinate remains usable. */}}
function applyLocation(p,accuracy,epoch,manual=false){if(epoch!==locationEpoch)return;setPoint('origin',p);pick=null;$('os').replaceChildren();locationNeedsConfirm=!manual&&accuracy>150;$('confirmOrigin').hidden=!locationNeedsConfirm;
 $('originFix').textContent=manual?'Vị trí đã chỉnh thủ công':`Vị trí thiết bị · sai số khoảng ${Math.round(accuracy)} m`;
 if(map){map.invalidateSize();map.setView(p,Math.max(map.getZoom(),15));const marker=markers.origin;marker.dragging?.enable();marker.on('dragstart',()=>cancelLocate());marker.on('dragend',()=>{let q=marker.getLatLng();resetLocationChoice();applyLocation([q.lat,q.lng],0,locationEpoch,true)});}
 $('status').textContent=locationNeedsConfirm?'Sai số lớn: kéo ghim hoặc xác nhận điểm đi trước khi tìm đường.':'Đã đặt điểm đi; có thể kéo ghim để chỉnh.';
 reverseOrigin(p,revisions.origin,epoch);
}
$('confirmOrigin').onclick=()=>{cancelLocate();locationNeedsConfirm=false;$('confirmOrigin').hidden=true;$('status').textContent='Đã xác nhận điểm đi.'};
$('locate').onclick=()=>{
 if(locationPending){cancelLocate();$('originFix').textContent=$('status').textContent='Đã dừng định vị; có thể chọn điểm đi trên bản đồ.';return}
 if(!window.isSecureContext||!navigator.geolocation){$('status').textContent='Định vị cần HTTPS hoặc localhost. Hãy chọn trên bản đồ.';return}
 cancelLocate();const epoch=locationEpoch;let rev=revisions.origin;locationPending=true;$('locate').textContent='Hủy định vị';$('originFix').textContent=$('status').textContent='Đang lấy vị trí… tối đa 12 giây.';
 locationCancel=LocationCore.acquire(navigator.geolocation,{fix:p=>{if(epoch!==locationEpoch||rev!==revisions.origin)return;applyLocation([p.coords.latitude,p.coords.longitude],p.coords.accuracy,epoch);rev=revisions.origin;rememberFix(p)},done:(reason,best)=>{if(epoch!==locationEpoch)return;locationPending=false;locationCancel=null;$('locate').textContent='Vị trí của tôi';$('locate').disabled=false;if(!best)$('originFix').textContent=$('status').textContent=reason==='denied'?'Chưa cấp quyền vị trí. Chọn điểm đi thủ công hoặc cấp quyền rồi thử lại.':'Không lấy được vị trí trong thời gian cho phép. Chọn điểm đi trên bản đồ hoặc tìm địa chỉ.';}});
};
$('origin').addEventListener('input',resetLocationChoice);
$('pickO').addEventListener('click',resetLocationChoice);
// Choosing a local/remote search result invalidates pending geolocation.
$('os').addEventListener('click',e=>{if(e.target.closest('button'))resetLocationChoice()},true);
window.addEventListener('pagehide',cancelLocate);
const oldPoint=point;point=function(id){if(id==='origin'&&locationNeedsConfirm)throw Error('Xác nhận hoặc chỉnh ghim điểm đi trước khi tìm đường.');if(id==='origin'&&locationPending)cancelLocate();return oldPoint(id)};
