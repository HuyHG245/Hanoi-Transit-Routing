/* One shared incident request for all followed routes; foreground opt-in only. */
let followBusy=false,followRevision=0,followSeen=new Set();
async function checkFollowTraffic(){
 if(followBusy)return;
 const status=$('followTrafficStatus'),ids=[...new Set(favourites.map(String))];
 if(!ids.length){status.textContent='Chưa có tuyến đang theo dõi.';return}
 let rev=++followRevision;followBusy=true;$('followTrafficCheck').disabled=true;status.textContent='Đang kiểm tra sự cố gần tuyến…';
 try{
  const params=new URLSearchParams();ids.forEach(id=>params.append('id',id));
  const res=await fetch('/api/followed-traffic?'+params,{signal:AbortSignal.timeout(20000)}),d=await res.json();
  if(rev!==followRevision)return;if(!res.ok)throw Error(d.error);
  status.replaceChildren(txt('p',d.note,'hint'));
  const fresh=[];for(const r of d.routes){const text=r.checked?(r.events.length?`${r.events.length} sự cố gần hình dạng tuyến`:'Không có sự cố khớp trong vùng đã kiểm tra'):'Không đủ dữ liệu/vùng kiểm tra';status.append(txt('p',`${r.code} · ${text}`));for(const e of r.events){const k=JSON.stringify([r.id,e.id]);if(!followSeen.has(k)){followSeen.add(k);fresh.push(r.code)}}}
  if(followSeen.size>5000)followSeen.clear();
  if(fresh.length&&$('followTrafficAuto').checked&&window.Notification&&Notification.permission==='granted'){
   const body='Có sự cố gần tuyến '+[...new Set(fresh)].join(', ')+'. Kiểm tra trước khi đi; chưa xác nhận xe bị chậm.';
   try{const reg=await navigator.serviceWorker?.getRegistration();if(rev!==followRevision||!$('followTrafficAuto').checked)return;if(reg?.active)await reg.showNotification('Hanoi Transit Routing',{body});else new Notification('Hanoi Transit Routing',{body})}catch{}
  }
 }catch(e){if(rev===followRevision)status.textContent='Không kiểm tra được: '+e.message}finally{followBusy=false;$('followTrafficCheck').disabled=false}
}
$('followTrafficCheck').onclick=checkFollowTraffic;
$('followTrafficAuto').onchange=async()=>{if(!$('followTrafficAuto').checked){followRevision++;return}if(window.Notification&&Notification.permission==='default')try{await Notification.requestPermission()}catch{}if($('followTrafficAuto').checked)checkFollowTraffic()};
$('followLine').addEventListener('click',()=>{followRevision++;$('followTrafficStatus').textContent='Danh sách tuyến đã đổi; kiểm tra lại nếu cần.'});
setInterval(()=>{if($('followTrafficAuto').checked&&document.visibilityState==='visible')checkFollowTraffic()},300000);
