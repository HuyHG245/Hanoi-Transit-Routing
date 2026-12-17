/* A location fix is never silently replaced by a geocoder result. */
let locationCancel=null,locationEpoch=0,locationPending=false,locationNeedsConfirm=false;
function cancelLocate(){locationEpoch++;let cancel=locationCancel;locationCancel=null;locationPending=false;cancel?.();$('locate').textContent='Vị trí của tôi';$('locate').disabled=false;}
function resetLocationChoice(){cancelLocate();locationNeedsConfirm=false;$('confirmOrigin').hidden=true;}
async function reverseOrigin(p,rev,epoch){try{let response=await fetch('/api/reverse',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lat:p[0],lon:p[1]}),signal:AbortSignal.timeout(6500)});let d=await response.json();if(!response.ok||!d.address||rev!==revisions.origin||epoch!==locationEpoch)return;$('origin').value=d.address;}catch{/* Coordinate remains usable. */}}
function applyLocation(p,accuracy,epoch,manual=false){if(epoch!==locationEpoch)return;setPoint('origin',p);pick=null;$('os').replaceChildren();locationNeedsConfirm=!manual&&accuracy>150;$('confirmOrigin').hidden=!locationNeedsConfirm;
 $('originFix').textContent=manual?'Vị trí đã chỉnh thủ công':`Vị trí thiết bị · sai số khoảng ${Math.round(accuracy)} m`;
 if(map){map.invalidateSize();map.setView(p,Math.max(map.getZoom(),15));const marker=markers.origin;marker.dragging?.enable();if(!marker._htrLocationDragBound){marker._htrLocationDragBound=true;marker.on('dragstart',()=>cancelLocate());marker.on('dragend',()=>{let q=marker.getLatLng();resetLocationChoice();applyLocation([q.lat,q.lng],0,locationEpoch,true)});}}
 $('status').textContent=locationNeedsConfirm?'Sai số lớn: kéo ghim hoặc xác nhận điểm đi trước khi tìm đường.':'Đã đặt điểm đi; có thể kéo ghim để chỉnh.';
 reverseOrigin(p,revisions.origin,epoch);
 if(!manual)window.HtrNearbyRefresh?.(p);
}
$('confirmOrigin').onclick=()=>{cancelLocate();locationNeedsConfirm=false;$('confirmOrigin').hidden=true;$('status').textContent='Đã xác nhận điểm đi.'};
$('locate').onclick=async()=>{
 if(locationPending){cancelLocate();$('originFix').textContent=$('status').textContent='Đã dừng định vị.';return}
 if(window.pywebview&&!window.pywebview.api?.windows_location){
  $('locate').disabled=true;
  await new Promise(resolve=>{let t;const done=()=>{clearTimeout(t);window.removeEventListener('pywebviewready',done);resolve()};t=setTimeout(done,1500);window.addEventListener('pywebviewready',done,{once:true});if(window.pywebview.api?.windows_location)done()});
  $('locate').disabled=false;
 }
 const native=window.pywebview?.api?.windows_location;
 const geo=window.isSecureContext&&navigator.geolocation?navigator.geolocation:null;
 if(!native&&!geo){$('status').textContent='Định vị cần HTTPS hoặc localhost. Chọn trực tiếp trên bản đồ.';return}
 cancelLocate();const epoch=locationEpoch;let rev=revisions.origin;locationPending=true;$('locate').textContent='Hủy định vị';
 $('originFix').textContent=$('status').textContent='Đang lấy vị trí…';
 const callbacks={
  phase:()=>{if(epoch===locationEpoch)$('originFix').textContent=$('status').textContent='Đang lấy vị trí…'},
  fix:p=>{if(epoch!==locationEpoch||rev!==revisions.origin)return;applyLocation([p.coords.latitude,p.coords.longitude],p.coords.accuracy,epoch);rev=revisions.origin;rememberFix(p)},
  done:(reason,best,detail)=>{if(epoch!==locationEpoch)return;locationPending=false;locationCancel=null;$('locate').textContent='Vị trí của tôi';$('locate').disabled=false;
   if(!best){const message=reason==='denied'?'Chưa cấp quyền vị trí. Kiểm tra quyền vị trí của thiết bị.':(detail?.message||'Chưa nhận được tọa độ từ thiết bị.');$('originFix').textContent=$('status').textContent=message+' Bạn có thể chọn vị trí trên bản đồ.';}
  }
 };
 // Resolve the bridge on each click, rather than relying on a one-time ready event.
 locationCancel=native?LocationCore.acquireWindowsFirst(geo,()=>window.pywebview.api.windows_location(),callbacks):LocationCore.acquire(geo,callbacks,undefined,{deadline:20000});
};
$('origin').addEventListener('input',resetLocationChoice);
$('pickO').addEventListener('click',resetLocationChoice);
// Choosing a local/remote search result invalidates pending geolocation.
$('os').addEventListener('click',e=>{if(e.target.closest('button'))resetLocationChoice()},true);
window.addEventListener('pagehide',cancelLocate);
const oldPoint=point;point=function(id){if(id==='origin'&&locationNeedsConfirm)throw Error('Xác nhận hoặc chỉnh ghim điểm đi trước khi tìm đường.');if(id==='origin'&&locationPending)cancelLocate();return oldPoint(id)};
