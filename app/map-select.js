/* Select any map coordinate without first entering a pick mode. */
(function(){
 if(!map)return;
 let popup=null;
 function close(){if(popup){map.closePopup(popup);popup=null}}
 async function choose(id,p){
  close();pick=null;
  if(id==='origin')resetLocationChoice();
  setPoint(id,p);
  const rev=revisions[id], marker=markers[id];
  marker.dragging?.enable();
  marker.on('dragend',()=>{const q=marker.getLatLng();choose(id,[q.lat,q.lng])});
  $('status').textContent=id==='origin'?'Đã chọn điểm đi.':'Đã chọn điểm đến.';
  try{
   const response=await fetch('/api/reverse',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lat:p[0],lon:p[1]})});
   const d=await response.json();
   if(response.ok&&d.address&&revisions[id]===rev)$(id).value=d.address;
  }catch{/* Exact clicked coordinate remains selected. */}
 }
 function menu(e){
  if(pick){const id=pick;choose(id,[e.latlng.lat,e.latlng.lng]);return}
  close();const p=[e.latlng.lat,e.latlng.lng];
  const panel=txt('div','','map-point-menu');
  panel.append(txt('strong','Chọn vị trí này'),txt('div',p.map(v=>v.toFixed(5)).join(', '),'map-point-coordinates'));
  for(const [id,label] of [['origin','Đi từ đây'],['destination','Đi đến đây']]){
   const button=txt('button',label);button.type='button';button.onclick=()=>choose(id,p);panel.append(button);
  }
  L.DomEvent.disableClickPropagation(panel);
  popup=L.popup({autoClose:true,closeOnClick:false,closeButton:true}).setLatLng(e.latlng).setContent(panel).openOn(map);
 }
 map.on('click contextmenu',menu);
})();
